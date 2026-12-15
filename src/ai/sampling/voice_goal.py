"""The voice asked for, as part of the goal (piece T.6).

sampling_controller.md, *Voice as a goal*. For the two families that ask
for a voice (``knobs.VOICE_TASKS``: ``spoken``, an interview answer, and
``voiced``, writing in the writer's voice), the verifier's score ``V``
gains one part, **the voice**:

* the fit from X.13b's ``voice_fit`` (``spoken`` against the cast for a
  character; ``written`` against their own words for a writer) as
  ``voice_fit.in_band``: **flat inside the voice's own band** (as close as
  the character's own held-out lines are to themselves,
  ``voice_fit.own_spread``; for a writer ``draft_voice.YOURS_BELOW``), so
  being nearer than that earns nothing more and a parody gains nothing;
* **less the share copied** from the examples it was shown (five words in
  a row: ``voice_fit.copied``);
* weighed beside each other part by ``RewardConfig.voice_weight``, at
  half that for an answer under forty words
  (``RewardConfig.voice_short_share``);
* **no voice part at all** for a character X.13b's check finds too alike
  to another to tell apart (``voice_fit.check``), for a character with too
  few lines to measure, and for a task whose measure the writer disagrees
  with (:func:`voice_on`, below).

The other parts are the family's own checks, as before: the chat's
general checks for an interview answer, with **the fact check** beside
them (what the answer goes against: ``character_interview.check``); the
beat's, the rephrasing's or the revision's for writing in the writer's
voice.

* :class:`Target`: the voice asked for (in memory only; its name never
  reaches the log); :func:`spoken_target` (a character in a project, as
  they are at a point), :func:`voiced_target` (the writer's own words).
* :func:`term` (the voice part), :func:`verdict` (``V`` with it),
  :func:`log_fields` (numbers only: the voice's eight measures, the fit,
  the copied share; no text, no name).
* **Kept honest** (decision 3): :func:`agreement` (how often the measure
  and the writer's word agree, from the log), :func:`voice_on` (under
  four in five, with :data:`AGREE_MIN` answers or more, the voice part is
  switched off for that task until the measure is mended).

No Qt, no model.
"""

from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

LIKE_AT = 2.0 / 3.0       #: the measure says "like them" at ``in_band`` of this or more
AGREE_AT = 0.8            #: four in five (decision 3)
AGREE_MIN = 20            #: answers before the agreement can switch the voice part off
LIKE_LABELS = ("like",)
UNLIKE_LABELS = ("unlike",)
LEAST_LINES = 5           #: a character with fewer lines is not measured


@dataclass
class Target:
    """The voice a request asks for. ``name``, ``cast``, ``own_text`` and
    ``examples`` stay in memory; only :meth:`record` numbers are logged."""
    family: str                                    # "spoken" or "voiced"
    measures: Dict[str, float] = field(default_factory=dict)
    band: float = 0.0                              # the voice's own spread
    alike: bool = False                            # too alike to another to tell
    name: str = ""
    cast: Any = None                               # spoken: voice_fit.Cast
    own_text: str = ""                             # voiced: the writer's own words
    examples: List[str] = field(default_factory=list)
    ignore: Tuple[str, ...] = ()

    @property
    def measured(self) -> bool:
        """Whether there is a voice to measure against at all."""
        if self.alike or self.band <= 0 or not self.measures:
            return False
        if self.family == "spoken":
            return self.cast is not None and self.name in getattr(self.cast, "vectors", {})
        return bool(self.own_text)

    def record(self) -> Dict[str, Any]:
        """The voice asked for, as numbers: the eight measures in order."""
        from src.ai.sampling import voice_features as vfe
        return {"measures": [round(float(self.measures.get(m, 0.0) or 0.0), 3)
                             for m in vfe.MEASURES] if self.measures else None,
                "own": round(float(self.band), 4), "alike": bool(self.alike)}


@dataclass
class Term:
    share: float            # the voice part: in band less copied, 0 to 1
    in_band: float
    copied: float
    distance: float
    words: int
    short: bool             # under forty words: half weight
    nearest: bool = False


def fit_of(target: Target, text: str) -> Any:
    from src.ai import voice_fit as vf
    if target.family == "spoken":
        return vf.spoken(text or "", target.name, target.cast, examples=target.examples,
                         ignore=target.ignore)
    return vf.written(text or "", target.own_text)


def term(target: Optional[Target], text: str) -> Optional[Term]:
    """The voice part of ``V`` for ``text``, or None when there is none
    (no target, too alike, nothing to measure against, the measure off)."""
    if target is None or not target.measured:
        return None
    from src.ai import voice_fit as vf
    fit = fit_of(target, text)
    words = int(getattr(fit, "words", 0) or vf.word_count(text or ""))
    if target.family == "spoken":
        copied = float(fit.copied)
    else:
        copied = vf.copied(text or "", target.examples) if target.examples else 0.0
    if fit.distance != fit.distance:                 # nan: too short, or no words
        band = 0.0
    else:
        band = vf.in_band(fit, target.band)
    return Term(share=max(0.0, min(1.0, band - copied)), in_band=band, copied=copied,
                distance=float(fit.distance), words=words, short=words < vf.SURE_WORDS,
                nearest=bool(getattr(fit, "nearest", False)))


def weight_of(t: Term, config: Any = None) -> float:
    if config is None:
        from src.ai.sampling.reward import RewardConfig
        config = RewardConfig()
    w = float(getattr(config, "voice_weight", 1.0))
    return w * (float(getattr(config, "voice_short_share", 0.5)) if t.short else 1.0)


def verdict(base: Any, t: Optional[Term], *, against: Optional[int] = None,
            config: Any = None) -> Any:
    """``base`` (the family's own ``verify.Verdict``) with the fact check
    (``against``: how many facts the answer goes against) and the voice
    part beside its parts; ``V`` their weighted mean (each other part
    weighs 1). A hard failure stays one."""
    from src.ai.sampling.verify import Verdict
    parts = dict(getattr(base, "parts", {}) or {})
    weights = {k: 1.0 for k in parts}
    if against is not None:
        parts["facts"] = 1.0 / (1 + max(0, int(against)))
        weights["facts"] = 1.0
    if t is not None:
        parts["voice"] = float(t.share)
        weights["voice"] = weight_of(t, config)
    total = sum(weights.values())
    score = sum(parts[k] * weights[k] for k in parts) / total if total else 0.0
    hard = bool(getattr(base, "hard_failure", False))
    return Verdict(score=0.0 if hard else score, parts=parts, hard_failure=hard,
                   why=list(getattr(base, "why", []) or []))


def log_fields(target: Optional[Target], t: Optional[Term]) -> Optional[Dict[str, Any]]:
    """What the log keeps of the voice: numbers only."""
    if target is None:
        return None
    out = target.record()
    out["family"] = target.family
    if t is not None:
        out.update(fit=round(t.distance, 4) if math.isfinite(t.distance) else None,
                   in_band=round(t.in_band, 4), copied=round(t.copied, 4),
                   share=round(t.share, 4), words=int(t.words), short=bool(t.short),
                   nearest=bool(t.nearest))
    else:
        out["measured"] = False
    return out


# ── the voice asked for ───────────────────────────────────────────────

_cache: Dict[Tuple[Any, ...], Any] = {}
_cache_lock = threading.Lock()
_CACHE_MOST = 32


def _cached(key: Tuple[Any, ...], make: Any) -> Any:
    with _cache_lock:
        if key in _cache:
            return _cache[key]
    got = make()
    with _cache_lock:
        if len(_cache) >= _CACHE_MOST:
            _cache.clear()
        _cache[key] = got
    return got


def _cast_upto(project: Any, scope: Optional[str], point: str) -> Tuple[Any, Dict[str, List[str]]]:
    """The cast as it may be read at ``point`` (the lines the voice block
    reads: ``voice_block.lines_upto``), and each name's lines."""
    from src.ai import voice_block as vb
    from src.ai import voice_fit as vf
    names = [c.name for c in (getattr(project, "characters", None) or [])
             if getattr(c, "name", "")]
    chapters = vb.readable_chapters(project, scope, point)
    found = vb.lines_upto(project, names, scope, point, chapters)
    lines = {k: [l for _o, l in v] for k, v in found.items()}
    return vf.cast_of(lines, min_lines=LEAST_LINES), lines


def spoken_target(project: Any, character: Any, scope: Optional[str] = None,
                  point: str = "end") -> Optional[Target]:
    """The character's voice as they are at the end of ``point``: their
    eight measures, their own band, whether X.13b's check finds them too
    alike to another to tell; None when it cannot be read."""
    try:
        from src.ai import voice_fit as vf
        name = getattr(character, "name", "") or ""
        if not name:
            return None
        names = tuple(sorted(c.name for c in (getattr(project, "characters", None) or [])
                             if getattr(c, "name", "")))
        key = ("spoken", str(getattr(project, "project_path", "") or id(project)), scope,
               point, names, _chapters_key(project))

        def make() -> Tuple[Any, Dict[str, List[str]], List[Tuple[str, str]]]:
            cast, lines = _cast_upto(project, scope, point)
            enough = {k: v for k, v in lines.items() if len(v) >= 2 * vf.GROUP}
            alike = vf.check(enough).alike if len(enough) >= 2 else []
            return cast, lines, alike
        cast, lines, alike = _cached(key, make)
        own = list(lines.get(name) or [])
        too_alike = any(name in pair for pair in alike)
        mine = cast.vectors.get(name)
        return Target(family="spoken", measures=vf.as_dict(mine) if mine else {},
                      band=vf.own_spread(name, cast) if mine else 0.0, alike=too_alike,
                      name=name, cast=cast, examples=own)
    except Exception as e:                                   # noqa: BLE001
        print(f"[voice goal] the voice was not read ({type(e).__name__})")
        return None


def _chapters_key(project: Any) -> int:
    """Changes when any chapter's text changes (so the cast is read again)."""
    try:
        total = 0
        for ms in (project.get_all_manuscripts() if hasattr(project, "get_all_manuscripts")
                   else [getattr(project, "manuscript", None)]):
            for ch in getattr(ms, "chapters", None) or []:
                total = (total * 31 + hash(getattr(ch, "content", "") or "")) & 0xFFFFFFFF
        return total
    except Exception:                                        # noqa: BLE001
        return 0


def voiced_target(own_text: str) -> Optional[Target]:
    """The writer's voice from their own words (400 words or more): its
    eight measures, ``draft_voice.YOURS_BELOW`` as its band, and its
    sentences as the examples a copy is counted against."""
    try:
        from src.ai import draft_voice as dv
        from src.ai import voice_fit as vf
        text = own_text or ""
        if dv._count(text) < dv.PASSAGE_WORDS:
            return None
        v = vf.vector(text)
        if v is None:
            return None
        paras = [p for p in text.split("\n") if p.strip()]
        return Target(family="voiced", measures=vf.as_dict(v), band=float(dv.YOURS_BELOW),
                      own_text=text, examples=paras)
    except Exception as e:                                   # noqa: BLE001
        print(f"[voice goal] the writer's voice was not read ({type(e).__name__})")
        return None


def voiced(task: str, own: Any) -> Tuple[str, Dict[str, Any]]:
    """For a beat, a revision or a rephrasing sent with the writer's voice
    brief: ``("voiced", {"voice": …, "origin": task})`` when their own words
    (``own``: text, or ``draft_voice.own_before``'s result) are long enough
    to measure (400 words), so the request is the *voiced* family, checked
    by its own family's checks with the voice beside them; else ``(task,
    {})``, as before. The voice is read only when the reply is logged."""
    try:
        from src.ai import draft_voice as dv
        text = own if isinstance(own, str) else str(getattr(own, "text", "") or "")
        if not text or dv._count(text) < dv.PASSAGE_WORDS:
            return task, {}
        return "voiced", {"voice": lambda: voiced_target(text), "origin": task}
    except Exception:                                        # noqa: BLE001
        return task, {}


# ── kept honest: the writer's word against the measure ───────────────

@dataclass
class Agreement:
    task: str
    answers: int = 0
    agree: int = 0
    like_measured_like: int = 0
    unlike_measured_unlike: int = 0

    @property
    def share(self) -> Optional[float]:
        return self.agree / self.answers if self.answers else None

    @property
    def off(self) -> bool:
        """Under four in five with enough answers: the voice part is off."""
        return self.answers >= AGREE_MIN and (self.share or 0.0) < AGREE_AT


def agreement(steps: Iterable[Mapping[str, Any]], task: str = "spoken") -> Agreement:
    """How often the measure and the writer agree, over logged episodes of
    ``task`` with a voice fit and a "like them" or "not like them" answer
    (from the line under an answer or from Look over replies)."""
    out = Agreement(task=task)
    for row in steps:
        if not isinstance(row, Mapping) or row.get("task") != task:
            continue
        voice = row.get("voice") if isinstance(row.get("voice"), Mapping) else None
        human = row.get("human") if isinstance(row.get("human"), Mapping) else None
        if voice is None or human is None or voice.get("in_band") is None:
            continue
        label = str(human.get("label") or "")
        if label not in LIKE_LABELS + UNLIKE_LABELS:
            continue
        said_like = label in LIKE_LABELS
        measured_like = float(voice.get("in_band") or 0.0) >= LIKE_AT
        out.answers += 1
        if said_like == measured_like:
            out.agree += 1
            if said_like:
                out.like_measured_like += 1
            else:
                out.unlike_measured_unlike += 1
    return out


_agree_cache: Dict[str, Tuple[float, int, Agreement]] = {}


def voice_on(task: str) -> bool:
    """Whether the voice part counts for ``task``: off once the writer's
    word and the measure agree under four in five (with at least
    :data:`AGREE_MIN` answers), until the measure is mended. Read from the
    app's log (cached by its size and time)."""
    try:
        from src.ai.sampling import log
        path = log.log_path()
        if not path.exists():
            return True
        st = path.stat()
        got = _agree_cache.get(task)
        if got is not None and got[0] == st.st_mtime and got[1] == st.st_size:
            return not got[2].off
        a = agreement(log.read(task=task).steps, task)
        _agree_cache[task] = (st.st_mtime, st.st_size, a)
        return not a.off
    except Exception:                                        # noqa: BLE001
        return True


def _reset_for_tests() -> None:
    with _cache_lock:
        _cache.clear()
    _agree_cache.clear()


__all__ = ["Target", "Term", "term", "verdict", "log_fields", "spoken_target", "voiced_target",
           "agreement", "voice_on", "Agreement", "LIKE_AT", "AGREE_AT", "AGREE_MIN"]

"""The checks the app already runs, as one score per text (piece T.1).

:func:`verify` gives a :class:`Verdict`: each part between 0 and 1, the
``score`` their mean, and ``hard_failure`` (an empty reply, a model's
failure, a reply that broke down, a private detail carried). It calls the
existing functions and adds no check of its own and no model call:

* **chat, script, article** (prose with no passage to keep to): the
  model answered (``adapter.llm_failed``); the reply is prose, not token
  spam (``output_sanitizer.is_degenerate_output``); it finished
  (``finish``, else ``llm_client._looks_truncated``); the house rules
  checked after a chat reply (``reply_checks.notes``: the do-not-write
  list, chapters cited but not read); stock phrasing
  (``rewrite_quality.stock_phrases_in``); a private detail
  (``privacy.carries``).
* **beat**: every finding of ``draft_checks.check``, a part per group of
  kinds (1 with none, 0.5 with notes only, 0 with a fix).
* **rephrase, revise**: ``rewrite_quality.check_rewrite`` (no serious
  problem; how many minor ones; the voice fit when the voice is known).
* **spoken, voiced** (T.6): the checks of the family the request came
  from, the fact check, and the voice asked for (``voice_goal``).

:func:`verify_set` scores versions of one thing as a set
(``twin_problems``, ``same_openings``).

No Qt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence

from src.ai.sampling import knobs


@dataclass
class Verdict:
    score: float
    parts: Dict[str, float] = field(default_factory=dict)
    hard_failure: bool = False
    why: List[str] = field(default_factory=list)      # names of what failed; no text

    def as_dict(self) -> Dict[str, Any]:
        return {"score": round(self.score, 4), "hard_failure": self.hard_failure,
                "parts": {k: round(v, 4) for k, v in self.parts.items()}, "why": list(self.why)}


def _verdict(parts: Dict[str, float], hard: List[str]) -> Verdict:
    parts = {k: min(1.0, max(0.0, float(v))) for k, v in parts.items()}
    score = sum(parts.values()) / len(parts) if parts else 0.0
    return Verdict(score=0.0 if hard else score, parts=parts, hard_failure=bool(hard),
                   why=hard)


def _stock(n: int) -> float:
    return 1.0 if n == 0 else 0.5 if n == 1 else 0.0


def _private(text: str, project: Any, private: Optional[Iterable[str]]) -> bool:
    try:
        from src.ai import privacy
        terms = list(private) if private is not None else privacy.terms(project)
        return bool(terms) and privacy.carries(text, terms)
    except Exception:                                        # noqa: BLE001
        return False


def _general(text: str, *, project: Any = None, finish: str = "",
             lookup_log: Any = None, private: Optional[Iterable[str]] = None,
             avoid: Optional[Iterable[str]] = None) -> Verdict:
    from src.ai import adapter, reply_checks
    from src.ai.llm_client import _looks_truncated
    from src.ai.output_sanitizer import is_degenerate_output
    from src.ai.rewrite_quality import avoid_phrases, stock_phrases_in
    hard: List[str] = []
    body = text or ""
    if not body.strip():
        hard.append("empty")
    if adapter.llm_failed(body):
        hard.append("failed")
    degenerate = bool(body.strip()) and is_degenerate_output(body)
    if degenerate:
        hard.append("degenerate")
    if _private(body, project, private):
        hard.append("private")
    cut = finish == "length" if finish else _looks_truncated(body)
    house = reply_checks.notes(project, body, lookup_log)
    stock = stock_phrases_in(body, avoid_phrases() if avoid is None else list(avoid))
    parts = {"answered": 0.0 if "failed" in hard or "empty" in hard else 1.0,
             "prose": 0.0 if degenerate else 1.0,
             "finished": 0.0 if cut else 1.0,
             "house_rules": 1.0 / (1 + len(house)),
             "stock": _stock(len(stock))}
    return _verdict(parts, hard)


#: draft_checks kinds, grouped into the beat's parts.
BEAT_GROUPS: Dict[str, Sequence[str]] = {
    "prose": ("leftovers", "degenerate", "stopped"),
    "names": ("unknown_name",),
    "plan": ("beat_people", "beat_place", "beat_outcome", "length", "own_line"),
    "facts": ("fact", "person", "tense", "speech", "knows"),
    "voice": ("voice", "habit", "leans", "flat"),
    "banned": ("banned",),
    "repeats": ("repeats",),
    "so_far": ("contradicts_chapter", "start_state", "end_state", "runs_ahead", "setup_due"),
}


def beat_parts(findings: Iterable[Any]) -> Dict[str, float]:
    """A part per group: 1 with no finding, 0.5 with notes only, 0 with a fix."""
    from src.ai.draft_checks import FIX
    found = list(findings)
    parts: Dict[str, float] = {}
    for name, kinds in BEAT_GROUPS.items():
        mine = [f for f in found if f.kind in kinds]
        parts[name] = 1.0 if not mine else 0.0 if any(f.weight == FIX for f in mine) else 0.5
    other = [f for f in found if not any(f.kind in k for k in BEAT_GROUPS.values())
             and f.kind != "private"]
    if other:
        parts["other"] = 0.0 if any(f.weight == FIX for f in other) else 0.5
    return parts


def _beat(text: str, *, private: Optional[Iterable[str]] = None, project: Any = None,
          **context: Any) -> Verdict:
    from src.ai import draft_checks
    from src.ai.output_sanitizer import is_degenerate_output
    found = draft_checks.check(text, **{k: v for k, v in context.items() if k in (
        "brief", "beat", "so_far", "own", "lex", "before", "known_names", "talk", "banned")})
    hard: List[str] = []
    if not (text or "").strip():
        hard.append("empty")
    if (text or "").strip() and is_degenerate_output(text):
        hard.append("degenerate")
    if any(f.kind == "private" for f in found) or _private(text, project, private):
        hard.append("private")
    return _verdict(beat_parts(found), hard)


def rewrite_parts(check: Any) -> Dict[str, float]:
    parts = {"serious": 1.0 if check.ok else 0.0,
             "minor": 1.0 / (1 + len(check.minor))}
    if check.voice_fit is not None:
        parts["voice_fit"] = float(check.voice_fit)
    return parts


def _rewrite(text: str, *, original: str = "", private: Optional[Iterable[str]] = None,
             project: Any = None, **context: Any) -> Verdict:
    from src.ai.rewrite_quality import check_rewrite
    chk = check_rewrite(original or "", text or "", **{k: v for k, v in context.items() if k in (
        "voice", "known_names", "before", "after", "focus", "notes", "avoid",
        "allowed_reorders", "emotion")})
    hard: List[str] = []
    if not (text or "").strip():
        hard.append("empty")
    if _private(text, project, private):
        hard.append("private")
    return _verdict(rewrite_parts(chk), hard)


def verify(task: Any, text: str, **context: Any) -> Verdict:
    """The task family's checks on ``text``. ``context`` carries what each
    check needs (``project``, ``finish``, ``lookup_log``, ``original``,
    ``before``, ``after``, ``voice``, ``brief``, ``beat``,
    ``known_names``…); what is missing is simply not checked."""
    name = knobs.task_name(task)
    try:
        if name in knobs.VOICE_TASKS:                    # T.6: the voice asked for, as a part
            return _voiced(name, text, **context)
        if name == "beat":
            return _beat(text, **context)
        if name in ("rephrase", "revise") and context.get("original"):
            return _rewrite(text, **context)
        keep = {k: context[k] for k in ("project", "finish", "lookup_log", "private", "avoid")
                if k in context}
        return _general(text, **keep)
    except Exception as e:                                   # noqa: BLE001
        print(f"[sampling] a check could not run ({type(e).__name__}); not scored")
        return Verdict(score=0.0, parts={}, hard_failure=False, why=["unchecked"])


def _voiced(name: str, text: str, *, voice: Any = None, origin: str = "",
            against: Any = None, **context: Any) -> Verdict:
    """T.6: the family the request came from checks it as before (an
    interview answer: the chat's general checks; writing in the writer's
    voice: the beat's, the rephrasing's or the revision's), with the fact
    check (``against``: how many facts an answer goes against) and the
    voice part (``voice_goal``) beside them."""
    from src.ai.sampling import voice_goal
    if origin and origin in knobs.TASKS:
        base = verify(origin, text, **context)
    else:
        keep = {k: context[k] for k in ("project", "finish", "lookup_log", "private", "avoid")
                if k in context}
        base = _general(text, **keep)
    if isinstance(against, (list, tuple)):
        against = len(against)
    t = voice_goal.term(voice, text) if voice is not None and voice_goal.voice_on(name) else None
    return voice_goal.verdict(base, t, against=against if isinstance(against, int) else None)


def verify_set(texts: Sequence[str]) -> Verdict:
    """Versions of one thing, as a set: the share of versions that are not
    twins of an earlier one, and that do not open the same way."""
    from src.ai.rewrite_quality import same_openings, twin_problems
    texts = list(texts or [])
    if len(texts) < 2:
        return Verdict(score=1.0, parts={"twins": 1.0, "openings": 1.0})
    twins = twin_problems(texts)
    same = same_openings(texts)
    parts = {"twins": 1.0 - len(twins) / len(texts), "openings": 1.0 - len(same) / len(texts)}
    return _verdict(parts, [])

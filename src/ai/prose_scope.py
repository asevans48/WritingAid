"""Prose Profile for the whole project, a subproject or one part (PC.1).

The ground for Prose Profile at every level (points_of_change.md, (A)):

* ``Scope``: the whole project, one subproject (``"main"`` or its id, as
  in every side file) or one part (a subproject and a chapter's id);
  ``label`` names it in its own kind's words.
* ``parts(project, scope)``: the parts to measure, in order (the project:
  each subproject in **Order in the series** when it is set, then the
  others in the list's order; each subproject's parts in its order).
* ``text_of``: a part's text, read from disk when it is not in memory and
  **never written back** onto the chapter (so no part's text is held after
  its turn); a part whose file is there and cannot be read is ``None``,
  "could not be read", never empty (rule 15).
* ``measure_part``: ``prose_snapshot.measure`` inside ``as_manuscript``
  for the part's own subproject, so a video series is measured as one and
  a novel as one. Kept in memory by (project, subproject, chapter id, a
  hash of the text, the title, ``prose_snapshot.targets_key``): figures
  only, never the text. One project's figures at a time; ``forget`` drops
  them. SP.15 keeps this function and this key.
* ``combine``: a subproject's or the project's figures from its parts':
  sentence length and readability from the summed counts (exact),
  sentence variety from the parts' sentence-length sums (exact), the
  dialogue share from the summed words in quotation marks, adverbs and
  passive voice per 1,000 words weighted by words. Across kinds, only the
  rows every part's kind has. ``combine([one])`` is that one.
* ``walk`` measures a scope part by part (the open part first), checking
  between parts whether to stop; ``run`` does it in the background
  (``background.run_background``), one run at a time, a new run stopping
  the old, a result delivered only while the project and scope are still
  the ones asked for (``still``). Nothing runs until asked.

**On a small machine (PC.4).** ``sizing`` gives, from the cores and the
memory the machine has, how many times a run shows its figures so far
and how many parts' figures are kept; the floor (two cores, 4 GB, or a
machine that cannot say) shows them ten times and keeps 1,000 parts'.
A part is measured wholly on the run's own thread (``prose_snapshot.measure``
is safe there: it builds its own checker for each part, reads the project
and never changes it, and the kind in force is the thread's own); the
window only draws what arrives. ``let_go`` stops a run of another project
and drops its figures when a project is opened.

Nothing is stored: no file is written, no field of the project changes.
No Qt but through ``background``; no model.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

MAIN = "main"
PROJECT, SUB, PART = "project", "sub", "part"


@dataclass(frozen=True)
class Scope:
    """What is measured: ``level`` is ``PROJECT``, ``SUB`` or ``PART``."""
    level: str = PROJECT
    sub: str = ""              # "main" or a subproject's id (SUB, PART)
    chapter: str = ""          # the part's chapter id (PART)

    @classmethod
    def whole(cls) -> "Scope":
        return cls(PROJECT)

    @classmethod
    def of_sub(cls, sub: Optional[str]) -> "Scope":
        return cls(SUB, key_of(sub))

    @classmethod
    def of_part(cls, sub: Optional[str], chapter_id: str) -> "Scope":
        return cls(PART, key_of(sub), chapter_id or "")


def key_of(scope: Optional[str]) -> str:
    """A manuscript scope as the side files name it: ``None`` → ``"main"``."""
    return scope or MAIN


def ms_scope(key: Optional[str]) -> Optional[str]:
    """The project's own name for it: ``"main"`` → ``None``."""
    return None if key in (None, "", MAIN) else key


def open_sub(project: Any) -> str:
    """The subproject open in Write, as a key."""
    return key_of(getattr(project, "active_subproject_id", None))


# ── What is in a scope ─────────────────────────────────────────────────

def subs(project: Any) -> List[str]:
    """Every subproject's key: Order in the series first when it is set,
    then the rest in the list's order."""
    try:
        present = [key_of(s) for s, _ms in project.iter_manuscripts()]
    except Exception:
        return [MAIN]
    try:
        from src.data import book_order
        first = [key_of(s) for s in book_order.order(project)]
    except Exception:
        first = []
    return [k for k in first if k in present] + [k for k in present if k not in first]


def chapters_of(project: Any, sub: str) -> List[Any]:
    try:
        ms = project.get_manuscript_for(ms_scope(sub))
    except Exception:
        ms = None
    return list(getattr(ms, "chapters", None) or [])


def parts(project: Any, scope: Scope) -> List[Tuple[str, Any]]:
    """(subproject key, chapter) for each part of ``scope``, in order."""
    if project is None:
        return []
    if scope.level == PART:
        return [(scope.sub, c) for c in chapters_of(project, scope.sub)
                if getattr(c, "id", None) == scope.chapter]
    keys = [scope.sub] if scope.level == SUB else subs(project)
    return [(k, c) for k in keys for c in chapters_of(project, k)]


def part_title(project: Any, sub: str, chapter: Any) -> str:
    """A part's title, or "Episode 3" in its own kind's word."""
    title = (getattr(chapter, "title", "") or "").strip()
    if title:
        return title
    try:
        from src.models import project_kind as pk
        with pk.as_manuscript(project, ms_scope(sub)):
            word = pk.word(project, "chapter", capital=True)
    except Exception:
        word = "Part"
    return f"{word} {getattr(chapter, 'number', '') or ''}".strip()


def label(project: Any, scope: Scope) -> str:
    """The scope's name: the project's, a subproject's, or a part's title."""
    from src.ui import change_words
    if project is None:
        return change_words.WHOLE_PROJECT
    if scope.level == PROJECT:
        return (getattr(project, "name", "") or "").strip() or change_words.WHOLE_PROJECT
    if scope.level == SUB:
        try:
            return project.scope_label(ms_scope(scope.sub))
        except Exception:
            return scope.sub
    for k, c in parts(project, scope):
        return part_title(project, k, c)
    return scope.chapter


# ── A part's text ──────────────────────────────────────────────────────

def _project_dir(project: Any) -> Optional[Path]:
    path = getattr(project, "project_path", "") or ""
    return Path(path).parent if path else None


def _has_file(chapter: Any) -> bool:
    return bool(getattr(chapter, "folder_path", "") or getattr(chapter, "file_path", ""))


def _read_disk(chapter: Any, project_dir: Path) -> Optional[str]:
    """What ``Chapter.load_content_from_file`` would load, read only: the
    chapter is not changed (no content set, no path mended). ``None`` when
    no file could be read."""
    def read(p: Path) -> Optional[str]:
        try:
            return p.read_text(encoding="utf-8") if p.is_file() else None
        except (OSError, UnicodeDecodeError):
            return None

    folder = getattr(chapter, "folder_path", "") or ""
    if folder:
        try:
            rev = chapter._get_active_revision()
        except Exception:
            rev = None
        if rev is not None and getattr(rev, "file_path", ""):
            for p in (project_dir / rev.file_path,
                      project_dir / folder / f"revision_{rev.revision_number:03d}.md"):
                text = read(p)
                if text is not None:
                    return text
        d = project_dir / folder
        try:
            files = sorted(d.glob("revision_*.md"), reverse=True) if d.is_dir() else []
        except OSError:
            files = []
        for p in files:
            text = read(p)
            if text and text.strip():
                return text
    flat = getattr(chapter, "file_path", "") or ""
    if flat:
        return read(project_dir / flat)
    return None


def text_of(project: Any, sub: str, chapter: Any) -> Optional[str]:
    """The part's text: in memory when it is there, else read from its file
    (for a saved project), never written back. ``None``: it has a file that
    could not be read. A part with no file and no text is empty ("")."""
    content = getattr(chapter, "content", "") or ""
    if content:
        return content
    project_dir = _project_dir(project)
    if project_dir is None or not _has_file(chapter):
        return ""
    return _read_disk(chapter, project_dir)


# ── A part's figures ───────────────────────────────────────────────────

CACHE_MAX = 4000              # figures of this many parts at most, on a machine with room
CACHE_FLOOR = 1000            # ... and on a small one (PC.4)
SHOWINGS, SHOWINGS_FLOOR = 20, 10   # figures so far shown this many times in a run
SMALL_CORES, SMALL_GB = 2, 8.0      # this many cores or fewer, or less memory: a small machine
_FIGURES: Dict[tuple, Any] = {}
_FIGURES_OF: List[Any] = [None]     # the project the figures are of
MEASURED = [0]                # parts measured (not found in the store): for tests


@dataclass(frozen=True)
class Sizing:
    showings: int             # how many times a run shows its figures so far
    cache: int                # how many parts' figures are kept at most


def sizing(cores: Optional[int] = None, memory_gb: Optional[float] = None) -> Sizing:
    """What a run may take on this machine (PC.4): ``cores`` and
    ``memory_gb`` default to the machine's (``os.cpu_count``,
    ``room.memory_gb``). A machine that cannot say is taken as small."""
    import os
    if cores is None:
        cores = os.cpu_count() or 0
    if memory_gb is None:
        from src.utils import room
        memory_gb = room.memory_gb()
    if cores <= SMALL_CORES or memory_gb < SMALL_GB:
        return Sizing(SHOWINGS_FLOOR, CACHE_FLOOR)
    return Sizing(SHOWINGS, CACHE_MAX)


_SIZED: List[Optional[Sizing]] = [None]


def _sized() -> Sizing:
    """This machine's ``sizing``, worked out once in a run."""
    if _SIZED[0] is None:
        _SIZED[0] = sizing()
    return _SIZED[0]


def fingerprint(text: str) -> str:
    return hashlib.blake2b((text or "").encode("utf-8", "surrogatepass"),
                           digest_size=16).hexdigest()


def _project_key(project: Any) -> tuple:
    return (id(project), getattr(project, "project_path", "") or "")


def forget() -> None:
    """Drop every part's figures (a project closed or another opened)."""
    _FIGURES.clear()
    _FIGURES_OF[0] = None


def measure_part(project: Any, sub: str, chapter: Any, text: Optional[str] = None) -> Any:
    """The part's ``Snapshot``, measured in its own subproject's kind;
    ``None`` when its file could not be read. ``text``: the live text
    (the part open in Write) in place of what is stored."""
    from src.ai import prose_snapshot
    from src.models import project_kind as pk
    if text is None:
        text = text_of(project, sub, chapter)
        if text is None:
            return None
    pkey = _project_key(project)
    if _FIGURES_OF[0] != pkey:                 # one project's figures at a time
        _FIGURES.clear()
        _FIGURES_OF[0] = pkey
    title = part_title(project, sub, chapter)
    with pk.as_manuscript(project, ms_scope(sub)):
        key = (sub, getattr(chapter, "id", ""), fingerprint(text), title,
               prose_snapshot.targets_key(project))
        hit = _FIGURES.get(key)
        if hit is not None:
            return hit
        snap = prose_snapshot.measure(project, text, title, ms_scope(sub), remember=False)
    MEASURED[0] += 1
    if len(_FIGURES) >= _sized().cache:
        _FIGURES.clear()
    _FIGURES[key] = snap
    return snap


# ── Put together ───────────────────────────────────────────────────────

_SUMMED = ("words", "stat_words", "sentences", "len_n", "len_sum", "len_sumsq",
           "syllables", "dialogue_words", "timed_words", "pause", "minutes")
_WEIGHTED = ("adverbs", "passive")


def _base(label_: str) -> str:
    """An article's row back to the measure it shows (F.15)."""
    from src.ai.prose_snapshot import FICTION_ROWS
    for base, shown in FICTION_ROWS.items():
        if shown == label_:
            return base
    return label_


def _value(base: str, c: Dict[str, Any]) -> Optional[float]:
    words, w = c.get("words", 0) or 0, c.get("stat_words", 0) or 0
    s = c.get("sentences", 0) or 0
    if base == "Sentence length":
        return w / s if s else 0.0
    if base == "Sentence variety":
        n, total, sq = c.get("len_n", 0), c.get("len_sum", 0), c.get("len_sumsq", 0)
        if n <= 1 or not total:
            return 0.0
        mean = total / n
        sd = math.sqrt(max(0.0, (sq - total * total / n) / (n - 1)))
        return min(100.0, sd / mean * 100 * 2)
    if base == "Dialogue":
        sw = c.get("_stat_part_words", words) or 0
        return (c.get("dialogue_words", 0.0) / sw * 100) if sw else 0.0
    if base in ("Adverbs", "Passive voice"):
        name = "adverbs" if base == "Adverbs" else "passive"
        return c.get(name)
    if base == "Readability":
        if not w or not s:
            return 0.0
        v = 206.835 - 1.015 * (w / s) - 84.6 * (c.get("syllables", 0) / w)
        return max(0.0, min(100.0, v))
    return None


def _shown(base: str, v: float) -> str:
    from src.ai.prose_snapshot import _fmt
    if base == "Sentence length":
        return f"{_fmt(v)} words"
    if base == "Sentence variety":
        return f"{v:.0f} of 100"
    if base == "Dialogue":
        return f"{v:.0f}%"
    if base in ("Adverbs", "Passive voice"):
        return f"{_fmt(v)} per 1,000 words"
    return f"{v:.0f}"


def combine(snapshots: List[Any]) -> Any:
    """One ``Snapshot`` for several parts (or several wholes: a combined
    snapshot carries its summed counts, so the project is put together from
    its subprojects' as from its parts'). ``None`` parts (could not be
    read) are left out. One part alone is itself."""
    from src.ai.prose_snapshot import MIN_WORDS, Row, Snapshot, _band
    from src.ui import change_words
    snaps = [s for s in snapshots if s is not None]
    if not snaps:
        return None
    if len(snaps) == 1:
        return snaps[0]
    counts: Dict[str, Any] = {"words": sum(s.words for s in snaps)}
    counted = [s for s in snaps if s.counts.get("sentences") is not None]
    for name in _SUMMED[1:]:
        have = [s.counts[name] for s in counted if name in s.counts]
        if have:
            counts[name] = sum(have)
    part_words = sum(s.counts.get("_stat_part_words", s.words) for s in counted)
    counts["_stat_part_words"] = part_words
    for name in _WEIGHTED:
        have = [(s.counts[name], s.counts.get("_stat_part_words", s.words))
                for s in counted if name in s.counts]
        wsum = sum(wt for _v, wt in have)
        if have and wsum:
            counts[name] = sum(v * wt for v, wt in have) / wsum
    if not all("minutes" in s.counts for s in snaps):
        counts.pop("minutes", None)
    kinds = {s.counts.get("kind", "") for s in snaps}
    counts["kind"] = kinds.pop() if len(kinds) == 1 else "mixed"
    bands: Dict[str, Any] = {}
    for s in snaps:
        for k, v in (s.counts.get("bands") or {}).items():
            bands.setdefault(k, v)
    counts["bands"] = bands
    # The rows every part has (across kinds, the shared ones), in the first's order.
    shapes = [s.counts.get("shape") for s in snaps if s.counts.get("shape")]
    common: List[tuple] = []
    if shapes:
        names = set.intersection(*[{lab for lab, _t, _s in sh} for sh in shapes])
        common = [row for row in shapes[0] if row[0] in names]
    counts["shape"] = common
    genres = {s.genre_label for s in snaps if s.genre_label}
    first = snaps[0]
    out = Snapshot(chapter_title=first.chapter_title, words=counts["words"],
                   genre_label=genres.pop() if len(genres) == 1 else "",
                   targets=list(first.targets))
    out.counts = counts
    for lab, target, source in common:
        base = _base(lab)
        if base == "Length":
            value = f"{counts['words']:,} words"
            if "minutes" in counts:
                from src.data.runtime import fmt_minutes
                value += f", {fmt_minutes(counts['minutes'])}"
            out.rows.append(Row("Length", value, "", "", change_words.ADDED_UP))
            continue
        v = _value(base, counts)
        if v is None or (base in ("Adverbs", "Passive voice") and not counted):
            continue
        band = bands.get(lab) if target else None
        verdict = _band(v, band[0], band[1]) if band else ""
        out.rows.append(Row(lab, _shown(base, v), target if band else "", verdict, source))
    if out.words < MIN_WORDS:
        out.rows = []
        out.note = first.note
    return out


# ── A whole, part by part ──────────────────────────────────────────────

@dataclass
class Result:
    """A scope's figures so far: ``snapshot`` the whole, ``parts`` each
    part's by (subproject key, chapter id), ``subs`` each subproject's (at
    the project), ``unread`` the parts that could not be read (key, id,
    title), ``done`` of ``total``; ``complete`` once every part is in."""
    scope: Scope
    total: int = 0
    done: int = 0
    snapshot: Any = None
    parts: Dict[Tuple[str, str], Any] = field(default_factory=dict)
    subs: Dict[str, Any] = field(default_factory=dict)
    unread: List[Tuple[str, str, str]] = field(default_factory=list)
    complete: bool = False

    def view(self) -> "Result":
        """A copy with the wholes put together (for the window's thread)."""
        by_sub: Dict[str, List[Any]] = {}
        for (k, _cid), snap in self.parts.items():
            by_sub.setdefault(k, []).append(snap)
        subs_ = {k: combine(v) for k, v in by_sub.items()}
        whole = combine(list(subs_.values()))
        return Result(self.scope, self.total, self.done, whole, dict(self.parts), subs_,
                      list(self.unread), self.complete)


def every(total: int, showings: Optional[int] = None) -> int:
    """How many parts are measured between two showings of the figures so
    far: about ``showings`` showings in a run (twenty, or ten on a small
    machine: ``sizing``)."""
    return max(1, total // (showings or _sized().showings))


def walk(project: Any, scope: Scope, *, live: Optional[Dict[str, str]] = None,
         first: Any = None,
         stopping: Callable[[], bool] = lambda: False,
         send: Optional[Callable[[Result], None]] = None) -> Optional[Result]:
    """Measure ``scope`` part by part: ``first`` first (a part, as
    (subproject key, chapter id), or every part of one subproject, as its
    key: PC.2 measures the scope shown before the rest), ``live`` texts (by chapter id) in place of stored ones; between
    parts ``stopping()`` is asked (``None`` is returned when it says yes),
    and every few parts ``send`` is given the figures so far."""
    todo = parts(project, scope)
    if isinstance(first, str):
        todo.sort(key=lambda kc: kc[0] != first)
    elif first is not None:
        todo.sort(key=lambda kc: (kc[0], getattr(kc[1], "id", "")) != tuple(first))
    live = dict(live or {})
    res = Result(scope, total=len(todo))
    step = every(len(todo))
    for i, (k, ch) in enumerate(todo):
        if stopping():
            return None
        cid = getattr(ch, "id", "")
        text = live[cid] if cid in live else text_of(project, k, ch)
        if text is None:
            res.unread.append((k, cid, part_title(project, k, ch)))
        else:
            res.parts[(k, cid)] = measure_part(project, k, ch, text)
        text = None                               # no part's text kept after its turn
        res.done = i + 1
        if send is not None and res.done < res.total and res.done % step == 0:
            send(res.view())
    if stopping():
        return None
    res.complete = True
    return res.view()


_RUN: List[Any] = [None]          # the one run at a time
_RUN_OF: List[Any] = [None]       # the project it measures


def stop() -> None:
    """Stop the run in progress, if any: its figures are not delivered."""
    task = _RUN[0]
    _RUN[0] = _RUN_OF[0] = None
    if task is not None:
        try:
            task.stop()
        except RuntimeError:
            pass


def running() -> bool:
    return _RUN[0] is not None


def let_go(project: Any) -> None:
    """``project`` is being opened (PC.4): a run of another project is
    stopped and that project's figures are dropped. The same project
    opened again keeps both."""
    if _RUN_OF[0] is not None and _RUN_OF[0] != _project_key(project):
        stop()
    if _FIGURES_OF[0] is not None and _FIGURES_OF[0] != _project_key(project):
        forget()


def run(project: Any, scope: Scope, on_part: Optional[Callable[[Result], None]],
        on_done: Callable[[Optional[Result]], None], *, owner: Any = None,
        live: Optional[Dict[str, str]] = None, first: Any = None,
        still: Optional[Callable[[], bool]] = None) -> Any:
    """``walk`` in the background; ``on_part`` with the figures so far,
    ``on_done`` with the whole (``None`` after an error). A new run stops
    this one; ``still()`` (the project and scope are still the ones asked
    for) is asked before anything is delivered. Returns the task."""
    from src.ui.background import run_background
    stop()
    still = still or (lambda: True)

    def work(task):
        return walk(project, scope, live=live, first=first,
                    stopping=lambda: task.stopping, send=task.send)

    def ours() -> bool:
        return _RUN[0] is task and still()

    def done(result, error):
        if not ours():
            return
        _RUN[0] = _RUN_OF[0] = None
        if error:
            print(f"[prose scope] {error}")
            result = None
        on_done(result)

    def part(result):
        if on_part is not None and ours():
            on_part(result)

    task = run_background(work, done, on_data=part, owner=owner, label="prose scope")
    _RUN[0] = task          # its results come through the window's loop, after this line
    _RUN_OF[0] = _project_key(project)
    return task

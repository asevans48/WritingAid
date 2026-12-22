"""Runtime and length targets by kind (piece F.3).

A script is judged in minutes, not words. For a **Video series** or a
**Podcast** the app shows minutes beside the words, at the writer's
speaking pace; for an **Editorial series** or **Journalism** it shows the
reading time beside the words. Each kind other than Novel can have a
target length for each chapter (video, episode, part, article) and for
each manuscript (series, season), shown beside the length. Like the
length a Novel sees beside what is typical (decision 1), a target is
**information, never a pass or a fail**: it never counts toward
readiness.

**A Novel sees none of this.** Every function here returns what the app
showed before for a Novel, character for character, and reads no file.

**What is counted** (F.0 §2). For the spoken kinds the minutes come from
the *spoken* words: heading lines (``## Cold open``), scene-break lines,
cues (``[B-ROLL: …]``, ``[MUSIC: …]``, ``[AD BREAK]``; VISUAL, B-ROLL,
MUSIC, SOUND, AD BREAK, NOTE, any case) and speaker labels at the start
of a paragraph (``HOST:``; a known name only: the project's characters,
or Host, Co-host, Guest, Narrator) are left out. A bracket followed by
``(`` is a link and stays. F.4 builds the speakers and cues themselves;
this module only leaves them out of the count. The word count beside the
minutes is the ordinary one, as before. Reading time counts every word.
A break given a length (G.6: ``[AD BREAK 60s]``) is shown beside the
minutes ("about 24 min + 2 min of breaks", ``break_part``); the spoken
minutes themselves are unchanged.

**The file** (F.0 §4): ``<project>.kind.json`` beside the project file
(``project_kind.kind_path``), written only through ``safe_store`` and only
when the writer first sets a pace or a target::

    {"format_version": 1,
     "pace": 160,
     "targets": {"minutes": {"chapter": [18, 25], "manuscript": [120, 200]},
                 "words": {"chapter": [800, 1200]}}}

* ``pace``: words a minute; absent means 150.
* ``targets``: per unit, so a Podcast's minutes and an article's words
  both survive a change of kind (nothing is lost, F.0 §5). ``chapter`` is
  the target for each chapter, ``manuscript`` for each manuscript (the
  main one and each novella). Either end may be ``null`` ("at least 18",
  "up to 25"). Absent: no target.
* Unknown keys (later pieces' ``series``, ``people``, …) are kept. A file
  from a newer version is read but never written; an unreadable one is
  set aside by ``safe_store``, never saved over.

No Qt.
"""

from __future__ import annotations

import os
import threading
from typing import Any, Dict, Iterable, Optional, Tuple

from src.data import safe_store
from src.models import project_kind as pk

FORMAT_VERSION = 1
PACE_KEY, TARGETS_KEY = "pace", "targets"
DEFAULT_PACE = 150            # words a minute, spoken (the brief's starting point)
READING_PACE = 230            # words a minute, read silently (F.0 §1)
PACE_RANGE = (60, 300)
CHAPTER, MANUSCRIPT = "chapter", "manuscript"
MINUTES, WORDS = "minutes", "words"
_lock = threading.RLock()
_cache: Dict[str, Tuple[int, Dict[str, Any]]] = {}


# ── Which kinds ────────────────────────────────────────────────────────

def unit(project: Any) -> str:
    """"minutes" for a kind timed in minutes (Video series, Podcast),
    "words" for the others (Novel included)."""
    kind = pk.kind_of(project)
    return MINUTES if pk.default_words(kind, "length")[0] == MINUTES else WORDS


def timed(project: Any) -> bool:
    """Shown in minutes at the speaking pace (Video series, Podcast)."""
    return project is not None and pk.kind_of(project) != pk.NOVEL and unit(project) == MINUTES


def read(project: Any) -> bool:
    """Shown in words with the reading time (Editorial series, Journalism)."""
    return project is not None and pk.kind_of(project) != pk.NOVEL and unit(project) == WORDS


def applies(project: Any) -> bool:
    """Anything here shows for this project (every kind but Novel)."""
    return project is not None and pk.kind_of(project) != pk.NOVEL


# ── The file ───────────────────────────────────────────────────────────

def load(project: Any) -> Dict[str, Any]:
    """``kind.json`` as stored (a copy; ``{}`` when there is none)."""
    path = pk.kind_path(project)
    key = str(path)
    with _lock:
        try:
            stamp = os.stat(path).st_mtime_ns
        except OSError:
            _cache.pop(key, None)
            return {}
        hit = _cache.get(key)
        if hit is not None and hit[0] == stamp:
            return _copy(hit[1])
        data = safe_store.load(path, {}, expect=dict) or {}
        _cache[key] = (stamp, data)
        return _copy(data)


def _copy(data: Dict[str, Any]) -> Dict[str, Any]:
    import copy
    return copy.deepcopy(data)


def _read_only(data: Dict[str, Any]) -> bool:
    try:
        return int(data.get("format_version", FORMAT_VERSION)) > FORMAT_VERSION
    except (TypeError, ValueError):
        return True


def _save(project: Any, data: Dict[str, Any]) -> bool:
    if _read_only(data):
        print("[runtime] kind.json is from a newer version of the app; not saving")
        return False
    data = {"format_version": data.get("format_version", FORMAT_VERSION),
            **{k: v for k, v in data.items() if k != "format_version"}}
    path = pk.kind_path(project)
    with _lock:
        _cache.pop(str(path), None)
        return safe_store.save(path, data, indent=1)


def _update(project: Any, change) -> bool:
    """Apply ``change(data)``; write only if something changed (and never
    create the file to store nothing)."""
    if project is None:
        return False
    before = load(project)
    data = _copy(before)
    change(data)
    if data == before:
        return False
    if not before and not {k: v for k, v in data.items() if k != "format_version"}:
        return False
    return _save(project, data)


# ── Pace ───────────────────────────────────────────────────────────────

def pace(project: Any) -> int:
    """Words a minute: the writer's speaking pace for a timed kind, the
    reading pace otherwise."""
    if not timed(project):
        return READING_PACE
    v = load(project).get(PACE_KEY)
    if isinstance(v, (int, float)) and not isinstance(v, bool) and PACE_RANGE[0] <= v <= PACE_RANGE[1]:
        return int(v)
    return DEFAULT_PACE


def set_pace(project: Any, wpm: int) -> bool:
    """Store the speaking pace (back to 150 removes it)."""
    wpm = int(max(PACE_RANGE[0], min(PACE_RANGE[1], int(wpm))))

    def change(data):
        if wpm == DEFAULT_PACE:
            data.pop(PACE_KEY, None)
        else:
            data[PACE_KEY] = wpm
    return _update(project, change)


# ── Targets ────────────────────────────────────────────────────────────

Target = Tuple[Optional[int], Optional[int]]


def _clean(v: Any) -> Optional[int]:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
        return None
    return int(v)


def target(project: Any, what: str) -> Optional[Target]:
    """(low, high) for each chapter (``what="chapter"``) or each manuscript
    ("manuscript"), in the project's unit; None when not set (and always
    for a Novel)."""
    if not applies(project):
        return None
    t = load(project).get(TARGETS_KEY)
    entry = t.get(unit(project), {}) if isinstance(t, dict) else {}
    pair = entry.get(what) if isinstance(entry, dict) else None
    if not isinstance(pair, (list, tuple)) or len(pair) != 2:
        return None
    low, high = _clean(pair[0]), _clean(pair[1])
    if low is None and high is None:
        return None
    if low is not None and high is not None and low > high:
        low, high = high, low
    return low, high


def set_target(project: Any, what: str, low: Optional[int], high: Optional[int]) -> bool:
    """Store a target in the project's unit (both ends empty removes it;
    the other unit's targets are kept)."""
    low, high = _clean(low), _clean(high)
    u = unit(project)

    def change(data):
        t = data.get(TARGETS_KEY)
        t = dict(t) if isinstance(t, dict) else {}
        entry = t.get(u)
        entry = dict(entry) if isinstance(entry, dict) else {}
        if low is None and high is None:
            entry.pop(what, None)
        else:
            entry[what] = [low, high]
        if entry:
            t[u] = entry
        else:
            t.pop(u, None)
        if t:
            data[TARGETS_KEY] = t
        else:
            data.pop(TARGETS_KEY, None)
    return _update(project, change)


def reset(project: Any) -> bool:
    """Pace and this unit's targets back to none (the other unit's kept)."""
    u = unit(project)

    def change(data):
        if timed(project):
            data.pop(PACE_KEY, None)
        t = data.get(TARGETS_KEY)
        if isinstance(t, dict):
            t = dict(t)
            t.pop(u, None)
            if t:
                data[TARGETS_KEY] = t
            else:
                data.pop(TARGETS_KEY, None)
    return _update(project, change)


def fingerprint(project: Any) -> str:
    """What the length checks' results depend on beyond the text: "" for a
    Novel, so a Novel's cached results keep their keys."""
    if not applies(project):
        return ""
    return (f"|runtime={unit(project)}:{pace(project)}:"
            f"{target(project, CHAPTER)}:{target(project, MANUSCRIPT)}")


# ── What is spoken ─────────────────────────────────────────────────────

# The marks live in ``script_marks`` (F.4), the one parser, so the minutes,
# Read Aloud and the checks agree. The old names stay for callers.
from src.data import script_marks as _sm

CUE_KINDS = _sm.CUE_KINDS
_CUE = _sm.CUE_RE
_HEADING = _sm.HEADING_RE
SPEAKER_WORDS = _sm.SPEAKER_WORDS


def spoken_text(project: Any, text: str) -> str:
    """``text`` with what is not spoken left out: headings, scene breaks,
    cues and speaker labels (F.0 §2)."""
    return _sm.spoken_text(project, text)


def spoken_words(project: Any, text: str) -> int:
    return len(spoken_text(project, text).split())


def timed_words(project: Any, text: str) -> int:
    """The words the time is worked out from: spoken words for a timed
    kind, every word for the others."""
    return spoken_words(project, text) if timed(project) else len((text or "").split())


# ── Minutes ────────────────────────────────────────────────────────────

def minutes(project: Any, words: int, at: int = 0) -> float:
    """``at``: the pace, from a caller that read it for many lines (E.11)."""
    return max(0, words) / float(at or pace(project) or DEFAULT_PACE)


def seconds(project: Any, words: int, at: int = 0) -> int:
    """The time ``words`` take at the pace, rounded to the second (F.11's
    timestamps)."""
    return int(round(minutes(project, words, at) * 60))


def fmt_minutes(m: float) -> str:
    """"about 12 min", "under 1 min", "about 1 h 5 min"."""
    if m <= 0:
        return "0 min"
    if m < 1:
        return "under 1 min"
    whole = int(round(m))
    if whole < 60:
        return f"about {whole} min"
    h, mm = divmod(whole, 60)
    return f"about {h} h" + (f" {mm} min" if mm else "")


def _words(n: int) -> str:
    return f"{n:,} word" + ("" if n == 1 else "s")


def shown_words(project: Any, words: int, timed_count: Optional[int] = None) -> int:
    """The word count a screen shows: for a Video series or a Podcast the
    spoken words (cues, speaker labels and headings are not counted, F.4),
    for every other kind ``words`` as before. The stored count is never
    changed."""
    if timed_count is not None and timed(project):
        return timed_count
    return words


def _num(v: int) -> str:
    return f"{v:,}"


def fmt_target(project: Any, t: Optional[Target], *, unit_word: bool = True) -> str:
    """"18–25 min", "at least 800 words", "up to 25 min"."""
    if not t:
        return ""
    low, high = t
    tail = (" min" if unit(project) == MINUTES else " words") if unit_word else ""
    if low is not None and high is not None:
        return f"{_num(low)}–{_num(high)}{tail}" if low != high else f"{_num(low)}{tail}"
    if low is not None:
        return f"at least {_num(low)}{tail}"
    return f"up to {_num(high)}{tail}"


def measure(project: Any, words: int, timed_count: Optional[int] = None,
            pause: int = 0) -> float:
    """The length in the project's unit: minutes (from the spoken words, and
    ``pause``: the timed breaks' seconds, G.19) or words."""
    if unit(project) == MINUTES:
        return minutes(project, words if timed_count is None else timed_count) + \
            max(0, pause) / 60.0
    return float(words)


def beside(project: Any, value: float, t: Optional[Target]) -> str:
    """"within your target", "6 min short of your target", "200 words over
    your target" (information only)."""
    if not t:
        return ""
    low, high = t
    is_min = unit(project) == MINUTES
    shown = round(value) if is_min else int(value)

    def amount(d: float) -> str:
        d = max(1, int(round(d)))
        return f"{_num(d)} min" if is_min else f"{_num(d)} words"
    if low is not None and shown < low:
        return f"{amount(low - shown)} short of your target"
    if high is not None and shown > high:
        return f"{amount(shown - high)} over your target"
    return "within your target"


def time_part(project: Any, words: int, timed_count: Optional[int] = None) -> str:
    """"about 12 min" (spoken) or "about 4 min to read"."""
    w = words if timed_count is None else timed_count
    m = fmt_minutes(minutes(project, w))
    return m if timed(project) else f"{m} to read"


def break_seconds(project: Any, text: Optional[str]) -> int:
    """G.6: the lengths of the script's breaks (``[AD BREAK 60s]``), in
    seconds; 0 for a kind not timed in minutes, or breaks with no length."""
    if not text or not timed(project):
        return 0
    return _sm.break_seconds(project, text)


def break_part(project: Any, text: Optional[str]) -> str:
    """G.6: " + 2 min of breaks" after the minutes, when a break in
    ``text`` has a length; "" otherwise (every script from before)."""
    return pause_part(break_seconds(project, text))


def pause_part(seconds: int) -> str:
    """" + 2 min of breaks" for ``seconds`` of timed breaks; "" for none."""
    return f" + {_sm.fmt_length(seconds)} of breaks" if seconds and seconds > 0 else ""


# ── Lines the screens show ─────────────────────────────────────────────

def words_label(project: Any, words: int, text: Optional[str] = None) -> str:
    """The Write screen's bottom bar for one chapter. A Novel: exactly
    "Words: N", as before."""
    if not applies(project):
        return f"Words: {words}"
    parts = [f"Words: {words}", time_part(project, words,
                                          timed_words(project, text) if text is not None else None)
             + break_part(project, text)]
    t = target(project, CHAPTER)
    if t:
        parts.append(f"target {fmt_target(project, t)}")
    return " · ".join(parts)


def chapter_timed_words(project: Any, chapters: Iterable[Any],
                        live: Optional[Dict[str, str]] = None) -> Tuple[int, int]:
    """(words, timed words) over ``chapters``: their stored text (or
    ``live`` text for the open one); a chapter whose text is not loaded
    counts its stored word count for both."""
    live = live or {}
    words = timed = 0
    for ch in chapters:
        cid = getattr(ch, "id", None)
        text = live.get(cid) if cid in live else (getattr(ch, "content", "") or "")
        if text:
            n = len(text.split())
            words += n
            timed += timed_words(project, text)
        else:
            n = int(getattr(ch, "word_count", 0) or 0)
            words += n
            timed += n
    return words, timed


def total_label(project: Any, total: int, chapters: Iterable[Any] = (),
                live: Optional[Dict[str, str]] = None) -> str:
    """The Write screen's "Total:" for the manuscript. A Novel: exactly
    "Total: N", as before."""
    if not applies(project):
        return f"Total: {total:,}"
    _w, tw = chapter_timed_words(project, chapters, live)
    # The manuscript's target is left to the Critique and the Publishing tab:
    # the bar is narrow, and this label does not give up its width, so the
    # reading kinds' "to read" is left to the open part's line (F.15: it
    # needed 553 px of a 540 px tiled window at 150%).
    return f"Total: {shown_words(project, total, tw):,} · {fmt_minutes(minutes(project, tw))}"


def header_unit(project: Any, check: str) -> str:
    """F.15: " (min)" after the scorecard's length columns for a timed kind,
    whose cells are bare minutes ("" for anything else, a Novel too)."""
    return " (min)" if check in ("chapter_length", "manuscript_length") and project is not None \
        and timed(project) else ""


def tree_part(project: Any, chapters: Iterable[Any]) -> str:
    """", about 1 h 3 min" for the tree's hover on a manuscript ("" for a
    Novel)."""
    if not applies(project):
        return ""
    words, tw = chapter_timed_words(project, chapters)
    return ", " + time_part(project, words, tw)


def _how(project: Any) -> str:
    if timed(project):
        return f"at {pace(project)} words a minute"
    return f"at {READING_PACE} words a minute"


def _unset_hint(project: Any) -> str:
    return "No target set (Revise ▸ Prose Profile ▸ Length)."


def chapter_note(project: Any, words: int, timed_count: int,
                 pause: int = 0) -> Tuple[float, str]:
    """(measure, message) for the Chapter length check of a kind other
    than Novel: the length beside the writer's target, no novel figure.
    ``pause``: the timed breaks' seconds (G.19: counted, as Write's bar and
    the package count them)."""
    pause = pause if timed(project) else 0
    m = measure(project, words, timed_count, pause)
    t = target(project, CHAPTER)
    head = (f"{_words(shown_words(project, words, timed_count))}, "
            f"{time_part(project, words, timed_count)}{pause_part(pause)} ({_how(project)})")
    if t:
        return m, (f"{head}: {beside(project, m, t)} of {fmt_target(project, t)} for each "
                   f"{pk.word(project, 'chapter')}. Information only.")
    return m, f"{head}. {_unset_hint(project)}"


def manuscript_note(project: Any, words: int, timed_count: int,
                    pause: int = 0) -> Tuple[float, str]:
    """(measure, message) for the Manuscript length check and the
    Publishing tab of a kind other than Novel (``pause``: as chapter_note's)."""
    pause = pause if timed(project) else 0
    m = measure(project, words, timed_count, pause)
    t = target(project, MANUSCRIPT)
    head = (f"{_words(shown_words(project, words, timed_count))}, "
            f"{time_part(project, words, timed_count)}{pause_part(pause)} ({_how(project)})")
    if t:
        return m, (f"{head}: {beside(project, m, t)} of {fmt_target(project, t)} for each "
                   f"{pk.word(project, 'manuscript')}. Information only.")
    return m, f"{head}. {_unset_hint(project)}"


def length_note(project: Any, scope: Optional[str], goal: Any = None) -> str:
    """The Publishing tab's line under each manuscript: the goal's note for
    a Novel (as before), the length beside the writer's target otherwise."""
    if goal is None:
        from src.data.publishing_goal import publishing_goal
        goal = publishing_goal(project, scope)
    with pk.as_manuscript(project, scope):      # J.2: that manuscript's kind, not the open one's
        return _length_note(project, scope, goal)


def _length_note(project: Any, scope: Optional[str], goal: Any) -> str:
    if not applies(project):
        return goal.length_note
    chapters = []
    try:
        for s, ms in project.iter_manuscripts():
            if s == scope:
                chapters = list(ms.chapters)
    except Exception:
        chapters = []
    words, tw = chapter_timed_words(project, chapters)
    pause = sum(break_seconds(project, getattr(c, "content", "") or "") for c in chapters)
    return manuscript_note(project, words, tw, pause)[1]


def summary(project: Any) -> str:
    """The Prose Profile's Length line: "Pace 150 words a minute · Each
    episode 18–25 min · Each season: no target"."""
    if not applies(project):
        return ""
    first = (f"Pace {pace(project)} words a minute" if timed(project)
             else f"Reading time at {READING_PACE} words a minute")
    parts = [first]
    for what, key in ((CHAPTER, "chapter"), (MANUSCRIPT, "manuscript")):
        t = target(project, what)
        parts.append(f"Each {pk.word(project, key)} "
                     + (fmt_target(project, t) if t else "no target"))
    return " · ".join(parts)


def project_line(project: Any) -> str:
    """The whole project: "This show: 4 episodes, 5,210 words, about 35 min
    (Night Shift about 30 min · The Fall under 1 min)". In a project whose
    manuscripts have kinds of their own (G.1), the manuscripts of the open
    one's kind."""
    if not applies(project):
        return ""
    rows = []
    n = words = tw = 0
    kind, mixed = pk.kind_of(project), pk.mixed(project)
    try:
        for scope, ms in project.iter_manuscripts():
            if mixed and pk.kind_of(project, scope) != kind:
                continue
            w, t = chapter_timed_words(project, ms.chapters)
            n += len(ms.chapters)
            words += w
            tw += t
            name = (getattr(ms, "title", "") or pk.word(project, "main manuscript", capital=True)) \
                if scope is None else project.scope_label(scope)
            rows.append(f"{name} {fmt_minutes(minutes(project, t))}")
    except Exception:
        return ""
    count = f"{n} {pk.word(project, 'chapter', plural=n != 1)}"
    line = (f"This {pk.word(project, 'book')}: {count}, {_words(shown_words(project, words, tw))}, "
            f"{time_part(project, words, tw)}")
    if len(rows) > 1:
        line += " (" + " · ".join(rows) + ")"
    return line + "."


def chapter_part(project: Any, chapters: Iterable[Any], chapter_id: str) -> str:
    """"\\n1,840 words, about 12 min" for the tree's hover on a chapter ("" for
    a Novel)."""
    if not applies(project):
        return ""
    ch = next((c for c in chapters if getattr(c, "id", None) == chapter_id), None)
    if ch is None:
        return ""
    words, tw = chapter_timed_words(project, [ch])
    return (f"\n{_words(shown_words(project, words, tw))}, {time_part(project, words, tw)}"
            f"{break_part(project, getattr(ch, 'content', '') or '')}")


def tree_words(project: Any, chapters: Iterable[Any], words: int) -> int:
    """The words the tree's hover on a manuscript shows: ``words`` (the
    stored counts, as before) for every kind but Video series and Podcast,
    whose hover counts the spoken words (F.4)."""
    if not timed(project):
        return words
    return chapter_timed_words(project, chapters)[1]

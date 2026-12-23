"""The book's own spelling (piece P.5): British and older forms that are
not misspellings.

The spell checker's dictionary is American, and "Accept British spellings"
(Settings → Writing Analysis, ``spelling_varieties``) is one switch for every
project. So a book written the British way had every "colour" and
"splendour" marked as a misspelling unless the writer found that switch.

**What a project gets** (``mode``):

* ``"british"``: the writer chose British spellings for this book (or the
  Settings switch is on): a British form of a known word is never flagged.
* ``"auto"`` (a project created after this change, and the benchmark): a
  British form is accepted when the chapter leans British (more distinct
  British forms than American ones, ``leans_british``), and an older verb
  form of a known verb (bloweth, goeth, sitteth) is accepted unless a
  common word is one letter away. A stray "colour" in an American chapter
  is still flagged.
* ``"american"``: today's behaviour, unchanged. Every project that
  existed before this change keeps it until the writer chooses (rule 11:
  defaults don't flip). The Critique says once, on one day, when such a
  book spells the British way, and offers the choice (``note_once``).

The choice and the "told" day are kept in the project's readiness file
(``readiness_state``) under ``"spelling"``; every other key is left alone.

**Worked out once for each check (SP.20).** The editor asks ``mode`` for
every word the dictionary does not know, and each asking looked at two files
on disk: the results file's time and the project file's. A check of the
flags in one go (one paragraph, the first screenful of a chapter, one turn of
the rest: ``one_check``) now works it out once for each project, on its own
thread. What can change the answer in this process is still seen at once,
inside a check too: the Settings switch and the setting for the session (read
each time, as before), a write of the results file by this process
(``read_cache.written``), another project, or its path or date. A change made
on disk by another program is seen at the next check, as it was at the next
word. Outside a check, each asking looks at the files as before.
No Qt.
"""

from __future__ import annotations

import re
import threading
from collections import Counter
from contextlib import contextmanager
from datetime import date
from typing import Any, Callable, Dict, Iterable, Iterator, Optional

from src.utils import spelling_varieties as sv

KEY = "spelling"
MODES = ("british", "american", "auto")
# Raised when the rules here change, so cached readiness results are recomputed.
RULES_VERSION = 1
# The note in the Critique needs this many different British words in the book.
NOTE_MIN_WORDS = 3

_override: Dict[str, Optional[str]] = {"mode": None}
_cache: Dict[str, Any] = {"stored": {}, "lean": {}}
_checks = threading.local()     # SP.20: each thread's check under way, and its answers

# American spellings whose British twins are clearly different. -ize is
# left out: British (Oxford) spelling uses it too.
_AMERICAN_RX = re.compile(
    r"(?:colo|favo|hono|neighbo|labo|harbo|humo|behavio|rumo|flavo|vapo|parlo|splendo|"
    r"odo|armo|savio|endeavo|clamo|cando|valo|vigo|rigo|ardo|fervo|glamo)r"
    r"(?:s|ed|ing|ite|ites|able|ably|ful|fully|less|hood|hoods|ly|y|er|ers)?"
    r"|(?:cent|theat|somb|calib|fib|lust|meag|spect|sab)er(?:s|ed)?"
    r"|travel(?:ed|ing|er|ers)|cancel(?:ed|ing)|marvelous(?:ly)?|jewelry|gray(?:er|est|ish)?"
    r"|plow(?:s|ed|ing)?|mold(?:s|ed|ing|y)?|smolder(?:s|ed|ing)?|catalog(?:s|ed)?"
    r"|skillful(?:ly)?|willful(?:ly)?|pajamas|aluminum|cozy|mustache|maneuver(?:s|ed|ing)?"
    r"|defense|offense|pretense|analyz(?:e|es|ed|ing)|paralyz(?:e|es|ed|ing)|mom|moms"
    r"|airplane(?:s)?|program(?:s|med|ming)?")
_WORD_RX = re.compile(r"[a-z]+")


def set_for_session(mode: Optional[str]) -> None:
    """Use ``mode`` for every project, without storing it (tests and the
    benchmark scripts); None goes back to each project's own."""
    _override["mode"] = mode if mode in MODES else None
    _cache["lean"].clear()


def _stored(project: Any) -> Dict[str, Any]:
    """The project's ``"spelling"`` entry (cached until the file changes)."""
    if project is None:
        return {}
    try:
        from src.data import readiness_state as rs
        path = rs.read_path(project)
        stamp = f"{path}:{path.stat().st_mtime_ns}" if path.exists() else f"{path}:-"
        hit = _cache["stored"].get(stamp)
        if hit is None:
            entry = rs.view(project).get(KEY) if path.exists() else None
            hit = dict(entry) if isinstance(entry, dict) else {}
            if len(_cache["stored"]) > 50:
                _cache["stored"].clear()
            _cache["stored"][stamp] = hit
        return hit
    except Exception:
        return {}


@contextmanager
def one_check() -> Iterator[None]:
    """One check of the flags, done in one go: while it lasts, ``mode`` looks
    at each project's files once (SP.20, the module note). Checks inside it
    share its answers; on its own thread only."""
    depth = getattr(_checks, "depth", 0)
    if not depth:
        _checks.answers = {}
    _checks.depth = depth + 1
    try:
        yield
    finally:
        _checks.depth = depth
        if not depth:
            _checks.answers = {}


def _written() -> int:
    from src.data import read_cache
    return read_cache.written()


def mode(project: Any) -> str:
    """"british", "auto" or "american" for this project (see the module note)."""
    if sv.current()["british"]:
        return "british"
    if _override["mode"]:
        return _override["mode"]
    if project is None or not getattr(_checks, "depth", 0):
        return _from_files(project)
    made_from = (getattr(project, "project_path", None), getattr(project, "created_at", None),
                 _written())
    held = _checks.answers.get(id(project))
    if held is not None and held[0] is project and held[1] == made_from:
        return held[2]
    answer = _from_files(project)
    _checks.answers[id(project)] = (project, made_from, answer)
    return answer


def _from_files(project: Any) -> str:
    """``mode`` from the results file and the project file, looked at now."""
    chosen = _stored(project).get("variety")
    if chosen in ("british", "american"):
        return chosen
    if project is None:
        return "american"
    from src.data.check_switches import is_new_project
    return "auto" if is_new_project(project) else "american"


def signature(project: Any) -> str:
    """For cached results: changes when what is accepted changes."""
    return f"spelling-auto={RULES_VERSION}:{mode(project)}"


def british_words(text: str, is_known: Callable[[str], bool]) -> Counter:
    """British forms in ``text`` that the base dictionary doesn't know, counted."""
    counts = Counter(_WORD_RX.findall(text.lower()))
    return Counter({w: n for w, n in counts.items()
                    if not is_known(w) and sv.british_form(w, is_known)})


def american_words(text: str) -> Counter:
    counts = Counter(_WORD_RX.findall(text.lower()))
    return Counter({w: n for w, n in counts.items() if _AMERICAN_RX.fullmatch(w)})


def leans_british(text: str, is_known: Callable[[str], bool]) -> bool:
    """More distinct British forms than American ones (at least one)."""
    key = (len(text), hash(text))
    hit = _cache["lean"].get(key)
    if hit is None:
        british = len(british_words(text, is_known))
        hit = british > 0 and british > len(american_words(text))
        if len(_cache["lean"]) > 200:
            _cache["lean"].clear()
        _cache["lean"][key] = hit
    return hit


def accepts(word: str, text: str, spell: Any, project: Any) -> bool:
    """Whether the editor may leave this unknown word unflagged as the
    book's own spelling. ``spell``: a ``SpellChecker``."""
    m = mode(project)
    if m == "american" or spell is None:
        return False
    lower = word.lower().replace("’", "'")
    known = spell._base_known
    if m == "british":
        return sv.british_form(lower, known)
    if sv.archaic_form(lower, known, getattr(spell, "near_common_word", None)):
        return True
    return sv.british_form(lower, known) and leans_british(text, known)


# ── Told once, for a book that existed before (the Critique) ──────────

def _today() -> str:
    return date.today().isoformat()


def note_once(project: Any, texts: Iterable[str], spell: Any) -> Optional[Dict[str, Any]]:
    """For a project that keeps American-only spelling (it existed before
    this change and the writer hasn't chosen), when the book spells the
    British way: {"words": [...], "count": n}, shown on the day it is
    first said and never after. Records that day. None otherwise."""
    if project is None or spell is None or mode(project) != "american":
        return None
    entry = _stored(project)
    if entry.get("variety") or (entry.get("told") and entry.get("told") != _today()):
        return None
    text = "\n".join(t for t in texts if t)
    known = spell._base_known
    british = british_words(text, known)
    if len(british) < NOTE_MIN_WORDS or len(british) <= len(american_words(text)):
        return None
    if not entry.get("told"):
        _write(project, {"told": _today()})
    return {"words": [w for w, _ in british.most_common(3)],
            "count": sum(british.values())}


def choose(project: Any, variety: str) -> bool:
    """The writer's answer: "british" or "american", for this book only."""
    if project is None or variety not in ("british", "american"):
        return False
    return _write(project, {"variety": variety, "chosen": _today()})


def _write(project: Any, fields: Dict[str, Any]) -> bool:
    try:
        from src.data import readiness_state as rs

        def change(data):
            entry = data.get(KEY)
            if not isinstance(entry, dict):
                entry = data[KEY] = {}
            entry.update(fields)
        ok = rs.update(project, change)
        _cache["stored"].clear()
        if getattr(_checks, "depth", 0):
            _checks.answers = {}             # this thread's check: the next word sees it
        return bool(ok)
    except Exception as e:
        print(f"[spelling] not saved: {e}")
        return False

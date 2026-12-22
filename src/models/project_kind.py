"""A project's kind and the words it uses on screen (piece F.1).

A project is a **Novel** (novels and novellas, as before, and every project
made before phase F), a **Video series**, a **Podcast**, an **Editorial
series** or **Journalism** (decision 18, F.0). The shape is the same for
every kind: a main manuscript, novellas and chapters. The kind changes the
words on screen; later pieces (F.2 onward) add checks, goals and exports.

Where it is stored (F.0 §4). Three keys at the top of the project file,
which ``WriterProject`` keeps as unknown fields (``extra="allow"``), so an
older app keeps them and ignores them. Each is written **only when it
differs from a Novel**, so a Novel project's file never changes:

* ``project_kind``: ``"podcast"`` and the like; absent means Novel.
  Choosing Novel removes it (``"novel"`` is never written).
* ``project_words``: the words the writer renamed, per kind,
  ``{"podcast": {"chapter": {"one": "Show", "many": "Shows"}}}``.
* ``true_story``: ``true`` when ticked; absent means not.

How screens get the words. ``say(project, text)`` takes the text a screen
shows today and returns it with the kind's words. For a Novel with no
renamed words it returns the text unchanged, character for character, so
a Novel screen cannot change. ``word(project, "chapter")`` and
``kind_of(project)`` cover text built from parts. Stored names (chapter
folders, ``Subproject.kind``, check names) are never passed to ``say``.

A kind for each manuscript (piece G.1). The project's kind stays and is
what a manuscript uses until it is given one of its own. A manuscript's own
kind is kept in ``<project>.kind.json`` under ``"manuscript_kinds"``, by
manuscript id (the main manuscript under ``"main"``), written only when it
differs from the project's; "Same as the project" removes it (a saved
project only: an unsaved one has no file of its own yet). **One
lookup answers for all of it:** ``kind_of(project)`` is the kind of the
project's open manuscript (``active_subproject_id``), and
``kind_of(project, manuscript)`` of the one named (``None``: the main
manuscript; ``PROJECT``: the project's own kind). Code that draws or works
on a manuscript that is not the open one runs inside
``with as_manuscript(project, manuscript):``, where the plain lookup
answers for that manuscript (in this thread only). Nothing else reads the
stored key. Settings kept per kind (renamed words, pace and targets by
unit) are shared by every manuscript of that kind; the check switches are
the project's for its own kind and kept per kind for a manuscript of
another kind (``check_switches.for_kind``). "A true story" stays the
project's tick; a manuscript of a kind that is always true is true.
``Subproject.kind`` ("novella") is a different, stored thing.

No Qt here.
"""

from __future__ import annotations

import os
import re
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

KIND_KEY, WORDS_KEY, TRUE_KEY = "project_kind", "project_words", "true_story"
NOVEL = "novel"
# G.1: a manuscript's own kind, in ``kind.json``: {"main": "podcast", "<id>": …}.
MANUSCRIPT_KINDS_KEY, MAIN = "manuscript_kinds", "main"


class _Which:
    def __init__(self, name: str):
        self._name = name

    def __repr__(self) -> str:
        return self._name


ACTIVE = _Which("ACTIVE")       # the open manuscript (or ``as_manuscript``'s)
PROJECT = _Which("PROJECT")     # the project's own kind, whatever is open

# The words ``say`` swaps, longest first (F.0 §1). "words" after a count is
# left to F.3, which turns it into minutes where the kind counts minutes.
SWAPPED = ("main manuscript", "manuscript", "chapter", "novella", "book")

# What each kind calls things (F.0 §1, answered 26 Nov 2026). The first five
# are swapped by ``say`` and can be renamed per project; the rest are read
# by later pieces through ``word``.
KINDS: Dict[str, Dict[str, Any]] = {
    "novel": {
        "label": "Novel",
        "about": "Novels and novellas, as before.",
        "words": {"chapter": ("Chapter", "Chapters"), "novella": ("Novella", "Novellas"),
                  "main manuscript": ("Main manuscript", "Main manuscripts"),
                  "manuscript": ("Manuscript", "Manuscripts"), "book": ("Book", "Books"),
                  "section": ("Section", "Sections"), "length": ("words", "words"),
                  "audience": ("reader", "readers"),
                  "characters": ("Characters", "Characters"),
                  "plot events": ("Plot events", "Plot events"),
                  # Z.11: read through ``word`` (Z.11b puts it on screen);
                  # every kind but Academic writing reads it from here.
                  "source": ("Source", "Sources")},
    },
    "video_series": {
        "label": "Video series",
        "about": "One script per video, timed in minutes, with speakers and cues.",
        "words": {"chapter": ("Video", "Videos"), "novella": ("Series", "Series"),
                  "main manuscript": ("Main channel", "Main channels"),
                  "manuscript": ("Series", "Series"), "book": ("Series", "Series"),
                  "section": ("Section", "Sections"), "length": ("minutes", "minutes"),
                  "audience": ("viewer", "viewers")},
    },
    "podcast": {
        "label": "Podcast",
        "about": "One script per episode, timed in minutes, with speakers and cues.",
        "words": {"chapter": ("Episode", "Episodes"), "novella": ("Season", "Seasons"),
                  "main manuscript": ("Main feed", "Main feeds"),
                  "manuscript": ("Season", "Seasons"), "book": ("Show", "Shows"),
                  "section": ("Segment", "Segments"), "length": ("minutes", "minutes"),
                  "audience": ("listener", "listeners")},
    },
    "editorial_series": {
        "label": "Editorial series",
        "about": "Columns or essays in parts, counted in words, with sources.",
        "words": {"chapter": ("Part", "Parts"), "novella": ("Series", "Series"),
                  "main manuscript": ("Main column", "Main columns"),
                  "manuscript": ("Series", "Series"), "book": ("Series", "Series"),
                  "section": ("Section", "Sections"), "length": ("words", "words")},
    },
    "journalism": {
        "label": "Journalism",
        "about": "Articles, alone or in a series, counted in words, with sources.",
        "words": {"chapter": ("Article", "Articles"), "novella": ("Series", "Series"),
                  "main manuscript": ("Main collection", "Main collections"),
                  "manuscript": ("Series", "Series"), "book": ("Collection", "Collections"),
                  "section": ("Section", "Sections"), "length": ("words", "words")},
    },
    # Z.11: the sixth kind. Nonfiction (``ALWAYS_TRUE``), with Journalism's
    # sources, links and claims; a thesis writer renames Section and Paper.
    "academic": {
        "label": "Academic writing",
        "about": "Papers, essays and theses in sections, counted in words, with references.",
        "words": {"chapter": ("Section", "Sections"), "novella": ("Paper", "Papers"),
                  "main manuscript": ("Main paper", "Main papers"),
                  "manuscript": ("Paper", "Papers"), "book": ("Collection", "Collections"),
                  "section": ("Subsection", "Subsections"), "length": ("words", "words"),
                  "source": ("Reference", "References")},
    },
}
ORDER = ("novel", "video_series", "podcast", "editorial_series", "journalism", "academic")
# Always a true story (no tick shown); the tick is offered for the others.
ALWAYS_TRUE = ("editorial_series", "journalism", "academic")
TRUE_STORY_WORDS = {"characters": ("People", "People"),
                    "plot events": ("Timeline", "Timeline")}
# The one-line note a model is given for each kind (F.0 §1). Novel: none,
# so a Novel project's prompts stay the same, byte for byte.
PROMPT_LINES = {
    "video_series": "This project is a video series. Each 'chapter' below is one "
                    "video's script, written to be watched and heard.",
    "podcast": "This project is a podcast. Each 'chapter' below is one episode's "
               "script, written to be heard.",
    "editorial_series": "This project is an editorial series. Each 'chapter' below is "
                        "one part (a column or essay). It is nonfiction.",
    "journalism": "This project is journalism. Each 'chapter' below is one article. "
                  "It is nonfiction.",
    "academic": "This project is academic writing. Each 'chapter' below is one section of "
                "a paper. It is nonfiction: it argues from evidence and cites its sources.",
}
TRUE_STORY_LINE = "It tells a true story: the people and events in it are real."

# Which checks each kind starts with switched off (F.0 §3, piece F.2). Only
# starting switches: the writer can turn every check on or off per project
# (``src/data/kind_checks.py`` keeps that; no check's own code reads this).
# A Novel starts with nothing off, exactly as before.
#
# * ``readiness``: the Critique's readiness checks (``@check`` names).
# * ``style``: ✓ Checks ▾ › Style checks kinds (``style_checks.KINDS``).
# * ``style_on``: style kinds the kind starts with ticked beyond the usual
#   ones (F.5's ear checks for Video series and Podcast; none for a Novel).
# * ``reports``: the Critique's report tick boxes (``ReportType`` values).
# * ``genre_figures``: whether the genre's figures from published novels
#   (P.3, ``genre_baseline``) set the thresholds; off, the fixed figures are
#   used, since a comparison with novels means nothing for a script or an
#   article.
#
# Video series and Podcast are told stories: the story checks stay. Pacing
# for the genre steps back until F.6 measures pacing in minutes. Editorial
# series and Journalism: the fiction-only checks start off. The length
# checks stay on for every kind (information only; F.3 turns them into
# minutes and targets).
_FICTION_ONLY = frozenset({
    "pacing", "subplots", "first_plot_event", "hook", "first_action", "backstory",
    "scene_purpose", "plot_jumps", "pov_slips", "character_threads",
    "character_disconnects", "dialogue_fit", "dialogue_problems", "overdescribed"})
# F.5: the checks for the ear that met four in five on the marked scripts
# (``scripts/score_ear_checks.py``) start ticked for the spoken kinds only
# (``style_on``); Hard to say and Could be misheard did not, so they stay
# one tick away, as for every other kind.
EAR_ON = frozenset({"breath", "say_aloud", "lost_thread"})
# F.6: the Critique's Hook & Retention report (``hook_report``) starts ticked
# for the spoken kinds (``reports_on``). S.1: Editorial series and Journalism
# are offered its opening and ending parts (Lede & Kicker), unticked to start
# (off in ``reports``, no ``reports_on``), as measures until scored from use (M.2).
_TOLD = {"readiness": frozenset({"pacing"}), "style": frozenset(), "reports": frozenset(),
         "genre_figures": False, "style_on": EAR_ON,
         "reports_on": frozenset({"hook_retention"})}
# F.8: the unsourced-claim check met four in five on the marked nonfiction
# passages (``scripts/score_claims.py``), so it starts ticked for the kinds
# that are always a true story; a true-story video, podcast or novel is
# offered it unticked (``claim_flags.applies``), and the Critique's Claims
# report starts ticked exactly where the check does.
CLAIMS_ON = frozenset({"claim"})
_NONFICTION = {"readiness": _FICTION_ONLY, "style": frozenset({"sensory"}),
               "reports": frozenset({"pacing", "tension", "plot", "dialog", "canon",
                                     "worldbuilding",
                                     "hook_retention"}),   # S.1: Lede & Kicker, unticked
               "genre_figures": False, "style_on": CLAIMS_ON}
# Z.11: Academic writing starts as the other nonfiction kinds do, and with
# passive voice off as well (usual in a Methods section): the style kind and
# the readiness check. The claims check starts ticked.
_ACADEMIC = dict(_NONFICTION, readiness=_FICTION_ONLY | {"passive"},
                 style=frozenset({"sensory", "passive"}),
                 style_on=CLAIMS_ON | {"overclaim"})     # Z.16: Claims too much, on to start
CHECKS: Dict[str, Dict[str, Any]] = {
    "novel": {"readiness": frozenset(), "style": frozenset(), "reports": frozenset(),
              "genre_figures": True, "style_on": frozenset()},
    "video_series": _TOLD,
    "podcast": _TOLD,
    "editorial_series": _NONFICTION,
    "journalism": _NONFICTION,
    "academic": _ACADEMIC,
}


def starts_off(kind: str, what: str = "readiness") -> frozenset:
    """The checks ``kind`` starts with switched off (``what``: "readiness",
    "style" or "reports")."""
    return CHECKS.get(kind, CHECKS[NOVEL])[what]


def starts_on(kind: str, what: str = "style") -> frozenset:
    """The checks ``kind`` starts with ticked beyond the usual ones (F.5:
    "style_on"; empty for a Novel)."""
    return CHECKS.get(kind, CHECKS[NOVEL]).get(what + "_on", frozenset())


def style_start(kind: str, base: Any) -> set:
    """The style kinds ``kind`` starts with, from the usual ticks ``base``."""
    return (set(base) - set(starts_off(kind, "style"))) | set(starts_on(kind, "style"))


def genre_figures(kind: str) -> bool:
    return bool(CHECKS.get(kind, CHECKS[NOVEL])["genre_figures"])

# The project shown in the main window (set when a project opens), used
# where a screen has no project of its own to pass (``project=None``).
_CURRENT: List[Any] = [None]


def set_current(project: Any) -> None:
    _CURRENT[0] = project


def current() -> Any:
    return _CURRENT[0]


# ── Reading and writing the three keys ─────────────────────────────────

def _extra(project: Any) -> Dict[str, Any]:
    """The project's unknown top-level fields (where the keys live)."""
    if project is None:
        return {}
    extra = getattr(project, "__pydantic_extra__", None)
    if isinstance(extra, dict):
        return extra
    return getattr(project, "__dict__", {})


def kind_of(project: Any = None, manuscript: Any = ACTIVE) -> str:
    """The kind in use: the open manuscript's own kind when it has one, else
    the project's; ``"novel"`` when nothing (or something this version does
    not know, from a newer app) is set.

    ``manuscript`` names another manuscript where a screen shows more than
    one: ``None`` for the main manuscript, a novella's id, or ``PROJECT``
    for the project's own kind. A manuscript's kind this version does not
    know reads as the project's."""
    p = current() if project is None else project
    k = _extra(p).get(KIND_KEY)
    base = k if isinstance(k, str) and k in KINDS else NOVEL
    if p is None or manuscript is PROJECT:
        return base
    scope = open_manuscript(p) if manuscript is ACTIVE else (manuscript or None)
    if scope is PROJECT:
        return base
    own = _own_kinds(p)
    if not own:
        return base
    k = own.get(MAIN if scope is None else scope)
    return k if isinstance(k, str) and k in KINDS else base


# ── A kind for each manuscript (G.1) ───────────────────────────────────

_LOCAL = threading.local()
_OWN: Dict[str, Tuple[int, Dict[str, Any]]] = {}     # kind.json's path → (mtime, entry)


def open_manuscript(project: Any) -> Any:
    """The manuscript the plain lookup answers for: the one open in Write
    (``None``: the main one), or the one ``as_manuscript`` named."""
    over = getattr(_LOCAL, "over", None)
    if over is not None and over[0] is project:
        return over[1]
    return getattr(project, "active_subproject_id", None) or None


@contextmanager
def as_manuscript(project: Any, manuscript: Any) -> Iterator[None]:
    """Inside, ``kind_of(project)`` (and so every word, check, pace and
    target) answers for ``manuscript`` (``None``: the main one; ``PROJECT``:
    the project's own kind) instead of the open one: for a row of the tree,
    the manuscript the Critique shows, a part of a compilation, or work in a
    background thread. This thread only; nests."""
    before = getattr(_LOCAL, "over", None)
    _LOCAL.over = (project, manuscript if manuscript is PROJECT else (manuscript or None))
    try:
        yield
    finally:
        _LOCAL.over = before


def in_manuscript(find):
    """Decorator: the function runs ``as_manuscript(project, find(project,
    *args, **kwargs))``, so work on one manuscript (a readiness run, in a
    background thread too) uses that manuscript's kind whatever is open."""
    import functools

    def wrap(fn):
        @functools.wraps(fn)
        def run(project, *args, **kwargs):
            try:
                scope = find(project, *args, **kwargs)
            except Exception:
                return fn(project, *args, **kwargs)
            with as_manuscript(project, scope):
                return fn(project, *args, **kwargs)
        return run
    return wrap


def can_have_own(project: Any) -> bool:
    """A manuscript can be given a kind of its own once the project is saved
    (the entry lives in the file beside it)."""
    return project is not None and bool(getattr(project, "project_path", "") or "")


def _own_kinds(project: Any) -> Dict[str, Any]:
    """``manuscript_kinds`` as stored ({} when none): read again only when
    ``kind.json`` changes, so the lookup costs one ``stat``. Never writes."""
    if not can_have_own(project):
        return {}
    path = str(kind_path(project))
    try:
        stamp = os.stat(path).st_mtime_ns
    except OSError:
        return {}
    hit = _OWN.get(path)
    if hit is not None and hit[0] == stamp:
        return hit[1]
    try:
        from src.data import runtime
        own = runtime.load(project).get(MANUSCRIPT_KINDS_KEY)
    except Exception as e:                       # a file problem: the project's kind
        print(f"[project kind] manuscript kinds not read: {e}")
        own = None
    own = own if isinstance(own, dict) else {}   # a newer app's shape: kept, not read
    _OWN[path] = (stamp, own)
    return own


def stored_manuscript_kinds(project: Any) -> Dict[str, Any]:
    """The entry as stored (a copy), unknown kinds and gone novellas too:
    for the project safety check."""
    return dict(_own_kinds(project))


def forget(project: Any = None) -> None:
    """Read the manuscripts' kinds again at the next lookup."""
    if project is None:
        _OWN.clear()
    elif can_have_own(project):
        _OWN.pop(str(kind_path(project)), None)


def _key(scope: Any) -> str:
    return MAIN if not scope else scope


def own_kind(project: Any, manuscript: Any = ACTIVE) -> Optional[str]:
    """What is stored for the manuscript itself (even a kind this version
    does not know); None when it uses the project's kind."""
    if project is None:
        return None
    scope = open_manuscript(project) if manuscript is ACTIVE else (manuscript or None)
    if scope is PROJECT:
        return None
    k = _own_kinds(project).get(_key(scope))
    return k if isinstance(k, str) and k else None


def manuscript_kinds(project: Any) -> Dict[Optional[str], str]:
    """Every manuscript that has a kind of its own: scope (None: the main
    one) → its kind. Only manuscripts still in the project, and only kinds
    this version knows."""
    out: Dict[Optional[str], str] = {}
    own = _own_kinds(project) if project is not None else {}
    if not own:
        return out
    scopes: List[Optional[str]] = [None]
    scopes += [getattr(sp, "id", None) for sp in getattr(project, "subprojects", None) or []]
    for scope in scopes:
        k = own.get(_key(scope))
        if isinstance(k, str) and k in KINDS:
            out[scope] = k
    return out


def mixed(project: Any) -> bool:
    """A manuscript's kind differs from the project's (a hybrid project)."""
    base = kind_of(project, PROJECT)
    return any(k != base for k in manuscript_kinds(project).values())


def apart(project: Any) -> Optional[str]:
    """The open manuscript's kind when it is not the project's, else None.
    Settings kept once per project (the check switches) are kept for the
    project's kind where they always were, and per kind for a manuscript
    of another kind."""
    if project is None:
        return None
    k = kind_of(project)
    return None if k == kind_of(project, PROJECT) else k


def set_manuscript_kind(project: Any, manuscript: Optional[str], kind: Optional[str]) -> bool:
    """Give a manuscript (None: the main one) a kind of its own. ``None``,
    or the project's own kind, is "Same as the project": the entry is
    removed (and the key with its last entry). Other manuscripts' entries,
    a newer app's kinds among them, are kept. The text is never touched.
    False when it could not be saved (an unsaved project, a newer app's
    file)."""
    if not can_have_own(project):
        return False
    if kind is not None and kind not in KINDS:
        raise ValueError(f"unknown kind: {kind}")
    if kind == kind_of(project, PROJECT):
        kind = None
    key = _key(manuscript)
    if own_kind(project, manuscript) == kind:
        return True
    from src.data import runtime

    def change(data):
        own = data.get(MANUSCRIPT_KINDS_KEY, {})
        if not isinstance(own, dict):
            return                               # a newer app's shape: not ours to overwrite
        own = dict(own)
        if kind is None:
            own.pop(key, None)
        else:
            own[key] = kind
        if own:
            data[MANUSCRIPT_KINDS_KEY] = own
        else:
            data.pop(MANUSCRIPT_KINDS_KEY, None)
    runtime._update(project, change)
    forget(project)
    return own_kind(project, manuscript) == kind


def stored_kind(project: Any) -> Optional[str]:
    """What the file says, even a kind this version does not know."""
    k = _extra(project).get(KIND_KEY)
    return k if isinstance(k, str) else None


def label(kind: str) -> str:
    return KINDS.get(kind, KINDS[NOVEL])["label"]


def about(kind: str) -> str:
    return KINDS.get(kind, KINDS[NOVEL])["about"]


def set_kind(project: Any, kind: str) -> None:
    """Change the kind. Nothing else is touched: the renamed words of every
    kind stay under ``project_words`` and come back with their kind."""
    if kind not in KINDS:
        raise ValueError(f"unknown kind: {kind}")
    extra = _extra(project)
    if kind == NOVEL:
        extra.pop(KIND_KEY, None)
    else:
        extra[KIND_KEY] = kind


def offers_true_story(kind: str) -> bool:
    return kind not in ALWAYS_TRUE


def true_story(project: Any = None) -> bool:
    """A true story: ticked, or a kind that always is (editorial, journalism)."""
    p = current() if project is None else project
    return kind_of(p) in ALWAYS_TRUE or _extra(p).get(TRUE_KEY) is True


def real_people(project: Any = None) -> bool:
    """The project's characters may be real people: the project is ticked
    a true story, or it (or any of its manuscripts) is of a kind that always
    is. Characters are the project's, shared by every manuscript, so this
    asks of the whole project, not the open manuscript (G.19). Used to keep
    a person's secret out of what a model is sent."""
    p = current() if project is None else project
    if p is None:
        return False
    if true_story(p) or kind_of(p, PROJECT) in ALWAYS_TRUE:
        return True
    try:
        return any(k in ALWAYS_TRUE for k in manuscript_kinds(p).values())
    except Exception:
        return True


def set_true_story(project: Any, on: bool) -> None:
    extra = _extra(project)
    if on:
        extra[TRUE_KEY] = True
    else:
        extra.pop(TRUE_KEY, None)


def _renamed(project: Any) -> Dict[str, Any]:
    words = _extra(project).get(WORDS_KEY)
    return words if isinstance(words, dict) else {}


def default_words(kind: str, key: str, true: bool = False) -> Tuple[str, str]:
    if true and key in TRUE_STORY_WORDS:
        return TRUE_STORY_WORDS[key]
    words = KINDS.get(kind, KINDS[NOVEL])["words"]
    return words.get(key) or KINDS[NOVEL]["words"].get(key) or (key, key + "s")


def words_for(project: Any, key: str, kind: Optional[str] = None) -> Tuple[str, str]:
    """(singular, plural) for ``key`` in this project, renamed or default."""
    p = current() if project is None else project
    k = kind or kind_of(p)
    one, many = default_words(k, key, true_story(p) if kind is None else False)
    mine = _renamed(p).get(k, {})
    entry = mine.get(key) if isinstance(mine, dict) else None
    if isinstance(entry, dict):
        one = (entry.get("one") or one).strip() or one
        many = (entry.get("many") or many).strip() or many
    return one, many


def word(project: Any, key: str, plural: bool = False, *, capital: bool = False) -> str:
    """The project's word for ``key`` ("chapter", "novella", "main
    manuscript", "manuscript", "book", "section", "length", "audience",
    "characters", "plot events"), in lower case unless ``capital``."""
    one, many = words_for(project, key)
    w = many if plural else one
    return _cap(w) if capital else _lower(w)


def set_word(project: Any, key: str, one: str, many: str = "") -> None:
    """Rename a word for the project's kind. A word set back to its default
    is removed, and an empty ``project_words`` is removed too."""
    kind = kind_of(project)
    d_one, d_many = default_words(kind, key)
    one = (one or "").strip() or d_one
    many = (many or "").strip() or (d_many if one == d_one else one + "s")
    extra = _extra(project)
    words = dict(_renamed(project))
    mine = dict(words.get(kind) or {})
    if (one, many) == (d_one, d_many):
        mine.pop(key, None)
    else:
        mine[key] = {"one": one, "many": many}
    if mine:
        words[kind] = mine
    else:
        words.pop(kind, None)
    if words:
        extra[WORDS_KEY] = words
    else:
        extra.pop(WORDS_KEY, None)


def reset_words(project: Any) -> None:
    """Every word of the project's kind back to the kind's default (other
    kinds' renamed words are kept)."""
    for key in SWAPPED:
        set_word(project, key, "", "")


def renamed(project: Any) -> bool:
    return bool(_renamed(project).get(kind_of(project)))


def unchanged(project: Any = None) -> bool:
    """A Novel with no renamed words: every screen shows today's text."""
    p = current() if project is None else project
    return p is None or (kind_of(p) == NOVEL and not _renamed(p).get(NOVEL))


def words_line(project: Any) -> str:
    """"Episode · Season · Main feed": the words in use, for the Prose Profile."""
    return " · ".join(words_for(project, k)[0] for k in ("chapter", "novella", "main manuscript"))


def title_name(project: Any) -> str:
    """The project's name for the title bar: "Night Shift (Podcast)" for any
    kind but Novel, the name alone for a Novel."""
    name = getattr(project, "name", "") or ""
    kind = kind_of(project, PROJECT)             # the project's, whatever is open (G.1)
    return name if kind == NOVEL else f"{name} ({label(kind)})"


def prompt_line(project: Any) -> str:
    """The line put in front of the project's context in model prompts. Empty
    for a Novel that is not ticked as a true story."""
    if project is None:
        return ""
    kind = kind_of(project)
    line = PROMPT_LINES.get(kind, "")
    if _extra(project).get(TRUE_KEY) is True and kind not in ALWAYS_TRUE:
        line = (line + " " + TRUE_STORY_LINE).strip() if line else \
            "This project " + TRUE_STORY_LINE[3:]
    return line


# ── Side files later pieces write (F.0 §4). F.1 writes none. ──────────

def kind_path(project: Any) -> Path:
    """``<project>.kind.json``: pace, targets, series status (F.2 onward)."""
    from src.data.state_files import own_path
    return own_path(project, "kind", "kind_unsaved")


def sources_path(project: Any) -> Path:
    """``<project>.sources.json``: the sources list (F.7)."""
    from src.data.state_files import own_path
    return own_path(project, "sources", "sources_unsaved")


# ── say ───────────────────────────────────────────────────────────────

_PATTERN = re.compile(
    r"(?P<art>\b(?:a|an|A|An|AN)\s+)?"
    r"\b(?P<w>main\s+manuscripts?|manuscripts?|chapters?|novellas?|books?)\b"
    r"(?P<s>\(s\))?", re.IGNORECASE)
_HIDE = (re.compile(r"<[^<>]*>"),          # HTML tags (links' targets, styles)
         re.compile(r"&[#\w]+;"),           # entities
         re.compile(r"“[^”]*”|\"[^\"\n]*\""),  # quoted (often the writer's own words)
         re.compile(r"[^\s\x00]*[/\\][^\s\x00]*"),  # paths
         re.compile(r"\{[^{}]*\}"))           # placeholders
_MARK = "\x00{}\x00"                        # one private-use character between NULs


def _lower(w: str) -> str:
    first = w.split(" ", 1)[0]
    if len(first) > 1 and first.isupper():      # "TV show": keep
        return w
    return w[:1].lower() + w[1:]


def _cap(w: str) -> str:
    return w[:1].upper() + w[1:]


def _cased(source: str, target: str) -> str:
    """``target`` in the case of ``source``: CHAPTER, Chapter, Main
    Manuscript, chapter."""
    letters = [c for c in source if c.isalpha()]
    if len(letters) > 1 and all(c.isupper() for c in letters):
        return target.upper()
    parts = source.split()
    if len(parts) > 1 and all(p[:1].isupper() for p in parts):
        return " ".join(_cap(t) for t in target.split(" "))
    if source[:1].isupper():
        return _cap(target)
    return _lower(target)


def _names(project: Any) -> List[str]:
    """Names the writer gave (titles, novellas, drafts, characters, the
    project): shown as they are, never swapped."""
    out = set()
    try:
        out.add(getattr(project, "name", "") or "")
        for _scope, ms in project.iter_manuscripts():
            out.add(getattr(ms, "title", "") or "")
            for c in ms.chapters:
                out.add(getattr(c, "title", "") or "")
        for sp in getattr(project, "subprojects", []) or []:
            out.add(getattr(sp, "name", "") or "")
        for d in getattr(project, "drafts", []) or []:
            out.add(getattr(d, "name", "") or "")
        for c in getattr(project, "characters", []) or []:
            out.add(getattr(c, "name", "") or "")
    except Exception:
        pass
    return sorted((n for n in out if n and _PATTERN.search(n)), key=len, reverse=True)


def say(project: Any, text: str, **per_kind: str) -> str:
    """``text`` with the project's words. A Novel with no renamed words gets
    ``text`` back unchanged. ``per_kind`` gives a screen's own wording for
    one kind (``podcast="…"``) where a swap would read badly."""
    p = current() if project is None else project
    if not text or not isinstance(text, str) or p is None or "\x00" in text \
            or len(text) > 12000:
        return text
    kind = kind_of(p)                            # one lookup for the whole text
    if kind in per_kind:
        return per_kind[kind]
    if kind == NOVEL and not _renamed(p).get(NOVEL):     # ``unchanged(p)``
        return text
    if not _PATTERN.search(text):
        return text
    hidden: List[str] = []

    def hide(m: re.Match) -> str:
        hidden.append(m.group(0))
        return _MARK.format(chr(0xE000 + len(hidden) - 1))
    names = _names(p)
    work = text
    if names:
        work = re.compile("|".join(re.escape(n) for n in names)).sub(hide, work)
    for pattern in _HIDE:
        work = pattern.sub(hide, work)

    def swap(m: re.Match) -> str:
        src = m.group("w")
        low = re.sub(r"\s+", " ", src.lower())
        if low in SWAPPED:
            key, plural = low, False
        elif low.endswith("s") and low[:-1] in SWAPPED:
            key, plural = low[:-1], True
        else:
            return m.group(0)
        one, many = words_for(p, key, kind)      # the swapped words have no true-story form
        out = _cased(src, many if plural else one)
        if m.group("s"):
            out += "(s)" if many == one + "s" else ("" if many == one else f" or {_cased(src, many)}")
        art = m.group("art")
        if art:
            a = art.strip()
            vowel = out[:1].lower() in "aeiou"
            new = ("an" if vowel else "a")
            if a[:1].isupper():
                new = new.upper() if a.isupper() and len(a) > 1 else _cap(new)
            out = new + art[len(a):] + out
        return out
    work = _PATTERN.sub(swap, work)
    back = re.compile("\x00([\ue000-\uf8ff])\x00")
    for _ in range(len(hidden) + 1):             # a hidden part can hold another
        if "\x00" not in work:
            break
        work = back.sub(lambda m: hidden[ord(m.group(1)) - 0xE000], work)
    return work

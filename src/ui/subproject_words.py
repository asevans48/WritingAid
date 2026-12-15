"""The word "subproject" on screen (piece J.2).

The writer, 10 Dec 2026: "novellas would become a subproject … each
subproject to a project could be any type." Every piece of writing a
project holds is a **subproject** in the sidebar, its menus and its boxes,
whatever its kind (subprojects.md, *The words*). This module is the one
place those words come from:

* ``say(text, project)``: a sidebar, menu or box text with "novella" as
  "subproject" ("Novella" as "Subproject", "novellas" as "subprojects"),
  then the rest through ``project_kind.say``, so "chapter" still follows
  the kind ("episode" in a podcast). A name the writer gave ("Novella 1",
  "The Season") is never touched, and "the manuscript tree" is not turned
  into a kind's word ("Season tree").
* The texts themselves: ``NEW``, ``MOVE_TO_NEW``, ``NEW_TITLE``,
  ``NAME_LABEL``, ``TURN_MAIN``, ``DROP`` and the rest.
* ``mark(obj)``: a widget, action or box holding one of these texts is
  left alone by the kind filter (``kind_words``), which would otherwise
  run ``project_kind.say`` on it again as it shows.

**Not changed** (rule 11, *Leave alone*): ``project_kind.SWAPPED`` (inside
a kind's own screens, its exports and the Critique's stored titles its
word for a novella stays), ``Subproject.kind`` (``"novella"``), the default
base of ``next_subproject_name``, every stored word, and any text inside a
model's prompt.
"""

from __future__ import annotations

import re
from typing import Any, List, Optional

from src.models import project_kind as pk

ONE, MANY = "subproject", "subprojects"

# ── The texts ──────────────────────────────────────────────────────────

NEW = "＋ New subproject…"                        # the tree's last row and its menus
MOVE_TO_NEW = "＋ A new subproject…"              # Move to ▸
NEW_TITLE = "New subproject"                      # the new-subproject box
CREATE = "Create"                                 # its one coloured button
NAME_LABEL = ("Name the subproject. It gets its own chapters; worldbuilding,\n"
              "characters and plot planning are shared with the project.")
KIND_LABEL = "Kind"
UNSAVED = ("Save the project first to give it a kind of its own: a subproject's kind "
           "is kept in the file beside the project. Until then it is the project's.")
TURN_MAIN = "Turn main manuscript into a subproject…"
TURN_MAIN_TITLE = "Turn Main Manuscript into a Subproject"
TURN_INTO = "Turn into subproject"
MOVE_MAIN = "Move main chapters into this subproject ({n})…"
DROP = "Drop subproject and its content…"
DROP_TITLE = "Drop Subproject"
DESCRIPTION_TITLE = "Subproject Description"
CRITIQUE_THIS = "Critique this subproject"
ACROSS = "continuity across subprojects"
MAIN = "Main manuscript"                          # the first subproject's fallback name
SKIP = "kind_words_skip"                          # the kind filter's own mark

# ── say ────────────────────────────────────────────────────────────────

_NOVELLA = re.compile(r"\b(?P<w>novellas?)\b", re.IGNORECASE)
_KEEP = (re.compile(r"\bmanuscript tree\b", re.IGNORECASE),)   # a widget's name, not a kind's word
_MARK = "\ue1f0{}\ue1f1"                          # private-use characters: never NUL (``pk.say`` stops at one)
_BACK = re.compile("\ue1f0([\ue200-\uefff])\ue1f1")
_QUOTED = re.compile(r"“[^”]*”|(?<!\w)'[^'\n]{1,80}'(?!\w)")


def _cased(src: str, word: str) -> str:
    if len(src) > 1 and src.isupper():
        return word.upper()
    if src[:1].isupper():
        return word[:1].upper() + word[1:]
    return word


def _names(project: Any) -> List[str]:
    """Every name the writer gave that holds "novella" (or "manuscript
    tree"), longest first: shown as given."""
    out = set()
    try:
        out.update(pk._names(project))
        for sp in getattr(project, "subprojects", []) or []:
            out.add(getattr(sp, "name", "") or "")
    except Exception:
        pass
    return sorted((n for n in out if n and (_NOVELLA.search(n) or _KEEP[0].search(n))),
                  key=len, reverse=True)


def words(text: str, project: Any = None) -> str:
    """``text`` with "novella" as "subproject", names kept. Nothing else."""
    if not text or not isinstance(text, str) or not _NOVELLA.search(text):
        return text
    hidden: List[str] = []

    def hide(m: re.Match) -> str:
        hidden.append(m.group(0))
        return _MARK.format(chr(0xE200 + len(hidden) - 1))
    work = text
    names = _names(project if project is not None else pk.current())
    if names:
        work = re.compile("|".join(re.escape(n) for n in names)).sub(hide, work)
    work = _QUOTED.sub(hide, work)               # quoted: often a name not made yet

    def swap(m: re.Match) -> str:
        src = m.group("w")
        return _cased(src, MANY if src.lower().endswith("s") else ONE)
    work = _NOVELLA.sub(swap, work)
    return _back(work, hidden)


def _back(work: str, hidden: List[str]) -> str:
    for _ in range(len(hidden) + 1):
        if "\ue1f0" not in work:
            break
        work = _BACK.sub(lambda m: hidden[ord(m.group(1)) - 0xE200], work)
    return work


def say(text: str, project: Any = None) -> str:
    """A sidebar, menu or box text in the project's words: "subproject" for
    a novella, then the kind's words for the rest (``project_kind.say``)."""
    if not text or not isinstance(text, str):
        return text
    try:
        work = words(text, project)
        hidden: List[str] = []

        def hide(m: re.Match) -> str:
            hidden.append(m.group(0))
            return _MARK.format(chr(0xE200 + len(hidden) - 1))
        for pattern in _KEEP:
            work = pattern.sub(hide, work)
        work = pk.say(project, work)
        return _back(work, hidden)
    except Exception as e:                       # a label never breaks a screen
        print(f"[subproject words] {e}")
        return text


def mark(obj: Any) -> Any:
    """Leave ``obj``'s texts to this module: the kind filter does not say
    them again. Returns ``obj``."""
    try:
        obj.setProperty(SKIP, True)
    except Exception:
        pass
    return obj


def offered_name(project: Any, kind: Optional[str]) -> str:
    """The name offered for a new subproject of ``kind``: "Novella 1" for a
    Novel (as before), the kind's label for the others ("Podcast 1")."""
    if project is None or not hasattr(project, "next_subproject_name"):
        return ""
    if not kind or kind == pk.NOVEL:
        return project.next_subproject_name()
    return project.next_subproject_name(base=pk.label(kind))


def kind_word(project: Any, scope: Optional[str]) -> str:
    """A row's tooltip head: "Main manuscript" (in the kind's words) for the
    first subproject, "Subproject" for the others."""
    return say(MAIN, project) if scope is None else "Subproject"

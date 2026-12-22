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
NOVELLA = "Novella"                               # E.13: the kind of a subproject that is a Novel
# E.13: the first manuscript while it is empty, on the project's own row.
FIRST_EMPTY = "Main manuscript (empty)"
FIRST_EMPTY_TIP = ("The main manuscript is empty, so it has no row here. Right-click ▸ Main manuscript "
                   "(empty) has everything its row had; it has a row again with its first chapter.")
FIRST_OPEN = "Open it"
FIRST_OPEN_TIP = "Open it: the main manuscript in Write, to start its first chapter"
SKIP = "kind_words_skip"                          # the kind filter's own mark

# J.6: whose plot the Plot screen shows ({name}: the open subproject;
# {first}: the first subproject; {events}: "7 events").
PLOT_FIRST = "{first}'s plot"
PLOT_SHARES = "{name} shares {first}'s plot."
PLOT_OWN = "{name}'s own plot."
PLOT_GIVE = "Give it a plot of its own…"
PLOT_SHARE_AGAIN = "Share {first}'s again…"
PLOT_GIVE_TITLE = "A plot of its own"
PLOT_GIVE_ASK = ("{name} will start with an empty plot of its own. {first}'s plot stays "
                 "as it is, in {first}. You can share it again at any time.")
PLOT_GIVE_BACK = ("{name}'s own plot ({events}) comes back. {first}'s plot stays as it is, "
                  "in {first}. You can share it again at any time.")
PLOT_GIVE_YES = "Give it its own"
PLOT_SHARE_TITLE = "Share the plot again"
PLOT_SHARE_ASK = "{name}'s own plot ({events}) is kept and comes back if you give it its own again."
PLOT_SHARE_YES = "Share {first}'s plot"
PLOT_GIVEN = "{name} has a plot of its own."
PLOT_SHARED = "{name} shares {first}'s plot again; its own plot is kept."
PLOT_ADDED_TO = "Added to {name}'s plot."
PLOT_GONE_TITLE = "Where it was asked for has gone"
PLOT_GONE_ASK = ("This was asked for in {name}, which is no longer in the project, so it has "
                 "no plot here to go to. Add it to the open plot ({open}'s), or discard it?")
PLOT_GONE_ADD = "Add to the open plot"
PLOT_GONE_DISCARD = "Discard"
PLOT_GONE_DROPPED = "Not added: it was asked for in {name}, which is no longer in the project."


def events_word(n: int) -> str:
    return f"{n} event{'' if n == 1 else 's'}"


# J.7: linked plots ({owner}: whose plot it is; {name}: the subproject
# bringing it in; {first}: the first subproject).
PLOT_GIVE_ASK_LINKED = ("{name} will start with an empty plot of its own that brings in the "
                        "whole of {first}'s plot as a link, so everything it shows now is still "
                        "shown. {first}'s plot stays as it is, in {first}. You can share it "
                        "again at any time.")
LINK_BRING_IN = "Bring in ▸"
LINK_BRING_IN_TIP = ("Bring in another subproject's plot: all of it, or the parts you tick. "
                     "They stay theirs and change when theirs change.")
LINK_NONE = "No other subproject has a plot of its own"
LINK_UNSAVED = "Save the project first to bring in another subproject's plot."
LINK_SHARES = ("{name} shares {first}'s plot, so it cannot bring in another. Give it a plot "
               "of its own first.")
LINK_BOX_TITLE = "Bring in from {owner}"
LINK_WHOLE = "The whole plot"
LINK_CHOSEN = "Chosen parts"
LINK_SAY = ("These stay {owner}'s. They are shown in {name}'s plot and change when {owner}'s "
            "change. You can remove the link at any time; nothing is deleted.")
LINK_YES = "Bring in"
LINK_FIND = "Find…"
LINK_EVENTS = "Events"
LINK_SUBPLOTS = "Subplots"
LINK_PROMISES = "Promises"
LINK_EMPTY = "{owner}'s plot has no events, subplots or promises yet."
LINK_FROM = "From {owner}"
LINK_OPEN = "Open in {owner}"
LINK_OPEN_TIP = "Open in {owner}: goes to {owner}'s plot with this chosen. It is edited there."
LINK_BESIDE = "Show beside"
LINK_BESIDE_TIP = ("Show beside: opens {owner}'s plot read-only in a window beside your work, "
                   "at this one.")          # J.9: built
LINK_REMOVE = "Remove the link"
LINK_REMOVE_ONE_TIP = "Remove the link to this one. Nothing is deleted: it stays in {owner}."
LINK_REMOVE_ALL_TIP = ("Remove the link to the whole of {owner}'s plot. Nothing is deleted: "
                       "it stays in {owner}.")
LINK_CHIP_TIP = "Linked from {owner}: it stays {owner}'s and is edited there."
LINK_GONE = "{count} no longer in {owner}"
LINK_NOT_HERE = "{owner} is no longer here"
LINK_BROUGHT_ALL = "{name} brings in the whole of {owner}'s plot."
LINK_BROUGHT_SOME = "{name} brings in {count} from {owner}."
LINK_REMOVED = "Link to {owner}'s plot removed; nothing was deleted."
LINK_DROP_NOTE = "{name} brings in {count} from this plot."


def items_word(n: int) -> str:
    return f"{n} item{'' if n == 1 else 's'}"


def gone_words(gone: dict) -> str:
    """"1 linked event is" / "2 linked items are": the head of LINK_GONE."""
    n = sum(len(v) for v in gone.values())
    kinds = [k for k, v in gone.items() if v]
    word = {"events": "event", "subplots": "subplot", "promises": "promise"}.get(
        kinds[0], "item") if len(kinds) == 1 else "item"
    return f"{n} linked {word}{'' if n == 1 else 's'} {'is' if n == 1 else 'are'}"


# J.8: the project's timeline (World ▸ History & Timeline). Always called
# "the project's timeline", never "the timeline" alone (F.9's timeline by
# date is the plot's).
TL_APPEARS = "Appears in:"
TL_APPEARS_NONE = "No subproject yet."
TL_CHANGE = "Change… ▾"
TL_CHANGE_TIP = ("Change where it appears: tick a subproject, or the plot events and subplots "
                 "in it. Kept when you save this box.")
TL_UNSAVED = "Save the project first to connect the project's timeline to its subprojects."
TL_SHARES = "Shares {first}'s plot: its events are listed under {first}."
TL_NO_PLOT = "No plot events or subplots yet."
TL_SUBPLOT = "Subplot: {title}"
TL_FILTER = "Subproject:"
TL_ALL = "All"
TL_LIST_TIP = "Appears in: {names}"
TL_ON = "On the project's timeline:"
TL_ON_NONE = "Not on the project's timeline yet."
TL_CONNECT = "Connect… ▾"
TL_CONNECT_TIP = "Connect this to an event on the project's timeline (World ▸ History & Timeline)."
TL_CONNECT_NONE = "The project's timeline has no events yet"
TL_ADD = "Add to the project's timeline"
TL_ADD_TIP = ("Add to the project's timeline: makes an event in World ▸ History & Timeline from "
              "this one's title, description and outcome, and connects the two. The date is "
              "left for you. They are not kept in step afterwards.")
TL_WILL_ADD = "“{title}” will be added to the project's timeline when you save this box."
TL_GO_TIP = "Saves this box and goes to the event in World ▸ History & Timeline."
TL_ADDED = "Added “{title}” to the project's timeline"
TL_UNDO_KEPT = ("“{title}” was changed on the project's timeline since it was added, so it was "
                "kept.")
TL_UNDO_GONE = "“{title}” is no longer on the project's timeline."
TL_UNDONE = "“{title}” was taken off the project's timeline."


def tl_remove_note(events: int, subplots: int, subprojects: int) -> str:
    """The sentence a delete adds: "Connected to 3 plot events in 2
    subprojects. They are not deleted." Empty with no connection."""
    if not subprojects:
        return ""
    where = f"{subprojects} subproject{'' if subprojects == 1 else 's'}"
    parts = []
    if events:
        parts.append(f"{events} plot event{'' if events == 1 else 's'}")
    if subplots:
        parts.append(f"{subplots} subplot{'' if subplots == 1 else 's'}")
    if parts:
        return f"Connected to {' and '.join(parts)} in {where}. They are not deleted."
    return f"Appears in {where}. Nothing in them is deleted."


# J.9: the Beside window ({name}: the subproject shown; {what}: "Plot" or a
# part's label). "chapter" in these is said in the shown subproject's kind.
BESIDE_TITLE = "Beside: {name} ▸ {what}"
BESIDE_EMPTY_TITLE = "Beside"
BESIDE_PLOT = "Plot"
BESIDE_SHOW = "Show beside"
BESIDE_SHOW_TIP = ("Show beside: opens this read-only in a window of its own, so you can read "
                   "it while you write without switching to it.")
BESIDE_SHOW_PLOT = "Show its plot beside"
BESIDE_OPEN_FULL = "Open it and show every entry…"
BESIDE_OPEN = "Open in {name}"
BESIDE_OPEN_TIP = "Open in {name}: switches to {name} and goes to this, to change it there."
BESIDE_WHO_TIP = "Which subproject to read from"
BESIDE_WHAT_TIP = "What to show: its plot, or one of its chapters"
BESIDE_PLAN = "Plan"
BESIDE_NO_PLAN = "No plan yet: no outline and no beats."
BESIDE_OUTLINE = "Outline"
BESIDE_BEATS = "Beats"
BESIDE_EMPTY_PART = "Nothing is written in this chapter yet."
BESIDE_PART_GONE = "“{title}” is no longer in {name}."
BESIDE_PART_MOVED = "“{title}” is no longer in {name}: it is in {other} now."
BESIDE_SUB_GONE = "{name} is no longer in the project."
BESIDE_SUMMARY = "Summary"
BESIDE_EVENTS = "Events"
BESIDE_SUBPLOTS = "Subplots"
BESIDE_PROMISES = "Promises"
BESIDE_OUTCOME = "Outcome:"
BESIDE_EMPTY_PLOT = "{name}'s plot has no summary, events, subplots or promises yet."
BESIDE_SAY = "Read only: nothing here can be changed."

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
    if kind == "academic":                       # Z.11b (Z.11 (c)): "Paper 1", the kind's word
        return project.next_subproject_name(base=pk.words_for(project, "novella", kind)[0])
    return project.next_subproject_name(base=pk.label(kind))


def kind_label(project: Any, scope: Optional[str], kind: str) -> str:
    """The name of a subproject's kind (E.13): "Novella" for one that is a
    Novel and was made as a novella (``Subproject.kind``, read and never
    written here), else the kind's own label. The first manuscript is a
    Novel."""
    if scope and kind == pk.NOVEL:
        sp = project.get_subproject(scope) if hasattr(project, "get_subproject") else None
        if sp is not None and (getattr(sp, "kind", "novella") or "novella") == "novella":
            return NOVELLA
    return pk.label(kind)


def kind_word(project: Any, scope: Optional[str]) -> str:
    """A row's tooltip head: "Main manuscript" (in the kind's words) for the
    first subproject, "Subproject" for the others."""
    return say(MAIN, project) if scope is None else "Subproject"

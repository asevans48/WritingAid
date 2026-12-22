"""The next chapter's editor, built ahead in quiet moments (piece SP.17).

Opening another chapter built its editor from nothing: about 105 ms of the
wait, whatever the chapter's length. Here, once a chapter has opened, its
check has finished and no key has been pressed for a second, the next
editor is built, empty and hidden, a step a turn (``chapter_parts.STEPS``).
When the writer chooses a chapter, that editor is given it and loads it
exactly as a new one does, and another is built for the next time.

The rules it keeps:

* **One chapter, once.** ``take`` is the only place an editor built ahead
  is given a chapter, and an editor that has one is refused a second
  (``SecondChapter``; the app then makes a new editor as before). Each
  chapter still has an editor of its own, used once and deleted.
* **It does nothing while it waits:** no timer of its own runs, nothing is
  asked of a model or of LanguageTool, nothing is checked or saved, and no
  signal of it is connected to the manuscript editor until it is taken.
  ``_init_ai`` (which hands the app's one summarizer this editor's handler)
  and ``_load_chapter`` run when it is taken, not when it is built.
* **Never a pause:** one step a turn, none while a key was pressed in the
  last second or a mouse button is down. A chapter chosen before it is
  ready finishes the steps left, so it is no slower than before.
* **Never out of date:** made for one project, subproject, kind and theme
  (``stamp``); when any changes it is thrown away and built again later.
  Let go when a project closes or changes, at a switch of subproject or
  draft, and when the window closes.
* **Small machines:** none on a machine with under 4 GB of memory
  (``room.memory_gb``), none while under half a GB is free (``room.free_gb``),
  and one being built is let go if memory runs short.
  ``WRITINGAID_SPARE_EDITOR=off`` turns it off (the harness does, and the
  tests unless they are about it).
"""

from __future__ import annotations

import os
import time
from typing import Any, Optional, Tuple

from PyQt6 import sip

from src.ui import chapter_parts
from src.ui.soon import soon

ENV = "WRITINGAID_SPARE_EDITOR"
LEAST_MEMORY_GB = 4.0           # no spare on a machine with less
LEAST_FREE_GB = 0.5             # none built, and one being built let go, under this free
QUIET_S = 1.0                   # no key for this long before a step
LOOK_MS = 250                   # how often to look whether it is quiet yet


class SecondChapter(RuntimeError):
    """An editor that has had a chapter is never given another."""


def off() -> bool:
    return os.environ.get(ENV, "").strip().lower() in ("off", "0", "no", "false")


def big_enough() -> bool:
    """A machine with room for one more editor (4 GB or more)."""
    from src.utils import room
    return room.memory_gb() >= LEAST_MEMORY_GB


def memory_short() -> bool:
    """Under half a GB free; unknown is not short."""
    from src.utils import room
    free = room.free_gb()
    return free is not None and free < LEAST_FREE_GB


def _gone(obj: Any) -> bool:
    return obj is None or (isinstance(obj, sip.simplewrapper) and sip.isdeleted(obj))


def give(ed: Any, chapter: Any) -> None:
    """``ed``, built ahead with no chapter, given ``chapter`` and loaded as
    the constructor loads one: the steps left, what reads the chapter, then
    ``_init_ai`` and ``_load_chapter``."""
    if getattr(ed, "chapter", None) is not None or getattr(ed, "_given", False):
        raise SecondChapter("this editor has had a chapter")
    ed._given = True
    chapter_parts.build(ed)
    ed.chapter = chapter
    chapter_parts.given(ed)
    ed._init_ai()
    ed._load_chapter()


class _Input:
    """When a key was last pressed in the open chapter (an event filter on
    its editor, which goes with it)."""

    def __init__(self, spare: "Spare") -> None:
        from PyQt6.QtCore import QEvent, QObject

        kinds = (QEvent.Type.KeyPress, QEvent.Type.MouseButtonPress, QEvent.Type.InputMethod)

        class Filter(QObject):
            def eventFilter(self, obj, event):           # noqa: N802
                if event.type() in kinds:
                    spare.last_input = time.monotonic()
                return False
        self.Filter = Filter


class Spare:
    """The editor built ahead for one ``ManuscriptEditor``."""

    def __init__(self, manuscript_editor: Any) -> None:
        self.me = manuscript_editor
        self.editor: Optional[Any] = None        # built ahead, no chapter
        self._made_for: Optional[Tuple[Any, ...]] = None
        self._watching: Optional[Any] = None     # the open chapter's editor, until quiet
        self.last_input = 0.0
        self.made = 0                            # editors built ahead (tests count)
        self.taken = 0                           # of them, given a chapter
        self._filter_kind = _Input(self).Filter
        self._listening: Optional[Tuple[Any, Any]] = None   # (editor, filter) while needed

    # ── what it is for ───────────────────────────────────────────────

    def wanted(self) -> bool:
        return not off() and big_enough()

    def stamp(self) -> Tuple[Any, ...]:
        """What an editor built ahead was made for: everything building it
        reads but the chapter (step 2 of SP.17 found the list): the project,
        the manuscript (the open subproject or draft), the kinds and the
        words they use, the theme, the project's check switches, and four
        settings of the side panel and the status line."""
        me = self.me
        p, m = getattr(me, "project", None), getattr(me, "manuscript", None)
        from src.models import project_kind
        try:
            kind = project_kind.kind_of(p) if p is not None else ""
            words_for = id(project_kind.current())
        except Exception:
            kind, words_for = "?", None
        switches: Any = None
        if p is not None:
            try:
                from src.data import check_switches
                kinds, on = check_switches.resolve(p)
                switches = (tuple(sorted(kinds)), tuple(sorted(on.items())))
            except Exception:
                switches = "?"
        from src.ui import feedback_sources, kind_words, panel_tabs, quiet, readers_ui, theme
        return (id(p), str(getattr(p, "project_path", "") or ""), id(m),
                getattr(p, "active_subproject_id", None), kind, getattr(m, "kind", None),
                words_for, theme.is_nocturne(), kind_words.active(), switches,
                panel_tabs.last_used(), quiet.is_open(), readers_ui._closed(),
                tuple(sorted(feedback_sources._closed())))

    def ready(self) -> bool:
        ed = self.editor
        return (not _gone(ed) and chapter_parts.built(ed)
                and self._made_for == self.stamp())

    # ── the chapter chosen ───────────────────────────────────────────

    def take(self, chapter: Any) -> Any:
        """The editor for ``chapter``: the one built ahead, given it, or a
        new one as before. Then the next is waited for."""
        from src.ui.manuscript_editor import ChapterEditor
        me = self.me
        ed, made_for = self.editor, self._made_for
        self.editor, self._made_for = None, None
        if ed is not None and (_gone(ed) or made_for != self.stamp() or not self.wanted()):
            self._drop(ed)
            ed = None
        if ed is not None:
            try:
                give(ed, chapter)
                self.taken += 1
            except Exception as e:                       # noqa: BLE001 made as before instead
                print(f"[spare editor] not used: {e}")
                self._drop(ed)
                ed = None
        if ed is None:
            ed = ChapterEditor(chapter, me.project, manuscript=me.manuscript,
                               parent=me.editor_container)
        self._watch(ed)
        return ed

    # ── waiting for quiet ────────────────────────────────────────────

    def _watch(self, ce: Any) -> None:
        self._watching = ce
        if not self.wanted():
            return
        self._stop_listening()
        editor = getattr(ce, "editor", None)
        if editor is not None:
            listener = self._filter_kind(editor)
            editor.installEventFilter(listener)
            self._listening = (editor, listener)
        self.last_input = time.monotonic()
        soon(lambda: self._look(ce), ce, ms=int(QUIET_S * 1000))

    def _quiet_for(self) -> float:
        """Seconds left before it is quiet enough for a step (0: now)."""
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is not None and app.mouseButtons() != Qt.MouseButton.NoButton:
            return LOOK_MS / 1000
        return max(0.0, QUIET_S - (time.monotonic() - self.last_input))

    def _look(self, ce: Any) -> None:
        if ce is not self._watching or _gone(ce) or ce is not getattr(self.me, "current_chapter_editor", None):
            return
        check = getattr(getattr(ce, "editor", None), "first_check", None)
        wait = self._quiet_for()
        if wait > 0 or (check is not None and check.active):
            soon(lambda: self._look(ce), ce, ms=max(LOOK_MS, int(wait * 1000)))
            return
        self._watching = None
        self.start()

    # ── building ─────────────────────────────────────────────────────

    def start(self) -> None:
        """Build the next editor, a step a turn (or carry on with one)."""
        if not self.wanted() or memory_short() or _gone(self.me):
            self._stop_listening()
            return
        stamp = self.stamp()
        ed = self.editor
        if not _gone(ed) and self._made_for == stamp:
            if chapter_parts.built(ed):
                self._stop_listening()
            else:
                soon(lambda: self._next(ed), ed)
            return
        self.let_go()
        from src.ui.manuscript_editor import ChapterEditor
        me = self.me
        ed = ChapterEditor(None, me.project, manuscript=me.manuscript,
                           parent=me.editor_container)
        self.editor, self._made_for = ed, stamp
        self.made += 1
        soon(lambda: self._next(ed), ed)

    def _next(self, ed: Any) -> None:
        if ed is not self.editor or _gone(ed) or chapter_parts.built(ed):
            return
        if self._made_for != self.stamp() or memory_short():
            self.let_go()                                 # built again when quiet
            ce = getattr(self.me, "current_chapter_editor", None)
            if ce is not None and not _gone(ce) and not memory_short():
                self._watch(ce)
            return
        wait = self._quiet_for()
        if wait > 0:
            soon(lambda: self._next(ed), ed, ms=max(1, int(wait * 1000)))
            return
        chapter_parts.step(ed)
        if not chapter_parts.built(ed):
            soon(lambda: self._next(ed), ed)
        else:
            self._stop_listening()                       # ready: nothing more to wait for

    def _stop_listening(self) -> None:
        """The keys are listened for only until the editor built ahead is
        ready; while it waits, typing passes no filter of its."""
        heard, self._listening = self._listening, None
        if heard is None:
            return
        editor, listener = heard
        if not _gone(editor) and not _gone(listener):
            editor.removeEventFilter(listener)
            listener.deleteLater()

    # ── letting go ───────────────────────────────────────────────────

    def _drop(self, ed: Any) -> None:
        if _gone(ed):
            return
        from src.ui.kept import let_go
        ed.hide()
        let_go(ed)                                       # deleteLater, as an old editor

    def let_go(self) -> None:
        """The editor built ahead deleted, and nothing waited for."""
        ed, self.editor, self._made_for = self.editor, None, None
        self._watching = None
        self._stop_listening()
        if ed is not None:
            self._drop(ed)


def of(manuscript_editor: Any) -> Spare:
    """``manuscript_editor``'s spare, made when first asked for."""
    spare = getattr(manuscript_editor, "_spare", None)
    if spare is None:
        spare = manuscript_editor._spare = Spare(manuscript_editor)
    return spare


def let_go_of(owner: Any) -> None:
    """The call line for every way out: ``owner`` is a manuscript editor, or
    a main window holding one. Nothing if no spare was ever made."""
    me = getattr(owner, "manuscript_editor", owner)
    spare = getattr(me, "_spare", None)
    if spare is not None:
        spare.let_go()

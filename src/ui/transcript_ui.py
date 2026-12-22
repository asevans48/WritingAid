"""Bring in a transcript, on screen (piece G.8).

The reading is ``src/data/transcript_import.py`` (no Qt). This module puts
it where a new part is made, shows what will be made first, and makes it:

* **Where:** the tree's right-click on a Podcast or Video series
  manuscript, **＋ New episode from a transcript…** (in the manuscript's
  own words: "＋ New video from a transcript…"), just above ＋ New
  novella…; and the same entry on one of its parts' right-click (the new
  part still goes at the end). A manuscript of any other kind has no entry.
* **First a preview** ("Bring in a transcript"), after the file is chosen
  (``.srt``, ``.vtt``, plain text or Word): the file, its length and its
  words; the title (the file's name, to change); each speaker found, with
  how much they say, matched to a known person (Host, Guest, a character)
  when the label is one, else **Leave as written**, or **New person…** (a
  name asked for; added to Characters / People when brought in); **Times**:
  a heading every 1, 2, 5 or 10 minutes, or none (only when the file has
  times); what will be made; and the first lines as they will be. **Cancel
  changes nothing.**
* **Bring it in** makes a **new** part at the end of the manuscript (never
  over one), saves the project as making any part does, opens it and puts
  the text in through the editor (one edit: Ctrl+Z empties it again; the
  normal save keeps it; rule 15). Its status on the series page is
  **Recorded** (F.13). The checks for the ear start off for it (it was
  said, not written to be said): ✓ Checks ▾ ▸ Style checks has **Check
  this transcript for the ear too** while it is open. The other checks run.

A file that cannot be read is refused in a box with a plain sentence, and
nothing is made. No model; no audio is read.
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QGridLayout, QHBoxLayout, QInputDialog, QLabel,
    QLineEdit, QMenu, QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)

from src.data import script_marks as sm
from src.data import transcript_import as ti
from src.models import project_kind as pk

TITLE = "Bring in a transcript"
EAR_ENTRY = "Check this transcript for the ear too"
EAR_TIP = ("It was said, not written to be said, so the checks for the ear (above) start "
           "off for it. Tick to run the ones ticked above on this transcript too.")
UNSAVED_TIP = "Save the project first: the new part is kept with the project."
LEAVE = ""
NEW = "\x00new"
PREVIEW_LINES = 14


def entry_text(project: Any, scope: Optional[str]) -> str:
    return f"＋ New {_word(project, scope)} from a transcript…"


def _word(project: Any, scope: Optional[str], key: str = "chapter", plural: bool = False,
          capital: bool = False) -> str:
    with pk.as_manuscript(project, scope):
        return pk.word(project, key, plural, capital=capital)


def offered(project: Any, scope: Optional[str]) -> bool:
    """A Podcast or Video series manuscript (whatever the project's kind)."""
    if project is None or not hasattr(project, "get_manuscript_for"):
        return False
    try:
        return sm.draws(pk.kind_of(project, scope))
    except Exception:
        return False


def _tip(project: Any, scope: Optional[str]) -> str:
    word = _word(project, scope)
    where = _word(project, scope, "manuscript")
    return (f"{entry_text(project, scope)[2:]} Bring in a transcript (.srt, .vtt, plain text "
            f"or Word) as a new {word} at the end of this {where}: you see the speakers, "
            "the length and what will be made first, and nothing changes until you agree.")


# ── Patched in tests ───────────────────────────────────────────────────

def pick_file(parent: Any) -> str:
    path, _ = QFileDialog.getOpenFileName(parent, TITLE, "", ti.OPEN_FILTER)
    return path or ""


def tell(parent: Any, text: str) -> None:
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:
        return
    QMessageBox.warning(parent, TITLE, text)


def ask_name(parent: Any, suggested: str) -> str:
    name, ok = QInputDialog.getText(parent, "New person", "Their name, as it should be "
                                    "written:", text=suggested)
    return name.strip() if ok else ""


def run_dialog(dlg: "PreviewDialog") -> bool:
    return dlg.exec() == QDialog.DialogCode.Accepted


# ── Menus ──────────────────────────────────────────────────────────────

def add_to_manuscript_menu(tree: Any, menu: QMenu, scope: Optional[str],
                           actions: Dict[Any, Any]) -> Optional[Any]:
    """The call line in ``ManuscriptTree._manuscript_menu``: the entry,
    for a Podcast or Video series manuscript, before ＋ New novella…."""
    try:
        project = tree._project()
        if not offered(project, scope):
            return None
        a = menu.addAction(entry_text(project, scope))
        a.setToolTip(_tip(project, scope))
        a.setData("own words")
        if not getattr(project, "project_path", None):
            a.setEnabled(False)
            a.setToolTip(UNSAVED_TIP)
        actions[a] = lambda: start(tree, scope)
        return a
    except Exception as e:                       # the menu still opens
        print(f"[transcript] no entry: {e}")
        return None


def add_to_chapter_menu(tree: Any, menu: QMenu) -> Optional[Any]:
    """The tree's chapter right-click (the call in
    ``manuscript_tree.add_move_menu``): the same entry, for the part's
    manuscript; the new part goes at its end."""
    try:
        project = tree._project()
        target = getattr(tree, "_menu_target", None)
        if project is None or target is None:
            return None
        scope = target[0]
        if not offered(project, scope):
            return None
        a = menu.addAction(entry_text(project, scope))
        a.setToolTip(_tip(project, scope))
        a.setData("own words")
        if not getattr(project, "project_path", None):
            a.setEnabled(False)
            a.setToolTip(UNSAVED_TIP)
        from src.ui.soon import soon
        a.triggered.connect(lambda _=False, s=scope: soon(lambda: _start_later(tree, s), tree))
        return a
    except Exception as e:
        print(f"[transcript] no entry: {e}")
        return None


def _start_later(tree: Any, scope: Optional[str]) -> None:
    try:
        start(tree, scope)
    except Exception as e:                       # never escape a slot
        print(f"[transcript] not brought in: {e}")


# ── The preview ────────────────────────────────────────────────────────

class PreviewDialog(QDialog):
    """What will be made, before anything is: the speakers, the length, the
    times, the title and the first lines. Accept to bring it in."""

    def __init__(self, parent: Any, project: Any, scope: Optional[str],
                 transcript: ti.Transcript):
        super().__init__(parent)
        self.project, self.scope, self.t = project, scope, transcript
        self.setWindowTitle(TITLE)
        self.new_names: Dict[str, str] = {}
        self.combos: Dict[str, QComboBox] = {}
        from src.ui.ui_kit import DIALOG_MARGIN, GAP, main_button, section_header, text_style
        lay = QVBoxLayout(self)
        lay.setContentsMargins(DIALOG_MARGIN, DIALOG_MARGIN, DIALOG_MARGIN, DIALOG_MARGIN)
        lay.setSpacing(GAP)
        self.about = QLabel()
        self.about.setWordWrap(True)
        lay.addWidget(self.about)

        row = QHBoxLayout()
        row.addWidget(QLabel("Title:"))
        self.title = QLineEdit(ti.title_for(transcript))
        self.title.setToolTip(f"The new {self.word}'s title (you can rename it later)")
        row.addWidget(self.title, 1)
        lay.addLayout(row)

        speakers = transcript.speakers()
        lay.addWidget(section_header(f"Speakers found ({len(speakers)})" if speakers
                                     else "Speakers"))
        if not speakers:
            none = QLabel("No speaker labels in this file: its words come in without labels. "
                          "Label speakers afterwards with 🎬 Cue or speaker ▸ Speaker.")
            none.setWordWrap(True)
            none.setStyleSheet(text_style("ink_faint"))
            lay.addWidget(none)
        grid = QGridLayout()
        grid.setHorizontalSpacing(GAP * 2)
        for i, (key, label, turns, words) in enumerate(speakers):
            name = QLabel(f"<b>{_esc(label)}</b>")
            name.setToolTip(label)
            grid.addWidget(name, i, 0)
            said = QLabel(f"{turns} turn{'s' if turns != 1 else ''}, {words:,} word"
                          f"{'s' if words != 1 else ''}")
            said.setStyleSheet(text_style("ink_faint"))
            grid.addWidget(said, i, 1)
            grid.addWidget(self._speaker_combo(key, label), i, 2)
        grid.setColumnStretch(2, 1)
        lay.addLayout(grid)

        times = QHBoxLayout()
        times.addWidget(QLabel("Times:"))
        self.every = QComboBox()
        for secs in ti.EVERY_CHOICES:
            m = secs // 60
            self.every.addItem(f"A heading every {m} minute{'s' if m != 1 else ''}", secs)
        self.every.addItem("None", 0)
        self.every.setCurrentIndex(self.every.findData(ti.DEFAULT_EVERY))
        self.every.setToolTip("The file's times, kept as section headings (## 5:02) every few "
                              "minutes, or none")
        times.addWidget(self.every, 1)
        self.no_times = QLabel("No times in this file.")
        self.no_times.setStyleSheet(text_style("ink_faint"))
        times.addWidget(self.no_times)
        has = transcript.has_times
        self.every.setVisible(has)
        self.no_times.setVisible(not has)
        if not has:
            self.every.setCurrentIndex(self.every.findData(0))
        lay.addLayout(times)

        lay.addWidget(section_header("What will be made"))
        self.made = QLabel()
        self.made.setWordWrap(True)
        lay.addWidget(self.made)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setToolTip("The first lines of the new part, as they will be")
        self.preview.setMinimumHeight(self.fontMetrics().lineSpacing() * 5)
        lay.addWidget(self.preview, 1)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(self.cancel_btn)
        self.ok_btn = main_button("Bring it in")
        self.ok_btn.setToolTip(f"Bring it in: make the new {self.word} at the end of "
                               f"{self.where} and put the transcript in it")
        self.ok_btn.setDefault(True)
        self.ok_btn.clicked.connect(self.accept)
        buttons.addWidget(self.ok_btn)
        lay.addLayout(buttons)

        self.every.currentIndexChanged.connect(lambda _i: self.refresh())
        self.title.textChanged.connect(lambda _t: self.refresh())
        self.refresh()
        from src.ui.ui_kit import scroll_dialog
        scroll_dialog(self, 680, 620)

    # The words of the manuscript the part goes into.
    @property
    def word(self) -> str:
        return _word(self.project, self.scope)

    @property
    def where(self) -> str:
        try:
            return self.project.scope_label(self.scope)
        except Exception:
            return _word(self.project, self.scope, "manuscript")

    def _speaker_combo(self, key: str, label: str) -> QComboBox:
        box = QComboBox()
        box.addItem(f"Leave as written (“{label}”)", LEAVE)
        for shown, written in sm.choices(self.project):
            box.addItem(shown if shown.upper() == written else f"{shown} ({written})", written)
        box.addItem("New person…", NEW)
        box.setToolTip("Who this is: a known person (their label is written the way the "
                       "script's speakers are), a new person, or the label left as written "
                       "(not read as a speaker until it is a person's name)")
        default = ti.default_label(self.project, label)
        at = box.findData(default) if default else 0
        box.setCurrentIndex(max(0, at))
        box.setProperty("last", box.currentIndex())
        box.currentIndexChanged.connect(lambda i, k=key, b=box: self._picked(k, b, i))
        self.combos[key] = box
        return box

    def _picked(self, key: str, box: QComboBox, index: int) -> None:
        if box.itemData(index) == NEW:
            raw = next((lab for k, lab, _t, _w in self.t.speakers() if k == key), key)
            name = ask_name(self, self.new_names.get(key) or ti.new_person_name(raw))
            if not name:
                box.blockSignals(True)
                box.setCurrentIndex(int(box.property("last") or 0))
                box.blockSignals(False)
                return
            self.new_names[key] = name
            box.setItemText(index, f"New person: {name}")
        box.setProperty("last", index)
        self.refresh()

    def labels(self, made: Optional[Dict[str, str]] = None) -> Dict[str, Optional[str]]:
        """Each speaker's key → the label to write (None: as written).
        ``made``: a new person's name → their label, once added."""
        out: Dict[str, Optional[str]] = {}
        for key, box in self.combos.items():
            data = box.currentData()
            if data == NEW:
                name = self.new_names.get(key, "")
                out[key] = (made or {}).get(name) or (name.split()[0].upper() if name else None)
            else:
                out[key] = data or None
        return out

    def choice(self) -> Tuple[str, Dict[str, Optional[str]], int, Dict[str, str]]:
        """(title, labels, every, {key: new person's name})."""
        names = {k: n for k, n in self.new_names.items()
                 if self.combos.get(k) is not None and self.combos[k].currentData() == NEW}
        return (self.title.text().strip() or ti.title_for(self.t), self.labels(),
                int(self.every.currentData() or 0), names)

    def refresh(self) -> None:
        text = ti.build(self.project, self.t, self.labels(), int(self.every.currentData() or 0))
        with pk.as_manuscript(self.project, self.scope):
            secs, own = ti.length_seconds(self.project, self.t, text)
            from src.data import runtime
            pace = runtime.pace(self.project)
        words = self.t.words()
        what = ti.FORMATS.get(self.t.format, self.t.format)
        length = sm.fmt_length(secs) if secs >= 60 else f"{secs} s"
        self.about.setText(
            f"<b>{_esc(self.t.name or 'The file')}</b> · {what} · {words:,} spoken words · "
            + (f"{length} by its own times." if own else
               f"about {length} at your pace of {pace} words a minute."))
        ms = self.project.get_manuscript_for(self.scope)
        n = len(getattr(ms, "chapters", []) or []) + 1
        title = self.title.text().strip() or ti.title_for(self.t)
        new = [n for k, n in self.choice()[3].items()]
        people = _word(self.project, self.scope, "characters", capital=True)
        said = (f"A new {self.word}, {n}. “{_esc(title)}”, at the end of {_esc(self.where)}, "
                "marked <b>Recorded</b> on the series page. The checks for the ear start off "
                "for it (it was said, not written to be said); the other checks run. "
                f"Nothing already in the {_word(self.project, self.scope, 'manuscript')} "
                "changes.")
        if new:
            said += (f" Added to {people}: " + ", ".join(_esc(x) for x in new) + ".")
        self.made.setText(said)
        lines = text.split("\n")
        shown = "\n".join(lines[:PREVIEW_LINES])
        if len(lines) > PREVIEW_LINES:
            shown += f"\n… ({len(lines) - PREVIEW_LINES:,} more lines)"
        self.preview.setPlainText(shown)


def _esc(text: str) -> str:
    import html
    return html.escape(text or "")


# ── Bringing it in ─────────────────────────────────────────────────────

def _add_people(me: Any, project: Any, names: Dict[str, str]) -> Tuple[Dict[str, str], List[Any]]:
    """Each new person's name → the label written for them; the Characters
    added (an existing one of that name is used, not added again)."""
    from src.models.project import Character
    cw = _characters_widget(me)
    if cw is not None:
        try:
            from src.ui import project_screens
            if project_screens.filled(me.window(), project_screens.CHARACTERS):      # SP.12
                project.characters = cw.get_data()     # as the save collects it
        except Exception:
            cw = None
    added = []
    for name in dict.fromkeys(names.values()):
        if not any((getattr(c, "name", "") or "").strip().lower() == name.lower()
                   for c in project.characters):
            c = Character(id=str(uuid.uuid4()), name=name, character_type="minor")
            project.characters.append(c)
            added.append(c)
    choices = sm.choices(project)
    labels = {name: next((w for shown, w in choices if shown.lower() == name.lower()),
                         name.split()[0].upper())
              for name in names.values()}
    if added and cw is not None:
        try:
            cw.load_data(project.characters)
        except Exception as e:
            print(f"[transcript] characters list not redrawn: {e}")
    return labels, added


def _characters_widget(me: Any) -> Any:
    try:
        win = me.window()
        return getattr(win, "characters_widget", None)
    except Exception:
        return None


def start(tree: Any, scope: Optional[str], path: str = "") -> Optional[Any]:
    """Choose a file, show the preview, and on Bring it in make the new
    part. Returns the new Chapter, or None when nothing was made."""
    me, project = tree.me, tree._project()
    if not offered(project, scope) or not getattr(project, "project_path", None):
        return None
    path = path or pick_file(me)
    if not path:
        return None
    try:
        t = ti.read_file(path, project)
    except ti.TranscriptError as e:
        tell(me, str(e))
        return None
    dlg = PreviewDialog(me, project, scope, t)
    try:
        if not run_dialog(dlg):
            return None                          # Cancel: nothing has changed
        title, labels, every, names = dlg.choice()
    finally:
        dlg.deleteLater()
    if project.get_manuscript_for(scope) is None:
        tree.announce("That manuscript is no longer in the project. Nothing was made.",
                      undo=False)
        return None
    try:
        me._flush_current_chapter()
    except Exception:
        pass
    before_people = list(project.characters)
    made_labels, added = _add_people(me, project, names)
    for key, name in names.items():
        labels[key] = made_labels.get(name) or labels.get(key)
    from src.models.project import Chapter
    ms = project.get_manuscript_for(scope)
    ch = Chapter(id=str(uuid.uuid4()), number=len(ms.chapters) + 1, title=title,
                 folder_root=ms.folder_root)
    ms.chapters.append(ch)
    try:
        project.save_project(project.project_path)
    except Exception as e:                       # nothing half-made
        ms.chapters = [c for c in ms.chapters if c.id != ch.id]
        project.characters[:] = before_people
        tell(me, f"The new {_word(project, scope)} could not be saved, so it was not made."
                 f"\n\n{e}")
        return None
    from src.data import series_status
    series_status.set_status(project, ch.id, series_status.RECORDED)
    ti.mark(project, ch.id, t.format)
    text = ti.build(project, t, labels, every)
    if (scope or None) == tree._active():
        try:
            me._rebuild_chapter_list()
        except Exception:
            pass
    tree.rebuild()
    tree.open_chapter(scope, ch.id)
    from PyQt6.QtWidgets import QApplication
    QApplication.processEvents()
    ce = getattr(me, "current_chapter_editor", None)
    from src.ui import adaptation_ui
    opened = ce is not None and getattr(getattr(ce, "chapter", None), "id", None) == ch.id
    if not opened or ce.editor.toPlainText() != "" or not adaptation_ui.put_in(ce, "", text):
        QApplication.clipboard().setText(text)
        tree.announce(f"The new {_word(project, scope)} “{title}” was made but could not be "
                      "opened, so the transcript is on the clipboard to paste into it.",
                      undo=False)
        return ch
    attach(ce)
    try:
        ce.content_changed.emit()
    except Exception:
        pass
    words = sm.spoken_words(project, text)
    with pk.as_manuscript(project, scope):
        secs, _own = ti.length_seconds(project, t, text)
    length = sm.fmt_length(secs) if secs >= 60 else f"{secs} s"
    tree.announce(
        f"Made {_word(project, scope)} {ch.number} “{title}” from the transcript: {words:,} "
        f"words, {length}, marked Recorded. The checks for the ear are off for it to start "
        "(✓ Checks ▾ ▸ Style checks turns them on). Ctrl+Z in Write empties it again."
        + (f" Added to {_word(project, scope, 'characters', capital=True)}: "
           + ", ".join(c.name for c in added) + "." if added else ""),
        undo=False)
    return ch


# ── The checks for the ear, for a transcript ───────────────────────────

def _hl(ce: Any):
    return getattr(getattr(ce, "editor", None), "writing_highlighter", None)


def attach(ce: Any) -> bool:
    """After a part's text is put in the editor (the call line in
    ``ChapterEditor._populate_chapter_fields``): the checks for the ear are
    off for a transcript that has not had them turned on. False (and
    nothing read) for any other part."""
    hl = _hl(ce)
    if hl is None:
        return False
    off = False
    try:
        project = getattr(ce, "project", None)
        chapter = getattr(ce, "chapter", None)
        if project is not None and chapter is not None and sm.applies(project):
            off = ti.ear_off(project, chapter.id)
    except Exception as e:
        print(f"[transcript] {e}")
    was = bool(getattr(hl, "_ear_off", False))
    hl._ear_off = off
    if was != off:
        _redraw(hl)
    return off


def _redraw(hl: Any) -> None:
    try:
        from src.utils.editor_flags import CheckMode
        if getattr(hl, "_style_mode", CheckMode.OFF) != CheckMode.OFF:
            hl.rehighlight()
    except Exception as e:
        print(f"[transcript] not redrawn: {e}")


def add_to_style_menu(chapter_editor: Any, sub: QMenu, actions: Dict[str, Any]) -> Any:
    """The call line in ``style_checks_menu.install``: **Check this
    transcript for the ear too**, after the ear switches, shown only while
    a transcript is open."""
    from PyQt6.QtGui import QAction
    from src.utils.ear_checks import EAR_KINDS
    act = QAction(EAR_ENTRY, sub)
    # A tick only while shown: hidden, it is not one of the menu's switches.
    act.setToolTip(EAR_TIP)
    act.setVisible(False)
    last = actions.get(EAR_KINDS[-1])
    items = sub.actions()
    before = None
    if last is not None and last in items and items.index(last) + 1 < len(items):
        before = items[items.index(last) + 1]
    if before is not None:
        sub.insertAction(before, act)
    else:
        sub.addAction(act)
    act.toggled.connect(lambda on: _safe(set_ear, chapter_editor, on))

    def refresh() -> None:
        project = getattr(chapter_editor, "project", None)
        chapter = getattr(chapter_editor, "chapter", None)
        shown = bool(project is not None and chapter is not None and sm.applies(project)
                     and ti.is_transcript(project, chapter.id))
        act.setVisible(shown)
        act.setCheckable(shown)
        if shown:
            act.blockSignals(True)
            act.setChecked(not ti.ear_off(project, chapter.id))
            act.blockSignals(False)
    sub.aboutToShow.connect(lambda: _safe(refresh))
    chapter_editor._transcript_ear_action = act
    return act


def set_ear(chapter_editor: Any, on: bool) -> bool:
    """Turn the checks for the ear on (or off) for the open transcript."""
    project = getattr(chapter_editor, "project", None)
    chapter = getattr(chapter_editor, "chapter", None)
    if project is None or chapter is None:
        return False
    done = ti.set_ear(project, chapter.id, on)
    attach(chapter_editor)
    return done


def _safe(fn, *args) -> Any:
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot (rule 7)
        print(f"[transcript] {e}")
        return None


__all__ = ("TITLE", "EAR_ENTRY", "entry_text", "offered", "pick_file", "tell", "ask_name",
           "run_dialog", "add_to_manuscript_menu", "add_to_chapter_menu", "PreviewDialog",
           "start", "attach", "add_to_style_menu", "set_ear")

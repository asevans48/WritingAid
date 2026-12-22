"""People: Story ▸ Characters for a true story (piece F.9).

In a true story the characters are real people. The Characters screen is
the same screen with the same analysis (P.8's Across the book, the
Strengthen scan), named **People**, and each person's page gains what a
real person needs, in one group under Basic Information:

* **Role in the story** — what they are to it ("the council clerk who
  kept the minutes");
* **On the record** — what they said or did on the record;
* **Source** — their source in the sources list (F.7), or ＋ a new one
  with their name; a deleted source shows as "(source deleted)";
* **Say it as** — how to say the name aloud (Video series and Podcast
  only: F.5 left it here).

The fiction-only parts, **Story Arc Engine** (want, need, lie, ghost, arc
type) and **Backstory** (invented history), are hidden, not deleted: their
contents stay on the character, and come back when the tick or the kind
does. One line under the group says so. S.1 (the writer's answer to F.9
(b)): the picture's AI **Generate** (and the type it generates) is hidden
too, as a made-up picture of a real person; **Upload** stays.

Stored in ``<project>.kind.json`` by character id (``people_timeline``),
never on ``Character``; a source is kept as its id only, so its private
details stay in ``sources.json``. Nothing here is sent to a model.

**A project that is not a true story gets none of this:** ``attach``
returns before building anything, and the list's words are the ones the
screen gives.
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (
    QComboBox, QFormLayout, QGroupBox, QLabel, QLineEdit, QTextEdit, QWidget,
)

from src.data import people_timeline as pt
from src.models import project_kind as pk
from src.ui.kind_words import kids

FICTION_ONLY = ("Story Arc Engine", "Backstory")       # group titles start with these
GROUP_TITLE = "Real person"
HIDDEN_NOTE = ("Arc, backstory and a generated picture are for invented characters: "
               "hidden for a real person, and kept. Upload a real picture instead.")
NEW_SOURCE = "new"
_ORIGINAL = "people_ui_original"


def _project(widget: Any) -> Any:
    p = getattr(widget, "_project", None)
    return p if p is not None else pk.current()


def applies(project: Any) -> bool:
    return pt.applies(project)


def spoken(project: Any) -> bool:
    try:
        from src.data import runtime
        return runtime.timed(project)
    except Exception:
        return False


# ── Words on the list (Characters → People) ────────────────────────────

def words(project: Any) -> dict:
    """The list's words for this project: today's for any project that is
    not a true story."""
    project = pk.current() if project is None else project
    if not applies(project):
        return {"list": "Characters", "empty": "Select or add a character",
                "new_title": "New Character", "new_ask": "Enter character name:"}
    return {"list": pk.word(project, "characters", capital=True),
            "empty": "Select or add a person",
            "new_title": "New Person", "new_ask": "Their name:"}


def apply_list(chars_widget: Any) -> None:
    """The list's heading and empty page in the project's words (and back)."""
    project = _project(chars_widget)
    w = words(project)
    for lab in kids(chars_widget, QLabel):
        if lab.property(_ORIGINAL) is None and lab.text() == "Characters":
            lab.setProperty(_ORIGINAL, "Characters")
        if lab.property(_ORIGINAL) == "Characters" and lab.text() != w["list"]:
            lab.setText(w["list"])
    page = chars_widget.details_scroll.widget() if hasattr(chars_widget, "details_scroll") else None
    if isinstance(page, QLabel) and page.text() in ("Select or add a character",
                                                    "Select or add a person"):
        page.setText(w["empty"])


# ── A person's page ────────────────────────────────────────────────────

def _fiction_groups(char_widget: QWidget):
    return [g for g in kids(char_widget, QGroupBox)
            if any(g.title().startswith(t) for t in FICTION_ONLY)]


class PersonPart(QGroupBox):
    """The group of a real person's fields on their page."""

    def __init__(self, char_widget: Any, project: Any):
        super().__init__(GROUP_TITLE)
        self.setObjectName("realPerson")
        self.char_widget = char_widget
        self.project = project
        self.cid = str(getattr(char_widget.character, "id", "") or "")
        stored = pt.person(project, self.cid)
        form = QFormLayout(self)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)

        self.role_edit = QLineEdit(stored["role"])
        self.role_edit.setPlaceholderText("What they are to this story: the clerk who kept the minutes")
        self.role_edit.editingFinished.connect(self.save)
        form.addRow("Role in the story:", self.role_edit)

        self.record_edit = QTextEdit()
        self.record_edit.setAcceptRichText(False)
        self.record_edit.setPlainText(stored["on_record"])
        self.record_edit.setPlaceholderText("What they said or did on the record: "
                                            "statements, votes, documents")
        from src.ui.ui_kit import grow_with_text
        grow_with_text(self.record_edit, 5)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(700)
        self._timer.timeout.connect(self.save)
        self.record_edit.textChanged.connect(self._timer.start)
        form.addRow("On the record:", self.record_edit)

        self.source_combo = QComboBox()
        from src.ui import source_words                    # Z.11b: a paper's word
        self.source_combo.setToolTip(source_words.say(
            project, "Their source in the sources list (Revise ▸ Attributions ▸ Sources). "
            "Only the link is kept here: how to reach them and your notes stay in the "
            "sources list, on this computer."))
        self._fill_sources(stored["source"])
        self.source_combo.activated.connect(self._source_chosen)
        form.addRow(source_words.say(project, "Source:"), self.source_combo)

        self.say_edit = None
        if spoken(project) or stored["say_as"]:
            self.say_edit = QLineEdit(stored["say_as"])
            self.say_edit.setPlaceholderText("How to say the name aloud: shi-VAWN")
            self.say_edit.editingFinished.connect(self.save)
            form.addRow("Say it as:", self.say_edit)

        from src.ui import asked_for_comment_ui          # G.10: right of reply
        self.asked = asked_for_comment_ui.attach(self, form)

        note = QLabel(HIDDEN_NOTE)
        note.setWordWrap(True)
        from src.ui.ui_kit import PALETTE
        note.setStyleSheet(f"color: {PALETTE['ink_faint']}; font-size: 11px;")
        form.addRow(note)
        self.note = note

    def _fill_sources(self, current: str) -> None:
        from src.data import sources_store as store
        c = self.source_combo
        c.blockSignals(True)
        c.clear()
        c.addItem("— none —", "")
        known = set()
        try:
            rows = store.sources(self.project)
        except Exception:
            rows = []
        rows = sorted(rows, key=lambda s: (s.get("type") != "person", store.shown_name(s).lower()))
        for s in rows:
            c.addItem(f"{store.shown_name(s)} · {store.type_word(s)}", s.get("id", ""))
            known.add(s.get("id", ""))
        if current and current not in known:
            c.addItem(pt.DELETED_SOURCE, current)
        c.addItem("＋ New source with this name", NEW_SOURCE)
        at = c.findData(current) if current else 0
        c.setCurrentIndex(max(0, at))
        c.blockSignals(False)

    def _source_chosen(self, _index: int) -> None:
        if self.source_combo.currentData() == NEW_SOURCE:
            from src.data import sources_store as store
            name = (self.char_widget.name_edit.text() or "").strip() or \
                getattr(self.char_widget.character, "name", "")
            s = store.add(self.project, name, "person")
            self._fill_sources(s.get("id", "") if s else "")
        self.save()

    def values(self) -> dict:
        data = self.source_combo.currentData()
        out = {"role": self.role_edit.text(), "on_record": self.record_edit.toPlainText(),
               "source": data if data and data != NEW_SOURCE else ""}
        if self.say_edit is not None:
            out["say_as"] = self.say_edit.text()
        return out

    def save(self) -> bool:
        try:
            self._timer.stop()
            self.asked.save()                        # G.10: its last change first
            return pt.set_person(self.project, self.cid, **self.values())
        except RuntimeError:                       # the page was closed meanwhile
            return False


def hide_generate(char_widget: Any) -> None:
    """The picture's AI Generate and its Type row, hidden (not removed) for
    a real person (S.1); Upload stays."""
    btn = getattr(char_widget, "generate_btn", None)
    if btn is not None:
        btn.setVisible(False)
    combo = getattr(char_widget, "image_type_combo", None)
    if combo is not None:
        combo.setVisible(False)
        box = combo.parentWidget()
        for lab in (kids(box, QLabel) if box is not None else []):
            if lab.text() == "Type:":
                lab.setVisible(False)


def attach(char_widget: Any) -> Optional[PersonPart]:
    """One call line at the end of ``CharacterWidget.__init__``: for a true
    story, the person's fields and the fiction-only parts hidden; for any
    other project nothing is built and nothing changes."""
    project = _project(char_widget)
    if not applies(project):
        return None
    try:
        info = next(g for g in kids(char_widget, QGroupBox)
                    if g.title() == "Basic Information")
        layout = info.parentWidget().layout()
        part = PersonPart(char_widget, project)
        layout.insertWidget(layout.indexOf(info) + 1, part)
        for g in _fiction_groups(char_widget):
            g.setVisible(False)
        hide_generate(char_widget)
        keep = char_widget.save_to_model

        def save_to_model(_keep=keep, _part=part):
            _keep()
            _part.save()
        char_widget.save_to_model = save_to_model
        char_widget.person_part = part
        return part
    except Exception as e:                          # a page never breaks over this
        print(f"[people] not shown: {e}")
        return None

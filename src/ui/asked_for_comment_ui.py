"""Asked for comment, on a real person's page (piece G.10).

In a true story, Story ▸ People ▸ a person's **Real person** group (F.9)
gains one row, **Asked for comment**: a short list, one entry each time the
writer asked the person to answer what the story says about them:

* **Asked on** (a date, as typed), **How** (email, phone, at the meeting:
  private, never in an export or sent to a model), **About** (what they
  were asked to answer);
* **Answer**: No reply yet · Declined to comment · Replied (and **on** what
  date);
* **Say so in the article**: offers "Dana Shaw did not reply to a request
  for comment." (or "… declined to comment.") beside each allegation
  against them in Revise ▸ Critique ▸ Claims ▸ Right of reply, to insert
  there. The app inserts nothing by itself;
* **Remove** (asks first).

**＋ Asked for comment** (a link) adds one, dated today. "Not asked yet."
when there are none. Stored by ``right_of_reply`` in ``kind.json`` with the
person's other fields, only once one is added. Lines and links: no button.
"""

from __future__ import annotations

from typing import Any, Dict, List

from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout,
    QWidget,
)

from src.data import right_of_reply as rr
from src.ui import ui_kit
from src.ui.ui_kit import GAP, PALETTE

ADD = "＋ Asked for comment"
HOW_TIP = ("How you reached them. Private: kept on this computer, never in an export and never "
           "sent to a model.")
SAY_SO = "Say so in the article"
SAY_SO_TIP = ("Offers a sentence for the article, “{name} did not reply to a request for "
              "comment.” (or “… declined to comment.”), beside each allegation against them "
              "in Revise ▸ Critique ▸ Claims ▸ Right of reply, for you to insert. Nothing is "
              "inserted for you, and how you reached them is never said.")


def _link(text: str, tip: str = "") -> QLabel:
    lab = QLabel(f"<a href='x'>{text}</a>")
    lab.setToolTip(tip or text)
    lab.setStyleSheet("font-size: 12px;")
    return lab


class RequestRow(QFrame):
    """One request for comment."""

    def __init__(self, part: "AskedPart", row: Dict[str, Any]):
        super().__init__()
        self.part = part
        self.setObjectName("askedRequest")
        self.setStyleSheet(f"QFrame#askedRequest {{ border: 1px solid {PALETTE['border']}; "
                           "border-radius: 4px; }")
        form = QFormLayout(self)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setContentsMargins(GAP, GAP, GAP, GAP)
        self.on_edit = QLineEdit(row.get("on", ""))
        self.on_edit.setPlaceholderText("12 Nov 2026")
        self.on_edit.editingFinished.connect(part.save)
        form.addRow("Asked on:", self.on_edit)
        self.how_edit = QLineEdit(row.get("how", ""))
        self.how_edit.setPlaceholderText("email, phone, at the meeting (private)")
        self.how_edit.setToolTip(HOW_TIP)
        self.how_edit.editingFinished.connect(part.save)
        form.addRow("How:", self.how_edit)
        self.about_edit = QLineEdit(row.get("about", ""))
        self.about_edit.setPlaceholderText("what you asked them to answer")
        self.about_edit.editingFinished.connect(part.save)
        form.addRow("About:", self.about_edit)

        answer = QWidget()
        line = QHBoxLayout(answer)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(GAP)
        self.answer_combo = QComboBox()
        for value in rr.ANSWERS:
            self.answer_combo.addItem(rr.ANSWER_WORDS[value], value)
        self.answer_combo.setCurrentIndex(max(0, self.answer_combo.findData(
            row.get("answer", ""))))
        self.answer_combo.activated.connect(self._answer_chosen)
        line.addWidget(self.answer_combo)
        self.on_label = QLabel("on")
        line.addWidget(self.on_label)
        self.replied_edit = QLineEdit(row.get("replied_on", ""))
        self.replied_edit.setPlaceholderText("14 Nov 2026")
        self.replied_edit.editingFinished.connect(part.save)
        line.addWidget(self.replied_edit, 1)
        form.addRow("Answer:", answer)

        bottom = QHBoxLayout()
        bottom.setSpacing(GAP)
        self.say_so = QCheckBox(part.say_so_words())
        self.say_so.setChecked(bool(row.get("say_so")))
        self.say_so.setToolTip(SAY_SO_TIP.format(name=part.name() or "They"))
        self.say_so.toggled.connect(lambda *_: part.save())
        bottom.addWidget(self.say_so)
        bottom.addStretch(1)
        self.remove = _link("Remove", "Remove this request for comment (asks first)")
        self.remove.linkActivated.connect(lambda *_: part.remove(self))
        bottom.addWidget(self.remove)
        form.addRow(bottom)
        self._follow()

    def _answer_chosen(self, _i: int) -> None:
        self._follow()
        self.part.save()

    def _follow(self) -> None:
        replied = self.answer_combo.currentData() == rr.REPLIED
        self.on_label.setVisible(replied)
        self.replied_edit.setVisible(replied)
        self.say_so.setEnabled(not replied)

    def values(self) -> Dict[str, Any]:
        answer = self.answer_combo.currentData() or ""
        return {"on": self.on_edit.text(), "how": self.how_edit.text(),
                "about": self.about_edit.text(), "answer": answer,
                "replied_on": self.replied_edit.text() if answer == rr.REPLIED else "",
                "say_so": self.say_so.isChecked() and answer != rr.REPLIED}

    def is_empty(self) -> bool:
        v = self.values()
        return not any(v.get(k) for k in ("how", "about", "answer"))


class AskedPart(QWidget):
    """The list of requests for comment on a person's page."""

    def __init__(self, person_part: Any):
        super().__init__()
        self.person_part = person_part
        self.project = person_part.project
        self.cid = person_part.cid
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(GAP)
        self.rows_box = QVBoxLayout()
        self.rows_box.setSpacing(GAP)
        lay.addLayout(self.rows_box)
        self.none_label = QLabel("Not asked yet.")
        self.none_label.setStyleSheet(ui_kit.text_style("ink_faint"))
        lay.addWidget(self.none_label)
        self.add_link = _link(ADD, f"{ADD}: note that you asked them to answer what the story "
                                   "says about them, dated today")
        self.add_link.linkActivated.connect(lambda *_: self.add())
        lay.addWidget(self.add_link)
        self.rows: List[RequestRow] = []
        for r in rr.requests(self.project, self.cid):
            self._append(r)
        self._follow()

    def name(self) -> str:
        cw = getattr(self.person_part, "char_widget", None)
        edit = getattr(cw, "name_edit", None)
        try:
            typed = (edit.text() if edit is not None else "").strip()
        except RuntimeError:
            typed = ""
        return typed or str(getattr(getattr(cw, "character", None), "name", "") or "")

    def say_so_words(self) -> str:
        """"Say so in the article" (the part's word for another kind:
        "… in the episode")."""
        try:
            from src.models import project_kind as pk
            return f"Say so in the {pk.word(self.project, 'chapter')}"
        except Exception:
            return SAY_SO

    def _append(self, r: Dict[str, Any]) -> RequestRow:
        row = RequestRow(self, r)
        self.rows.append(row)
        self.rows_box.addWidget(row)
        return row

    def _follow(self) -> None:
        self.none_label.setVisible(not self.rows)

    def values(self) -> List[Dict[str, Any]]:
        return [r.values() for r in self.rows]

    def save(self) -> bool:
        try:
            return rr.set_requests(self.project, self.cid, self.values())
        except RuntimeError:                         # the page was closed meanwhile
            return False

    def add(self) -> RequestRow:
        row = self._append({"on": rr.today()})
        self._follow()
        rr.set_requests(self.project, self.cid, self.values())
        if self.isVisible():
            row.how_edit.setFocus()
        return row

    def remove(self, row: RequestRow) -> bool:
        if row not in self.rows:
            return False
        what = " ".join(x for x in (row.values().get("on", ""),
                                    row.values().get("about", "")) if x)
        if not ui_kit.confirm_delete(self, "request for comment", what, verb="Remove",
                                     empty=row.is_empty()):
            return False
        self.rows.remove(row)
        self.rows_box.removeWidget(row)
        row.setParent(None)
        row.deleteLater()
        self._follow()
        self.save()
        return True


def attach(person_part: Any, form: QFormLayout) -> AskedPart:
    """One call line in ``people_ui.PersonPart``: the row before its note."""
    part = AskedPart(person_part)
    form.addRow("Asked for comment:", part)
    return part

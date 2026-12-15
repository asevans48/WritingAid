"""What the last reply was given, as rows the writer can mark (piece X.5).

The chat's Preview had one block of text for what the search found
(``context_preview_dialog.build_rag_summary``). While the tick *Tune what
the app finds from my use* is on (``retrieval.marks.on``) and the chat has
had a reply that searched, :func:`for_preview` gives that tab as rows
instead, under the heading "What the last reply was given":

* each row: the item's kind and name, its first line, and two small text
  links, **Useful** and **Not for this** (a second click takes the mark
  back); on a narrow row the links say "Useful · Not this";
* under the rows: **Something missing? Find it…**, which opens a field in
  the same tab; what is typed is searched in the project's index
  (``retrieval.index.for_screen``), the matches listed by kind and name,
  and the one clicked is marked as one that should have been found;
* the text the tab showed before (what the message being typed would be
  given) stays below, under its own heading, so nothing is lost.

With the tick off, or before any reply, :func:`for_preview` gives None and
the tab reads as it always did. Nothing here asks the writer anything.

Also the main window's call lines after a chat reply (:func:`after_reply`)
and the chat rating's two facts (:func:`rating_bits`, :func:`rated`).
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QScrollArea,
    QSizePolicy, QTextEdit, QVBoxLayout, QWidget,
)

from src.ai.retrieval import marks
from src.ui.styles import T
from src.ui.ui_kit import ElidedLabel

HEADING = "What the last reply was given"
NOW_HEADING = "What your message now would be given"
MISSING = "Something missing? Find it…"
LONG = {marks.USEFUL: "Useful", marks.NOT_FOR: "Not for this"}
SHORT = {marks.USEFUL: "Useful", marks.NOT_FOR: "Not this"}
LINKS_TIP = ("Useful: this helped the reply.\nNot for this: it should not be given for this "
             "kind of question in this project; from the next search on it is left out here "
             "(the Preview then lists it, with Put back).\nClick a mark again to take it back.")
NARROW = 420                               # px: below this the links take their short words


# ── After a chat reply (main window's call line) ───────────────────────

def after_reply(w: Any, response: str) -> None:
    """A chat reply has landed: keep what it was given for the Preview, log
    it (tick on), and tell the chat's rating which record and model it was."""
    try:
        worker = getattr(w, "_chat_worker", None)
        plan = getattr(worker, "plan", None)
        if worker is None or plan is None:          # no model answered (rule 1's plain answer)
            return
        ctx = getattr(worker, "context", None) or {}
        found = ctx.get("_found") if isinstance(ctx, dict) else None
        project = getattr(w, "current_project", None)
        r = marks.new_reply(project, found, tier=str(getattr(plan, "tier", "") or ""),
                            response=response or "",
                            lookup_log=getattr(worker, "lookup_log", None))
        llm = getattr(plan, "llm", None)
        cw = getattr(w, "chat_widget", None)
        if cw is not None:
            from src.ai import own_machines
            from src.data import answer_scores
            cw._found_reply = {"record": r.id if r is not None else None,
                               "model": answer_scores.model_name(llm) if llm is not None else "",
                               "provider": own_machines._provider(llm) if llm is not None else ""}
    except Exception as e:                           # noqa: BLE001 — never breaks the chat
        print(f"[found rows] after the reply: {e}")


def rating_bits(chat_widget: Any) -> Dict[str, Any]:
    """The last reply's record id and the task's model, for the rating's
    metadata ({} when the chat has had no reply through a model)."""
    got = getattr(chat_widget, "_found_reply", None)
    return dict(got) if isinstance(got, dict) else {}


def rated(chat_widget: Any, rating: str) -> None:
    rid = rating_bits(chat_widget).get("record")
    if rid:
        marks.rated(rid, rating)


# ── The Preview's tab ──────────────────────────────────────────────────

def kind_word(kind: str, project: Any = None) -> str:
    """An item's kind, said for the writer (a chapter in the kind's own word)."""
    from src.ai import search_kinds as sk
    if kind in sk.CHAPTER:
        try:
            from src.models import project_kind
            one = project_kind.word(project, "chapter", capital=True) or "Chapter"
        except Exception:
            one = "Chapter"
        return {"chapter_key_point": f"{one} point", "chapter_planning": f"{one} plan"}.get(
            kind, one)
    if kind in sk.REFERENCE or kind == "library":
        return "Reference"
    return (kind or "item").replace("_", " ").capitalize()


def first_line(text: str, most: int = 160) -> str:
    """The item's first line of its own words (a "From Ch. 1:" line that
    only says where it is from is passed over)."""
    lines = [" ".join(x.split()) for x in (text or "").splitlines()]
    lines = [x for x in lines if x]
    if len(lines) > 1 and lines[0].endswith(":"):
        lines = lines[1:]
    if not lines:
        return ""
    line = lines[0]
    return line if len(line) <= most else line[:most - 1].rstrip() + "…"


class FoundRow(QFrame):
    """One found item: kind and name, first line, and the two links."""

    def __init__(self, reply: marks.Reply, item: Any, project: Any = None,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.reply, self.item = reply, item
        self.setObjectName("foundRow")
        self.setStyleSheet(f"#foundRow {{ border-bottom: 1px solid {T['border-subtle']}; }}")
        v = QVBoxLayout(self)
        v.setContentsMargins(4, 4, 4, 4)
        v.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(8)
        self.title = ElidedLabel(f"{kind_word(item.kind, project)} · {item.name or '(unnamed)'}",
                                 least_chars=8)
        self.title.setStyleSheet(f"color: {T['text-body-strong']}; font-weight: 600;")
        self.title.setToolTip(f"{kind_word(item.kind, project)} · {item.name or '(unnamed)'}")
        top.addWidget(self.title, 1)
        self.links = QLabel()
        self.links.setTextFormat(Qt.TextFormat.RichText)
        self.links.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                           | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        self.links.setToolTip(LINKS_TIP)
        self.links.linkActivated.connect(self._clicked)
        self.links.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        top.addWidget(self.links, 0, Qt.AlignmentFlag.AlignRight)
        v.addLayout(top)
        line = first_line(getattr(item, "text", ""))
        self.line = QLabel(line)
        self.line.setWordWrap(True)
        self.line.setStyleSheet(f"color: {T['text-soft']};")
        self.line.setVisible(bool(line))
        v.addWidget(self.line)
        self._short = False
        self._draw()

    def words(self) -> Dict[str, str]:
        return SHORT if self._short else LONG

    def _draw(self) -> None:
        now = marks.state(self.reply, self.item)
        parts = []
        for what in (marks.USEFUL, marks.NOT_FOR):
            word = self.words()[what]
            if now == what:
                parts.append(f"<a href='{what}'><b>✓ {word}</b></a>")
            else:
                parts.append(f"<a href='{what}'>{word}</a>")
        self.links.setText(" · ".join(parts))

    def _clicked(self, what: str) -> None:
        try:
            marks.mark(self.reply, self.item, what)
        except Exception as e:                       # noqa: BLE001
            print(f"[found rows] mark: {e}")
        self._draw()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        short = self.width() < NARROW
        if short != self._short:
            self._short = short
            self._draw()


WORD_HEAD = "At your word:"
PUT_BACK = "Put back"
WORD_TIP = ("What your own marks changed in this search: an item you marked Not for this was "
            "left out, and one you picked under Something missing was put first.\nPut back "
            "removes the mark, from the next search on.")


class WordLine(QLabel):
    """X.8: the last line of the Preview's rows: what was left out or put
    first at the writer's word, each with **Put back** (which removes the
    mark)."""

    def __init__(self, reply: marks.Reply, entries, project: Any = None,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.reply, self.entries, self.project = reply, list(entries), project
        self.done: set = set()
        self.setWordWrap(True)
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                     | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        self.setToolTip(f"{WORD_HEAD} {PUT_BACK}\n\n{WORD_TIP}")
        self.setStyleSheet(f"color: {T['text-soft']}; margin-top: 4px;")
        self.linkActivated.connect(self._clicked)
        self._draw()

    def _draw(self) -> None:
        import html
        bits = []
        for n, e in enumerate(self.entries):
            what = "left out" if e.get("what") == "left out" else "put first"
            name = html.escape(f"{kind_word(e.get('kind', ''), self.project)} · "
                               f"{e.get('name') or '(unnamed)'}")
            tail = "put back" if n in self.done else f"<a href='{n}'>{PUT_BACK}</a>"
            bits.append(f"{what} {name} ({tail})")
        self.setText(f"{WORD_HEAD} " + "; ".join(bits))

    def _clicked(self, href: str) -> None:
        try:
            n = int(href)
            e = self.entries[n]
            from src.ai.retrieval import tune
            if tune.put_back(self.reply.project, self.reply.task, e.get("item", ""),
                             e.get("what", "")):
                self.done.add(n)
        except Exception as ex:                      # noqa: BLE001
            print(f"[found rows] put back: {ex}")
        self._draw()


def word_line(reply: marks.Reply, project: Any = None) -> Optional[WordLine]:
    entries = list(getattr(reply.found, "at_your_word", None) or [])
    return WordLine(reply, entries, project) if entries else None


class FoundView(QScrollArea):
    """The Preview's tab of what was found, as rows."""

    def __init__(self, reply: marks.Reply, project: Any = None, now_text: str = "",
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.reply, self.project = reply, project
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(4)
        head = QLabel(HEADING)
        head.setStyleSheet(f"color: {T['text']}; font-weight: 600;")
        v.addWidget(head)
        self.rows = [FoundRow(reply, it, project) for it in list(reply.found.items or [])]
        for row in self.rows:
            v.addWidget(row)
        if not self.rows:
            none = QLabel("Nothing from the project was found for it.")
            none.setWordWrap(True)
            none.setStyleSheet(f"color: {T['text-soft']};")
            v.addWidget(none)
        self.word_line = word_line(reply, project)          # X.8: left out or put first, with Put back
        if self.word_line is not None:
            v.addWidget(self.word_line)
        self.missing_link = QLabel(f"<a href='find'>{MISSING}</a>")
        self.missing_link.setTextFormat(Qt.TextFormat.RichText)
        self.missing_link.setToolTip(
            f"{MISSING}\nSearch the project for something the reply should have been given, "
            "and click it to mark it.")
        self.missing_link.linkActivated.connect(lambda _h: self.open_find())
        v.addWidget(self.missing_link)
        self.find_box = QWidget()
        fv = QVBoxLayout(self.find_box)
        fv.setContentsMargins(0, 0, 0, 0)
        fv.setSpacing(4)
        self.field = QLineEdit()
        self.field.setPlaceholderText("A name or a few words, then Enter")
        self.field.returnPressed.connect(self.search)
        self._wait = QTimer(self)
        self._wait.setSingleShot(True)
        self._wait.setInterval(350)
        self._wait.timeout.connect(self.search)
        self.field.textChanged.connect(lambda _t: self._wait.start())
        fv.addWidget(self.field)
        self.results = QListWidget()
        self.results.setMinimumHeight(90)
        self.results.itemClicked.connect(self._picked)
        fv.addWidget(self.results)
        self.note = QLabel("")
        self.note.setWordWrap(True)
        self.note.setStyleSheet(f"color: {T['text-soft']};")
        fv.addWidget(self.note)
        self.find_box.setVisible(False)
        v.addWidget(self.find_box)
        self.now = None
        if now_text:
            now_head = QLabel(NOW_HEADING)
            now_head.setStyleSheet(f"color: {T['text']}; font-weight: 600; margin-top: 8px;")
            v.addWidget(now_head)
            self.now = QTextEdit()
            self.now.setReadOnly(True)
            self.now.setPlainText(now_text)
            self.now.setMinimumHeight(140)
            self.now.setStyleSheet("QTextEdit { font-family: 'Menlo', 'Consolas', monospace; "
                                   "font-size: 11px; }")
            v.addWidget(self.now, 1)
        else:
            v.addStretch(1)
        self.setWidget(body)

    def open_find(self) -> None:
        self.find_box.setVisible(True)
        self.field.setFocus()

    def search(self) -> None:
        self._wait.stop()
        text = self.field.text().strip()
        self.results.clear()
        if len(text) < 2:
            self.note.setText("")
            return
        from src.ai import search_kinds as sk
        from src.ai.retrieval import index
        try:
            rag = index.for_screen(self.project)
            found = rag.search(text, top_k=12, source_types=list(sk.PROJECT)) \
                if rag is not None else []
        except Exception as e:                       # noqa: BLE001
            print(f"[found rows] search: {e}")
            found = []
        given = {i.id for i in (self.reply.found.items or [])}
        for r in found or []:
            item_id = f"{r.source_type}:{r.source_id}"
            if item_id in given:
                continue
            row = QListWidgetItem(self._label(r.source_type, r.source_name, item_id))
            row.setData(Qt.ItemDataRole.UserRole, (item_id, r.source_type, r.source_name))
            self.results.addItem(row)
        self.note.setText("Click the one the reply should have been given."
                          if self.results.count() else "Nothing else in the project matches.")

    def _label(self, kind: str, name: str, item_id: str) -> str:
        tick = "✓ " if item_id in self.reply.missing else ""
        return f"{tick}{kind_word(kind, self.project)} · {name or '(unnamed)'}"

    def _picked(self, row: QListWidgetItem) -> None:
        item_id, kind, name = row.data(Qt.ItemDataRole.UserRole)
        try:
            now = marks.toggle_missing(self.reply, item_id, kind)
        except Exception as e:                       # noqa: BLE001
            print(f"[found rows] missing: {e}")
            return
        row.setText(self._label(kind, name, item_id))
        self.note.setText("Marked as one that should have been found." if now
                          else "Taken back.")


def for_preview(w: Any, now_text: str = "") -> Optional[QWidget]:
    """The Preview's tab of what was found as rows, or None: the tick is off
    or the chat has had no reply that searched (the tab reads as today)."""
    try:
        if not marks.on():
            return None
        project = getattr(w, "current_project", None)
        r = marks.last_reply(project)
        if r is None:
            return None
        return FoundView(r, project, now_text)
    except Exception as e:                           # noqa: BLE001
        print(f"[found rows] {e}")
        return None

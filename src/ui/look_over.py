"""Look over replies: asked seldom, answered together (piece T.1c).

The writer, 11 Dec: "We should avoid in our tuning and collection attempts
from inundating users with prompts regarding the quality of output. we
could do it in bulk and pick and choose appropriate responses."

So, while Settings ▸ Data Collection ▸ *Tune the model's settings from my
use* is ticked, a chat reply that could teach something is noted quietly
(:func:`note`; ``asking.offer``: where the app keeps it, never its
words). The chat's row of chats then carries one quiet text link,
**Look over replies (12)** (**Look over (12)** in a narrow panel), the
number being how many wait for the open project. It is not there at all
with the tick off or nothing waiting, so the chat looks exactly as before.
No line is ever put under a reply about replies waiting.

The link opens a small box (:class:`LookOver`): up to ten rows, each with
what was asked (its first line), the reply (its first three lines, with
**Show all**) and the answers as links (**Good · Flat · Rambling ·
Repeats itself · Off the point**). One click answers; a second click on
the same word takes it back. Above the list: "Answer the ones you want
to. The rest count for nothing." Below it: **These were all fine** (every
row not yet answered becomes Good, at half the worth of one answer),
**Show ten more** (when more wait) and **Done**. On Done (or closing the
box) the answers are joined to their episodes (``log.join_human``, with
``where: "looked_over"``) and every row shown leaves the list, answered
or not; a row not answered is no signal.

The words are read from where the app keeps them (the open project's
chats) when the box opens and are held only while it is open.

Call lines: ``chat_sessions_ui.install`` (:func:`install_link`),
``chat_sessions_ui.refresh`` (:func:`update_link`) and
``reply_feedback.under`` (:func:`note`).
"""

from __future__ import annotations

import html
import re
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QTextLayout
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from src.ai import asking

TITLE = "Look over replies"
LINK = "Look over replies ({n})"
LINK_SHORT = "Look over ({n})"
LINK_TIP = ("Look over replies: a few of your recent chat replies, to say how they were if "
            "you want to. Answer the ones you want to; the rest count for nothing.")
SCHEME = "lookover:"
LEAD = "Answer the ones you want to. The rest count for nothing."
ALL_FINE = "These were all fine"
ALL_FINE_TIP = ("These were all fine: every reply here you have not answered counts as Good, "
                "at half the weight of a single answer.")
MORE = "Show ten more"
MORE_TIP = "Show ten more: the next replies waiting, below these."
DONE = "Done"
DONE_TIP = ("Done: keep your answers and close. Every reply shown leaves the list, answered "
            "or not.")
SHOW_ALL = "Show all"
SHOW_LESS = "Show less"
ASKED = "You asked: "
NONE_LEFT = "Nothing is waiting to be looked over."
PAGE = 10
REPLY_LINES = 3


def _ink(colour: str, behind: str = "") -> str:
    """``colour``, made just readable (4.5 : 1) on ``behind`` (the window's
    own colour when not given), in either theme."""
    try:
        from src.ui import theme
        if not behind:
            from PyQt6.QtWidgets import QApplication
            app = QApplication.instance()
            behind = app.palette().window().color().name() if app is not None else ""
        return theme.readable(colour, behind) if behind else colour
    except Exception:                                        # noqa: BLE001
        return colour


def _card_colour() -> str:
    from src.ui import theme
    from src.ui.styles import T
    from src.ui.ui_kit import COLORS
    return T["card"] if theme.is_nocturne() else COLORS["surface"]


# ── Noting a reply (no Qt needed) ──────────────────────────────────────

def note(mw: Any, text: str, generation_id: str, *, own_answers: bool = False,
         trying: bool = False, unsure: Optional[float] = None) -> bool:
    """A chat reply landed (``reply_feedback.under``): note it for Look over
    replies if it could teach something. Ids only, never words."""
    try:
        from src.ai.sampling import switches
        if not switches.tuning_on() or not generation_id:
            return False
        chat = getattr(mw, "chat_widget", None)
        shown = list(getattr(chat, "_shown", None) or [])
        if not shown or shown[-1].get("sender") in ("You", "note"):
            return False
        project = getattr(mw, "current_project", None)
        if not getattr(project, "project_path", ""):
            return False
        from src.ui import chat_sessions_ui, reply_feedback
        chat_id = chat_sessions_ui.chats(mw).active_id
        found = ""
        try:
            from src.ai.retrieval import marks
            got = marks.last_reply(project)
            found = str(getattr(got, "id", "") or "")
        except Exception:                                    # noqa: BLE001
            pass
        mode = getattr(mw, "_pending_mode", "") or "general"
        worth = unsure if unsure is not None else (
            asking.WORTH_TRYING if trying else asking.WORTH_TODAY)
        return asking.offer(
            "chat", generation_id, project,
            {"chat": chat_id, "turn": len(shown) - 1,
             "check": asking.check_of(shown[-1].get("text", ""))},
            words=reply_feedback.words(text), own_answers=own_answers, worth=worth,
            today=not trying, task=re.sub(r"\W+", "_", str(mode))[:40], found=found)
    except Exception as e:                                   # noqa: BLE001
        print(f"[look over] note: {type(e).__name__}")
        return False


# ── The link in the chat's row of chats ────────────────────────────────

class _ShortLink(QLabel):
    """A quiet text link that shortens to its short words before it wraps:
    its size hint is the full words, its least size the short ones."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._full = self._short = ""
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setWordWrap(False)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_words(self, full: str, short: str) -> None:
        self._full, self._short = full, short
        self.updateGeometry()
        self._choose()

    def _html(self, words: str) -> str:
        from src.ui import fonts
        from src.ui.ui_kit import PALETTE
        from src.ui.styles import T
        return (f"<a href='{SCHEME}open' style='color:{_ink(_ink(PALETTE['primary'], T['panel']))}; "
                f"text-decoration:none; font-size:{fonts.px('button-small')}px;'>"
                f"{html.escape(words)}</a>")

    def _width_of(self, words: str) -> int:
        self.ensurePolished()
        from src.ui import fonts
        from PyQt6.QtGui import QFontMetrics
        f = self.font()
        f.setPixelSize(fonts.px("button-small"))
        return QFontMetrics(f).horizontalAdvance(words) + 6

    def sizeHint(self) -> QSize:                             # noqa: N802 (Qt)
        h = super().sizeHint().height()
        return QSize(self._width_of(self._full), h)

    def minimumSizeHint(self) -> QSize:                      # noqa: N802 (Qt)
        h = super().minimumSizeHint().height()
        return QSize(self._width_of(self._short), h)

    def is_short(self) -> bool:
        return self.width() < self._width_of(self._full)

    def words(self) -> str:
        return self._short if self.is_short() else self._full

    def _choose(self) -> None:
        want = self._html(self.words())
        if self.text() != want:
            super().setText(want)

    def resizeEvent(self, event) -> None:                    # noqa: N802 (Qt)
        super().resizeEvent(event)
        self._choose()


def install_link(chat: Any, row: Any) -> None:
    """The link, hidden until a reply waits (``chat_sessions_ui.install``)."""
    link = _ShortLink()
    link.setObjectName("lookOverLink")
    link.setToolTip(LINK_TIP)
    link.setVisible(False)
    link.linkActivated.connect(lambda _href, c=chat: _open_from(c))
    chat.look_over_link = link
    row.addWidget(link)


def _open_from(chat: Any) -> None:
    try:
        from src.ui import chat_sessions_ui
        mw = chat_sessions_ui._host(chat)
        if mw is not None:
            open_box(mw)
    except Exception as e:                                   # never let a slot raise
        print(f"[look over] open: {e}")


def update_link(mw: Any) -> int:
    """Show the link with the count waiting for the open project, only
    while tuning is on and a reply waits; otherwise it is not there.
    Returns the count."""
    chat = getattr(mw, "chat_widget", None)
    link = getattr(chat, "look_over_link", None)
    if link is None:
        return 0
    n = 0
    try:
        from src.ai.sampling import switches
        project = getattr(mw, "current_project", None)
        if switches.tuning_on() and getattr(project, "project_path", ""):
            from src.ui import chat_sessions_ui
            n = asking.count(project, source=chat_sessions_ui.chats(mw))
    except Exception as e:                                   # noqa: BLE001
        print(f"[look over] count: {type(e).__name__}")
        n = 0
    if n:
        link.set_words(LINK.format(n=n), LINK_SHORT.format(n=n))
    link.setVisible(bool(n))
    return n


# ── The box ────────────────────────────────────────────────────────────

def plain(text: str) -> str:
    """A reply's words as plain text: no markup, no link targets."""
    t = re.sub(r"<[^>]+>", "", text or "")
    t = html.unescape(t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)          # [words](target)
    t = re.sub(r"(\*\*|__|`|^#+\s*)", "", t, flags=re.M)
    t = t.replace("↗", "")
    return "\n".join(ln.rstrip() for ln in t.strip().splitlines())


class Clamp(QLabel):
    """Wrapped plain text held to ``lines`` lines; the last one shown ends
    in "…" when there is more (elided, not cut). ``lines`` 0 shows it all."""

    def __init__(self, text: str, lines: int, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.full = text or ""
        self.lines = lines
        self._cut = False
        self.setWordWrap(True)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(40)
        self.listeners: List[Any] = []
        super().setText(self.full)

    def set_lines(self, lines: int) -> None:
        self.lines = lines
        self._relayout()

    def is_cut(self) -> bool:
        return self._cut

    def _relayout(self) -> None:
        width = self.contentsRect().width()
        if width <= 0:
            return
        self.ensurePolished()
        text, cut = self.full, False
        if self.lines > 0:
            text, cut = self._clamped(width)
        if self.text() != text:
            super().setText(text)
            self.updateGeometry()
        if cut != self._cut:
            self._cut = cut
            for fn in list(self.listeners):
                try:
                    fn()
                except Exception:                            # noqa: BLE001
                    pass

    def _clamped(self, width: int):
        body = self.full.replace("\n", " ")
        layout = QTextLayout(body, self.font())
        layout.beginLayout()
        spans = []
        while True:
            line = layout.createLine()
            if not line.isValid():
                break
            line.setLineWidth(width)
            spans.append((line.textStart(), line.textLength()))
            if len(spans) > self.lines:
                break
        layout.endLayout()
        if len(spans) <= self.lines:
            return self.full, False
        keep = [body[s:s + n].rstrip("  ") for s, n in spans[:self.lines - 1]]
        rest = " ".join(body[spans[self.lines - 1][0]:].replace(" ", " ").split())
        last = self.fontMetrics().elidedText(rest + " …", Qt.TextElideMode.ElideRight, width)
        if not last.endswith("…"):
            last = last.rstrip() + "…"
        return "\n".join(keep + [last]), True

    def resizeEvent(self, event) -> None:                    # noqa: N802 (Qt)
        super().resizeEvent(event)
        if event.oldSize().width() != event.size().width():
            self._relayout()


class _Row(QWidget):
    """One waiting reply: what was asked, the reply, and its answers."""

    def __init__(self, box: "LookOver", i: int, entry: Dict[str, Any], text: Any):
        super().__init__()
        from src.ui import fonts
        from src.ui.styles import T
        from src.ui.ui_kit import GAP, card
        self.box, self.i, self.entry = box, i, entry
        self.kind = asking.KINDS.get(str(entry.get("kind") or "chat")) or asking.KINDS["chat"]
        self.name = str(getattr(text, "name", "") or "")       # T.6: fills {name}
        self.answer = ""
        self.all_fine = False
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        frame = card()
        frame.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        outer.addWidget(frame)
        lay = frame.layout()
        lay.setSpacing(max(2, GAP // 2))
        first = next((ln for ln in plain(text.asked).splitlines() if ln.strip()), "")
        self.asked = Clamp(ASKED + first if first else "", 1)
        fonts.give(self.asked, "hint", f"color: {_ink(T['text-soft'], _card_colour())}; background: transparent;")
        self.asked.setVisible(bool(first))
        lay.addWidget(self.asked)
        self.reply = Clamp(plain(text.reply), REPLY_LINES)
        fonts.give(self.reply, "body", "background: transparent;")
        lay.addWidget(self.reply)
        self.show_all = QLabel()
        self.show_all.setTextFormat(Qt.TextFormat.RichText)
        self.show_all.linkActivated.connect(lambda _h: self._toggle_all())
        self.show_all.setVisible(False)
        lay.addWidget(self.show_all)
        self.reply.listeners.append(self._cut_changed)
        self.links = QLabel()
        self.links.setTextFormat(Qt.TextFormat.RichText)
        self.links.setWordWrap(True)
        self.links.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.links.linkActivated.connect(self._clicked)
        self.links.setStyleSheet("background: transparent;")
        lay.addWidget(self.links)
        self._show_all_words()
        self.draw()

    # what the links say
    def _link_css(self, chosen: bool) -> str:
        from src.ui import fonts
        from src.ui.styles import T
        from src.ui.ui_kit import PALETTE
        size = f"font-size:{fonts.px('hint')}px;"
        if chosen:
            return f"color:{T['text']}; font-weight:700; text-decoration:underline; {size}"
        return f"color:{_ink(PALETTE['primary'], _card_colour())}; text-decoration:none; {size}"

    def draw(self) -> None:
        from src.ui import fonts
        from src.ui.styles import T
        quiet = f"color:{_ink(T['text-soft'], _card_colour())}; font-size:{fonts.px('hint')}px;"
        parts = []
        tips = self._tips()
        for key, label, _w in self.kind.answers:
            chosen = key == self.answer
            words = ("✓ " if chosen else "") + label
            tip = tips.get(key, label)
            if chosen:
                tip += " (Click again to take it back.)"
            parts.append(f"<a style='{self._link_css(chosen)}' href='{SCHEME}{self.i}:{key}' "
                         f"title='{html.escape(tip, True)}'>{html.escape(words)}</a>")
        question = self.kind.question.replace("{name}", self.name or "them")
        self.links.setText(f"<span style='{quiet}'>{html.escape(question)}</span> "
                           + " &nbsp;·&nbsp; ".join(parts))

    def _tips(self) -> Dict[str, str]:
        if self.kind.tips:
            return dict(self.kind.tips)
        if self.kind.name == "chat":
            from src.ui import reply_feedback
            return {k: tip for k, _l, tip in reply_feedback.ANSWERS}
        return {}

    def _show_all_words(self) -> None:
        from src.ui import fonts
        from src.ui.ui_kit import PALETTE
        words = SHOW_LESS if self.reply.lines == 0 else SHOW_ALL
        self.show_all.setText(f"<a href='{SCHEME}all' "
                              f"style='color:{_ink(PALETTE['primary'], _card_colour())}; "
                              f"text-decoration:none; font-size:{fonts.px('hint')}px;'>"
                              f"{words}</a>")
        self.show_all.setToolTip(f"{words}: the whole reply, here." if words == SHOW_ALL
                                 else f"{words}: back to its first three lines.")

    def _cut_changed(self) -> None:
        self.show_all.setVisible(self.reply.is_cut() or self.reply.lines == 0)

    def _toggle_all(self) -> None:
        self.reply.set_lines(0 if self.reply.lines else REPLY_LINES)
        self._show_all_words()
        self._cut_changed()

    def _clicked(self, href: str) -> None:
        try:
            _idx, key = href[len(SCHEME):].split(":", 1)
            self.choose(key)
        except Exception as e:                               # never let a slot raise
            print(f"[look over] answer: {e}")

    def choose(self, key: str, all_fine: bool = False) -> None:
        """One click answers; a second click on the same word takes it back."""
        if self.kind.worth(key) is None:
            return
        if key == self.answer and not all_fine:
            self.answer, self.all_fine = "", False
        else:
            self.answer, self.all_fine = key, all_fine
        self.draw()


class LookOver(QDialog):
    """The box. ``mw`` is the main window (for the open project and its
    chats); a test may give its own ``source``."""

    def __init__(self, mw: Any = None, parent: Optional[QWidget] = None, *,
                 project: Any = None, source: Any = None):
        super().__init__(parent)
        from src.ui import fonts
        from src.ui.styles import T
        from src.ui.ui_kit import DIALOG_MARGIN, GAP, fit_to_screen, make_main, plain as plain_btn
        from src.ui.ui_kit import scrollable
        self.mw = mw
        self.project = project if project is not None else getattr(mw, "current_project", None)
        self.source = source
        self.rows: List[_Row] = []
        self.shown_ids: List[str] = []
        self.finished_ = False
        self.setWindowTitle(TITLE)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(DIALOG_MARGIN, DIALOG_MARGIN, DIALOG_MARGIN, DIALOG_MARGIN)
        outer.setSpacing(GAP)
        self.lead = QLabel(LEAD)
        self.lead.setWordWrap(True)
        fonts.give(self.lead, "hint", f"color: {_ink(T['text-soft'])};")
        outer.addWidget(self.lead)
        self.body = QWidget()
        self.list = QVBoxLayout(self.body)
        self.list.setContentsMargins(0, 0, 0, 0)
        self.list.setSpacing(GAP)
        self.list.addStretch(1)
        self.area = scrollable(self.body)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(self.area, 1)
        self.empty = QLabel(NONE_LEFT)
        self.empty.setWordWrap(True)
        self.empty.setVisible(False)
        outer.addWidget(self.empty)
        buttons = QHBoxLayout()
        buttons.setSpacing(GAP)
        self.all_fine_btn = QPushButton(ALL_FINE)
        self.all_fine_btn.setToolTip(ALL_FINE_TIP)
        plain_btn(self.all_fine_btn)
        self.all_fine_btn.clicked.connect(lambda: self._safe(self.all_fine))
        self.more_btn = QPushButton(MORE)
        self.more_btn.setToolTip(MORE_TIP)
        plain_btn(self.more_btn)
        self.more_btn.clicked.connect(lambda: self._safe(self.show_more))
        self.done_btn = QPushButton(DONE)
        self.done_btn.setToolTip(DONE_TIP)
        make_main(self.done_btn)
        self.done_btn.clicked.connect(lambda: self._safe(self.on_done))
        buttons.addWidget(self.all_fine_btn)
        buttons.addWidget(self.more_btn)
        buttons.addStretch(1)
        buttons.addWidget(self.done_btn)
        outer.addLayout(buttons)
        self.show_more()
        fit_to_screen(self, fonts.widen(620), 640, min_width=420, min_height=320)

    def _safe(self, fn) -> None:
        try:
            fn()
        except Exception as e:                               # never let a slot raise
            print(f"[look over] {getattr(fn, '__name__', fn)}: {e}")

    def _source(self) -> Any:
        if self.source is not None:
            return self.source
        if self.mw is not None:
            from src.ui import chat_sessions_ui
            chat_sessions_ui.keep_active(self.mw)            # what is on screen now
            return chat_sessions_ui.chats(self.mw)
        return None

    def show_more(self) -> int:
        """The next ten waiting (the first ten when the box opens), below."""
        src = self._source()
        added = 0
        first_new = None
        exclude = list(self.shown_ids)
        while added < PAGE:
            batch = asking.pick(self.project, PAGE - added, exclude=exclude, source=src)
            if not batch:
                break
            for entry in batch:
                exclude.append(entry["id"])
                text = asking.read(entry, src)
                if not isinstance(text, asking.Text):
                    continue                                 # gone or unreadable: not shown
                row = _Row(self, len(self.rows), entry, text)
                self.rows.append(row)
                self.shown_ids.append(entry["id"])
                self.list.insertWidget(self.list.count() - 1, row)
                first_new = first_new or row
                added += 1
        self._buttons()
        if first_new is not None and len(self.rows) > added:
            self.area.ensureWidgetVisible(first_new)
        return added

    def more_waiting(self) -> bool:
        return bool(asking.pick(self.project, 1, exclude=self.shown_ids, source=self._source()))

    def _buttons(self) -> None:
        any_rows = bool(self.rows)
        self.empty.setVisible(not any_rows)
        self.area.setVisible(any_rows)
        self.all_fine_btn.setVisible(any_rows)
        self.more_btn.setVisible(self.more_waiting())

    def all_fine(self) -> int:
        """Every row not yet answered becomes the kind's *fine* answer, at
        half the worth of one answer."""
        n = 0
        for row in self.rows:
            if not row.answer:
                row.choose(row.kind.all_fine, all_fine=True)
                n += 1
        return n

    def answers(self) -> List[Dict[str, Any]]:
        return [{"id": r.entry["id"], "kind": r.kind.name, "key": r.answer,
                 "all_fine": r.all_fine, "found": r.entry.get("found", "")}
                for r in self.rows if r.answer]

    def on_done(self) -> None:
        self.finish()
        self.accept()

    def finish(self) -> int:
        """Join each answer to its episode; every row shown leaves the list.
        Returns how many answers were joined. Done once."""
        if self.finished_:
            return 0
        self.finished_ = True
        from src.ai.sampling import log
        joined = 0
        for a in self.answers():
            rec = asking.answer_record(a["kind"], a["key"], all_fine=a["all_fine"])
            if rec is None:
                continue
            if log.join_human(a["id"], rec, self.project):
                joined += 1
            if a["key"] in ("good", "off_point") and a["found"]:
                try:                                         # X.5 / X.8: this session's only
                    from src.ai.retrieval import marks
                    reply = marks.reply(a["found"])
                    if reply is not None:
                        marks.signal(reply, "question:good" if a["key"] == "good"
                                     else "question:off_the_point")
                except Exception as e:                       # noqa: BLE001
                    print(f"[look over] found: {e}")
        asking.done(self.shown_ids)
        if self.mw is not None:
            try:
                update_link(self.mw)
            except Exception:                                # noqa: BLE001
                pass
        return joined

    def done_count(self) -> int:
        return len(self.shown_ids)

    def closeEvent(self, event) -> None:                     # noqa: N802 (Qt)
        self._safe(self.finish)                              # closing is Done
        super().closeEvent(event)

    def reject(self) -> None:                                # Escape is Done too
        self._safe(self.finish)
        super().reject()


def open_box(mw: Any) -> Optional[LookOver]:
    """Open Look over replies for the open project."""
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:
        return None
    try:
        from PyQt6 import sip
        if isinstance(mw, sip.simplewrapper) and sip.isdeleted(mw):
            return None
    except Exception:                                        # noqa: BLE001
        return None
    parent = mw if hasattr(mw, "inherits") and mw.inherits("QWidget") else None
    box = LookOver(mw, parent)
    box.open()
    return box

"""Per-chapter outline panel: the beats of Write ▸ Planner ▸ Events.

Since D.17 it lives in the Planner's Events tab (``planner_outline``
puts it there and keeps the Planner's events in step with it); until
then it was the AI sidebar's Chapter Outline tab. Edits
sync back to ``chapter.planning.outline`` so the outline travels
with the project — the chapter writer mirrors it into
``chapter.plan`` + ``chapters/chapter_NNN/plan.md`` so the outline
also lands as a per-chapter file alongside the prose revisions.

The panel has two modes:

  * **Checklist** (default) — beats parsed from ``## ``-level
    headings render as cards with checkboxes. Checking a beat
    rewrites its heading line in the markdown source from
    ``## [ ] Beat 1: …`` ↔ ``## [x] Beat 1: …`` so completion
    state lives in the source-of-truth markdown.
  * **Edit** — raw markdown editing. Toggle back to Checklist to
    re-parse and re-render with current completion state.

Beat-heading grammar (a single line):
    ``## [<marker>] <title>``  where ``<marker>`` is " " (open) or
    "x"/"X" (done). The marker is optional on read — headings
    without a marker default to open and gain ``[ ]`` only when
    the user toggles something (we never rewrite on pure render).

Writer-mode OUTLINE output is routed here instead of being inserted
into the chapter prose — see :meth:`set_outline_text`.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
import re

from PyQt6.QtCore import QMimeData, QTimer, Qt, pyqtSignal
from src.ui.styles import COLORS, T   # the theme's tokens (N.4)
from src.ui import seen               # LF.8b: what is drawn can be read
from PyQt6.QtGui import QDrag, QMouseEvent, QFocusEvent, QPainter, QPalette
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QStyle,
    QStyleOptionFrame,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from src.ui.soon import soon
from src.ui.theme import color as _tc, qcolor as _tq


class _ClickToEditLineEdit(QLineEdit):
    """QLineEdit that reads as a label until double-clicked.

    Default state is ``readOnly=True`` so a single click does
    nothing visible (the user can't accidentally start editing).
    A double-click unlocks editing, selects all text, and grabs
    focus. Pressing Enter or losing focus returns to read-only.
    The standard ``textChanged`` signal still fires while the
    user types in unlocked mode, so existing wiring keeps working.
    """

    def __init__(self, text: str = "", parent=None) -> None:
        super().__init__(text, parent)
        self.setReadOnly(True)
        # When done editing (Enter), drop back to read-only.
        self.editingFinished.connect(self._exit_edit_mode)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if self.isReadOnly():
            self.setReadOnly(False)
            self.selectAll()
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def focusOutEvent(self, event: QFocusEvent) -> None:
        super().focusOutEvent(event)
        self._exit_edit_mode()

    def _exit_edit_mode(self) -> None:
        if not self.isReadOnly():
            self.setReadOnly(True)
            # Drop any selection so the value reads cleanly.
            self.deselect()
            self.setCursorPosition(0)              # LF.3: its start shows again

    def paintEvent(self, event) -> None:
        """Read as a label, a title too long for its room ends in "…" (LF.3)."""
        if not self.isReadOnly() or not self.is_cut():
            super().paintEvent(event)
            return
        opt = QStyleOptionFrame()
        self.initStyleOption(opt)
        painter = QPainter(self)
        self.style().drawPrimitive(QStyle.PrimitiveElement.PE_PanelLineEdit, opt, painter, self)
        painter.setPen(self.palette().color(QPalette.ColorRole.Text))
        painter.drawText(self._room(), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                         self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight,
                                                       self._room().width()))

    def _room(self):
        opt = QStyleOptionFrame()
        self.initStyleOption(opt)
        inside = self.style().subElementRect(QStyle.SubElement.SE_LineEditContents, opt, self)
        return inside.marginsRemoved(self.textMargins()).adjusted(2, 0, -2, 0)

    def is_cut(self) -> bool:
        return self.fontMetrics().horizontalAdvance(self.text()) > self._room().width()


class _ClickToEditTextEdit(QTextEdit):
    """QTextEdit that reads as rendered text until double-clicked.

    Same edit-mode-on-double-click pattern as
    :class:`_ClickToEditLineEdit`. The ``textChanged`` signal
    continues to fire while the user types in unlocked mode.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setReadOnly(True)
        self.setAcceptRichText(False)  # paste as plain text

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if self.isReadOnly():
            self.setReadOnly(False)
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            # Defer to the default handler so the double-click also
            # selects the word under the cursor — gives a quick
            # "type to replace" affordance.
            super().mouseDoubleClickEvent(event)
            return
        super().mouseDoubleClickEvent(event)

    def focusOutEvent(self, event: QFocusEvent) -> None:
        super().focusOutEvent(event)
        if not self.isReadOnly():
            self.setReadOnly(True)
            # Clear the selection so the rendered view reads cleanly.
            cursor = self.textCursor()
            cursor.clearSelection()
            self.setTextCursor(cursor)


# What a dragged beat card carries (its index), D.17.
BEAT_MIME = "application/x-writingaid-beat"
SURFACES = ("surface", "primary_tint", "success_tint")   # a card, chosen, done (LF.8b)

# Beat heading: optional task-list marker + title.
#   ## Beat 1: arrival
#   ## [ ] Beat 1: arrival
#   ## [x] Beat 1: arrival
_BEAT_HEADING_RE = re.compile(
    r"^##\s+(?:\[(?P<marker>[ xX])\]\s+)?(?P<title>.+?)\s*$")


@dataclass
class _Beat:
    checked: bool
    title: str
    body_lines: List[str] = field(default_factory=list)


def _parse_beats(markdown: str) -> Tuple[str, List[_Beat]]:
    """Split ``markdown`` into (preamble_text, [beat, ...]).

    Lines before the first ``## `` heading are the preamble.
    Each beat owns its heading + every subsequent line up to the
    next ``## `` heading.
    """
    preamble: List[str] = []
    beats: List[_Beat] = []
    current: Optional[_Beat] = None
    for line in (markdown or "").splitlines():
        m = _BEAT_HEADING_RE.match(line)
        if m:
            if current is not None:
                beats.append(current)
            checked = (m.group("marker") or "").lower() == "x"
            current = _Beat(
                checked=checked,
                title=m.group("title").strip(),
            )
        elif current is None:
            preamble.append(line)
        else:
            current.body_lines.append(line)
    if current is not None:
        beats.append(current)
    return ("\n".join(preamble).strip("\n"), beats)


def _serialize_beats(preamble: str, beats: List[_Beat]) -> str:
    """Inverse of _parse_beats. Always writes [x]/[ ] markers."""
    parts: List[str] = []
    if preamble.strip():
        parts.append(preamble.rstrip("\n"))
    for b in beats:
        marker = "[x]" if b.checked else "[ ]"
        parts.append(f"## {marker} {b.title}")
        # Trim blank lines around each body so adjacent beat headings
        # don't accumulate extra spacing on every save (D.17: the
        # leading ones too; the parser keeps the blank line after a
        # heading, so every rewrite added one more).
        body = "\n".join(b.body_lines).strip("\n")
        if body:
            parts.append(body)
    text = "\n\n".join(p for p in parts if p)
    return text + ("\n" if text and not text.endswith("\n") else "")


class _BeatCard(QFrame):
    """One beat row.

    Layout: [✓] [▾] <title-input> [↑][↓][×][✨]
            <rendered body markdown (read-only)>

    The title is INLINE-EDITABLE (no markdown syntax to learn).
    The body remains rendered-markdown read-only — users edit body
    bullets via the Source toggle. Action buttons emit signals
    that the parent OutlinePanel uses to mutate ``_beats`` and
    rebuild ``_source``.
    """

    toggled = pyqtSignal(int, bool)             # (idx, new_checked)
    title_edited = pyqtSignal(int, str)          # (idx, new_title)
    body_edited = pyqtSignal(int, str)           # (idx, new_body_md)
    move_requested = pyqtSignal(int, int)        # (idx, direction +1/-1)
    remove_requested = pyqtSignal(int)           # (idx)
    ai_help_requested = pyqtSignal(int)          # (idx)
    selected = pyqtSignal(int)                   # (idx) — user clicked card
    drop_requested = pyqtSignal(int, int)        # (from idx, onto idx) — dragged (D.17)

    def __init__(self, index: int, beat: _Beat,
                 total: int = 1,
                 expanded: bool = True,
                 parent=None) -> None:
        # ``parent`` MUST be the eventual container — without it the
        # card is a transient top-level widget on macOS, which (when
        # the host app is in fullscreen) triggers a Spaces switch
        # and drops the writer window behind the launcher.
        super().__init__(parent)
        self._index = index
        self._total = total
        self._checked = beat.checked
        self._expanded = expanded
        self._is_selected = False
        self._number_ink, self.number_label = T['accent-ink'], None
        self._suppress_title_signal = False
        self._press_pos = None
        self.setAcceptDrops(True)
        self.setObjectName("beatCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._apply_card_style()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        top = QHBoxLayout()
        top.setSpacing(4)
        # Every child widget below passes ``self`` (the card) as
        # parent at construction. Without that, each widget is a
        # transient top-level until its layout is added to the
        # card's QVBoxLayout — and macOS treats every transient
        # top-level as a new desktop window, which triggers a
        # Spaces switch when the writer is in fullscreen.
        # Drag handle and the beat's number (D.17: as the Planner's
        # event rows had). Dragging the card moves the beat.
        self.drag_handle = QLabel("⋮", self)
        self.drag_handle.setToolTip("Drag to reorder")
        self.drag_handle.setCursor(Qt.CursorShape.OpenHandCursor)
        self.drag_handle.setStyleSheet(
            f"color: {seen.read('text-faint', *SURFACES, least=seen.MARK)}; font-size: 11px;")
        top.addWidget(self.drag_handle, 0, Qt.AlignmentFlag.AlignTop)
        self.number_label = QLabel(f"{index + 1}.", self)
        self.colour_number(T['accent-ink'])
        top.addWidget(self.number_label, 0, Qt.AlignmentFlag.AlignTop)

        self.checkbox = QCheckBox(self)
        self.checkbox.setChecked(beat.checked)
        # A box that shows when not ticked too (D.17; as the Planner's to-dos).
        self.checkbox.setStyleSheet(seen.tick(14))
        self.checkbox.setToolTip(
            "Mark this event done. The check shows in the saved "
            "markdown as [x].")
        self.checkbox.toggled.connect(self._on_toggled)
        top.addWidget(
            self.checkbox, 0, Qt.AlignmentFlag.AlignTop)

        # Chevron toggle — expand/collapse the rendered body.
        # Tooltip is set unconditionally on init (was previously
        # only applied when a body existed, leaving an empty
        # tooltip on re-creates).
        # Same tooltip-popup pinning as the action buttons — see the
        # _TOOLTIP_RULE definition further down for why this is
        # needed inline (per-widget stylesheets scope a new style
        # context that can blank the tooltip text).
        _CHEVRON_TOOLTIP_RULE = (
            f"QToolTip {{ background-color: {T['tooltip']}; "
            f" color: {T['tooltip-white']}; "
            f" border: 1px solid {T['accent-edge']}; "
            " padding: 6px 10px; border-radius: 4px; "
            " font-size: 12px; }")
        self.expand_btn = QPushButton("▾", self)
        self.expand_btn.setFlat(True)
        self.expand_btn.setToolTip(
            "Hide the event's details (you can show them again "
            "with the same arrow).")
        self.expand_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.expand_btn.setStyleSheet(
            "QPushButton { background: transparent; border: none; "
            f" color: {COLORS['ink_faint']}; font-size: 11px; "
            " padding: 0 4px; min-width: 16px; } "
            f"QPushButton:hover {{ color: {T['accent-ink']}; }} "
            + _CHEVRON_TOOLTIP_RULE)
        self.expand_btn.clicked.connect(self._toggle_expanded)
        top.addWidget(
            self.expand_btn, 0, Qt.AlignmentFlag.AlignTop)

        # Title — read-only label by default; double-click to edit.
        # We strip the ``Beat N:`` prefix when populating so users
        # edit just the title text; the prefix is reapplied at
        # serialization. Edits propagate to chapter.planning.events
        # via the existing outline_changed → sync chain.
        display_title = self._strip_beat_prefix(
            beat.title or "")
        self.title_input = _ClickToEditLineEdit(display_title, self)
        self.title_input.setCursorPosition(0)   # a narrow card shows the start (D.17)
        self.title_input.setPlaceholderText(
            f"Event {index + 1} title…")
        # No tooltip on the title — the placeholder + double-click
        # affordance is enough; tooltips on text fields just block
        # the cursor when hovered.
        self._apply_title_style()
        # Edit signal fires on every keystroke; OutlinePanel
        # debounces the source rebuild.
        self.title_input.textChanged.connect(self._on_title_edited)
        top.addWidget(self.title_input, stretch=1)

        # Tooltip styling embedded into every action button's
        # stylesheet. The app-level QToolTip rule + QPalette
        # override the global QWidget color rule, but per-button
        # setStyleSheet calls scope a fresh style context, and
        # without this block the tooltip popup spawned from these
        # buttons inherits the button's own faint text colour (or
        # the global text colour in some Qt builds) → dark
        # text on the dark tooltip background → text invisible.
        # Inlining the QToolTip rule pins the popup colors to high-
        # contrast white-on-dark whenever it's spawned from one of
        # these buttons.
        _TOOLTIP_RULE = (
            f"QToolTip {{ background-color: {T['tooltip']}; "
            f" color: {T['tooltip-white']}; "
            f" border: 1px solid {T['accent-edge']}; "
            " padding: 6px 10px; border-radius: 4px; "
            " font-size: 12px; }")
        # Action buttons — ↑ ↓ × ✨
        action_btn_style = (
            "QPushButton { background: transparent; border: none; "
            f" color: {COLORS['ink_soft']}; font-size: 12px; "
            " padding: 0 4px; min-width: 18px; } "
            f"QPushButton:hover {{ color: {T['accent-ink']}; "
            f"  background: {COLORS['primary_tint']}; border-radius: 3px; }} "
            f"QPushButton:disabled {{ color: {seen.read('border_strong', *SURFACES, least=seen.MARK)}; }} "
            + _TOOLTIP_RULE)
        self.up_btn = QPushButton("↑", self)
        self.up_btn.setStyleSheet(action_btn_style)
        self.up_btn.setToolTip(
            "Move this event up one place. The arc follows.")
        self.up_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.up_btn.setEnabled(index > 0)
        self.up_btn.clicked.connect(
            lambda: self.move_requested.emit(self._index, -1))
        top.addWidget(self.up_btn, 0, Qt.AlignmentFlag.AlignTop)

        self.down_btn = QPushButton("↓", self)
        self.down_btn.setStyleSheet(action_btn_style)
        self.down_btn.setToolTip(
            "Move this event down one place. The arc follows.")
        self.down_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.down_btn.setEnabled(index < total - 1)
        self.down_btn.clicked.connect(
            lambda: self.move_requested.emit(self._index, +1))
        top.addWidget(self.down_btn, 0, Qt.AlignmentFlag.AlignTop)

        self.delete_btn = QPushButton("×", self)
        self.delete_btn.setStyleSheet(
            action_btn_style.replace(
                f"color: {COLORS['ink_soft']};", f"color: {T['error-text-strong']};"))
        self.delete_btn.setToolTip(
            "Delete this event. It goes from the arc too.")
        self.delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_btn.clicked.connect(
            lambda: self.remove_requested.emit(self._index))
        top.addWidget(self.delete_btn, 0,
                       Qt.AlignmentFlag.AlignTop)

        self.ai_btn = QPushButton("✨", self)
        self.ai_btn.setStyleSheet(action_btn_style)
        self.ai_btn.setToolTip(
            "Develop this event with AI — opens Chat at Drafting "
            "with the surrounding events, chapter plot, story "
            "plots/subplots, characters, and worldbuilding pre-"
            "loaded as context. The AI will ask up to four "
            "clarifying questions, then write the event out in full.")
        self.ai_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        # Mark this beat as selected BEFORE firing the AI request so
        # the panel highlights it during the question rounds and the
        # MainWindow handler can read the active focus from the
        # panel's selected_index().
        self.ai_btn.clicked.connect(
            lambda: (self.selected.emit(self._index),
                      self.ai_help_requested.emit(self._index)))
        top.addWidget(self.ai_btn, 0, Qt.AlignmentFlag.AlignTop)

        layout.addLayout(top)
        from src.ui import planner_fit
        self._title_place = planner_fit.BeatRows(self, top, layout)   # LF.3

        # Body — rendered markdown by default; double-click to edit.
        # We round-trip through Qt's setMarkdown / toMarkdown so the
        # user types prose, not markdown syntax. Created even when
        # there's no body so the user can double-click to start
        # typing; we show a placeholder hint and keep the widget
        # short until they type.
        body_md = "\n".join(beat.body_lines).strip()
        self._suppress_body_signal = False
        self.body = _ClickToEditTextEdit(self)
        self.body.setFrameShape(QFrame.Shape.StyledPanel)
        # No tooltip on the body — the placeholder + visible
        # rendered content is the affordance; tooltips on the body
        # text area get in the way when hovering to read.
        self.body.setStyleSheet(
            f"QTextEdit {{ background: {T['paper-wash']}; "
            " border: 1px dashed transparent; "
            " border-radius: 4px; "
            " padding: 4px 6px; "
            f" color: {T['text-body-strong']}; font-size: 12px; "
            f" placeholder-text-color: {seen.read('text-faint', 'field', 'success_tint')}; }} "
            f"QTextEdit:hover {{ border-color: {T['outline-edge']}; }} "
            f"QTextEdit:focus {{ border-color: {T['outline-edge-focus']}; "
            f"  background: {T['field']}; }}")
        if body_md:
            self._suppress_body_signal = True
            try:
                self.body.setMarkdown(body_md)
            finally:
                self._suppress_body_signal = False
        else:
            # Empty body — show a placeholder so the user knows
            # they can click in to add detail.
            self.body.setPlaceholderText(
                "Click to add details — what happens, who's in "
                "it, where, sensory hooks…")
        doc = self.body.document()
        doc.setTextWidth(360)
        content_h = int(doc.size().height()) + 8
        self.body.setFixedHeight(min(max(content_h, 60), 280))
        self.body.setVisible(self._expanded)
        # Wire up edits — debounced source rebuild via parent.
        self.body.textChanged.connect(self._on_body_edited)
        layout.addWidget(self.body)
        self.expand_btn.setText("▾" if self._expanded else "▸")
        self.expand_btn.setToolTip(
            "Hide the event's details (you can show them again "
            "with the same arrow)."
            if self._expanded
            else "Show the event's details (collapsed for "
                 "compact view).")

    @staticmethod
    def _strip_beat_prefix(title: str) -> str:
        """Drop a leading ``Beat N: `` so the input shows just the title."""
        import re as _re
        m = _re.match(
            r"^\s*Beat\s+\d+\s*[:\-—]\s*(.*)$", title or "",
            _re.IGNORECASE)
        return (m.group(1).strip() if m else (title or "").strip())

    def _on_title_edited(self, text: str) -> None:
        if self._suppress_title_signal:
            return
        self.title_edited.emit(self._index, text)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._title_place.fit()                    # LF.3: beside the buttons, or under them

    def _on_body_edited(self) -> None:
        """User typed in the body — capture as markdown + bubble up."""
        if self._suppress_body_signal:
            return
        # Qt's toMarkdown is the inverse of setMarkdown — preserves
        # bold sections + bullets reasonably for our skeleton. The
        # parent OutlinePanel debounces the source rebuild.
        try:
            md = self.body.toMarkdown()
        except Exception:
            md = self.body.toPlainText()
        self.body_edited.emit(self._index, md)

    def colour_number(self, colour: str) -> None:
        """The number in ``colour`` (its stage's), as it reads on the card (LF.8b)."""
        self._number_ink = colour
        on = "primary_tint" if self._is_selected else "success_tint" if self._checked else "surface"
        self.number_label.setStyleSheet(
            f"color: {seen.read(colour, on)}; font-size: 11px; font-weight: 600;")

    def _apply_card_style(self) -> None:
        if self.number_label is not None:
            self.colour_number(self._number_ink)
        # Selected state always wins so the user can spot the active
        # beat even when it's also marked done. Heavier indigo border
        # + faint indigo wash mirrors the brand colour used by the
        # outline header so the highlight reads as "active focus".
        if self._is_selected:
            self.setStyleSheet(
                f"QFrame#beatCard {{ background-color: {COLORS['primary_tint']}; "
                f" border: 2px solid {T['accent-edge']}; border-radius: 6px; }}")
        elif self._checked:
            self.setStyleSheet(
                f"QFrame#beatCard {{ background-color: {COLORS['success_tint']}; "
                f" border: 1px solid {T['success-edge-soft']}; border-radius: 6px; }}")
        else:
            self.setStyleSheet(
                f"QFrame#beatCard {{ background-color: {COLORS['surface']}; "
                f" border: 1px solid {T['outline-edge']}; border-radius: 6px; }}")

    def set_selected(self, selected: bool) -> None:
        """Toggle the visible selected highlight on this card."""
        if self._is_selected == selected:
            return
        self._is_selected = selected
        self._apply_card_style()

    def is_selected(self) -> bool:
        return self._is_selected

    def mousePressEvent(self, event):
        """Clicking the card background selects this beat.

        Children (buttons, title, body) consume their own clicks so
        this handler only fires for clicks on the card frame itself
        — that's intentional: it gives the user a clear "click empty
        space to select" affordance without stealing clicks from the
        editable controls. The action buttons explicitly call
        ``selected.emit`` themselves so they ALSO mark the beat as
        the active focus before doing their work.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.position().toPoint()
            self.selected.emit(self._index)
        super().mousePressEvent(event)

    # ── dragging a card onto another moves the beat (D.17) ─────────

    def mouseMoveEvent(self, event):
        start = self._press_pos
        if (start is None
                or not event.buttons() & Qt.MouseButton.LeftButton
                or (event.position().toPoint() - start).manhattanLength()
                < QApplication.startDragDistance()):
            super().mouseMoveEvent(event)
            return
        self._press_pos = None
        mime = QMimeData()
        mime.setData(BEAT_MIME, str(self._index).encode())
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.DropAction.MoveAction)

    def mouseReleaseEvent(self, event):
        self._press_pos = None
        super().mouseReleaseEvent(event)

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat(BEAT_MIME):
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasFormat(BEAT_MIME):
            event.acceptProposedAction()

    def dropEvent(self, event):
        mime = event.mimeData()
        if not mime.hasFormat(BEAT_MIME):
            return
        try:
            source = int(bytes(mime.data(BEAT_MIME)).decode())
        except ValueError:
            return
        event.acceptProposedAction()
        if source != self._index:
            self.drop_requested.emit(source, self._index)

    def _apply_title_style(self) -> None:
        # Style the QLineEdit so it reads like inline editable text
        # (no boxy form-input look) but still shows a hover cue +
        # focus border so the user knows it's editable.
        if self._checked:
            self.title_input.setStyleSheet(
                "QLineEdit { font-size: 13px; font-weight: 600; "
                f" color: {COLORS['ink_faint']}; background: transparent; "
                " border: 1px solid transparent; padding: 2px 4px; "
                " border-radius: 3px; } "
                f"QLineEdit:hover {{ border-color: {T['outline-edge']}; "
                f" background: {T['paper-hover']}; }} "
                f"QLineEdit:focus {{ border-color: {T['outline-edge-focus']}; "
                f" background: {T['field']}; }}")
        else:
            self.title_input.setStyleSheet(
                "QLineEdit { font-size: 13px; font-weight: 600; "
                f" color: {T['text-strong']}; background: transparent; "
                " border: 1px solid transparent; padding: 2px 4px; "
                " border-radius: 3px; } "
                f"QLineEdit:hover {{ border-color: {T['outline-edge']}; "
                f" background: {T['paper-hover']}; }} "
                f"QLineEdit:focus {{ border-color: {T['outline-edge-focus']}; "
                f" background: {T['field']}; }}")

    def _on_toggled(self, checked: bool) -> None:
        self._checked = checked
        self._apply_card_style()
        self._apply_title_style()
        self.toggled.emit(self._index, checked)

    def _toggle_expanded(self) -> None:
        if self.body is None:
            return
        self._expanded = not self._expanded
        self.body.setVisible(self._expanded)
        self.expand_btn.setText("▾" if self._expanded else "▸")
        self.expand_btn.setToolTip(
            "Hide the details" if self._expanded
            else "Show the details")


class OutlinePanel(QWidget):
    """Beat-by-beat outline checklist bound to a chapter."""

    outline_changed = pyqtSignal(str)
    # Per-beat AI help — ferried up from a card's ✨ button so
    # MainWindow can route into the outline chat.
    # (beat_title, beat_body_md, beat_stage)
    beat_ai_help_requested = pyqtSignal(str, str, str)

    _AUTOSAVE_DEBOUNCE_MS = 600
    # The two words of the button between the list and its text (LF.7).
    AS_TEXT, AS_LIST = "Edit as text", "Back to the list"
    AS_TEXT_TIP = "The events as plain text, to change many at once."
    AS_LIST_TIP = "The events as cards again. What you typed is kept."
    _PLACEHOLDER_NO_CHAPTER = (
        "Open a chapter to see its events.")
    # LF.4: the Planner draws its own (``empty_state``: these words, and the
    # ways to fill the list); this is the outline's as text.
    _PLACEHOLDER_EMPTY = (
        "The events of this chapter, in order, to tick off as you "
        "write them.")

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("outlinePanel")
        # Suppress autosave when WE are mutating widgets (chapter
        # switch / AI write / mode toggle / checkbox-driven rewrite).
        self._suppress_autosave = False
        self._current_chapter_title: Optional[str] = None
        self._current_chapter_id: Optional[str] = None
        # Canonical markdown source — checklist + edit views are both
        # derived from this. Edit mode mirrors edits back into _source
        # via _on_edit_text_changed.
        self._source: str = ""
        # Default to Checklist view.
        self._checklist_mode: bool = True
        # Holds the parsed beats currently shown so checkbox toggles
        # can rewrite the right line. Re-populated on every render.
        self._beats: List[_Beat] = []
        self._preamble: str = ""
        # Index of the currently-selected beat card. Survives
        # re-renders so the highlight reattaches after edits / sync
        # rebuilds, as long as the same beat index still exists.
        self._selected_index: Optional[int] = None
        # D.17: what the host (the Planner's Events tab) adds. Each
        # card is passed to ``card_extras(card, index, beat)`` once it
        # is made; ``confirm_remove(index, beat)`` asks before a beat
        # goes (False keeps it); the host can hide "+ Add Beat" when
        # it has its own + Add.
        self.card_extras = None
        self.confirm_remove = None
        self.show_add_button = True
        # Z.2: ``form_link(container, has_beats)`` may give a link for
        # the part's form (``part_form_ui``): it takes the empty line's
        # place, or comes after the cards. None: nothing, as before.
        self.form_link = None
        # LF.4: ``empty_state(container)`` gives what is drawn while a chapter
        # has no beats; ``drawn()`` is called when what is drawn has changed.
        self.empty_state = None
        self.drawn = None
        self._empty = None

        self._init_ui()

        self._autosave_timer = QTimer(self)
        self._autosave_timer.setSingleShot(True)
        self._autosave_timer.timeout.connect(self._emit_outline_changed)

    # ── UI setup ──────────────────────────────────────────────────

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self.header_frame = QFrame()
        self.header_frame.setStyleSheet(
            f"QFrame {{ background-color: {COLORS['primary_dark']}; border-radius: 6px; }}")
        header_layout = QHBoxLayout(self.header_frame)
        header_layout.setContentsMargins(10, 4, 10, 4)
        header_layout.setSpacing(8)

        title_label = self.title_label = QLabel("📋  Chapter Outline")
        title_label.setStyleSheet(
            f"QLabel {{ background-color: transparent; color: {_tc('on-primary')}; "
            " font-size: 12px; font-weight: 600; padding: 2px; }")
        header_layout.addWidget(title_label)
        header_layout.addStretch()

        self.chapter_label = QLabel("(no chapter)")
        self.chapter_label.setStyleSheet(
            f"color: {_tc('on-fill-soft')}; font-size: 11px;")
        header_layout.addWidget(self.chapter_label)

        # Mode toggle — flips between the list (cards) and its text
        # (raw markdown). In the Planner its More ▾ presses it (LF.7).
        self.mode_btn = QPushButton(self.AS_TEXT)
        self.mode_btn.setToolTip(self.AS_TEXT_TIP)
        self.mode_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mode_btn.setStyleSheet(
            f"QPushButton {{ background-color: {_tc('on-fill-wash')}; "
            f" color: {_tc('on-primary')}; border: 1px solid {_tc('on-fill-edge')}; "
            " border-radius: 4px; padding: 2px 8px; font-size: 11px; "
            " font-weight: 500; } "
            "QPushButton:hover { background-color: "
            " rgba(255,255,255,0.25); }")
        self.mode_btn.clicked.connect(self._toggle_mode)
        header_layout.addWidget(self.mode_btn)

        layout.addWidget(self.header_frame)

        # Stack: page 0 = checklist (scroll area), page 1 = raw edit.
        self._stack = QStackedWidget()
        layout.addWidget(self._stack, stretch=1)

        # Checklist page — scroll area wrapping a vertical list of
        # _BeatCard widgets (plus a preamble label when present).
        # Always show the vertical scrollbar so the user can see
        # there's more content below the visible area; horizontal
        # scroll never shows (cards wrap text instead).
        self._checklist_scroll = QScrollArea()
        self._checklist_scroll.setWidgetResizable(True)
        self._checklist_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._checklist_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self._checklist_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._checklist_scroll.setStyleSheet(
            f"QScrollArea {{ background-color: {T['paper']}; "
            f" border: 1px solid {T['outline-edge']}; border-radius: 6px; }} "
            f"QScrollBar:vertical {{ background: {T['paper-track']}; "
            " width: 10px; border-radius: 5px; margin: 4px 2px; } "
            f"QScrollBar::handle:vertical {{ background: {T['paper-handle']}; "
            " border-radius: 5px; min-height: 24px; } "
            "QScrollBar::handle:vertical:hover { "
            f" background: {T['paper-handle-hover']}; }} "
            "QScrollBar::add-line:vertical, "
            "QScrollBar::sub-line:vertical { height: 0; } "
            "QScrollBar::add-page:vertical, "
            "QScrollBar::sub-page:vertical { background: transparent; }")
        self._checklist_container = QWidget()
        self._checklist_container.setStyleSheet(
            "background: transparent;")
        self._checklist_layout = QVBoxLayout(self._checklist_container)
        self._checklist_layout.setContentsMargins(8, 8, 8, 8)
        self._checklist_layout.setSpacing(8)
        self._checklist_layout.addStretch()
        self._checklist_scroll.setWidget(self._checklist_container)
        self._stack.addWidget(self._checklist_scroll)

        # Raw-edit page — QTextEdit that holds the markdown source.
        self.editor = QTextEdit()
        self.editor.setPlaceholderText(self._PLACEHOLDER_NO_CHAPTER)
        self.editor.setStyleSheet(
            f"QTextEdit {{ background-color: {T['paper']}; "
            f" border: 1px solid {T['outline-edge']}; border-radius: 6px; "
            " padding: 8px; font-family: 'SF Mono', Menlo, "
            " Consolas, monospace; font-size: 12px; "
            " line-height: 1.45; } "
            f"QTextEdit:focus {{ border-color: {T['outline-edge-focus']}; }}")
        self.editor.textChanged.connect(self._on_edit_text_changed)
        self._stack.addWidget(self.editor)

        # Start in checklist mode.
        self._stack.setCurrentIndex(0)
        self.setEnabled(False)  # disabled until a chapter loads

    # ── public API ────────────────────────────────────────────────

    def load_chapter(self,
                     chapter_id: Optional[str],
                     chapter_title: Optional[str],
                     outline_text: Optional[str]) -> None:
        """Bind the panel to a chapter and load its outline."""
        # Flush any pending autosave for the previous chapter BEFORE
        # we swap state — otherwise we'd write the new outline back
        # under the new chapter's id and shred the old chapter's
        # outline.
        if self._autosave_timer.isActive():
            self._autosave_timer.stop()
            self._emit_outline_changed()

        self._current_chapter_id = chapter_id
        self._current_chapter_title = chapter_title
        self._source = outline_text or ""
        # Drop any selection from the previous chapter — the new
        # chapter's beats are unrelated.
        self._selected_index = None

        if chapter_id is None:
            self.chapter_label.setText("(no chapter)")
            self.setEnabled(False)
            self.editor.setPlaceholderText(self._PLACEHOLDER_NO_CHAPTER)
            self._render()
            return

        label = (chapter_title or "(untitled)").strip()
        if len(label) > 40:
            label = label[:37] + "…"
        self.chapter_label.setText(label)
        self.setEnabled(True)
        from src.models import project_kind   # LF.4: the kind's words
        self.editor.setPlaceholderText(
            project_kind.say(None, self._PLACEHOLDER_EMPTY))
        self._render()

    def set_outline_text(self, text: str) -> None:
        """Programmatically replace the outline (e.g. AI write)."""
        self._source = text or ""
        self._render()
        self._emit_outline_changed()

    def append_outline_text(self, text: str) -> None:
        """Append text to the outline (e.g. AI Edit-mode refinement)."""
        if not text:
            return
        existing = self.get_outline_text()
        merged = (existing.rstrip() + "\n\n" + text.strip()
                  if existing.strip() else text.strip())
        self._source = merged
        self._render()
        self._emit_outline_changed()

    def get_outline_text(self) -> str:
        """Return the canonical markdown source.

        In Edit mode, captures any pending user edits from the
        editor first so callers always see the freshest text.
        """
        if not self._checklist_mode:
            self._source = self.editor.toPlainText()
        return self._source

    def has_content(self) -> bool:
        return bool(self.get_outline_text().strip())

    def current_chapter_id(self) -> Optional[str]:
        return self._current_chapter_id

    def current_chapter_title(self) -> Optional[str]:
        return self._current_chapter_title

    # Public for tests — exposes the parsed beat list of the
    # currently-rendered checklist (read-only snapshot).
    def beats(self) -> List[Tuple[bool, str]]:
        return [(b.checked, b.title) for b in self._beats]

    # ── render path ───────────────────────────────────────────────

    def _render(self) -> None:
        """Push self._source into the active view."""
        self._suppress_autosave = True
        try:
            if self._checklist_mode:
                self._render_checklist()
                self._stack.setCurrentIndex(0)
            else:
                self.editor.setPlainText(self._source or "")
                self._stack.setCurrentIndex(1)
                self._say_drawn()
        finally:
            self._suppress_autosave = False

    def _render_checklist(self) -> None:
        """Re-parse the source + rebuild the beat-card list."""
        # Parse first so _beats / _preamble are current before we
        # repopulate the layout — checkbox callbacks consult them.
        self._preamble, self._beats = _parse_beats(self._source)

        # Tear down existing beat-card widgets (preserve the
        # trailing stretch).
        layout = self._checklist_layout
        while layout.count() > 1:
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        # Preamble line — only when there's text BEFORE the first
        # beat. AI outputs typically start with `[OUTLINE — REMAINING
        # BEATS]` then the first `## Beat 1: …` heading.
        # Pass the scroll container as parent at construction (see
        # _BeatCard.__init__ for the macOS-fullscreen Spaces-switch
        # rationale).
        if self._preamble.strip():
            preamble_view = QTextEdit(self._checklist_container)
            preamble_view.setReadOnly(True)
            preamble_view.setFrameShape(QFrame.Shape.NoFrame)
            preamble_view.setStyleSheet(
                "QTextEdit { background: transparent; "
                f" border: none; color: {COLORS['ink_faint']}; "
                " font-size: 11px; padding: 0; }")
            preamble_view.setMarkdown(self._preamble)
            doc = preamble_view.document()
            doc.setTextWidth(360)
            h = int(doc.size().height()) + 8
            preamble_view.setFixedHeight(min(max(h, 24), 120))
            layout.insertWidget(0, preamble_view)
            insert_at = 1
        else:
            insert_at = 0

        link = self._form_link(bool(self._beats))   # Z.2: None for every part without one
        self._empty = None
        if not self._beats and link is not None:
            layout.insertWidget(insert_at, link)
        elif (not self._beats and self.empty_state is not None
              and self._current_chapter_id is not None):
            self._empty = self.empty_state(self._checklist_container)   # LF.4
            layout.insertWidget(insert_at, self._empty)
        elif not self._beats:
            from src.models import project_kind
            from src.ui import kind_words
            empty = kind_words.app_text(QLabel(
                project_kind.say(None, self._PLACEHOLDER_NO_CHAPTER
                                 if self._current_chapter_id is None
                                 else self._PLACEHOLDER_EMPTY),
                self._checklist_container))
            empty.setWordWrap(True)
            empty.setStyleSheet(
                f"QLabel {{ color: {T['text-body']}; font-size: 12px; "
                " padding: 12px; }")
            layout.insertWidget(insert_at, empty)
        else:
            total = len(self._beats)
            for i, beat in enumerate(self._beats):
                card = _BeatCard(
                    i, beat, total=total,
                    parent=self._checklist_container)
                card.toggled.connect(self._on_beat_toggled)
                card.title_edited.connect(self._on_beat_title_edited)
                card.body_edited.connect(self._on_beat_body_edited)
                card.move_requested.connect(self._on_beat_move_requested)
                card.remove_requested.connect(
                    self._on_beat_remove_requested)
                card.ai_help_requested.connect(
                    self._on_beat_ai_help_requested)
                card.selected.connect(self._on_beat_selected)
                card.drop_requested.connect(self._on_beat_drop_requested)
                # Restore selection highlight if this beat was the
                # selected one before the re-render.
                if (self._selected_index is not None
                        and i == self._selected_index):
                    card.set_selected(True)
                layout.insertWidget(insert_at + i, card)
                if self.card_extras is not None:
                    try:
                        self.card_extras(card, i, beat)
                    except Exception as e:     # never lose the list
                        print(f"[outline] card extras: {e}")
            insert_at += total
            if link is not None:                  # Z.2: the outline's missing cards
                layout.insertWidget(insert_at, link)
                insert_at += 1

        self._say_drawn()
        # "+ Add Beat" button at the bottom — always visible so the
        # user can grow the outline without diving into source mode
        # (in the Planner its + Add does this, D.17).
        if not self.show_add_button:
            return
        add_btn = QPushButton("+ Add Beat", self._checklist_container)
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.setStyleSheet(
            f"QPushButton {{ background: {T['paper-track']}; "
            f" border: 1px dashed {T['paper-edge']}; border-radius: 6px; "
            f" color: {T['paper-ink']}; font-size: 12px; "
            " font-weight: 500; padding: 8px; } "
            f"QPushButton:hover {{ background: {T['paper-button-hover']}; "
            f" border-color: {T['paper-edge-hover']}; color: {T['paper-ink-hover']}; }}")
        add_btn.clicked.connect(self._on_beat_add_requested)
        layout.insertWidget(insert_at, add_btn)

    # ── event handlers ────────────────────────────────────────────

    def _on_edit_text_changed(self) -> None:
        if self._suppress_autosave:
            return
        if self._checklist_mode:
            return
        # User editing raw markdown — capture into source + debounce
        # the autosave.
        self._source = self.editor.toPlainText()
        self._autosave_timer.start(self._AUTOSAVE_DEBOUNCE_MS)

    def _on_beat_toggled(self, index: int, checked: bool) -> None:
        if self._suppress_autosave:
            return
        if not (0 <= index < len(self._beats)):
            return
        self._beats[index].checked = checked
        # Rewrite the canonical source. Serialization always emits
        # [x]/[ ] markers — beats that previously had no marker gain
        # one on this save. That's intentional: the user just took an
        # action that justifies normalizing the file.
        self._source = _serialize_beats(self._preamble, self._beats)
        # Persist immediately — checkbox state changes feel like a
        # commit, not a draft, so don't debounce.
        self._emit_outline_changed()

    def _on_beat_title_edited(self,
                                index: int, new_title: str) -> None:
        """Inline title edit — rebuild source + debounced save."""
        if self._suppress_autosave:
            return
        if not (0 <= index < len(self._beats)):
            return
        # Renumber the title back into "Beat N: <title>" form. The
        # serializer doesn't add the prefix; titles are stored
        # verbatim in _Beat.title and the prefix is part of that
        # title (the parser keeps it).
        bare = (new_title or "").strip()
        self._beats[index].title = (
            f"Beat {index + 1}: {bare}" if bare
            else f"Beat {index + 1}")
        self._source = _serialize_beats(
            self._preamble, self._beats)
        # Title-edit is a typing event — debounce so we don't
        # autosave on every keystroke.
        self._autosave_timer.start(self._AUTOSAVE_DEBOUNCE_MS)

    def _on_beat_body_edited(self,
                               index: int, new_body_md: str) -> None:
        """Inline body edit — rebuild source + debounced save.

        The body comes back as a markdown string from Qt's
        ``toMarkdown``. We split into lines so the serializer can
        rejoin them under the beat heading. Reconciliation with
        ``chapter.planning.events`` happens via the existing
        ``outline_changed`` signal listener in main_window.
        """
        if self._suppress_autosave:
            return
        if not (0 <= index < len(self._beats)):
            return
        # Strip trailing whitespace lines from the toMarkdown output
        # so the source doesn't accumulate blank lines on every
        # keystroke.
        body_lines = (new_body_md or "").rstrip().split("\n")
        self._beats[index].body_lines = body_lines
        self._source = _serialize_beats(
            self._preamble, self._beats)
        self._autosave_timer.start(self._AUTOSAVE_DEBOUNCE_MS)

    def _on_beat_move_requested(self,
                                  index: int, direction: int) -> None:
        """Swap the beat with its neighbour + re-render."""
        if not (0 <= index < len(self._beats)):
            return
        target = index + direction
        if not (0 <= target < len(self._beats)):
            return
        beats = self._beats
        beats[index], beats[target] = beats[target], beats[index]
        # Renumber titles to match new positions ("Beat N: title").
        self._renumber_beat_titles()
        self._source = _serialize_beats(
            self._preamble, self._beats)
        # Re-render so the cards land in the new order.
        self._render_checklist()
        self._emit_outline_changed()

    def _on_beat_remove_requested(self, index: int) -> None:
        """Remove the beat + renumber + re-render."""
        if not (0 <= index < len(self._beats)):
            return
        ask = self.confirm_remove
        if ask is not None and not ask(index, self._beats[index]):
            return
        del self._beats[index]
        self._renumber_beat_titles()
        self._source = _serialize_beats(
            self._preamble, self._beats)
        self._render_checklist()
        self._emit_outline_changed()

    def _on_beat_drop_requested(self, source: int, target: int) -> None:
        """A card was dragged onto another: after the drag has ended
        (the cards are rebuilt), move the beat to the target's place."""
        from PyQt6 import sip

        def later():
            if not sip.isdeleted(self):
                self.move_beat(source, target)
        QTimer.singleShot(0, later)

    def move_beat(self, source: int, target: int) -> bool:
        """Move beat ``source`` to position ``target`` (D.17: drag)."""
        beats = self._beats
        if not (0 <= source < len(beats) and 0 <= target < len(beats)) \
                or source == target:
            return False
        beat = beats.pop(source)
        beats.insert(target, beat)
        if self._selected_index == source:
            self._selected_index = target
        self._renumber_beat_titles()
        self._source = _serialize_beats(self._preamble, self._beats)
        self._render_checklist()
        self._emit_outline_changed()
        return True

    def empty_shown(self):
        """LF.4: the host's empty state while it is what is drawn, or None."""
        return self._empty if self._checklist_mode else None

    def _say_drawn(self) -> None:
        if self.drawn is not None:
            self.drawn()

    def _form_link(self, has_beats: bool):
        """Z.2: the host's link for the part's form, or None."""
        if self.form_link is None:
            return None
        try:
            return self.form_link(self._checklist_container, has_beats)
        except Exception as e:                    # never lose the list
            print(f"[outline] form link: {e}")
            return None

    def add_beats(self, titles: List[str]) -> int:
        """Z.2: append an empty beat for each title, as + Add does, with one
        change sent. Returns how many were added."""
        titles = [t for t in (titles or []) if (t or "").strip()]
        if not titles or self._current_chapter_id is None:
            return 0
        if not self._checklist_mode:
            self._source = self.editor.toPlainText()
        self._preamble, self._beats = _parse_beats(self._source)
        for t in titles:
            self._beats.append(_Beat(checked=False,
                                     title=f"Beat {len(self._beats) + 1}: {t.strip()}",
                                     body_lines=[]))
        self._source = _serialize_beats(self._preamble, self._beats)
        self._render()
        self._emit_outline_changed()
        return len(titles)

    def refresh_cards(self) -> None:
        """Z.2: draw the cards again from what is held (a form was chosen)."""
        self._render()

    def add_beat(self) -> None:
        """Append an empty beat (the + Add Beat button; the Planner's
        + Add since D.17)."""
        self._on_beat_add_requested()

    def select_beat(self, index: int) -> None:
        """Select beat ``index`` and scroll its card into view."""
        self._on_beat_selected(index)
        for card in self.cards():
            if card._index == index:
                self._checklist_scroll.ensureWidgetVisible(card)

    def cards(self) -> List["_BeatCard"]:
        """The beat cards shown, in order."""
        layout = self._checklist_layout
        out = []
        for i in range(layout.count()):
            w = layout.itemAt(i).widget()
            if isinstance(w, _BeatCard):
                out.append(w)
        return out

    def _on_beat_add_requested(self) -> None:
        """Append a new empty beat at the end + re-render."""
        new_index = len(self._beats) + 1
        self._beats.append(_Beat(
            checked=False,
            title=f"Beat {new_index}: ",
            body_lines=[],
        ))
        self._source = _serialize_beats(
            self._preamble, self._beats)
        self._render_checklist()
        self._emit_outline_changed()

    def _on_beat_ai_help_requested(self, index: int) -> None:
        """Bubble per-beat AI help up to MainWindow."""
        if not (0 <= index < len(self._beats)):
            return
        # Selecting on AI request gives the user a clear visual
        # anchor for which beat the chat is now focused on.
        self._on_beat_selected(index)
        beat = self._beats[index]
        body = "\n".join(beat.body_lines).strip()
        # Strip "Beat N:" prefix for a cleaner title.
        bare_title = _BeatCard._strip_beat_prefix(beat.title)
        self.beat_ai_help_requested.emit(
            bare_title, body, "")

    def _on_beat_selected(self, index: int) -> None:
        """Single-select: highlight ``index`` and unhighlight the rest."""
        if not (0 <= index < len(self._beats)):
            return
        self._selected_index = index
        layout = self._checklist_layout
        for i in range(layout.count()):
            w = layout.itemAt(i).widget()
            if isinstance(w, _BeatCard):
                w.set_selected(w._index == index)

    def selected_beat_index(self) -> Optional[int]:
        """Return the currently-selected beat index (None if none)."""
        return self._selected_index

    def all_beats(self) -> List[_Beat]:
        """Public accessor for the parsed beat list (read-only snapshot)."""
        return list(self._beats)

    def update_beat_body(self,
                          index: int,
                          new_body_md: str,
                          new_title: Optional[str] = None) -> bool:
        """Replace ONLY one beat's body (and optionally title).

        Used by the focused-beat AI flow: the user clicks ✨ on a
        beat, AI asks questions, then produces JSON for that beat.
        We need to push that JSON's rendered markdown into THAT
        specific beat's body — not into staging, not as a new beat,
        not appended to the panel.

        Returns True on success, False if ``index`` is out of range
        (e.g. the user deleted the beat while the AI was thinking).

        Persists via the standard outline_changed signal so
        chapter.planning.outline + planning.events both pick up
        the change through the existing sync chain.
        """
        if not (0 <= index < len(self._beats)):
            return False
        body_lines = (new_body_md or "").rstrip().split("\n")
        self._beats[index].body_lines = body_lines
        if new_title:
            # Renumber prefix is reapplied by _renumber_beat_titles
            # so callers can pass a bare title without "Beat N:".
            bare = (new_title or "").strip()
            self._beats[index].title = (
                f"Beat {index + 1}: {bare}" if bare
                else f"Beat {index + 1}")
        self._source = _serialize_beats(
            self._preamble, self._beats)
        # Re-render the checklist so the new body shows up
        # immediately; emit outline_changed so MainWindow persists
        # the edit + reconciles the events list.
        self._render_checklist()
        self._emit_outline_changed()
        return True

    def _renumber_beat_titles(self) -> None:
        """Rewrite each beat title's ``Beat N`` prefix to match index."""
        import re as _re
        for i, beat in enumerate(self._beats):
            bare = _re.sub(
                r"^\s*Beat\s+\d+\s*[:\-—]\s*", "",
                beat.title or "", flags=_re.IGNORECASE).strip()
            beat.title = (
                f"Beat {i + 1}: {bare}" if bare
                else f"Beat {i + 1}")

    def _emit_outline_changed(self) -> None:
        if self._current_chapter_id is None:
            return
        if not self._checklist_mode:
            self._source = self.editor.toPlainText()
        self.outline_changed.emit(self._source)

    def show_list(self) -> None:
        """The cards, whatever is shown; what was typed as text is kept."""
        if not self._checklist_mode:
            self._toggle_mode()

    def _toggle_mode(self) -> None:
        if self._checklist_mode:
            # Checklist → Source view (raw markdown for advanced edits).
            self._checklist_mode = False
            self.mode_btn.setText(self.AS_LIST)
            self.mode_btn.setToolTip(self.AS_LIST_TIP)
            self._render()
            # Focus the source editor so the user can type
            # immediately. Deferred to the next event-loop tick
            # because calling setFocus in the middle of a stack
            # switch on macOS can race with the Cocoa focus chain
            # and (when in fullscreen) trigger a Spaces switch.
            # ``soon``: the chapter may be shut before then (LF.7).
            soon(lambda: self.editor.setFocus(
                Qt.FocusReason.OtherFocusReason), self, self.editor)
        else:
            # Source → Checklist: capture pending source edits before
            # parsing back into beats.
            self._source = self.editor.toPlainText()
            self._checklist_mode = True
            self.mode_btn.setText(self.AS_TEXT)
            self.mode_btn.setToolTip(self.AS_TEXT_TIP)
            self._render()
            # Focus the scroll area so wheel scroll works without
            # a second click into the panel. Deferred for the same
            # macOS-fullscreen reason as the source-mode branch.
            soon(lambda: self._checklist_scroll.setFocus(
                Qt.FocusReason.OtherFocusReason), self, self._checklist_scroll)
            # If the user actually edited the source while in Edit
            # mode, persist now so leaving Edit mode is a commit
            # boundary. The autosave debounce may not have fired yet.
            self._emit_outline_changed()

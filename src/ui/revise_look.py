"""Revise in Nocturne (piece N.8): the Critique's scorecard, Prose Profile
and Attributions.

DESIGN.md, *Components* (scorecard, stage ribbon, stat tile) and the mocks
``revise_critique_scorecard``, ``revise_prose_profile`` and
``revise_attributions_audit``. Each function is one file's call line and
does nothing in Light: Light is today's app.

* ``heading(title, description)``: a screen's title and the line under it
  in the screen-title and body styles (shared by the later screens).
* ``score_header(table)``: the scorecard's column names, each check's stage
  in small capitals in the stage's colour over its name, as the mock.
* ``chip_cells(table)`` with ``mark(item, status)``: each cell a chip (the
  state's colour at 12% with its edge and the figure in mono), a dash in
  ``text-disabled`` where nothing was checked.
* ``ribbon_html(...)``: the stages joined by chevrons, each stage shown in
  the table a chip in its colour.
* ``legend_mark()``: the legend's dot.
* ``cards(scorecard)``: the headline, the ribbon and the table each in a
  card, with a thin share bar (ready, needs work, problem; counted cells
  only) above the legend; ``share(scorecard, grid)`` fills it.
* ``setup_columns(section, groups)``: "Detailed critique"'s groups side by
  side from 1200 px wide.
* ``prose_columns(widget, panel)``: Prose Profile's targets and "This
  chapter" side by side, about 58% and 42%, stacked under 1200 px.
* ``attributions(tab, header, splitter)``: the heading at the top, the
  list and the preview at 58% and 42%, without the gaps between them.

Nothing here is stored; no control is added, removed or renamed, and no
word on screen changes.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Iterable, List, Optional

from PyQt6.QtCore import QEvent, QObject, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import (
    QBoxLayout, QHeaderView, QSizePolicy, QStyle, QStyledItemDelegate, QWidget,
)

from src.ui import theme
from src.ui.styles import T
from src.ui.seen import word_ink

STATUS_ROLE = Qt.ItemDataRole.UserRole + 7     # a cell's state, for its chip
TONED_ROLE = Qt.ItemDataRole.UserRole + 8      # a toned-down check (4.3): drawn fainter
WIDE = 1200                                    # DESIGN.md: two columns from here

_SCORE = {"ready": "score-ready", "needs_work": "score-needs-work", "problem": "score-problem",
          "needs_model": "score-not-counted", "could_not_check": "score-not-counted",
          "info": "info"}
COUNTED = ("ready", "needs_work", "problem")


def _on() -> bool:
    return theme.is_nocturne()


# ── A screen's heading ───────────────────────────────────────────────────

def heading(title: Any, description: Any = None, crumb: str = "",
            actions: Iterable[Any] = ()) -> None:
    """The title in the screen-title style and the line under it in the
    body style, in the soft text colour (Nocturne). With ``crumb`` (N.8b,
    "Revise / Critique": names the app already has) a small-capitals line
    above the title; ``actions`` (widgets already on the screen) move to
    the title's right, and under it on a narrow window."""
    if not _on():
        return
    try:
        from src.ui import fonts
        title.setStyleSheet("padding: 2px 0;")
        title.setProperty("heading", True)               # the app-wide style's title
        title.style().unpolish(title)
        title.style().polish(title)
        if description is not None:
            fonts.give(description, "body", f"color: {T['ink_soft']}; padding: 0 0 6px 0;")
            description.setMaximumWidth(820)             # the mock's measure, not the width
        if crumb or actions:
            _heading_row(title, description, crumb, list(actions))
    except Exception as e:                               # the words stay as they were
        print(f"[revise look] heading: {e}")


def crumb_html(crumb: str) -> str:
    import html
    parts = [html.escape(x.strip()) for x in crumb.split("/") if x.strip()]
    if not parts:
        return ""
    sep = f"<span style='color:{T['text-disabled']}'>&nbsp;/&nbsp;</span>"
    head = f"<span style='color:{word_ink('primary-text')}'>{parts[0]}</span>"
    rest = [f"<span style='color:{word_ink('text-faint')}'>{x}</span>" for x in parts[1:]]
    return sep.join([head] + rest)


def _heading_row(title: Any, description: Any, crumb: str, actions: List[Any]) -> None:
    from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout
    from src.ui import fonts
    from src.ui.ui_kit import stack_when_narrow
    parent_layout = title.parentWidget().layout() if title.parentWidget() else None
    if parent_layout is None:
        return
    at = parent_layout.indexOf(title)
    holder = QWidget()
    holder.setObjectName("screenHeading")
    row = QHBoxLayout(holder)
    row.setContentsMargins(4, 0, 0, 4)
    row.setSpacing(12)
    words = QVBoxLayout()
    words.setSpacing(2)
    if crumb:
        line = QLabel(crumb_html(crumb))
        line.setObjectName("screenCrumb")
        line.setTextFormat(Qt.TextFormat.RichText)
        fonts.give(line, "eyebrow", "padding-left: 4px;")
        words.addWidget(line, 0, Qt.AlignmentFlag.AlignLeft)
        holder.crumb = line
    parent_layout.removeWidget(title)
    words.addWidget(title)
    if description is not None:
        parent_layout.removeWidget(description)
        line_row = QHBoxLayout()                       # up to its measure, from the left
        line_row.setContentsMargins(0, 0, 0, 0)
        line_row.addWidget(description, 1)
        line_row.addStretch(0)
        words.addLayout(line_row)
    row.addLayout(words, 1)
    if actions:
        side = QHBoxLayout()
        side.setSpacing(8)
        for w in actions:
            if w.parentWidget() is not None and w.parentWidget().layout() is not None:
                w.parentWidget().layout().removeWidget(w)
            from PyQt6.QtWidgets import QSizePolicy
            w.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
            side.addWidget(w, 0, Qt.AlignmentFlag.AlignTop)
        row.addLayout(side)
        stack_when_narrow(row, holder, lambda: 760)
    across = (parent_layout.inherits("QBoxLayout")
              and parent_layout.direction() in (QBoxLayout.Direction.LeftToRight,
                                                QBoxLayout.Direction.RightToLeft))
    parent_layout.insertWidget(max(0, at), holder, 1 if across else 0)   # a row: take its width


# ── The scorecard's column names ─────────────────────────────────────────

class ScoreHeader(QHeaderView):
    """Each column's stage in small capitals in its colour, the check's name
    under it; the lines are the item's own text."""

    def paintSection(self, painter, rect, logical):            # noqa: N802 (Qt)
        if not rect.isValid():
            return
        table = self.parent()
        item = table.horizontalHeaderItem(logical) if table is not None else None
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(rect, QColor(T["card"]))
        painter.setPen(QColor(T["border"]))
        painter.drawLine(rect.bottomLeft(), rect.bottomRight())
        if item is not None:
            lines = item.text().split("\n")
            stage = lines[0] if len(lines) > 1 else ""
            names = lines[1:] if stage else lines
            brush = item.foreground()
            stage_colour = (brush.color() if brush.style() != Qt.BrushStyle.NoBrush
                            else QColor(T["ink_soft"]))
            from src.ui.ui_kit import PALETTE
            toned = stage_colour.name().lower() == QColor(PALETTE["ink_faint"]).name().lower()
            small = QFont(self.font())
            small.setPixelSize(max(9, self.fontMetrics().height() * 10 // 17))
            small.setCapitalization(QFont.Capitalization.AllUppercase)
            small.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 106)
            sfm, nfm = QFontMetrics(small), self.fontMetrics()
            total = (sfm.height() + 2 if stage else 0) + nfm.lineSpacing() * len(names)
            y = rect.top() + max(2, (rect.height() - total) // 2)
            inner = rect.adjusted(4, 0, -4, 0)
            if stage:
                painter.setFont(small)
                painter.setPen(stage_colour)
                painter.drawText(inner.left(), y, inner.width(), sfm.height(),
                                 Qt.AlignmentFlag.AlignCenter, stage)
                y += sfm.height() + 2
            painter.setFont(self.font())
            painter.setPen(QColor(word_ink("text-faint") if toned else T["text"]))
            for name in names:
                painter.drawText(inner.left(), y, inner.width(), nfm.lineSpacing(),
                                 Qt.AlignmentFlag.AlignCenter, name)
                y += nfm.lineSpacing()
        painter.restore()


def score_header(table: Any) -> None:
    """Put the two-colour header on the scorecard (Nocturne). Called before
    the header is set up, so its settings apply to this one."""
    if not _on():
        return
    try:
        header = ScoreHeader(Qt.Orientation.Horizontal, table)
        header.setSectionsClickable(True)
        table.setHorizontalHeader(header)
    except Exception as e:
        print(f"[revise look] header: {e}")


# ── Cells as chips ───────────────────────────────────────────────────────

def mark(item: Any, status: str) -> None:
    """Note a cell's state for its chip (does nothing visible in Light)."""
    item.setData(STATUS_ROLE, status)


def mark_toned(item: Any) -> None:
    item.setData(TONED_ROLE, True)


class ChipDelegate(QStyledItemDelegate):
    """A cell with a state is a chip; an empty one a dash; others as before."""

    def paint(self, painter, option, index):                  # noqa: N802 (Qt)
        status = index.data(STATUS_ROLE)
        text = index.data(Qt.ItemDataRole.DisplayRole) or ""
        if not status and text:
            return super().paint(painter, option, index)
        from src.ui import fonts
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if index.data(TONED_ROLE):
            painter.setOpacity(0.5)
        r = option.rect
        mono = QFont(fonts.family("metric"))
        mono.setPixelSize(fonts.px("metric") + 1)
        mono.setWeight(QFont.Weight.DemiBold)
        fm = QFontMetrics(mono)
        painter.setFont(mono)
        if not status:
            painter.setPen(QColor(T["text-disabled"]))
            painter.setOpacity(1.0)
            painter.drawText(r, Qt.AlignmentFlag.AlignCenter, "–")
        else:
            base = theme.color(_SCORE.get(status, "score-not-counted"))
            counted = status in COUNTED
            w = min(r.width() - 8, max(fm.horizontalAdvance(text) + 16, 26))
            h = min(r.height() - 6, fm.height() + 6)
            chip = QRectF(r.center().x() - w / 2 + 0.5, r.center().y() - h / 2 + 0.5, w, h)
            painter.setPen(QPen(QColor(theme.tint(base, 0.45 if counted else 0.6, "field")), 1))
            fill = theme.tint(base, 0.14 if counted else 0.3, "field")
            painter.setBrush(QColor(fill))
            painter.drawRoundedRect(chip, T["radius-sm"], T["radius-sm"])
            painter.setOpacity(1.0)             # a toned-down one's chip is faint, its figure grey (LF.20)
            quiet = index.data(TONED_ROLE) or not counted
            painter.setPen(QColor(word_ink("text-faint") if quiet else word_ink(base, fill)))
            painter.drawText(chip, Qt.AlignmentFlag.AlignCenter, text)
        if option.state & QStyle.StateFlag.State_HasFocus:          # the keyboard's place
            painter.setOpacity(1.0)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(T["primary"]), 1))
            painter.drawRoundedRect(QRectF(r).adjusted(1.5, 1.5, -1.5, -1.5),
                                    T["radius-sm"], T["radius-sm"])
        painter.restore()


def chip_cells(table: Any) -> None:
    if not _on():
        return
    table.setItemDelegate(ChipDelegate(table))
    table.setShowGrid(False)


# ── The stage ribbon ─────────────────────────────────────────────────────

def ribbon_html(stages: Iterable[str], labels: Dict[str, str], with_checks: List[str],
                collapsed: Callable[[str], bool], colours: Dict[str, str],
                hint: str) -> Optional[str]:
    """The stages joined by chevrons; a stage shown in the table is a chip
    in its colour, a folded one its name with "▸"; ``None`` in Light."""
    if not _on():
        return None
    import html
    parts = []
    for stage in stages:
        label = html.escape(labels.get(stage, stage))
        fill = theme.tint(colours.get(stage, T["text"]), 0.16)
        colour = word_ink(colours.get(stage, T["text"]), fill)
        if stage not in with_checks:
            parts.append(f"<span style='color:{word_ink('text-disabled')}' "
                         f"title='No checks for this stage yet'>{label}</span>")
        elif collapsed(stage):
            parts.append(f"<a href='{stage}' style='color:{T['ink_soft']}; "
                         f"text-decoration:none'>{label} ▸</a>")
        else:
            parts.append(f"<a href='{stage}' style='color:{colour}; font-weight:600; "
                         f"text-decoration:none; background-color:{fill}'>"
                         f"&nbsp;●&nbsp;{label}&nbsp;</a>")
    sep = f"<span style='color:{T['text-disabled']}'>&nbsp;&nbsp;›&nbsp;&nbsp;</span>"
    return (sep.join(parts) + f"<span style='color:{word_ink('text-faint')}; font-size:11px'>"
            f"&nbsp;&nbsp;&nbsp;<i>{html.escape(hint)}</i></span>")


def legend_mark() -> str:
    return "●" if _on() else "■"


def link(light: str) -> str:
    """A link's colour on a card: ``link-ink`` in Nocturne, ``light`` in Light."""
    return T["link-ink"] if _on() else word_ink(light)


# ── The cards and the share bar ──────────────────────────────────────────

class ShareBar(QWidget):
    """A thin bar: the counted cells' shares of ready, needs work and
    problem. Information only: not a button, not focusable."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.counts = {s: 0 for s in COUNTED}
        self.setFixedHeight(6)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def set_counts(self, counts: Dict[str, int]) -> None:
        self.counts = {s: int(counts.get(s, 0)) for s in COUNTED}
        from src.ui.scorecard_widget import LEGEND
        words = dict(LEGEND)
        self.setToolTip(" · ".join(f"{words[s]}: {self.counts[s]}" for s in COUNTED))
        self.update()

    def paintEvent(self, event):                              # noqa: N802 (Qt)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(T["border"]))
        p.drawRoundedRect(r, 3, 3)
        total = sum(self.counts.values())
        if total:
            p.setClipRect(r)
            x = r.left()
            for s in COUNTED:
                w = r.width() * self.counts[s] / total
                if w > 0:
                    p.fillRect(QRectF(x, r.top(), w, r.height()), QColor(theme.color(_SCORE[s])))
                    x += w
        p.end()


def _take_layout(outer, layout) -> None:
    outer.removeItem(layout)
    layout.setParent(None)


def cards(sc: Any) -> None:
    """The scorecard's parts in cards (Nocturne): the headline (its title,
    the buttons, the verdict and the note), the ribbon, and the table with
    the share bar and the legend."""
    if not _on():
        return
    try:
        from src.ui import fonts
        from src.ui.ui_kit import card
        outer = sc.layout()
        top = outer.itemAt(0).layout()
        figure_row = outer.itemAt(2).layout()
        title = top.itemAt(0).widget()
        fonts.give(title, "eyebrow", f"color: {T['ink_soft']};")
        head = card()
        _take_layout(outer, top)
        _take_layout(outer, figure_row)
        outer.removeWidget(sc.note_label)
        head.layout().addLayout(top)
        head.layout().addLayout(figure_row)
        head.layout().addWidget(sc.note_label)
        outer.insertWidget(0, head)
        sc.head_card = head
        ribbon = card()
        at = outer.indexOf(sc.ribbon)
        outer.removeWidget(sc.ribbon)
        ribbon.layout().addWidget(sc.ribbon)
        outer.insertWidget(at, ribbon)
        sc.ribbon_card = ribbon
        table = card()
        i = outer.indexOf(sc.table)
        outer.removeWidget(sc.table)
        outer.removeWidget(sc.legend)
        sc.share_bar = ShareBar()
        for w in (sc.table, sc.share_bar, sc.legend):
            table.layout().addWidget(w)
        outer.insertWidget(i, table)
        sc.table_card = table
        _finish_cards(sc)
        follow(sc)
    except Exception as e:                       # the parts stay where they were
        print(f"[revise look] cards: {e}")


def _finish_cards(sc: Any) -> None:
    """N.8b, as the mock: the scan note in an inset box under the verdict;
    the table without a frame of its own inside its card, its rows taller;
    the legend in the figures face; the hint in a card."""
    from src.ui import fonts
    sc.note_label.setStyleSheet(
        f"QLabel {{ background: {T['field']}; border: 1px solid {T['border']};"
        f" border-radius: {T['radius-md']}px; padding: 8px 12px; color: {T['ink_soft']};"
        f" {fonts.css('hint')} }}")
    sc.table.setStyleSheet(
        "QTableWidget { border: none; background: transparent; }"
        "QTableWidget::item { padding: 7px 4px; }"
        f"QHeaderView::section:vertical {{ border: none;"
        f" border-bottom: 1px solid {T['border-subtle']}; padding: 7px 12px; }}")
    from PyQt6.QtWidgets import QLabel
    link = getattr(sc, "series_link", None)
    from src.ui.kind_words import kids
    for label in kids(sc.legend, QLabel):
        if label is not link:
            fonts.give(label, "metric", f"color: {T['ink_soft']};")
    sc.issues.setStyleSheet(
        f"QTextBrowser {{ background: {T['card']}; border: 1px solid {T['border']};"
        f" border-radius: {T['radius-lg']}px; padding: 6px 10px; }}")


def verdict(label: Any, colour: str) -> None:
    """The verdict as the mock has it: its words in its colour, at the
    subheading size, not a 22 px headline (Nocturne)."""
    if not _on():
        return
    from src.ui import fonts
    label.setStyleSheet(f"color: {readable(colour)}; {fonts.css('subheading')}")


def readable(colour: str, on: str = "card", least: float = 4.5) -> str:
    """``colour`` lightened towards ``text`` until its words read at
    ``least`` on ``on`` (the dot keeps the colour itself)."""
    try:
        base = on if on.startswith("#") else theme.color(on)
        if theme.contrast(colour, base) >= least:
            return colour
        for share in (0.15, 0.3, 0.45, 0.6, 0.75):
            mixed = _mix(colour, T["text"], share)
            if theme.contrast(mixed, base) >= least:
                return mixed
        return T["text"]
    except Exception:
        return colour


def _mix(a: str, b: str, share: float) -> str:
    ca, cb = QColor(a), QColor(b)
    m = [round(x + (y - x) * share) for x, y in ((ca.red(), cb.red()), (ca.green(), cb.green()),
                                                 (ca.blue(), cb.blue()))]
    return "#%02x%02x%02x" % tuple(m)


# ── The Critique page ────────────────────────────────────────────────────

EMPTY_TITLE = "No critique run yet"


def empty_report_html() -> Optional[str]:
    """The Summary's empty state as a centred card's words: the same words,
    the first sentence as the title (Nocturne); None in Light."""
    if not _on():
        return None
    from src.ui import fonts
    return (f"<div align='center' style='margin-top:48px'>"
            f"<p style='font-size:30px; color:{word_ink('primary-text')}; margin:0'>📊</p>"
            f"<p style='{fonts.css('subheading')} color:{T['text']}; margin:10px 0 4px 0'>"
            f"{EMPTY_TITLE}</p>"
            f"<p style='color:{T['ink_soft']}; margin:0'>Pick a scope, select reports, and "
            f"click <b style='color:{word_ink('primary-text')}'>Run Critique</b>.</p></div>")


def _number_groups(groups: List[Any]) -> None:
    """"1. SCOPE", "2. REPORTS TO RUN", … in small capitals, each group open
    on the section's card, as the mock's three columns."""
    from src.ui import fonts
    for n, g in enumerate(groups, 1):
        title = g.title()
        if not title[:2].rstrip(".").isdigit():
            g.setTitle(f"{n}. {title.upper()}")
        g.setStyleSheet(
            f"QGroupBox {{ background: transparent; border: none;"
            f" border-top: 1px solid {T['border-subtle']}; margin-top: 22px;"
            f" padding-top: 10px; {fonts.css('eyebrow')} }}"
            f"QGroupBox::title {{ subcontrol-origin: margin; left: 0; padding: 0;"
            f" color: {T['ink_soft']}; }}")


def setup_section(section: Any, groups: List[Any]) -> None:
    """"Detailed critique" as the mock's card: its header in the group-title
    style (not small capitals), its body on the card, the groups numbered."""
    if not _on():
        return
    try:
        from src.ui import fonts
        section.header.setStyleSheet(
            f"QPushButton {{ text-align: left; border: 1px solid {T['border']};"
            f" border-radius: {T['radius-lg']}px; background: {T['card']}; color: {T['text']};"
            f" padding: 10px 14px; min-height: 0; {fonts.css('group-title')} }}"
            f"QPushButton:hover {{ background: {T['elevated']}; border-color: {T['border-strong']}; }}"
            f"QPushButton:checked {{ background: {T['card']}; color: {T['text']}; }}")
        from PyQt6.QtGui import QFont
        section.header.setFont(fonts.font("group-title"))
        section.body.setObjectName("setupBody")
        section.body.setStyleSheet(
            f"QWidget#setupBody {{ background: {T['card']}; border: 1px solid {T['border']};"
            f" border-top: none; border-bottom-left-radius: {T['radius-lg']}px;"
            f" border-bottom-right-radius: {T['radius-lg']}px; }}")
        section.body_layout.setContentsMargins(16, 4, 16, 14)
        _number_groups(groups)
    except Exception as e:
        print(f"[revise look] setup section: {e}")


def critique_page(grader: Any, header: Any, description: Any) -> None:
    """The Critique's page as the mock (Nocturne, N.8b): "Revise / Critique"
    over the title; Check the book with the model… and Check readiness at
    the title's right; the Summary's empty state as a centred card."""
    if not _on():
        return
    sc = getattr(grader, "scorecard", None)
    actions = [w for w in (getattr(sc, "model_link", None), getattr(sc, "check_btn", None))
               if w is not None]
    heading(header, description, crumb="Revise / Critique", actions=actions)
    browser = getattr(grader, "_summary_browser", None)
    html = empty_report_html()
    if browser is not None and html and EMPTY_TITLE in browser.toPlainText():
        browser.setHtml(html)


def follow(sc: Any) -> None:
    """The ribbon's and the table's cards show and hide with the table (no
    report: no cards). Called where the table is shown or hidden."""
    for name in ("ribbon_card", "table_card"):
        frame = getattr(sc, name, None)
        if frame is not None:
            frame.setVisible(not sc.table.isHidden())


def share(sc: Any, grid: Any) -> None:
    bar = getattr(sc, "share_bar", None)
    if bar is None:
        return
    counts = {s: 0 for s in COUNTED}
    for _ch, cells in getattr(grid, "rows", []):
        for res in cells:
            status = getattr(res, "status", None)
            if status in counts:
                counts[status] += 1
    bar.set_counts(counts)


# ── Detailed critique, Prose Profile and Attributions ────────────────────

class _Columns(QObject):
    """A row of boxes side by side when the room there is holds them (and
    is at least ``WIDE`` px), stacked below. The room is the scroll area's
    view the row sits in, not the host, which a too-wide row would widen
    (N.8b: a podcast's set-up ran off the screen at 1440 px)."""

    def __init__(self, row: QBoxLayout, host: QWidget, stretches: List[int]):
        super().__init__(host)
        self.row, self.host, self.stretches = row, host, stretches
        self.view = None
        p = host.parentWidget()
        while p is not None:
            if p.inherits("QAbstractScrollArea"):
                self.view = p.viewport()
                break
            p = p.parentWidget()
        if self.view is not None:
            self.view.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:                # noqa: N802 (Qt)
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self.fit()
        return False

    def need(self) -> int:
        widths = []
        for i in range(self.row.count()):
            w = self.row.itemAt(i).widget()
            if w is not None and not w.isHidden():
                hint = w.sizeHint() if getattr(self, "preferred", False) else w.minimumSizeHint()
                widths.append(max(hint.width(), w.minimumWidth()))
        return sum(widths) + self.row.spacing() * max(0, len(widths) - 1) + 48

    def room(self) -> int:
        if self.view is not None and self.view.width() > 0:
            return self.view.width()
        return self.host.width()

    def fit(self) -> None:
        wide = self.room() >= max(getattr(self, "least", WIDE), self.need())
        want = (QBoxLayout.Direction.LeftToRight if wide else QBoxLayout.Direction.TopToBottom)
        if self.row.direction() != want:
            self.row.setDirection(want)
        for i, s in enumerate(self.stretches):
            if i < self.row.count():
                self.row.setStretch(i, s if wide else 0)


def _columns(host: QWidget, row: QBoxLayout, stretches: List[int]) -> None:
    keeper = _Columns(row, host, stretches)
    host.installEventFilter(keeper)
    keeper.fit()
    host._columns_keeper = keeper


def setup_columns(section: Any, groups: List[Any]) -> None:
    """"Detailed critique"'s groups side by side from 1200 px (Nocturne)."""
    if not _on() or len(groups) < 2:
        return
    try:
        body = section.body_layout
        row = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        row.setSpacing(12)
        for g in groups:
            body.removeWidget(g)
            row.addWidget(g, 1, Qt.AlignmentFlag.AlignTop)
        body.insertLayout(0, row)
        _columns(section, row, [1] * len(groups))
        setup_section(section, groups)
    except Exception as e:
        print(f"[revise look] setup: {e}")


def prose_page(widget: Any, header: Any, description: Any) -> None:
    """Prose Profile as the mock (Nocturne, N.8b): "Project / Prose Profile"
    over the title; Project Targets (tone, style, voice, genre, notes) at
    the left, about 58%; at the right a card with the Kind, Checks, Length
    and Voice rows, and under it "This chapter" when a chapter is open;
    stacked under 1200 px. Every row and field is the one it was."""
    if not _on():
        return
    heading(header, description, crumb="Project / Prose Profile")
    try:
        from PyQt6.QtWidgets import QVBoxLayout
        from src.ui.ui_kit import card
        layout = widget.content_layout
        targets = next((layout.itemAt(i).widget() for i in range(layout.count())
                        if layout.itemAt(i).widget() is not None
                        and layout.itemAt(i).widget().inherits("QGroupBox")), None)
        if targets is None:
            return
        rows = [getattr(widget, n, None) for n in ("kind_row", "checks_row", "length_row",
                                                   "voice_row")]
        side = card()
        side.setProperty("role", "proseKindCard")   # the name stays uiCard (its style)
        for r in rows:
            if r is not None:
                targets.layout().removeWidget(r)
                side.layout().addWidget(r)
        right_box = QWidget()
        right = QVBoxLayout(right_box)
        right.setContentsMargins(0, 12, 0, 0)          # level with the targets' card
        right.setSpacing(12)
        right.addWidget(side)
        right.addStretch(1)
        i = layout.indexOf(targets)
        layout.removeWidget(targets)
        row = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        row.setSpacing(16)
        row.addWidget(targets, 58, Qt.AlignmentFlag.AlignTop)
        row.addWidget(right_box, 42, Qt.AlignmentFlag.AlignTop)
        layout.insertLayout(i, row)
        widget._prose_right = right
        widget.prose_kind_card = side
        _columns(widget, row, [58, 42])
    except Exception as e:
        print(f"[revise look] prose page: {e}")


def prose_columns(widget: Any, panel: Any) -> None:
    """Prose Profile: the targets and "This chapter" side by side, about
    58% and 42%, stacked under 1200 px (Nocturne)."""
    if not _on() or panel is None:
        return
    right = getattr(widget, "_prose_right", None)
    if right is not None:                          # N.8b: under the Kind card
        widget.content_layout.removeWidget(panel)
        right.insertWidget(max(0, right.count() - 1), panel)
        return
    try:
        layout = widget.content_layout
        targets = None
        for i in range(layout.count()):
            w = layout.itemAt(i).widget()
            if w is not None and w.inherits("QGroupBox"):
                targets = w
                break
        if targets is None:
            return
        i = layout.indexOf(targets)
        layout.removeWidget(targets)
        layout.removeWidget(panel)
        row = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        row.setSpacing(16)
        row.addWidget(targets, 58, Qt.AlignmentFlag.AlignTop)
        row.addWidget(panel, 42, Qt.AlignmentFlag.AlignTop)
        layout.insertLayout(i, row)
        _columns(widget, row, [58, 42])
    except Exception as e:
        print(f"[revise look] prose: {e}")


def attributions(tab: Any, header: Any, splitter: Any) -> None:
    """Attributions: the heading at the top, the list and the preview at
    58% and 42%, taking the height that is left (Nocturne)."""
    if not _on():
        return
    try:
        layout = tab.layout()
        heading(header, crumb="Revise / Attributions")
        _filter_card(tab, layout)
        from src.ui import fonts
        for label in (getattr(tab, "_tree_label", None), getattr(tab, "_preview_label", None)):
            if label is not None:
                fonts.give(label, "eyebrow", f"color: {T['ink_soft']}; margin: 6px 0 4px 0;")
        layout.setStretchFactor(splitter, 1)
        splitter.setStretchFactor(0, 58)
        splitter.setStretchFactor(1, 42)
        splitter.setSizes([580, 420])
    except Exception as e:
        print(f"[revise look] attributions: {e}")


def _filter_card(tab: Any, layout: Any) -> None:
    """Attributions' "Filter by" row and its count in a card, as the mock's
    filter bar (N.8b)."""
    from src.ui.ui_kit import card
    combo = getattr(tab, "filter_combo", None)
    for i in range(layout.count()):
        inner = layout.itemAt(i).layout()
        if inner is not None and combo is not None and inner.indexOf(combo) >= 0:
            bar = card()
            bar.setProperty("role", "attributionsFilter")
            layout.removeItem(inner)
            inner.setParent(None)
            bar.layout().addLayout(inner)
            layout.insertWidget(i, bar)
            return


# ── The Critique's reports (N.8c) ────────────────────────────────────────

def _report_style() -> str:
    from src.ui import fonts
    ok = readable(T["score-ready"], "card")
    bad = readable(T["score-problem"], "card")
    warn = readable(T["score-needs-work"], "card")
    info = readable(T["info"], "card")
    return f"""
    <style>
        body {{ color: {T['text-body']}; }}
        h1 {{ color: {T['text']}; font-size: {fonts.px('group-title') + 2}px; font-weight: 700;
              margin: 8px 0 4px; }}
        h2 {{ color: {T['text']}; font-size: {fonts.px('subheading') + 4}px; font-weight: 700;
              margin-top: 6px; margin-bottom: 8px; }}
        h3 {{ color: {T['ink_soft']}; font-size: 11px; font-weight: 600; text-transform: uppercase;
              letter-spacing: 1px; margin-top: 16px; margin-bottom: 6px; }}
        h4 {{ color: {T['ink_soft']}; font-size: 11px; font-weight: 600; text-transform: uppercase;
              letter-spacing: 1px; margin: 12px 0 4px; }}
        h4.strengths-heading {{ color: {ok}; }}
        h4.major-heading {{ color: {bad}; }}
        h4.minor-heading {{ color: {warn}; }}
        .chapter-title {{ font-weight: 600; color: {T['text']}; font-size: {fonts.px('group-title') + 1}px; }}
        .chapter-meta {{ color: {word_ink('text-faint')}; font-size: 11px; margin-bottom: 4px; }}
        .summary {{ color: {T['text']}; margin: 6px 0; }}
        .findings, .suggestions {{ margin: 4px 0 4px -14px; }}
        .findings li {{ color: {T['text-body']}; margin: 3px 0; }}
        .findings li.ok {{ color: {ok}; }}
        .suggestions li {{ color: {info}; margin: 3px 0; }}
        .metric-table {{ font-size: 12px; border-collapse: collapse; margin: 6px 0; }}
        .metric-table td {{ padding: 3px 10px 3px 0; border-bottom: 1px solid {T['border-subtle']}; }}
        .metric-table td:first-child {{ color: {word_ink('text-faint')}; }}
        .metric-table td:last-child {{ color: {T['text']}; font-weight: 500; }}
        .badge {{ padding: 2px 8px; font-size: 11px; font-weight: 600; }}
        .badge-llm {{ background: {theme.tint(T['primary'], 0.2)}; color: {word_ink('primary-text')}; }}
        .badge-dash {{ background: {theme.tint(T['score-needs-work'], 0.2)}; color: {warn}; }}
        .badge-genre {{ background: {theme.tint(T['info'], 0.2)}; color: {info}; }}
        .empty {{ color: {word_ink('text-faint')}; padding: 8px; }}
    </style>
    """


def _matching_close(html: str, start: int) -> int:
    """The index of the ``</div>`` closing the ``<div`` at ``start``."""
    import re
    depth = 0
    for m in re.finditer(r"<div\b|</div>", html[start:]):
        if m.group(0) == "</div>":
            depth -= 1
            if depth == 0:
                return start + m.start()
        else:
            depth += 1
    return -1


def _wrap_divs(html: str, opener: str, open_html: str, close_html: str) -> str:
    """Each ``<div …opener…>…</div>`` (balanced) wrapped as a table."""
    out, i = [], 0
    while True:
        j = html.find(opener, i)
        if j < 0:
            out.append(html[i:])
            break
        tag_end = html.find(">", j)
        k = _matching_close(html, j)
        if tag_end < 0 or k < 0:
            out.append(html[i:])
            break
        out.append(html[i:j])
        out.append(open_html + html[tag_end + 1:k] + close_html)
        i = k + len("</div>")
    return "".join(out)


def report_html(html: str) -> str:
    """A report page in Nocturne (N.8c), as the mocks draw cards: each
    chapter's block a card (a one-cell table: Qt's rich text draws borders
    on tables only), the model's narrative an inset with a violet bar at
    its left, headings in small capitals, strengths, major and minor
    issues in their states' colours. The words and links are unchanged;
    in Light the page is returned as it came."""
    if not _on() or not html:
        return html
    try:
        import re
        html = re.sub(r"<style>.*?</style>", lambda _m: _report_style(), html, count=1,
                      flags=re.S)
        card_open = (f"<table width='100%' cellspacing='0' cellpadding='14' "
                     f"style='margin: 10px 0; border: 1px solid {T['border']};' "
                     f"bgcolor='{T['card']}'><tr><td>")
        html = _wrap_divs(html, "<div class='chapter-block'", card_open, "</td></tr></table>")
        inset_open = (f"<table width='100%' cellspacing='0' cellpadding='0' style='margin: 6px 0;'>"
                      f"<tr><td width='3' bgcolor='{T['primary']}'></td>"
                      f"<td bgcolor='{T['field']}' style='padding: 10px 12px; color: {T['text']};'>")
        html = _wrap_divs(html, "<div class='narrative'", inset_open, "</td></tr></table>")
        return html
    except Exception as e:                       # the page as it came
        print(f"[revise look] report: {e}")
        return html

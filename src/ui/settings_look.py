"""Settings, simplified as the two Settings mocks (asked for 2 Dec).

The mocks ``settings_configuration_modal`` and ``settings_local_model``:
the pages down the left under two small headings, with plainer names; a
title with one line under it; "Filter settings…" that finds a setting by
any word on its page; the readiness of this computer at the top of Local
Setup; Test Connection at the left of the foot, Discard Changes and
Save & Apply at the right.

Nothing is removed and no setting moves to another window. The eleven
pages become nine rows: Training Data and Your Details share
**Your Data**; AI Features and Language share **Writing Tools**, whose
first box is the **Daily target**. A page's old name still finds it in
the filter (``KEYWORDS``).

``arrange(dlg)`` is the dialog's one call line, after its pages are
added. It works on any dialog with ``_category_list``,
``_category_stack`` and ``_category_search`` (the harness's stand-in
too) and leaves the dialog as it was if anything fails.
"""

from __future__ import annotations

import platform
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PyQt6.QtCore import QRect, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics
from PyQt6.QtWidgets import (
    QCheckBox, QFrame, QGroupBox, QHBoxLayout, QLabel, QListWidgetItem, QPushButton,
    QScrollArea, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QVBoxLayout, QWidget,
)

from src.ui import fonts
from src.ui.styles import T
from src.ui.kind_words import kids
from src.ui.seen import word_ink

HEADING = Qt.ItemDataRole.UserRole + 7      # True on a heading row
BADGE = Qt.ItemDataRole.UserRole + 8        # the small chip at a row's right
OLD = Qt.ItemDataRole.UserRole + 9          # the old page names a row holds

# (heading, [(row name, [old page names it holds])]) in the mock's order
GROUPS: List[Tuple[str, List[Tuple[str, List[str]]]]] = [
    ("AI & privacy", [
        ("AI & Privacy", ["Model Settings"]),
        ("Connections & Keys", ["API Keys"]),
        ("Local Setup", ["Local Models"]),
        ("Your Data", ["Training Data", "Your Details"]),
        ("Task Routing", ["Per-Task Models"]),
    ]),
    ("Writing & studio", [
        ("Images & Art", ["Image Generation"]),
        ("Voice & Audio", ["Text-to-Speech"]),
        ("Writing Tools", ["AI Features", "Language"]),
        ("Knowledge Bases", ["Knowledge Bases"]),
    ]),
]

# with the one Models page (N.18): it holds Model Settings, API Keys and
# Local Models in its fold, and "Local Setup" (round 131's name) finds it
MODEL_HEADING = "AI & models"
MODEL_ROWS: List[Tuple[str, List[str]]] = [
    ("Models", ["Model Settings", "API Keys", "Local Models", "Local Setup"]),
    ("Task Routing", ["Per-Task Models"]),
    ("Your Data", ["Training Data", "Your Details"]),
]

# more words that find a row in "Filter settings…"
KEYWORDS: Dict[str, str] = {
    "Models": "model settings primary ai main claude chatgpt gemini online server "
              "openai-compatible api keys context tokens limits local setup local models "
              "download memory ram storage processor hugging face key gemma cydonia skyfall",
    "AI & Privacy": "model settings primary ai claude chatgpt gemini server temperature",
    "Connections & Keys": "api keys keychain claude openai gemini hugging face token",
    "Local Setup": "local models download memory ram storage processor context tokens",
    "Your Data": "training data your details title page contact name address",
    "Task Routing": "per-task models every task server",
    "Images & Art": "image generation pictures cover art",
    "Voice & Audio": "text-to-speech tts voice speech dictation",
    "Writing Tools": "ai features language spelling grammar daily target goal weekly "
                     "habit streak nudge rephrase",
    "Knowledge Bases": "reference wikipedia britannica lore datasets",
}

TITLE = "Settings"
SUBTITLE = "Models, keys and privacy; pictures, voice and the writing tools."
FILTER_WORDS = "Filter settings…"


def _deleted(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is None or sip.isdeleted(obj)
    except Exception:
        return obj is None


def _old_name(label: str) -> str:
    """"🔑  API Keys" → "API Keys"."""
    words = label.split()
    while words and not any(ch.isalnum() for ch in words[0]):
        words.pop(0)
    return " ".join(words)


# ── The list's rows ─────────────────────────────────────────────────────

class PageRow(QStyledItemDelegate):
    """A heading in small capitals, or a page row with its chip at the right."""

    def sizeHint(self, option, index):                       # noqa: N802 (Qt)
        size = super().sizeHint(option, index)
        if index.data(HEADING):
            return QSize(size.width(), max(26, QFontMetrics(option.font).height() + 14))
        return size

    def paint(self, painter, option, index):                 # noqa: N802 (Qt)
        if index.data(HEADING):
            painter.save()
            font = QFont(option.font)
            font.setPointSizeF(max(7.0, font.pointSizeF() * 0.8))
            font.setCapitalization(QFont.Capitalization.AllUppercase)
            font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 110)
            painter.setFont(font)
            painter.setPen(QColor(T["ink_soft"]))
            r = option.rect.adjusted(12, 8, -6, -2)
            painter.drawText(r, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                             index.data(Qt.ItemDataRole.DisplayRole) or "")
            painter.restore()
            return
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        text, opt.text = opt.text, ""
        style = opt.widget.style() if opt.widget is not None else None
        if style is not None:                      # the row's tint and its violet edge
            style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)
        painter.save()
        r = option.rect.adjusted(15, 0, -8, 0)
        badge = index.data(BADGE) or ""
        if badge:
            small = QFont(option.font)
            small.setPointSizeF(max(7.0, small.pointSizeF() * 0.82))
            fm = QFontMetrics(small)
            w, h = fm.horizontalAdvance(badge) + 12, fm.height() + 4
            chip = QRect(r.right() - w, r.center().y() - h // 2, w, h)
            painter.setRenderHint(painter.RenderHint.Antialiasing, True)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(T["card"]))
            painter.drawRoundedRect(chip, 4, 4)
            painter.setFont(small)
            painter.setPen(QColor(T["ink_soft"]))
            painter.drawText(chip, int(Qt.AlignmentFlag.AlignCenter), badge)
            r.setRight(chip.left() - 6)
        lit = bool(option.state & (QStyle.StateFlag.State_Selected
                                   | QStyle.StateFlag.State_MouseOver))
        painter.setFont(option.font)
        painter.setPen(QColor(T["text"] if lit else T["ink_soft"]))
        fm = QFontMetrics(option.font)
        painter.drawText(r, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                         fm.elidedText(text, Qt.TextElideMode.ElideRight, r.width()))
        painter.restore()


def list_style(lst: Any) -> None:
    """The page list as the mock, in both themes: no frame, rows with room,
    the chosen page on the violet tint with a violet edge at its left."""
    lst.setStyleSheet(
        f"QListWidget {{ border: none; background: transparent; outline: 0; padding: 2px; }}"
        f" QListWidget::item {{ padding: 9px 12px; border-radius: {T['radius-md']}px;"
        f" color: {T['ink_soft']}; border-left: 3px solid transparent; }}"
        f" QListWidget::item:hover {{ background: {T['card']}; color: {T['text']}; }}"
        f" QListWidget::item:selected {{ background: {T['primary-tint']}; color: {T['text']};"
        f" border-left: 3px solid {T['primary']}; }}")


# ── Pages put together ─────────────────────────────────────────────────

def _inner(page: QWidget) -> QWidget:
    """A page's own contents: what its scroll area holds, else the page."""
    if isinstance(page, QScrollArea) and page.widget() is not None:
        return page.takeWidget()
    return page


def eyebrow(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("settingsEyebrow")
    fonts.give(label, "eyebrow", f"color: {word_ink('primary')}; background: transparent;"
                                 " padding: 6px 0 0 0;")
    return label


def joined(parts: Sequence[Tuple[str, QWidget]]) -> QScrollArea:
    """Two pages under their old names, one after the other, in one scroll."""
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    holder = QWidget()
    lay = QVBoxLayout(holder)
    lay.setContentsMargins(0, 8, 0, 8)
    lay.setSpacing(4)
    for name, page in parts:
        head = eyebrow(name)
        head.setContentsMargins(16, 0, 16, 0)
        lay.addWidget(head)
        lay.addWidget(_inner(page))
    lay.addStretch(1)
    scroll.setWidget(holder)
    return scroll


def _page_words(page: QWidget) -> str:
    """Every word a page shows, for the filter."""
    words: List[str] = []
    try:
        for w in kids(page, QGroupBox):
            words.append(w.title())
        for cls in (QLabel, QCheckBox, QPushButton):
            for w in kids(page, cls):
                words.append(w.text())
    except Exception:
        pass
    return " ".join(words).lower()


# ── The badges ─────────────────────────────────────────────────────────

def keys_badge(dlg: Any) -> str:
    """"3 active": the keys given on Connections & Keys."""
    n = 0
    for name in ("claude_key_edit", "chatgpt_key_edit", "gemini_key_edit", "hf_api_key_edit",
                 "server_key_edit"):
        edit = getattr(dlg, name, None)
        try:
            if isinstance(edit, QWidget) and edit.text().strip():
                n += 1
        except Exception:
            pass
    return f"{n} active" if n else ""


def features_badge(dlg: Any) -> str:
    """"12 on": the AI features ticked on Writing Tools."""
    group = getattr(dlg, "ai_features_group", None)
    try:
        if group is None or not hasattr(group, "findChildren"):
            return ""
        boxes = kids(group, QCheckBox)
        on = sum(1 for b in boxes if b.isChecked())
        return f"{on} on" if boxes else ""
    except Exception:
        return ""


def _badges(dlg: Any) -> None:
    lst = dlg._category_list
    for i in range(lst.count()):
        item = lst.item(i)
        name = item.text()
        if name == "Connections & Keys":
            item.setData(BADGE, keys_badge(dlg))
        elif name == "Writing Tools":
            item.setData(BADGE, features_badge(dlg))


# ── The readiness of this computer (Local Setup) ───────────────────────

def _gb(n: int) -> str:
    return f"{n / 1024 ** 3:.0f} GB"


def readiness() -> List[Tuple[str, str, str, bool]]:
    """(what, line, figure, fine) for memory, storage and the processor."""
    out: List[Tuple[str, str, str, bool]] = []
    try:
        from src.ai import model_limits as ml
        ram = ml.ram_bytes()
        if ram:
            room = max(0, ram - ml.headroom(ram))
            out.append(("Memory", f"Room for a model of about {_gb(room)} beside the system",
                        _gb(ram), room >= 8 * 1024 ** 3))
    except Exception:
        pass
    try:
        from src.data import model_sources
        free = int(model_sources.free_bytes() or 0)
        if free:
            fine = free >= 40 * 1024 ** 3
            out.append(("Storage", "Room for local models" if fine
                        else "Little room left for more models", f"{_gb(free)} free", fine))
    except Exception:
        pass
    machine = platform.machine().lower()
    if platform.system() == "Darwin" and machine in ("arm64", "aarch64"):
        out.append(("Processor", "Apple Silicon: MLX models run here", "Ready", True))
    else:
        out.append(("Processor", platform.processor() or platform.machine() or "Not known",
                    "", True))
    return out


def readiness_card(rows: Optional[List[Tuple[str, str, str, bool]]] = None) -> QFrame:
    rows = readiness() if rows is None else rows
    card = QFrame()
    card.setObjectName("readinessCard")
    card.setStyleSheet(f"QFrame#readinessCard {{ background: {T['panel']};"
                       f" border: 1px solid {T['border']}; border-radius: {T['radius-lg']}px; }}")
    lay = QVBoxLayout(card)
    lay.setContentsMargins(12, 10, 12, 10)
    lay.setSpacing(6)
    head = QHBoxLayout()
    title = QLabel("Your computer's readiness")
    fonts.give(title, "group-title", f"color: {T['text']}; background: transparent;")
    head.addWidget(title, 1)
    look = sum(1 for r in rows if not r[3])
    verdict = QLabel("All checks passed" if not look else
                     f"{look} to look at")
    verdict.setObjectName("readinessVerdict")
    fonts.give(verdict, "hint", f"color: {word_ink('success-text' if not look else 'warning-text')};"
                                   " background: transparent;")
    head.addWidget(verdict)
    lay.addLayout(head)
    card.lines = []
    for what, line, figure, fine in rows:
        row = QFrame()
        row.setObjectName("readinessRow")
        row.setStyleSheet(f"QFrame#readinessRow {{ background: {T['card']};"
                          f" border-radius: {T['radius-md']}px; }}")
        r = QHBoxLayout(row)
        r.setContentsMargins(10, 6, 10, 6)
        mark = QLabel("✓" if fine else "!")
        mark.setFixedWidth(16)
        fonts.give(mark, "group-title", f"color: {word_ink('success-text' if fine else 'warning-text')};"
                                        " background: transparent;")
        r.addWidget(mark)
        words = QVBoxLayout()
        words.setSpacing(0)
        name = QLabel(what)
        fonts.give(name, "body", f"color: {T['text']}; background: transparent;")
        sub = QLabel(line)
        sub.setWordWrap(True)
        fonts.give(sub, "hint", f"color: {T['ink_soft']}; background: transparent;")
        words.addWidget(name)
        words.addWidget(sub)
        r.addLayout(words, 1)
        if figure:
            fig = QLabel(figure)
            fonts.give(fig, "metric", f"color: {word_ink('ink_soft' if fine else 'warning-text')};"
                                      " background: transparent;")
            r.addWidget(fig)
        lay.addWidget(row)
        card.lines.append((what, line, figure, fine))
    return card


def _readiness_on(page: QWidget) -> None:
    holder = page.widget() if isinstance(page, QScrollArea) else page
    lay = holder.layout() if holder is not None else None
    if lay is None:
        return
    lay.insertWidget(0, readiness_card())


# ── The frame: title, filter, foot ─────────────────────────────────────

def _title(dlg: Any) -> None:
    top = dlg.layout()
    if top is None or top.count() == 0:
        return
    head = top.itemAt(0).widget()
    if not isinstance(head, QLabel):
        return
    head.setText(TITLE)
    fonts.give(head, "screen-title", f"color: {T['text']}; padding: 6px 10px 0 10px;")
    sub = QLabel(SUBTITLE)
    sub.setObjectName("settingsSubtitle")
    sub.setWordWrap(True)
    fonts.give(sub, "body", f"color: {T['ink_soft']}; padding: 0 10px 6px 10px;")
    top.insertWidget(1, sub)
    dlg.settings_subtitle = sub


def foot(dlg: Any) -> None:
    """The dialog's second call line, once its foot is built: Test
    Connection to the left, Discard Changes and Save & Apply to the right;
    the line on where the keys are kept onto Connections & Keys."""
    try:
        _foot(dlg, getattr(dlg, "keys_page", None))
    except Exception as e:                        # the foot stays as it was
        print(f"[settings look] foot: {e}")


def _foot(dlg: Any, keys_page: Optional[QWidget]) -> None:
    top = dlg.layout()
    if top is None:
        return
    items = [top.itemAt(i) for i in range(top.count())]
    buttons = None
    for item in items:
        lay = item.layout()
        if lay is not None and any(
                isinstance(lay.itemAt(j).widget(), QPushButton) for j in range(lay.count())):
            buttons = lay
        w = item.widget()
        tip_lay = getattr(dlg, "keys_tip_layout", None)
        if isinstance(w, QLabel) and tip_lay is not None and _is_keys_tip(w.text()):
            top.removeWidget(w)
            tip_lay.insertWidget(0, w)
        elif isinstance(w, QLabel) and keys_page is not None and _is_keys_tip(w.text()):
            holder = keys_page.widget() if isinstance(keys_page, QScrollArea) else keys_page
            if holder is not None and holder.layout() is not None:
                top.removeWidget(w)
                holder.layout().insertWidget(0, w)
    if buttons is None:
        return
    found: Dict[str, QPushButton] = {}
    for j in range(buttons.count()):
        b = buttons.itemAt(j).widget()
        if isinstance(b, QPushButton):
            found[b.text()] = b
    test = next((b for t, b in found.items() if "Test Connection" in t), None)
    save = next((b for t, b in found.items() if t.endswith("Save")), None)
    cancel = found.get("Cancel")
    if test is not None:
        buttons.removeWidget(test)
        buttons.insertWidget(0, test)
        test.setToolTip("Test Connection: try each online model whose key is given.")
    if cancel is not None:
        buttons.removeWidget(cancel)
        buttons.insertWidget(buttons.count() - 1 if save is not None else buttons.count(), cancel)
        cancel.setText("Discard Changes")
        cancel.setToolTip("Discard Changes: close Settings without saving.")
    if save is not None:
        buttons.removeWidget(save)
        buttons.addWidget(save)
        save.setText(save.text().replace("Save", "Save && Apply"))   # && shows one "&"
        save.setToolTip("Save & Apply: keep these settings and use them now.")
    dlg.save_button, dlg.discard_button, dlg.test_button = save, cancel, test


def _is_keys_tip(text: str) -> bool:
    try:
        from src.ui.key_store_note import tip
        return _old_name(text) == _old_name(tip())
    except Exception:
        return False


# ── Filter ─────────────────────────────────────────────────────────────

def filter_rows(dlg: Any, text: str) -> None:
    """Hide rows whose page has none of the words; a heading shows while
    one of its rows does. The chosen page follows to the first row shown."""
    lst = dlg._category_list
    needle = (text or "").strip().lower()
    first = -1
    current = lst.currentRow()
    keep = False
    heading_at = -1
    shown_under: Dict[int, bool] = {}
    for i in range(lst.count()):
        item = lst.item(i)
        if item.data(HEADING):
            heading_at = i
            shown_under.setdefault(i, False)
            continue
        hay = item.data(Qt.ItemDataRole.UserRole) or item.text().lower()
        match = not needle or all(w in hay for w in needle.split())
        item.setHidden(not match)
        if match:
            shown_under[heading_at] = True
            if first < 0:
                first = i
            if i == current:
                keep = True
    for i, shown in shown_under.items():
        if i >= 0:
            lst.item(i).setHidden(not shown)
    if not keep and first >= 0:
        lst.setCurrentRow(first)


# ── The one call line ──────────────────────────────────────────────────

def page_names() -> List[str]:
    """The pages as the list names them, without building the dialog (E.10)."""
    groups = [(MODEL_HEADING, MODEL_ROWS)] + GROUPS[1:]
    return [name for _heading, rows in groups for name, _olds in rows]


_wanted: List[str] = []                          # the page the next dialog opens on (E.10)


def open_on(main_window: Any, name: str) -> None:
    """Settings, at the page of that name."""
    _wanted[:] = [name]
    try:
        main_window._show_settings()
    finally:
        _wanted.clear()


def arrange(dlg: Any) -> bool:
    """Rebuild the page list as the mock. False (and the dialog as it was)
    if it cannot."""
    try:
        lst, stack = dlg._category_list, dlg._category_stack
        pages: Dict[str, Tuple[str, QWidget]] = {}
        for i in range(lst.count()):
            label = lst.item(i).text()
            pages[_old_name(label)] = (label, stack.widget(i))
        wanted = [old for _h, rows in GROUPS for _n, olds in rows for old in olds]
        lost = [old for old in wanted if old not in pages]
        if lost:
            print(f"[settings look] Settings keeps its old list: no page {', '.join(lost)}")
            return False
        extra = [name for name in pages if name not in wanted]   # a page added later: kept
        lst.blockSignals(True)
        lst.clear()
        while stack.count():
            stack.removeWidget(stack.widget(0))
        groups = [(h, list(rows)) for h, rows in GROUPS]
        if extra:
            groups[-1][1].extend((name, [name]) for name in extra)
        keys_page = pages["API Keys"][1]
        built: Dict[str, QWidget] = {}
        from src.ui import model_pages              # one Models page, as the mock (N.18)
        page = model_pages.build_write(dlg, pages["Model Settings"][1], pages["API Keys"][1],
                                       pages["Local Models"][1])
        if page is not None:                         # one Models page (N.18)
            dlg.model_pages = page
            built = {"Models": page.widget}
            groups[0] = (MODEL_HEADING, MODEL_ROWS)
            dlg.keys_tip_layout = page.more
            keys_page = None
        for heading, rows in groups:
            head = QListWidgetItem(heading)
            head.setData(HEADING, True)
            head.setFlags(Qt.ItemFlag.NoItemFlags)
            lst.addItem(head)
            stack.addWidget(QWidget())               # never shown: keeps rows and pages in step
            for name, olds in rows:
                if name in built:
                    page = built[name]
                elif len(olds) == 1:
                    page = pages[olds[0]][1]
                else:
                    page = joined([(old, pages[old][1]) for old in olds])
                if name == "Local Setup" and name not in built:
                    _readiness_on(page)
                if name == "Writing Tools":
                    _daily_target_first(dlg, page)
                item = QListWidgetItem(name)
                words = " ".join([name, *olds, KEYWORDS.get(name, ""), _page_words(page)])
                item.setData(Qt.ItemDataRole.UserRole, words.lower())
                item.setData(OLD, [o.lower() for o in olds])
                item.setToolTip(name if olds == [name] else f"{name}: {', '.join(olds)}")
                lst.addItem(item)
                stack.addWidget(page)
        lst.setItemDelegate(PageRow(lst))
        list_style(lst)
        lst.setUniformItemSizes(False)
        lst.blockSignals(False)
        search = getattr(dlg, "_category_search", None)
        if search is not None:
            search.setPlaceholderText(FILTER_WORDS)
            search.setToolTip("Filter settings: type any word on a page (or a page's old name) "
                              "to show only the pages that have it.")
            try:
                search.textChanged.disconnect()
            except Exception:
                pass
            search.textChanged.connect(lambda t: filter_rows(dlg, t))
        _badges(dlg)
        lst.currentRowChanged.connect(lambda _r: _badges(dlg))
        lst.currentRowChanged.connect(lambda r: _to_routing(dlg, r))
        lst.setCurrentRow(1)
        stack.setCurrentIndex(1)
        _title(dlg)
        dlg.keys_page = keys_page
        row = find_row(dlg, _wanted.pop()) if _wanted else -1
        if row > 0:
            lst.setCurrentRow(row)
        return True
    except Exception as e:                        # Settings opens as it was
        print(f"[settings look] {e}")
        return False


def _to_routing(dlg: Any, row: int) -> None:
    """Task Routing's lists follow Settings ▸ Models (N.18)."""
    item = dlg._category_list.item(row) if row >= 0 else None
    if item is not None and item.text() == "Task Routing":
        from src.ui.per_task_model_picker import refresh_rows
        refresh_rows(getattr(dlg, "_per_task_states", None))


def _daily_target_first(dlg: Any, page: QWidget) -> None:
    """The Daily target box first on Writing Tools, above the pages' names."""
    option = getattr(dlg, "habit_option", None)
    group = getattr(option, "group", None)
    holder = page.widget() if isinstance(page, QScrollArea) else page
    if not isinstance(group, QWidget) or _deleted(group) or holder is None:
        return
    lay = holder.layout()
    old = group.parentWidget().layout() if group.parentWidget() is not None else None
    if lay is None or old is None:
        return
    old.removeWidget(group)
    box = QWidget()                              # the pages' own 16 px margins
    inner = QVBoxLayout(box)
    inner.setContentsMargins(16, 8, 16, 0)
    inner.addWidget(group)
    lay.insertWidget(0, box)


def find_row(dlg: Any, words: str) -> int:
    """The row whose page has these words (a new or an old page name)."""
    lst = dlg._category_list
    needle = words.lower()
    for i in range(lst.count()):
        item = lst.item(i)
        if item.data(HEADING):
            continue
        if needle in item.text().lower():
            return i
    for i in range(lst.count()):                 # a page's old name
        item = lst.item(i)
        if not item.data(HEADING) and any(needle in o for o in (item.data(OLD) or [])):
            return i
    for i in range(lst.count()):                 # any word on the page
        item = lst.item(i)
        if not item.data(HEADING) and needle in (item.data(Qt.ItemDataRole.UserRole) or ""):
            return i
    return -1

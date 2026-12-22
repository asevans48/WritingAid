"""The side panel's Preview tab (piece E.7; docs/publishing/simple_layout.md,
*The preview*): the part the panel names, drawn as its export will lay it out.

``add_tab(chapter_editor)`` puts it first in the chapter's own panel, which is
the one beside every other screen too (``panel_away``), so it follows the part
the panel names by being that part's. ``refresh(tab)`` is the one way a page
is made: from a copy of the chapter with the words now in the editor
(``preview_pages.page``), never from the editor itself, and only while the tab
can be seen. It is asked for when the tab is shown and when the part or the
look changes, and by ``preview_live`` (E.7b) when the typing stops.

Nothing is written but the look chosen for a kind (``LOOK_KEY``, in the app's
settings). The tab is an empty page until it is first shown: the libraries of
the exports are not loaded before, and opening a part costs nothing.
"""

from __future__ import annotations

import copy
from typing import Any, List, Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from src.ui import layout_words as words

LOOK_KEY = "preview/look/"


def _gone(obj: Any) -> bool:
    if obj is None:
        return True
    try:
        from PyQt6 import sip
        return sip.isdeleted(obj)
    except Exception:
        return True


class PreviewTab(QWidget):
    def __init__(self, chapter_editor: Any):
        super().__init__()
        self.setObjectName("previewTab")
        self.ce = chapter_editor
        self.sheet: Any = None               # built when first shown
        self.live: Any = None                # E.7b: follows the typing and the cursor
        self._part = None                    # the part and the look drawn
        self._soon = QTimer(self)            # its own, so it goes with the tab
        self._soon.setSingleShot(True)
        self._soon.timeout.connect(lambda: refresh(self))

    def _build(self) -> None:
        from src.ui.preview_sheet import Sheet
        from src.ui.ui_kit import text_style
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 6, 8, 4)
        lay.setSpacing(4)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.show_as = QLabel(words.SHOW_AS)
        self.show_as.setStyleSheet(text_style("ink_soft", 11))
        row.addWidget(self.show_as)
        self.chooser = QComboBox()
        self.chooser.setMinimumWidth(90)
        # It is filled after it is first shown, and again for another kind.
        self.chooser.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.chooser.activated.connect(self._chosen)
        row.addWidget(self.chooser)
        row.addStretch(1)
        self.export = QLabel()
        self.export.setObjectName("previewExport")
        self.export.setTextFormat(Qt.TextFormat.RichText)
        self.export.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                            | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        self.export.setStyleSheet(text_style("ink_soft", 11))
        self.export.linkActivated.connect(lambda _href: self._export())
        row.addWidget(self.export)
        lay.addLayout(row)
        self.sheet = Sheet()
        self.sheet.moved.connect(self._count)
        lay.addWidget(self.sheet, 1)
        self.failed = QLabel(words.PREVIEW_FAILED)
        self.failed.setWordWrap(True)
        self.failed.setStyleSheet(text_style("ink_faint", 12))
        self.failed.setVisible(False)
        lay.addWidget(self.failed, 1, Qt.AlignmentFlag.AlignTop)
        self.count = QLabel("")
        self.count.setObjectName("previewCount")
        self.count.setStyleSheet(text_style("ink_faint", 11))
        lay.addWidget(self.count)
        self.looks: List[Any] = []
        from src.ui.preview_live import Live
        self.live = Live(self)

    # ── When ─────────────────────────────────────────────────────────

    def ask(self) -> None:
        """Make the page in a moment: several askings at once make it once."""
        self._soon.start(0)

    def showEvent(self, event) -> None:                         # noqa: N802
        super().showEvent(event)
        try:
            if self.sheet is None:
                self._build()
            self.ask()
        except Exception as e:               # never escape Qt's call
            print(f"[preview] {e}")

    def hideEvent(self, event) -> None:                         # noqa: N802
        super().hideEvent(event)
        try:
            if self.live is not None:
                self.live.stop()
        except RuntimeError:                 # going, with its editor
            pass

    # ── The look ─────────────────────────────────────────────────────

    def look(self) -> Any:
        i = self.chooser.currentIndex()
        return self.looks[i] if 0 <= i < len(self.looks) else None

    def fill(self, project: Any, scope: Optional[str]) -> None:
        """The chooser holds the kind's looks, on the one for this subproject."""
        from src.export import preview_pages as pp
        looks = pp.looks(project, scope)
        if [x.key for x in looks] != [x.key for x in self.looks]:
            self.chooser.clear()
            for i, look in enumerate(looks):
                self.chooser.addItem(look.name)
                self.chooser.setItemData(i, look.tip, Qt.ItemDataRole.ToolTipRole)
            self.looks = looks
        key = chosen_look(project, scope)
        self.chooser.setCurrentIndex([x.key for x in looks].index(key))
        look = self.look()
        self.chooser.setToolTip(look.tip)
        word, tip = {"print": (words.PRINT_LINK, words.PRINT_LINK_TIP),
                     "columns": (words.EXPORT_LINK, words.COLUMNS_LINK_TIP)}.get(
                         look.export, (words.EXPORT_LINK, words.EXPORT_LINK_TIP))
        if self.export.toolTip() != tip:
            from src.ui import theme
            self.export.setText(f'<a href="open" style="color: {theme.color("primary-text")};">{word}</a>')
            self.export.setToolTip(tip)

    def _chosen(self, i: int) -> None:
        try:
            project = getattr(self.ce, "project", None)
            if 0 <= i < len(self.looks):
                from src.models import project_kind as pk
                from src.ui import ui_kit
                ui_kit._settings().setValue(LOOK_KEY + pk.kind_of(project, scope_of(self.ce)),
                                            self.looks[i].key)
            self.ask()
        except Exception as e:               # never escape a slot
            print(f"[preview] look: {e}")

    def _export(self) -> None:
        try:
            open_export(self, self.look())
        except Exception as e:
            print(f"[preview] export: {e}")

    def _count(self) -> None:
        n, look = self.sheet.page_count(), self.look()
        self.count.setVisible(bool(n))
        if n and look is not None:
            self.count.setText((words.PAGE_OF if look.exact else words.PAGE_OF_ABOUT).format(
                page=self.sheet.current_page(), pages=n))


def scope_of(ce: Any) -> Optional[str]:
    """The subproject the open part is in (None: the main manuscript)."""
    from src.data import scene_marks
    return scene_marks.scope_of(ce.project, ce.chapter.id, ce.chapter)


def chosen_look(project: Any, scope: Optional[str]) -> str:
    """The look last chosen for the subproject's kind, else its first."""
    from src.export import preview_pages as pp
    from src.models import project_kind as pk
    from src.ui import ui_kit
    key = str(ui_kit._settings().value(LOOK_KEY + pk.kind_of(project, scope)) or "")
    return key if key in [x.key for x in pp.looks(project, scope)] else pp.first_look(project, scope)


def part_now(ce: Any) -> Any:
    """A copy of the part with the title and the words now on screen: the
    chapter itself takes them when it is saved, not here."""
    part = copy.copy(ce.chapter)
    part.content = ce.editor.toPlainText()
    part.title = ce.title_edit.toPlainText()
    return part


def refresh(tab: PreviewTab) -> bool:
    """Make the page of the part as it is now, and draw it. True if it drew;
    False with the tab hidden or gone, or when nothing has changed."""
    if _gone(tab) or tab.sheet is None or not tab.isVisible():
        return False
    ce = tab.ce
    if _gone(ce) or _gone(getattr(ce, "editor", None)) or getattr(ce, "project", None) is None:
        return False
    try:
        from src.export import preview_pages as pp
        scope = scope_of(ce)
        tab.fill(ce.project, scope)
        look = tab.look()
        page = pp.page(ce.project, scope, part_now(ce), look.key)
        part = (ce.chapter.id, look.key)
        drew = tab.sheet.show_page(page, keep=part == tab._part)
        tab._part = part
        tab.failed.setVisible(False)
        tab.sheet.setVisible(True)
        if drew:
            tab._count()
        tab.live.place()
        return drew
    except Exception as e:                   # said in its place; the panel works on
        print(f"[preview] {e}")
        tab.sheet.setVisible(False)
        tab.count.setVisible(False)
        tab.failed.setVisible(True)
        return False


def open_export(widget: Any, look: Any) -> bool:
    """The export ``look`` stands for, by the window's own action: the one the
    menu opens."""
    from src.ui import chat_side
    side = chat_side.side_of(widget)
    if side is None or look is None:
        return False
    if look.export == "print":
        side.mw._print_current_chapter()
    elif look.export == "columns":                   # E.8: its export is in its own window
        from src.ui import script_columns_ui
        script_columns_ui.show(widget.ce)
    else:
        side.mw._export_manuscript(look.export)
    return True


def add_tab(chapter_editor: Any) -> None:
    """``ChapterEditor``'s call line: the panel's first tab."""
    try:
        tab = PreviewTab(chapter_editor)
        chapter_editor.right_panel.insertTab(0, tab, words.PREVIEW)
        chapter_editor.preview_tab = tab
    except Exception as e:                   # the other tabs stay
        print(f"[preview] no Preview tab: {e}")

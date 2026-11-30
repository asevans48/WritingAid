"""A run log that folds behind its heading on a short screen (D.8, third session).

The Training Studio's corpus library shows a download log under its list.
On a 1024 x 600 screen the log's 110 px left the list about two rows, so
the log now sits under a heading, "▸ Download log", that opens and closes
it. It starts folded only when the screen is short; once the writer opens
or closes it, that choice is remembered (in the same settings file as the
window positions). The heading is a label, not another button, and the
log itself, its contents and its size are unchanged.

S.1 (28 Nov 2026): when a download starts, a folded log opens by itself
(``download_started``), without changing the remembered choice; if the
writer folds it while the download runs, it stays folded (the progress
bars still show).
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QLabel, QWidget

from src.ui import ui_kit

SHORT_SCREEN = 800          # px of usable height; below this the log starts folded


class FoldHeading(QLabel):
    """The heading: "▾ Title" when open, "▸ Title" when folded; a click
    toggles it."""
    clicked = pyqtSignal()

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.title = title
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Click to open or close")
        self.setStyleSheet(ui_kit.text_style("ink_soft", 11, bold=True, extra="padding: 2px 0;"))

    def show_open(self, is_open: bool) -> None:
        self.setText(f"{'▾' if is_open else '▸'}  {self.title}")

    def download_started(self) -> None:
        """A download began: open the log for it (not remembered). Called
        once a download, so a fold the writer makes during it holds."""
        show = getattr(self, "_show", None)
        if show is not None and not getattr(self, "is_open", True):
            show(True)

    def mousePressEvent(self, event):         # noqa: N802 (Qt name)
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


def _screen_is_short(widget: QWidget) -> bool:
    screen = (widget.screen() if widget.isVisible() else None) or QGuiApplication.primaryScreen()
    return screen is not None and screen.availableGeometry().height() < SHORT_SCREEN


def _holding(layout, widget):
    """The layout (``layout`` or one inside it) that holds ``widget``."""
    if layout.indexOf(widget) >= 0:
        return layout
    for i in range(layout.count()):
        inner = layout.itemAt(i).layout()
        found = _holding(inner, widget) if inner is not None else None
        if found is not None:
            return found
    return None


def fold_log(box: QWidget, title: str = "Download log",
             key: str = "corpus_library/log_open") -> FoldHeading:
    """Put a heading above ``box`` (already in its layout) that folds it.

    Folded by default only on a short screen; the writer's own choice,
    once made, is kept under ``key``."""
    top = box.parentWidget().layout() if box.parentWidget() else None
    layout = _holding(top, box) if top is not None else None
    heading = FoldHeading(title)
    if layout is not None:
        layout.insertWidget(layout.indexOf(box), heading)
    try:
        stored = ui_kit._settings().value(key)
    except Exception:                         # unreadable settings mean the default
        stored = None
    is_open = (str(stored).lower() == "true") if stored is not None else not _screen_is_short(box)

    def show(open_: bool) -> None:
        heading.is_open = open_
        box.setVisible(open_)
        heading.show_open(open_)

    def toggle() -> None:
        show(not heading.is_open)
        try:
            ui_kit._settings().setValue(key, heading.is_open)
        except Exception:
            pass

    heading._show = show
    heading.clicked.connect(toggle)
    show(is_open)
    return heading

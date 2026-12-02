"""The Chapter Arc's stage labels (Expo, Rise, Climax, Fall, End) are drawn
whole, inside the widget, below the arc (fixed 1 Dec, the writer's yes to
N.7 (b)). They used to start 3 pixels above the bottom edge and were cut.
"""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _ink_rows(img, colour, top, bottom, width):
    rows = set()
    for y in range(top, bottom):
        for x in range(width):
            c = img.pixelColor(x, y)
            if abs(c.red() - colour.red()) + abs(c.green() - colour.green()) + abs(c.blue() - colour.blue()) < 60:
                rows.add(y)
                break
    return rows


def test_the_stage_labels_sit_whole_inside_the_arc():
    from PyQt6.QtGui import QColor
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])          # kept: a dropped app aborts
    assert app is not None
    from src.ui.chapter_planner_widget import ChapterArcWidget
    from src.ui.ui_kit import PALETTE

    arc = ChapterArcWidget()
    arc.resize(320, 110)
    img = arc.grab().toImage()
    h = img.height()
    base_y = h - 20
    words = QColor(PALETTE["ink_disabled"])
    rows = _ink_rows(img, words, base_y + 1, h, img.width())
    assert rows, "the labels are drawn under the arc"
    assert max(rows) <= h - 3, "the labels' bottoms are not at the edge"
    assert len(rows) >= 6, f"the labels are drawn whole ({len(rows)} rows of ink)"

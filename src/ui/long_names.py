"""A subproject's name in the list, on two lines when it needs them (a mend to
E.13, 20 Dec).

At the list's first width (about 250 px) the kind's chip took the room the
name needed: "The …  VIDEO SERIES". Two subprojects of one book often begin
with the same words and differ in the last, so cutting the end made them look
the same.

* A name that fits beside its chip is one line, as before.
* Else the name has the row's whole width and goes on to a second line; the
  chip stands at the end of that line, in its usual place at the right.
* A name too long for two lines loses words from its middle, never its end:
  the second line is "…" and as many of its last words as fit. Where the last
  word has no room beside the chip, the chip goes (as ``project_title.row_layout``
  did before: the kind is in the row's tooltip, as the whole name is).

Drawing only. The row's text is the same for the keys, the tooltip, the marks
and whoever asks the tree for it.
"""

from __future__ import annotations

from typing import Any, List, Tuple

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QFont, QFontMetrics, QTextLayout, QTextOption
from PyQt6.QtWidgets import QHeaderView, QStyle, QStyleOptionViewItem


def lines(font: QFont, name: str, chip: str, room: int) -> Tuple[List[str], bool]:
    """(the line or two lines to draw, whether the chip is drawn on the last)."""
    from src.ui import project_title
    fm = QFontMetrics(font)
    wide = fm.horizontalAdvance
    show, _chip_w, left = project_title.row_layout(font, chip, room)
    if wide(name) <= left and (show or not chip):
        return [name], show
    if wide(name) <= room:                         # the name fits a line, its chip does not
        return ([name, ""], True) if show else ([name], False)
    first = _first_line(font, name, room)
    rest = name[len(first):].strip()
    if not rest:
        return [fm.elidedText(name, Qt.TextElideMode.ElideMiddle, max(0, room))], False
    if show and wide("… " + rest.split()[-1]) > left and wide(rest) > left:
        show, left = False, room                   # the last word before the chip
    return [first.rstrip(), _end(fm, rest, max(0, left))], show


def _end(fm: QFontMetrics, rest: str, room: int) -> str:
    """``rest``, or "…" and the last of its whole words that fit (of its last
    letters, when not one word does)."""
    if fm.horizontalAdvance(rest) <= room:
        return rest
    words = rest.split()
    for i in range(1, len(words)):
        said = "… " + " ".join(words[i:])
        if fm.horizontalAdvance(said) <= room:
            return said
    return fm.elidedText(rest, Qt.TextElideMode.ElideLeft, room)


def _first_line(font: QFont, name: str, room: int) -> str:
    """As many whole words of ``name`` as fit in ``room`` pixels (a word
    longer than the line is broken)."""
    layout = QTextLayout(name, font)
    option = QTextOption()
    option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    layout.setTextOption(option)
    layout.beginLayout()
    line = layout.createLine()
    line.setLineWidth(max(1, room))
    layout.endLayout()
    # Qt counts the row's 📘 as two characters, Python as one.
    return name.encode("utf-16-le")[:line.textLength() * 2].decode("utf-16-le", "ignore")


# ── The height of a row ────────────────────────────────────────────────

def _room(delegate: Any, opt: QStyleOptionViewItem, index: Any) -> int:
    """The width the row's words have, from the column's and how deep the row
    stands (asking the view where the row is would lay it out again)."""
    tree = delegate.parent()
    deep, up = (1 if tree.rootIsDecorated() else 0), index.parent()
    while up.isValid():
        deep, up = deep + 1, up.parent()
    opt.rect.setWidth(max(1, tree.columnWidth(0) - deep * tree.indentation()))
    return opt.widget.style().subElementRect(
        QStyle.SubElement.SE_ItemViewItemText, opt, opt.widget).width()


def size_hint(delegate: Any, option: Any, index: Any, size: QSize) -> QSize:
    """The delegate's call line: ``size``, a line taller for a subproject whose
    name needs two. Never raises."""
    try:
        from src.ui import manuscript_tree as mt, project_title
        if index.data(mt.KIND) != mt.MS:
            return size
        opt = QStyleOptionViewItem(option)
        delegate.initStyleOption(opt, index)
        if opt.widget is None:
            return size
        said, _chip = lines(opt.font, opt.text, index.data(project_title.CHIP) or "",
                            _room(delegate, opt, index))
        if len(said) > 1:
            return QSize(size.width(), size.height() + QFontMetrics(opt.font).lineSpacing())
    except Exception as e:                         # noqa: BLE001 never escape a paint
        print(f"[long names] {e}")
    return size


def follow_width(tree: Any) -> None:
    """Measure the rows again when the names' column changes width (the list
    dragged, the scroll bar shown, the counts put away)."""
    def changed(column: int, _old: int, _new: int) -> None:
        if column == 0:
            tree.scheduleDelayedItemsLayout()
    from src.ui.kept import kept
    header: QHeaderView = tree.header()
    header.sectionResized.connect(kept(tree, changed))

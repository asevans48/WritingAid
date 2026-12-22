"""House style on screen (piece Z.10).

    House style   [None ▾]      (AP · Chicago)

One chooser in Revise ▸ Prose Profile ▸ Checks, under the checks' line,
for every kind but a Novel (hidden there, so a Novel looks as it did). Its
tooltip says it is the basics, not the stylebook. Choosing AP or Chicago
keeps the choice in ``kind.json`` (``house_style.choose``) and ticks
✓ Checks ▾ ▸ Style checks ▸ House style; None takes the key away and
unticks it. Nothing is written until the writer chooses.

The flags are ordinary style flags (kind ``house_style``): the fix is the
suggestion, applied only when the writer takes it.
"""

from __future__ import annotations

from typing import Any

from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel

from src.utils import house_style

CHOICES = (("None", ""), ("AP", "ap"), ("Chicago", "chicago"))


def attach(row: Any) -> None:
    """Put the chooser in a Checks row (``kind_checks_row.ChecksRow``)."""
    line = QHBoxLayout()
    label = QLabel("House style")
    label.setProperty("kind_words_skip", True)
    label.setToolTip(house_style.TIP)
    box = QComboBox()
    for words, _key in CHOICES:
        box.addItem(words)
    box.setToolTip("House style: " + house_style.TIP)
    box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
    line.addWidget(label)
    line.addWidget(box)
    line.addStretch(1)
    lay = row.layout()
    lay.insertLayout(2, line)                    # under the checks' line, above the ticks
    row.house_label = label
    row.house_box = box
    box.currentIndexChanged.connect(lambda i, r=row: _chosen(r, i))
    load(row)


def load(row: Any) -> None:
    """Show the project's choice (hidden for a Novel or no project)."""
    box = getattr(row, "house_box", None)
    if box is None:
        return
    project = getattr(row, "project", None)
    on = house_style.offered(project)
    box.setVisible(on)
    row.house_label.setVisible(on)
    style = house_style.chosen(project) if on else ""
    index = next((i for i, (_w, k) in enumerate(CHOICES) if k == style), 0)
    box.blockSignals(True)
    box.setCurrentIndex(index)
    box.blockSignals(False)


def _chosen(row: Any, index: int) -> None:
    project = getattr(row, "project", None)
    if project is None or getattr(row, "_filling", False) or not house_style.offered(project):
        return
    style = CHOICES[index][1] if 0 <= index < len(CHOICES) else ""
    if not house_style.choose(project, style or None):
        return
    tick(project, bool(style))
    _redraw(row)
    row.changed.emit()


def tick(project: Any, on: bool) -> None:
    """Tick (or untick) House style in the project's stored style checks."""
    from src.data import check_switches
    kinds, switches = check_switches.resolve(project)
    if (house_style.KIND in kinds) == on:
        return
    (kinds.add if on else kinds.discard)(house_style.KIND)
    check_switches.remember(project, kinds, switches)


def _redraw(row: Any) -> None:
    """The open chapter shows the new style's flags now."""
    try:
        ce = getattr(getattr(row.window(), "manuscript_editor", None),
                     "current_chapter_editor", None)
        if ce is None:
            return
        from src.ui import style_checks_menu
        style_checks_menu.reapply(ce)
        hl = ce.editor.writing_highlighter
        if house_style.KIND in hl._style_kinds:     # AP to Chicago: same ticks, new flags
            hl.rehighlight()
    except Exception as e:                              # noqa: BLE001
        print(f"[house style] not redrawn: {e}")


def show_in_menu(chapter_editor: Any, actions: dict) -> None:
    """✓ Checks ▾ ▸ Style checks ▸ House style: hidden for a Novel."""
    act = actions.get(house_style.KIND)
    if act is None:
        return
    project = getattr(chapter_editor, "project", None)
    act.setVisible(house_style.offered(project))
    style = house_style.chosen(project)
    act.setToolTip(act.toolTip() + "\n" + (
        f"{house_style.NAMES[style]}: the basics, not the stylebook." if style else
        "Choose AP or Chicago in Revise ▸ Prose Profile ▸ Checks."))

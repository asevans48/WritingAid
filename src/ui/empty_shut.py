"""A section with nothing in it is shut (piece E.4b).

docs/publishing/simple_layout.md, *One panel*. The Feedback tab holds the
Companion's sections and Feedback's own headings, one under another, and most
have nothing in them most of the time. One that has nothing is shut, one line,
until something arrives. This is **shown and never saved**: only the writer's
own click on a heading writes, and a Companion section they have clicked is as
they left it, empty or not.

``is_empty(section)`` reads what the section holds now, and keeps no count of
its own: a list with a row in it, a text box with words, or a label with words
is something. Buttons and boxes to type in are not, and nor is a label that is
always there or says "nothing yet": whoever makes one marks it (``standing``).
A label nobody marked counts as something, so a section a later piece adds is
open until it says otherwise.

So Next fixes is never empty: its card always says what can be done, and it
holds the tab's one main button.
"""

from __future__ import annotations

from typing import Any, Set

PROPERTY = "standing"
_CONTROLS = ("QAbstractButton", "QLineEdit", "QComboBox", "QAbstractSpinBox", "QProgressBar")


def standing(label: Any, on: bool = True) -> Any:
    """``label``'s words are always there, or say there is nothing yet."""
    label.setProperty(PROPERTY, on)
    return label


def _put_away(widget: Any) -> bool:
    """Hidden by somebody. One just added to a section on screen counts as
    hidden too until Qt's next turn, and that one is something."""
    from PyQt6.QtCore import Qt
    return widget.isHidden() and widget.testAttribute(
        Qt.WidgetAttribute.WA_WState_ExplicitShowHide)


def _something(widget: Any) -> bool:
    if _put_away(widget) or widget.property(PROPERTY):
        return False
    if widget.inherits("QListWidget"):
        return widget.count() > 0
    if widget.inherits("QTextEdit"):
        return bool(widget.toPlainText().strip())
    if widget.inherits("QLabel"):
        return bool(widget.text().strip())
    if any(widget.inherits(c) for c in _CONTROLS):
        return False
    return widget.layout() is None or _any(widget.layout())


def _any(layout: Any) -> bool:
    for i in range(layout.count()):
        item = layout.itemAt(i)
        if item.widget() is not None:
            if _something(item.widget()):
                return True
        elif item.layout() is not None and _any(item.layout()):
            return True
    return False


def is_empty(section: Any) -> bool:
    """Nothing in ``section`` (a ``CollapsibleSection``) to show. Not sure
    means not empty: it is open, as it was before this piece."""
    try:
        return not _any(section.body_layout)
    except Exception as e:
        print(f"[empty] {e}")
        return False


def empty_keys(sections: Any) -> Set[str]:
    """The keys of those with nothing in them; none when only keys are given."""
    return {k for k, s in sections.items() if is_empty(s)} if isinstance(sections, dict) else set()

"""D.8's last rule, measured: one coloured main button a screen.

A button counts as coloured when most of it, as drawn, is the main colour
(the theme's ``primary-fill`` or the older ``primary``, plain or hovered).
That catches every way a screen colours one: ``make_main``,
``primary_button``, the app-wide look of the dialog's default, or a style
written by the screen. Only buttons the writer can see on the screen as
opened count (not those on another tab or page).

Called by ``screen_harness`` at the counting size; ``summary`` lists each
screen that shows more than one, and ``problems`` makes that a problem
unless the screen is in ``ALLOWED`` with its reason.
"""

from __future__ import annotations

from typing import Any, Dict, List

FILLS = ("primary-fill", "primary-fill-hover", "primary", "primary_dark")
SHARE = 0.35            # of a button's pixels in the main colour
CLOSE = 14              # per channel

# Screens that show more than one coloured button by design, and why
# (a name here also covers the names that start with it).
ALLOWED: Dict[str, str] = {
    "panel_away_": "two screens side by side: Characters' own Add, and the side "
                   "panel's own main button beside it (D.20)",
}


def _allowed(name: str):
    return next((why for k, why in ALLOWED.items() if name == k or name.startswith(k)), None)


def _fills():
    from PyQt6.QtGui import QColor
    from src.ui import theme
    return [QColor(theme.color(t)) for t in FILLS]


def is_coloured(button, fills=None) -> bool:
    fills = fills or _fills()
    img = button.grab().toImage()
    w, h = img.width(), img.height()
    if w < 4 or h < 4:
        return False
    step = max(1, min(w, h) // 12)
    seen = hit = 0
    for y in range(1, h - 1, step):
        for x in range(1, w - 1, step):
            c = img.pixelColor(x, y)
            seen += 1
            if any(abs(c.red() - f.red()) <= CLOSE and abs(c.green() - f.green()) <= CLOSE
                   and abs(c.blue() - f.blue()) <= CLOSE for f in fills):
                hit += 1
    return seen > 0 and hit / seen >= SHARE


def measure(top) -> List[str]:
    """The words of every coloured button the writer can see on ``top``."""
    from PyQt6.QtWidgets import QAbstractButton
    fills = _fills()
    found = []
    for b in top.findChildren(QAbstractButton):
        if not (b.isVisibleTo(top) and b.width() > 0 and b.height() > 0):
            continue
        if not (b.inherits("QPushButton") or b.inherits("QToolButton")):
            continue
        if is_coloured(b, fills):
            found.append((b.text() or b.toolTip() or b.objectName() or "?").split("\n")[0][:40])
    return found


def _over(results: Dict[str, Any]):
    for tag, res in results.items():
        for name, info in (res.get("screens") or {}).items():
            main = info.get("main_buttons")
            if main is not None and len(main) > 1:
                yield tag, name, main


def summary(results: Dict[str, Any]) -> List[str]:
    lines = []
    for tag, name, main in _over(results):
        why = _allowed(name)
        lines.append(f"  main buttons {name}: {len(main)} coloured ({', '.join(main)})"
                     + (f" — allowed: {why}" if why else ""))
    return lines


def problems(results: Dict[str, Any]) -> List[str]:
    return [f"{tag} {name}: {len(main)} coloured buttons ({', '.join(main)}); one a screen"
            for tag, name, main in _over(results) if not _allowed(name)]

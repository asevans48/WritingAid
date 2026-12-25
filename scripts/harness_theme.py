"""The harness's part of the two themes (piece N.1).

* ``--theme light|nocturne|both``: every child is started with
  ``WRITINGAID_THEME`` set, so the writer's own choice in View ▸ Theme never
  reaches a picture. With no ``--theme`` the run is Light and its images go
  where they always went; with ``--theme`` each theme's images go to its own
  folder (``OUT/light``, ``OUT/nocturne``), and ``--compare`` compares like
  with like (``OLD/<theme>`` if there is one; else a run with no theme
  folders, which is Light, is compared with Light only).
* **Contrast report.** For each visible label, button, tab and field with
  words, the ratio between the colour its words are drawn in and the colour
  drawn behind them, both read from the picture itself (so rich text, style
  sheets and palettes are all seen as drawn). Those under 4.5 : 1 are
  listed. In N.1 it is printed and does not fail the run (N.4 makes it a
  problem line). Measured once, at 1440 × 900.
"""

from __future__ import annotations

import os
import re
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

ENV = "WRITINGAID_THEME"
THEMES = ("light", "nocturne")
LIMIT = 4.5


# ── One folder per theme ─────────────────────────────────────────────────

def choose(theme: Optional[str]) -> None:
    """Set the theme every child of this run draws in (Light unless told)."""
    os.environ[ENV] = theme if theme in THEMES else "light"


def run_per_theme(main: Callable[[List[str]], int], args, default_out: Path) -> int:
    """Run the harness once for each theme asked for, each into its own
    folder. Returns the worst exit code."""
    base = Path(args.out) if args.out else default_out
    themes = THEMES if args.theme == "both" else (args.theme,)
    worst = 0
    for name in themes:
        argv = [*args.screens, "--out", str(base / name), "--theme-one", name]
        if args.compare:                    # like with like: a run with no theme folders is Light
            old = Path(args.compare)
            if (old / name).is_dir():
                argv += ["--compare", str(old / name)]
            elif name == "light":
                argv += ["--compare", str(old)]
        if args.menus:
            argv.append("--menus")
        print(f"── Theme: {name} ──")
        worst = max(worst, main(argv))
    return worst


def size_set(width: int, height: int, scale: float) -> str:
    """N.2: the size set a writer on this screen gets: the mocks' (large) at
    1440 × 900 and up at ordinary scaling, the app's own (compact) at
    1024 × 600 and at 150%."""
    return "large" if width >= 1440 and height >= 900 and scale == 1.0 else "compact"


# ── Contrast ─────────────────────────────────────────────────────────────

def _lum(rgb: int) -> float:
    def channel(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def ratio(a: int, b: int) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _words(widget) -> List[tuple]:
    """(words, rect in the widget) for each piece of text it draws."""
    from PyQt6.QtWidgets import (QAbstractButton, QComboBox, QLabel, QLineEdit, QTabBar)
    if widget.inherits("QTabBar"):
        bar: QTabBar = widget
        return [(bar.tabText(i), bar.tabRect(i)) for i in range(bar.count())
                if bar.tabText(i).strip() and bar.isTabVisible(i)]
    if widget.inherits("QLabel"):
        from PyQt6.QtCore import Qt
        text = widget.text()
        if widget.textFormat() != Qt.TextFormat.PlainText and "<" in text:   # the words only
            text = re.sub(r"<[^>]+>", "", text)
        picture = widget.pixmap()                    # an empty QPixmap is still truthy
        if picture is not None and not picture.isNull():
            return []
        return [(text, widget.rect())] if text.strip() else []
    if widget.inherits("QAbstractButton"):
        return [(widget.text(), widget.rect())] if widget.text().strip() else []
    if widget.inherits("QLineEdit"):
        text = widget.text() or widget.placeholderText()
        # Words the field is too narrow to show are drawn as "…": a fit
        # problem (the harness's own checks), not a colour one.
        if widget.fontMetrics().horizontalAdvance(text) > widget.width() - 12:
            return []
        return [(text, widget.rect())] if text.strip() else []
    if widget.inherits("QComboBox"):
        return [(widget.currentText(), widget.rect())] if widget.currentText().strip() else []
    return []


def near(widget) -> str:
    """The app's own part a widget sits in, by its class: where to look for its
    colour (LF.14)."""
    while widget is not None:
        if type(widget).__module__.startswith("src."):
            return type(widget).__name__
        widget = widget.parentWidget()
    return ""


def _pixels(image, rect) -> Counter:
    from PyQt6.QtGui import QImage
    crop = image.copy(rect).convertToFormat(QImage.Format.Format_RGB32)
    if crop.isNull() or crop.width() < 2 or crop.height() < 2:
        return Counter()
    bits = crop.constBits()
    bits.setsize(crop.sizeInBytes())
    return Counter(v & 0xFFFFFF for v in memoryview(bytes(bits)).cast("I"))


def measure(top, pixmap) -> List[Dict[str, Any]]:
    """Every piece of text on ``top`` drawn under 4.5 : 1, as drawn in
    ``pixmap`` (``top.grab()``)."""
    from PyQt6.QtCore import QPoint, QRect
    from PyQt6.QtWidgets import QWidget
    image = pixmap.toImage()
    dpr = image.devicePixelRatio() or 1.0
    found: List[Dict[str, Any]] = []
    # What an open menu is drawn over cannot be judged by its colours (LF.8b).
    menu = getattr(top, "harness_menu", None)
    over = QRect(top.mapFromGlobal(menu.pos()), menu.size()) if menu is not None else QRect()
    for widget in [top] + top.findChildren(QWidget):
        try:
            if not widget.isVisible() or not widget.isEnabled():
                continue
            pieces = _words(widget)
            if not pieces:
                continue
            seen = widget.visibleRegion().boundingRect()
            origin = widget.mapTo(top, QPoint(0, 0)) if widget is not top else QPoint(0, 0)
            # Part of it scrolled away or under the picture's edge: its words
            # may not be drawn at all, so nothing can be said about them.
            shown = seen.translated(origin).intersected(top.rect())
            if shown.height() < widget.height() - 1 or shown.width() < widget.width() - 1:
                continue
        except RuntimeError:
            continue
        for text, rect in pieces:
            # One or two glyphs (an icon, ▾, ×) give the picture too few
            # pixels to judge; text with two letters or digits is measured.
            if sum(ch.isalnum() for ch in text) < 2:
                continue
            rect = rect.intersected(seen)
            if rect.width() < 4 or rect.height() < 4:
                continue
            r = rect.translated(origin)
            if r.intersects(over):
                continue
            px = QRect(int(r.x() * dpr), int(r.y() * dpr), int(r.width() * dpr), int(r.height() * dpr))
            counts = _pixels(image, px)
            if not counts:
                continue
            background, _n = counts.most_common(1)[0]
            rest = sum(counts.values()) - counts[background]
            if rest <= 0:
                continue
            # Ignore stray anti-aliased pixels, but small or italic words have
            # few pixels at their full colour: a low floor still finds them.
            floor = max(2, rest // 400)
            text_colour = max((c for c, n in counts.items() if c != background and n >= floor),
                              key=lambda c: ratio(c, background), default=None)
            if text_colour is None:
                continue
            value = ratio(text_colour, background)
            if value < LIMIT:
                found.append({"words": " ".join(text.split())[:40], "ratio": round(value, 2),
                              "text": f"#{text_colour:06x}", "behind": f"#{background:06x}",
                              "widget": type(widget).__name__, "in": near(widget)})
    return found


# Text whose background is a colour the writer chose (data): no one colour
# of words reads on every choice. Allowed by its words.
ALLOWED_WORDS = ("Choose Color",)


def problems(results: Dict[str, Any]) -> List[str]:
    """N.4: in Nocturne, every text under 4.5 : 1 that is not allowed is a
    problem; Light's report stays information (Light is today's app)."""
    if os.environ.get(ENV) != "nocturne":
        return []
    found = []
    for tag, res in results.items():
        for name, info in (res.get("screens") or {}).items():
            for c in info.get("contrast") or []:
                if c["words"] in ALLOWED_WORDS:
                    continue
                found.append(f"{tag} {name}: \"{c['words']}\" {c['ratio']}:1 "
                             f"({c['text']} on {c['behind']}) — under {LIMIT}:1")
    return found


def summary(results: Dict[str, Any]) -> List[str]:
    """Lines for the end of the run (information; ``problems`` is the check)."""
    lines: List[str] = []
    total, screens = 0, 0
    for tag, res in results.items():
        for name, info in (res.get("screens") or {}).items():
            low = info.get("contrast") or []
            if not low:
                continue
            total += len(low)
            screens += 1
            worst = sorted(low, key=lambda x: x["ratio"])[:3]
            lines.append(f"  contrast {name}: {len(low)} under {LIMIT}:1, e.g. " + "; ".join(
                f"\"{w['words']}\" {w['ratio']} ({w['text']} on {w['behind']})" for w in worst))
    head = (f"Contrast at 1440x900 (information, does not fail the run): {total} text(s) "
            f"under {LIMIT}:1 on {screens} screen(s)")
    return [head] + lines

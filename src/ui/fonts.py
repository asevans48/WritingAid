"""Fonts and the type scale (piece N.2).

Nocturne uses three bundled families (``assets/fonts/``, SIL Open Font
License): **Plus Jakarta Sans** for titles, **Inter** for everything read
or pressed, **JetBrains Mono** for figures and small capitals. Light keeps
the system font at today's sizes, so Light does not change.

**Two sets of sizes** in Nocturne (DESIGN.md, *Typography*; the writer's
answer to question m): **large**, the mocks' sizes, when the app opens on a
screen at least 1440 × 900 at ordinary scaling; **compact**, the app's own
sizes, on a smaller screen and whenever the screen or the text is scaled
above 100%. Chosen once, at start, like the theme; ``WRITINGAID_SCALE``
("large" or "compact") overrides it for the harness and the tests.

* ``font(role)`` is a ``QFont`` for a role; letter spacing and capitals are
  set on it (style sheets cannot), so small capitals never rewrite text.
* ``px(role)``, ``weight(role)``, ``family(role)`` give the parts, and
  ``scaled(n)`` turns a size the code wrote by hand (13, 11 …) into the
  active set's size for the same job.
* ``load()`` registers the files once, after the ``QApplication`` exists;
  a family that fails falls back to the system font, with one line in the
  crash log and no message box. ``apply(app)`` loads and sets the body font
  for the whole app, in Nocturne only.

Nothing here touches the manuscript's own font.
"""

from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path
from typing import Dict, Optional, Tuple

from src.ui import icons, theme

FOLDER = Path(__file__).resolve().parent.parent.parent / "assets" / "fonts"
SCALE_ENV = "WRITINGAID_SCALE"
LARGE, COMPACT = "large", "compact"

HEADING, UI, MONO = "Plus Jakarta Sans", "Inter", "JetBrains Mono"
FILES: Dict[str, Tuple[str, ...]] = {
    HEADING: ("PlusJakartaSans-SemiBold.ttf", "PlusJakartaSans-Bold.ttf"),
    UI: ("Inter-Regular.ttf", "Inter-Medium.ttf", "Inter-SemiBold.ttf"),
    MONO: ("JetBrainsMono-Medium.ttf",),
}

# role: (Nocturne family, compact px, large px, weight, letter spacing in em, capitals)
ROLES: Dict[str, tuple] = {
    "screen-title": (HEADING, 22, 30, 700, -0.02, False),
    "subheading":   (HEADING, 16, 20, 600, -0.01, False),
    "group-title":  (HEADING, 14, 16, 600, 0.0, False),
    "tab":          (UI, 14, 15, 500, 0.0, False),
    "inner-tab":    (UI, 13, 14, 500, 0.0, False),
    "body":         (UI, 13, 14, 400, 0.0, False),
    "button":       (UI, 13, 14, 500, 0.0, False),
    "hint":         (UI, 12, 12, 400, 0.0, False),
    "button-small": (UI, 11, 12, 500, 0.0, False),
    "eyebrow":      (MONO, 10, 11, 500, 0.08, True),
    "metric":       (MONO, 11, 11, 500, 0.03, False),
    "chip":         (MONO, 10, 11, 500, 0.0, False),
}

# Light: today's sizes and weights, in the system font.
LIGHT_ROLES: Dict[str, Tuple[int, int]] = {
    "screen-title": (24, 700), "subheading": (16, 600), "group-title": (14, 600),
    "tab": (14, 500), "inner-tab": (13, 500), "body": (13, 400), "button": (13, 500),
    "hint": (12, 400), "button-small": (11, 400), "eyebrow": (10, 700),
    "metric": (11, 400), "chip": (10, 700),
}

# A size written by hand, as the same job's size in each Nocturne set.
_COMPACT_MAP = {24: 22}
_LARGE_MAP = {9: 10, 10: 11, 11: 12, 12: 12, 13: 14, 14: 15, 15: 16, 16: 20,
              18: 22, 20: 24, 22: 26, 24: 30}


# ── Which size set ───────────────────────────────────────────────────────

def _main_screen() -> Optional[Tuple[float, float, float]]:
    """(width, height, scale) of the main screen in the units Qt lays out
    in, read before any window exists; None if it cannot be read."""
    try:
        if sys.platform == "darwin":
            cg = ctypes.cdll.LoadLibrary(
                "/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")

            class _Rect(ctypes.Structure):
                _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double),
                            ("w", ctypes.c_double), ("h", ctypes.c_double)]
            cg.CGMainDisplayID.restype = ctypes.c_uint32
            cg.CGDisplayBounds.restype = _Rect
            cg.CGDisplayBounds.argtypes = [ctypes.c_uint32]
            r = cg.CGDisplayBounds(cg.CGMainDisplayID())
            return float(r.w), float(r.h), 1.0           # points: what Qt lays out in
        if sys.platform == "win32":
            # Before Qt sets the process's DPI awareness the metrics come back
            # already divided by the display scaling: what Qt lays out in. The
            # process's awareness is never changed here (Qt sets it).
            user32 = ctypes.windll.user32
            w, h = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
            ratio = 1.0
            try:                                  # Settings ▸ Accessibility ▸ Text size
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                    r"Software\Microsoft\Accessibility") as key:
                    ratio = float(winreg.QueryValueEx(key, "TextScaleFactor")[0]) / 100.0
            except Exception:
                pass
            return float(w), float(h), ratio
    except Exception:
        return None
    return None


def choose_scale() -> str:
    forced = (os.environ.get(SCALE_ENV) or "").strip().lower()
    if forced in (LARGE, COMPACT):
        return forced
    if not theme.is_nocturne():
        return COMPACT
    try:
        if float(os.environ.get("QT_SCALE_FACTOR") or 1) > 1.0:
            return COMPACT
    except ValueError:
        pass
    screen = _main_screen()
    if screen is None:
        return COMPACT
    w, h, ratio = screen
    return LARGE if (w >= 1440 and h >= 900 and ratio <= 1.0) else COMPACT


_scale: Optional[str] = None


def scale() -> str:
    """"large" or "compact", chosen the first time it is asked."""
    global _scale
    if _scale is None:
        _scale = choose_scale()
    return _scale


def is_large() -> bool:
    return theme.is_nocturne() and scale() == LARGE


# ── The roles ────────────────────────────────────────────────────────────

_failed: set = set()


def failed() -> set:
    """The bundled families that could not be loaded (the system font
    stands in for them)."""
    return set(_failed)


def family(role: str = "body") -> str:
    if not theme.is_nocturne():
        return theme.SYSTEM_FONT
    name = ROLES[role][0]
    return theme.SYSTEM_FONT if name in _failed else name


def px(role: str) -> int:
    if not theme.is_nocturne():
        return LIGHT_ROLES[role][0]
    _fam, compact, large, *_rest = ROLES[role]
    return large if scale() == LARGE else compact


def weight(role: str) -> int:
    if not theme.is_nocturne():
        return LIGHT_ROLES[role][1]
    return ROLES[role][3]


def scaled(size: int) -> int:
    """A size the code wrote by hand, as the active set's size for that job:
    unchanged in Light; in Nocturne compact only the 24 px title becomes
    22; in Nocturne large each steps up as DESIGN.md's table does."""
    if not theme.is_nocturne():
        return size
    table = _LARGE_MAP if scale() == LARGE else _COMPACT_MAP
    return table.get(size, size)


def widen(width: int) -> int:
    """A width written by hand to hold words, grown in step with the body
    text: unchanged in Light and in compact; wider in the large set."""
    if not theme.is_nocturne():
        return width
    return round(width * px("body") / LIGHT_ROLES["body"][0])


def font(role: str):
    """A ``QFont`` for ``role`` in the active theme and size set."""
    from PyQt6.QtGui import QFont
    f = QFont(family(role))
    f.setPixelSize(px(role))
    f.setWeight(QFont.Weight(weight(role)))
    if theme.is_nocturne():
        _fam, _c, _l, _w, spacing, capitals = ROLES[role]
        if spacing:
            f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, round(spacing * px(role), 2))
        if capitals:
            f.setCapitalization(QFont.Capitalization.AllUppercase)
    return f


def css_family(role: str) -> str:
    """`` font-family: '…';`` for a style sheet in Nocturne; "" in Light,
    where the family is inherited as it always was."""
    return f" font-family: {icons.family_list(family(role))};" if theme.is_nocturne() else ""


def css(role: str) -> str:
    """The role's family, size and weight as style-sheet declarations. The
    app-wide style sheet sets every widget's family and size, which beats a
    font set in code; a widget's own sheet beats it in turn. So a part that
    takes a role writes these into its own sheet and sets ``font(role)``
    for what style sheets cannot say (capitals, letter spacing)."""
    return (f"font-family: {icons.family_list(family(role))}; font-size: {px(role)}px;"
            f" font-weight: {weight(role)};")


def give(widget, role: str, sheet: str = "") -> None:
    """Give ``widget`` the role: its own sheet (``sheet`` followed by the
    role's declarations) and the role's font for capitals and spacing."""
    widget.setFont(font(role))
    widget.setStyleSheet(f"{sheet.strip()} {css(role)}".strip())


# ── Loading ──────────────────────────────────────────────────────────────

_loaded: Optional[Dict[str, bool]] = None


def _log(line: str) -> None:
    try:
        from src.ai.book_check_job import log_crash
        log_crash(line)
    except Exception:
        pass


def load(folder: Optional[Path] = None) -> Dict[str, bool]:
    """Register the bundled families with Qt, once. Returns, per family,
    whether every one of its files loaded. Needs the ``QApplication``;
    never raises."""
    global _loaded
    if _loaded is not None and folder is None:
        return dict(_loaded)
    result: Dict[str, bool] = {}
    try:
        from PyQt6.QtGui import QFontDatabase, QGuiApplication
        if QGuiApplication.instance() is None:
            return {name: False for name in FILES}
        where = folder or FOLDER
        for name, files in FILES.items():
            ok = True
            for file in files:
                path = where / file
                fid = QFontDatabase.addApplicationFont(str(path)) if path.is_file() else -1
                if fid < 0 or name not in QFontDatabase.applicationFontFamilies(fid):
                    ok = False
            result[name] = ok
    except Exception:
        result = {name: False for name in FILES}
    for name, ok in result.items():
        if ok:
            _failed.discard(name)
        else:
            _failed.add(name)
    missing = [n for n, ok in result.items() if not ok]
    if missing:
        _log(f"fonts: {', '.join(missing)} did not load; the system font stands in")
    if folder is None:
        _loaded = dict(result)
    return result


def apply(app) -> None:
    """Load the icon font (N.12, both themes); in Nocturne also load the
    families and make Inter, at the body size, the whole app's font. In
    Light nothing else changes. Never raises."""
    if app is None:
        return
    icons.load()
    if not theme.is_nocturne():
        return
    try:
        load()
        app.setFont(font("body"))
    except Exception:
        pass

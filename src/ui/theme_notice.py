"""The once-only line when the app first opens in Nocturne (piece N.13).

An install that never chose a theme now opens in Nocturne. The first time
it does, the status bar says so: "This is the new look. View ▸ Theme ▸
Light brings back the old one." It is said once (``appearance/told``);
an install that chose a theme in View ▸ Theme is never told.
"""

from __future__ import annotations

from typing import Any

from src.ui import theme

WORDS = "This is the new look. View ▸ Theme ▸ Light brings back the old one."
TOLD_KEY = "appearance/told_new_look"


def _settings():
    from PyQt6.QtCore import QSettings
    return QSettings(theme.SETTINGS_ORG, theme.SETTINGS_APP)


def due() -> bool:
    """Nocturne by default (no choice stored, no override) and not yet told."""
    import os
    if (os.environ.get(theme.ENV) or "").strip() or theme.chose():
        return False
    if not theme.is_nocturne():
        return False
    try:
        return str(_settings().value(TOLD_KEY, "")).lower() not in ("true", "1")
    except Exception:
        return False


def tell(window: Any) -> bool:
    """Show the line once in ``window``'s status bar. True if shown."""
    if not due():
        return False
    try:
        window.statusBar().showMessage(WORDS, 15000)
        s = _settings()
        s.setValue(TOLD_KEY, True)
        s.sync()
        return True
    except Exception as e:
        print(f"[theme notice] {e}")
        return False

"""Settings ▸ Connections & Keys: where the keys are kept (piece K.1).

One line saying where the keys live, and the tick box "Keep them in the
file as well" for a writer who goes back and forth to an older version of
the app. The move itself happens after Settings saves
(:func:`after_settings_saved`, one call line in the main window), and the
status bar says so once: "Keys now live in the keychain. An older version
of the app will ask for them again."
"""

from __future__ import annotations

from PyQt6.QtWidgets import QCheckBox, QLabel, QVBoxLayout, QWidget

from src.ui.ui_kit import PALETTE

MOVED_NOTICE = ("Keys now live in the keychain. An older version of the app will ask "
                "for them again.")
FAILED_NOTICE = ("AI settings saved. The keys stay in the settings file: the keychain "
                 "did not give them back.")
LINES = {
    "ready": ("🔒 When you save, the keys move to the system keychain. An older version "
              "of the app will then ask for them again."),
    "moved": "🔒 Keys live in the system keychain.",
    "none": ("No system keychain on this computer: the keys stay in the settings file, "
             "as before."),
}
KEEP_TIP = ("Keep them in the file as well\n"
            "The keys stay in the settings file too (in plain text), so an older version "
            "of the app still finds them. The keychain is read first.")


def tip() -> str:
    """The foot of Settings: where the keys are, truly (it said "stored
    locally and encrypted" while they were plain text in the file)."""
    try:
        from src.config import key_store
        moved = key_store.status(_flags_owner().settings) == "moved"
    except Exception:
        moved = False
    where = ("kept in the system keychain" if moved
             else "kept in the app's settings file on this computer")
    return (f"💡 Tip: API keys are {where}. Your data never leaves your machine "
            "without explicit action.")


def _flags_owner():
    from src.config.creativeos_config import get_creativeos_config
    return get_creativeos_config()


class KeysNote(QWidget):
    """The line and the tick box, on the API Keys page."""

    def __init__(self, parent=None):
        super().__init__(parent)
        from src.config import key_store
        try:
            flags = _flags_owner().settings
        except Exception:
            flags = {}
        self.state = key_store.status(flags)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(4)
        self.line = QLabel(LINES[self.state])
        self.line.setWordWrap(True)
        self.line.setStyleSheet(f"color: {PALETTE['ink_faint']}; font-size: 11px;")
        layout.addWidget(self.line)
        self.keep = QCheckBox("Keep them in the file as well")
        self.keep.setToolTip(KEEP_TIP)
        self.keep.setChecked(key_store.file_too(flags))
        self.keep.setVisible(self.state != "none")
        layout.addWidget(self.keep)


def after_settings_saved(note=None) -> str:
    """Record the tick box and move the keys once Settings has saved.
    Returns what the status bar should say ("" for the usual message)."""
    try:
        from src.config import key_store
        from src.config.ai_config import get_ai_config
        owner = _flags_owner()
        configs = [owner, get_ai_config()]       # Settings' own keys last: they win
        keep = None
        if note is not None:
            try:
                keep = note.keep.isChecked()
            except RuntimeError:                 # the page is gone
                keep = None
        changed = key_store.set_file_too(owner, keep) if keep is not None else False
        result = key_store.move(configs, owner)
        if result == "moved":
            return MOVED_NOTICE
        if result == "failed":
            if changed:
                owner.save()                     # the tick box only; no key moved
            return FAILED_NOTICE
        if result == "already" and changed:      # the tick box changed: write the files again
            for cfg in configs:
                key_store._save(cfg)
        elif result == "none" and changed:
            owner.save()
    except Exception as e:
        print(f"[keys] {type(e).__name__} after Settings saved")
    return ""

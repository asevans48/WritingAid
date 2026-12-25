"""The text file for a speech program: its name, and where it is saved (LF.13).

Every one was ``chapter_tts.txt`` in one folder, so each was written over the
last. Now the name offered is the open part's title, and the system's own save
window is asked each time: the writer can change the name and the folder, and
it is that window that asks before a file already there is written over. The
file is written exactly where it answered, and nowhere when it was cancelled.

The window opens in the folder a text was last saved to (kept in the app's own
settings, never in a project), and in Documents the first time.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Optional

ENDING = "_tts.txt"
KEY = "speech_text/folder"         # in the settings, with the windows' places
LONGEST = 80                       # letters in the whole name; a disk allows 255 bytes
_BYTES = 240
_NOT_IN_A_NAME = re.compile(r'[/\\:*?"<>|\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]+')


def file_name(title: str, instead: str = "") -> str:
    """``title`` as a file name macOS, Windows and Linux all take, or
    ``instead`` when nothing of it is left."""
    for words in (title, instead, "text"):
        name = " ".join(_NOT_IN_A_NAME.sub(" ", words or "").split()).strip(". ")
        name = name[:LONGEST - len(ENDING)]
        while len((name + ENDING).encode("utf-8")) > _BYTES:
            name = name[:-1]
        name = name.strip(". ")
        if name:
            break
    return name + ENDING


def part_name(project: Any, chapter: Any) -> str:
    """The open part's title, or the kind's own word and its number."""
    title = str(getattr(chapter, "title", "") or "")
    if file_name(title) != file_name(""):
        return title
    from src.models import project_kind
    number = getattr(chapter, "number", None)
    return project_kind.word(project, "chapter", capital=True) + (f" {number}" if number else "")


def name_for(editor: Any) -> str:
    """The name of the part ``editor`` shows, asked of the Write page it is in."""
    holder = editor
    while holder is not None:
        named = getattr(holder, "get_current_chapter_name", None)
        if callable(named):
            return named() or ""
        holder = holder.parentWidget()
    return ""


def _settings() -> Any:
    from src.ui import ui_kit
    return ui_kit._settings()


def _documents() -> Path:
    from PyQt6.QtCore import QStandardPaths
    return Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation))


def _is_there(folder: Path) -> bool:
    try:
        return folder.is_absolute() and folder.is_dir()
    except (OSError, ValueError):
        return False


def folder() -> Path:
    """Where the save window opens: the folder last saved to, while it is
    there (a drive can be away), else Documents, else the home folder.
    Nothing is made."""
    try:
        kept = _settings().value(KEY)
    except Exception:                            # unreadable: as if there were none
        kept = None
    if isinstance(kept, str) and _is_there(Path(kept)):
        return Path(kept)
    documents = _documents()
    return documents if _is_there(documents) else Path.home()


def saved(path: Path) -> None:
    """A text was saved at ``path``: the next window opens in its folder."""
    try:
        _settings().setValue(KEY, str(Path(path).parent))
    except Exception as e:                       # the file is saved; never in the way
        print(f"[speech text] folder not remembered: {e}")


def ask_where(parent: Any, name: str) -> Optional[Path]:
    """The system's save window, with ``name`` offered; None when cancelled."""
    from PyQt6.QtWidgets import QFileDialog
    path, _chosen = QFileDialog.getSaveFileName(
        parent, "Save the text file", str(folder() / file_name(name)),
        "Text files (*.txt);;All files (*)")
    return Path(path) if path else None

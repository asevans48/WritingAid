"""Voice profiles in V.5's tree (piece V.6).

Each voice group with a profile shows it as its first row ("📝 Diction: …",
the whole description in the tooltip); the writer's own voice, when it has
one, is a row above the groups ("📝 Your voice overall"). The actions are
in the same right-click and Voice groups ▾ menu as everything else:

* **Edit voice profile…** (a group, its profile row, or Your voice
  overall): the writer's own words, kept from then on;
* **Write it with the model** / **Rewrite it with the model…** (one), and
  **Write the voice profiles with the model** (all that are not the
  writer's own words): on a background thread; an edited description is
  replaced only after the writer says yes, and the old text is kept.

Every change can be undone until the view closes. The logic is in
:mod:`src.ai.voice_profiles` (no Qt).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QInputDialog, QMenu, QMessageBox, QTreeWidgetItem

from src.ai import voice_profiles as vp

ROLE = Qt.ItemDataRole.UserRole
YOU_LABEL = "Your voice overall"
EDITED_ASK = ("You edited this description. Replace it with a new one from the model? "
              "Your text is kept in the profiles file, and Undo puts it back.")


def _clip(text: str, n: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def _tip(entry: Dict[str, Any]) -> str:
    lines = [entry.get("text", "")]
    if entry.get("edited"):
        lines.append("In your words (the model never replaces it without asking).")
    elif entry.get("model"):
        lines.append(f"Written by {entry['model']}"
                     + (f" on {entry['made_at'][:10]}" if entry.get("made_at") else "") + ".")
    if entry.get("stale"):
        lines.append("The group's passages have changed since. Rewrite it with the model "
                     "from the right-click, or keep it.")
    lines.append("Used beside your rated examples when rewriting in this voice.")
    return "\n".join(lines)


def _row_text(entry: Dict[str, Any], prefix: str = "📝 ") -> str:
    first = (entry.get("text", "").split("\n") or [""])[0]
    text = prefix + _clip(first, 110)
    if entry.get("edited"):
        text += "  · your words"
    if entry.get("stale"):
        text += "  · passages changed"
    return text


def add_you_row(view) -> None:
    """Your voice overall, above the groups, when it has a profile."""
    entry = vp.load().get(vp.YOU)
    if not entry:
        return
    item = QTreeWidgetItem(view.tree, [f"📝 {YOU_LABEL}: "
                                       + _clip(entry.get("text", "").split("\n")[0], 90),
                                       "", ""])
    item.setData(0, ROLE, ("profile", vp.YOU))
    item.setFirstColumnSpanned(True)
    item.setToolTip(0, _tip(entry))


def add_group_row(item: QTreeWidgetItem, gid: str, profiles: Dict[str, Dict[str, Any]]) -> None:
    """The group's profile as its first row; the group's tooltip gains it."""
    entry = profiles.get(gid)
    if not entry:
        return
    row = QTreeWidgetItem(item, [_row_text(entry), "", ""])
    row.setData(0, ROLE, ("profile", gid))
    row.setFirstColumnSpanned(True)
    row.setToolTip(0, _tip(entry))
    f = row.font(0)
    f.setItalic(True)
    row.setFont(0, f)
    item.setToolTip(0, item.toolTip(0) + "\n\nVoice profile:\n" + entry.get("text", ""))


def _target(sel: List[tuple]) -> Optional[str]:
    keys = [t[1] for t in sel if t[0] in ("group", "profile")]
    return keys[0] if len(set(keys)) == 1 else None


def fill_menu(view, menu: QMenu, sel: List[tuple]) -> None:
    """The profile actions, after the group actions."""
    key = _target(sel)
    profiles = vp.load()
    if key is not None:
        has = key in profiles
        menu.addAction("Edit voice profile…", lambda: edit(view, key))
        menu.addAction("Rewrite it with the model…" if has else "Write it with the model",
                       lambda: write(view, [key]))
    if view._data.get("groups"):
        menu.addAction("Write the voice profiles with the model", lambda: write(view, None))


def edit(view, key: str, text: Optional[str] = None) -> bool:
    """The writer's own words for a profile (``text`` given: no box)."""
    old = vp.get(key)
    if text is None:
        name = YOU_LABEL if key == vp.YOU else view._gname(key)
        text, ok = QInputDialog.getMultiLineText(
            view, "Voice profile",
            f"How “{_clip(name, 40)}” is written (used when rewriting in this voice; "
            "leave it empty to have none):", (old or {}).get("text", ""))
        if not ok:
            return False
    if (text or "").strip() == ((old or {}).get("text") or "").strip():
        return False
    if not vp.set_text(key, text):
        return False
    view._done("edit voice profile", lambda: vp.put_back(key, old))
    return True


def write(view, keys: Optional[List[str]], confirm: Optional[bool] = None, llm=None):
    """Ask the model for profiles (all when ``keys`` is None) on a background
    thread; the tree refreshes when they arrive. Returns the thread."""
    profiles = vp.load()
    edited = [k for k in (keys or []) if (profiles.get(k) or {}).get("edited")]
    overwrite = False
    if edited:
        if confirm is None:
            ans = QMessageBox.question(
                view, "Replace your description?", EDITED_ASK,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel)
            confirm = ans == QMessageBox.StandardButton.Yes
        if not confirm:
            return None
        overwrite = True
    before = {k: (dict(v) if v else None) for k, v in
              ((k, profiles.get(k)) for k in (keys or list(profiles)))}
    view.header.setText((view.summary() + " · " if view.summary() else "")
                        + "writing voice profiles…")

    def done(result):
        made = (result or {}).get("made") or []
        if made:
            view._undo_later = ("write voice profiles",
                                lambda: [vp.put_back(k, before.get(k)) for k in made])
        elif (result or {}).get("model") is False:
            view._profile_note = NO_MODEL
        elif not made and (result or {}).get("failed"):
            view._profile_note = "The model’s answer couldn’t be read; nothing changed."
        try:
            view.named.emit()
        except RuntimeError:                 # the view has closed
            pass
    return vp.start(view.db, done, only=keys, overwrite_edited=overwrite, llm=llm)


NO_MODEL = ("No model is set up to write voice profiles: choose one under Settings ▸ "
            "Per-Task Models ▸ Voice profiling (or Writing & rephrasing).")


def with_note(view, header: str) -> str:
    """The header, with what the last profile run had to say (once)."""
    note = getattr(view, "_profile_note", "")
    view._profile_note = ""
    return f"{header}<br>{note}" if note and header else (note or header)


def take_undo(view) -> None:
    """On refresh: an undo for profiles written in the background."""
    pending = getattr(view, "_undo_later", None)
    if not pending:
        return
    view._undo_later = None
    label, fn = pending
    if fn is not None:
        view._undo.append((label, fn))

"""Settings ▸ Per-Task Models: the **Every task** row (piece L.8).

The first row of "Task → model": the model every task uses unless its own
row says otherwise. Its list is the tasks' list (every model the app
knows, the Hub's saved servers, a server…, Custom…). The setting,
``model_for_every_task``, is written only once the writer has chosen one
(an older app ignores it). Two call lines in ``settings_dialog``: ``add``
after the rows are built, ``keep_unused_out`` when Settings saves.
"""

from __future__ import annotations

from typing import Any, Dict

from src.config.creativeos_config import EVERY_TASK_KEY

LABEL = "Every task"
NONE_WORDS = "(none — each task as below)"
TIP = ("The model every task uses unless its own row below says otherwise. "
       "A task's own choice wins; then this; then General chat / lookup's; "
       "then the app's own model.")
DEFAULT_WORDS = "(default — Every task's model, else the app's)"


def add(dialog: Any, form: Any, cfg: Any) -> Any:
    """Put the row first in ``form`` and first in the dialog's rows, so it
    is saved with them. Returns its combo."""
    from PyQt6.QtWidgets import QComboBox
    from src.ui.per_task_model_picker import attach_custom_handler, populate_task_combo
    rows: Dict[str, Any] = getattr(dialog, "_per_task_states", {})
    combo = QComboBox()
    combo.setObjectName("everyTaskCombo")
    state = populate_task_combo(combo, cfg.get(EVERY_TASK_KEY, "") or "")
    combo.setItemText(0, NONE_WORDS)
    combo.currentIndexChanged.connect(attach_custom_handler(state, dialog, LABEL, rows=rows))
    combo.setToolTip(TIP)
    for other in rows.values():                    # "(default)" now means this row
        other["combo"].setItemText(0, DEFAULT_WORDS)
    form.insertRow(0, LABEL + ":", combo)
    dialog._per_task_states = {EVERY_TASK_KEY: state, **rows}
    return combo


def keep_unused_out(updates: Dict[str, Any], cfg: Any) -> None:
    """No ``model_for_every_task`` in the settings until one is chosen."""
    try:
        present = EVERY_TASK_KEY in (getattr(cfg, "settings", {}) or {})
    except Exception:
        present = False
    if not (updates.get(EVERY_TASK_KEY) or "").strip() and not present:
        updates.pop(EVERY_TASK_KEY, None)

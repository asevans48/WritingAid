"""Settings ▸ Task Routing: one line under a task's row when the model
chosen for it is too small for its most demanding task (piece X.3,
question X (a)).

The line says it in plain words (``request_budget.too_small``) and is shown
only then: nothing is shown for a model with room enough, for a row left on
(default), or for a model whose context is not known. It follows the row's
choice as the writer changes it. One call line in ``settings_dialog``
(``add``, after the rows are built). Nothing is saved.
"""

from __future__ import annotations

from typing import Any, Dict
from src.ui.seen import word_ink

OBJECT = "taskRoomLine"


def words_for(key: str, spec: str) -> str:
    """The line for row ``key`` with ``spec`` chosen ("" for none)."""
    if not (spec or "").strip():
        return ""
    try:
        from src.ai import request_budget
        return request_budget.too_small(key, spec)
    except Exception as e:                                  # never out of Settings
        print(f"[task room] {key}: {e}")
        return ""


def add(dialog: Any, form: Any) -> Dict[str, Any]:
    """A hidden line under each task's row of ``form``; each shown when the
    row's model is too small. Returns the lines by setting key."""
    from PyQt6.QtWidgets import QLabel
    from src.ai.request_budget import LEAST
    from src.ui.per_task_model_picker import read_task_combo_spec
    from src.ui.ui_kit import PALETTE
    lines: Dict[str, Any] = {}
    for key, state in list(getattr(dialog, "_per_task_states", {}).items()):
        if key not in LEAST:
            continue
        combo = state["combo"]
        row, _role = form.getWidgetPosition(combo)
        if row < 0:
            continue
        line = QLabel()
        line.setObjectName(OBJECT)
        line.setWordWrap(True)
        line.setStyleSheet(f"color:{word_ink('warning_ink')};font-size:11px;")
        form.insertRow(row + 1, line)
        lines[key] = line

        def update(_i: int = 0, key: str = key, state: Dict[str, Any] = state,
                   line: Any = line) -> None:
            try:
                from PyQt6 import sip
                if sip.isdeleted(line):
                    return
                words = words_for(key, read_task_combo_spec(state))
                line.setText(words)
                form.setRowVisible(line, bool(words))
            except Exception as e:                          # never out of a slot
                print(f"[task room] {e}")

        combo.currentIndexChanged.connect(update)
        update()
    dialog._task_room_lines = lines
    return lines

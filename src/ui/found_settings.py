"""Settings ▸ Data Collection: *Tune what the app finds from my use*
(piece X.5).

The tick sits under the data-collection ticks, just after phase T's two
(``tuning_settings``, T.1b), off until ticked, with
*Delete what was learned about finding…*, which asks first and deletes the app's log
only, never a project's marks. ``retrieval.marks.on`` is the tick's only
reader.

X.8: under them, **What the app finds: As built · Tuned from my use**
(``retrieval.tune``), and one line saying how many marks there are and
what the check found. *Tuned from my use* can be chosen only when the
check allows it; the check's test-set part runs in the background, in a
process of its own, and only once the rest has passed. The choice is
written only when the writer changes it.
"""

from __future__ import annotations

from typing import Any, Dict

from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QHBoxLayout, QLabel,
                             QPushButton, QWidget)

from src.ai.retrieval import marks
from src.ui.styles import T

ASK_TITLE = "Delete what was learned about finding"
ASK_TEXT = ("Delete the app's note of what each chat reply was given and what you said about "
            "it? What the app learned from it is forgotten and What the app finds goes back to As "
            "built. Your projects' own marks (Not for this, Something missing) are kept.")


def add(dialog: Any, form: Any) -> None:
    """The tick and its Delete button, as rows of the Data Collection form."""
    dialog.tune_found_cb = QCheckBox(marks.TICK)
    dialog.tune_found_cb.setToolTip(f"{marks.TICK}\n\n{marks.TIP}")
    dialog.tune_found_cb.setChecked(marks.on())
    form.addRow(dialog.tune_found_cb)
    row = QWidget()
    h = QHBoxLayout(row)
    h.setContentsMargins(22, 0, 0, 0)
    dialog.forget_found_btn = QPushButton(marks.FORGET)
    dialog.forget_found_btn.setToolTip(f"{marks.FORGET}\n\n{ASK_TEXT}")
    dialog.forget_found_btn.clicked.connect(lambda: forget(dialog))
    h.addWidget(dialog.forget_found_btn)
    dialog.forget_found_note = QLabel("")
    dialog.forget_found_note.setWordWrap(True)
    dialog.forget_found_note.setStyleSheet(f"color: {T['text-soft']};")
    h.addWidget(dialog.forget_found_note, 1)
    form.addRow(row)
    add_tuning(dialog, form)                    # X.8


# ── X.8: What the app finds ────────────────────────────────────────────

FINDS = "What the app finds:"
FINDS_TIP = ("As built: the app finds what it always has; what it would change is only noted, "
             "beside each reply.\nTuned from my use: the order and how much is found follow "
             "what it has learned from your marks. It can be chosen once there are enough marks "
             "and the check shows it does better; it goes back to As built by itself if Not for "
             "this becomes more frequent.")


def add_tuning(dialog: Any, form: Any) -> None:
    """The choice and its one line, as rows of the Data Collection form."""
    from src.ai.retrieval import tune
    combo = QComboBox()
    for key in (tune.AS_BUILT, tune.TUNED):
        combo.addItem(tune.CHOICES[key], key)
    combo.setToolTip(f"{FINDS} {tune.CHOICES[tune.AS_BUILT]} · {tune.CHOICES[tune.TUNED]}"
                     f"\n\n{FINDS_TIP}")
    combo.setCurrentIndex(1 if tune.state() == tune.TUNED else 0)
    dialog.found_tuning_combo = combo
    label = QLabel(FINDS)
    label.setToolTip(combo.toolTip())
    form.addRow(label, combo)
    line = QLabel("")
    line.setWordWrap(True)
    line.setStyleSheet(f"color: {T['text-soft']};")
    dialog.found_tuning_line = line
    form.addRow(line)
    dialog.found_tuning_check = None
    combo.currentIndexChanged.connect(lambda _i: _chosen(dialog))
    refresh(dialog)


def _allow_tuned(dialog: Any, allowed: bool) -> None:
    combo = dialog.found_tuning_combo
    item = combo.model().item(1)
    if item is not None:
        item.setEnabled(bool(allowed) or combo.currentIndex() == 1)


def refresh(dialog: Any, run_testset: bool = True) -> None:
    """The check (the held-out part at once; the test set in the
    background when the rest has passed) and the line under the choice."""
    from src.ai.retrieval import tune
    combo = getattr(dialog, "found_tuning_combo", None)
    if combo is None:
        return
    try:
        lines = marks.read_log()
        c = tune.check(lines)
    except Exception as e:                       # noqa: BLE001
        print(f"[found settings] the check: {e}")
        c = tune.Check(marks=0, why="The check could not be run.")
    dialog.found_tuning_check = c
    current = combo.currentData() or tune.AS_BUILT
    note = tune.note_once()
    text = tune.summary(c, current)
    dialog.found_tuning_line.setText(f"{note} {text}".strip() if note else text)
    _allow_tuned(dialog, c.allowed)
    if (run_testset and current != tune.TUNED and c.marks >= tune.LEAST_MARKS
            and c.replies and c.low > 0):
        dialog.found_tuning_line.setText(text.replace(c.why, "Checking the test set…"))
        _testset_in_background(dialog, lines)


def _testset_in_background(dialog: Any, lines: Any) -> None:
    from src.ai.retrieval import tune
    from src.ui import background
    combo = dialog.found_tuning_combo

    def work():
        return tune.check(lines, testset=tune.testset_by_script)

    def done(c: Any, error: str) -> None:
        try:
            from PyQt6 import sip
            if sip.isdeleted(combo) or sip.isdeleted(dialog.found_tuning_line):
                return
        except Exception:
            return
        if error or c is None:
            return
        dialog.found_tuning_check = c
        dialog.found_tuning_line.setText(tune.summary(c, combo.currentData() or tune.AS_BUILT))
        _allow_tuned(dialog, c.allowed)

    background.run_background(work, done, owner=combo)


def _chosen(dialog: Any) -> None:
    """The writer picked a choice: Tuned stays only when the check allows it."""
    from src.ai.retrieval import tune
    combo = dialog.found_tuning_combo
    c = getattr(dialog, "found_tuning_check", None)
    if combo.currentData() == tune.TUNED and tune.state() != tune.TUNED and \
            not (c is not None and c.allowed):
        combo.blockSignals(True)
        combo.setCurrentIndex(0)
        combo.blockSignals(False)
        why = c.why if c is not None else "The check has not been run."
        dialog.found_tuning_line.setText(f"Tuned from my use cannot be chosen yet. {why}")
        return
    if c is not None:
        dialog.found_tuning_line.setText(tune.summary(c, combo.currentData() or tune.AS_BUILT))


def save_tuning(dialog: Any, updates: Dict[str, Any]) -> None:
    """Written only when the writer changed it (rule 11)."""
    from src.ai.retrieval import tune
    combo = getattr(dialog, "found_tuning_combo", None)
    if combo is None:
        return
    got = combo.currentData() or tune.AS_BUILT
    if got != tune.state():
        updates[tune.SETTING] = got


def save(dialog: Any, updates: Dict[str, Any]) -> None:
    cb = getattr(dialog, "tune_found_cb", None)
    if cb is not None:
        updates[marks.SETTING] = bool(cb.isChecked())
    save_tuning(dialog, updates)                # X.8


def ask(parent: Any) -> bool:
    """Asks before anything is deleted (rule 15). No app: nothing is deleted."""
    if QApplication.instance() is None:
        return False
    from PyQt6.QtWidgets import QMessageBox
    got = QMessageBox.question(parent, ASK_TITLE, ASK_TEXT,
                               QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                               QMessageBox.StandardButton.No)
    return got == QMessageBox.StandardButton.Yes


def forget(dialog: Any) -> bool:
    if not marks.has_log():
        dialog.forget_found_note.setText("Nothing has been learned yet.")
        return False
    if not ask(dialog):
        return False
    ok = marks.forget_log()
    if ok:                                      # X.8: levels 2 and 3 start again, As built
        from src.ai.retrieval import tune
        tune.forget()
        combo = getattr(dialog, "found_tuning_combo", None)
        if combo is not None:
            combo.blockSignals(True)
            combo.setCurrentIndex(0)
            combo.blockSignals(False)
            refresh(dialog, run_testset=False)
    dialog.forget_found_note.setText("Deleted." if ok else "It could not be deleted.")
    return ok

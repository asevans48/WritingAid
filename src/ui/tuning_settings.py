"""Settings ▸ Data Collection: phase T's two ticks (piece T.1b).

Under the data-collection ticks, beside X.5's *Tune what the app finds
from my use*, both off until ticked:

* **Tune the model's settings from my use**, with **Delete what was
  learned about settings…** beside it (asks first; removes the sampling log and the
  files learned from it, nothing else);
* **Ask me about replies in the chat**, greyed while the first is off;
  under it, while the questions are paused, "Paused until 12 January ·
  Ask again" (a link).

``switches`` holds the names and words; this module only lays them out.
A tick is written only when the writer changed it (rule 11).
"""

from __future__ import annotations

from typing import Any, Dict

from PyQt6.QtWidgets import QApplication, QCheckBox, QHBoxLayout, QLabel, QPushButton, QWidget

from src.ai import asking
from src.ai.sampling import switches
from src.ui.styles import T

ASK_TITLE = "Delete what was learned about settings"
ASK_AGAIN = "Ask again"


def add(dialog: Any, form: Any) -> None:
    """The two ticks and their rows, as rows of the Data Collection form."""
    dialog.tune_sampling_cb = QCheckBox(switches.TUNING_TICK)
    dialog.tune_sampling_cb.setToolTip(f"{switches.TUNING_TICK}\n\n{switches.TUNING_TIP}")
    dialog.tune_sampling_cb.setChecked(switches.ticked(switches.TUNING))
    form.addRow(dialog.tune_sampling_cb)

    row = QWidget()
    h = QHBoxLayout(row)
    h.setContentsMargins(22, 0, 0, 0)
    dialog.forget_sampling_btn = QPushButton(switches.FORGET)
    dialog.forget_sampling_btn.setToolTip(f"{switches.FORGET}\n\n{switches.FORGET_TEXT}")
    dialog.forget_sampling_btn.clicked.connect(lambda: forget(dialog))
    h.addWidget(dialog.forget_sampling_btn)
    dialog.forget_sampling_note = QLabel("")
    dialog.forget_sampling_note.setWordWrap(True)
    dialog.forget_sampling_note.setStyleSheet(f"color: {T['text-soft']};")
    h.addWidget(dialog.forget_sampling_note, 1)
    form.addRow(row)

    dialog.reply_questions_cb = QCheckBox(switches.QUESTIONS_TICK)
    dialog.reply_questions_cb.setToolTip(f"{switches.QUESTIONS_TICK}\n\n{switches.QUESTIONS_TIP}")
    dialog.reply_questions_cb.setChecked(switches.ticked(switches.QUESTIONS))
    q_row = QWidget()
    qh = QHBoxLayout(q_row)
    qh.setContentsMargins(22, 0, 0, 0)
    qh.addWidget(dialog.reply_questions_cb)
    form.addRow(q_row)

    dialog.reply_paused_line = QLabel("")
    dialog.reply_paused_line.setWordWrap(True)
    dialog.reply_paused_line.setStyleSheet(f"color: {T['text-soft']}; padding-left: 44px;")
    dialog.reply_paused_line.linkActivated.connect(lambda _href: ask_again(dialog))
    form.addRow(dialog.reply_paused_line)

    dialog.tune_sampling_cb.toggled.connect(lambda _on: _grey(dialog))
    _grey(dialog)
    paused(dialog)


def _grey(dialog: Any) -> None:
    dialog.reply_questions_cb.setEnabled(dialog.tune_sampling_cb.isChecked())


def paused(dialog: Any) -> None:
    """The line under the second tick: shown only while paused."""
    words = asking.paused_words()
    line = dialog.reply_paused_line
    if words:
        line.setText(f"{words} · <a href='ask-again'>{ASK_AGAIN}</a>")
        line.setToolTip(f"{ASK_AGAIN}\n\nQuestions about replies stopped after three in a row "
                        "went unanswered. Ask again lets the chat ask now and then once more.")
    else:
        line.setText("")
        line.setToolTip("")
    line.setVisible(bool(words))


def ask_again(dialog: Any) -> None:
    asking.ask_again()
    paused(dialog)


def save(dialog: Any, updates: Dict[str, Any]) -> None:
    cb = getattr(dialog, "tune_sampling_cb", None)
    if cb is None:
        return
    switches.changed(updates, cb.isChecked(), dialog.reply_questions_cb.isChecked())


def ask(parent: Any) -> bool:
    """Asks before anything is deleted (rule 15). No app: nothing is deleted."""
    if QApplication.instance() is None:
        return False
    from PyQt6.QtWidgets import QMessageBox
    got = QMessageBox.question(parent, ASK_TITLE, switches.FORGET_TEXT,
                               QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                               QMessageBox.StandardButton.No)
    return got == QMessageBox.StandardButton.Yes


def forget(dialog: Any) -> bool:
    if not switches.has_learned():
        dialog.forget_sampling_note.setText("Nothing has been learned yet.")
        return False
    if not ask(dialog):
        return False
    ok = switches.forget()
    dialog.forget_sampling_note.setText("Deleted." if ok else "It could not be deleted.")
    return ok

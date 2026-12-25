""""A server…" in a task's model picker (piece V.6).

Settings ▸ Task Routing (and the CreativeOS settings' Per-Task Models)
offer one more choice in every task's list: **A server…**. It asks for
the server's address and model name, and a key only if the server wants
one; **Test** lists the models the server offers (``/v1/models``) or says
why it could not be reached, and fills the model list. OK puts the
server in the task's row; the row is saved with Settings as before.

The key is kept the way the cloud keys are, in the settings file, by the
server's address (``task_server.remember_key``), when OK is pressed.

**Also use for:** (L.1) below Test, a tick per task (the task being set is
ticked and greyed) and **Every task**. OK puts the same server in each
ticked task, after one question naming the tasks whose present model it
replaces; No leaves the box open and writes nothing. Nothing is written
for an unticked task. The key stays under its address (one key per
address, K.1).

**Since L.2:** Test finds which route the address speaks (completions, or
the box's own /tasks), lists the models and asks the chosen one a short
question, a short piece of writing and a 1,000-word reading, then says in
plain words how fast it writes and reads, its context size when the
server reports one, and whether it thinks first. A server that wants a
key says so and the cursor goes to Key. **Models on this server** lists
each model with its setup under the chosen row (thinking, prompt size,
time limit, tries, waits, how much longer each try, the speeds), kept in
``task_server_profiles`` (``server_profiles``) only after a Test or a
change; **One question at a time** (ticked to start). Opened by a task
whose server refused its key, the box is headed "The server at … wants a
key" with the cursor in Key. The contents scroll at 1024 × 600; OK stays
below them.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from typing import Callable, List, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGridLayout, QHBoxLayout,
    QInputDialog, QLabel, QLineEdit, QListWidget, QMessageBox, QPushButton, QSpinBox,
    QVBoxLayout, QWidget,
)

from src.ui import ui_kit

INTRO = ("Any OpenAI-compatible server (llama.cpp, vLLM, Ollama, LM Studio and others), "
         "or a box with its own /tasks route. "
         "Only this task uses it; the app-wide server under Model Configuration stays "
         "as it is. If the server doesn’t answer, the task’s usual model stands in and "
         "you are told once.")


class TaskServerDialog(QDialog):
    """Address, model name, optional key, and a Test link."""

    def __init__(self, task_label: str = "", spec: str = "",
                 parent: Optional[QWidget] = None, task_key: str = "",
                 current: Optional[Dict[str, str]] = None,
                 confirm: Optional[Callable[[str], bool]] = None,
                 wants_key: str = "",
                 confirm_remove: Optional[Callable[[str], bool]] = None):
        super().__init__(parent)
        self.wants_key = wants_key                # opened because this server wants a key
        self.confirm_remove = confirm_remove or self._ask_remove
        self.task_key = task_key or task_key_for(task_label)
        self.current = dict(current or {})      # every task's present spec
        self.confirm = confirm or self._ask
        from src.ai import task_server
        from src.config.creativeos_config import parse_task_model_spec
        self.setWindowTitle(f"A server for {task_label}" if task_label else "A server")
        current = parse_task_model_spec(spec or "")
        if current.get("kind") != "server":
            current = {"url": "", "model": ""}
        lay = QVBoxLayout(self)
        m = ui_kit.DIALOG_MARGIN
        lay.setContentsMargins(m, m, m, m)
        lay.setSpacing(ui_kit.GAP)
        if wants_key:
            self.key_head = QLabel(f"The server at {host_of(wants_key)} wants a key")
            self.key_head.setWordWrap(True)
            self.key_head.setStyleSheet(ui_kit.text_style("", 13, bold=True))
            lay.addWidget(self.key_head)
        intro = QLabel(INTRO)
        intro.setWordWrap(True)
        intro.setStyleSheet(ui_kit.text_style("ink_soft", 11))
        lay.addWidget(intro)

        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.url = QLineEdit(current.get("url", ""))
        self.url.setPlaceholderText("e.g. 192.168.1.50:8080")
        form.addRow("Address:", self.url)
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.setCurrentText(current.get("model", ""))
        self.model.lineEdit().setPlaceholderText("blank = the server’s default")
        self.model.setMinimumContentsLength(12)
        self.model.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        form.addRow("Model name:", self.model)
        self.key = QLineEdit(task_server.key_for(current.get("url", ""))
                             if current.get("url") else "")
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setPlaceholderText("optional, only if the server asks for one")
        form.addRow("Key:", self.key)
        lay.addLayout(form)

        self.test_link = QLabel("<a href='test'>Test</a> (finds what the server can do: "
                                "its models, speed and context size)")
        self.test_link.setTextFormat(Qt.TextFormat.RichText)
        self.test_link.setWordWrap(True)
        self.test_link.linkActivated.connect(lambda _l: self.test())
        lay.addWidget(self.test_link)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.status.setStyleSheet(ui_kit.text_style("ink_soft", 11))
        lay.addWidget(self.status)
        self._build_models(lay)
        self._build_also(lay)
        if wants_key:                         # asked for a key: the rest stays as it is
            self._also_head.hide()
            for box in list(self.ticks.values()) + [self.every]:
                box.hide()
        lay.addStretch(1)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                        | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self._ok)
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)
        self._task = None
        ui_kit.fit_to_screen(self, 560, 780, min_width=320, min_height=280)
        ui_kit.scroll_dialog(self, 560, 780)
        self._load_profile(current.get("url", ""))
        self.url.editingFinished.connect(lambda: self._load_profile(self.url.text()))
        if wants_key:
            self.key.setPlaceholderText("the server’s key")
            self.key.setFocus()

    # ── Models on this server (L.2) ──────────────────────────────────

    def _build_models(self, lay) -> None:
        from src.ai import server_profiles
        self._profile: Dict[str, Any] = {}
        self._setups: Dict[str, Dict[str, Any]] = {}
        self._dirty = False
        self._showing = ""
        head = QLabel("Models on this server:")
        head.setStyleSheet(ui_kit.text_style("ink_soft", 11))
        lay.addWidget(head)
        self.models = QListWidget()
        self.models.setMaximumHeight(120)
        self.models.currentTextChanged.connect(self._show_setup)
        lay.addWidget(self.models)
        self.no_models = QLabel("None yet: Test fills this list, or ＋ Add a model.")
        self.no_models.setWordWrap(True)
        self.no_models.setStyleSheet(ui_kit.text_style("ink_soft", 11))
        lay.addWidget(self.no_models)
        row = QHBoxLayout()
        row.setSpacing(ui_kit.GAP)
        self.add_btn = QPushButton("＋ Add a model")
        self.add_btn.setToolTip("Add a model: a name the server answers to (fast, critic…)")
        self.add_btn.clicked.connect(lambda: self.add_model())
        self.remove_btn = QPushButton("Remove")
        self.remove_btn.setToolTip("Remove: forget this model's setup (asks first)")
        self.remove_btn.clicked.connect(lambda: self.remove_model())
        for b in (self.add_btn, self.remove_btn):
            ui_kit.plain(b)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)

        self.setup = QWidget()
        form = QFormLayout(self.setup)
        form.setContentsMargins(ui_kit.GAP * 2, 0, 0, 0)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.thinking_off = QCheckBox("Thinking can be turned off")
        self.thinking_off.setToolTip("Thinking can be turned off: a short question is asked "
                                     "with thinking off (Test finds whether the server "
                                     "allows it)")
        self.always_off = QCheckBox("Always off (long reads too)")
        self.always_off.setToolTip("Always off: long reads are asked with thinking off as "
                                   "well")
        think = QWidget()
        tl = QVBoxLayout(think)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(0)
        tl.addWidget(self.thinking_off)
        tl.addWidget(self.always_off)
        form.addRow("Thinking:", think)
        self.prompt_size = QComboBox()
        for value, words in zip(server_profiles.PROMPT_SIZES,
                                ("Automatic", "Compact", "Standard", "Large")):
            self.prompt_size.addItem(words, value)
        self.prompt_size.setToolTip("Prompt size: how much the model is given to read. "
                                    "Automatic goes by the model's name or its context size; "
                                    "a larger size adds lines to an answer, never a screen")
        self.size_hint = QLabel("")                # L.3: what Automatic could not find
        self.size_hint.setWordWrap(True)
        self.size_hint.setStyleSheet(ui_kit.text_style("ink_soft", 11))
        self.size_hint.hide()
        sized = QWidget()
        sl = QVBoxLayout(sized)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(0)
        sl.addWidget(self.prompt_size)
        sl.addWidget(self.size_hint)
        form.addRow("Prompt size:", sized)
        self.context = QSpinBox()                  # L.7: the budget's figure
        self.context.setRange(0, 4_000_000)
        self.context.setSingleStep(1024)
        self.context.setGroupSeparatorShown(True)
        self.context.setSpecialValueText("Not reported")
        self.context.setSuffix(" tokens")
        self.context.setToolTip("Context: how much the model can read at once, in tokens. "
                                "Every request is fitted to it; leave it as reported, or type "
                                "the figure the server was started with")
        self.context_hint = QLabel("")
        self.context_hint.setWordWrap(True)
        self.context_hint.setStyleSheet(ui_kit.text_style("ink_soft", 11))
        self.context_hint.hide()
        ctx_box = QWidget()
        cl = QVBoxLayout(ctx_box)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)
        cl.addWidget(self.context)
        cl.addWidget(self.context_hint)
        form.addRow("Context:", ctx_box)
        self.time_limit = QSpinBox()
        self.time_limit.setRange(0, 240)
        self.time_limit.setSpecialValueText("Automatic")
        self.time_limit.setSuffix(" min")
        self.time_limit.setToolTip("Time limit: Automatic follows the size of the question "
                                   "and the measured speed (never under 2 minutes); or a "
                                   "fixed number of minutes")
        form.addRow("Time limit:", self.time_limit)
        self.tries = QSpinBox()
        self.tries.setRange(1, 6)
        self.tries.setToolTip("Tries: how many times a question is asked before the "
                              "stand-in answers (a time-out, a dropped connection or a busy "
                              "server is asked again)")
        form.addRow("Tries:", self.tries)
        waits = QWidget()
        wl = QHBoxLayout(waits)
        wl.setContentsMargins(0, 0, 0, 0)
        wl.setSpacing(ui_kit.GAP)
        self.wait1, self.wait2 = QSpinBox(), QSpinBox()
        for box in (self.wait1, self.wait2):
            box.setRange(0, 600)
            box.setSuffix(" s")
        wl.addWidget(self.wait1)
        wl.addWidget(QLabel("then"))
        wl.addWidget(self.wait2)
        wl.addStretch(1)
        form.addRow("Wait between tries:", waits)
        self.grow = QComboBox()
        for words, value in (("Half as long again", 1.5), ("Twice as long", 2.0),
                             ("The same", 1.0)):
            self.grow.addItem(words, value)
        self.grow.setToolTip("Longer each try: the time limit grows on a try that follows a "
                             "time-out, and only then")
        form.addRow("Longer each try:", self.grow)
        self.speed = QLabel("")
        self.speed.setWordWrap(True)
        self.speed.setStyleSheet(ui_kit.text_style("ink_soft", 11))
        form.addRow("Speed:", self.speed)
        from src.ui import tuned_row                # T.5: Settings while it writes, Fixed · Tuned
        self.tuned_row = tuned_row.TunedRow(self)
        form.addRow(tuned_row.LABEL, self.tuned_row)
        lay.addWidget(self.setup)
        for w in (self.thinking_off, self.always_off):
            w.toggled.connect(self._setup_changed)
        for w in (self.prompt_size, self.grow):
            w.currentIndexChanged.connect(self._setup_changed)
        self.prompt_size.currentIndexChanged.connect(lambda _i: self._say_automatic())
        for w in (self.time_limit, self.tries, self.wait1, self.wait2, self.context):
            w.valueChanged.connect(self._setup_changed)

        self.one_at_a_time = QCheckBox("One question at a time")
        self.one_at_a_time.setChecked(True)
        self.one_at_a_time.setToolTip("One question at a time: a second question waits for "
                                      "the first (a large model answers one question well "
                                      "and two badly). Untick only if Test found the server "
                                      "takes several at once.")
        self.one_at_a_time.toggled.connect(self._one_changed)
        lay.addWidget(self.one_at_a_time)
        self.setup.hide()
        self._sync_empty()

    def _sync_empty(self) -> None:
        """An empty list gives its room back (one faint line in its place)."""
        empty = self.models.count() == 0
        self.models.setVisible(not empty)
        self.no_models.setVisible(empty)
        self.remove_btn.setEnabled(not empty)

    def _load_profile(self, url: str) -> None:
        """Show what the app knows of the server at ``url``."""
        from src.ai import server_profiles
        url = (url or "").strip()
        prof = server_profiles.get(url) if url else {}
        self._profile = prof
        self._setups = {n: dict(v) for n, v in (prof.get("models") or {}).items()}
        self._fill_models(server_profiles.models_of(url) if url else [])
        self.one_at_a_time.blockSignals(True)
        self.one_at_a_time.setChecked(bool(prof.get("one_at_a_time", True)))
        self.one_at_a_time.blockSignals(False)
        if url and not self.status.text():
            self.status.setText(f"This server {server_profiles.last_answered(url)}.")

    def _fill_models(self, names: List[str]) -> None:
        chosen = self.model.currentText().strip()
        self.models.blockSignals(True)
        self.models.clear()
        for name in names:
            self.models.addItem(name)
        self.models.blockSignals(False)
        pick = chosen if chosen in names else ""
        self._sync_empty()
        if pick:
            self.models.setCurrentRow(names.index(pick))
        self._show_setup(pick)

    def _setup_for(self, name: str) -> Dict[str, Any]:
        from src.ai import server_profiles
        out = dict(server_profiles.MODEL_DEFAULTS)
        out.update(self._setups.get(name) or {})
        return out

    def _show_setup(self, name: str) -> None:
        self._showing = ""
        if not name:
            self.setup.hide()
            return
        s = self._setup_for(name)
        widgets = (self.thinking_off, self.always_off, self.prompt_size, self.time_limit,
                   self.tries, self.wait1, self.wait2, self.grow, self.context)
        for w in widgets:
            w.blockSignals(True)
        self.thinking_off.setChecked(bool(s.get("thinking_off")))
        self.always_off.setChecked(bool(s.get("always_off")))
        self.always_off.setEnabled(bool(s.get("thinking_off")))
        i = self.prompt_size.findData(s.get("prompt_size") or "auto")
        self.prompt_size.setCurrentIndex(max(0, i))
        self.time_limit.setValue(int(s.get("time_limit_min") or 0))
        self.tries.setValue(int(s.get("tries") or 1))
        waits = list(s.get("waits") or [0])
        self.wait1.setValue(int(waits[0]))
        self.wait2.setValue(int(waits[1] if len(waits) > 1 else waits[0]))
        i = self.grow.findData(float(s.get("grow") or 1.0))
        self.grow.setCurrentIndex(i if i >= 0 else 0)
        self._show_context(s)
        for w in widgets:
            w.blockSignals(False)
        self.speed.setText(speed_words(s))
        from src.ai.sampling import model_setup     # T.5: the model's row
        self.tuned_row.show_model("box", name, model_setup.server_key(self.url.text().strip(), name))
        self._showing = name
        self._say_automatic()
        self.setup.show()
        if self.model.currentText().strip() != name and not self.wants_key:
            self.model.setCurrentText(name)

    def _show_context(self, s: Dict[str, Any]) -> None:
        """Context: the writer's figure, else what Test found; a faint line
        when it was lowered after a "too long" (L.7)."""
        reported = int(self._profile.get("context") or 0)
        self.context.setSpecialValueText(f"As reported: {reported:,}" if reported
                                         else "Not reported")
        self.context.setValue(int(s.get("context") or 0))
        found = int(s.get("context_found") or 0)
        self.context_hint.setText(context_words(found))
        self.context_hint.setVisible(bool(found))

    def _say_automatic(self) -> None:
        """Automatic says what it found ("Automatic: large, from 120b"); when
        the name gives no size, a line says to choose (L.3)."""
        name = self._showing
        if not name:
            return
        size, why = automatic_words(name, self._profile.get("context"))
        self.prompt_size.setItemText(0, f"Automatic: {size}"
                                        + (f", {why}" if why.startswith("from") else ""))
        none = not why.startswith("from")
        self.size_hint.setText("The name gives no size. Choose Large for a large model."
                               if none else "")
        self.size_hint.setVisible(none and (self.prompt_size.currentData() or "auto") == "auto")

    def _setup_changed(self, *_a) -> None:
        name = self._showing
        if not name:
            return
        self.always_off.setEnabled(self.thinking_off.isChecked())
        s = dict(self._setups.get(name) or {})
        s.update(thinking_off=self.thinking_off.isChecked(),
                 always_off=self.always_off.isChecked() and self.thinking_off.isChecked(),
                 prompt_size=self.prompt_size.currentData() or "auto",
                 time_limit_min=int(self.time_limit.value()),
                 tries=int(self.tries.value()),
                 waits=[int(self.wait1.value()), int(self.wait2.value())],
                 grow=float(self.grow.currentData() or 1.0))
        typed = int(self.context.value())
        if typed != int(s.get("context") or 0):
            s["context"] = typed
            s.pop("context_found", None)             # the writer's figure is used from now
            self.context_hint.hide()
        self._setups[name] = s
        self._dirty = True

    def _one_changed(self, _on: bool) -> None:
        self._dirty = True

    def add_model(self, name: Optional[str] = None) -> str:
        """＋ Add a model: the name typed in Model name when it is not listed
        yet, else asked for."""
        if name is None:
            typed = self.model.currentText().strip()
            names = [self.models.item(i).text() for i in range(self.models.count())]
            if typed and typed not in names:
                name = typed
            else:
                name, ok = QInputDialog.getText(self, "Add a model",
                                                "The model's name, as the server knows it:")
                if not ok:
                    return ""
        name = (name or "").strip()
        if not name:
            return ""
        names = [self.models.item(i).text() for i in range(self.models.count())]
        if name not in names:
            self.models.addItem(name)
            self._setups.setdefault(name, {})
            self._dirty = True
            self._sync_empty()
        self.models.setCurrentRow([self.models.item(i).text()
                                   for i in range(self.models.count())].index(name))
        return name

    def _ask_remove(self, name: str) -> bool:
        return ui_kit.confirm_delete(self, "model's setup", name, verb="Remove",
                                     detail="The server keeps the model; the app forgets "
                                            "its setup here.")

    def remove_model(self) -> bool:
        """Remove: asks first, then forgets the chosen model's setup."""
        item = self.models.currentItem()
        if item is None:
            return False
        name = item.text()
        if not self.confirm_remove(name):
            return False
        self.models.takeItem(self.models.row(item))
        self._setups.pop(name, None)
        listed = [n for n in (self._profile.get("listed") or []) if n != name]
        self._profile["listed"] = listed
        self._dirty = True
        self._sync_empty()
        self._show_setup(self.models.currentItem().text() if self.models.currentItem()
                         else "")
        return True

    def profile(self) -> Dict[str, Any]:
        """The server's profile as the box shows it."""
        prof = dict(self._profile)
        names = [self.models.item(i).text() for i in range(self.models.count())]
        prof["models"] = {n: self._setups.get(n) or {} for n in names}
        prof["listed"] = [n for n in (prof.get("listed") or []) if n in names]
        prof["one_at_a_time"] = self.one_at_a_time.isChecked()
        return prof

    # ── Also use for (L.1) ───────────────────────────────────────────

    def _build_also(self, lay) -> None:
        from src.config.creativeos_config import TASK_MODEL_KEYS, TASK_MODEL_LABELS
        head = QLabel("Also use for:")
        self._also_head = head
        head.setStyleSheet(ui_kit.text_style("ink_soft", 11))
        lay.addWidget(head)
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(ui_kit.GAP * 2)
        grid.setVerticalSpacing(2)
        self.ticks: Dict[str, QCheckBox] = {}
        for i, key in enumerate(TASK_MODEL_KEYS):         # two columns: fits 1024 × 600
            box = QCheckBox(TASK_MODEL_LABELS.get(key, key).replace("&", "&&"))
            if key == self.task_key:
                box.setChecked(True)
                box.setEnabled(False)
                box.setToolTip("The task you are setting.")
            box.toggled.connect(self._sync_every)
            grid.addWidget(box, i // 2, i % 2)
            self.ticks[key] = box
        n = len(TASK_MODEL_KEYS)
        self.every = QCheckBox("Every task")
        self.every.setToolTip("Tick every task above: each uses this server.")
        self.every.toggled.connect(self._tick_every)
        grid.addWidget(self.every, n // 2, n % 2)
        lay.addLayout(grid)

    def _tick_every(self, on: bool) -> None:
        for key, box in self.ticks.items():
            if box.isEnabled():
                box.blockSignals(True)
                box.setChecked(on)
                box.blockSignals(False)

    def _sync_every(self, _on: bool = False) -> None:
        every = all(box.isChecked() for box in self.ticks.values())
        self.every.blockSignals(True)
        self.every.setChecked(every)
        self.every.blockSignals(False)

    def also(self) -> List[str]:
        """The other tasks ticked (not the one being set)."""
        return [k for k, box in self.ticks.items() if box.isChecked() and k != self.task_key]

    def replaced(self) -> List[Tuple[str, str]]:
        """[(task label, present model's name)] for each ticked task whose
        present model the server would replace."""
        from src.ai import task_model
        from src.config.creativeos_config import TASK_MODEL_LABELS
        new = self.spec()
        out = []
        for key in self.also():
            now = (self.current.get(key) or "").strip()
            if now and now != new:
                out.append((TASK_MODEL_LABELS.get(key, key), task_model.spec_name(now)))
        return out

    def _ask(self, text: str) -> bool:
        reply = QMessageBox.question(self, "Use the server instead?", text,
                                     QMessageBox.StandardButton.Yes
                                     | QMessageBox.StandardButton.No,
                                     QMessageBox.StandardButton.No)
        return reply == QMessageBox.StandardButton.Yes

    # ── Test ─────────────────────────────────────────────────────────

    def test(self, run=None) -> None:
        """List the server's models in the background (``run`` replaces the
        background runner in tests)."""
        from src.ai import task_server
        url, key = self.url.text().strip(), self.key.text().strip()
        if not url:
            self.show_result({"ok": False, "message": "Enter the server’s address first.",
                              "models": []})
            return
        self.status.setText("Asking the server what it can do… (a few short questions, one "
                            "at a time)")
        model = self.model.currentText().strip()
        work = lambda: task_server.examine(url, key, model)          # noqa: E731
        if run is not None:
            self.show_result(run(work))
            return
        from src.ui.background import run_background

        def done(result, error):
            self.show_result(result or {"ok": False, "message": error or "No answer.",
                                        "models": []})
        self._task = run_background(work, done, owner=self, label="task-server-test")

    def show_result(self, result: Dict[str, Any]) -> None:
        try:
            from PyQt6 import sip
            if sip.isdeleted(self):
                return
        except Exception:
            pass
        ok = bool(result.get("ok"))
        self.status.setStyleSheet(ui_kit.text_style("success_ink" if ok else "error_ink", 11, grey=True))
        self.status.setText(("✓ " if ok else "✗ ") + str(result.get("message") or ""))
        models = list(result.get("models") or [])
        if models:
            current = self.model.currentText().strip()
            self.model.clear()
            self.model.addItems(models)
            self.model.setCurrentText(current or models[0])
        if result.get("wants_key"):               # "This server wants a key": the cursor to Key
            self.key.setFocus()
            self.key.selectAll()
        prof = result.get("profile")
        if ok and isinstance(prof, dict) and prof:
            self._profile = dict(prof)
            for name, setup in (prof.get("models") or {}).items():
                self._setups[name] = dict(setup or {})
            from src.ai import server_profiles
            names = list(prof.get("listed") or [])
            for name in list(self._setups) + server_profiles.models_of(self.url.text()):
                if name and name not in names:
                    names.append(name)
            self._fill_models(names)

    # ── OK ───────────────────────────────────────────────────────────

    def spec(self) -> str:
        from src.ai import task_server
        url = self.url.text().strip()
        return task_server.spec_for(url, self.model.currentText().strip()) if url else ""

    def _ok(self) -> None:
        from src.ai import task_server
        if not self.url.text().strip():
            self.status.setStyleSheet(ui_kit.text_style("error_ink", 11, grey=True))
            self.status.setText("✗ Enter the server’s address, or Cancel.")
            return
        replaced = self.replaced()
        if replaced and not self.confirm(question(replaced)):
            return                             # "No": nothing written, the box stays
        task_server.remember_key(self.url.text().strip(), self.key.text().strip())
        if self._dirty:                        # L.2: the models' setup, only when changed
            from src.ai import server_profiles
            server_profiles.save(self.url.text().strip(), self.profile())
        self.tuned_row.save()                  # T.5: Settings while it writes, only when changed
        from src.ai import task_model
        task_model.forget()                    # a fresh try, rebuilt with the new details
        self.accept()


def automatic_words(name: str, context: Any = None) -> Tuple[str, str]:
    """(size, why) for a model set to Automatic (``model_profile``)."""
    from src.ai import model_profile
    return model_profile.automatic(name, context)


def context_words(found: int) -> str:
    """The line under Context when a server said a request was too long."""
    if not found:
        return ""
    return (f"Lowered to {found:,} after the server said a request was too long. "
            "Type a figure to use your own.")


def host_of(url: str) -> str:
    """"10.0.0.50" for "http://10.0.0.50:4000/v1"."""
    from urllib.parse import urlsplit
    from src.ai import task_server
    try:
        return urlsplit(task_server.address(url)).hostname or url
    except Exception:
        return url


def speed_words(setup: Dict[str, Any]) -> str:
    """"about 22 words a second written, 300 read" from Test; shown, not
    typed."""
    from src.ai.task_server import _words_a_second
    write = _words_a_second(setup.get("write_tps"))
    read = _words_a_second(setup.get("read_tps"))
    if not write:
        return "not measured yet: Test measures it"
    return f"about {write} words a second written" + (f", {read} read" if read else "")


def task_key_for(task_label: str) -> str:
    """``model_for_plot`` for "Plot / outline generation" ("" if unknown)."""
    from src.config.creativeos_config import TASK_MODEL_LABELS
    label = (task_label or "").strip()
    return next((k for k, v in TASK_MODEL_LABELS.items() if v == label), "")


def question(replaced: List[Tuple[str, str]]) -> str:
    """"Plot / outline generation uses Cydonia 24B now. Use the server
    instead?" (one sentence per task it replaces)."""
    said = " ".join(f"{label} uses {name or 'another model'} now." for label, name in replaced)
    return said + (" Use the server instead?" if len(replaced) == 1
                   else " Use the server for them instead?")


def ask_for_key(address: str, parent: Optional[QWidget]) -> Optional["TaskServerDialog"]:
    """A task's server refused its key (or has none): the A server… box,
    headed "The server at 10.0.0.50 wants a key", the cursor in Key. Opened
    without blocking; OK keeps the key (and the next question goes to the
    server). The task shown is the first whose setting names the server."""
    from src.ai import task_server
    from src.config.creativeos_config import (
        TASK_MODEL_KEYS, TASK_MODEL_LABELS, get_creativeos_config, parse_task_model_spec,
    )
    at = task_server.address(address)
    label, spec = "", task_server.spec_for(at, "")
    try:
        cfg = get_creativeos_config()
        for key in TASK_MODEL_KEYS:
            got = cfg.get(key, "") or ""
            parsed = parse_task_model_spec(got)
            if parsed.get("kind") == "server" and task_server.address(parsed.get("url", "")) == at:
                label, spec = TASK_MODEL_LABELS.get(key, ""), got
                break
    except Exception:
        pass
    dlg = TaskServerDialog(label, spec, parent, wants_key=at)
    dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
    dlg.open()
    return dlg


def ask_for_server_and_tasks(task_label: str, spec: str, parent: Optional[QWidget],
                             current: Optional[Dict[str, str]] = None
                             ) -> Optional[Tuple[str, List[str]]]:
    """Open the box; ``(spec, the other tasks ticked)`` on OK, None on Cancel."""
    dlg = TaskServerDialog(task_label, spec, parent, current=current)
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return None
    return dlg.spec(), dlg.also()

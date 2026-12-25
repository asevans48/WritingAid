"""The per-model row, "Settings while it writes: Fixed · Tuned" (piece T.5).

One row in **A server… ▸ Models on this server** (``task_server_dialog``)
and one in a model's setup on Settings ▸ Models (``local_models_page``);
rule 2, no new page (question T (c)). Under the two choices, a line for
each task the gate measured for that model: whether it is in shadow or
tuned, with **Turn on** or **Back to shadow** as a link, and its last
figures (answers, the Good share against today's); or "Nothing measured
yet" (then greyed at Fixed). Greyed, with a tooltip, while *Tune the
model's settings from my use* is unticked.

The writer's choices are kept in the row until the box's own OK or Save
(:meth:`TunedRow.save`), and written only when changed
(``model_setup.save``: the model's entry beside its tier and limits).

:func:`say_pending` puts what the controller says once (a refit due,
back to shadow) on the status bar, with no box (``notify.notice``).

Radio buttons and text links: no button is added to any screen.
"""

from __future__ import annotations

import html
from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QRadioButton, QVBoxLayout, QWidget

LABEL = "Settings while it writes:"
FIXED = "Fixed"
TUNED = "Tuned"
FIXED_TIP = ("Fixed: this model always writes with each task's own settings, whatever the "
             "app has learned.")
TUNED_TIP = ("Tuned: where a task was measured better with settings chosen per reply, the app "
             "may choose them for this model (each task starts in shadow: it only notes what "
             "it would choose until you turn it on).")
OFF_TIP = ("Settings while it writes: needs Tune the model's settings from my use "
           "(Settings ▸ Data Collection).")
NOTHING = "Nothing measured yet"
TURN_ON = "Turn on"
TURN_ON_TIP = ("Turn on: let the app choose this task's settings for this model. It goes back "
               "to shadow by itself if it does worse.")
TO_SHADOW = "Back to shadow"
TO_SHADOW_TIP = ("Back to shadow: write with today's settings again, and only note what it "
                 "would choose.")
SCHEME = "tuned:"


def _task_words(task: str) -> str:
    from src.ai.sampling import controller
    w = controller.TASK_WORDS.get(task, task)
    return w[:1].upper() + w[1:]


def _pct(x: Optional[float]) -> str:
    return f"{round(100 * x)}%" if isinstance(x, (int, float)) else "–"


def task_line(task: str, mode: str, figures: Dict[str, Any], back: str = "") -> str:
    """One task's words, plain text (the links are added by the row)."""
    bits = [f"{_task_words(task)}: " + ("tuned" if mode == "on" else "in shadow")]
    if figures:
        if mode == "on" and figures.get("answers_on"):
            bits.append(f"{figures['answers_on']} answers, Good {_pct(figures.get('good_on'))} "
                        f"against {_pct(figures.get('good_today'))} at today's")
        elif figures.get("answers_today"):
            bits.append(f"{figures['answers_today']} answers, Good "
                        f"{_pct(figures.get('good_today'))}")
        else:
            bits.append(f"{figures.get('episodes', 0)} replies noted, no answers yet")
    if back and mode != "on":
        bits.append(f"sent back {back}: it was doing worse")
    return " · ".join(bits)


class TunedRow(QWidget):
    """The row for one model: ``engine`` ("box" or "mlx"), its name as the
    gate knows it, and its setup key."""

    def __init__(self, parent: Optional[QWidget] = None,
                 changed: Optional[Callable[[], None]] = None):
        super().__init__(parent)
        self.setObjectName("tunedRow")
        self._changed = changed
        self.engine: Optional[str] = None
        self.model = ""
        self.key = ""
        self.pending: Dict[str, Dict[str, Any]] = {}      # key → {"fixed", "on", "back"}
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        self.fixed = QRadioButton(FIXED)
        self.fixed.setToolTip(FIXED_TIP)
        self.tuned = QRadioButton(TUNED)
        self.tuned.setToolTip(TUNED_TIP)
        self.group = QButtonGroup(self)
        self.group.addButton(self.fixed)
        self.group.addButton(self.tuned)
        top.addWidget(self.fixed)
        top.addWidget(self.tuned)
        top.addStretch(1)
        lay.addLayout(top)
        self.line = QLabel("")
        self.line.setWordWrap(True)
        self.line.setTextFormat(Qt.TextFormat.RichText)
        self.line.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse)
        self.line.linkActivated.connect(self.on_link)
        lay.addWidget(self.line)
        self.fixed.toggled.connect(self._picked)
        self._filling = False

    # ── what it shows ──

    def _setup(self) -> Dict[str, Any]:
        from src.ai.sampling import model_setup
        s = dict(model_setup.stored(self.key))
        mine = self.pending.get(self.key) or {}
        if "fixed" in mine:
            s[model_setup.FIELD] = model_setup.FIXED if mine["fixed"] else None
        if "on" in mine:
            s[model_setup.ON_FIELD] = list(mine["on"])
        if "back" in mine:
            s[model_setup.BACK_FIELD] = dict(mine["back"])
        return s

    def show_model(self, engine: Optional[str], model: str, key: str) -> None:
        self.engine, self.model, self.key = engine, model or "", key or ""
        self.refresh()

    def entries(self) -> List[str]:
        from src.ai.sampling import model_setup
        return [t for t, _e in model_setup.entries_for(self.engine, self.model)] \
            if self.model else []

    def refresh(self) -> None:
        from src.ai.sampling import controller, model_setup, switches
        tasks = self.entries()
        s = self._setup()
        is_fixed = s.get(model_setup.FIELD) == model_setup.FIXED or not tasks
        self._filling = True
        try:
            (self.fixed if is_fixed else self.tuned).setChecked(True)
        finally:
            self._filling = False
        on = switches.tuning_on()
        self.fixed.setEnabled(on and bool(tasks))
        self.tuned.setEnabled(on and bool(tasks))
        self.line.setEnabled(on)
        self.setToolTip("" if on else OFF_TIP)
        for w in (self.fixed, self.tuned, self.line):
            if not on:
                w.setToolTip(OFF_TIP)
        if on:
            self.fixed.setToolTip(FIXED_TIP)
            self.tuned.setToolTip(TUNED_TIP)
            self.line.setToolTip("")
        if not tasks:
            self.line.setText(f"<span style='{self._quiet()}'>{NOTHING}</span>")
            return
        rows = []
        back = s.get(model_setup.BACK_FIELD) if isinstance(s.get(model_setup.BACK_FIELD),
                                                           dict) else {}
        for t in tasks:
            mode, _why = model_setup.mode(t, self.engine, self.model, self.key, setup=s)
            if mode is None:                                 # Fixed: say where it stands
                mode = "on" if t in (s.get(model_setup.ON_FIELD) or []) else "shadow"
            words = html.escape(task_line(t, mode, controller.figures(t, self.engine,
                                                                       self.model),
                                          str(back.get(t) or "")))
            if is_fixed or not on:
                rows.append(f"<span style='{self._quiet()}'>{words}</span>")
                continue
            href, link, tip = (f"{SCHEME}shadow:{t}", TO_SHADOW, TO_SHADOW_TIP) if mode == "on" \
                else (f"{SCHEME}on:{t}", TURN_ON, TURN_ON_TIP)
            rows.append(f"<span style='{self._quiet()}'>{words} · </span>"
                        f"<a style='{self._link()}' href='{href}' "
                        f"title='{html.escape(tip, True)}'>{link}</a>")
        self.line.setText("<br>".join(rows))

    def _quiet(self) -> str:
        from src.ui import fonts
        from src.ui.styles import T
        return f"color:{T['ink_soft']}; font-size:{fonts.px('hint')}px;"

    def _link(self) -> str:
        from src.ui import fonts
        from src.ui.ui_kit import PALETTE
        colour = PALETTE["primary"]
        try:
            from src.ui import look_over, theme
            from src.ui.seen import word_ink
            # Nocturne's page here is a step lighter than its window (LF.20).
            colour = word_ink(colour) if theme.is_nocturne() else look_over._ink(colour)
        except Exception:                                    # noqa: BLE001
            pass
        return f"color:{colour}; text-decoration:none; font-size:{fonts.px('hint')}px;"

    # ── the writer's choices ──

    def _mine(self) -> Dict[str, Any]:
        return self.pending.setdefault(self.key, {})

    def _picked(self, fixed_on: bool) -> None:
        if self._filling or not self.key:
            return
        self._mine()["fixed"] = bool(fixed_on)
        self.refresh()
        if self._changed:
            self._changed()

    def set_fixed(self, fixed: bool) -> None:
        (self.fixed if fixed else self.tuned).setChecked(True)

    def on_link(self, href: str) -> None:
        if not href.startswith(SCHEME) or not self.key:
            return
        what, _, task = href[len(SCHEME):].partition(":")
        from src.ai.sampling import model_setup
        s = self._setup()
        on = [t for t in (s.get(model_setup.ON_FIELD) or [])]
        back = dict(s.get(model_setup.BACK_FIELD) or {})
        if what == "on" and task not in on:
            on.append(task)
            back.pop(task, None)
        elif what == "shadow":
            on = [t for t in on if t != task]
        else:
            return
        mine = self._mine()
        mine["on"] = on
        mine["back"] = back
        self.refresh()
        if self._changed:
            self._changed()

    def dirty(self) -> bool:
        return any(self.pending.values())

    def save(self) -> List[str]:
        """Keep what changed (the box's OK or Save); the keys written."""
        from src.ai.sampling import model_setup
        written = []
        for key, mine in self.pending.items():
            stored = model_setup.stored(key)
            kw: Dict[str, Any] = {}
            if "fixed" in mine and (stored.get(model_setup.FIELD) == model_setup.FIXED) \
                    != bool(mine["fixed"]):
                kw["fixed"] = bool(mine["fixed"])
            if "on" in mine and sorted(set(mine["on"])) != sorted(set(
                    stored.get(model_setup.ON_FIELD) or [])):
                kw["on"] = list(mine["on"])
            if "back" in mine and dict(mine["back"]) != dict(stored.get(model_setup.BACK_FIELD)
                                                             or {}):
                kw["back"] = dict(mine["back"])
            if kw and model_setup.save(key, **kw):
                written.append(key)
        self.pending = {}
        return written


def say_pending(mw: Any) -> int:
    """What the controller has to say once, on the status bar (no box)."""
    try:
        from src.ai.sampling import controller
        words = controller.pending_words()
    except Exception:                                        # noqa: BLE001
        return 0
    if not words:
        return 0
    try:
        from PyQt6.QtWidgets import QApplication
        if QApplication.instance() is None:
            return 0
        from src.ui import notify
        for w in words:
            notify.notice(mw, "Settings while it writes", w)
    except Exception as e:                                   # noqa: BLE001
        print(f"[tuned row] {type(e).__name__}")
        return 0
    return len(words)


__all__ = ["TunedRow", "task_line", "say_pending", "LABEL"]

"""Changing from one project to another, step by step (SP.12; ``measure_speed.py``).

The window has the large sample in it, every screen of it seen and a chapter
open. Then the writer chooses another project, as the File menu does it
(``MainWindow._open_project``, the file box answering at once), and each time
is told apart:

* ``change_open``: from the choice until the window answers again, with the
  ms spent in each part beside it (``PARTS``): the file read and its models
  made, each screen filled, the index, the summary; ``events`` is the one pass
  of Qt's events after it, ``else`` all that is in no part.
* ``change_after``: the ten seconds after, with the longest pause.
* ``change_<screen>``: each screen shown for the first time in that project.
* ``change_back``, ``change_back_after``: the same back to the large one.
* ``change_again``, ``change_world_now``: once more, and World shown at once,
  before any quiet work; ``change_save_now``: and the project saved at once.
* ``change_on_<screen>``: the other project chosen with that screen in front,
  so it is drawn in the same wait, its pictures too.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

LOOK_S = 5.0                    # a chapter open, before the project is changed
AFTER_S = 10.0                  # the brief's: no pause over 50 ms in the ten seconds after

# (its name beside the step, what holds it, its method)
PARTS: Tuple[Tuple[str, str, str], ...] = (
    ("world", "worldbuilding_widget", "set_project"),
    ("world", "worldbuilding_widget", "load_data"),
    ("characters", "characters_widget", "set_project"),
    ("characters", "characters_widget", "load_data"),
    ("write", "manuscript_editor", "set_project"),
    ("write", "manuscript_editor", "load_manuscript"),
    ("visuals", "image_generator", "load_data"),
    ("visuals", "image_generator", "set_characters"),
    ("visuals", "image_generator", "set_places"),
    ("visuals", "image_generator", "set_plot_events"),
    ("publish", "agent_manager", "load_data"),
    ("publish", "agent_manager", "set_project"),
    ("prose_profile", "prose_profile_widget", "set_project"),
    ("prose_profile", "prose_profile_widget", "load_data"),
    ("attributions", "attributions_tab", "set_manuscript"),
    ("revise", "grader_widget", "set_project"),
    ("studio", "video_studio_widget", "set_project"),
    ("chat", "chat_widget", "set_characters"),
    ("index", "", "_init_rag_system"),
    ("summary", "", "_update_project_summary"),
    ("names", "", "_push_characters_to_plot_widget"),
)

STEPS: Tuple[Tuple[str, str], ...] = (
    ("change_open", "Another project chosen, over a large one, until the window answers"),
    ("change_after", "The ten seconds after"),
    *((f"change_{key}", f"{name} shown, its first time in that project") for key, name in (
        ("world", "World"), ("characters", "Characters"), ("plot", "Plot"), ("visuals", "Visuals"),
        ("prose_profile", "Prose Profile"), ("studio", "Studio"), ("publish", "Publish"),
        ("attributions", "Attributions"), ("revise", "Revise"), ("write", "Write"))),
    ("change_back", "The large one chosen again, until the window answers"),
    ("change_back_after", "The ten seconds after that"),
    ("change_again", "The other project chosen once more"),
    ("change_world_now", "World shown at once, before any quiet work"),
    ("change_save_now", "The project saved at once after that, from the window"),
    *((f"change_on_{key}", f"The other project chosen with {name} in front") for key, name in (
        ("studio", "Studio"), ("characters", "Characters"), ("world", "World"), ("plot", "Plot"))),
)


class _Parts:
    """The ms spent in each part of one change. A part inside another is
    counted in the outer one alone."""

    def __init__(self, win: Any) -> None:
        from src.models.project import WriterProject
        from src.ui import subproject_plot_ui
        self.spent: Dict[str, float] = {}
        self.deep = 0
        self.put_back: List[Callable[[], None]] = []
        for name, holder, method in PARTS:
            self._time(name, getattr(win, holder) if holder else win, method)
        self._time("plot", subproject_plot_ui, "load")
        read = WriterProject.load_project
        WriterProject.load_project = staticmethod(self._timed("read", read))
        self.put_back.append(lambda: setattr(WriterProject, "load_project", staticmethod(read)))
        load = win._load_project_into_ui

        def whole() -> None:
            begun = time.perf_counter()
            load()
            self.whole = (time.perf_counter() - begun) * 1000
        win._load_project_into_ui = whole
        self.whole = 0.0

    def _time(self, name: str, holder: Any, method: str) -> None:
        real = getattr(holder, method)
        setattr(holder, method, self._timed(name, real))
        self.put_back.append(lambda: setattr(holder, method, real))

    def _timed(self, name: str, real: Callable[..., Any]) -> Callable[..., Any]:
        def timed(*args: Any, **kwargs: Any) -> Any:
            begun, self.deep = time.perf_counter(), self.deep + 1
            try:
                return real(*args, **kwargs)
            finally:
                self.deep -= 1
                if not self.deep:
                    self.spent[name] = (self.spent.get(name, 0.0)
                                        + (time.perf_counter() - begun) * 1000)
        return timed

    def take(self) -> Dict[str, float]:
        read = self.spent.pop("read", 0.0)
        got = {f"part_{k}": round(v, 1) for k, v in self.spent.items()}
        got["part_else"] = round(self.whole - sum(self.spent.values()), 1)
        got["part_read"] = round(read, 1)
        self.spent = {}
        return got


def drive(run: Any, win: Any, first: Path, second: Path) -> None:
    """``first`` is the large project, ``second`` the one changed to."""
    from PyQt6.QtWidgets import QFileDialog
    ask, parts = QFileDialog.getOpenFileName, _Parts(win)
    try:
        _drive(run, win, first, second, parts)
    finally:                                         # a test's window goes on being used
        QFileDialog.getOpenFileName = ask
        for undo in reversed(parts.put_back):
            undo()


def _drive(run: Any, win: Any, first: Path, second: Path, parts: _Parts) -> None:
    from PyQt6.QtWidgets import QFileDialog
    import speed_world
    from measure_speed import SCREENS, let_events_run
    from src.ui import screen_groups
    screens: List[Tuple[str, str]] = list(SCREENS)
    chosen: List[str] = []
    QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (chosen[-1], ""))

    def choose(path: Path) -> Dict[str, Any]:
        chosen.append(str(path))
        begun = time.perf_counter()
        win._open_project()
        opened = time.perf_counter()
        let_events_run(run.app)
        now = time.perf_counter()
        if str(win.current_project.project_path) != str(path):
            raise RuntimeError(f"{path.name} was not opened")
        return {"ms": round((now - begun) * 1000, 1), "part_events": round((now - opened) * 1000, 1),
                **parts.take()}

    def after() -> Dict[str, Any]:
        return run.watch(AFTER_S, AFTER_S, False)

    choose(first)
    run.rest()
    win._save_project()                              # its plot moved beside it, as in a book in use
    speed_world.summarised(win.current_project, lambda n: ("the river rose " * n)[:n])
    win.current_project.save_project(str(first))     # and its short summary up to date
    for _name, attr in screens:                      # the writer has looked round it
        screen_groups.show(win, getattr(win, attr))
        run.rest()
    win.manuscript_editor.open_chapter(win.current_project.manuscript.chapters[0].id)
    run.watch(LOOK_S, LOOK_S, False)
    run.step("change_open", lambda: choose(second))
    run.step("change_after", after)
    by_name = dict(screens)
    for step, _words in STEPS[2:12]:
        run.step(step, lambda w=getattr(win, by_name[step[7:]]): screen_groups.show(win, w))
        run.breath()
    win.manuscript_editor.open_chapter(win.current_project.manuscript.chapters[0].id)
    run.watch(LOOK_S, LOOK_S, False)
    run.step("change_back", lambda: choose(first))
    run.step("change_back_after", after)
    run.step("change_again", lambda: choose(second))
    run.step("change_world_now", lambda: screen_groups.show(win, win.worldbuilding_widget))
    run.step("change_save_now", win._save_project)
    for step, _words in STEPS:
        if step.startswith("change_on_"):
            choose(first)
            run.rest()
            screen_groups.show(win, getattr(win, by_name[step[10:]]))
            run.rest()
            run.step(step, lambda: choose(second))

"""How long the app makes the writer wait, and what it does meanwhile (SP.1).

    venv/bin/python scripts/measure_speed.py                      # every sample, five runs
    venv/bin/python scripts/measure_speed.py --samples large      # one sample
    venv/bin/python scripts/measure_speed.py --runs 1 --samples small
    venv/bin/python scripts/measure_speed.py --compare            # against speed_baseline.json
    venv/bin/python scripts/measure_speed.py --compare --against SP.4
    venv/bin/python scripts/measure_speed.py --profile plot_again --samples large
    venv/bin/python scripts/measure_speed.py --record SP.2        # keep a piece's after-figures
    venv/bin/python scripts/measure_speed.py --list               # the steps, by name
    venv/bin/python scripts/measure_speed.py --slow --samples large long_chapter --record "SP.13 slow"
    venv/bin/python scripts/measure_speed.py --prose --samples large --record PC.4   # Prose Profile's whole (PC.4)

``--slow`` (SP.13) starts each run under macOS's ``taskpolicy -b``, which holds
it to the slow cores: a rough stand-in for a slower computer, not a
Chromebook. Elsewhere it says it cannot, and stops.

The method is ``docs/publishing/speed.md``, *What was measured, and how*. Each
run is a new Python process with its own copy of an invented project
(``speed_samples.py``), its own scratch home and its own settings, so one run
cannot warm the next and nothing of the writer's is read or written. Nothing
is drawn on a screen (Qt's offscreen platform), no model runs, LanguageTool is
off and the network is refused (after typing, a stand-in answers for the model
that would judge the flags: ``_a_model_that_finds_nothing``). It will not
start while tests, the harness or a model are running, because their work
would be in the times.

Two processes for each run of a sample:

* **the window**: the window is built with no project, as ``main.py`` builds
  it, and each step is then taken and timed (``drive``);
* **the start**: the window built with the project the first process left as
  the last project, so ``_startup_load_project`` opens it with its results
  file full, as on a writer's next day. ``main.py`` itself is never run.

**A step's time** is the call and the one pass of Qt's events that follows
it: until the window answers again. What the app does later, on its timers,
is a step of its own (``after_…``): the time the window was busy, and each
pause of 8 ms or more with when it came. Work on another thread is not
counted as busy unless it holds the window up; ``cpu`` has all of it.

**What is counted** beside each step (``COUNTED``): the results file
(``<project>.readiness.json``) read and written, by file and by the function
that asked; every other stored file; paragraphs highlighted; Plot's cards
built. ``count_calls`` is the counter, for the later pieces' tests too.
"""

from __future__ import annotations

import argparse
import contextlib
import inspect
import json
import os
import pwd
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT), str(ROOT / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import speed_change  # noqa: E402  changing projects (SP.12)

BASELINE = ROOT / "docs" / "publishing" / "speed_baseline.json"
UNWANTED = ("torch", "diffusers", "transformers", "sympy")      # none at the start (SP.2)
HEAVY = UNWANTED + ("numpy", "mlx", "sentence_transformers", "scipy", "PIL")
PAUSE_MS = 8.0                  # half a frame of the screen: a pause worth listing
LONG_PAUSE_MS = 50.0            # a pause a writer sees (SP.10)
AFTER_TYPING_S = 6.0
STILL_S = 3.0                   # quiet this long: longer than any wait of the editor's (2.5 s)
WORSE_BY = 0.2                  # --compare: more than a fifth
LEAST_MS = 5.0                  # --compare: what two runs of the same code differ by
LEAST_COUNT = 2                 # (a background check that lands a moment sooner or later)
LEAST = {"paragraphs_highlighted": 10}
SETTLE_S = 5.0                  # every wait of the editor's after a chapter opens is over (4.1)
TYPED = "the rain kept on and nobody had thought to bring the boats in before dark "
SEARCH = "window"               # a word both kinds of text hold many times

# Each step in order: its name, and what it is in words.
STEPS: Tuple[Tuple[str, str], ...] = (
    ("code_loaded", "The app's code loaded (import src.ui.main_window)"),
    ("window_built", "The window built (MainWindow())"),
    ("window_shown", "The window shown"),
    ("project_read", "The project read from disk (WriterProject.load_project)"),
    ("project_into_window", "The project put into the window (_load_project_into_ui)"),
    ("after_project", "After the project is opened, until the app is quiet"),
    *((f"{key}_{turn}", f"{name} shown{words}")
      for turn, words in (("first", ": first time, no chapter open yet"),
                          ("again", ": second time, no chapter open yet"),
                          ("open", " with a chapter open (its side panel moves there too)"))
      for key, name in (("plot", "Plot"), ("revise", "Revise"), ("publish", "Publish"),
                        ("studio", "Studio"), ("characters", "Characters"), ("world", "World"),
                        ("prose_profile", "Prose Profile"), ("visuals", "Visuals"),
                        ("attributions", "Attributions"), ("write", "Write"))),
    ("after_revise", "After Revise is first shown: its check of every chapter"),
    ("chapter_first", "The first chapter opened"),
    ("after_first", "After the first chapter opens, until the app is quiet"),
    ("chapter_another", "Another chapter opened"),
    ("after_another", "After another chapter opens, until the app is quiet"),
    ("chapter_again", "The first chapter opened again"),
    ("after_again", "After the first chapter opens again, until the app is quiet (SP.13)"),
    ("chapter_at_once", "Another chapter chosen at once after one opened, before the next editor is ready (SP.17)"),
    ("after_at_once", "After that, until the app is quiet (SP.17)"),
    ("keys_middle", "200 keys typed in the middle of a chapter"),
    ("after_typing", "The six seconds after typing stops (a stand-in answers for the model)"),
    ("later_typing", "The ten seconds after those six, with nothing typed"),
    ("keys_preview", "200 keys typed in the middle with the panel's Preview tab showing (E.7b)"),
    ("after_preview", "The six seconds after that: the Preview made again"),
    ("keys_start", "60 keys typed at the start of the chapter"),
    ("after_start", "The six seconds after typing at the start, with no model"),
    ("find_opened", "Find opened"),
    ("find_word", "A word searched for in the chapter"),
    *((f"tab_{key}_{turn}", f"The panel's {name} tab shown: {words} time")
      for turn, words in (("first", "first"), ("again", "second"))
      for key, name in (("planner", "Planner"), ("feedback", "Feedback"),
                        ("companion", "Companion"), ("chat", "Chat"))),
    ("tab_feedback_after", "The second after the Feedback tab is shown again"),
    ("subproject_switch", "A switch to another subproject"),
    ("subproject_back", "The switch back"),
    ("project_saved", "The project saved (save_project)"),
    ("window_saved", "The project saved from the window (_save_project)"),
    ("export_word", "The whole manuscript exported to Word"),
    ("collect", "One full gc.collect() with everything open"),
    ("start_libraries", "Start: the libraries main.py checks for"),
    ("start_code", "Start: the app's code loaded"),
    ("start_app", "Start: the application made (fonts, icons, theme)"),
    ("start_window", "Start: the window built with the last project in it"),
    ("start_shown", "Start: the window shown and answering"),
    ("start_index", "Start: after that, until the search's index is ready and the app is quiet"),
    ("start_search", "Start: the first search of the book, as the chat asks for it (SP.8)"),
    ("start_search_again", "Start: another search straight after"),
    ("start_chapter", "Start: a chapter opened"),
    ("start_chapter_after", "Start: after that, five seconds (SP.13: its marks, from disk once kept)"),
    ("start_kept_sizes", "Start: what kept work would take for the large sample, as JSON (SP.13; nothing is kept)"),
    ("start_prose", "Start: Prose Profile shown, the first time in a run, a chapter open (SP.10)"),
    ("start_prose_after", "Start: after that, until the whole book is measured and the app is quiet"),
    ("start_search_edited", "Start: the first search after an edit to the chapter (SP.10)"),
    ("whole_walk", "The whole way through: the steps of WALK added up"),
    ("prose_whole", "Prose Profile, the whole large project: from the choice to the last part in (PC.4)"),
    ("prose_whole_stopped", "The same, stopped halfway: Stop answered, nothing measured after it (PC.4)"),
    *speed_change.STEPS,
)
TITLES = dict(STEPS)
CHANGED_TO = "big_world"        # the sample that is only changed to, over ...
OVER = "large"                  # ... this one, in a folder of its name beside it
# Until SP.8 the panel's tabs were asked for by number, and a number means a tab
# of the panel as it was before D.6: "feedback" showed the Companion, "companion"
# and "chat" were Feedback and the Companion again, and the Chat tab was never
# shown. ``compare`` sets each tab beside the figures that were really its own.
CALLED = {"tab_planner_first": "planner_first", "tab_planner_again": "planner_again",
          "tab_feedback_first": "companion_first", "tab_feedback_again": "companion_again",
          "tab_companion_first": "feedback_first", "tab_companion_again": "feedback_again"}
# The walk the sweep compares (SP.8): start with the last project, open a
# chapter, type, pause, look at three screens, search, open another chapter,
# switch subproject, save.
WALK = ("start_window", "start_shown", "chapter_first", "keys_middle", "after_typing", "plot_open",
        "revise_open", "publish_open", "write_open", "find_opened", "find_word", "chapter_another",
        "subproject_switch", "window_saved")
SCREENS = (("plot", "story_planning_widget"), ("revise", "grader_widget"),
           ("publish", "agent_manager"), ("studio", "video_studio_widget"),
           ("characters", "characters_widget"), ("world", "worldbuilding_widget"),
           ("prose_profile", "prose_profile_widget"), ("visuals", "image_generator"),
           ("attributions", "attributions_tab"), ("write", "manuscript_editor"))
# What is counted beside each step, and the words for it.
COUNTED = {
    "results_asked": "times the results were asked for (readiness_state.load)",
    "results_parsed": "times the results file was read and taken apart",
    "results_parse_ms": "ms spent reading it",
    "results_written": "times it was written",
    "results_write_ms": "ms spent writing it",
    "other_files_read": "times any other stored file was read",
    "other_files_written": "times any other stored file was written",
    "paragraphs_highlighted": "highlightBlock calls",
    "plot_cards_built": "_EventCards built",
}
# SP.13: the work a chapter's opening and the index are made of, each as
# calls and the ms inside them (``SPLITS``: name → (module, class, function)).
# The ms of one may hold another's (the tables hold the words counted).
SPLITS: Tuple[Tuple[str, str, str, str], ...] = (
    ("flags", "src.utils.editor_flags", "FlagRules", "paragraph_flags"),
    ("repeats_counted", "src.utils.overuse", "OveruseDetector", "update_cache"),
    ("repeats_review", "src.ui.enhanced_text_editor", "EnhancedTextEditor",
     "_start_repetition_review"),
    ("readability", "src.ui.manuscript_editor", "ChapterEditor", "_update_readability"),
    ("companion_loaded", "src.ui.companion_panel", "CompanionController", "chapter_loaded"),
    ("companion_scan", "src.ui.companion_panel", "CompanionController", "scan_paragraphs"),
    ("grammar_request", "src.ui.enhanced_text_editor", "WritingHighlighter",
     "request_grammar_check"),
    ("passages_cut", "src.ai.enhanced_rag", "EnhancedRAGSystem", "_indexer_steps"),
    ("words_counted", "src.ai.semantic_search", "TFIDFIndex", "_compute_tf"),
    ("graph_built", "src.ai.knowledge_graph", "KnowledgeGraph", "build_from_project"),
    ("names_scored", "src.ai.knowledge_graph", "KnowledgeGraph", "cooccurrence_steps"),
    ("tables_words", "src.ai.semantic_search", "TFIDFIndex", "idf_steps"),
    ("tables_rank", "src.ai.retrieval.rank", "", "ahead"),
)
for _name, *_where in SPLITS:
    COUNTED[f"{_name}_calls"] = f"calls of {'.'.join(w for w in _where[1:] if w)}"
    COUNTED[f"{_name}_ms"] = "ms inside them"

# speed.md's table: what, the sample, the figure, its target (at most), the piece.
TARGETS: Tuple[Tuple[str, str, str, float, str], ...] = (
    ("The window built", "large", "window_built.ms", 1100, "SP.2"),
    ("Memory when the window is built (MB)", "large", "window_built.memory_mb", 260, "SP.2"),
    ("Heavy libraries loaded when the window is built (torch, diffusers, transformers, sympy)",
     "large", "window_built.heavy", 0, "SP.2"),
    ("The results file parsed, opening another chapter", "large",
     "chapter_another.results_parsed", 1, "SP.3"),
    ("The results file parsed while Revise first checks the book, for each time it is written",
     "large", "after_revise.parses_a_write", 1, "SP.3"),
    ("Revise shown again", "large", "revise_again.ms", 30, "SP.3"),
    ("Publish shown again", "large", "publish_again.ms", 30, "SP.3"),
    ("The longest pause after typing stops", "large", "after_typing.longest_ms", 50, "SP.4"),
    ("Work in the six seconds after typing stops", "large", "after_typing.ms", 300, "SP.4"),
    ("Another chapter opened, 5,000 words", "large", "chapter_another.ms", 150, "SP.5"),
    ("Another chapter opened, 600 words", "small", "chapter_another.ms", 100, "SP.5"),
    ("The project put into the window", "large", "project_into_window.ms", 120, "SP.6"),
    ("Plot shown again", "large", "plot_again.ms", 30, "SP.7"),
    ("Plot shown the first time", "large", "plot_first.ms", 150, "SP.7"),
    ("Feedback shown the first time in a chapter", "large", "tab_feedback_first.ms", 80, "SP.9"),
    ("Feedback shown again", "large", "tab_feedback_again.ms", 30, "SP.9"),
    ("The longest pause in the second after that", "large", "tab_feedback_after.longest_ms", 16,
     "SP.9"),
    ("Pauses over 50 ms while Revise first checks the book", "large",
     "after_revise.pauses_50ms", 0, "SP.10"),
    ("The longest pause while Revise first checks the book", "large", "after_revise.longest_ms",
     50, "SP.10"),
    ("The same, one chapter of 20,000 words", "long_chapter", "after_revise.longest_ms", 60,
     "SP.10"),
    ("Prose Profile the first time in a run, a chapter open", "large", "start_prose.ms", 200,
     "SP.10"),
    ("Prose Profile after the chapter changed", "large", "prose_profile_open.ms", 120, "SP.10"),
    ("The same, 20,000 words", "long_chapter", "prose_profile_open.ms", 300, "SP.10"),
    ("Revise shown again, one check a visit", "large", "revise_again.ms", 50, "SP.10"),
    ("Revise shown after a chapter was typed in", "hybrid", "revise_open.ms", 120, "SP.10"),
    ("The first search after a project opens", "large", "start_search.ms", 200, "SP.10"),
    ("The first search after an edit", "large", "start_search_edited.ms", 120, "SP.10"),
    ("Another project chosen, until the window answers", "big_world", "change_open.ms", 150,
     "SP.12"),
    ("The longest pause in the ten seconds after that", "big_world", "change_after.longest_ms",
     50, "SP.12"),
    ("Prose Profile, the whole large project: the longest pause (--prose)", "large",
     "prose_whole.longest_ms", 50, "PC.4"),
    ("The same: memory at the peak over before, MB", "large", "prose_whole.peak_over_mb", 30,
     "PC.4"),
    ("The same, stopped halfway: from Stop to the run's end", "large",
     "prose_whole_stopped.stop_ms", 100, "PC.4"),
)
# "No worse" in every piece: compared with the baseline, not with a figure.
NO_WORSE = (("large", "keys_middle.median_ms"), ("large", "keys_middle.worst_ms"))


# ── Counting calls ─────────────────────────────────────────────────────

class Calls:
    """What ``count_calls`` saw: ``total``; ``by_caller`` ("module.function"
    → times); ``by_key`` and ``by_key_caller`` when a ``key`` was given;
    ``ms`` inside the calls."""

    def __init__(self) -> None:
        self.total = 0
        self.ms = 0.0
        self.by_caller: Counter = Counter()
        self.by_key: Counter = Counter()
        self.by_key_caller: Counter = Counter()
        self._lock = threading.Lock()

    def add(self, caller: str, key: Optional[str], ms: float) -> None:
        with self._lock:
            self.total += 1
            self.ms += ms
            self.by_caller[caller] += 1
            if key is not None:
                self.by_key[key] += 1
                self.by_key_caller[(key, caller)] += 1

    def clear(self) -> None:
        with self._lock:
            self.total, self.ms = 0, 0.0
            for c in (self.by_caller, self.by_key, self.by_key_caller):
                c.clear()


def _caller(frame: Any, skip: Sequence[str]) -> str:
    """"src.ui.x.Class.method" for the first frame outside ``skip``."""
    while frame is not None:
        name = frame.f_globals.get("__name__", "?")
        if name != __name__ and name not in skip:
            return f"{name}.{frame.f_code.co_qualname}"
        frame = frame.f_back
    return "?"


@contextlib.contextmanager
def count_calls(module: Any, name: str, *, key: Optional[Callable[..., str]] = None,
                skip: Sequence[str] = ()) -> Iterator[Calls]:
    """Count the calls to ``module.name`` while the block runs, naming who
    called. ``module`` is a module or a class; when ``name`` is itself a
    class, the instances built are counted. ``key(*args, **kwargs)`` sorts
    the calls (by file, say). Modules named in ``skip`` are passed over when
    the caller is named. The function is put back afterwards, whatever
    happened."""
    calls = Calls()
    if isinstance(getattr(module, name), type):
        module, name = getattr(module, name), "__init__"
    own = name in vars(module)
    kept = vars(module).get(name)
    real = getattr(module, name)

    def counted(*args: Any, **kwargs: Any) -> Any:
        caller = _caller(sys._getframe(1), skip)
        label = key(*args, **kwargs) if key is not None else None
        begun = time.perf_counter()
        got: Any = None
        try:
            got = real(*args, **kwargs)
            return _timed_steps(got, calls) if inspect.isgenerator(got) else got
        finally:
            calls.add(caller, label, (time.perf_counter() - begun) * 1000)

    setattr(module, name, counted)
    try:
        yield calls
    finally:
        if own:
            setattr(module, name, kept)
        else:
            delattr(module, name)


def _timed_steps(steps: Any, calls: Calls) -> Any:
    """A generator's steps, each timed into ``calls`` (SP.13: the index is
    made a step at a time, in the window's turns)."""
    while True:
        begun = time.perf_counter()
        try:
            item = next(steps)
        except StopIteration as end:
            with calls._lock:
                calls.ms += (time.perf_counter() - begun) * 1000
            return end.value
        with calls._lock:
            calls.ms += (time.perf_counter() - begun) * 1000
        yield item


_PLUMBING = ("src.data.safe_store", "src.data.readiness_state", "src.data.state_files",
             "src.data.read_cache")


def _file_kind(path: Any, *_a: Any, **_k: Any) -> str:
    """"readiness" for the results file, else the file's own last words
    ("companion_state.json"), without the project's name."""
    name = Path(path).name
    if name.endswith("readiness.json"):
        return "readiness"
    parts = name.split(".")
    return ".".join(parts[1:]) if len(parts) > 2 else name


class Counters:
    """Every counter of one run, read and emptied step by step."""

    def __init__(self, stack: contextlib.ExitStack) -> None:
        from src.data import readiness_state, safe_store
        from src.ui.enhanced_text_editor import WritingHighlighter
        from src.ui.plot import plot_timeline
        enter = stack.enter_context
        self.asked = enter(count_calls(readiness_state, "load", skip=_PLUMBING))
        self.kept = enter(count_calls(readiness_state, "save", skip=_PLUMBING))
        self.read = _Split(enter, safe_store, "load")
        self.written = _Split(enter, safe_store, "save")
        self.highlighted = enter(count_calls(WritingHighlighter, "highlightBlock"))
        self.cards = enter(count_calls(plot_timeline, "_EventCard"))
        self.splits: Dict[str, Calls] = {}
        import importlib
        for name, module, cls, function in SPLITS:
            try:
                owner = importlib.import_module(module)
                owner = getattr(owner, cls) if cls else owner
                self.splits[name] = enter(count_calls(owner, function))
            except Exception as e:                   # an older copy of the app: said, left out
                print(f"[speed] {name} not counted: {e}")

    def clear(self) -> None:
        for c in (self.asked, self.kept, self.read, self.written, self.highlighted, self.cards,
                  *self.splits.values()):
            c.clear()

    def take(self) -> Tuple[Dict[str, float], Dict[str, Dict[str, int]]]:
        """The figures since ``clear``, and who asked."""
        figures = {
            "results_asked": self.asked.total,
            "results_parsed": self.read.results.total,
            "results_parse_ms": round(self.read.results.ms, 1),
            "results_written": self.written.results.total,
            "results_write_ms": round(self.written.results.ms, 1),
            "other_files_read": self.read.others.total,
            "other_files_written": self.written.others.total,
            "paragraphs_highlighted": self.highlighted.total,
            "plot_cards_built": self.cards.total,
        }
        for name, calls in self.splits.items():
            figures[f"{name}_calls"] = calls.total
            figures[f"{name}_ms"] = round(calls.ms, 1)
        who = {
            "results_asked": dict(self.asked.by_caller.most_common()),
            "results_written": dict(self.kept.by_caller.most_common()),
            "other_files_read": {f"{k} ← {c}": n for (k, c), n in
                                 self.read.others.by_key_caller.most_common()},
            "other_files_written": {f"{k} ← {c}": n for (k, c), n in
                                    self.written.others.by_key_caller.most_common()},
            "paragraphs_highlighted": dict(self.highlighted.by_caller.most_common()),
        }
        return figures, {k: v for k, v in who.items() if v}


class _Split:
    """``safe_store``'s load or save, the results file apart from the rest."""

    def __init__(self, enter: Callable[[Any], Any], module: Any, name: str) -> None:
        self.results, self.others = Calls(), Calls()
        split = self

        class Sorted(Calls):
            def add(self, caller: str, key: Optional[str], ms: float) -> None:
                (split.results if key == "readiness" else split.others).add(caller, key, ms)
        enter(count_calls(module, name, key=_file_kind, skip=_PLUMBING)).__class__ = Sorted

    def clear(self) -> None:
        self.results.clear()
        self.others.clear()


# ── One run's steps ────────────────────────────────────────────────────

def let_events_run(app: Any) -> None:
    """One pass of Qt's events, as the app's own loop does it. A bare
    ``processEvents`` never deletes what ``deleteLater`` was asked for, so the
    editors of chapters already left would live on, their timers running, and
    be in the times."""
    from PyQt6.QtCore import QEvent
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


class Run:
    """The figures of one run: ``{step: {"ms": …, counts, …}}``."""

    def __init__(self, app: Any, counters: Optional[Counters] = None,
                 after_s: float = AFTER_TYPING_S, still_s: float = STILL_S, most_s: float = 90.0,
                 profile: str = "", profile_to: str = "") -> None:
        self.app = app
        self.counters = counters
        self.after_s, self.still_s, self.most_s = after_s, still_s, most_s
        self.figures: Dict[str, Dict[str, Any]] = {}
        self.who: Dict[str, Dict[str, Dict[str, int]]] = {}
        self.pauses: Dict[str, List[List[float]]] = {}
        self.failed: Dict[str, str] = {}
        self.profile, self.profile_to = profile, profile_to

    def step(self, name: str, work: Callable[[], Any]) -> Any:
        """Take one step: ``work`` and the events it left, timed and
        counted. ``work`` may return a dict of further figures."""
        if name not in TITLES:
            raise KeyError(name)
        if self.counters is not None:
            self.counters.clear()
        watch = None
        if name == self.profile:
            import cProfile
            watch = cProfile.Profile()
            watch.enable()
        cpu, begun = time.process_time(), time.perf_counter()
        try:
            got = work()
            if not (isinstance(got, dict) and "ms" in got) and self.app is not None:
                let_events_run(self.app)
        except Exception as e:                       # said, and the run carries on
            self.failed[name] = f"{type(e).__name__}: {e}"
            return None
        finally:
            spent, used = time.perf_counter() - begun, time.process_time() - cpu
            if watch is not None:
                watch.disable()
                watch.dump_stats(self.profile_to)
        figures: Dict[str, Any] = {"ms": round(spent * 1000, 1), "cpu_ms": round(used * 1000, 1)}
        if isinstance(got, dict):
            self.pauses[name] = got.pop("pauses", [])
            figures.update(got)
        if self.counters is not None:
            counts, who = self.counters.take()
            figures.update(counts)
            self.who[name] = who
        self.figures[name] = figures
        print(f"[speed] {name}: {figures['ms']} ms", flush=True)
        return got

    def watch(self, least_s: float, most_s: float, until_still: bool,
              left: Optional[Callable[[], bool]] = None) -> Dict[str, Any]:
        """Let the app run on, and say how long the window was busy. Ends at
        ``most_s``, or once nothing has happened for ``still_s``. ``left``:
        whether something is still to be done; when it ended is ``left_ms``."""
        from src.ui import background
        begun = last = time.perf_counter()
        busy, pauses = 0.0, []
        more = {"left_ms": 0.0} if left is not None else {}
        waits = left is not None and left()
        while True:
            at = time.perf_counter()
            let_events_run(self.app)
            now = time.perf_counter()
            took = (now - at) * 1000
            if waits:                                # it was still to be done before this turn
                more["left_ms"] = round((now - begun) * 1000, 1)
                waits = left()
            if took >= 0.2:                          # less is the asking itself
                busy += took
            if took >= PAUSE_MS:
                pauses.append([round(at - begun, 2), round(took, 1)])
            if took >= 1.0 or background._RUNNING:
                last = now
            if now - begun >= most_s:
                break
            if until_still and now - begun >= least_s and now - last >= self.still_s:
                break
            if not waits:
                time.sleep(0.001)
        return {"ms": round(busy, 1), "longest_ms": max([p[1] for p in pauses], default=0.0),
                "pauses_8ms": len(pauses),
                "pauses_50ms": len([p for p in pauses if p[1] > LONG_PAUSE_MS]), "seconds": round(last - begun, 1), "pauses": pauses,
                **more}

    def rest(self, left: Optional[Callable[[], bool]] = None) -> Dict[str, Any]:
        """Until the app is quiet."""
        return self.watch(0.0, self.most_s, True, left)

    def breath(self) -> None:
        """A short rest between quick steps, so one's leavings are not in
        the next one's time."""
        kept, self.still_s = self.still_s, min(self.still_s, 0.6)
        try:
            self.rest()
        finally:
            self.still_s = kept


def _memory_mb() -> float:
    """This process's memory, as Activity Monitor would count it resident."""
    out = subprocess.run(["ps", "-o", "rss=", "-p", str(os.getpid())],
                         capture_output=True, text=True).stdout
    return round(int(out.strip() or 0) / 1024, 1)


def loaded(names: Iterable[str] = HEAVY) -> List[str]:
    return [n for n in names if n in sys.modules]


def _size_of_process() -> Dict[str, Any]:
    heavy = loaded()
    return {"memory_mb": _memory_mb(), "modules": len(sys.modules),
            "heavy": len([h for h in heavy if h in UNWANTED]),
            "heavy_names": ", ".join(heavy) or "none"}


def _type(run: Run, editor: Any, text: str) -> Dict[str, float]:
    """``text`` a key at a time, as Qt delivers keys, each with the events it
    leaves. Back to back: a writer's keys leave the app more time."""
    from PyQt6.QtTest import QTest
    took = []
    for ch in text:
        begun = time.perf_counter()
        QTest.keyClicks(editor, ch)
        let_events_run(run.app)
        took.append((time.perf_counter() - begun) * 1000)
    ordered = sorted(took)
    return {"median_ms": round(statistics.median(took), 1),
            "nine_in_ten_ms": round(ordered[int(len(ordered) * 0.9)], 1),
            "worst_ms": round(ordered[-1], 1), "keys": len(took)}


def _cursor_to(editor: Any, share: float) -> None:
    cursor = editor.textCursor()
    text = editor.toPlainText()
    at = int(len(text) * share)
    at = max(0, text.rfind(" ", 0, at)) if at else 0
    cursor.setPosition(at)
    editor.setTextCursor(cursor)
    editor.ensureCursorVisible()
    editor.setFocus()


@contextlib.contextmanager
def _a_model_that_finds_nothing(editor: Any) -> Iterator[None]:
    """No model runs here, and without one the editor stops asking for its
    flags to be judged after the first try, so most of what follows typing
    would not be measured. For a writer with a model it goes on at every
    pause: here the two reviewers answer at once, with no verdicts."""
    from src.ui import enhanced_text_editor as ete
    kept = [(w, vars(w)["run"]) for w in (ete._RepetitionWorker, ete._FlagReviewWorker)]
    for worker, _run in kept:
        worker.run = lambda self: self.done.emit({}, False)
    editor._no_repetition_judge = False
    try:
        yield
    finally:
        for worker, run in kept:
            worker.run = run
        editor._no_repetition_judge = True


def _another_subproject(project: Any) -> Optional[str]:
    """The subproject with the most in it (the small sample's only one)."""
    subs = [s for s in project.subprojects if s.manuscript.chapters]
    return max(subs, key=lambda s: len(s.manuscript.chapters)).id if subs else None


def index_rest(run: Run, win: Any) -> Dict[str, Any]:
    """Until the app is quiet. ``index_ready_ms``: when the search's index was
    (SP.6: it is built after the project is shown; before that, with it)."""
    from src.ai.retrieval import later
    got = run.rest(lambda: later.waiting(win) is not None)
    got["index_ready_ms"] = got.pop("left_ms")
    return got


def drive(run: Run, win: Any, path: Path, out: Path) -> None:
    """Every step from the project being read to the export, on ``win``, a
    main window with no project. ``out`` takes the export."""
    import gc
    from src.models.project import WriterProject
    from src.ui import screen_groups
    step, editor_of = run.step, (lambda: win.manuscript_editor.current_chapter_editor)

    quiet = run.breath

    def read() -> None:
        win.current_project = WriterProject.load_project(str(path))
    step("project_read", read)
    step("project_into_window", win._load_project_into_ui)
    step("after_project", lambda: index_rest(run, win))

    def screens(turn: str) -> None:                  # ends on Write
        for name, attr in SCREENS:
            step(f"{name}_{turn}", lambda w=getattr(win, attr): screen_groups.show(win, w))
            if f"{name}_{turn}" == "revise_first":   # it checks every chapter, in the
                step("after_revise", run.rest)       # background, and fills the results file
            else:
                quiet()
    screens("first")
    if not CHAPTERS:
        screens("again")

    main = [ch.id for ch in win.current_project.manuscript.chapters]
    open_chapter = win.manuscript_editor.open_chapter

    def opened(name: str, chapter: str, after: str) -> None:
        """A chapter opened, and what follows. ``checked_ms``: from the click
        to its last paragraph checked (SP.5: after the page is shown)."""
        step(name, lambda: open_chapter(chapter))
        check = getattr(editor_of().editor, "first_check", None)
        got = step(after, lambda: run.rest(lambda: bool(check is not None and check.active)))
        if got is not None and name in run.figures:
            run.figures[name]["checked_ms"] = round(
                run.figures[name]["ms"] + run.figures[after].pop("left_ms"), 1)
    if editor_of() is not None:                      # opened with the project
        print(f"[speed] a chapter was already open: {editor_of().chapter.id}")
    opened("chapter_first", main[0], "after_first")
    if len(main) > 1:
        spare_ready(run, win)                        # SP.17: as a writer reading a chapter
        opened("chapter_another", main[1], "after_another")
        spare_ready(run, win)
        opened("chapter_again", main[0], "after_again")
        if len(main) > 2:                            # chosen before a spare is ready:
            open_chapter(main[2])                    # one chapter, and the next at once
            let_events_run(run.app)
            opened("chapter_at_once", main[1], "after_at_once")

    if CHAPTERS:
        text = (TYPED * 4)[:200]
        _cursor_to(editor_of().editor, 0.5)
        quiet()
        with _a_model_that_finds_nothing(editor_of().editor):
            step("keys_middle", lambda: _type(run, editor_of().editor, text))
        _cursor_to(editor_of().editor, 0.0)
        run.rest()
        switch(run, win)
        run.rest()
        step("collect", lambda: gc.collect() and None)
        return

    text = (TYPED * 4)[:200]
    _cursor_to(editor_of().editor, 0.5)
    quiet()
    with _a_model_that_finds_nothing(editor_of().editor):
        step("keys_middle", lambda: _type(run, editor_of().editor, text))
        step("after_typing", lambda: run.watch(run.after_s, run.after_s, False))
        later = run.after_s * 10 / AFTER_TYPING_S
        step("later_typing", lambda: run.watch(later, later, False))
        _cursor_to(editor_of().editor, 0.0)          # found in SP.1: the editor goes on
        run.rest()                                   # checking until the cursor is moved
        here = editor_of()                           # E.7b: the same with the Preview showing
        here._show_right_panel(here.preview_tab)
        _cursor_to(here.editor, 0.5)
        run.rest()
        step("keys_preview", lambda: _type(run, here.editor, text))
        step("after_preview", lambda: run.watch(run.after_s, run.after_s, False))
        here._hide_right_panel()
        _cursor_to(here.editor, 0.0)
        run.rest()
    step("keys_start", lambda: _type(run, editor_of().editor, text[:60]))
    step("after_start", lambda: run.watch(run.after_s, run.after_s, False))
    _cursor_to(editor_of().editor, 0.0)
    run.rest()
    step("find_opened", win._show_find_dialog)

    def find() -> None:
        win.find_dialog.set_find_text(SEARCH)
        win.find_dialog._on_find_next()
    step("find_word", find)
    if win.find_dialog is not None:
        win.find_dialog.close()
    quiet()

    panel = editor_of().right_panel
    # The tab itself, never its number: ``_show_right_panel`` takes a number for
    # an older panel's (found in SP.8: see ``CALLED``).
    tabs = {panel.tabText(i).split(" ")[0].lower(): panel.widget(i) for i in range(panel.count())}
    tabs.setdefault("companion", editor_of().companion.panel)      # E.4: inside Feedback
    for turn in ("first", "again"):
        for name in ("planner", "feedback", "companion", "chat"):
            step(f"tab_{name}_{turn}", lambda w=tabs[name]: editor_of()._show_right_panel(w))
            if (name, turn) == ("feedback", "again"):
                step("tab_feedback_after", lambda: run.watch(1.0, 1.0, False))
            quiet()

    screens("open")

    switch(run, win)

    step("project_saved", lambda: win.current_project.save_project(str(path)))
    step("window_saved", win._save_project)
    quiet()

    def export() -> None:
        from src.export.manuscript_exporter import ManuscriptExporter
        target = out / "whole manuscript.docx"
        if not ManuscriptExporter(win.current_project.manuscript).export_to_docx(str(target)):
            raise RuntimeError("the export said it failed")
    step("export_word", export)
    step("collect", lambda: gc.collect() and None)


def switch(run: Run, win: Any) -> None:
    """To the subproject with the most in it, and back."""
    other = _another_subproject(win.current_project)
    if other is not None:
        run.step("subproject_switch", lambda: win.manuscript_editor.switch_subproject(other))
        run.breath()
        run.step("subproject_back", lambda: win.manuscript_editor.switch_subproject(None))
        run.breath()


def spare_ready(run: Run, win: Any) -> None:
    """Until the next chapter's editor, built ahead in quiet moments, is ready
    (SP.17), as a writer reading a chapter gives it time; at most ten seconds.
    Nothing when there is none to wait for (before SP.17, or turned off)."""
    spare = getattr(win.manuscript_editor, "_spare", None)
    if spare is None or not getattr(spare, "wanted", lambda: False)():
        return
    begun = time.perf_counter()
    while not spare.ready() and time.perf_counter() - begun < 10.0:
        let_events_run(run.app)
        time.sleep(0.001)


def results_file_bytes(path: Path) -> int:
    found = path.with_name(path.stem + ".readiness.json")
    return found.stat().st_size if found.exists() else 0


# ── The two processes ──────────────────────────────────────────────────

def check_home(home: str) -> Path:
    """Stop unless ``home`` is a scratch folder: inside the system's
    temporary folder, and not the account's own home."""
    folder = Path(home).resolve() if home else Path()
    own = Path(pwd.getpwuid(os.getuid()).pw_dir).resolve()
    temp = Path(tempfile.gettempdir()).resolve()
    if (not home or folder == own or own in folder.parents
            or temp not in folder.parents):
        raise SystemExit(f"measure_speed: {home or 'no home'} is not a scratch home folder; "
                         "nothing was run.")
    return folder


def _isolate() -> None:
    """As the harness: no LanguageTool, no model; and no network, and no box
    that waits for an answer."""
    import socket

    from PyQt6.QtWidgets import QDialog, QMessageBox

    import src.ai.word_suggest as ws
    import src.utils.proofing as pf
    from src.ui.main_window import MainWindow
    pf.LanguageToolEngine.ensure_started = lambda self: False
    ws.get_llm = lambda: None
    QDialog.exec = lambda self, *a, **k: 0
    for n in ("information", "warning", "critical", "question"):
        setattr(QMessageBox, n, staticmethod(lambda *a, **k: QMessageBox.StandardButton.No))
    MainWindow._confirm_unsaved_changes = lambda self: True
    connect = socket.socket.connect

    def refuse(self: Any, address: Any) -> Any:
        if self.family == getattr(socket, "AF_UNIX", None):
            return connect(self, address)
        print(f"[speed] the network was asked for and refused: {address}")
        raise ConnectionRefusedError("measure_speed: no network")
    socket.socket.connect = refuse
    socket.socket.connect_ex = lambda self, address: 61


def _application() -> Any:
    """The application as ``main.main`` makes it, up to its first window."""
    import gc

    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication

    from src.ui import icons, theme
    from src.ui.styles import SYSTEM_FONT, get_modern_style
    from src.utils import fair_turns
    fair_turns.begin()
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    icons.prepare()
    app = QApplication(sys.argv[:1])
    app.setApplicationName("CreativeOS")
    app.setOrganizationName("CreativeOS")
    app.setFont(QFont(SYSTEM_FONT, 10))
    icons.load()
    if theme.is_nocturne():
        from src.ui import fonts
        fonts.apply(app)
        app.setStyleSheet(get_modern_style())
        theme.apply_palette(app)
    gc.collect()
    gc.freeze()
    return app


def _show(win: Any) -> None:
    win.resize(1440, 900)
    win.show()


def _child(which: str, args: argparse.Namespace) -> None:
    check_home(os.environ.get("HOME", ""))
    run = Run(None, profile=args.profile, profile_to=args.profile_to)
    path, out = Path(args.project), Path(args.out)
    with contextlib.ExitStack() as stack:
        {"start": _child_start, "change": _child_change, "prose": _child_prose}.get(
            which, _child_window)(
            run, stack, path, out)
        from src.ui import background
        background.wait_all(10000)
    report = {"figures": run.figures, "who": run.who, "pauses": run.pauses,
              "failed": run.failed, "results_file_bytes": results_file_bytes(path)}
    Path(args.report).write_text(json.dumps(report), encoding="utf-8")
    sys.stdout.flush()
    os._exit(0)                                      # as the harness: no tidying in the way


def _child_window(run: Run, stack: contextlib.ExitStack, path: Path, out: Path) -> None:
    run.step("code_loaded", lambda: __import__("src.ui.main_window") and None)
    from src.ui.main_window import MainWindow
    run.app = _application()
    _isolate()
    MainWindow._startup_load_project = lambda self: None
    made: List[Any] = []
    run.counters = Counters(stack)
    run.step("window_built", lambda: {"ms": _timed(lambda: made.append(MainWindow()))})
    run.figures["window_built"].update(_size_of_process())
    win = made[0]
    run.step("window_shown", lambda: _show(win))
    run.rest()
    drive(run, win, path, out)
    run.figures["collect"].update(_size_of_process())


def _child_change(run: Run, stack: contextlib.ExitStack, path: Path, out: Path) -> None:
    """SP.12: ``path`` chosen while the large project beside it is open."""
    import src.ui.main_window  # noqa: F401
    from src.ui.main_window import MainWindow
    run.app = _application()
    _isolate()
    MainWindow._startup_load_project = lambda self: None
    win = MainWindow()
    _show(win)
    path.write_text(path.read_text(encoding="utf-8").replace('"/sample/', f'"{path.parent}/'),
                    encoding="utf-8")                # where its pictures are in this copy
    speed_change.drive(run, win, next((path.parent / OVER).glob("*.writerproj")), path)


def _child_start(run: Run, stack: contextlib.ExitStack, path: Path, out: Path) -> None:
    def libraries() -> None:                         # main.check_required_packages
        from importlib.util import find_spec
        import PyQt6  # noqa: F401
        if None in (find_spec("huggingface_hub"), find_spec("transformers")):
            raise RuntimeError("a library main.py checks for is missing")
    run.step("start_libraries", libraries)
    run.step("start_code", lambda: __import__("src.ui.main_window") and None)
    from src.config.ai_config import get_ai_config
    from src.ui.main_window import MainWindow
    get_ai_config().set_last_project_path(str(path))
    made: List[Any] = []
    run.step("start_app", lambda: made.append(_application()))
    run.app = made.pop()
    _isolate()
    run.counters = Counters(stack)
    run.step("start_window", lambda: {"ms": _timed(lambda: made.append(MainWindow()))})
    win = made[0]
    if getattr(win, "current_project", None) is None:
        run.failed["start_window"] = "the last project was not opened"
    run.step("start_shown", lambda: _show(win))
    run.figures["start_shown"].update(_size_of_process())
    run.step("start_index", lambda: index_rest(run, win))
    run.figures["start_index"].update(_size_of_process())
    from src.ai.retrieval import sites
    for name, asked in (("start_search", "Who was at the window when the letter came?"),
                        ("start_search_again", "What was under the old bridge that winter?")):
        run.step(name, lambda q=asked: sites.chat_found(win, q, 2000) and None)
        run.breath()
    _start_waits(run, win)


def _start_waits(run: Run, win: Any, settle_s: float = SETTLE_S) -> None:
    """What only the first time in a run shows (SP.10): Prose Profile, which
    measures the whole book beside the open chapter; and a search after an
    edit. An editor here has the cursor, whose blinking would never let the app
    be quiet: it is given ``settle_s`` instead."""
    from src.ai.retrieval import sites
    from src.ui import screen_groups
    chapter = win.current_project.manuscript.chapters[0].id
    run.step("start_chapter", lambda: win.manuscript_editor.open_chapter(chapter))
    check = getattr(win.manuscript_editor.current_chapter_editor.editor, "first_check", None)
    got = run.step("start_chapter_after", lambda: run.watch(
        settle_s, settle_s, False, lambda: bool(check is not None and check.active)))
    if got is not None and "start_chapter" in run.figures:
        run.figures["start_chapter"]["checked_ms"] = round(
            run.figures["start_chapter"]["ms"] + run.figures["start_chapter_after"].pop("left_ms"), 1)
    run.step("start_kept_sizes", lambda: {"ms": 0.0, **kept_sizes(win)})
    run.step("start_prose", lambda: screen_groups.show(win, win.prose_profile_widget))
    run.step("start_prose_after", run.rest)
    screen_groups.show(win, win.manuscript_editor)
    editor = win.manuscript_editor.current_chapter_editor.editor
    _cursor_to(editor, 0.5)
    _type(run, editor, TYPED)
    _cursor_to(editor, 0.0)
    run.watch(settle_s, settle_s, False)
    run.step("start_search_edited", lambda: sites.chat_found(
        win, "Who had thought to bring the boats in?", 2000) and None)


class _Peak:
    """The process's memory, looked at every 10 ms on a thread of its own
    while a step runs (PC.4): ``peak_mb`` the most it reached."""

    def __init__(self) -> None:
        import psutil
        self._me = psutil.Process()
        self.peak = self._me.memory_info().rss
        self._done = threading.Event()
        self._thread = threading.Thread(target=self._look, daemon=True)

    def _look(self) -> None:
        while not self._done.wait(0.01):
            self.peak = max(self.peak, self._me.memory_info().rss)

    def __enter__(self) -> "_Peak":
        self._thread.start()
        return self

    def __exit__(self, *_exc: Any) -> None:
        self._done.set()
        self._thread.join()
        self.peak = max(self.peak, self._me.memory_info().rss)

    @property
    def peak_mb(self) -> float:
        return round(self.peak / 2 ** 20, 1)


def _rss_mb() -> float:
    import psutil
    return round(psutil.Process().memory_info().rss / 2 ** 20, 1)


def prose_whole(run: Run, win: Any) -> None:
    """PC.4: Prose Profile chosen at the whole project, every part measured
    afresh (the figures' store emptied first), and the same stopped halfway.
    ``total_ms``: from the choice to the last part in; ``longest_ms`` the
    longest pause on the window's thread (the choice's own call is one);
    memory before, at the peak and after (``*_mb``); for the stop,
    ``stop_ms`` (from Stop to the background run's end) and
    ``measured_after_stop``."""
    from src.ai import prose_scope
    from src.ui import prose_levels, screen_groups
    widget = win.prose_profile_widget
    screen_groups.show(win, widget)
    run.rest()                                       # the open subproject measured beside it

    def whole() -> Dict[str, Any]:
        prose_scope.forget()
        before = _rss_mb()
        with _Peak() as peak:
            began = time.perf_counter()
            prose_levels.show(widget, prose_scope.Scope.whole())
            chose = (time.perf_counter() - began) * 1000
            got = run.rest(prose_scope.running)
        res = getattr(widget.levels, "result", None)
        got.update(total_ms=round(chose + got.pop("left_ms"), 1),
                   longest_ms=max(got["longest_ms"], round(chose, 1)),
                   pauses_50ms=got["pauses_50ms"] + (chose > LONG_PAUSE_MS),
                   parts=getattr(res, "total", 0), complete=int(bool(getattr(res, "complete", 0))),
                   before_mb=before, peak_mb=peak.peak_mb, after_mb=_rss_mb())
        got["peak_over_mb"] = round(got["peak_mb"] - before, 1)
        return got
    run.step("prose_whole", whole)

    def stopped() -> Dict[str, Any]:
        prose_scope.forget()
        before = _rss_mb()
        levels = widget.levels
        with _Peak() as peak:
            began = time.perf_counter()
            prose_levels.show(widget, prose_scope.Scope.whole())
            levels.result = None                     # the last step's figures are not these
            task = prose_scope._RUN[0]
            pauses: List[List[float]] = []
            while True:                              # until half the parts are in
                at = time.perf_counter()
                let_events_run(run.app)
                took = (time.perf_counter() - at) * 1000
                if took >= PAUSE_MS:
                    pauses.append([round(at - began, 2), round(took, 1)])
                res = levels.result
                if res is not None and res.total and res.done * 2 >= res.total:
                    break
                if task is None or task.isFinished() or time.perf_counter() - began > run.most_s:
                    raise RuntimeError("the run ended before half its parts were in")
                time.sleep(0.001)
            half = res.done
            measured = prose_scope.MEASURED[0]
            asked = time.perf_counter()
            levels.stop()
            answered = (time.perf_counter() - asked) * 1000
            while not task.isFinished():
                time.sleep(0.0005)
            ended = (time.perf_counter() - asked) * 1000
            after_stop = prose_scope.MEASURED[0] - measured
            got = run.rest()
        got["pauses"] = pauses + got["pauses"]
        got.update(stop_ms=round(ended, 1), stop_call_ms=round(answered, 1),
                   measured_after_stop=after_stop, parts_at_stop=half,
                   longest_ms=max([p[1] for p in got["pauses"]], default=0.0),
                   pauses_50ms=len([p for p in got["pauses"] if p[1] > LONG_PAUSE_MS]),
                   before_mb=before, peak_mb=peak.peak_mb, after_mb=_rss_mb())
        got["peak_over_mb"] = round(got["peak_mb"] - before, 1)
        return got
    run.step("prose_whole_stopped", stopped)


def _child_prose(run: Run, stack: contextlib.ExitStack, path: Path, out: Path) -> None:
    """PC.4: the window, the project opened in it and its first chapter, as
    a writer comes to Prose Profile (what any chapter's opening loads, the
    spelling dictionary among it, is then not in the run's memory); then
    ``prose_whole``."""
    from src.models.project import WriterProject
    from src.ui.main_window import MainWindow
    run.app = _application()
    _isolate()
    MainWindow._startup_load_project = lambda self: None
    win = MainWindow()
    _show(win)
    run.rest()
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    index_rest(run, win)
    win.manuscript_editor.open_chapter(win.current_project.manuscript.chapters[0].id)
    run.rest()
    prose_whole(run, win)


def kept_sizes(win: Any) -> Dict[str, int]:
    """How large kept work would be, as JSON (SP.13): worked out here and
    thrown away; nothing is stored. ``marks_bytes``: the open chapter's marks,
    each as its kind, place and style kind, with a hash of each paragraph;
    ``figures_bytes``: a chapter's counts (readability and its parts);
    ``index_bytes``: every passage's words counted and names found, by a hash
    of its text, for the whole project."""
    import hashlib
    h = lambda t: hashlib.sha1(t.encode("utf-8")).hexdigest()[:16]     # noqa: E731
    ed = win.manuscript_editor.current_chapter_editor.editor
    hl = ed.writing_highlighter
    paragraphs, block = [], ed.document().begin()
    while block.isValid():
        marks = [[e.error_type.value, e.start, e.end, getattr(e, "style_kind", "")]
                 for e in hl._kept_errors.get(block.blockNumber(), [])]
        paragraphs.append([h(block.text()), marks])
        block = block.next()
    marks = json.dumps({"text": h(ed.toPlainText()), "paragraphs": paragraphs},
                       separators=(",", ":"))
    from src.utils import proofing
    r = proofing.readability(ed.toPlainText())
    figures = json.dumps({"text": h(ed.toPlainText()),
                          "readability": {k: v for k, v in vars(r).items()
                                          if isinstance(v, (int, float))} if r else {}},
                         separators=(",", ":"))
    rag = win._rag_system
    tfidf = rag.search_engine.tfidf_index if rag is not None else None
    found = getattr(getattr(rag, "knowledge_graph", None), "_names_found", (None, {}))[1]
    index = {}
    for doc_id, (text, counts) in (getattr(tfidf, "_counted", {}) or {}).items():
        index[h(text)] = {"w": {w: round(v, 4) for w, v in counts.items()},
                          "n": list(found.get(text, ()))}
    return {"marks_bytes": len(marks.encode("utf-8")), "figures_bytes": len(figures.encode("utf-8")),
            "index_bytes": len(json.dumps(index, separators=(",", ":")).encode("utf-8")),
            "index_passages": len(index)}


def _timed(work: Callable[[], Any]) -> float:
    begun = time.perf_counter()
    work()
    return round((time.perf_counter() - begun) * 1000, 1)


# ── Nothing else running ───────────────────────────────────────────────

_TESTS = re.compile(r"(^|[/\s])(pytest|py\.test)(\s|$)|-m pytest")
_HARNESS = re.compile(r"scripts/(screen_harness|harness_\w+|check_project_screens|mock_pairs)\.py")
_MODEL = re.compile(r"mlx_(lm|vlm|audio)|llama-server|llama-cli|ollama runner|vllm serve"
                    r"|scripts/(measure|score|sampling|calibrate|tension|voice|genre)_?\w*\.py")


def processes() -> List[Tuple[int, int, str]]:
    """(pid, parent, command) of everything running."""
    out = subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True,
                         text=True).stdout
    rows = []
    for line in out.splitlines():
        parts = line.split(None, 2)
        if len(parts) == 3:
            rows.append((int(parts[0]), int(parts[1]), parts[2]))
    return rows


def what_is_running(rows: Sequence[Tuple[int, int, str]], me: int) -> List[str]:
    """What would be in the times: tests, the harness, a model, another
    measuring run, a session's LanguageTool. This process, its parents and
    its children are not counted, nor a LanguageTool the writer's own app
    started."""
    parent = {pid: up for pid, up, _ in rows}
    command = {pid: text for pid, _, text in rows}
    mine, at = {me}, me
    while parent.get(at, 0) > 1 and parent[at] not in mine:
        at = parent[at]
        mine.add(at)

    def child_of_mine(pid: int) -> bool:
        seen = set()
        while pid > 1 and pid not in seen:
            if pid == me:
                return True
            seen.add(pid)
            pid = parent.get(pid, 0)
        return False
    found = []
    for pid, up, text in rows:
        if pid in mine or child_of_mine(pid):
            continue
        if _TESTS.search(text):
            found.append(f"a test run ({pid})")
        elif _HARNESS.search(text):
            found.append(f"the harness ({pid})")
        elif _MODEL.search(text):
            found.append(f"a model or a measuring run ({pid})")
        elif "languagetool" in text.lower() and "main.py" not in command.get(up, ""):
            found.append(f"LanguageTool ({pid})")
    return found


def stop_if_busy(rows: Sequence[Tuple[int, int, str]], me: int) -> None:
    found = what_is_running(rows, me)
    if found:
        raise SystemExit("measure_speed: not started, because it would time other work too: "
                         + "; ".join(found) + ". Run it again when that has ended.")


# ── Putting runs together ──────────────────────────────────────────────

def summarise(runs: Sequence[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
    """``{"step.figure": {"median", "low", "high"}}`` of several runs. A
    count that is nought in every run is left out."""
    values: Dict[str, List[float]] = {}
    for one in runs:
        figures = one["figures"]
        after = figures.get("after_revise")
        if after and after.get("results_written"):
            after["parses_a_write"] = round(after["results_parsed"] / after["results_written"], 1)
        if all(step in figures for step in WALK):
            figures["whole_walk"] = {"ms": round(sum(figures[step]["ms"] for step in WALK), 1)}
        for step, row in figures.items():
            for name, value in row.items():
                if isinstance(value, (int, float)):
                    values.setdefault(f"{step}.{name}", []).append(value)
    out = {}
    for name, got in values.items():
        if name.split(".")[1] in COUNTED and not any(got):
            continue
        out[name] = {"median": round(statistics.median(got), 1), "low": min(got),
                     "high": max(got)}
    return out


def compare(now: Dict[str, Dict[str, Any]], before: Dict[str, Dict[str, Any]],
            by: float = WORSE_BY) -> List[str]:
    """Each figure whose median is more than ``by`` worse than before, a line
    each. Times compared are those the writer waits for (not ``cpu_ms``).
    The same code measured twice differs a little, so a figure is not listed
    while it is within the runs kept before (their highest), nor when it
    moved by less than ``LEAST_MS``, or a count by less than ``LEAST_COUNT``
    (the targets' table shows a count that went from one to two)."""
    lines = []
    for sample, figures in now.items():
        for name, row in figures.items():
            step, figure = name.split(".")
            kept = before.get(sample, {})
            step = step if f"{step}.ms" in kept else CALLED.get(step, step)
            was = kept.get(f"{step}.{figure}")
            if was is None and figure in COUNTED and f"{step}.ms" in kept:
                was = {"median": 0}                  # a count of nought is left out
            if was is None or figure in ("cpu_ms", "seconds", "keys", "pauses_8ms"):
                continue
            a, b = was["median"], row["median"]
            least = LEAST.get(figure, LEAST_MS if figure.endswith("ms") else LEAST_COUNT)
            if b <= a * (1 + by) or b - a < least or b <= was.get("high", a):
                continue
            lines.append(f"{sample} {name}: {a:g} → {b:g}" + (f" (+{(b - a) / a:.0%})" if a else ""))
    return lines


def made_how(name: str, kept: Dict[str, Any], carry: bool) -> str:
    """Whether the record compared with was made with ``--kept-full``, and
    whether this run is (SP.18: the test round of 21 Dec compared a run
    without it with a record made with it, and found slowdowns that were the
    measuring's)."""
    flag = kept.get("kept_full")
    was = ("not noted (recorded before SP.18)" if flag is None
           else "with --kept-full" if flag else "without --kept-full")
    now = "with --kept-full" if carry else "without --kept-full"
    line = f"Compared with {name}, recorded {was}; this run is {now}."
    if flag is not None and bool(flag) != carry:
        line += (" NOT ALIKE: the start's figures (start_index, start_chapter and"
                 " start_chapter_after among them) measure different things.")
    return line


def against_targets(figures: Dict[str, Dict[str, Any]]) -> List[str]:
    lines = []
    for what, sample, name, most, piece in TARGETS:
        row = figures.get(sample, {}).get(name)
        if row is None:
            if sample in figures and name.split(".")[1] in COUNTED:
                row = {"median": 0, "low": 0, "high": 0}        # a count of nought is left out
            else:
                continue
        met = "met" if row["median"] <= most else "not yet"
        lines.append(f"  {what:92.92} {row['median']:>8g}  ({row['low']:g} to {row['high']:g})"
                     f"  target {most:g}  {piece}  {met}")
    return lines


def collect_places(root: Path = ROOT / "src") -> List[str]:
    """"src/ui/x.py Class.method" for every call of ``gc.collect()``."""
    import ast
    out = []

    def walk(node: Any, where: List[str], file: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                walk(child, where + [child.name], file)
                continue
            if (isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute)
                    and child.func.attr == "collect" and isinstance(child.func.value, ast.Name)
                    and child.func.value.id in gc_names):
                out.append(f"{file} {'.'.join(where) or '(module)'}")
            walk(child, where, file)
    for path in sorted(root.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if "collect" not in text or not re.search(r"\bimport gc\b", text):
            continue
        tree = ast.parse(text)
        gc_names = {a.asname or "gc" for n in ast.walk(tree) if isinstance(n, ast.Import)
                    for a in n.names if a.name == "gc"}
        walk(tree, [], str(path.relative_to(root.parent)))
    return out


def machine() -> Dict[str, Any]:
    import platform

    def ask(name: str) -> str:
        return subprocess.run(["sysctl", "-n", name], capture_output=True, text=True).stdout.strip()
    memory = ask("hw.memsize")
    return {"model": ask("hw.model") or platform.machine(),
            "chip": ask("machdep.cpu.brand_string") or platform.processor(),
            "memory_gb": round(int(memory) / 2 ** 30) if memory.isdigit() else None,
            "system": f"{platform.system()} {platform.release()}",
            "python": platform.python_version()}


# ── The parent ─────────────────────────────────────────────────────────

def _environment(home: Path) -> Dict[str, str]:
    """A child's environment: its own home, settings and temporary files,
    and no key of the writer's."""
    env = {k: v for k, v in os.environ.items()
           if not re.search(r"KEY|TOKEN|SECRET|WRITINGAID_|^QT_|^PYTHON", k)}
    env.update(HOME=str(home), QT_QPA_PLATFORM="offscreen", PYTHONHASHSEED="0",
               WRITINGAID_SCRATCH_SETTINGS=str(home / "settings"),
               WRITINGAID_MODEL_LOCK_DIR=str(home / "lock"), WRITINGAID_NO_KEYCHAIN="1",
               HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    words = Path(pwd.getpwuid(os.getuid()).pw_dir) / "nltk_data"     # a dictionary, read only
    if words.is_dir():
        env["NLTK_DATA"] = str(words)
    return env


SLOW: List[str] = []           # --slow: what each run is started under (SP.13)
CHAPTERS: List[str] = []       # --chapters: the window's run only, its chapter steps (SP.17)
CARRY: List[bool] = []         # --kept-full: the start given the window's kept work (SP.14)
PROSE: List[bool] = []         # --prose: Prose Profile's whole project only (PC.4)


def carry_kept(window_folder: Path, start_folder: Path, name: str) -> int:
    """What the window's run kept (``~/.creativeos/kept``) put in the start's
    home, under the key of the start's copy of the project, as a writer's next
    day finds it. Returns how many files."""
    import hashlib
    src = window_folder / "home" / ".creativeos" / "kept"
    if not src.is_dir():
        return 0
    key = lambda path: hashlib.sha1(str(path.resolve()).encode("utf-8")).hexdigest()[:16]  # noqa: E731
    was, now = key(window_folder / "project" / name), key(start_folder / "project" / name)
    dest = start_folder / "home" / ".creativeos" / "kept"
    dest.mkdir(parents=True, exist_ok=True)
    n = 0
    for folder in src.iterdir():
        if folder.is_dir():
            shutil.copytree(folder, dest / (now if folder.name == was else folder.name),
                            dirs_exist_ok=True)
            n += len(list(folder.glob("*.json")))
    return n


def slow_prefix() -> List[str]:
    """``taskpolicy -b`` on macOS: the run held to the slow cores. A stand-in
    for a slower computer, not a Chromebook."""
    if sys.platform != "darwin" or shutil.which("taskpolicy") is None:
        raise SystemExit("measure_speed: --slow needs macOS's taskpolicy; nothing was run.")
    return ["taskpolicy", "-b"]


def one_run(which: str, sample: Path, folder: Path, profile: str = "",
            profile_to: str = "", carry_from: Optional[Path] = None) -> Dict[str, Any]:
    """One process on its own copy of the built ``sample``; its report.
    ``carry_from``: a window run's folder whose kept work this run starts with."""
    home = folder / "home"
    for name in ("home", "home/settings", "home/lock", "out"):
        (folder / name).mkdir(parents=True, exist_ok=True)
    check_home(str(home))
    copy = folder / "project"
    shutil.copytree(sample.parent, copy)
    if carry_from is not None:
        print(f"  kept work carried over: {carry_kept(carry_from, folder, sample.name)} files",
              flush=True)
    report, log = folder / "report.json", folder / "log.txt"
    with open(log, "w", encoding="utf-8") as f:
        code = subprocess.run(
            [*SLOW, sys.executable, str(Path(__file__).resolve()), "--child", which, "--project",
             str(copy / sample.name), "--out", str(folder / "out"), "--report", str(report),
             "--profile", profile, "--profile-to", profile_to, *CHAPTERS],
            env=_environment(home), stdout=f, stderr=subprocess.STDOUT, cwd=str(ROOT)).returncode
    if code or not report.exists():
        tail = "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-15:])
        raise SystemExit(f"measure_speed: a run stopped (code {code}); its last words:\n{tail}")
    got = json.loads(report.read_text(encoding="utf-8"))
    got["log"] = log.read_text(encoding="utf-8", errors="replace")
    return got


def measure(samples: Sequence[str], runs: int, scratch: Path) -> Dict[str, Any]:
    """Every sample, ``runs`` times over, taking turns so that a slow minute
    is shared out."""
    import speed_samples
    built = {name: _build_sample(name, scratch) for name in samples}
    got: Dict[str, List[Dict[str, Any]]] = {name: [] for name in samples}
    begun = time.time()
    for turn in range(runs):
        for name in samples:
            stop_if_busy(processes(), os.getpid())
            whole: Dict[str, Any] = {}
            # The start opens the project as the window left it: a project in
            # use, its results file full.
            left = scratch / f"{name}-{turn}-window" / "project" / built[name][0].name
            for which, source in ((("prose", built[name][0]),) if PROSE
                                  else (("change", built[name][0]),) if name == CHANGED_TO
                                  else (("window", built[name][0]),) if CHAPTERS
                                  else (("window", built[name][0]), ("start", left))):
                folder = scratch / f"{name}-{turn}-{which}"
                carry = (scratch / f"{name}-{turn}-window") if CARRY and which == "start" else None
                one = one_run(which, source, folder, carry_from=carry)
                for key in ("figures", "who", "pauses", "failed"):
                    whole.setdefault(key, {}).update(one[key])
                whole["results_file_bytes"] = max(whole.get("results_file_bytes", 0),
                                                  one["results_file_bytes"])
                asked = re.findall(r"\[speed\] the network.*", one["log"])
                if asked:
                    whole["network"] = len(asked)
            for which in ("window", "start", "change", "prose"):
                shutil.rmtree(scratch / f"{name}-{turn}-{which}", ignore_errors=True)
            got[name].append(whole)
            first = ("prose_whole" if PROSE else "change_open" if name == CHANGED_TO
                     else "window_built")
            print(f"  run {turn + 1} of {runs}, {name}: {TITLES[first].split('(')[0].lower().strip()} "
                  f"{whole['figures'].get(first, {}).get('ms', '?')} ms "
                  f"({time.time() - begun:.0f} s so far)", flush=True)
    out = {}
    for name in samples:
        middle = sorted(got[name], key=lambda r: r["figures"].get("after_typing", {})
                        .get("longest_ms", 0))[len(got[name]) // 2]
        out[name] = {
            "what": dict(speed_samples.SAMPLES[name], **built[name][1]),
            "results_file_bytes": round(statistics.median(
                r["results_file_bytes"] for r in got[name])),
            "figures": summarise(got[name]),
            "heavy_when_built": got[name][0]["figures"].get("window_built", {}).get("heavy_names"),
            "pauses": {k: middle["pauses"][k] for k in ("after_revise", "after_typing",
                                                        "after_start", "prose_whole",
                                                        "prose_whole_stopped")
                       if k in middle["pauses"]},
            "who": got[name][0]["who"],
            "failed": {k: v for r in got[name] for k, v in r["failed"].items()},
            "network_refused": got[name][0].get("network", 0)}
    return out


def _build_sample(name: str, scratch: Path) -> Tuple[Path, Dict[str, int]]:
    """Built in a process of its own, with a scratch home (building a
    project is the app's own code)."""
    home = scratch / "builder"
    home.mkdir(parents=True, exist_ok=True)
    code = ("import json, sys; sys.path.insert(0, sys.argv[1]); import speed_samples as s; "
            "from src.models.project import WriterProject as W; "
            "p = s.build(sys.argv[2], sys.argv[3]); "
            "print(json.dumps([str(p), s.sizes(W.load_project(str(p)))]))")
    done = subprocess.run([sys.executable, "-c", code, str(ROOT / "scripts"), name,
                           str(scratch / "samples" / name)], env=_environment(home),
                          capture_output=True, text=True, cwd=str(ROOT))
    if done.returncode:
        raise SystemExit(f"measure_speed: the {name} sample could not be built:\n{done.stderr}")
    path, sizes = json.loads(done.stdout.strip().splitlines()[-1])
    if name == CHANGED_TO:
        over, _sizes = _build_sample(OVER, scratch)
        shutil.copytree(over.parent, Path(path).parent / OVER)
    return Path(path), sizes


def report(result: Dict[str, Any]) -> str:
    """Every step of every sample, a table each."""
    lines = []
    for sample, data in result.items():
        what, figures = data["what"], data["figures"]
        lines += ["", f"{sample}: {what['chapters']} chapters of {what['words_in_all']:,} words in "
                      f"all, {what['people']} people, {what['events']} events; results file "
                      f"{data['results_file_bytes'] / 1024:,.0f} KB",
                  f"  {'step':<19}{'median ms':>10}{'lowest':>9}{'highest':>9}   beside it"]
        for step, _words in STEPS:
            row = figures.get(f"{step}.ms")
            if row is None:
                continue
            beside = [f"{name.split('.')[1]} {r['median']:g}" for name, r in figures.items()
                      if name.startswith(step + ".") and name.split(".")[1]
                      not in ("ms", "cpu_ms", "keys")]
            lines.append(f"  {step:<19}{row['median']:>10g}{row['low']:>9g}{row['high']:>9g}   "
                         + ", ".join(beside))
        for step, why in data["failed"].items():
            lines.append(f"  could not be timed: {step} ({why})")
        if data["network_refused"]:
            lines.append(f"  the network was asked for {data['network_refused']} times and refused")
    return "\n".join(lines)


def record(result: Dict[str, Any], name: str, runs: int, path: Path = BASELINE) -> None:
    """Keep the figures: the first time as the baseline, after that under a
    piece's name beside it. The baseline is never replaced."""
    stored = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if name == "baseline":
        if stored:
            raise SystemExit("measure_speed: there is a baseline already, and it is kept. "
                             "Record these under the piece's name (--record SP.2).")
        stored = {"what": "Figures of scripts/measure_speed.py (docs/publishing/speed.md). Times "
                          "in ms. The baseline is never replaced; each piece's are under \"after\".",
                  "date": time.strftime("%Y-%m-%d"), "machine": machine(), "runs": runs,
                  "targets": [dict(what=w, sample=s, figure=f, at_most=m, piece=p)
                              for w, s, f, m, p in TARGETS],
                  "no_worse": [dict(sample=s, figure=f) for s, f in NO_WORSE],
                  "gc_collect": collect_places(), "samples": result, "after": {}}
    else:
        if not stored:
            raise SystemExit("measure_speed: there is no baseline yet (--record baseline).")
        stored["after"].setdefault(name, {"samples": {}})
        stored["after"][name].update(date=time.strftime("%Y-%m-%d"), runs=runs,
                                     kept_full=bool(CARRY))   # SP.18: how it was made
        for sample, data in result.items():
            stored["after"][name]["samples"][sample] = {
                k: v for k, v in data.items() if k != "who"}
    path.write_text(_compact(stored), encoding="utf-8")


def _compact(data: Any) -> str:
    """JSON with each figure's three numbers on one line."""
    text = json.dumps(data, indent=1, ensure_ascii=False)
    text = re.sub(r"\{\s+\"median\": ([^,]+),\s+\"low\": ([^,]+),\s+\"high\": ([^\s]+)\s+\}",
                  r'{"median": \1, "low": \2, "high": \3}', text)
    return re.sub(r"\[\s+([\d.]+),\s+([\d.]+)\s+\]", r"[\1, \2]", text) + "\n"


def _profile(step: str, sample: str, scratch: Path) -> None:
    import pstats
    if step not in TITLES:
        raise SystemExit(f"measure_speed: no step is called {step!r} (--list names them).")
    path, _sizes = _build_sample(sample, scratch)
    keep = Path(tempfile.gettempdir()) / f"speed-{sample}-{step}.prof"
    which = (step.split("_")[0] if step.startswith(("start_", "change_", "prose_"))
             else "window")
    one_run(which, path, scratch / "profile", step, str(keep))
    print(f"{TITLES[step]}, {sample}. The profiler slows the code it watches: use the shares.")
    stats = pstats.Stats(str(keep))
    stats.sort_stats("cumulative").print_stats(45)
    print(f"The whole profile: {keep}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    import speed_samples
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--samples", nargs="+", choices=list(speed_samples.SAMPLES),
                    default=list(speed_samples.SAMPLES))
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--against", default="baseline", help="baseline, or a piece's name")
    ap.add_argument("--record", default="", help="baseline, or a piece's name")
    ap.add_argument("--save", default="", help="also write the whole result to this file")
    ap.add_argument("--profile", default="", metavar="STEP")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--kept-full", action="store_true",
                    help="the start process begins with what the window's run kept (SP.14)")
    ap.add_argument("--slow", action="store_true",
                    help="each run held to the slow cores (macOS): a stand-in for a slow computer")
    ap.add_argument("--prose", action="store_true",
                    help="Prose Profile only: the whole project measured, and the same stopped "
                         "halfway (PC.4)")
    ap.add_argument("--chapters", action="store_true",
                    help="the window's run only, up to its chapters, a key typed and a switch of "
                         "subproject (SP.17): a short measuring of opening chapters")
    for hidden in ("--child", "--project", "--out", "--report", "--profile-to"):
        ap.add_argument(hidden, default="", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if args.chapters:
        CHAPTERS[:] = ["--chapters"]
    if args.child:
        _child(args.child, args)
        return 0
    if args.list:
        for name, words in STEPS:
            print(f"{name:<19} {words}")
        return 0
    stop_if_busy(processes(), os.getpid())
    if args.kept_full:
        CARRY[:] = [True]
    if args.prose:
        PROSE[:] = [True]
    if args.slow:
        SLOW[:] = slow_prefix()
        print("Held to the slow cores (taskpolicy -b): a rough stand-in for a slower computer, "
              "not a Chromebook.", flush=True)
    if args.record == "baseline" and BASELINE.exists():
        raise SystemExit("measure_speed: there is a baseline already, and it is kept.")
    before = None
    if args.compare:
        stored = json.loads(BASELINE.read_text(encoding="utf-8"))
        kept = stored if args.against == "baseline" else stored["after"][args.against]
        before = {s: d["figures"] for s, d in kept["samples"].items()}
        print(made_how(args.against, kept, bool(CARRY)), flush=True)
    scratch = Path(tempfile.mkdtemp(prefix="writingaid-speed-"))
    try:
        if args.profile:
            _profile(args.profile, args.samples[0], scratch)
            return 0
        result = measure(args.samples, max(1, args.runs), scratch)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    if args.save:
        Path(args.save).write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(report(result))
    figures = {s: d["figures"] for s, d in result.items()}
    print("\nThe targets:")
    print("\n".join(against_targets(figures)))
    if args.record:
        record(result, args.record, max(1, args.runs))
        print(f"Kept in {BASELINE.relative_to(ROOT)} as {args.record}.")
    if before is not None:
        worse = compare(figures, before)
        for line in worse:
            print(f"  SLOWER {line}")
        print("RESULT: " + (f"{len(worse)} figure(s) more than a fifth worse" if worse
                            else "no slower"))
        return 1 if worse else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())

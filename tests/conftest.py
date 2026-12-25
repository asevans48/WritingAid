"""Shared test fixtures."""

import os
import pwd
import tempfile
from pathlib import Path

import pytest


def _a_home_of_its_own() -> None:
    """LF.29: first of all, before anything of the app is imported. Every
    process of a run was given the same scratch home (``tests/own_home.py``)."""
    import sys
    root = str(Path(__file__).resolve().parent.parent)
    if root not in sys.path:
        sys.path.insert(0, root)
    from tests import own_home
    own_home.take()


_a_home_of_its_own()


def _keep_qsettings_out_of_the_writers_preferences() -> None:
    """On macOS a ``QSettings("WritingAid", "…")`` is a plist in the real
    ``~/Library/Preferences`` whatever HOME says, so tests were changing the
    writer's own window and chat layout (found 30 Nov, when four parallel
    workers fought over one file). Every test process gets its own scratch
    folder of INI files instead; the app itself is unchanged. Since 12 Dec
    the folder is also put in the environment, so a test's child process
    (``python -c …``, which never loads this file) is redirected too when
    it imports ``src`` (``src/utils/scratch_settings.py``)."""
    import sys
    root = str(Path(__file__).resolve().parent.parent)
    if root not in sys.path:
        sys.path.insert(0, root)
    # Each process its own folder (parallel workers must not share one),
    # named before ``src`` is imported so its own hook takes this one.
    folder = tempfile.mkdtemp(prefix="writingaid-qsettings-")
    os.environ["WRITINGAID_SCRATCH_SETTINGS"] = folder
    from src.utils import scratch_settings
    scratch_settings.apply(folder)


_keep_qsettings_out_of_the_writers_preferences()


def _where_things_went_is_said() -> None:
    """The app says once, at its first start, where the tabs went (E.2b) on
    the status bar. Here it is said already, so it never lands in the middle
    of a test of something else on that bar."""
    from PyQt6.QtCore import QSettings
    QSettings("WritingAid", "WindowGeometry").setValue("layout/told", "tabs tools")


_where_things_went_is_said()


def _take_turns_as_the_app_does() -> None:
    """SP.10: in the app a thread in the background keeps its turn for half a
    millisecond (``main.py``). With Python's own five, two threads that can
    meet badly seldom do, and a test would pass by luck."""
    from src.utils import fair_turns
    fair_turns.begin()


_take_turns_as_the_app_does()


def _look_through_parts_with_care() -> None:
    """Seventy test files look through a window with ``findChildren``, and one
    ended its worker (20 Dec): Qt had made something else where a label of its
    own had been. As ``kind_words.kids`` does for the app, whose code may not lean on this: a
    test refuses ``findChildren`` there. The plain one stays at
    ``QObject._plain_find_children``."""
    from PyQt6.QtCore import QObject
    if hasattr(QObject, "_plain_find_children"):
        return
    plain = QObject._plain_find_children = QObject.findChildren

    def find(self, kind=QObject, *args, **kwargs):
        found = plain(self, kind, *args, **kwargs)
        kinds = kind if isinstance(kind, tuple) else (kind,)
        if not all(isinstance(k, type) and issubclass(k, QObject) for k in kinds):
            return found
        return [w for w in found if any(w.inherits(k.__name__) for k in kinds)]
    QObject.findChildren = find


_look_through_parts_with_care()


def _share_dictionary_data() -> None:
    """Tests run with HOME set to a scratch folder, which hides the WordNet
    data installed in the user's real ``~/nltk_data``. That data is a
    read-only dictionary, not the writer's work, so let the tests find it.
    Without it the WordNet tests fail for a reason unrelated to the code."""
    if os.environ.get("NLTK_DATA"):
        return
    try:
        real_home = Path(pwd.getpwuid(os.getuid()).pw_dir)
    except Exception:
        return
    data = real_home / "nltk_data"
    if data.is_dir() and Path.home() != real_home:
        os.environ["NLTK_DATA"] = str(data)
        try:
            import nltk
            if str(data) not in nltk.data.path:
                nltk.data.path.insert(0, str(data))
        except Exception:
            pass


_share_dictionary_data()


def _share_languagetool_program() -> None:
    """The same for LanguageTool: with a scratch HOME, a test that starts it
    would download it again (about 260 MB) into the scratch folder. Point
    language_tool_python at the copy already installed in the real
    ``~/.cache`` (a program, not the writer's work)."""
    if os.environ.get("LTP_PATH"):
        return
    try:
        real_home = Path(pwd.getpwuid(os.getuid()).pw_dir)
    except Exception:
        return
    installed = real_home / ".cache" / "language_tool_python"
    if installed.is_dir() and any(installed.glob("LanguageTool-*")) \
            and Path.home() != real_home:
        os.environ["LTP_PATH"] = str(installed)


_share_languagetool_program()


def _own_model_lock_folder() -> None:
    """M.1: the on-device model lock lives in the tests' own temporary folder,
    never at the real path the app and the scripts share, so a test can
    never block (or be blocked by) a real model run."""
    import tempfile
    os.environ["WRITINGAID_MODEL_LOCK_DIR"] = tempfile.mkdtemp(prefix="model-lock-")


_own_model_lock_folder()


def _light_theme() -> None:
    """N.1: every test draws in Light, whatever the writer chose in View ▸
    Theme (a subprocess on macOS would otherwise read their real setting).
    A test of Nocturne starts its own process with WRITINGAID_THEME set."""
    os.environ["WRITINGAID_THEME"] = "light"


_light_theme()


def _no_editor_built_ahead() -> None:
    """SP.17: no chapter editor is built ahead in quiet moments, so no test
    depends on a moment; ``tests/test_spare_editor.py`` turns it on."""
    os.environ["WRITINGAID_SPARE_EDITOR"] = "off"


_no_editor_built_ahead()


# N.12: as in the app, emoji take the icon font where a widget lists it,
# not Qt's colour emoji segmenter (src/ui/icons.py). Set before any
# QApplication exists; subprocesses inherit it.
os.environ.setdefault("QT_DISABLE_EMOJI_SEGMENTER", "1")


def _no_collection_while_restyling() -> None:
    """D.19 found: the app's style sheet is set again by every main window a
    test builds (``MainWindow.__init__``) and by fixtures that put the old
    one back. Qt then walks every widget it has, from a list made before the
    walk; Python code runs during the walk (widgets made in Python see the
    style change), and if Python's collector runs then, it can free a
    widget an earlier test left in a reference cycle, which is still on
    Qt's list: Qt reads freed memory and the run stops with a segmentation
    fault in ``QApplication::setStyle`` (seen 28 Nov and in D.19's runs, at
    random, more often the longer the run). The app sets its style sheet
    once, at start, so this is the tests' churn of windows: the collector
    waits while the style sheet is set (with it waiting, a group of eleven
    test files that had crashed in 9 runs of 16 passed 3 runs of 3)."""
    try:
        import gc
        from PyQt6.QtWidgets import QApplication
    except Exception:
        return
    original = QApplication.setStyleSheet
    if getattr(original, "_waits_for_collector", False):
        return

    def set_style_sheet(self, sheet):
        was = gc.isenabled()
        gc.disable()
        try:
            return original(self, sheet)
        finally:
            if was:
                gc.enable()
    set_style_sheet._waits_for_collector = True
    QApplication.setStyleSheet = set_style_sheet


_no_collection_while_restyling()


def _run_guards() -> None:
    """S.2: no test loads a real model, and no LanguageTool server outlives
    the test process that started it (``tests/run_guards.py``)."""
    from tests import run_guards
    run_guards.install_model_guard()
    run_guards.install_languagetool_guard()
    if not os.environ.get(run_guards.RUN_FILE_ENV):
        # The first process of the run (the controller under -n 4) names a
        # file every worker adds its servers to; it sweeps them at the end.
        fd, path = tempfile.mkstemp(prefix="writingaid-lt-servers-", suffix=".txt")
        os.close(fd)
        os.environ[run_guards.RUN_FILE_ENV] = path
        run_guards.owns_run_file = path


_run_guards()


def pytest_sessionfinish(session, exitstatus):
    """S.2: stop the LanguageTool servers this run started that are still
    running (by their recorded ids and start times; never the writer's)."""
    from tests import run_guards
    run_guards.sweep(list(run_guards.recorded))
    path = getattr(run_guards, "owns_run_file", "")
    if path:
        run_guards.sweep(run_guards.read_run_file(path))
        try:
            os.remove(path)
        except OSError:
            pass
    run_guards.finish_watchers()


def _close_windows(every: bool) -> None:
    """Delete the windows a test asked to have deleted, or ``every`` window.

    ``deleteLater`` waits for Qt's own loop, which tests never run
    (``processEvents`` does not do it), and a window only closed stays while
    anything refers to it. So all of them lived to the end of the run: a
    third of the way through, one worker held 779 windows, 18,876 widgets,
    and each test that sets the app's style sheet walked them all, five
    seconds at its start and five at its end. They go one at a time here;
    one whose thread is still running is left."""
    import sys
    widgets = sys.modules.get("PyQt6.QtWidgets")
    app = widgets.QApplication.instance() if widgets is not None else None
    if app is None:
        return
    from PyQt6 import sip
    from PyQt6.QtCore import QEvent, QThread
    later = QEvent.Type.DeferredDelete.value
    for window in app.topLevelWidgets():
        # Only a widget Python made says when it has gone (with the window
        # before it); asking one of Qt's own, a list's popup, would read
        # freed memory. Those go with the window they belong to.
        if not sip.ispycreated(window) or sip.isdeleted(window):
            continue
        if any(t.isRunning() for t in window.findChildren(QThread)):
            continue
        if every:
            window.deleteLater()
        app.sendPostedEvents(window, later)


@pytest.fixture(autouse=True, scope="session")
def _one_application():
    """LF.15: made before the first test and never let go, as in the app
    (``tests/one_app.py``). The tests made and ended one for each file or
    test. Where one was last held in a ring, Python might let it go in a
    thread (a stand-in server's), and PyQt then asks Qt to delete it later:
    the next test to run such deletions was left with no application, and
    its worker ended (24 Dec, two tests)."""
    from tests import one_app
    return one_app.one_app()


@pytest.fixture(autouse=True, scope="module")
def _no_window_outlives_its_file():
    """Shared, so set up before the file's own fixtures and put away after
    them: none can still want a window. Then the application's look (sheet,
    font, colours) is taken off, which used to go with the application."""
    yield
    _close_windows(every=True)
    from tests import one_app
    one_app.finish_deleting()
    one_app.as_made()


@pytest.fixture(autouse=True)
def _windows_let_go_are_closed():
    """After the test file's own fixtures have put their windows away."""
    yield
    _close_windows(every=False)


@pytest.fixture(autouse=True)
def _panel_width_forgotten():
    """LF.13: the app remembers the width the panel was dragged to. A test
    starts as an app whose panel was never dragged. ``QSettings`` is taken
    before the test: one that puts a broken one in its place still has it
    there when this clears up (LF.14)."""
    from PyQt6.QtCore import QSettings
    yield
    import sys
    if "src.ui.panel_width" in sys.modules:
        QSettings("WritingAid", "WindowGeometry").remove("write_panel")


@pytest.fixture(autouse=True)
def _no_key_left_held():
    """``QTest.keyClick(w, key, Ctrl)`` leaves Ctrl down for Qt until the next
    key. The test after it, in whatever file came next in that process, then
    had every click on the list read as Ctrl-click, which opens nothing
    (20 Dec: two tests of the list failed in a full run, never alone)."""
    yield
    import sys
    widgets = sys.modules.get("PyQt6.QtWidgets")
    app = widgets.QApplication.instance() if widgets is not None else None
    if app is None or not isinstance(app, widgets.QApplication) or not app.keyboardModifiers().value:
        return
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    box = widgets.QWidget()
    QTest.keyRelease(box, Qt.Key.Key_Control)
    box.deleteLater()


_raised_in_qt: list = []


def _say_what_qt_was_told() -> None:
    """An error in something Qt calls (a click, a timer) stops the app: PyQt
    aborts, and here that took a whole worker with it and lost the reason.
    With a hook of our own it is kept, and the test running then fails."""
    import sys
    import traceback

    def hook(kind, error, trace) -> None:
        said = "".join(traceback.format_exception(kind, error, trace))
        sys.__stderr__.write(said)
        _raised_in_qt.append(said)
    sys.excepthook = hook


_say_what_qt_was_told()


@pytest.fixture(autouse=True)
def _nothing_raised_in_qt(request):
    """This would have closed the app. (The error may be a timer an earlier
    test left behind: the traceback says whose.)"""
    yield
    said = list(_raised_in_qt)
    _raised_in_qt.clear()
    if said and "raised_in_qt" not in request.fixturenames:
        pytest.fail("an error inside Qt, which stops the app:\n" + "\n".join(said),
                    pytrace=False)


@pytest.fixture
def raised_in_qt():
    """The errors raised in something Qt called, for a test that means them."""
    return _raised_in_qt


@pytest.fixture(autouse=True)
def _no_real_model(request):
    """S.2: a test that reaches a real model loader fails, even when the
    code under test caught the guard's error. A test proving the guard asks
    for ``refused_model_loads``."""
    from tests import run_guards
    run_guards.take_attempts()
    yield
    got = run_guards.take_attempts()
    if got and "refused_model_loads" not in request.fixturenames:
        pytest.fail("\n".join(got), pytrace=False)


@pytest.fixture
def refused_model_loads():
    """The real model loads the guard refused during this test."""
    from tests import run_guards
    return run_guards.attempts


@pytest.fixture(autouse=True)
def _nobody_changes_a_shared_copy(request):
    """SP.3: a test fails when the code under it tried to change the shared
    copy of a stored file (``read_cache``), even when the error was caught.
    A test proving the refusal asks for ``refused_changes``."""
    import sys
    cache = sys.modules.get("src.data.read_cache")
    if cache is not None:
        cache.refused.clear()
    yield
    cache = sys.modules.get("src.data.read_cache")
    got = list(cache.refused) if cache is not None else []
    if got and "refused_changes" not in request.fixturenames:
        pytest.fail("\n".join(got), pytrace=False)


@pytest.fixture
def refused_changes():
    """The changes to a shared copy refused during this test."""
    from src.data import read_cache
    return read_cache.refused


@pytest.fixture(autouse=True)
def _model_lock_let_go():
    """A test that loaded a fake on-device model leaves no lock held, no
    watcher running and no app role behind."""
    yield
    import sys
    lock = sys.modules.get("src.ai.device_lock")
    if lock is not None:
        lock.release()
        lock.set_notifier(None)
        lock.set_role("script", "")
        lock.configure(no_wait=False)
        lock._cancelled_at = -1e9


def _drop_deleted_tasks() -> None:
    """Forget background tasks whose Qt object is gone."""
    try:
        from PyQt6 import sip
        from src.ui import background
    except Exception:
        return
    for task in list(background._RUNNING):
        if sip.isdeleted(task):
            background._RUNNING.discard(task)


@pytest.fixture(autouse=True)
def _no_deleted_background_tasks():
    """A finished background Task is held in ``background._RUNNING`` until
    its "finished, let go" message is delivered, which needs events to run.
    A test that ran none, and whose Task went with its owner, left a later
    test that waits on ``_RUNNING`` with "wrapped C/C++ object of type Task
    has been deleted": forget such tasks before and after every test."""
    _drop_deleted_tasks()
    yield
    _drop_deleted_tasks()


@pytest.fixture(autouse=True)
def _isolated_critique_history(tmp_path, monkeypatch):
    """Critique runs record history; keep it out of the user's home folder."""
    import src.data.critique_history as ch
    monkeypatch.setattr(ch, "history_path", lambda project: tmp_path / "critique_history.json")


@pytest.fixture(autouse=True)
def _isolated_rephrase_database(tmp_path, monkeypatch):
    """Ratings and logged rewrites go to a throwaway database, never the
    user's real one (data collection may be switched on)."""
    import src.data.rephrase_database as rd
    monkeypatch.setattr(rd, "_instance", rd.RephraseDatabase(tmp_path / "rephrase_test.db"))


@pytest.fixture(autouse=True)
def _no_personal_avoid_list(monkeypatch):
    """The writer's own avoided phrases live in their settings; tests use none."""
    import src.ai.rewrite_quality as rq
    monkeypatch.setattr(rq, "avoid_phrases", lambda: [])


@pytest.fixture(autouse=True)
def _no_model_for_background_review(monkeypatch):
    """Editors review light repeats with the configured model in the
    background; tests never load the writer's real model."""
    import src.ai.word_suggest as ws
    monkeypatch.setattr(ws, "get_llm", lambda: None)


@pytest.fixture(autouse=True)
def _isolated_companion_state(tmp_path, monkeypatch):
    """The writing companion remembers sessions; keep that out of the
    user's home folder."""
    import src.data.companion_state as cs
    monkeypatch.setattr(cs, "state_path", lambda project: tmp_path / "companion_state.json")


@pytest.fixture(autouse=True)
def _isolated_window_geometry(tmp_path, monkeypatch):
    """Window positions (ui_kit.remember_geometry) go to a throwaway file,
    never the writer's real settings."""
    try:
        from PyQt6.QtCore import QSettings
        import src.ui.ui_kit as kit
    except Exception:
        return
    path = str(tmp_path / "window_geometry.ini")
    monkeypatch.setattr(kit, "_settings", lambda: QSettings(path, QSettings.Format.IniFormat))


@pytest.fixture(autouse=True)
def _no_notice_left_for_the_next_window():
    """A test of a damaged file leaves its notice waiting when no window is
    there to show it, and the next window made in this process opened it as a
    box: in front of another test's keys (found in E.11: Ctrl+K went nowhere)."""
    yield
    from src.data import safe_store
    safe_store._pending.clear()


@pytest.fixture(autouse=True)
def _american_spelling_by_default():
    """The British / period spelling settings start off in every test (and
    never read the writer's real settings)."""
    from src.utils import spelling_auto
    from src.utils import spelling_varieties as sv
    sv.set_for_session(False, False)
    spelling_auto.set_for_session(None)          # each project's own (P.5)
    yield
    sv.set_for_session(False, False)
    spelling_auto.set_for_session(None)


@pytest.fixture(autouse=True)
def _fresh_model_verdicts():
    """The flag and repetition judges remember verdicts in memory; one
    test's "intended word" must not leak into the next."""
    try:
        from src.ai import flag_judge, repetition_judge
    except Exception:
        yield
        return
    flag_judge._CACHE.clear()
    repetition_judge._CACHE.clear()
    from src.utils import proof_store
    proof_store.clear()                 # a model's stored corrections
    yield
    flag_judge._CACHE.clear()
    repetition_judge._CACHE.clear()


@pytest.fixture(autouse=True)
def _isolated_critique_resume(tmp_path, monkeypatch):
    """A stopped critique's finished reports: beside a saved project (a
    temporary folder in tests); an unsaved one's go to a temporary folder."""
    import src.data.critique_resume as cr
    original = cr.resume_path

    def path(project):
        if getattr(project, "project_path", ""):
            return original(project)
        return tmp_path / "critique_resume" / "unsaved.json"
    monkeypatch.setattr(cr, "resume_path", path)


@pytest.fixture(autouse=True)
def _isolated_readiness_file(tmp_path, monkeypatch):
    """The readiness file (route, and later readiness results) sits beside a
    saved project, which tests keep in temporary folders; an unsaved one
    would go to the home folder, so send it to a temporary one."""
    import src.data.readiness_state as rs
    original = rs.readiness_path

    def path(project):
        if getattr(project, "project_path", ""):
            return original(project)
        return tmp_path / "readiness" / "unsaved.json"
    monkeypatch.setattr(rs, "readiness_path", path)


@pytest.fixture(autouse=True)
def _isolated_job_file(tmp_path, monkeypatch):
    """The job file (8.1b) sits beside a saved project, which tests keep in
    temporary folders; an unsaved one's goes to a temporary folder. The
    crash log goes there too, and no test keeps the Mac awake for real."""
    import src.data.job_store as js
    original = js.path

    def path(project):
        if getattr(project, "project_path", ""):
            return original(project)
        return tmp_path / "jobs" / "unsaved.json"
    monkeypatch.setattr(js, "path", path)
    import src.ai.book_check_job as bcj
    monkeypatch.setattr(bcj, "crash_log_path", lambda: tmp_path / "crash.log")
    monkeypatch.setattr(bcj, "AWAKE_COMMAND", None)


@pytest.fixture(autouse=True)
def _isolated_genre_baseline(tmp_path, monkeypatch):
    """The genre baseline (P.3) is read from the home folder; tests start
    with none, in a temporary folder, so checks keep their fixed figures."""
    import src.ai.genre_baseline as gb
    monkeypatch.setattr(gb, "baseline_path", lambda: tmp_path / "genre_baseline.json")
    gb._LOADED.update(key=None, data={})
    import src.data.conlit_loader as cl        # and no CONLIT unless a test puts one there
    monkeypatch.setattr(cl, "_CONLIT_PATH_HINT_FILE", tmp_path / "conlit_path.txt")
    monkeypatch.setattr(cl, "_DEFAULT_LOCAL_CONLIT_DIR", tmp_path / "conlit")
    monkeypatch.setattr(cl, "_CONLIT_CACHE_FILE", tmp_path / "conlit_stats.json")


@pytest.fixture(autouse=True)
def _isolated_writing_habit(tmp_path, monkeypatch):
    """The writing habit (H.1): the day record goes to a temporary file, and
    the goals and nudge switch to a throwaway settings store, never the
    writer's ``~/.creativeos``. Every test starts with no goal."""
    import src.data.writing_habit as wh
    monkeypatch.setattr(wh, "habit_path", lambda: tmp_path / "writing_habit.json")

    class _Settings(dict):
        def get(self, key, default=None):
            return dict.get(self, key, default)

        def set(self, key, value):
            self[key] = value

        def update(self, *a, **kw):
            dict.update(self, *a, **kw)

    store = _Settings()
    monkeypatch.setattr(wh, "_config", lambda: store)


@pytest.fixture(autouse=True)
def _isolated_found_marks(tmp_path, monkeypatch):
    """X.5: the app's log of what was found goes to a temporary file, and
    its tick to a throwaway settings store (off), never the writer's
    ``~/.creativeos``. No reply is carried from one test to the next."""
    import src.ai.retrieval.marks as fm
    monkeypatch.setattr(fm, "log_path", lambda: tmp_path / "found_log.jsonl")

    class _Settings(dict):
        def get(self, key, default=None):
            return dict.get(self, key, default)

        def set(self, key, value):
            self[key] = value

        def update(self, *a, **kw):
            dict.update(self, *a, **kw)

    store = _Settings()
    monkeypatch.setattr(fm, "_config", lambda: store)
    fm._reset_for_tests()
    import src.ai.retrieval.tune as tn       # X.8: nothing learned carried between tests
    tn._reset_for_tests()
    yield
    fm._reset_for_tests()
    tn._reset_for_tests()


@pytest.fixture(autouse=True)
def _isolated_sampling_log(tmp_path, monkeypatch):
    """T.1: the sampling log (and the baseline beside it) go to a temporary
    folder, never the writer's ``~/.creativeos``; the log is off unless a
    test turns it on, and no recording is carried between tests. T.1b:
    the two ticks (off) and the question's limits likewise."""
    import src.ai.sampling.log as slog
    from src.ai.sampling import capture as scap
    monkeypatch.setattr(slog, "log_path", lambda: tmp_path / "sampling" / "sampling_log.jsonl")
    monkeypatch.setattr(slog, "_FORCED", None)
    # T.1b: the two ticks in a throwaway settings store (off), and the
    # question's limits in a temporary file, from a fresh session.
    from src.ai.sampling import switches as ssw
    import src.ai.asking as asking

    class _Settings(dict):
        def get(self, key, default=None):
            return dict.get(self, key, default)

        def set(self, key, value):
            self[key] = value

        def update(self, *a, **kw):
            dict.update(self, *a, **kw)

    store = _Settings()
    monkeypatch.setattr(ssw, "_config", lambda: store)
    monkeypatch.setattr(asking, "state_path", lambda: tmp_path / "sampling" / "asking.json")
    asking._reset_for_tests()
    scap.stop()
    from src.ai.sampling import controller as sctl      # T.5: no learner, live model or answer carried
    sctl._reset_for_tests()
    yield
    scap.stop()
    sctl._reset_for_tests()
    asking._reset_for_tests()


@pytest.fixture(autouse=True)
def _isolated_meaning(tmp_path, monkeypatch):
    """X.7: finding by meaning is Off (a throwaway settings store), its
    vectors go to a temporary folder, never the writer's ``~/.creativeos``,
    and no embedder, index or background run is carried between tests."""
    import src.ai.retrieval.meaning as mn
    monkeypatch.setattr(mn, "store_root", lambda: tmp_path / "meaning")
    monkeypatch.setattr(mn, "hub_root", lambda: tmp_path / "hf_hub")

    class _Settings(dict):
        def get(self, key, default=None):
            return dict.get(self, key, default)

        def set(self, key, value):
            self[key] = value

        def update(self, *a, **kw):
            dict.update(self, *a, **kw)

    store = _Settings()
    monkeypatch.setattr(mn, "_config", lambda: store)
    mn._reset_for_tests()
    monkeypatch.setattr(mn, "SYNC", False)
    yield
    mn._reset_for_tests()


@pytest.fixture(autouse=True)
def _isolated_embedding_models(tmp_path, monkeypatch):
    """X.7b: the writer's list of embedding models is a temporary file, and
    nothing asks Hugging Face (what kind a model is, its files)."""
    import src.ai.retrieval.embedding_models as em
    monkeypatch.setattr(em, "own_path", lambda: tmp_path / "creativeos" / em.FILE)
    monkeypatch.setattr(em, "about_kind", lambda model_id, timeout=8: "")
    monkeypatch.setattr(em, "_repo_files", lambda model_id: None)
    em._reset_for_tests()
    yield
    em._reset_for_tests()


@pytest.fixture(autouse=True)
def _no_languagetool_ngram_data(tmp_path, monkeypatch):
    """LanguageTool's n-gram data (P.6) sits beside the shared LanguageTool
    program in the real cache. Tests never use it: they start with none, in
    a temporary folder, so results match the rules alone."""
    import src.utils.lt_ngrams as ng
    monkeypatch.setattr(ng, "ngram_root", lambda: tmp_path / "lt_ngrams")


@pytest.fixture(autouse=True)
def _isolated_voice_groups(tmp_path, monkeypatch):
    """The voice groups (V.2) are a file in ``~/.creativeos``; tests keep
    theirs in a temporary folder."""
    import src.data.voice_groups_store as vgs
    monkeypatch.setattr(vgs, "groups_path", lambda: tmp_path / "voice_groups.json")


@pytest.fixture(autouse=True)
def _no_project_kind_left_over(tmp_path, monkeypatch):
    """The open project's kind and words (F.1) start empty in every test (no
    project is current, so every screen shows a Novel's words), and the
    kind's side files (``kind.json``, ``sources.json``, written by later
    phase F pieces) go to a temporary folder for an unsaved project."""
    from src.models import project_kind as pk
    for name in ("kind_path", "sources_path"):
        original = getattr(pk, name)

        def path(project, _o=original, _n=name):
            if getattr(project, "project_path", ""):
                return _o(project)
            return tmp_path / "project_kind" / f"{_n}.json"
        monkeypatch.setattr(pk, name, path)
    pk.set_current(None)
    try:
        from src.ui import kind_words
        kind_words._STATE["active"] = False
    except Exception:
        pass
    yield
    pk.set_current(None)
    try:
        from src.ui import kind_words
        kind_words._STATE["active"] = False
    except Exception:
        pass


@pytest.fixture(autouse=True)
def _no_keychain_stand_in_left():
    """K.1: a test that handed the keychain code a stand-in
    (``credential_manager.use_keychain``) leaves none behind. Without one
    the real keychain is refused under pytest."""
    yield
    import sys
    cm = sys.modules.get("src.config.credential_manager")
    if cm is not None:
        cm.use_keychain(None)


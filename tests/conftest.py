"""Shared test fixtures."""

import os
import pwd
from pathlib import Path

import pytest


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
    """Some fixtures make the QApplication as a local
    (``QApplication.instance() or QApplication([])``) and drop it at
    teardown. When such a file runs first, the application is destroyed
    after each test, and with it any finished background Task still held in
    ``background._RUNNING`` (its "finished, let go" message never
    delivered, as no events ran). A later test that waits on ``_RUNNING``
    then failed with "wrapped C/C++ object of type Task has been deleted".
    The app keeps one QApplication for its whole life, so this happens only
    in tests: forget such tasks before and after every test."""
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

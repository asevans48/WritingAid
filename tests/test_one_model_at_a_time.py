"""M.1: one on-device model at a time on this computer.

Every test uses fake loaders and a lock folder of its own (``tmp_path``);
no real model is loaded and the real lock path is never taken."""

import os
import signal
import subprocess
import sys
import textwrap
import threading
import time
from pathlib import Path

import pytest

from src.ai import device_lock as dl
from src.ai import mlx_utils as mu

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


class FakeModel:
    pass


@pytest.fixture
def lockdir(tmp_path, monkeypatch):
    d = tmp_path / "lock"
    monkeypatch.setenv(dl.ENV_DIR, str(d))
    monkeypatch.setattr(dl, "POLL_S", 0.05)
    monkeypatch.setattr(dl, "_cancelled_at", -1e9)     # no Cancel from an earlier test
    dl.release()
    yield d
    dl.cancel_waits()
    dl.release()


@pytest.fixture
def loader(monkeypatch):
    calls = []

    def fake(model_id):
        calls.append(model_id)
        return FakeModel(), f"tok:{model_id}"
    monkeypatch.setattr(mu, "_load_with_fallback", fake)
    monkeypatch.setattr(mu, "check_model_fits", lambda m: "")
    mu.get_mlx_cache().unload()
    mu._live_models.clear()
    yield calls
    mu.get_mlx_cache().unload()
    mu._live_models.clear()


def _env(lockdir, tmp_path):
    env = dict(os.environ, HOME=str(tmp_path), QT_QPA_PLATFORM="offscreen",
               PYTHONPATH=str(ROOT))
    env[dl.ENV_DIR] = str(lockdir)
    return env


HOLDER = textwrap.dedent("""
    import sys, time
    from src.ai import device_lock as dl
    dl.acquire()
    print("held", flush=True)
    sys.stdin.readline()          # hold until told to stop
    dl.release()
    print("released", flush=True)
""")


def _holder(lockdir, tmp_path):
    p = subprocess.Popen([PY, "-c", HOLDER], cwd=ROOT, env=_env(lockdir, tmp_path),
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    for _ in range(20):                    # imports may print a line first
        line = p.stdout.readline()
        if line.strip() == "held" or not line:
            break
    assert line.strip() == "held"
    return p


def _stop(p):
    if p.poll() is None:
        try:
            p.stdin.write("\n")
            p.stdin.flush()
        except (BrokenPipeError, OSError):
            pass
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(10)


# ── two processes ───────────────────────────────────────────────────

WAITER = textwrap.dedent("""
    import time
    from src.ai import device_lock as dl, mlx_utils as mu
    dl.POLL_S = 0.05
    class M: pass
    mu._load_with_fallback = lambda m: (M(), "tok")
    mu.check_model_fits = lambda m: ""
    t = time.monotonic()
    mu.load_mlx_model("fake/model")
    print("loaded after %.1f s" % (time.monotonic() - t), flush=True)
""")


def test_second_process_waits_then_runs(lockdir, tmp_path):
    holder = _holder(lockdir, tmp_path)
    try:
        waiter = subprocess.Popen([PY, "-c", WAITER], cwd=ROOT, env=_env(lockdir, tmp_path),
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        line = waiter.stdout.readline()
        while line and "in use by" not in line:          # imports may print first
            line = waiter.stdout.readline()
        assert "in use by another script" in line and f"process {holder.pid}" in line
        assert "Waiting" in line
        assert list(lockdir.glob("waiting-*.json"))      # it says it is waiting
        assert dl.others_waiting()
        time.sleep(0.4)
        assert waiter.poll() is None                     # still waiting
        _stop(holder)
        out, _ = waiter.communicate(timeout=20)
        assert "free: carrying on" in out and "loaded after" in out
        assert waiter.returncode == 0
        assert out.count("in use by") == 0               # the line was printed once
    finally:
        _stop(holder)


def test_no_wait_exits_with_the_message(lockdir, tmp_path):
    holder = _holder(lockdir, tmp_path)
    try:
        r = subprocess.run([PY, "scripts/score_claims.py", "--model", "--no-wait"], cwd=ROOT,
                           env=_env(lockdir, tmp_path), capture_output=True, text=True,
                           timeout=60)
        assert r.returncode == dl.NO_WAIT_EXIT
        assert "in use by another script" in r.stdout and "--no-wait" in r.stdout
        assert f"process {holder.pid}" in r.stdout
    finally:
        _stop(holder)


def test_no_wait_in_process_raises(lockdir, tmp_path):
    holder = _holder(lockdir, tmp_path)
    try:
        dl.configure(no_wait=True)
        with pytest.raises(dl.ModelBusyError, match="Not waiting"):
            dl.acquire()
        assert dl.script_setup(True) and "another script" in dl.script_setup(True)
        assert not dl.held()
    finally:
        dl.configure(no_wait=False)
        _stop(holder)


def test_a_killed_holder_frees_the_lock(lockdir, tmp_path):
    holder = _holder(lockdir, tmp_path)
    os.kill(holder.pid, signal.SIGKILL)
    holder.wait(10)
    dl.acquire()                                         # never waits: the system freed it
    assert dl.held()
    assert dl.read_holder(dl.lock_path())["pid"] == os.getpid()


def test_scripts_take_no_wait_and_say_they_wait():
    for name in ("measure_misses.py", "score_claims.py", "score_hook_checks.py"):
        text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
        assert "--no-wait" in text and "script_setup" in text, name
        assert "app closed" not in text, name


# ── a model on a server ─────────────────────────────────────────────

def test_a_server_never_takes_the_lock(lockdir, monkeypatch):
    from src.ai import model_server, task_server

    def no(*a, **k):
        raise AssertionError("a server model took the on-device lock")
    monkeypatch.setattr(dl, "acquire", no)
    monkeypatch.setattr(model_server, "chat_data",            # L.2: the whole reply
                        lambda *a, **k: {"choices": [{"message": {"content": "from the server"}}]})
    client = task_server.TaskServerClient("http://127.0.0.1:9/v1", "big")
    assert client.generate_text("hello") == "from the server"
    assert not dl.held()


# ── in the app ──────────────────────────────────────────────────────

@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


def _pump(app, until, seconds=10.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        if until():
            return True
        time.sleep(0.02)
    return False


def test_app_waits_off_the_main_thread_and_can_cancel(lockdir, tmp_path, loader, app):
    from PyQt6.QtWidgets import QMainWindow
    from src.ui import model_wait_notice
    win = QMainWindow()
    model_wait_notice.install(win)
    holder = _holder(lockdir, tmp_path)
    result = {}

    def action():
        try:
            mu.load_mlx_model("fake/model")
            result["ok"] = True
        except Exception as e:
            result["error"] = e
    t = threading.Thread(target=action, daemon=True)
    try:
        t.start()
        assert _pump(app, lambda: getattr(win, "_model_wait_line", None) is not None)
        line = win._model_wait_line
        assert not line.isHidden()
        assert line.label.text() == ("The model is busy with a measurement. "
                                     "This will start when it ends.")
        assert t.is_alive() and not loader                # waiting, nothing loaded
        from PyQt6.QtWidgets import QPushButton
        button = line.findChild(QPushButton)
        assert button.text() == "Cancel"
        button.click()
        t.join(5)
        assert not t.is_alive()
        assert isinstance(result.get("error"), dl.ModelWaitCancelled)
        assert _pump(app, lambda: line.isHidden())
        assert not loader and not dl.held()
        assert not list(lockdir.glob("waiting-*.json"))
        # The same action trying another on-device model at once does not
        # start a second wait.
        with pytest.raises(dl.ModelWaitCancelled):
            dl.acquire()
    finally:
        dl.cancel_waits()
        t.join(5)
        _stop(holder)
        win.deleteLater()


def test_app_waits_then_runs_when_the_measurement_ends(lockdir, tmp_path, loader, app):
    from PyQt6.QtWidgets import QMainWindow
    from src.ui import model_wait_notice
    win = QMainWindow()
    model_wait_notice.install(win)
    holder = _holder(lockdir, tmp_path)
    done = threading.Event()
    t = threading.Thread(target=lambda: (mu.load_mlx_model("fake/model"), done.set()),
                         daemon=True)
    try:
        t.start()
        assert _pump(app, lambda: getattr(win, "_model_wait_line", None) is not None)
        _stop(holder)
        assert _pump(app, lambda: done.is_set() and win._model_wait_line.isHidden())
        assert loader == ["fake/model"] and dl.held()
        assert dl.read_holder(dl.lock_path())["kind"] == "app"
    finally:
        dl.cancel_waits()
        t.join(5)
        _stop(holder)
        win.deleteLater()


def test_the_main_thread_never_waits(lockdir, tmp_path, loader, app):
    dl.set_role("app", "the app")                        # what the window's install does
    holder = _holder(lockdir, tmp_path)
    try:
        t0 = time.monotonic()
        with pytest.raises(dl.ModelBusyError, match="busy with a measurement"):
            mu.load_mlx_model("fake/model")
        assert time.monotonic() - t0 < 2 and not loader
    finally:
        _stop(holder)


# ── alone, as before ────────────────────────────────────────────────

def test_alone_the_lock_is_taken_and_let_go_and_nothing_shows(lockdir, loader, monkeypatch):
    said = []
    dl.set_notifier(lambda ev, h: said.append(ev))
    t0 = time.monotonic()
    mu.load_mlx_model("fake/model")
    assert time.monotonic() - t0 < 1.0
    assert dl.held() and dl.read_holder(dl.lock_path())["pid"] == os.getpid()
    assert said == [] and not dl.waiting()
    assert loader == ["fake/model"]
    mu.load_mlx_model("fake/model")                      # in memory: no second load
    assert loader == ["fake/model"]
    assert dl.check_idle() is False                      # loaded: kept
    mu.get_mlx_cache().unload()
    mu._live_models.clear()
    assert dl.check_idle() is True and not dl.held()     # nothing loaded: let go
    assert dl.read_holder(dl.lock_path()) == {}


def test_idle_while_another_waits_unloads_and_reloads_on_use(lockdir, tmp_path, loader, monkeypatch):
    mu.load_mlx_model("fake/model")
    other = subprocess.Popen([PY, "-c", "import time; time.sleep(30)"])
    try:
        (lockdir / f"waiting-{other.pid}.json").write_text("{}")
        assert dl.check_idle() is False                  # used just now: kept
        monkeypatch.setattr(dl, "IDLE_UNLOAD_S", 0.0)
        busy, stop = threading.Event(), threading.Event()

        def request():                                   # a request in hand elsewhere
            with mu.MLX_GENERATE_LOCK:
                busy.set()
                stop.wait(5)
        t = threading.Thread(target=request)
        t.start()
        busy.wait(5)
        assert dl.check_idle() is False                  # ... kept
        stop.set()
        t.join(5)
        assert mu.get_mlx_cache().is_loaded()
        assert dl.check_idle() is True                   # idle and someone waits
        assert not mu.get_mlx_cache().is_loaded() and not dl.held()
        (lockdir / f"waiting-{other.pid}.json").unlink()
        mu.load_mlx_model("fake/model")                  # the next use loads again
        assert loader == ["fake/model", "fake/model"] and dl.held()
    finally:
        other.kill()
        other.wait(10)


def test_a_dead_waiter_does_not_count(lockdir):
    lockdir.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen([PY, "-c", "pass"])
    p.wait(10)
    (lockdir / f"waiting-{p.pid}.json").write_text("{}")
    assert dl.others_waiting() is False
    assert not (lockdir / f"waiting-{p.pid}.json").exists()


def test_lock_path_is_per_user_in_the_temporary_folder(monkeypatch):
    monkeypatch.delenv(dl.ENV_DIR, raising=False)
    path = dl.lock_path()
    assert path.name == "on-device-model.lock"
    assert path.parent.name == f"writingaid-{os.getuid()}"
    assert str(path.parent.parent) in ("/tmp", __import__("tempfile").gettempdir())
    assert ".creativeos" not in str(path) and ".writer_platform" not in str(path)


def test_tests_use_their_own_lock_folder():
    assert os.environ.get(dl.ENV_DIR)
    assert not os.environ[dl.ENV_DIR].startswith(f"/tmp/writingaid-")


# ── rule 11: nothing stored ─────────────────────────────────────────

UNTOUCHED = textwrap.dedent("""
    import shutil, sys
    from datetime import datetime
    from pathlib import Path
    kind, tmp_path, ROOT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    sys.path.insert(0, str(ROOT / "scripts"))
    import kind_samples as ks
    from src.ai import mlx_utils as mu
    from src.models import project as model
    from src.models.project import WriterProject

    class _Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 20, 9, 0, 0)
    model.datetime = _Frozen
    mu._load_with_fallback = lambda model_id: (object(), f"tok:{model_id}")
    mu.check_model_fits = lambda m: ""
    if kind == "novel":
        folder = tmp_path / "book"
        shutil.copytree(ROOT / "test_project", folder)
        path = folder / "project.json"
    else:
        path = Path(ks.build(kind, tmp_path / kind).project_path)
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    first = path.read_bytes()
    before = sorted(str(f) for f in path.parent.rglob("*"))
    settings = [Path.home() / ".creativeos", Path.home() / ".writer_platform"]
    assert Path.home() == tmp_path / "home"

    def listing():
        return sorted(str(f) for d in settings if d.is_dir() for f in d.rglob("*"))
    home = listing()
    mu.load_mlx_model("fake/model")
    again = WriterProject.load_project(str(path))
    again.save_project(str(path))
    assert path.read_bytes() == first
    assert sorted(str(f) for f in path.parent.rglob("*")) == before
    assert listing() == home, (home, listing())
    print("untouched", flush=True)
""")


@pytest.mark.parametrize("kind", ["novel", "video_series", "podcast",
                                  "editorial_series", "journalism"])
def test_projects_and_settings_are_untouched(kind, lockdir, tmp_path):
    """The lock stores nothing in a project or the settings: a project of
    each kind opens and saves byte for byte around a model load. In a process
    with a home of its own: the workers of a test run shared one home, and
    another's test wrote there between the two looks (LF.21; since LF.29 each
    worker has its own)."""
    (tmp_path / "home").mkdir()
    done = subprocess.run([PY, "-c", UNTOUCHED, kind, str(tmp_path), str(ROOT)], cwd=ROOT,
                          env=_env(lockdir, tmp_path / "home"), capture_output=True, text=True)
    assert done.returncode == 0 and "untouched" in done.stdout, done.stderr
    assert dl.lock_path().parent == lockdir

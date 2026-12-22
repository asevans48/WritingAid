"""SP.2: nothing heavy is loaded until it is wanted.

Other tests load ``torch`` into the test process, so what the window loads is
looked at in a process of its own. Nothing here asserts a time (speed.md,
rule 9), runs a model or starts an install."""

from __future__ import annotations

import ast
import builtins
import gc
import importlib
import importlib.util
import json
import os
import subprocess
import sys
import threading
import types
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
ABSENT = json.loads((ROOT / "tests/data/start_modules.json").read_text())["absent"]

from src.utils import heavy_imports  # noqa: E402
from src.video_studio.backends import installed, registry  # noqa: E402
from src.video_studio.backends.ltx_video import LtxVideoBackend  # noqa: E402

REAL = [b for b in registry._BACKENDS + registry._IMAGE_BACKENDS if hasattr(b, "_has_diffusers")]


@pytest.fixture(autouse=True)
def _nothing_kept():
    installed.forget()
    yield
    installed.forget()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


# ── The window, in a process of its own ────────────────────────────────

CHILD = '''
import json, os, sys
from pathlib import Path
sys.path[:0] = [{root!r}, {root!r} + "/scripts"]
import measure_speed as ms, speed_samples
home = Path(os.environ["HOME"])
path = speed_samples.build("small", home / "project")
import src.ui.main_window
from src.ui.main_window import MainWindow
app = ms._application()
ms._isolate()
MainWindow._startup_load_project = lambda self: None
ABSENT = {absent!r}
there = {{}}
def look(when):
    there[when] = [n for n in ABSENT if sys.modules.get(n) is not None]
win = MainWindow()
win.show()
look("window")
from src.models.project import WriterProject
from src.ui import screen_groups
win.current_project = WriterProject.load_project(str(path))
win._load_project_into_ui()
ms.let_events_run(app)
win.manuscript_editor.open_chapter(win.current_project.manuscript.chapters[0].id)
ms.let_events_run(app)
look("chapter")
studio = win.video_studio_widget
chosen = studio._current_backend.name
screen_groups.show(win, studio)
ms.let_events_run(app)
look("studio")
print("SEEN " + json.dumps({{"there": there, "chosen": chosen, "label": studio._backends_label.text(),
                           "status": studio._backend_status.text()}}), flush=True)
os._exit(0)
'''


def _window(tmp_path, backend=""):
    env = dict(os.environ, HOME=str(tmp_path), QT_QPA_PLATFORM="offscreen",
               WRITINGAID_SCRATCH_SETTINGS=str(tmp_path / "settings"))
    (tmp_path / "settings").mkdir()
    if backend:
        (tmp_path / ".writer_platform").mkdir()
        (tmp_path / ".writer_platform" / "genai_config.json").write_text(
            json.dumps({"video_studio_video_backend": backend}))
    code = CHILD.format(root=str(ROOT), absent=ABSENT)
    out = subprocess.run([sys.executable, "-c", code], env=env, cwd=str(ROOT), text=True,
                         capture_output=True)
    seen = [ln for ln in out.stdout.splitlines() if ln.startswith("SEEN ")]
    assert seen, out.stdout[-2000:] + out.stderr[-4000:]
    return json.loads(seen[0][5:])


def test_the_window_and_a_chapter_load_none_of_them(tmp_path):
    seen = _window(tmp_path)
    assert seen["there"] == {"window": [], "chapter": [], "studio": []}
    assert "No real renderer selected" in seen["status"]


def test_a_renderer_chosen_in_settings_is_not_asked_until_studio_is_shown(tmp_path):
    """The window used to ask it at every start, whatever the registry did."""
    seen = _window(tmp_path, "wan21")
    assert seen["chosen"] == "wan21"
    assert seen["there"]["window"] == seen["there"]["chapter"] == []
    here = LtxVideoBackend().is_installed()          # the same question, asked here
    assert ("Installed and ready" in seen["status"]) == here
    assert ("Not installed" in seen["status"]) == (not here)
    assert ("✓" if here else "⚠") in seen["label"].split("Image:")[0]


def test_main_looks_for_its_libraries_without_loading_them(monkeypatch, capsys):
    """``main.py`` is never run here: its check is taken out of it."""
    tree = ast.parse((ROOT / "main.py").read_text(encoding="utf-8"))
    check = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
                 and n.name == "check_required_packages")
    inside = {a.name.split(".")[0] for n in ast.walk(check) if isinstance(n, ast.Import)
              for a in n.names}
    assert inside == {"PyQt6"}
    space = {"sys": sys}
    exec(compile(ast.Module([check], []), "main.py", "exec"), space)
    assert space["check_required_packages"]() is True and capsys.readouterr().out == ""
    find = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec",
                        lambda n, p=None: None if n == "transformers" else find(n, p))
    assert space["check_required_packages"]() is False
    said = capsys.readouterr().out
    assert "Missing required packages!" in said and "Missing packages: transformers\n" in said
    assert "./run.sh" in said


# ── The default renderer ───────────────────────────────────────────────

class Stand:
    def __init__(self, name, there):
        self.name, self.there, self.asked = name, there, 0

    def is_installed(self):
        self.asked += 1
        return self.there


def _before_sp2(backends):                           # default_backend, as it was
    avail = [b for b in backends if b.is_installed()]
    return avail[0] if avail else backends[0]


def _before_sp2_image(backends):                     # default_image_backend, as it was
    configured = next((b for b in backends if b.name == "configured"), None)
    if configured is not None and configured.is_installed():
        return configured
    return _before_sp2(backends)


ANSWERS = [(True, False, False), (True, True, False), (True, True, True), (False, True, True),
           (False, False, True), (False, False, False)]


@pytest.mark.parametrize("answers", ANSWERS)
def test_the_default_renderer_is_the_one_it_was(monkeypatch, answers):
    stands = [Stand(f"s{i}", a) for i, a in enumerate(answers)]
    monkeypatch.setattr(registry, "_BACKENDS", stands)
    was = _before_sp2(stands)
    for s in stands:
        s.asked = 0
    assert registry.default_backend() is was
    first = answers.index(True) if True in answers else len(answers)
    assert [s.asked for s in stands] == [int(i <= first) for i in range(len(answers))]
    assert registry.available_backends() == [s for s in stands if s.there]


@pytest.mark.parametrize("answers", ANSWERS)
def test_the_default_picture_renderer_is_the_one_it_was(monkeypatch, answers):
    stands = [Stand(n, a) for n, a in zip(("placeholder_image", "configured", "sdxl"), answers)]
    monkeypatch.setattr(registry, "_IMAGE_BACKENDS", stands)
    was = _before_sp2_image(stands)
    for s in stands:
        s.asked = 0
    assert registry.default_image_backend() is was
    assert stands[2].asked == int(not answers[0] and not answers[1])
    assert registry.available_image_backends() == [s for s in stands if s.there]


def test_the_real_default_asks_no_other(monkeypatch):
    for b in REAL:
        monkeypatch.setattr(type(b), "is_installed",
                            lambda self: pytest.fail(f"{self.name} was asked"))
    assert registry.default_backend().name == "placeholder"
    assert registry.default_image_backend().name in ("configured", "placeholder_image")


# ── Not there, broken, and the kept yes ────────────────────────────────

def _libraries(monkeypatch, **found):
    """``found``: None is not on this computer, an exception is one that will
    not load, anything else is loaded."""
    monkeypatch.setattr(installed, "is_there", lambda n: found[n] is not None)
    loads, real = [], importlib.import_module

    def load(name, *a, **k):
        if name not in found:
            return real(name, *a, **k)
        loads.append(name)
        if isinstance(found[name], BaseException):
            raise found[name]
        return found[name]
    monkeypatch.setattr(installed.importlib, "import_module", load)
    return loads


def _torch(gpu=True):
    t = types.ModuleType("torch")
    t.cuda = types.SimpleNamespace(is_available=lambda: False)
    t.backends = types.SimpleNamespace(mps=types.SimpleNamespace(is_available=lambda: gpu))
    return t


@pytest.mark.parametrize("backend", REAL, ids=lambda b: b.name)
def test_a_library_that_is_not_there_is_not_loaded(monkeypatch, backend):
    loads = _libraries(monkeypatch, diffusers=None, torch=None)
    real = __import__

    def refuse(name, *a, **k):
        assert name != "torch", "torch was loaded to look for it"
        return real(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", refuse)
    assert backend.is_installed() is False and loads == []
    assert backend._has_torch_with_gpu() is False
    assert "pip install" in backend.install_instructions()


@pytest.mark.parametrize("backend", REAL, ids=lambda b: b.name)
def test_one_that_is_there_and_will_not_load_says_what_it_did(monkeypatch, backend):
    _libraries(monkeypatch, diffusers=None, torch=None)
    missing = backend.install_instructions()
    loads = _libraries(monkeypatch, diffusers=RuntimeError("built for another torch"), torch=None)
    assert backend.is_installed() is False and loads == ["diffusers"]
    assert backend.install_instructions() == missing
    assert backend.is_installed() is False and len(loads) > 2       # a no is asked again


def test_a_module_marked_absent_or_without_its_spec_is_answered(monkeypatch):
    monkeypatch.setitem(sys.modules, "diffusers", None)
    assert installed.is_there("diffusers") is False
    monkeypatch.setitem(sys.modules, "diffusers", types.ModuleType("diffusers"))
    assert installed.is_there("diffusers") is True
    assert installed.is_there("no_such_library_at_all") is False


def test_a_yes_is_kept_until_an_install_finishes(monkeypatch):
    loads = _libraries(monkeypatch, diffusers=types.ModuleType("diffusers"), torch=_torch())
    monkeypatch.setitem(sys.modules, "torch", _torch())
    backend = LtxVideoBackend()
    assert backend.is_installed() is True and backend.is_installed() is True
    assert loads == ["diffusers"]
    installed.forget()
    assert backend.is_installed() is True and loads == ["diffusers"] * 2


def test_the_install_box_asks_again_when_it_finishes(monkeypatch, app):
    from src.ui.video_studio.install_dialog import InstallDialog
    answer = {"now": True}

    class Asked(LtxVideoBackend):
        def install_steps(self):
            return []

        def _has_diffusers(self):
            return answer["now"]

        def _has_torch_with_gpu(self):
            return True
    backend = Asked()
    assert backend.is_installed() is True
    answer["now"] = False
    assert backend.is_installed() is True                           # kept
    box = InstallDialog(backend)
    box._on_runner_finished()
    assert "still reports not installed" in box._log.toPlainText()
    answer["now"] = True
    box._on_runner_finished()
    assert "Backend reports installed" in box._log.toPlainText()
    box.deleteLater()


# ── Studio's lines about its renderer ──────────────────────────────────

def test_studio_writes_the_lines_it_left_when_it_is_shown(monkeypatch, app):
    from src.ui.video_studio import studio_widget as sw
    asked = []

    class Heavy(LtxVideoBackend):
        def is_installed(self):
            asked.append(1)
            return True
    heavy = Heavy()
    monkeypatch.setattr(sw.VideoStudioWidget, "_sync_backends_from_settings",
                        lambda self: setattr(self, "_current_backend", heavy))
    monkeypatch.setattr(installed, "would_load", lambda b: b is heavy)
    studio = sw.VideoStudioWidget()
    assert asked == [] and studio._backend_answer_due
    studio.set_project(None)
    studio._refresh_backend_info()
    assert asked == []
    studio.show()
    assert len(asked) == 1 and not studio._backend_answer_due
    assert "Installed and ready" in studio._backend_status.text()
    assert "✓" in studio._backends_label.text()
    studio._refresh_backend_info()                                  # shown: at once, as before
    assert len(asked) == 2
    studio.hide()
    studio.show()                                                   # nothing was left: not asked
    assert len(asked) == 2
    studio.close()
    studio.deleteLater()


def test_the_placeholders_lines_are_written_at_once(app):
    from src.ui.video_studio import studio_widget as sw
    studio = sw.VideoStudioWidget()
    studio._current_backend = registry.get_backend("placeholder")
    studio._refresh_backend_info()
    assert not studio._backend_answer_due
    assert "No real renderer selected" in studio._backend_status.text()
    studio.deleteLater()


# ── The collector waits while a library is read (danger 6) ─────────────

def test_no_collection_while_a_library_is_read_on_a_worker(monkeypatch):
    seen = {}

    def load(name):
        seen[name] = gc.isenabled()
        if name == "broken_library":
            raise RuntimeError("will not load")
        return types.SimpleNamespace(Part=1)
    monkeypatch.setattr(heavy_imports.importlib, "import_module", load)
    was = gc.isenabled()
    gc.enable()
    try:
        worker = threading.Thread(target=heavy_imports.load_quietly,
                                  args=("a_library", "broken_library", "another:Part"))
        worker.start()
        worker.join()
        assert seen == {"a_library": False, "broken_library": False, "another": False}
        assert gc.isenabled()
        with heavy_imports.collector_waits():
            with heavy_imports.collector_waits():
                pass
            assert not gc.isenabled()                               # the other is still reading
        assert gc.isenabled()
        gc.disable()
        with heavy_imports.collector_waits():
            pass
        assert not gc.isenabled()                                   # it was off: left off
    finally:
        (gc.enable if was else gc.disable)()


def test_every_model_load_goes_through_it():
    """Each place a worker may be the first to load one."""
    for name in ("mlx_utils", "llm_client", "model_cache", "rephrasing_agent",
                 "image_generation_agent", "retrieval/meaning", "sampling/engines"):
        assert "load_quietly(" in (ROOT / "src/ai" / f"{name}.py").read_text(encoding="utf-8")

"""Settings made by tests and scripts never reach the writer's real
``~/Library/Preferences`` (12 Dec: a test's child process, and the screen
harness, rewrote ``com.writingaid.WritingAid.plist`` on every full run,
because only the pytest process itself was redirected)."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHILD = (
    "import sys; sys.path.insert(0, '.')\n"
    "import src\n"
    "from PyQt6.QtCore import QSettings\n"
    "print(QSettings('WritingAid', 'WritingAid').fileName())\n"
    "print(QSettings().format() == QSettings.Format.IniFormat)\n"
)


def _child(env):
    out = subprocess.run([sys.executable, "-c", CHILD], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    return out.stdout.split("\n")


def test_this_process_writes_ini_files_in_its_scratch_folder():
    from PyQt6.QtCore import QSettings
    folder = os.environ["WRITINGAID_SCRATCH_SETTINGS"]
    name = QSettings("WritingAid", "WritingAid").fileName()
    assert name.startswith(folder) and name.endswith(".ini")


def test_a_childs_settings_follow_the_tests_folder():
    folder = os.environ["WRITINGAID_SCRATCH_SETTINGS"]
    name, ini, _ = _child(dict(os.environ))
    assert name.startswith(folder) and name.endswith(".ini"), name
    assert ini == "True"
    assert "Library/Preferences" not in name


def test_without_the_variable_nothing_changes(tmp_path):
    """The app never sets it: importing ``src`` alone redirects nothing."""
    env = {k: v for k, v in os.environ.items() if k != "WRITINGAID_SCRATCH_SETTINGS"}
    code = ("import sys; sys.path.insert(0, '.')\nimport src\n"
            "from PyQt6 import QtCore\n"
            "print(getattr(QtCore.QSettings, '_writingaid_scratch', False))\n")
    out = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "False"


def test_each_worker_has_its_own_folder():
    """A worker that inherited a folder from the process that started it
    still makes its own (parallel workers once fought over one file)."""
    folder = os.environ["WRITINGAID_SCRATCH_SETTINGS"]
    env = dict(os.environ)
    code = ("import os, sys; sys.path.insert(0, 'tests'); sys.path.insert(0, '.')\n"
            "before = os.environ['WRITINGAID_SCRATCH_SETTINGS']\n"
            "import conftest\n"
            "print(os.environ['WRITINGAID_SCRATCH_SETTINGS'] != before)\n")
    out = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip().splitlines()[-1] == "True"
    assert os.environ["WRITINGAID_SCRATCH_SETTINGS"] == folder


def test_the_scripts_that_build_windows_turn_it_on():
    for rel in ("scripts/screen_harness.py", "scripts/measure_retrieval.py",
                "scripts/fits_baseline.py", "scripts/task_table.py"):
        text = (ROOT / rel).read_text()
        assert "scratch_settings import for_script" in text, rel


def test_importing_src_alone_loads_no_qt():
    """The plain checkers run with no Qt; the hook waits until Qt loads."""
    code = ("import sys; sys.path.insert(0, '.')\nimport src\n"
            "print('PyQt6.QtCore' in sys.modules)\n")
    out = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), env=dict(os.environ),
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "False"

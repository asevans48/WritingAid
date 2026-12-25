"""LF.29: no two test processes share a home folder, and the user's own is
never written (``tests/own_home.py``)."""

import json
import os
import pwd
import subprocess
import sys
from pathlib import Path

import pytest

from tests import own_home

ROOT = Path(__file__).resolve().parent.parent


def test_this_process_has_a_home_nobody_else_has():
    home = Path.home()
    assert home == own_home.take() and os.environ["HOME"] == str(home)
    assert own_home.marks(home) == [os.getpid()]
    assert home.resolve() != Path(pwd.getpwuid(os.getuid()).pw_dir).resolve()


def test_the_processes_of_a_run_have_as_many_homes():
    """Nothing to wait for: every worker has loaded ``conftest.py`` before the
    first test is given out. (One that took a crashed one's place adds one.)"""
    homes = [h for h in Path.home().parent.glob("home-*") if own_home.marks(h)]
    taken = [own_home.marks(h) for h in homes]
    assert all(len(m) == 1 for m in taken), dict(zip(homes, taken))
    assert len(homes) >= int(os.environ.get("PYTEST_XDIST_WORKER_COUNT", "1"))


def test_a_process_a_test_starts_has_the_same_home():
    done = subprocess.run([sys.executable, "-c", "from pathlib import Path; print(Path.home())"],
                          capture_output=True, text=True, check=True)
    assert done.stdout.strip() == str(Path.home())


LOAD = """
import json, os, pwd, sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, sys.argv[1])
real = Path(sys.argv[2])
pwd.getpwuid = lambda uid: SimpleNamespace(pw_dir=str(real))    # the user's own, for this process
app = []
class Watch:
    def find_spec(self, name, path=None, target=None):
        if name == "src":
            app.append(str(Path.home()))
sys.meta_path.insert(0, Watch())
from tests import conftest, own_home
print(json.dumps(dict(home=str(Path.home()), app=app, marks=own_home.marks(Path.home()), pid=os.getpid(),
                      words=os.environ.get("NLTK_DATA"), languagetool=os.environ.get("LTP_PATH"))))
"""


@pytest.mark.parametrize("given", ["a scratch home", "the user's own"])
def test_the_users_own_home_is_read_and_never_written(given, tmp_path):
    """``conftest.py`` loaded for a user whose own home is a folder made here,
    from the command's scratch home, and from no scratch home at all."""
    real, scratch, temp = (tmp_path / n for n in ("real", "scratch", "temp"))
    for folder in (real / "nltk_data", real / ".cache/language_tool_python/LanguageTool-6.8", scratch, temp):
        folder.mkdir(parents=True)
    before = sorted(real.rglob("*"))
    env = {k: v for k, v in os.environ.items() if k not in ("NLTK_DATA", "LTP_PATH")}
    env.update(HOME=str(scratch if given == "a scratch home" else real), TMPDIR=str(temp))
    done = subprocess.run([sys.executable, "-c", LOAD, str(ROOT), str(real)], cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr
    got = json.loads(done.stdout.splitlines()[-1])
    assert Path(got["home"]).parent == (scratch if given == "a scratch home" else temp)
    assert got["app"] == [got["home"]]                      # moved before the app was imported
    assert got["marks"] == [got["pid"]]
    assert sorted(real.rglob("*")) == before
    assert got["words"] == str(real / "nltk_data")          # a dictionary and a program, still found
    assert got["languagetool"] == str(real / ".cache/language_tool_python")

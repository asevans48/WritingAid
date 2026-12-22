"""SP.13: the store for kept work (speed.md, *Work kept from one time to the
next*). Every danger of the store, K3, K4, K7, K9 and K11's part of it.
Counts, never times; ``tmp_path`` is the home."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.data import kept_work as kw
from src.data.read_cache import ReadOnlyError
from src.utils import room

ROOT = Path(__file__).resolve().parent.parent
KIND = kw.Kind("test-marks", ["utils/editor_flags.py"])
OTHER = kw.Kind("test-figures", ["utils/proofing.py"])


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv(kw.SWITCH, raising=False)
    kw.reset_for_tests()
    room.reset()
    room.set_for_tests(disk_mb=50)
    yield tmp_path
    kw.reset_for_tests()
    room.reset()


def project(home: Path, name: str = "book") -> SimpleNamespace:
    folder = home / "projects"
    folder.mkdir(exist_ok=True)
    return SimpleNamespace(project_path=str(folder / f"{name}.writerproj"))


def files(home: Path):
    base = home / ".creativeos" / "kept"
    return sorted(base.rglob("*.json")) if base.exists() else []


VALUE = {"text": "a1b2", "paragraphs": [[0, 4, "spelling"], [7, 9, "style"]], "n": 2.5,
         "ok": True, "none": None}


# ── What is put is got ─────────────────────────────────────────────────

def test_put_then_get_in_this_process_and_from_disk(home, refused_changes):
    p = project(home)
    assert kw.put(p, KIND, ["ch1", "stamp"], VALUE)
    assert kw.get(p, KIND, ["ch1", "stamp"]) == VALUE
    kw.reset_for_tests()                     # memory emptied: from the file
    got = kw.get(p, KIND, ["ch1", "stamp"])
    assert got == VALUE
    with pytest.raises(ReadOnlyError):
        got["text"] = "changed"
    with pytest.raises(ReadOnlyError):
        got["paragraphs"].append([1, 2, "x"])
    assert len(refused_changes) == 2


def test_got_in_a_new_process(home):
    p = project(home)
    kw.put(p, KIND, ["ch1"], VALUE)
    code = ("import json, sys, types; sys.path.insert(0, sys.argv[1]); "
            "from src.data import kept_work as kw; from src.utils import room; "
            "room.set_for_tests(disk_mb=50); "
            "k = kw.Kind('test-marks', ['utils/editor_flags.py']); "
            "p = types.SimpleNamespace(project_path=sys.argv[2]); "
            "print(json.dumps(kw.get(p, k, ['ch1'])))")
    env = dict(os.environ, HOME=str(home))
    out = subprocess.run([sys.executable, "-c", code, str(ROOT), p.project_path],
                         capture_output=True, text=True, env=env, cwd=str(ROOT))
    assert json.loads(out.stdout.strip().splitlines()[-1]) == VALUE, out.stderr


def test_the_callers_own_value_is_not_the_kept_one(home):
    p = project(home)
    mine = {"marks": [1, 2]}
    kw.put(p, KIND, ["x"], mine)
    mine["marks"].append(3)
    assert kw.get(p, KIND, ["x"]) == {"marks": [1, 2]}


def test_found_by_what_it_was_made_from_only(home):
    p = project(home)
    kw.put(p, KIND, ["ch1", "a"], VALUE)
    assert kw.get(p, KIND, ["ch1", "b"]) is None
    assert kw.get(p, KIND, ["ch2", "a"]) is None
    assert kw.get(project(home, "other"), KIND, ["ch1", "a"]) is None


# ── Not understood is not there (K4) ──────────────────────────────────

def _the_file(home, p):
    kw.put(p, KIND, ["ch1"], VALUE)
    (path,) = files(home)
    kw.reset_for_tests()
    return path


@pytest.mark.parametrize("damage", ["cut short", "not json", "not a kept file", "empty"])
def test_a_damaged_file_is_not_there_and_goes(home, damage, capsys):
    p = project(home)
    path = _the_file(home, p)
    text = path.read_text(encoding="utf-8")
    path.write_text({"cut short": text[: len(text) // 2], "not json": "<<<",
                     "not a kept file": json.dumps([1, 2, 3]), "empty": ""}[damage],
                    encoding="utf-8")
    assert kw.get(p, KIND, ["ch1"]) is None
    assert not path.exists()


@pytest.mark.parametrize("change", ["kind", "made_from"])
def test_a_readable_file_of_something_else_is_left_alone(home, change):
    p = project(home)
    path = _the_file(home, p)
    data = json.loads(path.read_text(encoding="utf-8"))
    data[change] = "something else"
    path.write_text(json.dumps(data), encoding="utf-8")
    before = path.read_bytes()
    assert kw.get(p, KIND, ["ch1"]) is None
    assert path.read_bytes() == before


def test_made_by_other_code_is_not_used_and_left_alone(home, tmp_path):
    """K2, K3: a check changed in a later version (or in the copy being built
    beside the tested one) finds none of the older work, and leaves it."""
    source = tmp_path / "code" / "flags.py"
    source.parent.mkdir()
    source.write_bytes((ROOT / "src/utils/editor_flags.py").read_bytes())
    older = kw.Kind("test-marks", [str(source)])
    p = project(home)
    kw.put(p, older, ["ch1"], VALUE)
    (path,) = files(home)
    before = path.read_bytes()
    source.write_bytes(source.read_bytes() + b"\n# one byte more")
    newer = kw.Kind("test-marks", [str(source)])
    kw.reset_for_tests()
    assert kw.get(p, newer, ["ch1"]) is None
    assert path.exists() and path.read_bytes() == before
    assert kw.get(p, older, ["ch1"]) == VALUE       # the older copy still finds its own


def test_two_kinds_side_by_side(home):
    p = project(home)
    kw.put(p, KIND, ["ch1"], {"a": 1})
    kw.put(p, OTHER, ["ch1"], {"b": 2})
    kw.reset_for_tests()
    assert kw.get(p, KIND, ["ch1"]) == {"a": 1}
    assert kw.get(p, OTHER, ["ch1"]) == {"b": 2}
    assert len(files(home)) == 2


def test_source_that_cannot_be_read_keeps_memory_only(home):
    lost = kw.Kind("test-lost", ["no/such/file.py"])
    p = project(home)
    assert not kw.put(p, lost, ["ch1"], VALUE)
    assert kw.get(p, lost, ["ch1"]) == VALUE
    assert files(home) == []


# ── Where (K9) ─────────────────────────────────────────────────────────

def test_root_follows_home_at_the_moment_of_use(home, tmp_path, monkeypatch):
    assert kw.root() == home / ".creativeos" / "kept"
    elsewhere = tmp_path / "another home"
    monkeypatch.setenv("HOME", str(elsewhere))
    assert kw.root() == elsewhere / ".creativeos" / "kept"
    import pwd
    real = Path(pwd.getpwuid(os.getuid()).pw_dir).resolve()
    assert real not in kw.root().resolve().parents or real in Path(home).resolve().parents
    assert kw.root().resolve().is_relative_to(Path(elsewhere).resolve())


def test_every_file_written_is_inside_the_scratch_home(home):
    p = project(home)
    kw.put(p, KIND, ["ch1"], VALUE)
    assert kw.written and all(Path(w).is_relative_to(home) for w in kw.written)


def test_nothing_is_written_in_or_beside_a_project(home):
    p = project(home)
    before = sorted(Path(p.project_path).parent.iterdir())
    kw.put(p, KIND, ["ch1"], VALUE)
    assert sorted(Path(p.project_path).parent.iterdir()) == before


# ── Off, and no room ───────────────────────────────────────────────────

def _no_file_touched(monkeypatch):
    real_read = Path.read_text
    touched = []

    def read(self, *a, **k):
        if ".creativeos" in str(self):
            touched.append(str(self))
        return real_read(self, *a, **k)
    monkeypatch.setattr(Path, "read_text", read)
    return touched


def test_off_by_the_environment(home, monkeypatch):
    p = project(home)
    kw.put(p, KIND, ["ch1"], VALUE)
    kw.reset_for_tests()
    monkeypatch.setenv(kw.SWITCH, "off")
    touched = _no_file_touched(monkeypatch)
    assert kw.get(p, KIND, ["ch1"]) is None             # nothing read from disk
    assert not kw.put(p, KIND, ["ch2"], VALUE)          # nothing written ...
    assert kw.get(p, KIND, ["ch2"]) == VALUE            # ... memory still answers
    assert touched == []
    assert len(files(home)) == 1


def test_off_by_the_config_which_is_never_written(home):
    config = home / ".creativeos" / "config.json"
    config.parent.mkdir(parents=True)
    config.write_text(json.dumps({"kept_work": "off", "other": 1}), encoding="utf-8")
    before = config.read_bytes()
    kw.reset_for_tests()
    p = project(home)
    assert not kw.put(p, KIND, ["ch1"], VALUE)
    assert kw.get(p, KIND, ["ch1"]) == VALUE
    assert files(home) == []
    assert config.read_bytes() == before


def test_a_config_that_cannot_be_read_turns_nothing_off(home):
    config = home / ".creativeos" / "config.json"
    config.parent.mkdir(parents=True)
    config.write_text("{{{", encoding="utf-8")
    kw.reset_for_tests()
    assert not kw.off()


def test_no_room_on_disk_keeps_memory_only(home):
    room.set_for_tests(disk_mb=0)
    p = project(home)
    assert not kw.put(p, KIND, ["ch1"], VALUE)
    assert kw.get(p, KIND, ["ch1"]) == VALUE
    assert files(home) == []


def test_a_home_that_cannot_be_written(home, monkeypatch):
    room.reset()
    monkeypatch.setattr(room.os, "access", lambda p, mode: False)
    p = project(home)
    assert not kw.put(p, KIND, ["ch1"], VALUE)
    assert kw.get(p, KIND, ["ch1"]) == VALUE
    assert files(home) == []


def test_a_write_that_fails_raises_nothing(home, monkeypatch):
    from src.data import safe_store

    def full(*a, **k):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(safe_store, "write_text", full)
    p = project(home)
    assert kw.put(p, KIND, ["ch1"], VALUE) is False
    assert kw.get(p, KIND, ["ch1"]) == VALUE


def test_an_unsaved_project_writes_no_file(home):
    p = SimpleNamespace(project_path="")
    assert not kw.put(p, KIND, ["ch1"], VALUE)
    assert kw.get(p, KIND, ["ch1"]) == VALUE
    assert files(home) == []


# ── Plain JSON only ────────────────────────────────────────────────────

@pytest.mark.parametrize("value", [{1: "a"}, {"a": object()}, [float("nan")], {"s": {1, 2}},
                                   b"bytes", {"inf": float("inf")}])
def test_a_value_that_is_not_plain_json_is_refused(home, value):
    p = project(home)
    with pytest.raises(kw.NotPlain):
        kw.put(p, KIND, ["ch1"], value)
    assert files(home) == []


def test_refused_quietly_outside_the_tests(home, monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    assert kw.put(project(home), KIND, ["ch1"], {"a": object()}) is False
    assert files(home) == []


# ── Later, and letting go ──────────────────────────────────────────────

def test_later_writes_nothing_until_the_quiet_turn(home, qapp):
    p = project(home)
    made = []
    kw.later(p, KIND, ["ch1"], lambda: made.append(1) or VALUE)
    assert made == [] and files(home) == []
    _turns(qapp)
    assert made == [1] and len(files(home)) == 1


def test_later_writes_nothing_once_its_project_was_let_go(home, qapp):
    p = project(home)
    made = []
    kw.later(p, KIND, ["ch1"], lambda: made.append(1) or VALUE)
    kw.let_go(p)
    _turns(qapp)
    assert made == [] and files(home) == []


def test_later_writes_nothing_once_another_project_is_the_one_open(home, qapp):
    p, q = project(home), project(home, "next")
    kw.later(p, KIND, ["ch1"], lambda: VALUE)
    kw.put(p, KIND, ["held"], {"x": 1})
    kw.only(q)
    _turns(qapp)
    assert len(files(home)) == 1                      # only the put made before
    kw.reset_for_tests()
    assert kw.get(p, KIND, ["ch1"]) is None


def test_let_go_empties_memory_but_not_the_disk(home):
    p = project(home)
    kw.put(p, KIND, ["ch1"], VALUE)
    kw.let_go(p)
    assert kw._recall(KIND, kw._memory_key(p), kw._made_from_hash(KIND, ["ch1"])) is None
    assert kw.get(p, KIND, ["ch1"]) == VALUE


def test_forget_one_project_or_all(home):
    p, q = project(home), project(home, "next")
    kw.put(p, KIND, ["ch1"], VALUE)
    kw.put(q, KIND, ["ch1"], VALUE)
    kw.forget(p)
    assert kw.get(p, KIND, ["ch1"]) is None and kw.get(q, KIND, ["ch1"]) == VALUE
    kw.forget()
    assert files(home) == [] and kw.get(q, KIND, ["ch1"]) is None


def test_memory_holds_what_the_machine_allows(home):
    room.set_for_tests(chapters=5, disk_mb=0)
    p = project(home)
    for n in range(8):
        kw.put(p, KIND, [f"ch{n}"], {"n": n})
    held = [n for n in range(8) if kw.get(p, KIND, [f"ch{n}"]) is not None]
    assert held == [3, 4, 5, 6, 7]                    # the open one and the four before it


def _turns(qapp, n=5):
    from PyQt6.QtCore import QEvent
    for _ in range(n):
        qapp.processEvents()
        qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


# ── Within bounds (K7) ─────────────────────────────────────────────────

def test_tidy_deletes_the_longest_unread_first_and_nothing_else(home):
    room.set_for_tests(disk_mb=1)
    p = project(home)
    big = {"pad": "x" * 300_000}
    now = time.time()
    for n in range(5):
        kw.put(p, KIND, [f"ch{n}"], big)
    paths = {Path(w).name: Path(w) for w in kw.written}
    order = list(paths.values())
    for age, path in enumerate(reversed(order)):          # ch0 the longest unread
        os.utime(path, (now - 3600 * (age + 1), now - 3600 * (age + 1)))
    os.utime(order[0], (now, now))                        # ch0 read today after all
    other = home / ".creativeos" / "config.json"
    other.write_text("{}", encoding="utf-8")
    meaning = home / ".creativeos" / "meaning" / "m" / "x.npz"
    meaning.parent.mkdir(parents=True)
    meaning.write_bytes(b"vectors")
    gone = kw.tidy(now)
    assert gone == 2
    left = set(files(home))
    assert order[0] in left                               # read today: kept
    assert order[1] not in left and order[2] not in left  # the longest unread went
    assert order[3] in left and order[4] in left
    assert other.exists() and meaning.exists()


def test_tidy_deletes_what_was_not_read_for_sixty_days(home):
    p = project(home)
    kw.put(p, KIND, ["old"], VALUE)
    kw.put(p, KIND, ["new"], VALUE)
    old = Path(kw.written[0])
    long_ago = time.time() - 61 * 24 * 3600
    os.utime(old, (long_ago, long_ago))
    assert kw.tidy() == 1
    assert not old.exists() and Path(kw.written[1]).exists()


def test_reading_marks_a_file_as_read_at_most_once_a_day(home):
    p = project(home)
    kw.put(p, KIND, ["ch1"], VALUE)
    path = Path(kw.written[-1])
    two_days = time.time() - 2 * 24 * 3600
    os.utime(path, (two_days, two_days))
    kw.reset_for_tests()
    kw.get(p, KIND, ["ch1"])
    assert time.time() - path.stat().st_mtime < 60
    an_hour = time.time() - 3600
    os.utime(path, (an_hour, an_hour))
    kw.reset_for_tests()
    kw.get(p, KIND, ["ch1"])
    assert path.stat().st_mtime == pytest.approx(an_hour, abs=1)


def test_tidy_runs_at_most_once_in_a_run(home, qapp, monkeypatch):
    ran = []
    monkeypatch.setattr(kw, "tidy", lambda now=None: ran.append(1) or 0)
    p = project(home)
    for n in range(3):
        kw.later(p, KIND, [f"ch{n}"], lambda: VALUE)
    _turns(qapp, 10)
    assert ran == [1]


# ── Who uses it ────────────────────────────────────────────────────────

def test_only_the_store_names_its_folder():
    pattern = re.compile(r"""\.creativeos/kept|["']\.creativeos["']\s*\)?\s*/\s*["']kept["']""")
    named = [str(f.relative_to(ROOT)) for f in (ROOT / "src").rglob("*.py")
             if f.name != "kept_work.py" and pattern.search(f.read_text(encoding="utf-8"))]
    assert named == []
    assert pattern.search((ROOT / "src/data/kept_work.py").read_text(encoding="utf-8"))


# The modules that may use the store, piece by piece (none in SP.13).
USERS: set = {"src/utils/kept_marks.py", "src/ai/retrieval/kept_index.py"}


def test_only_the_named_modules_use_the_store():
    using = re.compile(r"from src\.data import[^\n]*\bkept_work\b|src\.data\.kept_work import"
                       r"|import src\.data\.kept_work")
    found = {str(f.relative_to(ROOT)) for f in (ROOT / "src").rglob("*.py")
             if f.name != "kept_work.py" and using.search(f.read_text(encoding="utf-8"))}
    assert found == USERS


def test_the_store_loads_no_qt_and_nothing_heavy():
    code = ("import sys; import src.data.kept_work, src.utils.room; "
            "print(sorted(m for m in ('PyQt6', 'numpy', 'torch', 'psutil') if m in sys.modules))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         cwd=str(ROOT))
    assert out.stdout.strip() == "[]", out.stderr


def test_neither_module_is_loaded_when_the_window_is_built(tmp_path):
    """The window's start stays as it was (``test_start_is_light``): the
    store and the room are loaded when something first keeps work."""
    code = f'''
import os, sys
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "scripts")!r}]
import measure_speed as ms
import src.ui.main_window
from src.ui.main_window import MainWindow
app = ms._application()
ms._isolate()
MainWindow._startup_load_project = lambda self: None
win = MainWindow()
win.show()
print("LOADED", sorted(m for m in ("src.utils.room", "src.data.kept_work") if m in sys.modules), flush=True)
os._exit(0)
'''
    env = dict(os.environ, HOME=str(tmp_path), QT_QPA_PLATFORM="offscreen",
               WRITINGAID_SCRATCH_SETTINGS=str(tmp_path / "settings"))
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env,
                         cwd=str(ROOT), timeout=300)
    line = [l for l in out.stdout.splitlines() if l.startswith("LOADED")]
    assert line == ["LOADED []"], out.stdout[-2000:] + out.stderr[-2000:]

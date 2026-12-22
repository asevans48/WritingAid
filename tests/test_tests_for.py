"""``scripts/tests_for.py``: the tests chosen for what a piece changed."""

import json

import pytest

from scripts import tests_for as tf


@pytest.fixture
def small(tmp_path, monkeypatch):
    """a ← b ← c, a window that imports everything, and a test of each."""
    def put(name, text=""):
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    put("main.py", "import src.ui.main_window\n")
    put("src/__init__.py")
    put("src/data/__init__.py")
    put("src/data/a.py", "X = 1\n")
    put("src/data/b.py", "def f():\n    from .a import X\n    return X\n")
    put("src/data/c.py", "from src.data import b\n")
    put("src/ui/__init__.py")
    put("src/ui/main_window.py", "from src.data import a, b, c\n")
    put("tests/test_a.py", "from src.data.a import X\n")
    put("tests/test_b.py", "from src.data import b\n")
    put("tests/test_c.py", "from src.data import c\n")
    put("tests/test_patched.py", "NAME = 'src.data.a.X'\n")
    put("tests/test_lines.py", "FILES = ['src/data/a.py']\n")
    put("tests/test_window.py", "def test_x(main_window):\n    pass\n")
    put("tests/test_other.py", "import os\n")
    put("tests/test_before.py", "open('before.json')\n")
    put("tests/data/before.json", "{}")
    put("tests/test_project_compat.py")
    monkeypatch.setattr(tf, "HUB", 2)
    return tmp_path


def pick(root, *changed):
    chosen, left = tf.choose(tf.Needs(root), changed)
    return {f.split("/")[-1]: far for f, (far, _) in chosen.items()}, left


def test_the_nearest_tests_and_the_ones_always_run(small):
    chosen, left = pick(small, "src/data/a.py")
    assert chosen == {"test_a.py": 1, "test_patched.py": 1, "test_lines.py": 1,
                      "test_b.py": 2, "test_project_compat.py": 3}
    # Three away, and through the window: named, not run.
    assert left == {"tests/test_c.py", "tests/test_window.py"}


def test_a_change_to_the_window_itself_runs_its_tests(small):
    chosen, _ = pick(small, "src/ui/main_window.py")
    assert chosen["test_window.py"] == 1


def test_a_changed_test_and_a_changed_data_file(small):
    assert pick(small, "tests/test_other.py")[0]["test_other.py"] == 0
    assert pick(small, "tests/data/before.json")[0]["test_before.py"] == 1


def test_a_change_to_conftest_runs_everything(small):
    (small / "tests/conftest.py").write_text("", encoding="utf-8")
    chosen, left = pick(small, "tests/conftest.py")
    assert "test_other.py" in chosen and len(chosen) == 9 and not left


def test_the_furthest_are_cut_first_and_never_the_ones_always_run():
    chosen = {"t/far": (2, "x"), "t/near": (1, "x"), "t/own": (0, "changed"), "t/z": (3, "always")}
    assert tf.nearest(chosen, 3) == ["t/own", "t/near", "t/z"]


def test_only_what_changed_since_the_start(small, capsys):
    assert tf.main(["--start"], small) == 0
    assert tf.main([], small) == 0
    assert "Nothing changed" in capsys.readouterr().out
    (small / "src/data/c.py").write_text("Y = 2\n", encoding="utf-8")
    (small / "src/data/new.py").write_text("", encoding="utf-8")
    (small / "tests/test_other.py").unlink()
    before = json.loads((small / tf.NOTE).read_text(encoding="utf-8"))
    assert tf.since(small, before) == ["src/data/c.py", "src/data/new.py", "tests/test_other.py"]
    tf.main([], small)
    said = capsys.readouterr().out
    assert "tests/test_c.py" in said and "tests/test_a.py" not in said


def test_a_module_taken_away_runs_the_tests_of_what_used_it(small):
    (small / "src/data/a.py").unlink()
    chosen, _ = tf.choose(tf.Needs(small, gone=["src/data/a.py"]), ["src/data/a.py"])
    assert {"tests/test_a.py", "tests/test_b.py"} <= set(chosen)


def test_a_name_that_is_no_file_is_said(small, capsys):
    assert tf.main(["src/data/nope.py"], small) == 2
    assert "No such file" in capsys.readouterr().out


def test_the_tests_always_run_are_there():
    missing = [n for n in tf.ALWAYS if not (tf.ROOT / "tests" / n).exists()]
    assert missing == []

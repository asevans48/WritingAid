"""SP.13: how much room the machine has for kept work. Counts, never times."""

from __future__ import annotations

import os
import sys
from collections import namedtuple

import pytest

from src.utils import room

Usage = namedtuple("Usage", "total used free")
GB = 1024 ** 3


@pytest.fixture(autouse=True)
def _fresh():
    room.reset()
    yield
    room.reset()


@pytest.mark.parametrize("free_gb, budget", [
    (1.9, 0),            # under 2 GB free: nothing on disk
    (2.0, 40),           # two hundredths of 2 GB
    (5.0, 102),
    (50.0, 200),         # never more than 200 MB
    (500.0, 200),
])
def test_disk_budget_follows_the_free_space(tmp_path, monkeypatch, free_gb, budget):
    monkeypatch.setattr(room.shutil, "disk_usage",
                        lambda p: Usage(1000 * GB, 0, int(free_gb * GB)))
    assert room.disk_budget_mb(tmp_path / "kept") == budget
    assert (tmp_path / "kept").is_dir()


def test_a_folder_that_cannot_be_written_has_no_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(room.os, "access", lambda p, mode: False)
    assert room.disk_budget_mb(tmp_path / "kept") == 0


def test_a_folder_that_cannot_be_made_has_no_budget(tmp_path):
    blocker = tmp_path / "a file"
    blocker.write_text("x")
    assert room.disk_budget_mb(blocker / "kept") == 0


def test_the_disk_is_asked_once_in_a_run(tmp_path, monkeypatch):
    asked = []

    def usage(p):
        asked.append(p)
        return Usage(1000 * GB, 0, 100 * GB)
    monkeypatch.setattr(room.shutil, "disk_usage", usage)
    for _ in range(5):
        room.disk_budget_mb(tmp_path)
    assert len(asked) == 1


@pytest.mark.parametrize("gb, chapters", [(32, None), (8, None), (7.9, 5), (4, 5), (2, 5)])
def test_chapters_in_memory_follow_the_machine(gb, chapters):
    room.set_for_tests(memory=gb)
    assert room.chapters_in_memory() == chapters


def test_memory_is_read_from_sysconf_without_psutil(monkeypatch):
    sys.modules.pop("psutil", None)
    monkeypatch.setattr(room.os, "sysconf",
                        lambda name: {"SC_PHYS_PAGES": 4 * 1024 ** 2, "SC_PAGE_SIZE": 4096}[name])
    assert room.memory_gb() == pytest.approx(16.0)
    assert "psutil" not in sys.modules


def test_psutil_only_where_sysconf_cannot_say(monkeypatch):
    def cannot(name):
        raise ValueError(name)
    monkeypatch.setattr(room.os, "sysconf", cannot)
    psutil = pytest.importorskip("psutil")
    assert room.memory_gb() == pytest.approx(psutil.virtual_memory().total / GB)


def test_set_for_tests_and_reset(tmp_path):
    room.set_for_tests(disk_mb=0, chapters=2)
    assert room.disk_budget_mb(tmp_path) == 0
    assert room.chapters_in_memory() == 2
    room.reset()
    assert room.chapters_in_memory() in (None, 5)


def test_room_loads_no_qt():
    import subprocess
    code = ("import sys; import src.utils.room as r; r.memory_gb(); r.chapters_in_memory(); "
            "print(any(m.startswith('PyQt6') for m in sys.modules))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    assert out.stdout.strip() == "False", out.stderr

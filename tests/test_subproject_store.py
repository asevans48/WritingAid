"""J.4: ``<project>.subprojects.json``, the store the later phase J pieces
add to (subprojects.md, *Stored*). Written before the code; no Qt."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import subproject_store as store  # noqa: E402
from src.models.project import WriterProject  # noqa: E402


def _copy(tmp_path, name):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _unstamped(path):
    return re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", path.read_bytes())


def test_the_path_sits_beside_the_project(tmp_path):
    p = _load(_copy(tmp_path, "novel_novellas"))
    assert store.path(p) == Path(p.project_path).with_name("Harbour Light.subprojects.json")


def test_no_file_until_a_group_is_made(tmp_path):
    p = _load(_copy(tmp_path, "novel_novellas"))
    assert store.load(p) == {} and store.groups(p) == []
    assert store.group_of(p, p.subprojects[0].id) is None
    assert not store.path(p).exists()
    gid = store.new_group(p, "Harbour books")
    assert gid and store.path(p).exists()
    data = json.loads(store.path(p).read_text())
    assert data["version"] == 1
    assert data["groups"] == [{"id": gid, "name": "Harbour books", "members": []}]


def test_an_empty_name_is_refused(tmp_path):
    p = _load(_copy(tmp_path, "novel_novellas"))
    assert store.new_group(p, "   ") is None
    assert not store.path(p).exists()


def test_put_moves_a_scope_into_one_group_at_most(tmp_path):
    p = _load(_copy(tmp_path, "novel_novellas"))
    fall, ret = (sp.id for sp in p.subprojects)
    a = store.new_group(p, "A")
    b = store.new_group(p, "B")
    assert store.put(p, fall, a) and store.put(p, None, a)       # the first subproject too
    assert store.group_of(p, fall) == a and store.group_of(p, None) == a
    assert store.put(p, fall, b)
    assert store.group_of(p, fall) == b
    assert [g["members"] for g in store.groups(p)] == [["main"], [fall]]
    assert store.put(p, fall, None)
    assert store.group_of(p, fall) is None
    assert store.put(p, ret, a)
    assert store.members(p, a) == [None, ret]


def test_rename_and_remove(tmp_path):
    p = _load(_copy(tmp_path, "novel_novellas"))
    fall = p.subprojects[0].id
    g = store.new_group(p, "A")
    store.put(p, fall, g)
    assert store.rename_group(p, g, "Harbour")
    assert store.groups(p)[0]["name"] == "Harbour"
    assert not store.rename_group(p, g, " ")
    assert store.remove_group(p, g)
    assert store.groups(p) == [] and store.group_of(p, fall) is None
    assert [sp.id for sp in p.subprojects][0] == fall          # the members stay


def test_unknown_keys_survive_a_change(tmp_path):
    p = _load(_copy(tmp_path, "novel_novellas"))
    store.path(p).write_text(json.dumps({
        "version": 1, "plot_links": {"x": [{"from": "main", "all": True}]},
        "groups": [{"id": "g1", "name": "Old", "members": [], "colour": "teal"}]}))
    assert store.rename_group(p, "g1", "New")
    data = json.loads(store.path(p).read_text())
    assert data["plot_links"] == {"x": [{"from": "main", "all": True}]}
    assert data["groups"][0] == {"id": "g1", "name": "New", "members": [], "colour": "teal"}


def test_a_member_that_is_gone_is_kept_and_not_given(tmp_path):
    p = _load(_copy(tmp_path, "novel_novellas"))
    fall = p.subprojects[0].id
    store.path(p).write_text(json.dumps({
        "version": 1, "groups": [{"id": "g1", "name": "A", "members": ["gone1", fall]}]}))
    assert store.members(p, "g1") == [fall]
    g2 = store.new_group(p, "B")
    store.put(p, fall, g2)
    data = json.loads(store.path(p).read_text())
    assert data["groups"][0]["members"] == ["gone1"]


def test_an_unreadable_file_is_set_aside_not_written_over(tmp_path):
    p = _load(_copy(tmp_path, "novel_novellas"))
    store.path(p).write_text("{ not json")
    assert store.groups(p) == []
    aside = [f for f in store.path(p).parent.iterdir() if ".unreadable-" in f.name]
    assert len(aside) == 1 and aside[0].read_text() == "{ not json"


def test_a_newer_apps_file_is_read_and_never_written(tmp_path):
    p = _load(_copy(tmp_path, "novel_novellas"))
    raw = json.dumps({"version": 2, "groups": [{"id": "g1", "name": "A", "members": []}]})
    store.path(p).write_text(raw)
    assert [g["name"] for g in store.groups(p)] == ["A"]
    assert store.new_group(p, "B") is None
    assert store.path(p).read_text() == raw


def test_an_unsaved_project_keeps_none(tmp_path):
    from src.models.project import Manuscript
    p = WriterProject(name="Loose", manuscript=Manuscript(title="Loose"))
    assert not store.can_keep(p)
    assert store.new_group(p, "A") is None
    assert store.groups(p) == []


def test_the_project_file_is_byte_for_byte_after_a_group(tmp_path):
    path = _copy(tmp_path, "novel_novellas")
    p = _load(path)
    p.save_project(str(path))
    settled = _unstamped(path)
    g = store.new_group(p, "A")
    store.put(p, p.subprojects[0].id, g)
    store.remove_group(p, g)
    p = _load(path)
    p.save_project(str(path))
    assert _unstamped(path) == settled


def test_the_project_opens_in_the_code_from_before_phase_j(tmp_path):
    """The project file alone is enough: the code from before phase J (the
    commit J.1 noted) loads a project with a group, without the store."""
    made = json.loads((BEFORE / "made.json").read_text())
    old = tmp_path / "old"
    old.mkdir()
    try:
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", made["commit"], "src"],
                                 capture_output=True, check=True).stdout
    except Exception as e:                      # no git here: nothing to compare with
        pytest.skip(f"git archive not available: {e}")
    subprocess.run(["tar", "-x", "-C", str(old)], input=archive, check=True)
    assert not (old / "src" / "data" / "subproject_store.py").exists()
    path = _copy(tmp_path, "novel_novellas")
    p = _load(path)
    g = store.new_group(p, "A")
    store.put(p, p.subprojects[0].id, g)
    code = ("import sys; sys.path.insert(0, sys.argv[1]);"
            "from src.models.project import WriterProject;"
            "p = WriterProject.load_project(sys.argv[2]);"
            "print(len(p.subprojects), p.subprojects[0].name)")
    out = subprocess.run([sys.executable, "-c", code, str(old), str(path)],
                         capture_output=True, text=True, cwd=str(old))
    assert out.returncode == 0, out.stderr[-2000:]
    assert out.stdout.strip().endswith("2 The Fall")


def test_the_safety_check_reads_the_file_and_leaves_it(tmp_path, capsys):
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_project_safety as safety
    path = _copy(tmp_path, "novel_novellas")
    p = _load(path)
    g = store.new_group(p, "A")
    store.put(p, p.subprojects[0].id, g)
    before = safety.snapshot(path.parent)
    assert safety.check(path) is True
    out = capsys.readouterr().out
    assert "subprojects.json: 1 group(s)" in out and "“A”" not in out
    assert safety.snapshot(path.parent) == before

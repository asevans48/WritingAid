"""Round 242: the critique's history and resume files are the project's, not
the folder's (``src/data/critique_files.py``). Old shared files are read where
they are, and never written, moved or deleted. Invented projects; no model."""

from __future__ import annotations

import importlib
import json
from types import SimpleNamespace as NS

import pytest

from src.data import critique_files as files
from src.models.project import Chapter, Manuscript, Subproject, WriterProject

# conftest sends these to one scratch file for every project: here the real
# paths are under test (everything is in tmp_path).
_hist = importlib.import_module("src.data.critique_history")
_res = importlib.import_module("src.data.critique_resume")
_REAL = (_hist.history_path, _res.resume_path)


@pytest.fixture(autouse=True)
def _real_paths(monkeypatch, tmp_path):
    monkeypatch.setattr(_hist, "history_path", _REAL[0])
    monkeypatch.setattr(_res, "resume_path", _REAL[1])
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    files._seen.clear()


def _project(folder, name, titles, sub=None):
    p = WriterProject(name=name, manuscript=Manuscript(title=name))
    p.manuscript.chapters = [Chapter(id=f"{name}{i}", number=i + 1, title=t, content="Rain.")
                             for i, t in enumerate(titles)]
    if sub:
        p.subprojects.append(Subproject(id=sub[0], name=sub[0], manuscript=Manuscript(
            title=sub[0], chapters=[Chapter(id="s" + sub[0], number=1, title=t, content="Fog.")
                                    for t in sub[1]])))
    folder.mkdir(parents=True, exist_ok=True)
    p.save_project(str(folder / f"{name}.writerproj"))
    return p


def _run(*titles, major="Too slow."):
    return {"timestamp": "2026-11-29T21:00:00", "scope_label": "", "has_llm": True,
            "chapters": {t: {"words": 10, "style": None, "reports": {
                "pacing": {"major": [major], "minor": [], "metrics": {}}}} for t in titles}}


def _report(*titles, major=()):
    return NS(run_kind=None, scope_id=None, scope_label="", has_llm=True, style_stats=None,
              chapters=[NS(chapter_title=t, word_count=9, sections=[NS(
                  report_type=NS(value="pacing"), metrics={}, major_issues=list(major),
                  minor_issues=[])]) for t in titles])


def _old(folder, data, name="critique_history.json"):
    path = folder / name
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return path, path.read_bytes(), path.stat().st_mtime_ns


def _as_it_was(old):
    path, raw, when = old
    assert path.read_bytes() == raw and path.stat().st_mtime_ns == when


def _names(folder):
    return sorted(p.name for p in folder.iterdir() if p.is_file())


def test_the_only_project_in_a_folder_has_all_of_the_old_file(tmp_path):
    p = _project(tmp_path, "Harbour", ["Chapter 1", "Chapter 2"])
    for twin in ("._Harbour.writerproj", "._Other.readiness.json", "._critique_history.json"):
        (tmp_path / twin).write_bytes(b"\x00\x05\x16\x07")          # a drive's twins of files
    data = {"chapter:Chapter 1": [_run("Chapter 1")], "manuscript:main": [_run("Old name")]}
    old = _old(tmp_path, data)
    before = _names(tmp_path)
    assert _hist.load(p) == data == _hist.view(p)
    assert _names(tmp_path) == before                                # looking writes nothing
    progress = _hist.record(p, _report("Chapter 1"))
    assert progress["chapters"][0]["fixed"] == [("pacing", "Too slow.")]
    _as_it_was(old)
    kept = json.loads((tmp_path / "Harbour.critique_history.json").read_text())
    assert kept["manuscript:main"] == data["manuscript:main"]
    assert len(kept["chapter:Chapter 1"]) == 2 and _hist.load(p) == kept


def test_two_projects_in_one_folder_do_not_mix(tmp_path):
    a = _project(tmp_path, "Harbour", ["Chapter 1", "The Pier"], sub=("aaaa1111", ["Low Tide"]))
    b = _project(tmp_path, "Orchard", ["Chapter 1", "The Cider Press"])
    data = {"chapter:Chapter 1": [_run("Chapter 1", major="Whose is this?")],
            "chapter:The Pier": [_run("The Pier")],
            "chapter@aaaa1111:Low Tide": [_run("Low Tide")],
            "chapter@dead0000:Low Tide": [_run("Low Tide")],         # a subproject of neither
            "manuscript:main": [_run("Chapter 1", "The Pier"),
                                _run("Chapter 1", "The Cider Press")]}
    old = _old(tmp_path, data)
    got_a, got_b = _hist.load(a), _hist.load(b)
    assert set(got_a) == {"chapter:The Pier", "chapter@aaaa1111:Low Tide", "manuscript:main"}
    assert set(got_b) == {"manuscript:main"}
    assert got_a["manuscript:main"] == data["manuscript:main"][:1]
    assert got_b["manuscript:main"] == data["manuscript:main"][1:]
    from src.ai.companion import _last_critique_issues
    assert _last_critique_issues(a, "Chapter 1") and "Whose" not in str(
        _last_critique_issues(a, "Chapter 1"))
    assert _hist.record(a, _report("Chapter 1", major=["Mine."])) is None      # a first run
    assert _hist.record(b, _report("Chapter 1", major=["Theirs."])) is None
    assert "Mine." not in json.dumps(_hist.load(b)) and "Theirs." not in json.dumps(_hist.load(a))
    for p, kept in ((a, got_a), (b, got_b)):                         # S.4 (a): dropped for good,
        own = json.loads(_hist.history_path(p).read_text(encoding="utf-8"))
        assert "Whose is this?" not in json.dumps(own) and "dead0000" not in json.dumps(own)
        for key, runs in kept.items():                               # and nothing else is
            assert all(r in own[key] for r in runs)
    _as_it_was(old)                                                  # what was unclear is there


def test_unclear_is_not_claimed(tmp_path):
    p = _project(tmp_path, "Harbour", ["The Pier"])
    old = _old(tmp_path, {"chapter:The Pier": [_run("The Pier")]})
    other = tmp_path / "Orchard.writerproj"
    other.write_text("{half", encoding="utf-8")                      # cannot be read: may be its
    assert _hist.load(p) == {}
    other.write_text(json.dumps({"manuscript": {"chapters": [{"title": "The Pier"}]}}))
    assert _hist.load(p) == {}                                       # both have that title
    other.write_text(json.dumps({"manuscript": {"chapters": [{"title": "Cider"}]}}))
    assert set(_hist.load(p)) == {"chapter:The Pier"}                # read again when it changed
    other.unlink()
    (tmp_path / "Orchard.readiness.json").write_text("{}")           # it was here once
    old2 = _old(tmp_path, {"chapter:The Pier": [_run("The Pier")],
                           "chapter:Chapter 1": [_run("Chapter 1")]})
    assert set(_hist.load(p)) == {"chapter:The Pier"}
    _as_it_was(old2)
    assert old[0] == old2[0]


def test_an_old_file_that_cannot_be_read_is_left_alone(tmp_path):
    p = _project(tmp_path, "Harbour", ["The Pier"])
    path = tmp_path / "critique_history.json"
    path.write_text("{half", encoding="utf-8")
    assert _hist.load(p) == {} == _hist.view(p)
    _hist.record(p, _report("The Pier"))
    assert path.read_text(encoding="utf-8") == "{half"
    assert (tmp_path / "Harbour.critique_history.json").exists()
    assert not [n for n in _names(tmp_path) if "unreadable" in n]


def test_its_own_file_unreadable_is_set_aside_as_before(tmp_path):
    p = _project(tmp_path, "Harbour", ["The Pier"])
    own = tmp_path / "Harbour.critique_history.json"
    own.write_text("{half", encoding="utf-8")
    assert _hist.view(p) == {} and own.exists()                      # a look moves nothing
    assert _hist.load(p) == {}
    assert [n for n in _names(tmp_path) if "unreadable" in n]


def test_a_project_never_saved_is_as_it_was(tmp_path):
    p = WriterProject(name="New one", manuscript=Manuscript(title="New one"))
    home = tmp_path / "home" / ".creativeos"
    assert _hist.history_path(p) == home / "critique_history" / "New_one.json"
    assert _res.resume_path(p) == home / "critique_resume" / "New_one.json"


# ── Resuming ───────────────────────────────────────────────────────────

def _parts(**kw):
    return {"format_version": 1, "parts": {k: {"section": {"v": v}, "entities": [],
                                               "saved_at": "2026-11-29T21:00:00"}
                                           for k, v in kw.items()}}


def test_a_stopped_run_is_picked_up_from_the_old_file(tmp_path):
    a = _project(tmp_path, "Harbour", ["The Pier"])
    b = _project(tmp_path, "Orchard", ["Cider"])
    old = _old(tmp_path, _parts(ka=1, kb=2), "critique_resume.json")
    assert _res.get(a, "ka")["section"] == {"v": 1}                  # the key is the text itself
    assert _res.count(a) == 0                                        # whose the rest are: unclear
    _res.put(a, "ka2", {"v": 3})
    assert _res.get(a, "ka") and _res.get(a, "ka2")
    _res.clear(a)                                                    # A's run finished
    assert _res.get(a, "ka") is None and _res.get(a, "ka2") is None and _res.count(a) == 0
    assert _res.get(b, "kb")["section"] == {"v": 2}                  # B's is still there to finish
    assert not (tmp_path / "Orchard.critique_resume.json").exists()
    _res.put(a, "ka3", {"v": 4})
    assert _res.get(a, "ka3") and _res.get(a, "ka") is None          # let go of for good
    assert _res.get(b, "ka3") is None
    _as_it_was(old)


def test_a_finished_run_with_nothing_kept_writes_nothing(tmp_path):
    p = _project(tmp_path, "Harbour", ["The Pier"])
    before = _names(tmp_path)
    _res.clear(p)
    assert _names(tmp_path) == before
    old = _old(tmp_path, _parts(), "critique_resume.json")           # the writer's is empty
    _res.clear(p)
    assert _names(tmp_path) == sorted(before + ["critique_resume.json"])
    _as_it_was(old)


def test_alone_in_its_folder_the_old_parts_are_counted(tmp_path):
    p = _project(tmp_path, "Harbour", ["The Pier"])
    _old(tmp_path, _parts(k=1), "critique_resume.json")
    assert _res.count(p) == 1


def test_a_newer_apps_files_are_left_be(tmp_path):
    p = _project(tmp_path, "Harbour", ["The Pier"])
    own = tmp_path / "Harbour.critique_resume.json"
    own.write_text(json.dumps({"format_version": 9, "parts": {"k": {}}}))
    raw = own.read_bytes()
    _res.put(p, "x", {"v": 1})
    _res.clear(p)
    assert own.read_bytes() == raw

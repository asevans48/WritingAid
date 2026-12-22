"""SP.3: the results file (``<project>.readiness.json``) is read once and kept
until it changes. Written before the code.

The file holds what the checks found and the writer's own choices, so most of
this is about the copy never being out of date, never being changed by a
reader, and never putting anything in the file that was not there before.
Nothing here asserts a time."""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = ROOT / "tests" / "data" / "files_beside_the_project.json"
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from src.data import readiness_state as rs  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models.project import Chapter, WriterProject  # noqa: E402


# ── A window on the small sample ──────────────────────────────────────

@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def main_window(app, monkeypatch):
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QMessageBox, QToolTip
    from src.ui.main_window import MainWindow
    from src.utils.proofing import LanguageToolEngine
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: QMessageBox.StandardButton.No))
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    # Saving starts a thread that would ask a model for the project's summary.
    monkeypatch.setattr(MainWindow, "_update_project_summary", lambda self: None)
    style, tips = app.styleSheet(), QToolTip.palette()
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    app.processEvents()
    yield win
    try:
        win._autosave_timer.stop()
    except Exception:
        pass
    from src.ui import background
    background.wait_all(10000)
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def _stored_results(chapter_ids):
    """A results file in use: three chapters' results and keys of every sort,
    one of them from an app this one does not know."""
    item = {"text": "a rëd door", "start": 4, "end": 14, "reason": "said twice — “near”",
            "key": "repetition:door", "verdict": "open"}
    return {"format_version": 1, "later": {"kept": [1, 2.50, None, True, {"deep": ["x"]}]},
            "dismissed": {"spelling:quoin": {"as": "intended", "at": "2026-12-01"}},
            "spelling": {"told": "2026-12-01"},
            "manuscripts": {"main": {"route": "self", "chapters": {
                cid: {"stage": "draft", "text_hash": f"h{n}", "judged": False, "new": {"n": n},
                      "results": {"echo": {"check": "echo", "stage": "line", "status": "ready",
                                           "count": n, "items": [dict(item, start=n)],
                                           "measure": 0.1 + n, "key": f"k{n}"}}}
                for n, cid in enumerate(chapter_ids)}}}}


_STAMP = re.compile(r"\d{4}-\d\d-\d\d(?:T\d\d:\d\d(?::\d\d(?:\.\d+)?)?)?")


_BACKUP = re.compile(r"backup_\d{8}_\d{6}(?:_\d+)?\.md$")


def _beside(path):
    """{file: its text} for every file of the project, the dates and times of
    this run taken out of both (a chapter's backups are numbered in order)."""
    folder, out, seen = path.parent, {}, {}
    for p in sorted(folder.rglob("*")):
        if not p.is_file() or p.name == ".DS_Store":
            continue
        name = str(p.relative_to(folder))
        if _BACKUP.search(name):
            seen[p.parent] = seen.get(p.parent, 0) + 1
            name = _BACKUP.sub(f"backup {seen[p.parent]}", name)
        text = p.read_bytes().decode("utf-8")
        for where in sorted({str(folder), str(folder.resolve())}, key=len, reverse=True):
            text = text.replace(where, "<folder>")
        out[name] = _STAMP.sub("<when>", text)
    return out


def _use_it(app, win, path, monkeypatch, quiet):
    """Open the sample, open three chapters, type, choose, mark a stage, save,
    close; what is beside the project after each, and which of the two files
    read often were written, in order."""
    import importlib
    import src.data.companion_state as cs
    real = importlib.util.spec_from_file_location("_cs_paths", cs.__file__)
    module = importlib.util.module_from_spec(real)
    real.loader.exec_module(module)              # conftest moved the path: the real naming
    monkeypatch.setattr(cs, "state_path", module.state_path)
    from PyQt6.QtGui import QCloseEvent
    from src.ai import chapter_stages as cst
    from src.ai import intentional
    from src.utils import spelling_auto
    after, written = {}, []
    real_write = safe_store.write_text

    def write_text(to, *a, **k):
        if Path(to).name.endswith((".readiness.json", ".companion_state.json")):
            written.append(".".join(Path(to).name.split(".")[1:]))
        return real_write(to, *a, **k)
    monkeypatch.setattr(safe_store, "write_text", write_text)

    def look(when):
        after[when] = dict(_beside(path), **{"written since": "\n".join(written)})
        written.clear()
    win.current_project = p = WriterProject.load_project(str(path))
    ids = [c.id for c in p.manuscript.chapters]
    rs.readiness_path(p).write_text(json.dumps(_stored_results(ids)), encoding="utf-8")
    win._load_project_into_ui()
    quiet()
    look("opened")
    for n, cid in enumerate(ids):
        win.manuscript_editor.open_chapter(cid)
        quiet()
        if n == 1:
            editor = win.manuscript_editor.current_chapter_editor.editor
            cursor = editor.textCursor()
            cursor.insertText("The lamp was out again. ")
            quiet()
    look("three chapters, typed")
    assert cst.set_stage(p, None, [ids[0], ids[2]], "copyedit")
    assert spelling_auto.choose(p, "british")
    assert intentional.store(p, "spelling:gaol", {"text": "gaol", "as": "intended"}, "spelling")
    assert rs.store_chapter(p, None, ids[1], {"results": {"tense": {"status": "ready", "count": 0}},
                                              "judged": True})
    look("a stage marked, a spelling chosen")
    win._save_project()
    quiet()
    look("saved")
    # (The list of windows is one for the process: other tests' are not ours to close.)
    monkeypatch.setattr(win.window_manager, "get_secondary_windows", lambda: [])
    win.closeEvent(QCloseEvent())                # (called here, so that an error is said)
    quiet()
    look("closed")
    return after


def test_every_file_beside_the_project_is_what_it_was_byte_for_byte(app, main_window, tmp_path,
                                                                    monkeypatch):
    """Danger 13. ``EXPECTED`` was made by the code before SP.3. A later piece
    that means to change what is stored makes it again
    (``WRITINGAID_MAKE_EXPECTED=1``) and says so in its Outcome."""
    import speed_samples
    from src.ui import background

    def quiet():
        app.processEvents()
        background.wait_all(10000)
        app.processEvents()
    path = speed_samples.build("small", tmp_path / "small")
    got = _use_it(app, main_window, path, monkeypatch, quiet)
    if os.environ.get("WRITINGAID_MAKE_EXPECTED"):
        kept = {"first": got["opened"], "then": {}}      # later, only what changed
        before = got["opened"]
        for when, files in got.items():
            if when != "opened":
                kept["then"][when] = {
                    "changed": {k: v for k, v in files.items() if before.get(k) != v},
                    "gone": [k for k in before if k not in files]}
                before = files
        EXPECTED.write_text(json.dumps(kept, indent=1, ensure_ascii=False) + "\n",
                            encoding="utf-8")
    kept = json.loads(EXPECTED.read_text(encoding="utf-8"))
    wanted = {"opened": kept["first"]}
    files = kept["first"]
    for when, step in kept["then"].items():
        files = {k: v for k, v in files.items() if k not in step["gone"]}
        files.update(step["changed"])
        wanted[when] = files
    assert list(got) == list(wanted)
    for when in wanted:
        assert sorted(got[when]) == sorted(wanted[when]), when
        for name in wanted[when]:
            assert got[when][name] == wanted[when][name], (when, name)


# ── A project without a window ────────────────────────────────────────

def _project(folder, name="Alpha", chapters=3):
    folder.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name=name)
    p.manuscript.chapters = [Chapter(id=f"c{n}", number=n, title=f"Part {n}", content="Rain fell.")
                             for n in range(1, chapters + 1)]
    p.project_path = str(folder / f"{name}.writerproj")
    return p


def _parses():
    """Counted as the measuring script counts them: ``safe_store.load`` for
    the results file."""
    from measure_speed import _file_kind, count_calls
    return count_calls(safe_store, "load", key=_file_kind)


def _settle(project):
    """The file as if written a while ago, so that its time alone is trusted."""
    path = rs.read_path(project)
    os.utime(path, (path.stat().st_atime, path.stat().st_mtime - 60))


# ── Read once ─────────────────────────────────────────────────────────

def test_views_with_no_write_between_them_read_the_file_once(tmp_path):
    p = _project(tmp_path)
    rs.save(p, _stored_results(["c1", "c2", "c3"]))
    with _parses() as calls:
        first = rs.view(p)
        assert rs.view(p) is first
        rs.load(p), rs.stored_chapter(p, None, "c1"), rs.dismissed_keys(p), rs.part(p, "later")
        rs.history(p, None), rs.stored_book(p, None)
    assert calls.by_key["readiness"] == 1
    _settle(p)
    with _parses() as calls:
        assert rs.view(p) == first and rs.load(p) == first       # the same bytes, another time
    assert calls.by_key["readiness"] == 0


def test_a_save_is_seen_and_read_once(tmp_path):
    p = _project(tmp_path)
    rs.save(p, _stored_results(["c1"]))
    rs.view(p)
    with _parses() as calls:
        for n in range(4):
            assert rs.update(p, lambda d: d.update(count=n))
            assert rs.view(p)["count"] == n == rs.view(p)["count"]
            assert rs.load(p)["count"] == n
    assert calls.by_key["readiness"] == 4                         # once for each write


def test_a_settled_file_is_not_opened_again(tmp_path, monkeypatch):
    from src.data import read_cache
    p = _project(tmp_path)
    rs.save(p, _stored_results(["c1"]))
    _settle(p)
    rs.view(p)
    monkeypatch.setattr(read_cache, "_bytes", lambda key: pytest.fail("the file was opened"))
    assert rs.view(p)["manuscripts"]["main"]["route"] == "self"


# ── A change by anybody is seen ───────────────────────────────────────

def test_a_write_by_other_code_is_seen(tmp_path):
    """A second window, another process, an editor: a plain write."""
    p = _project(tmp_path)
    rs.save(p, {"format_version": 1, "manuscripts": {}, "n": 1})
    path = rs.readiness_path(p)
    for n in range(2, 6):
        assert rs.view(p)["n"] == n - 1
        path.write_text(json.dumps({"format_version": 1, "manuscripts": {}, "n": n}))
        assert rs.view(p)["n"] == n and rs.load(p)["n"] == n


def test_a_write_the_files_time_does_not_show_is_seen(tmp_path):
    """A drive that keeps time to two seconds: the same size, the same time,
    the same file. The bytes are compared while the file is that young."""
    from src.data import read_cache
    p = _project(tmp_path)
    rs.save(p, {"format_version": 1, "manuscripts": {}, "n": 1})
    path = rs.readiness_path(p)
    real = read_cache._stamp
    coarse = {}

    def stamp(key):
        got = real(key)
        return None if got is None else coarse.setdefault(key, (got[0], got[1], 0, 0))
    read_cache._stamp = stamp
    try:
        assert rs.view(p)["n"] == 1
        path.write_text(path.read_text().replace('"n": 1', '"n": 2').replace('"n":1', '"n":2'))
        assert rs.view(p)["n"] == 2 == rs.load(p)["n"]
    finally:
        read_cache._stamp = real


def test_load_for_changing_never_trusts_the_time(tmp_path):
    """What will be saved over the file is made from its bytes, even if the
    file's time, size and identity all look the same."""
    from src.data import read_cache
    p = _project(tmp_path)
    rs.save(p, {"format_version": 1, "manuscripts": {}, "n": 1})
    path = rs.readiness_path(p)
    _settle(p)
    frozen = read_cache._stamp(read_cache._key(path))
    real = read_cache._stamp
    read_cache._stamp = lambda key: frozen
    try:
        rs.view(p)
        path.write_text(path.read_text().replace('"n": 1', '"n": 2'))
        rs.update(p, lambda d: d.update(mine=True))
    finally:
        read_cache._stamp = real
    kept = json.loads(path.read_text())
    assert kept["n"] == 2 and kept["mine"] is True


def test_made_removed_and_made_again(tmp_path):
    p = _project(tmp_path)
    path = rs.readiness_path(p)
    empty = {"format_version": 1, "manuscripts": {}}
    with _parses() as calls:
        assert rs.view(p) == empty and rs.view(p) == empty and rs.load(p) == empty
    assert calls.by_key["readiness"] == 1                         # missing is remembered too
    for n in (1, 2):
        path.write_text(json.dumps(dict(empty, n=n)))
        assert rs.view(p)["n"] == n
        path.unlink()
        assert rs.view(p) == empty and rs.load(p) == empty


def test_another_process_is_seen(tmp_path):
    import subprocess
    p = _project(tmp_path)
    rs.save(p, _stored_results(["c1"]))
    assert rs.view(p)["manuscripts"]["main"]["chapters"]["c1"]["stage"] == "draft"
    code = ("import sys; from types import SimpleNamespace as N; from src.ai import chapter_stages "
            "as c; assert c.set_stage(N(project_path=sys.argv[1], name=''), None, ['c1'], 'copyedit')")
    subprocess.run([sys.executable, "-c", code, p.project_path], cwd=str(ROOT), check=True,
                   env=dict(os.environ))
    from src.ai import chapter_stages as cst
    assert cst.stage_of(p, None, "c1") == "copyedit"


# ── Another project's results are never shown ─────────────────────────

def test_switching_saving_as_and_restoring(tmp_path):
    from src.ai import chapter_stages as cst
    a, b = _project(tmp_path / "one", "Same"), _project(tmp_path / "two", "Same")
    cst.set_stage(a, None, ["c1"], "copyedit")
    cst.set_stage(b, None, ["c1"], "scene")
    for _ in range(3):
        assert (cst.stage_of(a, None, "c1"), cst.stage_of(b, None, "c1")) == ("copyedit", "scene")
    # Saved under another name: that file's results, which are none yet.
    a.project_path = str(tmp_path / "one" / "New name.writerproj")
    assert cst.stage_of(a, None, "c1") == ""
    cst.set_stage(a, None, ["c1"], "line")
    a.project_path = str(tmp_path / "one" / "Same.writerproj")
    assert cst.stage_of(a, None, "c1") == "copyedit"
    # Put back from a copy, its old time and all (as a restored folder has).
    import shutil
    path = rs.readiness_path(a)
    shutil.copy2(path, tmp_path / "kept")
    cst.set_stage(a, None, ["c1"], "proof")
    assert cst.stage_of(a, None, "c1") != "copyedit"
    shutil.copy2(tmp_path / "kept", path)
    assert cst.stage_of(a, None, "c1") == "copyedit"
    # The folder gone and another project put in its place.
    shutil.rmtree(tmp_path / "one")
    shutil.copytree(tmp_path / "two", tmp_path / "one")
    assert cst.stage_of(a, None, "c1") == "scene"


def test_the_folders_old_shared_file_gives_way_to_the_projects_own(tmp_path):
    p = _project(tmp_path)
    old = tmp_path / "readiness.json"
    old.write_text(json.dumps({"dismissed": {"spelling:teh": {}}, "manuscripts": {}}))
    assert rs.dismissed_keys(p) == {"spelling:teh"}
    before = old.read_bytes()
    rs.update(p, lambda d: d["dismissed"].update({"spelling:adn": {}}))
    assert rs.dismissed_keys(p) == {"spelling:teh", "spelling:adn"}
    assert old.read_bytes() == before


def test_only_a_handful_of_files_is_kept(tmp_path):
    from src.data import read_cache
    for n in range(read_cache.MAX_FILES * 2):
        p = _project(tmp_path / str(n))
        rs.save(p, {"format_version": 1, "manuscripts": {}, "n": n})
        assert rs.view(p)["n"] == n
    assert len(read_cache._kept) <= read_cache.MAX_FILES


# ── Nobody can change the shared copy ─────────────────────────────────

def test_a_view_cannot_be_changed(tmp_path, refused_changes):
    import copy
    import pickle
    from src.data.read_cache import ReadOnlyError
    p = _project(tmp_path)
    rs.save(p, _stored_results(["c1"]))
    v = rs.view(p)
    deep = v["later"]["kept"][4]["deep"]                          # four levels down
    result = v["manuscripts"]["main"]["chapters"]["c1"]["results"]["echo"]

    def ior(x, y):
        x |= y

    def iadd(x, y):
        x += y

    def remove(x, k):
        del x[k]
    for d in (v, v["dismissed"], result, result["items"][0]):
        k = next(iter(d))
        for change in (lambda: d.__setitem__("x", 1), lambda: remove(d, k), lambda: d.pop(k),
                       d.popitem, d.clear, lambda: d.update(x=1), lambda: d.setdefault("x", 1),
                       lambda: ior(d, {"x": 1})):
            with pytest.raises(ReadOnlyError):
                change()
    for x in (deep, v["later"]["kept"], result["items"]):
        for change in (lambda: x.append(1), lambda: x.extend([1]), lambda: x.insert(0, 1), x.pop,
                       lambda: x.remove(x[0]), x.clear, x.reverse, x.sort, lambda: remove(x, 0),
                       lambda: x.__setitem__(0, 1), lambda: iadd(x, [1])):
            with pytest.raises(ReadOnlyError):
                change()
    assert refused_changes
    assert v == rs.load(p) == json.loads(rs.readiness_path(p).read_text())
    # It reads, and is written, as any dictionary.
    assert isinstance(v, dict) and isinstance(deep, list) and json.dumps(v) == json.dumps(rs.load(p))
    for mine in (copy.deepcopy(v), copy.copy(v), pickle.loads(pickle.dumps(v))):
        mine["later"]["kept"].append("mine")
        assert type(mine) is dict and v["later"]["kept"][-1] != "mine"


def test_what_a_caller_is_given_to_change_is_its_own(tmp_path):
    """``load``, and every part handed out as a copy, all the way down."""
    p = _project(tmp_path)
    rs.save(p, dict(_stored_results(["c1"]), ledger={"main": {"c1": {"facts": [{"a": 1}]}}}))
    rs.update(p, lambda d: d["manuscripts"]["main"].update(
        book={"results": {"arc": {"items": [1]}}}, history=[{"date": "2026-12-01", "x": [1]}]))
    before = json.dumps(rs.view(p))
    a, b = rs.load(p), rs.load(p)
    a["manuscripts"]["main"]["chapters"]["c1"]["results"]["echo"]["items"].clear()
    a["later"] = None
    assert b["later"] and b["manuscripts"]["main"]["chapters"]["c1"]["results"]["echo"]["items"]
    ch = rs.stored_chapter(p, None, "c1")
    ch["results"]["echo"]["items"][0]["text"] = "changed"
    rs.stored_book(p, None)["results"]["arc"]["items"].append(2)
    rs.history(p, None)[0]["x"].append(2)
    rs.part(p, "ledger")["main"]["c1"]["facts"][0]["a"] = 2
    assert json.dumps(rs.view(p)) == before == json.dumps(rs.load(p))


def test_a_fact_is_still_changed_by_hand(tmp_path):
    """The ledger changes what it was given, then saves it: it has its own."""
    from src.ai import story_ledger as sl
    p = _project(tmp_path)
    text = p.manuscript.chapters[0].content
    rs.update(p, lambda d: d.update({sl.KEY: {"main": {"c1": {"facts": [
        {"subject": "Rain", "fact": "it fell", "quote": "Rain fell."}]}}}}))
    rs.view(p)
    ledger = sl.Ledger(p, None, p.manuscript.chapters, {"c1": text})
    assert ledger.edit("c1", "Rain fell.", "Rain", "it fell hard")
    assert rs.view(p)[sl.KEY]["main"]["c1"]["facts"][0]["fact"] == "it fell hard"


# ── Nothing newer is written over ─────────────────────────────────────

def test_a_second_windows_stage_is_not_lost(tmp_path):
    """Danger 1: this window has looked (and holds an old copy), another
    writes a stage, this one writes another chapter's."""
    from src.ai import chapter_stages as cst
    p, other_window = _project(tmp_path), _project(tmp_path)
    cst.set_stage(p, None, ["c1"], "scene")
    old, shared = rs.load(p), rs.view(p)
    assert cst.set_stage(other_window, None, ["c2"], "copyedit")
    assert cst.set_stage(p, None, ["c3"], "line")
    assert cst.stages(p, None) == {"c1": "scene", "c2": "copyedit", "c3": "line"}
    # And written by somebody who does not go through this process's cache.
    path = rs.readiness_path(p)
    data = json.loads(path.read_text())
    data["manuscripts"]["main"]["chapters"]["c2"]["stage"] = "scene"
    path.write_text(json.dumps(data))
    assert cst.set_stage(p, None, ["c1"], "line")
    assert cst.stages(p, None) == {"c1": "line", "c2": "scene", "c3": "line"}
    assert set(old["manuscripts"]["main"]["chapters"]) == {"c1"} == set(
        shared["manuscripts"]["main"]["chapters"])                # what was taken did not move


def test_a_newer_apps_file_is_still_only_read(tmp_path):
    p = _project(tmp_path)
    path = rs.readiness_path(p)
    path.write_text(json.dumps({"format_version": 99, "manuscripts": {}, "x": 1}))
    before = path.read_bytes()
    assert rs.view(p)["x"] == 1 and rs.is_read_only(rs.view(p))
    assert not rs.update(p, lambda d: d.update(x=2))
    assert path.read_bytes() == before


# ── An unreadable file is not an empty one ────────────────────────────

def test_an_unreadable_file_is_set_aside_once_and_told_once(tmp_path):
    safe_store._reset_for_tests()
    told = []
    safe_store.set_notifier(told.append)
    try:
        p = _project(tmp_path)
        rs.save(p, _stored_results(["c1"]))
        rs.view(p)
        path = rs.readiness_path(p)
        path.write_text('{"format_version": 1, "manuscripts": {"main"')
        for _ in range(3):
            assert rs.view(p) == {"format_version": 1, "manuscripts": {}} == rs.load(p)
        aside = list(tmp_path.glob("*.unreadable-*"))
        assert len(aside) == 1 and aside[0].read_text().endswith('"main"') and len(told) == 1
        assert rs.update(p, lambda d: d.update(fresh=True)) and rs.view(p)["fresh"] is True
        assert len(list(tmp_path.glob("*.unreadable-*"))) == 1 == len(told)
    finally:
        safe_store._reset_for_tests()


def test_one_that_cannot_be_set_aside_is_never_kept_nor_written_over(tmp_path, monkeypatch):
    """It is tried again at every reading, as before, and once it can be read
    again what it holds is seen and can be saved."""
    from src.data import read_cache
    safe_store._reset_for_tests()
    try:
        p = _project(tmp_path)
        path = rs.readiness_path(p)
        good = json.dumps({"format_version": 1, "manuscripts": {}, "n": 1})
        path.write_text(good[:-1])
        real = os.replace

        def refuse(a, b):
            if ".unreadable-" in str(b):
                raise PermissionError("no")
            return real(a, b)
        monkeypatch.setattr(safe_store.os, "replace", refuse)
        with _parses() as calls:
            for _ in range(3):
                assert "n" not in rs.view(p)
        assert calls.by_key["readiness"] == 3
        assert read_cache._key(path) not in read_cache._kept
        assert not rs.update(p, lambda d: d.update(mine=1))
        assert path.read_text() == good[:-1]
        path.write_text(good)
        assert rs.view(p)["n"] == 1 and rs.update(p, lambda d: d.update(mine=1))
        assert json.loads(path.read_text())["n"] == 1
    finally:
        safe_store._reset_for_tests()


def test_a_failed_save_leaves_what_was_there(tmp_path, monkeypatch):
    p = _project(tmp_path)
    rs.save(p, {"format_version": 1, "manuscripts": {}, "n": 1})
    rs.view(p)

    def full(*_a, **_k):
        raise OSError("the disk is full")
    monkeypatch.setattr(safe_store, "write_text", full)
    assert not rs.update(p, lambda d: d.update(n=2))
    assert rs.view(p)["n"] == 1 == rs.load(p)["n"]


def test_a_reader_that_never_sets_a_file_aside_still_does_not(tmp_path):
    """The Feedback tab (D.13): a damaged file means nothing to show, and the
    file is left where it is. It uses the shared copy when there is one."""
    from src.ui import feedback_sources as fs
    p = _project(tmp_path)
    assert rs.kept(p) is None
    rs.save(p, _stored_results(["c1"]))
    assert fs._readiness_data(p) == rs.load(p)
    assert fs._readiness_data(p) is rs.view(p)
    path = rs.readiness_path(p)
    path.write_text("{not json")
    assert rs.kept(p) is None and fs._readiness_data(p) == {}
    assert path.read_text() == "{not json" and not list(tmp_path.glob("*.unreadable-*"))


# ── From several threads ──────────────────────────────────────────────

def test_threads_read_while_one_writes(tmp_path):
    """No error, nobody gets half a file, nobody goes back to an older one,
    and the last write is what everybody sees."""
    p = _project(tmp_path)
    size = 400

    def whole(n):
        return {"format_version": 1, "manuscripts": {}, "n": n, "rows": [n] * size}
    rs.save(p, whole(0))
    wrong, done = [], threading.Event()

    def reader(ask):
        last = 0
        try:
            while not done.is_set():
                got = ask(p)
                if got["rows"] != [got["n"]] * size or got["n"] < last:
                    wrong.append((last, got["n"], len(got["rows"])))
                last = got["n"]
        except Exception as e:                       # noqa: BLE001
            wrong.append(repr(e))
    threads = [threading.Thread(target=reader, args=(ask,)) for ask in (rs.view, rs.view, rs.load)]
    for t in threads:
        t.start()
    for n in range(1, 60):
        assert rs.update(p, lambda d: d.update(whole(n)))
    done.set()
    for t in threads:
        t.join(20)
    assert wrong == []
    assert rs.view(p)["n"] == 59 == rs.load(p)["n"]


def test_a_reading_overtaken_by_a_write_is_not_kept(tmp_path):
    """Read by one thread, written by another before the reading ends."""
    from src.data import read_cache
    p = _project(tmp_path)
    rs.save(p, {"format_version": 1, "manuscripts": {}, "n": 1})
    path = rs.readiness_path(p)

    def slow():
        data = json.loads(path.read_text())
        rs.save(p, {"format_version": 1, "manuscripts": {}, "n": 2})
        return data
    read_cache.drop(path)
    assert read_cache.get(path, slow)["n"] == 1                   # what it read
    assert rs.view(p)["n"] == 2 == rs.load(p)["n"]                # and nobody after it


# ── The companion's own file, the same way ────────────────────────────

def test_the_companions_file_is_read_once_too(tmp_path):
    from src.data import companion_state as cs
    p = _project(tmp_path / "book")
    cs.dismiss(p, "n1")
    with _parses() as calls:
        for _ in range(5):
            assert cs.dismissed(p) == {"n1"}
            assert cs.collapsed_sections(p) == cs.DEFAULT_COLLAPSED and not cs.touched_sections(p)
            cs.words_today(p)
    assert calls.total == 1
    mine = cs.load(p)
    mine["dismissed"].append("n2")
    assert cs.dismissed(p) == {"n1"}
    cs.set_section_collapsed(p, "memory", False)
    assert "memory" not in cs.collapsed_sections(p) and cs.dismissed(p) == {"n1"}
    cs.state_path(p).write_text(json.dumps({"dismissed": ["other"]}))
    assert cs.dismissed(p) == {"other"}


# ── In a window ───────────────────────────────────────────────────────

def test_chapters_revise_and_publish_read_nothing_that_has_not_changed(app, main_window, tmp_path):
    import speed_samples
    from src.ai import chapter_stages as cst
    from src.ui import background, screen_groups

    def quiet():
        """Until Revise's check has ended: nothing in the background and
        nothing written for a while (it starts again by a timer)."""
        seen, still, until = None, 0, time.monotonic() + 30
        while time.monotonic() < until:
            app.processEvents()
            background.wait_all(20000)
            app.processEvents()
            own = rs.readiness_path(p)
            now = own.stat().st_mtime_ns if own.exists() else 0
            still = still + 1 if now == seen else 0
            seen = now
            if still >= 40:
                return
            time.sleep(0.01)
    win = main_window
    path = speed_samples.build("small", tmp_path / "small")
    win.current_project = p = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    quiet()
    show = (lambda w: (screen_groups.show(win, w), quiet()))
    show(win.grader_widget)                                       # checks the book
    show(win.agent_manager)
    ids = [c.id for c in p.manuscript.chapters]
    win.manuscript_editor.open_chapter(ids[0])
    quiet()
    with _parses() as calls:
        win.manuscript_editor.open_chapter(ids[1])
        quiet()
    assert calls.by_key["readiness"] == 0
    from measure_speed import count_calls
    for _ in range(4):                                            # (Revise checks the book again
        with _parses() as calls, count_calls(rs, "save") as saves:     # when a chapter has been
            rs.view(p)                                            # open, and writes the day's
            show(win.grader_widget)                               # figure)
        assert calls.by_key["readiness"] <= saves.total + 1       # as it was found; each write
        if not saves.total:
            break
    with _parses() as calls, count_calls(rs, "save") as saves:
        show(win.agent_manager)
        show(win.grader_widget)
        show(win.agent_manager)
    assert calls.by_key["readiness"] <= saves.total, calls.by_key_caller
    with _parses() as calls, count_calls(rs, "save") as saves:
        show(win.agent_manager)
        show(win.video_studio_widget)
        show(win.agent_manager)
    assert saves.total == 0 == calls.by_key["readiness"], calls.by_key_caller
    rs.update(p, lambda d: d.update(written=1))
    with _parses() as calls:
        win.manuscript_editor.open_chapter(ids[2])
        quiet()
    assert calls.by_key["readiness"] == 1                         # changed: once
    # A stage marked in the list is in the panel's heading at once, and back.
    from src.ui import chapter_stage_ui as csu
    chapter = p.manuscript.chapters[2]
    assert cst.set_stage(p, None, [chapter.id], "copyedit")
    assert cst.label("copyedit") in csu.header_html(p, chapter)
    csu.on_header_link(win, p, chapter, "stage:line", lambda: None)
    assert cst.stages(p, None)[chapter.id] == "line"

"""9.1: the final sweep — one copyedit pass over the book, chapter by chapter."""

import json
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import chapter_stages as cst
from src.ai import readiness as rd
from src.data import sweep_record
from src.models.project import Chapter, Manuscript, WriterProject

WRONG = ("Teh rain fell on the harbor and the boats rocked slowly in the dark water.\n"
         "She walked to the door and opened it, and teh wind came in off the sea.\n")
CLEAN = ("The rain fell on the harbor and the boats rocked slowly in the dark water.\n"
         "She walked to the door and opened it, and the wind came in off the sea.\n")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    from src.ui import final_sweep
    final_sweep._ACTIVE.clear()
    yield
    final_sweep._ACTIVE.clear()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def wait(app):
    from src.ui import background, companion_panel
    for _ in range(30):
        app.processEvents()
        for t in list(companion_panel._RUNNING):
            t.wait(10000)
        background.wait_all(10000)
        app.processEvents()
        if not companion_panel._RUNNING and not background._RUNNING:
            app.processEvents()
            return


def _project(tmp_path, texts, stage="copyedit"):
    p = WriterProject(name="Book", manuscript=Manuscript(title="Book"))
    p.project_path = str(tmp_path / "book.writerproj")
    for n, text in enumerate(texts, 1):
        ch = Chapter(id=f"c{n}", number=n, title=f"Part {n}", folder_root=p.manuscript.folder_root)
        ch.content = text
        p.manuscript.chapters.append(ch)
    if stage:
        cst.set_stage(p, None, [c.id for c in p.manuscript.chapters], stage)
    return p


def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter(p.manuscript.chapters[0].id)
    me.show()
    app.processEvents()
    return me


def _close(app, me):
    from PyQt6.QtCore import QEvent
    me.close()
    me.deleteLater()
    wait(app)
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def _queue(me):
    return me.current_chapter_editor.companion.queue


def _accept_all(app, me):
    for _ in range(20):
        card = _queue(me).card
        if card.fix is None or not card.option_text():
            return
        card._accept()
        wait(app)


def _start(app, me, p):
    from src.ui import final_sweep
    assert final_sweep.start(me, p, None, ask=False)
    wait(app)
    return final_sweep.active(p)


def test_the_walk_visits_each_chapter_with_findings_in_order_and_the_record_lists_every_change(
        app, tmp_path):
    p = _project(tmp_path, [WRONG, CLEAN, WRONG, WRONG])
    me = _editor(app, p)
    s = _start(app, me, p)
    assert s is not None and s.left["c2"] == 0 and s.left["c1"] >= 2
    visited = []
    for _ in range(4):
        cid = me.current_chapter_editor.chapter.id
        visited.append(cid)
        queue = _queue(me)
        assert queue.stage == "copyedit"
        assert "Final sweep: chapter" in queue.card.status.text()
        assert "left in the book" in queue.card.status.text()
        _accept_all(app, me)
        status = queue.card.status.text()
        if "sweep-next" not in status:
            break
        assert "Next chapter with copyedit findings" in status
        queue.card.sweep_requested.emit("sweep-next")
        wait(app)
    assert visited == ["c1", "c3", "c4"]                       # the clean one is passed by
    assert "The final sweep is done" in _queue(me).card.status.text()
    _queue(me).find()                                        # checked again: still the end
    wait(app)
    assert "The final sweep is done" in _queue(me).card.status.text()
    for ch in p.manuscript.chapters:                         # the live one is in its editor
        text = me.current_chapter_editor.editor.toPlainText() if ch.id == "c4" else ch.content
        assert "teh" not in text.lower()
    record = sweep_record.last(p, None)
    assert record["ended"]
    me.open_chapter("c1")                                    # another chapter: the sweep is over
    wait(app)
    assert final_sweep_active(p) is None
    assert "Final sweep" not in _queue(me).card.status.text()
    assert [(c["chapter_id"], c["old"].lower(), c["new"].lower()) for c in record["changes"]] == \
        [(cid, "teh", "the") for cid in ("c1", "c1", "c3", "c3", "c4", "c4")]
    # Done when: the copyedit columns are clear (stored, for the scorecard).
    from src.data import readiness_state as rs
    for cid in ("c1", "c3", "c4"):
        res = rs.stored_chapter(p, None, cid)["results"]["spelling_grammar"]
        assert res["status"] == rd.Status.READY, cid
    _close(app, me)


def final_sweep_active(p):
    from src.ui import final_sweep
    return final_sweep.active(p)


def test_undo_in_a_chapter_reverses_its_changes_and_a_skipped_chapter_is_left_as_it_was(
        app, tmp_path):
    from src.ui import final_sweep
    p = _project(tmp_path, [WRONG, WRONG, WRONG])
    me = _editor(app, p)
    s = _start(app, me, p)
    ce = me.current_chapter_editor
    card = _queue(me).card
    card._accept()
    wait(app)
    assert ce.editor.toPlainText() != WRONG
    ce.editor.undo()                                         # the chapter's own undo
    assert ce.editor.toPlainText() == WRONG
    assert final_sweep.state_of(s.changes[0], ce.editor.toPlainText()) == "undone"
    _queue(me).card.sweep_requested.emit("sweep-next")       # leave the rest of c1
    wait(app)
    assert me.current_chapter_editor.chapter.id == "c2"
    _queue(me).card.sweep_requested.emit("sweep-next")       # skip c2 without a change
    wait(app)
    assert me.current_chapter_editor.chapter.id == "c3"
    assert p.manuscript.chapters[1].content == WRONG         # exactly as it was
    assert p.manuscript.chapters[0].content == WRONG
    _accept_all(app, me)
    status = _queue(me).card.status.text()
    assert "Still to fix" in status and "sweep-go:c1" in status and "sweep-go:c2" in status
    _queue(me).card.sweep_requested.emit("sweep-go:c2")      # back to one left behind
    wait(app)
    assert me.current_chapter_editor.chapter.id == "c2"
    _close(app, me)


def test_fix_all_then_the_same_in_the_next_chapter_each_confirmed(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QDialog
    from src.data import check_outcomes
    from src.ui import fix_all
    shown = []

    def accept(dlg):
        shown.append(dlg.editor.window())
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(fix_all.FixAllDialog, "exec", accept)
    p = _project(tmp_path, [WRONG, CLEAN, WRONG, WRONG])
    me = _editor(app, p)
    s = _start(app, me, p)
    queue = _queue(me)
    assert "sweep-fixall" in queue.card.status.text() and "Fix all 2 like this" in \
        queue.card.status.text()
    queue.card.sweep_requested.emit("sweep-fixall")
    wait(app)
    assert "teh" not in me.current_chapter_editor.editor.toPlainText().lower()
    assert s.kind_left == ["c3", "c4"]
    assert "The same in the next chapter (2 more)" in _queue(me).card.status.text()
    _queue(me).card.sweep_requested.emit("sweep-same")
    wait(app)
    assert me.current_chapter_editor.chapter.id == "c3"
    assert "teh" not in me.current_chapter_editor.editor.toPlainText().lower()
    assert len(shown) == 2                                   # the writer confirmed each
    assert s.kind_left == ["c4"]
    assert p.manuscript.chapters[3].content == WRONG         # not open: not touched
    record = sweep_record.last(p, None)["changes"]
    assert [c["chapter_id"] for c in record] == ["c1", "c1", "c3", "c3"]
    assert all(c["how"] == "fix all" for c in record)
    assert check_outcomes.counts(p)["spelling_grammar"]["accepted"] == 4   # one per place (4.3)
    _close(app, me)


def test_offered_only_when_every_chapter_is_at_copyedit_and_never_moves_a_stage(
        app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    from src.ui import final_sweep
    from src.ui.readiness_issues import ChapterIssues
    p = _project(tmp_path, [WRONG, WRONG], stage="")
    cst.set_stage(p, None, ["c1"], "proof")
    issues = ChapterIssues()
    issues.sweep_where = (p, None)
    assert "Start the final sweep" not in final_sweep.book_row_html(issues)
    asked = []
    monkeypatch.setattr(QMessageBox, "question",
                        lambda *a, **k: asked.append(a[2]) or QMessageBox.StandardButton.Cancel)
    me = _editor(app, p)
    menu = me.current_chapter_editor.checks_menu
    entry = next(a for a in menu.actions() if a.text() == final_sweep.MENU_TEXT)
    entry.trigger()
    wait(app)
    assert asked and "1 of 2 chapters are not at Copyedit" in asked[0]
    assert final_sweep.active(p) is None
    assert cst.stages(p, None) == {"c1": "proof"}             # never moved
    cst.set_stage(p, None, ["c2"], "copyedit")
    assert "Start the final sweep" in final_sweep.book_row_html(issues)
    # A chapter at Proof is swept at Copyedit (the stage on the card), its stage kept.
    s = _start(app, me, p)
    assert s is not None and _queue(me).stage == "copyedit"
    assert cst.stage_of(p, None, "c1") == "proof"
    assert "under way" in final_sweep.book_row_html(issues)
    _queue(me).card.sweep_requested.emit("sweep-end")
    wait(app)
    assert final_sweep.active(p) is None and _queue(me).stage == "proof"
    _close(app, me)


def test_the_record_in_the_critique_goes_to_each_place_and_puts_one_back(app, tmp_path):
    from src.ui import final_sweep
    from src.ui.readiness_issues import ChapterIssues
    p = _project(tmp_path, [WRONG, WRONG])
    me = _editor(app, p)
    _start(app, me, p)
    _accept_all(app, me)
    issues = ChapterIssues()
    assert final_sweep.show_record(issues, p, None)
    page = issues.toPlainText()
    assert "What the last sweep changed" in page and "Part 1" in page
    assert sum(1 for k, _ in issues._links if k == "sweep-back") == 2
    n, change, sweep_id = next(i for k, i in issues._links if k == "sweep-back")
    assert final_sweep.put_back(me, p, None, n, change, sweep_id)
    ce = me.current_chapter_editor
    assert ce.editor.toPlainText().lower().count("teh") == 1   # through the editor…
    ce.editor.undo()
    assert ce.editor.toPlainText().lower().count("teh") == 0   # …so one undo takes it back
    assert sweep_record.last(p, None)["changes"][n]["put_back"]
    _close(app, me)


def test_the_record_file_is_safe_and_an_old_project_has_none(tmp_path):
    p = _project(tmp_path, [WRONG], stage="")
    assert sweep_record.last(p, None) is None                # no file: no sweep, no error
    assert sweep_record.path_for(p) == tmp_path / "book.final_sweep.json"
    sid = sweep_record.start(p, None)
    assert sweep_record.add_change(p, None, sid, {"chapter_id": "c1", "old": "a", "new": "b"})
    assert sweep_record.end(p, None, sid)
    assert sweep_record.last(p, None)["changes"][0]["new"] == "b"
    sweep_record.path_for(p).write_text("{ not json")
    assert sweep_record.last(p, None) is None                # reading never sets aside
    sid = sweep_record.start(p, None)                        # writing sets it aside first
    assert sid and list(tmp_path.glob("book.final_sweep.json.unreadable-*"))
    data = json.loads(sweep_record.path_for(p).read_text())
    data["format_version"] = 99                              # from a newer app: read-only
    sweep_record.path_for(p).write_text(json.dumps(data))
    assert sweep_record.start(p, None) == ""
    assert json.loads(sweep_record.path_for(p).read_text())["format_version"] == 99


def test_changes_between_finds_each_place_with_its_context():
    from src.ui.final_sweep import changes_between
    before = "Teh cat sat.\nIt was very very late, said teh dog.\n"
    after = "The cat sat.\nIt was very late, said the dog.\n"
    found = changes_between(before, after)
    assert [(c["old"].strip(), c["new"]) for c in found] == [("Teh", "The"), ("very", ""),
                                                            ("teh", "the")]
    for c in found:
        assert c["after"] in after and c["before"] in before and c["old"] in c["before"]
        assert after[c["at"]:c["at"] + len(c["new"])] == c["new"]

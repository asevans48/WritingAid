"""G.2: Adapted from — links between parts of different manuscripts.

Kept in ``<project>.kind.json`` under ``"adapted_from"`` by the adaptation's
chapter id (``src/data/adapted_from.py``); on screen in the tree's chapter
right-click, its hover, the series page and the Companion's card
(``src/ui/adapted_from_ui.py``). No model.
"""

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import adapted_from as af
from src.models import chapter_backups as cb
from src.models import project_kind as pk
from src.models.project import Chapter, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

PIER = "Mara ran to the pier. The storm broke at dusk and nobody saw the truck leave.\n"
SCRIPT = ("## Cold open\nHOST: Nobody saw the truck leave the pier that night.\n"
          "[B-ROLL: the pier at night]\n")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    from src.ui import adapted_from_ui
    monkeypatch.setattr(adapted_from_ui, "open_compare",
                        lambda *a, **k: pytest.fail("the compare view opened unasked"))
    pk.set_current(None)
    yield
    pk.set_current(None)
    pk.forget()
    cb.unpin_all()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="novel", season="podcast"):
    """A saved project: a novel (c1–c3) and a season "The Fall" (f1, f2)."""
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(tmp_path / "Night Shift.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{n}", number=n, title=t, content=PIER)
                             for n, t in ((1, "The Storm"), (2, "The Pier"), (3, "Ash Road"))]
    sp = p.create_subproject("The Fall")
    sp.manuscript.chapters = [Chapter(id=f"f{n}", number=n, title=t, content=SCRIPT)
                              for n, t in ((1, "Low Tide"), (2, "The Call Log"))]
    p._normalize_manuscript_roots()
    pk.set_kind(p, kind)
    p.save_project(p.project_path)
    if season:
        assert pk.set_manuscript_kind(p, sp.id, season)
    return p


def _kind_json(p):
    path = pk.kind_path(p)
    return json.loads(path.read_text()) if path.exists() else None


def _reopen(p):
    q = WriterProject.load_project(p.project_path)
    pk.forget()
    return q


def _chapter(p, cid):
    return p.find_chapter_with_scope(cid)[1]


# ── The links ──────────────────────────────────────────────────────────

def test_a_link_saves_reopens_and_both_ends_show_it(tmp_path):
    p = _project(tmp_path)
    assert "adapted_from" not in _kind_json(p)                  # nothing until the first link
    assert af.link(p, "f1", "c2") and af.link(p, "f1", "c1")
    stored = _kind_json(p)["adapted_from"]
    assert set(stored["f1"]) == {"c1", "c2"}
    assert stored["f1"]["c2"]["print"] == cb.fingerprint(PIER)
    assert stored["f1"]["c2"]["at"][:4] == str(datetime.now().year)
    assert _kind_json(p)["manuscript_kinds"]                    # G.1's key kept
    q = _reopen(p)
    assert [l.source for l in af.sources(q, "f1")] == ["c1", "c2"]     # reading order
    assert [l.adaptation for l in af.adaptations(q, "c2")] == ["f1"]
    assert af.changed(q, "f1") == []
    # not to itself, nor within one manuscript, nor in an unsaved project
    assert not af.link(q, "f1", "f1") and not af.link(q, "f2", "f1")
    loose = WriterProject(name="x", manuscript=Manuscript(title="x"))
    assert not af.can_link(loose, "a", "b")
    assert af.unlink(q, "f1", "c1") and [l.source for l in af.sources(q, "f1")] == ["c2"]
    assert af.unlink(q, "f1", "c2") and "adapted_from" not in _kind_json(q)


def test_links_follow_a_rename_a_reorder_and_a_move(tmp_path):
    from src.data import chapter_move as cm
    p = _project(tmp_path)
    fall = p.subprojects[0]
    af.link(p, "f1", "c2")
    _chapter(p, "c2").title = "The Long Pier"                  # renamed
    p.manuscript.chapters.reverse()                            # reordered
    for n, c in enumerate(p.manuscript.chapters, 1):
        c.number = n
    assert [l.source for l in af.sources(p, "f1")] == ["c2"]
    r = cm.move_chapters(p, [(None, "c2")], fall.id, project_file=p.project_path)
    assert r.moved[0].chapter_id == "c2"                        # no clash: the id stays
    assert [l.adaptation for l in af.adaptations(p, "c2")] == ["f1"]
    # an id clash gives the moved part a new id: its links use it
    clash = Chapter(id="f1", number=4, title="Clash", content="Other text.")
    p.manuscript.chapters.append(clash)
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    before = pk.kind_path(p).read_bytes()
    r = cm.move_chapters(p, [(fall.id, "f1")], None, project_file=p.project_path)
    new = r.moved[0].chapter_id
    assert new != "f1" and set(_kind_json(p)["adapted_from"]) == {new}
    assert [l.source for l in af.sources(p, new)] == ["c2"]
    cm.undo(p, r, project_file=p.project_path)
    assert pk.kind_path(p).read_bytes() == before
    assert af.follow_chapters(p, [("zz", "yy")]) is None


def test_editing_the_source_raises_the_note_and_mark_as_reviewed_clears_it(tmp_path):
    p = _project(tmp_path)
    af.link(p, "f1", "c2")
    c2 = _chapter(p, "c2")
    c2.content = PIER + "She didn't answer.\n"
    assert [l.source for l in af.changed(p, "f1")] == ["c2"]
    c2.content = PIER.replace("\n", "  \r\n")                  # undone (the same words): nothing
    assert af.changed(p, "f1") == []
    c2.content = PIER + "She didn't answer.\n"
    assert af.mark_reviewed(p, "f1")
    assert af.changed(p, "f1") == []
    assert _kind_json(p)["adapted_from"]["f1"]["c2"]["print"] == cb.fingerprint(c2.content)
    assert not af.mark_reviewed(p, "f1")                        # nothing left to mark
    c2.content = PIER                                           # back as it was: changed again
    assert af.changed(p, "f1")


def test_show_what_changed_finds_the_saved_copy_and_it_is_never_pruned(tmp_path):
    p = _project(tmp_path)
    af.link(p, "f1", "c2")
    c2 = _chapter(p, "c2")
    for n in range(6):                                          # many saves since
        c2.content = PIER + f"Save number {n}.\n"
        p.save_project(p.project_path)
    link = af.sources(p, "f1")[0]
    found = af.saved_copy(p, link)
    assert found is not None and found[1] == PIER and found[0].startswith("Saved copy of ")
    # the pin: a copy an adaptation points at is kept, though neither among
    # the newest three nor the first of its day
    folder = tmp_path / "copies"
    folder.mkdir()
    copies = []
    for n in range(6):
        path = folder / f"backup_20261128_1{n}0000.md"
        path.write_text(PIER if n == 2 else f"Other text {n}.")
        copies.append((datetime(2026, 11, 28, 10 + n), path))
    cb.unpin_all()
    gone = cb.to_remove(copies, today=datetime(2026, 11, 28).date())
    assert copies[2][1] in gone
    af.all_links(p)                                             # the links pin their texts
    assert copies[2][1] not in cb.to_remove(copies, today=datetime(2026, 11, 28).date())
    assert sorted(gone) == sorted(cb.to_remove(copies, today=datetime(2026, 11, 28).date())
                                  + [copies[2][1]])


def test_the_compare_view_shows_the_saved_copy_beside_the_text(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    from src.ui import adapted_from_ui as ui
    from src.ui.revision_dialog import SAVED_COPY, RevisionDialog
    p = _project(tmp_path)
    af.link(p, "f1", "c2")
    c2 = _chapter(p, "c2")
    c2.content = PIER.replace("nobody", "everybody")
    p.save_project(p.project_path)
    opened = []
    monkeypatch.setattr(ui, "open_compare", lambda parent, ch, d, name, text:
                        opened.append((ch.id, name, text)))
    link = af.sources(p, "f1")[0]
    assert ui.show_changes(None, p, link) == ""
    assert opened[0][0] == "c2" and opened[0][2] == PIER
    dlg = RevisionDialog(chapter=c2, project_dir=Path(p.project_path).parent,
                         current_content=c2.content, saved_copy=(opened[0][1], PIER))
    assert dlg.revision_list.item(1).data(256) == SAVED_COPY
    assert dlg.revision_list.currentRow() == 1
    shown = dlg.left_pane.toHtml()
    assert "line-through" in shown and "everybody" in shown
    said = []
    monkeypatch.setattr(QMessageBox, "information", staticmethod(lambda *a: said.append(a[2])))
    drafts = len(c2.revisions)
    for act in (dlg._restore_selected, dlg._delete_selected, dlg._promote_selected,
                dlg._edit_alongside_selected):
        act()
    assert len(said) == 4 and all("not a draft" in s for s in said)
    assert len(c2.revisions) == drafts and c2.content == PIER.replace("nobody", "everybody")
    dlg.close()
    # a copy no longer kept: said plainly, nothing opened
    monkeypatch.setattr(af, "saved_copy", lambda project, l: None)
    assert "no longer kept" in ui.show_changes(None, p, link) and len(opened) == 1


# ── On screen ──────────────────────────────────────────────────────────

def _editor(app, p, cid="c1"):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter(cid)
    me.show()
    app.processEvents()
    return me


def _close(app, me):
    from PyQt6.QtCore import QEvent
    from src.ui import background
    me.close()
    me.deleteLater()
    background.wait_all(10000)
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def _menu_for(tree, scope, cid):
    from PyQt6.QtWidgets import QMenu
    from src.ui import adapted_from_ui as ui
    menu = QMenu()
    menu.addMenu(QMenu("Move to", menu))
    menu.addAction("Delete Chapter")
    tree._menu_target = (scope, cid)
    try:
        ui.add_to_chapter_menu(tree, menu)
    finally:
        tree._menu_target = None
    return menu


def _sub(menu, title):
    return next((a.menu() for a in menu.actions() if a.menu() is not None
                 and a.text() == title), None)


def test_the_trees_right_click_links_with_undo_and_hover_shows_both_ends(app, tmp_path):
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    pk.set_current(p)
    me = _editor(app, p)
    tree = me.manuscript_tree
    said = []
    tree.announce = lambda text, undo=True, undo_fn=None: said.append((text, undo_fn))
    menu = _menu_for(tree, sid, "f1")
    titles = [a.text() for a in menu.actions() if not a.isSeparator()]
    assert titles == ["Move to", "Adapted from", "Delete Chapter"]      # after Move to
    sub = _sub(menu, "Adapted from")
    novel = _sub(sub, "📖 Night Shift · Novel")
    assert [a.text() for a in novel.actions()] == ["1. The Storm", "2. The Pier", "3. Ash Road"]
    assert _sub(sub, "📘 The Fall · Podcast") is None                  # not its own manuscript
    novel.actions()[1].trigger()
    assert [l.source for l in af.sources(p, "f1")] == ["c2"]
    assert said[-1][0] == "“Low Tide” is adapted from “The Pier” (Night Shift)."
    said[-1][1]()                                                       # Undo
    assert af.sources(p, "f1") == []
    menu = _menu_for(tree, sid, "f1")
    novel = _sub(_sub(menu, "Adapted from"), "📖 Night Shift · Novel")
    assert not novel.actions()[1].isChecked()
    novel.actions()[1].trigger()
    tree.rebuild()
    tip = tree.chapter_item(sid, "f1").toolTip(0)
    assert "Adapted from Chapter 2 “The Pier” (Night Shift)" in tip
    tip = tree.chapter_item(None, "c2").toolTip(0)
    assert "Adapted as Episode 1 of The Fall (“Low Tide”)" in tip
    # the source's right-click opens where it went
    menu = _menu_for(tree, None, "c2")
    gone = _sub(menu, "Adapted as")
    assert [a.text() for a in gone.actions()] == ["Open Episode 1 of The Fall (“Low Tide”)"]
    gone.actions()[0].trigger()
    app.processEvents()
    assert me._current_chapter_id == "f1" and p.active_subproject_id == sid
    # the source changes: the note, Show what changed and Mark as reviewed
    _chapter(p, "c2").content = PIER + "More.\n"
    tree.rebuild()
    tip = tree.chapter_item(sid, "f1").toolTip(0)
    assert "“The Pier” (Night Shift) changed since this episode was written" in tip
    menu = _menu_for(tree, sid, "f1")
    sub = _sub(menu, "Adapted from")
    texts = [a.text() for a in sub.actions() if not a.isSeparator()]
    assert texts[-2:] == ["Show what changed in “The Pier”", "Mark as reviewed (“The Pier”)"]
    sub.actions()[-1].trigger()
    assert af.changed(p, "f1") == [] and said[-1][0].startswith("Marked as reviewed")
    _close(app, me)


def test_a_project_of_one_kind_is_not_offered_it(app, tmp_path):
    from src.ui import adapted_from_ui as ui
    p = _project(tmp_path, season=None)
    assert not ui.offered(p, None, "c1")
    me = _editor(app, p)
    menu = _menu_for(me.manuscript_tree, None, "c1")
    assert [a.text() for a in menu.actions()] == ["Move to", "Delete Chapter"]
    _close(app, me)
    assert not pk.kind_path(p).exists()


def test_the_companion_card_and_the_series_page_say_a_source_changed(app, tmp_path, monkeypatch):
    from src.ai import readiness as rd
    from src.ui import adapted_from_ui as ui
    from src.ui import series_columns
    from src.ui.scorecard_widget import ScorecardWidget
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    af.link(p, "f1", "c2")
    _chapter(p, "c2").content = PIER + "More.\n"
    p.activate_subproject(sid)
    pk.set_current(p)
    me = _editor(app, p, "f1")
    me.switch_subproject(sid)
    me.open_chapter("f1")
    app.processEvents()
    queue = me.current_chapter_editor.companion.queue
    queue.chapter_loaded()
    status = queue.card.status.text()
    assert "“The Pier” (Night Shift) changed since this episode was written" in status
    assert "adapt-show:f1:c2" in status and "adapt-ok:f1:c2" in status
    queue.card.status.linkActivated.emit("adapt-ok:f1:c2")
    assert af.changed(p, "f1") == []
    assert "changed since" not in queue.card.status.text().split("<br>", 1)[1]
    _close(app, me)
    # the series page: the What's next line, and Adapted from ▸ on the Status menu
    p.save_project(p.project_path)                              # the text reviewed, saved
    _chapter(p, "c2").content = PIER + "Again.\n"
    p.save_project(p.project_path)                              # … and kept as a saved copy
    sc = ScorecardWidget()
    sc.resize(1200, 800)
    sc.set_project(p)
    sc.show()
    sc.manuscript_combo.setCurrentIndex(sc.manuscript_combo.findData(sid))
    sc._render(rd.book_report(p, scope=sid))
    app.processEvents()
    assert sc.report.scope == sid
    line = sc.series_next.text()
    assert "“The Pier” (Night Shift) changed since episode 1 “Low Tide” was written" in line
    opened = []
    monkeypatch.setattr(ui, "open_compare", lambda *a: opened.append(a[-2]))
    sc.series_next.linkActivated.emit("adapt-show:f1:c2")
    assert len(opened) == 1                                       # the saved copy (from save)
    menus = []
    monkeypatch.setattr(series_columns, "exec_menu", lambda m: menus.append(m))
    series_columns.status_menu(sc, sid, _chapter(p, "f2"))
    sub = _sub(menus[-1], "Adapted from")
    novel = _sub(sub, "📖 Night Shift · Novel")
    novel.actions()[0].trigger()
    assert [l.source for l in af.sources(p, "f2")] == ["c1"]
    sc.series_next.linkActivated.emit("adapt-ok:f1:c2")
    assert af.changed(p, "f1") == [], sc.status_label.text()
    assert "changed since" not in sc.series_next.text()
    sc.close()


def test_deleting_either_end_asks_and_leaves_the_other_part(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    af.link(p, "f1", "c2")
    af.link(p, "f2", "c2")
    me = _editor(app, p, "c2")
    asked = []

    def answer(answer_with):
        def warning(parent, title, text, *a, **k):
            asked.append(text)
            return answer_with
        return staticmethod(warning)
    monkeypatch.setattr(QMessageBox, "warning", answer(QMessageBox.StandardButton.No))
    me._remove_chapter()
    assert "Episode 1 “Low Tide” (The Fall) is adapted from it: the link goes" in asked[-1]
    assert len(af.adaptations(p, "c2")) == 2                     # No: nothing changed
    monkeypatch.setattr(QMessageBox, "warning", answer(QMessageBox.StandardButton.Yes))
    me._remove_chapter()
    assert _chapter(p, "c2") is None
    assert "adapted_from" not in _kind_json(p)
    assert _chapter(p, "f1").content == SCRIPT == _chapter(p, "f2").content
    # the adaptation's end
    af.link(p, "f1", "c1")
    me.switch_subproject(sid)
    me.open_chapter("f1")
    app.processEvents()
    me._remove_chapter()
    assert "It is adapted from Chapter 1 “The Storm” (Night Shift): the link goes" in asked[-1]
    assert _chapter(p, "f1") is None and _chapter(p, "c1").content == PIER
    assert "adapted_from" not in _kind_json(p)
    _close(app, me)


# ── Nothing changes without a link (rule 11) ───────────────────────────

def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_with_no_links_is_unchanged_byte_for_byte(app, tmp_path, kind, monkeypatch):
    import src.models.project as model
    from src.ui import adapted_from_ui as ui

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    path = _project(tmp_path, kind, season=None).project_path

    def round_trip():
        p = WriterProject.load_project(path)
        pk.set_current(p)
        me = _editor(app, p)
        me.manuscript_tree.rebuild()
        assert "Adapted" not in me.manuscript_tree.chapter_item(None, "c1").toolTip(0)
        assert ui.delete_note(p, "c1") == "" and ui.card_note(p, "c1") == ""
        _menu_for(me.manuscript_tree, None, "c1")
        _close(app, me)
        p.save_project(path)
        pk.set_current(None)
    def files():                                         # each opening stamps "opened_at"
        return {k: v for k, v in _files(tmp_path).items()
                if "backup_" not in k and "companion_state" not in k}
    round_trip()                                         # the word counts, worked out once
    before = files()
    round_trip()
    assert files() == before
    assert not any("kind.json" in k for k in before) or "adapted_from" not in json.loads(
        pk.kind_path(WriterProject.load_project(path)).read_text())


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            p = WriterProject.load_project(str(path))
            pk.set_current(p)
            me = _editor(app, p, p.manuscript.chapters[0].id)
            me.manuscript_tree.rebuild()
            _close(app, me)
            p.save_project(str(path))
            return p
        round_trip()                                     # the word counts, worked out once
        first = path.read_bytes()
        names = sorted(f.name for f in d.iterdir())
        p = round_trip()
        assert path.read_bytes() == first
        assert not pk.kind_path(p).exists()
        assert [n for n in sorted(f.name for f in d.iterdir()) if n not in names
                and "readiness" not in n and "companion" not in n] == []
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_a_newer_shape_is_kept_and_parts_no_longer_here_are_kept_unread(tmp_path):
    p = _project(tmp_path)
    from src.data import runtime
    runtime._update(p, lambda d: d.__setitem__("adapted_from", ["a newer app's list"]))
    assert af.all_links(p) == [] and not af.link(p, "f1", "c2")
    assert _kind_json(p)["adapted_from"] == ["a newer app's list"]
    runtime._update(p, lambda d: d.__setitem__("adapted_from", {
        "gone": {"c2": {"print": "x", "at": ""}}, "f1": {"c9": {"print": "y"}, "c2": 7}}))
    assert af.all_links(p) == [] and af.sources(p, "f1") == []
    assert af.link(p, "f1", "c2")
    kept = _kind_json(p)["adapted_from"]
    assert kept["gone"] == {"c2": {"print": "x", "at": ""}} and kept["f1"]["c9"] == {"print": "y"}


def test_the_safety_check_reports_the_links(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    af.link(p, "f1", "c2")
    lines, problems = cps.check_side_files(p, {}, {}, tmp_path)
    assert problems == []
    assert "adapted from: 1 link(s) in use, 1 part(s) adapted" in lines

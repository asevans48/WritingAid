"""J.2 (10 Dec, the writer): "novellas would become a subproject … each
subproject to a project could be any type."

The sidebar's menus and boxes say "subproject" for every kind; a name the
writer gave is kept; "chapter" still follows the kind; the new-subproject
box asks the kind first; a subproject's publishing goal follows its kind.

Written before the code. Projects are copies of
tests/fixtures/before_phase_j/ (saved by the code before phase J) or built
in ``tmp_path``; no model runs."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402
from src.ui import subproject_words as sw  # noqa: E402

KIND_WORDS = re.compile(r"\b(novellas?|seasons?|series)\b", re.IGNORECASE)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _copy(tmp_path, name):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    p = WriterProject.load_project(str(path))
    pk.set_current(p)
    return p


def _unstamped(path):
    return re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", path.read_bytes())


def _without_names(text, project):
    """``text`` with every name the writer gave taken out, G.16's "Order
    in the series…" (a series of books: its own entry, kept) and the
    kinds' labels."""
    from src.ui import book_order_ui
    text = text.replace(book_order_ui.ENTRY, "")
    for k in pk.ORDER:                       # a kind's own label ("Video series: its own kind")
        text = text.replace(pk.label(k), "")
    names = [project.name, project.get_main_manuscript().title] + [
        sp.name for sp in project.subprojects]
    for n in sorted((n for n in names if n), key=len, reverse=True):
        text = text.replace(n, "")
    return text


def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    if p.manuscript.chapters:
        me.open_chapter(p.manuscript.chapters[0].id)
    me.show()
    app.processEvents()
    me.manuscript_tree.rebuild()
    return me


def _close(app, me):
    from PyQt6.QtCore import QEvent
    from src.ui import background
    me.close()
    me.deleteLater()
    background.wait_all(10000)
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def _menu_texts(menu):
    out = []
    for a in menu.actions():
        if a.isSeparator():
            continue
        out.append(a.text())
        if a.toolTip() and a.toolTip() != a.text():
            out.append(a.toolTip())
        if a.menu() is not None:
            out += _menu_texts(a.menu())
    return out


def _sidebar_texts(me):
    """Every text of the sidebar's menus and rows (the Kind ▸ entries are
    the kinds' own labels and are left out)."""
    tree = me.manuscript_tree
    p = me.project
    texts = []
    for scope in [None] + [sp.id for sp in p.subprojects]:
        menu, _ = tree.manuscript_menu(scope)
        for a in menu.actions():
            if a.menu() is not None and a.text().replace("&", "") == "Kind":
                continue
            if not a.isSeparator():
                texts.append(a.text())
    for item in [tree.home(), *tree.rows()]:      # the project's row and those under it (E.13)
        texts += [item.text(0), item.toolTip(0)]
    return texts


# ── say ─────────────────────────────────────────────────────────────────

def _built(tmp_path, kind="novel", own=None):
    tmp_path.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name="Harbour", manuscript=Manuscript(title="Harbour"))
    p.project_path = str(tmp_path / "Harbour.writerproj")
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Pier", content="The pier.\n")]
    sp = p.create_subproject("Novella 1")
    sp.manuscript.chapters = [Chapter(id="n1", number=1, title="Tide", content="Tide.\n")]
    q = p.create_subproject("The Season")
    q.manuscript.chapters = [Chapter(id="s1", number=1, title="Low", content="Low.\n")]
    p._normalize_manuscript_roots()
    pk.set_kind(p, kind)
    p.save_project(p.project_path)
    if own:
        assert pk.set_manuscript_kind(p, q.id, own)
    pk.set_current(p)
    return p


@pytest.mark.parametrize("kind", ["novel", "podcast", "video_series", "journalism"])
def test_say_reads_subproject_for_every_kind(tmp_path, kind):
    p = _built(tmp_path, kind)
    assert sw.say("Drop novella and its content…", p) == "Drop subproject and its content…"
    assert sw.say("Drop Novella", p) == "Drop Subproject"
    assert sw.say("Check continuity across novellas…", p) == "Check continuity across subprojects…"
    assert sw.say("＋ New novella…", p) == sw.NEW
    assert not KIND_WORDS.search(sw.say("Start a new novella in this project.", p))


def test_a_name_the_writer_gave_is_kept(tmp_path):
    p = _built(tmp_path, "podcast")
    assert sw.say("Drop the novella 'Novella 1'?", p) == "Drop the subproject 'Novella 1'?"
    assert sw.say("Description of “The Season”:", p) == "Description of “The Season”:"
    assert "Novella 1" in sw.say("Move main chapters into Novella 1 (a novella)", p)
    assert sw.words("Novella 1 is a novella", p) == "Novella 1 is a subproject"


def test_chapter_still_follows_the_kind(tmp_path):
    p = _built(tmp_path, "podcast")
    assert sw.say("Move main chapters into this novella (2)…", p) == \
        "Move main episodes into this subproject (2)…"
    q = _built(tmp_path / "n", "novel")
    assert sw.say("Move main chapters into this novella (2)…", q) == \
        "Move main chapters into this subproject (2)…"


def test_the_manuscript_tree_is_not_a_kind_word(tmp_path):
    p = _built(tmp_path, "podcast")
    text = sw.say("It is also on the manuscript tree's right-click.", p)
    assert "manuscript tree" in text and "Season" not in text


# ── The sidebar's texts, in three projects from before ─────────────────────

@pytest.mark.parametrize("name", ["novel_novellas", "podcast", "hybrid"])
def test_the_sidebar_says_subproject(app, tmp_path, name):
    p = _load(_copy(tmp_path, name))
    me = _editor(app, p)
    try:
        texts = _sidebar_texts(me)
        joined = "\n".join(_without_names(t, p) for t in texts)
        assert not KIND_WORDS.search(joined), KIND_WORDS.search(joined)
        assert sw.NEW in texts
        if p.subprojects:
            assert any(t.startswith("Drop subproject") for t in texts)
    finally:
        _close(app, me)


def test_move_to_offers_a_new_subproject(app, tmp_path):
    from src.ui import manuscript_tree as mt
    assert mt.MOVE_TO_NEW == sw.MOVE_TO_NEW == "＋ A new subproject…"
    assert mt.NEW_NOVELLA == sw.NEW


def test_the_kind_filter_leaves_the_texts_after_a_switch(app, tmp_path):
    from src.ui import kind_words
    p = _load(_copy(tmp_path, "hybrid"))
    me = _editor(app, p)
    try:
        fall = next(sp for sp in p.subprojects if pk.kind_of(p, sp.id) == "podcast")
        before = _sidebar_texts(me)
        me.switch_subproject(fall.id)
        app.processEvents()
        me.manuscript_tree.rebuild()
        menu, _ = me.manuscript_tree.manuscript_menu(fall.id)
        kind_words._STATE["active"] = True
        kind_words.relabel_menu(menu)
        texts = [a.text() for a in menu.actions() if not a.isSeparator()]
        assert any(t.startswith("Drop subproject") for t in texts)
        assert not KIND_WORDS.search(_without_names("\n".join(texts), p))
        me.switch_subproject(None)
        app.processEvents()
        me.manuscript_tree.rebuild()
        assert _sidebar_texts(me) == before
    finally:
        _close(app, me)


# ── The editor's boxes ─────────────────────────────────────────────────────

def test_the_boxes_say_subproject(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QDialog, QInputDialog, QMessageBox
    p = _load(_copy(tmp_path, "novel_novellas"))
    me = _editor(app, p)
    seen = []
    monkeypatch.setattr(QInputDialog, "getMultiLineText",
                        staticmethod(lambda _w, title, label, *a, **k:
                                     (seen.extend([title, label]), ("", False))[1]))
    monkeypatch.setattr(QInputDialog, "getText",
                        staticmethod(lambda _w, title, label, *a, **k:
                                     (seen.extend([title, label]), ("", False))[1]))
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda _w, title, text, *a, **k:
                                     (seen.extend([title, text]), QMessageBox.StandardButton.No)[1]))

    def no(dlg):
        seen.append(dlg.windowTitle())
        from PyQt6.QtWidgets import QLabel, QPushButton
        seen.extend(lab.text() for lab in dlg.findChildren(QLabel))
        seen.extend(b.text() for b in dlg.findChildren(QPushButton))
        return QDialog.DialogCode.Rejected
    monkeypatch.setattr(QDialog, "exec", no)
    try:
        sp = p.subprojects[0]
        me._edit_subproject_description(sp.id)
        me._delete_subproject(sp.id)
        me._turn_main_into_novella()
        from src.ui import manuscript_kind_ui as mku
        monkeypatch.setattr(mku.NameAndKind, "exec", no)
        me._create_subproject()
        joined = "\n".join(_without_names(t, p) for t in seen if t)
        assert "Subproject Description" in seen and "Drop Subproject" in seen
        assert sw.NEW_TITLE in seen
        assert not KIND_WORDS.search(joined), KIND_WORDS.search(joined)
        assert len(p.subprojects) == 2                       # nothing was made or dropped
    finally:
        _close(app, me)


# ── The new-subproject box ─────────────────────────────────────────────────

def test_the_box_asks_the_kind_first_and_offers_a_name_for_it(app, tmp_path):
    from PyQt6.QtWidgets import QComboBox, QLineEdit
    from src.ui import manuscript_kind_ui as mku
    p = _built(tmp_path, "novel")
    me = _editor(app, p)
    try:
        box = mku.NameAndKind(me, sw.NEW_TITLE, sw.NAME_LABEL, p.next_subproject_name(), p)
        assert box.windowTitle() == "New subproject"
        order = [w for w in box.findChildren((QComboBox, QLineEdit))
                 if w in (box.kind_combo, box.name_edit)]
        lay = box.layout()
        positions = {}
        for i in range(lay.count()):
            item = lay.itemAt(i)
            for w in (box.kind_combo, box.name_edit):
                inner = item.layout()
                if item.widget() is w or (inner is not None and inner.indexOf(w) >= 0):
                    positions[w] = i
        assert positions[box.kind_combo] < positions[box.name_edit] and order
        assert box.name_edit.text() == "Novella 2"
        box.kind_combo.setCurrentIndex(box.kind_combo.findData("podcast"))
        assert box.name_edit.text() == "Podcast 1"
        box.kind_combo.setCurrentIndex(box.kind_combo.findData("video_series"))
        assert box.name_edit.text() == "Video series 1"
        box.name_edit.setText("Low Water")
        box.kind_combo.setCurrentIndex(box.kind_combo.findData("novel"))
        assert box.name_edit.text() == "Low Water"            # a name typed is kept
        assert box.create_button.text() == "Create"
        box.deleteLater()
    finally:
        _close(app, me)


def test_a_podcast_project_offers_podcast_1(app, tmp_path):
    from src.ui import manuscript_kind_ui as mku
    p = _built(tmp_path, "podcast")
    me = _editor(app, p)
    try:
        box = mku.NameAndKind(me, sw.NEW_TITLE, sw.NAME_LABEL, p.next_subproject_name(), p)
        assert box.kind() == "podcast" and box.name_edit.text() == "Podcast 1"
        box.deleteLater()
    finally:
        _close(app, me)


def test_an_unsaved_project_says_why_there_is_no_kind(app):
    from src.ui import manuscript_kind_ui as mku
    p = WriterProject(name="Loose", manuscript=Manuscript(title="Loose"))
    box = mku.NameAndKind(None, sw.NEW_TITLE, sw.NAME_LABEL, "Novella 1", p)
    assert not box.kind_combo.isEnabled()
    assert box.unsaved_note.isVisibleTo(box) and "Save the project first" in box.unsaved_note.text()
    box.deleteLater()


def test_cancel_makes_nothing(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QDialog
    from src.ui import manuscript_kind_ui as mku
    p = _built(tmp_path, "novel")
    me = _editor(app, p)
    try:
        monkeypatch.setattr(mku.NameAndKind, "exec", lambda dlg: QDialog.DialogCode.Rejected)
        before = [sp.id for sp in p.subprojects]
        me._create_subproject()
        assert [sp.id for sp in p.subprojects] == before
    finally:
        _close(app, me)


def test_a_novel_with_no_kind_chosen_makes_what_it_made_before(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QDialog, QInputDialog
    from src.ui import manuscript_kind_ui as mku
    p = _built(tmp_path, "novel")
    me = _editor(app, p)
    try:
        monkeypatch.setattr(mku.NameAndKind, "exec", lambda dlg: QDialog.DialogCode.Accepted)
        monkeypatch.setattr(QInputDialog, "getMultiLineText",
                            staticmethod(lambda *a, **k: ("A short one.", True)))
        me._create_subproject()
        sp = p.subprojects[-1]
        assert (sp.name, sp.description, sp.kind) == ("Novella 2", "A short one.", "novella")
        assert pk.own_kind(p, sp.id) is None
        assert p.active_subproject_id == sp.id
    finally:
        _close(app, me)


def test_a_podcast_chosen_in_the_box_is_made_a_podcast(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QDialog, QInputDialog
    from src.ui import manuscript_kind_ui as mku
    p = _built(tmp_path, "novel")
    me = _editor(app, p)
    try:
        def exec_(dlg):
            dlg.kind_combo.setCurrentIndex(dlg.kind_combo.findData("podcast"))
            return QDialog.DialogCode.Accepted
        monkeypatch.setattr(mku.NameAndKind, "exec", exec_)
        monkeypatch.setattr(QInputDialog, "getMultiLineText",
                            staticmethod(lambda *a, **k: ("", True)))
        me._create_subproject()
        sp = p.subprojects[-1]
        assert sp.name == "Podcast 1" and sp.kind == "novella"
        assert pk.kind_of(p, sp.id) == "podcast"
    finally:
        _close(app, me)


# ── The right length ───────────────────────────────────────────────────────

def test_a_podcast_subproject_gets_a_podcasts_length(tmp_path):
    from src.data import publishing_goal as pg, runtime
    p = _built(tmp_path, "novel", own="podcast")
    season = p.subprojects[1]
    goal = pg.publishing_goal(p, season.id)
    assert goal.kind != "novella"
    # What a Podcast project's own manuscript gets.
    q = _built(tmp_path / "q", "podcast")
    assert goal.typical == pg.publishing_goal(q, None).typical
    note = runtime.length_note(p, season.id, goal)
    assert "min" in note and note != goal.length_note
    assert pk.kind_of(p) == pk.NOVEL                     # the open one is still the novel


def test_a_novel_subproject_keeps_a_novellas_figures(tmp_path):
    from src.data import publishing_goal as pg, runtime
    p = _built(tmp_path, "novel", own="podcast")
    nov = p.subprojects[0]
    goal = pg.publishing_goal(p, nov.id)
    assert goal.kind == "novella" and goal.typical == pg.TYPICAL_NOVELLA == (17_500, 40_000)
    assert runtime.length_note(p, nov.id, goal) == goal.length_note
    assert "a novella" in goal.length_note


def test_the_export_word_follows_the_subprojects_kind(tmp_path):
    from src.data import export_choices as ec
    from src.ui import export_route
    p = _built(tmp_path, "novel", own="podcast")
    nov, season = p.subprojects
    assert ec.default_call(p, nov.id) == "Novella" and ec.default_call(p, None) == "Novel"
    assert ec.default_call(p, season.id) == "Podcast"
    p.active_subproject_id = season.id
    assert export_route.kind_label(p) == "Podcast"
    p.active_subproject_id = nov.id
    assert export_route.kind_label(p) == "Novella"


# ── A project from before ──────────────────────────────────────────────────

def test_a_novel_with_novellas_from_before_saves_byte_for_byte(app, tmp_path):
    path = _copy(tmp_path, "novel_novellas")
    history = path.parent / "critique_history.json"
    history.write_text('{"manuscript+continuity:main": [{"scope_label": '
                       '"Harbour Light + continuity across novellas", "chapters": {}}]}\n')
    p = _load(path)
    me = _editor(app, p)                     # settles what a first open settles
    me._flush_current_chapter()
    p.save_project(str(path))
    _close(app, me)
    settled = _unstamped(path)
    side = {f.name: f.read_bytes() for f in path.parent.iterdir() if f.is_file()}
    p = _load(path)
    me = _editor(app, p)
    try:
        _sidebar_texts(me)
        for scope in [None] + [sp.id for sp in p.subprojects]:
            me.manuscript_tree.manuscript_menu(scope)
        me._flush_current_chapter()
        p.save_project(str(path))
    finally:
        _close(app, me)
    assert _unstamped(path) == settled
    after = {f.name: f.read_bytes() for f in path.parent.iterdir() if f.is_file()}
    assert set(after) == set(side)
    assert after["critique_history.json"] == side["critique_history.json"]
    assert b"continuity across novellas" in after["critique_history.json"]


def test_the_status_line_on_a_switch_keeps_its_fallback():
    assert sw.MAIN == "Main manuscript"

"""B.8: cards linked, on screen (subproject_studios.md, *Bring in ▸ Its
cards, linked*). Written before the code.

On copies of B.1's from-before ``hybrid_studio`` (Night Shift with The
Fall, The Return and Harbour Talk), where The Fall is given a Studio of its
own (cards b2 and b3); Night Shift's shared Studio links them. No model, no
ffmpeg (the three render steps are stood in for), no video backend, no full
SettingsDialog; the app is never started."""

from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import safe_store, studio_cards as sc, studio_links as sl  # noqa: E402
from src.models import subproject_studios as sps  # noqa: E402
from src.models.project import WriterProject  # noqa: E402
from src.ui import studio_own_ui as own  # noqa: E402
from src.ui import studio_series_ui as series  # noqa: E402
from src.ui import studio_words as words  # noqa: E402
from src.ui.video_studio import bring_in_ui as bi  # noqa: E402
from src.ui.video_studio import linked_cards_ui as lc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
FALL = "c813eea4"
B1, B2, B3 = "scene_b00000001", "scene_b00000002", "scene_b00000003"


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    series._HIDDEN.clear()
    bi.forget_notes()
    sl.forget_cache()
    yield
    safe_store._reset_for_tests()
    series._HIDDEN.clear()
    bi.forget_notes()
    sl.forget_cache()


def _copy(tmp_path, name="hybrid_studio"):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _root(path):
    return Path(path).with_name(Path(path).stem + "_video_studio")


def _setup(tmp_path, link=True):
    path = _copy(tmp_path)
    p = _load(path)
    root = _root(path)
    for card in sps.all_cards(p):
        for clip in card.clips:
            clip.file_path = str(root / "scenes" / card.id / Path(clip.file_path).name)
    sps.give_own(p, FALL)
    p.save_project(str(path))
    p = _load(path)
    if link:
        assert sl.link(p, None, FALL)
    return path, p


def _tree(folder):
    folder = Path(folder)
    return {str(f.relative_to(folder)): hashlib.sha1(f.read_bytes()).hexdigest()
            for f in sorted(folder.rglob("*")) if f.is_file()}


class _Win:
    def __init__(self, project, sw=None):
        self.current_project = project
        self.video_studio_widget = sw


def _studio(app, p, width=1440):
    from src.ui.video_studio.studio_widget import VideoStudioWidget
    w = VideoStudioWidget()
    w.set_project(p)
    w._bring_in_mw = _Win(p, w)
    bi.install(w._bring_in_mw)
    own.show_on(w, p)
    w.resize(width, 700)
    w.show()
    w.view_switch.setCurrentIndex(0)
    app.processEvents()
    w.studio_view.refresh()
    app.processEvents()
    return w


def _row(sw):
    """What the strip's row holds, in order: ("own", id), ("head", text),
    ("linked", id)."""
    from PyQt6.QtWidgets import QLabel
    from src.ui.video_studio.scene_strip import SceneChip
    out = []
    lay = sw.studio_view.strip.row.lay
    for i in range(lay.count()):
        w = lay.itemAt(i).widget()
        if w is None or w.isHidden():
            continue
        if isinstance(w, SceneChip):
            out.append(("linked" if getattr(w, "linked", False) else "own", w.scene_id))
        elif isinstance(w, QLabel):
            out.append(("head", w.text()))
    return out


def _chip(sw, cid):
    from src.ui.video_studio.scene_strip import SceneChip
    lay = sw.studio_view.strip.row.lay
    for i in range(lay.count()):
        w = lay.itemAt(i).widget()
        if isinstance(w, SceneChip) and w.scene_id == cid:
            return w
    return None


# ── The strip ──────────────────────────────────────────────────────────

def test_the_strip_shows_own_cards_then_each_owners_group_not_in_the_running_time(app, tmp_path):
    path, p = _setup(tmp_path)
    sw = _studio(app, p)
    try:
        row = _row(sw)
        own_ids = [cid for kind, cid in row if kind == "own"]
        shared = sps.of(p, None)
        assert set(own_ids) == {c.id for c in shared.scenes}
        assert row[len(own_ids):] == [("head", "From The Fall"), ("linked", B2), ("linked", B3)]
        strip = sw.studio_view.strip
        assert strip.total.text().startswith(f"{len(own_ids)} scenes")    # own cards only
        assert [s.id for s, _x, _w in strip._cards()] == own_ids          # lanes: own only
        chip = _chip(sw, B2)
        assert chip.edge_pen().style().name == "DashLine"
        assert chip.toolTip().endswith(words.LINKED_TIP.format(name="The Fall"))
        assert not _chip(sw, B1).toolTip().count("From The Fall")
    finally:
        sw.close()


def test_a_linked_card_cannot_be_dragged_into_the_order(app, tmp_path):
    path, p = _setup(tmp_path)
    sw = _studio(app, p)
    try:
        strip = sw.studio_view.strip
        asked = []
        strip.reorderRequested.connect(asked.append)
        strip._dropped(B2, 0)                       # dropped on the row: not an own card
        assert asked == []
        hops = [(h.from_scene_id, h.to_scene_id) for h in sps.of(p, None).hops]
        from PyQt6.QtCore import QPoint, QPointF, Qt
        from PyQt6.QtGui import QMouseEvent
        chip = _chip(sw, B2)
        ev = QMouseEvent(QMouseEvent.Type.MouseMove, QPointF(60, 60), QPointF(60, 60),
                         Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier)
        chip._press = QPoint(0, 0)
        chip.mouseMoveEvent(ev)                     # no drag starts
        assert [(h.from_scene_id, h.to_scene_id) for h in sps.of(p, None).hops] == hops
    finally:
        sw.close()


# ── Chosen: read-only ──────────────────────────────────────────────────

def test_the_inspector_is_read_only_for_a_linked_card_and_no_edit_reaches_the_owner(
        app, tmp_path):
    path, p = _setup(tmp_path)
    sw = _studio(app, p)
    owner_before = sps.of(p, FALL).model_dump(mode="json")
    try:
        view = sw.studio_view
        view.strip.choose(B2)
        app.processEvents()
        assert view.chosen == B2 and view.preview.scene is not None
        assert view.preview.scene.name == "The tide comes in"
        assert view.prompt.prompt.isReadOnly() and not view.prompt.edit_link.isVisible()
        for b in (view.inspector.gen_clip, view.inspector.gen_image, view.inspector.edit_btn):
            assert not b.isEnabled()
        assert view.inspector.more_btn.isEnabled()
        note = view.inspector.linked_note
        assert note.isVisibleTo(view) and note.text().startswith("From The Fall")
        assert "Chapter 1: " in view.inspector.who.body.text()     # its part, in its owner's words
        view.prompt.prompt.setPlainText("Typed over")     # even if text arrived somehow
        view.prompt._store()
        assert sps.of(p, FALL).model_dump(mode="json") == owner_before
        view.strip.choose(B1)                              # an own card: as before
        app.processEvents()
        assert not view.prompt.prompt.isReadOnly() and view.inspector.edit_btn.isEnabled()
        assert not view.inspector.linked_note.isVisibleTo(view)
    finally:
        sw.close()


# ── Right-click: Copy it here, Remove the link ─────────────────────────

def test_the_menu_copy_it_here_makes_b7s_copy_and_remove_the_link_deletes_no_card(
        app, tmp_path, monkeypatch):
    path, p = _setup(tmp_path, link=False)
    sl.link(p, None, FALL, [B2, B3])
    sw = _studio(app, p)
    try:
        files = _tree(_root(path))
        menu = lc.build_menu(sw.studio_view, B2)
        texts = [a.text() for a in menu.actions()]
        assert texts == ["Open in The Fall", "Copy it here", "Remove the link"]
        assert lc.build_menu(sw.studio_view, B1) is None          # an own card: the board's
        menu.actions()[1].trigger()                                # Copy it here
        app.processEvents()
        copies = [c for c in sps.of(p, None).scenes if sc.copied_from(p, c)]
        assert [sc.copied_from(p, c) for c in copies] == [(B2, FALL)]
        asked = []
        monkeypatch.setattr(lc, "ask", lambda mw, text: asked.append(text) or True)
        lc.build_menu(sw.studio_view, B2).actions()[2].trigger()  # this card's link only
        app.processEvents()
        assert asked[-1].startswith("This removes the link to “The tide comes in” only.")
        assert sl.links(p, None) == [{"from": FALL, "cards": [B3]}]
        assert sps.find_card(p, B2)[0] == FALL and _tree(_root(path)) == files
        assert [kind for kind, _ in _row(sw)].count("linked") == 1
        sl.link(p, None, FALL)
        sw.studio_view.refresh()
        lc.build_menu(sw.studio_view, B3).actions()[2].trigger()  # "all": the whole link
        assert asked[-1].startswith("This removes the whole link to The Fall's cards: the 2 cards")
        assert sl.links(p, None) == [] and len(sps.of(p, FALL).scenes) == 2
        assert _tree(_root(path)) == files
    finally:
        sw.close()


# ── Gone: one quiet line ───────────────────────────────────────────────

def test_a_card_the_owner_deleted_shows_one_quiet_line_and_its_remove(app, tmp_path,
                                                                     monkeypatch):
    path, p = _setup(tmp_path, link=False)
    sl.link(p, None, FALL, [B2, B3])
    series.not_now(_Win(p))                                       # the offer hidden
    sps.of(p, FALL).delete_scene(B3)
    sw = _studio(app, p)
    try:
        line = sw.own_line
        own.show_on(sw, p)
        assert line.isVisibleTo(sw)
        assert "1 linked card is no longer in The Fall" in line.text()
        assert "unlink_gone" in line.text() and "Remove the link" in line.text()
        assert [cid for k, cid in _row(sw) if k == "linked"] == [B2]
        monkeypatch.setattr(lc, "ask", lambda mw, text: True)
        win = sw._bring_in_mw
        assert lc.remove_gone(win)
        assert sl.links(p, None) == [{"from": FALL, "cards": [B2]}]
        own.show_on(sw, p)
        assert "no longer" not in line.text()
    finally:
        sw.close()


def test_the_gone_line_comes_after_the_offer_and_before_b3s_line(app, tmp_path):
    path, p = _setup(tmp_path, link=False)
    sl.link(p, None, FALL, [B2, "scene_gone00001"])
    sw = _studio(app, p)
    try:
        own.show_on(sw, p)
        assert words.OFFER in sw.own_line.text()                  # B.6's offer first
        series.not_now(sw._bring_in_mw)
        own.show_on(sw, p)
        assert "1 linked card is no longer in The Fall" in sw.own_line.text()
    finally:
        sw.close()


def test_dropping_the_owner_keeps_the_link_and_says_so(app, tmp_path):
    path, p = _setup(tmp_path, link=False)
    sl.link(p, None, FALL, [B2])
    p.delete_subproject(FALL)
    series.not_now(_Win(p))
    sw = _studio(app, p)
    try:
        own.show_on(sw, p)
        assert "Cards linked from The Fall are no longer in its Studio" in sw.own_line.text()
        assert sl.links(p, None) == [{"from": FALL, "cards": [B2]}]
        assert not [k for k, _ in _row(sw) if k == "linked"]
    finally:
        sw.close()


# ── The Board's side panel ─────────────────────────────────────────────

def test_the_side_panel_lists_each_owner_and_a_click_chooses_a_card(app, tmp_path):
    path, p = _setup(tmp_path)
    sw = _studio(app, p)
    try:
        sw.view_switch.setCurrentIndex(1)                         # the Board
        app.processEvents()
        box = sw.linked_panel
        assert box.isVisibleTo(sw.linked_panel.parentWidget())
        from PyQt6.QtWidgets import QLabel
        labels = [w.text() for w in box.findChildren(QLabel) if not w.isHidden()]
        assert any("From The Fall · 2 cards" in t for t in labels)
        assert B2 not in sw._canvas._cards                        # not on the grid
        menu = lc.panel_menu(sw, FALL)
        assert [a.text() for a in menu.actions()] == ["The tide comes in", "The call"]
        menu.actions()[1].trigger()
        app.processEvents()
        assert sw.views.currentIndex() == 0 and sw.studio_view.chosen == B3
    finally:
        sw.close()


def test_with_no_link_nothing_new_shows(app, tmp_path):
    path, p = _setup(tmp_path, link=False)
    sw = _studio(app, p)
    try:
        assert "head" not in [k for k, _ in _row(sw)]
        assert not sw.linked_panel.isVisibleTo(sw.linked_panel.parentWidget())
    finally:
        sw.close()


# ── The box: Link or Copy ──────────────────────────────────────────────

def test_the_box_offers_link_or_copy_and_link_uses_the_tick_and_not_put_them_under(
        app, tmp_path):
    path, p = _setup(tmp_path, link=False)
    box = bi.BringInBox(None, p)
    try:
        assert box.mode() == "copy" and box.copy_btn.text() == "Copy"
        assert not box.link_all.isEnabled() and box.under.isEnabled()
        box.link_choice.setChecked(True)
        assert box.mode() == "link" and box.copy_btn.text() == "Link"
        assert box.link_says.text() == "They stay The Fall's and follow its changes"
        assert box.copy_says.text() == "Yours to change"
        assert not box.under.isEnabled() and box.link_all.isEnabled()
        assert box.line.text().startswith("Linked cards stay The Fall's")
        assert not box.copy_btn.isEnabled()                       # nothing ticked
        box.link_all.setChecked(True)
        assert box.copy_btn.isEnabled() and box.all_new() and not box.tree.isEnabled()
        box.copy_choice.setChecked(True)
        assert not box.all_new() and box.tree.isEnabled() and not box.copy_btn.isEnabled()
    finally:
        box.deleteLater()


def test_link_from_the_box_shows_the_cards_and_undo_takes_the_link_away(app, tmp_path,
                                                                       monkeypatch):
    path, p = _setup(tmp_path, link=False)
    sw = _studio(app, p)
    win = sw._bring_in_mw
    try:
        dump, files = p.model_dump(mode="json"), _tree(_root(path))

        def yes(box):
            box.link_choice.setChecked(True)
            box.items[B3].setCheckState(0, box.items[B3].checkState(0).__class__.Checked)
            return True
        monkeypatch.setattr(bi, "run_box", yes)
        assert bi.open_box(win)
        app.processEvents()
        assert sl.links(p, None) == [{"from": FALL, "cards": [B3]}]
        assert [cid for k, cid in _row(sw) if k == "linked"] == [B3]
        assert sw.studio_view.chosen == B3
        assert lc.undo_available(win) and lc.run_undo(win)
        app.processEvents()
        assert sl.links(p, None) == [] and not lc.undo_available(win)
        assert p.model_dump(mode="json") == dump and _tree(_root(path)) == files

        def everything(box):
            box.link_choice.setChecked(True)
            box.link_all.setChecked(True)
            return True
        monkeypatch.setattr(bi, "run_box", everything)
        assert bi.open_box(win)
        assert sl.links(p, None) == [{"from": FALL, "all": True}]
    finally:
        sw.close()


def test_the_box_with_link_chosen_fits_1024_by_600_and_150_percent_in_both_themes(
        app, tmp_path, monkeypatch):
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication, QLabel
    from src.ui import theme
    path, p = _setup(tmp_path, link=False)
    base = QFont(app.font())
    try:
        for nocturne in (False, True):
            monkeypatch.setattr(theme, "is_nocturne", lambda n=nocturne: n)
            for scale in (1.0, 1.5):
                font = QFont(base)
                font.setPointSizeF(base.pointSizeF() * scale)
                app.setFont(font)
                box = bi.BringInBox(None, p)
                box.link_choice.setChecked(True)
                box.resize(min(box.width(), 1024), min(box.height(), int(600 / scale)))
                box.show()
                QApplication.processEvents()
                assert box.width() <= 1024 and box.height() <= int(600 / scale)
                for b in (box.copy_btn, box.cancel_btn):
                    assert b.isVisible() and not box.area.isAncestorOf(b)
                    assert b.geometry().bottom() <= box.height()
                    assert b.width() >= b.fontMetrics().horizontalAdvance(b.text())
                for lab in box.findChildren(QLabel):
                    if lab.isVisible() and len(lab.text()) > 40:
                        assert lab.wordWrap(), lab.text()
                box.close()
                box.deleteLater()
    finally:
        app.setFont(base)


def test_the_strip_with_a_linked_group_fits_1024_by_600_and_150_percent_in_both_themes(
        app, tmp_path, monkeypatch):
    from PyQt6.QtGui import QFont
    from src.ui import theme
    path, p = _setup(tmp_path)
    base = QFont(app.font())
    try:
        for nocturne in (False, True):
            monkeypatch.setattr(theme, "is_nocturne", lambda n=nocturne: n)
            for scale in (1.0, 1.5):
                font = QFont(base)
                font.setPointSizeF(base.pointSizeF() * scale)
                app.setFont(font)
                sw = _studio(app, p, width=1024)
                sw.resize(1024, int(600 / scale))
                app.processEvents()
                strip = sw.studio_view.strip
                assert strip.isVisible() and strip.geometry().bottom() <= sw.height()
                head = next(w for w in strip.findChildren(type(sw.own_line))
                            if w.objectName() == lc.HEAD_NAME)
                assert head.wordWrap() and head.text() == "From The Fall"
                sw.close()
    finally:
        app.setFont(base)


# ── The deck: a linked card as a segment ───────────────────────────────

class _R:
    def __init__(self, ok=True, out=None):
        self.success, self.error, self.output_path = ok, "", out


def test_a_deck_with_a_linked_segment_renders_with_the_owners_clip(app, tmp_path):
    from src.video_studio import chapter_video as cv
    from src.video_studio.models import ChapterDeck
    path, p = _setup(tmp_path)
    shared = sps.of(p, None)
    scenes = cv.chapter_scenes(p, "c1")
    deck = ChapterDeck(chapter_id="c1", name="Ch 1")
    cv.add_missing_segments(deck, scenes)
    shared.chapter_decks.append(deck)
    from types import SimpleNamespace
    dlg = SimpleNamespace(_deck=deck, _chapter_scenes=list(scenes),
                          _refresh_segments=lambda: None)
    _o, linked = sl.find(p, None, B2)
    seg = lc.add_segment(dlg, linked)
    assert seg.scene_id == B2
    p.save_project(str(path))
    q = _load(path)
    deck_q = next(d for d in sps.of(q, None).chapter_decks if d.chapter_id == "c1")
    scenes_q = cv.chapter_scenes(q, "c1")
    extra = lc.deck_cards(q, sps.of(q, None), deck_q, scenes_q)
    assert [c.id for c in extra] == [B2]
    got = {}

    def stitch(paths, out, durations, transitions, **kw):
        got["paths"] = [str(x) for x in paths]
        Path(out).write_bytes(b"MP4")
        return _R()
    out = tmp_path / "out.mp4"
    ok, msg, skipped = cv.render_deck(deck_q, scenes_q + extra, out, _root(path), stitch=stitch,
                                      mix=lambda *a, **k: _R(), mux=lambda *a, **k: _R())
    owner_clip = sps.find_card(q, B2)[1].clips[0].file_path
    assert ok and skipped == [] and owner_clip in got["paths"]


def test_with_the_card_gone_the_deck_opens_and_says_which_segment_is_missing(
        app, tmp_path, monkeypatch):
    from src.ui.video_studio import chapter_deck_editor as cde
    from src.ui.video_studio import chapter_video_ui as cvu
    from src.video_studio import chapter_video as cv
    from src.video_studio.models import ChapterDeck, ChapterDeckSegment
    path, p = _setup(tmp_path)
    shared = sps.of(p, None)
    deck = ChapterDeck(chapter_id="c1", name="Ch 1")
    cv.add_missing_segments(deck, cv.chapter_scenes(p, "c1"))
    deck.segments.append(ChapterDeckSegment(scene_id=B2, label="The tide comes in", order=9))
    shared.chapter_decks.append(deck)
    sps.of(p, FALL).delete_scene(B2)                              # gone from its owner
    seen = {}

    def no_exec(self):
        seen["rows"] = [self._segment_list.item(i).text()
                        for i in range(self._segment_list.count())]
        seen["button"] = getattr(self, "add_card_btn", None)
        return 0
    monkeypatch.setattr(cde.ChapterDeckEditorDialog, "exec", no_exec)
    dlg = cvu.open_deck_editor(None, p, "c1", "Chapter 1")
    assert dlg is not None
    assert any(r.startswith("2. The tide comes in") and "⚠ no file" in r for r in seen["rows"])
    assert any(s.scene_id == B2 for s in deck.segments)              # the deck is kept
    btn = seen["button"]                                           # a link: "＋ Card…"
    assert btn is not None and btn.text() == words.DECK_ADD
    texts = [a.text().strip() for a in btn.menu().actions() if a.text()]
    assert "From The Fall" in texts and "The call" in texts
    dlg.deleteLater()


def test_the_deck_editor_has_no_new_button_where_nothing_is_linked(app, tmp_path, monkeypatch):
    from src.ui.video_studio import chapter_deck_editor as cde
    from src.ui.video_studio import chapter_video_ui as cvu
    path, p = _setup(tmp_path, link=False)
    seen = {}
    monkeypatch.setattr(cde.ChapterDeckEditorDialog, "exec",
                        lambda self: seen.setdefault("b", getattr(self, "add_card_btn", None)) or 0)
    dlg = cvu.open_deck_editor(None, p, "c1", "Chapter 1")
    assert dlg is not None and seen["b"] is None
    dlg.deleteLater()


# ── In the window: Open in The Fall ────────────────────────────────────

@pytest.fixture
def main_window(app, monkeypatch):
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QMessageBox, QToolTip
    told = []
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: told.append(a) or QMessageBox.StandardButton.No))
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    win = MainWindow()
    win._told = told
    win.resize(1440, 900)
    win.show()
    app.processEvents()
    yield win
    sg.bring_all_back(win)
    for timer in ("_autosave_timer", "_video_studio_autosave_timer"):
        try:
            getattr(win, timer).stop()
        except Exception:
            pass
    from src.ui import background
    background.wait_all(10000)
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(style)                     # the app's look put back
    QToolTip.setPalette(tips)


def test_in_the_window_open_in_the_fall_switches_and_chooses_the_card_and_link_has_undo(
        app, main_window, tmp_path, monkeypatch):
    win = main_window
    path, _p = _setup(tmp_path, link=False)
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    app.processEvents()
    p = win.current_project
    sw = win.video_studio_widget

    def yes(box):
        box.link_choice.setChecked(True)
        box.link_all.setChecked(True)
        return True
    monkeypatch.setattr(bi, "run_box", yes)
    assert bi.open_box(win)
    app.processEvents()
    assert win.statusBar().currentMessage().startswith("Linked all of The Fall's cards")
    assert lc.undo_available(win)
    win._save_project()                                       # the writer's save ends Undo
    app.processEvents()
    assert not lc.undo_available(win)
    sw.view_switch.setCurrentIndex(0)
    sw.studio_view.refresh()
    app.processEvents()
    assert B3 in sw.studio_view.strip.linked
    menu = lc.build_menu(sw.studio_view, B3)
    menu.actions()[0].trigger()                                # Open in The Fall
    app.processEvents()
    assert p.active_subproject_id == FALL
    sw = win.video_studio_widget
    assert sw.studio_view.chosen == B3
    assert p.video_studio.get_scene(B3) is not None            # its own card there, editable
    assert not sw.studio_view.prompt.prompt.isReadOnly()
    assert not win._told

"""N.15 the Video Studio's two views: Studio (the mock's preview, inspector
and strip of short scene cards) first; Board (today's canvas) kept. Nothing
dropped; one chosen scene for both; reordering in the strip asks first
when the board branches."""

import os
import time
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.models.project import Chapter, Manuscript, WriterProject
from src.video_studio.models import Scene, VideoClip, VideoStudio


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def fresh_view_setting():
    from src.ui.video_studio import studio_view
    try:
        s = studio_view._settings()
        s.remove(studio_view.KEY)
        s.sync()
    except Exception:
        pass
    yield


def _project(tmp_path, n=3, still=None):
    p = WriterProject(name="Harbour", manuscript=Manuscript(title="Harbour"))
    p.project_path = str(tmp_path / "h.writerproj")
    ch = Chapter(id="c1", number=1, title="Cold Case", folder_root=p.manuscript.folder_root)
    p.manuscript.chapters.append(ch)
    st = VideoStudio()
    for i in range(n):
        s = Scene(name=f"Scene {i + 1}", description=f"About {i + 1}", prompt=f"prompt {i + 1}",
                  chapter_id="c1")
        s.grid_col, s.grid_row = i, 0
        st.scenes.append(s)
    for a, b in zip(st.scenes, st.scenes[1:]):
        st.add_hop(a.id, b.id)
    if still:
        clip = VideoClip(file_path=str(still), clip_type="image")
        st.scenes[0].clips.append(clip)
        st.scenes[0].favorite_clip_id = clip.id
    p.video_studio = st
    return p


def _widget(app, p):
    from src.ui.video_studio.studio_widget import VideoStudioWidget
    sw = VideoStudioWidget()
    sw.set_project(p)
    sw.resize(1440, 900)
    sw.show()
    for _ in range(3):
        app.processEvents()
    return sw


def _settle(app):
    for _ in range(4):
        app.processEvents()
        time.sleep(0.01)


def test_studio_opens_first_and_board_keeps_the_canvas(app, tmp_path):
    from src.ui.video_studio import studio_view
    sw = _widget(app, _project(tmp_path))
    assert sw.views.currentIndex() == studio_view.STUDIO
    assert [c.scene_id for c in sw.studio_view.strip.row.findChildren(type(
        next(iter(sw.studio_view.strip.row.findChildren(
            __import__("src.ui.video_studio.scene_strip", fromlist=["x"]).SceneChip)))))]
    sw.view_switch.setCurrentIndex(studio_view.BOARD)
    _settle(app)
    assert sw.views.currentWidget() is sw._splitter and sw._canvas.isVisibleTo(sw)
    assert studio_view.remembered() == studio_view.BOARD
    sw.close()


def test_nothing_is_dropped(app, tmp_path):
    """Every tool of the second row is in More ▾ in the Studio view and in
    its row in the Board view; the scene card's whole menu is reachable."""
    from src.ui.video_studio import studio_view
    p = _project(tmp_path)
    sw = _widget(app, p)
    more = [a.text() for a in sw.more_btn.menu().actions() if a.text()]
    assert more == ["Install…", "Save", "Load", "Arrange", "Clear", "Fit",
                    "Backend status…", "Hints…"]
    assert not sw._save_board_btn.isVisibleTo(sw) and sw.more_btn.isVisibleTo(sw)
    sw.view_switch.setCurrentIndex(studio_view.BOARD)
    _settle(app)
    assert sw._save_board_btn.isVisibleTo(sw) and not sw.more_btn.isVisibleTo(sw)
    menu = sw._canvas.card_menu(p.video_studio.scenes[0].id)
    words = [a.text() for a in menu.actions() if a.text()]
    for needed in ("Edit scene", "Manage hops…", "Generate video clip", "Generate image still",
                   "Open output folder", "Copy generation prompt", "Delete scene"):
        assert needed in words
    sw.close()


def test_one_chosen_scene_for_both_views(app, tmp_path):
    p = _project(tmp_path)
    sw = _widget(app, p)
    view = sw.studio_view
    third = p.video_studio.scenes[2].id
    view.strip.choose(third)
    _settle(app)
    assert sw._canvas.chosen_scene_id() == third
    assert view.prompt.scene.id == third and view.inspector.scene.id == third
    first = p.video_studio.scenes[0].id
    sw._canvas.select_scene(first)
    _settle(app)
    assert view.chosen == first
    sw.close()


def test_reordering_asks_when_the_board_branches_and_no_changes_nothing(app, tmp_path):
    from src.ui.video_studio import scene_strip
    p = _project(tmp_path)
    st = p.video_studio
    a, b, c = (s.id for s in st.scenes)
    sw = _widget(app, p)
    view = sw.studio_view
    view._reorder([c, a, b])                              # one line: no question
    assert [h.from_scene_id + ">" + h.to_scene_id for h in st.hops] == [f"{c}>{a}", f"{a}>{b}"]
    assert [s.id for s in scene_strip.ordered(st)] == [c, a, b]
    st.add_hop(c, b)                                      # now it branches
    before = [(h.from_scene_id, h.to_scene_id) for h in st.hops]
    view.ask = lambda words: False
    view._reorder([a, b, c])
    assert [(h.from_scene_id, h.to_scene_id) for h in st.hops] == before
    sw.close()


def test_the_preview_shows_a_still_the_empty_place_or_says_a_file_is_missing(app, tmp_path):
    from PyQt6.QtGui import QColor, QImage
    img = QImage(64, 36, QImage.Format.Format_RGB32)
    img.fill(QColor("#336699"))
    still = tmp_path / "still.png"
    img.save(str(still))
    p = _project(tmp_path, still=still)
    sw = _widget(app, p)
    view = sw.studio_view
    st = p.video_studio
    view.strip.choose(st.scenes[0].id)
    assert view.preview.stack.currentWidget() is view.preview.picture
    view.strip.choose(st.scenes[1].id)
    assert view.preview.stack.currentWidget() is view.preview.empty
    assert "Nothing made" in view.preview.empty.text()
    st.scenes[1].clips.append(VideoClip(file_path=str(tmp_path / "gone.mp4")))
    view.refresh()
    view.strip.choose(st.scenes[1].id)
    assert "not where it was saved" in view.preview.empty.text()
    assert st.scenes[1].clips[-1].file_path.endswith("gone.mp4")   # the path is kept
    assert view.preview._player is None                            # nothing played, no player
    sw.close()


def test_the_prompt_is_saved_from_the_studio_view(app, tmp_path):
    p = _project(tmp_path)
    sw = _widget(app, p)
    view = sw.studio_view
    changed = []
    sw.contentChanged.connect(lambda: changed.append(1))
    scene = p.video_studio.scenes[0]
    view.strip.choose(scene.id)
    view.prompt.prompt.setPlainText("A lantern in the fog")
    view.prompt._save.stop()
    view.prompt._store()
    assert scene.prompt == "A lantern in the fog" and changed
    sw.close()


def test_a_change_from_elsewhere_shows_in_the_strip(app, tmp_path):
    """A.1 part 1: a scene added outside the view (the board, an editor, the
    chat) is in the strip once the board is redrawn."""
    p = _project(tmp_path)
    sw = _widget(app, p)
    st = p.video_studio
    st.scenes.append(Scene(name="From the chat", chapter_id="c1"))
    sw._canvas.refresh_all()
    _settle(app)
    names = [s.name for s in sw.studio_view.strip.scenes]
    assert "From the chat" in names
    sw.close()

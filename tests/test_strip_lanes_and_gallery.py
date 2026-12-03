"""Round 127: the Video Studio strip's ruler, audio lane and beat lane
(N.15's second session), and Visuals' gallery as a grid of picture cards
(question 3 (f)). Nothing new is stored by either."""

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _studio():
    from chat_stand import project
    from src.video_studio.models import Narration, SceneAction, VoiceoverSegment
    p = project()
    a, b, c = p.video_studio.scenes
    a.target_duration_seconds = 8
    a.narration = Narration(text="The ferry was late.", duration_seconds=6)
    a.actions = [SceneAction(name="Fog rolls in", order=1), SceneAction(name="Mara waits", order=0)]
    b.target_duration_seconds = 12
    b.voiceover_segments = [VoiceoverSegment(start_at=1, source_duration_seconds=9, in_point=0),
                            VoiceoverSegment(start_at=0, in_point=1, out_point=4)]
    return p


# ── The lanes ────────────────────────────────────────────────────────────

def test_sound_and_beats_are_read_from_the_scene():
    from src.ui.video_studio import scene_lanes as sl
    p = _studio()
    a, b, c = p.video_studio.scenes
    assert sl.sound_seconds(a) == 6 and sl.has_sound(a)
    assert sl.take_seconds(b.voiceover_segments[1]) == 3
    assert sl.sound_seconds(b) == 10                     # the first take ends at 1 + 9
    assert not sl.has_sound(c) and sl.sound_seconds(c) == 0
    assert sl.beats(a) == ["Mara waits", "Fog rolls in"]     # in their order
    assert "narration" in sl.sound_words(a) and "2 takes" in sl.sound_words(b)


def test_the_ruler_gives_each_scene_its_start(app):
    from src.ui.video_studio import scene_lanes as sl
    from src.ui.video_studio.scene_strip import ordered
    p = _studio()
    scenes = ordered(p.video_studio, "c1")
    assert sl.starts(scenes)[:2] == [0.0, 8.0]


def test_the_lanes_sit_under_the_cards_and_click_through(app):
    from src.ui.video_studio.scene_strip import SceneStrip
    p = _studio()
    before = p.model_dump(mode="json")
    w = SceneStrip()
    w.resize(900, 300)
    w.refresh(p.video_studio, "c1")
    w.show()
    for _ in range(4):
        app.processEvents()
    cards = w._cards()
    assert [c[0].name for c in cards] == ["The pier", "The fire", "The tide"]
    edited, chosen = [], []
    w.editRequested.connect(edited.append)
    w.chosen.connect(chosen.append)
    from PyQt6.QtCore import QPointF, Qt
    from PyQt6.QtGui import QMouseEvent
    from PyQt6.QtCore import QEvent

    def click(lane, x):
        e = QMouseEvent(QEvent.Type.MouseButtonPress, QPointF(x, 5), QPointF(x, 5),
                        Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
                        Qt.KeyboardModifier.NoModifier)
        lane.mousePressEvent(e)
    second = cards[1]
    click(w.audio, second[1] + 10)
    click(w.beats, cards[0][1] + 10)
    assert edited == [second[0].id] and chosen == [cards[0][0].id]
    for lane in (w.ruler, w.audio, w.beats):
        assert lane.grab().width() > 0                   # drawn without error
    assert p.model_dump(mode="json") == before           # looking stores nothing
    w.close()


# ── The gallery ──────────────────────────────────────────────────────────

def test_the_galleries_facts_never_show_the_files_place(tmp_path):
    from types import SimpleNamespace as NS
    from src.models.project import GeneratedImage
    from src.ui import visuals_gallery as vg
    im = GeneratedImage(id="a", image_path=str(tmp_path / "secret_folder" / "x.png"),
                        prompt="p", image_type="character_portrait", associated_id="m")
    w = NS(images=[im], characters=[NS(id="m", name="Mara Venn")])
    words = vg.facts(w, im)
    assert words.startswith("Portrait") and "for Mara Venn" in words
    assert "secret_folder" not in words and vg.image_of(w, "a") is im


def test_the_gallery_grid_keeps_every_button_and_the_menu(app, tmp_path):
    from PyQt6.QtGui import QColor, QImage
    from PyQt6.QtWidgets import QBoxLayout, QListView, QPushButton, QVBoxLayout, QWidget
    from src.models.project import GeneratedImage
    from src.ui import visuals_gallery as vg
    from src.ui.image_generator_widget import ImageGeneratorWidget
    path = tmp_path / "a.png"
    img = QImage(60, 80, QImage.Format.Format_RGB32)
    img.fill(QColor(10, 20, 30))
    img.save(str(path))
    w = ImageGeneratorWidget()
    buttons = sorted(b.text() for b in w.findChildren(QPushButton))
    w.load_data([GeneratedImage(id="a", image_path=str(path), prompt="p", image_type="cover_art")])
    gal = w.preview_label.parentWidget()
    lay = gal.parentWidget().layout() if gal.parentWidget().layout() else None
    if not isinstance(lay, QBoxLayout):                 # Light keeps the list: install it here
        lay = next(l for l in w.findChildren(QBoxLayout) if l.indexOf(gal) >= 0)
    vg.install(w, lay, gal)
    assert w.image_list.viewMode() == QListView.ViewMode.IconMode
    assert sorted(b.text() for b in w.findChildren(QPushButton)) == buttons
    w.resize(1440, 900)
    w.show()
    w.image_list.setCurrentRow(0)
    app.processEvents()
    assert w.gallery_facts.text().startswith("Cover")
    assert w.image_list.grab().width() > 0
    w.close()

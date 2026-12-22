"""PC.12: Over the story, the change seen (points_of_change.md, *(B)
Pictures that change*). The strip's cards worked out on their own, and the
strip on a character's page (``CharacterWidget``, never the main window)."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import change_points as cp  # noqa: E402
from src.data import change_store as store  # noqa: E402
from src.data import picture_changes as pc  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import world_changes as wc  # noqa: E402
from src.models.project import (Character, GeneratedImage, PersonalitySnapshot,  # noqa: E402
                                PlotEvent, WriterProject)
from src.models.worldbuilding_objects import Place, PlaceType  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _fresh():
    safe_store._reset_for_tests()
    store._reset_for_tests()
    yield
    safe_store._reset_for_tests()
    store._reset_for_tests()


def _copy(tmp_path, name="novel_novellas"):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _unstamped(path):
    return re.sub(rb'(?m)^  "updated_at": "[^"]*",?\n', b"", path.read_bytes())


def _story(tmp_path, pictures=4):
    path = _copy(tmp_path)
    p = WriterProject.load_project(str(path))
    p.story_planning.freytag_pyramid.events = [
        PlotEvent(id="p1", title="The flood", act=1, stage="exposition"),
        PlotEvent(id="p2", title="The fire", act=2, stage="rising_action")]
    p.worldbuilding.places = [Place(id="mill", name="The mill", place_type=PlaceType.SETTLEMENT,
                                    description="Three storeys.")]
    p.characters = [Character(id="ada", name="Ada Brune", character_type="protagonist",
                              personality_arc=[PersonalitySnapshot(chapter_id="c2",
                                                                   emotional_state="Hunted")])]
    first = p.manuscript.chapters[0].id if p.manuscript.chapters else "c1"
    assert cp.mark(p, cp.plot_id(None, "p1"), part=first)
    assert cp.mark(p, cp.plot_id(None, "p2"), part="c2")
    for n in range(pictures):
        p.generated_images.append(GeneratedImage(id=f"i{n}", prompt="", image_type="scene",
                                                 image_path=str(tmp_path / f"pic{n}.png")))
    return p, path


def test_the_cards_come_in_story_order(app, tmp_path):
    from src.ui import over_the_story as ots
    p, _ = _story(tmp_path)
    who = [{"kind": "character", "id": "ada"}]
    assert pc.link(p, "i0", shows=who, point="plot:main:p2", notes="After the fire.")
    assert pc.link(p, "i1", shows=who, point=cp.START)
    assert pc.link(p, "i2", shows=who, point="plot:main:p1")
    assert pc.link(p, "i3", shows=who)                     # at no point: not on the strip
    cards = ots.cards_for(p, "character", "ada")
    assert [(c.point, c.image_id) for c in cards] == [
        ("start", "i1"), ("plot:main:p1", "i2"), ("plot:main:p2", "i0")]
    assert cards[2].notes == "After the fire." and cards[0].name == "The start"


def test_a_world_element_has_its_changes_under_their_point(app, tmp_path):
    from src.ui import over_the_story as ots
    p, _ = _story(tmp_path)
    assert wc.record(p, "plot:main:p2", "places", "mill", fields={"description": "Ash."})
    assert pc.link(p, "i0", shows=[{"kind": "world", "section": "places", "id": "mill"}],
                   point="plot:main:p1")
    cards = ots.cards_for(p, "world", "mill", "places")
    assert [(c.point, c.image_id) for c in cards] == [("plot:main:p1", "i0"),
                                                      ("plot:main:p2", "")]
    assert cards[1].changes == ["Description, Ash."]


def test_the_strip_is_absent_with_nothing_to_show(app, tmp_path):
    from src.ui import over_the_story as ots
    from src.ui.characters_widget import CharacterWidget
    p, _ = _story(tmp_path)
    page = CharacterWidget(p.characters[0], project=p)
    assert ots.cards_for(p, "character", "ada") == []
    assert page.over_the_story.isHidden() and page.over_the_story.cards == []


def test_a_characters_arc_line_is_under_the_right_card(app, tmp_path):
    from src.ui import over_the_story as ots
    p, _ = _story(tmp_path)
    who = [{"kind": "character", "id": "ada"}]
    assert pc.link(p, "i0", shows=who, point="plot:main:p1")
    assert pc.link(p, "i1", shows=who, point="plot:main:p2")
    cards = ots.cards_for(p, "character", "ada")
    assert [c.arc for c in cards] == ["", "Hunted"]        # the snapshot of c2, p2's part


def test_only_the_pictures_in_view_are_asked_for(app, tmp_path, monkeypatch):
    from src.ui import over_the_story as ots
    from src.ui import quiet_pictures
    p, _ = _story(tmp_path, pictures=8)
    who = [{"kind": "character", "id": "ada"}]
    for n in range(8):
        (tmp_path / f"pic{n}.png").write_bytes(b"not read")
        assert pc.link(p, f"i{n}", shows=who, point="plot:main:p2")
    asked = []
    monkeypatch.setattr(quiet_pictures, "get",
                        lambda cache, key, path, read, widget: asked.append(path))
    strip = ots.Strip()
    strip.resize(400, 260)
    strip.show()
    assert ots.fill(strip, p, "character", "ada") == 8
    app.processEvents()
    strip.grab()
    assert 0 < len(set(asked)) < 8                          # only the cards in the 400 px
    strip.close()


def test_the_project_is_byte_for_byte_after_the_strip_is_shown(app, tmp_path):
    from src.ui.characters_widget import CharacterWidget
    path = _copy(tmp_path)
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    settled = _unstamped(path)
    p = WriterProject.load_project(str(path))
    for person in p.characters or [Character(id="x", name="X", character_type="minor")]:
        page = CharacterWidget(person, project=p)
        page.show()
        page.close()
    p.save_project(str(path))
    assert _unstamped(path) == settled
    assert not store.path(p).exists()

"""PC.11: variations on Visuals (points_of_change.md, *(B) Pictures that
change*, *What the writer sees*). The gallery and its right-click on their
own (``ImageGeneratorWidget``, never the main window); the picture backend
is a fake."""

from __future__ import annotations

import json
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
from src.models.project import Character, GeneratedImage, WriterProject  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    safe_store._reset_for_tests()
    store._reset_for_tests()
    from src.ai import picture_sends
    monkeypatch.setattr(picture_sends, "_settings",
                        lambda settings=None: settings if settings is not None else
                        {"image_generation_enabled": True, "image_provider": "local_mlx"})
    yield
    safe_store._reset_for_tests()
    store._reset_for_tests()


def _copy(tmp_path, name="novel_novellas"):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _unstamped(path):
    return re.sub(rb'(?m)^  "updated_at": "[^"]*",?\n', b"", path.read_bytes())


def _png(path, w=1200, h=800):
    from PyQt6.QtGui import QColor, QImage
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(QColor(40, 60, 80))
    assert img.save(str(path))
    return path


def _gallery(app, tmp_path, monkeypatch):
    from src.ui import picture_variations as pv
    for name in ("information", "warning", "critical"):    # never a box that waits
        monkeypatch.setattr(pv.QMessageBox, name, lambda *a, **k: None)
    path = _copy(tmp_path)
    p = WriterProject.load_project(str(path))
    p.characters = [Character(id="c1", name="Ada Brune", character_type="protagonist", secret="She burned the mill herself.",
                              notes="Off the page: model on my aunt.")]
    orig = GeneratedImage(id="orig", prompt="A stone bridge at dusk", image_type="scene",
                          image_path=str(_png(tmp_path / "generated_20261221_101500_777.png")))
    p.generated_images.append(orig)
    from src.ui.image_generator_widget import ImageGeneratorWidget
    w = ImageGeneratorWidget()
    w.project = p
    w.load_data(p.generated_images)
    return p, w, path


class FakeAgent:
    def __init__(self, tmp_path):
        self.calls, self.tmp = [], tmp_path

    def generate_scene_image(self, scene_description, style="", save_path=None, seed=None,
                             enhance=True):
        self.calls.append({"prompt": scene_description, "seed": seed, "enhance": enhance})
        return _png(self.tmp / f"generated_20261221_101600_{seed}.png", 64, 64)

    def generate_character_image(self, **kw):              # never for a variation
        raise AssertionError("a variation is not a portrait")


# ── A variation ────────────────────────────────────────────────────────

def test_a_variation_is_linked_and_sends_only_its_prompt_and_what_changes(app, tmp_path,
                                                                           monkeypatch):
    from src.data import world_changes as wc
    from src.models.worldbuilding_objects import Place, PlaceType
    from src.ui import image_generator_widget as igw
    from src.ui import picture_variations as pv
    p, w, _ = _gallery(app, tmp_path, monkeypatch)
    p.worldbuilding.places = [Place(id="pl1", name="The mill", place_type=PlaceType.SETTLEMENT,
                                    description="Three storeys.")]
    pid = cp.plot_id(None, "e2")
    assert cp.mark(p, pid)
    assert wc.record(p, pid, "places", "pl1", note="Burned by Ada in the night.")
    assert pc.link(p, "orig", shows=[{"kind": "character", "id": "c1"}])
    agent = FakeAgent(tmp_path)
    monkeypatch.setattr(igw, "get_image_generation_agent", lambda: agent)
    prompt, seed = pv.request(p, w.images[0], "burned, the roof fallen in")
    assert (prompt, seed) == ("A stone bridge at dusk, burned, the roof fallen in", 777)
    worker = igw.ImageGenerationWorker("Scene Visualization", prompt, seed=seed, variation=True,
                                       project=p)
    got = []
    worker.finished.connect(got.append)
    worker.run()                                       # today's worker, here and now
    assert agent.calls == [{"prompt": prompt, "seed": 777, "enhance": False}]
    for private in ("burned the mill", "my aunt", "Burned by Ada", "Three storeys"):
        assert private not in agent.calls[0]["prompt"]
    image = pv.variation_done(w, "orig", prompt, "burned", pid, "After the fire.", seed, got[0])
    assert image in w.images and image.prompt == prompt
    assert pc.links_of(p, image.id) == {"variant_of": "orig", "notes": "After the fire.",
                                        "shows": [{"kind": "character", "id": "c1"}],
                                        "point": pid, "seed": 777}
    assert [r.image_id for r in pv.rows(w)] == ["orig", image.id]
    assert pv.rows(w)[1].kind == pv.VAR


def test_with_no_backend_from_a_file_still_works(app, tmp_path, monkeypatch):
    from src.ai import picture_sends
    from src.ui import picture_variations as pv
    p, w, path = _gallery(app, tmp_path, monkeypatch)
    monkeypatch.setattr(picture_sends, "_settings",
                        lambda settings=None: {"image_generation_enabled": False})
    assert pv.backend_problem(p)
    made = []
    assert pv.start_variation(w, w.images[0], "snow", cp.START, "", worker_class=lambda **k:
                              made.append(k)) is None
    assert made == []
    theirs = _png(tmp_path / "winter.png", 32, 32)
    before = theirs.read_bytes()
    image, why = pv.from_file(w, "orig", str(theirs), cp.START, "Winter.")
    assert why == "" and theirs.read_bytes() == before
    assert Path(image.image_path).parent == path.parent / "Harbour Light_pictures"
    assert pc.links_of(p, image.id)["variant_of"] == "orig"
    assert pc.links_of(p, image.id)["point"] == cp.START


def test_a_project_on_its_own_machines_sends_nothing_online(app, tmp_path, monkeypatch):
    from src.ai import own_machines, picture_sends
    from src.ui import picture_variations as pv
    p, w, _ = _gallery(app, tmp_path, monkeypatch)
    monkeypatch.setattr(picture_sends, "_settings", lambda settings=None: {
        "image_generation_enabled": True, "image_provider": "openai_dalle"})
    monkeypatch.setattr(own_machines, "kept", lambda project=None: True)
    assert "stays on your own machines" in pv.backend_problem(p)
    made = []
    assert pv.start_variation(w, w.images[0], "snow", cp.START, "",
                              worker_class=lambda **k: made.append(k)) is None
    assert made == []
    monkeypatch.setattr(own_machines, "kept", lambda project=None: False)
    assert pv.backend_problem(p) == ""


# ── The right-click ────────────────────────────────────────────────────

def test_shows_at_a_point_and_notes_store_what_was_chosen(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QMenu
    from src.ui import picture_variations as pv
    p, w, _ = _gallery(app, tmp_path, monkeypatch)
    pid = cp.plot_id(None, "e1")
    assert cp.mark(p, pid)
    menu = QMenu()
    pv.add_to_menu(w, menu, "orig")
    subs = {a.text(): a.menu() for a in menu.actions() if a.menu() is not None}
    assert set(subs) >= {"Variations", "Shows", "At a point"}
    ada = next(a for a in subs["Shows"].actions() if a.text() == "Ada Brune")
    ada.trigger()
    assert pc.shows_of(p, "orig") == [{"kind": "character", "id": "c1"}]
    point = next(a for a in subs["At a point"].actions() if a.data() == pid)
    point.trigger()
    assert pc.point_of(p, "orig") == pid
    assert pv.set_notes(w, "orig", "The first sketch.")
    assert pc.notes_of(p, "orig") == "The first sketch."
    ada.trigger()                                      # ticked off again
    assert pc.shows_of(p, "orig") == []


def test_a_project_from_before_is_byte_for_byte_after_every_menu_opened(app, tmp_path,
                                                                         monkeypatch):
    from PyQt6.QtWidgets import QMenu
    from src.ui import picture_variations as pv
    from src.ui.image_generator_widget import ImageGeneratorWidget
    path = _copy(tmp_path)
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    settled = _unstamped(path)
    p = WriterProject.load_project(str(path))
    w = ImageGeneratorWidget()
    w.project = p
    shown = GeneratedImage(id="x", prompt="", image_type="scene",
                           image_path=str(_png(tmp_path / "x.png", 16, 16)))
    w.load_data(list(p.generated_images) + [shown])   # in the gallery only, never the project
    menu = QMenu()
    pv.add_to_menu(w, menu, "x")
    for combo_mode in (pv.ALL, pv.BY):
        w.show_combo.setCurrentIndex(combo_mode)
    pv.facts_more(w, shown), pv.delete_question(w, shown)
    p.save_project(str(path))
    assert _unstamped(path) == settled
    assert not store.path(p).exists() and not pc.folder(p).exists()


# ── The gallery ───────────────────────────────────────────────────────

def test_show_groups_the_pictures_by_what_they_show(app, tmp_path, monkeypatch):
    from src.ui import picture_variations as pv
    p, w, _ = _gallery(app, tmp_path, monkeypatch)
    for n in ("a", "b", "c"):
        w.images.append(GeneratedImage(id=n, prompt="", image_type="scene",
                                       image_path=str(tmp_path / f"{n}.png")))
    e1, e2 = cp.plot_id(None, "e1"), cp.plot_id(None, "e2")
    assert cp.mark(p, e1) and cp.mark(p, e2)
    order = [q.id for q in cp.in_order(p, None)]
    first, second = sorted((e1, e2), key=order.index)
    assert pc.link(p, "a", variant_of="orig", point=second)
    assert pc.link(p, "b", variant_of="orig", point=first)
    assert pc.link(p, "orig", shows=[{"kind": "character", "id": "c1"}], point=cp.START)
    assert pc.link(p, "b", shows=[{"kind": "character", "id": "c1"}])
    assert [(r.kind, r.image_id) for r in pv.rows(w, pv.ALL)] == [
        ("picture", "orig"), ("variation", "b"), ("variation", "a"), ("picture", "c")]
    by = pv.rows(w, pv.BY)
    assert [(r.kind, r.image_id or r.text) for r in by] == [
        ("heading", "Ada Brune"), ("picture", "orig"), ("variation", "b"),
        ("heading", "Not attached to anything"), ("picture", "a"), ("picture", "c")]
    w.show_combo.setCurrentIndex(pv.BY)
    assert w.image_list.count() == len(by)


def test_a_picture_is_read_at_the_size_it_is_drawn(app, tmp_path, monkeypatch):
    from PyQt6.QtCore import QSize, Qt
    from src.ui import picture_variations as pv
    big = _png(tmp_path / "big.png", 1200, 800)
    reader = pv.scaled_reader(str(big), 400, 400)
    fitted = QSize(1200, 800).scaled(400, 400, Qt.AspectRatioMode.KeepAspectRatio)   # 400 × 266
    assert reader.scaledSize() == fitted                 # asked for at the size drawn, never whole
    p, w, _ = _gallery(app, tmp_path, monkeypatch)
    assert pv.preview(w, w.images[0], 400, 400).size() == fitted

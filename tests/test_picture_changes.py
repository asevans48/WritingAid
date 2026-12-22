"""PC.10: pictures attached, and variations, how they are held
(points_of_change.md, *(B) Pictures that change*, *Stored*). The links in
``"pictures"`` of ``<project>.changes.json``; a picture from a file copied
into ``<project stem>_pictures/``. No Qt."""

from __future__ import annotations

import json
import re
import shutil
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import change_points as cp  # noqa: E402
from src.data import change_store as store  # noqa: E402
from src.data import picture_changes as pics  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models.project import GeneratedImage, WriterProject  # noqa: E402

PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00"
       b"\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N"
       b"\x00\x00\x00\x00IEND\xaeB`\x82")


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


def _load(path):
    return WriterProject.load_project(str(path))


def _unstamped(path):
    return re.sub(rb'(?m)^  "updated_at": "[^"]*",?\n', b"", path.read_bytes())


def _picture(tmp_path, name="portrait.png", data=PNG):
    where = tmp_path / "the writer's pictures"
    where.mkdir(exist_ok=True)
    f = where / name
    f.write_bytes(data)
    return f


# ── A project from before ─────────────────────────────────────────────

@pytest.mark.parametrize("name", ["novel_plain", "novel_novellas", "hybrid", "podcast"])
def test_a_project_from_before_is_byte_for_byte_with_no_folder_and_no_file(tmp_path, name):
    path = _copy(tmp_path, name)
    p = _load(path)
    p.save_project(str(path))
    settled = _unstamped(path)
    p = _load(path)
    for im in p.generated_images:                  # reading changes nothing
        pics.links_of(p, im.id), pics.resolve(p, im), pics.seed_of(p, im)
    assert pics.showing(p, pics.PROJECT) == []
    p.save_project(str(path))
    assert _unstamped(path) == settled
    assert not store.path(p).exists()
    assert not pics.folder(p).exists()


def test_generating_a_picture_makes_no_file(tmp_path):
    p = _load(_copy(tmp_path))
    im = GeneratedImage(id="g1", image_path=str(tmp_path / "generated_20261221_101500_4242.png"),
                        prompt="a harbour", image_type="scene")
    assert not pics.note_seed(p, im)
    assert not store.path(p).exists()
    assert pics.seed_of(p, im) == 4242            # read from the generator's file name
    assert cp.mark(p, cp.plot_id(None, "e1"))      # once the project has a file, it is kept there
    assert pics.note_seed(p, im)
    assert json.loads(store.path(p).read_text())["pictures"] == {"g1": {"seed": 4242}}


# ── From a file ────────────────────────────────────────────────────────

def test_bring_in_copies_and_never_moves_or_changes_the_original(tmp_path):
    path = _copy(tmp_path)
    p = _load(path)
    src = _picture(tmp_path)
    before = src.read_bytes()
    image, why = pics.bring_in(p, src)
    assert why == "" and image.image_type == "imported" and image.display_name == "portrait.png"
    assert src.read_bytes() == before and src.exists()          # read only
    copy = path.parent / "Harbour Light_pictures" / "portrait.png"
    assert copy.read_bytes() == before and Path(image.image_path) == copy.resolve()
    assert p.generated_images[-1] is image
    assert pics.links_of(p, image.id) == {"file": "portrait.png"}
    second, _ = pics.bring_in(p, _picture(tmp_path, data=PNG + b"2"))   # the same name again
    assert Path(second.image_path).name == "portrait (2).png"
    assert copy.read_bytes() == before                           # never written over


def test_an_unsaved_project_is_asked_to_be_saved_first(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    from src.models.project import Manuscript
    p = WriterProject(name="Loose Ends", manuscript=Manuscript(title="Loose Ends"))
    assert pics.bring_in(p, _picture(tmp_path)) == (None, pics.SAVE_FIRST)
    assert p.generated_images == []


def test_an_older_apps_reading_keeps_the_new_entry(tmp_path):
    path = _copy(tmp_path)
    p = _load(path)
    image, _ = pics.bring_in(p, _picture(tmp_path))
    p.save_project(str(path))
    raw = json.loads(path.read_text())["generated_images"]
    repaired = WriterProject._repair_generated_images(raw)         # the older app's own way in
    got = [GeneratedImage(**d) for d in repaired]
    assert [g.id for g in got][-1] == image.id and got[-1].image_type == "imported"
    assert Path(got[-1].image_path).is_file()
    reopened = _load(path)
    assert pics.resolve(reopened, reopened.generated_images[-1]) == Path(image.image_path)


# ── Links ─────────────────────────────────────────────────────────────

def test_links_and_their_order(tmp_path):
    p = _load(_copy(tmp_path))
    imgs = [GeneratedImage(id=f"i{n}", image_path=str(tmp_path / f"{n}.png"), prompt="",
                           image_type="scene") for n in range(4)]
    p.generated_images.extend(imgs)
    e1, e2 = cp.plot_id(None, "e1"), cp.plot_id(None, "e2")
    assert cp.mark(p, e1) and cp.mark(p, e2)
    later, earlier = (e1, e2) if [q.id for q in cp.in_order(p, None)].index(e1) > \
        [q.id for q in cp.in_order(p, None)].index(e2) else (e2, e1)
    who = {"kind": "character", "id": "c7"}
    assert pics.link(p, "i0", shows=[who], point=cp.START)
    assert pics.link(p, "i1", variant_of="i0", point=later, notes=" After the fire. ", shows=[who])
    assert pics.link(p, "i2", variant_of="i0", point=earlier, shows=[who, who, {"kind": "odd"}])
    assert pics.link(p, "i3", variant_of="i0")                  # at no point: last
    assert not pics.link(p, "i3", variant_of="i0")              # nothing changed: nothing written
    assert pics.variations_of(p, "i0") == ["i2", "i1", "i3"]
    assert pics.showing(p, "character", "c7") == ["i0", "i2", "i1"]
    assert pics.shows_of(p, "i2") == [who]
    assert pics.notes_of(p, "i1") == "After the fire."
    assert pics.link(p, "i1", notes="", point="")
    assert pics.links_of(p, "i1") == {"variant_of": "i0", "shows": [who]}


def test_unknown_keys_survive(tmp_path):
    p = _load(_copy(tmp_path))
    store.path(p).write_text(json.dumps({"version": 1, "later": [1],
                                         "pictures": {"i1": {"frame": "gold", "notes": "x"}}}))
    assert pics.link(p, "i1", notes="y")
    data = json.loads(store.path(p).read_text())
    assert data["later"] == [1] and data["pictures"]["i1"] == {"frame": "gold", "notes": "y"}


# ── Deleting ───────────────────────────────────────────────────────────

def test_forget_keeps_a_variations_original_and_a_shared_file_is_kept(tmp_path):
    p = _load(_copy(tmp_path))
    shared = tmp_path / "shared.png"
    shared.write_bytes(PNG)
    a = GeneratedImage(id="a", image_path=str(shared), prompt="", image_type="scene")
    b = GeneratedImage(id="b", image_path=str(shared), prompt="", image_type="scene")
    p.generated_images.extend([a, b])
    assert pics.link(p, "b", variant_of="a")
    assert pics.link(p, "a", notes="first")
    assert not pics.may_delete_file(p, a)                        # b names the same file
    assert pics.forget(p, "a")
    assert pics.links_of(p, "a") == {} and pics.variant_of(p, "b") == "a"
    p.generated_images.remove(b)
    assert pics.may_delete_file(p, a)


# ── Moved, Save As, a checkpoint ───────────────────────────────────────

def test_a_moved_project_finds_its_copy(tmp_path):
    path = _copy(tmp_path)
    p = _load(path)
    image, _ = pics.bring_in(p, _picture(tmp_path))
    p.save_project(str(path))
    moved = tmp_path / "moved"
    shutil.move(str(path.parent), str(moved))
    q = _load(moved / path.name)
    im = next(i for i in q.generated_images if i.id == image.id)
    assert not Path(im.image_path).exists()
    assert pics.resolve(q, im) == moved / "Harbour Light_pictures" / "portrait.png"


def test_save_as_carries_the_folder_and_never_writes_over(tmp_path):
    path = _copy(tmp_path)
    p = _load(path)
    image, _ = pics.bring_in(p, _picture(tmp_path))
    new = tmp_path / "elsewhere" / "Copy.writerproj"
    (new.parent / "Copy_pictures").mkdir(parents=True)
    (new.parent / "Copy_pictures" / "theirs.png").write_bytes(b"theirs")
    p.save_project(str(new))
    assert (new.parent / "Copy_pictures" / "portrait.png").read_bytes() == PNG
    assert (new.parent / "Copy_pictures" / "theirs.png").read_bytes() == b"theirs"
    assert (path.parent / "Harbour Light_pictures" / "portrait.png").exists()      # left
    q = _load(new)
    im = next(i for i in q.generated_images if i.id == image.id)
    assert pics.resolve(q, im) == new.parent / "Copy_pictures" / "portrait.png"
    third = tmp_path / "third" / "Copy.writerproj"
    (third.parent / "Copy_pictures").mkdir(parents=True)
    (third.parent / "Copy_pictures" / "portrait.png").write_bytes(b"mine")
    q.save_project(str(third))
    assert (third.parent / "Copy_pictures" / "portrait.png").read_bytes() == b"mine"


def test_a_checkpoint_carries_the_folder(tmp_path):
    from src.services import project_checkpoint as pc
    path = _copy(tmp_path)
    p = _load(path)
    pics.bring_in(p, _picture(tmp_path))
    for video in (True, False):                     # the writing-only checkpoint too
        info = pc.create_checkpoint(path.parent, "with pictures", include_video_studio=video)
        with zipfile.ZipFile(info.zip_path) as zf:
            names = zf.namelist()
        assert "Harbour Light_pictures/portrait.png" in names
        assert "Harbour Light.changes.json" in names

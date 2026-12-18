"""J.13: add a project as a subproject, its people and its world
(subprojects.md, *Add a project as a subproject*).

Invented projects and copies of the projects saved before phase J
(tests/fixtures/before_phase_j) in scratch folders; no model runs."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import typing
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import project_add as pa, project_add_world as paw, runtime, safe_store  # noqa: E402
from src.data import subproject_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import (Chapter, Character, LoveInterest, Manuscript,  # noqa: E402
                                PersonalitySnapshot, PlotEvent, WorldBuilding, WriterProject)
from src.models.worldbuilding_objects import (Faction, HistoricalEvent, MapPlace,  # noqa: E402
                                              Place, WorldMap)


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _snapshot(folder):
    return {str(p.relative_to(folder)): hashlib.sha1(p.read_bytes()).hexdigest()
            for p in sorted(Path(folder).rglob("*")) if p.is_file()}


def _target(tmp_path, name="hybrid"):
    dest = tmp_path / "target"
    shutil.copytree(BEFORE / name, dest)
    path = next(dest.glob("*.writerproj"))
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    return path, WriterProject.load_project(str(path))


def _source(tmp_path, kind="novel", name="Harrow Road", picture=True):
    """An invented project with people and a world that refer to each other."""
    folder = tmp_path / "source"
    folder.mkdir()
    p = WriterProject(name=name, manuscript=Manuscript(title=name))
    p.project_path = str(folder / f"{name}.writerproj")
    p.manuscript.chapters = [Chapter(id="hc1", number=1, title="The Ferry",
                                     content="Mara Voss waited at the ferry.")]
    img = None
    if picture:
        (folder / "images" / "characters").mkdir(parents=True)
        img = folder / "images" / "characters" / "mara.png"
        img.write_bytes(b"\x89PNG invented picture")
    p.characters = [
        Character(id="walt", name="  walt ober ", character_type="major",
                  motivations="the river's money", fears=" ", backstory="",
                  personality_traits=["stubborn", "kind"], speaking_style="Short words.",
                  social_network={"Mara Voss": "cousin"}),
        Character(id="mara", name="Mara Voss", character_type="protagonist",
                  image_path=str(img) if img else None, secret="she sold the ferry",
                  love_interests=[LoveInterest(character_id="ned")],
                  personality_arc=[PersonalitySnapshot(chapter_id="hc1", chapter_number=1)]),
        Character(id="ned", name="Ned Ash", character_type="minor",
                  image_path=str(folder / "images" / "gone.png")),
    ]
    wb = p.worldbuilding
    wb.factions = [Faction(id="f1", name="Tide League", faction_type="nation",
                           description="River towns", allies=["f2", "f3"]),
                   Faction(id="f2", name="The Gulls", faction_type="guild", description="Pilots"),
                   Faction(id="f3", name="Salt Court", faction_type="nation", description="Old")]
    wb.historical_events = [
        HistoricalEvent(id="h1", name="The Flood", date="1900", event_type="disaster",
                        description="The river rose.", factions_involved=["f1", "f3"],
                        related_events=["h2"], key_figures=["Mara Voss"]),
        HistoricalEvent(id="h2", name="The Treaty", date="1901", event_type="political",
                        description="Peace.")]
    wb.places = [Place(id="pl1", name="Low Quay", place_type="port", description="Docks",
                       controlling_faction="f2", historical_events=["h1"])]
    wb.maps = [WorldMap(id="m1", name="The Delta", places=[
        MapPlace(id="mp1", name="Quay", place_type="port", x=1.0, y=2.0, faction_id="f1")])]
    wb.custom_encyclopedia = [{"title": "Ferry tokens", "category": "Customs",
                               "content": "Brass tokens."},
                              {"title": "Mist", "category": "", "content": "Grey."}]
    wb.mythology = "The river is a god."
    wb.mythology_elements = {"River god": "Old and slow."}
    wb.custom_sections = {"Tides": "Twice a day."}
    p.story_planning.freytag_pyramid.events = [PlotEvent(id="pe1", title="The crossing")]
    pk.set_kind(p, kind)
    p.save_project(p.project_path)
    pk.set_kind(p, kind)
    runtime._update(p, lambda d: d.update({"people": {
        "mara": {"role": "Ferry keeper", "say_as": "MAH-ra", "source": "s1",
                 "asked": [{"on": "1 Dec 2026", "how": "phone"}]}}}))
    subproject_store.change(p, lambda d: d.update(
        {"timeline": {"h1": [{"scope": "main", "event": "pe1"}]}}))
    return Path(p.project_path)


def _plan(target, source_path):
    source, scratch = pa.read(source_path, target)
    return pa.plan(source, target, scratch)


def _entry(plan, kind, name):
    return next(e for e in plan.world.entries if e.kind == kind and e.name == name)


def _world(project):
    return (project.worldbuilding.model_dump(mode="json"),
            [c.model_dump(mode="json") for c in project.characters])


# ── Every list is offered ──────────────────────────────────────────────

def test_every_list_of_the_world_and_a_character_is_offered_or_named():
    offered = {k for k, _g in paw.WORLD_LISTS} | {paw.ENCYCLOPEDIA, paw.CUSTOM}
    offered |= set(paw.LEGACY_SECTIONS) | {f"{s}_elements" for s in paw.LEGACY_SECTIONS}
    for name in WorldBuilding.model_fields:
        assert name in offered or name in paw.WORLD_NOT_BROUGHT, name
    lists = set()
    for name, f in Character.model_fields.items():
        origin = typing.get_origin(f.annotation)
        if origin in (list, dict, typing.List, typing.Dict):
            lists.add(name)
    assert lists == set(paw.CHARACTER_LISTS)


def test_the_offer_groups_as_the_story_screens_and_finds_a_shared_name(tmp_path):
    _path, target = _target(tmp_path)
    plan = _plan(target, _source(tmp_path))
    groups = [g for g, _e in plan.world.groups()]
    assert groups[0] == "Characters" and "Factions" in groups and "History & Timeline" in groups
    assert groups.index("Factions") < groups.index("History & Timeline") < groups.index("Maps")
    assert groups[-2:] == ["Encyclopedia", "Older world notes"]
    walt = _entry(plan, "characters", "walt ober")
    assert walt.clash and walt.mine == "walt" and walt.choice == paw.MINE      # case and spaces
    assert walt.keep and all(e.keep for e in plan.world.entries)
    assert not _entry(plan, "characters", "Mara Voss").clash
    assert "nation" in _entry(plan, "factions", "Tide League").line
    pa.discard(plan.scratch)


# ── The choices ────────────────────────────────────────────────────────

def test_keep_mine_leaves_the_projects_entry_as_it_was(tmp_path):
    _path, target = _target(tmp_path)
    before = target.characters[0].model_dump(mode="json")
    plan = _plan(target, _source(tmp_path))
    added = pa.apply(plan)
    pa.discard(plan.scratch)
    walts = [c for c in target.characters if c.name.strip().lower() == "walt ober"]
    assert len(walts) == 1 and walts[0].model_dump(mode="json") == before
    again = WriterProject.load_project(target.project_path)
    assert again.characters[0].model_dump(mode="json") == before
    assert "Mara Voss" in [c.name for c in again.characters]
    assert added.world.counts()[0] == 2                             # Mara and Ned


def test_keep_both_adds_it_renamed_and_references_follow(tmp_path):
    _path, target = _target(tmp_path)
    target.worldbuilding.factions = [Faction(id="f2", name="the gulls", faction_type="guild")]
    target.save_project(target.project_path)
    plan = _plan(target, _source(tmp_path))
    gulls = _entry(plan, "factions", "The Gulls")
    assert gulls.clash
    gulls.choice = paw.BOTH
    pa.apply(plan)
    pa.discard(plan.scratch)
    names = [f.name for f in target.worldbuilding.factions]
    assert names[0] == "the gulls" and "The Gulls (Harrow Road)" in names
    copy_ = next(f for f in target.worldbuilding.factions if f.name == "The Gulls (Harrow Road)")
    assert copy_.id != "f2"                                         # the id clashed: renewed
    league = next(f for f in target.worldbuilding.factions if f.name == "Tide League")
    assert copy_.id in league.allies
    quay = next(p for p in target.worldbuilding.places if p.name == "Low Quay")
    assert quay.controlling_faction == copy_.id


def test_fill_in_fills_only_empty_fields_and_lists_gain_what_they_lack(tmp_path):
    _path, target = _target(tmp_path)
    walt = target.characters[0]
    walt.fears = " "                                                # a space is empty
    walt.speaking_style = "Long words."                             # a word is not
    walt.personality_traits = ["kind"]
    target.save_project(target.project_path)
    plan = _plan(target, _source(tmp_path))
    e = _entry(plan, "characters", "walt ober")
    e.choice = paw.FILL
    would = paw.fills_for(plan, e)
    assert "motivations" in would and "personality traits" in would
    assert "speaking style" not in would and "fears" not in would  # theirs is empty too
    pa.apply(plan)
    pa.discard(plan.scratch)
    walt = target.characters[0]
    assert walt.motivations == "the river's money"
    assert walt.speaking_style == "Long words."
    assert walt.personality_traits == ["kind", "stubborn"]
    assert walt.social_network == {"Mara Voss": "cousin"}
    assert walt.name == "Walt Ober" and walt.id == "walt"


def test_a_space_is_filled_and_a_word_is_not(tmp_path):
    _path, target = _target(tmp_path)
    target.characters[0].fears = " "
    target.characters[0].backstory = "Born on the water."
    target.save_project(target.project_path)
    src = _source(tmp_path)
    raw = json.loads(src.read_text())
    raw["characters"][0]["fears"] = "Deep water"
    raw["characters"][0]["backstory"] = "Theirs"
    src.write_text(json.dumps(raw))
    plan = _plan(target, src)
    _entry(plan, "characters", "walt ober").choice = paw.FILL
    pa.apply(plan)
    pa.discard(plan.scratch)
    assert target.characters[0].fears == "Deep water"
    assert target.characters[0].backstory == "Born on the water."


def test_the_older_text_comes_after_the_projects_under_its_heading(tmp_path):
    _path, target = _target(tmp_path)
    target.worldbuilding.mythology = "Ours first."
    target.worldbuilding.custom_sections = {"Tides": "Ours too."}
    target.save_project(target.project_path)
    plan = _plan(target, _source(tmp_path))
    myth = _entry(plan, paw.LEGACY, "Mythology")
    tides = _entry(plan, paw.CUSTOM, "Tides")
    assert myth.clash and myth.choice == paw.MINE and tides.clash
    assert paw.BOTH not in dict(myth.choices())
    myth.choice = tides.choice = paw.FILL
    pa.apply(plan)
    pa.discard(plan.scratch)
    wb = target.worldbuilding
    assert wb.mythology == "Ours first.\n\nFrom Harrow Road\nThe river is a god."
    assert wb.mythology_elements == {"River god": "Old and slow."}
    assert wb.custom_sections["Tides"] == "Ours too.\n\nFrom Harrow Road\nTwice a day."


def test_references_to_an_added_a_kept_and_a_left_out_entry(tmp_path):
    _path, target = _target(tmp_path)
    target.worldbuilding.factions = [Faction(id="ours", name="Salt Court", faction_type="nation")]
    target.save_project(target.project_path)
    plan = _plan(target, _source(tmp_path))
    _entry(plan, "factions", "The Gulls").keep = False              # left out: its name
    assert _entry(plan, "factions", "Salt Court").choice == paw.MINE  # kept: ours
    pa.apply(plan)
    pa.discard(plan.scratch)
    wb = target.worldbuilding
    league = next(f for f in wb.factions if f.name == "Tide League")
    assert league.allies == ["The Gulls", "ours"]
    flood = next(h for h in wb.historical_events if h.name == "The Flood")
    treaty = next(h for h in wb.historical_events if h.name == "The Treaty")
    assert flood.factions_involved == [league.id, "ours"] and flood.related_events == [treaty.id]
    assert next(p for p in wb.places if p.name == "Low Quay").historical_events == [flood.id]
    assert wb.maps[0].places[0].faction_id == league.id
    mara = next(c for c in target.characters if c.name == "Mara Voss")
    ned = next(c for c in target.characters if c.name == "Ned Ash")
    assert mara.love_interests[0].character_id == ned.id
    new_chapter = target.subprojects[-1].manuscript.chapters[0].id
    assert mara.personality_arc[0].chapter_id == new_chapter


def test_pictures_are_copied_under_a_new_name_and_a_missing_one_is_said(tmp_path):
    path, target = _target(tmp_path)
    taken = path.parent / "images" / "characters"
    taken.mkdir(parents=True)
    (taken / "mara.png").write_bytes(b"ours")
    src = _source(tmp_path)
    plan = _plan(target, src)
    added = pa.apply(plan)
    pa.discard(plan.scratch)
    mara = next(c for c in target.characters if c.name == "Mara Voss")
    assert Path(mara.image_path) == taken / "mara 2.png"
    assert (taken / "mara 2.png").read_bytes() == b"\x89PNG invented picture"
    assert (taken / "mara.png").read_bytes() == b"ours"
    ned = next(c for c in target.characters if c.name == "Ned Ash")
    assert ned.image_path is None and added.world.missing_pictures == ["Ned Ash"]
    assert "Pictures not found, left out: Ned Ash" in paw.summary(added)
    assert pa.undo(target, added)[0]
    assert not (taken / "mara 2.png").exists() and (taken / "mara.png").exists()


# ── A person's private fields ──────────────────────────────────────────

def _true_target(tmp_path):
    folder = tmp_path / "target"
    folder.mkdir()
    p = WriterProject(name="The Inquiry", manuscript=Manuscript(title="The Inquiry"))
    p.project_path = str(folder / "The Inquiry.writerproj")
    pk.set_kind(p, "journalism")
    p.save_project(p.project_path)
    pk.set_kind(p, "journalism")
    return WriterProject.load_project(p.project_path)


def test_a_persons_private_fields_come_with_them_and_never_reach_a_model(tmp_path):
    from src.ai import canon_index, project_lookup
    from src.export.llm_context_exporter import LLMContextExporter
    from src.data import people_timeline as pt, right_of_reply as ror
    target = _true_target(tmp_path)
    plan = _plan(target, _source(tmp_path, kind="journalism"))
    assert not paw.secret_stays(plan)
    pa.apply(plan)
    pa.discard(plan.scratch)
    mara = next(c for c in target.characters if c.name == "Mara Voss")
    assert mara.secret == "she sold the ferry"                       # the writer's own data
    person = pt.person(target, mara.id)
    assert person["role"] == "Ferry keeper" and person["say_as"] == "MAH-ra"
    assert person["source"] == ""                                   # the sources list stays behind
    assert ror.requests(target, mara.id)[0]["how"] == "phone"
    pk.set_current(target)
    assert "sold" not in canon_index.format_character_profile(mara, project=target)
    assert "sold" not in canon_index.format_character_profile(mara)
    assert "sold" not in project_lookup._format_character(mara)
    md = "\n".join(LLMContextExporter._export_characters(target.characters, real=True))
    assert "Mara Voss" in md and "sold" not in md and "phone" not in md
    assert LLMContextExporter._real_people(target)


def test_a_real_persons_secret_stays_behind_in_a_project_that_is_not_a_true_story(tmp_path):
    _path, target = _target(tmp_path, "novel_plain")
    plan = _plan(target, _source(tmp_path, kind="podcast"))
    pk.set_true_story(plan.source, True)                            # the other's people are real
    plan.world.real_source = True
    assert paw.secret_stays(plan)
    added = pa.apply(plan)
    pa.discard(plan.scratch)
    mara = next(c for c in target.characters if c.name == "Mara Voss")
    assert mara.secret == "" and added.world.secrets_left == ["Mara Voss"]


# ── The timeline ───────────────────────────────────────────────────────

def test_timeline_events_added_are_connected_to_the_new_subprojects(tmp_path):
    _path, target = _target(tmp_path)
    plan = _plan(target, _source(tmp_path))
    added = pa.apply(plan)
    pa.discard(plan.scratch)
    from src.data import timeline_links as tl
    from src.models import subproject_plots as plots
    sid = added.scopes[0]
    flood = next(h for h in target.worldbuilding.historical_events if h.name == "The Flood")
    treaty = next(h for h in target.worldbuilding.historical_events if h.name == "The Treaty")
    stored = subproject_store.load(target)["timeline"]
    event = plots.plot_of(target, sid).freytag_pyramid.events[0]
    assert stored[flood.id] == [{"scope": sid, "event": event.id}]  # its own, brought across
    assert stored[treaty.id] == [{"scope": sid}]                   # none of its own: the new one
    assert sid in [c.scope for c in tl.of_event(target, treaty.id)]
    assert pa.undo(target, added)[0]
    assert "timeline" not in subproject_store.load(target)


# ── Undo ───────────────────────────────────────────────────────────────

def test_undo_takes_out_what_was_added_and_empties_what_was_filled(tmp_path):
    path, target = _target(tmp_path)
    before = _world(target)
    kind_before = runtime.load(target)
    plan = _plan(target, _source(tmp_path))
    _entry(plan, "characters", "walt ober").choice = paw.FILL
    added = pa.apply(plan)
    pa.discard(plan.scratch)
    assert _world(target) != before
    done, said = pa.undo(target, added)
    assert done and "Kept" not in said
    assert _world(target) == before
    assert runtime.load(target).get("people") == kind_before.get("people")
    again = WriterProject.load_project(str(path))
    assert _world(again) == before


def test_undo_keeps_a_filled_field_the_writer_changed_and_an_edited_entry_and_says_so(tmp_path):
    _path, target = _target(tmp_path)
    plan = _plan(target, _source(tmp_path, kind="journalism"))
    _entry(plan, "characters", "walt ober").choice = paw.FILL
    added = pa.apply(plan)
    pa.discard(plan.scratch)
    walt = target.characters[0]
    walt.motivations = "the river's money, and more"                # edited after the fill
    mara = next(c for c in target.characters if c.name == "Mara Voss")
    mara.notes = "Mine now."
    done, said = pa.undo(target, added)
    assert done
    assert "Walt Ober: motivations" in said and "Mara Voss" in said
    assert walt is not target.characters[0]
    assert target.characters[0].motivations == "the river's money, and more"
    assert target.characters[0].personality_traits == []             # unchanged: emptied again
    kept = next(c for c in target.characters if c.name == "Mara Voss")
    assert kept.notes == "Mine now."
    assert "Ned Ash" not in [c.name for c in target.characters]
    from src.data import people_timeline as pt
    assert pt.person(target, kept.id)["role"] == "Ferry keeper"     # kept with the person


# ── Nothing else is changed ────────────────────────────────────────────

def test_the_other_projects_folder_is_byte_for_byte_the_same_throughout(tmp_path):
    _path, target = _target(tmp_path)
    src = _source(tmp_path)
    before = _snapshot(src.parent)
    plan = _plan(target, src)
    for e in plan.world.clashes():
        e.choice = paw.FILL
    assert _snapshot(src.parent) == before
    added = pa.apply(plan)
    pa.discard(plan.scratch)
    assert _snapshot(src.parent) == before
    assert pa.undo(target, added)[0]
    assert _snapshot(src.parent) == before


def test_every_choice_at_keep_mine_and_nothing_ticked_changes_nothing_of_the_projects(tmp_path):
    _path, target = _target(tmp_path)
    target.worldbuilding.mythology = "Ours."
    target.save_project(target.project_path)
    before = _world(target)
    plan = _plan(target, _source(tmp_path))
    for e in plan.world.entries:
        if not e.clash:
            e.keep = False
    plan.world.set_all(paw.MINE)
    added = pa.apply(plan)
    pa.discard(plan.scratch)
    assert _world(target) == before
    assert not added.world.added and not added.world.fills
    assert "timeline" not in subproject_store.load(target)


def test_a_failed_add_puts_the_people_and_world_back(tmp_path, monkeypatch):
    path, target = _target(tmp_path)
    before = _world(target)
    folder = _snapshot(path.parent)
    plan = _plan(target, _source(tmp_path))
    real = paw._timeline

    def broken(*a, **kw):
        real(*a, **kw)
        raise OSError("the disk is full")
    monkeypatch.setattr(paw, "_timeline", broken)
    with pytest.raises(pa.AddFailed):
        pa.apply(plan)
    pa.discard(plan.scratch)
    assert _world(target) == before
    assert _snapshot(path.parent) == folder


def test_gathering_the_world_screen_keeps_the_older_text():
    gathered = WorldBuilding(factions=[Faction(id="a", name="A", faction_type="nation")])
    current = WorldBuilding(mythology="Old.", custom_sections={"X": "y"},
                            history_elements={"a": "b"})
    out = paw.keep_unshown(gathered, current)
    assert out.mythology == "Old." and out.custom_sections == {"X": "y"}
    assert out.history_elements == {"a": "b"} and out.factions[0].name == "A"


def test_a_project_from_before_opens_and_saves_unchanged_after_an_offer(tmp_path):
    path, target = _target(tmp_path, "novel_plain")
    raw = path.read_bytes()
    plan = _plan(target, _source(tmp_path))
    pa.discard(plan.scratch)
    target.save_project(str(path))
    again = WriterProject.load_project(str(path))
    again.save_project(str(path))
    assert json.loads(path.read_bytes())["characters"] == json.loads(raw)["characters"]
    assert json.loads(path.read_bytes())["worldbuilding"] == json.loads(raw)["worldbuilding"]


# ── On screen ──────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _big_source(tmp_path):
    src = _source(tmp_path, picture=False)
    raw = json.loads(src.read_text())
    for i in range(60):
        raw["worldbuilding"]["myths"].append({"id": f"my{i}", "name": f"Myth {i}",
                                              "myth_type": "legend", "description": "A tale."})
    src.write_text(json.dumps(raw))
    return src


def test_the_people_and_world_page_fits_scrolls_and_sets_all(app, monkeypatch, tmp_path):
    from PyQt6.QtWidgets import QApplication
    from src.ui import project_add_ui as ui, theme
    _path, target = _target(tmp_path)
    src = _big_source(tmp_path)
    for nocturne in (False, True):
        monkeypatch.setattr(theme, "is_nocturne", lambda n=nocturne: n)
        for scale in (1.0, 1.5):
            plan = _plan(target, src)
            dlg = ui.PreviewDialog(None, plan)
            dlg.resize(min(dlg.width(), int(1024 / scale)), min(dlg.height(), int(600 / scale)))
            dlg.show()
            QApplication.processEvents()
            assert dlg.add_btn.text() == "Next" and not dlg.back_btn.isVisible()
            texts = " ".join(w.text() for w in dlg.findChildren(type(dlg.about)))
            assert pa.PEOPLE_AND_WORLD in texts
            dlg.add_btn.click()
            QApplication.processEvents()
            assert dlg.page() == 1 and dlg.result() == 0                # not accepted yet
            assert dlg.add_btn.text() == "Add" and dlg.back_btn.isVisible()
            assert dlg.width() <= int(1024 / scale) and dlg.height() <= int(600 / scale)
            assert dlg.add_btn.geometry().bottom() <= dlg.height()
            assert dlg.area.verticalScrollBar().maximum() > 0           # sixty and more scroll
            page = dlg.world_page
            assert page.all_box is not None
            page.all_box.setCurrentIndex(page.all_box.findData(paw.FILL))
            page._set_all()
            walt = _entry(plan, "characters", "walt ober")
            assert walt.choice == paw.FILL
            i = plan.world.entries.index(walt)
            assert page.fill_labels[i].text().startswith("Would fill: ")
            page.boxes[i].setCurrentIndex(page.boxes[i].findData(paw.BOTH))
            assert walt.choice == paw.BOTH and not page.fill_labels[i].isVisible()
            page.ticks[i].setChecked(False)
            assert not walt.keep and not page.boxes[i].isEnabled()
            dlg.back_btn.click()
            assert dlg.page() == 0 and dlg.add_btn.text() == "Next"
            dlg.close()
            dlg.deleteLater()
            pa.discard(plan.scratch)


def test_a_project_with_no_people_or_world_has_one_page(app, tmp_path):
    from src.ui import project_add_ui as ui
    _path, target = _target(tmp_path)
    dest = tmp_path / "plain"
    shutil.copytree(BEFORE / "novel_plain", dest)
    plan = _plan(target, next(dest.glob("*.writerproj")))
    dlg = ui.PreviewDialog(None, plan)
    assert dlg.world_page is None and dlg.add_btn.text() == "Add"
    assert dlg.people_line.text() == pa.PEOPLE_AND_WORLD_NONE
    dlg.deleteLater()
    pa.discard(plan.scratch)


@pytest.fixture
def main_window(app, monkeypatch):
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QMessageBox, QToolTip
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: QMessageBox.StandardButton.No))
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    look = (app.styleSheet(), app.font(), app.palette(), QToolTip.palette())
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    app.processEvents()
    yield win
    sg.bring_all_back(win)
    try:
        win._autosave_timer.stop()
    except Exception:
        pass
    from src.ui import background
    background.wait_all(10000)
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(look[0])
    app.setFont(look[1])
    app.setPalette(look[2])
    QToolTip.setPalette(look[3])


def test_in_the_window_the_screens_show_what_was_added_and_undo_takes_it_away(
        app, main_window, tmp_path, monkeypatch):
    from src.ui import project_add_ui as ui
    path, _t = _target(tmp_path)
    win = main_window
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    app.processEvents()
    p = win.current_project
    # an unsaved edit on World is kept through the add
    win.worldbuilding_widget.factions_widget.load_factions(
        [Faction(id="mine", name="Harbour Watch", faction_type="guild")])
    monkeypatch.setattr(ui, "run_dialog", lambda dlg: True)
    added = ui.start(win.manuscript_editor, str(_source(tmp_path)))
    app.processEvents()
    assert added is not None and added.world is not None
    names = [win.characters_widget.character_list.item(i).text()
             for i in range(win.characters_widget.character_list.count())]
    assert "Mara Voss" in names and "Ned Ash" in names
    factions = [f.name for f in win.worldbuilding_widget.get_data().factions]
    assert "Harbour Watch" in factions and "Tide League" in factions
    assert "with 2 characters and" in win.statusBar().currentMessage()
    assert ui.run_undo(win.manuscript_editor)
    app.processEvents()
    names = [win.characters_widget.character_list.item(i).text()
             for i in range(win.characters_widget.character_list.count())]
    assert "Mara Voss" not in names and "Walt Ober" in names
    factions = [f.name for f in win.worldbuilding_widget.get_data().factions]
    assert factions == ["Harbour Watch"]

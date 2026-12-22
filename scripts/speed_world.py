"""An invented project with a big world, for ``measure_speed.py`` (SP.12).

The larger of the writer's projects is not long: five short chapters, one draft
of 45, and a great deal around them. ``fill`` gives an invented project those
amounts and nothing of the project itself: how many of each thing, how many
letters in each field, all in the sentences of ``speed_samples``. Its project
file is about 2.2 MB: worldbuilding 0.6, the draft 0.95, the Studio 0.27, the
characters 0.2, the plot 0.08.
"""

from __future__ import annotations

import random
import struct
import zlib
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Tuple, get_args

# How many, the letters in each field, and what is inside: {field: (how many, letters)}.
Size = Tuple[int, Dict[str, int], Dict[str, Tuple[int, Dict[str, int]]]]
WORLD: Dict[str, Size] = {
    "factions": (16, dict(description=760, notes=3800, leader=70, capital=25, founded_date=110,
                          government_type=200), {}),
    "myths": (12, dict(description=480, full_text=790, moral_lesson=120, time_period=10), {}),
    "places": (25, dict(description=800, notes=350, cultural_significance=210, atmosphere=140,
                        story_relevance=200), {}),
    "technologies": (39, dict(description=470, notes=470, story_relevance=300, limitations=290,
                              side_effects=170, development_date=60, cost_to_build=60), {}),
    "flora": (7, dict(description=110, habitat=150, story_relevance=280, notes=180), {}),
    "fauna": (5, dict(description=250, notes=570, behavior=420, appearance=110, habitat=100,
                      story_relevance=290, social_structure=85), {}),
    "star_systems": (2, dict(description=200, notes=150, key_facts=100),
                     {"stars": (1, dict(description=200)), "planets": (2, dict(description=600))}),
    "cultures": (10, dict(description=830, notes=1490, social_structure=260, coming_of_age=110),
                 {"traditions": (6, dict(description=250, origin=120, significance=150)),
                  "cuisines": (1, dict(description=100))}),
    "armies": (7, dict(description=1600), {"branches": (4, dict(description=200))}),
    "economies": (5, dict(description=2400, currency=270), {"goods": (9, dict(description=120))}),
    "climate_presets": (3, dict(description=75, weather_patterns=85), {}),
    "maps": (1, dict(description=550, notes=360), {}),
    "historical_events": (28, dict(description=400, consequences=340, location=25), {}),
    "hierarchies": (6, dict(description=410), {"nodes": (12, dict(description=180))}),
    "political_systems": (6, dict(description=1430, constitution=330, system_type=150),
                          {"branches": (8, dict(description=250))}),
    "government_systems": (4, dict(description=1070, structure=430, citizenship=350,
                                   leadership_selection=310, seat_of_power=90),
                           {"agencies": (6, dict(description=150, purpose=70))}),
    "justice_systems": (6, dict(description=880, legal_code=260, enforcement=110),
                        {"laws": (6, dict(description=120, penalty=40)),
                         "courts": (4, dict(description=100, jurisdiction=40))}),
    "service_systems": (10, dict(description=820, infrastructure=210, accessibility=170),
                        {"services": (7, dict(description=170, coverage=40))}),
}
PERSON = dict(notes=670, backstory=390, personality=260, character_arc=180, motivations=150,
              physical_description=140, speaking_style=130, want=80, need=80, secret=90,
              moral_code=90, worldview=90, fears=70)
PEOPLE, EVENTS, CHAPTERS, CHAPTER_WORDS = 50, 44, 5, 1800
DRAFT_CHAPTERS, DRAFT_WORDS = 45, 1650
SCENES, SLIDES, PICTURED = 12, 20, 11


def fill(project: Any, rng: random.Random) -> None:
    """Make ``project`` (the Novel sample) one of that shape, in place."""
    from speed_samples import _events, names, ordinary_text, sentence
    from src.models.project import Chapter, Character, ManuscriptDraft
    cast = names(PEOPLE)

    def words(letters: int) -> str:
        said = sentence(cast, rng)
        while len(said) < letters:
            said += " " + sentence(cast, rng)
        return said[:letters].rstrip() if letters >= 20 else said.split()[0].strip("“,.?!")

    def one(model: Any, key: str, n: int, letters: Dict[str, int], inside: Dict[str, Any]) -> Any:
        given: Dict[str, Any] = {}
        for name, field in model.model_fields.items():
            if name in letters:
                given[name] = words(letters[name])
            elif name in inside:
                many, each = inside[name]
                part = get_args(field.annotation)[0]
                given[name] = [one(part, f"{key}-{name}", i, each, {}) for i in range(1, many + 1)]
            elif name == "id":
                given[name] = f"{key}{n}"
            elif name == "name" or name == "title":
                given[name] = f"{words(24)} {n}"
            elif field.is_required():
                kind = field.annotation
                given[name] = (next(iter(kind)) if isinstance(kind, type) and issubclass(kind, Enum)
                               else f"{words(12)} {n}")
        return model(**given)

    world = project.worldbuilding
    for what, (many, letters, inside) in WORLD.items():
        model = get_args(type(world).model_fields[what].annotation)[0]
        setattr(world, what, [one(model, what, i, letters, inside) for i in range(1, many + 1)])
    factions = [f.id for f in world.factions]
    for what in WORLD:                              # each belongs to a faction there is
        for i, thing in enumerate(getattr(world, what)):
            if hasattr(thing, "faction_id"):
                thing.faction_id = factions[i % len(factions)]
    project.characters = [
        Character(id=f"p{i}", name=n, character_type="protagonist" if i == 1 else "minor",
                  social_network={m: words(60) for m in rng.sample(cast, 5) if m != n},
                  **{f: words(k) for f, k in PERSON.items()}) for i, n in enumerate(cast, 1)]

    pictures = Path(project.project_path).parent / "images"
    for person in project.characters[:PICTURED]:
        person.image_path = picture(pictures / f"{person.id}.png", rng, 1024)

    def chapters(tag: str, many: int, size: int) -> List[Any]:
        return [Chapter(id=f"{tag}{i}", number=i, title=f"Chapter {i}",
                        content=ordinary_text(size, cast, rng)) for i in range(1, many + 1)]
    project.manuscript.chapters = chapters("c", CHAPTERS, CHAPTER_WORDS)
    project.drafts = [ManuscriptDraft(id="d1", name="The long draft",
                                      chapters=chapters("d", DRAFT_CHAPTERS, DRAFT_WORDS))]
    for chapter in project.drafts[0].chapters:      # a draft is in the project file, its page too
        chapter.html_content = "".join(f"<p>{p}</p>" for p in chapter.content.split("\n\n"))
    plan = project.story_planning
    plan.freytag_pyramid.events = _events(EVENTS, project.characters, rng)
    for event in plan.freytag_pyramid.events:
        event.description = words(850)
    for what, many, letters in (("subplots", 10, 550), ("tensions", 12, 550), ("theme_details", 13, 550)):
        model = get_args(type(plan).model_fields[what].annotation)[0]
        setattr(plan, what, [one(model, what, i, dict(description=letters), {})
                             for i in range(1, many + 1)])
    _studio(project, rng, cast, words)
    summarised(project, words)


def summarised(project: Any, words: Any) -> None:
    """Its short summary is there and up to date, as in a project in use:
    opening it does not ask a model for one."""
    from src.ai.project_summarizer import ProjectSummarizer
    summary = project.ai_summary
    summary.plot_summary, summary.character_summary = words(1500), words(1500)
    summary.worldbuilding_summary = words(1800)
    summary.source_hash = ProjectSummarizer().compute_source_hash(project)


def picture(path: Path, rng: random.Random, wide: int = 1536, high: int = 1024) -> str:
    """A picture of about 2 MB, as a generated one is: noise over soft bands."""
    grain = [bytes(60 + (x * 40 // wide) + rng.randrange(8) for x in range(wide * 3))
             for _ in range(64)]
    rows = b"".join(b"\0" + grain[rng.randrange(64)] for _ in range(high))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"
                     + chunk(b"IHDR", struct.pack(">IIBBBBB", wide, high, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows, 1)) + chunk(b"IEND", b""))
    return str(path)


def _studio(project: Any, rng: random.Random, cast: List[str], words: Any) -> None:
    """Twelve scenes of four beats, each beat with a picture, and a deck of
    slides."""
    from src.video_studio import models as vm
    pictures = Path(project.project_path).parent / "images"
    studio = project.video_studio
    if studio is None:
        studio = project.video_studio = vm.VideoStudio()
    for s in range(SCENES):
        scene = vm.Scene(id=f"scene{s}", name=f"{words(20)} {s + 1}", description=words(290),
                         prompt=words(160), source_prose=words(1350), mode="slideshow",
                         chapter_id=f"c{s % CHAPTERS + 1}", character_details=words(620),
                         setting_details=words(600), grid_col=s % 6, grid_row=s // 6)
        for a in range(4):
            beat = vm.SceneAction(id=f"act{s}-{a}", name=words(24), description=words(240),
                                  order=a, scenery_details=words(230), prose_excerpt=words(270),
                                  character_details=words(840), setting_details=words(680),
                                  additional_instructions=words(170))
            beat.images = [vm.ActionImage(id=f"img{s}-{a}", prompt_at_generation=words(220),
                                          file_path=picture(pictures / f"scene{s}-{a}.png", rng),
                                          backend="sample")]
            beat.favorite_image_id = beat.images[0].id
            scene.actions.append(beat)
        studio.scenes.append(scene)
    deck = vm.SlideDeckProject(id="deck1", name="The first film", chapter_id="c1")
    deck.pages = [vm.SlidePage(id=f"page{i}", script_text=words(300)) for i in range(SLIDES)]
    deck.groups = [vm.SlideGroup(id=f"group{g}", name=words(20),
                                 page_ids=[f"page{i}" for i in range(g * 4, g * 4 + 4)])
                   for g in range(SLIDES // 4)]
    studio.slide_decks.append(deck)

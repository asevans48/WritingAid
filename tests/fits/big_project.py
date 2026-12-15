"""An invented, deliberately large project for the sweep (piece X.1).

EVERYTHING HERE IS INVENTED. No file of the writer's is read; the text is
made in code from short word lists with a fixed seed, so it builds the
same every time (:func:`build` twice gives the same project, byte for
byte, apart from the folder it is saved in).

What it holds (right_context.md, *The sweep*):

* three manuscripts of different kinds: the main one a Novel (30
  chapters, two of them 12,000 words), a Podcast subproject (6
  episodes, each ending on a promise for next time) and an Editorial
  series subproject (4 articles): forty chapters in all;
* thirty characters with full cards, three with other names ("Also
  called: …") and one with private notes;
* a world with every kind of element the project model has;
* sixty plot events, subplots, promises, tensions and themes;
* chapter plans with beats, story memory, a style sheet, a prose profile
  and the AI summary;
* a chat of sixty turns, a critique report, chapter digests and a story
  so far (as text, for the builders that hand them to a task).

No Qt here.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

SEED = 1176                       #: the round this was built in, as a seed
INVENTED = "INVENTED TEXT for the sweep (tests/fits); not the writer's."
LONG_CHAPTERS = (7, 18)           #: the two 12,000-word chapters (by number)
LONG_WORDS = 12_000
CHAPTER_WORDS = 1_800
SCENE_WORDS = 1_500              #: a scene break about this often
PRIVATE = "reach Odile only through the harbour office, telephone 0161 555 0144"

FIRST = ["Mara", "Jonah", "Tamsin", "Owen", "Isolde", "Bram", "Corin", "Elspeth", "Fenwick",
         "Greer", "Hollis", "Ivo", "Juno", "Kester", "Linnet", "Morwen", "Nye", "Odile",
         "Piran", "Quill", "Rowan", "Sabine", "Tobin", "Ursa", "Vesna", "Wynn", "Xavi",
         "Yestin", "Zillah", "Alder"]
SURNAMES = ["Penhallow", "Trevail", "Kitto", "Rosewarne", "Annear", "Bolitho", "Carne",
            "Dunstan", "Eddy", "Faull", "Gilbert", "Hocking", "Jago", "Keast", "Lanyon"]
PLACES = ["Greywater", "the Saltmarsh", "Harrow Point", "the Lantern Stair", "Kestle Quay",
          "the Drowned Abbey", "Morrow Fell", "the Glass Market", "Tidewell", "Carrick Down",
          "the Weir House", "Fennick Light"]
NOUNS = ["lantern", "ledger", "oar", "letter", "key", "rope", "bell", "coat", "map", "knife",
         "jar", "boat", "gate", "window", "fire", "net", "chart", "compass", "shell", "lamp"]
VERBS = ["carried", "found", "hid", "mended", "watched", "dropped", "opened", "burned",
         "counted", "followed", "lost", "kept", "turned", "lifted", "closed", "traded"]
ADJS = ["grey", "salt-stained", "narrow", "cold", "quiet", "broken", "old", "heavy", "bright",
        "wet", "low", "small", "crooked", "pale", "dark", "patient"]
FEELINGS = ["afraid", "certain", "tired", "angry", "glad", "uneasy", "calm", "ashamed"]


def _sentence(r: random.Random, who: List[str], places: List[str]) -> str:
    a = r.choice(who)
    shape = r.randrange(7)
    if shape == 0:
        b = r.choice(who)
        return f'"{r.choice(["Where", "Why", "When"])} did you {r.choice(VERBS)[:-2]} the ' \
               f'{r.choice(NOUNS)}?" {b} asked {a}.'
    if shape == 1:
        return f"{a} {r.choice(VERBS)} the {r.choice(ADJS)} {r.choice(NOUNS)} at " \
               f"{r.choice(places)}."
    if shape == 2:
        return f"The {r.choice(NOUNS)} was {r.choice(ADJS)}, and {a} felt " \
               f"{r.choice(FEELINGS)} for the first time since the storm."
    if shape == 3:
        return f'"Not yet," said {a}. "Not until the {r.choice(NOUNS)} is ' \
               f'{r.choice(VERBS)}."'
    if shape == 4:
        return f"By evening the tide had {r.choice(VERBS)} the {r.choice(NOUNS)} along " \
               f"{r.choice(places)}, and nobody spoke of it."
    if shape == 5:
        return f"{a} remembered the {r.choice(ADJS)} {r.choice(NOUNS)} and the promise " \
               f"made at {r.choice(places)}."
    return f"Rain came in off the water while {a} {r.choice(VERBS)} the {r.choice(NOUNS)}."


def prose(r: random.Random, words: int, who: List[str], places: List[str],
          ending: str = "") -> str:
    """Invented prose of about ``words`` words, in paragraphs."""
    paras, para, n, scene = [], [], 0, 0
    while n < words:
        s = _sentence(r, who, places)
        para.append(s)
        n += len(s.split())
        scene += len(s.split())
        if len(para) >= r.randint(4, 7):
            paras.append(" ".join(para))
            para = []
            if scene >= SCENE_WORDS and n < words - 200:
                paras.append("* * *")              # a scene break
                scene = 0
    if para:
        paras.append(" ".join(para))
    if ending:
        paras.append(ending)
    return "\n\n".join(paras)


@dataclass
class Big:
    """The built project and the texts the builders hand to tasks."""
    project: Any
    folder: Path
    path: str
    novel: List[Any]                       #: the main manuscript's chapters
    podcast: Any                           #: the Podcast subproject
    series: Any                            #: the Editorial series subproject
    chat: List[Dict[str, str]] = field(default_factory=list)
    report: str = ""                       #: a critique report (its text)
    digests: Dict[str, str] = field(default_factory=dict)
    story_so_far: str = ""

    @property
    def long(self) -> Any:
        """The first 12,000-word chapter."""
        return next(c for c in self.novel if c.number == LONG_CHAPTERS[0])

    def chapter(self, number: int) -> Any:
        return next(c for c in self.novel if c.number == number)

    def passage(self, words: int = 220, number: int = 12) -> str:
        """A passage of about ``words`` words from a chapter, whole paragraphs."""
        out, n = [], 0
        for para in self.chapter(number).content.split("\n\n"):
            out.append(para)
            n += len(para.split())
            if n >= words:
                break
        return "\n\n".join(out)


def _characters(r: random.Random) -> List[Any]:
    from src.models.project import Character, LoveInterest
    out = []
    kinds = ["protagonist", "antagonist"] + ["major"] * 10 + ["minor"] * 18
    for i, first in enumerate(FIRST):
        name = f"{first} {SURNAMES[i % len(SURNAMES)]}"
        notes = f"{INVENTED}\nKeeps a {r.choice(ADJS)} {r.choice(NOUNS)} by the door."
        if i in (0, 4, 9):
            notes += f"\nAlso called: {first[:3]}, The {r.choice(['Pilot', 'Warden', 'Clerk'])}"
        if first == "Odile":
            notes += f"\nPrivate: {PRIVATE}."
        c = Character(
            id=f"ch{i:02d}", name=name, character_type=kinds[i],
            personality=f"{first} is {r.choice(ADJS)} and {r.choice(FEELINGS)}; " * 6,
            backstory=prose(r, 160, [first], PLACES),
            physical_description=f"Tall, {r.choice(ADJS)} hair, a scar from the "
                                 f"{r.choice(NOUNS)}. " * 3,
            notes=notes,
            personality_traits=r.sample(["brave", "stubborn", "kind", "secretive", "proud",
                                         "careful", "restless", "loyal"], 4),
            motivations=f"To keep {r.choice(PLACES)} safe from the sea. " * 3,
            fears=f"Losing the {r.choice(NOUNS)}; the dark water. " * 2,
            speaking_style=f"Short sentences, {r.choice(ADJS)} words, says 'aye'. " * 2,
            emotional_baseline=r.choice(FEELINGS),
            want=f"To find the {r.choice(NOUNS)} before the winter tide.",
            need="To trust the people who stayed.",
            lie_they_believe="That the harbour forgets nothing and forgives nothing.",
            ghost=f"The night the {r.choice(NOUNS)} burned at {r.choice(PLACES)}.",
            character_arc=r.choice(["positive change", "flat", "negative change"]),
            moral_code="Never leave a boat unmoored.", worldview="The sea keeps accounts.",
            secret=f"Took the {r.choice(NOUNS)} from the Weir House." if i % 3 == 0 else "",
            contradictions="Generous with strangers, mean with family.",
            defining_relationship=f"With {FIRST[(i + 1) % 30]}.",
            quirks=f"Counts {r.choice(NOUNS)}s under the breath.",
        )
        out.append(c)
    out[0].love_interests = [LoveInterest(character_id="ch01", description="old and quiet")]
    return out


def _world(r: random.Random) -> Any:
    from src.models import worldbuilding_objects as w
    from src.models.project import WorldBuilding

    def d(n=60):
        return prose(r, n, FIRST[:6], PLACES)

    wb = WorldBuilding(
        mythology=d(200), planets=d(80), climate=d(120), history=d(300), politics=d(200),
        military=d(120), economy=d(150), power_hierarchy=d(100),
        custom_sections={"Tides": d(150), "Lanterns": d(150)},
        mythology_elements={f"Old tale {i}": d(40) for i in range(3)},
        history_elements={f"Year of the {n}": d(40) for n in NOUNS[:3]},
    )
    wb.factions = [w.Faction(id=f"f{i}", name=f"The {n.title()} Guild", faction_type=list(w.FactionType)[i % len(w.FactionType)],
                             description=d(80), leader=FIRST[i])
                   for i, n in enumerate(NOUNS[:6])]
    wb.places = [w.Place(id=f"p{i}", name=p.replace("the ", "").title(),
                         place_type=list(w.PlaceType)[i % len(w.PlaceType)],
                         description=d(90), key_features=[d(10)])
                 for i, p in enumerate(PLACES)]
    wb.myths = [w.Myth(id=f"m{i}", name=f"The {n.title()} of the Deep", myth_type="origin",
                       description=d(70), full_text=d(250)) for i, n in enumerate(NOUNS[6:10])]
    wb.technologies = [w.Technology(id=f"t{i}", name=f"{a.title()} {n}",
                                    technology_type=list(w.TechnologyType)[i % 5],
                                    description=d(60))
                       for i, (a, n) in enumerate(zip(ADJS[:4], NOUNS[10:14]))]
    wb.flora = [w.Flora(id=f"fl{i}", name=f"{a.title()} sea-thrift",
                        flora_type=list(w.FloraType)[i % 5], description=d(40))
                for i, a in enumerate(ADJS[4:7])]
    wb.fauna = [w.Fauna(id=f"fa{i}", name=f"{a.title()} gull",
                        fauna_type=list(w.FaunaType)[i % 5], description=d(40))
                for i, a in enumerate(ADJS[7:10])]
    wb.stars = [w.Star(id="s0", name="The Lamp", description=d(30))]
    wb.star_systems = [w.StarSystem(id="ss0", name="Lamp System", key_facts=d(15))]
    wb.climate_presets = [w.ClimatePreset(id="cl0", name="Wet coast", description=d(40))]
    wb.cultures = [w.Culture(id=f"cu{i}", name=f"{p.replace('the ', '').title()} folk",
                             description=d(80),
                             rituals=[w.Ritual(id=f"ri{i}", name="Lantern night",
                                               description=d(30))])
                   for i, p in enumerate(PLACES[:3])]
    wb.armies = [w.Army(id="a0", name="The Quay Watch", faction_id="f0", description=d(50))]
    wb.economies = [w.Economy(id="e0", name="Salt trade", faction_id="f1",
                              economy_type=list(w.EconomyType)[0], description=d(50))]
    wb.historical_events = [w.HistoricalEvent(id=f"h{i}", name=f"The {n.title()} Flood",
                                              date=f"Year {300 + i * 7}", description=d(60))
                            for i, n in enumerate(NOUNS[14:20])]
    wb.hierarchies = [w.PowerHierarchy(id="ph0", name="The Harbour Chain",
                                       hierarchy_type="political", root_node_id="n0",
                                       nodes=[w.HierarchyNode(id="n0", title="Harbourmaster",
                                                              held_by="Bram Bolitho")],
                                       description=d(40))]
    wb.political_systems = [w.PoliticalSystem(id="Greywater Council", description=d(50))]
    wb.government_systems = [w.GovernmentSystem(id="The Quay Offices", description=d(50))]
    wb.justice_systems = [w.JusticeSystem(id="Tide Law", description=d(50),
                                          laws=[w.Law(id="l0", name="The mooring law",
                                                      description=d(20))])]
    wb.service_systems = [w.ServiceSystem(id="Lantern Service", description=d(40))]
    wb.magic_systems = [w.MagicSystem(id="mg0", name="Tide-reading", description=d(80),
                                      rules=d(15), limitations=d(15))]
    wb.custom_encyclopedia = [{"name": "Kestle knot", "description": d(40)}]
    return wb


def _planning(r: random.Random, characters: List[Any]) -> Any:
    from src.models.project import (CharacterTension, FreytagPyramid, PlotEvent,
                                    StoryPlanning, StoryPromise, Subplot, Theme)
    stages = ["exposition", "rising_action", "climax", "falling_action", "resolution"]
    names = [c.name for c in characters]
    events = [PlotEvent(id=f"e{i:02d}", title=f"{r.choice(names).split()[0]} "
                                                f"{r.choice(VERBS)} the {r.choice(NOUNS)}",
                        description=prose(r, 45, FIRST[:8], PLACES),
                        outcome=f"The {r.choice(NOUNS)} is {r.choice(VERBS)}.",
                        stage=stages[min(4, i // 12)], act=1 + i // 20,
                        intensity=20 + (i * 7) % 80, sort_order=i,
                        related_characters=r.sample(names, 2))
              for i in range(60)]
    return StoryPlanning(
        freytag_pyramid=FreytagPyramid(exposition=prose(r, 60, FIRST[:3], PLACES),
                                       climax=prose(r, 60, FIRST[:3], PLACES), events=events),
        main_plot=prose(r, 300, FIRST[:6], PLACES),
        subplots=[Subplot(id=f"sp{i}", title=f"The {n} subplot",
                          description=prose(r, 60, FIRST[:6], PLACES),
                          events=events[i * 3:i * 3 + 3]) for i, n in enumerate(NOUNS[:5])],
        themes=["What the sea keeps", "Debts between families"],
        promises=[StoryPromise(id=f"pr{i}", promise_type=t, title=f"Promise {i}: the "
                               f"{r.choice(NOUNS)} will matter",
                               description=prose(r, 30, FIRST[:4], PLACES))
                  for i, t in enumerate(["plot", "tone", "genre", "character"] * 2)],
        tensions=[CharacterTension(id=f"tn{i}", title=f"{FIRST[i]} against {FIRST[i + 1]}",
                                   description=prose(r, 40, FIRST[:4], PLACES),
                                   characters_involved=[names[i], names[i + 1]])
                  for i in range(5)],
        theme_details=[Theme(id="th0", title="What the sea keeps",
                             statement="Nothing lost at sea is lost for good.",
                             motifs=["lanterns", "salt", "ledgers"])],
    )


def _plan(r: random.Random, ch: Any, names: List[str]) -> None:
    from src.models.project import NoteEntry, NoteSubject, StoryEvent
    pl = ch.planning
    pl.description = prose(r, 60, names[:4], PLACES)
    pl.pov_character = names[ch.number % 3]
    pl.characters_featured = r.sample(names, 4)
    pl.locations = r.sample(PLACES, 2)
    pl.timeline_position = f"Week {ch.number}"
    pl.tone, pl.voice, pl.pacing = "tense, salt-grey", "close third", "slow build"
    pl.scene_list = [f"Scene {i}: {r.choice(names)} at {r.choice(PLACES)}" for i in range(4)]
    pl.events = [StoryEvent(id=f"{ch.id}b{i}", text=f"{r.choice(names)} {r.choice(VERBS)} "
                                                     f"the {r.choice(NOUNS)}",
                            description=prose(r, 35, names[:4], PLACES), order=i,
                            stage=["rising", "rising", "climax", "falling"][i % 4])
                 for i in range(6)]
    pl.notes = [NoteSubject(name="General", entries=[NoteEntry(title="Note",
                                                               content=prose(r, 40, names[:3],
                                                                             PLACES))])]


def _subproject(p: Any, sid: str, name: str) -> Any:
    """A subproject with a fixed id (``create_subproject`` draws one at random)."""
    from src.models.project import Manuscript, Subproject
    sp = Subproject(id=sid, name=name, description=INVENTED)
    sp.manuscript = Manuscript(title=name, author="A. Sweep", folder_root=sp.chapters_root)
    p.subprojects.append(sp)
    return sp


def build(folder: Path, *, save: bool = True) -> Big:
    """Make the invented project in ``folder`` and return it (saved there
    when ``save``)."""
    from src.models.project import (Chapter, Manuscript, ProjectSummary, ProseProfile,
                                    StoryMemoryEntry, StyleRule, WriterProject)
    r = random.Random(SEED)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    characters = _characters(r)
    names = [c.name for c in characters]
    firsts = [n.split()[0] for n in names]
    p = WriterProject(name="The Lantern Coast", description=INVENTED,
                      manuscript=Manuscript(title="The Lantern Coast", author="A. Sweep"))
    p.characters = characters
    p.worldbuilding = _world(r)
    p.story_planning = _planning(r, characters)
    p.prose_profile = ProseProfile(tone="tense, salt-grey", style="plain, concrete",
                                   voice="close third person, past tense",
                                   genre="literary mystery", notes=INVENTED)
    p.story_memory = [StoryMemoryEntry(text=f"Decided: the {n} stays at the Weir House.",
                                       pinned=i < 2) for i, n in enumerate(NOUNS[:8])]
    p.style_sheet = [StyleRule(text="grey, not gray", kind="prefer", subject="gray",
                               replacement="grey")]
    p.ai_summary = ProjectSummary(plot_summary=prose(r, 400, firsts[:6], PLACES),
                                  character_summary=prose(r, 400, firsts, PLACES),
                                  worldbuilding_summary=prose(r, 400, firsts[:4], PLACES),
                                  themes_summary=prose(r, 150, firsts[:3], PLACES))
    novel = []
    for n in range(1, 31):
        words = LONG_WORDS if n in LONG_CHAPTERS else CHAPTER_WORDS
        ending = (f'"Next time," {firsts[n % 30]} said, "we open the {r.choice(NOUNS)} '
                  f'at {r.choice(PLACES)}."')
        ch = Chapter(id=f"n{n:02d}", number=n, title=f"The {r.choice(ADJS).title()} "
                                                     f"{r.choice(NOUNS).title()}",
                     content=prose(r, words, firsts[:12], PLACES, ending))
        _plan(r, ch, names)
        novel.append(ch)
    p.manuscript.chapters = novel
    podcast = _subproject(p, "quay", "Voices of the Quay")
    podcast.manuscript.chapters = [
        Chapter(id=f"pod{n}", number=n, title=f"Episode {n}: the {r.choice(NOUNS)}",
                content=prose(r, 1500, firsts[10:20], PLACES,
                              f"Next time on Voices of the Quay, we'll hear what "
                              f"{firsts[10 + n]} found under the {r.choice(NOUNS)}."))
        for n in range(1, 7)]
    series = _subproject(p, "notes", "Harbour Notes")
    series.manuscript.chapters = [
        Chapter(id=f"art{n}", number=n, title=f"Article {n}: the {r.choice(NOUNS)} trade",
                content=prose(r, 1400, firsts[20:30], PLACES))
        for n in range(1, 5)]
    p._normalize_manuscript_roots()
    path = str(folder / "The Lantern Coast.writerproj")
    p.project_path = path
    if save:
        p.save_project(path)
        from src.models import project_kind as pk
        pk.set_manuscript_kind(p, podcast.id, "podcast")
        pk.set_manuscript_kind(p, series.id, "editorial_series")
        pk.set_current(p)
    big = Big(p, folder, path, novel, podcast, series)
    for i in range(30):
        big.chat.append({"role": "user", "content": f"Question {i}: " + prose(
            r, 60, firsts[:5], PLACES)})
        big.chat.append({"role": "assistant", "content": f"Answer {i}: " + prose(
            r, 180, firsts[:5], PLACES)})
    big.report = ("PACING REPORT\n\n" + prose(r, 500, firsts[:6], PLACES) +
                  "\n\nNEXT REVISION PASS\n1. Cut the second harbour scene.\n2. Move the "
                  "ledger reveal earlier.\n3. Give Mara one line less.")
    big.digests = {c.id: prose(r, 120, firsts[:6], PLACES) for c in novel}
    big.story_so_far = prose(r, 900, firsts[:10], PLACES)
    return big

"""The made-up project every drafting piece tests on (A.12, 4 Dec).

Six chapters of public-domain prose by one author stand for the writer's
own chapters, so there is a real person's voice to measure; about 20,000
words by a second, clearly different author stand for "not the writer".
Chapter 7 is the one to be drafted; its real text is kept apart, to
compare drafts with.

* The writer: Robert Louis Stevenson, *Kidnapped* (1886), chapters 1–7
  (first person, past tense).
* Not the writer: Jane Austen, *Emma* (1815), chapters 1–6 (third
  person, past tense).

Both are from the Project Gutenberg downloads the app already keeps
(``~/.creativeos/corpus_downloads``), copied into ``benchmark/drafting/``
(see its README). Nothing here comes from the writer's projects.

:func:`build` makes the project in a folder and returns it. Faults are
switched on one at a time by keyword; each changes only what it says.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

ROOT = Path(__file__).resolve().parent.parent / "benchmark" / "drafting"
TITLES = [
    "I Set Off Upon My Journey to the House of Shaws",
    "I Come to My Journey's End",
    "I Make Acquaintance of My Uncle",
    "I Run a Great Danger in the House of Shaws",
    "I Go to the Queensferry",
    "What Befell at the Queensferry",
    "I Go to Sea in the Brig Covenant of Dysart",
]
FAULTS = ("dead_in_plan", "no_pov", "unknown_place", "repeated_beat", "private_term",
          "few_own_words", "stored_check", "drafted_5_6")
DEATH_LINE = ("Old Jennet Clouston died that same winter, and they buried her in the "
              "kirkyard at Cramond.")
PRIVATE = "ask Mrs Hamilton at the Leith shipping office, telephone 0131 555 0199"


def chapter_text(n: int) -> str:
    return (ROOT / f"writer_ch{n}.txt").read_text(encoding="utf-8").split("\n", 3)[-1].strip()


def other_writer() -> str:
    return (ROOT / "other_writer.txt").read_text(encoding="utf-8")


#: What chapter 7's payoff is, and two faulty ones, for the payoff pieces.
PAYOFFS: Dict[str, Dict[str, str]] = {
    "good": {"turns": "David goes from trusting his uncle's word to knowing he was sold to "
                      "the ship and is bound for slavery in the Carolinas",
             "moment": "Mr. Riach tells him the brig is bound for the Carolinas and what "
                       "becomes of boys sold there",
             "pays": "the uncle's plot set up at the Queensferry in chapter 6",
             "opens": "whether David can get free of the ship",
             "costs": "David's freedom and his hope of the inheritance"},
    "flat": {"turns": "David is on the ship", "moment": "David is on the ship",
             "pays": "", "opens": "", "costs": ""},
    "already_paid": {"turns": "David learns that his uncle meant him harm",
                     "moment": "the stair in the tower ends in the dark",
                     "pays": "chapter 4's tower", "opens": "", "costs": ""},
}


def _characters():
    from src.models.project import Character
    c = lambda i, name, kind, **kw: Character(id=i, name=name, character_type=kind, **kw)
    return [
        c("david", "David Balfour", "protagonist",
          personality="Earnest, proud, quick to take offence and quick to forgive.",
          want="To claim his place and inheritance at the House of Shaws.",
          need="To learn that a man's worth is not his name or his estate.",
          speaking_style="Plain Lowland Scots turned formal when he is on his dignity.",
          physical_description="Seventeen, sturdy, in his country clothes."),
        c("ebenezer", "Ebenezer Balfour", "antagonist",
          personality="A miser, frightened and cunning; lies easily.",
          want="To keep the estate and be rid of his nephew.",
          speaking_style="Whining, wheedling, Scots, sudden fits of temper."),
        c("campbell", "Mr. Campbell", "minor",
          personality="The kindly minister of Essendean.",
          speaking_style="Grave, scriptural, fatherly."),
        c("jennet", "Jennet Clouston", "minor",
          personality="A woman of Cramond with a grudge against the House of Shaws; she "
                      "cursed it."),
        c("hoseason", "Captain Elias Hoseason", "major",
          personality="Master of the brig Covenant; hard, sober, a good seaman, pious to "
                      "his mother and wicked at sea.",
          speaking_style="Short, civil on shore, curt at sea."),
        c("riach", "Mr. Riach", "minor",
          personality="Second officer of the Covenant; learned, kind when sober, "
                      "a drinker.",
          speaking_style="Educated, quick, ironical."),
        c("shuan", "Mr. Shuan", "minor",
          personality="First officer of the Covenant; a good seaman, a terror in drink."),
        c("ransome", "Ransome", "minor",
          personality="The ship's cabin boy, a child who boasts of wickedness he "
                      "does not understand."),
        c("rankeillor", "Mr. Rankeillor", "minor",
          personality="The lawyer of Queensferry, named by the minister."),
    ]


def _places():
    from src.models.worldbuilding_objects import Place, PlaceType
    p = lambda i, name, kind, desc: Place(id=i, name=name, place_type=kind, description=desc)
    return [
        p("essendean", "Essendean", PlaceType.VILLAGE, "David's home parish in the Forest."),
        p("shaws", "House of Shaws", PlaceType.CASTLE,
          "An unfinished great house near Cramond; one wing roofed, the tower stair open "
          "to the dark."),
        p("cramond", "Cramond", PlaceType.VILLAGE, "A village near Edinburgh."),
        p("queensferry", "Queensferry", PlaceType.TOWN, "A town on the Forth."),
        p("hawes", "Hawes Inn", PlaceType.SETTLEMENT, "The inn at the Queensferry pier."),
        p("covenant", "The brig Covenant", PlaceType.SETTLEMENT,
          "A brig of Dysart, Captain Hoseason, trading to the Carolinas."),
    ]


def _plan_chapter(ch):
    from src.models.project import StoryEvent
    pl = ch.planning
    pl.description = ("David wakes in the hold of the Covenant, learns from Mr. Riach where "
                      "the brig is bound, and sees what life aboard is.")
    pl.pov_character = "David Balfour"
    pl.characters_featured = ["David Balfour", "Mr. Riach", "Captain Elias Hoseason", "Ransome"]
    pl.locations = ["The brig Covenant"]
    pl.timeline_position = "The night and days after the Queensferry"
    pl.events = [
        StoryEvent(id="b1", text="He wakes bound in the hold",
                   description="Dark, pain, the noise of the sea; he understands he is at sea.",
                   stage="rising", order=0),
        StoryEvent(id="b2", text="Mr. Riach tends him",
                   description="The second officer dresses his head and speaks kindly.",
                   stage="rising", order=1),
        StoryEvent(id="b3", text="Bound for the Carolinas",
                   description="Riach tells him the brig's course and the fate of boys sold "
                               "there.", stage="climax", order=2),
        StoryEvent(id="b4", text="Moved to the forecastle",
                   description="Riach makes the captain move him forward; he meets the crew "
                               "and Ransome.", stage="falling", order=3),
    ]


def build(folder: Path, *, name: str = "Shaws", **faults: bool) -> Any:
    """The project, saved in ``folder``; ``faults`` switch faults on."""
    unknown = set(faults) - set(FAULTS)
    if unknown:
        raise ValueError(f"no such fault: {sorted(unknown)}")
    from src.models.project import (Chapter, CharacterTension, Manuscript, PlotEvent,
                                     StoryEvent, StoryPromise, Subplot, WriterProject)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name=name, manuscript=Manuscript(title="Shaws"))
    p.characters = _characters()
    p.worldbuilding.places = _places()
    sp = p.story_planning
    sp.main_plot = ("An orphan goes to claim his place at his uncle's house, is cheated and "
                    "kidnapped to be sold abroad, and must win his way home to claim his "
                    "inheritance.")
    fp = sp.freytag_pyramid
    fp.exposition = "David leaves Essendean and finds the House of Shaws and his uncle."
    fp.rising_action = "The uncle tries to kill him, then has him kidnapped at the Queensferry."
    fp.events = [
        PlotEvent(id="pe1", title="David leaves Essendean", stage="exposition", sort_order=0),
        PlotEvent(id="pe2", title="The stair in the tower", stage="rising_action", sort_order=1),
        PlotEvent(id="pe3", title="Kidnapped at the Queensferry", stage="rising_action",
                  sort_order=2),
        PlotEvent(id="pe4", title="David claims the House of Shaws", stage="resolution",
                  sort_order=3, outcome="Ebenezer is made to pay David two-thirds of the "
                                         "income."),
    ]
    sp.subplots = [Subplot(id="sp1", title="Who was the elder brother?",
                           description="Whether David's father or Ebenezer was the elder, "
                                       "and so who owns the Shaws.",
                           related_characters=["David Balfour", "Ebenezer Balfour"])]
    sp.promises = [StoryPromise(id="pr1", promise_type="plot",
                                title="The truth about Alexander and Ebenezer",
                                description="Why the uncle fears David.")]
    sp.tensions = [CharacterTension(id="t1", title="David and his uncle",
                                    characters_involved=["David Balfour", "Ebenezer Balfour"],
                                    stakes="David's life and his inheritance",
                                    current_state="escalating")]
    sp.themes = ["Inheritance and worth", "Trust and its betrayal"]
    p.prose_profile.voice = "First person, past tense; a grown man telling his youth."
    p.prose_profile.tone = "Plain, vivid, grave with dry humour."
    from src.data import prose_extras
    prose_extras.set_rules(p.prose_profile, ["suddenly", "a wave of"])

    chapters = []
    for n in range(1, 7):
        text = chapter_text(n)
        if n == 5 and faults.get("dead_in_plan"):
            text = text + "\n\n" + DEATH_LINE
        if faults.get("few_own_words"):
            text = " ".join(text.split()[:170]) if n <= 6 else text
        ch = Chapter(id=f"ch{n}", number=n, title=TITLES[n - 1], content=text)
        ch.planning.pov_character = "David Balfour"
        ch.planning.description = f"Chapter {n}: {TITLES[n - 1]}."
        chapters.append(ch)
    chapters[5].planning.events = [
        StoryEvent(id="c6e1", text="Uncle Ebenezer takes David to the Queensferry",
                   description="They walk to the Hawes Inn.", completed=True),
        StoryEvent(id="c6e2", text="David is struck down and taken aboard",
                   description="On the pier, the skiff, the blow.", completed=True)]
    ch7 = Chapter(id="ch7", number=7, title=TITLES[6], content="")
    _plan_chapter(ch7)
    if faults.get("dead_in_plan"):
        ch7.planning.characters_featured.append("Jennet Clouston")
    if faults.get("no_pov"):
        ch7.planning.pov_character = ""
    if faults.get("unknown_place"):
        ch7.planning.locations.append("Port Glasgow Quay")
    if faults.get("repeated_beat"):
        ch7.planning.events.insert(0, StoryEvent(
            id="b0", text="Uncle Ebenezer takes David to the Queensferry",
            description="They walk to the Hawes Inn.", order=-1))
    chapters.append(ch7)
    p.manuscript.chapters = chapters
    path = folder / f"{name}.writerproj"
    p.save_project(str(path))
    p = WriterProject.load_project(str(path))       # a second save settles the file as the app keeps it
    p.save_project(str(path))
    p = WriterProject.load_project(str(path))

    if faults.get("private_term"):
        from src.data import sources_store
        sources_store.add(p, "Harbour records", "person", reach=PRIVATE,
                          notes="Shipping lists for 1751.", on_record=False)
    if faults.get("stored_check"):
        _stored_check(p)
    if faults.get("drafted_5_6"):
        _mark_drafted(p, ("ch5", "ch6"))
    return p


def real_chapter_7() -> str:
    return chapter_text(7)


def _stored_check(p: Any) -> None:
    """A stored book check of chapters 1–6: one major continuity finding
    (chapter 3), one dismissed finding (chapter 2), chapter 4 changed since."""
    from src.ai import readiness as rd
    from src.data import readiness_state as rs

    def result(name, items):
        return dict(rd.CheckResult(check=name, stage="story", status="problem" if items else "ready",
                                   count=len(items), items=items, judged=True).to_dict(),
                    key=f"{name}:judged", tier="model")
    for ch in p.manuscript.chapters[:6]:
        items = []
        if ch.id == "ch3":
            items = [rd.Item(start=0, end=40, text=ch.content[:40], kind="continuity",
                             key="continuity:ch3:age",
                             reason="David says he is seventeen here and eighteen in chapter 1.")]
        if ch.id == "ch2":
            items = [rd.Item(start=0, end=30, text=ch.content[:30], kind="continuity",
                             key="continuity:ch2:road",
                             reason="The road to Cramond runs east here and west in chapter 1.")]
        text = ch.content if ch.id != "ch4" else ch.content[:-200]
        rs.store_chapter(p, None, ch.id, {"text_hash": rd.text_hash(text), "judged": True,
                                          "results": {"continuity": result("continuity", items)}})
    rs.update(p, lambda d: d.setdefault("dismissed", {}).update(
        {"continuity:ch2:road": {"why": "The writer: the road bends."}}))


def _mark_drafted(p: Any, ids) -> None:
    """Chapters recorded as a model's writing (A.16's record), as if the
    chat had drafted them."""
    from src.data import drafted_text
    for ch in p.manuscript.chapters:
        if ch.id in ids:
            drafted_text.record(p, ch.id, ch.content, model="test", how="drafting")


def info() -> Dict[str, Any]:
    m = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    return m

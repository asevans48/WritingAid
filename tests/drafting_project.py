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
from typing import Any, Dict, List, Optional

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


def build(folder: Path, *, name: str = "Shaws", faulted: bool = False, **faults: bool) -> Any:
    """The project, saved in ``folder``; ``faults`` switch faults on.
    ``faulted`` (A.27) puts :func:`faulted_chapter` in chapter 5."""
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
        if n == 5 and faulted:
            text = faulted_chapter(text)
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


# ── A.27 (4 Dec): chapter 5 with faults planted, for the revision pieces ──
#
# Eight faults, one a paragraph, written by hand into Stevenson's chapter 5.
# Each entry: the paragraph's number (counted from 0, paragraphs split on
# blank lines), the kind, the faulted paragraph (the original is read from
# the chapter), and the critique note that names it, as a critique would
# write it (a quote of 25 words or fewer from the faulted paragraph, the
# problem, the fix). ``seam`` marks the two whose plain fix leaves a seam,
# with the sentence after the fault that a good revision must read on into.

PLANTED: List[Dict[str, Any]] = [
    {"paragraph": 1, "kind": "restates", "weight": "minor", "report": "pacing",
     "seam": True,
     "after": "But I was young and spirited, and like most lads that have been "
              "country-bred, I had a great opinion of my shrewdness.",
     "faulted": "I sat by the fire and thought about my position, for there was a great "
                "deal to think about, and I turned it over and over as I sat there "
                "considering it. But I was young and spirited, and like most lads that "
                "have been country-bred, I had a great opinion of my shrewdness. I had "
                "come to his door no better than a beggar and little more than a child; "
                "he had met me with treachery and violence; it would be a fine "
                "consummation to take the upper hand, and drive him like a herd of sheep.",
     "quote": "I sat by the fire and thought about my position, for there was a great "
              "deal to think about",
     "problem": "This opening says again what the paragraph before has just said (he sits "
                "by the fire to consider his position) and loses what he concluded.",
     "fix": "Open on what he now knows of his uncle, so the 'But' that follows has "
            "something to turn against."},
    {"paragraph": 3, "kind": "adverbs", "weight": "minor", "report": "style",
     "seam": False,
     "faulted": "Presently, all very swollen with conceit, I went quickly up-stairs and "
                "happily gave my prisoner his liberty. He very civilly gave me "
                "good-morning; and I gave the same to him, smiling broadly down upon him, "
                "from the very heights of my sufficiency. Soon we were quietly set to "
                "breakfast, exactly as it might have been the day before.",
     "quote": "I went quickly up-stairs and happily gave my prisoner his liberty",
     "problem": "The paragraph is thick with adverbs and 'very' (quickly, happily, very "
                "civilly, broadly, very heights, quietly, exactly).",
     "fix": "Cut the adverbs and the 'very's; the conceit is already in 'swollen with "
            "conceit'."},
    {"paragraph": 6, "kind": "summary", "weight": "major", "report": "pacing",
     "seam": True,
     "after": "“What cheer, mate?” says he, with a cracked voice.",
     "faulted": "Bidding my uncle sit where he was, I went to open it. It was a cabin-boy "
                "from a ship, Ransome by name, who was cold but cheerful, and who danced "
                "a little on the step and seemed both happy and sad at once.",
     "quote": "It was a cabin-boy from a ship, Ransome by name, who was cold but cheerful",
     "problem": "The boy's arrival is told in summary: we are told he is cheerful and sad "
                "instead of seeing him dance and shiver.",
     "fix": "Show the boy on the doorstep: what he wears, the hornpipe, the cold in his "
            "face. Keep him there for the line he speaks next."},
    {"paragraph": 12, "kind": "dialogue_tags", "weight": "minor", "report": "dialog",
     "seam": False,
     "faulted": "“Stay, brother!” he cried desperately. “Have you no fun about you?” he "
                "asked plaintively. “Or do you want to get me thrashed?” he added "
                "fearfully. “I’ve brought a letter from old Heasyoasy to Mr. Belflower,” "
                "he announced proudly, and he showed me a letter as he spoke. “And I say, "
                "mate,” he whispered hungrily, “I’m mortal hungry.”",
     "quote": "“Have you no fun about you?” he asked plaintively.",
     "problem": "Every line of the boy's speech is tagged, and every tag has an adverb "
                "telling how it was said.",
     "fix": "Let the lines run together with one tag; the words already show his mood."},
    {"paragraph": 23, "kind": "stock_phrase", "weight": "major", "report": "style",
     "seam": False,
     "faulted": "I stood awhile and thought, and suddenly a wave of dread washed over me. "
                "I was going to some place of shipping, which was doubtless populous, and "
                "where my uncle durst attempt no violence, and, indeed, even the society "
                "of the cabin-boy so far protected me. Once there, I believed I could "
                "force on the visit to the lawyer, even if my uncle were now insincere in "
                "proposing it; and, perhaps, in the bottom of my heart, I wished a nearer "
                "view of the sea and ships. You are to remember I had lived all my life in "
                "the inland hills, and just two days before had my first sight of the "
                "firth lying like a blue floor, and the sailed ships moving on the face of "
                "it, no bigger than toys. One thing with another, I made up my mind.",
     "quote": "and suddenly a wave of dread washed over me",
     "problem": "A stock phrase ('a wave of dread washed over me') and 'suddenly', both on "
                "the project's do-not-write list; and dread does not fit a lad who is "
                "reasoning himself into going.",
     "fix": "Cut the phrase; he stands and thinks, and the reasoning follows."},
    {"paragraph": 26, "kind": "tense", "weight": "major", "report": "voice",
     "seam": False,
     "faulted": "The wind, being in that cold quarter the north-west, blows nearly in our "
                "faces as we go. It is the month of June; the grass is all white with "
                "daisies, and the trees with blossom; but, to judge by our blue nails and "
                "aching wrists, the time might have been winter and the whiteness a "
                "December frost.",
     "quote": "blows nearly in our faces as we go. It is the month of June",
     "problem": "Two sentences slip into the present tense in a chapter told in the past.",
     "fix": "Put them back in the past: blew, went, was."},
    {"paragraph": 28, "kind": "repeated_word", "weight": "minor", "report": "style",
     "seam": False, "word": "great",
     "faulted": "I asked him of the brig (which he declared was a great ship, the finest "
                "that sailed) and of Captain Hoseason, a great man in whose praises he was "
                "equally loud. Heasyoasy (for so he still named the skipper) was a great "
                "man, by his account, that minded for nothing either in heaven or earth; "
                "one that, as people said, would “crack on all sail into the day of "
                "judgment;” rough, fierce, unscrupulous, and brutal; and all this my poor "
                "cabin-boy had taught himself to admire as something great and manly. He "
                "would only admit one flaw in his idol. “He ain’t no great seaman,” he "
                "admitted. “That’s Mr. Shuan that navigates the brig; he’s the finest "
                "seaman in the trade, only for drink; and I tell you I believe it! Why, "
                "look’ere;” and turning down his stocking he showed me a great, raw, red "
                "wound that made my blood run cold. “He done that--Mr. Shuan done it,” he "
                "said, with an air of pride.",
     "quote": "Captain Hoseason, a great man in whose praises he was equally loud",
     "problem": "'Great' is used six times in one paragraph.",
     "fix": "Keep one 'great' (the wound) and say the others another way or not at all."},
    {"paragraph": 31, "kind": "fact", "weight": "major", "report": "canon",
     "seam": False,
     "faulted": "I have never felt such pity for any one in this wide world as I felt for "
                "that half-witted creature, though I was but a lad of fourteen myself, and "
                "it began to come over me that the brig _Covenant_ (for all her pious "
                "name) was little better than a hell upon the seas.",
     "quote": "though I was but a lad of fourteen myself",
     "problem": "David is seventeen on his character page; here he is fourteen.",
     "fix": "Make his age agree with his page, or leave the age out."},
]


def _paragraphs(text: str) -> List[str]:
    import re
    return re.split(r"\n\s*\n", text)


def faulted_chapter(text: Optional[str] = None, which: Optional[List[str]] = None) -> str:
    """Chapter 5 with the planted faults (all, or the kinds in ``which``).
    Only the planted paragraphs differ; the blank lines between paragraphs
    are kept as they are."""
    import re
    text = chapter_text(5) if text is None else text
    parts = re.split(r"(\n\s*\n)", text)          # paragraphs and the gaps between them
    for f in PLANTED:
        if which is not None and f["kind"] not in which:
            continue
        parts[2 * f["paragraph"]] = f["faulted"]
    return "".join(parts)


def original_paragraph(fault: Dict[str, Any]) -> str:
    """The paragraph as Stevenson wrote it (line breaks as in the file)."""
    return _paragraphs(chapter_text(5))[fault["paragraph"]]


#: Two notes whose passage cannot be found as quoted, and one about the
#: chapter as a whole (A.27): what a real critique also holds.
OTHER_NOTES: List[Dict[str, Any]] = [
    {"kind": "misquoted", "weight": "minor", "report": "voice",
     "quote": "I saw myself in fancy smell out all his secrets one after the other",
     "problem": "The fancy runs on longer than the scene can carry.",
     "fix": "Trim the mirror of the warlock to a line."},
    {"kind": "not_there", "weight": "major", "report": "plot",
     "quote": "my uncle drew a pistol from his coat and laid it on the table",
     "problem": "The pistol is never used again.",
     "fix": "Either use it at the pier or cut it."},
    {"kind": "whole", "weight": "minor", "report": "pacing",
     "quote": "",
     "problem": "The middle drags: the walk to the Ferry and the boy's talk run long "
                "before the brig is seen.",
     "fix": "Tighten the walk; keep the boy's knife and his twenty-pounders."},
]


def _item(note: Dict[str, Any]) -> str:
    tag = "**[MAJOR]**" if note["weight"] == "major" else "**[MINOR]**"
    if not note.get("quote"):
        return f"{tag} {note['problem']} {note['fix']}"
    return (f"{tag}\n• Passage: \"{note['quote']}\"\n"
            f"• How to strengthen: {note['problem']} {note['fix']}")


def critique_report(faults: Optional[List[Dict[str, Any]]] = None,
                    title: str = TITLES[4]) -> Any:
    """A ``CritiqueReport`` for chapter 5 as the grader makes one: each
    report's ``narrative`` ends in a NEXT REVISION PASS of "[MAJOR] •
    Passage: … • How to strengthen: …" items, and its ``major_issues`` and
    ``minor_issues`` hold the same problems as plain strings (a quoted
    string in one where the note has a quote). Built from ``faults``
    (``PLANTED`` when not given) and ``OTHER_NOTES``."""
    from src.ai.chapter_analysis_agent import (ChapterReport, CritiqueReport, ReportSection,
                                               ReportType, resolve_genre_profile)
    notes = list(PLANTED if faults is None else faults) + OTHER_NOTES
    words = len(faulted_chapter().split())
    sections = []
    for kind in ("pacing", "voice", "plot", "dialog", "style", "canon"):
        mine = [n for n in notes if n["report"] == kind]
        if not mine:
            continue
        narrative = (f"The chapter's {kind} is mostly sound; a few passages need work.\n\n"
                     "6. NEXT REVISION PASS\n" + "\n".join(_item(n) for n in mine))
        plain = lambda n: (f"{n['problem']} (\"{n['quote']}\")" if n.get("quote")
                           else n["problem"])
        sections.append(ReportSection(
            report_type=ReportType(kind), chapter_title=title, chapter_index=4,
            summary=f"{len(mine)} passages to look at.", narrative=narrative,
            major_issues=[plain(n) for n in mine if n["weight"] == "major"],
            minor_issues=[plain(n) for n in mine if n["weight"] == "minor"],
            suggestions=[n["fix"] for n in mine],
            findings=[plain(n) for n in mine]))
    ch = ChapterReport(chapter_title=title, chapter_index=4, word_count=words,
                       sections=sections)
    return CritiqueReport(chapters=[ch], genre=resolve_genre_profile("literary"),
                          overall_summary="A strong chapter with a few faults to mend.",
                          has_llm=True)


# ── A.46 (5 Dec): forty requests about a piece of chapter 5 ──────────────
#
# Ten of each way the writer names a passage: a selection, a quote, a
# place, a description. Each holds the message, what is selected (``sel``)
# or where the cursor is (``at``) in the faulted chapter, and ``want``:
# words the passage meant must hold. A request is right when the finder is
# sure and its passage holds ``want``; asked when it offers places (right
# among them or not); wrong when it is sure of a passage without ``want``.

FINDING: List[Dict[str, Any]] = [
    # a selection
    {"id": "s1", "kind": "selection", "message": "tighten this", "sel": "a bitter\nwintry wind",
     "want": "a bitter\nwintry wind"},
    {"id": "s2", "kind": "selection", "message": "rephrase it",
     "sel": "I sat there nursing my knee", "want": "nursing my knee"},
    {"id": "s3", "kind": "selection", "message": "make this plainer",
     "sel": "swollen with conceit", "want": "swollen with conceit"},
    {"id": "s4", "kind": "selection", "message": "say it another way",
     "sel": "He murmured something about a jest", "want": "about a jest"},
    {"id": "s5", "kind": "selection", "message": "cut the adverbs here",
     "sel": "he cried desperately", "want": "cried desperately"},
    {"id": "s6", "kind": "selection", "message": "shorter, please",
     "sel": "fell-to greedily on the remains of breakfast", "want": "greedily"},
    {"id": "s7", "kind": "selection", "message": "rephrase this",
     "sel": "buckled an old rusty cutlass on", "want": "rusty cutlass"},
    {"id": "s8", "kind": "selection", "message": "is this working?",
     "sel": "great, raw, red wound", "want": "red wound"},
    {"id": "s9", "kind": "selection", "message": "tighten this",
     "sel": "the brig _Covenant_ (for all her pious name)", "want": "pious name"},
    {"id": "s10", "kind": "selection", "message": "make it sharper",
     "sel": "busking the _Covenant_ for sea", "want": "busking"},
    # a quote
    {"id": "q1", "kind": "quote", "message": "tighten “a bitter wintry wind out of the "
     "north-west”", "want": "north-west"},
    {"id": "q2", "kind": "quote", "message": "rephrase \"I sat there nursing my knee and "
     "smiling at the fire\"", "want": "nursing my knee"},
    {"id": "q3", "kind": "quote", "message": "fix ‘what   CHEER, mate?’", "want": "What cheer"},
    {"id": "q4", "kind": "quote", "message": "revise “he showed me a great case-knife”",
     "want": "case-knife"},
    {"id": "q5", "kind": "quote", "message": "make “the grass is all white with daisies” "
     "past tense", "want": "daisies"},
    {"id": "q6", "kind": "quote", "message": "cut “and suddenly a wave of dread washed over "
     "me”", "want": "wave of dread"},
    {"id": "q7", "kind": "quote", "message": "smooth out “He seemed to waken from a dream”",
     "want": "waken from a dream"},
    {"id": "q8", "kind": "quote", "message": "rework \"the neighbourhood of the inn looked "
     "pretty lonely\"", "want": "pretty lonely"},
    {"id": "q9", "kind": "quote", "message": "rephrase “He was a fine man, too”",
     "want": "fine man, too"},
    {"id": "q10", "kind": "quote", "message": "tighten “It was a cabin-boy from a ship, "
     "Ransome by name”", "want": "Ransome by name"},
    # a place
    {"id": "p1", "kind": "place", "message": "make this paragraph tighter",
     "at": "I stood awhile and thought", "want": "wave of dread"},
    {"id": "p2", "kind": "place", "message": "tighten paragraph 4", "want":
     "swollen with conceit"},
    {"id": "p3", "kind": "place", "message": "fix the first paragraph", "want":
     "Much rain fell"},
    {"id": "p4", "kind": "place", "message": "rework the ending", "want": "busking"},
    {"id": "p5", "kind": "place", "message": "look at the opening", "want": "Much rain fell"},
    {"id": "p6", "kind": "place", "message": "the last paragraph drags", "want": "busking"},
    {"id": "p7", "kind": "place", "message": "make the dialogue here sharper",
     "at": "Have you no fun about you", "want": "Have you no fun"},
    {"id": "p8", "kind": "place", "message": "paragraph 29 is slow", "want": "great ship"},
    {"id": "p9", "kind": "place", "message": "rephrase this", "at": "I have never felt such "
     "pity", "want": "half-witted"},
    {"id": "p10", "kind": "place", "message": "this paragraph is too long",
     "at": "I asked him what trade could be", "want": "what trade could be"},
    # a description
    {"id": "d1", "kind": "description", "message": "tighten where my uncle buckles on the "
     "rusty cutlass", "want": "rusty cutlass"},
    {"id": "d2", "kind": "description", "message": "rework the part where the cabin-boy sings "
     "at the door", "want": "shiny night"},
    {"id": "d3", "kind": "description", "message": "make the bit where he shows me the wound "
     "on his leg sharper", "want": "red wound"},
    {"id": "d4", "kind": "description", "message": "tighten where the boy shows me the "
     "case-knife he stole", "want": "case-knife"},
    {"id": "d5", "kind": "description", "message": "rework where we look down on the Ferry "
     "and the Hope from the top of the hill", "want": "top of the hill"},
    {"id": "d6", "kind": "description", "message": "sharpen where I tell my uncle nothing "
     "will bring me on board the Covenant", "want": "bring me on board"},
    {"id": "d7", "kind": "description", "message": "tighten where I set my prisoner at "
     "liberty before breakfast", "want": "prisoner his liberty"},
    {"id": "d8", "kind": "description", "message": "tighten the part where my uncle gives me "
     "the letter from Hoseason", "want": "Read that"},       # A.47: "letter" was in many
    {"id": "d9", "kind": "description", "message": "rework the part about the warlock of "
     "Essendean and his mirror", "want": "warlock of Essendean"},
    {"id": "d10", "kind": "description", "message": "make the paragraph where the skiff lies "
     "beside the pier with seamen sleeping plainer", "want": "skiff"},
]

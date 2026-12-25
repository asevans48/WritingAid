"""The invented projects ``measure_speed.py`` times the app on (piece SP.1).

``build(name, folder)`` saves one of ``SAMPLES`` in ``folder`` (never the
writer's) and returns its project file. Every build gives the same bytes: the
words come from a fixed seed, and the ids and stamps the app makes up as it
saves are replaced by fixed ones.

* **small**: the Novel sample of ``kind_samples`` with 3 chapters of 600
  words, 2 people and 2 events.
* **large**: 40 chapters of 5,000 words, 60 people, 80 events on the plot.
* **large_ordinary**: the same sizes in ordinary sentences (full stops,
  question marks, quotation marks, the people's names).
* **long_chapter**: one chapter of 20,000 words, in ordinary sentences.
* **hybrid**: ``kind_samples.build_hybrid`` (a novel, a podcast season and a
  video series), 600 words a chapter, each with a plot of its own.
* **big_world**: five chapters and a great deal around them: worldbuilding,
  people, a long draft, a Studio (``speed_world``, SP.12). It is the project
  changed to, over the large one; it has no other steps.

*small* and *large* are words drawn at random from a list, as the planning
session's were: nearly every paragraph is flagged, so the results file is at
its largest. *large_ordinary* is nearer to a real book.

Another size is one line in ``SAMPLES``.
"""

from __future__ import annotations

import contextlib
import os
import random
import re
import shutil
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, Iterator, List

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT), str(ROOT / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

SEED = 7
# chapters, words a chapter, people, events, the kind of text
SAMPLES: Dict[str, Dict[str, Any]] = {
    "small": dict(chapters=3, words=600, people=2, events=2, text="random"),
    "large": dict(chapters=40, words=5000, people=60, events=80, text="random"),
    "large_ordinary": dict(chapters=40, words=5000, people=60, events=80, text="ordinary"),
    "long_chapter": dict(chapters=1, words=20000, people=2, events=2, text="ordinary"),
    "hybrid": dict(chapters=3, words=600, people=2, events=2, text="ordinary"),
    "big_world": dict(chapters=5, words=1800, people=50, events=44, text="ordinary"),
}
HYBRID_EVENTS = 6               # on the podcast's and on the series' own plot
STAMP = "2026-12-18T09:00:00"

WORDS = """
harbour lantern river window winter morning evening shadow silver copper iron
timber garden orchard valley mountain bridge tower cellar kitchen letter paper
pencil mirror candle bottle basket blanket curtain ladder hammer anchor engine
barrel saddle wagon ferry market chapel station signal whistle thunder weather
feather pebble gravel meadow forest island shore current channel harvest supper
bread butter honey pepper ginger coffee kettle copperplate story answer question
reason promise secret rumour bargain journey stranger neighbour sister brother
captain doctor teacher farmer sailor keeper carpenter baker painter singer
quiet narrow heavy gentle bitter hollow crooked distant early empty frozen
golden hidden honest lonely modern patient polite ragged sudden tender weary
walked carried opened followed gathered listened mended noticed offered painted
pointed reached remembered returned settled turned wandered watched whispered
waited finished counted borrowed climbed crossed dragged emptied folded
the a and but or with without under over between beside beyond toward before
after because although while until when where he she they it we you his her
their its was were had could would might slowly quickly almost always never
often perhaps somewhere everything nothing again together alone there here
""".split()

FIRST = ("Mara Walt Ana Jonah Tobin Ines Clement Odile Rufus Petra Silas Nell Hugo Wren "
         "Amos Delia Felix Greta Harlan Iris").split()
LAST = ("Venn Ober Shaw Marlow Quill Tarrant Pike Lindqvist Doyle Ferrow Hask Brandt Corrie "
        "Vale Sorrel Nunn Abbot Teague Larkin Moss").split()
PLACES = ("the pier", "the chapel", "the ferry office", "the boathouse", "the school", "the mill",
          "the long field", "the station", "the bakery", "the harbour wall", "the old customs house",
          "the lighthouse", "the schoolyard", "the quarry road", "the hospital", "the post office",
          "the corner shop", "the reservoir", "the courthouse", "the allotments")
THINGS = ("ledger", "lantern", "key", "parcel", "photograph", "coat", "letter", "map", "radio",
          "suitcase", "kettle", "ticket", "notebook", "rope", "bicycle", "umbrella", "knife",
          "envelope", "torch", "blanket", "chart", "watch", "ring", "newspaper")
LOOKS = ("cracked", "heavy", "borrowed", "wet", "green", "folded", "rusted", "small", "dented",
         "unopened", "plain", "missing", "striped", "warm", "muddy", "spare")
TIMES = ("By noon", "That night", "A week later", "Before breakfast", "On the Thursday",
         "In the first hour", "After the funeral", "At half past six", "Toward evening",
         "The next morning", "In March", "When the tide turned", "Around two", "Since Sunday")
DID = ("locked the door", "counted the change", "put out the light", "read it twice",
       "said nothing for a while", "looked at the clock", "pulled off one glove",
       "wrote down the number", "walked to the window", "set the cups in a row",
       "kicked the snow from the step", "folded the sheet in four", "rang the office again",
       "sat on the bottom stair", "pushed the plate away", "began to laugh")
WEATHER = ("Rain came in off the water", "The wind had dropped", "Frost held on the north side",
           "The fog stayed until ten", "Heat lay over the yards", "Snow had closed the top road",
           "A thin sun came out", "The gutters were running")
SAID = ("I never signed for it", "Somebody moved the boat", "You could have asked me",
        "We had an agreement", "He was here on Friday", "It isn't what you think",
        "That was my father's", "They'll want to see the books", "I told the sergeant everything",
        "Nobody uses that gate", "She left before the others", "There were two of them",
        "The money was already gone", "Leave it where it is", "I can drive you as far as the bridge",
        "Your brother rang again")
ASKED = ("Who else has a key", "Did you see the driver", "What time did he leave",
         "Are you going to tell her", "Where did you find this", "How long has it been open",
         "Why would he lie about that", "Is that blood", "Do you still have the receipt",
         "When were you going to say")
# {a} and {b} are people, {p} a place, {t} a thing, {l} its look, {w} when,
# {d} and {e} something done, {s} something said, {q} something asked.
FRAMES = (
    "{a} {d}.", "{a} {d}, then {e}.", "{w} {a} walked out to {p} with the {l} {t}.",
    "{x}, and {a} {d}.", "{x}.", "{x} by the time {a} reached {p}.",
    "“{s},” said {a}.", "“{s},” {b} said. “{q}?”", "“{q}?”", "“{q}?” asked {a}.",
    "“{s}.”", "{a} held up the {t}. “{q}?”", "“{s}!” {a} shouted from {p}.",
    "The {t} was not at {p}.", "There was a {l} {t} on the table, and nobody claimed it.",
    "{b} had left the {t} at {p}, under a {l} {u}.", "{w} the two of them met at {p}.",
    "It took {a} an hour to get from {p} to {r}.", "{a} thought about the {t}.",
    "Had {b} taken the {t}, or had {a} only lost it?", "{b} {d} while {a} waited by the door.",
    "{w} somebody broke into {p}.", "Nothing at {p} had been touched except the {l} {t}.",
    "{a} did not believe a word of it.", "The road to {p} was shut, so {a} went round by {r}.",
    "{b} wanted the {t} back; {a} wanted an explanation.", "What {b} saw at {p} was a {l} {t}.",
    "{a} paid for the {t} in coins.", "From {p} you could see the roof of {r}.",
    "“{s},” {a} told {b}, and {d}.", "{w} {b} came back from {p} without the {t}.",
    "{a} had known {b} for eleven years.", "Was it {b} who kept the {t}?",
    "The clerk at {p} remembered a {l} {t} and a tall man.", "{b} nodded, and {d}.",
    "{w} {a} {d}; nobody at {p} noticed.", "“{s},” she said. {b} {d}.",
    "He carried the {t} as if it were hot.", "A {l} {u} stood beside the {t}.",
    "{a} slept badly and {d} before six.", "Two letters came for {b}. One was from {p}.",
    "“{q}?” {b} shook his head.", "Everyone at {p} had an opinion about {b}.",
    "{a} tried {p} first, then {r}, then gave up.", "She put the {t} in the drawer and {d}.",
)


def names(count: int) -> List[str]:
    """``count`` invented people, the two of the Novel sample's text first."""
    out = ["Mara Venn", "Walt Ober"]
    for i in range(len(LAST)):
        for j, first in enumerate(FIRST):
            name = f"{first} {LAST[(i + j) % len(LAST)]}"
            if name not in out:
                out.append(name)
    return out[:count]


def random_text(words: int, rng: random.Random) -> str:
    """Words drawn at random: full stops and commas, no question marks."""
    out, total = [], 0
    while total < words:
        sentences = []
        for _ in range(rng.randint(3, 8)):
            n = min(rng.randint(5, 22), max(1, words - total))
            picked = [rng.choice(WORDS) for _ in range(n)]
            if n > 12:
                picked[n // 2] += ","
            sentences.append(" ".join(picked).capitalize() + ".")
            total += n
            if total >= words:
                break
        out.append(" ".join(sentences))
    return "\n\n".join(out)


def sentence(people: List[str], rng: random.Random) -> str:
    """One ordinary sentence, its people now and then by their full names."""
    def person() -> str:
        name = rng.choice(people)
        return name if rng.random() < 0.15 else name.split()[0]
    place, other = rng.sample(PLACES, 2)
    thing, beside = rng.sample(THINGS, 2)
    did, then = rng.sample(DID, 2)
    said = rng.choice(FRAMES).format(
        a=person(), b=person(), p=place, r=other, t=thing, u=beside, l=rng.choice(LOOKS),
        w=rng.choice(TIMES), d=did, e=then, x=rng.choice(WEATHER), s=rng.choice(SAID),
        q=rng.choice(ASKED))
    return re.sub(r"\b([Aa]) (?=[aeiou])", r"\1n ", said)


def ordinary_text(words: int, people: List[str], rng: random.Random) -> str:
    """Invented sentences in paragraphs of one to seven."""
    cast = people if len(people) < 8 else rng.sample(people, 8)    # who is in this chapter
    out, total = [], 0
    while total < words:
        sentences = []
        for _ in range(rng.randint(1, 7)):
            s = sentence(cast, rng)
            sentences.append(s)
            total += len(s.split())
            if total >= words:
                break
        out.append(" ".join(sentences))
    return "\n\n".join(out)


def _events(count: int, people: List[Any], rng: random.Random, prefix: str = "e") -> List[Any]:
    from src.models.project import PlotEvent
    stages = ("exposition", "rising_action", "climax", "falling_action", "resolution")
    out = []
    for i in range(count):
        share = i / max(1, count)
        out.append(PlotEvent(
            id=f"{prefix}{i + 1}", title=f"{rng.choice(LOOKS).capitalize()} {rng.choice(THINGS)} "
                                         f"at {rng.choice(PLACES)}",
            description=sentence([p.name for p in people], rng),
            stage=stages[int(share * len(stages))], act=1 + int(share * 3),
            intensity=rng.randint(10, 95), sort_order=i,
            related_characters=[p.id for p in rng.sample(people, min(2, len(people)))]))
    return out


def _fill(project: Any, size: Dict[str, Any], rng: random.Random) -> None:
    from src.models.project import Chapter, Character
    cast = names(size["people"])
    project.characters = [
        Character(id=f"p{i}", name=n, character_type="protagonist" if i == 1 else "minor",
                  personality="guarded", speaking_style="clipped")
        for i, n in enumerate(cast, 1)]

    def text() -> str:
        return (random_text(size["words"], rng) if size["text"] == "random"
                else ordinary_text(size["words"], cast, rng))
    # In the folders of ``kind_samples``' short ones, which they replace: a new
    # chapter does not write in a folder that has files in it (LF.17).
    project.manuscript.chapters = [
        Chapter(id=f"c{i}", number=i, title=f"Chapter {i}", content=text(),
                folder_path=f"chapters/chapter_{i:03d}")
        for i in range(1, size["chapters"] + 1)]
    side = project.subprojects[0]
    side.manuscript.chapters = [
        Chapter(id="f1", number=1, title="Low Tide", content=text(),
                folder_path=f"{side.chapters_root}/chapter_001")]
    project.story_planning.freytag_pyramid.events = _events(size["events"], project.characters, rng)


def _fill_hybrid(project: Any, size: Dict[str, Any], rng: random.Random) -> None:
    from src.models import subproject_plots
    cast = [c.name for c in project.characters]
    for ch in project.manuscript.chapters:
        ch.content = ordinary_text(size["words"], cast, rng)
    for sub in project.subprojects:
        for ch in sub.manuscript.chapters:
            lines = ordinary_text(size["words"], cast, rng).split("\n\n")
            ch.content = "\n".join(("HOST: " if i % 2 else "NARRATOR: ") + line
                                   for i, line in enumerate(lines))
        plot = subproject_plots.give_own(project, sub.id)
        plot.freytag_pyramid.events = _events(HYBRID_EVENTS, project.characters, rng,
                                              prefix=f"{sub.name[:1].lower()}e")


@contextlib.contextmanager
def _fixed_ids() -> Iterator[None]:
    """Ids the app makes up while the sample is built, from the seed."""
    rng, real = random.Random(SEED), uuid.uuid4
    uuid.uuid4 = lambda: uuid.UUID(int=rng.getrandbits(128), version=4)
    try:
        yield
    finally:
        uuid.uuid4 = real


_WHEN = re.compile(r"\d{4}-\d\d-\d\d([T ])\d\d:\d\d(:\d\d(?:\.\d+)?)?")


def _tidy(folder: Path, chapters: int) -> None:
    """Take out what building left behind: the copies kept aside when
    ``kind_samples``' short text was replaced, and its unused chapters."""
    for path in folder.rglob("backup_*.md"):
        path.unlink()
    for path in (folder / "chapters").glob("chapter_*"):
        if int(path.name.rsplit("_", 1)[1]) > chapters:
            shutil.rmtree(path)


def _fix_stamps(folder: Path) -> None:
    """The time of the build, and the folder it was built in, wherever they
    were written, become fixed ones (opening a project sets its own path)."""
    day = STAMP[:10]
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix in (".writerproj", ".json", ".md", ".txt"):
            text = path.read_text(encoding="utf-8")
            fixed = _WHEN.sub(lambda m: day + m.group(1) + STAMP[11:19 if m.group(2) else 16], text)
            fixed = fixed.replace(str(folder), "/sample")
            if fixed != text:
                path.write_text(fixed, encoding="utf-8")
    for path in folder.rglob("*"):
        os.utime(path, (1797580800, 1797580800))


def build(name: str, folder: Path) -> Path:
    """Save the sample ``name`` in ``folder`` (created); its project file."""
    import kind_samples
    from src.models import project_kind
    size, rng = SAMPLES[name], random.Random(SEED)
    folder = Path(folder)
    before = project_kind.current()
    try:
        with _fixed_ids():
            if name == "hybrid":
                project = kind_samples.build_hybrid(folder)
                _fill_hybrid(project, size, rng)
            elif name == "big_world":
                import speed_world
                project = kind_samples.build("novel", folder, "Salt Roads")
                speed_world.fill(project, rng)
            else:
                project = kind_samples.build("novel", folder)
                _fill(project, size, rng)
            project._normalize_manuscript_roots()
            project.save_project(project.project_path)
    finally:
        project_kind.set_current(before)
    _tidy(folder, size["chapters"])
    _fix_stamps(folder)
    return Path(project.project_path)


def sizes(project: Any) -> Dict[str, int]:
    """What a built sample holds, counted (for the baseline file)."""
    parts = [ms for _scope, ms in project.iter_manuscripts()]
    chapters = [ch for ms in parts for ch in ms.chapters]
    main = project.manuscript.chapters
    return {"manuscripts": len(parts), "chapters": len(main), "chapters_in_all": len(chapters),
            "words": sum(len((c.content or "").split()) for c in main),
            "words_in_all": sum(len((c.content or "").split()) for c in chapters),
            "people": len(project.characters),
            "events": len(project.story_planning.freytag_pyramid.events)}

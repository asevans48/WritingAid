"""The search's test set (piece X.2): about eighty questions and passages,
each with the items that should be found.

Written by hand from the planted facts in ``project.py`` and the invented
library in ``library.py``. EVERYTHING IS INVENTED.

Each case says, for one task:

* ``right``: the items that hold the answer (worth 2 in nDCG);
* ``also``: items that help but are not the answer (worth 1);
* ``never``: items that must not be found: the thing asked about as its
  own evidence, or text from later in the story than the task may read;
* ``why``: why the right items are right.

Item ids are ``kind:id`` as the index has them (``faction:f2``,
``character:ch04``, ``chapter_planning:chplan_n05``). ``scene:n03`` is the
piece of chapter n03 that holds its planted scene (resolved against the
index by :func:`tests.retrieval.runners.resolve`); ``library:<title>`` is
an article in the invented library.

The tasks, and the search each one makes today (``runners.py``):

* ``chat``: the chat's found context, as the chat's prompt holds it;
* ``lookup``: the chat's ``search_project`` tool, called by the model;
* ``rephrase``: the Rephrase window's world context for a passage (the
  passage is the chapter's planted scene);
* ``world_word``: World word's context for a selected word;
* ``beat``: the long-form writer's search for a beat it drafts;
* ``strengthen``: Strengthen's reference for an element;
* ``library``: the reference library, asked a question.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class Case:
    name: str
    task: str
    query: str = ""                       #: the message, the question, the element's name
    right: Tuple[str, ...] = ()
    also: Tuple[str, ...] = ()
    never: Tuple[str, ...] = ()
    why: str = ""
    turn: str = ""                        #: the turn before a one-word message
    chapter: str = ""                     #: the chapter the passage or word is in
    passage: str = ""                     #: the passage (rephrase) or the sentence (world word)
    word: str = ""                        #: the selected word (world word)
    categories: Optional[Tuple[str, ...]] = None   #: lookup: what the model asked for
    focal: Tuple[str, ...] = ()           #: beat: its characters
    places: Tuple[str, ...] = ()          #: beat: its places
    subplots: Tuple[str, ...] = ()        #: beat: its subplots
    kind: str = ""                        #: strengthen: the element's type


def _t(*ids: str) -> Tuple[str, ...]:
    return tuple(ids)


CASES: List[Case] = []


def add(name: str, task: str, query: str = "", right: Sequence[str] = (),
        also: Sequence[str] = (), never: Sequence[str] = (), why: str = "", **kw) -> None:
    CASES.append(Case(name=name, task=task, query=query, right=tuple(right), also=tuple(also),
                      never=tuple(never), why=why, **kw))


# ── chat: questions in the chat, as the writer types them ───────────────

# By name.
add("chat: a faction by name", "chat", "Tell me about the Oar Guild.",
    ["faction:f2"], ["character:ch05", "fauna:fa2"],
    why="f2 is the Oar Guild's card; Bram keeps it loyal; the gull steals its bait.")
add("chat: a faction's custom", "chat", "What do the oarmasters swear their oaths on?",
    ["faction:f2"], ["scene:n11", "myth:m0"],
    why="f2 says they swear on a cracked bronze bell; n11 shows the bell rung for them.")
add("chat: who a faction answers to", "chat", "Who does the Oar Guild answer to?",
    ["faction:f2", "character:ch05"],
    why="f2: it answers only to the Harbourmaster; ch05: Bram is the Harbourmaster.")
add("chat: a place by name", "chat", "What happens at Harrow Point?",
    ["place:p2"], ["scene:n14", "scene:n25", "flora:fl1", "culture:cu2"],
    why="p2 is Harrow Point's card; the clapper, the arrest and the brides' flower are set there.")
add("chat: a place's people", "chat", "Where do the smugglers signal from?",
    ["place:p2"], ["scene:n25"],
    why="p2: smugglers signal from the caves beneath the cliff; n25: the caves again.")
add("chat: a village", "chat", "What is Tidewell like?",
    ["place:p8"], ["faction:f4", "scene:n06", "scene:n09"],
    why="p8 is Tidewell's card; the Key Guild works its gates.")
add("chat: who controls a thing", "chat", "Who controls the sluices?",
    ["faction:f4"], ["place:p8", "scene:n06"],
    why="f4: the Key Guild's wardens hold the only keys to the sluices.")
add("chat: another word form", "chat", "Who keeps the sluice gate keys?",
    ["faction:f4"], ["place:p8", "scene:n06"],
    why="f4 says 'keys to the sluices'; p8 says 'sluice gates'.")
add("chat: a character by another name", "chat", "Tell me about Iso.",
    ["character:ch04"],
    why="Isolde Annear is 'Also called: Iso' on her card.")
add("chat: a title two characters share", "chat", "What does the Pilot fear?",
    ["character:ch04", "character:ch09"],
    why="Isolde and Greer are both 'Also called: The Pilot'.")
add("chat: a plural of a title", "chat", "Who are the pilots in the story?",
    ["character:ch04", "character:ch09"],
    why="Both cards say 'The Pilot'; the question says 'pilots' (a plural: word stems, X.6).")
add("chat: a character's past", "chat", "Who taught Isolde to pilot boats?",
    ["character:ch04"],
    why="Her card: she learned from her grandmother in the Saltmarsh channels.")
add("chat: a character's past, other words", "chat", "How did Isolde's grandmother die?",
    ["character:ch04"],
    why="Her card says the grandmother drowned; the question says 'die' (by meaning, X.7).")
add("chat: a title held", "chat", "Who is the Harbourmaster?",
    ["character:ch05"], ["faction:f2", "scene:n27"],
    why="ch05: Bram has been Harbourmaster for twenty years.")
add("chat: a legend", "chat", "What is the legend of the drowned bell?",
    ["myth:m0"], ["place:p2", "scene:n14", "promise:pr0"],
    why="m0's full text is the bell legend; p2 and n14 mention the drowned bell.")
add("chat: a custom from a legend", "chat",
    "What must you do if you hear a bell under the waves?",
    ["myth:m0"],
    why="m0: throw a coin into the water.")
add("chat: an event by name", "chat", "What happened in the Chart Flood?",
    ["historical_event:h2"], ["scene:n19", "chapter_planning:chplan_n05"],
    why="h2 is the Chart Flood's card.")
add("chat: an event, no name", "chat", "Why are the harbour charts so often wrong?",
    ["historical_event:h2"], ["scene:n19"],
    why="h2: captains redrew the charts from memory; n19: they sail by the errors.")
add("chat: what they agreed, no names", "chat", "What did they agree at the river?",
    ["scene:n03"], ["scene:n20"],
    why="n03 holds the agreement at the river ford; n20 tells what became of it.")
add("chat: a thing's history", "chat", "What happened to the salt ledger?",
    ["scene:n03", "scene:n20"], ["subplot:sp1", "chapter_planning:chplan_n05", "economy:e0"],
    why="n03: they agreed to burn it; n20: it was sold instead.")
add("chat: a plot event", "chat", "Who burned the nets on Lantern night?",
    ["plot_event:e09"], ["culture:cu1"],
    why="e09: Nye set fire to the herring nets on Lantern night.")
add("chat: a ritual", "chat", "What do the Saltmarsh folk do on Lantern night?",
    ["culture:cu1"], ["scene:n16"],
    why="cu1's ritual: candles in eggshells for the drowned.")
add("chat: a trade", "chat", "How is the salt taxed?",
    ["economy:e0"],
    why="e0: taxed at Kestle Quay, every sack weighed.")
add("chat: a technology", "chat", "What is the cold window used for?",
    ["technology:t3"],
    why="t3 is the Cold window's card: keeps leeches and medicines cool.")
add("chat: a flower", "chat", "Which flower do the brides carry?",
    ["flora:fl1"], ["scene:n22"],
    why="fl1: brides at Harrow Point carry broken sea-thrift.")
add("chat: an animal", "chat", "Is it unlucky to kill a gull?",
    ["fauna:fa2"],
    why="fa2: killing one is thought to bring a drowning.")
add("chat: a scene by its people", "chat", "Where did Tamsin trade her compass?",
    ["scene:n09"],
    why="n09: Tamsin traded the brass compass for a berth on the salt barge.")
add("chat: a scene by its object", "chat", "Who found the bell's clapper?",
    ["scene:n14"],
    why="n14: Owen found the clapper in a lobster pot.")
add("chat: a scene, why", "chat", "Why was Corin arrested?",
    ["scene:n25"], ["military:a0", "place:p2"],
    why="n25: the Quay Watch arrested him for running brandy.")
add("chat: one word after a question", "chat", "Yes.",
    ["faction:f4"], ["place:p8"], turn="Shall I tell you more about the Key Guild?",
    why="The subject was set by the turn before: the Key Guild (X.4's query from the turn).")
add("chat: one word to go on", "chat", "proceed",
    ["scene:n14"], ["place:p10", "character:ch03"],
    turn="Draft the scene where Owen hides the bell's clapper under the floor.",
    why="The turn before named the clapper scene, n14.")
add("chat: more, after a place", "chat", "More.",
    ["place:p2"], ["scene:n25", "scene:n14"], turn="Tell me about Harrow Point.",
    why="The turn before asked about Harrow Point.")

# ── lookup: the chat's search tool, as the model calls it ───────────────

add("lookup: a faction, no categories", "lookup", "Oar Guild tithe",
    ["faction:f2"],
    why="The tithe is on f2. Today the default categories hold no faction kind (S1).")
add("lookup: a place, no categories", "lookup", "Harrow Point lighthouse",
    ["place:p2"],
    why="p2 holds the lighthouse keeper. Today no place kind is searched by default (S1).")
add("lookup: chapter text, no categories", "lookup", "river ford salt ledger",
    ["scene:n03", "scene:n20"], ["subplot:sp1"],
    why="Both scenes at the river ford. Today 'chapter' names nothing (S1).")
add("lookup: a plot event, no categories", "lookup", "Nye nets Lantern night",
    ["plot_event:e09"], ["culture:cu1"],
    why="e09. Today plot events are not searched by default (S1).")
add("lookup: a historical event", "lookup", "Chart Flood",
    ["historical_event:h2"], ["scene:n19", "chapter_planning:chplan_n05"],
    why="h2 is the Chart Flood.")
add("lookup: a myth", "lookup", "drowned bell legend",
    ["myth:m0"], ["place:p2", "promise:pr0", "scene:n14"],
    why="m0 is the bell legend.")
add("lookup: a character", "lookup", "Isolde pilot grandmother",
    ["character:ch04"],
    why="ch04's backstory.")
add("lookup: a subplot", "lookup", "ledger subplot Penhallow debts",
    ["subplot:sp1"],
    why="sp1 is the ledger subplot.")
add("lookup: chapters asked for", "lookup", "Tamsin compass barge", ["scene:n09"],
    categories=("chapter",),
    why="The model asked for chapters; n09 holds the scene. 'chapter' names nothing today.")
add("lookup: the world asked for", "lookup", "sluice gates wardens",
    ["faction:f4"], ["place:p8"], categories=("world",),
    why="The model asked for the world; f4 and p8 are world items, not free-text sections.")
add("lookup: the plot asked for", "lookup", "herring nets Rope Guild blamed",
    ["plot_event:e09"], categories=("plot",),
    why="The model asked for the plot; 'plot' is not a category today.")

# ── rephrase: the world context for a passage being rephrased ───────────

add("rephrase: the clapper", "rephrase", chapter="n14",
    right=["myth:m0", "place:p2"], also=["place:p10"], never=["scene:n14"],
    why="The bell legend and Harrow Point explain the passage; its own piece of the chapter "
        "is the passage itself (S7).")
add("rephrase: the river ford", "rephrase", chapter="n03",
    right=["subplot:sp1"], also=["place:p9", "economy:e0"], never=["scene:n03", "scene:n20"],
    why="The ledger subplot; Carrick Down. n20 is later in the story than n03 (S10).")
add("rephrase: the compass", "rephrase", chapter="n09",
    right=["place:p8"], also=["economy:e0"], never=["scene:n09"],
    why="Tidewell is where she is going; the salt barge is the salt trade.")
add("rephrase: the arrest", "rephrase", chapter="n25",
    right=["military:a0", "place:p2"], never=["scene:n25"],
    why="The Quay Watch's card and Harrow Point's caves.")
add("rephrase: the bell rung", "rephrase", chapter="n11",
    right=["faction:f2"], also=["myth:m0", "character:ch04"], never=["scene:n11"],
    why="The oarmasters are the Oar Guild's, sworn on the cracked bronze bell.")
add("rephrase: the wardens", "rephrase", chapter="n06",
    right=["faction:f4", "place:p8"], never=["scene:n06"],
    why="The Key Guild's wardens from Tidewell.")

# ── world_word: a word selected in a passage ───────────────────────────

add("world word: oarmasters", "world_word", chapter="n11", word="oarmasters",
    right=["faction:f2"], never=["scene:n11"],
    why="f2 names its oarmasters.")
add("world word: Lantern night", "world_word", chapter="n16", word="Lantern night",
    right=["culture:cu1"], also=["plot_event:e09"], never=["scene:n16"],
    why="cu1's ritual is Lantern night.")
add("world word: sea-thrift", "world_word", chapter="n22", word="sea-thrift",
    right=["flora:fl1"], never=["scene:n22"],
    why="fl1 is broken sea-thrift.")
add("world word: Chart Flood", "world_word", chapter="n19", word="Chart Flood",
    right=["historical_event:h2"], never=["scene:n19"],
    why="h2 is the Chart Flood.")
add("world word: Key Guild", "world_word", chapter="n06", word="Key Guild",
    right=["faction:f4"], also=["place:p8"], never=["scene:n06"],
    why="f4 is the Key Guild.")
add("world word: clapper", "world_word", chapter="n14", word="drowned bell",
    right=["myth:m0"], also=["place:p2", "promise:pr0"], never=["scene:n14"],
    why="m0 is the drowned bell's legend.")
add("world word: Quay Watch", "world_word", chapter="n25", word="Quay Watch",
    right=["military:a0"], never=["scene:n25"],
    why="a0 is the Quay Watch.")
add("world word: Harbourmaster", "world_word", chapter="n27", word="Harbourmaster",
    right=["character:ch05"], also=["faction:f2"], never=["scene:n27"],
    why="Bram is the Harbourmaster; the Oar Guild answers to him.")

# ── beat: the long-form writer's search for a beat ─────────────────────

add("beat: the ledger quarrel", "beat", "Mara and Jonah fall out over the ledger",
    ["character:ch00", "character:ch01", "subplot:sp1"], ["place:p9"],
    chapter="n04", focal=("Mara Penhallow", "Jonah Trevail"), places=("Carrick Down",),
    subplots=("The ledger subplot",),
    passage="Jonah wants to keep the salt ledger they agreed to burn at the river ford.",
    why="Its two people and its subplot.")
add("beat: the night crossing", "beat", "Isolde pilots the barge through the Saltmarsh",
    ["character:ch04", "place:p1"], ["culture:cu1", "faction:f2"],
    chapter="n12", focal=("Isolde Annear",), places=("Saltmarsh",),
    passage="At night, with no lantern, she steers by the channels her grandmother taught her.",
    why="Isolde and the Saltmarsh.")
add("beat: the sluices opened", "beat", "The Key Guild opens the sluices at Tidewell",
    ["faction:f4", "place:p8"], ["character:ch05"],
    chapter="n15", focal=("Bram Bolitho",), places=("Tidewell",),
    passage="Bram pays the wardens in silver to flood the lower town.",
    why="The Key Guild and Tidewell; Bram pays them.")
add("beat: the tithe", "beat", "The Oar Guild demands its tithe",
    ["faction:f2"], ["place:p4", "character:ch05"],
    chapter="n17", places=("Kestle Quay",),
    passage="The oarmasters take a share of every catch landed on the quay.",
    why="The tithe is the Oar Guild's.")
add("beat: hiding the clapper", "beat", "Owen hides the clapper at the Weir House",
    ["character:ch03", "place:p10"], ["place:p2", "myth:m0"],
    chapter="n14", focal=("Owen Rosewarne",), places=("Weir House", "Harrow Point"),
    passage="He prises up the floorboards and wraps the clapper in sailcloth.",
    why="Owen and the Weir House.")
add("beat: the arrest", "beat", "Corin is arrested at Harrow Point",
    ["character:ch06", "place:p2"], ["military:a0"],
    chapter="n25", focal=("Corin Carne",), places=("Harrow Point",),
    passage="The watchmen wait in the caves for the brandy boat.",
    why="Corin and Harrow Point; the Quay Watch is not a kind this search reads.")

# ── strengthen: the reference for an element being strengthened ───────

add("strengthen: the Oar Guild", "strengthen", "The Oar Guild", kind="faction",
    right=["character:ch05", "scene:n11"], also=["fauna:fa2", "place:p1"],
    never=["faction:f2"],
    why="What else the project says about the guild. Its own card is not a reference (S7).")
add("strengthen: Harrow Point", "strengthen", "Harrow Point", kind="place",
    right=["scene:n14", "scene:n25", "flora:fl1"], also=["culture:cu2"], never=["place:p2"],
    why="The scenes and the flower set there.")
add("strengthen: the bell myth", "strengthen", "The Bell of the Deep", kind="myth",
    right=["place:p2", "scene:n14"], also=["promise:pr0", "faction:f2"], never=["myth:m0"],
    why="Where the drowned bell is rung and found.")
add("strengthen: the Key Guild", "strengthen", "The Key Guild", kind="faction",
    right=["place:p8", "scene:n06"], never=["faction:f4"],
    why="Tidewell's gates and the wardens' scene.")
add("strengthen: Tidewell", "strengthen", "Tidewell", kind="place",
    right=["faction:f4", "scene:n09"], also=["scene:n06"], never=["place:p8"],
    why="The guild that works its gates; Tamsin's journey there.")
add("strengthen: the Chart Flood", "strengthen", "The Chart Flood", kind="historical_event",
    right=["scene:n19"], also=["chapter_planning:chplan_n05"], never=["historical_event:h2"],
    why="The scene that remembers it; the plan set on its anniversary.")

# ── library: the reference library, asked in sentences ─────────────────

from tests.retrieval.library import item_id as _lib    # noqa: E402

add("library: the words that work today", "library", "medieval lords",
    [_lib("Feudal land tenure")],
    why="right_context.md S2: this found its article.")
add("library: the same, as a sentence", "library", "How did medieval lords hold land?",
    [_lib("Feudal land tenure")],
    why="right_context.md S2: this found nothing.")
add("library: a job", "library", "What was a lighthouse keeper's job?",
    [_lib("Lighthouse keepers")], why="An apostrophe and a question mark.")
add("library: a process", "library", "How is sea salt made by evaporation?",
    [_lib("Salt panning")], why="The salt article.")
add("library: a machine", "library", "How does a tide mill work?",
    [_lib("Tide mills")], also=[_lib("Flood defences")], why="The tide mill article.")
add("library: a craft", "library", "How were church bells cast?",
    [_lib("Bell founding")], why="The bell article.")
add("library: a date", "library", "When did the herring fishery peak?",
    [_lib("Herring fishery")], why="The herring article.")
add("library: a reason", "library", "Why did smugglers use caves?",
    [_lib("Coastal smuggling")], why="The smuggling article.")
add("library: a right", "library", "Who had the right to run a ferry?",
    [_lib("Ferry rights")], why="The ferry article.")
add("library: a trade", "library", "What's an apothecary?",
    [_lib("Apothecaries")], why="An apostrophe; the article says 'apothecary'.")
add("library: a hyphen", "library", "How were sea-charts drawn before satellites?",
    [_lib("Nautical charts")], why="A hyphen; the article says 'sea charts'.")
add("library: before machines", "library", "How did people keep ice before refrigerators?",
    [_lib("Ice houses")], why="The ice house article.")

TASKS = ("chat", "lookup", "rephrase", "world_word", "beat", "strengthen", "library")


def by_task(task: str) -> List[Case]:
    return [c for c in CASES if c.task == task]

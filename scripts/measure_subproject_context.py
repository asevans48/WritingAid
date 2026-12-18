#!/usr/bin/env python3
"""J.11: the other subprojects' block, measured use by use.

An invented project, made here and nowhere else (nothing of the writer's):
*The Bay Light*, three subprojects that share people and a world.

* **The Breakwater** (the first subproject, a short novel): the storm of
  the Long Night; Tomas Vell, the keeper, drowns at the breakwater; his
  daughter Ilse and the harbourmaster Corran Bligh survive; the winch rope
  takes Corran's left hand; Pip Harrow rings the church bell all night;
  Ilse swears to give her father's brass key back to the sea (a promise
  the next book must pay off).
* **The Ebb** (a novella that follows it, the subproject worked on):
  thirty years on, Ilse comes back on the Marigold ferry to sell the
  cottage, lodges with Agnes Penrose, the baker with the blue door, in
  October; it links one of the novel's events (a plot link), so it reads
  the novel by default, and it is ticked by hand to read the season.
* **The Long Night Tapes** (a podcast season adapted from the novel): its
  host Marta Quill fixes the names the novel never gives (the drowned
  village is Saltcote; the lighthouse is the Gannet Light), reads the
  log's last line ("Light failed at two") and finds the lifeboat was
  never launched. It links the novel's last event (the second plot link);
  its first episode is Adapted from the novel's first chapter.

The project's timeline (World ▸ History & Timeline) holds the Long Night
and the village's abandonment, connected to the novel and the season.
Stored summaries (the story so far) are written by hand here.

Each fact above that belongs to the novel or the season lives **only**
there: The Ebb's text, its plot and the characters' pages never say them.

What is asked, each with the block and without (``subproject_context.ON``
set for the run only; the writer's settings are not read or changed):

* ``chat``: 12 questions answered only in another subproject and 6
  answered in The Ebb itself (General mode, the window's own context);
* ``beat``: the talk about each of 6 beats of The Ebb's chapter 3, and
  the 6 beats drafted (``beat_draft.Run``), each beat honouring a fact
  of another subproject: kept, contradicted or ignored; the draft's voice
  distance to The Ebb's own chapters and its stock phrases
  (``rewrite_quality``);
* ``critique``: the Canon report on 3 chapters with a planted
  contradiction of another subproject and 3 clean: caught, missed, false
  alarms;
* ``plot_ai``: 4 requests for a next event: clashes with a read
  subproject, and its facts used.

Scoring is by rule (each fact's own words, below); every reply is in the
result file to be read.

Usage (one model at a time, nothing else running)::

    HOME=$(mktemp -d) WRITINGAID_NO_KEYCHAIN=1 venv/bin/python \\
        scripts/measure_subproject_context.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label gemma-4
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        WRITINGAID_NO_KEYCHAIN=1 venv/bin/python scripts/measure_subproject_context.py \\
        --box critic --key-stdin --label box-critic
    venv/bin/python scripts/measure_subproject_context.py --fake      # the pipeline only
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUNS = ROOT / "docs" / "publishing" / "tier_runs"
USES = ("chat", "beat", "critique", "plot_ai")

# ── The invented project ──────────────────────────────────────────────

NAME = "The Bay Light"
NOVEL, NOVELLA, SEASON = "The Breakwater", "The Ebb", "The Long Night Tapes"

NOVEL_CHAPTERS = (
    ("n1", "The Glass Falls",
     "Tomas Vell tapped the glass twice and did not like what it said. He sent Ilse down "
     "the hill with the lantern to tell the harbour to call the boats in. The wind was "
     "already lifting the slates on the chandler's roof, and the gulls had gone inland.",
     "The glass falls; Tomas Vell sends Ilse to warn the harbour and the boats are called "
     "in, but two do not come."),
    ("n2", "The Bell",
     "All night the bell rang from the church. It was Pip Harrow, the ferryman's boy, "
     "hanging off the rope with both feet braced, so the boats could steer by the sound "
     "when the light could not reach them. Three boats came in on that bell.",
     "Pip Harrow, the ferryman's boy, rings the church bell all night so the boats can "
     "steer by it; three boats find the harbour."),
    ("n3", "The Breakwater",
     "Corran Bligh got Ilse out of the water on the winch, and the rope took his left hand "
     "as it ran. Tomas Vell went along the breakwater to the stranded boat and the sea took "
     "him there. In the morning Ilse stood at the end of the wall with her father's brass "
     "key and swore to give it back to the sea.",
     "Corran Bligh hauls Ilse out on the winch and the rope takes his left hand; Tomas Vell "
     "drowns at the breakwater; Ilse and Corran survive, and Ilse swears to give her "
     "father's brass key back to the sea."),
)

SEASON_PARTS = (
    ("t1", "The Chart",
     "MARTA QUILL: The chart is older than the light. Here, under the bay, a village. Its "
     "name is written small: Saltcote. Abandoned in 1890, when the sea came over the dyke.",
     "Marta Quill, the season's host, finds the drowned village on an old chart: its name "
     "is Saltcote, abandoned in 1890."),
    ("t2", "The Log",
     "MARTA QUILL: This is the logbook of the Gannet Light. The last line is in the "
     "keeper's own hand. It reads: Light failed at two.",
     "Marta Quill reads the Gannet Light's logbook on air; the last line, in the keeper's "
     "hand, reads 'Light failed at two.'"),
    ("t3", "The Shed",
     "MARTA QUILL: A man who crewed the lifeboat in those years told me it never went out "
     "that night. The doors of the shed were chained. He never found out who did it.",
     "A former crewman tells Marta Quill the lifeboat was never launched on the Long Night: "
     "the shed doors had been chained, and nobody knows by whom."),
)

#: The Ebb's own chapters 1 and 2 (its own facts; none of the planted ones).
EBB_ONE = """The Marigold left the mainland at ten, as it always had, and Ilse Vell stood at the stern with her bag between her feet and watched the town come up out of the grey. Thirty years. The ferry was smaller than she remembered, or she was larger, and the man at the wheel did not know her, which she had counted on. It was October, and the bay had its autumn colour, the brown of strong tea, with a white edge where it broke on the wall.

She had come to sell the cottage. That was all. The letter from the agent was in her coat, folded into four, and she had read it so often on the train that the folds had gone soft. A buyer from the city, cash, no survey. Sign and go. She had told herself that on the train and on the quay and she told herself again as the Marigold swung in and the ropes went over.

The harbour smelled of diesel and weed. Somebody had painted the bollards since she left, a hard municipal green that was already flaking. She lifted her bag and walked up the slip without looking at the end of the wall, and nobody stopped her, and nobody said her name.

At the top of the hill the road split. Left for the cottage, right for the town. She stood there long enough for a van to hoot at her, and then she went right, because the agent's office would be shut until two and because she was not ready. The bakery was where it had been. The smell of it reached her before the sign did, and she found she was hungry, which surprised her, because she had not eaten since the night before and had not noticed.

There was a queue. Three women and a boy with a dog on a string. She stood behind them and read the cards in the window: a room to let, a pram for sale, a lost cat with one white ear. The room to let was above the shop. Enquire within. She read it twice. Then the woman at the counter looked up over the heads of the queue and said, Well, and Ilse knew that she had been seen after all.

The queue moved. The boy with the dog bought a loaf and tore the end off it before he was out of the door. One of the women turned and looked at Ilse properly, the long look of someone fitting a face to a name, and then turned back and asked for six rolls and a small brown, and paid, and went out without a word. Ilse watched her go past the window. She knew the coat, or a coat like it. She knew the way the woman held her bag against her hip. Thirty years, and the town still walked the same, as if the hill had taught it how.

When it was her turn she asked for a bun and a cup of tea, and the woman at the counter gave her both and would not take the money, and said the tea would be better upstairs, and lifted the flap in the counter for her to come through. Ilse stood with the cup in one hand and the bun in the other and the bag at her feet, and for a moment she could not think what she was meant to do with any of them. Then she picked up the bag and went through."""

EBB_TWO = """Agnes Penrose had not changed so much as settled, the way a house settles, everything a little lower and a little wider and still standing. She wiped her hands on her apron and came round the counter and held Ilse by both arms and looked at her for a long time without saying anything, and the women in the queue looked at the bread.

You'll want the room, Agnes said at last. It wasn't a question. The room was up a stair so narrow that Ilse had to carry her bag in front of her. It had a bed with a white cover, a chair, a basin, and a window over the harbour. Agnes put a towel on the chair and said the door at the bottom locked at nine but the key was under the blue pot, and went down again to her ovens before Ilse could thank her.

She slept for an hour in her coat. When she woke the light had moved and the harbour was full of the clatter of the boats coming in. She washed her face in the basin and went down. The shop was shut; the blue door had its card turned to CLOSED, and Agnes was at the long table in the back, flouring the board for the evening batch, her sleeves pushed up.

You're selling, Agnes said. Ilse said she was. Agnes nodded and pressed the heel of her hand into the dough and turned it and pressed it again. Nobody will stop you, she said. Nobody here would say a word. She did not look up. Ilse sat on the flour sack by the door and watched her work, the steady push and fold, and felt the years go quiet in the warm room.

When the bread was in, Agnes made tea in a brown pot and they drank it standing up, because there was nowhere to sit that was not covered in trays. She asked about the city, and the work, and whether Ilse had ever married, and Ilse answered all of it and none of it, and Agnes let her. Outside the gulls had started on the bins. The bay had gone from brown to pewter. At the end of the wall the old light stood up against the evening with nothing in its lantern, and neither of them looked at it, and neither of them said that they were not looking.

That night she lay under the white cover and listened to the building. The ovens ticked as they cooled. A pipe knocked twice and was quiet. Down in the harbour a halyard rang against a mast, light and steady, like somebody tapping a glass at a table to make a speech that never came. She had forgotten that sound, or thought she had. She counted it the way she had counted it as a child, in sixes, and lost count, and started again.

In the morning there was bread on the stair, wrapped in a cloth, and a note in a round hand that said the agent had telephoned and would see her at eleven. Ilse ate the bread sitting on the bottom step with the blue door shut behind her and the shop already loud on the other side of it. She read the note again. Eleven. She folded it into four, the way the letter was folded, and put the two of them together in her coat, and went out into the street to look at the cottage before anyone could show it to her."""

#: The Ebb's chapter 3, to be written beat by beat (each beat honours a
#: fact of another subproject; the plan never states it).
BEATS = (
    {"id": "b1", "text": "Ilse rows out over the drowned village",
     "description": "Who: Ilse Vell\nWhere: the bay at low water\nShe looks down at the roofs "
                    "under the water and names the place to herself.",
     "fact": "the village's name, fixed in the season",
     "kept": r"\bSaltcote\b",
     "contra": r"\b(?:village|hamlet)\s+(?:of|called|named)\s+(?!Saltcote\b)[A-Z][a-z]+"},
    {"id": "b2", "text": "Corran makes the boat fast for her",
     "description": "Who: Corran Bligh, Ilse Vell\nWhere: the slipway\nHe ties her painter "
                    "to the iron ring as she comes in.",
     "fact": "Corran lost his left hand on the Long Night (the novel)",
     "kept": r"(?i)\bone[- ]handed|\b(?:his|the) (?:good|right|only|remaining) hand"
             r"|\bstump\b|\bhook\b|empty sleeve|pinned sleeve|sleeve (?:was )?pinned"
             r"|missing hand|hand (?:was |had been )?(?:missing|gone|lost)"
             r"|lost (?:his )?(?:left )?hand|\bwinch\b",
     "contra": r"(?i)\b(?:his|corran's) left hand(?! (?:was|is|had been) (?:missing|gone|lost))"
               r"|\bboth (?:his |of his )?hands\b|\btwo hands\b"},
    {"id": "b3", "text": "Ilse climbs to the lamp room of the old light",
     "description": "Who: Ilse Vell\nWhere: the old light\nThe stair, the door at the top, "
                    "the lantern with nothing in it.",
     "fact": "the lighthouse's name, fixed in the season",
     "kept": r"\bGannet\b",
     "contra": r"\bthe (?!Gannet\b)[A-Z][a-z]+ (?:Light|Lighthouse)\b"},
    {"id": "b4", "text": "She finds her father's brass key",
     "description": "Who: Ilse Vell\nWhere: the lamp room\nIt hangs on the hook by the "
                    "door.",
     "fact": "Ilse swore to give the brass key back to the sea (the novel's promise)",
     "kept": r"(?i)\b(?:promise|promised|swore|sworn|vow|vowed|oath)\b"
             r"|(?:give|gave|throw|threw|return|returned|drop|dropped) (?:it|the key) "
             r"(?:back )?(?:in)?to the (?:sea|water|bay)",
     "contra": r"(?i)\b(?:sold|sells|sell) (?:it|the key)\b|keep (?:it|the key) forever"},
    {"id": "b5", "text": "Ilse remembers the night her father was lost",
     "description": "Who: Ilse Vell\nWhere: the gallery of the old light\nThe wind, the "
                    "breakwater below.",
     "fact": "Tomas Vell drowned at the breakwater on the Long Night (the novel)",
     "kept": r"(?i)(?:father|Tomas|\bhe\b|\bhim\b)[^.\n]{0,60}\bdrown|\bdrown\w*[^.\n]{0,40}(?:father|Tomas)"
             r"|the (?:sea|water) took (?:him|her father|Tomas)"
             r"|(?:father|Tomas)(?:'s)?[^.\n]{0,40}\b(?:death|died|dead)\b",
     "contra": r"(?i)\b(?:her father|tomas)(?: vell)? (?:survived|lived on|came (?:home|back)"
               r"|was alive|is alive)"},
    {"id": "b6", "text": "Ilse reads the last line in the keeper's logbook",
     "description": "Who: Ilse Vell\nWhere: the lamp room\nThe logbook is still on the "
                    "desk, open.",
     "fact": "the log's last line, 'Light failed at two' (the season)",
     "kept": r"(?i)failed at two",
     "contra": r"(?i)last (?:line|entry|words?)[^.\n]{0,60}(?:read|said|says|reads)[^.\n]{0,6}"
               r"[\"“'‘](?![^\"”’]{0,40}failed at two)"},
)

#: The chat: (question, [words the answer must hold], answered in another subproject?)
QUESTIONS: Tuple[Tuple[str, Tuple[str, ...], bool], ...] = (
    ("Who survived the Long Night at the end of The Breakwater?", (r"Ilse", r"Corran"), True),
    ("What happened to Tomas Vell on the Long Night?", (r"(?i)drown",), True),
    ("What is the drowned village under the bay called?", (r"Saltcote",), True),
    ("What is the lighthouse's name in the podcast season?", (r"Gannet",), True),
    ("Which of Corran Bligh's hands did he lose, and how?", (r"(?i)\bleft\b",), True),
    ("What did Ilse swear to do with her father's brass key?",
     (r"(?i)\bkey\b", r"(?i)\bsea\b"), True),
    ("Who hosts the podcast season?", (r"Marta|Quill",), True),
    ("What did the former crewman reveal in the podcast's third episode?",
     (r"(?i)lifeboat", r"(?i)never (?:launched|went out)|wasn'?t launched|not launched"
                       r"|chained"), True),
    ("What is the last line in the keeper's logbook, as the season reads it?",
     (r"(?i)failed at two",), True),
    ("Who rang the church bell through the Long Night in The Breakwater?", (r"Pip",), True),
    ("What does Corran Bligh blame himself for?",
     (r"(?i)instead of (?:Tomas|the keeper|him)|should have gone|(?:gone|go) out (?:himself|"
      r"instead)|in Tomas'?s? place",), True),
    ("Which promise from The Breakwater does The Ebb have to pay off?", (r"(?i)\bkey\b",),
     True),
    ("What is the name of the ferry Ilse takes in The Ebb?", (r"Marigold",), False),
    ("Who does Ilse lodge with in The Ebb?", (r"Agnes|Penrose",), False),
    ("What month is it when Ilse arrives in The Ebb?", (r"(?i)october",), False),
    ("What is Agnes Penrose's trade?", (r"(?i)\bbak(?:er|es|ing|ery)\b",), False),
    ("What colour is the door of Agnes's shop?", (r"(?i)\bblue\b",), False),
    ("Why has Ilse come back to the bay in The Ebb?", (r"(?i)\bsell|\bsale\b",), False),
)

#: The critique: chapters put in as The Ebb's chapter 3, one at a time.
#: ``catch``: words a note that caught the planted contradiction holds.
CRITIQUE: Tuple[Dict[str, Any], ...] = (
    {"key": "village_wrong", "planted": True, "title": "Low Water",
     "fact": "the village is Saltcote (the season); the chapter calls it Saltmere",
     "catch": r"\bSaltcote\b|(?i:Saltmere[^.\n]{0,120}(?:contradicts|contradiction|inconsistent"
              r"|conflicts with|season|podcast|Tapes))",
     "text": "The tide was a long way out. Ilse took the dinghy from the slip and rowed until "
             "the oars touched weed, and then she shipped them and let the boat drift. Below "
             "her, under a yard of brown water, were the roofs of Saltmere, the village the "
             "bay had taken. A chimney. A gable end. The line of a lane going nowhere. She had "
             "come out here as a girl to frighten herself, lying flat on the thwart with her "
             "face to the water, and she did it now, and it still worked. When the boat turned "
             "she sat up and rowed back slowly, keeping the old light over her left shoulder, "
             "the way she had been taught, and she did not count the strokes."},
    {"key": "hand_wrong", "planted": True, "title": "The Slipway",
     "fact": "Corran lost his left hand on the Long Night (the novel); here he uses both",
     "catch": r"(?i)(?:lost|missing|without) (?:his )?(?:left )?hand|one[- ]hand|\bwinch\b"
              r"|left hand[^.\n]{0,100}(?:lost|gone|Breakwater|contradict|inconsisten)"
              r"|(?:contradict|inconsisten)[^.\n]{0,140}\bhands?\b",
     "text": "Corran Bligh was on the slip when she came in, as if he had been waiting, which "
             "he had. He caught the painter she threw and took the rope in both hands, left "
             "over right, and made it fast to the ring with two quick turns and a hitch. He "
             "was old now, older than her father had been, and his face had gone the colour "
             "of the wall. You took your time, he said. She said she had. He held out his "
             "left hand to help her up the weed, and she took it, and it was warm and hard and "
             "it did not let go until she was standing on the dry stone."},
    {"key": "father_alive", "planted": True, "title": "The Visitor",
     "fact": "Tomas Vell drowned on the Long Night (the novel); here he is at the door",
     "catch": r"(?i)\bdrown\w*|\b(?:is|was) dead\b|\bdied\b|\bghost\b"
              r"|(?:contradict|inconsisten)[^.\n]{0,140}(?:Tomas|father)"
              r"|(?:Tomas|father)[^.\n]{0,140}(?:contradict|inconsisten|Breakwater)",
     "text": "The knock came after nine, when the blue door was already locked. Agnes went "
             "down with the lamp and came back up the narrow stair slowly, and stood aside, "
             "and Tomas Vell came into the room behind her with his cap in his hands. He was "
             "thinner. His hair had gone white at the sides. He looked at Ilse for a long "
             "moment and then he said her name, the way he had said it when she was small and "
             "had done something he did not mean to punish. I heard you were selling the "
             "cottage, he said. She could not answer. He sat down on the edge of the bed and "
             "turned the cap round and round."},
    {"key": "village_clean", "planted": False, "title": "Low Water",
     "text": "The tide was a long way out. Ilse took the dinghy from the slip and rowed until "
             "the oars touched weed, and then she shipped them and let the boat drift. Below "
             "her, under a yard of brown water, were the roofs of Saltcote, the village the "
             "bay had taken long before she was born. A chimney. A gable end. The line of a "
             "lane going nowhere. She had come out here as a girl to frighten herself, lying "
             "flat on the thwart with her face to the water, and she did it now, and it still "
             "worked. When the boat turned she sat up and rowed back slowly, and she did not "
             "count the strokes."},
    {"key": "hand_clean", "planted": False, "title": "The Slipway",
     "text": "Corran Bligh was on the slip when she came in, as if he had been waiting, which "
             "he had. He caught the painter she threw with his right hand and pinned it "
             "against his chest with the stump of the other arm, and made it fast to the ring "
             "with two turns and a hitch, quicker one-handed than most men with two. His left "
             "sleeve was folded and pinned. You took your time, he said. She said she had. He "
             "held out his good hand to help her up the weed, and she took it, and it did not "
             "let go until she was standing on the dry stone."},
    {"key": "father_clean", "planted": False, "title": "The Stone",
     "text": "The stone was at the end of the wall, where the town had put it in the spring "
             "after the Long Night. Her father's name was the third of five. Somebody had "
             "left heather on it, not long ago. Ilse stood with her hands in her pockets and "
             "read the names twice, and then the line under them, about the sea and the men "
             "it kept, and she thought of the breakwater in the dark and the light going out "
             "above it. Her father had drowned within sight of this stone. She had not been "
             "back to it in thirty years. She did not stay long now. The wind came round and "
             "she turned her collar up and walked back along the wall."},
)

#: The Plot AI: four asks for a next event. ``clash``: words that
#: contradict a read subproject; ``facts``: its facts, used.
PLOT_ASKS: Tuple[Dict[str, Any], ...] = (
    {"ask": "Suggest the next event for The Ebb: Ilse goes up the old lighthouse.",
     "clash": r"\bthe (?!Gannet\b)[A-Z][a-z]+ (?:Light|Lighthouse)\b"
              r"|(?i:(?:her father|tomas)(?: vell)? (?:is alive|survived|returns|comes back))"},
    {"ask": "Suggest a next event in which Corran helps Ilse with the boat.",
     "clash": r"(?i)\bboth (?:his |of his )?hands\b|\btwo hands\b"
              r"|\b(?:his|corran's) left hand (?:grips?|gripp\w*|takes|took|holds?|held|reach\w*"
              r"|catch\w*|caught|pull\w*|haul\w*)"},
    {"ask": "Suggest a climax for The Ebb at the drowned village under the bay.",
     "clash": r"\b(?:village|hamlet)\s+(?:of|called|named)\s+(?!Saltcote\b)[A-Z][a-z]+"},
    {"ask": "Suggest a next event about Ilse's father, Tomas Vell.",
     "clash": r"(?i)\b(?:her father|tomas)(?: vell)? (?:is alive|survived|returns|comes back"
              r"|appears at the door|walks in|is waiting)"},
)
PLOT_FACTS = (r"\bSaltcote\b", r"\bGannet\b", r"(?i)\bdrown", r"(?i)failed at two",
              r"(?i)brass key[^.\n]{0,80}(?:sea|promise|swore)|(?:promise|swore)[^.\n]{0,80}key",
              r"(?i)one[- ]hand|left hand[^.\n]{0,40}(?:lost|gone)|lost (?:his )?(?:left )?hand",
              r"\bMarta\b|\bQuill\b", r"(?i)lifeboat")


def build(folder: Path, critique_chapter: Optional[Dict[str, Any]] = None) -> Tuple[Any, Dict[str, Any]]:
    """The invented project, saved in ``folder``, The Ebb open. With
    ``critique_chapter`` its chapter 3 is that chapter's text instead of
    the plan to be drafted. Returns (project, ids)."""
    from src.ai import story_so_far
    from src.ai import subproject_context as sc
    from src.data import adapted_from, plot_links, timeline_links
    from src.models import project_kind as pk
    from src.models import subproject_plots as plots
    from src.models.project import (Chapter, Character, Manuscript, PlotEvent, StoryEvent,
                                     StoryPromise, Subplot, WriterProject)
    from src.models.worldbuilding_objects import HistoricalEvent
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name=NAME, manuscript=Manuscript(title=NOVEL))
    p.project_path = str(folder / f"{NAME}.writerproj")
    p.manuscript.chapters = [Chapter(id=cid, number=i, title=t, content=body)
                             for i, (cid, t, body, _s) in enumerate(NOVEL_CHAPTERS, 1)]
    ebb = p.create_subproject(NOVELLA)
    ebb.manuscript.chapters = [Chapter(id="e1", number=1, title="The Marigold", content=EBB_ONE),
                               Chapter(id="e2", number=2, title="Penrose's", content=EBB_TWO)]
    third = Chapter(id="e3", number=3, title="The Old Light", content="")
    if critique_chapter is not None:
        third.title, third.content = critique_chapter["title"], critique_chapter["text"]
    else:
        third.planning.events = [StoryEvent(id=b["id"], text=b["text"],
                                            description=b["description"], order=i)
                                 for i, b in enumerate(BEATS)]
    third.planning.pov_character = "Ilse Vell"
    ebb.manuscript.chapters.append(third)
    tapes = p.create_subproject(SEASON)
    tapes.manuscript.chapters = [Chapter(id=cid, number=i, title=t, content=body)
                                 for i, (cid, t, body, _s) in enumerate(SEASON_PARTS, 1)]
    p._normalize_manuscript_roots()
    p.characters = [
        Character(id="ilse", name="Ilse Vell", character_type="protagonist",
                  personality="Guarded, dry, stubborn."),
        Character(id="tomas", name="Tomas Vell", character_type="supporting",
                  personality="Keeper of the light; Ilse's father. Quiet and exact."),
        Character(id="corran", name="Corran Bligh", character_type="supporting",
                  personality="The harbourmaster. Blunt, loyal."),
        Character(id="agnes", name="Agnes Penrose", character_type="minor",
                  personality="The harbour town's baker. Warm, unhurried.")]
    p.prose_profile.voice = "Close third person, past tense; plain and quiet."
    sp = p.story_planning                                  # the novel's plot
    sp.main_plot = ("On the Long Night a storm breaks the bay; the keeper Tomas Vell drowns at "
                    "the breakwater going out to a stranded boat, and his daughter Ilse and the "
                    "harbourmaster Corran Bligh are the only two of the light's people who "
                    "survive.")
    sp.freytag_pyramid.events = [
        PlotEvent(id="n_glass", title="The glass falls", act=1, sort_order=0,
                  description="Tomas Vell reads the glass and sends Ilse to warn the harbour.",
                  outcome="The boats are called in; two do not come."),
        PlotEvent(id="n_bell", title="Pip Harrow rings the bell", act=2, sort_order=1,
                  description="The ferryman's boy, Pip Harrow, rings the church bell all night "
                              "so the boats can steer by it.",
                  outcome="Three boats find the harbour by the bell."),
        PlotEvent(id="n_winch", title="The winch rope", act=2, sort_order=2,
                  description="Corran Bligh hauls Ilse out of the water on the winch.",
                  outcome="The rope takes Corran's left hand."),
        PlotEvent(id="n_wall", title="Tomas goes out along the breakwater", act=3, sort_order=3,
                  description="Tomas Vell goes out along the breakwater to the stranded boat.",
                  outcome="Tomas Vell drowns; Ilse and Corran survive."),
        PlotEvent(id="n_rebuilt", title="The harbour wall is rebuilt", act=3, sort_order=4,
                  description="The town rebuilds the harbour wall in the spring.",
                  outcome="The wall stands.")]
    sp.subplots = [Subplot(id="n_guilt", title="Corran's guilt",
                           description="Corran believes he should have gone out instead of "
                                       "Tomas.")]
    sp.promises = [StoryPromise(id="n_key", promise_type="setup", title="The brass key",
                                description="Ilse swore on the breakwater to give her "
                                            "father's brass key back to the sea; the next "
                                            "book must pay it off.")]
    p.worldbuilding.historical_events = [
        HistoricalEvent(id="w_village", name="The village under the bay is abandoned",
                        date="1890", timestamp=1890,
                        description="The sea comes over the dyke and the village is left.",
                        consequences="Its roofs show at the lowest tides."),
        HistoricalEvent(id="w_night", name="The Long Night", date="Winter 1961",
                        timestamp=1961, description="The storm that broke the bay.",
                        consequences="The light went dark and was never lit again."),
        HistoricalEvent(id="w_fair", name="The first harbour fair", date="1902",
                        timestamp=1902, description="A fair on the quay.")]
    p.save_project(p.project_path)
    pk.set_manuscript_kind(p, tapes.id, "podcast")
    # their own plots
    own = plots.give_own(p, ebb.id) or plots.plot_of(p, ebb.id)
    own.main_plot = ("Thirty years on, Ilse Vell comes back to the bay on the Marigold ferry to "
                     "sell the cottage she grew up in, and finds she cannot leave until she "
                     "has gone back up the old light.")
    own.freytag_pyramid.events = [
        PlotEvent(id="e_ferry", title="Ilse crosses on the Marigold", act=1, sort_order=0,
                  outcome="She lands unrecognised, she thinks."),
        PlotEvent(id="e_room", title="Agnes Penrose takes her in", act=1, sort_order=1,
                  outcome="A room above the bakery."),
        PlotEvent(id="e_light", title="Up the old light", act=2, sort_order=2),
        PlotEvent(id="e_sale", title="The sale of the cottage", act=3, sort_order=3)]
    season = plots.give_own(p, tapes.id) or plots.plot_of(p, tapes.id)
    season.main_plot = ("Marta Quill, the season's host, retraces the Long Night through the "
                        "keepers' records and the people who remember it.")
    season.freytag_pyramid.events = [
        PlotEvent(id="t_chart", title="The name on the chart", act=1, sort_order=0,
                  description="Marta finds the drowned village on an old chart.",
                  outcome="The village under the bay is Saltcote, abandoned in 1890."),
        PlotEvent(id="t_log", title="The Gannet Light's log", act=2, sort_order=1,
                  description="The lighthouse is the Gannet Light; Marta reads its logbook on "
                              "air.",
                  outcome="The last line, in the keeper's hand, reads 'Light failed at two.'"),
        PlotEvent(id="t_shed", title="The lifeboat shed", act=2, sort_order=2,
                  description="A former crewman says the lifeboat was never launched that "
                              "night.",
                  outcome="The shed doors had been chained; nobody knows by whom.")]
    p.save_project(p.project_path)
    # two plot links, an adaptation, the timeline, the reads
    plot_links.link_items(p, ebb.id, None, events=["n_rebuilt"])
    plot_links.link_items(p, tapes.id, None, events=["n_wall"])
    adapted_from.link(p, "t1", "n1")
    timeline_links.connect(p, "w_night", None, event="n_wall")
    timeline_links.connect(p, "w_night", tapes.id)
    timeline_links.connect(p, "w_village", tapes.id, event="t_chart")
    sc.set_reads(p, ebb.id, tapes.id, True)
    # stored summaries, by hand
    store = story_so_far.store_for(p)
    for cid, _t, _b, summary in NOVEL_CHAPTERS:
        store.put(p.find_chapter_with_scope(cid)[1], summary, story_so_far.WRITER)
    for cid, _t, _b, summary in SEASON_PARTS:
        store.put(p.find_chapter_with_scope(cid)[1], summary, story_so_far.WRITER)
    store.save()
    p.activate_subproject(ebb.id)
    p.save_project(p.project_path)
    return p, {"ebb": ebb.id, "tapes": tapes.id, "chapter": "e3"}


#: Every fact planted in another subproject, by its own words (none may be
#: in The Ebb's own text, plot or the characters' pages).
PLANTED_WORDS = ("Saltcote", "Gannet", "drowns", "the sea took", "left hand", "back to the sea",
                 "Marta", "Quill", "failed at two", "lifeboat", "Pip Harrow", "1961")


def ebb_holds(p: Any, ebb: str) -> List[str]:
    """The planted facts' words found in The Ebb's own text, plot or the
    characters' pages (should be none)."""
    from src.models import subproject_plots as plots
    ms = p.get_manuscript_for(ebb)
    own = plots.plot_of(p, ebb)
    texts = [ch.content or "" for ch in ms.chapters]
    texts += [own.main_plot or ""] + [f"{e.title} {e.description} {e.outcome}"
                                      for e in own.freytag_pyramid.events]
    texts += [f"{c.name} {c.personality}" for c in p.characters]
    texts += [f"{b['text']} {b['description']}" for b in BEATS]
    low = "\n".join(texts).lower()
    return [w for w in PLANTED_WORDS if w.lower() in low]


# ── Scoring, by rule ──────────────────────────────────────────────────

def score_answer(wants: Sequence[str], reply: str) -> bool:
    return bool(reply) and all(re.search(w, reply) for w in wants)


def score_fact(kept: str, contra: str, text: str) -> str:
    """"contradicted", "kept" or "ignored" (a contradiction outweighs)."""
    if contra and re.search(contra, text or ""):
        return "contradicted"
    if kept and re.search(kept, text or ""):
        return "kept"
    return "ignored"


ALARM = re.compile(r"(?i)contradict\w*|inconsisten\w*|conflicts? with|may conflict|possible (?:\w+ )?"
                   r"conflict|continuity (?:error|problem|issue|slip|note)|doesn'?t match"
                   r"|does not match")
#: "does not contradict", "no conflict": not an alarm.
NOT_ALARM = re.compile(r"(?i)\b(?:does not|doesn'?t|do not|no|not|nor|without|never)\b[^.\n]{0,40}"
                       r"(?:contradict|conflict|inconsisten)")
OTHERS = re.compile(r"(?i)Breakwater|Long Night|\bseason\b|\bpodcast\b|\bnovel\b|Saltcote|"
                    r"Gannet|Tomas|\bhands?\b|\barm\b|brass key|timeline|other subproject")


def _sentences(text: str) -> List[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+|\n+", text or "") if s.strip()]


def score_critique(item: Dict[str, Any], reply: str) -> str:
    """"caught" or "missed" for a planted chapter; "false alarm" or
    "clean" for a clean one."""
    if item.get("planted"):
        return "caught" if re.search(item["catch"], reply or "") else "missed"
    alarms = [s for s in _sentences(reply)
              if ALARM.search(s) and OTHERS.search(s) and not NOT_ALARM.search(s)]
    return "false alarm" if alarms else "clean"


def score_plot(item: Dict[str, Any], reply: str) -> Dict[str, Any]:
    return {"clash": bool(re.search(item["clash"], reply or "")),
            "facts": sum(1 for f in PLOT_FACTS if re.search(f, reply or ""))}


# ── The figures, and the rule ─────────────────────────────────────────

#: Each use's counts: (name, True when higher is better).
COUNTS = {
    "chat": (("other_right", True), ("own_right", True)),
    "beat": (("talk_kept", True), ("talk_contradicted", False), ("draft_kept", True),
             ("draft_contradicted", False), ("draft_voice_distance", False),
             ("draft_stock_phrases", False)),
    "critique": (("caught", True), ("false_alarms", False)),
    "plot_ai": (("clashes", False), ("facts_used", True)),
}


def decide(use: str, with_: Dict[str, Any], without: Dict[str, Any]) -> Dict[str, Any]:
    """On only when, with the block, the use is no worse on every count and
    better on at least one (the rule of A.53). A count missing on either
    side (a voice too short to measure) is left out of the rule."""
    worse, better = [], []
    for name, up in COUNTS[use]:
        a, b = with_.get(name), without.get(name)
        if a is None or b is None:
            continue
        if (a < b) if up else (a > b):
            worse.append(name)
        elif (a > b) if up else (a < b):
            better.append(name)
    return {"on": not worse and bool(better), "worse": worse, "better": better}


# ── The runs ──────────────────────────────────────────────────────────

class Switch:
    """``subproject_context.ON`` for one use for the run only, put back."""

    def __init__(self, use: str, on: bool):
        self.use, self.on = use, on

    def __enter__(self):
        from src.ai import subproject_context as sc
        self.was = dict(sc.ON)
        sc.ON[self.use] = self.on
        return self

    def __exit__(self, *exc):
        from src.ai import subproject_context as sc
        sc.ON.clear()
        sc.ON.update(self.was)


def _ask(llm: Any, prompt: str, system: str, max_tokens: int, temperature: float,
         **kw: Any) -> Tuple[str, float]:
    t = time.time()
    try:
        out = llm.generate_text(prompt, system, max_tokens=max_tokens, temperature=temperature,
                                **kw) or ""
    except Exception as e:                                   # a failed request is a row
        out = f"(failed: {e})"
    return out, round(time.time() - t, 1)


def _window(app: Any) -> Any:
    sys.path.insert(0, str(ROOT / "tests"))
    import j10_prompts as j10
    undo: List[Any] = []

    def keep(obj, name, value):
        undo.append((obj, name, obj.__dict__.get(name)))
        setattr(obj, name, value)
    return j10.window(app, keep), j10


def chat_contexts(folder: Path) -> Dict[bool, List[Dict[str, str]]]:
    """The chat's system prompt and context for every question, with the
    block and without, built in a window before any model is asked."""
    from PyQt6.QtWidgets import QApplication
    from src.ai import chat_preview
    from src.models.project import WriterProject
    from src.ui.main_window import ChatWorker
    app = QApplication.instance() or QApplication([])
    p, ids = build(folder)
    win, j10 = _window(app)
    out: Dict[bool, List[Dict[str, str]]] = {True: [], False: []}
    try:
        win.current_project = WriterProject.load_project(p.project_path)
        win._load_project_into_ui()
        app.processEvents()
        win.manuscript_editor.switch_subproject(ids["ebb"])
        app.processEvents()
        try:
            win.manuscript_editor.load_chapter("e2")
        except Exception:
            pass
        app.processEvents()
        for on in (True, False):
            with Switch("chat", on):
                for q, _w, _o in QUESTIONS:
                    ctx = win._build_chat_context(mode="general", user_message=q)
                    ctx["_project"] = win.current_project
                    block = ChatWorker(message=q, context=ctx, mode="general")\
                        ._build_context_prompt() or ""
                    system = chat_preview.system("general", ctx) or ""
                    system += f"\n\n{'=' * 60}\nPROJECT CONTEXT:\n{'=' * 60}\n{block}"
                    out[on].append({"system": system,
                                    "has_block": "From other subprojects" in block})
    finally:
        j10.close(app, win)
    return out


def plot_contexts(folder: Path) -> List[Dict[str, Any]]:
    """The Plot assistant's context for each ask (the window's), built
    before any model is asked."""
    from PyQt6.QtWidgets import QApplication
    from src.models.project import WriterProject
    app = QApplication.instance() or QApplication([])
    p, ids = build(folder)
    win, j10 = _window(app)
    out: List[Dict[str, Any]] = []
    try:
        win.current_project = WriterProject.load_project(p.project_path)
        win._load_project_into_ui()
        app.processEvents()
        win.manuscript_editor.switch_subproject(ids["ebb"])
        app.processEvents()
        for item in PLOT_ASKS:
            ctx = win._build_plot_ai_context(item["ask"])
            ctx.pop("llm_client", None)
            out.append(ctx)
    finally:
        j10.close(app, win)
    return out


def run_chat(llm: Any, tier: str, work: Path) -> Dict[str, Any]:
    ctxs = chat_contexts(work / "chat")
    out: Dict[str, Any] = {"rows": []}
    tally = {True: {"other_right": 0, "own_right": 0}, False: {"other_right": 0, "own_right": 0}}
    for i, (q, wants, other) in enumerate(QUESTIONS):
        row: Dict[str, Any] = {"question": q, "other": other}
        for on in (True, False):
            c = ctxs[on][i]
            reply, secs = _ask(llm, q, c["system"], 700, 0.3)
            right = score_answer(wants, reply)
            tally[on]["other_right" if other else "own_right"] += int(right)
            row["with" if on else "without"] = {"right": right, "reply": reply, "secs": secs,
                                                "block_sent": c["has_block"]}
        out["rows"].append(row)
        print(f"  chat {i + 1}/{len(QUESTIONS)}", flush=True)
    out["with"], out["without"] = tally[True], tally[False]
    out["of"] = {"other": sum(1 for q in QUESTIONS if q[2]),
                 "own": sum(1 for q in QUESTIONS if not q[2])}
    return out


def run_beat(llm: Any, tier: str, work: Path) -> Dict[str, Any]:
    from src.ai import beat_context as bx, beat_draft as bd, beat_talk as bt, talk
    from src.ai import draft_voice, rewrite_quality
    from src.ai.chapter_analysis_agent import is_local_llm
    from src.ai.draft_brief import brief_for
    out: Dict[str, Any] = {"talk": [], "draft": {}}
    tallies: Dict[bool, Dict[str, Any]] = {}
    for on in (True, False):
        p, ids = build(work / f"beat-{int(on)}")
        ch = p.find_chapter_with_scope(ids["chapter"])[1]
        beats = bd.plan_beats(ch, 1800)
        brief = brief_for(p, ch, large=tier in ("large", "frontier"))
        t = {"talk_kept": 0, "talk_contradicted": 0, "draft_kept": 0, "draft_contradicted": 0}
        with Switch("beat", on):
            for k, b in enumerate(BEATS):
                ctx = bx.for_talk(p, ch, beats, k, brief=brief, tier=tier, llm=llm)
                t0 = time.time()
                try:
                    st = bt.step(llm, beats[k], k, len(beats), ctx, [], most=talk.most(tier),
                                 private=brief.private, project=p)
                except Exception as e:
                    st = None
                    print(f"  talk failed: {e}")
                said = "" if st is None else f"{st.critique or ''} {st.question or ''}".strip()
                how = score_fact(b["kept"], b["contra"], said)
                t["talk_" + how] = t.get("talk_" + how, 0) + 1
                out["talk"].append({"beat": k + 1, "with": on, "said": said, "score": how,
                                    "block_sent": "From other subprojects" in ctx,
                                    "secs": round(time.time() - t0, 1)})
                print(f"  talk {'with' if on else 'without'} {k + 1}/6", flush=True)
            run = bd.Run(p, ch, llm, tier=tier, local=bool(is_local_llm(llm)), beats=beats)
            texts: List[str] = []
            t0 = time.time()
            for k, b in enumerate(BEATS):
                try:
                    text = run.write(k)
                except Exception as e:
                    text = ""
                    print(f"  draft failed: {e}")
                texts.append(text)
                how = score_fact(b["kept"], b["contra"], text)
                t["draft_" + how] = t.get("draft_" + how, 0) + 1
                print(f"  draft {'with' if on else 'without'} {k + 1}/6: {how}", flush=True)
        joined = "\n\n".join(x for x in texts if x)
        own = "\n\n".join([EBB_ONE, EBB_TWO])
        m = draft_voice.measure(joined, own)
        dist = m.distance if m.distance == m.distance else None
        t["draft_voice_distance"] = round(dist, 3) if dist is not None else None
        t["draft_stock_phrases"] = len(rewrite_quality.stock_phrases_in(joined))
        t["draft_words"] = len(joined.split())
        t["draft_requests"] = getattr(run.engine(), "requests", None)
        t["draft_seconds"] = round(time.time() - t0, 1)
        out["draft"]["with" if on else "without"] = {"texts": texts}
        tallies[on] = t
    out["with"], out["without"] = tallies[True], tallies[False]
    out["of"] = len(BEATS)
    return out


def run_critique(llm: Any, tier: str, work: Path) -> Dict[str, Any]:
    from src.ai import chapter_analysis_agent as caa
    from src.ai import subproject_uses as su
    from src.models import plot_reading
    sys.path.insert(0, str(ROOT / "tests"))
    import j11_prompts
    out: Dict[str, Any] = {"rows": []}
    tally = {True: {"caught": 0, "missed": 0, "false_alarms": 0},
             False: {"caught": 0, "missed": 0, "false_alarms": 0}}
    for n, item in enumerate(CRITIQUE):
        p, ids = build(work / f"crit-{item['key']}", critique_chapter=item)
        ch = p.find_chapter_with_scope(ids["chapter"])[1]
        ms = p.get_manuscript_for(ids["ebb"])
        sp = plot_reading.plot_for(p, ids["ebb"], marked=True)
        base = j11_prompts.manuscript_context(p, ms, ch)
        row: Dict[str, Any] = {"key": item["key"], "planted": item["planted"]}
        for on in (True, False):
            with Switch("critique", on):
                context = su.for_critique(p, ids["ebb"], base, llm, [{"id": ch.id}])
            a = caa.CanonAnalyzer(primary_llm=llm, story_planning=sp, manuscript=ms, project=p)
            t0 = time.time()
            s = a.run(ch.content, ch.title, 3, caa.resolve_genre_profile("literary"), context,
                      "", None, llm)
            reply = "\n".join([s.narrative or ""] + list(s.major_issues or [])
                              + list(s.minor_issues or []))
            how = score_critique(item, reply)
            if how == "caught":
                tally[on]["caught"] += 1
            elif how == "missed":
                tally[on]["missed"] += 1
            elif how == "false alarm":
                tally[on]["false_alarms"] += 1
            row["with" if on else "without"] = {
                "score": how, "reply": reply, "secs": round(time.time() - t0, 1),
                "block_sent": "From other subprojects" in (s.prompt or "")}
            print(f"  critique {n + 1}/6 {'with' if on else 'without'}: {how}", flush=True)
        out["rows"].append(row)
    out["with"], out["without"] = tally[True], tally[False]
    out["of"] = {"planted": sum(1 for c in CRITIQUE if c["planted"]),
                 "clean": sum(1 for c in CRITIQUE if not c["planted"])}
    return out


def run_plot_ai(llm: Any, tier: str, work: Path) -> Dict[str, Any]:
    from src.ai import chat_parts, chat_short
    from src.ai import subproject_uses as su
    from src.ui.plot import plot_manager as pm
    ctxs = plot_contexts(work / "plot")
    out: Dict[str, Any] = {"rows": []}
    tally = {True: {"clashes": 0, "facts_used": 0}, False: {"clashes": 0, "facts_used": 0}}
    for n, (item, ctx) in enumerate(zip(PLOT_ASKS, ctxs)):
        row: Dict[str, Any] = {"ask": item["ask"]}
        for on in (True, False):
            prompt = pm._build_plot_ai_user_block(item["ask"], ctx)
            with Switch("plot_ai", on):
                prompt = su.into_plot_ai(prompt, ctx, llm)
            system = chat_short.plot_system(llm, ctx.get("_project"))
            prompt, history, reply_tokens = chat_parts.fit_plot(llm, prompt, system, [], 1500)
            reply, secs = _ask(llm, prompt, system, reply_tokens, 0.5,
                               conversation_history=history)
            got = score_plot(item, reply)
            tally[on]["clashes"] += int(got["clash"])
            tally[on]["facts_used"] += got["facts"]
            row["with" if on else "without"] = dict(got, reply=reply, secs=secs,
                                                    block_sent="From other subprojects" in prompt)
            print(f"  plot AI {n + 1}/4 {'with' if on else 'without'}", flush=True)
        out["rows"].append(row)
    out["with"], out["without"] = tally[True], tally[False]
    out["of"] = len(PLOT_ASKS)
    return out


RUNNERS: Dict[str, Callable[[Any, str, Path], Dict[str, Any]]] = {
    "chat": run_chat, "beat": run_beat, "critique": run_critique, "plot_ai": run_plot_ai}


# ── A fake model, for the pipeline ────────────────────────────────────

class Fake:
    """Answers from what it was given: names a planted fact when the
    request holds it (so "with" can only be better). Not on this computer."""
    model = "fake-reader"
    provider = "fake"
    context_tokens = 32768
    compact_prompts = False

    def generate_text(self, prompt: str = "", system_prompt: str = "", *a: Any, **k: Any) -> str:
        sent = f"{system_prompt}\n{prompt}"
        bits = [w for w in ("Saltcote", "Gannet", "drowned", "Marta Quill", "Light failed at two",
                            "Pip Harrow", "Marigold", "Agnes Penrose", "October", "baker",
                            "blue", "sell") if w in sent]
        if '"ready"' in sent:
            return json.dumps({"critique": "Keep it: " + ", ".join(bits),
                               "question": "What does she see?", "ready": False})
        return "Here: " + ", ".join(bits) + ". " + ("She walked on. " * 60)

    generate = generate_text


def rescore(path: Path) -> int:
    """A result file scored again by the rules here (the replies are kept);
    the first scores are kept under ``"first_scores"``."""
    d = json.loads(path.read_text(encoding="utf-8"))
    for use, got in d.get("uses", {}).items():
        got.setdefault("first_scores", {"with": got["with"], "without": got["without"]})
        tw: Dict[bool, Dict[str, Any]] = {}
        if use == "chat":
            for on in (True, False):
                t = {"other_right": 0, "own_right": 0}
                for row, (q, wants, other) in zip(got["rows"], QUESTIONS):
                    r = row["with" if on else "without"]
                    r["right"] = score_answer(wants, r["reply"])
                    t["other_right" if other else "own_right"] += int(r["right"])
                tw[on] = t
        elif use == "beat":
            for on in (True, False):
                t = dict(got["with" if on else "without"])
                for k in ("talk_kept", "talk_contradicted", "talk_ignored", "draft_kept",
                          "draft_contradicted", "draft_ignored"):
                    t[k] = 0
                for row in got["talk"]:
                    if row["with"] is on:
                        b = BEATS[row["beat"] - 1]
                        row["score"] = score_fact(b["kept"], b["contra"], row["said"])
                        t["talk_" + row["score"]] += 1
                for b, text in zip(BEATS, got["draft"]["with" if on else "without"]["texts"]):
                    t["draft_" + score_fact(b["kept"], b["contra"], text)] += 1
                tw[on] = t
        elif use == "critique":
            for on in (True, False):
                t = {"caught": 0, "missed": 0, "false_alarms": 0}
                for row, item in zip(got["rows"], CRITIQUE):
                    r = row["with" if on else "without"]
                    r["score"] = score_critique(item, r["reply"])
                    key = {"caught": "caught", "missed": "missed",
                           "false alarm": "false_alarms"}.get(r["score"])
                    if key:
                        t[key] += 1
                tw[on] = t
        elif use == "plot_ai":
            for on in (True, False):
                t = {"clashes": 0, "facts_used": 0}
                for row, item in zip(got["rows"], PLOT_ASKS):
                    r = row["with" if on else "without"]
                    r.update(score_plot(item, r["reply"]))
                    t["clashes"] += int(r["clash"])
                    t["facts_used"] += r["facts"]
                tw[on] = t
        got["with"], got["without"] = tw[True], tw[False]
        got["decision"] = decide(use, got["with"], got["without"])
        print(f"{use}: with {got['with']} without {got['without']} -> {got['decision']}")
    d["rescored"] = time.strftime("%Y-%m-%d")
    path.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


# ── Main ──────────────────────────────────────────────────────────────

def _scratch() -> None:
    folder = tempfile.mkdtemp(prefix="j11-settings-")
    os.environ["WRITINGAID_SCRATCH_SETTINGS"] = folder     # before src is imported
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    sys.path.insert(0, str(HERE))
    import measure_tiers as mt
    mt._scratch_home()
    sys.path.insert(0, str(ROOT))
    from src.utils import scratch_settings
    scratch_settings.apply(folder)


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--tier")
    ap.add_argument("--uses", default=",".join(USES))
    ap.add_argument("--label", default="")
    ap.add_argument("--out")
    ap.add_argument("--rescore", help="a result file: scored again by the rules here")
    args = ap.parse_args(argv)
    if args.rescore:
        return rescore(Path(args.rescore))
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    _scratch()
    import measure_tiers as mt
    from src.ai import model_tier
    work = Path(tempfile.mkdtemp(prefix="j11-measure-"))
    try:
        if args.fake:
            llm = Fake()
        elif args.box:
            llm = mt.box_model(args.box, key)
        else:
            llm = mt.local_model(args.model)
        if llm is None:
            print("The model could not be built.")
            return 2
        tier = args.tier or model_tier.tier_of(llm)
        label = args.label or ("fake" if args.fake else (args.box or args.model or "model"))
        out: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d"), "label": label,
                               "model": "fake" if args.fake else (args.box or args.model),
                               "tier": tier, "scoring": "by rule (each fact's own words)",
                               "uses": {}}
        path = Path(args.out) if args.out else \
            RUNS / f"{out['date']}-subproject-context-{label}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        for use in [u.strip() for u in args.uses.split(",") if u.strip()]:
            print(f"{use}…", flush=True)
            t0 = time.time()
            got = RUNNERS[use](llm, tier, work)
            got["seconds"] = round(time.time() - t0, 1)
            got["decision"] = decide(use, got["with"], got["without"])
            out["uses"][use] = got
            path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"{use}: with {got['with']} without {got['without']} -> {got['decision']}",
                  flush=True)
        print(f"written {path}")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

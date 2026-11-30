"""C.1: the harness's screens for the Tests tab.

A small Novel sample (two chapters, Mara and Jonah with notes and lines in
the first chapter) and the Journalism sample. Drawn, not counted (rule 13:
Write's counts are "write"'s, the Tests tab's contents are reported beside
it as ``write_ribbon``; the Companion's Tests heading shows only once a
test has been run):

* ``tests_results_novel``: Write ▸ Tests, the passage highlighted, Details
  open on Tests with what the app shows without a model: Emotion's scan,
  Personality's notes and measures, Lines out of voice, and Test an
  emotion's "needs a model";
* ``tests_model_novel``: the same with a stand-in model's results (no model
  is run): an emotion reading with Go to and Right · Not right, three test
  lines with Sounds like them · Doesn't · Copy · Keep, a run under way with
  Cancel, and a failed model's plain result with Try again · Change…;
* ``tests_true_story``: Write ▸ Tests in a Journalism project: the
  character tests hidden, and why.
* ``tests_results_many`` (D.15): six results as cards, one of them a test
  under way and one "needs a model": the newest open, the next two folded
  to a line, three behind Earlier (3) ▸.
* ``companion_results`` (D.19): the Companion's Results view with Review's
  cards (a stand-in model's Writing hints, open, with Go to and Open in the
  Critique ▸; the style issues, folded) above two tests.
* ``second_reading_novel`` (L.4): one Emotion card read by two stand-in models,
  the larger first, the other under Also read by, its differs and two models
  say, and Ask another model ▾. Drawn, not counted.
* ``read_once_novel`` (L.5): no model; Tone shows the stand-in box's stored
  reading of the scene ("From an earlier reading · critic, …") above the
  scan, and Hook and opening's stored reading "from before your changes"
  with Read again. Drawn, not counted.

``write_tests`` (Write with the Tests tab shown) is one of the harness's
``RIBBON_SCREENS``.

Added by C.2 (drawn, not counted: Chat is counted as
"assistant" in its General mode, and the interview's panel shows only in
the Interview mode):

* ``interview_novel``: Write ▸ Tests beside Chat in Interview
  mode with Mara, as she is at the end of chapter 2: a stand-in model's
  answers (no model is run), one marked "this goes against", one saved to
  her page, an out-of-character answer, and one under way with Cancel;
* ``interview_no_model``: the same with no model: the plain line, her
  notes and her lines.

Added by C.4 (drawn, not counted: the Companion's Tests heading shows only
once a test has been run; 🗣 Voice ▾ gains one entry, reported beside
"write" as ``write_ribbon``):

* ``who_said_it_novel``: Write ▸ Tests, the cursor in a scene, Details open
  on Tests: Who said it? by a stand-in model (no model is run: each line
  with the chosen and the tagged speaker, "mistaken for", the "sound alike"
  note with Right · Not right, the scan's figure beside it), your own score
  from Try it yourself beside the scan's and the model's, and the scan's
  card with Try it yourself and Keep the score;
* ``who_try_novel``: the same scene during Try it yourself: the lines with
  the names hidden, some picked, Show the answers.

Added by C.5 (drawn, not counted: the Companion's Tests heading shows only
once a test has been run; the Tests tab gains 🎬 Scene ▾, reported beside
"write" as ``write_ribbon``):

* ``whose_head_novel``: Write ▸ Tests with 🎬 Scene ▾, the cursor in a
  scene whose plan says Mara, Details open on Tests: Whose head? by a
  stand-in model (no model is run: the strip, a slip with Right · Not
  right · Meant, the line "planned: Mara · this scene: …"), the book
  check's stored reading ("from the book check") and the scan's card;
* ``whose_head_no_plan``: the same scene with no point of view in the plan
  and no model: the plain line and the scan's notes of thought verbs on
  two characters.

Added by C.6 (drawn, not counted: 🎬 Scene ▾ gains Cold read, reported
beside "write" as ``write_ribbon``; a true story's 📄 Passage ▾ is reported
for its kind):

* ``cold_read_novel``: Write ▸ Tests, the cursor in a scene, Details open on
  Tests: Cold read by a stand-in model (no model is run: WHO beside the
  notes, WHERE and WHEN beside the plan, NEXT "a first reader sees this
  coming", UNCLEAR with Go to and Right · Not right, Copy for a reader) and
  the scan's card (a new name);
* ``cold_read_journalism``: Write ▸ Tests in a Journalism project: the
  character tests hidden, 📄 Passage ▾, and Cold read's scan on an article.

Added by C.7 (drawn, not counted: 🎬 Scene ▾ gains Wants and subtext, reported
beside "write" as ``write_ribbon``):

* ``wants_subtext_novel``: Write ▸ Tests, the cursor in an exchange, Details
  open on Tests: Wants and subtext by a stand-in model (one line per speaker
  with Right · Not right, the gap's words and the TURN with Go to, WANTS
  beside the goal in their notes) and the card without a model (the goals,
  each one's share of the words, a question left unanswered, a change of
  subject, a line that trails off).

Added by C.8 (drawn, not counted: 🎬 Scene ▾ gains Tone, first, reported
beside "write" as ``write_ribbon``; a true story's 📄 Passage ▾ gains it too):

* ``tone_novel``: Write ▸ Tests, the scene highlighted, Details open on
  Tests: Tone by a stand-in model (the tone and strength, what sets it with
  Go to, the strip of the paragraphs with its turn, what pulls against it,
  "reads as eerie; your plan says lighthearted" with Right · Not right, and
  the characters' line from a kept Emotion reading) and the scan's card;
* ``tone_journalism``: Write ▸ Tests in a Journalism project: 📄 Passage ▾
  with Tone and Cold read, and Tone's scan on an article with no tone in its
  plan ("Set a tone in the part's plan to compare").

Added by C.9 (drawn, not counted: 🎬 Scene ▾ gains a line "this chapter" and
Who knows what, reported beside "write" as ``write_ribbon``):

* ``who_knows_novel``: Write ▸ Tests, Details open on Tests: Who knows what
  by a stand-in model (Knows · Doesn't know · Assumes with Go to, a false
  belief, an assumption about Jonah, a "too soon" note with Right · Not
  right · Meant and ＋ Note who knows…, the reader's irony) and the card
  without a model (May know, Wasn't there with who was there, your notes,
  Speaks of it);
* ``who_knows_no_facts``: the same chapter in a project the book check has
  never read with a model: the line saying where the facts come from, your
  notes and ＋ Note who knows….

Added by C.13 (drawn, not counted: 🗣 Voice ▾ gains Say it aloud, reported
beside "write" as ``write_ribbon``; a true story's row gains the button
🗣 Say it aloud, reported for its kind):

* ``say_aloud_novel``: Write ▸ Tests, the scene highlighted, Details open
  on Tests: Say it aloud on the spoken lines (a line out of breath with Go
  to and Right · Not right, the longest stretch without a breath, per
  speaker, ☐ Read the narration too);
* ``say_aloud_podcast``: the same on a script, as it is heard (cues and
  labels left out), at the project's pace;
* ``say_aloud_journalism``: Write ▸ Tests in a Journalism project: the
  character tests hidden, 🗣 Say it aloud and 📄 Passage ▾, and its card.

Added by C.11 (drawn, not counted: 🎬 Scene ▾ gains Senses, after Tone,
reported beside "write" as ``write_ribbon``; a true story's 📄 Passage ▾
gains it too):

* ``senses_novel``: Write ▸ Tests, the scene highlighted, Details open on
  Tests: Senses by a stand-in model (a bar per sense, never used here, the
  paragraphs' strip, the words with Go to, figures of speech not counted)
  and the scan's card beside the whole manuscript (asked for);
* ``senses_journalism``: Write ▸ Tests in a Journalism project: 📄 Passage ▾
  with Tone, Senses and Cold read, and Senses' scan on an article.

Added by C.14 (drawn, not counted: 🎬 Scene ▾ gains Check against the facts,
after Who knows what, reported beside "write" as ``write_ribbon``; hidden in
a true story):

* ``facts_novel``: Write ▸ Tests, the scene highlighted, Details open on
  Tests: Check against the facts by a stand-in model (Goes against with the
  passage's words and the fact's own, Right · Not right · Meant, This passage
  establishes) and the scans' card (Differs from their page, Touches a fact);
* ``facts_book_check``: the same scene once the book check has read the
  chapter as it is now: its Continuity findings, "from the book check", with
  no new reading.

Added by C.12 (drawn, not counted: 🗣 Voice ▾ gains Whose narration?, before
Say it aloud, reported beside "write" as ``write_ribbon``; hidden in a true
story):

* ``whose_narration_novel``: Write ▸ Tests in a novel told by Mara and Jonah,
  Details open on Tests: Whose narration? by a stand-in model (This passage,
  the figure beside chance, "Mara's and Jonah's chapters read alike" with
  Right · Not right, each passage with Go to) and the scan's card;
* ``whose_narration_try``: its Try it yourself, the passages with the names
  hidden, two picked.

Added by C.16 (drawn, not counted: 👁 Reader ▾ gains Pacing and tension, after
Hook and opening, reported beside "write" as ``write_ribbon``; "Pacing" in an
article):

* ``pacing_tension_novel``: Write ▸ Tests, the cursor in the first scene,
  Details open on Tests: Pacing and tension by a stand-in model (the
  measures beside the chapter's and the manuscript's, the strip with its
  tension row, the peak, a lull with Right · Not right, the shape) and the
  second scene's card "from the tension curve", with no new reading;
* ``pacing_tension_podcast``: the measures of a script, in seconds at the
  project's pace, with Open the pacing map;
* ``pacing_tension_journalism``: Write ▸ Tests in a Journalism project:
  👁 Reader ▾ ▸ Pacing, the measures only (no tension reading).

Added by C.17 (drawn, not counted: 👁 Reader ▾ gains Reader engagement, after
Pacing and tension, reported beside "write" as ``write_ribbon``):

* ``reader_engagement_novel``: Write ▸ Tests, the cursor in the scene, Details
  open on Tests: Reader engagement by a stand-in model (the strip of held,
  drifted and skimmed, the best line, a Lost me with Right · Not right, the
  pull beside the book check's pull for the chapter) and the scan's card
  (where a reader may drift, what the text shows);
* ``reader_engagement_podcast``: the scan's card on a script, "one
  listener's view";
* ``reader_engagement_journalism``: Write ▸ Tests in a Journalism project:
  👁 Reader ▾ after 📄 Passage ▾, and Reader engagement's scan.

Added by C.18 (drawn, not counted: 👁 Reader ▾ gains Setups and payoffs, after
Reader engagement, reported beside "write" as ``write_ribbon``):

* ``setups_payoffs_novel``: Write ▸ Tests, the cursor in the fourth chapter,
  Details open on Tests: Setups and payoffs by a stand-in model (what it sets
  up, each looked ahead: "returns in chapter 9", one not returned to with
  Right · Not right · Meant; what it pays off, with Open), the book check's
  reading beside, and the scan's card (returns here, comes back later);
* ``setups_payoffs_podcast``: the scan's card on an episode, with the promises
  (one returned to from episode 1, one made here);
* ``setups_payoffs_journalism``: Write ▸ Tests in a Journalism project:
  👁 Reader ▾ ▸ Setups and payoffs' scan.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREENS: Dict[str, Tuple[str, str]] = {
    "tests_results_novel": ("page", "Write ▸ Tests with Details open on Tests: the results "
                                    "without a model (C.1)"),
    "tests_model_novel": ("page", "Write ▸ Tests with Details open on Tests: a stand-in "
                                  "model's results, a run under way, a failed model (C.1)"),
    "tests_true_story": ("page", "Write ▸ Tests in a Journalism project: the character tests "
                                 "hidden, and why (C.1)"),
    "tests_results_many": ("page", "Write ▸ Tests with the Companion on Tests: six results as "
                                   "cards, one running and one needing a model; the newest "
                                   "open, two folded, three behind Earlier (D.15)"),
    "second_reading_novel": ("page", "Write ▸ Tests with the Companion on Results: Emotion "
                                     "read by two stand-in models on one card, the larger "
                                     "first, the other under Also read by, differs and two "
                                     "models say, and Ask another model ▾ (L.4)"),
    "read_once_novel": ("page", "Write ▸ Tests with no model: Tone shows the server's "
                                "stored reading of the scene, headed From an earlier "
                                "reading, above the scan; Hook and opening's reading from "
                                "before your changes, with Read again (L.5)"),
    "companion_results": ("page", "Write with the Companion on Results: Review's cards (a "
                                  "stand-in model's Writing hints, the style issues) above two "
                                  "tests (D.19)"),
    "interview_novel": ("page", "Chat in Interview mode beside Write ▸ Tests: a "
                                "stand-in model's answers, a fact check, Save to their page "
                                "(C.2)"),
    "interview_no_model": ("page", "Chat in Interview mode with no model: the plain "
                                   "line, the character's notes and lines (C.2)"),
    "who_said_it_novel": ("page", "Write ▸ Tests with Details open on Tests: Who said it? by a "
                                  "stand-in model, your score and the scan's (C.4)"),
    "who_try_novel": ("page", "Write ▸ Tests with Details open on Tests: Who said it?'s Try it "
                              "yourself, the names hidden (C.4)"),
    "whose_head_novel": ("page", "Write ▸ Tests with Details open on Tests: Whose head? by a "
                                 "stand-in model, from the book check, and the scan (C.5)"),
    "whose_head_no_plan": ("page", "Write ▸ Tests with Details open on Tests: Whose head? with "
                                   "no planned point of view and no model (C.5)"),
    "cold_read_novel": ("page", "Write ▸ Tests with Details open on Tests: Cold read by a "
                                "stand-in model beside your material, and the scan (C.6)"),
    "cold_read_journalism": ("page", "Write ▸ Tests in a Journalism project: 📄 Passage ▾ and "
                                     "Cold read's scan (C.6)"),
    "wants_subtext_novel": ("page", "Write ▸ Tests with Details open on Tests: Wants and "
                                    "subtext by a stand-in model, and without a model (C.7)"),
    "tone_novel": ("page", "Write ▸ Tests with Details open on Tests: Tone by a stand-in model "
                           "beside your plan, and the scan (C.8)"),
    "tone_journalism": ("page", "Write ▸ Tests in a Journalism project: 📄 Passage ▾ and Tone's "
                                "scan (C.8)"),
    "who_knows_novel": ("page", "Write ▸ Tests with Details open on Tests: Who knows what by a "
                                "stand-in model, and without a model (C.9)"),
    "who_knows_no_facts": ("page", "Write ▸ Tests with Details open on Tests: Who knows what "
                                   "with no facts recorded: your notes and the button (C.9)"),
    "say_aloud_novel": ("page", "Write ▸ Tests with Details open on Tests: Say it aloud on the "
                                "spoken lines, with the narration's tick (C.13)"),
    "say_aloud_podcast": ("page", "Write ▸ Tests in a Podcast project with Details open on "
                                  "Tests: Say it aloud on a script as it is heard (C.13)"),
    "say_aloud_journalism": ("page", "Write ▸ Tests in a Journalism project: 🗣 Say it aloud "
                                     "beside 📄 Passage ▾, and its card (C.13)"),
    "senses_novel": ("page", "Write ▸ Tests with Details open on Tests: Senses by a stand-in "
                             "model, and the scan beside the whole manuscript (C.11)"),
    "senses_journalism": ("page", "Write ▸ Tests in a Journalism project: 📄 Passage ▾ and "
                                  "Senses' scan (C.11)"),
    "facts_novel": ("page", "Write ▸ Tests with Details open on Tests: Check against the facts "
                            "by a stand-in model, and the scans (C.14)"),
    "facts_book_check": ("page", "Write ▸ Tests with Details open on Tests: Check against the "
                                 "facts from the book check, with no new reading (C.14)"),
    "whose_narration_novel": ("page", "Write ▸ Tests with Details open on Tests: Whose "
                                      "narration? by a stand-in model, and the scan (C.12)"),
    "whose_narration_try": ("page", "Write ▸ Tests with Details open on Tests: Whose "
                                    "narration?'s Try it yourself, the names hidden (C.12)"),
    "hook_opening_novel": ("page", "Write ▸ Tests with Details open on Tests: 👁 Reader ▾'s "
                                   "Hook and opening by a stand-in model, and the scan, on "
                                   "the second chapter's opening (C.15)"),
    "hook_opening_podcast": ("page", "Write ▸ Tests in a Podcast project with Details open on "
                                     "Tests: Hook and opening on a script's first 30 seconds "
                                     "(C.15)"),
    "hook_opening_journalism": ("page", "Write ▸ Tests in a Journalism project: 👁 Reader ▾ "
                                        "after 📄 Passage ▾, and Hook and opening's scan "
                                        "(C.15)"),
    "pacing_tension_novel": ("page", "Write ▸ Tests with Details open on Tests: Pacing and "
                                     "tension by a stand-in model, the tension curve's own "
                                     "reading of the other scene, and the measures (C.16)"),
    "pacing_tension_podcast": ("page", "Write ▸ Tests in a Podcast project with Details open "
                                       "on Tests: Pacing and tension in seconds (C.16)"),
    "pacing_tension_journalism": ("page", "Write ▸ Tests in a Journalism project: 👁 Reader ▾ "
                                          "▸ Pacing, the measures only (C.16)"),
    "reader_engagement_novel": ("page", "Write ▸ Tests with Details open on Tests: Reader "
                                        "engagement by a stand-in model beside the book "
                                        "check's pull, and the scan (C.17)"),
    "reader_engagement_podcast": ("page", "Write ▸ Tests in a Podcast project with Details "
                                          "open on Tests: Reader engagement's scan (C.17)"),
    "reader_engagement_journalism": ("page", "Write ▸ Tests in a Journalism project: 👁 Reader "
                                             "▾ ▸ Reader engagement's scan (C.17)"),
    "setups_payoffs_novel": ("page", "Write ▸ Tests with Details open on Tests: Setups and "
                                     "payoffs by a stand-in model, looked ahead, beside the book "
                                     "check's reading, and the scan (C.18)"),
    "setups_payoffs_podcast": ("page", "Write ▸ Tests in a Podcast project with Details open on "
                                       "Tests: Setups and payoffs' scan and the promises (C.18)"),
    "setups_payoffs_journalism": ("page", "Write ▸ Tests in a Journalism project: 👁 Reader ▾ ▸ "
                                          "Setups and payoffs' scan (C.18)"),
}

# C.12: two narrators, each told their own way.
_NARR_PLACES = ["pier", "harbour", "lane", "chapel", "market", "boathouse", "station",
                "orchard", "bridge", "quay", "mill", "lighthouse"]


def _narr_mara(seed: int, n: int = 14) -> str:
    out = []
    for i in range(n):
        p = _NARR_PLACES[(seed + i) % 12]
        out.append(f"I walk to the {p}. The fog is low. I can't see the boats. Where are "
                   f"they? I wait. The water slaps the stones. I count to ten. Nothing "
                   f"moves. I don't like it. I hold the rope tight.")
    return "\n".join(out)


def _narr_jonah(seed: int, n: int = 10) -> str:
    out = []
    for i in range(n):
        p = _NARR_PLACES[(seed + i) % 12]
        out.append(f"Jonah had walked along the {p} for the better part of an hour, and the "
                   f"fog, which had come in slowly over the water during the afternoon, had "
                   f"settled so thickly around the lamps that he could scarcely make out the "
                   f"wall. He remembered, with a certain reluctance, that his father had "
                   f"warned him of such evenings. He waited patiently, considering what "
                   f"ought to be done, and resolved at last that he would return before the "
                   f"light failed entirely.")
    return "\n".join(out)


def _narration(h: Any, name: str):
    """C.12: Whose narration? in a novel told by Mara and Jonah."""
    from PyQt6.QtGui import QTextCursor
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import whose_narration as wn
    from src.ui import tests_cards, tests_tab, who_card
    app = QApplication.instance()
    p = _novel()
    Chapter = type(p.manuscript.chapters[0])
    texts = [("Mara", _narr_mara(1)), ("Jonah", _narr_jonah(2)), ("Mara", _narr_mara(3)),
             ("Jonah", _narr_jonah(4)), ("Mara", _narr_mara(5))]
    titles = ["Low Tide", "The Wall", "The Pier", "The Lamps", "The Fog"]
    chapters = []
    for i, ((who, text), title) in enumerate(zip(texts, titles), 1):
        ch = Chapter(id=f"c{i}", number=i, title=title, content=text)
        ch.planning.pov_character = who
        chapters.append(ch)
    p.manuscript.chapters = chapters
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    ed = _editor(h, p, chapters[-1])
    c = QTextCursor(ed.editor.document())
    c.setPosition(10)
    ed.editor.setTextCursor(c)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        scan = tests_tab.run(ed, ct.NARRATION)
    finally:
        ct.choice = real_choice
    panel = ed.companion.panel
    if name == "whose_narration_try":
        tests_cards.on_link(panel, f"try:{scan['_id']}")
        rows = scan["items"]
        who_card.pick(panel, scan, rows[0]["n"], rows[0]["tagged"])
        who_card.pick(panel, scan, rows[1]["n"], "Jonah")
        tests_cards.reveal(ed)
        h._settle(app)
        return ed, ed
    passage = tests_tab.scene_of(ed)
    mat = wn.material(p, passage, chapters[-1], ed.editor.toPlainText())
    why = ["short, present tense", "long and looking back", "long sentences", "the questions",
           "past tense", "short, in the first person", "", "short"]
    other = {"Mara": "Jonah", "Jonah": "Mara"}
    for i, (r, w) in enumerate(zip(mat["rows"], why)):   # three taken for the other
        r["chosen"] = ("UNSURE" if i == 6 else other[r["tagged"]] if i in (1, 3, 5)
                       else r["tagged"])
        r["why"] = w
    mat["measured"] = list(mat["names"])
    mat["here"].update(chosen="Mara", why="short sentences, present tense",
                       compared=list(mat["names"]))
    model = "mlx-community/Cydonia-24B-v3.1-4bit"
    res = wn._result(ct.MODEL, passage, chapters[-1], mat, model=model)
    res["scan_score"] = scan["score"]
    tests_cards.add(ed, res, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed

# C.13: a forty-word line out of breath, and the same words in the narration.
ALOUD_FORTY = ("we walked down past the boats and the nets and the stone wall and the "
               "harbour office and the bait shop and the school and the long row of houses "
               "to the end of the pier where the light was")
ALOUD_PIER = ("The fog came in after supper.\n"
              f"\"{ALOUD_FORTY},\" Mara said.\n"
              "\"Fine,\" Jonah said. \"Six slick ships slipped out before dawn.\"\n"
              f"Then {ALOUD_FORTY}.\n")
ALOUD_SCRIPT = ("## Cold open\n"
                "[MUSIC: low strings]\n"
                "HOST: Last week the council voted to sell the pier for $40m and nobody came.\n"
                "GUEST: We had fifteen people at the meeting (most of them from the boat club) "
                "and fifteen percent of the town signed.\n"
                "[AD BREAK]\n"
                "GUEST: Six slick ships slipped out before dawn.\n")


def _aloud(h: Any, name: str):
    """C.13: Say it aloud on the highlighted scene."""
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import say_aloud as sa
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()
    if name in ("say_aloud_podcast", "say_aloud_journalism"):
        from kind_samples import build as sample
        from src.models import project_kind as pk
        kind = "podcast" if name == "say_aloud_podcast" else "journalism"
        folder = Path(tempfile.mkdtemp(prefix="tests_aloud_", dir=os.environ.get("HOME")))
        p = sample(kind, folder)
        pk.set_current(p)
        chapter = p.manuscript.chapters[0]
        if kind == "podcast":
            chapter.content = ALOUD_SCRIPT
            p.save_project(p.project_path)
        ed = _editor(h, p, chapter)
        ed.tests_row.sync()
        from src.ui import kind_words                # the kind's words, as the window gives them
        kind_words.install_filter()
        kind_words._STATE["active"] = True
        kind_words.relabel(ed)
    else:
        p = _novel()
        chapter = p.manuscript.chapters[1]
        chapter.content = ALOUD_PIER
        p.save_project(p.project_path)
        ed = _editor(h, p, chapter)
    _select_all(ed)
    try:
        res = tests_tab.run(ed, ct.ALOUD)
        if res is not None and res.get("items"):
            tests_cards.score(ed.companion.panel, res, "0.0", True)
    finally:
        sa.set_narration(False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed

# C.11: a scene with four senses, a figure of speech and a line of dialogue.
SENSES_PIER = ("The fog came in after supper. Mara watched the water from the end of the pier, "
               "where the lamp glinted on the wet stones.\n"
               "\"Can you smell the rain?\" Jonah asked.\n"
               "A bell rang somewhere below the boards, slow and muffled. The air reeked of "
               "diesel and old rope.\n"
               "She gave him a cold stare and pressed her palm to the rail.\n"
               "Then they walked home.\n")
SENSES_REPLY = "\n".join(f"{n} | {s}" for n, s in enumerate(
    ["SIGHT", "SIGHT", "TOUCH", "SOUND", "SOUND", "SOUND", "SMELL", "FIGURE", "SIGHT", "TOUCH"],
    1))


def _senses(h: Any, name: str):
    """C.11: Senses on the highlighted scene (a Novel), or on an article."""
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import senses as sn
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()
    if name == "senses_journalism":
        from kind_samples import build as sample
        from src.models import project_kind as pk
        folder = Path(tempfile.mkdtemp(prefix="tests_senses_", dir=os.environ.get("HOME")))
        p = sample("journalism", folder)
        pk.set_current(p)
        ed = _editor(h, p, p.manuscript.chapters[0])
        ed.tests_row.sync()
    else:
        p = _novel()
        chapter = p.manuscript.chapters[1]
        chapter.content = SENSES_PIER
        p.save_project(p.project_path)
        ed = _editor(h, p, chapter)
    _select_all(ed)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        res = tests_tab.run(ed, ct.SENSES)
    finally:
        ct.choice = real_choice
    if res is not None:
        tests_cards.on_link(ed.companion.panel, f"sensesall:{res['_id']}")
    if name == "senses_journalism":              # the kind's words, as the window gives them
        from src.ui import kind_words
        kind_words.install_filter()
        kind_words._STATE["active"] = True
        kind_words.relabel(ed)
    else:
        class _Stand:                                 # a stand-in model's answer
            model = "mlx-community/Cydonia-24B-v3.1-4bit"

            def generate_text(self, prompt, system_prompt="", **kw):
                return SENSES_REPLY
        got = sn.model_senses(_Stand(), p, tests_tab.passage_of(ed), ed.chapter)
        tests_cards.add(ed, got, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed

# C.14: a sold mare saddled again, and grey eyes beside a page's green ones.
FACTS_LOW = ("Mara mended the nets on the pier while Jonah watched the boats.\n"
             "They had sold the grey mare at the autumn fair to pay the rent.\n")
FACTS_PIER = ("At dawn Mara went out to the stable and saddled the grey mare.\n"
              "Mara pushed the hair from her face. Her grey eyes went to the window of the "
              "harbour office.\n"
              "Jonah came up the steps, laughing, with the post in his hand.\n")
FACTS_LEDGER = {"main": {"c1": {"facts": [
    {"subject": "Mara", "fact": "mends the nets on the pier",
     "quote": "Mara mended the nets on the pier"},
    {"subject": "grey mare", "fact": "was sold at the autumn fair to pay the rent",
     "quote": "They had sold the grey mare at the autumn fair to pay the rent"}]}}}
FACTS_REPLY = ("AGAINST: 2 | \"saddled the grey mare\" [1] | the mare was sold at the fair\n"
               "AGAINST: 3 | \"Her grey eyes went to the window\" [2] | her page says green eyes\n"
               "NEW: Jonah | brings the post up the steps | \"with the post in his hand\" [3]\n")


def _facts(h: Any, name: str):
    """C.14: Check against the facts on the highlighted scene."""
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import facts_check as fc
    from src.data import readiness_state as rs
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()
    p = _novel()
    p.manuscript.chapters[0].content = FACTS_LOW
    chapter = p.manuscript.chapters[1]
    chapter.content = FACTS_PIER
    p.characters[0].physical_description = "Mara is tall, with green eyes and red hair."
    p.characters[1].physical_description = "Jonah is broad, with brown eyes."
    p.save_project(p.project_path)
    rs.update(p, lambda data: data.update(ledger=FACTS_LEDGER))
    if name == "facts_book_check":
        from src.ai import story_ledger
        from src.ai.readiness import text_hash
        shown = story_ledger.for_project(p, None).shown_key(chapter, FACTS_PIER)
        at = FACTS_PIER.index("saddled the grey mare")

        def change(data):
            data["ledger"]["main"]["c2"] = {"text_hash": text_hash(FACTS_PIER), "shown": shown,
                                            "facts": []}
            entry = rs.chapter_entry(data, None, "c2")
            entry.update(text_hash=text_hash(FACTS_PIER), results={"continuity": {
                "check": "continuity", "stage": "scene", "status": "needs_work", "count": 1,
                "tier": "model:mlx-community/Cydonia-24B-v3.1-4bit", "key": "k",
                "items": [{"start": at, "end": at + 21, "text": "saddled the grey mare",
                           "reason": "“Saddled the grey mare” — but in Low Tide “They had sold "
                                     "the grey mare at the autumn fair”. Which is intended?",
                           "kind": "continuity", "key": "continuity:saddled the grey mare"}]}})
        rs.update(p, change)
    ed = _editor(h, p, chapter)
    _select_all(ed)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        res = tests_tab.run(ed, ct.FACTS)
    finally:
        ct.choice = real_choice
    if name == "facts_book_check":
        got = fc.from_book_check(p, tests_tab.scene_of(ed), ed.chapter, ed.editor.toPlainText())
        if got is not None:
            tests_cards.add(ed, got, show=False)
    else:
        if res is not None and res.get("items"):
            page = next((i for i, it in enumerate(res["items"]) if it.get("field") == "page"), -1)
            if page >= 0:
                tests_cards.score(ed.companion.panel, res, f"p{page}", True)

        class _Stand:                                 # a stand-in model's answer
            model = "mlx-community/Cydonia-24B-v3.1-4bit"

            def generate_text(self, prompt, system_prompt="", **kw):
                return FACTS_REPLY
        got = fc.model_facts(_Stand(), p, tests_tab.scene_of(ed), ed.chapter,
                             text=ed.editor.toPlainText())
        tests_cards.add(ed, got, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed


# C.15: the second chapter's opening, with backstory before anything happens.
HOOK_PIER = ("The ferry was late, and the pier was empty except for Mara.\n"
             "She had waited here every Thursday for eleven years. Years ago her brother had "
             "taken this same boat and not come back.\n"
             "\"You'll freeze,\" said a voice behind her.\n"
             "She did not turn round. The lamp at the end of the pier swung in the wind.\n")
HOOK_REPLY = ("HOOK: \"the pier was empty except for Mara\" [1] | IMAGE\n"
              "PROMISES: a quiet story of grief and waiting by the sea\n"
              "PULL: 2\n"
              "WAITING: \"She had waited here every Thursday for eleven years\" [2] | the "
              "backstory holds the scene still\n"
              "ENDING: \"The lamp at the end of the pier swung in the wind\" | IMAGE\n")
HOOK_SCRIPT = ("## Cold open\n"
               "[MUSIC: low strings]\n"
               "HOST: On the ninth of March every light on Harbour Road went out at once. The "
               "street was dark for an hour. Nobody saw the van.\n"
               "HOST: I'm Mara Quinn, and this is Cold Case. Over four episodes we'll find out "
               "who cut the power, and why the police stopped looking.\n")


def _hook(h: Any, name: str):
    """C.15: Hook and opening on the open chapter's opening."""
    from PyQt6.QtGui import QTextCursor
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import hook_opening as ho
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()
    if name in ("hook_opening_journalism", "hook_opening_podcast"):
        from kind_samples import build as sample
        from src.models import project_kind as pk
        kind = name.rsplit("_", 1)[1]
        folder = Path(tempfile.mkdtemp(prefix="tests_hook_", dir=os.environ.get("HOME")))
        p = sample(kind, folder)
        chapter = p.manuscript.chapters[0]
        if kind == "podcast":
            chapter.content = HOOK_SCRIPT
            p.save_project(p.project_path)
        pk.set_current(p)
        ed = _editor(h, p, chapter)
        ed.tests_row.sync()
    else:
        p = _novel()
        chapter = p.manuscript.chapters[1]
        chapter.content = HOOK_PIER
        p.save_project(p.project_path)
        ed = _editor(h, p, chapter)
    c = QTextCursor(ed.editor.document())
    c.setPosition(0)
    ed.editor.setTextCursor(c)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        tests_tab.run(ed, ct.HOOK)
    finally:
        ct.choice = real_choice
    if name != "hook_opening_novel":             # the kind's words, as the window gives them
        from src.ui import kind_words
        kind_words.install_filter()
        kind_words._STATE["active"] = True
        kind_words.relabel(ed)
    else:
        class _Stand:                                 # a stand-in model's answer
            model = "mlx-community/Cydonia-24B-v3.1-4bit"

            def generate_text(self, prompt, system_prompt="", **kw):
                return HOOK_REPLY
        res = ho.model_hook(_Stand(), p, tests_tab.hook_of(ed), ed.chapter,
                            text=ed.editor.toPlainText())
        tests_cards.add(ed, res, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed


# C.16: two scenes, a slow wait and a quick run.
PACE_PIER = ("Mara waited on the pier. The ferry was late.\n"
             "\"Is it coming?\" Jonah asked.\n"
             "She did not answer him, because she was watching the line of the water where the "
             "boat should have been an hour ago, and the fog was coming in over the harbour "
             "wall, thick and slow, the way it always came in October.\n"
             "***\n"
             "A light swung in the fog. Then another.\n"
             "\"Run,\" she said.\n"
             "They ran.\n")
PACE_REPLY = ("P: 1 | 2 | HOLDS\nP: 2 | 3 | RISES\nP: 3 | 2 | EASES\n"
              "PEAK: 2 | \"Is it coming?\"\n"
              "LULL: 3 | \"the fog was coming in over the harbour wall\" | a long look at the "
              "water\n"
              "SHAPE: WAVES\n")
PACE_SCRIPT = ("## Cold open\n"
               "[MUSIC: low strings]\n"
               "HOST: On the ninth of March every light on Harbour Road went out at once. The "
               "street was dark for an hour, and the rain came down on the bins and the parked "
               "cars and the shut shops all along the front.\n"
               "HOST: Nobody saw the van.\n"
               "HOST: Nobody heard it go.\n")


def _pace(h: Any, name: str):
    """C.16: Pacing and tension on the scene at the cursor."""
    from PyQt6.QtGui import QTextCursor
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_prompts as cp
    from src.ai import character_tests as ct
    from src.ai import passage_pace as pp
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()
    if name in ("pacing_tension_journalism", "pacing_tension_podcast"):
        from kind_samples import build as sample
        from src.models import project_kind as pk
        kind = name.rsplit("_", 1)[1]
        folder = Path(tempfile.mkdtemp(prefix="tests_pace_", dir=os.environ.get("HOME")))
        p = sample(kind, folder)
        chapter = p.manuscript.chapters[0]
        if kind == "podcast":
            chapter.content = PACE_SCRIPT
            p.save_project(p.project_path)
        pk.set_current(p)
        ed = _editor(h, p, chapter)
        ed.tests_row.sync()
    else:
        p = _novel()
        chapter = p.manuscript.chapters[1]
        chapter.content = PACE_PIER
        p.save_project(p.project_path)
        ed = _editor(h, p, chapter)
    c = QTextCursor(ed.editor.document())
    c.setPosition(3)
    ed.editor.setTextCursor(c)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        tests_tab.run(ed, ct.PACE)
    finally:
        ct.choice = real_choice
    if name != "pacing_tension_novel":           # the kind's words, as the window gives them
        from src.ui import kind_words
        kind_words.install_filter()
        kind_words._STATE["active"] = True
        kind_words.relabel(ed)
    else:
        class _Stand:                                 # a stand-in model's answers
            model = "mlx-community/Cydonia-24B-v3.1-4bit"

            def generate_text(self, prompt, system_prompt="", **kw):
                if "TENSION |" in prompt:             # the tension curve's own request
                    return ("TENSION | 1 | 3 | waiting for the ferry\n"
                            "TENSION | 2 | 5 | lights in the fog, they run\n")
                return PACE_REPLY
        from src.ai import scene_tension
        text = ed.editor.toPlainText()
        scene_tension.ensure(_Stand(), p, None, chapter, text)
        at = text.index("A light")
        second = cp.Passage(text[at:].strip(), at, True, chapter.title, scene=2, scenes=2)
        tests_cards.add(ed, pp.from_curve(p, second, chapter, text), show=False)
        res = pp.model_pace(_Stand(), p, tests_tab.scene_of(ed), chapter, text=text)
        tests_cards.add(ed, res, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed


# C.17: a long still paragraph, then something happens.
ENGAGE_PIER = ("The lighthouse stood at the end of the spit, a white tower banded in red, with a "
               "gallery around the lamp room and a weathervane above it in the shape of a fish. "
               "Its base was a ring of grey stone, older than the tower, and around that ring "
               "the keepers of a hundred years had planted thrift and sea campion, which grew "
               "pink and white in the cracks. The door was painted green. There were eleven "
               "windows on the seaward side and four on the landward side, each with a deep "
               "sill, and each sill held a jar of sea glass, sorted by colour: brown, green, "
               "white, and a single jar of blue that was only a quarter full. The path to the "
               "door was laid with flat stones from the beach, and the stones were worn smooth "
               "in the middle where the boots of the keepers had gone back and forth.\n"
               "\"Anyone here?\" Mara called.\n"
               "The green door swung open on its own, and a dog the size of a calf came out "
               "growling.\n")
ENGAGE_REPLY = ("P: 1 | SKIMMED\nP: 2 | HELD\nP: 3 | HELD\n"
                "BEST: \"a dog the size of a calf came out growling\" [3] | a shock\n"
                "LOST ME: \"There were eleven windows on the seaward side\" [1] | a list of "
                "windows\n"
                "PULL: 4\n")
ENGAGE_DIGEST = ("SCENE | Mara | Mara finds the lighthouse | a dog guards it | \"The lighthouse "
                 "stood\"\n"
                 "READER | 3 | a slow start, then a shock | \"The door was painted green.\"\n")
ENGAGE_SCRIPT = ("HOST: On the ninth of March every light on Harbour Road went out at once. The "
                 "street was dark for an hour, and the rain came down on the bins and the parked "
                 "cars and the shut shops all along the front.\n"
                 "HOST: Nobody saw the van.\n"
                 "HOST: Nobody heard it go.\n")


def _engage(h: Any, name: str):
    """C.17: Reader engagement on the scene at the cursor."""
    from PyQt6.QtGui import QTextCursor
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import reader_engagement as re_
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()

    class _Stand:                                     # a stand-in model's answers
        model = "mlx-community/Cydonia-24B-v3.1-4bit"

        def __init__(self, reply):
            self.reply = reply

        def generate_text(self, prompt, system_prompt="", **kw):
            return self.reply
    if name in ("reader_engagement_journalism", "reader_engagement_podcast"):
        from kind_samples import build as sample
        from src.models import project_kind as pk
        kind = name.rsplit("_", 1)[1]
        folder = Path(tempfile.mkdtemp(prefix="tests_engage_", dir=os.environ.get("HOME")))
        p = sample(kind, folder)
        chapter = p.manuscript.chapters[0]
        if kind == "podcast":
            chapter.content = ENGAGE_SCRIPT
            p.save_project(p.project_path)
        pk.set_current(p)
        ed = _editor(h, p, chapter)
        ed.tests_row.sync()
    else:
        p = _novel()
        chapter = p.manuscript.chapters[1]
        chapter.content = ENGAGE_PIER
        p.save_project(p.project_path)
        ed = _editor(h, p, chapter)
        from src.ai import chapter_digest           # the book check's digest, as it makes it
        text = ed.editor.toPlainText()
        chapter_digest.for_project(p, None, texts={chapter.id: text}).ensure(
            _Stand(ENGAGE_DIGEST), chapter, text)
    c = QTextCursor(ed.editor.document())
    c.setPosition(3)
    ed.editor.setTextCursor(c)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        tests_tab.run(ed, ct.ENGAGE)
    finally:
        ct.choice = real_choice
    if name != "reader_engagement_novel":        # the kind's words, as the window gives them
        from src.ui import kind_words
        kind_words.install_filter()
        kind_words._STATE["active"] = True
        kind_words.relabel(ed)
    else:
        res = re_.model_engage(_Stand(ENGAGE_REPLY), p, tests_tab.scene_of(ed), chapter,
                               text=ed.editor.toPlainText())
        tests_cards.add(ed, res, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed


# C.18: nine short chapters; the fourth is read.
SETUPS_TEXTS = [
    ("The Inn", "Mara found a brass key under the floorboards of the inn. She hid the key in "
                "her coat. Her father's letter lay on the table, and she would not open it.\n"),
    ("The Warning", "Jonah came in from the rain. \"The Harbour Master wants you,\" he said. "
                    "That night Mara read her father's letter at last.\n"),
    ("The Quay", "Mara walked the quay at dawn. The gulls were loud.\n"),
    ("The Chest", "Mara turned the brass key in the lock of the sea chest, and the key stuck. "
                  "The chest opened. Inside lay a pistol wrapped in oilcloth, and the pistol was "
                  "loaded.\n\"The Harbour Master left this,\" said Jonah. Old Briggs from "
                  "Saltmarsh watched from the door.\n"),
    ("Rain", "The rain kept on.\n"), ("Sleep", "Mara slept badly.\n"),
    ("The Reef", "The old man told her what he saw on the reef.\n"),
    ("Nets", "Jonah mended the nets.\n"),
    ("The Shot", "The pistol went off in the dark.\n")]
SETUPS_DIGESTS = {
    "s1": ("SCENE | Mara | Mara finds a key | a secret | \"Mara found a brass key\"\n"
           "SETUP | Mara hides a brass key | \"Mara found a brass key\"\n"),
    "s2": ("SCENE | Mara | Jonah warns her | a summons | \"Jonah came in from the rain\"\n"
           "SETUP | the Harbour Master summons Mara | \"The Harbour Master wants you\"\n"),
    "s4": ("SCENE | Mara | the chest is opened | a weapon | \"Mara turned the brass key\"\n"
           "SETUP | a loaded pistol in the chest | \"Inside lay a pistol wrapped in oilcloth\"\n"
           "PAYOFF | the brass key opens the chest | \"Mara turned the brass key\"\n"),
    "s7": ("SCENE | Mara | Briggs talks | a confession | \"The old man told her\"\n"
           "PAYOFF | Briggs confesses what he saw | \"The old man told her what he saw\"\n")}
SETUPS_REPLY = ("SETUP: \"Inside lay a pistol wrapped in oilcloth\" [1] | THREAT | someone will fire "
                "it\n"
                "SETUP: \"Old Briggs from Saltmarsh watched from the door\" [2] | SECRET | Briggs "
                "knows something\n"
                "SETUP: \"The chest opened.\" [1] | QUESTION | what else the chest holds\n"
                "PAYOFF: 1 | \"Mara turned the brass key in the lock\" [1] | FULLY\n"
                "PAYOFF: 2 | \"The Harbour Master left this\" [2] | PARTLY\n")
SETUPS_EPISODES = [
    ("Low Tide", "HOST: Tonight, the ferry. And the lighthouse keeper's diary: more on that "
                 "later.\n"),
    ("The Diary", "HOST: We found the lighthouse keeper's diary in a box at the museum. The "
                  "diary runs to the night of the fire. We'll come back to the harbour fire next "
                  "week.\n"),
    ("Ash", "HOST: The ferry sank in 1952.\n")]


def _setups(h: Any, name: str):
    """C.18: Setups and payoffs on the scene at the cursor."""
    from PyQt6.QtGui import QTextCursor
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import setups_payoffs as sp
    from src.models.project import Chapter
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()

    class _Stand:                                     # a stand-in model's answers
        model = "mlx-community/Cydonia-24B-v3.1-4bit"

        def __init__(self, reply):
            self.reply = reply

        def generate_text(self, prompt, system_prompt="", **kw):
            return self.reply
    from src.models import project_kind as pk
    if name in ("setups_payoffs_journalism", "setups_payoffs_podcast"):
        from kind_samples import build as sample
        kind = name.rsplit("_", 1)[1]
        folder = Path(tempfile.mkdtemp(prefix="tests_setups_", dir=os.environ.get("HOME")))
        p = sample(kind, folder)
        chapter = p.manuscript.chapters[0]
        if kind == "podcast":
            p.manuscript.chapters = [Chapter(id=f"e{i}", number=i, title=t, content=x)
                                     for i, (t, x) in enumerate(SETUPS_EPISODES, 1)]
            p._normalize_manuscript_roots()
            p.save_project(p.project_path)
            chapter = p.manuscript.chapters[1]
        pk.set_current(p)
        ed = _editor(h, p, chapter)
        ed.tests_row.sync()
    else:
        p = _novel()
        p.manuscript.chapters = [Chapter(id=f"s{i}", number=i, title=t, content=x)
                                 for i, (t, x) in enumerate(SETUPS_TEXTS, 1)]
        p._normalize_manuscript_roots()
        p.save_project(p.project_path)
        from src.ai import chapter_digest           # the book check's digests, as it makes them
        for cid, reply in SETUPS_DIGESTS.items():
            ch = next(c for c in p.manuscript.chapters if c.id == cid)
            chapter_digest.for_project(p, None, texts={cid: ch.content}).ensure(
                _Stand(reply), ch, ch.content)
        chapter = p.manuscript.chapters[3]
        ed = _editor(h, p, chapter)
    c = QTextCursor(ed.editor.document())
    c.setPosition(3)
    ed.editor.setTextCursor(c)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        tests_tab.run(ed, ct.SETUPS)
    finally:
        ct.choice = real_choice
    if name != "setups_payoffs_novel":           # the kind's words, as the window gives them
        from src.ui import kind_words
        kind_words.install_filter()
        kind_words._STATE["active"] = True
        kind_words.relabel(ed)
    else:
        res = sp.model_setups(_Stand(SETUPS_REPLY), p, tests_tab.scene_of(ed), chapter,
                              text=ed.editor.toPlainText())
        tests_cards.add(ed, res, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed


# C.9: Mara speaks of a letter Jonah found alone in the attic.
KNOWS_LOW = ("Mara mended the nets on the pier while Jonah watched the boats.\n"
             "\"The tide turns at six,\" Mara said.\n"
             "***\n"
             "Jonah climbed to the attic alone. He found the letter in the bottom drawer of the "
             "captain's desk, and read it twice.\n")
KNOWS_PIER = ("Mara met Jonah at the end of the pier.\n"
              "\"The letter was hidden in the bottom drawer of the captain's desk,\" Mara said.\n"
              "\"Who told you?\" Jonah asked.\n")
KNOWS_REPLY = ("CHARACTER: Mara\n"
               "KNOWS: Mara mends the nets on the pier | FROM BEFORE\n"
               "DOESN'T KNOW: the letter was hidden in the captain's desk | not there\n"
               "ASSUMES: the letter is still in the captain's desk | \"Mara met Jonah\" [1] | FALSE\n"
               "ASSUMES: Jonah blames her for the storm | \"Who told you?\" [1] | OPEN\n"
               "TOO SOON: \"The letter was hidden in the bottom drawer of the captain's desk\" [1] | "
               "she was not in the attic\n"
               "END\n"
               "CHARACTER: Jonah\n"
               "KNOWS: the letter in the bottom drawer of the captain's desk | FROM BEFORE\n"
               "TOO SOON: NONE\n"
               "END\n"
               "IRONY: Mara | the reader knows Jonah read the letter twice\n")


def _knows(h: Any, name: str):
    """C.9: Who knows what on the open chapter."""
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import story_memory
    from src.ai import who_knows as wk
    from src.data import readiness_state as rs
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()
    p = _novel()
    p.manuscript.chapters[0].content = KNOWS_LOW
    chapter = p.manuscript.chapters[1]
    chapter.content = KNOWS_PIER
    p.save_project(p.project_path)
    story_memory.add(p, "Jonah never told anyone about the attic")
    if name == "who_knows_novel":
        rs.update(p, lambda data: data.update(ledger={"main": {"c1": {"facts": [
            {"subject": "letter", "fact": "was hidden in the bottom drawer of the captain's desk",
             "quote": "He found the letter in the bottom drawer of the captain's desk"},
            {"subject": "Mara", "fact": "mends the nets on the pier",
             "quote": "Mara mended the nets on the pier"}]}}}))
    ed = _editor(h, p, chapter)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        tests_tab.run(ed, ct.KNOWS)
    finally:
        ct.choice = real_choice
    if name == "who_knows_novel":
        class _Stand:                                 # a stand-in model's answer
            model = "mlx-community/Cydonia-24B-v3.1-4bit"

            def generate_text(self, prompt, system_prompt="", **kw):
                return KNOWS_REPLY
        res = wk.model_knows(_Stand(), p, tests_tab.knows_of(ed), ed.chapter,
                             text=ed.editor.toPlainText())
        tests_cards.add(ed, res, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed


# C.8: an eerie scene that turns warm in its last paragraph.
TONE_PIER = ("The fog came in after supper and did not lift.\n"
             "Mara waited at the end of the pier. The beam of the lighthouse passed over the "
             "water, a faint glimmer in the mist, and no one had lit the lamp in eleven years.\n"
             "\"Jonah?\" Mara called. \"Are you there?\"\n"
             "Somewhere below the pier a bell was ringing, though the harbour had no bell.\n"
             "Then Jonah came up the steps with two cups of tea, laughing, and the fog seemed "
             "to thin around the warm kitchen light behind him.\n")
TONE_REPLY = ("TONE: eerie | 4\nALSO: ominous\n"
              "SET BY: \"a faint glimmer in the mist\" [2] | IMAGE\n"
              "SET BY: \"though the harbour had no bell\" [4] | WORDS\n"
              "SHIFT: 5 | eerie -> warm | \"Then Jonah came up the steps\"\n"
              "AGAINST: \"two cups of tea, laughing\" [5] | the warmth breaks the spell\n")


def _tone(h: Any, name: str):
    """C.8: Tone on the highlighted scene (a Novel), or on an article."""
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import passage_tone as pt
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()
    if name == "tone_journalism":
        from kind_samples import build as sample
        from src.models import project_kind as pk
        folder = Path(tempfile.mkdtemp(prefix="tests_tone_", dir=os.environ.get("HOME")))
        p = sample("journalism", folder)
        pk.set_current(p)
        ed = _editor(h, p, p.manuscript.chapters[0])
        ed.tests_row.sync()
    else:
        p = _novel()
        chapter = p.manuscript.chapters[1]
        chapter.content = TONE_PIER
        chapter.planning.tone = "lighthearted"
        p.save_project(p.project_path)
        ed = _editor(h, p, chapter)
    _select_all(ed)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        tests_tab.run(ed, ct.TONE)
    finally:
        ct.choice = real_choice
    if name == "tone_journalism":                # the kind's words, as the window gives them
        from src.ui import kind_words
        kind_words.install_filter()
        kind_words._STATE["active"] = True
        kind_words.relabel(ed)
    else:
        class _Stand:                                 # a stand-in model's answer
            model = "mlx-community/Cydonia-24B-v3.1-4bit"

            def generate_text(self, prompt, system_prompt="", **kw):
                return TONE_REPLY
        passage = tests_tab.passage_of(ed)
        emo = ct.result(ct.EMOTION, ct.MODEL, passage, ed.chapter, model=_Stand.model,
                        items=[{"name": "Mara", "emotion": "calm", "strength": 3}])
        ct.store(p, emo)                              # a kept Emotion reading of these words
        res = pt.model_tone(_Stand(), p, passage, ed.chapter)
        tests_cards.add(ed, res, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed

# C.7: an exchange with a question left unanswered and a change of subject.
WANTS_PIER = ("Mara stood at the end of the pier with the letter in her pocket.\n"
              "\"Will you stay for the winter?\" Mara asked.\n"
              "\"The nets want mending before the frost,\" Jonah said.\n"
              "\"I could help with the nets,\" Mara said. \"If you stayed.\"\n"
              "\"There's a berth on the Northern Star,\" Jonah said. \"They sail on Friday, "
              "and I thought—\"\n"
              "Mara looked at the nets. \"Friday,\" she said.\n")
WANTS_REPLY = ("CHARACTER: Mara\nWANTS: him to stay through the winter\n"
               "SAYS: she could help with the nets\n"
               "UNSAID: she is afraid of being alone | \"If you stayed.\" [3]\n"
               "TACTIC: PLEAD\nGETS IT: NO\nEND\n"
               "CHARACTER: Jonah\nWANTS: to leave without a quarrel\n"
               "SAYS: the nets need mending\n"
               "UNSAID: he has already signed on | \"There's a berth on the Northern Star\" [4]\n"
               "TACTIC: DEFLECT\nGETS IT: PARTLY\nEND\n"
               "TURN: 4 | \"They sail on Friday\" | Jonah takes the ground; Mara gives it up\n")


def _wants(h: Any, name: str):
    """C.7: Wants and subtext on the exchange at the cursor."""
    from PyQt6.QtGui import QTextCursor
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import wants_subtext as ws
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()
    p = _novel()
    p.characters[0].want = "to keep her brother home"
    p.characters[1].want = "to get away from the island"
    chapter = p.manuscript.chapters[1]
    chapter.content = WANTS_PIER
    p.save_project(p.project_path)
    ed = _editor(h, p, chapter)
    c = QTextCursor(ed.editor.document())
    c.setPosition(WANTS_PIER.index("The nets"))
    ed.editor.setTextCursor(c)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        tests_tab.run(ed, ct.WANTS)
    finally:
        ct.choice = real_choice

    class _Stand:                                     # a stand-in model's answer
        model = "mlx-community/Cydonia-24B-v3.1-4bit"

        def generate_text(self, prompt, system_prompt="", **kw):
            return WANTS_REPLY
    passage = tests_tab.exchange_of(ed)
    res = ws.model_wants(_Stand(), p, passage, ed.chapter)
    tests_cards.add(ed, res, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed

# C.6: a scene with a name the manuscript has not used before.
COLD_FERRY = ("The ferry was late that evening, and the pier was empty.\n"
              "Mara waited at the end of the pier for the ferry, the letter in her pocket.\n"
              "Ewan came down the steps from the harbour office. \"Nadia's gone,\" he said.\n"
              "Mara did not turn round.\n")
COLD_REPLY = ("WHO: Mara | a woman waiting for a ferry, a letter in her pocket\n"
              "WHO: Ewan | a man who works at the harbour\n"
              "WHO: Nadia | someone close to Mara who has left\n"
              "WHERE: a pier, in the evening | \"the pier was empty\"\n"
              "WHEN: one evening | \"that evening\"\n"
              "WHAT HAPPENED: Mara waits for a late ferry; a man tells her Nadia has gone, "
              "and she does not turn round.\n"
              "NEXT: she will take the boat out to the wreck at first light\n"
              "UNCLEAR: 3 | \"Nadia's gone\" | who Nadia is, and why it matters to Mara\n"
              "READ ON: What is in the letter, and where has Nadia gone?\n")


def _cold(h: Any, name: str):
    """C.6: Cold read on the scene at the cursor."""
    from PyQt6.QtGui import QTextCursor
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import cold_read as cr
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()
    if name == "cold_read_journalism":
        from kind_samples import build as sample
        from src.models import project_kind as pk
        folder = Path(tempfile.mkdtemp(prefix="tests_cold_", dir=os.environ.get("HOME")))
        p = sample("journalism", folder)
        pk.set_current(p)
        ed = _editor(h, p, p.manuscript.chapters[0])
        ed.tests_row.sync()
    else:
        from src.models.project import StoryEvent
        p = _novel()
        chapter = p.manuscript.chapters[1]
        chapter.content = COLD_FERRY
        chapter.planning.locations = ["the harbour"]
        chapter.planning.timeline_position = "the night of the storm"
        chapter.planning.events = [
            StoryEvent(id="e1", text="Mara waits at the pier for the ferry", order=0),
            StoryEvent(id="e2", text="Mara rows out to the wreck at first light", order=1)]
        p.save_project(p.project_path)
        ed = _editor(h, p, chapter)
    c = QTextCursor(ed.editor.document())
    c.setPosition(30)
    ed.editor.setTextCursor(c)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        tests_tab.run(ed, ct.COLD)
    finally:
        ct.choice = real_choice
    if name == "cold_read_journalism":           # the kind's words, as the window gives them
        from src.ui import kind_words
        kind_words.install_filter()
        kind_words._STATE["active"] = True
        kind_words.relabel(ed)
    if name == "cold_read_novel":
        class _Stand:                                 # a stand-in model's answer
            model = "mlx-community/Cydonia-24B-v3.1-4bit"

            def generate_text(self, prompt, system_prompt="", **kw):
                return COLD_REPLY
        passage = tests_tab.scene_of(ed)
        res = cr.model_cold(_Stand(), p, passage, ed.chapter, text=ed.editor.toPlainText())
        tests_cards.add(ed, res, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed

# C.5: close third in Mara's head, with a slip into Jonah's in paragraph 4.
POV_PIER = ("Mara stood at the end of the pier and watched the water go black. Her hands would "
            "not stop shaking.\n"
            "Jonah came up behind her with the lantern. \"You'll freeze out here,\" he said.\n"
            "She thought of the boat, of the rope she had left loose, and said nothing.\n"
            "Jonah wondered whether she had seen the letter he had hidden in the tackle box.\n"
            "\"Come inside,\" he said again, softer now.\n"
            "Mara feared the house more than the water tonight, and stayed where she was.\n")


def _pov(h: Any, name: str):
    """C.5: Whose head? on the scene at the cursor."""
    from PyQt6.QtGui import QTextCursor
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import whose_head as wh
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()
    p = _novel()
    chapter = p.manuscript.chapters[1]
    chapter.content = POV_PIER
    chapter.planning.pov_character = "" if name == "whose_head_no_plan" else "Mara"
    p.save_project(p.project_path)
    ed = _editor(h, p, chapter)
    c = QTextCursor(ed.editor.document())
    c.setPosition(30)
    ed.editor.setTextCursor(c)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        scan = tests_tab.run(ed, ct.POV)
    finally:
        ct.choice = real_choice
    if name == "whose_head_novel":
        passage = tests_tab.scene_of(ed)
        model = "mlx-community/Cydonia-24B-v3.1-4bit"
        import copy
        book = copy.deepcopy({k: v for k, v in scan.items() if not k.startswith("_")})
        book.update(by=ct.MODEL, model="Skyfall-31B", short="Skyfall 31B",
                    from_book_check=True, figure="")
        for item in book["items"]:
            item["why"] = "Mara's head, then Jonah's"
        tests_cards.add(ed, book, show=False)

        class _Stand:                                 # a stand-in model's answer
            model = "stand-in"

            def generate_text(self, prompt, system_prompt="", **kw):
                return ("PARA: 1 | Mara\nPARA: 2 | Mara\nPARA: 3 | Mara\nPARA: 4 | Jonah\n"
                        "PARA: 5 | Mara\nPARA: 6 | Mara\n"
                        "SLIP: 4 | Jonah | \"Jonah wondered whether she had seen the letter\" | "
                        "Mara cannot know what he wonders or what he hid\n")
        got = wh.read(_Stand(), ["Mara", "Jonah"], "Mara", passage, False)
        res = wh._result(ct.MODEL, passage, chapter, got["paras"],
                         wh._to_chapter(got["slips"], passage.start), "Mara", model=model,
                         pov="Mara", pov_from="planned")
        tests_cards.add(ed, res, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed


# C.4: two voices that measure apart (Mara short, contracted, asking; Jonah
# long and formal), with five lines each in chapter 1 to compare with.
WHO_EARLIER = (
    "\"Can't you hear it?\" Mara said. \"It's the bell.\"\n"
    "\"I must confess that I hear nothing whatsoever, though I have certainly been listening "
    "with the greatest care,\" Jonah said.\n"
    "\"Where's the boat?\" Mara asked.\n"
    "\"It is moored, I believe, at the northern end of the harbour, where it shall remain "
    "until the morning,\" Jonah said.\n"
    "\"Who's there? Don't move,\" Mara said.\n"
    "\"Perhaps we ought to consider, with some patience, whether the tide will permit a "
    "crossing tonight,\" Jonah said.\n"
    "\"Isn't it late?\" Mara said.\n"
    "\"Indeed, it is considerably later than I had expected, and therefore I shall walk you "
    "home,\" Jonah said.\n"
    "\"What's wrong? Can't we go?\" Mara asked.\n"
    "\"However much I should wish otherwise, the road is certainly too dark for a lantern "
    "alone,\" Jonah said.\n")
WHO_PIER = (
    "The fog came in low over the pier.\n"
    "\"Didn't you see it?\" Mara said.\n"
    "\"I am afraid that I saw nothing at all, though I was watching the water most "
    "attentively,\" Jonah said.\n"
    "\"Where'd it go?\" Mara asked.\n"
    "\"It must surely have drifted beyond the breakwater, where the current is considerably "
    "stronger,\" Jonah said.\n"
    "\"Can't we follow? It's right there,\" Mara said.\n"
    "\"Then go.\"\n"
    "Jonah shook his head. \"I would advise, with the greatest respect, that we wait for the "
    "morning light.\"\n")


def _who(h: Any, name: str):
    """C.4: Who said it? on the scene at the cursor."""
    from PyQt6.QtGui import QTextCursor
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import who_said_it as ws
    from src.ui import tests_cards, tests_tab, who_card
    app = QApplication.instance()
    p = _novel()
    p.manuscript.chapters[0].content = WHO_EARLIER
    p.manuscript.chapters[1].content = WHO_PIER
    p.save_project(p.project_path)
    ed = _editor(h, p, p.manuscript.chapters[1])
    c = QTextCursor(ed.editor.document())
    c.setPosition(40)
    ed.editor.setTextCursor(c)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        scan = tests_tab.run(ed, ct.WHO)
    finally:
        ct.choice = real_choice
    panel = ed.companion.panel
    if name == "who_try_novel":
        tests_cards.on_link(panel, f"try:{scan['_id']}")
        rows = ws.self_test_rows(scan)
        who_card.pick(panel, scan, rows[0]["n"], rows[0]["tagged"])
        who_card.pick(panel, scan, rows[1]["n"], "Mara")
        tests_cards.reveal(ed)
        h._settle(app)
        return ed, ed
    passage = tests_tab.scene_of(ed)
    chapter = p.manuscript.chapters[1]
    mat = ws.material(p, passage, chapter, ed.editor.toPlainText())
    picks = ["Mara", "Mara", "Jonah", "Jonah", "Jonah", "", "Mara"]
    why = ["a short question", "long, but she can talk", "formal", "the harbour",
           "an order", "short", "long and careful"]
    for r, who, w in zip(mat["rows"], picks, why):
        r["chosen"], r["why"] = (who or "UNSURE") if r["tagged"] else who, w
    model = "mlx-community/Cydonia-24B-v3.1-4bit"
    res = ws._result(ct.MODEL, passage, chapter, mat, model=model)
    res["scan_score"] = scan["score"]
    tests_cards.add(ed, res, show=False)
    mine = ws.self_test(scan, {r["n"]: r["tagged"] for r in ws.self_test_rows(scan)[:-1]})
    mine["beside"][res["short"]] = res["score"]
    tests_cards.add(ed, mine, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed

EARLIER = ("\"I'll take the tide at six,\" Mara said. \"Don't wait up.\"\n"
           "\"You always say that,\" Jonah said. \"And I always wait.\"\n"
           "\"Then stop,\" Mara said. \"It's a waste of good lamp oil.\"\n"
           "\"Mara, it's raining,\" Jonah said. \"Take the coat.\"\n"
           "\"I'm not cold,\" Mara said. \"I'm never cold.\"\n"
           "\"Fine,\" Mara said. \"Give it here, then.\"\n"
           "\"There's bread in the tin,\" Mara said. \"Eat it before the mice do.\"\n")
PIER = ("Mara's hands would not stop shaking. She pressed them flat against the rail and "
        "watched the black water where the boat had been.\n"
        "\"Don't,\" Mara said when Jonah touched her shoulder. \"I must ask you, most "
        "earnestly, to leave me be.\"\n"
        "Jonah stepped back. \"I only meant to help,\" he said quietly.\n")


def _novel():
    from src.models import project_kind as pk
    from src.models.project import Chapter, Character, Manuscript, WriterProject
    folder = Path(tempfile.mkdtemp(prefix="tests_tab_", dir=os.environ.get("HOME")))
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(folder / "The Pier.writerproj")
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=EARLIER),
                             Chapter(id="c2", number=2, title="The Pier", content=PIER)]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              personality="guarded, quick to anger",
                              notes="a harbour pilot; lost her brother at sea"),
                    Character(id="j", name="Jonah", character_type="major",
                              notes="gentle, talks too much when nervous")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_current(p)
    return p


def _editor(h: Any, p: Any, chapter: Any):
    from src.ui import write_ribbon
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(chapter, project=p)
    h._show_full(ed)
    write_ribbon.show_tab(ed, "Tests", remember=False)
    return ed


def _select_all(ed: Any) -> None:
    from PyQt6.QtGui import QTextCursor
    c = QTextCursor(ed.editor.document())
    c.setPosition(0)
    c.setPosition(len(ed.editor.toPlainText().rstrip("\n")), QTextCursor.MoveMode.KeepAnchor)
    ed.editor.setTextCursor(c)


def _interview(h: Any, name: str):
    """C.2: Write ▸ Tests and Chat side by side, in Interview."""
    from PyQt6.QtWidgets import QApplication, QSplitter
    from src.ai import character_interview as ci
    from src.ai import character_tests as ct
    from src.ui import interview_chat, write_ribbon
    from src.ui.chat_widget import ChatWidget
    from src.ui.manuscript_editor import ChapterEditor
    app = QApplication.instance()
    p = _novel()
    p.manuscript.chapters.append(type(p.manuscript.chapters[0])(
        id="c3", number=3, title="The Fire", content="Mara set the pier alight before dawn.\n"))
    p.manuscript.chapters[0].content += "Mara was twelve when her brother Ewan drowned.\n"
    p.save_project(p.project_path)
    from src.data import readiness_state as rs
    rs.update(p, lambda data: data.update(ledger={"main": {"c1": {"facts": [
        {"subject": "Mara", "fact": "was twelve when her brother Ewan drowned",
         "quote": "Mara was twelve when her brother Ewan drowned"}]}}}))
    real_choice = ct.choice
    model = "mlx-community/Cydonia-24B-v3.1-4bit"
    ct.choice = (lambda: None) if name == "interview_no_model" else \
        (lambda: ct.Choice(model, "mlx:" + model, "session"))
    split = QSplitter()
    ed = ChapterEditor(p.manuscript.chapters[1], project=p)
    chat = ChatWidget()
    split.addWidget(ed)
    split.addWidget(chat)
    split.setStretchFactor(0, 3)
    split.setStretchFactor(1, 1)
    chat.setMinimumWidth(300)
    split.current_project = p                   # the window's project (a stand-in)
    h._show_full(split)
    write_ribbon.show_tab(ed, "Tests", remember=False)
    if name == "interview_no_model":
        try:
            interview_chat.start(chat, p, p.characters[0], None, "c2")
            chat.input_field.setText("What do you want most?")
            chat._send_message()
        finally:
            h._settle(app)
            ct.choice = real_choice
        return split, chat
    try:
        interview_chat.start(chat, p, p.characters[0], None, "c2")
        st = chat._interview
        turns = st["interview"]["turns"]
        for q, a in (("What do you want most?",
                      "The tide to turn on time, for once. And Jonah to stop asking."),
                     ("How old were you when Ewan drowned?",
                      "I was nine when my brother drowned. I was on the rail, and I didn't jump."),
                     ("OOC: why so curt?", "Her lines are short and she gives orders instead "
                      "of feelings: “Then stop.” I guessed the rail; the notes don't say.")):
            turn = {"question": q, "answer": a, "ooc": q.startswith("OOC"), "model": model,
                    "short": "Cydonia 24B", "date": "2026-11-28 09:00"}
            if not turn["ooc"]:
                turn["against"] = ci.check(p, p.characters[0], None, "c2", a)
            turns.append(turn)
        turns[0]["saved"] = True
        pending = {"question": "What do you wish you had said?"}
        turns.append(pending)
        st["pending"] = {"turn": pending, "model": model, "short": "Cydonia 24B",
                         "waiting": False, "elapsed": 0}
        interview_chat.render(chat)
        h._settle(app)
    finally:
        ct.choice = real_choice
    return split, chat


HINTS_REPLY = """## What is working
The opening image, “She pressed them flat against the rail”, holds the scene still.

## Hints
- “I must ask you, most earnestly, to leave me be” sounds formal for Mara here.
- Let Jonah's “I only meant to help” land before he steps back.
- One more sense at the rail: the cold, the smell of the water.
- The boat could be named once.
- Mara's shaking hands could return at the end.
- Keep the quiet last line."""


def _results(h: Any, name: str):
    """D.19: Review's cards in the Companion's Results view, above two tests
    (no model is run: the Writing hints card is drawn from a stand-in reply,
    as it lands when the Critique's report comes back)."""
    from types import SimpleNamespace
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai.analysis_reports import AnalysisKind, ITEMS
    from src.ai.chapter_analysis_agent import ReportSection
    from src.ui import review_cards, tests_tab
    app = QApplication.instance()
    p = _novel()
    chapter = p.manuscript.chapters[1]
    ed = _editor(h, p, chapter)
    ed.editor.setPlainText(PIER + "It was very, very cold. The rope was coiled by Jonah, and "
                                  "the rope was dropped by Mara in the end.\n")
    _select_all(ed)
    ct.set_session(None)
    for kind in (ct.PERSONALITY, ct.EMOTION):
        tests_tab.run(ed, kind)
    review_cards.style_issues(ed)
    section = ReportSection(report_type=AnalysisKind.HINTS, chapter_title=chapter.title,
                            narrative=HINTS_REPLY, summary="What is working")
    report = SimpleNamespace(chapters=[SimpleNamespace(sections=[section])], has_llm=True,
                             stopped=False)
    label, kinds = ITEMS["hints"]
    run = review_cards._new(review_cards.ANALYZE, ed, key="hints", title=label,
                            read=f"“{chapter.title}”", kinds=list(kinds),
                            chip="Cydonia 24B")
    panel = ed.companion.panel
    review_cards.add(panel, review_cards.from_report(None, report, None, run, ed))
    review_cards.reveal(ed)
    h._settle(app)
    return ed, ed


SECOND_FIRST = ("CHARACTER: Mara\nFELT: fear | 4\nALSO: anger\nSHOWN BY: \"hands would not "
                "stop shaking\" [1]\nHELD BACK: grief | \"watched the black water\"\n"
                "TOLD OR SHOWN: SHOWN\nEND\nCHARACTER: Jonah\nFELT: tenderness | 2\n"
                "SHOWN BY: \"I only meant to help\" [3]\nTOLD OR SHOWN: SHOWN\nEND")
SECOND_OTHER = ("CHARACTER: Mara\nFELT: anger | 2\nSHOWN BY: \"hands would not stop "
                "shaking\" [1]\nTOLD OR SHOWN: SHOWN\nEND\nCHARACTER: Jonah\nFELT: "
                "tenderness | 2\nSHOWN BY: \"I only meant to help\" [3]\nTOLD OR SHOWN: "
                "SHOWN\nEND")


def _second(h: Any, name: str):
    """L.4: one test on the same words read by two models (no model is run:
    both readings are drawn as they would land), with a task server set up so
    Ask another model ▾ shows."""
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_prompts as cp
    from src.ai import character_tests as ct
    from src.ai import second_reading as sr
    from src.ui import test_result_card, tests_cards, tests_tab
    app = QApplication.instance()
    p = _novel()
    ed = _editor(h, p, p.manuscript.chapters[1])
    _select_all(ed)
    passage = tests_tab.passage_of(ed)
    chapter = p.manuscript.chapters[1]

    def reading(reply, model, **more):
        got = cp.parse_emotion(reply, passage, ["Mara", "Jonah"])
        return ct.result(ct.EMOTION, ct.MODEL, passage, chapter, model=model,
                         items=[ct._shift(dict(c), passage.start) for c in got["characters"]],
                         **more)
    servers = ct.task_servers
    ct.task_servers = lambda: [("fast on 127.0.0.1:4000", "server:http://127.0.0.1:4000|fast")]
    sr.forget()
    try:
        first = reading(SECOND_FIRST, "mlx-community/gemma-3-12b-it-4bit", compact=True)
        tests_cards.add(ed, first, show=False)
        other = reading(SECOND_OTHER, "critic", second=True, size="large")
        test_result_card._SHOWN["also"].add(sr.group_key(other))
        tests_cards.add(ed, other, show=False)
        tests_cards.reveal(ed)
        h._settle(app)
    finally:
        ct.task_servers = servers
        sr.forget()
    return ed, ed


def _read_once(h: Any, name: str):
    """L.5: with no model, the server's stored readings (made by the book's
    read for the Tests tab; no model is run: a stand-in answers as the box
    would) are shown above the plain result; one whose words changed says so."""
    from PyQt6.QtGui import QTextCursor
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import read_for_tests as rft
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()
    p = _novel()
    chapter = p.manuscript.chapters[1]
    chapter.content = TONE_PIER
    p.save_project(p.project_path)

    class _Box:                                       # a stand-in for the box's critic
        model = "critic"

        def generate_text(self, prompt, system_prompt="", **kw):
            if kw.get("task_type") == "character_tone":
                return TONE_REPLY
            if kw.get("task_type") == "character_hook":
                first = TONE_PIER.split(".")[0].split()[:6]
                return (f"HOOK: \"{' '.join(first)}\" [1] | IMAGE\nPROMISES: a quiet "
                        "story by the sea\nPULL: 3\nWAITING: NONE\nENDING: NONE\n")
            return "nothing"
    got = rft.read_chapter(_Box(), p, chapter, chapter.content)
    rft.keep(p, chapter.id, "critic", got, chapter.content, "large")
    ed = _editor(h, p, chapter)
    real_choice = ct.choice
    ct.choice = lambda: None
    try:
        hook = next((r for r in rft.book_readings(p, chapter.id) if r["kind"] == ct.HOOK),
                    None)
        if hook is not None:                          # as if its words had changed since
            tests_cards.add(ed, dict(hook, fingerprint="changed", _earlier=True), show=False)
        c = QTextCursor(ed.editor.document())
        c.setPosition(20)
        ed.editor.setTextCursor(c)
        tests_tab.run(ed, ct.TONE)
    finally:
        ct.choice = real_choice
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_prompts as cp
    from src.ai import character_tests as ct
    from src.ui import tests_cards, tests_tab
    app = QApplication.instance()
    if name.startswith("interview_"):
        return _interview(h, name)
    if name == "companion_results":                  # D.19
        return _results(h, name)
    if name == "second_reading_novel":               # L.4
        return _second(h, name)
    if name == "read_once_novel":                    # L.5
        return _read_once(h, name)
    if name.startswith("who_knows_"):                # C.9 (before C.4's "who_")
        return _knows(h, name)
    if name.startswith("who_"):
        return _who(h, name)
    if name.startswith("whose_head_"):
        return _pov(h, name)
    if name.startswith("cold_read_"):
        return _cold(h, name)
    if name.startswith("wants_"):
        return _wants(h, name)
    if name.startswith("tone_"):
        return _tone(h, name)
    if name.startswith("say_aloud_"):                # C.13
        return _aloud(h, name)
    if name.startswith("senses_"):                   # C.11
        return _senses(h, name)
    if name.startswith("facts_"):                    # C.14
        return _facts(h, name)
    if name.startswith("whose_narration_"):          # C.12
        return _narration(h, name)
    if name.startswith("hook_opening_"):             # C.15
        return _hook(h, name)
    if name.startswith("pacing_tension_"):           # C.16
        return _pace(h, name)
    if name.startswith("reader_engagement_"):        # C.17
        return _engage(h, name)
    if name.startswith("setups_payoffs_"):           # C.18
        return _setups(h, name)
    if name == "tests_true_story":
        from kind_samples import build as sample
        folder = Path(tempfile.mkdtemp(prefix="tests_true_", dir=os.environ.get("HOME")))
        p = sample("journalism", folder)
        from src.models import project_kind as pk
        pk.set_current(p)
        ed = _editor(h, p, p.manuscript.chapters[0])
        ed.tests_row.sync()
        h._settle(app)
        return ed, ed
    p = _novel()
    ed = _editor(h, p, p.manuscript.chapters[1])
    _select_all(ed)
    if name in ("tests_results_novel", "tests_results_many"):
        ct.set_session(None)
        for kind in (ct.VOICE, ct.PERSONALITY, ct.EMOTION):
            tests_tab.run(ed, kind)
        tests_tab.run(ed, ct.TEST, character=p.characters[0], emotion="fear")
        h._settle(app)
        if name == "tests_results_novel":
            return ed, ed
    # tests_results_many (D.15) goes on: the stand-in's three below make six
    # results (the failed model's plain card takes the scan's place), one
    # running and one "needs a model": the newest open, two folded, Earlier (3).
    # tests_model_novel: a stand-in's results, drawn as they would land (no model is run)
    passage = tests_tab.passage_of(ed)
    chapter = p.manuscript.chapters[1]
    model = "mlx-community/Cydonia-24B-v3.1-4bit"
    failed = ct.plain_emotion(p, passage, chapter,
                              notice=ct.why_failed("darthcrawl/skyfall-31b-v4.2-mlx-4bit",
                                                   timed_out=True))
    tests_cards.add(ed, failed, show=False)
    test = ct.result(ct.TEST, ct.MODEL, None, chapter, model=model,
                     items=[{"name": "Mara", "situation": "They feel fear.", "emotion": "fear",
                             "lines": ["Not now. Not with the tide turning.",
                                       "I'm fine. Go and see to the ropes.",
                                       "Don't look at me like that, Jonah."],
                             "why": "short lines, contractions, orders instead of feelings"}],
                     about="Mara: fear")
    tests_cards.add(ed, test, show=False)
    got = cp.parse_emotion(
        "CHARACTER: Mara\nFELT: fear | 4\nALSO: sadness\nSHOWN BY: \"hands would not stop "
        "shaking\" [1]\nSHIFT: from fear to anger at Jonah\nHELD BACK: grief | \"watched the "
        "black water\"\nTOLD OR SHOWN: SHOWN\nEND\nCHARACTER: Jonah\nFELT: tenderness | 2\n"
        "SHOWN BY: \"I only meant to help\" [3]\nTOLD OR SHOWN: SHOWN\nEND", passage,
        ["Mara", "Jonah"])
    emo = ct.result(ct.EMOTION, ct.MODEL, passage, chapter, model=model,
                    items=[ct._shift(dict(c), passage.start) for c in got["characters"]],
                    dropped=1)
    tests_cards.add(ed, emo, show=False)
    tests_cards.running(ed, {"kind": ct.PERSONALITY, "model": model, "short": "Cydonia 24B",
                             "what": passage.what(), "title": chapter.title, "about": "",
                             "waiting": True}, show=False)
    tests_cards.reveal(ed)
    h._settle(app)
    return ed, ed

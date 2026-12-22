"""X.12 (12 Dec): the drafting and revising prompts mended.

The 11 December reading of every prompt (``docs/publishing/right_context.md``,
findings P1 to P4, P6, P11, P12) found prompts that assume fiction for
every kind of writing, rules that contradict the task they ride with,
rules said two and three times, and prompts outside the prompt bank and
the house rules. Each mend has a name here, so it can be measured alone
and put back alone:

* ``kind``: the beat prompt's form follows the manuscript's kind, and the
  words "chapter", "manuscript", "book" go through ``project_kind.say``
  (a Novel's prompts are unchanged, byte for byte);
* ``prose_only``: a task that must return prose only is told "do not
  invent story facts" alone, never "if the project does not say, say so";
* ``why``: where a WHY line is asked for, the request says so in place of
  "passage only, no commentary";
* ``one_sentence``: Sharpen and Mend ending have a system line of their
  own that asks for the sentence or the paragraph, not the whole passage;
* ``no_outline``: the long-form rules that name "the outline" and "the
  chapter so far" ride only with the prompts that hold them;
* ``said_once``: the do-not-write list, "invent nothing" and the beat's
  description said once in a request;
* ``bank``: beat talk, beat questions, reshape and seams registered in the
  prompt bank, with the house rules that fit them; the older long-form
  writer given the house rules and the lookup instructions for its tier;
* ``talk_short``: beat talk's first turn on a small model asks for the
  critique and the question only (the reading of a reply is not asked on
  the first turn, where there is none);
* ``rephrase_heads``: the Rephrase window's found world context and
  thesaurus entry under headings of their own, not under "Scene:";
* ``format_last``: the reply's format said once, last, in the request.

``OLD_WAY`` sends every prompt as before this piece (rule X2); ``OFF``
holds the mends a measure did not keep (put back; the Outcome of X.12
says which). X.13 added its own mends for the critique, check and chat
prompts to :data:`CHANGES` (each named there), and X.13b its mends of the
prompts that carry a character's or the writer's voice; ``OLD_WAY`` puts
them back too. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Set

#: Every mend, in the brief's order (X.12's, then X.13's).
CHANGES = ("kind", "prose_only", "why", "one_sentence", "no_outline", "said_once", "bank",
           "talk_short", "rephrase_heads", "format_last") + (
    # X.13 (12 Dec): critique, checks and the chat (``chat_short``, ``check_prompts``):
    "chat_short",         # the chat's modes and blocks, a short version for a small model
    "plot_short",         # the Plot tab's assistant, likewise
    "kind_checks",        # this area's instructions in the kind's words (a Novel's unchanged)
    "comment_out",        # no code comment and no emoji in the promise check's prompt (P7)
    "true_figures",       # "CHAPTER TEXT (all N words)" when the whole chapter is sent (P8)
    "anchor_once",        # "anchor every action to a quote" once per report (P4)
    "one_option",         # the passage critique: no "give one option" beside three rewrites,
                          # and its top-up and fix calls carry its first call's rules
    "judge_example",      # the flag judges' answer line cannot be copied as an answer (P10)
    "overdesc_temp",      # the overly-descriptive verdict at 0.3, as its chapter pass (P10)
    "wb_model",           # the Worldbuilding chat on the Worldbuilding model when one is set (P9)
    "story_split") + (    # story check on a small model: findings and facts asked apart
    # X.13b (12 Dec): the prompts that carry a voice (``voice_block``, ``voice_fit``):
    "voice_upto",         # a character's lines and reading only from up to the point asked (V1)
    "voice_block",        # the interview (and OOC:) on the voice block: lines for the question,
                          # how traits show in speech, the reading as instructions, no
                          # placeholder, a plain line when there are no lines (V2 to V5)
    "voice_tests",        # the Tests tab's "three lines in their voice" on the voice block
    "voice_speech",       # drafting's per-speaker lines: the most characteristic, not the first
                          # two (V6)
    "speech_names",       # drafting's per-speaker lines attributed against every name in the
                          # project, not the scene's two (a fault: one was given another's line)
    "voice_critique",     # the passage critique's HOW THESE CHARACTERS TALK on the voice block
    "voice_order") + (    # the writer's voice brief: measures, then passages, then rules
    # S.10 on (20 Dec): the prompts brought to the standard (``prompt_standard``):
    "rules_critique",     # the house rules, once, on the Critique tab's reports (S.10)
    "rules_analyze",      # on the Analyze reports (S.11)
    "rules_tests",        # on the Tests tab's, the emotional arc's, the relationships' (S.12)
    "rules_judges",       # on the flag judges and the overly-descriptive verdicts (S.13)
    "rules_analyze_claims",                          # one prompt of a group, put back alone
    "rules_knows", "rules_wants", "rules_emotion",   # (S.14): an Analyze report's
    "rules_hook", "rules_setups",                    # ``rules_analyze_<name>``, a test's ``rules_<job>``
    "report_kind") + (    # the kind's words where X.13 left a Novel's (a Novel's unchanged)
    # Z.3 (20 Dec): a part's form (``part_forms``) told to every model:
    "form",               # the form's line in place of the family's, and one sentence in
                          # the kind's block, for a part with a form (none: as before)
    # Z.5 (20 Dec): a true story's part with a form drafted from its cards only:
    "reporting",          # one sentence after the form's line: only the material's facts,
                          # TK where one is missing, a quotation word for word
    # Z.8 (20 Dec) left one switch, ``rules_package``, off for three line-answering
    # requests; Z.19 (21 Dec) split it, one a request, each measured off and on:
    "rules_headlines",    # the house rules on Suggest headlines (``article.headlines``): on
    "rules_pitch",        # on the Pitch's two lines (``article.pitch``): on
    "rules_abstract",     # on the paper's abstract (``paper.abstract``): off (in OFF)
    # Z.15 (21 Dec): a paper's section drafted from its cards only:
    "references",         # one sentence after the form's line: cite only the marks in the
                          # material, as written there; [citation needed] where support is
                          # missing (``references_check.SENTENCE``)
    # S.15 on (21 Dec): the last batch, each group's switch in OFF until S.23
    # measures it off and on (``prompt_standard.words(…, switch=…)``):
    "kind_drafting",      # drafting's own lines in the kind's words: the brief's voice line,
                          # the ideas' kinds, the payoff question, the told plan (S.15)
    "kind_chats",         # the chats', the Plot tab's, the planner's and the older long-form
                          # writer's own lines and tool notes in the kind's words (S.16)
    "rules_chats",        # the house rules on the research brief, the Plot tab, the planner
                          # and the long-form writer's synopsis, which had none (S.16)
    "kind_readings",      # the book check's and the editor's readings' own lines in the
                          # kind's words (S.17, ``reading_kind``)
    "rules_readings",     # those eleven readings' prompts from the bank, the house rules once
                          # ("lines" where the app parses the answer, else "critique") (S.17)
    "kind_people",        # the character arc's and the personality snapshot's own lines in
                          # the kind's words (S.18, ``people_kind``)
    "rules_people",       # the arc, the snapshot, the interview, voice naming, the voice
                          # reading and proofreading from the bank, the house rules once, the
                          # snapshot's and proofreading's formats after the text (S.18)
    "kind_companion",     # the companion's four requests' and the submission package's own
                          # lines in the kind's words ("THE SHOW: … a podcast of 30 episodes")
                          # (S.19, ``companion_kind``)
    "rules_companion",    # the companion's reader pass, judge, three fixes and fix options
                          # from the bank, the house rules once ("lines") (S.19)
    "rules_package_book",   # the submission package's synopsis, query and blurb from the
                            # bank, the house rules once ("lines") (S.19)
    "kind_world",         # the world's and the cards' own lines in the kind's words: "a
                          # writer", the field prompts' "the manuscript", the older search's
                          # "chapter" (S.20, ``world_kind``)
    "rules_world",        # canon fill, the world check, the two field prompts, story memory,
                          # compact, the older search's and the export's summaries from the
                          # bank, the house rules once; the field prompts' format last (S.20)
    "world_check_as_of",   # the world check told each element as of the part checked
                           # ("As of …" lines, PC.13 (a); with ``world_as_of_context.ON``) (S.20)
    "kind_rewording",     # passage pick's and word suggestions' own lines in the kind's words
                          # ("the passage a writer means in their episode") (S.21,
                          # ``rewording_kind``)
    "rules_rewording",    # the Rephrase window, who speaks, its chat turn, passage pick, word
                          # suggestions, world words, adaptation and the two speech passes from
                          # the bank, the house rules once; speech's format after the text,
                          # never read aloud (S.21)
    "kind_studio",        # the Video Studio's own lines in the kind's words: "Given a chapter",
                          # "Chapter title:", "Chapter intent:", the found "Chapter Planning — …",
                          # the slide assistant's "video-book" (S.22, ``studio_kind``)
    "rules_studio",)      # the Studio's twelve requests from the bank, the house rules once
                          # ("lines" for what the app reads or keeps, the chat's for the card's
                          # chat and the slide assistant, every task's for the export tip) (S.22)

#: S.10 to S.13: the standard's switches (``prompt_standard``). With all of
#: them off every one of those requests is as it was before S.10.
STANDARD = CHANGES[CHANGES.index("rules_critique"):CHANGES.index("report_kind") + 1]

#: True: every prompt in this area as before X.12 (and X.13's and X.13b's).
OLD_WAY = False

#: Mends put back because a measure fell with them (none when empty).
#: X.13: ``story_split`` (on the box read as small, the two requests gave 1
#: and 2 false findings in three runs, none before; caught the same) and
#: ``judge_example`` (the style judge's verdicts averaged 49.2 of 71 right in
#: six runs against 53.0 before, every reply read both ways: inside the
#: rule's noise, but lower in five runs of six, with nothing gained).
#: X.13b (box, 12 Dec; three rounds each, switch off and on): ``voice_speech``
#: (drafting's lines by speaker: margin -0.62, -0.92, -0.48 → -1.11, -0.86,
#: -0.85, no rise), ``voice_critique`` (nearest 0.89, 0.78, 1.0 → 1.0, 1.0,
#: 1.0, inside the noise) and ``voice_order`` (the writer's distance 3.07,
#: 3.02, 3.13 → 3.26, 3.33, 2.42, no rise), and ``voice_tests`` (the Tests
#: tab's three lines: nearest 1.0, 0.92, 0.79 → 1.0, 0.88, 0.96, no rise,
#: though the copied share fell from 0.16-0.21 to 0.02-0.07): the gate asks
#: for a rise in nearest or margin.
#: **Turned on by the writer's word** (18 Dec, questions X.13b (a) and (b);
#: round 241): ``voice_tests``, for a third of the copying at the same
#: nearness, and ``voice_critique``, so that a passage is never shown lines
#: from later in the story.
#: S.14 (box, ``fast``, 20 Dec; seven rounds each, off and on): the house rules
#: gained nothing on these three, which answer in lines the app reads, and
#: they did worse: ``rules_knows`` (Who knows what: 29, 29, 29, 31, 30, 31, 31
#: → 28, 25, 30, 27, 29, 25, 30; a fall both times), ``rules_analyze_claims`` (Claims,
#: percent of its picks that are marked: 50 in six, 47.4 → 47.1, 47.1, 40,
#: 52.9, 52.9, 42.1, 42.1; a fall the first time) and ``rules_wants`` (Wants
#: and subtext: 21, 22, 22, 22, 23, 23, 23 → 22, 20, 19, 21, 23, 21, 23; inside
#: the rule's noise, but lower in four of seven). On Gemma 4 (this computer,
#: read as small; two rounds, which gave the same figures each time) Wants fell
#: too (20, 20 → 18, 18), and so did three more, put back with them:
#: ``rules_emotion`` (Emotion: 32, 32 → 31, 31), ``rules_hook`` (Hook and
#: opening: 15, 15 → 14, 14) and ``rules_setups`` (Setups and payoffs: 13, 14 →
#: 12, 11). (On Gemma Who knows what rose, 17, 20 → 22, 24, and Claims, 53.3 →
#: 61.5: kept back for the box's fall.)
#: Z.19 (21 Dec; ``measure_standard.py --parts package``: the box's ``fast``
#: seven rounds, Gemma 4 on this computer two, each switch off then on; runs in
#: ``tier_runs/2026-12-21-standard-*-z19-package.json``). ``rules_headlines``
#: (eight invented articles, five headlines each: read and within the limit,
#: less those holding something the article does not) ``fast`` 39, 34, 38, 34,
#: 39, 34, 33 → 37, 28, 39, 36, 36, 33, 36 (noise 6), Gemma 38, 33 → 38, 36:
#: no worse, **on**. ``rules_pitch`` (the same eight: the two lines read, less
#: what is not in the article or its notes) 8 every round, off and on, on both:
#: **on**. ``rules_abstract`` (two invented papers: inside the length line,
#: less what is not in the paper) ``fast`` 2, 2, 2, 1, 2, 2, 1 → 0, 1, 2, 2, 0,
#: 1, 1 (noise 1), Gemma 1, 2 → 0, 1 (noise 1): inside the rule's noise on both,
#: but lower in four rounds of seven on the box and in both on Gemma, never
#: higher there; with the rules the box worked out a figure the paper does not
#: state (a difference, "39 ms") in 4 abstracts of 14, none without, and
#: Gemma's abstracts fell under the length line (3 of 4 against 1). **Kept
#: off**, as S.14 kept ``rules_wants`` (question Z.19 (a)).
#: S.15 to S.22 (21 Dec): built behind the switches in ``BATCH``; S.23 measures
#: each off and on, on the box and Gemma 4, and takes one out only where neither
#: falls (``MEASURED_ON``).
#: S.23 (21 Dec; ``measure_standard.py --parts <group>``: each switch's tasks by
#: the sweep's own builders on its invented project, the box's ``fast`` sized
#: for 32,768 tokens three rounds (seven where the first three went both ways),
#: Gemma 4 on this computer for 16,384 read as small two (five for the two
#: words switches it put lower); a run's score is, task by task, 1 when the app
#: read the replies, less what they state that no request held
#: (``not_in_reporting.missing``); runs in ``tier_runs/2026-12-21-standard-*-
#: s23-*.json``). **On:** ``kind_drafting`` (5 tasks, a Podcast and an article:
#: ``fast`` -282, -291, -229 → -257, -259, -259, noise 62; Gemma -237, -238 →
#: -162, -222), ``kind_world`` (5 tasks: 1, -3, 4 → 7, 0, 3; Gemma -17, -23 →
#: -12, -14), ``rules_world`` (8: -6, -4, -9 → -3, -6, -4; Gemma -21, -7 → -9,
#: -8), ``world_check_as_of`` (``measure_world_as_of.py --uses world_check``, of
#: 4: ``fast`` 0, 0, 0 → 2, 2, 2; Gemma 0, 0 → 4, 4), ``kind_readings`` (5
#: tasks: ``fast`` seven rounds 5, 7, -8, -2, 7, 5, 3 → 1, 1, 1, 1, 1, 5, 7,
#: lower in three; Gemma 2, 1 → 9, 8), ``rules_companion`` (4: -5, 1, -4 → -3,
#: -5, -4; Gemma 0, 0 → -1, 1) and ``rules_package_book`` (3: 3, 3, 2 → 3, 3,
#: 3; Gemma 3, 3 → 3, 3). **Kept off:** ``rules_readings`` (``fast`` seven rounds
#: 0, 0, 0, -10, -4, 0, 2 → -4, -8, 3, 2, 5, -4, -1: a fall on the first three,
#: over seven inside the noise but lower in four; Gemma -10, 6 → 0, 3), ``rules_people`` (``fast`` seven
#: rounds 0, 0, -2, 2, -1, 3, -7 → -8, -3, 0, 0, 1, 0, -4: inside the noise,
#: lower in four of seven; Gemma -5, -1 → 2, 1), ``kind_people`` (``fast`` -1,
#: 0, -1 → 0, -1, 1; Gemma five rounds 2, 3, 1, -2, -7 → 0, -2, -3, -7, -2,
#: lower in four of five) and ``kind_companion`` (``fast`` -2, -2, -15 → 0, -3,
#: -2; Gemma five rounds 8, 7, 7, 5, 6 → 4, 2, 0, 1, 5, lower in all five), as
#: S.14 kept ``rules_wants``. S.23b measured the rest.
#: S.23b (22 Dec; the same measure, but a single plain English word with a
#: capital, "Fixes", "Repetitive", is no longer counted as a thing not in the
#: material (question S.23 (e)), and a Studio reply is read by the Studio's own
#: parser; runs in ``tier_runs/2026-12-2?-standard-*-s23b-*.json``). **On:**
#: ``kind_chats`` (22 runs, a Podcast and an article: ``fast`` seven rounds
#: -153, -137, -164, -163, -104, -107, -145 → -127, -143, -141, -151, -132,
#: -117, -141, noise 60, lower in three; Gemma -135, -147 → -122, -122),
#: ``rules_chats`` (5: -48, -27, -32, -37, -34, -31, -26 → -30, -42, -28, -31,
#: -29, -18, -19, noise 22, lower in one; Gemma -36, -17 → -25, -11),
#: ``kind_rewording`` (4: 2, 2, 2 → 2, 2, 2; Gemma 4, 4 → 4, 4),
#: ``rules_rewording`` (8: six rounds -20, -12, -14, -1, -20, -12 → -8, -6, -3,
#: -3, -12, -7, lower in one; Gemma -6, -1, -2, 0 → 1, 1, 1, 2), ``kind_studio``
#: (12: seven rounds -8, -7, -5, -11, -5, -7, -4 → -6, -7, -8, -8, -2, -4, -4,
#: noise 7, lower in one; Gemma five -5, -7, -3, -1, -5 → -8, 3, -1, -7, -2,
#: noise 6, lower in two, read 49 of 60 → 46), ``rules_studio`` (12: -2, -1, 2
#: → 2, 2, 2; Gemma -1, 0 → 2, 2); and, measured again with the mended count,
#: ``rules_readings`` (11: seven rounds 4, -1, 6, -3, 1, 0, 1 → 4, 1, -2, 4, 3,
#: 3, 9, noise 9, lower in one; Gemma 7, 7 → 8, 7), ``rules_people`` (6: 2, 2,
#: 2 → 4, 5, 4; Gemma five 5, 5, 4, 4, 5 → 3, 5, 4, 4, 5, noise 1, lower in one)
#: and ``kind_people`` (4: 0, -1, 0 → 2, -1, 0; Gemma five -1, 3, -2, 2, 2 →
#: -2, 3, 2, 3, 0, noise 5, lower in two). **Kept off:** ``kind_companion``
#: (12: ``fast`` seven rounds 7, 4, 5, 6, 0, 2, 9 → 6, 6, 5, 4, 7, 5, 7, lower
#: in three; Gemma five 9, 7, 6, 10, 8 → 8, 9, 10, 9, 6, inside the noise of 4
#: and higher on average, but lower in three of five: the fall rule's "lower in
#: most rounds", question S.23b (a)).
BATCH: Set[str] = {"kind_drafting", "kind_chats", "rules_chats", "kind_readings",
                    "rules_readings", "kind_people", "rules_people", "kind_companion",
                    "rules_companion", "rules_package_book", "kind_world", "rules_world",
                    "world_check_as_of", "kind_rewording", "rules_rewording", "kind_studio",
                    "rules_studio"}
MEASURED_ON: Set[str] = {"kind_drafting", "kind_world", "rules_world", "world_check_as_of",
                         "kind_readings", "rules_companion", "rules_package_book",
                         # S.23b
                         "kind_chats", "rules_chats", "kind_rewording", "rules_rewording",
                         "kind_studio", "rules_studio", "rules_readings", "rules_people",
                         "kind_people"}
OFF: Set[str] = {"story_split", "judge_example", "voice_speech", "voice_order",
                 "rules_analyze_claims", "rules_knows", "rules_wants", "rules_emotion",
                 "rules_hook", "rules_setups", "rules_abstract"} | (BATCH - MEASURED_ON)


def on(name: str) -> bool:
    """The mend ``name`` is in use."""
    return not OLD_WAY and name not in OFF


#: Z.5 (20-21 Dec): mends left out of the beat's system prompt when drafting
#: on a model of the writer's server ("server") or on this computer ("local"),
#: because Z.5's measure (``scripts/measure_reporting_drafts.py``; the runs in
#: ``docs/publishing/tier_runs/2026-12-2?-reporting-*.json``; two rounds of the
#: twelve invented pieces, two facts left out of each) found a count worse
#: with them. The form's line alone gave more things not in the reporting
#: everywhere (24 drafts: box ``fast`` 130 against 64, ``critic`` 21 against 5,
#: Gemma 4 20 against 13). With the reporting sentence after it fewer (60, 2,
#: 5) and a TK for most facts left out (46, 46 and 29 of 48), but shorter
#: drafts: on the box 15 of 24 short of the form's length against 8 and 9 (and
#: on ``critic`` 7 outline cards missed of 128 against 4); on Gemma, already
#: short every time, a median of 138 words against 334. The one mend tried
#: ("Where a fact is not in the material, write TK.") was no better: the
#: drafts as short, and on Gemma 11 made up against 10. So both are off in
#: both places (the brief's rule). The check on every draft runs everywhere,
#: whatever this holds; checklist section 3, Z.5, asks the writer.
#: **The writer, 21 Dec** (questions Z.5 (a) to (c), the recommendations
#: taken): on for the server (the sentence, with the form's line before it,
#: the wording measured), still off on this computer. The form's line goes in
#: the beat's prompt only with the sentence after it (``beat_system``).
#: Z.15 (21 Dec, ``scripts/measure_section_drafts.py``, eight invented
#: sections, two rounds, old wording against new): the references sentence
#: is on for the server: on ``fast`` drafts with an invented citation 1 of
#: 16 against 4 (citations 2 against 4), on ``critic`` 0 against 1, nothing
#: else worse (a card missed on ``fast`` was found with the old wording too,
#: four rounds more of that piece). Off on this computer: Gemma 4's drafts
#: were 20 to 240 words, with no citation either way, and with the sentence
#: shorter still (median 30 words against 50) and 3 more cards missed of 64.
BEAT_OFF: Dict[str, Set[str]] = {"server": set(),
                                 "local": {"form", "reporting", "references"}}

#: True only while ``scripts/measure_reporting_drafts.py`` measures the
#: wording "form" (the form's line with no sentence after it); the app
#: never sends that wording (the writer, 21 Dec, Z.5 (c)).
FORM_ALONE = False


def beat_on(name: str, where: Any = None) -> bool:
    """The mend ``name`` is in use in the beat's system prompt for a model
    ``where`` ("server", "local"; None: as ``on``)."""
    return on(name) and name not in BEAT_OFF.get(where or "", ())


# ── The kind of writing (P1, P2) ─────────────────────────────────────────

def novel(project: Any) -> bool:
    """A Novel with no renamed words (or no project): every prompt as today."""
    try:
        from src.models import project_kind as pk
        return pk.unchanged(project)
    except Exception:
        return True


def say(project: Any, text: str) -> str:
    """``text`` in the project's words ("chapter" → "episode" for a
    podcast); unchanged for a Novel or with the mend off. Only for the
    app's own instructions and headings, never for the writer's text."""
    if not text or not on("kind") or novel(project):
        return text
    from src.models import project_kind as pk
    if len(text) <= 12000:
        return pk.say(project, text)
    return "\n\n".join(pk.say(project, p) for p in text.split("\n\n"))


def family(project: Any) -> str:
    """"written", "spoken" or "article", by the open manuscript's kind."""
    try:
        from src.ai import format_voice
        from src.models import project_kind as pk
        return format_voice.family_of(pk.kind_of(project))
    except Exception:
        return "written"


#: How a beat is written in each family but the written one (the adaptation
#: prompt's form lines, without the section's heading, which a beat has not).
BEAT_FORMS = {
    "spoken": ("Write it as a script to be said aloud: each speaker's lines after their label "
               "in capitals and a colon (HOST:, NARRATOR:, or a person's first name: MARA:); "
               "what is not said in a cue on its own line ([MUSIC: …], [SOUND: …]{cues}). "
               "Write for the ear: short sentences."),
    "article": ("Write it as part of an article: plain paragraphs that report what the material "
                "holds, who said what and where it comes from; no speaker labels, no cues, no "
                "scene the material does not give."),
}
VIDEO_CUES = ", and what is seen as [VISUAL: …] or [B-ROLL: …]"

#: What the beat's reply is, by family ("prose" for a Novel, as before).
WHAT = {"written": "prose", "spoken": "the script", "article": "the text"}


def what_is_written(project: Any) -> str:
    """"prose" for a Novel (and with the mend off); "the script" or "the
    text" for the other kinds."""
    if not on("kind") or novel(project):
        return "prose"
    return WHAT.get(family(project), "prose")


def form_line(project: Any, chapter: Any = None) -> str:
    """The form a beat is written in, for any kind but a Novel ("" for a
    Novel, whose prompt says "Show it in scene" as before). Z.3: for a
    part with a form (``chapter`` given, the mend ``form`` on), the form's
    own line takes the place of the family's."""
    if not on("kind") or novel(project):
        return ""
    own = part_form_line(project, chapter)
    if own:
        return own
    fam = family(project)
    text = BEAT_FORMS.get(fam, "")
    if fam == "spoken":
        try:
            from src.models import project_kind as pk
            video = pk.kind_of(project) == "video_series"
        except Exception:
            video = False
        text = text.format(cues=VIDEO_CUES if video else "")
    return text


_FICTION = re.compile(r"You draft fiction for a writer")
_SCENE = re.compile(r"\nShow it in scene: what the people do and say, in this story's places "
                    r"and things\. ")
_PROSE_ONLY = "Write prose only: no title, no heading, no notes, no summary before or after."


def part_form_line(project: Any, chapter: Any) -> str:
    """Z.3: the part's form's line for a model ("" with no part, no form,
    or the mend ``form`` off)."""
    if chapter is None or project is None or not on("form"):
        return ""
    try:
        from src.data import part_forms
        form = part_forms.form_of(project, chapter)
    except Exception:
        return ""
    return form.form_line if form is not None else ""


def beat_system(text: str, project: Any, chapter: Any = None, tier: Any = None,
                where: Any = None) -> str:
    """The beat's system prompt for the project's kind: a Novel's as it
    was; any other kind is told its form in place of "fiction" and "show it
    in scene", in its own words (Z.3: the part's own form when it has
    one). Z.5: ``where`` the model is ("server", "local"): a part's form,
    and the reporting sentence after it, are left out where ``BEAT_OFF``
    says (the family's line as before Z.3)."""
    part = chapter                                      # Z.15: the part, whatever ``form`` says
    if not beat_on("form", where):
        chapter = None
    form = form_line(project, chapter)
    if not form:
        return text
    if part_form_line(project, chapter):                # Z.5: after the form's own line only
        from src.ai import reporting_check
        told = reporting_check.line(project, chapter, where)
        if told:
            form = f"{form}\n{told}"
        elif not FORM_ALONE:                            # the writer, 21 Dec (Z.5 (c)): the
            form = form_line(project, None)             # form's line only with the sentence
    from src.ai import references_check                 # Z.15: a paper's section only
    cite = references_check.line(project, part, where)
    if cite:
        form = f"{form}\n{cite}"
    what = what_is_written(project)
    text = _FICTION.sub("You draft a writer's work", text)
    text = _SCENE.sub("\n", text)
    text = text.replace(_PROSE_ONLY, f"Write {what} only: no title, no heading, no notes, "
                                     "no summary before or after.")
    first, _, rest = text.partition("\n")
    return say(project, f"{first}\n{form}\n{rest}" if rest else f"{first}\n{form}")


# ── Said once (P4) ───────────────────────────────────────────────────────

_BEATS_HEAD = re.compile(r"^Beats:\s*$")
_BEAT_LINE = re.compile(r"^\s+\d+\.\s")


def plan_without_beats(text: str) -> str:
    """The plan's part without its list of beats (the outline in the same
    request holds them): the beat's description said once."""
    out, skipping = [], False
    for line in (text or "").split("\n"):
        if _BEATS_HEAD.match(line):
            skipping = True
            continue
        if skipping and _BEAT_LINE.match(line):
            continue
        skipping = False
        out.append(line)
    return "\n".join(out)


# ── Which rules ride with which job (P3) ────────────────────────────────

#: The drafting jobs that hold no outline and no "chapter so far": the
#: revision of a beat, Sharpen, Mend ending and the mend of a read finding.
MENDS = ("draft.revise", "draft.join", "draft.sharpen", "draft.ending")


def draft_task(job: str) -> str:
    """The house rules' task for a drafting job: ``long_form`` for the beat
    (its rules name the outline and the chapter so far, which it holds);
    ``mend`` for a job that holds neither."""
    if job in MENDS and on("no_outline"):
        return "mend"
    return "long_form"


def sharpen_job() -> str:
    return "draft.sharpen" if on("one_sentence") else "draft.revise"


def ending_job() -> str:
    return "draft.ending" if on("one_sentence") else "draft.revise"


def format_line(text: str) -> str:
    """``text`` as the request's last line when ``format_last`` is on, else
    "" (the system prompt says it, as before)."""
    return text if on("format_last") else ""

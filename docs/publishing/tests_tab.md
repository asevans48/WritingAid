# The Tests tab: what is on it, and how it works without a model

Written 28 November 2026, after the writer asked: "are there other tests
an AI model like Skyfall or Cydonia can help with? Can we build some
rules so these work if no AI (local, remote server, or online) is
configured?" C.1 builds the tab; C.2 and C.3 add to it. This file adds
four more tests (C.4 to C.7) and the rules every test on the tab follows
when there is no model. It is a proposal: the writer's answers are in
[checklist.md](checklist.md) section 3 ("C.4 to C.7"), and README
decision 22 records them.

**The writer's first answers (28 Nov)** added two tests and one server
piece: "the remote server is fine for analyzing a relationship. can we
show assumptions for the given chapter though? include who knows what.
rewriting a passage does belong in the improve window. tone is separate
from emotion. tone is more about a passage and emotion is about
character emotional state." So: **Tone** (C.8), **Who knows what**
(C.9, the chapter's assumptions included) and **Relationships across
the book** (C.10, on the server; built 30 Nov on a character's page,
🤝 How they see ▸).

**The writer's second answer (28 Nov),** to seven more that were
offered and four that were left out because the book check has them:
"i like the four, reader engagement, setups and payoffs, pacing and
tension, hook and opening." So eight more: **Senses** (C.11), **Whose
narration?** (C.12), **Say it aloud** (C.13), **Check against the
facts** (C.14), and the passage-sized forms of **Hook and opening**
(C.15), **Pacing and tension** (C.16), **Reader engagement** (C.17) and
**Setups and payoffs** (C.18). Not taken up: Blocking, the Listener
test and "Read as…" on Cold read; they stay as ideas at the end of this
file.

The prompts are in [character_prompts.md](character_prompts.md):
8 to 11 for C.4 to C.7, 12 and 13 for C.8 and C.9, 15 to 21 for C.11 to
C.18, with C.1's seven, so the one prompts module holds them all.

## What the tab holds

Write ▸ **Tests** (C.1), after Draft. Two buttons more than C.1 plans
(**🎬 Scene ▾** and **👁 Reader ▾**); every new test is in a menu,
grouped by what it reads:

```
🎭 Emotion  🧠 Personality  🗣 Voice ▾  🎬 Scene ▾  👁 Reader ▾  🎤 Interview ▾      Model: Cydonia 24B  Change…

🗣 Voice ▾  (how people and narrators sound)
   Lines out of voice         C.1
   Test an emotion…           C.1
   Who said it?               C.4
   Whose narration?           C.12
   Say it aloud               C.13

🎬 Scene ▾  (what is on the page)
   Tone                       C.8
   Senses                     C.11
   Whose head?                C.5
   Wants and subtext          C.7
   ──────── this chapter ────────
   Who knows what             C.9
   Check against the facts    C.14

👁 Reader ▾  (how it lands on a reader)
   Cold read                  C.6
   Hook and opening           C.15
   Pacing and tension         C.16
   Reader engagement          C.17
   Setups and payoffs         C.18
```

Each test reads the highlight, or the scene at the cursor when nothing
is highlighted, and its card says which. The two under "this chapter"
use the chapters before as well. Hook and opening reads the open
chapter's opening when nothing is highlighted.

**Narrow rows** (1024 × 600 and 150%): the six buttons shorten before
anything wraps: "Personality" stays, "Interview ▾" stays, the Model
line elides to the model's short name and then to "Model ▾" with the
name in its tooltip. If six do not fit beside the Details button even
so, Emotion and Personality fold into a **🎭 Character ▾** menu at that
width only (the harness decides; C.1's Outcome says which was needed).
*Built with C.5 (round 65), when 🎬 Scene ▾ made six: at 1440 × 900 the six
fit; at 1024 × 600 with Details open, and at 150%, they did not, so
Emotion and Personality fold into 🎭 Character ▾ there (the Model line
elides first).* *G.19 (29 Nov, the writer's answer to C.15 (a)): with 👁 Reader ▾
the row has seven buttons, so at those widths 🎤 Interview ▾ folds into
🎭 Character ▾ too (its last entry, 🎤 Interview ▸ with the characters), and
the row stays one line.*

**Kinds.** The kinds have no word of their own for "scene" (F.1's words
cover chapter, novella and the like), and none is added. For a told
story (a Novel, a Video series, a Podcast) the menus are as above. For a
kind whose fiction checks start off (Editorial series, Journalism;
F.2's `_FICTION_ONLY`) and for a true story (F.9) the character tests
are hidden as C.1 says, and what is left reads the text, not a person:

- **🗣 Voice ▾** holds Say it aloud only, so the button is **🗣 Say it
  aloud** itself;
- **🎬 Scene ▾** becomes **📄 Passage ▾**: Tone, Senses;
- **👁 Reader ▾** keeps Cold read, Hook and opening, Pacing (measured in
  minutes for a spoken kind, F.6; no tension reading for an article),
  Reader engagement, and Setups and payoffs (for a series: G.18's
  promises).

Check against the facts is hidden for nonfiction: its facts are claims
and sources, which have their own report (F.8).

*Built with C.6 (round 66):* until 👁 Reader ▾ is built (with C.15 to C.18,
as the writer agreed), **Cold read** is the second entry of 🎬 Scene ▾, after
Whose head?; it moves to Reader ▾ with it. In a true story (Editorial
series, Journalism, or ticked) **📄 Passage ▾** is on the row where the
character buttons are hidden, holding Cold read; it is hidden in every
other project. Tone (C.8) and Senses (C.11) join it there.

*Built with C.7 (round 67):* **Wants and subtext** is in 🎬 Scene ▾ after
Whose head? and before Cold read (Whose head?, Wants and subtext, Cold read),
on the highlight or **the exchange at the cursor**: the run of paragraphs
with dialogue around the cursor, in its scene, a short paragraph of
narration between two kept in (the scene when the cursor is in narration).
It is hidden in a true story with the other character tests (not in
📄 Passage ▾: it reads people).

*Built with C.8 (round 68):* **Tone** is the first entry of 🎬 Scene ▾
(Tone, Whose head?, Wants and subtext, Cold read) and of a true story's
📄 Passage ▾ (Tone, Cold read), on the highlight or the scene at the
cursor, for every kind. Its card sets the reading beside the chapter
plan's Tone (read when the card is drawn) and, where C.1 has a current
Emotion reading of the same words, says what the characters feel beside
it, as information. The scan names the right tone (or one of its family)
for 22 of 25 passages written for it, so it is shown.

*Built with C.9 (round 69):* **Who knows what** is in 🎬 Scene ▾ below a
line "this chapter", after Cold read (Tone, Whose head?, Wants and subtext,
Cold read, ── this chapter ──, Who knows what). It reads the whole chapter,
whatever is highlighted, and its card says so. It is hidden in a true story
with the other character tests (it reads people). It is also on a
character's page in Story ▸ Characters (**🔎 Who knows what ▸**: the open
chapter, or another chapter that names them). Without a model the card is
your material per character (May know, Told, Wasn't there, your notes)
and the scan's Speaks of it, which finds 3 of 6 planted "too soon" lines
with none false in three sample projects written for it, so it is shown.
**＋ Note who knows…** keeps the line you type in story memory.

*Built with C.13 (round 70):* **Say it aloud** is the last entry of 🗣 Voice ▾
(Lines out of voice, Test an emotion, Who said it?, Say it aloud), on the
highlight or the scene at the cursor; in a true story, where the other Voice
tests are hidden, it is the button **🗣 Say it aloud** before 📄 Passage ▾.
It uses no model in any tier (the tier is not asked; the card is headed
Scan). A Novel: the spoken lines only, grouped by speaker, and a tick on the
card, **Read the narration too (for an audiobook)**, remembered for the
session; a Video series or Podcast: the words as heard; an article: every
paragraph. It runs all five checks for the ear, ticked or not, the way the
page finds them, and changes no tick and adds no mark. Every check clears
two in five on F.5's marked scripts, so all are shown. Right · Not right
counts under the ear check's own name (the page's count).

*Built with C.11 (round 71):* **Senses** is the second entry of 🎬 Scene ▾
(Tone, Senses, Whose head?, Wants and subtext, Cold read, ── this chapter ──,
Who knows what) and of a true story's 📄 Passage ▾ (Tone, Senses, Cold read),
on the highlight or the scene at the cursor, for every kind. It counts, in
the narration (the dialogue left out), how many sentences use each of sight,
sound, touch, smell and taste, with P.2b's word lists (the Sensory detail
check's; no second copy): a bar per sense, "Never used here: smell, taste",
a strip of the paragraphs, and the words with Go to; **Compare with the
whole manuscript** (the kind's word; a novella's own) works out the same
shares for the manuscript that holds the chapter and draws them beside each
bar, kept in memory only. It is information: no Right · Not right, no note,
nothing counted toward readiness or shown in the Critique, and **nothing
stored in any tier**, a model's reading included (`ct.NOT_STORED`). With a
model, prompt 21 sorts the words into real senses and figures of speech,
which are taken out of the counts and listed. Of the words the scan counts
on 15 passages written for it, 73 of 87 are the sense it says, so it is
shown.

*Built with C.14 (round 72):* **Check against the facts** is the last entry of
🎬 Scene ▾, after Who knows what under the line "this chapter" (Tone, Senses,
Whose head?, Wants and subtext, Cold read, ── this chapter ──, Who knows what,
Check against the facts), on the highlight or the scene at the cursor, read
against the style sheet's facts from the chapters before it and the pages of
the people named. Hidden in a true story with the other character tests. When
the book check has read the chapter as it is now with a model, its Continuity
findings in these words are shown "from the book check", with no new reading.
Without a model, two scans: **Differs from their page** (a colour of the
eyes, hair, beard, brows or skin, or an age or height, that is not the one on
the character's page; a note with Right · Not right · Meant, counted under
"scan"), which finds 7 of 8 planted with 2 false on 29 passages written for
it, and **Touches a fact: check it** (a sentence set beside a fact it names
and shares words with; where to look, not a fault), which sets 6 of 12
planted contradictions beside their fact; both clear two in five, so both
are shown. With a model, prompt 16: Goes against, with the fact's own words
and Go to (which opens its chapter), Right · Not right · Meant; This passage
establishes, never written to the style sheet. A model's reading is kept as
C.1's (kind "facts"); nothing else.

*Built with C.12 (round 73):* **Whose narration?** is in 🗣 Voice ▾ between Who
said it? and Say it aloud (Lines out of voice, Test an emotion, Who said it?,
Whose narration?, Say it aloud). It is greyed, its tooltip saying what it needs,
until two characters each have a chapter whose plan names them as its point of
view and 1,500 words of narration or more between their chapters; hidden in a
true story with the other character tests. One card, two questions: **This
passage** (the highlight or the scene at the cursor, the dialogue and the
narrators' names removed: whose telling is it nearest, beside its chapter's
planned narrator) and **the manuscript** (eight passages of about 120 words,
spread through the narrators' chapters, the same each time while the text is
unchanged; the figure beside chance, C.4's card, Try it yourself and Keep the
score). The scan gives each passage to the narrator whose measured telling
(`voice_fingerprint`) is nearest, measured from their other chapters, never the
passage's own: 20 of 48 passages on two published novels told by several
narrators (chance 17), so it is shown, just. With a model, prompt 15 on the
same passages. Go to opens a passage's own chapter. A model's reading is kept
as C.1's (kind "narration"); a scan's or your score only on Keep the score.

*Built with C.15 (round 74):* **👁 Reader ▾** is on the row after 🎬 Scene ▾,
before 🎤 Interview ▾, holding **Cold read** (moved from Scene ▾ and from a true
story's 📄 Passage ▾, which is now Tone, Senses) and **Hook and opening**. It is
shown in every project; in a true story it sits after 📄 Passage ▾. Hook and
opening reads the highlight or, with nothing highlighted, the open chapter's
first 300 words finished at the sentence's end (a Video series' or Podcast's
first 30 seconds at the project's pace); when the words run to the chapter's
end its ending is asked about too. Without a model: the first sentence, and
the Opening pages' own scans on these lines (words before the first line of
dialogue or action, and the sentences before it that look back, Right · Not
right under "scan"): on 16 openings written for it the first is placed right
in 8 and 12 of 18 look-backs are found with 4 false, so both are shown; for a
script, F.6's hook (the first question, turn or reveal, in seconds). With a
model, prompt 17: Hook, Promises, Pull (the Reader's pull scale), Waiting and
Ending; HOOK: NONE and a pull of 2 or less are notes. When the Opening pages'
own model reading of the manuscript as it is now covers the words, it is shown
"from the book check" with no call, and **Ask <model> about these lines** reads
them alone. **Open Opening pages** (a Novel) or **Open the Hook report** (a
script or an article) opens the Critique. Nothing counts toward readiness; a
model's reading is kept as C.1's (kind "hook"). The row folds Emotion and
Personality at 1024 × 600 with Details open and at 150% as before, but with
seven buttons ⇄ Change… still wraps onto a second line there (checklist
section 3 asks).

*Built with C.16 (round 75):* **Pacing and tension** is the third entry of
👁 Reader ▾ (Cold read, Hook and opening, Pacing and tension), on the highlight
or the scene at the cursor, in every project; in an article (Editorial series,
Journalism) it is **Pacing** and no model is asked. In every tier the card
gives the measures (no model, nothing stored): sentence length, paragraph
length and the share of dialogue here, beside the open chapter's and the whole
manuscript's (the kind's word; a novella's own), and the genre's published
figures where a baseline is set (P.3); a Video series or Podcast in seconds
at the project's pace, the cues and labels not counted. They are
`pacing_analyzer`'s and `dialogue_craft.dialogue_share`'s own counts, so there
is no scan to score (T6 binds a scan that judges). A strip marks each
paragraph's sentence length, with the slowest and fastest paragraph and Go to.
**Tension** is on the tension curve's own scale, **1 to 5** (not 0 to 5: the
curve's scale wins; character_prompts.md says so): when the tension curve's
stored reading of the chapter is current and the words are one or more whole
scenes, it is shown "from the tension curve" with no call (and without a model
too), with **Ask <model> about each paragraph**; otherwise prompt 18 reads each
paragraph (groups of three over 12 paragraphs on an on-device model), drawn on
the same strip, with the Peak, each Lull (a note, Right · Not right) and the
Shape (flat with every paragraph calm or low is a note). Without a model the
line says "a model reads the tension" (T5). **Open the tension curve** opens
the Critique's Scene outline on this chapter; a Video series or Podcast also
has **Open the pacing map**. Nothing counts toward readiness; a model's
reading is kept as C.1's (kind "pace"), its measures not; the tension curve's
store is never written. Cydonia 24B's tension, read twice on 25 passages, was
the same for 87% of 102 paragraphs and within one point for 99% (kappa 0.95).

*Built with C.17 (round 76):* **Reader engagement** is the fourth entry of
👁 Reader ▾ (Cold read, Hook and opening, Pacing and tension, Reader engagement),
on the highlight or the scene at the cursor, in every project. Without a model,
**Where a reader may drift (a scan)**: a paragraph over 150 words with no
dialogue and no action (the Opening pages' `first_happening`), two or more
sentences in a row that look back (its `looking_back`), a paragraph where the
Overly descriptive scan nominates two sentences or more; each with Go to and
Right · Not right under "scan". On 16 passages written for it (49 paragraphs, 9
marked as where a reader drifts) each part names 2 paragraphs, and 1, 2 and 1
of them are marked drifts, so all three are shown (together they find 4 of the
9). **What the text shows** (every tier, worked out each time, never stored):
the paragraphs' lengths, the longest with Go to, and the share of dialogue (none
for a script). With a model, prompt 19: a strip of the paragraphs (held,
drifted, skimmed), the Best line, each Lost me (a note), the Pull on the
Reader's pull scale. **The book check's pull** for the chapter is shown beside
in every tier when the chapter digest is current (read, never made or
written). Every card says "One reader's view, never a prediction of where real
readers stop" ("listener" in a Podcast). **Copy for a reader** (the words and
three questions) and **Open Reader's pull** (the Critique, this chapter's
Reader's pull). Nothing counts toward readiness; a model's reading is kept as
C.1's (kind "engage").

*Built with C.18 (round 77):* **Setups and payoffs** is the fifth entry of
👁 Reader ▾ (Cold read, Hook and opening, Pacing and tension, Reader engagement,
Setups and payoffs), on the highlight or the scene at the cursor, in every
project. Without a model, a scan over the manuscript's other chapters (and the
earlier and later books of a series, by G.16's order and the publish dates) of
each named thing in the words: a name capitalised inside a sentence (not a
character with a page) or a thing named after "the", "a", "her" … twice or
more: **Returns here** ("the brass key: first in chapter 1", Open) and **Comes
back later** ("again in chapter 9", Open). On 8 sample manuscripts written for
it, 12 of the 15 things it calls "met earlier" are marked payoffs and 7 of 7
"met again later" are setups returned to, so both are shown; **Only here** is
right for 3 of 15 (most are scenery), so it is not shown ("Not shown: things
named only here"). When the chapter's outline (the digest) is current, the
setups and payoffs it recorded in these words are shown "from the book check":
with a model chosen, instead of a reading (no call), with **Ask <model> about
these lines**; otherwise beside. With a model, prompt 20 is given the earlier
setups the book check recorded and has not seen paid off (never a later
chapter's): **Sets up** (each with its kind and what a reader will expect) and
**Pays off** (each with the earlier setup, and Open for its chapter); a PAYOFF
naming a number not in the list is dropped and counted. **The app, not the
model, then looks ahead** in the later chapters' outlines and text for each
setup's names, things or two distinctive words: "returns in chapter 9", or "not
returned to in what has been read", a question with Right · Not right · Meant
(counted under "setups"). In a series of a spoken or nonfiction kind, G.18's
promise phrases: the earlier promises these words return to, and the ones made
here, looked ahead the same way (and the earlier ones are given to the model as
setups it may pay off). **Open Setups never paid off** opens the Critique's
whole-manuscript row on that check. Nothing counts toward readiness; a model's
reading is kept as C.1's (kind "setups"); the digests are never written.

| Test | What it asks | Piece | Who it is for |
|---|---|---|---|
| 🎭 Emotion | What does each character feel here, and is it shown or told? | C.1 | every story |
| 🧠 Personality | What does this passage show of each person, and does it match the notes? | C.1 | every story |
| 🗣 Lines out of voice | Which lines don't sound like the speaker? | C.1 | dialogue |
| 🗣 Test an emotion… | Three lines in their voice, for an emotion or a situation | C.1 | one character |
| 🗣 **Who said it?** | With the speaker tags hidden, can a reader tell who says each line? | **C.4** | dialogue |
| 🗣 **Whose narration?** | With the names removed, can a reader tell which narrator is telling this? | **C.12** | more than one point of view |
| 🗣 **Say it aloud** | Which lines trip the tongue or run out of breath? | **C.13** | dialogue; every spoken kind |
| 🎬 **Tone** | What mood does the passage put a reader in, what sets it, where does it turn, and does it match the chapter's planned tone? | **C.8** | every kind |
| 🎬 **Senses** | Which senses does the passage use, and which are missing? | **C.11** | every kind |
| 🎬 **Whose head?** | Whose point of view is each paragraph in, and where does it slip? | **C.5** | a close point of view |
| 🎬 **Wants and subtext** | In this exchange, what does each one want, what do they say, and what do they leave unsaid? | **C.7** | dialogue |
| 🎬 **Who knows what** | In this chapter, what does each character know, not know and assume, and does anyone know something too soon? | **C.9** | every story |
| 🎬 **Check against the facts** | Does this passage say anything different from what the earlier chapters and the character sheets established? | **C.14** | every story |
| 👁 **Cold read** | What does a first reader understand: who, where, when, what happened, what is coming, what is unclear? | **C.6** | every kind |
| 👁 **Hook and opening** | What catches a reader in these lines, what do they promise, where does the reader wait? | **C.15** | every kind |
| 👁 **Pacing and tension** | How fast does this passage move, and where does the tension rise and let go? | **C.16** | every kind |
| 👁 **Reader engagement** | Where is a reader held, where do they drift, where would they skim? | **C.17** | every kind |
| 👁 **Setups and payoffs** | What does this passage set up, what does it pay off, and is each setup returned to? | **C.18** | every story |
| 🎤 Interview | Talk with the character as they are at a chosen point | C.2 | one character |

### The four the book check already does

Hook and opening, Pacing and tension, Reader engagement, and Setups and
payoffs exist already, for a whole chapter or the whole book: the
Opening pages row and the Hook report, the tension curve and the pacing
measures, the Reader's pull check, and Setups never paid off (with
Callbacks, G.18, for a series). The writer asked for them on the Tests
tab as well (28 Nov). So that nothing is built twice (rules 13 and 14):

- **A test on the tab is the same tool, asked about a passage.** It
  calls the existing module (`readiness_checks.opening`, `hook_retention`,
  `pacing_analyzer`, `scene_tension`, `chapter_digest`) on the highlight;
  it holds no second copy of a scan, a list or a scale. Tension is the
  same 0 to 5 as the tension curve; pull the same 1 to 5 as Reader's
  pull.
- **A current stored reading is shown, not made again.** When the book
  check's reading of the chapter is current and covers the words, the
  card shows it and says "from the book check", with no model call.
- **The card links to the full one:** "Open the tension curve", "Open
  the Hook report", "Open Setups never paid off" (the Critique).
- **Nothing here counts toward readiness.** The book check's own checks
  do that. The tab's notes are scored per model like every other (M.2),
  under their own names.
- **Nothing is taken away:** the Critique's reports stay where they are.

C.3 puts the emotion reading into the Critique and into Suggestions; it
adds nothing to the tab. C.10 (relationships across the book) is on a
character's page in Story ▸ Characters, not on the tab, because it reads
the whole book.

### Tone is not emotion

The writer's line: "tone is more about a passage and emotion is about
character emotional state." So the two are separate tests with separate
lists:

- **Emotion** (C.1): what each **character** feels, from their words,
  actions and the narration about them. One answer per character.
- **Tone** (C.8): the **passage's** mood as a reader meets it, from the
  narration's word choice, sentence rhythm and images. One answer for
  the passage, with where it turns.

They can disagree, and that is often deliberate (a calm character in an
ominous scene). When both readings exist for the same words, the Tone
card says so in one line, as information.

### Why these

They are the questions a writer usually needs a reader for, and a model
can stand in for that reader:

- **Who said it?** is the classic test of distinct voices: cover the
  tags and see whether the speakers can still be told apart. It gives a
  number (8 of 10 lines), and the same number with no model, so the two
  tiers can be compared directly.
- **Whose head?** The book already has a model check (`pov_slips`, from
  the chapter digest) and a no-model note on the Companion (`_pov_notes`,
  "Head-hop?"). Neither runs on a highlight or shows every paragraph's
  point of view, which is what a writer checking a scene wants.
- **Cold read** is what a beta reader gives: what they took away and
  where they got lost. A model given nothing but the passage (no notes,
  no story memory) is a reader who knows only the page. Its answers are
  compared with the writer's notes, so "it thought Jonah was Mara's
  father" shows up as a gap. Its "what happens next" guess, compared
  with the chapter's planned events (7.3's `plan_match`), says whether
  a turn is seen coming.
- **Wants and subtext** reads an exchange for what each speaker is
  after. It is the reading creative models are best at, and the one
  writers most often ask for in dialogue.
- **Tone** sets the passage's mood beside the chapter's planned Tone
  (the chapter plan already has the field), so a scene meant to be
  lighthearted that reads bleak is seen.
- **Who knows what** answers the question a writer keeps in their head
  for every chapter: who has seen what, who has been told, what each
  one believes, and what the reader knows that they don't. Its no-model
  form is useful in itself, because the story ledger already records
  each chapter's facts with their quotes, and the app can tell who was
  in the scene.

### What the writer decided about the ones first left out (28 Nov)

- **Relationship between two characters across the book:** on the
  remote server ("the remote server is fine"): **C.10**, built with the
  server pieces (after 8.1b). For a single chapter, C.9's **Assumes**
  lines already give how each character sees the others there.
- **Tone:** its own test, **C.8**: "tone is separate from emotion".
- **Who knows what:** its own test, **C.9**, with the chapter's
  assumptions: "can we show assumptions for the given chapter though?
  include who knows what".
- **"Rewrite it in their voice":** stays in the Improve window, as
  proposed ("rewriting a passage does belong in the improve window").
  Not a test.

## Which models suit which tests

Cydonia 24B v3.1 and Skyfall 31B v4.2 are TheDrummer's creative
fine-tunes. They are strongest where a test asks a model to be someone:
a character (Test an emotion, Interview) or a reader (Cold read, Wants
and subtext, Who said it?). They are weaker at strict answer formats and
at saying "I can't tell", and they will sometimes invent a quote. The
rules below (line answers, every quote checked, M.2's scoring per model)
are what make them safe to use for the readings. The figures in
`emotion_scores.md` (C.1) and `character_tests_scores.md` (C.4 to C.7)
will say which is better at which; until then nothing here assumes one
model, and every test uses the Character task model (rule 2).

## The rules without a model

"No model" means `task_llm.build_task_llm_override("character")` gives
nothing: no local model chosen, no task server, no cloud key. "The model
failed" means one was found but did not answer usefully. Both follow
these rules. Every test on the tab follows all of them; a brief says
only where its test differs.

**T1. Every test gives a plain result. Never an empty card, never an
error box.** The plain result is, in this order of preference:

1. **A scan:** rules on the text, named as one ("A scan: a model reads
   this better"). Only a scan that meets the bar in T6.
2. **The writer's own material laid out for the question:** their notes
   on the character, their lines' measures (P.8), the chapter's plan.
3. **Ask the writer:** the app sets the test and the writer answers it,
   or hands it to a reader (T8).

Only the two tests that write in a character's voice (Test an emotion,
Interview) have none of these. They say "needs a model", show the
character's notes and their lines so the card still helps, and offer
Change….

**T2. The tier is found once, when the button is pressed,** by
resolving the Character task model as every task does. Nothing loads a
model to find out whether one exists, and nothing probes the network
while the tab paints. With no model the plain result appears at once,
with no wait and no dialog.

**T3. A model that fails gives the plain result, with one sentence
why.** It won't load, the server does not answer, the key is refused,
it takes longer than the time limit (3 minutes for a reading, 1 for a
line: enough for a 31B model on a laptop to give a 700-token answer;
Cancel at any time), or the answer can't be read. A wait for the
on-device model's lock (M.1) is not counted in the limit.
The card shows the plain result under a line such as "Cydonia 24B didn't
answer in time: here is the scan", with **Try again** and **Change…**.
`task_llm.no_model_message()` gives the words when the model could not
be built.

**T4. One card, whoever made it.** A result has the same layout in
every tier, and its heading names who made it: **Scan**, **You** (T8),
or the model's short name. The writer learns one card, and can compare
a scan and a model on the same words.
*Built in D.15 (29 Nov): each result is a framed card in the
Companion's Tests view, the name in its head and a chip saying who made
it; a scan's "A scan: a model reads this better." and its figure fold
under "why ▸" at the card's foot.*

**T5. A scan only says what it can know.** It names the words that
suggested its answer. It gives no strength, no motive, no "out of
character" and no guess at what comes next. Where the model's card has
a line the scan cannot fill, that line says "a model reads this" rather
than being left out, so the writer sees what a model would add.

**T6. Every scan is measured, and must earn its place.** Each scan is
scored on the same marked passages as the models (the benchmark files
in each brief) and its figure goes into its tooltip ("the scan names the
right speaker for 7 of 10 lines on the marked passages"). A scan below
**two in five** is not shown as a result: the test falls back to the
writer's material (T1.2). A scan's notes get Right · Not right like a
model's, counted under `"scan"` (M.2), so the writer sees over time
whether the scan or a model serves them better. It never counts toward
readiness unless it reaches four in five.

**T7. Nothing leaves the machine and nothing nags.** The plain tier
sends nothing anywhere and downloads nothing. The "a model reads this
better" line appears once on a card, never as a dialog and never on
every press. Change… lists the downloaded models and the task servers
(C.1), with one link, **Get a model…**, to Settings ▸ Local Models.

**T8. Ask the writer, where a person is the better judge.** Two tests
have a self-test form, offered in every tier and the only judged form
without a model:

- **Who said it?** with the tags hidden, the writer picks a speaker for
  each line, then sees the answers and their score beside the scan's
  and the model's.
- **Cold read**: **Copy for a reader** copies the passage (cues and
  speaker labels as they are, F.4) with C.6's six questions under it, to
  paste into an email to a beta reader. Nothing is sent by the app.

A self-test's answers are not stored unless the writer presses **Keep
the score** (into the Tests heading of Details, like a reading).

**T9. Scans are not stored.** They take milliseconds and are made again
each time, so a project gains nothing on disk from a scan or a self-test
(rule 11). Model readings are stored as C.1 says.

**T10. Nothing changes the text, in any tier** (rule 5). Go to selects
words; Keep writes only the character's notes.

**T11. Tested in every tier.** Each test has a test with no model (the
plain result, not empty, nothing stored), one with a fake model, and one
with a fake model that raises, one that times out and one that answers
nonsense (each the plain result with its sentence).

## The plain tier, test by test

| Test | No model | With a model |
|---|---|---|
| 🎭 Emotion | Scan: feeling words near names, named feelings as told, dialogue marks (C.1) | prompt 1 |
| 🧠 Personality | Their notes and their lines' measures, side by side (P.8) | prompt 2 |
| 🗣 Lines out of voice | Scan: the lines furthest from their usual measures (`dialogue_craft.line_fit`) | prompt 4 |
| 🗣 Test an emotion… | "Needs a model", with their notes and six of their lines | prompt 3 |
| 🗣 **Who said it?** | Scan: each untagged line given to the nearest speech profile (`speech_profiles`), scored against the tags; and the self-test | prompt 8 |
| 🎬 **Whose head?** | Scan: thought and feeling verbs on a character who is not the point of view (`companion._pov_notes`, on every paragraph) | prompt 9, or the digest's stored slips (`pov_slips`) when they cover these words |
| 🎬 **Cold read** | Scan: who is named for the first time and not introduced, a pronoun before any name, an opening with no place or time words; and Copy for a reader | prompt 10, with nothing but the passage |
| 🎬 **Wants and subtext** | The speakers' goals from their notes, and the exchange's measures: questions left unanswered, who changes the subject, share of the talk (`dialogue_craft`) | prompt 11 |
| 🎬 **Tone** | Scan: tone words from a short list per tone, and the rhythm (sentence length, short sentences in a row, ellipses and dashes), beside the chapter's planned Tone; if the scan is below two in five, the plan and the measures only | prompt 12 |
| 🎬 **Who knows what** | For each character in the chapter: the earlier facts they were there for ("may know: was there in chapter 2") and the ones they weren't; your story-memory notes that name them; a line where they speak of a fact they weren't there for ("Was she told?") | prompt 13 |
| 🎬 **Senses** | Scan: words of sight, sound, smell, taste and touch in the narration, counted per paragraph, with the senses the passage never uses | prompt 21 takes figures of speech out of the counts |
| 🗣 **Whose narration?** | Scan: each passage given to the nearest narrator by the voice measures (`voice_fingerprint`), scored against the chapters' planned points of view | prompt 15 |
| 🗣 **Say it aloud** | The checks for the ear (`ear_checks`: breath, say aloud, lost thread, and the two trials, hard to say and could be misheard) on the spoken lines only. This is the whole test: a model adds nothing | the same |
| 🎬 **Check against the facts** | Scan: sentences that name a fact's subject and share its words, set beside the fact ("touches a fact: check it"); a colour or a number said of a character in the passage that differs from the one in their page's Physical description ("grey eyes" beside "green eyes") | prompt 16 |
| 👁 **Hook and opening** | The Opening pages scans on these lines (words before something happens, backstory up front), the first sentence, and for a spoken kind the first 30 seconds (`hook_retention`) | prompt 17 |
| 👁 **Pacing and tension** | Measures: sentence and paragraph length through the passage, the share of dialogue, set beside the chapter's and the manuscript's own averages (and the genre's where set, P.3). No tension without a model: the line says "a model reads this" (T5) | prompt 18, or the tension curve's stored reading |
| 👁 **Reader engagement** | Scan: where a reader may drift: long paragraphs with no dialogue or action, sentences that look back (the opening scan's), description the Overly descriptive scan nominates | prompt 19, beside the book check's pull |
| 👁 **Setups and payoffs** | Scan over the open manuscript: a named thing given weight here and never mentioned again ("only here: the brass key"), and one that returns here ("first in chapter 2"); for a series, G.18's promise phrases | prompt 20, with the earlier setups the book check recorded |
| Relationships across the book (C.10, server) | Where the two appear together, how often they speak to and about each other, and each chapter's C.9 Assumes lines about the other where they were read | on the server (prompt 14, built 30 Nov: a job, one request a shared chapter; any model, offered with a rough time) |
| 🎤 Interview | "Needs a model", with the character's notes | prompt 5 |

## Measuring C.4 to C.7

One script, `scripts/score_character_tests.py`, with `--test who|pov|cold|wants`
and `--model`, writing `docs/publishing/character_tests_scores.md`
(`--test tone|knows` for C.8 and C.9):

- **Who said it?** needs no marking: any tagged dialogue in
  `benchmark/` is its own answer key. Figure: lines right, beside chance
  (one in the number of speakers).
- **Whose head?** `benchmark/characters/pov.json`: about 20 passages,
  each paragraph marked with its point of view, some with a planted
  slip. Figure: slips found, and false slips per passage.
- **Cold read** `benchmark/characters/cold.json`: about 15 passages,
  each with what a reader should take away and one planted confusion
  (an unintroduced name, an unclear "he"). Figure: confusions found.
- **Wants and subtext** `benchmark/characters/wants.json`: about 15
  exchanges marked with each speaker's want. Figure: want right, judged
  by matching key words, and quotes kept.
  *Built with C.7:* 15 exchanges, 30 speakers, 6 marked as having no
  subtext; the "no subtext" note is counted too. The plain tier is not a
  scan, so it has no figure to earn (T6).

- **Tone** `benchmark/characters/tone.json`: about 25 passages, each
  marked with its tone (and a second), a planted turn in some. Figure:
  tone right (same tone, its second, or its family), turns found.
- **Who knows what** `benchmark/characters/knows/`: three short sample
  projects of four or five chapters, with each character's knowledge at
  the last chapter marked, and two planted "too soon" lines. Figure:
  knows and doesn't-know right, too-soon lines found, false too-soon
  lines.
  *Built with C.9:* three projects of four chapters (harbour, manor,
  station), 25 known and 21 not-known facts marked; in each, one too-soon
  line in the fact's own words and one in other words, a speaker who was
  there, one told on the page and one told in a note (a "doesn't know"
  note in one).

- **C.11 to C.18** (`--test senses|narration|facts|hook|pace|engage|setups`):
  Senses and Whose narration? need no marking beyond the benchmark's
  own passages (sense words marked in 15; narrators known from the
  sample projects). Check against the facts uses the seeded
  contradictions already in `benchmark/seeded` and `benchmark/story`
  (`measure_misses.py`'s), counted on a passage. Hook, pace, engagement
  and setups are scored against the book check's own marked chapters
  where they exist, and otherwise only by the writer's Right · Not
  right (M.2): they are a reader's view, and the card says so. Say it
  aloud is already scored (F.5, M.2's trials).
  *Built with C.14:* `benchmark/characters/facts.json`, 29 passages: the
  fifteen story cases of `benchmark/story/cases.json` (the last chapter as
  the passage) with the facts the style sheet would record from the chapters
  before it written by hand (`benchmark/seeded` holds spelling and grammar
  slips, not facts, so it is not used), and fourteen written for C.14
  (colours, ages and heights against a page; facts told differently).
  *Built with C.12:* `benchmark/characters/narration.json` is not written for
  it: chapters of two published novels told by more than one narrator (The
  Tenant of Wildfell Hall: Gilbert's letters and Helen's diary; The Moonstone:
  Betteredge, Miss Clack, Bruff, Franklin Blake, Ezra Jennings), marked as the
  books themselves say, each kept to its first 1,200 words
  (`score_character_tests.py --test narration --build`).
  *Built with C.18:* `benchmark/characters/setups.json`, 8 short sample
  manuscripts written for it (seven of fiction, one news series), four
  chapters each, the passage the third; in it 26 things are marked as a payoff,
  a setup returned to later (sometimes in other words) or a thread left
  hanging, with the earlier setups a digest would hold written by hand for the
  model (`--test setups`).

Each scan's figure decides whether it is shown (T6). Models are run one
at a time, never alongside the tests (README step 4).

## Ideas not taken up

Offered on 28 November and not chosen. Kept here so they are not
proposed again without a reason:

- **Blocking:** where everyone is and what they hold, through a scene.
  A model helps most here and errs most; it would need scoring first.
- **Listener test:** for a podcast or video, what is remembered after
  one hearing. Cold read with "Copy for a reader" covers part of it.
- **Read as…:** Cold read from a chosen reader (a thriller reader, a
  twelve-year-old). An option on Cold read, not a test.

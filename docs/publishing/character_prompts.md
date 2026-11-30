# Character prompts: emotion, personality, voice and the interview

Written 28 November 2026 for pieces C.1, C.2 and C.3 (README decision 21).
These are the prompts those pieces build. C.1 puts them in one module,
`src/ai/character_prompts.py`, with their parsers. C.2 and C.3 import
them from there and add no copy of their own. Change a prompt here first,
then in the code, and rescore (below).

**Where a prompt lives (from C.9, rule 14).** `character_prompts.py` is
near 3,000 lines, so from C.9 on each new prompt, its parser and its
scan's figure go in a module of their own, `src/ai/prompts_<key>.py`,
which registers into the one registry (`character_prompts.PROMPTS`) and
uses the shared pieces from `character_prompts`; the module's name goes in
`character_prompts.PROMPT_MODULES`, so it is registered whichever is
imported first. There is still one registry and no second copy.

Prompts 8 to 11 were added the same day for C.4 to C.7 (the tests in
[tests_tab.md](tests_tab.md), proposed to the writer), and 12 and 13 for
C.8 and C.9 from the writer's answers. Prompt 14 (C.10, relationships
across the book) waits for the server (rule 9). Prompts 15 to 21 are
for C.11 to C.18 (the writer's second answer). C.1 builds only prompts
1 to 4; each later piece adds its own prompt to the same module.

## What every prompt follows

- **Line answers, not JSON.** Every reply is lines of `KEY: value`
  inside `CHARACTER:` … `END` blocks where there is more than one
  character, as the Hook report's prompt does (`hook_report.model_prompt`).
  Local models keep to this better than to JSON. A parser reads each key,
  ignores lines it does not know, and raises "the model's answer couldn't
  be read" when a required key is missing. The caller then shows the
  plain tier with that sentence. It never shows an empty result.
- **Quotes are checked.** Every `"…"` a model gives as evidence is looked
  for in the passage, ignoring quotation marks and case and allowing one
  small difference (`src/utils/fuzzy_match.py`). A finding whose quote is
  not there is dropped and counted as "dropped: quote not in the text".
  Its paragraph number is taken from where the quote was found, not from
  the model.
- **A fixed list of emotions.** The list is `joy, anger, fear, sadness,
  surprise, disgust, calm, tenderness, contempt, shame, longing, flat`.
  An answer outside the list is mapped by a small table of synonyms
  ("furious" → anger, "scared" → fear, "content" → calm, "grief" →
  sadness, "love" → tenderness, "guilt" → shame, "yearning" → longing).
  Anything else is "other: <word>", shown as given.
- **Strength runs from 0 to 5**, where 0 means not shown. The compact
  prompt uses 0 to 3, and its answers are scaled by ×5/3 before they are
  shown or stored.
- **Compact for local models.** Every prompt has a compact form, chosen
  when `is_local_llm(llm)` is true. It has fewer characters (4, not 8),
  shorter notes (200 characters, not 400), fewer sample lines (6, not 12)
  and drops the optional keys (marked *full only*). The writer's model
  choice decides which form is used; nothing else does.
- **The writer's notes, not the story.** The character cards are built
  from the character's page: name, role, the sheet's personality and
  goals fields, and the writer's notes. Each is trimmed to its limit. A
  card never includes anything marked private (F.7). A real person (a
  true story's People, F.9) is never given a card. In a true story the
  tools are hidden.
- **Only what is known by then.** Story-memory facts are given only from
  chapters before the passage, or before the point the writer picks
  (C.2). Later facts are left out, so nothing gives the ending away.
- **No rewriting.** No prompt here asks a model to rewrite the writer's
  text. The test lines (prompt 3) and the interview's answers (prompt 5)
  are the model's lines, shown as the model's. They are never put into a
  chapter (rule 5).
- **Reasoning models.** A thinking block (`[THINK]…[/THINK]`,
  `<think>…</think>`) is removed before parsing. Skyfall 31B v4.2 is
  built on Magistral, a reasoning model.
- **Settings:** temperature 0.2 for the readings (prompts 1, 2, 4 and 6)
  and 0.8 for the voices (prompts 3 and 5). The longest answer is 700
  tokens for a reading and 250 for a line or an answer, cut at `END` or
  at the last full line.

Each prompt has a **system** part (one paragraph) and a **user** part.
Placeholders are in `{braces}`.

## The shared pieces

**Character cards** (`{cards}`): one per character who is named in the
passage or speaks in it, in order of first appearance. Up to 8 cards,
or 4 compact:

```
- {name} ({role}): {personality, goals and notes, trimmed to 400 characters, or 200}
```

**The passage** (`{passage}`): the selection, or the paragraph at the
cursor when nothing is selected. Each paragraph is numbered, and cues
and speaker labels are kept as they are (F.4):

```
[1] {paragraph}
[2] {paragraph}
```

**Known by then** (`{known}`, *full only*): up to 10 story-memory facts
about the carded characters from earlier chapters, one per line ("Mara:
lost her brother at sea (chapter 2)"), or the line `(nothing recorded)`.

**Their lines** (`{lines}`): up to 12 of the character's spoken lines
from elsewhere in the open manuscript (6 compact), chosen as P.8 finds
them. They are spread across the chapters, never from the passage
itself, and are given exactly as written:

```
- "{line}"
```

## 1. Emotion in a passage (C.1, and C.3's critique)

System:

> You are a careful fiction editor reading for what the characters feel.
> You report only what the passage shows or tells, and you quote it. You
> never invent events, and you never rewrite the writer's words.

User:

```
THE CHARACTERS (from the writer's notes):
{cards}

WHAT IS KNOWN BEFORE THIS PASSAGE:
{known}

THE PASSAGE (paragraphs numbered):
{passage}

For each character above who appears in the passage, write one block
exactly like this, and nothing else:

CHARACTER: <name exactly as listed>
FELT: <one emotion from the list> | <strength 0-5>
ALSO: <a second emotion from the list, or NONE>
SHOWN BY: "<their or the narrator's exact words, under 15 words>" [<paragraph>]
SHIFT: <how it changes through the passage, under 15 words, or NONE>
HELD BACK: <an emotion the text suggests they hide, or NONE> | "<exact words>" or NONE
TOLD OR SHOWN: SHOWN, TOLD or BOTH
END

The list: joy, anger, fear, sadness, surprise, disgust, calm, tenderness,
contempt, shame, longing, flat.
Quote only words that are in the passage. If you cannot see what a
character feels, write FELT: flat | 0 and SHOWN BY: NONE. A character who
speaks but is not listed gets a block under the name the passage uses.
```

Compact: `WHAT IS KNOWN` is left out, along with `ALSO`, `HELD BACK` and
`SHIFT`, and strength is 0-3.

The app shows one line per character: the emotion and its strength, the
quote with Go to, "told" when the answer is TOLD, the shift, and what
they hold back. A character the passage names who has no block shows as
"not read".

## 2. Personality in a passage (C.1)

System:

> You are a careful fiction editor reading for character. You say what
> the passage shows of each person's nature, and you quote it. You compare
> it with the writer's own notes about them, not with what you would have
> written.

User:

```
THE CHARACTERS (from the writer's notes):
{cards}

THE PASSAGE (paragraphs numbered):
{passage}

For each character above who appears in the passage, one block, nothing
else:

CHARACTER: <name exactly as listed>
TRAITS: <up to three traits this passage shows, one or two words each, comma separated>
- <trait>: "<exact words, under 15 words>" [<paragraph>]
- <trait>: "<exact words>" [<paragraph>]
FITS THE NOTES: YES, PARTLY or NO | <under 20 words: what in the notes it matches or goes against>
OUT OF CHARACTER: "<exact words>" [<paragraph>] | <why, under 20 words>
END

Write OUT OF CHARACTER: NONE when nothing goes against the notes. Give a
trait only with words from the passage that show it.
```

Compact: up to two traits, each with one quote.

**Out of character** is a model's note with Right · Not right (M.2). A
trait whose quote is dropped is not shown.

## 3. Test an emotion: three lines in their voice (C.1)

System:

> You are writing three short lines AS {name}, a character in the
> writer's story, so the writer can hear whether you have their voice. You
> are not writing the story, and nothing you write goes into it. Keep
> their words, their sentence length and their habits from the lines you
> are shown. Never use words or turns of phrase they would not.

User:

```
WHO THEY ARE (the writer's notes):
{card}

HOW THEY SPEAK (their own lines from the book, exactly as written):
{lines}

HOW THEY SOUND (the app's reading, if made):
{voice reading, or "not read yet"}

WHAT THEY KNOW BY NOW:
{known}

THE SITUATION: {"They feel " + emotion + "." | the writer's typed situation}

Write exactly three lines, each on its own line starting "LINE: ".
Spoken words only: no actions, no narration, no quotation marks, each
under 30 words. Then one line:
WHY: <under 25 words: which of their habits you used>
```

Compact: 6 sample lines, with `HOW THEY SOUND` and `WHAT THEY KNOW` left
out.

The app shows the three lines marked as the model's, with the model's
name, and with **Sounds like them** / **Doesn't**. That counts as the
model's right or not right (M.2), so over time the writer sees which
model voices each character best. Copy and Keep (into the character's
notes) are the only ways out.

## 4. Lines out of voice (C.1)

System:

> You are a careful fiction editor listening for a character's voice.
> You compare lines with the character's own usual way of speaking, and
> you name the difference plainly. You never suggest new wording.

User:

```
{name}'S USUAL LINES (from elsewhere in the book):
{lines}

LINES TO CHECK (numbered, from the passage):
[1] "{line}"
[2] "{line}"

For each numbered line that does not sound like {name}, one line:
OUT: <number> | <what is different, under 20 words> | like: "<one of their usual lines that shows the difference>"
If every line sounds like them, write the one line: OUT: NONE
```

Compact: the same, with 6 usual lines.

Each OUT is a model's note with Right · Not right. Without a model, the
same list comes from C.1's measures (the lines furthest from their usual
figures), named as a scan.

## 5. The interview (C.2)

System, in character:

> You are {name}, a character in the writer's story, answering the
> writer's questions in your own voice. Speak in the first person, as
> you speak in the lines below. You know only what you know at the end
> of {point in the story}: if asked about anything later, or anything
> you could not know, answer as {name} would when they do not know. Keep
> to the writer's notes about you; where they say nothing, answer as
> {name} plausibly would and keep it small. Never narrate actions, and
> never speak for other characters. Under 120 words unless asked for
> more.
>
> WHO YOU ARE (the writer's notes): {card}
> HOW YOU SPEAK: {lines}
> HOW YOU SOUND (the app's reading, if made): {voice reading}
> WHAT YOU KNOW BY NOW: {known, up to the chosen point; 20 facts, or 10 compact}

Then the conversation as the chat keeps it, with the writer's questions
as the user's turns.

System, out of character (a question starting `OOC:`):

> Step out of the character. Answer as yourself, briefly: why you
> answered the last question as you did, and which of the writer's
> notes, lines or known facts you used, quoting them. Say plainly where
> you guessed.
>
> YOU HAVE BEEN ANSWERING AS {name}, as they are at the end of {point in
> the story}, from this: {the same four parts, WHO THEY ARE … WHAT THEY
> KNOW BY NOW}

*(Added by C.2, 28 Nov: the out-of-character form carries the same
material, so the model can quote it; it is given the in-character turns
as the conversation, and an in-character answer is never given the
out-of-character asides. Compact for an on-device model: the card at 200
characters, 6 lines, 10 facts. "What you know by now" holds the style
sheet's facts about the character or naming them, the latest 20 when
there are more.)*

The starting prompts (links the writer can click; any question can be
typed):
- What do you want most?
- What are you most afraid of?
- What do you think of {another character}?
- Tell me what happened in {a part's title}, as you saw it.
- What would you never do?
- What do you wish you had said?
- Tell me about where you grew up.

After each answer the app checks it against the facts, with no model: a
name, place, date or number that differs from a stored fact or the sheet
gives the note "this goes against: {fact}".
*(As built in C.2: a sentence of the answer and a fact known by the
chosen point, or a sentence of the sheet's physical description or
backstory, that share a word, where the answer has a number, a month or
a name the fact has and the two differ. A colour is not checked here;
C.14 checks colours.)*

## 6. The emotional arc of a chapter (C.3, the Critique)

System:

> You are a careful fiction editor reading a chapter for its emotional
> arc. You follow what the point-of-view character and the main
> characters feel, scene by scene, and you report only what the text
> shows or tells, quoting it.

User:

```
THE CHARACTERS (from the writer's notes):
{cards: the point-of-view character first, then up to 5 more, or 3 compact}

WHAT HAPPENED BEFORE THIS CHAPTER:
{known}

THE CHAPTER, BY SCENE (scenes numbered as the scene outline has them):
[scene 1] {scene text; in compact form each scene is cut to 600 words}
[scene 2] …

First, one line per scene and character who matters in it:
BEAT: <scene> | <name> | <one emotion from the list> | <strength 0-5> | "<exact words, under 15 words>"

Then any of these that you find, one line each, or the line ISSUES: NONE:
ISSUE: JUMP | <name> | <scene> | "<exact words>" | <the emotion changes with nothing in the text to cause it, under 20 words>
ISSUE: NO REACTION | <name> | <scene> | "<exact words of the event>" | <what happens to them that they never react to>
ISSUE: TOLD | <name> | <scene> | "<exact words>" | <the feeling is named, not shown>
ISSUE: FLAT | <name> | - | NONE | <the same emotion at the same strength all chapter>
ISSUE: AGAINST THE NOTES | <name> | <scene> | "<exact words>" | <what in their notes it goes against>

The list: joy, anger, fear, sadness, surprise, disgust, calm, tenderness,
contempt, shame, longing, flat.
Quote only words that are in the chapter.
```

Compact: at most 6 beats and 3 issues ("At most 6 BEAT lines and 3 ISSUE
lines." is added), with the point-of-view character and two more;
`WHAT HAPPENED BEFORE` is left out and strength is 0-3, as for every
compact prompt.

*Changed by C.3 (28 Nov, round 63), as built:* the list of emotions and
"Quote only words that are in the chapter." were added (the model was
otherwise never told the list); a beat whose quote is not in the chapter
keeps its emotion without the quote, an issue whose quote is not there is
dropped (FLAT needs none); both are counted.

Every ISSUE is a model's note with Right · Not right (M.2, per model). It
counts against readiness only once that model's notes reach 20 answers
at four in five.

## 7. Suggestions keep the emotion (C.3, the Improve window)

When the Improve window's Suggestions run on a passage, the passage's
emotion reading (prompt 1, from the Tests tab's last reading of these
words or made now if a model is set) is added to the existing
suggestion prompt, just before its instructions:

```
WHAT THE CHARACTERS FEEL HERE (the app's reading; keep it unless a
suggestion is about it):
- {name}: {emotion} {strength}/5, shown by "{quote}"{; told, not shown}
```

and to its rules:

```
Keep each character's emotion and its strength. If a suggestion would
change what a character feels, or how strongly, say so in its REASON, in
those words: "changes {name}'s {emotion}".
```

Where the reading says TOLD for a character, Suggestions may offer one
suggestion of the kind **Show the feeling** ("Mara's fear is named, not
shown"). The kind is new and listed in the window's kinds, and it is
counted like any other kind. Like every suggestion, it goes through the
existing voice check and diff (rule 3).

Without a model nothing is added to the prompt, because there is no
model to give it to.

*As built by C.3 (round 63):* the rule's example is filled with the
first character read ("changes Mara's fear"); the Show the feeling slot is
`SUGGESTION 4 (show the feeling): <a complete rewrite — {name}'s {emotion}
is named in the passage; show it instead, through what they do, say or
notice, keeping everything else>`, and its reason starts "Mara's fear is
named, not shown." The reading is made first only when the Character task
resolves to a model (T2), with the Character model when the writer chose
one, else the Suggestions' own; nothing is read in a true story.

## Prompts 8 to 11: the tests added for C.4 to C.7

Added 28 November 2026 with [tests_tab.md](tests_tab.md), as a proposal
for the writer (checklist section 3, "C.4 to C.7"). They follow
everything under *What every prompt follows* above. All four are
readings: temperature 0.2, at most 700 tokens. What each does without a
model is in tests_tab.md, *The plain tier, test by test*.

## 8. Who said it? (C.4)

The app takes the dialogue lines in the passage, finds each one's
speaker from its tag or beat (`dialogue_speakers.attribute_lines`: the
answer key), and sends only the spoken words, with the tags, beats and
narration removed. A line whose speaker the text does not settle is
still sent but is not scored ("no answer key"). The usual lines come
from elsewhere in the open manuscript, never from the passage.

System:

> You are a careful reader listening to how characters speak. You are
> given each speaker's usual lines and then some lines with the names
> removed. You say who you think says each one, from the way it is said.
> When you cannot tell, you say so.

User:

```
THE SPEAKERS AND THEIR USUAL LINES (from elsewhere in the book):
{for each speaker: "- " + name + ":" then up to 6 of their lines, or 4 compact}

LINES WITH THE NAMES REMOVED (numbered):
[1] "{line}"
[2] "{line}"

For each numbered line, one line exactly like this, and nothing else:
LINE: <number> | <name exactly as listed, or UNSURE> | <under 12 words: what in the wording made you choose>
```

Up to 4 speakers and 20 lines (compact: 3 speakers and 12 lines; the
rest are left out and the card says how many). The reason is *full
only*; compact answers stop after the name.

The app shows each line with the speaker the model chose, the tagged
speaker, and a tick or a cross; then the figure ("Cydonia 24B told who
was speaking in 9 of 12 lines; chance is 4 in 12"), and per character
"mistaken for Jonah 3 times". UNSURE counts as wrong in the figure and
is shown as unsure. A character mistaken for another again and again is
a model's note with Right · Not right ("Mara and Jonah sound alike
here").

*As built (C.4, round 64):* each speaker's usual lines are listed under
their name, one per line, indented and in quotation marks. The speakers
are those with an answer key in the passage and at least five lines
elsewhere in the open manuscript (the same as the scan's), the four (or
three) with the most lines here; a line whose tagged speaker is not
listed is not sent. UNSURE may also come back as "unknown", "?", "can't
tell" or "not sure"; a name not in the list is dropped and counted; a
number outside the list, or answered twice, is dropped. A usual line
that is word for word one of the passage's lines is left out. The scan
(no model) gives each line to the nearest speech profile by
`SpeechProfile.features` alone, and "can't tell" where two are equally
near (`character_prompts.scan_who`).

## 9. Whose head? (C.5)

System:

> You are a careful fiction editor reading for point of view. For each
> paragraph you say whose thoughts and feelings the narration gives us
> from the inside, and you quote where the narration enters the head of
> someone other than the point-of-view character. You never rewrite.

User:

```
THE CHARACTERS: {names only, comma separated}
THE POINT OF VIEW, AS THE WRITER PLANNED IT: {the chapter's pov_character, or "not set"}

THE PASSAGE (paragraphs numbered):
{passage}

First, one line per paragraph:
PARA: <number> | <whose head we are in: a name, NARRATOR for an outside or all-knowing narrator, or NONE when the paragraph gives no one's inner life>

Then, for each place where the narration tells us the thoughts, feelings
or knowledge of someone other than the point of view of that paragraph,
one line:
SLIP: <paragraph> | <whose head it enters> | "<exact words, under 15 words>" | <under 15 words: what it tells us that the point-of-view character could not know>
If there are none, write: SLIP: NONE
```

Compact: the same, with the reason left out of SLIP.

When the writer has set no point of view, the app takes it as the name
that most PARA lines give. A passage whose PARA lines mostly say
NARRATOR is shown as "told by an all-knowing narrator: slips are not
counted", and its SLIPs are listed as notes, not slips. Every SLIP is a
model's note with Right · Not right, and **Meant** (as the book check's
`pov_slips` asks "Is that intended?").

*As built (C.5, round 65):* THE CHARACTERS are the names of the characters
named or speaking in the passage (up to 8), with the planned point of view
put first when it is not among them. At most 40 paragraphs are sent (24
compact); the rest are counted on the card. A PARA head may come back as
"the narrator", "omniscient" or "all-knowing" (read as NARRATOR) or "no
one" (NONE); a name is matched to the characters as prompt 1's are. A
PARA number outside the paragraphs sent, or answered twice, is ignored;
with no PARA line the answer cannot be read. A SLIP into the head that
the paragraph is already in is not a slip and is left out. **Meant** is
counted as "intended" (4.3's own count), so a slip you meant counts
against the model's note becoming an issue, as Not right does. The scan
(no model) is `pov_scan.hops`, moved from the Companion: the planned
point of view, then a character's name followed within two words by a
verb of thought or feeling; nothing in the first person. When the
chapter digest was made from the chapter as it is now, its SLIP lines and
each scene's point of view are used instead, with no call ("from the book
check").

## 10. Cold read (C.6)

The model is given **nothing but the passage**: no cards, no known
facts, no title. It is the first reader who has only the page.

System:

> You are reading this passage for the first time, with no idea of the
> story around it. Say plainly what you understood and where you got
> lost. Do not guess beyond the page: where the page doesn't say, write
> UNSURE.

User:

```
THE PASSAGE (paragraphs numbered):
{passage}

Answer in these lines, and nothing else:
WHO: <a name as the passage gives it> | <who you take them to be, under 15 words>
(one WHO line for each person in the passage)
WHERE: <where this happens, under 12 words, or UNSURE> | "<the words that told you>" or NONE
WHEN: <when, under 12 words, or UNSURE> | "<the words that told you>" or NONE
WHAT HAPPENED: <under 30 words>
NEXT: <what you expect to happen next, under 20 words>
UNCLEAR: <paragraph> | "<exact words, under 15 words>" | <what you could not follow, under 20 words>
(one UNCLEAR line for each, or UNCLEAR: NONE)
READ ON: <the question that would make you keep reading, under 20 words, or NONE>
```

Compact: WHEN and READ ON are left out, and at most three UNCLEAR
lines.

The app shows the answers beside the writer's own material, never as a
verdict:

- each **WHO** beside that character's role and notes ("A reader takes
  Jonah as: Mara's father. Your notes: her brother"); a name with no
  card shows as "not in your characters";
- **WHERE** and **WHEN** beside the chapter's setting and date where the
  chapter's plan or the timeline (F.9) has them; UNSURE is shown as "a
  first reader can't tell where this is";
- **NEXT** beside the chapter's planned events that come after the
  passage (`plan_match.planned_events`): when it shares the event's
  distinctive words (`plan_match.scores`), "a first reader sees this
  coming", a model's note with Right · Not right;
- each **UNCLEAR** with Go to, a model's note with Right · Not right;
- **READ ON** as given; NONE is shown as "the model found no question
  pulling it on".

*As built (C.6, round 66):* the prompt is as written, given only the
numbered paragraphs (at most 40, or 24 compact; the rest are counted on the
card). WHO lines are matched to the writer's characters by name (a name
with no page, starting with a capital, shows "not in your characters"; the
kind's word for characters); at most 8 are read. A WHERE or WHEN quote not
in the passage is dropped and counted, and the answer is kept; UNSURE may
also come back as "unknown", "can't tell" or "not sure". An UNCLEAR whose
quote is not there is dropped and counted; its paragraph is where the
quote was found. The answer cannot be read when none of WHERE, WHAT
HAPPENED and NEXT is there. The words follow the kind's audience: "a first
listener" for a Podcast, "a first viewer" for a Video series. **NEXT** is
set beside the chapter's planned events that come after the passage: those
`plan_match.compare` puts in a scene that starts after it (with the writer's
own corrections), or not yet in any scene and planned after every event
that is; "sees this coming" when NEXT holds at least `plan_match.THRESHOLD`
of an event's distinctive words (`plan_match.scores`). WHERE and WHEN are
set beside the plan's Locations and Timeline position, and in a true story
the timeline's dates for the chapter (on the card only; never sent).
Without a model (`cold_read.scan`): a person the manuscript has not named
before (a character with a page, or a run of capitalised words that is not
a place and, at a sentence's start, not a common word) with no role,
relation, age or description word in the same or the next sentence and no
", the …" or ", who …" after the name; a "he", "she" or "they" in the
narration before any name ("them" and "their" there are not counted), or a
"he" or "she" with two people of it named in the sentence before (or two
earlier in its own); and, when the passage begins a scene or the chapter,
a first paragraph (a heading or a cue alone skipped) with no place or time
word. Whose "he" or "she" a person is comes from a title or a relation word
next to their name, else from the pronouns in the sentences that name them
alone, in the passage and the manuscript before it.

## 11. Wants and subtext (C.7)

System:

> You are a careful fiction editor reading an exchange for what each
> speaker is after. You separate what they want from what they say, and
> you quote where the gap shows. You never invent events, and you never
> rewrite the writer's words.

User:

```
THE SPEAKERS (from the writer's notes; their goals where the notes give them):
{cards, with the sheet's goals first}

THE EXCHANGE (paragraphs numbered):
{passage}

For each speaker above who speaks in the exchange, one block exactly
like this, and nothing else:

CHARACTER: <name exactly as listed>
WANTS: <what they want from this exchange, under 15 words>
SAYS: <what they ask for or claim out loud, under 15 words>
UNSAID: <what they leave unsaid, under 15 words, or NONE> | "<exact words where the gap shows>" [<paragraph>] or NONE
TACTIC: <one of ASK, PRESS, DEFLECT, CONCEDE, TEASE, THREATEN, PLEAD, HIDE, NONE>
GETS IT: YES, NO, PARTLY or UNCLEAR
END

Then one line for the moment the balance shifts, or TURN: NONE:
TURN: <paragraph> | "<exact words>" | <who gains or loses ground, under 15 words>
```

Compact: the cards are cut to name, role and goals; UNSAID's quote and
TURN are left out.

The app shows one line per speaker ("Mara wants him to stay · says she
doesn't care · leaves unsaid that she's afraid · deflects · doesn't get
it"), the quotes with Go to, and the TURN. WANTS beside the goal in
their notes; when the two share no distinctive word, "this goes beside
their goal: {goal}" is shown, plainly, not as a problem. An exchange
where every speaker's SAYS matches their WANTS is a model's note with
Right · Not right: "everyone says what they want here: no subtext".

*As built (C.7, round 67):* the prompt is as written. "The sheet's goals"
are its **Want** and **Motivations** fields, put first on the card as
"wants: …; drives: …", then the rest of the card (never the secret); a
card with neither says "(no goals in the notes)". The cards are the
characters in the exchange, those who speak first (8, or 4 compact); the
paragraphs sent are at most 40 (24 compact), the rest counted. The answer
cannot be read when no block for a listed name has WANTS; a block for a
name not listed is left out and counted; a TACTIC outside the list is
mapped by a few synonyms ("begs" → PLEAD, "evades" → DEFLECT) or kept as
"other: <word>"; GETS IT outside the four is UNCLEAR. An UNSAID whose
quote is not in the exchange is dropped whole and counted (as C.1's HELD
BACK), and a TURN's likewise; a quote's paragraph is where it was found.
"Matches" is read as: every speaker's SAYS shares a distinctive word with
their WANTS and none leaves anything unsaid (`wants_subtext.no_subtext`).
"Distinctive" (here and for WANTS beside the goal) is
`character_prompts.distinctive`: words of four letters or more, not
common words or contractions, cut to a five-letter stem. Each speaker's
line, the TURN and the "no subtext" note have Right · Not right
(`model:wants|<model>`).

## Prompts 12 and 13: tone, and who knows what (C.8, C.9)

Added 28 November 2026 from the writer's answers ("tone is separate
from emotion. tone is more about a passage and emotion is about
character emotional state"; "can we show assumptions for the given
chapter though? include who knows what"). Both are readings:
temperature 0.2, at most 700 tokens.

## 12. Tone of a passage (C.8)

**Tone is the passage's, not a character's.** It is the mood a reader
is put in by the narration's words, rhythm and images. A character can
be calm (prompt 1) in a passage whose tone is ominous; that gap is often
the point, and the app shows it as information, never as a problem.

**A fixed list of tones:** `tense, ominous, eerie, bleak, melancholy,
wistful, calm, warm, tender, playful, wry, comic, urgent, triumphant,
hopeful, detached`. Synonyms map onto it ("dark" → bleak, "brooding" →
ominous, "creepy" → eerie, "funny" → comic, "sardonic" → wry, "cosy" →
warm, "sad" → melancholy, "nostalgic" → wistful, "suspenseful" → tense,
"clinical" → detached); anything else is "other: <word>". The same
table reads the writer's planned tone (the chapter plan's **Tone**
field, `ChapterPlanning.tone`, free text) so the two can be set side by
side.

The model is **not** told the planned tone, so its reading is blind;
the app compares the two afterwards.

System:

> You are a careful fiction editor reading for tone: the mood the
> passage puts a reader in through its words, rhythm and images. You
> are not reading what the characters feel. You quote what sets the
> tone, and you never rewrite.

User:

```
THE PASSAGE (paragraphs numbered):
{passage}

Answer in these lines, and nothing else:
TONE: <one tone from the list> | <strength 0-5>
ALSO: <a second tone from the list, or NONE>
SET BY: "<exact words, under 15 words>" [<paragraph>] | WORDS, RHYTHM or IMAGE
(up to three SET BY lines)
SHIFT: <paragraph> | <tone before> -> <tone after> | "<exact words where it turns>"
(one SHIFT line for each turn, or SHIFT: NONE)
AGAINST: "<exact words>" [<paragraph>] | <how this pulls against the tone, under 15 words>
(one AGAINST line for each, or AGAINST: NONE)

The list: tense, ominous, eerie, bleak, melancholy, wistful, calm, warm,
tender, playful, wry, comic, urgent, triumphant, hopeful, detached.
```

Compact: ALSO is left out, one SET BY line, at most two SHIFT lines and
one AGAINST, strength 0-3 (scaled ×5/3).

The app shows: the tone and strength; the words that set it with Go to
and what kind (words, rhythm, image); the shifts as a strip through the
paragraphs; anything that pulls against it. Beside it:

- **Your plan:** the chapter's Tone field, read through the synonyms.
  When the plan's tone and the reading are not the same tone or its
  family (tense, ominous and eerie are one family; melancholy, wistful
  and bleak another; warm and tender; playful, wry and comic), the line
  "reads as ominous; your plan says lighthearted" is a model's note with
  Right · Not right. With no Tone in the plan, nothing is compared.
- **The characters:** where a current emotion reading (prompt 1) exists
  for the same words, one line: "Mara feels calm; the passage reads
  ominous". Information only.

*As built (C.8, 29 Nov 2026):* the prompt as written, the list given at
the end of the user part. Answers are read as follows: TONE's strength is
optional (a reading with none shows the tone alone); a SET BY, SHIFT or
AGAINST line whose quote is not in the passage is dropped whole and
counted; SHIFT's tones are read through the same table ("cosy" → warm);
ALSO the same as TONE is ignored. The table of synonyms has more plain
synonyms than the ten above ("lighthearted" → playful, "foreboding" →
ominous, "grim" → bleak, "peaceful" → calm and the like), so a chapter
plan's free text reads onto the list; a plan's text is split at commas,
"and", "but", "with", "then" and "to" ("dark and brooding" → bleak,
ominous), and a phrase with no known word stays "other: <phrase>", alike
only to itself. The scan's word lists (`TONE_WORDS`, a few dozen per
tone) and its rule (tone words in the narration, half a point for a
common word; for tense and urgent, three short sentences in a row or an
average under eight words, and dashes and ellipses) are in
`character_prompts.py`.

## 13. Who knows what, and what they assume (C.9)

On the **chapter**, not a highlight: what each character knows, does
not know and assumes at this point in the story. The facts come from
the story ledger (the facts each chapter establishes, each with its
quote) for **this chapter and the ones before it only**, and from the
writer's story memory notes that name the character ("Tobin doesn't
know about the schedule"). Later chapters are never read, so nothing
gives the ending away.

For each earlier fact the app adds, with no model, **who was there**:
the characters named in the scene that holds the fact's quote
(`reverse_outline.split_scenes`). The model is told this, so it does
not have to guess who could have seen or heard it.

System:

> You are a careful fiction editor keeping track of what each character
> knows. You use only the facts you are given and the chapter in front
> of you. You quote the chapter. You say plainly when the chapter does
> not show whether someone knows something.

User:

```
THE CHARACTERS (from the writer's notes):
{cards: the point-of-view character first; up to 6, or 3 compact}

WHAT HAS BEEN ESTABLISHED SO FAR (with the chapter, and who was there):
- {fact} (chapter {n}; there: {names, or "no one named"})
(up to 30 facts, or 12 compact, those whose subject or words touch the carded characters first)

THE WRITER'S OWN NOTES ON WHO KNOWS WHAT:
- {story memory entry}
(or "(none)")

THE CHAPTER, BY SCENE:
[scene 1] {scene text; compact: each scene cut to 600 words}
[scene 2] …

For each character above who appears in the chapter, one block exactly
like this, and nothing else:

CHARACTER: <name exactly as listed>
KNOWS: <a fact from the list, or one this chapter shows them learn> | "<exact words from the chapter that show it>" [<scene>] or FROM BEFORE
DOESN'T KNOW: <a fact from the list they have not learnt> | <why: not there, or not told>
ASSUMES: <what they believe, about the situation or about another character, under 15 words> | "<exact words>" [<scene>] | TRUE, FALSE or OPEN
TOO SOON: "<exact words>" [<scene>] | <what they speak of or act on that they could not know yet, under 20 words>
END
(KNOWS, DOESN'T KNOW and ASSUMES as many times as needed, up to 5 each;
TOO SOON only where it happens; write TOO SOON: NONE if it never does)

Then, for what the reader knows and a character does not, one line each,
or IRONY: NONE:
IRONY: <name> | <what the reader knows that they don't, under 20 words>
```

Compact: up to 3 each of KNOWS, DOESN'T KNOW and ASSUMES; IRONY is
left out.

A fact the model names that is not in the list and has no quote from
the chapter is dropped and counted, like a quote not in the text. The
app shows, per character, three short lists (**Knows · Doesn't know ·
Assumes**) with Go to on every quote:

- an **ASSUMES … FALSE** is "a false belief: the reader knows otherwise
  (chapter 2)", shown as information (it is often the point);
- **ASSUMES … OPEN** is "the story hasn't settled this yet";
- each **TOO SOON** is a model's note with Right · Not right · **Meant**
  (they were told off the page);
- **IRONY** lines are shown under the characters, as given.

An assumption about another character ("Mara assumes Jonah blames
her") is the chapter-sized reading of a relationship; C.10 joins these
across the book on the server.

*As built (C.9, 29 Nov, round 69).* The prompt is in its own module,
`src/ai/prompts_knows.py`, registered into the one registry
(`character_prompts.PROMPTS["knows"]`, number 13, 0.2, 700 tokens, a
reading) through `character_prompts.PROMPT_MODULES`; C.11 to C.18 put
theirs in `src/ai/prompts_<key>.py` the same way. As written, with these
choices: the chapter labels are the kind's word ("episode 2" in a
Podcast; "chapter 3 of “The Pier”" for an earlier book of a series); the
writer's notes are the active story-memory entries that name a carded
character, 12 at most (6 compact), and an entry that names a later
chapter by number or title is left out; the cards are C.3's (the point of
view from the chapter plan first, 6 or 3); the facts are 30 or 12, those
whose subject or words name a carded character first, the latest when
there are more, sent in reading order. Reading the answer: the keys are
read with a curly apostrophe or "DOES NOT KNOW" too; a KNOWS or DOESN'T
KNOW fact is matched to the list by its words (half of them, two at
least, or `spoiler_guard.states`); a KNOWS with no list match and no quote
in the chapter, and a DOESN'T KNOW with no list match, are dropped and
counted apart ("not one of the facts, and no words quoted"); a quote not
in the chapter is dropped and counted as everywhere else (a KNOWS with a
list match keeps its fact without the quote; an ASSUMES or TOO SOON goes
with its quote; an ASSUMES with no quote at all is kept); an ASSUMES
FALSE names the chapter of the list fact it best matches; ASSUMES about
another carded character is grouped under their name; IRONY is read only
in the full form.

## 14. Relationships across the book (C.10, on the server)

On a **pair of characters**, one request for each chapter where both
appear (P.8's presence). The prompt holds only that chapter, the two
cards (never a secret) and that chapter's Assumes lines from prompt 13
where a current reading is kept. Nothing from another chapter is sent:
the turning points across the book are found by joining the chapters'
readings, so a changed chapter is read again alone.

System:

> You are a careful fiction editor reading how two characters see each
> other in one chapter. You use only the chapter in front of you and the
> writer's notes. You quote the chapter exactly. You say plainly when the
> chapter does not show something.

User:

```
THE TWO CHARACTERS (from the writer's notes):
{cards: the two, as everywhere}

WHAT EACH ASSUMES ABOUT THE OTHER IN THIS CHAPTER (from an earlier reading):
- {name} assumes, about {other}: {belief} ({true | false: the reader knows otherwise | not settled yet})
(or "(not read)")

THE CHAPTER ({chapter word} {n}: “{title}”):
{the chapter: whole for a large model, up to 12,000 words, fitted through
L.7; else the paragraphs that name either of them, with one on each side,
cut to 40,000 characters, or 14,000 compact}

For {A} and for {B}, one block exactly like this, saying how they see the
other one in this chapter, and nothing else:

CHARACTER: <name exactly as listed>
TRUST: <0 to 5, or - if the chapter doesn't show it> | "<exact words from the chapter that show it>"
WARMTH: <0 to 5, or -> | "<exact words>"
TENSION: <0 to 5, or -> | "<exact words>"
IN SHORT: <how they see the other here, under 20 words>          (full only)
END

Then one line on whether how they see each other changes within this
chapter, or TURN: NONE if it stays as it was:
TURN: <what changes, under 20 words> | "<exact words where it changes>"

Then, up to 3 lines (2 compact), where one of them acts against what the
writer's notes above say about them (not a change the story itself has
caused), or AGAINST: NONE:
AGAINST: <name> | <what goes against the notes, under 20 words> | "<exact words>"
```

Compact: 0 to 3 (scaled ×5/3), no IN SHORT, and the line "0 means none
at all and 3 means very strong." 600 tokens for the answer, 0.2.

*As built (C.10, 30 Nov, round 97).* In its own module,
`src/ai/prompts_relation.py` (`relation_prompt`, `parse_relation`,
`RELATION_SYSTEM`), registered as `PROMPTS["relation"]` (number 14)
through `PROMPT_MODULES`; the material is gathered by `src/ai/relations.py`.
Reading the answer: a score of "-", "none" or "not shown" is kept as not
shown; a quote field of "-" is no quote (not dropped); a measure whose
quote is not in the chapter keeps its score without it and is counted as
dropped; a TURN or AGAINST whose quote is not in the chapter goes with it;
a block for a name that is not one of the two is ignored; no score for
either raises "the model's answer couldn't be read". **Turning points**
on the card are the model's TURN lines and any measure that moves by two
or more from the last chapter that showed it (`relations.TURN_STEP`).
Measured on invented chapters (`scripts/measure_relations.py`; the runs in
`server_prompts_runs/2026-11-30-relations-*.json`): the box's `fast`
(thinking off, Large) read 8 of 8, found the betrayal as a turn in 2 of 2
books, the betrayed character's trust falling in 2 of 2, and the planted
contradiction of the notes in 2 of 2 (one more note elsewhere, on the
betrayal itself), no quote dropped, 53 s; Gemma 4 (compact) 8 of 8, the
turn 2 of 2, trust falling 0 of 2 (it marked trust "not shown" in the last
chapter, once 5 at the betrayal), the contradiction 2 of 2 (1 elsewhere),
1 quote dropped, 26 s.

## Prompts 15 to 21: the tests added for C.11 to C.18

Added 28 November 2026 from the writer's answer ("i like the four,
reader engagement, setups and payoffs, pacing and tension, hook and
opening"). All are readings: temperature 0.2, at most 700 tokens. They
follow *What every prompt follows* above; quotes are checked and
strength runs 0 to 5 (0 to 3 compact, scaled). Say it aloud (C.13) has
no prompt: it is the checks for the ear, in every tier.

Four of these (17 to 20) are the passage-sized forms of things the book
check already does chapter by chapter. Where the chapter's stored
reading (`chapter_digest`: scenes, setups, payoffs, the reader's pull;
`scene_tension`) is current and covers the words, the test shows it
with no new call and says "from the book check".

## 15. Whose narration? (C.12)

For a manuscript with more than one point-of-view character. The app
takes passages of narration with the dialogue removed and the
point-of-view characters' names replaced by `[N]`, each from a chapter
whose planned point of view is known (`ChapterPlanning.pov_character`):
the answer key.

System:

> You are a careful reader listening to how a story is told. You are
> shown how each narrator usually tells it, and then some passages with
> the names removed. You say whose telling each one is, from the way it
> is told, not from what happens.

User:

```
THE NARRATORS AND HOW THEY TELL IT (narration from their other chapters):
- {name}: "{sample, about 120 words; 80 compact}"
(two samples each; one compact)

PASSAGES WITH THE NAMES REMOVED (numbered):
[1] {narration, about 120 words}
[2] …

For each numbered passage, one line, and nothing else:
PASSAGE: <number> | <narrator's name exactly as listed, or UNSURE> | <under 12 words: what in the telling made you choose>
```

Up to 4 narrators and 8 passages (compact: 3 and 5; the reason left
out). The app shows the figure beside chance, as Who said it? does,
and "Mara's chapters are taken for Jonah's 3 times" as a model's note
with Right · Not right.

*As built (C.12, round 73):* in its own module, `src/ai/prompts_narration.py`
(`narration_prompt`, `parse_narration`, `NARRATION_SCAN_SCORE`), registered
into `PROMPTS["narration"]` through `PROMPT_MODULES`. A narrator is a
chapter's planned point of view matched to a character's page ("Mara" planned,
"Mara Quell" on her page). Every part of each narrator's name (three letters
or more) is replaced by `[N]`, in the passages and the samples alike; quoted
dialogue is taken out. The passages are the manuscript's (`whose_narration.take`:
runs of whole paragraphs of 120 words and five sentences or more, shared evenly
among the narrators who have another chapter, spread through each one's
chapters), sent whole (about 120 to 250 words), and **This passage** (the
highlight or the scene at the cursor, whole sentences up to about 160 words)
is sent last, one number more, not counted in the figure. Each narrator's two
samples (one compact) come from chapters none of the sent passages came from,
nor the open chapter; a narrator whose every other chapter holds a passage
gives one chapter's passages back (counted as "left out"). The four (three)
narrators with the most chapters are asked; the others are named "Not asked".
`PASSAGE:` lines are read (and `LINE:` as well); UNSURE may also come back as
"unknown", "?", "can't tell", "cannot tell" or "not sure"; a name not listed is
dropped and counted; a number outside the list, or answered twice, is dropped.
The note is C.4's tally: two narrators taken for each other in three passages
or more, "Mara's and Jonah's chapters read alike", Right · Not right as
`model:narration|<model>`; the scan's too (`model:narration|scan`), and where
the two narrators' chapters measure the same.

## 16. Check against the facts (C.14)

System:

> You are a careful copyeditor checking a passage against the story's
> style sheet. You report only where the passage says something
> different from a fact you are given, quoting both. A fact the passage
> does not touch is not a problem. You never rewrite.

User:

```
THE FACTS SO FAR (numbered; from the chapters before this passage and the character sheets):
[1] {subject}: {fact} (chapter {n}) — "{the words that established it}"
[2] {name}: {physical description, or another field of their page} (their page)
(up to 30, or 12 compact: those whose subject is named in the passage first)

THE PASSAGE (paragraphs numbered):
{passage}

For each place where the passage goes against a fact, one line:
AGAINST: <fact number> | "<exact words from the passage, under 15 words>" [<paragraph>] | <what differs, under 15 words>
Then, for anything new the passage establishes that a later chapter must keep to, one line each (up to 5):
NEW: <subject> | <fact, under 15 words> | "<exact words>" [<paragraph>]
If nothing goes against the facts, write: AGAINST: NONE
```

Compact: NEW is left out.

Each AGAINST is a model's note with Right · Not right · **Meant** (the
fact changed in the story), showing the passage's words and the fact's
own quote with Go to on both. NEW lines are shown as "this passage
establishes"; they are not written to the style sheet (the book check
does that when it reads the chapter).

*Built with C.14 (29 Nov, round 72), as written, in its own module
(`src/ai/prompts_facts.py`: `FACTS_SYSTEM`, `fact_line`, `facts_prompt`,
`parse_facts`, the two scans' figures), registered as `PROMPTS["facts"]`
(number 16, 0.2, 700 tokens, a reading).* The facts are the style sheet's
from the chapters **before** the passage's (C.9's `who_knows.facts_up_to`
without this chapter's own; a later book of a series has the earlier
books' first), labelled in the kind's word ("chapter 1", "episode 2"), and
the character pages of the people named in the passage, a sentence each of
their Physical description (not the Backstory, which can tell what a reader
learns only later: checklist section 3 asks; never the secret or the
notes): "[3] Mara is tall, with green eyes. (their
page)", the name not repeated when the sentence starts with it. 30 facts,
12 compact: those whose subject is named in the passage (and every page)
first, the latest when there are more, numbered in reading order with the
pages last. Reading the answer: `AGAINST:` and `NEW:` lines anywhere (a
`**AGAINST**` key, a number written "[2]", a paragraph written
"[paragraph 1]" are read); an AGAINST whose number is not in the list is
dropped and counted apart ("not one of the facts listed"); one whose quote
is not in the passage is dropped and counted as everywhere else; NEW lines
only in the full form, at most 5, a NEW whose quote is not there dropped;
no AGAINST line at all is an unreadable answer (T3).

## 17. Hook and opening (C.15)

On the opening of the open chapter (its first 300 words, or the first
30 seconds for a spoken kind), or on the highlight. When the passage
ends the chapter, the ENDING lines are asked for as well.

System:

> You are a first-time reader deciding whether to go on. You say what
> in these lines catches you, what they promise, and where you wait for
> something to happen. You quote the lines. You never rewrite.

User:

```
THE LINES (paragraphs numbered):
{passage}

Answer in these lines, and nothing else:
HOOK: "<the exact words that catch you, under 20 words>" [<paragraph>] | QUESTION, THREAT, VOICE, IMAGE, ACTION or NONE
PROMISES: <what kind of story or scene these lines promise, under 20 words>
PULL: <1-5: how much you want the next paragraph>
WAITING: "<exact words where you are waiting for something to happen>" [<paragraph>] | <why, under 15 words>
(or WAITING: NONE)
ENDING: "<the exact last words that would make you start the next part>" | QUESTION, THREAT, TURN, IMAGE or NONE
(ENDING only when asked for)
```

Compact: PROMISES is left out.

The card shows the hook with Go to and its kind, the pull, where the
reader waits, the ending. HOOK: NONE and a pull of 2 or less are a
model's notes with Right · Not right ("one reader's view", as the book
check's Reader's pull says).

*As built (C.15, round 74):* in its own module, `src/ai/prompts_hook.py`
(`hook_prompt`, `parse_hook`), registered as `PROMPTS["hook"]`. Two small
additions, said here first: the PULL line names the Reader's pull scale's
words (`chapter_digest.PULL_SCALE`: "1 a reader may stop here, 3 fine, 5
can't stop"), so the model's pull is the book check's scale, and the user
part ends "Quote only words that are in the lines." HOOK and PULL are
required (an answer without them is unreadable); `HOOK: NONE` (or a kind of
NONE) is the note; a hook, WAITING or ENDING whose words are not in the lines
is dropped and counted.

## 18. Pacing and tension (C.16)

System:

> You are a careful fiction editor reading for tension: how much is at
> stake for the reader in each paragraph, and whether it rises, holds or
> lets go. You quote the passage. You never rewrite.

User:

```
THE PASSAGE (paragraphs numbered):
{passage}

First, one line per paragraph:
P: <number> | <tension 0-5> | RISES, HOLDS or EASES
Then:
PEAK: <paragraph> | "<exact words, under 15 words>"
LULL: <paragraph> | "<exact words>" | <what slows it, under 15 words>
(or LULL: NONE)
SHAPE: BUILDS, FALLS, FLAT, WAVES or SPIKES
```

Compact: a passage over 12 paragraphs is read in groups of three (the
`P` line gives the group's first paragraph).

The same 0 to 5 as the tension curve (7.2's `scene_tension`), so the
two can be read together. FLAT with every paragraph at 0 to 1, and each
LULL, are a model's notes with Right · Not right.

*As built (C.16, round 75):* in its own module, `src/ai/prompts_pace.py`
(`pace_prompt`, `parse_pace`), registered as `PROMPTS["pace"]`. **One change,
said here first: the scale is 1 to 5, not 0 to 5.** The tension curve's own
scale (`scene_tension.SCALE`) runs 1 (calm: nothing at stake) to 5 (peak), so
"0 to 5, the curve's scale" could not both hold; the curve's scale wins (no
second scale), and its five lines are put in the prompt word for word, so the
model's paragraphs and the curve's scenes are read on the same words. A 0 from
a model is read as 1. FLAT is a note when every paragraph is at 1 or 2 (calm
or low: F.6's `hook_retention.LOW_TENSION`, the curve's "low"). Two small
additions: "one LULL line for each lull", and the user part ends "Quote only
words that are in the passage." In the compact form over 12 paragraphs the
`P` lines are asked "for each group of three paragraphs (1 to 3, 4 to 6, and
so on)"; a group's tension is drawn under each of its paragraphs. At least one
`P` line is required (an answer without one is unreadable); a PEAK or LULL
whose words are not in the passage is dropped and counted.

## 19. Reader engagement (C.17)

System:

> You are an ordinary reader of this kind of story, reading for
> pleasure, not an editor. Say honestly where you were held, where your
> attention drifted and where you would skim. You are one reader. You
> quote the passage and you never rewrite.

User:

```
THE PASSAGE (paragraphs numbered):
{passage}

First, one line per paragraph:
P: <number> | HELD, DRIFTED or SKIMMED
Then:
BEST: "<the exact words that held you most, under 20 words>" [<paragraph>] | <why, under 15 words>
LOST ME: "<exact words where you drifted>" [<paragraph>] | <why, under 15 words>
(one LOST ME line for each, up to 3, or LOST ME: NONE)
PULL: <1-5: how much you want to read on after the last line>
```

Compact: one LOST ME; paragraphs in groups of three over 12.

The card shows a strip of the paragraphs (held, drifted, skimmed), the
best line, each LOST ME with Go to as a model's note with Right · Not
right, and the pull beside the book check's pull for the chapter where
one is stored. It always carries the line "one reader's view, never a
prediction of where real readers stop".

*As built (C.17, round 76):* in its own module, `src/ai/prompts_engage.py`
(`engage_prompt`, `parse_engage`), registered as `PROMPTS["engage"]`. Two small
additions, said here first, as C.15 made them: the PULL line names the Reader's
pull scale's words (`chapter_digest.PULL_SCALE`), and the user part ends "Quote
only words that are in the passage." In the compact form over 12 paragraphs
the `P` lines are asked "for each group of three paragraphs" (prompt 18's
way), and LOST ME is asked once. At least one `P` line is required (an answer
without one is unreadable); PULL is read when given; a BEST or LOST ME whose
words are not in the passage is dropped and counted. Only LOST ME is a note
(Right · Not right, `model:engage|<model>`); the book check's pull is read from
the chapter digest when current, never asked again.

## 20. Setups and payoffs (C.18)

System:

> You are a careful fiction editor tracking what a story sets up and
> pays off. A setup is something the text gives weight to that a reader
> will expect to matter later: a question, a threat, a promise, a
> secret, an object. A payoff answers an earlier setup. You quote the
> passage, and you use only the earlier setups you are given.

User:

```
SETUPS FROM EARLIER CHAPTERS (numbered; not yet paid off as far as the book check has read):
[1] {setup} (chapter {n}) — "{its words}"
(up to 20, or 8 compact; or "(none recorded)")

THE PASSAGE (paragraphs numbered):
{passage}

For each thing this passage sets up, one line (up to 6):
SETUP: "<exact words, under 15 words>" [<paragraph>] | QUESTION, THREAT, PROMISE, SECRET or OBJECT | <what a reader will expect, under 15 words>
For each earlier setup this passage pays off, one line:
PAYOFF: <setup number> | "<exact words, under 15 words>" [<paragraph>] | FULLY or PARTLY
If there are none, write SETUP: NONE and PAYOFF: NONE.
```

Compact: up to 3 setups.

Earlier setups come from the stored readings of the chapters before
this one (`chapter_digest`'s `setups`, less those a stored `payoffs`
line answers). The model is never given a later chapter. After the
answer, **the app, not the model**, looks in the stored readings of the
later chapters and in their text for each new SETUP's distinctive words,
and says "returns in chapter 9" or "not returned to in what has been
read". Each SETUP not returned to is shown as a question (a thread can
be left open on purpose), with Right · Not right · **Meant**.

*As built (C.18, round 77):* in its own module, `src/ai/prompts_setups.py`
(`setups_prompt`, `parse_setups`, `earlier_lines`), registered as
`PROMPTS["setups"]`. Two small changes, said here first: each earlier setup
names its part in the kind's word ("(chapter 2)", "(episode 2)"; "chapter 3 of
The Fall" for an earlier book of a series), and the user part ends "Quote only
words that are in the passage." (C.15's and C.17's addition). The earlier
setups are the nearest 20 (8 compact) of those the chapter digests before this
one recorded, less those a later digest's PAYOFF answers (its names, a thing it
names, or two of its distinctive words); in a series of a spoken or nonfiction
kind, the earlier parts' open promises (G.18's phrases) are added as "a
promise: …". At least one SETUP or PAYOFF line is required (NONE counts); a
SETUP or PAYOFF whose words are not in the passage is dropped and counted, and a
PAYOFF naming a number not in the list is dropped and counted apart. Only a
setup not returned to is a note (`model:setups|<model>`, with Meant).

## 21. Senses: which are meant (C.11)

The scan finds the sense words; the model only sorts them (rule 4).

System:

> You sort words for a fiction editor. For each numbered phrase, say
> whether it describes something a character really sees, hears, smells,
> tastes or touches in the scene, or is a figure of speech.

User:

```
[1] "{the sentence, with the sense word in capitals}"
[2] …

One line each, and nothing else:
<number> | SIGHT, SOUND, SMELL, TASTE, TOUCH or FIGURE
```

Up to 40 phrases (20 compact). FIGURE lines ("a cold stare", "it smelt
like trouble") are taken out of the counts and listed under "figures of
speech, not counted".

*Built with C.11 (29 Nov, round 71), as written, in its own module
(`src/ai/prompts_senses.py`: `SENSES_SYSTEM`, `senses_prompt`,
`parse_senses`, the scan's figure).* One phrase per word the scan found
(a sentence with two sense words is sent twice, each word in capitals in
turn); the sense words are P.2b's lists (`style_reports_more.SENSES`, the
Sensory detail check's), with no second copy. The parser reads
`<number> | <answer>` loosely (`[3]: Hearing`, `**1** | sight`, `3. figure
of speech`; HEARING → SOUND, FEEL → TOUCH, METAPHOR → FIGURE), takes the
first answer for a number and ignores numbers out of range; with no line
it can read, the answer is unreadable (T3). A word the model gives another
sense ("hot" in "smelled of dust and hot metal" → SMELL) is counted under
that sense. Words beyond the limit keep the scan's sense, and the card says
how many were not sent. A passage with no sense word asks no model.

## Without a model (the plain tier)

C.1's scan uses no model. It reads:
- feeling words near a character's name, from a small list kept in
  `src/ai/character_prompts.py`, a few dozen words per emotion;
- named feelings ("she felt", "he was afraid", "anger rose in her"),
  listed as told;
- the dialogue's own marks: exclamations, questions, short broken
  lines, trailing dashes.

It shows the likeliest emotion per character with the words that suggest
it, says "a scan: a model reads this better", and gives no strength.
Personality has no plain tier beyond the character's own notes and the
measures of their lines. The interview needs a model, and says so.

Every test on the Tests tab, from C.1 on, follows the rules in
[tests_tab.md](tests_tab.md), *The rules without a model* (T1 to T11):
what a test shows with no model, when a model fails, and when a scan is
good enough to show. Its table gives the plain result of each test.

## Measuring

- `benchmark/characters/emotion.json` holds marked passages, each with
  its characters' emotion and strength, what is told and what is held
  back. Some are written for it; some are taken from the benchmark's
  clean passages and marked.
- `scripts/score_emotion.py` scores the scan, and with `--model` the
  writer's Character model. It reports:
  - **the emotion right**: same emotion, or the second one;
  - **strength within one**;
  - **told found**;
  - **quotes kept**: the share that are found in the text.

  The target is four in five for "emotion right" before any model note
  counts toward readiness (M.2 then takes over in real use).
- Run it for Cydonia and for Skyfall, one at a time. The writer allows
  local-model runs without asking (README step 4).

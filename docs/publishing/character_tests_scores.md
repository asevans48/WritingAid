# The Tests tab's tests: how often they are right

Written by `scripts/score_character_tests.py --write` (C.4 onwards; C.1's emotion
readings are in `emotion_scores.md`).

## Who said it? (C.4)

`benchmark/characters/who.json`: 41 passages of about 20 paragraphs from
11 published novels (public domain), each read as the app reads a
highlight: the tags and beats are the answer key, each speaker's profile comes
from their lines elsewhere in the book (never the passage), and a speaker with
fewer than five lines elsewhere is left out. **Lines right** is the lines given
to the tagged speaker, of the lines scored; **chance** is one in the number of
speakers, line by line; an **unsure** answer counts as wrong; a name not
listed is dropped (and so wrong).

The scan reads only the measures (sentence length, contractions, questions,
formal words), so its figure says how far the voices differ in those. It is
shown at two in five or better (T6); its card always says chance beside it.

| Reading | Lines right | Chance | Unsure | Names not listed | Unreadable |
|---|---|---|---|---|---|
| Scan (no model) | 163 of 331 (49%) | 158 of 331 (48%) | 0 | — | — |
| Cydonia 24B (compact) | 67 of 154 (44%) | 74 of 154 (48%) | 62 | 16 | 0 of 41 |

- Cydonia 24B: run 2026-11-28, 605 s for 41 passages, the compact prompt (an on-device model).
- Scan: scored 2026-11-28. By book (right, lines, chance): emma 13/29 (14); pride-and-prejudice 14/35 (15); anne-green-gables 16/30 (12); virginian 14/32 (16); man-who-was-thursday 20/33 (16); three-men-boat 11/27 (14); vanity-fair 20/33 (16); sense-sensibility 22/41 (19); wuthering-heights 18/29 (14); mysterious-affair-styles 4/5 (2); father-brown 11/37 (18).

## Whose head? (C.5)

`benchmark/characters/pov.json`: 20 short passages written for the test
(third person close, first person and all-knowing), each paragraph marked with
whose head it is in, with slips planted. Each passage is read as the app reads
a highlight, with the planned point of view given. A **slip found** is a slip
reported in the paragraph of a planted one (into the same head, or none named);
a **false slip** is any other. **Paragraphs right** counts the strip's marks
on the third- and first-person passages ("?" is not right).

The scan is the Companion's rule (a name, then within two words a verb of
thought or feeling), so it finds only slips that name the character, counts
nothing in the first person and cannot tell all-knowing narration. It is shown
at two in five or better (T6). The passages were written by the build session
knowing that rule, so the scan's figure is likely generous.

| Reading | Slips found | False slips | Paragraphs right | All-knowing said | Quotes dropped | Unreadable |
|---|---|---|---|---|---|---|
| Scan (no model) | 7 of 13 (54%) | 2 in 20 passages | 69 of 87 (79%) | — | — | — |
| Cydonia 24B (compact) | 12 of 13 (92%) | 13 in 20 passages | 58 of 87 (67%) | 0 of 3 (said wrongly 0) | 0 | 0 of 20 |

- Cydonia 24B: run 2026-11-29, 208 s for 20 passages, the compact prompt (an on-device model).
- Scan: scored 2026-11-29. By person (found of planted, false): third 7/11, 2 false; first 0/2, 0 false; omniscient 0/0, 0 false.

## Cold read (C.6)

`benchmark/characters/cold.json`: 18 short passages written for the test,
each with what a first reader should take away and one planted confusion (six
of each kind: a name the manuscript has not used before with nothing near it to
say who they are, a pronoun a first reader cannot place, an opening with no place
or time), and the manuscript before it. Each passage is read as the app reads the
scene at the cursor. A part of the scan **finds** a confusion when it flags the
planted words; any other flag is **false**. A model finds it with an UNCLEAR line
on the planted words' sentence (or, for an opening, WHERE answered UNSURE).

Each part of the scan is shown at two in five or better (T6). The passages were
written by the build session knowing the scan's rules, so its figure is likely
generous.

| Reading | Names found | Pronouns found | Openings found | False flags | Quotes dropped | Unreadable |
|---|---|---|---|---|---|---|
| Scan (no model) | 5 of 6 (83%) | 6 of 6 (100%) | 5 of 6 (83%) | 2 in 18 passages (name 0, pronoun 2, opening 0) | — | — |
| Cydonia 24B (compact) | 1 of 6 (17%) | 2 of 6 (33%) | 6 of 6 (100%) | 7 UNCLEAR lines elsewhere in 18 passages | 1 | 0 of 18 |

- Cydonia 24B: run 2026-11-29, 218 s for 18 passages, the compact prompt (an on-device model); 12 UNCLEAR lines in all, WHERE unsure 6 times.
- Scan: scored 2026-11-29.

## Wants and subtext (C.7)

`benchmark/characters/wants.json`: 15 short exchanges written for the test,
each speaker marked with what they want from it (key words) and whether anyone
leaves what they want unsaid. A reading's **want right** when its WANTS shares a
distinctive word with the marked key words (a lenient test: one word); **quotes
kept** counts the UNSAID and TURN quotes found in the text, **dropped** those that
were not. **"No subtext"** is the app's note when every speaker's SAYS shares a
word with their WANTS and none leaves anything unsaid: said on the exchanges
marked plain, and wrongly on the others.

Without a model the test lays out the speakers' goals and the exchange's measures
and judges nothing, so it is not a scan and has no bar (T6); the figure here is
only the speakers the app finds speaking from the tags and beats.

| Reading | Want right | Speakers read | Quotes kept | Quotes dropped | "No subtext" said | "No subtext" wrongly | Unreadable |
|---|---|---|---|---|---|---|---|
| No model (the goals and the measures) | — | 30 of 30 (100%) found speaking | — | — | — | — | — |
| Cydonia 24B (compact) | 21 of 30 (70%) | 29 of 30 (97%) | 0 | 0 | 0 of 6 (0%) | 0 of 9 | 0 of 15 |

- Cydonia 24B: run 2026-11-29, 372 s for 15 exchanges, the compact prompt (an on-device model: no UNSAID quote, no TURN); 0 blocks for a name not listed.
- No model: counted 2026-11-29.

## Tone (C.8)

`benchmark/characters/tone.json`: 25 short passages written for the test,
each marked with the tone a reader meets (and a second where there is one), five
with a planted turn. **Tone right** is the marked tone, its second, or one of the
marked tone's family (tense, ominous and eerie; melancholy, wistful and bleak; warm
and tender; playful, wry and comic); **the same tone** is the marked one exactly.
A turn is found when a SHIFT is within one paragraph of the planted one. The
session wrote the passages knowing the scan's word lists, so its figure is likely
generous. The scan is shown in the app at two in five or better (T6).

| Reading | Tone right | The same tone | Turns found | Turns where none | Quotes dropped | Unreadable |
|---|---|---|---|---|---|---|
| Scan (no model) | 22 of 25 (88%) | 20 of 25 (80%) | — | — | — | — |
| Cydonia 24B (compact) | 23 of 25 (92%) | 20 of 25 (80%) | 5 of 5 | 16 of 20 | 0 | 0 of 25 |

- Cydonia 24B: run 2026-11-29, 223 s for 25 passages, the compact prompt (an on-device model: no ALSO, one SET BY); 25 SET BY quotes kept. Missed: first-dance: wistful (marked tender); warm-to-tense: ominous (marked warm).
- Scan: scored 2026-11-29. Missed: picnic-turns: ominous (marked playful); market-wry: none (marked wry); night-drive: urgent (marked tense).

## Who knows what (C.9)

`benchmark/characters/knows/`: 3 short sample projects of four
chapters written for the test, each with the facts the style sheet would hold, the
writer's story-memory notes, each character's knowledge at the last chapter marked
fact by fact, and two planted lines there that speak of a fact too soon (one in the
fact's own words, one in other words). Without a model, **knows right** is a
marked fact under May know (they were there) or Told (your notes say so), and
**doesn't know right** a marked fact under neither; a model's are its KNOWS and
DOESN'T KNOW lines naming the fact. The session wrote the projects knowing how the
scan reads a line, so its figure is likely generous. Speaks of it is shown in the
app at two in five or better (T6).

| Reading | Knows right | Doesn't know right | Too soon found | False too soon | Unreadable |
|---|---|---|---|---|---|
| No model (May know · Wasn't there; the scan) | 22 of 25 (88%) | 20 of 21 (95%) | 3 of 6 | 0 | — |
| Cydonia 24B (compact) | 18 of 25 (72%) | 7 of 21 (33%) | 1 of 6 | 1 | 0 of 3 |

- Cydonia 24B: run 2026-11-29, 204 s for 3 chapters, the compact prompt (an on-device model: 3 cards, 12 facts, no IRONY); 11 assumptions, 1 quotes dropped, 0 facts not in the list dropped. Missed: harbour: missed Mara's “Elsie forged the harbourmaster's signature on the ”; harbour: missed Elsie's “Is that weather coming in on Friday, then?”; manor: missed Clara's “There's white powder in the decanter of port.”; manor: missed Ned's “More like Reeve, round the eyes.”; station: a note on “The stolen payroll is behind the paraffin drums in”; station: missed Sam's “Off somewhere north on Saturday, are we, Ada?”.
- No model: counted 2026-11-29. Missed: harbour: missed Elsie's “Is that weather coming in on Friday, then?”; manor: missed Ned's “More like Reeve, round the eyes.”; station: missed Sam's “Off somewhere north on Saturday, are we, Ada?”.

## Senses (C.11)

`benchmark/characters/senses.json`: 15 short passages written for the
test, every word the scan counts marked with the sense it really is, "figure" for a
figure of speech ("a cold stare", "saw his point") or "none" for another meaning
("heard the news"), and sense words the lists do not hold marked too. The lists
are P.2b's (the Sensory detail check's). **Words counted that are that sense** is
the share of the counted words that are right; **sense words found** is the share
of the marked sense words the scan counts as that sense. The session wrote the
passages knowing the lists, so the scan's figures are likely generous. The scan is
shown in the app at two in five or better (T6).

| Reading | Words counted that are that sense | Sense words found | Figures and other meanings taken out | Real senses kept | Unreadable |
|---|---|---|---|---|---|
| Scan (no model) | 73 of 87 (84%) | 73 of 80 (91%) | 0 of 13 | — | — |
| Cydonia 24B (compact) | 71 of 80 (89%) | — | 6 of 13 (46%) | 73 of 74 (99%) | 0 of 15 |

- Cydonia 24B: run 2026-11-29, 68 s for 15 passages, the compact prompt (an on-device model: at most 20 words a passage); 0 words not sent. Wrong: kitchen: sipped as touch (taste); argument: saw as sight (figure); memory: sour as sight (figure); memory: quiet as sound (none); memory: grey as sight (figure); memory: see as sight (figure); hospital: smelled as sight (smell); article: heard as sound (none); article: taste as taste (figure).
- Scan: scored 2026-11-29. Wrong: argument: bitter as taste (figure); argument: cold as touch (figure); argument: saw as sight (figure); argument: deafening as sound (figure); night_drive: hot as touch (smell); memory: sweet as taste (figure); memory: sour as taste (figure); memory: quiet as sound (none); memory: grey as sight (figure); memory: see as sight (figure); memory: dark as sight (figure); article: heard as sound (none); article: bitter as taste (figure); article: taste as taste (figure).

## Check against the facts (C.14)

`benchmark/characters/facts.json`: 29 short passages. Fifteen are
`benchmark/story/cases.json`'s (the last chapter as the passage), with the facts the
style sheet would record from the chapters before it written by hand and some
character pages; the rest were written for this test (colours, ages and heights
that differ from a page, and facts told differently). **Planted found**: for the
touch scan, a planted contradiction whose sentence it sets beside a fact; for the
page scan, a planted difference noted with the right name; for a model, a planted
place an AGAINST quotes. The session wrote the passages and the facts knowing how
the scans read, so their figures are likely generous. Each scan is shown in the app
at two in five or better (T6).

| Reading | Planted found | Notes elsewhere | On clean passages | NEW lines | Dropped | Unreadable |
|---|---|---|---|---|---|---|
| Scan: touches a fact | 6 of 12 (50%) | 17 touches in all (where to look, not a fault) | — | — | — | — |
| Scan: differs from their page | 7 of 8 (88%) | 2 | — | — | — | — |
| Cydonia 24B (compact) | 20 of 20 (100%) | 25 | 12 on 10 | 0 | 3 (+0 not listed) | 0 of 29 |

- Cydonia 24B: run 2026-11-29, 193 s for 29 passages, the compact prompt (an on-device model: 12 facts, no NEW lines). swim: false “water streaming from her hair”; letter: false “Hesper broke the seal”; arm: false “before breakfast”; horse: false “went out to the stable”; horse: false “Ilse”; brother: false “as he had every week since they were boys”; winter: false “The same afternoon Petra walked out across the mea”; key: false “unlocked the door”; dead: false “Captain Orrin stood at the rail and gave the order”; dead: false “The funeral was well attended”; dead: false “His widow wore grey”; fear: false “A huge stray came snarling out of the alley”; ok-learned: false “taught Mara to swim”; ok-learned: false “the buoy slipped its chain”; ok-gap: false “Six months later”; ok-gap: false “the meadow lay under snow”; ok-gap: false “Six months later”; ok-secret: false “Hesper read it through twice”; ok-secret: false “Nobody in the village knew she could”; ok-bought: false “bought the grey mare back”; page-eyes: false “Mara pushed the hair from her face”; page-dialogue: false “Mara”; page-near: false “Hesper's grey hair”; page-ilse: false “Ilse's golden hair”; fact-door: false “knocked twice”.
- Scan (touches a fact): scored 2026-11-29. swim: missed “Mara dived off the quay and swam hard”; arm: missed “He swung the axe with both hands”; brother: missed “wrote that night to his brother in the city”; winter: missed “Snow lay a foot deep over the frozen ground”; fear: missed “Dunstan knelt at once, ruffled its ears”; fact-home: missed “Hesper went home to the farm, where her husband ha”.
- Scan (differs from their page): scored 2026-11-29. page-two: false “Jonah's eyes: “green” here; their page says brown eyes.”; page-dialogue: false “Jonah's eyes: “grey” here; their page says brown eyes.”; page-dialogue: missed “grey” (Mara).

## Whose narration? (C.12)

`benchmark/characters/narration.json`: chapters of 2 published novels told
by more than one narrator (public domain), each marked with its narrator as the
book says, each kept to its first 1,200 words. Each book is read as the app reads
a manuscript, with 24 passages of about 120 words of narration (the dialogue
and the narrators' names taken out) spread evenly through the narrators' chapters
instead of the app's eight; a narrator with one chapter only is compared with but
not asked about. The scan gives each passage to the narrator whose measured
telling (`voice_fingerprint`) is nearest, measured from their other chapters,
never the passage's own. **Chance** is one in the number of narrators compared.
A model is asked eight passages at a time (five compact), with two samples of
each narrator's telling (one compact) from chapters no passage came from.

| Reading | Passages right | Chance | Unsure | Names not listed | Unreadable |
|---|---|---|---|---|---|
| Scan (no model) | 20 of 48 (42%) | 17 of 48 (35%) | 1 | — | — |
| Cydonia 24B (compact) | 31 of 36 (86%) | 18 of 36 (50%) | 2 | 2 | 0 |

- Cydonia 24B: run 2026-11-29, 103 s, the compact prompt (an on-device model: 3 narrators, 5 passages, one sample each). By book (right, passages, chance): tenant-wildfell-hall 21/24 (12); moonstone 10/12 (6).
- Scan: scored 2026-11-29. By book (right, passages, chance): tenant-wildfell-hall 13/24 (12); moonstone 7/24 (5).

## Hook and opening (C.15)

`benchmark/characters/hook.json`: 16 short openings written for this
test (fourteen of fiction, two news stories), each marked by hand: the sentence
where something first happens (a line of dialogue, or an action that moves the
scene; none where nothing does), the sentences before it that look back, and
whether the lines catch a reader. The scans are the Opening pages' own (Words
before something happens, Backstory up front), read on each opening as the Tests
tab reads a passage. The session knew their rules while writing the openings, so
their figure is likely generous. A model is asked prompt 17 on each opening
(no ENDING: none of them ends a chapter). **Hook right**: it quotes a hook where
the opening is marked as catching a reader, and says HOOK: NONE where not. Each
scan is shown in the app at two in five or better (T6).

| Reading | First thing that happens placed | Look-backs found | False look-backs |
|---|---|---|---|
| Scan (no model) | 8 of 16 (50%) | 12 of 18 (67%) | 4 |

| Model | Hook right | Low pull where no hook is marked | Low pulls | Quotes kept | Unreadable |
|---|---|---|---|---|---|
| Cydonia 24B (compact) | 12 of 16 (75%) | 0 of 4 (0%) | 0 | 32 of 32 (100%) | 0 |

- Cydonia 24B: run 2026-11-29, 107 s for 16 openings, the compact prompt (an on-device model: no PROMISES). kitchen-morning: hook found, marked none; landscape: hook found, marked none; childhood-house: hook found, marked none; resume: hook found, marked none.
- Scan: scored 2026-11-29. mill-burned: missed “The village still talked”; letter-drawer: first happens at “nothing”, marked “Jonah found it on the day”; letter-drawer: false “It was addressed to him, in his father's”; knock-midnight: first happens at “nothing”, marked “At midnight someone knocked”; knock-midnight: false “Nobody had come at all since the winter ”; landscape: first happens at “Sheep grazed on the lower slopes.”, marked “nothing”; childhood-house: missed “We lived in the yellow house”; storm-boat: first happens at “Water poured over the deck.”, marked “The wave hit the boat side on”; resume: first happens at “He had studied law at Durham and worked ”, marked “nothing”; resume: missed “He had studied law at Durham”; resume: missed “He had married twice”; missing-girl: false “On the morning the Carter girl went miss”; council-vote: first happens at “"We were never asked," said Joan Tully, ”, marked “The council voted last night to close”; council-vote: missed “The library opened in 1934”; council-vote: missed “For decades it was the only place”; bridge-report: first happens at “nothing”, marked “Repairs to the Dunmore bridge will cost”; bridge-report: false “When the work was approved two years ago”; dream-opening: first happens at “nothing”, marked “Tonight she woke with her heart going”.

## Pacing and tension (C.16)

The measures (sentence and paragraph length, the share of dialogue) are the
Critique's own counts (`pacing_analyzer`), shown beside the chapter's and the
manuscript's: nothing to score. A model's tension per paragraph (prompt 18, on the
tension curve's 1 to 5) has no marked answer here, so it is read **twice** on the
Tone benchmark's 25 passages (`benchmark/characters/tone.json`, moods
from calm to dread) and the two readings compared, as 7.2 proved the tension
curve repeatable before it was drawn: 80% of ratings within one point and a
weighted kappa of 0.6 or more. Its notes (each lull, a flat and low passage) stay
notes, scored from your answers (M.2).

Measured, not scored: 25 passages, 102 paragraphs, 2,145 words.

| Model | Paragraphs rated | Two readings: exact | within one | weighted kappa | Quotes kept | Lulls | Flat and low | Unreadable |
|---|---|---|---|---|---|---|---|---|
| Cydonia 24B (compact) | 102 of 102 (100%) | 87% of 102 | 99% | 0.95 | 37 of 39 (95%) | 20 | 5 | 0 |

- Cydonia 24B: run 2026-11-29, 583 s for two readings of 25 passages, the compact prompt (an on-device model); its first reading's tensions 1: 33, 2: 31, 3: 18, 4: 13, 5: 7; meets 7.2's bar. Every answer read.

## Reader engagement (C.17)

`benchmark/characters/engage.json`: 16 short passages written for this
test (49 paragraphs: fiction, and one news story), each paragraph
marked by hand as an ordinary reader reads it: where attention drifts or a reader
would skim (9 paragraphs), and where they are held. Some drifts are
where no scan can see them (an explanation in a speech, a thought turned over in
short sentences); some long, still paragraphs hold. The session knew the scan's
rules while writing them, so its figure is likely generous. Each part of the scan
is the book check's own (the Opening pages' first dialogue or action and its
sentences that look back; the Overly descriptive scan), and each is shown in the
app only when two in five of the paragraphs it names are marked drifts (T6). A
model is asked prompt 19 on each passage.

| Scan part (no model) | Paragraphs named | Of those, marked drift | Shown (T6) |
|---|---|---|---|
| Long paragraphs with no dialogue or action | 2 | 1 of 2 (50%) | yes |
| Runs of sentences that look back | 2 | 2 of 2 (100%) | yes |
| Stretches the Overly descriptive scan nominates | 2 | 1 of 2 (50%) | yes |
| Together (the parts shown) | | 4 of the 9 marked drifts found | |

| Model | Paragraphs read | Drifts called drift or skim | Held called held | LOST ME on a marked drift | Quotes kept | Unreadable |
|---|---|---|---|---|---|---|
| Cydonia 24B (compact) | 49 of 49 (100%) | 1 of 9 (11%) | 31 of 40 (78%) | 5 of 12 (42%) | 28 of 28 (100%) | 0 |

- Cydonia 24B: run 2026-11-29, 175 s for 16 passages, the compact prompt (an on-device model: one LOST ME); pulls 5, 5, 4, 5, 3, 5, 3, 4, 4, 3, 5, 4, 3, 3, 3, 4. e01 paragraph 1: held, marked drift; e01 paragraph 2: skimmed, marked held; e02 paragraph 2: held, marked drift; e03 paragraph 4: drifted, marked held; e05 paragraph 1: held, marked drift; e05 paragraph 2: skimmed, marked held; e07 paragraph 1: drifted, marked held; e07 paragraph 2: held, marked drift; e07 paragraph 3: skimmed, marked held; e08 paragraph 2: skimmed, marked held; e08 paragraph 3: held, marked drift; e09 paragraph 2: skimmed, marked held; e11 paragraph 2: held, marked drift; e12 paragraph 1: held, marked drift; e13 paragraph 2: skimmed, marked held; e15 paragraph 1: held, marked drift; e15 paragraph 2: skimmed, marked held.
- Scan: scored 2026-11-29. e06 paragraph 1: long named, marked held; e14 paragraph 1: described named, marked held; e07 paragraph 2: a marked drift not named; e08 paragraph 3: a marked drift not named; e10 paragraph 2: a marked drift not named; e12 paragraph 1: a marked drift not named; e15 paragraph 1: a marked drift not named.

## Setups and payoffs (C.18)

`benchmark/characters/setups.json`: 8 short sample manuscripts
written for this test (seven of fiction, one news series), four chapters each, the
passage the third. In it the things that matter are marked by hand: a payoff of
something an earlier chapter set up, a setup a later chapter returns to (sometimes
in other words), or a thread left hanging (26 in all); anything else the
scan names is scenery. The scan follows names and things (a name capitalised inside
a sentence, or a thing named after "the", "a", "her" … twice or more) through
the other chapters, and each of its three parts is shown in the app only when two in
five of the things it names are marked as that part's kind (T6). The session knew
the scan's rules while writing them, so its figure is likely generous. A model is
asked prompt 20 on each passage with the earlier setups a chapter digest would hold
(written by hand).

| Scan part (no model) | Things named | Of those, marked so | Shown (T6) |
|---|---|---|---|
| Only here (marked: left hanging) | 15 | 3 of 15 (20%) | no |
| Returns here (marked: a payoff) | 15 | 12 of 15 (80%) | yes |
| Comes back later (marked: a setup) | 7 | 7 of 7 (100%) | yes |
| Together (the parts shown) | | 19 of the 26 marked things named rightly | |

| Model | Payoffs right | False payoffs | Setups holding a marked one | Marked setups found | Quotes kept | Unreadable |
|---|---|---|---|---|---|---|
| Cydonia 24B (compact) | 7 of 11 (64%) | 3 | 10 of 16 (62%) | 10 of 13 (77%) | 26 of 33 (79%) | 0 |

- Cydonia 24B: run 2026-11-29, 137 s for 8 passages, the compact prompt (an on-device model: up to 3 setups); 0 payoff(s) with a number not in the list. harbour: PAYOFF 2, not marked paid; manor: setup 2 paid here, not found; orchard: PAYOFF 1, not marked paid; court: setup 1 paid here, not found; court: setup 2 paid here, not found; library: PAYOFF 2, not marked paid; marrow: setup 2 paid here, not found.
- Scan: scored 2026-11-29. harbour: The kettle named only, marked scenery; manor: a candle named only, marked scenery; manor: the music named only, marked scenery; manor: a chair named only, marked scenery; station: Lindau named returns, marked scenery; station: her novel named only, marked setup; station: Ulm named only, marked scenery; orchard: The estate agent named only, marked scenery; court: Bible named only, marked scenery; ship: Bristol named returns, marked scenery; ship: the water barrels named only, marked scenery; library: Leeds named only, marked scenery; library: Councillor Dunmore named returns, marked scenery; marrow: a torch named only, marked scenery; marrow: A wheelbarrow named only, marked scenery; court: calder marked, not named rightly; harbour: letter marked, not named rightly; manor: piano marked, not named rightly; manor: thimble marked, not named rightly; orchard: pen marked, not named rightly; ship: compass marked, not named rightly; station: novel marked, not named rightly.

## From an earlier reading (L.5)

Gemma 4's compact prompts given a larger model's reading of the chapter (the box's outline and facts, made by `scripts/measure_read_once.py --read`) or not, on the same samples (`measure_read_once.py --score`). The block stays for a test only where it scores at least as well (`character_prompts.EARLIER_FOR`).

| Who knows what | Knows right | Doesn't know right | Too soon found |
|---|---|---|---|
| Without the block | 14 of 25 (56%) | 8 of 21 (38%) | 0 of 6 |
| With it | 11 of 25 (44%) | 6 of 21 (29%) | 0 of 6 |

| Check against the facts | Found | False notes |
|---|---|---|
| Without the block | 20 of 20 | 8 (5 on clean passages) |
| With it | 17 of 20 | 4 (3 on clean passages) |

- mlx:mlx-community/gemma-4-26b-a4b-it-4bit, run 2026-11-30 09:21 (readings from 2026-11-30-read-once-readings.json). The samples are short (one scene each), so the block only repeats what the prompt already holds; it never stands in for a cut part here.


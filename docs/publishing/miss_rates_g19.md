# How much does the check miss?

Written by `scripts/measure_misses.py` on 2026-11-29. Rerun it after any change to a check, the proofreading pass or the story read.

**What was measured:** 3 copies of the benchmark's clean passages with 21 known mistakes inserted, read by the readiness check “Spelling and grammar left”; and 4 short three-chapter books, in most of which the last chapter contradicts the first. With LanguageTool and its n-gram data.

## Spelling and grammar: caught and missed

| Mistake | Inserted | Rules alone: caught | With the model (mlx-community/Cydonia-24B-v3.1-4bit): caught |
|---|---|---|---|
| Misspelling | 3 | 3 (100%) | 3 (100%) |
| Confused word (their/there, could of) | 3 | 3 (100%) | 3 (100%) |
| Subject–verb agreement | 3 | 3 (100%) | 2 (67%) |
| Punctuation and capitals | 3 | 3 (100%) | 3 (100%) |
| Doubled word | 3 | 3 (100%) | 3 (100%) |
| Harder confusion (quite/quiet) | 3 | 0 (0%) | 1 (33%) |
| Missing word | 3 | 1 (33%) | 0 (0%) |
| **All** | 21 | **16 (76%)** | **15 (71%)** |

- Flags that hit no inserted mistake: 0.99 per 1,000 words with the rules alone, 0.0 with the model.
- Flags on the untouched passages: 0.99 per 1,000 words with the rules alone, 0.99 with the model.

**Flags on the untouched passages with the model, for example:**

- “Oldring” (a rule the model kept: Possible misspelling.)

**Still missed with the model, for example:**

- Subject–verb agreement: I am → I is
- Harder confusion (quite/quiet): of → off; from → form
- Missing word: “the” dropped; “the” dropped; “to” dropped

## Story: contradictions caught

- Contradictions caught: **2 of 3** (67%).
- Findings on the 1 books with nothing wrong: **4**.
- Other findings on the books with a contradiction: 2.
- Facts the model recorded for the style sheet: 47.
- Missed: letter (ability contradicted).
- Wrongly raised: ok-learned: “All that summer Tobias taught Mara to swim in the shallows b”.

## Across formats: a part against its source, and spoilers

`benchmark/story/cross_cases.json`: a novel's chapter and an episode adapted from it, 11 with one fact told differently and 4 retelling the same facts; and four spoiler cases (dated parts).

**Without a model** (names, numbers, dates, seasons, the time of day):

- Flags right: **8 of 8** (100%).
- Found: 8 of the 9 differences of the kinds it reads (2 more are facts only a model can read).
- Flags on the 4 retellings with nothing changed: 0 (0.0 per 1,000 words).
- Missed: weekday (the day of the auction).

**With the model (mlx-community/Cydonia-24B-v3.1-4bit)**, its notes against the novel's facts:

- Differences caught: **6 of 11** (55%).
- Notes on the 4 retellings with nothing changed: **0**.
- Other notes on the cases with a difference: 4.
- Missed: month (the month of the flood); dawn (the time the storm broke); weekday (the day of the auction); vell (the captain's name spelt differently); greywater (the town's name spelt differently).

**The spoiler guard** (no model of its own; the facts are the model's):

- Spoilers noted: **0 of 2**.
- Notes where nothing is given away: **0** (of 2 cases).
- Facts the model recorded from the novels: 26.
- Missed: daughter (the reveal, out two months early); daughter-plain (the reveal, out two weeks early).

## Structure: planted flaws caught

- Planted flaws caught by the editor's checks: **3 of 4**.
- Of those 4 books, the editorial letter named the flawed chapter in an issue for **4**.
- Findings on the book with nothing planted: 3.
- Missed: head-hop (the bailiff's private thoughts inside Ilse's scene).

## What this does and doesn't show

- The inserted mistakes are common kinds, one of each per copy; real drafts make others. A caught rate here is an upper bound on trust, not a promise.
- The story cases are short and hand-written, with the contradiction two chapters after the fact. A novel's contradictions are further apart and subtler.
- The cross-format cases were written by the session that wrote the comparison (G.12), so they flatter it; real adaptations differ in more ways.
- The structure cases are four short chapters with one obvious flaw each: a floor, not a measure of how the letter does on a real novel.
- Model results vary by model and from run to run; the model is named above.

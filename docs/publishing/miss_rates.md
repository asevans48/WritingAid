# How much does the check miss?

Written by `scripts/measure_misses.py` on 2026-11-27. Rerun it after any change to a check, the proofreading pass or the story read.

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
| Missing word | 3 | 1 (33%) | 1 (33%) |
| **All** | 21 | **16 (76%)** | **16 (76%)** |

- Flags that hit no inserted mistake: 3.96 per 1,000 words with the rules alone, 0.0 with the model.
- Flags on the untouched passages: 3.97 per 1,000 words with the rules alone, 3.97 with the model.

**Flags on the untouched passages with the model, for example:**

- “un” (a rule the model kept: Possible misspelling.)
- “doesn’t” (the model: tense slip (past tense context) (found by the model))
- “twilight:” (the model: colon should be period (not a complete sentence) (found by t)
- “Oldring” (a rule the model kept: Possible misspelling.)

**Still missed with the model, for example:**

- Subject–verb agreement: I am → I is
- Harder confusion (quite/quiet): of → off; from → form
- Missing word: “the” dropped; “the” dropped

## Story: contradictions caught

- Contradictions caught: **2 of 3** (67%).
- Findings on the 1 books with nothing wrong: **2**.
- Other findings on the books with a contradiction: 2.
- Facts the model recorded for the style sheet: 42.
- Missed: letter (ability contradicted).
- Wrongly raised: ok-learned: “By September she could cross the harbor mouth”.

## Structure: planted flaws caught

- Planted flaws caught by the editor's checks: **3 of 4**.
- Of those 4 books, the editorial letter named the flawed chapter in an issue for **4**.
- Findings on the book with nothing planted: 4.
- Missed: head-hop (the bailiff's private thoughts inside Ilse's scene).

## What this does and doesn't show

- The inserted mistakes are common kinds, one of each per copy; real drafts make others. A caught rate here is an upper bound on trust, not a promise.
- The story cases are short and hand-written, with the contradiction two chapters after the fact. A novel's contradictions are further apart and subtler.
- The structure cases are four short chapters with one obvious flaw each: a floor, not a measure of how the letter does on a real novel.
- Model results vary by model and from run to run; the model is named above.

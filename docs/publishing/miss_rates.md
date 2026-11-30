# How much does the check miss?

Written by `scripts/measure_misses.py` on 2026-11-28. Rerun it after any change to a check, the proofreading pass or the story read.

**What was measured:** 60 copies of the benchmark's clean passages with 409 known mistakes inserted, read by the readiness check “Spelling and grammar left”. With LanguageTool and its n-gram data.

## Spelling and grammar: caught and missed

| Mistake | Inserted | Rules alone: caught |
|---|---|---|
| Misspelling | 60 | 60 (100%) |
| Confused word (their/there, could of) | 60 | 38 (63%) |
| Subject–verb agreement | 49 | 49 (100%) |
| Punctuation and capitals | 60 | 60 (100%) |
| Doubled word | 60 | 60 (100%) |
| Harder confusion (quite/quiet) | 60 | 23 (38%) |
| Missing word | 60 | 15 (25%) |
| **All** | 409 | **305 (75%)** |

- Flags that hit no inserted mistake: 2.33 per 1,000 words with the rules alone.
- Flags on the untouched passages: 2.14 per 1,000 words with the rules alone.

**Flags on the untouched passages, for example:**

- “acksually” (a rule: Possible misspelling.)
- “forevalued” (a rule: Possible misspelling.)
- “unmollified” (a rule: Possible misspelling.)
- “it” (a rule: Did you mean “it's” (short for ‘it is’) instead of ‘its’ (po)
- “Oldring” (a rule: Possible misspelling.)
- “roadman” (a rule: Possible misspelling.)
- “evil-doer” (a rule: This word is normally spelled as one.)
- “.” (a rule: If this is a question, use a question mark.)
- “so as to” (a rule: ‘So as to’ expresses purpose and is used in formal texts. Co)

**Still missed, for example:**

- Harder confusion (quite/quiet): his → he's; his → he's; of → off; his → he's; of → off
- Missing word: “the” dropped; “the” dropped; “the” dropped; “the” dropped; “the” dropped
- Confused word (their/there, could of): to → too; to → too; to → too; their → there; where → were

## Story: contradictions caught

Not measured: the story read needs a model. Run with `--model`.

## Structure: planted flaws caught

Not measured: the outline, the editor's checks and the letter need a model. Run with `--model --editor`.

## What this does and doesn't show

- The inserted mistakes are common kinds, one of each per copy; real drafts make others. A caught rate here is an upper bound on trust, not a promise.
- The story cases are short and hand-written, with the contradiction two chapters after the fact. A novel's contradictions are further apart and subtler.
- The structure cases are four short chapters with one obvious flaw each: a floor, not a measure of how the letter does on a real novel.
- Model results vary by model and from run to run; the model is named above.

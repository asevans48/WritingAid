# Across formats: what the checks catch

Written by `scripts/measure_misses.py --cross-only` on 2026-11-28. The full measurement is in `miss_rates.md`.

## Across formats: a part against its source, and spoilers

`benchmark/story/cross_cases.json`: a novel's chapter and an episode adapted from it, 11 with one fact told differently and 4 retelling the same facts; and four spoiler cases (dated parts).

**Without a model** (names, numbers, dates, seasons, the time of day):

- Flags right: **8 of 8** (100%).
- Found: 8 of the 9 differences of the kinds it reads (2 more are facts only a model can read).
- Flags on the 4 retellings with nothing changed: 0 (0.0 per 1,000 words).
- Missed: weekday (the day of the auction).

**With the model (mlx-community/Cydonia-24B-v3.1-4bit)**, its notes against the novel's facts:

- Differences caught: **8 of 11** (73%).
- Notes on the 4 retellings with nothing changed: **0**.
- Other notes on the cases with a difference: 6.
- Missed: month (the month of the flood); vell (the captain's name spelt differently); greywater (the town's name spelt differently).

**The spoiler guard** (no model of its own; the facts are the model's):

- Spoilers noted: **0 of 2**.
- Notes where nothing is given away: **0** (of 2 cases).
- Facts the model recorded from the novels: 25.
- Missed: daughter (the reveal, out two months early); daughter-plain (the reveal, out two weeks early).

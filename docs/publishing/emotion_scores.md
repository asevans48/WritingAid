# Emotion readings: how often they are right

Written by `scripts/score_emotion.py --write` (piece C.1). The marked passages are
`benchmark/characters/emotion.json`: 30 short passages written for the benchmark,
34 characters, each with its emotion (and a second where the passage carries two),
its strength 0 to 5, whether the feeling is told and what is held back, marked by
hand before anything was run. One editor's marks: change one there and score again.

**Emotion right** is the marked emotion or the marked second one. **Strength within
one** is a model's 0 to 5 against the mark (the compact prompt's 0 to 3 is scaled
×5/3, as the app shows it). **Told found** is, of the characters whose feeling the
passage names, how many the reading calls told; **told wrongly** counts the others
it calls told. **Quotes kept** is the share of the model's quotes found in the
passage (the rest are dropped, as the app drops them). **Unreadable** is the
passages whose answer could not be read (the app then shows the scan).

The bar: a model's reading counts toward nothing until it is right four in five
(and then M.2 scores it from your own answers, per model); the scan is shown only
at two in five or better (tests_tab.md, T6), and its figure is in the Emotion
button's tooltip and at the foot of its card.

| Reading | Emotion right | Strength within one | Told found | Told wrongly | Quotes kept | Unreadable |
|---|---|---|---|---|---|---|
| Scan (no model) | 20 of 34 (59%) | (no strength) | 7 of 8 (88%) | 0 | (its own words) | — |
| Cydonia 24B (compact) | 30 of 34 (88%) | 31 of 34 (91%) | 5 of 8 (62%) | 0 | 28 of 32 (88%) | 0 of 30 |

- Cydonia 24B: run 2026-11-28, 202 s for the 30 passages, the compact prompt (an on-device model); characters not read: 0.
- Scan: scored 2026-11-28.

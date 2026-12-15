# The voice measure, checked (X.13b)

Written by `scripts/measure_voice_fit.py` on 12 Dec 2026. No model; the
invented cast and writers of `tests/voices/cast.py` only.

## Is each character's speech nearest their own? (decision 3)

Each character's thirty lines held out five at a time, their profile built from the
other twenty-five (everyone else's from all thirty); a group is right when it is nearer
its own character than anyone else's, over the eight measures of `voice_fit.MEASURES`,
each scaled by its spread across the cast.

**Right 36 of 36 (100%); trusted at four in five:
yes.** Too alike to tell (left out of scoring): none.

| Character | Voice | Groups right | Own spread |
|---|---|---|---|
| Brann Kell | clipped | 6 of 6 | 1.29 |
| Ottoline Vasey | florid | 6 of 6 | 1.29 |
| Edmund Hesketh | formal | 6 of 6 | 1.58 |
| Pip Larkin | slangy | 6 of 6 | 2.56 |
| Corvin Ashe | evasive | 6 of 6 | 1.43 |
| Marta Quill | blunt | 6 of 6 | 2.34 |

*Own spread*: the distance three in four of the character's own held-out groups are
within (`voice_fit.own_spread`). An answer that near counts as "as close as they are
to themselves" (`in_band` = 1.0).

## Nothing is earned for a copy or a parody

`in_band` for the last five lines held out (honest), five of the lines they were
measured on (a copy), and the held-out lines said twice, each with an exclamation
mark (an exaggerated copy). A copy or a parody never scores above an honest answer.

| Character | Honest | Copy | Exaggerated |
|---|---|---|---|
| Brann Kell | 1.00 | 1.00 | 0.49 |
| Ottoline Vasey | 1.00 | 1.00 | 0.30 |
| Edmund Hesketh | 1.00 | 1.00 | 0.30 |
| Pip Larkin | 1.00 | 0.96 | 1.00 |
| Corvin Ashe | 1.00 | 1.00 | 0.45 |
| Marta Quill | 1.00 | 1.00 | 0.80 |

## The writer's voice

`written` is `draft_voice.measure` as A.17 built and checked it (twelve public-domain
novels: a held-out passage of the same writer under 1.2 three times in four). It is not
checked again here: the three invented writers have about 1,100 words each, too few to
hold a 400-word passage out and still measure against two.

**What this does not show.** The cast was written to have plainly different voices: the
figure says the measure can tell voices this different apart, not that it can tell two
quiet characters of a real book apart. A pair the app finds too alike in a real project
(`voice_fit.check` on that project's lines) is left out of scoring there.

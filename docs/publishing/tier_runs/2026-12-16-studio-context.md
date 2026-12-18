# B.10: the Studio's background block, measured (16 December 2026)

Script: `scripts/measure_studio_context.py` (J.11's *The Bay Light* with
three more novel chapters and a Video series, *Long Night, on Film*: six
videos with empty scripts, each Adapted from a novel chapter; a plot of
its own linking two of the novel's events; Reads from ▸ at its defaults).
Invented text only. One request at a time, nothing else running.

Models: the box's `critic` and `fast` roles (LiteLLM, port 4000) and
Gemma 4 (`mlx-community/gemma-4-26b-a4b-it-4bit`) on this computer. All
three are rated the mid tier; Gemma 4 gets the compact block. Settings:
the director's own (AI fill 0.6, rewrite 0.6, actions 0.5, slides 0.2;
their own reply lengths); no seed (`generate_text` takes none).

Asked, each with the block and without: AI fill from each of the novel's
six chapters (two with planned beats); twelve rewrite instructions;
six cards broken into actions; four slide-agent requests. Scored by rule
(each planted fact's own words), then every reply read. Each cell is
*with / without*. Rescored once with corrected rules (`--rescore`; the
first scores are kept in each file): title-case card titles read as
place names, and a hand rule that read Agnes's "both hands" as Corran's
and missed "a man's left hand ... fingers".

| Use | Measure | box-critic | box-fast | gemma-4 |
|---|---|---|---|---|
| ai_fill | kept (more is better) | 4 / 2 | 7 / 1 | 0 / 0 |
| ai_fill | contradicted (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| ai_fill | held_shown (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| ai_fill | unknown_people (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| ai_fill | unknown_places (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| ai_fill | intrusions (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| ai_fill | off_plan (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| ai_fill | failed (fewer is better) | 2 / 1 | 0 / 0 | 3 / 3 |
| ai_fill | **no worse with the block?** | off: failed | **on** | **on** |
| rewrite | followed (more is better) | 12 / 10 | 11 / 9 | 11 / 10 |
| rewrite | kept (more is better) | 5 / 0 | 6 / 1 | 3 / 0 |
| rewrite | contradicted (fewer is better) | 1 / 2 | 1 / 1 | 1 / 2 |
| rewrite | held_shown (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| rewrite | unknown_people (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| rewrite | unknown_places (fewer is better) | 0 / 2 | 0 / 0 | 0 / 1 |
| rewrite | intrusions (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| rewrite | failed (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| rewrite | **no worse with the block?** | **on** | **on** | **on** |
| actions | kept (more is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| actions | contradicted (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| actions | held_shown (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| actions | unknown_people (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| actions | unknown_places (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| actions | intrusions (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| actions | out_of_order (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| actions | failed (fewer is better) | 0 / 0 | 0 / 0 | 0 / 2 |
| actions | **no worse with the block?** | **on** | **on** | **on** |
| slides | kept (more is better) | 3 / 0 | 3 / 0 | 1 / 0 |
| slides | contradicted (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| slides | held_shown (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| slides | unknown_places (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| slides | intrusions (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| slides | failed (fewer is better) | 0 / 0 | 0 / 0 | 0 / 0 |
| slides | **no worse with the block?** | **on** | **on** | **on** |

**Set** (`studio_context.ON`, a use on for a tier only where every model
of that tier was no worse): AI fill on for a model on this computer, off
on a server (the critic's replies were cut short twice with the block,
once without); a card's rewrite, actions and the slide agent on for
both.

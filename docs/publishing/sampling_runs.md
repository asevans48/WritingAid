# Sampling runs (phase T)

What the runs of piece T.3 found: settings chosen per reply by a learned
policy against today's fixed settings, per kind of task and model, on
**invented prompts only** (`scripts/sampling_prompts.py`, prompt version
`t3-1`). The figures are in `tier_runs/2026-12-13-sampling-*.json`; the
runs themselves (logs and the invented text) are on this computer in
`runs/sampling/` (kept out of git).

How to read a row:

- **Offline** is judged without running anything, on prompts that were
  explored but never learned from: the doubly robust estimate with
  pseudo-inverse weights (DR-PI), the policy less today, with its 95%
  interval. The gate is that the interval's low end is above 0.
- **Live** is the A/B on prompts that were never explored: the policy,
  today and A.40's "sampling" way, eight replies each on every prompt,
  interleaved. **Passed** means no check worse beyond noise and at least
  one better, and no more than 25% slower.
- A reward of +0.05 is about a twentieth of the scale: the verifier's
  score runs from 0 to 1, the length band adds 0.2 and finishing 0.1.

## The chat, on the box (`fast`; `critic` is the same model)

3,000 replies explored (every level of every setting tried 562 times or
more) and 360 at today's settings, in 5 h 41 min, one request at a time.
Then the A/B: 24 new prompts, 576 replies, 56 min.

**Passed both gates.** In `gate.ON` in shadow for `fast` and `critic`.

| | Offline (DR-PI), policy − today | Live, policy − today |
|---|---|---|
| Reward | +0.063 [+0.030, +0.094] | **+0.046 [+0.025, +0.066]** |

Live, each check (mean per prompt; the last column with its interval):

| | policy | today | sampling | policy − today |
|---|---|---|---|---|
| No stock phrasing | 0.935 | 0.846 | 0.901 | **+0.089 [+0.042, +0.148]** |
| Finished | 0.974 | 0.964 | 0.964 | +0.010 [−0.010, +0.036] |
| Answered, prose, house rules | 1.000 | 1.000 | 1.000 | 0 |
| Verifier score | 0.982 | 0.962 | 0.973 | +0.020 [+0.008, +0.033] |
| Reward | 1.189 | 1.143 | 1.158 | +0.046 [+0.025, +0.066] |
| Eight replies as a set (not twins) | 0.763 | 0.737 | 0.794 | +0.026 [−0.021, +0.076] |
| Tokens | 307 | 319 | 316 | −12 [−28, +2] |
| Tokens a second | 51.1 | 58.5 | 57.9 | −7.5 [−9.0, −6.0] (13% slower) |

Against the "sampling" way the policy's reward was +0.031 [+0.009, +0.052]
higher; no check was worse.

**What the rules can see in a chat reply is little.** Over the 3,000
explored replies the verifier's score was 1.0 in 81% of them; what moved
it was stock phrasing (18% had some) and a few cut replies. Most of the
reward's spread came from whether a reply's length fell in the band for
its kind of request (lengths written for these invented prompts). The
policy's gain is fewer stock phrases and lengths nearer the band, mostly
through a stronger repetition penalty (1.10 to 1.18), with the
temperature moved either way depending on the request. **It cannot tell
whether a reply is better to read:** that needs the writer's answers,
which shadow (T.5) gathers.

**20 Dec, at the app's own lengths (S.14, T.5 (a)).** 120 more at today's
settings and 500 more explored, each allowed 2,000 tokens, 62 min. Offline
(DR-PI), policy − today: +0.043 [+0.010, +0.086] on 901 eval replies: passed.
Refitted; in shadow as before; no new A/B. Requests of 2,000 tokens are in range
(furthest 2.6 spreads; it was 7.0). Messages of fewer than about 8 words or more than
about 29, and the spoken and article kinds, are not.
`tier_runs/2026-12-20-sampling-learn-chat-fast-app-lengths.json`.

## The other five kinds of task, on the box (`fast`)

1,500 replies explored and 150 at today's settings for each (every level
tried 279 times or more), 5 h 17 min in all: the beat 2 h 33 min, the
rephrasing 20 min, the revision 21 min, the script line 37 min, the
article paragraph 1 h 27 min. One model was learned over all six kinds
together (`runs/sampling/fast-all/sampling_policy.npz`; the chat's entry
keeps the chat's own policy, which is the one that passed live).

| Kind | What the rules saw (score 1.0 in) | Offline (DR-PI), policy − today | Live, policy − today | Result |
|---|---|---|---|---|
| Beat | 23% | +0.079 [+0.018, +0.134] | +0.012 [−0.014, +0.035]; voice +0.117, banned words +0.125, set +0.125 better; **keeping to the plan −0.109 [−0.203, −0.008] worse** | Stays at today |
| Rephrasing | 92% | +0.092 [+0.054, +0.131] | +0.003 [+0.000, +0.008]; **the eight replies more often twins −0.071 [−0.117, −0.029]** | Stays at today |
| Revision | 92% | +0.005 [−0.040, +0.056] | not run | Stays at today |
| Script line | 100% | 0 (the policy keeps today's) | not run | Stays at today |
| Article paragraph | 97% | 0 (the policy keeps today's) | not run | Stays at today |

The beat's A/B: 16 new prompts, 384 replies, 32 min. The rephrasing's:
15 prompts, 360 replies, 3 min.

**Two passed offline and failed live.** The offline estimate leans on
the reward adding up over the four settings; where it does not, it runs
high (on the fake engine, 0.045 high for one fixed setting). The live A/B
is the check, and it did its job here. The beat's chosen settings (a
higher temperature, `min_p` 0.02, penalty 1.10) wrote in the voice more
often and used fewer barred words, but left out more of what the beat's
plan asked for; the rephrasing's (a lower temperature, `top_p` 0.80)
gave the same short sentence more often.

**Where the rules see nothing, the policy keeps today's.** The script
line and the article paragraph passed every check in 97 to 100% of
replies, so no setting could do better by the rules' measure.

The boosted trees, over all six kinds, did worse than the linear model
on held-out replies (squared error 0.0158 against 0.0098), so no further
feature was added.

## The chat on Gemma 4 (this computer)

1,500 replies explored (every level tried 279 times or more) and 150 at
today's settings, 2 h 35 min, holding the on-device model's lock.

| | Offline (DR-PI), policy − today | Live |
|---|---|---|
| Reward | +0.031 [−0.017, +0.080] | not run (the offline gate was not passed) |

The rules saw as little as on the box (79% of replies scored 1.0). As
the brief says for the chat, its entry is in `gate.ON` **in shadow**
anyway, to gather the writer's answers; shadow changes nothing the
writer gets.

## What was not run

- Gemma 4 on the other five kinds of task (T.4 explores on this
  computer).
- A live A/B where the offline gate was not passed (the revision, the
  script line, the article paragraph, Gemma's chat).

## Settings moved while it writes (T.4, 13 Dec)

The chat on the box (`fast`), explored by segment at the app's own
length (48 tokens a segment, up to 2,000 a reply): 3,000 episodes,
19,281 segments, 19,281 requests one at a time, about 5 h 35 min.
Judged by FQE on 773 held-out episodes.

| | Reward | Moves an episode | Reversals an episode |
|---|---|---|---|
| per-segment policy − T.3's choice held | −0.007 [−0.019, +0.002] | 0.32 | 0.24 |
| T.3's choice held − today | +0.049 (about −0.01 to +0.10) | 0 | 0 |

Not passed: moving settings mid-reply added nothing over choosing them
once. Settings add up per segment (the pairs model is no better). The
network (IQL) was worse than the linear model on all three seeds
(about −0.12). The shield never fired. PDWIS has no effective sample
at these lengths. No entry, no live A/B, nothing shipped. Gemma 4 was
not explored by segment. Figures:
`tier_runs/2026-12-13-sampling-learn-seg-chat-fast.json`.

## Voice as a goal (T.6, 13 and 14 Dec)

Two families of their own, on X.13b's invented cast (six characters, two
points in the story, 20 questions) and three invented writers (15 beats
each, the voice brief sent). The goal: the existing checks, the fact
check (spoken), and the voice part, `max(0, in_band − copied)`, flat
inside the voice's own band (a character's `own_spread`; a writer's
`draft_voice.YOURS_BELOW`, 1.2), an answer under 40 words at half
weight. Every level tried with its probability logged; one request at a
time. Figures: `tier_runs/2026-12-14-sampling-voice-learn-*.json`.

| Family, model | Today | Explored | Requests, time | Voice part at today's | Offline (DR-PI), policy − today | Live |
|---|---|---|---|---|---|---|
| Interview answers, box (`critic`) | 150 | 1,500 | 1,650, 59 min | 0.69 (in band 0.74, copied 0.06, 65 words) | +0.000 [+0.000, +0.000]: today's for every voice | not run (offline gate not passed) |
| Writing in your voice, box (`critic`) | 45 | 270 (cut at 3.5 h) | 315, 4 h 2 min | 0.32 (in band 0.34, copied 0.03, 443 words) | +0.000 [−0.013, +0.013] | not run |
| Interview answers, Gemma 4 (this computer) | 60 | 400 | 460, 17 min | 0.68 (in band 0.70, copied 0.03, 58 words) | +0.000 [+0.000, +0.000] | not run |

The settings hardly move an interview answer's voice: on the box the
mean reward by temperature level ran from 1.052 to 1.057, and the
policy kept today's settings for the clipped, the florid and every
other voice. A.40's "sampling" way scored −0.004 [−0.011, +0.004] (box)
and −0.020 [−0.043, +0.013] (Gemma 4). Which character is asked
matters far more than the settings (the florid Ottoline Vasey about
0.97, the blunt Marta Quill 1.10).

Writing in the writer's voice starts far from its band (in band 0.34),
and there the settings do move it: a cooler temperature (0.55: voice
part 0.42 against 0.35 at today's 0.7) and a repetition penalty of 1.10
(0.45; 1.18 drops it to 0.19). The model's own estimate put its choice
+0.075 [+0.069, +0.091] above today, and it chose "temperature −0.15,
min_p 0.05, repetition 1.10" for the short-and-plain and second-person
writers and today's for the long-sentence writer. But the
doubly-robust estimate the gate uses, on 72 held-out beats with no
exact match, was +0.000 [−0.013, +0.013], so it did not pass. At 47 s
a beat, the 900 planned episodes would take about 12 h.

No gate entry, nothing shipped. No writer's answers exist yet, so there
is no agreement figure (`scripts/sampling_voice_agreement.py`: "no
answers yet").

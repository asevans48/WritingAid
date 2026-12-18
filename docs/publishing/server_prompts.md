# Server prompts, measured (8.3)

Measured on 30 November 2026 on the benchmark samples only (nothing from
your projects), with `scripts/measure_server_prompts.py`. Every run's
figures, and each request's time and tokens, are in
`server_prompts_runs/` (one file per run, never written over). The box was
asked one request at a time, never while tests ran; Gemma 4 ran after the
box, alone.

**Models measured.**
- **Gemma 4 26B (A4B, 4-bit) on this computer**: the compact prompts, as the
  app gives it.
- **The box**: `critic`, `coder` and `fast`, each with thinking off and on.
  All three answered at the same speed (about 29 tokens a second written)
  and gave nearly the same answers, so they look like one model behind
  three names (your 120B Qwen).
- **An online model: not measured** (section 3 asks which, and how its key
  is given). Its place is kept below.

**The box's figures.** Context **49,152 tokens** for each of the three
(the box's own refusal of an over-long request says so; L.7 reads that
figure and lowers the model's context to it by itself). Writing about 29
tokens a second; reading 270 to 440 (420 on a long chapter).

## 1. Which way round for thinking

The same items, `critic`, thinking off and on (2 of each Tests-tab test's
samples, 3 proofreading passages, 4 story books; then 4 long chapters):

| | Thinking off | Thinking on |
|---|---|---|
| Tests tab, 21 readings: unreadable or cut off | 0 (2 of the 3 "who knows" answers cut off at their allowance, still read) | **9 unreadable, 9 cut off** |
| Tests tab: time a reading | 2 to 7 s (25 s for "who knows") | **27 to 96 s** |
| Whose head? slips found | 1 of 2 | 2 of 2 |
| Cold read: confusions found | 1 of 2 | 0 of 2 |
| Wants: speakers right | 3 of 4 | 0 (both unreadable) |
| Setups: payoffs right | 3 of 3 | 0 (both unreadable) |
| Who knows what: knows right | 21 of 25 | 0 (all three unreadable) |
| Tone, Senses, Hook, Engagement | all right | all right |
| Proofreading: mistakes caught (of 21) | 12 | 9 (6 of 10 answers cut off) |
| Story read: contradictions caught (of 3) | 2 | 1 (2 books could not be read) |
| Whole run | 242 s | **2,909 s** |
| **Long read** (whole chapter, 4 books): contradictions caught | **4 of 4** (6 books) | 0 of 3; 4 reads failed: "spent its allowance thinking" |
| Long read: outline reaches the last scene | 5 of 6 | 0 of 4 (all spent the allowance) |

`fast` and `coder` the same way: thinking on, 3 of 10 readings each
unreadable and each 30 to 95 s; thinking off, all read in 2 to 7 s.

**Short answers and long reads alike: thinking off is better.** With
thinking on the model thinks for 1,000 to 3,800 tokens before answering
(the 2,048 S.2 adds is not enough), so answers come back cut off or not at
all, at ten to twenty times the time, and nothing it gets right is not also
right with thinking off (one Whose head? slip, 1 in 21 readings). The
app's default (off only for questions of 400 tokens or fewer) leaves the
long reads, where it does most harm, with thinking on. Recommended (section
3): tick **Always off** for each role in the A server… box.

## 2. The box beside Gemma 4

Thinking off, the standard prompt on `critic`, the compact on Gemma 4; the
same 6 samples of each test (3 for Who knows what), 6 proofreading
passages (42 mistakes, built-in rules without LanguageTool, so the model's
share shows), 6 story books, the 5 editor books.

| Test | critic (standard) | Gemma 4 (compact) |
|---|---|---|
| Whose head?: slips found · paragraphs right | 4 of 5 · 19 of 31 | 3 of 5 · 15 of 31 |
| Cold read: confusions found · false | **5 of 6** · 2 | 2 of 6 · 0 |
| Wants: speakers right · unsaid quotes · turns | 9 of 12 · 18 · 6 | 9 of 12 · 0 · 0 (compact asks none) |
| Tone: right · false turns | 5 of 6 · 1 | 6 of 6 · 3 |
| Senses: words right · real senses kept | 27 of 29 · 27 of 28 | 24 of 27 · 24 of 28 |
| Facts: planted found · false · new facts | 5 of 5 · 2 · 7 | 5 of 5 · 2 · 0 (compact asks none) |
| Hook: hook right | 5 of 6 | 6 of 6 |
| Engagement: drifts right · held right · lost right | 2 of 2 · 17 of 17 · 5 of 6 | 0 of 2 · 15 of 17 · 1 of 1 |
| Setups: payoffs right · marked setups found | 8 of 9 · **8 of 9** | 7 of 9 · 2 of 9 |
| Who knows what: knows · doesn't · too soon | **21 of 25** · 9 of 21 · 1 of 6 | 13 of 25 · 7 of 21 · 0 of 6 |
| Proofreading: caught of 42 (rules alone 23) | 29 | 28 |
| Proofreading: flags on clean text per 1,000 words | 1.5 | 2.0 |
| Story: contradictions caught · findings on 2 clean books | 4 of 4 · 2 | 4 of 4 · 5 |
| Editor: planted flaws caught · named in the letter · findings on clean book | 3 of 4 · 4 of 4 · 7 | 3 of 4 · 3 of 4 · 3 |
| Time a Tests-tab reading | 2 to 7 s | 1 to 3 s |

**The brief's test is met:** on these samples the box with the standard
prompt is as good as or better than Gemma 4 on every test but Tone (one
passage) and Hook (one opening), and much better where a reading needs
more than one line of thought (Cold read, Setups, Who knows what). It
writes more (the standard prompt's extra lines: unsaid quotes, new facts,
turns). Its weak spot is false notes: 2 false confusions in Cold read and 7
findings on the editor's clean book (Gemma 3).

## 3. The large prompts

A large model (the A server… box ▸ Prompt size ▸ Large, or a server's
model named 100B or more) gets, where measured to help:

| Feature | Before (standard) | Large | The figure |
|---|---|---|---|
| Story read (character, jumps, continuity) | the chapter's first 3,500 words | **the whole chapter, up to 12,000 words** | 4 books whose contradiction lies after 3,800 words of other text: caught 0 of 4 standard, **4 of 4 large** (thinking off); 12 s a read |
| Chapter digest (the outline) | 3,500 words, 900 tokens to answer | **the whole chapter; 1,800 tokens to answer** | outline reaches the last scene: 0 of 6 standard, **5 of 6 large**; 3 of 6 large outlines were cut off at 900 tokens, so the allowance is doubled (not measured again) |
| Tension by scene | 3,500 words | **the whole chapter** | not measured on its own: the same reading of a whole chapter as the digest it is made with |

Each is lifted only through L.7's `context_budget.shrink_size`, so on a
model with a known smaller context the chapter is cut to fit (never below
the compact 1,500). On the box (49,152 tokens) a 12,000-word chapter is
about 16,000 tokens: it fits with room for the answer.

**Measured, and not made large:**
- **Proofreading in larger pieces.** 12 passages joined (4,200 words): in
  pieces of 1,200, 61 of 82 mistakes caught, 0.7 flags per 1,000 clean
  words, 100 s; in pieces of 2,400, 59 caught, 2.4 flags, 82 s, and one
  answer cut off. Pieces stay at 1,200.
- **The Tests tab's readings.** The standard prompt already does better on
  the box than the compact on Gemma (section 2), and the samples are short
  passages: nothing there to give more of. Large is standard.

**Not measured, so not changed:** the editorial letter's outline (24,000
characters; the samples' outlines are far shorter), the style sheet's 40
earlier facts, the Critique's ten reports. Each could be given its large
size the same way when a sample long enough is written.

**Thresholds.** None moved. `COMPACT_BELOW` (40B) and `LARGE_FROM` (100B)
have no figure here: the box's names are roles, so its size is your choice
in the box, and only one large model was measured. `CAREFUL`'s 32,768 for
an unknown large model stays: the box's 49,152 is above it.

**Something to watch: notes on long chapters.** On the 6 long chapters
(Gutenberg passages before the story), the story read found 19 things on
the two clean books whether it read 3,500 words or the whole chapter (Gemma
4: 9). They are in the passages, not the large prompt, but a long real
chapter will get more notes than a short one.

## 4. The online model

Not measured: section 3 asks which model, and how its key is given. With
the answer, one command measures it on the same samples and writes its own
run file:

    venv/bin/python scripts/measure_server_prompts.py --online claude:<model> \
        --parts tests,misses,long --sample 6 --limit 6 --cases 6 --editor \
        --label online --key-stdin < <your key file>

The key is read from standard input into memory and given to the
connection; it is never printed, written or read from the keychain. Its
figures go here, beside section 2's.

| Test | Online model |
|---|---|
| (to be measured) | |

## 5. Box time

About 2 h 35 min of runs (06:20 to 08:55), a little over the 2 hours
planned: thinking-on requests took 30 to 140 s each. To keep to it,
`fast` and `coder` were measured with thinking on for the Tests tab only
(5 tests, 2 samples each), and thinking on everywhere with 2 samples a
test (thinking off had 6).

## 6. The other subprojects' block (J.11, 16 December)

What a model is given from the other subprojects of a project (J.10's
block), asked with it and without on an invented three-subproject project
(`scripts/measure_subproject_context.py`; the figures and every reply in
`tier_runs/2026-12-16-subproject-context-*.json`; the piece's Outcome has
the whole table). With the block / without; the critique and the beat
with their mended asks:

| | Box critic | Box fast | Gemma 4 | On? |
|---|---|---|---|---|
| Chat: another subproject's answer (of 12) | 12 / 1 | 12 / 0 | 12 / 1 | on |
| Chat: its own answer (of 6) | 5 / 5 | 5 / 5 | 5 / 5 | |
| Critique: contradiction caught (of 3) | 3 / 0 | 3 / 0 | 3 / 0 | on |
| Critique: false alarms (of 3) | 0 / 0 | 0 / 0 | 0 / 0 | |
| Plot AI: clashes (of 4) / facts used | 0, 5 / 0, 2 | 0, 13 / 0, 6 | 0, 3 / 0, 2 | on |
| Beat: facts kept, talk and draft (of 12) | 5 / 0 | 6 / 0 | 4 / 0 | off |
| Beat draft: voice distance | 1.99 / 2.36 | 1.23 / 1.19 | 3.18 / 3.11 | |

Scored by rule on each fact's words, corrected once by reading every
reply. One run a model, three chapters a side: a reply more or less moves
a figure by a third.

## What this does and doesn't show

- The samples are small: 2 to 6 a test, so one answer moves a figure a lot.
  A figure here says which way round, not by how much.
- The long chapters are made by putting the clean passages before a story
  book's last chapter; a real chapter is one story, read the same way.
- The 1,800-token digest allowance was set from the cut-offs, not measured
  again.
- Model answers vary from run to run.

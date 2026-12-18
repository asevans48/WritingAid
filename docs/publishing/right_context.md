# The right context, for whatever model the writer picks (phase X)

Planned 11 December 2026 (round 167). Every X session reads this file
whole before its brief. The fifteen phase X briefs
(`pieces/253-…` to `pieces/267-…`) build to this file; where a brief and
this file disagree, the brief's *What has changed* section wins, then
this file.

## What the writer asked for

> "please look at the prompts for each task and make sure the ruls,
> prompts, and context are appropriate for the tasks, that our RAG finds
> the best context, and that the context leaves enough room for input and
> output tokes in the models the user configures for a task. the models
> are not set in stone and can be changed. lets ensure we can tune the
> RAG retrieval based on user feedback."

Four things, then:

1. each task's prompt, rules and context suit the task;
2. the search finds the best context;
3. a request leaves room for what goes in and what comes out, on
   whatever model the writer gives the task, today or later;
4. the search can be tuned from what the writer says about it.

## What was looked at, and how

On 11 December every module in `src/ai` that sends a model a request
was read, with the screens that build their own requests: 82 files call
a model. Nothing was run against a model. Each finding below names its
place in the code; the ones marked ✓ were checked a second time by
hand. A session meeting a finding first confirms it is still true: line
numbers drift.

Three figures frame the rest:

- **17 of the 82 files** use the fitting layer
  (`context_budget.fit`, `room`, `shrink_size`, `fit_numbered`,
  `chat_fit`). The others rely on the last guard in `generate_text`,
  which can only shorten earlier chat turns, lower the reply, or refuse.
- **102 fixed reply sizes** (`max_tokens=` a literal) and **about 100
  fixed character cuts** of 1,000 characters or more.
- **The search is by words only.** "Hybrid" is a name: the client the
  index asks for has no embedding call, so nothing is ever compared by
  meaning (`enhanced_rag.py:66`, `default_models.py:200`; no
  `get_embedding` exists in `llm_client.py`) ✓.

## What was found

### The search

| | Finding | Where |
|---|---|---|
| S1 ✓ | When the model searches the project without naming categories, it looks under `"chapter"`, a type nothing in the index carries (the index has `chapter_content`, `chapter_key_point`, `chapter_planning`), and under `"worldbuilding"`, which is only the free-text sections. So that search never finds chapter text, factions, places, myths, technology or plot events. | `project_lookup.py:676`; the chat's own list also names `"chapter"` and `"religion"`: `main_window.py:6904` |
| S2 ✓ | The reference library finds nothing for a question written as a sentence. Every word must be in the article, and a question mark, an apostrophe or a hyphen makes it fall back to matching the whole sentence as one phrase. On two invented articles: "medieval lords" found its article; "how did medieval lords hold land" found none. | `knowledge_store.py:101` |
| S3 ✓ | What is found is sized by a fixed figure (2,000 tokens by default; 600 to 1,500 at the callers), counted as characters ÷ 4, and the gathering stops at the first item that does not fit, so one long item at the top returns nothing. | `enhanced_rag.py:1398-1471` |
| S4 | The chat fetches found context measured in tokens (1,500 × the tier) and then keeps its first 1,500 characters (3,000 in Write mode), cutting mid-item. | `main_window.py:8778` against `:1518`, `:1772`, `:1782` |
| S5 | The query is the raw message: one word ("proceed") or a whole pasted passage. The critique reports use the chapter's first 800 words as the query for every report. | `main_window.py:8777`; `chapter_analysis_agent.py:3804` |
| S6 | Nothing is taken out for being there already. The open chapter is in the prompt and its own pieces come back as found context; a named character can be in three blocks at once. | `main_window.py:8591`, `:8778-8868`, `:9246` |
| S7 | Strengthen and Analyze and enrich search for "type name"; the top hit is the element's own card, sent back as "encyclopedia reference". World word searches with the passage and gets the passage's own chapter back, under "WORLDBUILDING". | `strengthen_element.py:66`; `comprehensive_worldbuilding_widget.py:760`; `world_word_dialog.py:558` |
| S8 | Six screens build a whole new index each time they are opened or clicked. | `world_word_dialog.py:554`, `strengthen_element.py:64`, `passage_critique_dialog.py:46`, `rephrase_dialog.py:2429`, `comprehensive_worldbuilding_widget.py:732`, `manuscript_editor.py:5132` |
| S9 | The scoring is plain TF-IDF: no word stems ("ruling" does not find "rules"), no other names for a character, no extra weight for a match in a name. | `semantic_search.py:42-188` |
| S10 | Search is limited by manuscript, never by place in the story: a check on chapter 3 can be handed text from chapter 20. | `main_window.py:6950` |
| S11 | Which items were found for a reply, and how they scored, is kept nowhere. The chat's rating (Excellent, Good, Skip) is saved with the prompt's text but cannot be tied to an item. World, character and research replies have no rating at all. | `main_window.py:7180`; `conversation_store.py:175` |
| S12 | The base context and the found context do not pass through `privacy.redact`; only the lookup tool's results do. Whether a private value can sit in those fields was not checked. | `project_lookup.py:790` |

### Room for what goes in and what comes out

| | Finding | Where |
|---|---|---|
| B1 ✓ | The critique reports are told "under 700 words" (or 800) and given 900 tokens. 700 words is more than 900 tokens, and the part the app reads back (the next revision pass) comes last, so it is the part cut. | `chapter_analysis_agent.py:883`, `:1533`, `:1959` |
| B2 ✓ | World check's reply is JSON in 400 tokens; a cut reply fails to parse and is read as "no conflict". A silent miss. | `world_check.py:236`; `world_check_chat.py:204` |
| B3 ✓ | The drafting brief cuts each part from its start. "How the chapter before ends" keeps its beginning; the facts list keeps its oldest. | `draft_brief.py:67-83`, `:308` |
| B4 ✓ | Loose threads reads an outline of the book; over 14,000 characters the outline drops every setup and payoff line and then cuts the book's end, so late payoffs read as "never paid off". | `chapter_digest.py:251`; `readiness_checks/editor.py:188` |
| B5 ✓ | Open promises reads the first 5,000 characters of each earlier part. Promises ("next time we'll…") sit at the end. | `callbacks.py:670-680` |
| B6 ✓ | An adaptation cuts its source scene to 2,500 or 9,000 characters while told "keep every fact"; the rest is never adapted and never mentioned. | `adaptation.py:467` |
| B7 | The Rephrase window gives 800 tokens for all its options whatever the passage's length; its on-device path does not pass the guard, and its PyTorch path cuts the prompt at 2,048 tokens. | `rephrasing_agent.py:3372`, `:1563` |
| B8 | Write mode in the chat: a 2,578-word system prompt and a reply of at least 6,000 tokens. On a small model only the guard's lowering of the reply saves it. | `main_window.py:272`, `:2565` |
| B9 | The Plot assistant: a 1,594-word system prompt and about 15,000 tokens of fixed blocks; only earlier turns can be shortened. | `plot_manager.py:537-694` |
| B10 | The amount of context follows the model's *tier*, and the writer's own tier choice comes before the window check, so a small-window model set to Large is sent Large amounts. | `model_tier.py:141-149`; `draft_engine.py:976`, `beat_context.py:34`, `revise_engine.py:532` |
| B11 | Two counters: `model_room` counts tokens as characters ÷ 4; `context_budget` counts with the tokenizer or a careful estimate. | `model_room.py:60`; `context_budget.py:146` |
| B12 | `fit_numbered` shortens `[1] …` lines only; *Who knows what* sends `[scene 1]`, so a long chapter is never shortened. The emotional arc does not pass through it at all. Both helpers do nothing when the context is not known. | `context_budget.py:895`, `:930`, `:981`; `prompts_knows.py:71`; `emotion_report.py:161` |
| B13 | Whole parts sent uncut, with only the reply shrunk: the beat outline, the plan, kept passages, the critique report in Revise notes, the passage and its six versions in the Rephrase chat. | `draft_engine.py:995`; `revise_engine.py:545`; `beat_draft.py:508`; `revise_notes.py:385`; `rewrite_chat.py:18` |
| B14 | Replies sized for one case: passage critique 1,800 tokens for three or four full rewrites of any passage; the beat outline 2,400 for up to twenty beats of eleven fields; voice naming 12 tokens, which leaves a thinking model nothing. | `passage_critique.py:790`; `draft_engine.py:371`; `voice_naming.py:548` |
| B15 | Story check is fitted only on the large path; Story so far reads 24,000-character parts whatever the window. | `story_read.py:332`; `story_so_far.py:45` |
| B16 | Cross-manuscript continuity is asked about timeline and contradictions and shown the first 120 and last 150 words of each manuscript; the digests that exist are not used. | `continuity_analysis.py:301` |
| B17 | The critique's "manuscript context" is cut to 500 or 1,200 characters, which drops the characters and the position lines, built last. Promises are sent up to three times in the Plot report. | `chapter_analysis_agent.py:1214`, `:1267`, `:1903` |
| B18 | When a project summary exists, it replaces the chat's character and world blocks: the first ten characters only, whatever the message names. | `main_window.py:8878`; `project_summarizer.py:176` |

### Prompts and rules

| | Finding | Where |
|---|---|---|
| P1 | The beat prompt says "You draft fiction… Show it in scene" for every kind of writing. An article or a script gets no line about its form (the adaptation prompt has one). | `draft_prompts.py:62-70`; `adaptation.py:423` |
| P2 | "Chapter", "novel", "book", "manuscript" are written straight into most system prompts: the chat's (45 in General, 31 in Write, 26, 18), the Plot assistant's (35), proofreading, story check, the digest, scene tension, the editorial letter, world check, the submission package, beat talk. | `main_window.py:86-1418`; `plot_manager.py:33`; `proofread.py:38`; `story_read.py:58`; `chapter_digest.py:37`; `scene_tension.py:42`; `editorial_letter.py:64`; `world_check.py:221`; `submission_package.py:428`; `beat_talk.py:123` |
| P3 | Rules that contradict the task: "If the project does not say, say so" beside "prose only, no notes"; "passage only, no commentary" beside a WHY line; "write the whole passage again" for Sharpen, which asks for one sentence. | `house_rules.py:78`; `revise_engine.py:590`; `passage_work.py:352`; `draft_prompts.py:72`; `draft_engine.py:1097` |
| P4 | Rules said twice or three times: the do-not-write list; "invent nothing"; the critique's "anchor every action to a quote"; the beat's description (plan, outline, beat line); the genre. | `house_rules.py:74`, `:158`; `draft_voice.py:503`; `revise_prompts.py:28`; `draft_engine.py:995`, `:1032`; `draft_prompts.py:118` |
| P5 | Only the General chat prompt has versions by tier. Write, Outline, Plot, Chapter focus and Worldbuilding are sent whole to every model, with a 304-word actions block and a 302-word insertion block after them. | `main_window.py:2583-2660`; `prompt_bank.py:126` |
| P6 | Prompts outside the prompt bank and the house rules: beat talk, beat questions, reshape, seams, the older long-form writer (which also adds 3,448 characters of lookup instructions to every call). | `beat_talk.py:123`; `beat_questions.py:78`; `beat_reshape.py:151`; `beat_seams.py:116`; `long_form_writer_agent.py:148` |
| P7 ✓ | A code comment is sent to the model: `# Truncate if too long`, inside the promise check's prompt. | `chapter_analysis_agent.py:311` |
| P8 | Words in a prompt that are no longer true: "first 2500 words" when 1,200 or the whole chapter is sent; "first 30 seconds" beside the real figure. | `chapter_analysis_agent.py:1099`; `hook_report.py:346` |
| P9 | The Worldbuilding chat uses the General chat's model, never the one set for Worldbuilding. The flag judges (a judging task) run on the writing model. A rating records the default model's name, not the task's. | `main_window.py:2422`; `word_suggest.py:116`; `chat_widget.py:1435` |
| P10 | The flag judges' example shows "1. KEEP / 2. DROP", which a small model may copy; the overly-descriptive verdict is asked at temperature 0.7. | `flag_judge.py:93`; `overdescription.py:611` |
| P11 | Rephrase puts found world context and a thesaurus entry under the heading "Scene:". | `rephrase_dialog.py:1150`, `:1175` |
| P12 | Beat talk's first turn asks a small model for a four-step critique, a classification and a question in one JSON reply; the brief it reads was gathered for another model's tier. | `beat_talk.py:79`; `beat_draft_ui.py:807` |

**What is already right** and is the pattern to follow: the Tests-tab
prompts (`character_tests._ask`: fitted, the passage first, the format
last, quotes checked against the text); proofreading (read in pieces
sized to the model); the chapter digest, scene tension, the reader's
eye, relationships and the editorial letter (`shrink_size`); the
character interview (fitted, and filtered to what the character can
know); `model_room.carry_on` (a cut reply is carried on and said).

## The design

### One rule about size: the window decides how much, the tier decides how it is said

Today a model's tier chooses both the wording of a prompt and the
amount of context. From phase X:

- **How much** comes only from the model's context, its longest reply
  and its input limit (`context_budget.context_of`, `model_limits`),
  whatever the tier. A fixed figure in the code becomes a *ceiling*
  ("never more than this is useful"), never a promise.
- **How it is said** (a short prompt for a small model, a fuller one
  for a large one) stays with the tier, as A.6 built it.

So changing a task's model in Settings changes the amounts by itself,
and a model the app has never met works from its figures alone.

### The budget (X.3): the reply first

A new small module, `src/ai/request_budget.py`, over `context_budget`
(which stays as it is):

```
plan(llm, task, reply) -> Budget
    reply    what the task must produce: Reply(words=…) or
             Reply(tokens=…) or Reply(per_item=…, items=n), plus the
             format's own tokens
Budget.reply_tokens   what to ask for: the need, held to the model's
                      longest reply and to half its context
Budget.enough         False when the need is larger than that
Budget.rounds         how many replies the work takes when not enough
Budget.room           tokens of prompt: context − reply − thinking − a tenth
Budget.fit(parts)     context_budget.fit, with this room
```

1. **The reply is decided first**, from what the task must produce
   (the words asked for, the number of findings, the rewrites of a
   passage of this length), not from a literal. Words become tokens by
   the model's own counter (`context_budget.count` on a sample) with a
   margin.
2. **If the reply cannot fit the model**, the task does one of three
   things, chosen per task and never silently: work in rounds (a
   rewrite per request; a report per section), carry on
   (`model_room.carry_on`), or say so in a plain sentence naming
   Settings ▸ Task Routing.
3. **Then the prompt**, as ranked parts: the instructions and the
   format (never cut); the words asked about; what the app knows and
   found; the wider story; earlier turns. `context_budget.fit` does the
   shrinking, as today.
4. **Each part says which end to keep** (`Part.keep`: `"start"`,
   `"end"` or `"ends"`). The chapter before keeps its end. A list keeps
   its most relevant.
5. **One counter**: `model_room` counts with `context_budget.count`.
6. **A context that is not known** uses the careful figure for sizing,
   as `fit` does today; the guard still never refuses on a guess.

A request that fits today is sent exactly as it is today.

### The sweep (X.1): proof for any model

`tests/fits/` builds every task's request on an invented, deliberately
large project (long chapters, thirty characters, a full world, a long
chat) with a recording fake model, at contexts of 4,096, 8,192, 16,384,
32,768, 131,072 and 1,000,000 tokens and longest replies of 512, 2,048
and 8,192. For each it asserts:

- the request and the reply asked for fit the context, with the tenth
  held back;
- the instructions and the format are in what is sent, whole;
- the reply asked for is at least what the task needs, or the task
  works in rounds, or the writer is told;
- when the words asked about were not all read, the result says so;
- from 8,192 up, nothing is refused.

What fails today is written to `docs/publishing/fits_baseline.json`,
task by task. **No later piece may add to it; each fitting piece
removes its own; X.14 ends with it empty.** A new task with no entry in
the sweep fails a test, so nothing escapes it later.

The sweep also writes [task_table.md](task_table.md): every task, its
model setting, the words in its instructions, its reply, its ceilings,
and whether it uses the search.

### The search (X.2, X.4, X.6, X.7)

**A test set first.** On the invented project: about eighty questions
and passages, each with the items that should be found, across the
tasks that search (a chat question naming a character; one naming
nobody; a passage being rephrased; a world word; a beat being drafted;
a question for the reference library). `scripts/measure_retrieval.py`
gives recall at 5, the mean reciprocal rank and nDCG at 10, per task
and overall, and writes [retrieval_scores.md](retrieval_scores.md).
Today's search is measured before anything is mended. Every later
change to the search must not lower the score, and X.6 and X.7 must
raise it or stay off.

**One way in:** `src/ai/retrieval/`.

| Module | What it holds |
|---|---|
| `index.py` | One index for the open project, built once and refreshed when the project changes; the screens stop building their own |
| `query.py` | A query made for the task: the names in the message (by `canon_index`'s other names), its distinctive words, the last turn when the message is one word, a passage reduced to its names and distinctive words |
| `tasks.py` | For each task: which kinds of item, how many of each, neighbours or not, its share of the room (a floor and a ceiling), whether the reference library may be used, whether text later in the story may be read |
| `gather.py` | `find(project, task, query, room_tokens, llm, have, scope, upto) -> Found` |
| `found.py` | `Found`: the items (id, kind, name, text, rank, score, the parts of the score), the labelled text to send, and `record()`: the same without any text |
| `rank.py` (X.6) | The scoring |
| `meaning.py` (X.7) | Comparing by meaning, when the writer has chosen a model for it |
| `marks.py`, `tune.py` (X.5, X.8) | The writer's word on what was found, and what is learned from it |

`find` keeps these promises:

- **the room, not a literal:** its size is `room_tokens`, given by the
  task's budget and counted with the model's counter;
- **an item too long for what is left is trimmed** to whole sentences
  around its matching words, and the gathering goes on to the next;
- **nothing already in the prompt** (`have`: the open chapter, the
  cards the task lists itself) and **never the thing asked about as its
  own evidence**;
- **the right part of the project:** the subprojects the task may read
  (`scoped_to`, and phase J's *Reads from*), and nothing later in the
  story than `upto` for a task that must not see it;
- **private details out** (`privacy.redact`) before anything leaves;
- **labelled by what it is** ("FROM YOUR WORLD", "FROM EARLIER
  CHAPTERS", "REFERENCE, not your story"), never under another block's
  heading.

**Scoring with no model (X.6):** BM25 over two fields (an item's name
counted three times its text); word stems (NLTK's Snowball stemmer, an
existing requirement, which needs no download); a character's other
names; a bonus for an exact name; a prior by kind of item for each
task; nearness in the story for chapter text; and a pass for variety so
five pieces of one chapter do not fill the list (maximal marginal
relevance, λ 0.7). The reference library's query is built as "any of
these words", each quoted, ordered by its own BM25.

**By meaning (X.7), the writer's choice:** off until the writer picks a
model for it in Settings (rule 2). A model on this computer or on the
writer's own server only. Vectors are kept in the app's own data
folder, by the text's hash and the model's name, never in a project.
Combined with the word score by reciprocal rank fusion (k 60).

**Getting and choosing that model (X.7b, asked for 15 Dec):** an
embedding model is installed and chosen as a local model is: a card on
Settings ▸ Models, **Add a model…**, the Local Models Hub, and the
**Search by meaning** row in Task Routing, always shown and Off until
chosen. It is never offered for writing. Only a model the app's loader
runs right is offered (`embedding_models.can_run`); a model that was
not measured on the test set says so.

**Whatever the gates decide,** X.6 computes and records the parts of
each item's score, so X.5's record and X.8's learning work on
whichever order is in use.

**The gates:** X.6 and X.7 are switched on only if the test set's nDCG
at 10 rises by at least 0.03 overall and falls for no task by more
than 0.02. Otherwise the piece records the figures and leaves today's
scoring on.

### The writer's word, and tuning from it (X.5, X.8)

**What is kept (X.5).** With the tick **Tune what the app finds from my
use** on (off until ticked; beside phase T's ticks if they are built,
else beside the data-collection ticks; with *Delete what was
learned…*), each reply that used the search keeps `Found.record()` in
the app's own data folder: the task, the model's tier, each item's
kind, rank and the numbers behind its score. **No text, no names.**

**What the writer can say,** in the chat's existing Preview, whose list
of what the last reply was given becomes rows:

- beside each found item, two small text links: **Useful** and **Not
  for this**;
- one line under them: **Something missing? Find it…**, which opens a
  field there to search the project's index; the item picked is
  recorded as one that should have been found.

These links are never a question: they are there when the writer opens
the Preview, and nothing prompts for them. Where the app does ask
about a reply, it asks seldom and mostly in bulk, through phase T's
one gate and its **Look over replies** box (T.1b, T.1c).

Quieter signals are recorded as weak ones (a fifth of the weight):
the reply names the item; the model had to search for something itself;
the writer searched straight after the reply; phase T's chat question
was answered *Good* or *Off the point*.

**Three levels of tuning (X.8), each off until it has earned its
place:**

1. **At once, in this project.** *Not for this* keeps that item out of
   that task in this project; *Something missing* puts the picked item
   first whenever the same names come up. Both are listed in the Preview, each
   with **Put back**. Kept beside the project in
   `<project>.found.json`, written only when the writer marks
   something (rule 11).
2. **Learned, for every project.** A Bayesian linear model, the same
   one phase T builds (`LinearPosterior`, T.2b), on the numbers behind
   each item's score, with **today's order as the reference**: with no
   marks the order is exactly today's, and an item moves only by the
   part of its learned gain that is surer than one spread
   (`sign(m) · max(0, |m| − κ·s)`).
3. **How much is found, per task.** The task's share of the room and
   whether neighbours are followed, moved one step at a time within
   half to twice today's, from the rates of *Not for this* (narrower)
   and *Something missing* (wider).

Levels 2 and 3 run **in shadow first** (what they would have done is
recorded, nothing changes), are checked offline on held-out marks and
on the test set (which must not fall by more than 0.01), and are turned on by the
writer's word in Settings: **What the app finds: As built · Tuned from
my use**. They go back to shadow by themselves if *Not for this* rises
above the untuned rate.

### The prompts and rules (X.12, X.13)

One standard, taken from the prompts that already work:

1. the role and the task in two or three sentences, for this kind of
   writing (`project_kind.say`, never "chapter" or "novel" written in);
2. the rules that belong to this task only, each once; the house rules
   added once, by `house_rules.with_rules`;
3. the material, each block under a heading that says what it is;
4. the words asked about;
5. the format, once, last, with a short example that cannot be copied
   as an answer;
6. a short and a full version by tier where the full one is over about
   300 words (`prompt_bank`).

A prompt's wording is changed only with its measure run before and
after (`scripts/measure_*.py`, `score_*.py`), on invented text, one
request at a time, and kept only when no score falls. Replies are
sampled, so the "before" is run three times and the widest gap
between those runs is the measure's noise: only a move beyond it
counts as a fall or a rise. Where a task has
no measure, the piece builds a small one first.

### A personality and a voice (X.13b)

Asked on 11 December: "we should also help ensure that the prompts help
generate the appropriate personaltiy/voice/etc."

A model sounds like a character mostly because of what the prompt
shows it, so the prompt is mended first and measured:

- **a measure with no model** (`voice_fit`): is this answer nearer the
  character's own speech profile than anyone else's in the cast, by how
  much, and how much of it is copied from the examples; for the
  writer's voice, `draft_voice.measure`. A fit inside the voice's own
  spread counts as full marks and nearer earns nothing, so parody is
  never rewarded. Checked on invented characters before it is trusted
  (four in five, decision 3);
- **one voice block** for every prompt that asks for a character's
  voice: who they are and how each trait shows in speech; how they
  sound, as instructions; their own lines chosen for this request and
  never from later in the story than the point asked about.

What the reading found in these prompts is in the X.13b brief (V1 to
V6); the first is a leak: the interview shows a character lines from
after the point they are asked to speak from.

Phase T's T.6 then uses the same measure as part of the goal for
tuning a model's settings by the voice asked for.

## Rules every X piece follows

X1. **A project's files do not change** (rule 11). The only new file
    beside a project is `<project>.found.json`, written when the writer
    marks something.
X2. **Nothing is removed** (rule 11). An old way of gathering stays
    reachable behind a constant until X.14, for comparison.
X3. **Measured before and after:** the sweep for size, the test set for
    the search, a task's own measure for its wording. "No worse" is the
    least a change must show.
X4. **Invented text only** in every run and test. One request at a
    time. Never alongside the tests.
X5. **The window decides how much; the tier decides how it is said.**
X6. **The reply first;** never a reply cut without the writer being
    told; never a cut reply read as an answer.
X7. **The instructions and the format are never cut;** the format is
    stated once, last.
X8. **Nothing is sent twice,** and nothing as evidence for itself.
X9. **Private details never reach a model, a log or an export.** The
    app's logs hold no text.
X10. **Files over 3,000 lines get call lines only** (rule 14):
     `main_window.py`, `manuscript_editor.py`,
     `chapter_analysis_agent.py`, `rephrasing_agent.py`,
     `settings_dialog.py`, `plot/plot_manager.py`. New code goes
     in new, small modules.
X11. **Words follow the kind of writing.**
X12. **Feedback is off until ticked; tuning starts in shadow and is
     turned on by the writer.** With no marks the search is exactly the
     untuned one.

## Where it meets the other phases

- **Phase J** (subprojects): `find`'s `scope` is the open subproject
  and what it *Reads from*. If J.10 is built after X.4, J.10 gathers
  through `retrieval.find`; if before, X.4 moves its gathering there.
- **Phase T** (settings tuned as it writes): X.8 uses T.2b's
  `LinearPosterior`. If T.2b is not built when X.8 starts, X.8 builds
  `posterior.py` as the T.2b brief specifies it and says so in T.2b's
  *What has changed*. T.1b's chat question feeds X.5 as a weak signal.

## The pieces

| | Piece (in build order) | Size | Runs a model? |
|---|---|---|---|
| X.1 | The sweep: every task's request, at every size of model | M | No |
| X.2 | The search's test set, and its plain faults mended | M | No |
| X.3 | One budget for every request: the reply first | M | No |
| X.4 | One way in to the search | M | No |
| X.5 | The writer's word on what was found | M | No |
| X.6 | Better finding with no model | M | No |
| X.7 | Finding by meaning, the writer's choice | M | A small embedding model, on this computer or the box |
| X.7b | An embedding model: added, downloaded and chosen, as a local model is (asked for 15 Dec) | M | A small embedding model, on this computer |
| X.8 | The search tuned from the writer's word | M | No |
| X.9 | Drafting and revising, fitted | M | No |
| X.10 | Critique and checks, fitted | M | No |
| X.11 | The chat, the plot, the world and the characters, fitted | M | No |
| X.12 | Prompts and rules: drafting and revising | M | The box or Gemma 4, the tasks' own measures |
| X.13 | Prompts and rules: critique, checks and the chat | M | The box or Gemma 4, the tasks' own measures |
| X.13b | Prompts that carry a personality and a voice | M | The box or Gemma 4, on invented characters |
| X.14 | The phase's sweep | S | No |

X.1 to X.4 come first. After them X.5 to X.8 (the search) and X.9 to
X.11 (the fitting) do not depend on each other and may be interleaved;
the order above puts the search first because its feedback takes time
to gather. X.7 may be left out (question X (b)). X.12 and X.13 come after
the fitting of their area.

## The findings, after the phase (X.14, 14 December)

Each finding of the three tables above, gone through after X.1 to X.13b.
"Mended" names the piece; "partly" and "not" say why. Checked against the
code and the pieces' Outcomes on 14 Dec; the sweep and the search's test
set prove the sizes and the finding.

| | | By | What is left |
|---|---|---|---|
| S1 | Mended | X.2 | |
| S2 | Mended | X.2 | |
| S3 | Mended | X.2, X.4 | |
| S4 | Mended | X.2, X.11 | |
| S5 | Mended | X.4 | The critique's query is still the chapter's first 800 words, used to find that chapter and reduced to its names and distinctive words |
| S6 | Partly | X.4 | The open chapter and the thing asked about are never found again; a card the chat's CHARACTERS block already holds can still come back as found context |
| S7 | Mended | X.4, X.6 | |
| S8 | Mended | X.4 | The six screens' own indexes stay behind `retrieval.OLD_WAY`, for comparison only |
| S9 | Mended | X.6 | |
| S10 | Mended | X.4 | The chat may still read the whole story, as it is asked to |
| S11 | Partly | X.5 | What was found for a chat reply is recorded and can be marked; World, character and research replies still have no rating |
| S12 | Mended | X.4, X.14 | X.14 planted private values in a true story: a person's notes reached the Analyze character check (left out now) and the search (a line break hid them from the redaction; mended in `privacy.redact`) |
| B1 | Mended | X.3 | |
| B2 | Mended | X.3 | |
| B3 | Mended | X.3 | |
| B4 | Mended | X.10 | |
| B5 | Mended | X.10 | Each earlier part whole or by its ends, not by its outline (the answer quotes the part's words) |
| B6 | Mended | X.9 | |
| B7 | Partly | X.9 | The Rephrase window on a 4,096-token model is still refused, with a plain sentence: its prompt is one f-string in a file over 3,000 lines (X.12 (e)) |
| B8 | Mended | X.11, X.13 | |
| B9 | Mended | X.11, X.13 | |
| B10 | Mended | X.9, X.11 | The tier still says how much is wanted; the window now holds it (the request is fitted, and a Large model on a small window is given the shorter wording) |
| B11 | Mended | X.3 | |
| B12 | Mended | X.3, X.10 | |
| B13 | Mended | X.9 | |
| B14 | Mended | X.9, X.10 | |
| B15 | Mended | X.10 | |
| B16 | Mended | X.10 | |
| B17 | Mended | X.10 | |
| B18 | Mended | X.11 | |
| P1 | Mended | X.12 | |
| P2 | Partly | X.12, X.13 | Sent for a Podcast, 73 of 118 tasks still say a Novel's word somewhere in their own lines, mostly the Critique, Analyze and Tests tabs' "fiction editor" and the app's own labels ("Position: chapter 7 of 30"); listed task by task in [task_table.md](task_table.md) |
| P3 | Mended | X.12 | |
| P4 | Mended | X.12, X.13 | The genre is said once in each prompt already, so it was left |
| P5 | Mended | X.13 | |
| P6 | Mended | X.12 | |
| P7 | Mended | X.13 | |
| P8 | Mended | X.13 | |
| P9 | Partly | X.5, X.13 | The Worldbuilding chat and the rating follow the task's model; the flag judges stay on the Writing model (question X (g)) |
| P10 | Partly | X.13 | The verdict is asked at 0.3; the judges' new answer line was measured and put back (X.13 (a)) |
| P11 | Mended | X.12 | |
| P12 | Mended | X.9, X.12 | |

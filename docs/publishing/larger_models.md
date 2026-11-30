# The server and larger models

Written 29 November 2026, for the writer's request of that day. It is a
plan; nothing in it is built. The pieces are L.1 to L.6
([pieces/](pieces/)), with 8.1b, 8.3, P.7 and C.10, which were already
waiting for the server.

## What the writer asked

> i need to turn on the box but i set up a fast API available at a local
> port on a local intranet that can handle prompts and produce responses.
> lets embellish the remote server component and make sure it can be used
> for any task we tell it to be used for. the model is a 120b parameter
> Qwen-3.8 flash next model. is there anything that can be done ot
> leverage this and more powerful frontier models online as well without
> compromising features using smaller models like gemma 4 locally?

Three things are asked:

1. the server can be used for **any** task it is told to be used for;
2. the server part of the app is made fuller;
3. the 120B model and the online models are put to better use, and a
   small model on this computer (Gemma 4) loses nothing.

## What exists today

- **A task can have its own server** (V.6, built 28 Nov, never tried on a
  real server). Settings ▸ 🎯 Per-Task Models ▸ any task's list ▸ **A
  server…**: Address, Model name, Key, Test. Stored as
  `server:<address>|<model>` in that task's setting.
- **When the server doesn't answer**, the task's next model stands in,
  the writer is told once in the status bar, and the server is not tried
  again for five minutes (`src/ai/task_server.py`).
- **The app talks to a server in one shape only:** `GET /v1/models` and
  `POST /v1/chat/completions` (the shape llama.cpp, vLLM, Ollama and LM
  Studio all serve). See *The box* below.
- **Eight tasks** can each be given a model: Writing & rephrasing,
  Adaptation drafts, Plot / outline generation, Worldbuilding, Character
  generation, Critique & analysis, Voice profiling, General chat / lookup.

## What was found (the audit of 29 November)

Every place in `src/` that chooses a text model was read. The server does
**not** reach every task today.

**Reached by a task's server (works as intended):** the Critique and all
its reports, the book check, the editorial letter, title variants,
callbacks, the Improve window, the Companion, Next fixes, word
suggestions, the packages, Adapt into ▸ Draft it, voice names and
profiles, the Tests tab and the interview, Plot's assistant, adding to
canon.

**Not reached: these ignore the task's setting** unless it is a model
trained in the Training Studio, and use only the default model:

| What | Where | Task it should follow |
|---|---|---|
| The AI Assistant's chat (every mode) | `main_window.py` `ChatWorker` | Writing, Plot or General, by mode (it already picks the task, then ignores it) |
| Long-form writing and "insert here" in the Assistant | `main_window.py` | Writing & rephrasing |
| The project's summary; shortening a long chat | `main_window.py` | General |
| The Rephrase window's own agent, and its speaker detection | `rephrase_dialog.py` | Writing & rephrasing |
| A character's Personality assessment and Strengthen profile | `characters_widget.py` | Character generation |
| Worldbuilding's Strengthen and its field suggestions | `strengthen_element.py`, `field_synthesizer.py` | Worldbuilding |
| The world-word window | `world_word_dialog.py` | Worldbuilding |
| The chapter planner's and feedback's own client | `manuscript_editor.py` | Plot |
| Export ▸ summary | `export_summary_dialog.py` | General |
| Video Studio's text work (actions, scene rewrites) | `main_window.py`, `video_studio/` | General |

**Wrong for a server even where it is reached:**

- **Prompt size is chosen by where the model runs, not by the model.**
  `is_local_llm` is true only for a model on this computer, so every
  server gets the full-size prompts (proofreading in 1,200-word pieces,
  not 350; a 24,000-character outline for the letter, not 9,000) whatever
  it runs. Right for a 120B model, wrong for a small one behind a server.
  The book check's time estimate says the opposite of what happens.
- **One time limit for everything: 15 minutes.** A short question (a
  voice group's name, 80 words) waits 15 minutes on a stalled server
  before the stand-in is used.
- **Nothing reads the server's context size or speed.**
- **"Carry on if cut off"** is not done on the server, only on the
  stand-in.
- **Suggestions keep the model they first built** until the app restarts,
  so a changed server address or key is not picked up there.
- **The notice can name the wrong task** (General's server, named as
  Writing & rephrasing's).
- **With no Critique or Plot model set, the book check has no model**,
  though a default model exists; the Critique falls back to the default.
- **Three tasks carry too much.** The book check, proofreading and the
  editorial letter can only follow Critique & analysis; the Companion,
  suggestions and the packages can only follow Writing & rephrasing. So
  "the book check on the server, the Improve window on Gemma 4" cannot be
  said in Settings today.
- **Possibly broken already:** the chapter planner's cloud path reads
  `_llm_client._provider` and calls `.generate(…)`, and neither exists on
  the client (`manuscript_editor.py` near lines 967 and 1007). Not run;
  L.1 checks it first.

## The rules for more than one size of model (L1 to L9)

These sit beside the README's rules and the Tests tab's T1 to T11.

- **L1. One feature, one card, three prompt sizes.** Compact, standard,
  large. A larger model is given more of the text and more of what the
  app knows, and may fill extra lines; the card, the parser and the
  buttons are the same. A line a small model can't fill is left out,
  never guessed. This is what keeps Gemma 4 whole: nothing is built that
  only a large model can show.
- **L2. The size comes from the model, not the place.** A profile per
  model (its size in billions of parameters where the name gives it, its
  context size where the server reports it, the writer's own choice over
  both) picks the prompt size. A small model behind a server gets compact
  prompts; a 120B model gets large ones once 8.3 has written and measured
  them.
- **L3. Every model call names a task, and every task can use any
  model.** No feature builds its own client. A test fails when one does.
- **L4. The result says who made it.** Every card and report heads with
  the model's name. When a stand-in answered for the server, the card
  says so ("Gemma 4, standing in for the server").
- **L5. Read once, used by all.** A reading is stored with its model, its
  date and the fingerprint of the words read (C.1's store). Until the
  words change, every tier shows it: with the box off, with no model at
  all. A smaller model's reading never replaces a larger model's; both
  are kept and the larger is shown first.
- **L6. Nothing goes online by itself.** Text goes to an online model
  only when the writer chose that model for that task. A whole-book run
  on an online model says how much it will send and asks once. A project
  can be kept on the writer's own machines.
- **L7. Scores are per model** (M.2). Two models agreeing is shown as
  "two models say"; it is not the writer's answer and does not count
  toward four in five.
- **L8. One at a time, and the writer first.** One request at a time to a
  server (a 120B model answers one question well and two badly); one
  on-device model at a time (M.1); a thing the writer is waiting for goes
  ahead of a job.

- **L9. Every request fits the model it goes to, and says what it left
  out.** The app counts a request against the model's context before
  sending it, keeps what matters most, shortens the rest in a set
  order, and tells the writer when the words asked about were not all
  read. Nothing is shortened on disk or on screen: only what is sent.

## Fitting a request to its model

The writer, 29 November 2026: "please make sure the requests that will
be sent appropriately manage context (same for the local models).
compacting and other things are probably required." Piece
[L.7](pieces/137-L.7-every-request-fits-its-model.md).

**Today** nothing counts a request against its model. About 80 places
cut text at a fixed number of characters; three chats each shorten
their history by their own fixed size; the writer is not told what was
left out. A request too long for a small model is cut by the model's
server unseen, or fails.

**The plan, the same for the box, an online model and a model on this
computer:**

1. **A budget.** The model's context size (from Test for a server; from
   the loaded model on this computer; from a short table for an online
   model), less the reply asked for, less room for thinking when it is
   on, less a tenth held back.
2. **Parts in order of importance.** The instructions; the words asked
   about; what the app knows that bears on them (cards, facts, notes);
   the wider story (earlier chapters' outlines); earlier turns of a
   chat. When a request does not fit, it shrinks from the last of
   these upward.
3. **Each part shrinks in its own way.** A chat's oldest turns become a
   summary; facts and notes are kept by how much they bear on the
   passage; an earlier chapter gives its outline in place of its text;
   words that alone do not fit are read in pieces and the answers
   joined.
4. **Compacting a chat** is done one way for every chat: the oldest
   turns summarised by the chat's own model, the last turns kept word
   for word, the whole chat still on screen and on disk.
5. **The reply has room,** and an answer cut off is carried on, not
   started again.
6. **The writer is told** when the words asked about were read in
   pieces or in part, and can open "what was sent ▸".
7. **A server that says "too long"** gets one shrunk request more, and
   the app corrects what it believes that model's context to be.
8. **What does not change goes first** in a prompt, so the box reads
   less the second time where it keeps its earlier reading.

**For the small model this is a gain, not a cost:** today Gemma 4 is
protected only by fixed cuts made for no model in particular. With a
budget it is sent as much as it can hold, the best-ranked parts first,
and with L.5 an earlier chapter arrives as a large model's outline in
place of nothing.

## How the large models are put to use without costing the small one

1. **The right model for the shape of the work.** Offered in Settings as
   a suggestion the writer can apply or ignore (rule 2: the choice is
   theirs):

   | Work | Suggested | Why |
   |---|---|---|
   | Words as you type: suggestions, the Companion, Rephrase | Gemma 4, on this computer | Answers in seconds; works with the box off |
   | The Tests tab on a passage | Cydonia on this computer, or the server | The writer's choice per test (Change…) |
   | A chapter read: Critique reports, the Improve window's critique | the server | Reads the whole chapter, not a cut |
   | The whole book: the book check, proofreading, the letter, relationships | the server, as a job overnight | Hours of reading; nothing leaves the house |
   | Plot, Worldbuilding, Voice profiling, General | the server | Not waited on |
   | One hard question, now and then: the editorial letter, the submission package, a second reading | an online model, when chosen | The strongest reader; the writer decides each time (L6) |

2. **The server reads; the small model answers** (L.5). The server's
   overnight read of the book leaves behind each chapter's facts,
   outline, tension and who knows what. The next day Gemma 4's compact
   prompt is given those in place of a cut-down chapter, so a small model
   answers from a large model's reading. With no model at all the same
   readings still show.
3. **A second reading** (L.4). Any model's card gets **Ask another model
   ▾**: the same question to the server or an online model, shown beside
   the first, the differences marked. The writer's Right · Not right then
   scores both, which is also how the writer finds out whether the small
   model is good enough for that test.
4. **Larger prompts where they are measured to help** (8.3). The whole
   chapter in place of 1,500 words; every earlier fact; whole character
   pages. Written and measured on the real server, test by test, against
   Gemma 4 and, if the writer agrees, one online model on the benchmark
   samples (not the writer's book).
5. **The box being off is ordinary.** Stored readings stay; the stand-in
   is said; a job waits and carries on when the box answers (decision
   17).

## The box

**What the writer said, 29 November 2026** (the box was off, so none of
this has been tried from the app):

- The box is at `10.0.0.50` on the home network. It was built with
  FastAPI.
- **Its own route, the standard one:** port 8000, `POST /tasks`, with
  the prompt and a model name. The sample:
  `curl -X POST "http://10.0.0.50:8000/tasks?prompt=Say%20hello&model=fast"`.
  "Sending the data JSON encoded is preferable."
- **A second route, used for testing, "NOT the standard":** port 4000,
  `POST /v1/chat/completions` with `Authorization: Bearer <key>`, a body
  of `model`, `messages` (system and user), `max_tokens`, and
  `"chat_template_kwargs": {"enable_thinking": false}`. The sample asked
  the model named `critic` for 2,500 words with `max_tokens` 6,000.
- **Model names are roles, not sizes:** `fast` and `critic` so far.
- **Added the same day:** "tasks sends back the task id. there is also a
  completions route which can accept requests. In both case, please ask
  for the bearer auth key." So `/tasks` takes the question and gives a
  task number at once, the answer being fetched later; the completions
  route gives the answer in its reply; and **both want a key**, which
  the app must ask the writer for. No key is written in this plan or in
  any brief.
- **The answer is fetched with** `GET /tasks/<job_id>`: the sample,
  `curl http://10.0.0.50:8000/tasks/<job_id>`.
- **Later the same day:** "i would only drop a task once it is known as
  a failure or success or after a timeout appropriate for the response.
  I like completions quite a bit ... can turn off thinking to avoid
  using a lot of time, and can do other things. the box uses webui, fast
  api, and lama.cpp. Note that models are specified so setting up the
  model is probably its own config screen including the name, whether we
  can turn off thinking dynamically, a default timeout, number of
  retries, backoffs, and timeout increases when appropriate. long form
  prompts may take a while. we are achieving write speeds of 30
  tokens/second right now. not sure about read speeds."

**What that settles:**

- **Completions is the route the app uses first** for this box. `/tasks`
  stays available for the overnight job (asked in section 3).
- **A task on the box is dropped only when it has succeeded, has failed,
  or has passed its time limit.** Cancel in the app stops the app
  waiting; it does not drop the task.
- **Each model on a server has its own setup** (below).
- **The writer's figure, not yet measured by the app:** about 30 tokens a
  second written. At that speed the 6,000-token sample is up to 200
  seconds of writing, before the time the model takes to read the
  prompt, which is not known. Test measures both (L.2).
- The sample request holds `max_tokens` and the thinking switch; it has
  no time-limit field. The time limit is the app's own: how long it
  waits before giving up. If the box's server takes a limit of its own,
  Test will find it in `/openapi.json`; none is assumed.

## A model's setup on a server

The writer asked for this as "probably its own config screen". The plan
puts it **inside the A server… box**, which already holds the address,
the model's name, the key and Test, so no new top-level screen is added
(rule 13); the box grows a list. Asked in section 3.

- **Models on this server:** one row per name (`fast`, `critic`), filled
  by Test where the server lists them, or typed. **＋ Add a model**,
  Remove (asks first).
- **Per model**, each with a value Test or a default fills, so the
  writer need not touch any of it:

  | Setting | Starts as | What it does |
  |---|---|---|
  | Name | as the server lists it | sent as `model` |
  | Thinking can be turned off | found by Test (asks once with it off; ticked if the server accepts) | when ticked, a short question is asked with thinking off; a long read keeps it on unless **Always off** is chosen |
  | Prompt size | Automatic (L.3) | Compact · Standard · Large |
  | Time limit | Automatic: from the size of the question and the measured speed, never under 2 minutes | or a fixed number of minutes |
  | Tries | 3 (the first and two more) | how many times a question is asked before the stand-in answers |
  | Wait between tries | 5 seconds, then 30 | the backoff |
  | Longer each try | half as long again | the time limit grows on a try that follows a time-out, and only then |
  | Speed | from Test: tokens a second written and read | shown, not typed; feeds the time limit and every estimate |

- **What is tried again and what is not.** Tried again: a time-out, a
  dropped connection, a busy server (429, 503). Not tried again: a
  refused key (the app asks for the key), a question the server calls
  wrong (400), an answer cut off by its word limit (carried on, not
  re-asked).
- **The time limit for a long piece.** Automatic allows the words asked
  for at the measured writing speed, plus the prompt at the measured
  reading speed, doubled; the 15-minute ceiling of today is lifted for a
  model whose own arithmetic needs longer (6,000 tokens at 30 a second
  is 200 seconds; doubled, with reading, about 8 minutes).
- **Where it is kept:** per address and model name in the app's settings
  file (`task_server_profiles`, L.2), never in a project. An older app
  ignores it. A model with no setup behaves as today.

**What follows for the plan:**

- **The app speaks only the second shape today** (`/v1/models`,
  `/v1/chat/completions`), and the writer's standard is the first. So
  L.2 teaches the app the box's own route, and keeps the other: the
  writer chooses nothing; Test finds which the address serves.
- **How Test finds it.** A FastAPI server describes itself at
  `/openapi.json` unless that was turned off. Test reads it: a `/tasks`
  route there gives the names of its fields (prompt, model, and
  whatever else it takes) and whether it wants them in the address or
  as JSON. JSON is used when the route accepts it.
- **The key is asked for, never guessed or left out.** Both routes
  want `Authorization: Bearer <key>`. The A server… box already has a
  Key field; L.2 makes the app ask for it at the right moments: Test
  with no key on a server that refuses says "This server wants a key"
  and puts the cursor in Key; a task whose server refuses the key in
  use (a 401 or 403) opens the same box once, with "The server at
  10.0.0.50 wants a key", and until one is given the stand-in answers
  and says so. A refused key is not "the server is off": it is not
  retried every five minutes. The key is kept as the other keys are
  (in the system keychain since K.1, round 79, once Settings has moved them), sent only to its
  own address, and never shown in a notice, a log or a stored reading.
- **Two routes, two kinds of work.** The completions route answers in
  one reply: right for a thing the writer is waiting for. `/tasks`
  hands back a number and works on: right for the long reads, because
  the box keeps working with the app closed and the answer can be
  fetched after a restart. So the address a task is given decides how
  it is asked. The writer prefers completions, so the suggestion is
  `10.0.0.50:4000` for every task, and `10.0.0.50:8000` only for
  **Book check & long reads** (L.1) if the overnight job should carry
  on with the app closed. The writer's choice, as every model is.
- **Thinking off for short questions.** The model can be told not to
  think first (`enable_thinking: false`). L.2 sends that with a
  question whose answer is a line or a short list, and leaves thinking
  on for a long read, when the model's setup says it can be turned off. 8.3 measures whether
  that is the right way round.
- **A role name tells the app nothing about size.** `critic` has no
  "120b" in it, so L.3's Automatic cannot read the size from the name.
  The A server… box's **Prompt size** is set by the writer for this
  server (Large for the 120B model), or comes from the context size if
  the box reports one.
- **Which name for which task** is the writer's choice in A server…
  (Model name lists what the box offers): `fast` suits words as you
  type, `critic` the Critique and the long reads. Suggested, not set.

**Not known until the box is on** (L.2's first step; never assumed):

- what `GET /tasks/<job_id>` says while a task is waiting, running,
  done or failed (the names of its fields, and where the answer's text
  is), and whether a task can be dropped; `/openapi.json` and one real
  reply will say;
- whether `/tasks` takes a system prompt, a conversation, a word limit
  and a temperature, or the prompt only. If the prompt only, the app
  joins the system prompt and the question into one prompt and says so
  in Test's result;
- every model name the box offers, and which model each is;
- the context size, the speed, and whether two questions can be asked
  at once.

**Address:** on the home network only (`10.0.0.50` is a private
address, so L.6 counts it as the writer's own machine). The app sends a
key only if one is entered, and never sends another server's key.

## The pieces

**Can be built now, with a fake server** (as V.6 was):

- [L.1](pieces/131-L.1-any-task-on-any-model.md) Any task on any model:
  the ten gaps closed, one way to get a task's model, **Use this server
  for…** several tasks at once, a task for the book's long reads.
- [L.2](pieces/132-L.2-the-server-as-a-connection.md) The server as a
  connection: the box's own `/tasks` route; Test says what the box can
  do; time limits by the size of
  the question; one request at a time; carry on if cut off.
- [L.3](pieces/133-L.3-prompt-size-by-the-model.md) Prompt size by the
  model: the profile; compact · standard · large in one place.
- [L.4](pieces/134-L.4-a-second-reading.md) A second reading: Ask another
  model ▾.
- [L.7](pieces/137-L.7-every-request-fits-its-model.md) Every request
  fits its model: a budget per model, parts shrunk in a set order, one
  way to compact a chat, the writer told what was read.
- [L.6](pieces/136-L.6-before-anything-goes-online.md) Before anything
  goes online: the size of a whole-book run said first; a project kept on
  the writer's own machines.

**When the box is on:**

- The try of V.6 and L.1 to L.3 against it (the writer's, checklist
  section 1).
- [8.1b](pieces/64-8.1b-job-queue-build.md) the job queue, then
  [8.3](pieces/66-8.3-server-prompts.md) the large prompts, measured.
- [L.5](pieces/135-L.5-read-once-used-by-all.md) Read once, used by all
  (after 8.1b).
- [P.7](pieces/37-P.7-reader-s-eye-for-the-whole-book.md) and
  [C.10](pieces/122-C.10-relationships-across-the-book.md).

## Ideas not taken up

- **Teaching Gemma 4 from the large model's answers** (a trained model
  from the Training Studio, made from the server's readings). It could
  lift the small model on the writer's own book, but it is days of work
  to measure honestly, and an online model's terms may not allow its
  answers to train another model. Left until L.4's scores show where the
  small model falls short.
- **Waking the box from the app** (wake-on-LAN). Needs the box's hardware
  address stored and the box set up to allow it. Asked in section 3.
- **Sending one question to two models every time.** Doubles every wait
  for a gain L.4 gives on request.
- **Streaming the answer as it is written.** No screen shows partial
  answers today; a time limit by size (L.2) solves the stalled-server
  case without it.

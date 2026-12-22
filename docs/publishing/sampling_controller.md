# The sampling controller (phase T): the design

Written 10 and 11 December 2026 at the writer's request. No app code was changed
in writing it. Three small invented requests were sent to the box, one at
a time, to learn what it reports (*What the box reports*). The nine
phase T briefs (`pieces/246-…` to `pieces/252-…`, `268-…` and `269-…`) build to this file; a
session reads it whole before its piece.

## What the writer asked for

> "we are planning ways to improve the output from our chats as there will
> not initially be enough data to fine tune on. … I am building a
> reinforcement learning controller that dynamically tunes inference
> parameters (temperature, top_p, min_p, repetition_penalty) for a Qwen
> model during generation. Treat the Qwen inference engine as the
> environment and token/turn telemetry (logprob entropy, n-gram
> repetition, generation length, latency, and task verifier feedback) as
> the observation gauges. Design the Gymnasium environment wrapper,
> state/action spaces, reward shaping to prevent mode collapse or
> oscillation, and an offline-to-online training pipeline."

## What is there already

- **The four settings can already be sent.** `LLMClient.sampling` (A.40)
  carries `top_p`, `min_p` and `top_k` to MLX's sampler and, as extra
  fields, to the writer's server (`model_server.chat_data(…, extra=…)`).
  `repetition_penalty` is not sent anywhere yet.
- **Fixed settings were measured once.** A.40's way "sampling"
  (temperatures 0.9, 1.0, 1.05, `top_p` 0.95, `min_p` 0.05) did not win on
  either tier, so every task still runs at its own fixed temperature
  (`src/ai/draft_way.py`, `CHOSEN` is empty). **A controller has to beat
  that**, and this design does not assume it will: each stage has a gate,
  and the first gate (T.3) is a cheap place to stop.
- **Verifiers exist.** `rewrite_quality.check_rewrite` (invented facts,
  copied context, person and tense, names, retelling), `twin_problems`
  and `same_openings` (versions too alike), stock and barred phrases, the
  voice fit (`writer_voice`), the draft's checks (`draft_checks`), the
  private-terms guard, and whether a reply finished or was cut
  (`model_server.finish_reason`).
- **The writer's answers are already counted:** a version chosen, put
  back, rewritten or marked Not right (`log_rated_rewrite`, M.2's
  outcomes), when data collection is on.
- **Per-model setup is already kept** per server and model
  (`server_profiles`: thinking, prompt size, speed).

## What the box reports (read 10 Dec, `fast`, thinking off)

| Asked | Answer | What it means here |
|---|---|---|
| `logprobs: true` | Each written token comes back with its own log-probability. | A surprisal gauge is available on every reply. |
| `top_logprobs: 5` | Refused unless `max_tokens` is 1: "top_logprobs covers the first generated token only". | **The full distribution is not available over a reply, so true entropy is not.** The gauge is the mean surprisal of the written tokens (−log p), whose average estimates the entropy of the distribution it is reported for. |
| `min_p`, `repetition_penalty` | Accepted without an error. | Not yet known whether they act or are dropped on the way (LiteLLM can drop fields). T.1 proves it. |
| `timings` | Returned with every reply: `prompt_ms`, `predicted_ms`, `predicted_per_second`, `cache_n`, speculation counts. | Latency gauges cost nothing extra. |
| A reply begun as an assistant message | **Not carried on:** the model began the sentence again. The prompt cache was used (`cache_n` 48 of 58). | **On the box today a setting cannot change part-way through a reply.** There the controller acts once a reply until a route that carries on is found or added (T.1 looks; question T (a)). |
| Speed | 63 and 100 tokens a second on two short replies. | A 250-token beat is about 4 s; 6,000 of them about 7 hours. |

On this computer (MLX, `mlx_lm` 0.31.3) everything is in-process:
`make_sampler(temp, top_p, min_p, …)`, `make_logits_processors(
repetition_penalty, …)`, the logits at every token (so true entropy), and
a new sampler can be used from any token on.

## Chat first (the writer, 11 Dec)

"chat output is the priority of this feature." So:

- **The chat's prose reply is the first task family** everywhere: the
  first logged (T.1), the first explored and learned (T.3, on `fast`
  and then `critic`), the first in shadow and the first on (T.5). The
  other families (a beat, a rephrasing, a revision) follow with the
  same code and are not needed for the chat to be tuned.
- **A chat reply is one decision** on the box, which is where the chat
  runs for the Qwen model; the per-reply policy is therefore the one
  that matters most, and T.4 (settings moved within a reply) is a
  later gain, on this computer first.
- **The rules say little about a chat reply** (no plan to keep to, no
  passage to stay faithful to), so its reward leans on the writer:
  the feedback questions below, and what they do with the reply.

## The writer's two switches

Both are ticks beside the data-collection ticks the app already has,
both off until ticked (T.1b):

- **Tune the model's settings from my use**: the whole process. Off:
  nothing is logged, asked, explored or learned, and every request is
  byte for byte today's. **Delete what was learned…** beside it.
- **Ask me about replies in the chat**: the feedback questions.

The per-model row (**Fixed · Tuned**, T.5) stays, for turning one model
off while the rest go on.

## Feedback questions in the chat

When the second tick is on, some chat replies carry one quiet line:
"How was this reply? **Good** · **Flat** · **Rambling** · **Repeats
itself** · **Off the point**" and **Not now**.

- **Seldom, and where it teaches most:** one question a day at most,
  of any kind, in all (see *Asked seldom, answered together*); first
  for a reply written with a setting the controller was trying, then
  where its policy is least sure. No answer is no signal, never a bad
  mark.
- **Worth:** Good `+1`, the others `−0.5`, each with its name kept as a
  label. The four complaints point different ways (Flat: too certain;
  Rambling: too loose; Repeats itself: repetition), so the learner
  keeps them as outcomes of their own.
- **With no question at all,** what the writer does next is a weak
  signal: the reply asked for again, **Go on**, copied, put in the
  chapter, or answered with "shorter" or "again".
- **"Show another way"** (question T (k)): the same message answered
  again with one setting one level away, and the writer keeps one. A
  choice between two replies to the same message is the most telling
  answer for the least asked of the writer. *(Built 20 Dec, S.3:
  `src/ui/another_way.py`; the pair is logged `chosen` and `discarded`.)*

## Asked seldom, answered together (T.1b's gate, T.1c's box)

The writer, 11 Dec: "We should avoid in our tuning and collection attempts from inundating users with prompts regarding the quality of output. we could do it in bulk and pick and choose appropriate responses."

- **One gate for every question about quality,** in any feature:
  `asking.may_ask`. One a day in all; none early in a session; ten
  replies between two; seven days of quiet after **Not now**; thirty
  after three in a row are ignored. A feature may not ask any other
  way.
- **The main way is in bulk.** Replies that would teach most are noted
  quietly (where the app already keeps them, never their text). The
  writer opens **Look over replies** when they choose, from a link in
  the chat that shows how many wait: ten at a time,
  each with its answers as links. They answer the ones they want to;
  the rest count for nothing.
- **The app picks, then the writer picks.** The app chooses which
  replies are worth a word (where its model is least sure, with
  variety and a few written at today's settings for comparison). The
  writer chooses which of those to answer.
- **Marks that are not questions** (phase X's **Useful** and **Not for
  this**, in a view the writer opened themselves) are never counted
  and never prompt.

## Which function approximator

Asked 11 Dec: "what is the best function approximation method in this
case?" The case: a few thousand episodes at first and tens of answers a
day after; about 20 numbers known before a reply starts; 320 discrete
actions whose four parts mostly act separately; a noisy reward; a need
to know **how sure** an estimate is (to be cautious offline and to
choose what to ask about); and a policy that must run, and keep
learning, inside a desktop app with NumPy alone.

**Per reply (the chat): a Bayesian linear model on structured
features.** `r̂(s, a) = φ(s, a) · w`, with a Gaussian posterior over
`w` (ridge regression with its covariance kept).

- `φ` holds: each setting's level as a one-hot (17 numbers); the same
  crossed with a short context (task family, kind, engine, length asked
  for: about 100); and three pairs of settings that are known to act
  together (temperature with each of the others: 60). About 200
  features. Each setting's effect is learned from every episode that
  used that level, whatever the other three were, so 320 actions need
  hundreds of episodes, not tens of thousands.
- The posterior gives the spread directly: the cautious choice offline
  is mean less `κ` spreads; the action to explore and the reply to ask
  about are where the spread is largest.
- An update is one small matrix solve, exact and repeatable, so **the
  app can take in each new answer itself** (question T (m)) with a
  forgetting factor (0.999 an episode) for a writer's taste and a
  model's version drifting. No PyTorch, nothing to distil.
- One model per engine and model name; the task families share the
  settings' main effects and differ through the crossed features.

**The comparison, offline only:** an ensemble of boosted trees
(scikit-learn), which finds interactions the features above leave out.
If it beats the linear model on held-out data by more than its
interval, the interactions it found are added to `φ` as features;
the trees themselves are not shipped.

**Per segment (T.4):** fitted Q with the same linear features first;
a small network (implicit Q-learning) only if it beats the linear one
offline, and only once there are tens of thousands of logged steps. A
network on a few thousand steps fits noise.

**Not used:** a table (320 actions for each context is too sparse); a
large network or a policy-gradient method trained live (each step
costs seconds of real generation); a language model as the judge (a
model's judgement is a note, decision 3).

## The per-reply model, exactly (built by T.2b)

**Features.** For a context `c` (about 13 numbers known before the
reply starts: a constant, the task family, the kind of writing, the
engine, the length asked for, the prompt's length, the version number)
and an action `a` (a level for each setting), `φ(c, a) = [c, u(c, a)]`.
The action part `u` is coded **against today's level of each setting**,
which is left out, so `u = 0` for today's settings:

| Block of `u` | Size |
|---|---|
| Each setting's level, one-hot without today's | 4 + 3 + 3 + 3 = 13 |
| Those crossed with the task family | 13 × 6 = 78 |
| Those times the length asked for | 13 |
| Temperature's levels crossed with each other setting's | 4 × 3 × 3 = 36 |

**Model.** `r = φ·w + noise`, noise variance `σ²`, prior
`w ~ N(0, Λ⁻¹)`, `Λ` diagonal (1.0 on the action part, 0.01 on the
context part). Because of the coding, the prior says "no setting is
better than today's until the data shows it".

**Update,** for one episode with features `φ` and reward `r`:

```
A ← ρ·A + (1 − ρ)·Λ + φ φᵀ        A starts at Λ
b ← ρ·b + φ·r                      b starts at 0
w̄ = A⁻¹ b                          the posterior mean (by Cholesky)
```

`ρ = 1` offline; `ρ = 0.999` in the app, so old episodes fade and the
prior does not. `σ²` is a running average of squared residuals, never
under 0.01.

**Two heads** on the same features: `verifier` (every episode; target
`R_end`) and `human` (only answered episodes; target the answer's
worth). A head for each complaint (flat, rambling, repeats, off the
point) is kept for reports only.

**Gain over today, and how sure:** for action part `u` (today's is 0),

```
gain(c, a)   = u·w̄_v + h·(u·w̄_h)                         h = 1.0
spread(c, a) = sqrt( σ_v²·uᵀA_v⁻¹u + h²·σ_h²·uᵀA_h⁻¹u )
score(c, a)  = gain − κ·spread                             κ = 1.0
```

**The choice:** the allowed action with the best score, **if that
score is above 0**; otherwise today's settings (whose score is exactly
0). An action is allowed only if each of its levels was seen at least
20 times for the task family. So: no data, no change; a lucky few
episodes, no change; and an action is used only when it beats today at
the low end of its interval. **To try:** with a small probability, the
action one level away in one setting whose spread is largest. **To
ask:** the reply whose best actions have the largest spread.

**Why this shape:** each level's weight is learned from every episode
that used that level, so 320 actions are covered by hundreds of
episodes; an update is one 150-by-150 solve, exact and repeatable, in
NumPy; and the same spread serves caution, trying and asking.

## Voice as a goal (built by T.6)

Asked on 11 December: "would RL help with character inteviews and
voice?" Yes, for the part of a voice that a model's settings shape,
and only after the prompt carries the voice (X.13b):

- **Why it fits.** Settings move the habits a voice is measured by
  (how much sentence length varies, how rare the words are, how often
  it repeats). The best settings differ by voice. And the goal can be
  measured on every reply with no model and no question to the writer.
- **What it cannot do.** It cannot supply a personality, a fact or a
  manner the prompt did not show. Those are the prompt's and the
  context's work.
- **How.** The target voice's own measures join the context, crossed
  with the settings' levels, so the model learns "for a clipped voice,
  tighter". The voice fit joins `V`, flat inside the voice's own band
  and less anything copied from the examples.
- **Kept honest.** A measured voice is a stand-in for what the writer
  hears. The interview's question ("Did that sound like {name}?")
  checks it; under four in five agreement the voice term is switched
  off for that task.

## The shape of the problem

- **Environment:** an inference engine with a task in it.
- **Episode:** one piece of generated text (one reply, one version of a
  beat, one rephrasing).
- **Step:** one **segment** of the text. The policy chooses settings, the
  engine writes the next `K` tokens with them, the gauges are read.
  `K = 48` on this computer (a sentence or two). On the box `K` is the
  whole reply until a carry-on route exists, so there an episode has one
  step and the problem is a contextual bandit. The same environment
  class serves both: a one-step episode is the special case.
- **Why not every token:** a decision a token cannot be credited (the
  verifier speaks once, at the end), it invites oscillation, and it costs
  a policy call a token.
- **The engine is slow and real.** A step costs seconds, so nothing is
  trained by running millions of live steps. Data is collected once,
  with known probabilities, and learned from offline; the live engine is
  for checking.

## The modules

All in a new package, `src/ai/sampling/`. Only `env.py` imports
Gymnasium, and the app never imports `env.py`.

| Module | What it holds | Imported by the app |
|---|---|---|
| `knobs.py` | The four settings, their grid and envelope per task family, the rate limiter | yes |
| `telemetry.py` | The gauges, computed from a segment's tokens, log-probabilities and timings | yes |
| `verify.py` | One function per task family that runs the existing verifiers and returns a score and its parts | yes |
| `reward.py` | The reward, from gauges, verifier and moves | yes (for the log) |
| `engines.py` | `Engine` and its four kinds: fake, replay, box, MLX | box and MLX only |
| `env.py` | `SamplingEnv(gymnasium.Env)` | **no** |
| `log.py` | The transition log: write, read, join a later human answer | yes |
| `features.py`, `posterior.py` | The per-reply model: structured features and the Bayesian linear posterior (T.2b) | yes |
| `policy.py` | The policy that chooses from it, with NumPy alone; the fixed-settings fallback | yes |
| `seq.py` | The per-segment linear fitted-Q and its policy (T.4) | yes |
| `gate.py` | Which task and model the controller is in shadow or on for | yes |
| `switches.py` | The writer's two ticks (T.1b) | yes |
| `controller.py`, `monitor.py` | The one way in for the app; back to shadow when it does worse (T.5) | yes |
| `offline.py`, `offline_seq.py` | The off-policy estimators, the tree and network comparisons | **no** (scripts only) |

**Gymnasium is a new dependency for development only** (the environment,
the tests, the training scripts): `requirements-dev.txt`, not the app's
`requirements.txt`. PyTorch and scikit-learn are already installed and
are used by the training scripts only. No other RL library is needed.

## The engine

```python
class Segment(NamedTuple):
    text: str
    tokens: list[str]
    logprobs: list[float] | None      # of each written token; None if the engine gives none
    entropies: list[float] | None     # true entropy per token; MLX only
    finished: bool                    # the model stopped by itself
    finish_reason: str                # "stop" | "length" | "segment"
    timings: dict                     # prompt_ms, predicted_ms, tokens_per_s, cache_share

class Engine(Protocol):
    name: str                         # "fake" | "replay" | "box" | "mlx"
    per_segment: bool                 # can settings change within a reply?
    def start(self, request: "Request", seed: int) -> None: ...
    def write(self, settings: "Settings", max_tokens: int) -> Segment: ...
    def close(self) -> None: ...
```

- **`FakeEngine`**: a small Markov text maker, seeded, whose repetition
  and surprisal respond to the four settings the way a model's do. For
  tests, and for one test that a learner really improves on it. Nothing
  is ever trained on it for use.
- **`ReplayEngine`**: plays logged episodes back for the offline
  learners and evaluators. It does not answer "what if": a different
  action is not simulated.
- **`BoxEngine`**: `/v1/chat/completions` on the writer's server,
  `logprobs: true`, thinking as the model's profile says, one request at
  a time. `per_segment` is false unless T.1 found a carry-on route.
- **`MlxEngine`**: in-process, holding the on-device model's lock (M.1)
  for the episode; a new sampler and logits processors each segment;
  true entropy from the logits.

## The action: four settings, on a grid, moved a little at a time

```python
LEVELS = {                                 # the envelope for prose tasks
    "temperature":        (-0.30, -0.15, 0.00, +0.15, +0.30),   # from the task's own, kept in [0.3, 1.3]
    "top_p":              (0.80, 0.90, 0.95, 1.00),
    "min_p":              (0.00, 0.02, 0.05, 0.10),
    "repetition_penalty": (1.00, 1.05, 1.10, 1.18),
}
action_space = spaces.MultiDiscrete([5, 4, 4, 4])     # a target level for each setting
```

- **The action is a target level for each setting.** What is applied is
  decided by the limiter: at the first segment the target is applied as
  it is (nothing has been written yet); from then on **each setting moves
  at most one level a segment**, and a setting that has just moved holds
  for the next segment (a dwell of one). What was applied, not what was
  asked, goes into the observation, the reward and the log
  (`info["applied"]`).
- **A grid, not a continuous box, to start:** 320 combinations can be
  covered by logged data and learned from a few thousand episodes; a
  continuous action cannot. A continuous variant
  (`spaces.Box(-1, 1, (4,))` mapped onto the same envelope, the same
  limiter) is kept for later, when there is data for it.
- **An envelope per task family.** *Prose* (a beat, a rephrasing, a
  revision, a reply in the chat that is prose): the grid above. *Exact*
  (a critique's reading, anything parsed, a tool call, a yes or no): the
  controller is **off** and the task's fixed settings stand; there is
  nothing to gain and a format to lose.
- **Each task's fixed settings are exactly a point on the grid,** called
  *today*: the temperature levels are steps from the task's own
  temperature, and the other three start where an unset field leaves
  them (`top_p` 1.0, `min_p` 0, `repetition_penalty` 1.0). So *today*
  is in the data as a real arm, and "the controller is off" means the
  request the app sends now, byte for byte, with no extra field.
  Every fallback is *today*.

## The observation: about 60 numbers

A flat `spaces.Box(-5, 5, (OBS_DIM,), float32)`, each number scaled by a
mean and spread fixed from the offline data and saved with the policy.
The layout is one table in code (`OBS_LAYOUT`, with a version), so the
log, the learners and the app agree.

| Group | Numbers |
|---|---|
| **The task** (fixed for the episode) | Task family (one-hot, 6); kind of writing: written, spoken, article (3); engine: box or this computer (2); thinking on (1); log of prompt tokens; log of the length asked for; which version of how many (2) |
| **Progress** | Share of the length used; segment number; log of tokens so far |
| **Surprisal** (the last segment, and a running average over the episode) | Mean; spread; largest; share of tokens under 0.05 nats (the model is "certain"); change from the segment before |
| **Entropy** (MLX only; a flag says when absent) | Mean entropy; mean of its variance |
| **Repetition** | Distinct 2-grams and 3-grams over the last 200 tokens; share of the segment's 4-grams already written in this reply (and its running average); longest repeated run; share copied from the prompt; a loop flag (a line three times) |
| **Length and finish** | Tokens against the length asked for; finished |
| **Latency** | Tokens a second against the model's usual speed (`server_profiles`); the prompt's share of the time; the cache's share |
| **The settings** | The four applied (as levels, scaled); each one's last move (−1, 0, +1); each one's dwell |
| **Checks that can be read early** | Stock phrases per 100 words; barred words; a format or private-term flag |

Names (the people and places of the project, when known) and text quoted
from the passage being revised are left out of the repetition counts:
repeating a name is not a loop.

## The reward

Everything is scaled to about [−1, 1]. The verifier at the end is the
point; the rest only steers.

**At the end of the episode:**

```
R_end = 1.0 · (V − b)                 V: the task's verifier score in [0, 1]
      + 0.2 · in_length_band          b: the same task and model's average V at today's settings
      + 0.1 · finished_by_itself
      − 1.0 · hard_failure            empty, a loop the shield could not break,
                                      a private term, a format that cannot be read
```

`V` is the share of the task's checks passed, with the voice fit as a
number between 0 and 1 among them. Scoring against `b` (how today's
settings do on the same task) keeps an easy task from looking like a
good action.

**When the writer answers** (later, and only for some episodes): the
episode's reward gains `+1.0` for the version chosen or accepted, `−0.5`
for one discarded or marked Not right, less the share of it they then
rewrote. It is joined to the logged episode by its id. Until it arrives
the episode is used with `R_end` alone.

**At every segment**, shaping from a potential, so that it guides
without changing which policy is best (the sum over an episode depends
only on where it starts and ends):

```
Φ(s)   = − [ 0.3 · over(rep4, τ_rep)       4-gram repetition above what the task allows
           + 0.2 · outside(surprisal, band) distance outside the task and model's usual band
           + 0.1 · over(copied, τ_copy) ]   copying the prompt above what the task allows
r_t    = γ · Φ(s_{t+1}) − Φ(s_t)            γ = 0.97, Φ(end) = 0
       − 0.02 · levels_moved                 every level a setting moves
       − 0.05 · reversals                    a setting that turned back within two segments
       − 0.10 · shielded                     the shield had to act (below)
       − c_lat · seconds_over                slower than today's settings by more than the allowance
```

**The band** is the 10th to 90th percentile of the mean surprisal of
replies that passed their checks at today's settings, for that task
family and model (from T.1's log). Being inside it earns nothing;
being outside costs. So there is no "middle of the band" to farm, and
both ways of going wrong are priced: too certain (a loop coming) and
too surprised (nonsense coming).

The verifier's share of the whole reward is checked on the log: if
shaping and costs together are more than 30% of the reward's spread, the
weights are too high and are lowered (T.3 reports the figure).

### Against mode collapse, in both senses

1. **The text collapsing** (a loop, a refrain, greedy sameness): the
   repetition and too-certain terms of `Φ`; the hard failure at the end;
   and **the shield**. If the loop flag is up, or repetition is above a
   hard limit for two segments, the environment itself raises
   `repetition_penalty` and `temperature` one level whatever the policy
   asked, marks the step `shielded`, and charges for it. The shield is
   part of the environment in training and in the app alike, so what was
   learned with it is what runs with it.
2. **The policy collapsing** onto one setting for everything:
   - the offline data is collected with **every level tried on every
     task**, with its probability logged, so the learner can see that
     tasks differ;
   - the learner keeps the policy's own entropy above a floor while it
     trains, and its action counts per task are in every report (a
     policy that plays one arm for every task is reported as such, and
     is then just a fixed setting: kept only if it beats *today*);
   - **versions of the same thing are scored as a set.** Where the app
     asks for two or three versions, each is an episode that knows which
     version it is, and each gets a share of a set term: the best
     version's `V`, less a charge for twins (`twin_problems`,
     `same_openings`). A policy that gives every version the same
     settings pays for it.

### Against oscillation

- The limiter: one level a segment, and a dwell of one.
- The move and reversal costs.
- A margin: when acting, a setting moves only if the move's value beats
  holding by more than `δ` (hysteresis); ties hold.
- The gauges the policy sees include running averages, so one odd
  segment does not swing it; and it sees its own last moves and dwells,
  so "I just changed this" is in the state.
- A report of every evaluation gives **moves per episode** and
  **reversals per episode**; a policy over a limit on either does not
  pass its gate, whatever its reward.

## The environment

```python
class SamplingEnv(gym.Env):
    """One episode is one generated text; one step is one segment of it."""
    metadata = {"render_modes": []}

    def __init__(self, engine: Engine, tasks: "TaskSource", *,
                 segment_tokens: int | None = 48,      # None: the whole reply is one step
                 family: str = "prose", reward: RewardConfig = RewardConfig(),
                 scaler: "Scaler | None" = None):
        self.observation_space = spaces.Box(-5.0, 5.0, (OBS_DIM,), np.float32)
        self.action_space = spaces.MultiDiscrete([len(v) for v in LEVELS.values()])
        if not engine.per_segment:
            segment_tokens = None
        ...

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)                        # seeds self.np_random
        self.task = (options or {}).get("task") or self.tasks.sample(self.np_random)
        self.engine.start(self.task.request, seed=int(self.np_random.integers(2**31)))
        self.gauges = Telemetry(self.task)
        self.applied = self.task.today                  # the task's fixed settings, as levels
        self.limiter.reset()
        return self._obs(), {"task": self.task.id, "today": self.task.today}

    def step(self, action):
        target = np.asarray(action, dtype=int)
        applied, moves = self.limiter.apply(target, first=self.gauges.segments == 0)
        shielded = self.shield.due(self.gauges)
        if shielded:
            applied = self.shield.recover(applied)
        seg = self.engine.write(settings_of(applied), self._segment_budget())
        phi_before = self.reward.potential(self.gauges)
        self.gauges.add(seg)
        terminated = seg.finished
        truncated = (not terminated) and self.gauges.tokens >= self.task.max_tokens
        done = terminated or truncated
        verdict = verify(self.task, self.gauges.text) if done else None
        r, parts = self.reward.step(phi_before, self.gauges, moves, shielded, verdict, done)
        self.applied = applied
        info = {"applied": applied.tolist(), "target": target.tolist(), "shielded": shielded,
                "reward_parts": parts, "gauges": self.gauges.last(), "verdict": verdict}
        return self._obs(), float(r), terminated, truncated, info
```

`terminated` is the model stopping by itself; `truncated` is the length
running out. Both are kept apart because the learners must not treat a
cut reply as an ending the policy chose. Wrappers: a logging wrapper
that writes each transition through `log.py`, and Gymnasium's own
`RecordEpisodeStatistics` in the scripts. `check_env` must pass on the
fake engine.

## The log

One line a step, JSON, in the app's own data folder beside the ratings
(never inside a project), redirected to a scratch folder in tests:

```json
{"v": 1, "episode": "…", "generation": "…", "step": 0, "engine": "box", "model": "fast",
 "task": "beat", "family": "prose", "obs": [...], "target": [3,2,1,0], "applied": [3,2,1,0],
 "propensity": 0.0031, "policy": "explore-v1", "shielded": false,
 "reward": -0.04, "reward_parts": {...}, "next_obs": [...],
 "terminated": false, "truncated": false, "human": null, "set": "…", "version": 1}
```

- **No text is stored by the app's log:** numbers, levels and names of
  tasks and models only. The training scripts, which run on invented
  prompts, may keep their text beside their own runs.
- **The probability of the action taken is always logged.** Without it
  nothing can be evaluated offline. *Today*'s fixed settings are logged
  with probability 1.
- The app writes to it only while the writer's tick **Tune the model's
  settings from my use** is on (T.1b), and never for a
  project that keeps its ratings to itself or is kept on the writer's
  own machines only (the existing switches).

## From offline to online: five stages, each with a gate

| Stage | Piece | What runs | Behaviour changes? | Gate to the next |
|---|---|---|---|---|
| **0. Instrument** | T.1 | The gauges and the log, at today's settings | No | The four settings are proved to act on each engine; the baselines `b` and the bands exist |
| **1. Explore** | T.3 | A script, on **invented** prompts only: every level on every task, at random with known probabilities | Not in the app | Coverage: every level of every setting at least 150 times per task family and model |
| **2. Learn offline** | T.3, T.4 | First a **per-reply** policy (a contextual bandit); then a **per-segment** policy where the engine allows | Not in the app | Offline value above *today* at the lower end of its interval **and** a live A/B on held-out invented prompts no worse on every check |
| **3. Shadow** | T.5 | In the app the policy says what it would do; today's settings are used; both are logged | No | A week of use or 300 episodes: inputs inside the range it was trained on; what it would do is stable; **and the writer's word** for each task and model |
| **4. On, where it won** | T.5 | The policy acts for the tasks and models that passed, with a little safe exploration, and turns itself off if it does worse | Yes, where gated | Stays on only while no worse than *today* (the rule of A.53) |

### Stage 1: exploring

`scripts/sampling_explore.py`, resumable, one request at a time, never
with the tests. Prompts come from the invented benchmark sets the plan
already has (A.36's and A.46's drafting and passage sets, A.40's beats)
plus new invented ones to reach six task families; **never a line from
the writer's projects**. The behaviour policy: the first segment's
levels uniformly at random; after that each setting holds with
probability 0.6 and otherwise moves one level, up or down at random;
the probability of each choice is logged. About 6,000 episodes a task
family and model (about 7 hours each on `fast`; run in parts).

### Stage 2: learning offline

**First the per-reply policy** (one decision a reply; all the box can use
today, and where most of any gain is likely to be):

- a reward model `r̂(s, a)`: the Bayesian linear model of *Which
  function approximator*, with boosted trees as the offline comparison;
- **pessimism:** an action's value is the posterior mean less `κ` times
  its spread, and an action none of whose levels was seen `n_min` times
  for the task family is not allowed at all. The policy picks the best allowed
  action; *today* is always allowed;
- evaluated without running anything: the doubly-robust estimate and
  weighted importance sampling, with a bootstrap interval.

**Then the per-segment policy** (this computer; the box only with a
carry-on route; built after T.5, T.4):

- **linear fitted-Q** on features built as the per-reply model's are,
  the move (down, hold, up for each setting) as the action with "hold"
  as the reference, and the same rule: move only if a move beats
  holding by more than `κ` spreads;
- implicit Q-learning with a small network as the comparison, kept
  only if it is better offline beyond the interval and the data holds
  at least 30,000 steps;
- judged by fitted-Q evaluation and weighted importance sampling;
- shielded steps are kept as transitions (the shield is part of the
  environment) but their actions are not credited to the policy.

**The gate:** offline, the lower end of the 95% interval of the policy's
value is above *today*'s; **then** a live A/B on held-out invented
prompts, the same seeds, policy against *today* against A.40's fixed
"sampling" way: no worse on any verifier part, better on at least one,
moves and reversals under their limits, no slower than the allowance.
Per task family and per model. A family that fails stays at *today*.

### Stages 3 and 4: in the app

- **The policy file** is a small JSON and `.npz` (the scaler, the
  layout's version, the grid, the posterior's mean and covariance);
  `policy.py` runs it with NumPy in under 2 ms. No PyTorch,
  scikit-learn or Gymnasium at run time.
- **Fallback to *today*, always and silently safe:** any error; a gauge
  missing; an input more than 4 spreads from what it was trained on; a
  model or task it was not gated for; the engine too slow; the policy
  file's layout version not the app's.
- **Trying, when on:** one setting, one level from the policy's choice
  (the neighbour it is least sure of), its probability logged. Never on
  a task of the *exact* family. With versions to choose from:
  probability 0.05. On a chat reply: only while **Ask me about replies**
  is ticked, on at most one reply in ten (question T (d)).
- **The per-reply model takes in each answered episode itself**
  (one matrix update, in a background step, never during a reply), for
  entries that are on or in shadow, while the writer's tick is on. Its
  choices may drift only so far from the last gated policy (the same
  bound as a refit) before it must pass the gate again.
- **Anything larger is a refit from what the app logged, not learning
  inside a reply.** `scripts/sampling_refit.py` runs the same pessimistic
  learners on the old data plus the new, when 300 new episodes with a
  human answer exist; the new policy must stay close to the one in use
  (a bound on how far its choices move in one refit) and pass the same
  gate before it replaces it. The old file is kept.
- **It turns itself off.** A running comparison of the verifier score
  and of the writer's accept rate against *today*'s, per task and model;
  under the line for 40 episodes, that task and model go back to shadow
  (today's settings used, the policy's choice only logged), the status
  bar says so once, and it stays so until a refit passes the gate.
- **The same data serves fine-tuning later:** which settings gave text
  the writer kept is exactly what a later fine-tune wants first.

## Where it meets the plan's rules

- **Rule 2 (models are the writer's choice; no new configuration).**
  The controller is off unless measured better for that task and model,
  and one tick turns it off everywhere: a row in the existing **A
  server… ▸ Models on this server** setup and its twin for a model on
  this computer ("Settings while it writes: fixed · tuned"), not a new
  page (question T (c)).
- **Rule 1 (three tiers).** No model: nothing to tune. Everything else
  works exactly as today with the controller off.
- **Rule 5 (the writer accepts every change).** The controller changes
  how a version is sampled, never what is done with it.
- **Decision 3 (a model's judgement is a note).** Unaffected: the
  verifier here is the rules, not a model.
- **Private details.** The gauges are numbers; the app's log holds no
  text; the scripts use invented prompts.
- **One model at a time.** `MlxEngine` holds M.1's lock; the box takes
  one request at a time; no run alongside the tests.

## The pieces

| | Piece (in build order) | Size | Runs a model? |
|---|---|---|---|
| T.1 | The gauges, the four settings and the log | M | The box and Gemma 4, small probes |
| T.1b | The switch, and feedback questions in the chat | M | No |
| T.1c | Asked seldom, answered together: Look over replies | M | No |
| T.2 | The environment | M | No (the fake engine) |
| T.2b | The per-reply model: a Bayesian linear model on structured features | M | No (the fake engine) |
| T.3 | Explored offline, and the per-reply policy (the chat first) | M | The box and Gemma 4, hours, in parts |
| T.5 | In the app: shadow, then on where it won (the chat first) | M | Fake models in the tests |
| T.4 | The per-segment policy | M | Gemma 4; the box only with a carry-on route |
| T.6 | Voice as a goal: the interview and voice-matched writing (after T.5 and X.13b) | M | The box and Gemma 4, on invented characters |

T.3 ends with the plain question "did a per-reply policy beat today's
fixed settings?". If it did not, for any task or model, the Outcome says
so and T.4 and T.5 wait for the writer.

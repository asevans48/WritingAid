"""The one way in for the app (piece T.5): shadow, then on where it won.

sampling_controller.md, *Stages 3 and 4: in the app*. **The chat's reply
first**; a beat, a rephrasing and a revision go through the same calls
(T.1 (c)) and stay at today's settings unless a gate entry is added.

* :func:`settings_for` ``(task, model, llm, context, rec=)`` -> :class:`Choice`:
  called just before a task generates. It gives **today's settings, with
  no extra field on the request,** when: the writer's tick is off
  (``switches.tuning_on``); nothing may be logged (``capture.start`` gave
  no recording: a private project); the task is of the *exact* family;
  the model's row is *Fixed*; the gate has no entry for the task and
  model; the policy file is missing, unreadable or of another version;
  an input is more than :data:`SPREADS` spreads from what the policy was
  trained on; anything raises. Each reason is kept in ``Choice.why`` (and
  counted in :data:`reasons`, and logged). It never raises.
  **Shadow** (every entry starts there): today's settings are used and
  the policy's choice is logged beside them. **On** (by the writer's
  word, question T (g)): the policy's settings, with a little trying
  (:func:`_may_try`) and its probability logged.
* :func:`run` ``(choice, llm, fn)`` and :func:`writing` (a ``with``): the
  choice is put on ``LLMClient.sampling`` **for that one request** and
  taken off after it, as A.40 does for a way, so no other task inherits
  it; the temperature goes in the call (``choice.temperature``).
* :func:`ended` (from ``capture.end``): the episode, its reward and its
  context go to the background learner; :func:`heard` (from
  ``log.join_human`` and ``log.signal``): the writer's answer or a weak
  signal joins its episode and goes to the learner once.
* :func:`learn`: one episode (or answer) into the model's heads
  (``Model.observe``, ``ρ = 0.999``), in the background runner, never
  during a reply, while tuning is ticked. The live model is saved after
  every :data:`SAVE_EVERY` updates beside the log
  (``sampling_policy_<run>.npz``, a name *Delete what was learned…*
  removes); the gated file it started from (``policies/<run>.npz``,
  shipped with the app) is never changed. When the live model's choices
  differ from the gated one's on more than :data:`BOUND` of the last
  :data:`STATES` requests, it stops learning and the status bar says once
  that a refit is due.
* ``monitor.py`` sends an entry back to shadow by itself when it does
  worse (called from :func:`learn`).
* :func:`tried` and :func:`unsure_of` (T.1b's ``reply_feedback._trying``
  and ``_unsure``; T.1c's ``worth``), :func:`pending_words` (what the
  status bar says once).

Where the starting policy lives: ``src/ai/sampling/policies/<run>.npz``,
copied from T.3's run (``scripts/sampling_refit.py ship``), with the range
of the requests it was trained on and today's verifier score beside it.
Figures only; no text.

The families are ``knobs.ALL_TASKS`` / ``knobs.FAMILY_OF`` (one place;
T.6's two, ``knobs.VOICE_TASKS``, are read with ``voice_features`` and
carry the voice asked for: ``writing(…, voice=…)``). NumPy only; no Qt, no Gymnasium (``offline.py`` and
``env.py`` are never imported here).
"""

from __future__ import annotations

import collections
import contextlib
import math
import os
import threading
import time
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Deque, Dict, Iterator, List, Optional, Tuple

from src.ai.sampling import features, gate, knobs, log, model_setup, switches

POLICY_DIR = Path(__file__).resolve().parent / "policies"
STATE_NAME = "sampling_state.json"
SPREADS = 4.0              # an input further than this from the training data: today
SAVE_EVERY = 20            # updates between saves of the live model
STATES = 200               # requests remembered for the bound
BOUND = 0.2                # the live model may differ from the gated one on this share
BOUND_LEAST = 20           # states needed before the bound can stop it
TRY_GAP = 10               # a chat reply is tried on at most one in this many
RECENT = 160               # episodes kept per entry for the monitor and the row
SIGNAL_WEIGHT = 0.5        # a weak signal counts half an answer
_MISSING = object()
#: Episodes the learner takes in. ``another``: *Show another way* (T (k)),
#: one setting one level from the first reply's, asked for by the writer.
LEARNED_MODES = ("shadow", "on", "another")

#: Why today's settings were used, counted (tests and the shadow report).
reasons: "collections.Counter[str]" = collections.Counter()


@dataclass
class Choice:
    """What one request is written with."""
    task: str
    mode: str = "today"                 # "today" | "shadow" | "on" | "another" (T (k))
    why: str = ""                       # why today's settings were used
    temperature: float = 0.7            # the temperature to send
    base_temperature: float = 0.7       # the task's own
    levels: Tuple[int, ...] = knobs.TODAY_LEVELS
    probability: float = 1.0
    policy: str = "today"
    explored: bool = False
    would: Optional[Tuple[int, ...]] = None       # shadow: what the policy would have used
    would_probability: Optional[float] = None
    unsure: Optional[float] = None
    context: Optional[List[float]] = None
    engine: Optional[str] = None
    model: str = ""
    key: str = ""
    run: str = ""
    episode: str = ""                   # the generation's id, when logged
    segments: str = ""                  # T.4: "" | "shadow" | "on": written in segments
    seq_run: str = ""                   # T.4: the per-segment policy's run
    plan: Any = None                    # T.4: segments.Plan, filled while it is written

    @property
    def sampling(self) -> Dict[str, float]:
        """The fields put on ``LLMClient.sampling``: none unless on and
        away from today (or the writer asked to see it another way)."""
        if self.mode not in ("on", "another"):
            return {}
        return knobs.settings_of(self.levels, self.base_temperature).sampling()

    @property
    def entry_key(self) -> str:
        return f"{self.task}|{self.engine}|{self.model}"

    def log_fields(self) -> Dict[str, Any]:
        """For ``capture.end``: what the log line says of this choice."""
        out: Dict[str, Any] = {"mode": self.mode, "why": self.why or None,
                               "run": self.run or None}
        if self.would is not None:
            out["would"] = list(self.would)
            out["would_probability"] = self.would_probability
        if self.unsure is not None:
            out["unsure"] = round(float(self.unsure), 6)
        if self.explored:
            out["explored"] = True
        if self.segments and self.plan is not None:      # T.4: what the segments did (numbers)
            out.update(self.plan.fields())
            if self.seq_run:
                out["seq_run"] = self.seq_run[:log.MAX_STRING]
        return out


def _today(task: str, temperature: Any, why: str, **kw: Any) -> Choice:
    reasons[why] += 1
    try:
        base = float(temperature)
    except (TypeError, ValueError):
        base = 0.7
    return Choice(task=task, why=why, temperature=temperature, base_temperature=base, **kw)


# ── the policies ──────────────────────────────────────────────────────

_lock = threading.RLock()
_gated: Dict[str, Any] = {}
_live: Dict[str, Any] = {}
_ranges: Dict[str, Optional[Tuple[Any, Any, Optional[float]]]] = {}


def gated_path(run: str) -> Path:
    return POLICY_DIR / f"{run}.npz"


def live_path(run: str) -> Path:
    return log.log_path().with_name(f"sampling_policy_{run}.npz")


def previous_path(run: str) -> Path:
    return log.log_path().with_name(f"sampling_policy_{run}_previous.npz")


def state_path() -> Path:
    return log.log_path().with_name(STATE_NAME)


def _load_gated(run: str) -> Any:
    from src.ai.sampling import policy
    with _lock:
        if run not in _gated:
            _gated[run] = policy.Policy.load(gated_path(run))
            _ranges[run] = _read_range(gated_path(run))
        return _gated[run]


def _read_range(path: Path) -> Optional[Tuple[Any, Any, Optional[float]]]:
    """(mean, spread, today's verifier score) of the requests the policy
    was trained on, kept in the gated file; None when it is not there."""
    try:
        import numpy as np
        with np.load(path, allow_pickle=False) as z:
            mean = np.asarray(z["range_mean"], dtype=float).ravel()
            spread = np.asarray(z["range_spread"], dtype=float).ravel()
            base = float(np.asarray(z["baseline_v"]).ravel()[0]) if "baseline_v" in z.files \
                else None
        if mean.ndim != 1 or spread.shape != mean.shape:   # T.6: either features set's size
            return None
        return mean, spread, base
    except Exception:                                        # noqa: BLE001
        return None


def policy_for(run: str) -> Any:
    """The model in use for ``run``: the live one when the app has learned,
    else the gated one (``Fixed`` when neither can be read)."""
    from src.ai.sampling import policy
    with _lock:
        gated = _load_gated(run)
        if run in _live:
            return _live[run]
        p = live_path(run)
        if p.exists() and isinstance(gated, policy.LinearPolicy):
            got = policy.Policy.load(p)
            if isinstance(got, policy.LinearPolicy):
                _set_rho(got)
                _live[run] = got
                return got
        return gated


def _set_rho(pol: Any) -> None:
    from src.ai.sampling import policy
    pol.model.rho = policy.RHO_APP
    pol.model.verifier.rho = policy.RHO_APP
    pol.model.human.rho = policy.RHO_APP


def out_of_range(run: str, c: Any) -> bool:
    """An input more than :data:`SPREADS` spreads from the training data
    (no range kept: out of range)."""
    import numpy as np
    got = _ranges.get(run)
    if got is None:
        return True
    mean, spread, _b = got
    c = np.asarray(c, dtype=float).ravel()
    if c.shape != mean.shape:
        return True
    return bool(np.any(np.abs(c - mean) > SPREADS * np.maximum(spread, 1e-6)))


def baseline_of(run: str) -> Optional[float]:
    got = _ranges.get(run)
    return got[2] if got else None


# ── the choice ────────────────────────────────────────────────────────

_since_try: Dict[str, int] = {}


def _may_try(task: str) -> bool:
    """Trying is never for the exact family (never reached here); on a
    chat reply only while *Ask me about replies* is ticked, and on at
    most one reply in :data:`TRY_GAP` (question T (d))."""
    if task != "chat":
        return True
    if not switches.questions_on():
        return False
    return _since_try.get(task, TRY_GAP) >= TRY_GAP - 1


def settings_for(task: Any, model: Optional[str] = None, llm: Any = None,
                 context: Optional[Dict[str, Any]] = None, *, rec: Any = _MISSING) -> Choice:
    """The settings to write with. Never raises (rule 7)."""
    ctx = dict(context or {})
    raw = ctx.get("temperature", 0.7)        # sent as it came (byte for byte today's request)
    try:
        base = float(raw)
    except (TypeError, ValueError):
        base, raw = 0.7, 0.7
    name = ""
    try:
        name = knobs.task_name(task)
        if knobs.family(name) != "prose":
            return _today(name, raw, "exact")
        if not switches.tuning_on():
            return _today(name, raw, "tuning_off")
        if rec is _MISSING:
            from src.ai.sampling import capture
            rec = capture.active()
        if rec is None:
            return _today(name, raw, "not_logged")
        engine, mname, key = model_setup.identity(llm)
        if model:
            mname = model
        who = dict(engine=engine, model=mname, key=key, episode=str(getattr(rec, "generation", "")
                                                                    or ""))
        mode, why = model_setup.mode(name, engine, mname, key)
        if mode is None:
            return _today(name, raw, why, **who)
        entry = gate.entry(name, mname, engine)
        run = getattr(entry, "run", "") or ""
        from src.ai.sampling import policy
        pol = policy_for(run)
        if not isinstance(pol, policy.LinearPolicy):
            return _today(name, raw, "no_policy", run=run, **who)
        c = _context_for(name, ctx, engine)
        clist = [round(float(x), 6) for x in c]
        if out_of_range(run, c):
            return _today(name, raw, "out_of_range", run=run, context=clist, **who)
        explore = mode == "on" and _may_try(name)
        with _lock:
            got = pol.act(c, explore=explore)
            unsure = float(pol.unsure(c))
        label = f"{pol.name}:{run}"[:log.MAX_STRING]
        seg = _segments_for(entry, engine)                  # T.4: "" unless gated per segment
        if mode == "shadow":
            reasons["shadow"] += 1
            return Choice(task=name, mode="shadow", temperature=raw, base_temperature=base,
                          policy="today", would=tuple(got.levels),
                          would_probability=float(got.probability), unsure=unsure,
                          context=clist, run=run, segments="shadow" if seg else "",
                          seq_run=seg, **who)
        if name == "chat":
            _since_try[name] = 0 if got.explored else _since_try.get(name, TRY_GAP) + 1
        temp = knobs.settings_of(got.levels, base).temperature
        reasons["on"] += 1
        return Choice(task=name, mode="on", temperature=temp, base_temperature=base,
                      levels=tuple(got.levels), probability=float(got.probability),
                      policy=label, explored=bool(got.explored), unsure=unsure,
                      context=clist, run=run, segments="on" if seg else "", seq_run=seg,
                      **who)
    except Exception as e:                                   # noqa: BLE001
        print(f"[sampling controller] today's settings ({type(e).__name__})")
        return _today(name or "chat", raw, "error")


# ── in segments (T.4) ─────────────────────────────────────────────────

#: Engines whose call line can write a reply in segments in the app.
SEGMENT_ENGINES = ("mlx",)
_seq: Dict[str, Any] = {}


def _segments_for(entry: Any, engine: Optional[str]) -> str:
    """The per-segment run for this entry, or "" (no ``segments``, an
    engine that cannot, or its policy file missing or of another version)."""
    if not getattr(entry, "segments", False) or engine not in SEGMENT_ENGINES:
        return ""
    run = str(getattr(entry, "seq_run", "") or "")
    return run if run and seq_policy_for(run) is not None else ""


def seq_policy_for(run: str) -> Any:
    """``policies/<run>.npz`` as a ``seq.SegPolicy`` (None when it cannot
    be read). The app does not update it; it is refitted by script."""
    from src.ai.sampling import seq
    with _lock:
        if run not in _seq:
            _seq[run] = seq.load(gated_path(run))
        return _seq[run]


def plan_of(choice: Optional[Choice], *, max_tokens: int = 0) -> Any:
    """The ``segments.Plan`` for a choice written in segments, or None."""
    if choice is None or not choice.segments:
        return None
    pol = seq_policy_for(choice.seq_run)
    if pol is None:
        return None
    from src.ai.sampling import segments
    return segments.Plan(mode=choice.segments, policy=pol, task=choice.task,
                         first=tuple(choice.levels), base_temperature=choice.base_temperature,
                         max_tokens=int(max_tokens or 0), run=choice.seq_run)


def whole(choice: Optional[Choice]) -> Optional[Choice]:
    """The same choice written in one call (a reply with lookups: a tool
    call is never written in segments)."""
    if choice is None or not choice.segments:
        return choice
    return replace(choice, segments="", seq_run="", plan=None)


# ── for one request only ──────────────────────────────────────────────

_writing = 0
_writing_lock = threading.Lock()


def busy() -> bool:
    """A reply is being written now (the learner waits)."""
    return _writing > 0


@contextlib.contextmanager
def applied(choice: Optional[Choice], llm: Any) -> Iterator[None]:
    """The choice on ``LLMClient.sampling`` while the block runs, and the
    client as it was after it. With today's settings nothing is touched."""
    global _writing
    target, had, put = None, _MISSING, False
    with _writing_lock:
        _writing += 1
    plan_cm = contextlib.nullcontext()
    try:
        if choice is not None and choice.segments:          # T.4: in segments for this request
            try:
                from src.ai.sampling import segments
                choice.plan = plan_of(choice)
                plan_cm = segments.planned(choice.plan)
            except Exception:                                # noqa: BLE001
                choice.plan = None
        extra = choice.sampling if choice is not None else {}
        if extra and llm is not None:
            try:
                from src.ai import model_room
                target = model_room.inner(llm)
                had = getattr(target, "sampling", _MISSING)
                target.sampling = dict(extra)
                put = True
            except Exception:                                # noqa: BLE001
                put = False
        with plan_cm:
            yield
    finally:
        if put:
            try:
                if had is _MISSING or had is None:
                    try:
                        del target.sampling
                    except AttributeError:
                        target.sampling = None
                else:
                    target.sampling = had
            except Exception:                                # noqa: BLE001
                pass
        with _writing_lock:
            _writing -= 1


def run(choice: Optional[Choice], llm: Any, fn: Callable[[], Any]) -> Any:
    """``fn()`` with the choice on the client for that one request."""
    with applied(choice, llm):
        return fn()


class _Writing:
    def __init__(self, choice: Choice, rec: Any):
        self.choice = choice
        self.rec = rec
        self.text = ""
        self.finished = False
        self.more: Dict[str, Any] = {}
        self.generation = ""                 # the episode's id once logged ("" when not)

    @property
    def temperature(self) -> float:
        return self.choice.temperature

    def done(self, text: str, **more: Any) -> None:
        """The reply as written; ``more`` adds to what its checks are given
        (T.6: an interview answer's fact check, ``against``)."""
        self.text = text or ""
        self.finished = True
        self.more = dict(more)


@contextlib.contextmanager
def writing(task: str, llm: Any, *, project: Any = None, temperature: float = 0.7,
            prompt: str = "", max_tokens: int = 0, kind: str = "written",
            version: Tuple[int, int] = (1, 1), **end_kw: Any) -> Iterator[_Writing]:
    """For a beat, a rephrasing or a revision (T.1 (c)): the recording
    (only while the log is allowed for ``project``), the choice, the
    client set for this one request, and the episode logged when the
    block calls ``w.done(text)``. Use ``w.temperature`` in the call."""
    from src.ai.sampling import capture
    rec = None
    try:
        rec = capture.start(task, project)
    except Exception:                                        # noqa: BLE001
        rec = None
    ctx = {"temperature": temperature, "prompt": prompt, "max_tokens": max_tokens,
           "kind": kind, "version": version}
    if "voice" in end_kw:                    # T.6: the voice asked for, read only when logged
        voice = end_kw.pop("voice")
        if rec is not None and callable(voice):
            try:
                voice = voice()
            except Exception:                                # noqa: BLE001
                voice = None
        elif callable(voice):
            voice = None
        if voice is not None:
            end_kw["voice"] = voice
            ctx["voice"] = getattr(voice, "measures", None) or None
    choice = settings_for(task, llm=llm, context=ctx, rec=rec)
    w = _Writing(choice, rec)
    try:
        with applied(choice, llm):
            yield w
    except BaseException:
        if rec is not None:
            capture.stop()
        raise
    if rec is not None:
        if w.finished:
            w.generation = capture.end(rec, w.text, llm=llm, temperature=choice.base_temperature,
                                       max_tokens=max_tokens, prompt=prompt, kind=kind,
                                       choice=choice, version=version, **dict(end_kw, **w.more))
        else:
            capture.stop()


# ── what each reply was written with (for the questions) ──────────────

_episodes: "collections.OrderedDict[str, Dict[str, Any]]" = collections.OrderedDict()
_EPISODES_KEPT = 500


def _remember(gen: str, info: Dict[str, Any]) -> None:
    with _lock:
        _episodes[gen] = info
        _episodes.move_to_end(gen)
        while len(_episodes) > _EPISODES_KEPT:
            _episodes.popitem(last=False)


def tried(generation_id: str) -> bool:
    """The reply was written with a setting the controller was trying."""
    got = _episodes.get(generation_id or "")
    return bool(got and got.get("explored"))


def unsure_of(generation_id: str) -> Optional[float]:
    """How unsure the policy was about this reply (shadow or on), or None."""
    got = _episodes.get(generation_id or "")
    u = got.get("unsure") if got else None
    return float(u) if isinstance(u, (int, float)) else None


def unsure_line(q: float = 0.75) -> Optional[float]:
    """The ``q`` quantile of the recent replies' unsureness (the replies
    worth a question are those above it), or None with fewer than ten."""
    vals = sorted(float(v["unsure"]) for v in list(_episodes.values())
                  if isinstance(v.get("unsure"), (int, float)))
    if len(vals) < 10:
        return None
    return vals[min(len(vals) - 1, int(q * len(vals)))]


# ── the background learner ────────────────────────────────────────────

_queue: Deque[Dict[str, Any]] = collections.deque()
_worker: Optional[threading.Thread] = None
_worker_lock = threading.Lock()
_heard: set = set()
_words: List[str] = []
WAIT = 0.05


def _context_for(name: str, ctx: Dict[str, Any], engine: Optional[str]) -> Any:
    """The per-reply context: ``features``' for the six families, T.6's
    ``voice_features`` (with the voice's measures, ``ctx["voice"]``) for
    the two that ask for a voice."""
    if name in knobs.VOICE_TASKS:
        from src.ai.sampling import voice_features
        return voice_features.context(
            name, measures=ctx.get("voice"), engine=engine or "mlx",
            max_tokens=int(ctx.get("max_tokens") or 0), prompt=str(ctx.get("prompt") or ""),
            kind=str(ctx.get("kind") or "written"), version=tuple(ctx.get("version") or (1, 1)))
    return features.context({"task": name, "max_tokens": int(ctx.get("max_tokens") or 0),
                             "prompt": str(ctx.get("prompt") or ""),
                             "kind": str(ctx.get("kind") or "written"),
                             "version": tuple(ctx.get("version") or (1, 1))},
                            engine=engine or "mlx")


def reward_config(task: Any) -> Any:
    """The reward the learner scores an episode with: T.6's two voice
    families keep no length band (an interview asks for no length; the
    voice goal is not the plan's)."""
    from src.ai.sampling.reward import RewardConfig
    if knobs.task_name(task) in knobs.VOICE_TASKS:
        return RewardConfig(length_band_weight=0.0)
    return RewardConfig()


def ended(choice: Optional[Choice], generation: str, obs: Any, verdict: Any,
          gauges: Optional[Dict[str, Any]] = None, *, max_tokens: int = 0) -> None:
    """``capture.end`` logged an episode: remember what it was written
    with, and give it to the learner (only for an entry in shadow or on)."""
    try:
        if choice is None or not generation or choice.mode not in LEARNED_MODES:
            return
        c = choice.context
        if c is None:
            c = [float(x) for x in features.context(list(obs), engine=choice.engine)]
        info = {"task": choice.task, "engine": choice.engine, "model": choice.model,
                "key": choice.key, "run": choice.run, "mode": choice.mode, "c": list(c),
                "levels": list(choice.levels), "explored": choice.explored,
                "unsure": choice.unsure,
                "segmented": bool(choice.segments == "on" and choice.plan is not None
                                  and choice.plan.steps > 1)}
        _remember(generation, info)
        g = gauges or {}
        b = baseline_of(choice.run)
        r_end, _parts = reward_config(choice.task).end(
            verdict, length_ratio=float(g.get("length_ratio") or 0.0),
            finished=bool(g.get("finished", 1.0)), b=b if b is not None else 0.0)
        score = float(getattr(verdict, "score", 0.0) or 0.0)
        _put({"kind": "episode", "generation": generation, "r": float(r_end), "v": score,
              **info})
    except Exception as e:                                   # noqa: BLE001
        print(f"[sampling controller] not learned ({type(e).__name__})")


def heard(generation_id: str, answer: Any = None, *, signal: str = "") -> None:
    """A later answer (``log.join_human``) or weak signal (``log.signal``)
    on a logged episode: to the learner, once each."""
    try:
        if not generation_id:
            return
        what = f"signal:{signal}" if signal else "answer"
        mark = (generation_id, what)
        with _lock:
            if mark in _heard:
                return
            _heard.add(mark)
        if signal:
            from src.ai.sampling.reward import SIGNAL_WORTH
            worth = SIGNAL_WORTH.get(signal)
            if worth is None:
                return
            item = {"kind": "answer", "generation": generation_id, "h": float(worth),
                    "label": signal, "weight": SIGNAL_WEIGHT}
        else:
            from src.ai.sampling.reward import RewardConfig
            if isinstance(answer, str):
                answer = {"label": answer, "worth": log.WORTH.get(answer, 0.0)}
            if not isinstance(answer, dict):
                return
            label = str(answer.get("label") or "")
            if answer.get("all_fine"):
                label = "good"
            item = {"kind": "answer", "generation": generation_id,
                    "h": float(RewardConfig().human(answer)), "label": label, "weight": 1.0}
        _put(item)
    except Exception as e:                                   # noqa: BLE001
        print(f"[sampling controller] answer not learned ({type(e).__name__})")


def _put(item: Dict[str, Any]) -> None:
    global _worker
    _queue.append(item)
    with _worker_lock:
        if _worker is None or not _worker.is_alive():
            _worker = threading.Thread(target=_work, name="sampling-learn", daemon=True)
            _worker.start()


def _work() -> None:
    """Take each queued item in turn, never while a reply is being
    written; end when the queue is empty."""
    while True:
        while busy():
            time.sleep(WAIT)
        try:
            item = _queue.popleft()
        except IndexError:
            return
        try:
            learn(item)
        except Exception as e:                               # noqa: BLE001
            print(f"[sampling controller] learning skipped ({type(e).__name__})")


def drain(timeout: float = 10.0) -> bool:
    """Wait for the learner to finish what is queued (tests, and before the
    app closes). True when nothing is left."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        w = _worker
        if not _queue and (w is None or not w.is_alive()):
            return True
        time.sleep(0.01)
    return not _queue


def _find(generation: str) -> Optional[Dict[str, Any]]:
    """What an episode was written with: in memory, else from the log
    (an answer given after a restart)."""
    got = _episodes.get(generation)
    if got is not None:
        return got
    try:
        for row in log.read().steps:
            if row.get("generation") != generation:
                continue
            ctl = row.get("controller") or {}
            mode = ctl.get("mode")
            if mode not in LEARNED_MODES:
                return None
            engine = row.get("engine") if row.get("engine") in ("box", "mlx") else None
            if row.get("task") in knobs.VOICE_TASKS:            # T.6: with the voice's measures
                from src.ai.sampling import voice_features
                c = voice_features.context_of_row(row)
            else:
                c = features.context(row["obs"], engine=engine)
            info = {"task": row.get("task"), "engine": engine, "model": row.get("model"),
                    "key": "", "run": ctl.get("run") or "", "mode": mode,
                    "c": [float(x) for x in c], "levels": list(row.get("applied") or
                                                               knobs.TODAY_LEVELS),
                    "explored": bool(ctl.get("explored")), "unsure": ctl.get("unsure")}
            _remember(generation, info)
            return info
    except Exception:                                        # noqa: BLE001
        return None
    return None


def learn(item: Dict[str, Any]) -> bool:
    """One episode (its verifier reward) or one answer into the live
    model's heads; the monitor and the bound after it. False when nothing
    was learned (the tick off, the bound reached, no entry, a refusal)."""
    if not switches.tuning_on():
        return False
    from src.ai.sampling import monitor, policy
    if item.get("kind") == "answer":
        info = _find(str(item.get("generation") or ""))
        if info is None:
            return False
        full = dict(info, **item)
    else:
        full = dict(item)
    run = str(full.get("run") or "")
    if not run:
        return False
    st = _state()
    ek = f"{full.get('task')}|{full.get('engine')}|{full.get('model')}"
    entry = st["entries"].setdefault(ek, {})
    if full.get("mode") != "another":         # T (k): the writer's own try says nothing of the policy
        monitor.record(entry, full)
    learned = False
    with _lock:
        gated = _load_gated(run)
        if isinstance(gated, policy.LinearPolicy) and not entry.get("bound"):
            live = _live.get(run) or policy_for(run)
            if live is gated:                                 # the first update: a copy to learn in
                live = policy.Policy.load(gated_path(run))
                if isinstance(live, policy.LinearPolicy):
                    _set_rho(live)
                    _live[run] = live
            if full.get("segmented"):
                pass        # T.4: settings moved within the reply: for the refit, not this model
            elif isinstance(live, policy.LinearPolicy) and live is not gated:
                if full.get("kind") == "answer":
                    learned = live.model.observe(full["c"], full["levels"], human=full["h"],
                                                 label=full.get("label") or None,
                                                 weight=float(full.get("weight") or 1.0))
                else:
                    learned = live.model.observe(full["c"], full["levels"],
                                                 verifier=full["r"])
                    states = entry.setdefault("states", [])
                    states.append([round(float(x), 5) for x in full["c"]])
                    del states[:-STATES]
                if learned:
                    entry["updates"] = int(entry.get("updates") or 0) + 1
                    entry["since_save"] = int(entry.get("since_save") or 0) + 1
                    if entry["since_save"] >= SAVE_EVERY:
                        if policy.save(live, live_path(run), run=run):
                            entry["since_save"] = 0
                    if _past_bound(live, gated, entry.get("states") or []):
                        entry["bound"] = True
                        policy.save(live, live_path(run), run=run)
                        entry["since_save"] = 0
                        _say(BOUND_WORDS.format(what=_what(full)))
    worse, _why = monitor.check(entry, baseline=_baseline(full, run, entry))
    if worse and full.get("mode") == "on":
        back_to_shadow(full, entry)
    _save_state(st)
    return learned


def _past_bound(live: Any, gated: Any, states: List[List[float]]) -> bool:
    if len(states) < BOUND_LEAST:
        return False
    differ = 0
    for c in states[-STATES:]:
        if tuple(live.act(c).levels) != tuple(gated.act(c).levels):
            differ += 1
    return differ > BOUND * len(states[-STATES:])


def _baseline(full: Dict[str, Any], run: str, entry: Dict[str, Any]) -> Optional[float]:
    """Today's verifier score: shadow's own (40 or more), else T.1's
    baseline file, else what T.3 measured (kept in the gated file)."""
    from src.ai.sampling import monitor
    own = monitor.today_mean(entry)
    if own is not None:
        return own
    try:
        from src.ai.sampling import baseline
        got = baseline.for_task(str(full.get("task")), str(full.get("engine")),
                                str(full.get("model")))
        if got and isinstance(got.get("b"), (int, float)):
            return float(got["b"])
    except Exception:                                        # noqa: BLE001
        pass
    return baseline_of(run)


def back_to_shadow(full: Dict[str, Any], entry: Dict[str, Any]) -> None:
    """The monitor's verdict: the entry to shadow (the writer's word is
    taken back, the day kept), the live model set back to the gated file
    (the live one kept aside as ``_previous``), the status bar told once."""
    from src.ai.sampling import monitor
    run = str(full.get("run") or "")
    key = str(full.get("key") or "")
    if not key:
        key = _key_for(full)
    if key:
        model_setup.to_shadow(key, str(full.get("task")), by_itself=True)
    with _lock:
        _live.pop(run, None)
        try:
            if live_path(run).exists():
                os.replace(live_path(run), previous_path(run))
        except OSError:
            pass
    monitor.sent_back(entry)
    entry["bound"] = False
    entry["since_save"] = 0
    entry["states"] = []
    _say(BACK_WORDS.format(what=_what(full)))


def _key_for(full: Dict[str, Any]) -> str:
    """The setup key of a model the episode named (a server's model: the
    address the chat's model is on)."""
    if full.get("engine") == "mlx":
        return str(full.get("model") or "")
    return ""


# ── what the status bar says once ─────────────────────────────────────

TASK_WORDS = {"chat": "chat replies", "beat": "beats", "rephrase": "rephrasings",
              "revise": "revisions", "script": "script lines", "article": "article paragraphs",
              "spoken": "interview answers", "voiced": "writing in your voice"}   # T.6
BACK_WORDS = "Settings while it writes: back to fixed for {what} (it was doing worse)."
BOUND_WORDS = ("Settings while it writes: a refit is due for {what}. It has learned as far "
               "as it may from what was measured, and keeps what it has.")


def _what(full: Dict[str, Any]) -> str:
    model = str(full.get("model") or "")
    short = model.split("/")[-1]
    return f"{TASK_WORDS.get(str(full.get('task')), str(full.get('task')))} on {short}"


def _say(words: str) -> None:
    with _lock:
        if words not in _words:
            _words.append(words)


def pending_words() -> List[str]:
    """What the status bar should say, once each (taken off the list)."""
    with _lock:
        out = list(_words)
        _words.clear()
    return out


# ── the state beside the log ──────────────────────────────────────────

def _state() -> Dict[str, Any]:
    from src.data import safe_store
    got = safe_store.load(state_path(), {"v": 1, "entries": {}}, expect=dict)
    if not isinstance(got.get("entries"), dict):
        got["entries"] = {}
    return got


def _save_state(st: Dict[str, Any]) -> None:
    from src.data import safe_store
    try:
        state_path().parent.mkdir(parents=True, exist_ok=True)
        safe_store.save(state_path(), st, indent=None)
    except Exception as e:                                   # noqa: BLE001
        print(f"[sampling controller] state not kept ({type(e).__name__})")


def figures(task: str, engine: Optional[str], model: str) -> Dict[str, Any]:
    """For the per-model row: answers and the Good share, tuned and at
    today's settings ({} when nothing was recorded)."""
    from src.ai.sampling import monitor
    try:
        entry = (_state().get("entries") or {}).get(f"{task}|{engine}|{model}") or {}
    except Exception:                                        # noqa: BLE001
        return {}
    return monitor.figures(entry)


def forget() -> None:
    """*Delete what was learned…*: the live models and what each reply was
    written with are dropped from memory (the files go with the log)."""
    drain(5.0)
    _queue.clear()
    with _lock:
        _live.clear()
        _episodes.clear()
        _heard.clear()


def _reset_for_tests() -> None:
    global _worker, _writing
    drain(5.0)
    with _lock:
        _gated.clear()
        _live.clear()
        _ranges.clear()
        _episodes.clear()
        _heard.clear()
        _words.clear()
        _since_try.clear()
        _seq.clear()
    _queue.clear()
    reasons.clear()
    _writing = 0


__all__ = ["Choice", "settings_for", "applied", "run", "writing", "ended", "heard", "learn",
           "tried", "unsure_of", "unsure_line", "pending_words", "drain", "figures",
           "policy_for", "gated_path", "live_path", "previous_path", "state_path",
           "out_of_range", "back_to_shadow", "reasons", "POLICY_DIR"]

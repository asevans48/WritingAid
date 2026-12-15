"""A reply written in segments, with the per-segment policy between them
(piece T.4, step 7).

For a gate entry with ``"segments"`` (``gate.Entry.segments``) on an
engine that can change its settings within a reply (this computer's MLX
model), the controller (``controller.settings_for``) puts a :class:`Plan`
on the thread for that one request (``controller.applied``), and the
engine's call line (``llm_client._generate_mlx_loaded``) writes the reply
through :func:`write` instead of in one call:

* the first segment at the choice's levels (T.3's per-reply choice when
  the entry is on; today's in shadow);
* then 48 tokens a segment, the policy asked between segments
  (``seq.SegPolicy.act``), **the limiter** (one level a segment, a dwell
  of one) **and the shield** (``reward.Shield``) on, as in training;
* **in shadow** every segment is written at today's settings (one open
  generation, so the text is as today's), and what the policy and the
  shield would have done is only counted;
* **Cancel** (:func:`cancel`, or the worker thread's interruption being
  requested) stops at the next segment, keeping what was written;
* **if the segmented path fails part-way** (the engine raises), what was
  written is kept and the rest is written at today's settings by the
  caller's ``fallback(prompt_so_far, tokens_left)``; if the policy fails,
  the remaining segments are written at today's settings;
* each segment's tokens, log-probabilities and entropies go to the
  recording (``capture``), so the episode is logged as before, with the
  counts in its ``controller`` field (``Plan.fields``).

Inside the existing background thread and M.1's lock (``MlxEngine`` takes
it unless the caller holds it). No Qt (the interruption check imports Qt
only if it is already loaded), no Gymnasium, no PyTorch.
"""

from __future__ import annotations

import contextlib
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

from src.ai.sampling import knobs

SEGMENT_TOKENS = 48

_local = threading.local()
_active: Dict[int, "Plan"] = {}
_active_lock = threading.Lock()


@dataclass
class Plan:
    """One segmented reply: what to start with and what happened."""
    mode: str                                   # "shadow" | "on"
    policy: Any                                 # seq.SegPolicy (or anything with act(obs))
    task: str = "chat"
    first: Tuple[int, ...] = knobs.TODAY_LEVELS  # the first segment's levels (on)
    base_temperature: float = 0.7
    max_tokens: int = 0
    prompt: str = ""                            # the writer's message (for the copy gauge)
    usual_speed: float = 0.0
    run: str = ""
    cancelled: bool = False
    # what happened
    steps: int = 0
    moves: int = 0
    reversals: int = 0
    shielded: int = 0
    would_moves: int = 0                        # shadow: levels the policy would have moved
    would_shield: int = 0
    fell_back: bool = False
    policy_failed: bool = False
    stopped: bool = False                       # cancelled at a segment
    applied: List[Tuple[int, ...]] = field(default_factory=list)

    def fields(self) -> Dict[str, Any]:
        """For the log line's ``controller`` field (numbers and short names only)."""
        out: Dict[str, Any] = {"segments": self.mode, "steps": self.steps,
                               "moves": self.moves, "reversals": self.reversals,
                               "shielded": self.shielded}
        if self.mode == "shadow":
            out.update(would_moves=self.would_moves, would_shield=self.would_shield)
        for k in ("fell_back", "policy_failed", "stopped"):
            if getattr(self, k):
                out[k] = True
        return out


def current() -> Optional[Plan]:
    """The plan for this thread's request, or ``None`` (write as before)."""
    return getattr(_local, "plan", None)


@contextlib.contextmanager
def planned(plan: Optional[Plan]) -> Iterator[Optional[Plan]]:
    """``plan`` on this thread while the block runs (nothing with None)."""
    if plan is None:
        yield None
        return
    before = current()
    _local.plan = plan
    with _active_lock:
        _active[threading.get_ident()] = plan
    try:
        yield plan
    finally:
        _local.plan = before
        with _active_lock:
            if _active.get(threading.get_ident()) is plan:
                del _active[threading.get_ident()]


def cancel(thread_id: Optional[int] = None) -> bool:
    """Stop the segmented reply on ``thread_id`` (every one when None) at
    its next segment. True when one was running."""
    with _active_lock:
        plans = list(_active.values()) if thread_id is None else \
            [p for t, p in _active.items() if t == thread_id]
    for p in plans:
        p.cancelled = True
    return bool(plans)


def _interrupted() -> bool:
    """The worker's thread was asked to stop (Qt, only if already loaded)."""
    qt = sys.modules.get("PyQt6.QtCore")
    if qt is None:
        return False
    try:
        th = qt.QThread.currentThread()
        return bool(th is not None and th.isInterruptionRequested())
    except Exception:                                        # noqa: BLE001
        return False


def write(plan: Plan, engine: Any, request: Any, *, max_tokens: int,
          fallback: Optional[Callable[[str, int], str]] = None, seed: int = 0,
          on_segment: Optional[Callable[[Any], None]] = None) -> str:
    """The reply, written segment by segment (see the module's note).
    ``request`` is what ``engine.start`` takes (``{"prompt": …}``);
    ``fallback(text_so_far, tokens_left)`` writes the rest at today's
    settings if the engine fails part-way. ``on_segment(segment)`` is
    told each segment as it is written (the recording)."""
    from src.ai.sampling import telemetry
    from src.ai.sampling.reward import MoveHistory, RewardConfig, Shield
    cfg = RewardConfig()
    shield, history = Shield(cfg), MoveHistory(cfg.reversal_window)
    limiter = knobs.Limiter(knobs.TODAY_LEVELS)
    gauges = telemetry.Telemetry(plan.task, max_tokens=int(max_tokens), prompt=plan.prompt,
                                 engine=getattr(engine, "gauge_engine", "mlx"),
                                 usual_speed=plan.usual_speed)
    gauges.applied = knobs.TODAY_LEVELS
    first_levels = tuple(plan.first) if plan.mode == "on" else knobs.TODAY_LEVELS
    text = ""
    today_rest = False
    started = False
    try:
        engine.start(request, int(seed))
        started = True
        while True:
            if plan.cancelled or _interrupted():
                plan.stopped = True
                break
            first = gauges.segments == 0
            before = limiter.current
            if first:
                target = first_levels
            elif today_rest:
                target = knobs.TODAY_LEVELS
            else:
                try:
                    step = plan.policy.act(gauges.obs())
                    target = tuple(step.target)
                except Exception:                            # noqa: BLE001
                    plan.policy_failed = True
                    today_rest = True
                    target = knobs.TODAY_LEVELS
                if plan.mode == "shadow":
                    plan.would_moves += sum(1 for a, b in zip(target, before) if a != b)
                    target = before                         # shadow: today's, held
            applied, moves = limiter.apply(target, first=first)
            if today_rest and not first:
                applied = knobs.TODAY_LEVELS                # the rest at today's settings
                moves = limiter.override(applied)
            elif not first and shield.due(gauges):
                if plan.mode == "on":
                    up = shield.recover(before)
                    applied = tuple(up[i] if i in (Shield.TEMPERATURE, Shield.PENALTY)
                                    else applied[i] for i in range(len(knobs.NAMES)))
                    moves = limiter.override(applied)
                    plan.shielded += 1
                else:
                    plan.would_shield += 1
                    shield.recover(before)                  # counted, not applied
            plan.reversals += history.add(moves)
            plan.moves += sum(abs(int(m)) for m in moves)
            left = int(max_tokens) - gauges.tokens
            if left <= 0:
                break
            if plan.cancelled or _interrupted():            # asked while the policy was asked
                plan.stopped = True
                break
            try:
                seg = engine.write(knobs.settings_of(applied, plan.base_temperature),
                                   min(SEGMENT_TOKENS, left))
            except Exception:                                # noqa: BLE001
                plan.fell_back = True
                if fallback is not None:
                    try:
                        text += fallback(text, max(0, int(max_tokens) - gauges.tokens)) or ""
                    except Exception:                        # noqa: BLE001
                        pass
                break
            n0 = gauges.tokens
            gauges.add(seg, applied=applied, moves=moves, dwell=limiter.dwell)
            plan.steps += 1
            plan.applied.append(tuple(applied))
            text += seg.text or ""
            if on_segment is not None:
                try:
                    on_segment(seg)
                except Exception:                            # noqa: BLE001
                    pass
            if seg.finished or seg.finish_reason == "length" or gauges.tokens == n0 \
                    or gauges.tokens >= int(max_tokens):
                break
    except Exception:                                        # noqa: BLE001
        # the engine could not start: the whole reply at today's settings
        plan.fell_back = True
        if not text and fallback is not None:
            text = fallback("", int(max_tokens)) or ""
    finally:
        if started:
            try:
                engine.close()
            except Exception:                                # noqa: BLE001
                pass
    return text


def run_mlx(plan: Plan, model: Any, tokenizer: Any, prompt: str, max_tokens: int, *,
            model_id: str = "", fallback: Optional[Callable[[str, int], str]] = None,
            engine: Any = None) -> str:
    """The call line's way in on this computer: ``prompt`` is the full
    templated prompt; each segment goes to the recording (if any)."""
    from src.ai.sampling import capture, engines
    eng = engine or engines.MlxEngine(model, tokenizer, model_id=model_id)
    rec = capture.active()

    def keep(seg: Any) -> None:
        if rec is not None:
            rec.passes.append(capture.Pass("mlx", list(seg.tokens or []) or None,
                                           list(seg.logprobs or []) or None,
                                           list(seg.entropies or []) or None,
                                           dict(seg.timings or {}),
                                           "length" if seg.finish_reason == "length" else
                                           ("stop" if seg.finished else "")))

    def rest(so_far: str, left: int) -> str:
        if fallback is None or left <= 0:
            return ""
        return fallback(prompt + so_far, left)

    t0 = time.perf_counter()
    text = write(plan, eng, {"prompt": prompt}, max_tokens=max_tokens, fallback=rest,
                 on_segment=keep)
    if rec is not None and rec.passes:                      # the whole reply's finish, last
        last = rec.passes[-1]
        if not last.finish:
            last.finish = "stop"
    plan.seconds = time.perf_counter() - t0                  # type: ignore[attr-defined]
    return text


__all__ = ["Plan", "current", "planned", "cancel", "write", "run_mlx", "SEGMENT_TOKENS"]

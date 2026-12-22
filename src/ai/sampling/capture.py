"""Keeping numbers about a generation, at today's settings (piece T.1).

The call lines that log a reply, the chat's first:

* :func:`start` (before the request): a :class:`Recording` for this
  thread, or ``None`` when nothing may be logged (``log.may_log``) or the
  task is of the exact family. With ``None`` nothing below does anything
  and every request is byte for byte today's.
* The engines' call lines in ``llm_client`` and ``task_server``:
  :func:`new_call` (each ``generate_text``: the reply is the last call's
  passes), :func:`request_extra` (``{"logprobs": true}`` on the box
  while recording, never at temperature 0, which the box refuses),
  :func:`note_reply` (the box's tokens, log-probabilities, timings and
  finish), :func:`mlx_kwargs` and :func:`mlx_generate` (this computer:
  the repetition penalty as a logits processor; the tokens, the model's
  own log-probabilities and true entropy).
* :func:`end` (after the reply): one one-step episode in the log: the
  task, *today*'s levels with probability 1, the gauges, the verifier's
  verdict. Returns the generation's id, for ``log.join_human`` later.

Nothing here ever breaks a generation: every error is swallowed.

No Qt.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional

from src.ai.sampling import knobs, log

_local = threading.local()


@dataclass
class Pass:
    engine: str
    tokens: Optional[List[str]] = None
    logprobs: Optional[List[float]] = None
    entropies: Optional[List[float]] = None
    timings: Dict[str, float] = field(default_factory=dict)
    finish: str = ""


@dataclass
class Recording:
    task: str
    project: Any = None
    episode: str = ""
    generation: str = ""
    started: float = 0.0
    passes: List[Pass] = field(default_factory=list)
    calls: int = 0


def start(task: str, project: Any = None) -> Optional[Recording]:
    """Begin recording this thread's next reply, or ``None``."""
    try:
        _local.rec = None
        if knobs.family(task) != "prose" or not log.may_log(project):
            return None
        rec = Recording(task=knobs.task_name(task), project=project, episode=log.new_id(),
                        generation=log.new_id(), started=time.time())
        _local.rec = rec
        return rec
    except Exception:                                        # noqa: BLE001
        return None


def active() -> Optional[Recording]:
    return getattr(_local, "rec", None)


def stop() -> None:
    _local.rec = None


def new_call() -> None:
    rec = active()
    if rec is not None:
        rec.calls += 1
        rec.passes = []


def request_extra(temperature: float) -> Dict[str, Any]:
    """What a box request adds while recording: the log-probabilities."""
    try:
        if active() is not None and float(temperature or 0) > 0:
            return {"logprobs": True}
    except Exception:                                        # noqa: BLE001
        pass
    return {}


def note_reply(data: Any) -> None:
    """Keep the box's figures for one pass of the reply being recorded."""
    rec = active()
    if rec is None or not isinstance(data, dict):
        return
    try:
        first = (data.get("choices") or [{}])[0] or {}
        content = ((first.get("logprobs") or {}).get("content")) or []
        tokens = [str(c.get("token", "")) for c in content if isinstance(c, dict)]
        lps = [float(c["logprob"]) for c in content
               if isinstance(c, dict) and isinstance(c.get("logprob"), (int, float))]
        t = data.get("timings") or {}
        timings: Dict[str, float] = {}
        if isinstance(t, dict):
            timings = {"prompt_ms": float(t.get("prompt_ms") or 0.0),
                       "predicted_ms": float(t.get("predicted_ms") or 0.0),
                       "tokens_per_s": float(t.get("predicted_per_second") or 0.0)}
            pn, cn = float(t.get("prompt_n") or 0.0), float(t.get("cache_n") or 0.0)
            timings["cache_share"] = cn / (pn + cn) if pn + cn > 0 else 0.0
        rec.passes.append(Pass("box", tokens or None,
                               lps if lps and len(lps) == len(content) else None, None,
                               timings, str(first.get("finish_reason") or "")))
    except Exception:                                        # noqa: BLE001
        pass


# ── this computer ─────────────────────────────────────────────────────

def mlx_kwargs(sampling: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The repetition penalty as MLX's logits processor, when a caller
    set one in ``LLMClient.sampling``; ``{}`` otherwise (the call is then
    exactly as before)."""
    rp = (sampling or {}).get("repetition_penalty")
    if rp is None or float(rp) == 1.0:
        return {}
    from mlx_lm.sample_utils import make_logits_processors
    return {"logits_processors": make_logits_processors(repetition_penalty=float(rp))}


def mlx_generate(model: Any, tokenizer: Any, prompt: str, max_tokens: int, sampler: Any,
                 extra: Dict[str, Any]) -> str:
    """``mlx_lm.generate``'s text, read token by token through
    ``stream_generate`` so the recording keeps each token, its
    log-probability (the model's own) and the entropy of the whole
    distribution."""
    import mlx.core as mx
    from mlx_lm import stream_generate
    rec = active()
    text, tokens, lps, ents = "", [], [], []
    finish, tps, prompt_tps, prompt_n = "", 0.0, 0.0, 0
    t0 = time.perf_counter()
    for r in stream_generate(model, tokenizer, prompt, max_tokens=max_tokens, sampler=sampler,
                             **extra):
        text += r.text
        if r.finish_reason is None or r.text:
            try:
                lp = r.logprobs
                tokens.append(r.text)
                lps.append(float(lp[r.token].item()))
                ents.append(float((-(mx.exp(lp) * lp).sum()).item()))
            except Exception:                                # noqa: BLE001
                pass
        finish = r.finish_reason or finish
        tps, prompt_tps, prompt_n = r.generation_tps, r.prompt_tps, r.prompt_tokens
    if rec is not None:
        total = (time.perf_counter() - t0) * 1000.0
        p_ms = 1000.0 * prompt_n / prompt_tps if prompt_tps else 0.0
        rec.passes.append(Pass("mlx", tokens or None, lps or None, ents or None,
                               {"prompt_ms": p_ms, "predicted_ms": max(0.0, total - p_ms),
                                "tokens_per_s": float(tps or 0.0), "cache_share": 0.0},
                               finish or ""))
    return text


# ── the episode ───────────────────────────────────────────────────────

def _engine_of(llm: Any, rec: Recording) -> str:
    if rec.passes:
        return rec.passes[-1].engine
    prov = str(getattr(getattr(llm, "provider", None), "value", "") or "")
    return "mlx" if "mlx" in prov else "box"


def _model_of(llm: Any) -> str:
    name = ""
    for attr in ("model", "model_name"):
        v = getattr(llm, attr, None)
        if isinstance(v, str) and v:
            name = v
            break
    if not name:
        cfg = getattr(llm, "hf_config", None)
        name = str(getattr(cfg, "model_id", "") or "")
    name = "".join(c for c in name if not c.isspace())
    return name[-log.MAX_STRING:] or "unknown"


def end(rec: Optional[Recording], text: str, *, llm: Any = None, temperature: float = 0.7,
        max_tokens: int = 0, prompt: str = "", names: Optional[Iterable[str]] = None,
        quoted: Iterable[str] = (), finish: str = "", kind: str = "written",
        choice: Any = None, version: Any = (1, 1), **check_context: Any) -> str:
    """Log the reply as a one-step episode at today's settings. Returns
    the generation's id ("" when nothing was logged).

    T.5: ``choice`` (``controller.Choice``) says what it was written
    with: in shadow today's settings and the policy's choice beside them;
    on, the policy's levels with their probability. Without one (or with
    today's), the line is as T.1 wrote it, with ``controller`` added only
    when the controller ran."""
    try:
        if rec is None or active() is not rec:
            return ""
        from src.ai.sampling import telemetry, verify
        engine = _engine_of(llm, rec)
        model = _model_of(llm)
        passes = rec.passes
        def joined(attr: str) -> Optional[list]:
            got = [getattr(p, attr) for p in passes]
            if not got or any(g is None for g in got):
                return None
            return [x for g in got for x in g]
        timings = dict(passes[-1].timings) if passes else {}
        finish = finish or (passes[-1].finish if passes else "")
        point = knobs.today(rec.task, model, temperature)
        usual = 0.0
        try:
            from src.ai import server_profiles
            url = str(getattr(llm, "server_url", "") or "")
            if url:
                usual = float((server_profiles.model(url, model) or {}).get("write_tps") or 0.0)
        except Exception:                                    # noqa: BLE001
            usual = 0.0
        if names is None:                                    # the project's people and places
            try:
                from src.ai.rewrite_quality import known_names_for
                names = known_names_for(rec.project) if rec.project is not None else []
            except Exception:                                # noqa: BLE001
                names = []
        private: List[str] = []
        try:
            from src.ai import privacy
            private = privacy.terms(rec.project)
        except Exception:                                    # noqa: BLE001
            private = []
        gauges = telemetry.Telemetry(rec.task, max_tokens=max_tokens, prompt=prompt,
                                     names=names, quoted=quoted, kind=kind, engine=engine,
                                     usual_speed=usual, private=private,
                                     version=tuple(version or (1, 1)))
        seg = telemetry.Segment(text=text or "", tokens=joined("tokens"),
                                logprobs=joined("logprobs"), entropies=joined("entropies"),
                                finished=finish != "length", finish_reason=finish or "stop",
                                timings=timings)
        used = tuple(getattr(choice, "levels", None) or point.levels)   # T.5: what was applied
        gauges.add(seg, applied=used, moves=(0,) * len(knobs.NAMES),
                   dwell=(0,) * len(knobs.NAMES))
        verdict = verify.verify(rec.task, text or "", project=rec.project, finish=finish,
                                private=private, **check_context)
        values = gauges.values()
        ran = choice is not None and getattr(choice, "mode", "today") in ("shadow", "on", "another")
        line = {
            "episode": rec.episode, "generation": rec.generation, "step": 0,
            "engine": engine, "model": model, "task": rec.task, "family": "prose",
            "obs_version": telemetry.OBS_VERSION, "obs": gauges.obs(),
            "gauges": {k: values[k] for k in GAUGES_KEPT},
            "target": list(point.levels), "applied": list(point.levels),
            "today": list(point.levels), "temperature": point.base_temperature,
            "propensity": 1.0, "policy": "today", "shielded": False,
            "reward": None, "reward_parts": {}, "next_obs": None,
            "terminated": finish != "length", "truncated": finish == "length",
            "verdict": verdict.as_dict(), "set": None, "version": 1,
        }
        if choice is not None:                               # T.5: what the controller said, and why
            line["controller"] = choice.log_fields()
        if check_context.get("voice") is not None:           # T.6: the voice asked for, as numbers
            from src.ai.sampling import voice_goal
            vt = check_context["voice"]
            line["voice"] = voice_goal.log_fields(vt, voice_goal.term(vt, text or ""))
        if ran:                                              # T.5: the controller's part
            line.update(target=list(used), applied=list(used),
                        propensity=float(choice.probability), policy=choice.policy)
            if tuple(version or (1, 1)) != (1, 1):
                line["version"] = int(tuple(version)[0])
        written = log.write(line, rec.project)
        if written and ran:
            from src.ai.sampling import controller
            controller.ended(choice, rec.generation, line["obs"], verdict,
                             {k: values[k] for k in GAUGES_KEPT}, max_tokens=max_tokens)
        return rec.generation if written else ""
    except Exception as e:                                   # noqa: BLE001
        print(f"[sampling] the reply was not logged ({type(e).__name__})")
        return ""
    finally:
        if rec is not None and active() is rec:
            stop()


#: The named gauges kept beside the vector, for the baseline and reports.
GAUGES_KEPT = ("has_logprobs", "surp_mean", "surp_spread", "surp_certain", "has_entropy",
               "ent_mean", "distinct2", "distinct3", "rep4", "copied", "loop",
               "length_ratio", "finished", "speed_ratio", "stock_per_100")


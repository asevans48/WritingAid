"""The Voice profiling model (piece V.6).

One task in Settings ▸ Per-Task Models, "Voice profiling"
(``model_for_voice``), for the three voice jobs:

* naming the voice groups (V.3, ``voice_naming``);
* the Critique's voice reading (``voice_profile``, kept in the readiness
  file's ``"voice"`` section) and the voice checks the model judges in the
  readiness checks (:data:`VOICE_CHECKS`);
* the model-made voice profiles (``voice_profiles``).

**Empty means today's behaviour exactly.** Only the task's own setting
counts (``resolve_task_model("voice")`` with ``source == "task"``): with
it empty (or pointing at a model that is gone), naming uses the Rephrase
model as V.3 does and the Critique's voice work uses the Critique model;
the General task's model does not take over these jobs. Nothing is built
and no call changes.

The model can be any kind, including the task's own server
(``task_server``). A server that doesn't answer hands over to the job's
model of today (the Rephrase model for names and profiles, the Critique
model for the Critique's voice work), and the writer is told once.

**Not fighting the local model.** A server holds no weights and never
takes the on-device model lock (``voice_naming.ask`` takes it only for
an on-device model). An on-device Voice profiling model is never loaded
for background work (names, automatic profiles): it is used only when it
is already in memory, as V.3 did for the Rephrase model. Loading one for
the Critique or when the writer asks goes through the app's model cache,
which keeps to ``max_loaded_models``.
"""

from __future__ import annotations

import threading
from typing import Any, Callable, Dict, Optional, Sequence

TASK = "voice"
# Readiness checks about voice that a model judges: judged with the Voice
# profiling model when it is set (checklist section 3 asks whether more
# belong here).
VOICE_CHECKS: Sequence[str] = ("dialogue_fit",)

_lock = threading.Lock()
_clients: Dict[Any, Any] = {}


def resolved() -> Dict[str, Any]:
    """``resolve_task_model("voice")`` when the task's own setting resolves,
    else {} (empty: today's models)."""
    try:
        from src.config.creativeos_config import get_creativeos_config
        cfg = get_creativeos_config()
        if not (cfg.get("model_for_voice", "") or "").strip():
            return {}
        res = cfg.resolve_task_model(TASK) or {}
        return res if res.get("source") == "task" else {}
    except Exception:
        return {}


def configured() -> bool:
    return bool(resolved())


def _spec_key(res: Dict[str, Any]) -> str:
    try:
        from src.config.creativeos_config import get_creativeos_config
        return (get_creativeos_config().get("model_for_voice", "") or "").strip()
    except Exception:
        return ""


def local_model_id(res: Optional[Dict[str, Any]] = None) -> str:
    """The on-device model id the Voice profiling model is, "" for a cloud
    or server model."""
    res = resolved() if res is None else res
    spec = res.get("spec") or {}
    kind = spec.get("kind", "")
    if kind == "trained":
        return (res.get("trained_model") or {}).get("path", "") or ""
    if kind in ("hf", "mlx", "local"):
        return spec.get("model_id", "") or ""
    return ""


def _resident(model_id: str) -> bool:
    try:
        from src.ai import voice_naming
        return voice_naming._resident(model_id)
    except Exception:
        return False


def _get(job: str, fallback: Callable[[], Any], allow_load: bool = True):
    """The Voice profiling model for one job, built once per setting. A
    server client is built per job (its fallback is the job's model of
    today); an on-device one is shared by every job (its weights once)."""
    res = resolved()
    if not res:
        return None
    key = _spec_key(res)
    local = local_model_id(res)
    if local and not allow_load and not _resident(local):
        return None
    kind = (res.get("spec") or {}).get("kind", "")
    cache_key = (key, job if kind == "server" else "")
    with _lock:
        if cache_key in _clients:
            return _clients[cache_key]
    from src.ai.task_llm import build_task_llm_override
    try:
        llm = build_task_llm_override(TASK, fallback=fallback)
    except Exception as e:
        print(f"[voice model] not built: {e}")
        llm = None
    with _lock:
        if llm is not None:
            for k in [k for k in _clients if k[0] != key]:
                _clients.pop(k, None)          # the setting changed: drop the old ones
            _clients[cache_key] = llm
    return llm


def forget() -> None:
    """Drop the built clients (tests; after Settings change)."""
    with _lock:
        _clients.clear()


def for_critique(critique_llm: Any) -> Any:
    """The model for the Critique's voice reading and voice checks: the
    Voice profiling model when set, else ``critique_llm`` (today's)."""
    if critique_llm is None or not configured():
        return critique_llm
    llm = _get("critique", lambda: critique_llm)
    return llm if llm is not None else critique_llm


def for_background(fallback: Callable[[], Any], allow_load: bool = False):
    """The Voice profiling model for naming groups and profiles, or None
    when it is not set (the caller then uses today's model) or is an
    on-device model not in memory (``allow_load`` is True when the writer
    asked)."""
    if not configured():
        return None
    return _get("background", fallback, allow_load=allow_load)


def model_name(llm: Any) -> str:
    for attr in ("model", "model_name", "model_id"):
        v = getattr(llm, attr, None)
        if isinstance(v, str) and v:
            return v
    return type(llm).__name__ if llm is not None else ""


def batches(by_stage: Dict[str, list], llm: Any):
    """The readiness judge's requests, ``[(stage, specs, model)]``: one per
    stage with ``llm``, as today; with the Voice profiling model set, the
    voice checks of each stage go in a request of their own to it."""
    voice = for_critique(llm) if configured() else llm
    out = []
    for stage, specs in by_stage.items():
        if voice is llm:
            out.append((stage, specs, llm))
            continue
        rest = [s for s in specs if s.name not in VOICE_CHECKS]
        mine = [s for s in specs if s.name in VOICE_CHECKS]
        if rest:
            out.append((stage, rest, llm))
        if mine:
            out.append((stage, mine, voice))
    return out

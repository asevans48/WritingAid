"""The per-model row: "Settings while it writes: Fixed · Tuned" (piece T.5).

Rule 2: no new page. The row sits in the setup each model already has
(**A server… ▸ Models on this server**, and a model on this computer's
setup on Settings ▸ Models), and is kept with that model's other setup:
its entry in ``model_limits`` (beside its tier and limits, under the same
key: ``server:<address>|<model>`` or the model's id). Three fields, each
written only when the writer (or the monitor) changes it:

* ``sampling``: ``"fixed"`` stops the controller for this model alone;
  absent means *Tuned* (the controller may run where a gate entry allows);
* ``sampling_on``: the tasks the writer turned on for this model
  (question T (g): every entry starts in shadow, and goes on only by the
  writer's word);
* ``sampling_back``: ``{task: "2026-12-14"}``, the day the monitor sent a
  task back to shadow by itself (shown in the row; cleared when the writer
  turns it on again).

:func:`mode` is the one reader: ``(mode, why)`` for a task on a model,
the gate's entry and the writer's word together.

No Qt.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from src.ai.sampling import gate, knobs

FIELD = "sampling"
ON_FIELD = "sampling_on"
BACK_FIELD = "sampling_back"
FIXED = "fixed"
TUNED = "tuned"


def _limits():
    from src.ai import model_limits
    return model_limits


def identity(llm: Any) -> Tuple[Optional[str], str, str]:
    """(engine, model name, setup key) for a built model: the box's engine
    for a server's model, ``mlx`` for one on this computer, None for any
    other (an online model is never gated)."""
    try:
        from src.ai import model_room
        llm = model_room.inner(llm)
    except Exception:                                        # noqa: BLE001
        pass
    prov = getattr(getattr(llm, "provider", None), "value", getattr(llm, "provider", ""))
    prov = prov.lower() if isinstance(prov, str) else ""
    try:
        key = _limits().key_of(llm)
    except Exception:                                        # noqa: BLE001
        key = ""
    if prov == "server":
        return "box", str(getattr(llm, "model", "") or ""), key
    if prov in ("mlx_local",):
        name = str(getattr(getattr(llm, "hf_config", None), "model_id", "") or
                   getattr(llm, "model", "") or "")
        return "mlx", name, key or name
    return None, str(getattr(llm, "model", "") or ""), key


def server_key(url: str, model: str) -> str:
    return _limits().server_key(url, model)


def stored(key: str) -> Dict[str, Any]:
    if not key:
        return {}
    try:
        got = _limits().saved(key)
    except Exception:                                        # noqa: BLE001
        return {}
    return {k: got[k] for k in (FIELD, ON_FIELD, BACK_FIELD) if k in got}


def tuned(key: str) -> bool:
    """*Tuned* unless the writer set this model to *Fixed*."""
    return stored(key).get(FIELD) != FIXED


def turned_on(key: str) -> List[str]:
    got = stored(key).get(ON_FIELD)
    return [str(t) for t in got] if isinstance(got, list) else []


def sent_back(key: str) -> Dict[str, str]:
    got = stored(key).get(BACK_FIELD)
    return {str(k): str(v) for k, v in got.items()} if isinstance(got, dict) else {}


def entries_for(engine: Optional[str], model: str, table: Any = None
                ) -> List[Tuple[str, gate.Entry]]:
    """Every gate entry for this model, the chat's first."""
    tab = gate.ON if table is None else table
    out = []
    for (t, e, m), entry in tab.items():
        if m == model and (engine is None or e == engine) and \
                getattr(entry, "mode", None) in gate.MODES and knobs.family(t) == "prose":
            out.append((t, entry))
    order = {t: i for i, t in enumerate(knobs.ALL_TASKS)}
    return sorted(out, key=lambda te: order.get(te[0], 99))


def mode(task: Any, engine: Optional[str], model: str, key: str = "", table: Any = None,
         setup: Optional[Dict[str, Any]] = None) -> Tuple[Optional[str], str]:
    """("shadow" | "on" | None, why). ``setup`` (the row's pending choice)
    stands in for the stored one."""
    name = knobs.task_name(task)
    if knobs.family(name) != "prose":
        return None, "exact"
    entry = gate.entry(name, model, engine, table)
    if entry is None:
        return None, "not_gated"
    s = stored(key) if setup is None else setup
    if s.get(FIELD) == FIXED:
        return None, "fixed"
    on = s.get(ON_FIELD) if isinstance(s.get(ON_FIELD), list) else []
    if entry.mode == "on" or name in on:
        return "on", ""
    return "shadow", ""


def save(key: str, *, fixed: Optional[bool] = None, on: Optional[List[str]] = None,
         back: Optional[Dict[str, str]] = None) -> bool:
    """Keep the row's choice (only the fields given; only when changed)."""
    if not key:
        return False
    fields: Dict[str, Any] = {}
    if fixed is not None:
        fields[FIELD] = FIXED if fixed else None
    if on is not None:
        fields[ON_FIELD] = sorted(set(on)) or None
    if back is not None:
        fields[BACK_FIELD] = dict(back) or None
    return _limits().set_fields(key, **fields) if fields else True


def turn_on(key: str, task: str) -> bool:
    on = turned_on(key)
    back = sent_back(key)
    back.pop(task, None)
    return save(key, on=on + [task] if task not in on else on, back=back)


def to_shadow(key: str, task: str, by_itself: bool = False) -> bool:
    """Back to shadow: by the writer's word, or by the monitor (then the
    day is kept for the row)."""
    on = [t for t in turned_on(key) if t != task]
    back = sent_back(key)
    if by_itself:
        back[task] = date.today().isoformat()
    return save(key, on=on, back=back)


__all__ = ["identity", "stored", "tuned", "turned_on", "sent_back", "entries_for", "mode",
           "save", "turn_on", "to_shadow", "server_key", "FIXED", "TUNED"]

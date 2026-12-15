"""Where the per-reply policy has passed its gate (piece T.3).

:data:`ON` is a table keyed by ``(task family, engine, model)``; each
entry is an :class:`Entry`: a mode (``"shadow"``: the policy says what it
would do and today's settings are used; ``"on"``: it acts), the policy
file and the run it was learned from. **It is empty until a gate is
passed** (T.3 passed the chat on the box), and is read by nothing in the app until T.5.

* :func:`allowed` ``(task, model, engine=None)``: the controller may run
  for this task and model at all (an entry exists, in shadow or on, and
  the task is of the prose family);
* :func:`mode`: ``"shadow"``, ``"on"`` or ``None``;
* :func:`entry`: the entry itself.

``policy`` names the policy file as ``switches.LEARNED_NAMES`` has it; the
file that passed is the run's own (``runs/sampling/<run>/sampling_policy.npz``
on the computer that ran it). T.5 copies it beside the app's log.

T.3's runs write their results to ``docs/publishing/sampling_runs.md``;
an entry is added here by hand from what that page says passed.

No Qt, NumPy not needed: the app may import it.
"""

from __future__ import annotations

from typing import Any, Dict, NamedTuple, Optional, Tuple

from src.ai.sampling import knobs

MODES = ("shadow", "on")


class Entry(NamedTuple):
    mode: str            # "shadow" or "on"
    policy: str          # the policy file's name, beside the log (switches.LEARNED_NAMES)
    run: str             # the run it was learned from (tier_runs/…, sampling_runs.md)
    segments: bool = False   # T.4: the per-segment policy passed its gate here (in shadow first)
    seq_run: str = ""        # T.4: its file, ``policies/<seq_run>.npz``


#: (task family, engine, model) → Entry. Empty until a gate is passed.
#: 13 Dec (T.3): the chat on the box passed both gates (offline DR-PI
#: +0.063 [+0.030, +0.094] over today; live +0.046 [+0.025, +0.066], fewer
#: stock phrases, no part worse: tier_runs/2026-12-13-sampling-fast-chat.json).
#: ``critic`` is the same model behind the proxy as ``fast`` (the same
#: backend, one prompt cache; only the thinking effort differs, and the
#: chat is asked with thinking off), so it takes the same entry. In shadow:
#: the policy's choice is only logged until T.5 and the writer's word.
#: Gemma 4's chat on this computer did not pass offline (DR-PI +0.031
#: [−0.017, +0.080]), but the rules see little in a chat reply (a score of
#: 1.0 in 79% of them), so, as the brief says, it goes into shadow to
#: gather the writer's answers: shadow changes nothing the writer gets.
GEMMA_4 = "mlx-community/gemma-4-26b-a4b-it-4bit"
ON: Dict[Tuple[str, str, str], Entry] = {
    ("chat", "box", "fast"): Entry("shadow", "sampling_policy.npz", "chat-fast"),
    ("chat", "box", "critic"): Entry("shadow", "sampling_policy.npz", "chat-fast"),
    ("chat", "mlx", GEMMA_4): Entry("shadow", "sampling_policy.npz", "chat-gemma-4"),
}


def entry(task: Any, model: str, engine: Optional[str] = None,
          table: Optional[Dict[Tuple[str, str, str], Entry]] = None) -> Optional[Entry]:
    """The entry for this task and model (on ``engine``, or on any engine
    when it is not named), or None."""
    name = knobs.task_name(task)
    if knobs.family(name) != "prose":
        return None
    tab = ON if table is None else table
    for (t, e, m), got in tab.items():
        if t == name and m == model and (engine is None or e == engine) \
                and getattr(got, "mode", None) in MODES:
            return got
    return None


def allowed(task: Any, model: str, engine: Optional[str] = None,
            table: Optional[Dict[Tuple[str, str, str], Entry]] = None) -> bool:
    return entry(task, model, engine, table) is not None


def mode(task: Any, model: str, engine: Optional[str] = None,
         table: Optional[Dict[Tuple[str, str, str], Entry]] = None) -> Optional[str]:
    got = entry(task, model, engine, table)
    return got.mode if got is not None else None


__all__ = ["ON", "Entry", "MODES", "GEMMA_4", "entry", "allowed", "mode"]

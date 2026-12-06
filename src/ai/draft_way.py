"""How a tier writes a beat (piece A.40, 4 Dec).

The writer asked for "the best current way to create the drafts", before
any fine-tuning. A *way* is how one beat's request is framed and sent:

* ``frame``: ``"today"`` (the request as A.23 built it: the voice
  described, short passages of the writer's as examples) or
  ``"continue"`` (the writer's last pages given as text the model has
  already written, the beat's plan before them as a note: the model
  carries on);
* ``examples``: how many times today's room for the writer's own
  passages (1, 2 or 4);
* ``barred``: the words the drafts overuse against the writer named in
  the request, and a version holding one ranked lower;
* ``temps``: the temperature of each version; ``top_p`` and ``min_p``
  sent where the model takes them (``sampling``);
* ``versions``: how many versions of each beat;
* ``again``: the three sentences furthest from the writer written afresh
  in place.

:data:`WAYS` names the eight measured in A.40; :data:`CHOSEN` is the way
each tier uses, set from the measurement (the run is named beside each)
and :data:`TODAY` until a way wins. With no way set the engine is exactly
as before.

No Qt.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Dict, Optional, Tuple


@dataclass(frozen=True)
class Way:
    name: str = "today"
    frame: str = "today"
    examples: int = 1
    barred: bool = False
    temps: Tuple[float, ...] = ()
    top_p: float = 0.0
    min_p: float = 0.0
    versions: int = 0                    # 0: the engine's own number
    again: bool = False

    def sampling(self) -> Dict[str, float]:
        out: Dict[str, float] = {}
        if self.top_p:
            out["top_p"] = self.top_p
        if self.min_p:
            out["min_p"] = self.min_p
        return out


TODAY = Way()
WAYS: Dict[str, Way] = {
    "today": TODAY,
    "continue": Way(name="continue", frame="continue"),
    "more_writer": Way(name="more_writer", examples=4),
    "barred": Way(name="barred", barred=True),
    "sampling": Way(name="sampling", temps=(0.9, 1.0, 1.05), top_p=0.95, min_p=0.05),
    "more_versions": Way(name="more_versions", versions=5),
    "again": Way(name="again", again=True),
}

#: The way each tier writes, once measured (A.40's Outcome names the run).
#: 4 Dec (tier_runs/2026-12-04-ways-box.json, -ways-gemma.json,
#: -ways-gemma-own.json): no way won on the mid tier on both of its models
#: ("continue" on the server's, nothing beyond the noise on Gemma 4), so
#: the mid tier keeps today's way. 5 Dec, the writer read the server's
#: pairs: today four times, continue twice; so it stays.
#: To take continue: CHOSEN["mid"] = WAYS["continue"].
CHOSEN: Dict[str, Way] = {}


def for_tier(tier: str) -> Way:
    return CHOSEN.get(tier, TODAY)


def together(*names: str) -> Way:
    """The ways named, combined (way 7)."""
    out = Way(name="+".join(names))
    for n in names:
        w = WAYS[n]
        out = replace(out, frame=w.frame if w.frame != "today" else out.frame,
                      examples=max(out.examples, w.examples), barred=out.barred or w.barred,
                      temps=w.temps or out.temps, top_p=w.top_p or out.top_p,
                      min_p=w.min_p or out.min_p, versions=max(out.versions, w.versions),
                      again=out.again or w.again)
    return out

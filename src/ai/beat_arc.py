"""A told plan's beats in the writer's order, each on its place in the arc
(6 Dec, the writer's report).

The writer told a chapter's plan in the chat ("Lets plan this chapter.
…") and the Planner showed every beat as rising action, at the same place
on the arc, and not in the order told. The model was never asked for a
stage, and a beat without one became "rising" at 50. So:

* :func:`in_told_order` — the beats sorted by the sentence of the told
  words each one comes from (a model may move a beat; the writer's order
  wins). A beat that matches no sentence stays after the one before it.
* :func:`shape` — each beat's stage and place on the arc, in order and
  never back: exposition, rising, **one** climax, falling, resolution.
  A stage the model gave is kept where it fits that order; the rest is
  filled by plain rules (:func:`climax_at`): the climax is where the
  pressure peaks (an attack, a fall, a reveal; the beat before one that
  starts "he wakes", "later", "back at"), the beats after it fall, and
  the last is where the chapter lands. The places on the arc follow the
  order, inside each stage's band, so the Planner's arc and its
  Auto-Order keep the beats as told.

No Qt; no model.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Sequence

STAGES = ("exposition", "rising", "climax", "falling", "resolution")
_RANK = {s: i for i, s in enumerate(STAGES)}
_ALIASES = {"rising_action": "rising", "rising action": "rising", "falling_action": "falling",
            "falling action": "falling", "denouement": "resolution", "setup": "exposition",
            "set up": "exposition", "set-up": "exposition", "inciting_incident": "rising",
            "inciting incident": "rising", "turn": "climax", "peak": "climax",
            "ending": "resolution", "end": "resolution", "aftermath": "falling"}
#: Where each stage sits on the Planner's arc (0 to 100), as its own
#: defaults place them: exposition 10, rising 35, climax 50 to 55,
#: falling 70 to 75, resolution 90.
BANDS = {"exposition": (2, 18), "rising": (20, 48), "climax": (52, 58),
         "falling": (62, 82), "resolution": (85, 98)}

#: Words of a beat where the pressure peaks.
_PEAK = re.compile(
    r"(?i)\b(?:attack(?:s|ed)?|ambush(?:es|ed)?|behind (?:him|her|them)|grabs?|groans?|"
    r"screams?|fights?|struggles?|chases?|caught|trapped|corner(?:s|ed)|confront(?:s|ed|ation)?|"
    r"shoots?|shot|gun|knife|stab(?:s|bed)?|kill(?:s|ed)?|dies|death|dead|blood|bleed(?:s|ing)?|"
    r"collapses?|faints?|blacks? out|knocked (?:out|down)|falls?|explodes?|explosion|fire|"
    r"reveal(?:s|ed)?|discovers?|the truth|betray(?:s|ed|al)?|kiss(?:es)?|"
    r"breaks? (?:down|in)|storms? (?:in|out)|showdown|face to face|turns on)\b")
#: How a beat after the climax starts.
_AFTER = re.compile(
    r"(?i)^\s*(?:(?:samuel|he|she|they|we|i)\s+)?(?:wakes?|woke|awakens?|comes? to|came to)\b|"
    r"^\s*(?:later|afterwards?|after that|the next (?:day|morning|night)|hours later|"
    r"in the aftermath|back (?:at|in|home)|when (?:he|she|they) (?:wakes?|comes? to))\b")
#: Words of the beat where a chapter lands.
_ENDING = re.compile(r"(?i)\b(?:we end|ends? with|end on|final(?:ly)?|closing|in the end|"
                     r"questions?(?:ing)? whether|wonders?|decides?|realis(?:es|ed)|"
                     r"realiz(?:es|ed)|resolves?|accepts?|promises?)\b")

_STOP = set("""a an the and or but if then so of to in on at by for from with into onto over
under as is are was were be been being he she it they them his her their its this that these
those there here i we you me my our your not no do does did has have had will would can could
should may might must just very more most some any all each every one two who whom whose which
what when where why how about after before while until up down out off again also only own same
than too through during him himself herself themselves itself am doing""".split())


def _s(x: Any) -> str:
    return " ".join(str(x if x is not None else "").split()).strip()


def stage_of(v: Any) -> str:
    """A stage the model named, in the app's words; "" when none."""
    k = _s(v).lower().replace("-", " ")
    k = _ALIASES.get(k, _ALIASES.get(k.replace(" ", "_"), k))
    return k if k in STAGES else ""


def _words(text: str) -> List[str]:
    out = []
    for w in re.findall(r"[A-Za-z][A-Za-z’']*", text or ""):
        w = w.lower().removesuffix("’s").removesuffix("'s").strip("’'")
        if len(w) > 2 and w not in _STOP:
            out.append(w[:6])                      # "yells" and "yelled" alike
    return out


def _beat_text(b: Dict[str, Any]) -> str:
    return " ".join(_s(b.get(k)) for k in ("text", "title", "description", "happens", "outcome"))


def _sentences(text: str) -> List[str]:
    parts = re.split(r"(?:(?<=[.!?…])|(?<=[.!?…][\"”’']))\s+", _s(text))
    return [p for p in parts if p.strip()]


def in_told_order(beats: Sequence[Dict[str, Any]], told: str) -> List[Dict[str, Any]]:
    """The beats sorted by where their words are in ``told``. Each beat's
    place is the sentence it shares the rarest words with (a name used in
    every sentence counts for little); a beat that shares none keeps its
    place after the beat before it. Ties keep the model's order."""
    beats = list(beats)
    sents = [set(_words(s)) for s in _sentences(told)]
    if len(beats) < 2 or not sents:
        return beats
    df: Dict[str, int] = {}
    for s in sents:
        for w in s:
            df[w] = df.get(w, 0) + 1
    keys: List[float] = []
    last = -1.0
    for i, b in enumerate(beats):
        words = set(_words(_beat_text(b)))
        scores = [sum(1.0 / df[w] for w in words & s) for s in sents]
        best = max(scores) if scores else 0.0
        if best >= 1.0:
            # the first sentence that holds most of what the best one does:
            # a beat that tells two sentences sits at the first of them
            at = next(j for j, sc in enumerate(scores) if sc >= 0.75 * best)
            last = float(at) + i / 1000.0
        else:
            last = last + 1 / 1000.0
        keys.append(last)
    order = sorted(range(len(beats)), key=lambda j: (keys[j], j))
    return [beats[j] for j in order]


def climax_at(beats: Sequence[Dict[str, Any]]) -> int:
    """Where the pressure peaks, by plain rules: the beat with most of the
    peak's words, more when the beat after it starts the aftermath ("he
    wakes", "later"); not the first beat, and not the last of four or
    more. With nothing to go on, the beat about two thirds in."""
    n = len(beats)
    if n == 0:
        return -1
    if n == 1:
        return 0
    lo = 1
    hi = n - 2 if n >= 4 else n - 1
    best, at = 0.0, -1
    for i in range(lo, hi + 1):
        text = _beat_text(beats[i])
        score = len(_PEAK.findall(text)) * 1.0
        if i + 1 < n and _AFTER.search(_s(beats[i + 1].get("text") or beats[i + 1].get("title"))
                                       or _s(beats[i + 1].get("description"))):
            score += 2.0
        score += i / (10.0 * n)                        # later wins a tie
        if score > best:
            best, at = score, i
    if at < 0 or best < 1.0:
        at = max(lo, min(hi, int(round((n - 1) * 0.7))))
    return at


def shape(beats: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Each beat with its ``stage`` and ``arc_position``: the model's stage
    where it fits, the rules' where it does not or there is none."""
    out = [dict(b) for b in beats]
    n = len(out)
    if n == 0:
        return out
    given = [stage_of(b.get("stage")) for b in out]
    if n < 3:
        # too few to have a shape of their own: in order, never back
        prev = 0
        for i, b in enumerate(out):
            r = max(prev, _RANK.get(given[i] or "rising", 1))
            b["stage"] = STAGES[r]
            prev = r
        _place(out)
        return out
    climaxes = [i for i, g in enumerate(given) if g == "climax"]
    if len(climaxes) == 1 and climaxes[0] > 0:        # the model's one climax, not the opening
        c = climaxes[0]
    elif len(climaxes) > 1:
        c = max(climaxes, key=lambda i: (len(_PEAK.findall(_beat_text(out[i]))), i))
    else:
        c = climax_at(out)
    any_given = any(given)
    # before the climax: exposition only as the opening, then rising
    opening = True
    for i in range(c):
        g = given[i]
        if g == "exposition" and opening:
            out[i]["stage"] = "exposition"
        elif not any_given and i == 0 and n >= 5:
            out[i]["stage"] = "exposition"
        else:
            out[i]["stage"] = "rising"
            opening = False
    out[c]["stage"] = "climax"
    # after the climax: falling, then resolution to the end
    after = list(range(c + 1, n))
    landed = False
    for i in after:
        g = given[i]
        if landed or g == "resolution":
            out[i]["stage"] = "resolution"
            landed = True
        else:
            out[i]["stage"] = "falling"
    if after and not landed:
        last = after[-1]
        if given[last] != "falling" or _ENDING.search(_beat_text(out[last])):
            out[last]["stage"] = "resolution"
    _place(out)
    return out


def _place(out: List[Dict[str, Any]]) -> None:
    """Places on the arc in order, spread inside each stage's band."""
    groups: Dict[str, List[int]] = {}
    for i, b in enumerate(out):
        groups.setdefault(b["stage"], []).append(i)
    for stage, idx in groups.items():
        lo, hi = BANDS[stage]
        k = len(idx)
        for j, i in enumerate(idx):
            out[i]["arc_position"] = int(math.floor(lo + (hi - lo) * (j + 0.5) / k + 0.5))


def stages_line(beats: Sequence[Dict[str, Any]]) -> Optional[str]:
    """"Rising 1 to 6 · climax 7 · falling 8 · resolution 9" for the reply."""
    if not beats:
        return None
    parts, start = [], 0
    for i in range(1, len(beats) + 1):
        if i == len(beats) or beats[i].get("stage") != beats[start].get("stage"):
            word = beats[start].get("stage") or "rising"
            parts.append(f"{word} {start + 1}" if i - start == 1 else
                         f"{word} {start + 1} to {i}")
            start = i
    out = " · ".join(parts)
    return out[0].upper() + out[1:]

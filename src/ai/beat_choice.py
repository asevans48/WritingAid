"""Choosing a beat among its versions (piece A.23b, 4 Dec; no Qt, no model).

* :func:`rank`: fewest ``fix`` findings, then nearest voice, then fewest
  flat sentences. Used for the version the beat window starts with, for
  **Choose for me**, and when the writer asked to review at the end.
* :func:`bar`: the figures and findings of the beat window's bar, for the
  text on the right (what will be accepted), from the no-model checks.
* :func:`provenance` and :func:`accept`: what is recorded on **Accept
  this beat**: the prose, each paragraph's provenance (taken unchanged
  from a version: the model's; changed by up to a third: changed; more,
  or typed: the writer's), and the version it started from.
* :class:`Waiter`: the engine's ``choose`` when a window chooses. The
  engine's worker waits on it; with no window on screen nothing is
  chosen and the session waits (:meth:`Waiter.choose` returns ("", "")
  when told to stop).
"""

from __future__ import annotations

import difflib
import re
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

WRITERS_FROM = 1 / 3            # a paragraph changed by more than this is the writer's


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _flat_count(v: Any) -> int:
    return sum(1 for f in getattr(v, "findings", []) or [] if getattr(f, "kind", "") == "flat")


def rank(versions: Sequence[Any]) -> List[Any]:
    """The versions, best first."""
    def key(v: Any):
        fixes = sum(1 for f in getattr(v, "findings", []) or [] if getattr(f, "weight", "") == "fix")
        d = getattr(v, "distance", float("nan"))
        return (fixes, d if d == d else 99.0, _flat_count(v))
    return sorted(versions, key=key)


# ── The bar ────────────────────────────────────────────────────────────

CONTINUITY = ("start_state", "contradicts_chapter", "fact", "knows", "unknown_name")
PLOT = ("beat_people", "beat_place", "beat_outcome", "runs_ahead", "setup_due")


@dataclass
class Bar:
    voice: float = float("nan")
    voice_word: str = ""
    continuity: List[Any] = field(default_factory=list)
    plot_have: int = 0
    plot_of: int = 0
    plot: List[Any] = field(default_factory=list)
    payoff: Optional[bool] = None            # on the payoff beat: delivered?
    lines_in: int = 0
    lines_of: int = 0
    lines: List[Any] = field(default_factory=list)
    flat: List[Any] = field(default_factory=list)
    words: int = 0
    planned: int = 0
    fixes: int = 0

    def parts(self, short: bool = False) -> List[Tuple[str, str, bool]]:
        """(key, words, quiet) for each figure: ``quiet`` when it has nothing
        to say. ``short`` gives the shorter whole words."""
        v = ("too short to measure" if self.voice != self.voice
             else f"{self.voice:.2f} {self.voice_word}".strip())
        out = [("voice", f"Voice {v}", False)]
        out.append(("continuity", (f"Facts {len(self.continuity)}" if short
                                   else f"Continuity {len(self.continuity)}"),
                    not self.continuity))
        plot = f"Plot {self.plot_have}/{self.plot_of}" if short else \
            f"Plot {self.plot_have} of {self.plot_of}"
        if self.payoff is False:
            plot += " · payoff not yet"
        out.append(("plot", plot, not self.plot))
        if self.lines_of:
            out.append(("lines", (f"Lines {self.lines_in}/{self.lines_of}" if short
                                  else f"Your lines {self.lines_in} of {self.lines_of}"),
                        self.lines_in == self.lines_of))
        out.append(("flat", f"Flat {len(self.flat)}", not self.flat))
        out.append(("words", (f"{self.words:,}/{self.planned:,} words" if short and self.planned
                              else f"{self.words:,} of {self.planned:,} words" if self.planned
                              else f"{self.words:,} words"), True))
        return out

    def line(self, short: bool = False) -> str:
        return " · ".join(w for _k, w, _q in self.parts(short))

    def findings(self, key: str) -> List[Any]:
        return {"continuity": self.continuity, "plot": self.plot, "lines": self.lines,
                "flat": self.flat}.get(key, [])


def bar(text: str, found: Sequence[Any], *, beat: Any = None, voice: Any = None) -> Bar:
    """The bar for ``text``, from ``found`` (``draft_checks.check`` on it)
    and ``voice`` (``draft_voice.measure`` of it with the chapter so far)."""
    b = Bar(words=len((text or "").split()), planned=int(getattr(beat, "words", 0) or 0))
    if voice is not None:
        b.voice = getattr(voice, "distance", float("nan"))
        from src.ai import draft_voice as dv
        b.voice_word = {dv.YOURS: "yours", dv.CLOSE: "close", dv.NOT_YOURS: "not yours"}.get(
            getattr(voice, "verdict", ""), "")
    for f in found:
        k = getattr(f, "kind", "")
        if k in CONTINUITY:
            b.continuity.append(f)
        elif k in PLOT:
            b.plot.append(f)
        elif k == "own_line":
            b.lines.append(f)
        elif k == "flat":
            b.flat.append(f)
        if getattr(f, "weight", "") == "fix":
            b.fixes += 1
    if beat is not None:
        wanted = len(getattr(beat, "people", []) or []) + (1 if getattr(beat, "place", "") else 0) \
            + (1 if (getattr(beat, "outcome", "") or getattr(beat, "description", "")) else 0)
        missing = sum(1 for f in b.plot if getattr(f, "kind", "") in
                      ("beat_people", "beat_place", "beat_outcome"))
        b.plot_of, b.plot_have = wanted, max(0, wanted - missing)
        b.lines_of = len(getattr(beat, "lines", []) or [])
        b.lines_in = b.lines_of - len(b.lines)
        if getattr(beat, "is_payoff", False):
            b.payoff = not any(getattr(f, "kind", "") == "beat_outcome" for f in b.plot)
    return b


# ── Provenance and Accept ───────────────────────────────────────────────

def _paras(text: str) -> List[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]


def changed_share(a: str, b: str) -> float:
    """How much of ``a`` was changed to make ``b`` (0 the same, 1 all new), by words."""
    wa, wb = a.split(), b.split()
    if not wa and not wb:
        return 0.0
    return 1.0 - difflib.SequenceMatcher(None, wa, wb, autojunk=False).ratio()


def provenance(text: str, versions: Sequence[str]) -> List[Dict[str, Any]]:
    """Each paragraph of ``text``: {text, source ("model", "changed", "writer"),
    version (the index it came from, or None), changed (share)}."""
    out = []
    pool = [(i, p) for i, v in enumerate(versions) for p in _paras(v)]
    for para in _paras(text):
        best, share = None, 1.0
        for i, p in pool:
            c = 0.0 if _s(p) == _s(para) else changed_share(p, para)
            if c < share:
                best, share = i, c
            if c == 0.0:
                break
        source = "model" if share == 0.0 else ("changed" if share <= WRITERS_FROM else "writer")
        out.append({"text": para, "source": source,
                    "version": best if source != "writer" else None,
                    "changed": round(share, 3)})
    return out


def how_made(text: str, versions: Sequence[str]) -> str:
    """"chosen" (a version, unchanged), "assembled" (whole paragraphs from
    several), "edited", or "written" (every paragraph the writer's)."""
    if any(_s(text) == _s(v) for v in versions):
        return "chosen"
    prov = provenance(text, versions)
    if prov and all(p["source"] == "writer" for p in prov):
        return "written"
    if prov and all(p["source"] == "model" for p in prov):
        return "assembled" if len({p["version"] for p in prov}) > 1 else "chosen"
    return "edited"


def accept(session: Any, beat: int, text: str, started_from: str,
           versions: Sequence[str]) -> Dict[str, Any]:
    """Record the accepted beat in the session; returns the record."""
    rec = {"beat": beat, "accepted": text, "how": how_made(text, versions),
           "started_from": started_from, "provenance": provenance(text, versions),
           "versions": list(versions)}
    session.drafts = [d for d in session.drafts or [] if d.get("beat") != beat]
    session.drafts.append(rec)
    return rec


def keep_typing(session: Any, beat: int, text: str) -> None:
    """The right-hand text as it is typed, so closing the window loses nothing."""
    for d in session.drafts or []:
        if d.get("beat") == beat and not d.get("accepted"):
            d["editing"] = text
            return
    session.drafts.append({"beat": beat, "editing": text})


def typed(session: Any, beat: int) -> str:
    for d in session.drafts or []:
        if d.get("beat") == beat and not d.get("accepted"):
            return d.get("editing", "")
    return ""


# ── The engine waits for the window ───────────────────────────────────

class Waiter:
    """The engine's ``choose`` when the writer chooses: the engine's worker
    calls :meth:`choose` and waits; the window calls :meth:`accepted`.
    ``show(beat, versions)`` is called (from the worker) to open or fill the
    window; ``should_stop`` ends the wait with nothing chosen."""

    def __init__(self, show: Callable[[int, List[Any]], None],
                 should_stop: Callable[[], bool] = lambda: False, poll: float = 0.2):
        self.show, self.should_stop, self.poll = show, should_stop, poll
        self._event = threading.Event()
        self._result: Tuple[str, str] = ("", "")
        self.choose_rest = False

    def choose(self, beat: int, versions: List[Any]) -> Tuple[str, str]:
        if self.choose_rest:
            return rank(versions)[0].text, "app"
        self._event.clear()
        self._result = ("", "")
        self.show(beat, versions)
        while not self._event.wait(self.poll):
            if self.should_stop():
                return "", ""
        return self._result

    def accepted(self, text: str, how: str) -> None:
        self._result = (text, how)
        self._event.set()

    def choose_for_me(self, best_text: str) -> None:
        """**Choose for me**: this beat and the rest are the app's best."""
        self.choose_rest = True
        self.accepted(best_text, "app")

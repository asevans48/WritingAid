"""The chapter so far, kept as it is drafted (piece A.23, 4 Dec; no model).

Writing piece by piece is safe only if every piece knows the whole, so
after each accepted beat :meth:`Running.after` updates a record:

* **the state now**: who is present, who has left and not come back,
  where and the time: from the beat's agreed end state, corrected by what
  the prose shows (names in its last third). These are what the
  so-far checks rest on (``draft_checks.SoFar``, all ``fix``);
* **what each person has learned, and what is in hand**: kept from the
  outline's own words for the model, a note and never a ``fix`` until
  A.25 has measured how often it is right;
* **what has been set up in this chapter and not yet paid**, and by which
  beat it is due (the next beat that delivers);
* the words used of the words planned;
* **lines already used** (each paragraph's last sentence), so a later
  beat does not repeat them.

Kept in the session (``Session.running``) through :meth:`as_dict`.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence

_LEFT = re.compile(r"\b([A-Z][\w.]*(?:\s+[A-Z][\w.]*)*)\s+(?:leaves|left|goes\s+out|went\s+out|"
                   r"is\s+gone|departs|departed|walks\s+out|walked\s+out)\b")
MAX_LINES = 40


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?:(?<=[.!?…])|(?<=[.!?…][\"”’']))\s+", text or "") if s.strip()]


def _names_in(text: str, names: Sequence[str]) -> List[str]:
    out = []
    low = (text or "").lower()
    for n in names:
        parts = [n] + [w for w in n.split() if len(w) > 3 and w[0].isupper()
                       and w not in ("Captain", "Mister")]
        if any(re.search(rf"\b{re.escape(p.lower())}\b", low) for p in parts):
            out.append(n)
    return out


@dataclass
class Running:
    present: List[str] = field(default_factory=list)
    gone: List[str] = field(default_factory=list)
    place: str = ""
    time: str = ""
    learned: Dict[str, List[str]] = field(default_factory=dict)   # a note, never a fix
    in_hand: List[str] = field(default_factory=list)              # a note, never a fix
    setups: List[Dict[str, Any]] = field(default_factory=list)    # {what, beat, due, paid}
    words: int = 0
    planned: int = 0
    used: List[str] = field(default_factory=list)                 # lines already used
    done: int = 0                                                 # beats accepted
    text: str = ""                                                # the accepted prose

    @classmethod
    def from_dict(cls, d: Optional[Dict[str, Any]]) -> "Running":
        d = d or {}
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def start(cls, beats: Sequence[Dict[str, Any]]) -> "Running":
        r = cls(planned=sum(int(b.get("words") or 0) for b in beats))
        if beats:
            r.present = list(beats[0].get("people") or [])
            r.place = _s(beats[0].get("place"))
            r.time = _s(beats[0].get("time"))
        return r

    # ── For the checks ───────────────────────────────────────────────

    def so_far(self, i: int, beats: Sequence[Dict[str, Any]]) -> Any:
        """The ``draft_checks.SoFar`` for beat ``i``."""
        from src.ai.draft_checks import SoFar
        pay = next((k for k, b in enumerate(beats) if b.get("payoff")), None)
        payoff = ""
        if pay is not None and pay > i:
            b = beats[pay]
            payoff = _s(b.get("outcome") or b.get("description"))
        later = [_s(b.get("outcome")) for b in beats[i + 1:] if _s(b.get("outcome"))]
        due = [s["what"] for s in self.setups if s.get("due") == i and not s.get("paid")]
        return SoFar(text=self.text, present=list(self.present), gone=list(self.gone),
                     place=self.place if self.done else "", time=self.time, payoff=payoff,
                     later=later, due=due)

    # ── After a beat ─────────────────────────────────────────────────

    def after(self, i: int, beats: Sequence[Dict[str, Any]], prose: str,
              names: Sequence[str] = ()) -> None:
        """Update the record with beat ``i``'s accepted prose."""
        b = beats[i]
        people = list(b.get("people") or [])
        ss = _sentences(prose)
        tail = " ".join(ss[-max(1, len(ss) // 3):])
        shown = _names_in(tail, list(names) + people)
        left = [m.group(1) for m in _LEFT.finditer(f"{b.get('end', '')} {b.get('outcome', '')}")]
        left = list(dict.fromkeys(n for n in list(names) + people
                                  if any(l.lower() in n.lower() or n.lower() in l.lower()
                                         for l in left)))
        present = []
        for n in people + shown:
            if n not in present and n not in left:
                present.append(n)
        self.gone = [g for g in self.gone if g not in present] + [n for n in left
                                                                   if n not in self.gone]
        self.present = present
        if _s(b.get("place")):
            self.place = _s(b.get("place"))
        if _s(b.get("time")):
            self.time = _s(b.get("time"))
        # Learned and in hand: the outline's own words, kept as notes.
        outcome = _s(b.get("outcome") or b.get("end"))
        if outcome:
            for n in people:
                if n.split()[0].lower() in outcome.lower():
                    self.learned.setdefault(n, []).append(outcome)
            if re.search(r"(?i)\b(?:holds?|has|carries|takes?|keeps?|in\s+hand|gives?)\b", outcome):
                self.in_hand.append(outcome)
        # Setups: this beat's, due at the next beat that delivers.
        for s in self.setups:
            if s.get("due") == i:
                s["paid"] = True
        if "setup" in (b.get("marks") or []):
            due = next((k for k in range(i + 1, len(beats))
                        if "delivers" in (beats[k].get("marks") or []) or beats[k].get("payoff")),
                       None)
            what = _s(b.get("leaves") or b.get("outcome") or b.get("description"))
            if what and due is not None:
                self.setups.append({"what": what, "beat": i, "due": due, "paid": False})
        # Words and lines used.
        self.words += len(prose.split())
        for p in re.split(r"\n\s*\n", prose):
            last = _sentences(p)[-1:] if p.strip() else []
            for line in last:
                if len(line.split()) >= 6 and line not in self.used:
                    self.used.append(line)
        self.used = self.used[-MAX_LINES:]
        self.text = (self.text.rstrip() + "\n\n" + prose.strip()).strip()
        self.done = i + 1

    # ── For the request ─────────────────────────────────────────────

    def as_prompt(self) -> str:
        """The record as the model is given it."""
        bits = []
        if self.present:
            bits.append("Present now: " + ", ".join(self.present) + ".")
        if self.gone:
            bits.append("Gone, and not back: " + ", ".join(self.gone) + ".")
        if self.place or self.time:
            bits.append("Where and when: " + ", ".join(x for x in (self.place, self.time) if x) + ".")
        for n, things in self.learned.items():
            bits.append(f"{n} has learned: " + "; ".join(things[-3:]) + ".")
        if self.in_hand:
            bits.append("In hand or changed: " + "; ".join(self.in_hand[-4:]) + ".")
        open_ = [s["what"] for s in self.setups if not s.get("paid")]
        if open_:
            bits.append("Set up and not yet paid: " + "; ".join(open_) + ".")
        if self.planned:
            bits.append(f"Words so far: {self.words:,} of about {self.planned:,}.")
        if self.used:
            bits.append("Lines already used (do not repeat): " + " | ".join(self.used[-8:]))
        return "\n".join(bits)

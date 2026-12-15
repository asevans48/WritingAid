"""The talk about each critique note, in the chat (A.58, 7 Dec).

``revise_chat.Flow`` hands its notes here when a Critique model is set:
one note at a time, major first (``revise_talk.Talk``'s order), the editor
asking one question at a time about it (``revise_note_talk``). A.33's
rules are read first, before the model: "do all the major ones", "go on" /
"revise it", "skip the rest", "also …" (a note of the writer's own), and
a short "yes", "not this one", "leave it for me"; "next" leaves the note
open. A step that cannot be read, or no model, goes back to A.33's rounds.

The note's state and the writer's words go in the session as A.33's do
(``Note.state``, ``Note.words``; a reshaped note's version in
``Note.fix``): no new fields, and the talk itself is not saved.
"""

from __future__ import annotations

import re
from typing import Any, List, Optional

from src.ai import revise_notes as rn, revise_note_talk as rnt, revise_talk as rt, talk

_NEXT = re.compile(r"^\s*(next( one| note)?|move on|pass|go to the next( one| note)?)\s*[.!]?\s*$",
                   re.I)
_USE = re.compile(r"^\s*(use it|use that|yes,? use it|take (it|that)|that one)\s*[.!]?\s*$", re.I)
_NOT = re.compile(r"^\s*(not this|not that|no,? not (this|that)( one)?)\s*[.!]?\s*$", re.I)

LINKS_PROPOSAL = ("Use it", "Not this")

SAY = {"taken": "Taken: I will make that change.",
       "reshaped": "Taken, your way: I will make the change as you put it.",
       "refused": "Not this one, then: I will leave that passage as it is.",
       "left": "Left for you.",
       "open": "I will leave that note open; it is not acted on unless you take it."}


class NoteTalk:
    """The talk about the notes of one revision, one note at a time."""

    def __init__(self, flow: Any):
        self.f = flow
        self.note: Optional[rn.Note] = None
        self.turns: List[talk.Turn] = []
        self.settled = ""
        self.pushed = False
        self.proposal = ""
        self.k = 0
        self.total = 0
        self._brief: Any = None
        self._briefed = False
        self.steps = 0

    # ── The order ─────────────────────────────────────────────────────

    @property
    def t(self) -> rt.Talk:
        return self.f.talk

    def start(self) -> None:
        self.total = len([n for n in self.t.pool() if n.id not in self.t.offered])
        self.k = 0
        self._next()

    def _fresh(self) -> List[rn.Note]:
        return [n for n in self.t.pool() if n.id not in self.t.offered]

    def _next(self) -> None:
        self.note, self.turns, self.settled = None, [], ""
        self.pushed, self.proposal = False, ""
        while True:
            if self.t.finished or self.f.stopping:
                break
            fresh = self._fresh()
            if not fresh:
                self.t.finished = True
                break
            n = fresh[0]
            self.t.offered.append(n.id)
            self.k += 1
            if n.found == "lost":
                plain = rn.words([n], self.f.w).split(" ", 1)[1]
                self.f.host.say(f"{plain} (I could not find its passage, so it cannot be acted "
                                "on until it is found.)")
                continue
            self.note = n
            self.t.current = rt.Round([n], "", {1: n.id})    # A.33's rules read this note
            self._step()
            return
        self.note = None
        if not self.f.stopping:
            self.f._plan_step()

    def heading(self, n: rn.Note) -> str:
        plain = rn.words([n], self.f.w).split(" ", 1)[1]
        of = f" {self.k} of {max(self.total, self.k)}" if self.total > 1 else ""
        return f"Note{of} ({'major' if n.weight == 'major' else 'minor'}): {plain}"

    # ── A step ───────────────────────────────────────────────────────

    def _passage(self, n: rn.Note) -> str:
        return self.t._passage(n) if n.found != "whole" else ""

    def _context(self, n: rn.Note) -> str:
        from src.ai import beat_context as bx
        f = self.f
        if not self._briefed:
            self._briefed = True
            try:
                from src.ai import draft_brief
                self._brief = draft_brief.brief_for(f.project, f.chapter,
                                                    large=f.tier in ("large", "frontier"))
            except Exception as e:                          # noqa: BLE001
                print(f"[revise note chat] brief: {e}")
        try:
            return bx.for_revision(f.project, f.chapter, self._passage(n) or n.quote,
                                   brief=self._brief, tier=f.tier, private=f._private())
        except Exception as e:                              # noqa: BLE001
            print(f"[revise note chat] story context: {e}")
            return ""

    def _step(self) -> None:
        f, n = self.f, self.note
        if n is None:
            return
        turns = list(self.turns)
        may_push = n.weight == "major" and not self.pushed
        most = talk.most(f.tier)
        k, total = self.k - 1, max(self.total, self.k)

        def work() -> Any:
            return rnt.step(f.critic, n, self._passage(n), k, total, self._context(n), turns,
                            most=most, private=f._private(), may_push=may_push, word=f.w)

        def done(st: Any) -> None:
            if f.stopping or self.note is not n or f.talk is None or f.note_talk is not self:
                return                                      # stopped, or moved on
            self._on_step(st)
        f.awaiting = "thinking"
        self.steps += 1
        try:
            f.host.progress("Thinking about the note")
        except Exception:                                   # noqa: BLE001
            pass
        f.host.background(work, done)

    def _on_step(self, st: Optional[rnt.Step]) -> None:
        f, n = self.f, self.note
        if st is None:
            self._fallback()
            return
        if not self.turns:
            f.host.say(self.heading(n))
        if st.settled:
            self.settled = st.settled
        if st.critique:
            f.host.say(f"The model's read: {st.critique}")
        if st.proposal:
            self.proposal = st.proposal
            self.turns.append(talk.Turn("model", rnt.proposal_turn(st.proposal)))
            f.awaiting = "proposal"
            f.host.links(f"My version of the change (the model's): {st.proposal}",
                         [(LINKS_PROPOSAL[0], self._use), (LINKS_PROPOSAL[1], self._not)])
            return
        if st.state == "refused":
            if st.push_back and n.weight == "major" and not self.pushed:
                self.pushed = True                          # once; the next answer stands
                self.turns.append(talk.Turn("model", st.push_back))
                f.host.say(st.push_back)
                f.awaiting = "talk"
                return
            self._decide("refused")
            return
        if st.state in ("taken", "reshaped", "left"):
            self._decide(st.state, fix=st.fix)
            return
        if st.ready or not st.question:
            self._decide("open")                            # code ends the talk
            return
        self.turns.append(talk.Turn("model", st.question))
        f.host.say(st.question)
        f.awaiting = "talk"

    def _decide(self, state: str, fix: str = "") -> None:
        n = self.note
        if n is None:
            return
        words = rnt.words_for(self.settled, self.turns)
        if state == "reshaped" and fix:
            n.fix = fix
        if state in ("taken", "reshaped", "left", "refused"):
            n.state = "taken" if state == "reshaped" else state
            if words:
                n.words = words
        self.f.host.say(SAY.get(state, SAY["open"]))
        self.t._save()
        self.f.save()
        self._next()

    def _fallback(self) -> None:
        """A step that cannot be read: A.33's rounds, from this note on. The
        writer's last reply about this note is read by A.33's rules first."""
        f, n = self.f, self.note
        f.rounds = True
        if n is not None:
            if self.turns and self.turns[-1].who == "writer":
                for a in self.t.read(self.turns[-1].text, f.critic):
                    if a.reply:
                        f.host.say(a.reply)
            if n.state == "open" and n.id in self.t.offered and not self.turns:
                self.t.offered.remove(n.id)                 # never shown: offered afresh
        self.note = None
        self.t.current = None
        f.save()
        if self.t.done():
            f._plan_step()
        else:
            f._round()

    # ── The suggestion ───────────────────────────────────────────────

    def _use(self) -> str:
        n = self.note
        if n is None or not self.proposal:
            return ""
        self.turns.append(talk.Turn("writer", "Use it."))
        self._decide("reshaped", fix=self.proposal)
        return ""

    def _not(self) -> str:
        if self.note is None:
            return ""
        self.proposal = ""
        self.turns.append(talk.Turn("writer", "Not that version."))
        self._step()
        return ""

    # ── The writer's reply ───────────────────────────────────────────

    def on_reply(self, text: str) -> bool:
        f, n = self.f, self.note
        t = " ".join((text or "").split())
        if f.awaiting == "thinking":
            f.host.say("I am still thinking about this note; a moment.")
            return True
        if n is None:
            return False
        if f.awaiting == "proposal":
            if _USE.match(t):
                self._use()
                return True
            if _NOT.match(t):
                self._not()
                return True
            self.proposal = ""
            f.awaiting = "talk"
        if _NEXT.match(t):
            self._decide("open")
            return True
        if (rt._GO_ON.match(t) or rt._ALL_MAJOR.search(t) or rt._ALL.search(t)
                or rt._SKIP_REST.search(t) or rt._NEW_NOTE.match(t)):
            return self._rule(t)
        short = len(t.split()) <= 4
        if short and rt._LEAVE.match(t):
            self.turns.append(talk.Turn("writer", t))
            self._decide("left")
            return True
        if short and rt._YES.match(t) and not rt._QUESTION.search(t):
            self.turns.append(talk.Turn("writer", t))
            self._decide("taken")
            return True
        if short and rt._NO.match(t) and not (n.weight == "major" and not self.pushed):
            self.turns.append(talk.Turn("writer", t))
            self._decide("refused")
            return True
        self.turns.append(talk.Turn("writer", t))
        self._step()
        return True

    def _rule(self, t: str) -> bool:
        """A.33's rules, read before the model."""
        f, n = self.f, self.note
        added = rt._NEW_NOTE.match(t) is not None
        before = n.state if n is not None else "open"
        answers = self.t.read(t, f.critic)
        for a in answers:
            if a.reply:
                f.host.say(a.reply)
        f.save()
        if self.t.finished:
            self.note = None
            f._plan_step()
            return True
        if added:
            new = self.t.notes[-1]
            f.host.say(f"Added your note: {new.problem}"
                       + ("" if new.located else " (about the whole "
                          f"{f.w}; I will act on it where it applies)."))
            if n is not None and self.turns and self.turns[-1].who == "model":
                f.host.say(f"And this note? {self.turns[-1].text}")
            elif n is not None:
                f.host.say(self.heading(n))
            f.awaiting = "talk"
            return True
        if n is not None and n.state != before:
            if n.words == "" and n.state == "taken":
                n.words = rnt.words_for(self.settled, self.turns)
            f.host.say(SAY.get(n.state, ""))
            self._next()
            return True
        self._next()
        return True

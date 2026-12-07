"""Going over the critique with the writer (A.33, 4 Dec).

Code runs the loop and decides when it is done; a model only words the
notes for this chapter and answers the writer's questions about one. A
note is taken only by the writer's words, never by the model's.

1. the open notes, major first, then by place in the chapter;
2. a round: two on a small model, three on a mid, five on a large;
3. the reply read by plain rules, per note: **do it** (``taken``), **do
   it this way** (``taken`` with the writer's words, which outrank the
   proposal), **not this one** (``refused``: never offered again, never
   acted on), **leave it for me** (``left``), a question (answered; the
   note stays open);
4. "do all the major ones", "skip the rest", a note of the writer's own
   ("also cut the dream in the middle");
5. done when no note is open or the writer says go on ("go on", "that's
   all", "revise it"): the open notes are left open, not taken.

Every answer is put in the session after each round.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import revise_notes as rn

ROUND = {"small": 2, "mid": 3, "large": 5, "frontier": 5}

_YES = re.compile(r"^(yes|yeah|yep|ok|okay|sure|do it|do that|go ahead|fix it|agreed|right|"
                  r"please|y)\b", re.I)
_NO = re.compile(r"^(no|nope|not (that|this)( one)?|don'?t|skip( it)?|n|leave it out|"
                 r"i disagree|disagree|wrong)\b", re.I)
_LEAVE = re.compile(r"^(leave (it|that|this|\d+)( for me)?|i'?ll do (it|that) myself|"
                    r"mine|later)\b", re.I)
_ALL_MAJOR = re.compile(r"\b(do|take|fix) (all )?the major ones\b|\ball the major\b", re.I)
_ALL = re.compile(r"\b(do|take|fix) (them )?all\b|\ball of them\b|\byes to all\b", re.I)
_SKIP_REST = re.compile(r"\bskip the rest\b|\bleave the rest\b|\bno more\b", re.I)
_GO_ON = re.compile(r"^\s*(go on|that'?s all|that is all|revise it|done|enough|let'?s go|"
                    r"start( revising)?)\s*[.!]?\s*$", re.I)
_QUESTION = re.compile(r"\?\s*$|^(why|what|how|where|which|is it|does|do you)\b", re.I)
_NEW_NOTE = re.compile(r"^(also|and also|add( a note)?|one more|another( note)?|plus)\b[:,]?\s*",
                       re.I)
_NUMBERED = re.compile(r"(?:^|[,;\n]|\band\b)\s*(\d{1,2})\s*[:.)\-]?\s*", re.I)


@dataclass
class Round:
    notes: List[rn.Note]
    words: str
    numbers: Dict[int, str] = field(default_factory=dict)       # shown number → note id


@dataclass
class Answer:
    note_id: str
    state: str                    # taken | refused | left | open (a question)
    words: str = ""
    reply: str = ""               # the answer to a question


def _named_only(note: rn.Note) -> bool:
    """A.50: a note from a genre convention is taken only when the writer
    names it, never in "do them all" or "the major ones"."""
    try:
        from src.ai import genre_prompt
        return genre_prompt.asks_tick(note)
    except Exception:                                       # noqa: BLE001
        return False


def is_reply(text: str) -> bool:
    """Whether ``text`` is one of the answers the talk reads (not a side
    question to the chat): "do all the major ones", "go on", "also …"."""
    t = (text or "").strip()
    return bool(_ALL_MAJOR.search(t) or _ALL.search(t) or _SKIP_REST.search(t)
                or _GO_ON.match(t) or _NEW_NOTE.match(t) or _YES.match(t) or _NO.match(t)
                or _LEAVE.match(t))


class Talk:
    def __init__(self, notes: Sequence[rn.Note], session: Any = None, *, tier: str = "mid",
                 text: str = "", private: Sequence[str] = (), project: Any = None,
                 word: str = "chapter", first: Sequence[str] = ()):
        self.notes: List[rn.Note] = list(notes)
        self.session = session
        self.tier = tier
        self.text = text
        self.private = list(private)
        self.project = project
        self.word = word
        self.first = list(first)               # ids the model's start_revision marked
        self.offered: List[str] = []           # ids offered at least once
        self.current: Optional[Round] = None
        self.finished = False
        self.requests = 0

    # ── The order ─────────────────────────────────────────────────────

    def open_notes(self) -> List[rn.Note]:
        ordered = rn.order(self.notes)
        if self.first:
            ordered = sorted(ordered, key=lambda n: n.id not in self.first)
        return [n for n in ordered if n.state == "open"]

    def pool(self) -> List[rn.Note]:
        """The open notes still to offer: a lost note is said once, then not
        again (it cannot be taken until it is found)."""
        return [n for n in self.open_notes()
                if not (n.found == "lost" and n.id in self.offered)]

    def by_id(self, nid: str) -> Optional[rn.Note]:
        return next((n for n in self.notes if n.id == nid), None)

    def size(self) -> int:
        return ROUND.get(self.tier, 3)

    def next_round(self, llm: Any = None) -> Optional[Round]:
        """The next few open notes, the ones not yet offered first."""
        if self.finished:
            return None
        pool = self.pool()
        if not pool:
            self.finished = True
            return None
        fresh = [n for n in pool if n.id not in self.offered]
        picked = (fresh + [n for n in pool if n.id in self.offered])[:self.size()]
        for n in picked:
            if n.id not in self.offered:
                self.offered.append(n.id)
        lines = []
        numbers = {}
        for i, n in enumerate(picked, 1):
            numbers[i] = n.id
            lines.append(self._line(i, n, llm))
        left = len(pool) - len(picked)
        head = (f"Here {'is' if len(picked) == 1 else 'are'} {len(picked)} of the critique's "
                f"notes ({left} more after these):" if left else
                f"Here {'is the last note' if len(picked) == 1 else 'are the last notes'} "
                f"from the critique:")
        tail = ("Answer each by its number: yes, no, “leave it for me”, or say how you want "
                "it done. “Do all the major ones” and “go on” work too.")
        self.current = Round(picked, head + "\n" + "\n".join(lines) + "\n" + tail, numbers)
        if self.session is not None:
            self.session.stage = "talk"
        return self.current

    def _line(self, i: int, n: rn.Note, llm: Any) -> str:
        plain = rn.words([n], self.word).split(" ", 1)[1]           # without its "1."
        if n.found == "lost":
            return f"{i}. {plain} (It cannot be acted on until it is found.)"
        worded = self._worded(n, llm) if llm is not None else ""
        return f"{i}. {worded or plain}"

    def _redact(self, s: str) -> str:
        from src.ai import privacy
        return privacy.redact(s, self.private) if self.private else s

    def _ask(self, llm: Any, prompt: str, want: int = 300) -> str:
        from src.ai import model_room, revise_prompts
        system = revise_prompts.system("revise.talk", self.tier, self.project, task="revise_talk")
        prompt = self._redact(prompt)
        self.requests += 1
        try:
            raw = llm.generate_text(prompt, system_prompt=system, temperature=0.3,
                                    max_tokens=model_room.fit(llm, prompt, system, want)) or ""
        except Exception as e:                              # noqa: BLE001
            print(f"[revise talk] {e}")
            return ""
        return "" if raw.startswith("Error generating text:") else raw.strip()

    def _passage(self, n: rn.Note) -> str:
        if n.located and self.text:
            s = max(0, n.start - 300)
            return self.text[s:n.end + 300]
        return n.quote

    def _worded(self, n: rn.Note, llm: Any) -> str:
        """The note worded for this chapter by the model, kept as the
        model's; the plain words when it gives nothing."""
        who = "the model's reading" if n.by == "model" else \
            f"measured: {n.figure}" if n.figure else "the app's"
        prompt = (f"THE PASSAGE\n{self._passage(n)}\n\nTHE NOTE ({n.weight})\n{n.problem}\n"
                  f"PROPOSED: {n.fix}\n\nSay this note to the writer in one or two plain "
                  "sentences about this passage. Do not decide for them.")
        got = self._ask(llm, prompt, 200)
        if not got:
            return ""
        quote = f" “{n.quote}”" if n.quote else ""
        return f"**{'Major' if n.weight == 'major' else 'Minor'}**{quote} {got} ({who})"

    # ── Reading the reply ─────────────────────────────────────────────

    def _numbered(self, reply: str) -> List[Tuple[int, str]]:
        """("1 yes, 2 no, 3 but keep the lantern") → [(1, "yes"), …]."""
        hits = list(_NUMBERED.finditer(reply))
        out = []
        for i, m in enumerate(hits):
            end = hits[i + 1].start() if i + 1 < len(hits) else len(reply)
            out.append((int(m.group(1)), reply[m.end():end].strip(" ,;.")))
        return out

    def _one(self, n: rn.Note, words: str, llm: Any) -> Answer:
        w = words.strip()
        if n.found == "lost" and not _QUESTION.search(w):
            return Answer(n.id, "open", w, "I could not find that passage, so I cannot act on "
                                           "it. Run the critique again to find it.")
        if _QUESTION.search(w):
            return Answer(n.id, "open", w, self.answer(n, w, llm))
        if _LEAVE.match(w):
            return Answer(n.id, "left", w)
        if _NO.match(w):
            return Answer(n.id, "refused", w)
        if _YES.match(w) and len(w.split()) <= 3:
            return Answer(n.id, "taken", "")
        if w:                                              # "but keep the lantern", "cut it"
            how = re.sub(r"^(yes|ok|okay|sure)[,.]?\s*", "", w, flags=re.I)
            return Answer(n.id, "taken", how)
        return Answer(n.id, "open", "")

    def read(self, reply: str, llm: Any = None) -> List[Answer]:
        """The writer's reply read into answers. A note's state changes only
        by these words."""
        reply = (reply or "").strip()
        out: List[Answer] = []
        cur = self.current.notes if self.current else []
        nums = self.current.numbers if self.current else {}
        if _GO_ON.match(reply):
            self.finished = True
            self._save()
            return out
        if _NEW_NOTE.match(reply):
            note = rn.from_writer(_NEW_NOTE.sub("", reply, count=1), self.text)
            self.notes.append(note)
            out.append(Answer(note.id, "taken", note.words))
            self._save()
            return out
        if _ALL_MAJOR.search(reply):
            for n in self.open_notes():
                if n.weight == "major" and n.found != "lost" and not _named_only(n):
                    out.append(Answer(n.id, "taken", ""))
        elif _ALL.search(reply) and cur:
            out += [Answer(n.id, "taken", "") for n in cur
                    if n.found != "lost" and not _named_only(n)]
        for m in re.finditer(r"\bleave (\d{1,2})(?: for me)?\b", reply, re.I):   # "leave 4 for me"
            n = self.by_id(nums.get(int(m.group(1)), ""))
            if n is not None:
                out.append(Answer(n.id, "left", m.group(0)))
        reply_rest = re.sub(r"\bleave (\d{1,2})(?: for me)?\b", "", reply, flags=re.I)
        numbered = self._numbered(reply_rest)
        if not reply_rest.strip(" ,;.") and out:
            numbered = []
        if numbered:
            for k, words in numbered:
                nid = nums.get(k)
                n = self.by_id(nid) if nid else None
                if n is not None:
                    out.append(self._one(n, words, llm))
        elif not out and cur and reply_rest.strip(" ,;.") and not _SKIP_REST.search(reply):
            if len(cur) == 1 or _QUESTION.search(reply) or re.match(r"^(not that one|that one)",
                                                                    reply, re.I):
                target = cur[0] if len(cur) == 1 else cur[-1] if "that" in reply.lower() \
                    else cur[0]
                out.append(self._one(target, reply, llm))
            elif _YES.match(reply) and len(reply.split()) <= 3:
                out += [Answer(n.id, "taken", "") for n in cur
                        if n.found != "lost" and (len(cur) == 1 or not _named_only(n))]
            elif _NO.match(reply):
                out += [Answer(n.id, "refused", reply) for n in cur]
        if _SKIP_REST.search(reply):
            answered = {a.note_id for a in out}
            for n in self.open_notes():
                if n.id not in answered:
                    out.append(Answer(n.id, "left", "skipped"))
            self.finished = True
        for a in out:
            n = self.by_id(a.note_id)
            if n is None or a.state == "open":
                continue
            n.state = a.state
            if a.words:
                n.words = a.words
        self._save()
        if not self.open_notes():
            self.finished = True
        return out

    def answer(self, n: rn.Note, question: str, llm: Any = None) -> str:
        """An answer about one note, naming its passage. With no model, the
        note's own words."""
        where = f"In the passage “{n.quote}”" if n.quote else f"About the whole {self.word}"
        if llm is not None:
            prompt = (f"THE PASSAGE\n{self._passage(n)}\n\nTHE NOTE\n{n.problem}\nPROPOSED: "
                      f"{n.fix}\n\nTHE WRITER ASKS\n{question}\n\nAnswer in two or three "
                      "sentences about this passage only. It is the writer's choice.")
            got = self._ask(llm, prompt, 300)
            if got:
                return f"{where}: {got} (the model's reading)"
        fix = f" The critique proposes: {n.fix}" if n.fix and n.fix != n.problem else ""
        return f"{where}: {n.problem}{fix}"

    # ── The end ──────────────────────────────────────────────────────

    def done(self) -> bool:
        return self.finished or not self.pool()

    @staticmethod
    def may_go_on(text: str) -> bool:
        return bool(_GO_ON.match(text or ""))

    def plan_notes(self) -> List[rn.Note]:
        """The notes to act on: taken, found. Refused, left and open ones
        never are."""
        return [n for n in self.notes if n.state == "taken" and n.located]

    def _save(self) -> None:
        if self.session is not None:
            self.session.set_notes(self.notes)

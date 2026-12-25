"""A chapter written beat by beat, each beat into the chapter: the chat's
side (6 Dec, the writer's request; the work is ``src/ai/beat_draft.py``).

**Getting in.** "write the chapter", "Given the outline please write the
chapter.", "write chapter 8" (``draft_intent``) for a chapter whose plan
has beats: the chat offers a length, recommended from the writer's other
chapters (A.55): **Write about N words · Another length · Talk it through
first · Not now**; a length typed ("3000", "about 4k words") is taken too.
"Talk it through first" is A.24's drafting session, as before. A chapter
with no beats goes to that session, which outlines it first.

**Before writing.** Long beats (``beat_split``) are named, with what each
would split into: **Split them · Write as they are**. A chapter that
already holds text asks **Write after it · Start fresh · Not now** (start
fresh keeps the writer's text as a revision).

**Each beat (A.55).** The chat asks one or two questions about the beat
(``beat_questions``: the Plot model's, or the rules' without one). The
writer types an answer, or **Write it** as the plan has it, or **Write the
rest without asking**. The beat is written in the background, one version,
and goes into the chapter's editor (or into the chapter, when it is not
the one open); the chat says one line for it; the prose is never put in
the chat. "stop" stops (after the beat being written, or before the one
being asked about); "go on" carries on. At the end: the beats and words,
and **Undo all**.

**Transitions (A.55).** "improve the transitions" after a chapter was
written here: each join between two beats, still as the beats left it,
written again by the Writing model keeping every event, name and line of
dialogue (``beat_seams``); **Undo the transitions**.

**Typed.** "split beat 3" splits that beat of the open chapter's plan
(one Undo); "which beats are too long?" names them.

The host is the drafting chat's (``draft_chat.Host``) with ``lander``
and ``on_ui``; the tests give a stand-in.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional

from src.ai import beat_draft as bd, beat_split as bs

LINKS_OFFER = ("Another length", "Talk it through first", "Not now")   # after "Write about N words"
LINKS_LONG = ("Split them", "Write as they are")
LINKS_HELD = ("Write after it", "Start fresh", "Not now")
LINKS_BEAT = ("Write it", "Write the rest without asking")
LINKS_DELETE = ("Delete it", "Keep it")
LINKS_PROPOSAL = ("Use it", "Not this")                 # A.60: the editor's version of a beat
_USE = re.compile(r"(?i)^\s*(?:yes|yep|yeah|sure|ok(?:ay)?|use\s+(?:it|that)|take\s+it|"
                  r"do\s+that|let'?s\s+(?:use\s+it|do\s+that))\s*[.!]?\s*$")
_NOT = re.compile(r"(?i)^\s*(?:no|nope|not\s+(?:this|that)(?:\s+one)?|neither)\s*[.!]?\s*$")
_WRITE_IT = re.compile(r"(?i)^\s*(?:ok(?:ay)?[,.]?\s*|right[,.]?\s*|good[,.]?\s*)?(?:(?:please\s+)?"
                       r"write\s+it(?:\s+now)?|go\s+ahead|that'?s\s+(?:all|enough)|enough\s+"
                       r"questions)\s*[.!]?\s*$")
_YES = re.compile(r"(?i)^\s*(?:yes|yep|yeah|delete(?:\s+it)?|do\s+it|ok(?:ay)?)\s*[.!]?\s*$")
_NO = re.compile(r"(?i)^\s*(?:no|nope|keep(?:\s+it)?|don'?t|leave\s+it)\s*[.!]?\s*$")

_STOP = re.compile(r"(?i)^\s*(?:stop|stop\s+(?:here|writing|it)|cancel|pause)\s*[.!]?\s*$")
_GO_ON = re.compile(r"(?i)^\s*(?:go\s+on|carry\s+on|continue|keep\s+going|resume|"
                    r"write\s+the\s+rest)\b(?!.*\b(?:not|don'?t)\b)")
_SPLIT = re.compile(r"(?i)^\s*(?:please\s+)?split\s+(?:up\s+)?beat\s+(\d{1,3})\b")
_WHICH_LONG = re.compile(r"(?i)\b(?:which|what|any)\s+beats?\s+(?:are|is|look|seem)\s+"
                         r"(?:too\s+)?long\b|\blong\s+beats\b")
_TRANSITIONS = re.compile(r"(?i)\b(?:improve|smooth(?:\s+out)?|fix|polish|tidy|better)\b.{0,40}?"
                          r"\b(?:transitions?|joins?|seams?)\b")


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _label(host: Any, chapter: Any) -> str:
    return f"{host.word()} {getattr(chapter, 'number', '')}".strip()


def _runs(owner: Any) -> Dict[str, "Writing"]:
    if not hasattr(owner, "_beat_runs"):
        owner._beat_runs = {}
    return owner._beat_runs


def _written(owner: Any) -> Dict[str, Dict[str, Any]]:
    """By chapter id: the beats as they went in, and where (for "improve the
    transitions"); the latest chapter last."""
    if not hasattr(owner, "_beat_written"):
        owner._beat_written = {}
    return owner._beat_written


def has_beats(chapter: Any) -> bool:
    return bool(getattr(getattr(chapter, "planning", None), "events", None))


def _beats_word(n: int) -> str:
    return "beat" if n == 1 else "beats"


class Writing:
    """One chapter being written beat by beat, in one chat."""

    def __init__(self, owner: Any, host: Any, chapter: Any):
        self.owner, self.host, self.chapter = owner, host, chapter
        self.project = host.project
        self.llm = host.llm("rephrase")               # Writing in Settings, as A.24 drafts
        self.tier = host.tier(self.llm) if self.llm is not None else "none"
        self.beats = bd.plan_beats(chapter)
        self.want, self.why = bd.suggest_length(self.project, chapter, self.beats)
        self.next = 0                     # the first beat not yet in the chapter
        self.awaiting: Optional[str] = None      # "offer", "length", "question", "paused"
        self.asking = -1                  # the beat the question is about
        self.ask_all = True               # False once the writer says "without asking"
        self.running = False
        self.stopping = False
        self.lander: Any = None
        self.run: Any = None
        self.words = 0
        self.questions: Dict[int, List[str]] = {}   # the questions shown, by beat
        self.pending: Any = None                  # a deletion waiting for Delete it / Keep it
        self.after_length: Optional[Callable[[], Any]] = None
        self.talk: Optional[Dict[str, Any]] = None   # A.57: {"k", "turns", "settled"}
        self._after_keep: Optional[Callable[[], Any]] = None
        self.proposal: Any = None                 # A.60: (suggestion, step) awaiting Use it
        self.held: Optional[str] = None           # A.61: "new", "wipe", "redo" or "after"
        self.keeps: List[tuple] = []              # A.61: (text, where it stood, beat or None)
        self.old_text = ""                        # A.61: the draft the kept pieces came from

    # ── The length ─────────────────────────────────────────────────

    def offer(self, talk: Callable[[], str]) -> None:
        n = len(self.beats)
        label = _label(self.host, self.chapter)
        word = self.host.word()
        lead = (f"{label.capitalize()} has {n} {_beats_word(n)} in its plan. I'll ask a question "
                f"or two about each beat, write it into the {word}, then go on to the next.\n"
                f"Recommended: about {self.want:,} words ({self.why}). Or type the length "
                "you want.")
        self.awaiting = "offer"
        _runs(self.owner)[self.host.chat_id] = self

        def talk_first() -> str:
            self._drop()
            return talk()

        def not_now() -> str:
            self._drop()
            return "Not now, then."
        self.host.links(lead, [(f"Write about {self.want:,} words",
                                lambda: self.take_length(self.want)),
                               (LINKS_OFFER[0], self.ask_length),
                               (LINKS_OFFER[1], talk_first),
                               (LINKS_OFFER[2], not_now)])

    def _drop(self) -> None:
        if _runs(self.owner).get(self.host.chat_id) is self:
            _runs(self.owner).pop(self.host.chat_id, None)

    def ask_length(self) -> str:
        self.awaiting = "length"
        return (f"How many words should the {self.host.word()} be? (Recommended: about "
                f"{self.want:,}.)")

    def take_length(self, words: int) -> str:
        if self.awaiting not in ("offer", "length"):
            return ""
        self.awaiting = None
        self.want = int(words)
        self.beats = bd.plan_beats(self.chapter, self.want)
        return self.check_long()

    # ── Before writing ─────────────────────────────────────────────

    def check_long(self) -> str:
        longs = bs.long_beats(self.beats)
        if not longs:
            return self.check_held()
        lines = [lb.words() for lb in longs[:5]]
        for lb in longs[:5]:
            lines.append(f"   Beat {lb.index + 1} split: " + " · ".join(
                f"“{_s(p['text'])}”" for p in lb.parts))
        lead = ("One beat looks long for one request:" if len(longs) == 1 else
                f"{len(longs)} beats look long for one request:") + "\n" + "\n".join(lines)
        self.host.links(lead, [(LINKS_LONG[0], self.split_long),
                               (LINKS_LONG[1], self.check_held)])
        return ""

    def split_long(self) -> str:
        data = bs.split_plan(self.chapter)
        data["chapter_id"] = getattr(self.chapter, "id", "")
        note = self.host.apply("update_chapter_plan", data)
        self.beats = bd.plan_beats(self.chapter, self.want)
        if note:
            self.host.say(f"Split: the plan now has {len(self.beats)} beats.")
        return self.check_held()

    def check_held(self) -> str:
        text = (getattr(self.chapter, "content", "") or "").strip()
        if not text:
            return self.start(fresh=True)
        if self.held in (bd.NEW, bd.WIPE, bd.REDO, bd.AFTER):   # A.61: chosen already
            return self.start(fresh=self.held)
        words = len(text.split())
        lead = (f"{_label(self.host, self.chapter).capitalize()} already holds {words:,} "
                f"words. Write the beats after them, or start fresh (your text is kept as a "
                "revision)?")
        self.host.links(lead, [(LINKS_HELD[0], lambda: self.start(fresh=False)),
                               (LINKS_HELD[1], lambda: self.start(fresh=True)),
                               (LINKS_HELD[2], lambda: (self._drop(), "Not now, then.")[1])])
        return ""

    def start(self, fresh: Any) -> str:
        if self.llm is None:
            self._drop()
            return ("Writing needs a model: choose one for Writing in Settings. The plan's "
                    "beats are kept.")
        if self.run is not None:
            return "The beats are being written already."
        self.lander = self.host.lander(self.chapter, fresh)
        _runs(self.owner)[self.host.chat_id] = self
        known = (getattr(self.chapter, "content", "") or "") if bd.how_of(fresh) == bd.AFTER else ""
        self.run = bd.Run(self.project, self.chapter, self.llm, tier=self.tier,
                          local=self.host.local(self.llm), beats=self.beats,
                          progress=self.host.progress, known_before=known)
        if self.keeps:                                   # A.61: each kept piece to its beat
            old = _written(self.owner).get(getattr(self.chapter, "id", ""), {})
            self.run.keep(bd.place_keeps(self.keeps, self.old_text or known, self.beats,
                                         written=old.get("texts")))
        self.ask_all = False
        from src.ui import section_drafts_ui                # Z.15: once, in a paper
        once = section_drafts_ui.first_line(self.project, self.chapter)
        if once:
            self.host.say(once)
        self.ask(0)
        return ""

    # ── Each beat: asked about, then written ───────────────────────

    def ask(self, k: int) -> None:
        """The questions about beat ``k`` (in the background), then the
        links; or straight to writing when the writer said "without asking"."""
        if k >= len(self.beats):                   # A.56: the last beats were deleted
            self._finish()
            return
        if self.ask_all:
            self.write(k)
            return
        self.awaiting, self.asking = "question", k
        plot = self.host.llm("plot")
        if plot is not None:                          # A.57: a conversation first
            self.talk = {"k": k, "turns": [], "settled": ""}
            self._talk_step(k)
            return
        self._ask_questions(k)

    def _context(self) -> str:
        run = self.run
        context = "THE CHAPTER'S BEATS:\n" + "\n".join(
            f"{i + 1}. {_s(b.get('text'))}" for i, b in enumerate(self.beats))
        tail = " ".join((run.engine().running.text if run is not None else "").split()[-80:])
        if tail:
            context += f"\n\nTHE CHAPTER SO FAR ENDS:\n…{tail}"
        return context

    def _ask_questions(self, k: int) -> None:
        """A.55's one or two questions, then the beat (no talk to be had)."""
        self.talk = None
        self.awaiting, self.asking = "question", k
        beat, n = self.beats[k], len(self.beats)
        plot = self.host.llm("plot")
        run = self.run
        context = self._context()

        def work() -> List[str]:
            from src.ai import beat_questions as bq
            return bq.ask(plot, beat, k, n, context=context,
                          private=list(getattr(run, "private", []) or []))

        def done(qs: Any) -> None:
            def show() -> None:
                if self.awaiting != "question" or self.asking != k:
                    return                          # stopped, or answered meanwhile
                from src.ai import beat_questions as bq
                self.questions[k] = list(qs or []) or bq.rules(beat, k, n)
                self._show_question(k)
            self._ui(show)
        self.host.progress(f"Thinking about beat {k + 1} of {n}")
        self.host.background(work, done)

    # ── A.57: the conversation before the beat ─────────────────────

    def _talk_step(self, k: int) -> None:
        from src.ai import beat_talk as bt, talk
        plot = self.host.llm("plot")
        beat, n = dict(self.beats[k]), len(self.beats)
        turns = list(self.talk["turns"])
        tier = self.host.tier(plot) if plot is not None else "mid"
        most = talk.most(tier)
        run, beats, n_done = self.run, [dict(b) for b in self.beats], self.next
        fallback = self._context()

        def work() -> Any:
            context = _story(self.project, self.chapter, run, beats, k, n_done, tier,
                             plot) or fallback
            private = list(getattr(run, "private", []) or [])
            return bt.step(plot, beat, k, n, context, turns, most=most, private=private)

        def done(st: Any) -> None:
            self._ui(lambda: self._on_step(k, st))
        self.host.progress(f"Thinking about beat {k + 1} of {n}")
        self.host.background(work, done)

    def _on_step(self, k: int, st: Any) -> None:
        if self.awaiting not in ("question", "reading") or self.asking != k or self.talk is None:
            return                                         # stopped, or moved on
        self.awaiting = "question"
        if st is None:
            if not self.talk["turns"]:
                self._ask_questions(k)                     # A.55's questions instead
            else:
                self._write_talked(k)                      # the talk cannot go on: write
            return
        if st.settled:
            self.talk["settled"] = st.settled
        if st.proposal is not None:                        # A.60: asked for, offered
            self._offer_proposal(k, st)
            return
        r = st.reading
        if r is None or r.kind in ("none", "rename"):
            self._after_step(k, st)
            return
        if r.kind == "delete":
            self.pending, self.awaiting = r, "deleting"
            self._after_keep = lambda: self._after_step(k, st)
            title = _s(self.beats[k].get("text"))
            self.host.links(f"As the model reads your answer, beat {k + 1}, “{title}”, should "
                            f"not be in the {self.host.word()}. Delete it from the plan?",
                            [(LINKS_DELETE[0], self._delete), (LINKS_DELETE[1], self._keep)])
            return
        old = [dict(b) for b in self.beats]
        data: Dict[str, Any] = {"id": self._event_ref(k), "description": r.description}
        if r.title and r.title != _s(self.beats[k].get("text")):
            data["rename"] = r.title
        self._apply({"update_event": data}, k)
        if r.kind == "minor":
            self.host.say(f"Beat {k + 1}'s plan now reads (as the model read your answer): "
                          f"{_s(r.description)}")
            self._after_step(k, st)
        else:
            self.host.say(f"Beat {k + 1} is now “{_s(self.beats[k].get('text'))}” (as the "
                          f"model read your answer): {_s(r.description)}")
            self._length_then(old, lambda: self._after_step(k, st))

    def _after_step(self, k: int, st: Any) -> None:
        from src.ai import talk
        if self.talk is None or self.talk["k"] != k:
            return
        first = not self.talk["turns"]
        critique = _s(getattr(st, "critique", "")) if first else ""
        question = st.question
        if critique and (st.ready or not question):        # A.60: never written over it
            question = "What would you like to do about that: change the beat, or write it?"
        elif st.ready or not question:
            self._write_talked(k)
            return
        self.talk["turns"].append(talk.Turn("model", (critique + " " if critique else "")
                                            + question))
        self.awaiting, self.asking = "question", k
        n = len(self.beats)
        read = f"The model's read: {critique}\n" if critique else ""
        lead = (f"Beat {k + 1} of {n}: “{_s(self.beats[k].get('text'))}”\n{read}{question}\n"
                "Answer, or press Write it when you are ready. You can also change the beat, "
                "delete it, or ask for help with it." if first else f"Beat {k + 1}: {question}")
        self.host.links(lead, [(LINKS_BEAT[0], lambda: self._write_now(k)),
                               (LINKS_BEAT[1], self.write_rest)])

    # ── A.60: the editor's version of the beat, when asked ─────────

    def _offer_proposal(self, k: int, st: Any) -> None:
        from src.ai import beat_talk as bt, talk
        p = st.proposal
        self.proposal = (p, st)
        self.awaiting, self.asking = "proposal", k
        self.talk["turns"].append(talk.Turn("model", bt.proposal_turn(p)))
        lead = (f"The model suggests for beat {k + 1}: “{p.title}”: {_s(p.description)}"
                + (f"\n{st.question}" if st.question else ""))
        self.host.links(lead, [(LINKS_PROPOSAL[0], lambda: self._use_proposal(k)),
                               (LINKS_PROPOSAL[1], lambda: self._not_proposal(k))])

    def _use_proposal(self, k: int) -> str:
        from src.ai import talk
        if self.awaiting != "proposal" or self.proposal is None or self.talk is None:
            return ""
        (p, st), self.proposal = self.proposal, None
        self.awaiting = "question"
        self.talk["turns"].append(talk.Turn("writer", "I take your suggestion."))
        old = [dict(b) for b in self.beats]
        data: Dict[str, Any] = {"id": self._event_ref(k), "description": p.description}
        if p.title and p.title != _s(self.beats[k].get("text")):
            data["rename"] = p.title
        self._apply({"update_event": data}, k)
        self.host.say(f"Beat {k + 1} is now “{_s(self.beats[k].get('text'))}”: "
                      f"{_s(p.description)}")
        self._length_then(old, lambda: self._after_step(k, st))
        return ""

    def _not_proposal(self, k: int) -> str:
        from src.ai import talk
        if self.awaiting != "proposal" or self.proposal is None or self.talk is None:
            return ""
        (_p, st), self.proposal = self.proposal, None
        self.awaiting = "question"
        self.talk["turns"].append(talk.Turn("writer", "Not that one."))
        self._after_step(k, st)
        return ""

    def _write_talked(self, k: int) -> str:
        from src.ai import beat_talk as bt
        t = self.talk if self.talk is not None and self.talk["k"] == k else None
        self.talk = None
        if t is None:
            return self.write(k)
        settled = t["settled"].strip()
        self.host.say(f"Writing beat {k + 1}: " + (settled or "as the plan has it, with what "
                                                          "you said") + ".")
        return self.write(k, bt.guidance(settled, t["turns"]))

    def _write_now(self, k: int) -> str:
        """**Write it**: with what was settled so far, when there was a talk."""
        if self.awaiting != "question" or self.asking != k:
            return ""
        return self._write_talked(k)

    def _show_question(self, k: int) -> None:
        """The question about beat ``k`` (again, after a later beat changed)."""
        beat, n = self.beats[k], len(self.beats)
        self.awaiting, self.asking = "question", k
        lead = (f"Beat {k + 1} of {n}: “{_s(beat.get('text'))}”\n"
                + "\n".join(self.questions.get(k) or [])
                + "\nType an answer, or write it as the plan has it. You can also change "
                  "the beat (“rename this beat to …”, “change this beat to: …”) or delete it.")
        self.host.links(lead, [(LINKS_BEAT[0], lambda: self._write_now(k)),
                               (LINKS_BEAT[1], self.write_rest)])

    # ── A.56: the beat reshaped while it is thought through ────────

    def answer(self, k: int, text: str) -> None:
        """The writer's reply to beat ``k``'s question: a command to reshape
        a beat, else read by the Plot model (an answer, or a change to the
        beat), else written with as an answer."""
        from src.ai import beat_reshape as br
        r = br.typed(text, k, len(self.beats))
        if r is not None:
            self.reshape(r)
            return
        if self.talk is not None and self.talk["k"] == k:          # A.57: the talk goes on
            from src.ai import beat_talk as bt, talk
            if _GO_ON.match(text) or _WRITE_IT.match(text) or bt.only_write(text):
                self._write_talked(k)
                return
            self.talk["turns"].append(talk.Turn("writer", text.strip()))
            self.awaiting = "reading"
            self._talk_step(k)
            return
        if _GO_ON.match(text) or _WRITE_IT.match(text):
            self.write(k, "")
            return
        plot = self.host.llm("plot")
        if plot is None:
            self.write(k, text.strip())
            return
        self.awaiting = "reading"
        beat, private = dict(self.beats[k]), list(getattr(self.run, "private", []) or [])

        def work() -> Any:
            return br.read(plot, beat, k, text, private=private)

        def done(r: Any) -> None:
            def go() -> None:
                if self.awaiting != "reading":
                    return                                # stopped meanwhile
                self.awaiting = "question"
                if r is None or r.kind == "none":
                    self.write(k, text.strip())
                else:
                    self.reshape(r)
            self._ui(go)
        self.host.progress("Reading your answer")
        self.host.background(work, done)

    def _event_ref(self, k: int) -> str:
        return str(self.beats[k].get("id") or f"beat {k + 1}")

    def reshape(self, r: Any) -> None:
        n, k = len(self.beats), r.index
        word = self.host.word()
        if not 0 <= k < n:
            self.host.say(f"The plan has {n} {_beats_word(n)}; there is no beat {k + 1}.")
            return
        title = _s(self.beats[k].get("text"))
        if k < self.next:
            self.host.say(f"Beat {k + 1}, “{title}”, is already in the {word}: change it there "
                          "(or in the Planner). The chat changes only the beats still to write.")
            return
        if r.kind == "delete":
            self.pending, self.awaiting = r, "deleting"
            lead = (f"As the model reads your answer, beat {k + 1}, “{title}”, should not be in "
                    f"the {word}. Delete it from the plan?" if r.by_model else
                    f"Delete beat {k + 1}, “{title}”, from the plan?")
            self.host.links(lead, [(LINKS_DELETE[0], self._delete),
                                   (LINKS_DELETE[1], self._keep)])
            return
        data: Dict[str, Any] = {"id": self._event_ref(k)}
        if r.title and r.title != title:
            data["rename"] = r.title
        if r.description and r.kind != "rename":
            data["description"] = r.description
        if len(data) == 1:
            self._carry_on(r, k, [])
            return
        old = [dict(b) for b in self.beats]
        self._apply({"update_event": data}, k)
        new_title = _s(self.beats[k].get("text"))
        whose = " (as the model read your answer)" if r.by_model else ""
        if r.kind == "minor":
            self.host.say(f"Beat {k + 1}'s plan now reads{whose}: {_s(r.description)}")
        elif r.kind == "rename":
            self.host.say(f"Beat {k + 1} is now “{new_title}”.")
        else:
            self.host.say(f"Beat {k + 1} is now “{new_title}”{whose}: {_s(r.description)}")
        self._carry_on(r, k, old if r.kind == "major" else [])

    def _apply(self, change: Dict[str, Any], k: int) -> str:
        change["chapter_id"] = getattr(self.chapter, "id", "")
        note = self.host.apply("update_chapter_plan", change)
        self.beats = bd.plan_beats(self.chapter, self.want)
        if self.run is not None:
            self.run.reshape(self.beats)
        self.questions = {i: q for i, q in self.questions.items() if i < k}   # before it: as they were
        return note or ""

    def _carry_on(self, r: Any, k: int, old: List[Dict[str, Any]]) -> None:
        """After a change: a new length when it moved, then the beat asked
        about again (or written with the writer's reply, when the change was
        read from it), or the question that was waiting shown again."""
        current = self.asking if self.asking >= 0 else self.next

        def then() -> Any:
            if k == current and r.guidance and r.kind in ("minor", "major"):
                self.awaiting, self.asking = "question", k
                return self.write(k, r.guidance)
            if k == current or k == self.next:
                return self.ask(self.next)
            if current in self.questions:
                return self._show_question(current)
            return self.ask(self.next)
        if old:
            self._length_then(old, then)
        else:
            then()

    def _length_then(self, old: List[Dict[str, Any]], then: Callable[[], Any]) -> None:
        new = bd.relength(self.want, old, self.beats)
        if new == self.want:
            then()
            return
        self.awaiting, self.after_length = "relength", then
        word = self.host.word()
        lead = (f"With that change the {word} would hold about {new:,} words (it was about "
                f"{self.want:,}). Or type the length you want.")
        self.host.links(lead, [(f"Make it about {new:,} words", lambda: self._set_length(new)),
                               (f"Keep about {self.want:,} words",
                                lambda: self._set_length(self.want))])

    def _set_length(self, words: int) -> str:
        if self.awaiting != "relength":
            return ""
        self.awaiting = None
        self.want = int(words)
        self.beats = bd.plan_beats(self.chapter, self.want)
        if self.run is not None:
            self.run.reshape(self.beats)
        then, self.after_length = self.after_length, None
        if then is not None:
            then()
        return ""

    def _delete(self) -> str:
        r, self.pending = self.pending, None
        if r is None or self.awaiting != "deleting":
            return ""
        self.awaiting = None
        k, title = r.index, _s(self.beats[r.index].get("text"))
        self._after_keep = None
        if self.talk is not None and self.talk["k"] == k:
            self.talk = None                           # the beat talked about is gone
        old = [dict(b) for b in self.beats]
        self._apply({"remove_events": [self._event_ref(k)]}, k)
        self.host.say(f"Beat {k + 1}, “{title}”, is out of the plan.")
        self._carry_on(r, k, old)
        return ""

    def _keep(self) -> str:
        r, self.pending = self.pending, None
        if r is None or self.awaiting != "deleting":
            return ""
        self.awaiting = "question"
        after, self._after_keep = self._after_keep, None
        if after is not None:                          # A.57: the talk goes on
            after()
            return ""
        k = self.asking if self.asking >= 0 else self.next
        if k in self.questions:
            self._show_question(k)
        else:
            self.ask(k)
        return ""

    def _ui(self, fn: Callable[[], None]) -> None:
        on_ui = getattr(self.host, "on_ui", None)
        (on_ui or (lambda f: f()))(fn)

    def write_rest(self) -> str:
        if self.awaiting != "question":
            return ""
        self.ask_all = True
        self.host.say("Writing the rest without asking. Say “stop” to stop after the beat "
                      "being written.")
        return self._write_talked(self.asking)

    def write(self, k: int, answer: str = "") -> str:
        if self.running or k != self.next or self.run is None:
            return ""
        self.awaiting, self.asking = None, -1
        self.running, self.stopping = True, False
        run, n = self.run, len(self.beats)
        self.host.progress(f"Beat {k + 1} of {n}: {_s(self.beats[k].get('text'))}")
        self.host.background(lambda: run.write(k, answer),
                             lambda text: self._ui(lambda: self._landed(k, text)))
        return ""

    def _landed(self, k: int, text: Any) -> None:
        self.running = False
        n = len(self.beats)
        if not text:
            self.awaiting = "paused"
            self._said_with_undo(f"The model gave nothing for beat {k + 1}; the beats before it "
                                 f"are in the {self.host.word()}. Say “go on” to try again.")
            return
        from src.models.own_files import NotKept
        try:
            self.lander.add(text)
        except NotKept as e:                                # LF.8d: the page is as it was
            self.awaiting = "paused"
            self.host.say(f"{e} Say “go on” to try again.")
            return
        self.next = k + 1
        self.words += len(text.split())
        said = (f"Beat {k + 1} of {n} is in the {self.host.word()}: "
                f"“{_s(self.beats[k].get('text'))}” ({len(text.split()):,} words).")
        from src.ai import reporting_check                  # Z.5: always, with no setting
        listed = reporting_check.section(self._not_in_reporting(k))
        self.host.say(said + (f"\n\n{listed}" if listed else ""))
        if self.next >= n:
            self._finish()
        elif self.stopping:
            self.stopping, self.awaiting = False, "paused"
            self._said_with_undo(f"Stopped after beat {self.next} of {n}. Say “go on” to carry "
                                 "on.")
        else:
            self.ask(self.next)

    def _not_in_reporting(self, k: Optional[int] = None) -> List[Any]:
        """Z.5: the check of beat ``k`` (or the whole draft) against the cards."""
        try:
            return self.run.not_in_reporting(k) if self.run is not None else []
        except Exception as e:                              # noqa: BLE001
            print(f"[beat draft] reporting check: {e}")
            return []

    def _said_with_undo(self, words: str) -> None:
        if self.lander is not None and getattr(self.lander, "added", 0):
            self.host.links(words, [("Undo all", self.undo)])
        else:
            self.host.say(words)

    def _finish(self) -> None:
        n = len(self.beats)
        label = _label(self.host, self.chapter)
        lines = [f"{label.capitalize()} is written: {n} {_beats_word(n)}, {self.words:,} words, "
                 f"in the {self.host.word()}."]
        cut = getattr(self.run.engine(), "cut_back", 0) if self.run is not None else 0
        if cut:
            lines.append(f"{cut} {'beat was' if cut == 1 else 'beats were'} still cut short "
                         "after carrying on, and ended at the last whole sentence.")
        placed = list(getattr(self.run, "placed", []) or []) if self.run is not None else []
        if placed:                                       # A.61
            lines.append(f"The {len(placed)} {'piece' if len(placed) == 1 else 'pieces'} you "
                         "kept are in, word for word.")
            for k, how in placed:
                if how == "at the end":
                    lines.append(f"One kept piece is at the end of beat {k + 1}: the model "
                                 "did not mark a place for it. Move it if it belongs elsewhere.")
        if n > 1:
            lines.append("Say “improve the transitions” to smooth where the beats meet.")
        from src.ai import reporting_check                  # Z.5: above Undo all, always
        listed = reporting_check.section(self._not_in_reporting())
        if listed:
            lines.append(listed)
        _written(self.owner)[getattr(self.chapter, "id", "")] = {
            "texts": [self.run.texts.get(k, "") for k in range(n)],
            "lander": self.lander, "chapter": self.chapter, "project": self.project,
            "private": list(getattr(self.run, "private", []) or [])}
        _runs(self.owner).pop(self.host.chat_id, None)
        self.awaiting = None
        self.host.links("\n".join(lines), [("Undo all", self.undo)])

    def undo(self) -> str:
        if self.running:
            return "Stop the writing first (say “stop”)."
        words = self.lander.undo() if self.lander is not None else "Nothing to undo."
        _written(self.owner).pop(getattr(self.chapter, "id", ""), None)
        self.lander, self.next, self.words, self.run = None, 0, 0, None
        self.awaiting = None
        _runs(self.owner).pop(self.host.chat_id, None)
        return words

    def takes(self, text: str) -> bool:
        """Whether :meth:`on_message` would take ``text`` (nothing done)."""
        text = text or ""
        if self.awaiting in ("offer", "length"):
            return self.awaiting == "length" or bool(bd.parse_length(text))
        if self.running:
            return True
        if _STOP.match(text):
            return True
        if self.awaiting in ("relength", "deleting", "reading", "proposal"):
            return True
        if self.awaiting == "paused":
            from src.ai import beat_reshape as br
            return (bool(_GO_ON.match(text)) and self.next < len(self.beats)) or \
                br.typed(text, self.next, len(self.beats)) is not None
        if self.awaiting == "question":
            return not _TRANSITIONS.search(text) and not _SPLIT.match(text)
        return False

    def on_message(self, text: str) -> bool:
        text = text or ""
        n = len(self.beats)
        if self.awaiting in ("offer", "length"):
            want = bd.parse_length(text)
            if want:
                out = self.take_length(want)
                if out:
                    self.host.say(out)
                return True
            if self.awaiting == "length":
                if _STOP.match(text):
                    self._drop()
                    self.host.say("Not now, then.")
                    return True
                self.host.say("Say a number of words, such as 3000.")
                return True
            return False
        if self.awaiting == "relength":                  # A.56
            want = bd.parse_length(text)
            if want:
                self._set_length(want)
            else:
                self.host.say("Choose a length above, or type one, such as 3000.")
            return True
        if self.awaiting == "deleting":
            if _YES.match(text):
                self._delete()
                return True
            self._keep()
            if _NO.match(text):
                return True
        if self.awaiting == "proposal" and not _STOP.match(text):       # A.60
            k = self.asking
            if _USE.match(text):
                self._use_proposal(k)
            elif _NOT.match(text):
                self._not_proposal(k)
            else:                                    # a reply to it: the talk goes on
                self.proposal, self.awaiting = None, "question"
                self.answer(k, text)
            return True
        if self.awaiting == "reading":
            if _STOP.match(text):
                self.awaiting = "paused"
                self.host.say(f"Stopped before beat {self.next + 1} of {n}. Say “go on” to "
                              "carry on.")
            else:
                self.host.say("Reading your answer; your message waits.")
            return True
        if _STOP.match(text):
            if self.running:
                self.stopping = True
                self.host.say("Stopping after the beat being written.")
            elif self.awaiting in ("question", "proposal"):
                self.proposal = None
                self.awaiting = "paused"
                self._said_with_undo(f"Stopped before beat {self.next + 1} of {n}. Say “go on” "
                                     "to carry on.")
            else:
                self.host.say("Nothing is being written.")
            return True
        if self.running:
            self.host.say(f"Still writing beat {self.next + 1} of {n}; "
                          "your message waits. Say “stop” to stop.")
            return True
        if self.awaiting == "paused" and _GO_ON.match(text) and self.next < n:
            self.ask_all = False
            self.ask(self.next)
            return True
        if self.awaiting == "paused":
            from src.ai import beat_reshape as br
            r = br.typed(text, self.next, n)
            if r is not None:
                self.ask_all = False
                self.asking = -1
                self.reshape(r)
                return True
        if self.awaiting == "question" and not _TRANSITIONS.search(text) \
                and not _SPLIT.match(text):
            self.answer(self.asking, text)
            return True
        return False


def _story(project: Any, chapter: Any, run: Any, beats: List[Dict[str, Any]], k: int,
           done: int, tier: str, llm: Any = None) -> str:
    """A.60: what the talk about beat ``k`` knows of the story (in the
    background: the run's brief is gathered once); "" when it cannot be
    gathered (the talk then has the chapter's beats and last words).
    X.9 (P12): the brief is gathered for the talk's own model (the plot
    model's tier) when it differs from the writing model's, once a run;
    ``llm``'s window holds the amount."""
    try:
        from src.ai import beat_context as bx
        eng = run.engine() if run is not None else None
        brief = _talk_brief(project, chapter, run, eng, tier)
        written = getattr(getattr(eng, "running", None), "text", "") or ""
        return bx.for_talk(project, chapter, beats, k, brief=brief, written=written, done=done,
                           tier=tier, private=list(getattr(run, "private", []) or []),
                           llm=llm)
    except Exception as e:                                  # noqa: BLE001
        print(f"[beat draft] story context: {e}")
        return ""


_BIG = ("large", "frontier")


def _talk_brief(project: Any, chapter: Any, run: Any, eng: Any, tier: str) -> Any:
    """The drafting brief for the beat talk's tier: the run's own when the
    writing model's tier gathers the same size; else gathered once for
    the talk's and kept on the run."""
    brief = getattr(eng, "brief", None)
    if brief is None or (tier in _BIG) == (getattr(eng, "tier", "mid") in _BIG):
        return brief
    kept = getattr(run, "_talk_brief", None)
    if kept is not None:
        return kept
    try:
        from src.ai import draft_brief
        got = draft_brief.brief_for(project, chapter, large=tier in _BIG)
    except Exception as e:                                  # noqa: BLE001
        print(f"[beat draft] talk brief: {e}")
        return brief
    try:
        run._talk_brief = got
    except Exception:
        pass
    return got


def holds(mw: Any, message: str) -> bool:
    """6 Dec (the writer's report): a chapter being written beat by beat in
    the active chat takes the reply it waits for (an answer to a beat's
    question, a length, "stop", "go on") before the routes that come
    before the drafting chat: the passage in hand, a told plan, the story
    so far. An answer such as "end on a line of dialogue" read to them as
    a passage, so the beat never had it and the next beats never wrote."""
    try:
        from src.ui import draft_choice                 # A.61: the draft there, being chosen for
        if draft_choice.holds(mw, message):
            return True
        runs = getattr(mw, "_beat_runs", None) or {}
        if not runs:
            return False
        chats = getattr(mw, "_chats", None)
        w = runs.get(getattr(chats, "active_id", "") or "")
        return w is not None and w.project is getattr(mw, "current_project", None) \
            and w.takes(message)
    except Exception as e:                                  # noqa: BLE001
        print(f"[beat draft] holds: {e}")
        return False


# ── "improve the transitions" ────────────────────────────────────────────

def transitions(owner: Any, host: Any, message: str = "") -> bool:
    """False when nothing was written beat by beat here and the message does
    not name beats: the general chat answers it, as before."""
    if not _written(owner) and not re.search(r"(?i)\bbeats?\b", message or ""):
        return False
    llm = host.llm("rephrase")
    if llm is None:
        host.say("Smoothing the transitions needs a model: choose one for Writing in "
                 "Settings.")
        return True
    done_by = _written(owner)
    open_ch = getattr(host, "open_chapter", None)
    rec = done_by.get(getattr(open_ch, "id", None)) if open_ch is not None else None
    if rec is None and done_by:
        rec = list(done_by.values())[-1]
    if rec is None or rec.get("project") is not host.project:
        host.say(f"I can smooth the transitions of a {host.word()} written beat by beat in this "
                 "chat; none has been yet.")
        return True
    from src.ai import beat_seams
    lander, texts = rec["lander"], rec["texts"]
    found = beat_seams.find(lander.text(), texts)
    if not found:
        host.say("Every join between the beats has been changed since they were written, so "
                 "I left them as they are.")
        return True
    label = _label(host, rec["chapter"])
    context = f"From {label}, “{_s(getattr(rec['chapter'], 'title', ''))}”."
    private = rec.get("private") or []
    host.progress(f"Smoothing {len(found)} transitions")

    def work() -> List[Any]:
        return [(s, beat_seams.smooth(llm, s, context, private)) for s in found]

    def done(results: Any) -> None:
        def put() -> None:
            now = lander.text()
            edits = [(s.start, s.end, new) for s, new in (results or [])
                     if new and now[s.start:s.end] == s.text]
            if not edits:
                host.say("None of the transitions could be smoothed without losing something; "
                         "they are as they were.")
                return
            back = lander.replace(edits)          # a smoothed join is not found again

            def undo() -> str:
                lander.replace(back)
                return "The transitions are as the beats left them."
            host.links(f"Smoothed {len(edits)} of {len(found)} transitions in {label}"
                       + ("." if len(edits) == len(found) else
                          "; the rest would have lost a name or a line of dialogue, so they "
                          "are as they were."),
                       [("Undo the transitions", undo)])
        on_ui = getattr(host, "on_ui", None)
        (on_ui or (lambda f: f()))(put)
    host.background(work, done)
    return True


# ── Typed: split a beat, the long beats ──────────────────────────────────

def typed(host: Any, message: str) -> bool:
    """"split beat 3", "which beats are too long?" for the open chapter."""
    chapter = getattr(host, "open_chapter", None)
    if chapter is None or not has_beats(chapter):
        return False
    m = _SPLIT.match(message or "")
    if m:
        k = int(m.group(1)) - 1
        beats = bs.beats_of(chapter)
        if not 0 <= k < len(beats):
            host.say(f"The plan has {len(beats)} beats; there is no beat {k + 1}.")
            return True
        parts = bs.split(beats[k])
        if len(parts) < 2:
            host.say(f"Beat {k + 1} holds one thing that happens; I found nowhere to split it. "
                     "Say where, as a new beat (“add a beat after beat "
                     f"{k + 1}: …”).")
            return True
        data = bs.split_plan(chapter, [k]) if k in {lb.index for lb in bs.long_beats(beats)} \
            else _split_one(chapter, k, parts)
        data["chapter_id"] = getattr(chapter, "id", "")
        note = host.apply("update_chapter_plan", data)
        host.say(f"Beat {k + 1} is now {len(parts)} beats: "
                 + " · ".join(f"“{_s(p['text'])}”" for p in parts) + "." if note else
                 note or "Nothing was changed.")
        return True
    if _WHICH_LONG.search(message or "") and "?" in (message or "") or \
            re.match(r"(?i)^\s*(?:find|show)\s+(?:the\s+)?long\s+beats\b", message or ""):
        longs = bs.long_beats(bs.beats_of(chapter))
        if not longs:
            host.say("No beat looks too long for one request.")
        else:
            host.say("\n".join(lb.words() for lb in longs)
                     + "\nSay “split beat N” to split one.")
        return True
    return False


def _split_one(chapter: Any, k: int, parts: List[Dict[str, Any]]) -> Dict[str, Any]:
    from src.ai import beat_arc
    out = []
    for i, b in enumerate(bs.beats_of(chapter)):
        if i == k:
            out += [dict(p, stage=b.get("stage") or "") for p in parts]
        else:
            out.append({"text": b["text"], "description": b["description"],
                        "stage": b.get("stage") or ""})
    return {"replace_events": beat_arc.shape(out)}


# ── The call lines ───────────────────────────────────────────────────────

def route_open(owner: Any, host: Any, message: str) -> bool:
    """A chapter being written (or stopped) in this chat takes "stop" and
    "go on" first; then the typed commands."""
    w = _runs(owner).get(getattr(host, "chat_id", ""))
    if w is not None and w.project is not getattr(host, "project", None):
        _runs(owner).pop(host.chat_id, None)
        w = None
    if w is not None and w.on_message(message):
        return True
    if _TRANSITIONS.search(message or "") and transitions(owner, host, message):
        return True
    return typed(host, message)


def offer(owner: Any, host: Any, chapter: Any, talk: Callable[[], str],
          held: Optional[str] = None, keeps: Optional[List[tuple]] = None,
          old_text: str = "") -> bool:
    """A drafting request for a chapter whose plan has beats. A.61:
    ``held`` ("new", "wipe", "redo" or "after") when the writer has chosen what happens
    to the draft there; ``keeps``: the pieces of it to keep word for word."""
    if not has_beats(chapter):
        return False
    w = Writing(owner, host, chapter)
    w.held, w.keeps, w.old_text = held, list(keeps or []), old_text
    w.offer(talk)
    return True


# ── Where each beat goes ─────────────────────────────────────────────────

class EditorLander:
    """Each beat into the open chapter's editor, through the cursor (so
    Ctrl+Z takes it back), the chapter saved to the model after each.
    ``fresh`` with text there: the first beat replaces it. A.61: ``fresh``
    is how ("new": the text there stays as its own draft and a new one is
    started; "redo": a copy is saved and the draft in use written over;
    "wipe": written over, asked first; True is "new"), through
    ``beat_draft.prepare``; Undo all takes the drafts it added away again."""

    def __init__(self, mw: Any, ce: Any, chapter: Any, fresh: bool, project: Any):
        self.mw, self.ce, self.chapter, self.fresh, self.project = mw, ce, chapter, fresh, project
        self.start: Optional[int] = None
        self.before_html = ""
        self.replaced = False
        self.added = 0
        self.drafts_before: Optional[tuple] = None   # (how many, the one in use)

    def _gone(self) -> bool:
        try:
            from PyQt6 import sip
            return sip.isdeleted(self.ce.editor)
        except Exception:                                   # noqa: BLE001
            return True

    def add(self, text: str) -> None:
        if self._gone() or getattr(self.ce, "chapter", None) is not self.chapter:
            # the writer opened another chapter: into this one's text instead
            from src.ai import beat_draft
            if not isinstance(getattr(self, "_fallback", None), beat_draft.Lander):
                self._fallback = beat_draft.Lander(self.project, self.chapter, fresh=False)
            self._fallback.add(text)
            self.added += 1
            return
        from src.ui import writer_insert
        from src.data import drafted_text
        editor = self.ce.editor
        from src.ai import beat_draft as bd
        how = bd.how_of(self.fresh)
        mode = "append_to_chapter"
        if self.start is None:
            self.before_html = editor.toHtml()
            have = editor.toPlainText().strip()
            self.replaced = bool(how != bd.AFTER and have)
            self.start = 0 if self.replaced else len(editor.toPlainText())
            if self.replaced:                            # A.61: the drafts, then over it
                from src.ui import before_rewrite
                try:                                        # LF.8d: kept, or nothing changes
                    before_rewrite.take_page(self.mw, self.ce, self.chapter)
                except before_rewrite.NotKept:
                    self.start, self.replaced = None, False
                    raise
                ch = self.chapter
                self.drafts_before = (len(ch.revisions), ch.active_revision_number)
                pdir = None
                try:
                    pdir = self.ce._get_project_dir()
                except Exception:                           # noqa: BLE001
                    pass
                if pdir is None:
                    pdir = bd.project_dir_of(self.project)
                try:
                    bd.prepare(ch, how, pdir, self.project)
                except before_rewrite.NotKept:
                    self.start, self.replaced, self.drafts_before = None, False, None
                    raise
                from PyQt6.QtGui import QTextCursor
                cur = editor.textCursor()
                cur.select(QTextCursor.SelectionType.Document)
                cur.insertText(text.strip())
                editor.setTextCursor(cur)
                mode = ""
        if mode:
            writer_insert.insert(self.mw, self.ce, text.strip(), mode)
        drafted_text.record(self.project, self.chapter.id, text, how="draft")
        self.added += 1
        try:
            editor.ensureCursorVisible()
            self.ce.save_to_model()
            self.mw._on_content_changed()
        except Exception as e:                              # noqa: BLE001
            print(f"[beat draft] saved: {e}")
        from src.ui import section_drafts_ui                # Z.15: a paper's marks linked
        section_drafts_ui.link_taken(self.ce, self.project, self.chapter, text)

    def undo(self) -> str:
        fb = getattr(self, "_fallback", None)
        if fb is not None:
            fb.undo()
        if self.start is None or self._gone():
            return "Nothing was put in the chapter." if fb is None else \
                f"{getattr(self.chapter, 'title', '') or 'The chapter'} is as it was."
        from PyQt6.QtGui import QTextCursor
        editor = self.ce.editor
        cur = editor.textCursor()
        cur.beginEditBlock()
        if self.replaced:
            cur.select(QTextCursor.SelectionType.Document)
            cur.insertHtml(self.before_html)
            if self.drafts_before is not None:           # A.61: the drafts it added go
                n, active = self.drafts_before
                del self.chapter.revisions[n:]
                self.chapter.active_revision_number = active
                self.drafts_before = None
        else:
            cur.setPosition(min(self.start, len(editor.toPlainText())))
            cur.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
            cur.removeSelectedText()
        cur.endEditBlock()
        self.start = None
        try:
            self.ce.save_to_model()
            self.mw._on_content_changed()
        except Exception as e:                              # noqa: BLE001
            print(f"[beat draft] undo saved: {e}")
        return f"{getattr(self.chapter, 'title', '') or 'The chapter'} is as it was."

    # A.55: the transitions smoothed in place (through the cursor: Ctrl+Z
    # takes them back too), and back
    def _showing(self) -> bool:
        return not self._gone() and getattr(self.ce, "chapter", None) is self.chapter

    def text(self) -> str:
        return self.ce.editor.toPlainText() if self._showing() else (self.chapter.content or "")

    def replace(self, edits: List[tuple]) -> List[tuple]:
        if not self._showing():
            ch = self.chapter
            ch.content, back = bd.apply_edits(ch.content or "", edits)
            if hasattr(ch, "html_content"):
                ch.html_content = ""
            try:
                self.mw._on_content_changed()
            except Exception:                               # noqa: BLE001
                pass
            return back
        from PyQt6.QtGui import QTextCursor
        editor = self.ce.editor
        _new, back = bd.apply_edits(editor.toPlainText(), edits)
        cur = editor.textCursor()
        cur.beginEditBlock()
        for start, end, new in sorted(edits, key=lambda e: -e[0]):
            cur.setPosition(start)
            cur.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            cur.insertText(new)
        cur.endEditBlock()
        try:
            self.ce.save_to_model()
            self.mw._on_content_changed()
        except Exception as e:                              # noqa: BLE001
            print(f"[beat draft] transitions saved: {e}")
        return back


class ChapterLander:
    """``beat_draft.Lander`` for a chapter not open in the editor, the
    project marked changed after each beat."""

    def __init__(self, mw: Any, inner: Any):
        self.mw, self.inner = mw, inner

    @property
    def added(self) -> int:
        return self.inner.added

    def add(self, text: str) -> None:
        self.inner.add(text)
        try:
            self.mw._on_content_changed()
        except Exception:                                   # noqa: BLE001
            pass

    def undo(self) -> str:
        out = self.inner.undo()
        try:
            self.mw._on_content_changed()
        except Exception:                                   # noqa: BLE001
            pass
        return out

    def text(self) -> str:
        return self.inner.text()

    def replace(self, edits: List[tuple]) -> List[tuple]:
        back = self.inner.replace(edits)
        try:
            self.mw._on_content_changed()
        except Exception:                                   # noqa: BLE001
            pass
        return back

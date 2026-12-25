"""Drafting through the chat: the chat's side (piece A.24, 4 Dec).

**Getting in.** Only by typing ("draft chapter 7", "outline the next
chapter with me": ``draft_intent.detect``), in every chat mode. Nothing on
screen offers it. The chat confirms first: **Start · Not now**.

**While a session is open** in a chat, every message in that chat comes
here first (:func:`route`). A side question ("what colour are Mara's
eyes?") is answered as usual and the session waits; the chat says so in
a line.

**The stages**, decided by code (A.20's session keeps where it is): what
is known; what must be fixed first (**Fix it first · Not a problem · Go
on anyway**); the questions, a round at a time, then the payoff and
**Save to the project**; ideas (asked first), for the chapter and the
story; the outline (**Use this outline · Change it · Stop here**); the
approval (**I'll choose each beat · Choose for me, I'll review after**
and **Write it · Change something · Not yet**); the draft, in the
background, with the beat window when the writer chooses each beat;
the report (**Put it in the chapter · Show it here first · Leave it**,
and "Compare versions of beat N"); carrying it back (**Make the
changes · Not now**) and the habits (**Keep as rules · Show me · Not
rules**). No prose is asked for before **Write it**.

The flow talks to the window through a small host (:class:`Host`), so the
tests run it end to end on a stand-in. :class:`WindowHost` is the main
window's.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

_SIDE = re.compile(r"(?i)^\s*(?:what|who|where|when|why|how|which|is|are|does|did|can|could)\b"
                   r".*\?\s*$")
_KEPT = re.compile(r"(?i)\bwhat\s+(?:have\s+you|has\s+the\s+app|did\s+you)\s+kept?\b.{0,30}"
                   r"\bmy\s+drafts?\b")
_RESUME = re.compile(r"(?i)^\s*(?:go\s+on|carry\s+on|continue|resume|let'?s\s+go\s+on|"
                     r"pick\s+(?:it\s+)?up)\b(?!.*\b(?:not|don'?t)\b)")
_STOP = re.compile(r"(?i)^\s*(?:stop|stop\s+here|cancel|end\s+(?:it|this|the\s+session)|quit)"
                   r"\s*[.!]?\s*$")


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _without_links(text: str, links: Sequence[str]) -> str:
    """A message without its trailing line of link words (shown as links)."""
    lines = text.rstrip().split("\n")
    while lines and (not lines[-1].strip() or any(lines[-1].strip() == " · ".join(l)
                                                  for l in links)):
        lines.pop()
    return "\n".join(lines)


class Host:
    """What the flow needs from the window. The tests give a stand-in."""
    project: Any = None
    chat_id: str = ""
    open_chapter: Any = None

    def say(self, text: str) -> None: ...
    def links(self, lead: str, options: List[Tuple[str, Callable[[], str]]]) -> None: ...
    def llm(self, task: str) -> Any: ...
    def tier(self, llm: Any) -> str: return "mid"
    def local(self, llm: Any) -> bool: return False
    def model_name(self, llm: Any) -> str: return getattr(llm, "model_name", "") or ""
    def apply(self, tag: str, data: Dict[str, Any]) -> str: ...
    def background(self, fn: Callable[[], Any], done: Callable[[Any], None]) -> None: ...
    def progress(self, words: str) -> None: ...
    def open_beat_window(self, flow: "Flow", beat: int, versions: List[Any]) -> None: ...
    def land(self, chapter: Any, text: str) -> str: ...
    def word(self) -> str: return "chapter"
    def open_and_empty(self, chapter: Any) -> bool: return False

    def on_ui(self, fn: Callable[[], None]) -> None:       # 6 Dec: beat by beat
        fn()

    def lander(self, chapter: Any, fresh: bool) -> Any:
        from src.ai import beat_draft
        return beat_draft.Lander(self.project, chapter, fresh=fresh)


class Flow:
    """One drafting session in one chat."""

    def __init__(self, host: Host, store: Any, session: Any, chapter: Any):
        from src.ai import draft_interview
        from src.ai.draft_brief import brief_for
        from src.ui import draft_replies
        host = draft_replies.Recording(host)            # A.38: typed answers to the links
        self.host, self.store, self.session, self.chapter = host, store, session, chapter
        self.project = host.project
        self.plot = host.llm("plot")
        self.tier = host.tier(self.plot) if self.plot is not None else "none"
        self.brief = brief_for(self.project, chapter, large=self.tier in ("large", "frontier"))
        self.interview = draft_interview.Interview(self.brief, session, tier=self.tier)
        self.awaiting = ""                  # what a typed message answers
        self.offer = None                   # the last ideas offered
        self.outline = None                 # the outline shown
        self.report = None
        self.stopping = False
        self.waiter = None
        self.window_versions: Dict[int, List[Any]] = {}
        self.choose_each = True

    # ── Small helpers ───────────────────────────────────────────────

    @property
    def w(self) -> str:
        return self.host.word()

    @property
    def label(self) -> str:
        return f"{self.w} {getattr(self.chapter, 'number', '')}".strip()

    def save(self) -> None:
        try:
            self.store.save()
        except Exception as e:                              # noqa: BLE001
            print(f"[draft chat] session not saved: {e}")

    def _step(self, fn: Callable[[], None]) -> Callable[[], str]:
        """A link's action: run the next step, say nothing more itself."""
        def run() -> str:
            fn()
            return ""
        return run

    # ── Stage 1 and 2 ───────────────────────────────────────────────

    def begin(self) -> None:
        from src.data import drafted_text
        self.session.go_to("known")
        lines = [self.brief.as_words()]
        if self.session.target == "chapter_draft":
            lines.append(drafted_text.voice_ready(self.project).words)
        from src.ui import section_drafts_ui                # Z.15: once, in a paper
        once = section_drafts_ui.first_line(self.project, getattr(self, "chapter", None))
        if once:
            lines.append(once)
        self.host.say("\n\n".join(lines))
        self.save()
        self.blocks()

    def blocks(self) -> None:
        from src.ai import draft_blocks
        self.session.go_to("blocks")
        passed = [i.get("key") for i in self.session.issues]
        found = draft_blocks.blocks(self.project, self.chapter, self.brief, passed=passed)
        stops = draft_blocks.stops(found)
        notes = [b for b in found if b not in stops]
        if notes and not self.session.running.get("notes_said"):
            self.host.say("Worth knowing before we go on:\n" + "\n".join(
                f"- {b.words}" for b in notes))
            self.session.running["notes_said"] = True
        if not stops:
            self.save()
            self.questions()
            return
        b = stops[0]

        def fix() -> str:
            self.save()
            return (f"Stopped here so you can fix it. Say “draft {self.label}” again when it is "
                    "done, and we go on from here.")

        def not_a_problem() -> str:
            draft_blocks.dismiss(self.project, b)
            self.session.issues.append({"key": b.key, "what": b.words, "how": "not a problem"})
            self.blocks()
            return ""

        def go_on() -> str:
            self.session.issues.append({"key": b.key, "what": b.words, "how": "go on anyway"})
            self.blocks()
            return ""
        lead = "Before we go on: " + b.words + (f" ({b.where})" if b.where else "")
        self.host.links(lead, [("Fix it first", fix), ("Not a problem", not_a_problem),
                               ("Go on anyway", go_on)])

    # ── Stage 3: questions and the payoff ───────────────────────────

    def questions(self) -> None:
        self.session.go_to("questions")
        rnd = self.interview.next_round(self.plot)
        self.save()
        if rnd.done:
            self.payoff()
            return
        self.awaiting = "answers"
        self.host.say(rnd.words() + "\n\nAnswer in your own words. When only the nice-to-haves "
                      "are left, say “go on” and I will note what I assumed.")

    def _answers(self, text: str) -> None:
        if self.interview.may_go_on(text):
            from src.ai import draft_gaps
            for g in draft_gaps.gaps(self.brief, self.interview.answers):
                if g.weight == "should" and g.what not in self.session.assumptions:
                    self.session.assumptions.append(g.what)
            self.awaiting = ""
            self.payoff()
            return
        self.interview.read(text, self.plot)
        self.save()
        self.questions()

    def payoff(self) -> None:
        from src.ai import draft_payoff
        found = draft_payoff.payoff_rules(self.session.payoff, None, self.brief)
        if not found:
            self.session.agree_payoff(self.session.payoff)
            self.save()
            self.offer_save()
            return

        def keep() -> str:
            self.session.agree_payoff(self.session.payoff)
            self.save()
            self.offer_save()
            return ""

        def change() -> str:
            for k in ("payoff_turns", "payoff_moment"):
                self.interview.answers.pop(k, None)
            self.session.answers = [a for a in self.session.answers
                                    if a["key"] not in ("payoff_turns", "payoff_moment")]
            self.questions()
            return ""
        lead = "About the payoff:\n\n" + "\n\n".join(f.words for f in found)
        self.host.links(lead, [("Keep it", keep), ("Change it", change)])

    def offer_save(self) -> None:
        data = self.interview.plan_change()
        if not data:
            self.ideas()
            return

        def save() -> str:
            words = self.interview.save(lambda tag, d: self.host.apply(
                tag, dict(d, chapter_id=self.chapter.id)))
            self.save()
            self.ideas()
            return words

        def not_now() -> str:
            self.ideas()
            return ""
        self.host.links(f"Save your answers to {self.label}'s plan in the Planner?",
                        [("Save to the project", save), ("Not now", not_now)])

    # ── Stage 4: ideas ──────────────────────────────────────────────

    def ideas(self) -> None:
        from src.ai import draft_ideas
        self.session.go_to("ideas")
        self.save()
        if not draft_ideas.may_offer(self.session):
            self.outline_step()
            return

        def yes() -> str:
            self.chapter_ideas()
            return ""

        def no() -> str:
            draft_ideas.decline(self.session)
            self.save()
            self.outline_step()
            return ""
        self.host.links(draft_ideas.ask_line(self.w), [("Yes", yes), ("No", no)])

    def chapter_ideas(self, like: Any = None) -> None:
        from src.ai import draft_ideas
        self.host.progress("Thinking of ideas")
        self.host.background(lambda: draft_ideas.for_chapter(self.plot, self.brief, self.session,
                                                             tier=self.tier, like=like),
                             self._show_ideas)

    def _show_ideas(self, offer: Any) -> None:
        from src.ai import draft_ideas
        self.save()
        if offer is None or not offer.ideas:
            self.host.say(getattr(offer, "said", "") or "I had no ideas to offer.")
            self.story_ideas()
            return
        self.offer = offer
        self.awaiting = "ideas"
        opts: List[Tuple[str, Callable[[], str]]] = []
        for i, idea in enumerate(offer.ideas):
            opts.append((f"Use {i + 1}", lambda k=i: self._take(k, "")))
        opts.append(("None of these", lambda: self._no_ideas()))
        opts.append(("More", lambda: self._more(None)))
        self.host.links(_without_links(offer.words(self.w), []).rsplit("\n\n", 1)[0], opts)

    def _take(self, k: int, how: str) -> str:
        from src.ai import draft_ideas
        draft_ideas.take(self.session, self.offer.ideas[k], how)
        self.awaiting = ""
        self.save()
        self.story_ideas()
        return f"Taken: idea {k + 1}" + (f" ({how})" if how else "") + "."

    def _no_ideas(self) -> str:
        self.awaiting = ""
        self.story_ideas()
        return ""

    def _more(self, k: Optional[int]) -> str:
        like = self.offer.ideas[k] if (k is not None and self.offer is not None) else None
        self.chapter_ideas(like)
        return ""

    def _ideas_typed(self, text: str) -> bool:
        from src.ai import draft_ideas
        verb, k, how = draft_ideas.read_choice(text, self.offer)
        if verb == "use":
            self.host.say(self._take(k, how))
        elif verb == "none":
            self._no_ideas()
        elif verb == "more":
            self._more(k)
        else:
            return False
        return True

    def story_ideas(self) -> None:
        from src.ai import draft_ideas
        offer = draft_ideas.for_story(self.project, self.chapter, self.plot, self.session,
                                      brief=self.brief, tier=self.tier)
        self.save()
        if not offer.ideas:
            self.outline_step()
            return
        opts: List[Tuple[str, Callable[[], str]]] = []
        for i, idea in enumerate(offer.ideas):
            def keep(idea=idea) -> str:
                words = self.host.apply("update_chapter_plan",
                                        dict(draft_ideas.as_note(idea), chapter_id=self.chapter.id))
                self.outline_step()
                return words
            opts.append((f"Keep {i + 1} as a note", keep))
        opts.append(("Leave them", self._step(self.outline_step)))
        self.host.links(offer.words(self.w).rsplit("\n\n", 1)[0], opts)

    # ── Stage 5: the outline ───────────────────────────────────────

    def outline_step(self, change: str = "") -> None:
        from src.ai import draft_engine
        self.session.go_to("outline")
        self.save()
        self.host.progress(f"Outlining {self.label}")
        if change and self.outline is not None:
            job = lambda: draft_engine.change(self.plot, self.brief, self.session, self.outline,
                                              change, tier=self.tier)
        else:
            job = lambda: draft_engine.outline(self.plot, self.brief, self.session, tier=self.tier)
        self.host.background(job, self._show_outline)

    def _show_outline(self, out: Any) -> None:
        from src.ai import draft_engine
        self.outline = out
        if getattr(out, "said", ""):
            self.host.say(out.said)
        if not out.beats:
            self.host.say(f"I could not make an outline for {self.label}. Tell me what happens "
                          "in it, and I will try again.")
            self.awaiting = "outline_change"
            return
        self.awaiting = "outline_change"
        lead = _without_links(out.words(self.w), [draft_engine.LINKS_OUTLINE])
        self.host.links(lead, [("Use this outline", self._use_outline),
                               ("Change it", self._change_outline),
                               ("Stop here", self._stop_link)])

    def _use_outline(self) -> str:
        from src.ai import draft_engine
        out = self.outline
        words = self.host.apply("update_chapter_plan",
                                dict(draft_engine.plan_data(out.beats), chapter_id=self.chapter.id))
        draft_engine.agree(self.session, out.beats)
        self.awaiting = ""
        try:                                            # A.51: a moment the genre owes
            from src.ui import genre_ask
            genre_ask.after_outline(self)
        except Exception as e:                          # noqa: BLE001
            print(f"[draft chat] genre: {e}")
        if self.session.target == "chapter_outline":
            self.session.go_to("approval")
            self.session.stage = "done"
            self.save()
            then = getattr(self, "then_write", None)
            if then is not None:                        # A.61: planned to be written
                self.host.say(words + f"\n\nThe outline for {self.label} is agreed, and its "
                              "beats are in the Planner. Now the writing.")
                then()
                return ""
            return words + f"\n\nThe outline for {self.label} is agreed. That is all for this one."
        self.save()
        self.approval()
        return words

    def _change_outline(self) -> str:
        self.awaiting = "outline_change"
        return "Tell me what to change (“swap 2 and 3”, “cut the dream”, “she should lose the " \
               "argument”)."

    # ── Stage 6: approval ──────────────────────────────────────────

    def approval(self) -> None:
        from src.ai import draft_engine
        from src.data import drafted_text
        self.session.go_to("approval")
        self.save()
        writer = self.host.llm("rephrase")
        models = [("Writing", self.host.model_name(writer) or "the Writing model")]
        book = self.host.llm("book")
        if book is not None:
            models.append(("The read", self.host.model_name(book) or "the Book check model"))
        text = draft_engine.about_to_write(
            self.brief, self.session, models=models, local=self.host.local(writer),
            tier=self.host.tier(writer) if writer is not None else self.tier,
            own=drafted_text.voice_ready(self.project))
        text = _without_links(text, [draft_engine.LINKS_APPROVAL, draft_engine.LINKS_CHOOSING])
        self.awaiting = "approval"

        def each() -> str:
            self.choose_each = True
            return "You will choose each beat before the next is written."

        def for_me() -> str:
            self.choose_each = False
            return "I will choose; you review after."
        self.host.links(text, [("I'll choose each beat", each),
                               ("Choose for me, I'll review after", for_me)])
        self.host.links("", [("Write it", self._write_it),
                             ("Change something", self._change_something),
                             ("Not yet", lambda: "I will wait. Say “go on” when you are ready.")])

    def _change_something(self) -> str:
        self.awaiting = "change_what"
        return "What would you like to change: the payoff, the ideas, or the outline (say how)?"

    def _change_what(self, text: str) -> None:
        low = text.lower()
        self.awaiting = ""
        if "payoff" in low:
            for k in ("payoff_turns", "payoff_moment"):
                self.interview.answers.pop(k, None)
            self.session.answers = [a for a in self.session.answers
                                    if a["key"] not in ("payoff_turns", "payoff_moment")]
            self.session.payoff = {}
            self.questions()
        elif "idea" in low:
            self.session.ideas_declined = False
            self.ideas()
        else:
            self.outline_step(change=text)

    # ── Stage 7: the draft ─────────────────────────────────────────

    def _write_it(self) -> str:
        from src.ai import beat_choice, draft_engine
        self.session.approve("Write it", self.choose_each)
        ok, why = self.session.may_draft()
        if not ok:
            return why
        self.session.go_to("drafting")
        self.awaiting = ""
        self.save()
        writer = self.host.llm("rephrase")
        if writer is None:
            return "Drafting needs a model: choose one for Writing in Settings."
        choose = None
        if self.choose_each:
            self.waiter = beat_choice.Waiter(
                lambda beat, versions: self.host.open_beat_window(self, beat, versions),
                should_stop=lambda: self.stopping)
            choose = self.waiter.choose
        engine = draft_engine.Engine(
            self.project, self.chapter, self.session, llm=writer, book=self.host.llm("book"),
            tier=self.host.tier(writer), local=self.host.local(writer), choose=choose,
            progress=self.host.progress, should_stop=lambda: self.stopping, keep=self.save,
            brief=self.brief)
        self.engine = engine
        self.host.background(engine.run, self._drafted)
        return f"Writing {self.label}, beat by beat. Say “stop” to end after the current beat."

    def _drafted(self, report: Any) -> None:
        self.report = report
        if report is None:
            self.host.say("The draft stopped with an error; the beats written so far are kept.")
            return
        self.host.say(report.words(self.w))
        self.save()
        if not report.done or report.refused:
            return
        if not report.stopped and len(report.done) < report.beats:     # A.38: not called done
            self.host.links("", [("Go on writing", self._write_it),
                                 ("Put what is written in the chapter", self._put),
                                 ("Leave it", lambda: f"It is kept with this chat. Say “go on” "
                                                      f"to finish {self.label} later.")])
            self.awaiting = "report"
            return
        if self.host.open_and_empty(self.chapter):                    # A.38 (a): at once
            self.host.say(self._put())
            return
        opts = [("Put it in the chapter", self._put), ("Show it here first", self._show_here),
                ("Leave it", lambda: f"It is kept with this chat. Say “go on” to put it in "
                                     f"{self.label} later.")]
        self.host.links("", opts)
        many = [d for d in report.done if d.how == "app" and len(d.versions) > 1]
        if many:
            self.host.links("", [(f"Compare versions of beat {d.index + 1}",
                                  lambda d=d: self._compare(d)) for d in many])
        self.awaiting = "report"

    def _compare(self, d: Any) -> str:
        self.host.open_beat_window(self, d.index, d.versions)
        return ""

    def _show_here(self) -> str:
        self.host.links(self.report.text, [("Put it in the chapter", self._put),
                                           ("Leave it", lambda: "Left as it is.")])
        return ""

    def _put(self) -> str:
        from src.ai import draft_carry, draft_habits
        from src.models.own_files import NotKept
        try:
            words = self.host.land(self.chapter, self.report.text)
        except NotKept as e:                                # LF.8d: the draft can be put in again
            self.host.say(str(e))
            return self._show_here()
        self.session.go_to("done")
        self.awaiting = ""
        self._capture()
        self.save()
        lines = draft_carry.offer(self.project, self.chapter, self.session, self.report,
                                  brief=self.brief)
        if lines:
            def make() -> str:
                made = draft_carry.make(self.project, self.chapter, lines, text=self.report.text)
                self.carried = made
                return made.note
            self.host.links(_without_links(draft_carry.words(lines), [draft_carry.LINKS]),
                            [("Make the changes", make), ("Not now", lambda: "Left as it is.")])
        habits = draft_habits.to_offer(self.project)
        if habits:
            lead = _without_links(draft_habits.offer_words(habits), [draft_habits.LINKS])
            self.host.links(lead, [
                ("Keep as rules", lambda: "Kept: " + "; ".join(h.words for h in habits) + "."
                 if draft_habits.keep(self.project, habits) else "They could not be kept."),
                ("Show me", lambda: "\n".join(f"- {h.words}" for h in habits)),
                ("Not rules", lambda: "Not rules: I will not offer these again."
                 if draft_habits.said_no(self.project, habits) else "")])
        return words

    def _capture(self) -> None:
        """A.26: the draft kept as training data, only while collection is on."""
        from src.ai import draft_capture
        try:
            writer = self.host.llm("rephrase")
            kept = draft_capture.capture(self.project, self.chapter, self.session, self.report,
                                         model=self.host.model_name(writer),
                                         tier=self.host.tier(writer) if writer is not None else "",
                                         force=getattr(self.host, "collect", False))
        except Exception as e:                              # noqa: BLE001
            print(f"[draft chat] not kept for training: {e}")
            return
        if not kept:
            return

        def rated(r: str) -> Callable[[], str]:
            def run() -> str:
                n = draft_capture.rate(self.session, r, db=getattr(self.host, "db", None))
                self.save()
                return f"Rated {r.lower()}: {n} {'beat' if n == 1 else 'beats'}."
            return run
        self.host.links("How is this draft?", [(r, rated(r)) for r in draft_capture.RATING_LINKS])

    # ── The beat window's side ─────────────────────────────────────

    def accept_beat(self, beat: int, text: str) -> None:
        from src.ai import beat_choice
        vs = self.window_versions.get(beat) or []
        started = beat_choice.rank(vs)[0].text if vs else ""
        rec = beat_choice.accept(self.session, beat, text, started, [v.text for v in vs])
        self.save()
        if self.waiter is not None and self.session.stage == "drafting":
            self.waiter.accepted(text, rec["how"])
        elif self.report is not None:
            for d in self.report.done:
                if d.index == beat:
                    d.text, d.how = text, rec["how"]
            self.host.say(f"Beat {beat + 1} changed. Put it in the chapter to use it.")

    def choose_for_me(self, beat: int) -> None:
        from src.ai import beat_choice
        vs = self.window_versions.get(beat) or []
        if self.waiter is not None and vs:
            self.waiter.choose_for_me(beat_choice.rank(vs)[0].text)

    # ── Messages ───────────────────────────────────────────────────

    def stop(self) -> str:
        self.stopping = True
        self.store.stop(self.session)
        self.save()
        return (f"Stopped the session for {self.label}. What was agreed is kept; say "
                f"“draft {self.label}” to start again.")

    def _stop_link(self) -> str:
        return self.stop()

    def on_message(self, text: str) -> bool:
        """A message in this chat while the session is open. True when the
        session took it; False to answer it as usual (the session waits)."""
        t = _s(text)
        if _STOP.match(t):
            self.host.say(self.stop())
            return True
        if self.awaiting == "answers":
            if _SIDE.match(t) and len(t.split()) > 3 and not re.search(
                    r"(?i)\b(?:you|ideas?|choose|suggest)\b", t):
                self.host.say(f"I will answer that; {self.label} waits for your answers to "
                              "its questions.")
                return False
            self._answers(t)
            return True
        if self.awaiting == "ideas" and self.offer is not None and self._ideas_typed(t):
            return True
        if self.awaiting == "outline_change" and not _SIDE.match(t):
            from src.ai import go_ahead
            if go_ahead.is_approval(t) and self.outline is not None and self.outline.beats:
                self.host.say(self._use_outline())
            else:
                self.outline_step(change=t)
            return True
        if self.awaiting == "approval":
            from src.ai import draft_engine
            if draft_engine.is_go_ahead(t, self.session):
                self.host.say(self._write_it())
                return True
        if self.awaiting == "change_what" and not _SIDE.match(t):
            self._change_what(t)
            return True
        if self.awaiting == "report":
            from src.ai import go_ahead
            if go_ahead.is_go_ahead(t):
                self.host.say(self._put())
                return True
        from src.ui import draft_replies                  # A.38
        picked = draft_replies.match(t, self.host.last)
        if picked is not None:
            words = picked[1]()
            if words:
                self.host.say(words)
            return True
        waiting = draft_replies.restate(self.label, self.host.last)
        if _SIDE.match(t):                                 # a side question: answered as usual
            self.host.say(waiting)
            return False
        self.host.say(waiting)
        return True

    def resume(self) -> None:
        """Pick a stored session up where it was."""
        stage = self.session.stage
        where = {"known": "reading what I know of it", "blocks": "checking what could get in "
                 "the way", "questions": "the questions", "ideas": "ideas",
                 "outline": "the outline", "approval": "your go-ahead to write",
                 "drafting": "the draft", "review": "the finished draft"}.get(stage, "the start")
        self.host.say(f"We were working on {self.label}: {where}.")
        if stage in ("known", "blocks"):
            self.blocks()
        elif stage == "questions":
            self.questions()
        elif stage == "ideas":
            self.ideas()
        elif stage == "outline":
            self.outline_step()
        elif stage == "approval":
            self.approval()
        elif stage == "drafting":
            self.host.links("The draft was stopped part way.",
                            [("Go on writing", self._write_it), ("Stop", self._stop_link)])
        elif stage == "review":
            self.host.links("The draft is written and not yet in the chapter.",
                            [("Put it in the chapter", self._resumed_put),
                             ("Stop", self._stop_link)])
        else:
            self.blocks()

    def _resumed_put(self) -> str:
        from src.ai import draft_engine
        rep = draft_engine.Report(beats=len((self.session.outline or {}).get("beats") or []))
        for d in sorted(self.session.drafts or [], key=lambda x: x.get("beat", 0)):
            if d.get("accepted"):
                rep.done.append(draft_engine.Done(int(d["beat"]), _s(d.get("title")),
                                                  d["accepted"], d.get("how", "app")))
        self.report = rep
        return self._put()


# ── Getting in ─────────────────────────────────────────────────────────

def _flows(owner: Any) -> Dict[str, Flow]:
    if not hasattr(owner, "_draft_flows"):
        owner._draft_flows = {}
    return owner._draft_flows


def _store(owner: Any, project: Any) -> Any:
    from src.ai import draft_session
    path = getattr(project, "project_path", "") or ""
    st = getattr(owner, "_draft_store", None)
    if st is None or st.path != draft_session.path_for(path):
        st = draft_session.Sessions(path)
        owner._draft_store = st
    return st


def route_host(owner: Any, host: Host, message: str) -> bool:
    """The message, to the open session first, else a new one when it
    asks for one. True when the drafting flow took it."""
    if host.project is None:
        return False
    from src.ui import beat_draft_ui                   # 6 Dec: "stop", "go on", "split beat 3"
    if beat_draft_ui.route_open(owner, host, message):
        return True
    from src.ui import draft_choice                     # A.61: the draft there, chosen for
    if draft_choice.route_open(owner, host, message):
        return True
    flows = _flows(owner)
    flow = flows.get(host.chat_id)
    if flow is not None and flow.project is not host.project:      # another project is open
        flow.stopping = True
        flows.pop(host.chat_id, None)
        flow = None
    if flow is not None and flow.session.open and not flow.stopping:
        return flow.on_message(message)
    if _KEPT.search(message or ""):                     # A.26: "what have you kept from my drafts?"
        from src.ai import draft_capture
        host.say(draft_capture.counts_words(host.project, getattr(host, "db", None)))
        return True
    from src.ai import draft_intent
    intent = draft_intent.detect(message)
    store = _store(owner, host.project)
    offered = _offers(owner).get(host.chat_id)          # A.38: "start" typed to Start · Not now
    if intent is None and offered:
        from src.ui import draft_replies
        picked = draft_replies.match(message, offered)
        if picked is not None:
            _offers(owner).pop(host.chat_id, None)
            words = picked[1]()
            if words:
                host.say(words)
            return True
    if intent is None:
        waiting = next((s for s in store.sessions if s.chat_id == host.chat_id and s.open), None)
        from src.ai import go_ahead
        if waiting is not None and (_RESUME.match(message or "") or go_ahead.is_go_ahead(message)):
            ch = next((c for c in _chapters(host.project) if c.id == waiting.chapter_id), None)
            if ch is not None:
                flow = Flow(host, store, waiting, ch)
                flows[host.chat_id] = flow
                flow.resume()
                return True
        return False
    return handle_intent(owner, host, intent, store)


def handle_intent(owner: Any, host: Host, intent: Dict[str, Any], store: Any = None,
                  chapter: Any = None) -> bool:
    """A drafting request read (typed, or A.61's **✍ Write a draft**)."""
    from src.ui import beat_draft_ui
    flows = _flows(owner)
    if store is None:
        store = _store(owner, host.project)
    if intent["target"] == "story_outline":
        host.say("Outlining the rest of the story with you is not built yet. I can work "
                 f"through one {host.word()} at a time: say “outline {host.word()} 8 with me”.")
        return True
    from src.ai import draft_intent
    if chapter is None:
        chapter = draft_intent.chapter_for(host.project, intent["chapter"], host.open_chapter)
    if chapter is None:
        host.say(f"I could not find that {host.word()}.")
        return True
    label = f"{host.word()} {getattr(chapter, 'number', '')}".strip()
    try:                                                    # A.34: one session per chapter
        from src.ui import revise_chat
        left = revise_chat.pending_in(host.project, chapter.id)
    except Exception:                                       # noqa: BLE001
        left = 0
    if left:
        host.say(f"{label} has {left} revision change{'s' if left != 1 else ''} still to "
                 "decide. Decide them first (say “what is left to accept?”), then ask again.")
        return True
    if intent["target"] == "chapter_draft" and not intent.get("chosen"):
        from src.ui import draft_choice                 # A.61: a draft there already

        def proceed(held: str, keeps: List[tuple], old: str) -> Any:
            go = dict(intent, chosen=held)
            return _draft(owner, host, chapter, go, store, flows, held, keeps, old)
        if draft_choice.offer(owner, host, chapter, intent.get("choice"), proceed):
            return True
    return _draft(owner, host, chapter, intent, store, flows)


def _draft(owner: Any, host: Host, chapter: Any, intent: Dict[str, Any], store: Any,
           flows: Dict[str, Any], held: Optional[str] = None,
           keeps: Optional[List[tuple]] = None, old: str = "") -> bool:
    from src.ui import beat_draft_ui
    label = f"{host.word()} {getattr(chapter, 'number', '')}".strip()
    existing = store.for_chapter(chapter.id)

    def start() -> str:
        s = existing if existing is not None and existing.open else store.start(
            host.project, chapter, target=intent["target"], chat_id=host.chat_id)
        s.chat_id = host.chat_id
        if intent["target"] == "chapter_draft" and s.target == "chapter_outline":
            s.target = "chapter_draft"
        flow = Flow(host, store, s, chapter)
        flows[host.chat_id] = flow
        if existing is not None and existing.open and existing.stage != "known":
            flow.resume()
        else:
            flow.begin()
        return ""
    if intent["target"] == "chapter_draft" and not intent.get("together") and \
            beat_draft_ui.offer(owner, host, chapter, start, held=held, keeps=keeps,
                                old_text=old):
        return True                                     # 6 Dec: the plan's beats, one at a time
    if intent["target"] == "chapter_draft" and not intent.get("together") and \
            not beat_draft_ui.has_beats(chapter):
        # A.61 (the writer, 8 Dec: "a chapter without beats triggers the planning in
        # chat"): planned here first, then written beat by beat into the chapter
        s = existing if existing is not None and existing.open else store.start(
            host.project, chapter, target="chapter_outline", chat_id=host.chat_id)
        s.chat_id, s.target = host.chat_id, "chapter_outline"
        flow = Flow(host, store, s, chapter)
        flows[host.chat_id] = flow

        def then_write() -> None:
            if beat_draft_ui.has_beats(chapter):
                beat_draft_ui.offer(owner, host, chapter, start, held=held, keeps=keeps,
                                    old_text=old)
        flow.then_write = then_write
        host.say(f"{label.capitalize()}'s plan has no beats yet, so we'll plan it here first. "
                 f"When the outline is agreed, I'll write it beat by beat into the "
                 f"{host.word()}" + (", with the pieces you kept." if keeps else "."))
        if existing is not None and existing.open and existing.stage != "known":
            flow.resume()
        else:
            flow.begin()
        return True
    if intent["target"] == "chapter_outline":
        lead = (f"Work through {label} with you: what I know, what is missing, then an "
                "outline?")
    else:
        lead = (f"Work through {label} with you: what I know, what is missing, an outline, "
                "then a draft?")
    opts = [("Start", start), ("Not now", lambda: "Not now, then.")]
    from src.ui import draft_replies
    rec = draft_replies.Recording(host)
    rec.links(lead, opts)
    _offers(owner)[host.chat_id] = rec.last
    return True


def ask_for_draft(mw: Any, chapter: Any) -> bool:
    """A.61: **✍ Write a draft** on Write: the same as asking the chat to
    write the open chapter."""
    host = WindowHost(mw)
    if host.project is None or chapter is None:
        return False
    try:
        return handle_intent(mw, host, {"kind": "draft", "target": "chapter_draft",
                                        "chapter": "this"}, chapter=chapter)
    except Exception as e:                                  # noqa: BLE001
        print(f"[draft chat] draft button: {e}")
        return False


def _offers(owner: Any) -> Dict[str, Any]:
    """A.38: the Start · Not now offer open in each chat, so it can be typed."""
    if not hasattr(owner, "_draft_offers"):
        owner._draft_offers = {}
    return owner._draft_offers


def _chapters(project: Any) -> List[Any]:
    from src.data.drafted_text import _chapters as chs
    return chs(project)


# ── The main window's host ─────────────────────────────────────────────

class WindowHost(Host):
    def __init__(self, mw: Any):
        self.mw = mw
        self.project = getattr(mw, "current_project", None)
        try:
            from src.ui import chat_sessions_ui
            self.chat_id = chat_sessions_ui.chats(mw).active_id or ""
        except Exception:
            self.chat_id = ""
        ce = getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)
        self.open_chapter = getattr(ce, "chapter", None)
        if self.project is not None and not getattr(mw, "_story_project_path", ""):
            mw._story_project_path = getattr(self.project, "project_path", "") or ""   # A.39

    def _chat(self):
        return getattr(self.mw, "chat_widget", None)

    def editor_state(self):
        """A.61: the open chapter's text, its selection and cursor, as the
        passage in hand reads them."""
        from src.ui import passage_hand as ph
        ce = ph._chapter_editor(self.mw)
        editor = ph._target(ce)
        if editor is None:
            return None
        text = editor.toPlainText()
        return text, ph._selection(editor, text), ph._cursor_at(editor, text)

    def _alive(self) -> bool:
        from src.ui import chat_confirm
        return chat_confirm.can_ask(self._chat())

    def say(self, text: str) -> None:
        if text and self._alive():
            self._chat().add_message("Assistant", text)

    def links(self, lead: str, options) -> None:
        if self._alive():
            from src.ui import chat_confirm
            chat_confirm.choices(self._chat(), lead, list(options))

    def llm(self, task: str) -> Any:
        from src.ai import task_model
        try:
            if task == "book":
                return task_model.book_llm(include_default=False)
            return task_model.for_task(task)
        except Exception as e:                              # noqa: BLE001
            print(f"[draft chat] model for {task}: {e}")
            return None

    def tier(self, llm: Any) -> str:
        from src.ai import model_tier
        return model_tier.tier_of(llm) if llm is not None else "none"

    def local(self, llm: Any) -> bool:
        name = str(getattr(llm, "model_name", "") or type(llm).__name__).lower()
        return "mlx" in name or "local" in name

    def apply(self, tag: str, data: Dict[str, Any]) -> str:
        from src.ui import chat_reach_ui
        return chat_reach_ui.apply(self.mw, tag, data)

    def profile_changed(self) -> None:
        """A.51: On purpose gained a line from the chat: the screen shows it
        and the project is marked changed."""
        w = getattr(self.mw, "prose_profile_widget", None)
        try:
            if w is not None and self.project is not None:
                from src.ui import prose_profile_page
                prose_profile_page.load(w, self.project.prose_profile)
            self.mw._on_content_changed()
        except Exception as e:                              # noqa: BLE001
            print(f"[draft chat] profile: {e}")

    def background(self, fn, done) -> None:
        from src.ui.draft_worker import run
        run(self.mw, fn, done)

    def progress(self, words: str) -> None:
        try:
            self.mw.statusBar().showMessage(words, 4000)
        except Exception:
            pass

    def open_beat_window(self, flow: Flow, beat: int, versions) -> None:
        from src.ui.draft_worker import on_ui
        on_ui(self.mw, lambda: _show_window(self.mw, flow, beat, list(versions)))

    def land(self, chapter: Any, text: str) -> str:
        from src.ai import draft_engine
        ce = getattr(getattr(self.mw, "manuscript_editor", None), "current_chapter_editor", None)
        if ce is not None and getattr(ce, "chapter", None) is chapter:
            from src.ui import writer_insert
            from src.data import drafted_text
            mode = "replace_chapter" if (chapter.content or "").strip() else "append_to_chapter"
            writer_insert.insert(self.mw, ce, text, mode)
            drafted_text.record(self.project, chapter.id, text, how="draft")
            from src.ui import section_drafts_ui            # Z.15: a paper's marks linked
            section_drafts_ui.link_taken(ce, self.project, chapter, text)
            return f"The draft is in {getattr(chapter, 'title', '') or 'the chapter'}; your " \
                   "text before it is kept as a revision (Ctrl+Z also takes it back)."
        from pathlib import Path
        pdir = Path(self.project.project_path).parent if getattr(self.project, "project_path", "") \
            else None
        draft_engine.land(self.project, chapter, text, project_dir=pdir)
        try:
            self.mw._on_content_changed()
        except Exception:
            pass
        return f"The draft is in {getattr(chapter, 'title', '') or 'the chapter'} as a new " \
               "version; your text before it is kept."

    def on_ui(self, fn) -> None:
        from src.ui.draft_worker import on_ui
        on_ui(self.mw, fn)

    def lander(self, chapter: Any, fresh: bool) -> Any:
        """6 Dec: where each beat goes: the open editor, or the chapter."""
        ce = getattr(getattr(self.mw, "manuscript_editor", None), "current_chapter_editor", None)
        from src.ui import beat_draft_ui
        if ce is not None and getattr(ce, "chapter", None) is chapter:
            return beat_draft_ui.EditorLander(self.mw, ce, chapter, fresh, self.project)
        from pathlib import Path
        from src.ai import beat_draft
        pdir = Path(self.project.project_path).parent if getattr(self.project, "project_path",
                                                                 "") else None
        return beat_draft_ui.ChapterLander(self.mw, beat_draft.Lander(
            self.project, chapter, fresh=fresh, project_dir=pdir))

    def word(self) -> str:
        try:
            from src.models import project_kind as pk
            return pk.word(self.project, "chapter")
        except Exception:
            return "chapter"

    def open_and_empty(self, chapter: Any) -> bool:
        """A.38 (a): the chapter is open in the editor and holds no text."""
        ce = getattr(getattr(self.mw, "manuscript_editor", None), "current_chapter_editor", None)
        if ce is None or getattr(ce, "chapter", None) is not chapter:
            return False
        try:
            return not ce.editor.toPlainText().strip() and not (chapter.content or "").strip()
        except Exception:
            return False


def _show_window(mw: Any, flow: Flow, beat: int, versions: List[Any]) -> None:
    from src.ai import beat_choice, draft_voice as dv
    from src.ui.beat_window import BeatWindow
    win = getattr(mw, "_beat_window", None)
    try:
        from PyQt6 import sip
        if win is not None and sip.isdeleted(win):
            win = None
    except Exception:
        pass
    if win is None:
        win = BeatWindow(None)
        win.accepted.connect(flow.accept_beat)
        win.choose_for_me.connect(flow.choose_for_me)
        mw._beat_window = win
    flow.window_versions[beat] = versions
    eng = getattr(flow, "engine", None)
    beats = (flow.session.outline or {}).get("beats") or []

    def measure(text: str):
        if eng is None:
            return beat_choice.Bar(words=len(text.split()))
        found = eng.check(beat, text)
        voice = dv.measure((eng.running.text + "\n\n" + text).strip()[-12000:], eng.own.text)
        return beat_choice.bar(text, found, beat=eng._beat(beat), voice=voice)
    own_lines = (flow.session.lines or {}).get(beats[beat].get("id", ""), []) if beat < len(beats) else []
    win.show_beat(beat, len(beats), beats[beat].get("text", "") if beat < len(beats) else "",
                  versions, start=beat_choice.typed(flow.session, beat), measure=measure,
                  on_typing=lambda b, t: beat_choice.keep_typing(flow.session, b, t),
                  own_lines=own_lines,
                  reporting=(eng.not_in_reporting if eng is not None else None))   # Z.5
    win.show()
    win.raise_()


def route(mw: Any, message: str, mode: str = "general") -> bool:
    """The call line in ``_handle_chat_message``. Write mode keeps its own
    flow (A.11 (h)): its messages are never taken here."""
    if mode == "writer":
        return False
    try:
        return route_host(mw, WindowHost(mw), message)
    except Exception as e:                                  # noqa: BLE001
        print(f"[draft chat] {e}")
        return False


def saved_as(mw: Any, path: str) -> None:
    """The project was saved under a new name: the session file goes along,
    and since A.39 the story's summaries."""
    _story_moved(getattr(mw, "_story_project_path", "") or "", path)
    try:                                                    # A.29: the revisions go along
        from src.ai import revise_session
        revise_session.moved(getattr(mw, "_story_project_path", "") or "", path)
        st = getattr(mw, "_revise_store", None)
        if st is not None:
            st.moved_to(path)
    except Exception as e:                                  # noqa: BLE001
        print(f"[draft chat] revising file not moved: {e}")
    mw._story_project_path = path
    st = getattr(mw, "_draft_store", None)
    if st is not None:
        try:
            st.moved_to(path)
            st.save()
        except Exception as e:                              # noqa: BLE001
            print(f"[draft chat] session file not moved: {e}")


def link_for_chat(mw: Any) -> Optional[Flow]:
    host = WindowHost(mw)
    return _flows(mw).get(host.chat_id)


def _story_moved(old: str, new: str) -> None:
    """A.39: ``<project>.story.json`` copied beside a project saved under a
    new name; one already there is never written over."""
    try:
        from src.ai import story_so_far
        src_, dst = story_so_far.path_for(old), story_so_far.path_for(new)
        if src_ and dst and src_ != dst and src_.exists() and not dst.exists():
            import shutil
            shutil.copy2(src_, dst)
    except Exception as e:                                  # noqa: BLE001
        print(f"[draft chat] story summaries not moved: {e}")

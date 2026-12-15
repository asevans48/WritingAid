"""A chapter revised from its critique, in the chat (A.34, 4 Dec).

The twin of ``draft_chat``: a ``Host`` the tests stand in for, a ``Flow``
per chat, ``route`` as the call line in ``_handle_chat_message`` (after
``draft_chat.route``; Write mode's messages are never taken).

    Start · Not now
    → the critique: the newest kept for this chapter, else
      "Run the critique first?" Run it · Use readiness only
    → the notes and how much the critique read
    → the rounds (``revise_talk``)
    → "What I am about to change"  Revise it · Change something · Not yet
    → the revision in the background (stop works)
    → the report  Go through them · Accept all · Put all back · Leave them for now

The revision goes into a new draft beside the main one (the writer,
4 Dec). Nothing changes before **Revise it**. One session per chapter
across drafting and revising: neither starts where the other is open.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional, Tuple

from src.ai import revise_notes as rn, revise_session as rs

_STOP = re.compile(r"^\s*(stop|cancel|stop revising|never ?mind)\s*[.!]?\s*$", re.I)
_SIDE = re.compile(r"^\s*(what|who|where|when|why|how|is|are|does|do|can|could|tell me)\b|\?\s*$",
                   re.I)
_LEFT = re.compile(r"\b(what(?:'s| is)? left to accept|how many (?:changes )?(?:are )?left|"
                   r"what changes are left|changes left)\b", re.I)
_RESUME = re.compile(r"^\s*(go on|carry on|continue|resume|pick up where we left off)\b", re.I)


def _s(x: Any) -> str:
    return " ".join(str(x or "").split())


class Host:
    """What a revision session needs from the window. A test stands in."""
    project: Any = None
    chat_id: str = ""
    open_chapter: Any = None

    def say(self, text: str) -> None: ...
    def links(self, lead: str, options: List[Tuple[str, Callable[[], str]]]) -> None: ...
    def llm(self, task: str) -> Any: ...
    def tier(self, llm: Any) -> str: return "mid"
    def model_name(self, llm: Any) -> str: return getattr(llm, "model_name", "") or ""
    def background(self, fn: Callable[[], Any], done: Callable[[Any], None]) -> None: ...
    def progress(self, words: str) -> None: ...
    def word(self) -> str: return "chapter"
    def run_critique(self, chapter: Any, done: Callable[[Any], None]) -> str: return "no critique"
    def readiness_notes(self, chapter: Any) -> List[rn.Note]: return []
    def open_review(self, chapter: Any, session: Any, number: int) -> str: return ""
    def project_dir(self) -> Any: return None
    def draft_open(self, chapter: Any) -> bool: return False


class Flow:
    """One revision session in one chat."""

    def __init__(self, host: Host, store: rs.Sessions, session: rs.Session, chapter: Any):
        from src.ui import draft_replies
        host = draft_replies.Recording(host)                # typed answers to the links (A.38)
        self.host, self.store, self.session, self.chapter = host, store, session, chapter
        self.project = host.project
        self.critic = host.llm("critique")
        self.writer = host.llm("rephrase")
        self.tier = host.tier(self.critic) if self.critic is not None else "mid"
        self.talk = None
        self.plan = None
        self.awaiting = ""
        self.stopping = False
        self.report = None
        self.first: List[str] = []          # notes to talk over first (start_revision)
        self.rounds = self.critic is None   # A.58: A.33's rounds when no model (or no step)
        self.note_talk = None               # A.58: the talk about one note at a time

    @property
    def w(self) -> str:
        return self.host.word()

    @property
    def label(self) -> str:
        return f"{self.w} {getattr(self.chapter, 'number', '')}".strip()

    @property
    def text(self) -> str:
        return getattr(self.chapter, "content", "") or ""

    def save(self) -> None:
        try:
            self.store.save()
        except Exception as e:                              # noqa: BLE001
            print(f"[revise chat] session not saved: {e}")

    # ── The critique and the notes ─────────────────────────────────────

    def begin(self) -> None:
        notes = self.session.note_list()
        if notes:
            self._notes_ready()
            return
        if self.critic is None:
            self.host.say("No model is set for Critique & analysis, so I will use what "
                          "readiness found.")
            self._from_readiness()
            return
        self.host.links(f"There is no critique of {self.label} as it stands. Run the critique "
                        "first?", [("Run it", self._run_critique),
                                   ("Use readiness only", lambda: self._from_readiness() or "")])

    def _run_critique(self) -> str:
        def done(report: Any) -> None:
            if self.stopping:
                return
            if report is None:
                self.host.say("The critique did not finish; I will use what readiness found.")
                self._from_readiness()
                return
            notes = rn.read_report(report, getattr(self.chapter, "title", ""), self.text,
                                   llm=self.critic, tier=self.tier,
                                   private=self._private(), project=self.project)
            self.session.set_notes(notes, rn.text_hash(self.text))
            self.save()
            self._notes_ready()
        err = self.host.run_critique(self.chapter, done)
        return err or f"Running the critique of {self.label}…"

    def _private(self) -> List[str]:
        from src.ai import privacy
        return privacy.terms(self.project)

    def _from_readiness(self) -> None:
        notes = self.host.readiness_notes(self.chapter) or []
        self.session.set_notes(notes, rn.text_hash(self.text))
        self.save()
        if not notes:
            self.host.say(f"Readiness found nothing to act on in {self.label}. You can tell me "
                          "a note of your own: “also cut the dream in the middle”.")
        self._notes_ready()

    def _notes_ready(self) -> None:
        notes = self.session.note_list()
        ch = self.session.changed(self.text)
        if ch["since_notes"]:
            moved = rn.relocate(notes, self.text)
            self.session.set_notes(notes, rn.text_hash(self.text))
            self.host.say(f"{self.label} has changed since the critique: {moved['moved']} notes "
                          f"moved with their passages and {moved['lost']} could not be found.")
        found = sum(1 for n in notes if n.located or n.found == "whole")
        lost = sum(1 for n in notes if n.found == "lost")
        words = len(self.text.split())
        cover = rn.covers_words(None, self.tier, words)
        lines = [f"The critique of {self.label} gives {len(notes)} "
                 f"note{'s' if len(notes) != 1 else ''} I can work from"
                 + (f" ({lost} whose passage I could not find)" if lost else "") + "."]
        if cover:
            lines.append(cover)
        if not self.writer:
            lines.append("Revising needs a model set for Writing & rephrasing (Settings ▸ AI "
                         "models); we can still go over the notes.")
        self.host.say(" ".join(lines))
        from src.ai import revise_talk
        self.talk = revise_talk.Talk(notes, self.session, tier=self.tier, text=self.text,
                                     private=self._private(), project=self.project, word=self.w,
                                     first=self.first)
        self.session.stage = "talk"
        self.save()
        self._talk_or_round()

    def _talk_or_round(self) -> None:
        """A.58: one note at a time when a Critique model is set; A.33's
        rounds when not (or when a step could not be read)."""
        if self.rounds or self.critic is None:
            self.note_talk = None
            self._round()
            return
        from src.ui import revise_note_chat
        self.note_talk = revise_note_chat.NoteTalk(self)
        self.note_talk.start()

    def _round(self) -> None:
        r = self.talk.next_round(self.critic) if self.talk is not None else None
        if r is None:
            self._plan_step()
            return
        self.awaiting = "talk"
        self.host.say(r.words)
        self.save()

    def _talked(self, text: str) -> None:
        answers = self.talk.read(text, self.critic)
        for a in answers:
            if a.reply:
                self.host.say(a.reply)
        self.save()
        if self.talk.done():
            self._plan_step()
        elif any(a.state != "open" for a in answers) or not answers:
            self._round()

    # ── The plan and the go-ahead ─────────────────────────────────────

    def _plan_step(self) -> None:
        from src.ai import revise_engine
        notes = self.session.note_list()
        if self.talk is not None:
            notes = self.talk.notes
            self.session.set_notes(notes)
        taken = [n.id for n in notes if n.state == "taken" and n.located]
        self.session.set_plan(taken)
        self.session.stage = "plan"
        self.plan = revise_engine.plan(notes, self.text, taken=taken)
        self.save()
        if not self.plan.passages:
            self.awaiting = ""
            left = ("; ".join(f"“{n.problem}” ({why})" for n, why in self.plan.left)
                    if self.plan.left else "")
            self.host.say("There is nothing for me to revise: no note you took has a passage "
                          "I can find." + (f" Left for you: {left}" if left else ""))
            return
        voice = ""
        try:
            from src.data import drafted_text
            ready = drafted_text.voice_ready(self.project)
            if not getattr(ready, "ok", True):
                voice = "The voice cannot be trusted yet: " + ready.words
        except Exception:                                   # noqa: BLE001
            pass
        models = (f"The revision is written by {self.host.model_name(self.writer) or 'the writing model'}."
                  if self.writer is not None else
                  "Revising needs a model set for Writing & rephrasing (Settings ▸ AI models).")
        self.host.say(revise_engine.about_to_change(self.plan, self.text, word=self.w,
                                                    models=models, voice=voice))
        self.awaiting = "approval"
        self.session.stage = "approval"
        self.save()
        self.host.links("Revise it?", [("Revise it", self._revise_it),
                                       ("Change something", self._change_something),
                                       ("Not yet", lambda: f"Not yet, then. Say “go on” to come "
                                                           f"back to {self.label}.")])

    def _change_something(self) -> str:
        from src.ai import revise_talk
        self.talk = revise_talk.Talk(self.session.note_list(), self.session, tier=self.tier,
                                     text=self.text, private=self._private(),
                                     project=self.project, word=self.w)
        for n in self.talk.notes:
            if n.state == "taken" and n.by != "writer":
                n.state = "open"
        self.talk.offered = []
        self._talk_or_round()
        return ""

    def _revise_it(self) -> str:
        if self.writer is None:
            return ("Revising needs a model set for Writing & rephrasing (Settings ▸ AI "
                    "models). Your notes are kept.")
        if self.session.changed(self.text)["since_notes"]:
            self.host.say(f"{self.label} changed since we planned. I have found the notes "
                          "again; here is the plan as it stands now.")
            notes = self.session.note_list()
            rn.relocate(notes, self.text)
            self.session.set_notes(notes, rn.text_hash(self.text))
            self._plan_step()
            return ""
        self.session.approve("Revise it")
        if not self.session.go_to("revising"):
            return self.session.may_revise()[1]
        self.awaiting = "revising"
        self.save()
        from src.ai import revise_engine
        engine = revise_engine.Engine(self.project, self.chapter, self.session,
                                      llm=self.writer, tier=self.host.tier(self.writer),
                                      progress=self.host.progress,
                                      should_stop=lambda: self.stopping)
        self.host.background(engine.run, self._revised)
        return f"Revising {self.label}, passage by passage. Say “stop” to stop."

    def _revised(self, report: Any) -> None:
        from src.ai import revise_engine
        if report is None:
            self.host.say("The revision did not finish. Nothing was changed.")
            return
        self.report = report
        if report.refused:
            self.host.say(report.refused)
            return
        if self.stopping or report.stopped:
            self.session.stage = "revising"
            self.save()
            self.host.say(f"Stopped. {len(report.done)} passages were done; nothing was put "
                          "in a draft. Say “go on” to revise again.")
            return
        rev = revise_engine.land(self.project, self.chapter, report, session=self.session,
                                 store=self.store, project_dir=self.host.project_dir(),
                                 model=self.host.model_name(self.writer))
        self.host.say(report.words())
        if rev is None:
            self.session.stage = "done"
            self.save()
            return
        self._review_links()

    def _review_links(self) -> None:
        self.awaiting = "report"
        n = len([c for c in self.session.change_list() if c.open])
        self.host.links(f"{n} change{'s' if n != 1 else ''} to decide.",
                        [("Go through them", self._go_through), ("Accept all", self._accept_all),
                         ("Put all back", self._put_all_back),
                         ("Leave them for now", lambda: "They are kept, highlighted in the new "
                                                        "draft. Say “go on” to come back.")])

    def _number(self) -> int:
        return int((self.session.drafts or {}).get("revised") or 0)

    def _go_through(self) -> str:
        return self.host.open_review(self.chapter, self.session, self._number()) or \
            "The new draft is open beside your main one, its changes highlighted."

    def _accept_all(self) -> str:
        from src.ai import revise_changes as rc
        changes = self.session.change_list()
        open_ = [c for c in changes if c.open]
        hows = {c.id: "rewritten" if c.state == "rewritten" else "accepted" for c in open_}
        n = rc.accept_all(changes)
        self._settle([(c, hows[c.id]) for c in open_])
        self.session.set_changes(changes)
        self.session.stage = "done"
        self.save()
        return (f"Accepted {n} change{'s' if n != 1 else ''}. The new draft is not your main "
                "draft yet: open it (Go through them) and choose **Make it the main draft**.")

    def _put_all_back(self) -> str:
        from src.ai import revise_changes as rc, revise_draft
        number = self._number()
        text = revise_draft.text_of(self.chapter, number, self.host.project_dir())
        if text is None:
            return "I could not find the new draft."
        changes = self.session.change_list()
        new_text, missing = rc.put_all_back(changes, text)
        self._settle([(c, "put_back") for c in changes if c.state == "put_back"
                      and c not in missing])
        revise_draft.save(self.chapter, number, new_text, self.host.project_dir())
        self.session.set_changes(changes)
        self.save()
        tail = (f" {len(missing)} could not be found and are left as they are." if missing
                else "")
        return "Every change is put back; the new draft reads as your main one." + tail

    def _settle(self, decided) -> None:
        """A.36: each decided change kept as training data (collection on)."""
        try:
            from src.ai import revise_capture
            for c, how in decided:
                revise_capture.settle(self.project, self.session, c, how)
        except Exception as e:                              # noqa: BLE001
            print(f"[revise chat] capture: {e}")

    def left_words(self) -> str:
        changes = self.session.change_list()
        open_ = [c for c in changes if c.open]
        if not changes:
            return f"There are no revision changes in {self.label}."
        return (f"{len(open_)} of {len(changes)} changes in {self.label} are still to decide"
                + ("." if open_ else ": all decided."))

    # ── Messages ────────────────────────────────────────────────────────

    def stop(self) -> str:
        self.stopping = True
        self.store.stop(self.session)
        self.save()
        return (f"Stopped revising {self.label}. Your notes and answers are kept; nothing was "
                "changed that you did not accept.")

    def on_message(self, text: str) -> bool:
        t = _s(text)
        if _STOP.match(t):
            self.host.say(self.stop())
            return True
        if _LEFT.search(t):
            self.host.say(self.left_words())
            return True
        if self.awaiting in ("talk", "proposal", "thinking") and self.note_talk is not None \
                and not self.rounds and self.talk is not None:
            return self.note_talk.on_reply(t)
        if self.awaiting == "talk" and self.talk is not None:
            from src.ai import revise_talk
            if _SIDE.match(t) and not revise_talk.is_reply(t) and \
                    not re.search(r"\b\d\b|\bnote\b|\bthis one\b|\bthat one\b", t) \
                    and len(t.split()) > 4:
                self.host.say(f"I will answer that; {self.label} waits for your answers to "
                              "its notes.")
                return False
            self._talked(t)
            return True
        if self.awaiting == "approval":
            from src.ai import go_ahead
            if go_ahead.is_go_ahead(t) or re.match(r"^\s*revise it\b", t, re.I):
                self.host.say(self._revise_it())
                return True
        from src.ui import draft_replies
        picked = draft_replies.match(t, self.host.last)
        if picked is not None:
            words = picked[1]()
            if words:
                self.host.say(words)
            return True
        waiting = draft_replies.restate(self.label, self.host.last)
        self.host.say(waiting)
        return not _SIDE.match(t)

    def resume(self) -> None:
        stage = self.session.stage
        where = {"notes": "the critique's notes", "talk": "going over the notes",
                 "plan": "the plan", "approval": "your go-ahead to revise",
                 "revising": "the revision", "review": "the changes to decide"}.get(stage,
                                                                                  "the start")
        self.host.say(f"We were revising {self.label}: {where}.")
        if stage in ("notes",):
            self.begin()
        elif stage == "talk":
            self._notes_ready()
        elif stage in ("plan", "approval"):
            if self.session.changed(self.text)["since_notes"]:
                notes = self.session.note_list()
                moved = rn.relocate(notes, self.text)
                self.session.set_notes(notes, rn.text_hash(self.text))
                self.host.say(f"{self.label} changed since then: {moved['moved']} notes moved "
                              f"and {moved['lost']} could not be found.")
            self._plan_step()
        elif stage == "revising":
            self.host.links("The revision was stopped part way; nothing was put in a draft.",
                            [("Revise it", self._revise_it), ("Stop", self.stop)])
        elif stage == "review":
            self._review_links()
        else:
            self.begin()


# ── Getting in ─────────────────────────────────────────────────────────

def _flows(owner: Any) -> Dict[str, Flow]:
    if not hasattr(owner, "_revise_flows"):
        owner._revise_flows = {}
    return owner._revise_flows


def _offers(owner: Any) -> Dict[str, Any]:
    if not hasattr(owner, "_revise_offers"):
        owner._revise_offers = {}
    return owner._revise_offers


def store_for(owner: Any, project: Any) -> Optional[rs.Sessions]:
    st = rs.store_for(project)
    if st is not None:
        owner._revise_store = st
    return st


def pending_in(project: Any, chapter_id: str) -> int:
    """How many changes of a revision are still to decide in the chapter
    (``draft_chat`` will not start a draft over them)."""
    st = rs.store_for(project)
    if st is None:
        return 0
    return sum(1 for s in st.sessions if s.chapter_id == chapter_id
               for c in s.change_list() if c.open)


def offer(owner: Any, host: Host, chapter: Any, note_ids: Optional[List[str]] = None) -> bool:
    """**Start · Not now** for a revision of ``chapter``: from a typed
    request, the Critique's button or the model's ``start_revision``."""
    if chapter is None:
        host.say(f"I could not find that {host.word()}.")
        return True
    label = f"{host.word()} {getattr(chapter, 'number', '')}".strip()
    if host.draft_open(chapter):
        host.say(f"{label} has a drafting session open. Finish or stop it first (“stop”), then "
                 "ask again to revise from the critique.")
        return True
    store = store_for(owner, host.project)
    if store is None:
        host.say("Save the project first: a revision is kept beside the project file.")
        return True
    if store.unreadable:
        host.say(store.unreadable)
    flows = _flows(owner)

    def start() -> str:
        _offers(owner).pop(host.chat_id, None)
        s = store.start(chapter, chat_id=host.chat_id, project=host.project)
        s.chat_id = host.chat_id
        flow = Flow(host, store, s, chapter)
        flow.first = list(note_ids or [])                   # the model's start_revision
        flows[host.chat_id] = flow
        if s.stage != "notes":
            flow.resume()
        else:
            flow.begin()
        return ""

    def not_now() -> str:
        _offers(owner).pop(host.chat_id, None)
        return "Not now, then."
    lead = (f"Revise {label} from its critique with you: the notes a few at a time, what I am "
            "about to change, then a new draft with every change highlighted?")
    from src.ui import draft_replies
    rec = draft_replies.Recording(host)
    rec.links(lead, [("Start", start), ("Not now", not_now)])
    _offers(owner)[host.chat_id] = rec.last
    return True


def route_host(owner: Any, host: Host, message: str) -> bool:
    if host.project is None:
        return False
    flows = _flows(owner)
    flow = flows.get(host.chat_id)
    if flow is not None and flow.project is not host.project:
        flow.stopping = True
        flows.pop(host.chat_id, None)
        flow = None
    if flow is not None and flow.session.open and not flow.stopping:
        return flow.on_message(message)
    from src.ai import revise_intent
    intent = revise_intent.detect(message)
    offered = _offers(owner).get(host.chat_id)
    if intent is None and offered:
        from src.ui import draft_replies
        picked = draft_replies.match(message, offered)
        if picked is not None:
            words = picked[1]()
            if words:
                host.say(words)
            return True
    if intent is None:
        store = rs.store_for(host.project)
        waiting = next((s for s in (store.sessions if store else [])
                        if s.chat_id == host.chat_id and s.open), None)
        if waiting is not None and _RESUME.match(message or ""):
            ch = next((c for c in _chapters(host.project) if c.id == waiting.chapter_id), None)
            if ch is not None:
                flow = Flow(host, store, waiting, ch)
                flows[host.chat_id] = flow
                flow.resume()
                return True
        if waiting is not None and _LEFT.search(message or ""):
            ch = next((c for c in _chapters(host.project) if c.id == waiting.chapter_id), None)
            if ch is not None:
                host.say(Flow(host, store, waiting, ch).left_words())
                return True
        return False
    chapter = revise_intent.chapter_for(host.project, intent["chapter"], host.open_chapter)
    return offer(owner, host, chapter)


def _chapters(project: Any) -> List[Any]:
    from src.data.drafted_text import _chapters as chs
    return chs(project)


# ── The main window's host ─────────────────────────────────────────────

class WindowHost(Host):
    def __init__(self, mw: Any):
        from src.ui import draft_chat
        self._d = draft_chat.WindowHost(mw)
        self.mw = mw
        self.project = self._d.project
        self.chat_id = self._d.chat_id
        self.open_chapter = self._d.open_chapter

    def say(self, text: str) -> None:
        self._d.say(text)

    def links(self, lead: str, options) -> None:
        self._d.links(lead, options)

    def llm(self, task: str) -> Any:
        if task == "critique":
            try:
                from src.ai import task_llm
                return task_llm.build_critique_llm()
            except Exception as e:                          # noqa: BLE001
                print(f"[revise chat] critique model: {e}")
                return None
        return self._d.llm(task)

    def tier(self, llm: Any) -> str:
        return self._d.tier(llm)

    def background(self, fn, done) -> None:
        self._d.background(fn, done)

    def progress(self, words: str) -> None:
        self._d.progress(words)

    def word(self) -> str:
        return self._d.word()

    def project_dir(self) -> Any:
        from pathlib import Path
        path = getattr(self.project, "project_path", "") or ""
        return Path(path).parent if path else None

    def _ce(self) -> Any:
        return getattr(getattr(self.mw, "manuscript_editor", None), "current_chapter_editor", None)

    def draft_open(self, chapter: Any) -> bool:
        try:
            from src.ai import draft_session
            st = draft_session.Sessions(getattr(self.project, "project_path", "") or "")
            return st.for_chapter(getattr(chapter, "id", "")) is not None
        except Exception:                                   # noqa: BLE001
            return False

    def run_critique(self, chapter: Any, done) -> str:
        grader = getattr(self.mw, "grader_widget", None)
        ce = self._ce()
        if grader is None:
            return "The Critique is not available."
        if getattr(ce, "chapter", None) is not chapter:
            return (f"Open {self.word()} {getattr(chapter, 'number', '')} first; the critique "
                    "runs on the open one.")
        from src.ui.draft_worker import on_ui
        err = grader.run_critique_for_chat("chapter", lambda report, error=None: on_ui(
            self.mw, lambda: done(None if error else report)))
        return err or ""

    def readiness_notes(self, chapter: Any) -> List[rn.Note]:
        try:
            from src.ai import readiness as rd
            from src.data import readiness_state as st
            scope = None
            try:
                scope, _ = self.project.find_chapter_with_scope(chapter.id)
            except Exception:                               # noqa: BLE001
                scope = None
            data = st.stored_chapter(self.project, scope, chapter.id) or {}
            gone = st.dismissed_keys(self.project)
            items = []
            for res in ((data or {}).get("results") or {}).values():
                for it in (res.get("items") or []):
                    if it.get("key") in gone:
                        continue
                    items.append(rd.Item(**{k: it.get(k) for k in ("start", "end", "text",
                                                                    "reason", "kind", "key")
                                            if k in it}))
            return rn.from_readiness(items, getattr(chapter, "content", "") or "")
        except Exception as e:                              # noqa: BLE001
            print(f"[revise chat] readiness notes: {e}")
            return []

    def open_review(self, chapter: Any, session: Any, number: int) -> str:
        ce = self._ce()
        if getattr(ce, "chapter", None) is not chapter:
            return (f"Open {self.word()} {getattr(chapter, 'number', '')}, then say “go through "
                    "them” again.")
        from src.ui import revise_review
        revise_review.open_review(ce, session, number)
        return "The new draft is open beside your main one, its changes highlighted."


def route(mw: Any, message: str, mode: str = "general") -> bool:
    """The call line in ``_handle_chat_message`` (after ``draft_chat.route``).
    Write mode keeps its own flow: its messages are never taken here."""
    if mode == "writer":
        return False
    try:
        return route_host(mw, WindowHost(mw), message)
    except Exception as e:                                  # noqa: BLE001
        print(f"[revise chat] {e}")
        return False

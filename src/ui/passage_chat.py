"""The chat's work on the passage in hand (A.44, 5 Dec).

``route`` is one call line among the routers in ``_handle_chat_message``,
after ``revise_chat.route`` (so a revision's own talk, A.34, keeps its
messages). It takes a message when a passage is in hand (A.42; held at
this send or before) and the message asks for work on it:

* ``passage_work.kind_of`` gives the kind, and the work runs off the
  main thread (``draft_worker.run``); the chat's "stop" stops it after
  the request in hand, and closing the window stops it too;
* no kind ("this paragraph"): it asks once, **Rephrase it · Revise it ·
  Suggestions**.

What comes back is shown by ``passage_changes.show``; nothing lands by
itself. Write mode is never taken here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple

from src.ai import passage_ref as pr, passage_work as pw

KEY = "\x00passage"                      # its place among the window's flows
_STOP = re.compile(r"^\s*(?:please\s+)?(?:stop|cancel|halt)(?:\s+(?:it|that|now))?\s*[.!]*\s*$",
                   re.I)
VERB = {pw.REPHRASE: "Rephrasing", pw.REVISE: "Revising", pw.SUGGEST: "Reading"}


@dataclass
class Job:
    """One request about the passage: where it is and what was asked."""
    ce: Any
    editor: Any
    cursor: Any                       # follows typing, as the hand's does
    chapter: Any
    project: Any
    ref: Any
    label: str
    kind: str
    words: str
    stopping: bool = False
    running: bool = False
    made: List[str] = field(default_factory=list)
    model: str = ""                   # A.46: kept with the training rows
    tier: str = ""
    request: str = ""                 # a change with no version request (propose_change)

    def span(self) -> Optional[Tuple[int, int]]:
        try:
            from src.ai.passage_critique import qt_to_py_index
            text = self.editor.toPlainText()
            a = qt_to_py_index(text, self.cursor.selectionStart())
            b = qt_to_py_index(text, self.cursor.selectionEnd())
        except RuntimeError:
            return None
        return (a, b) if b > a else None


def _say(mw: Any, words: str) -> None:
    from src.ui import passage_changes
    passage_changes._say(mw, words)


def _ce(mw: Any) -> Any:
    return getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)


def _job(mw: Any) -> Optional[Job]:
    return getattr(mw, "_passage_job", None)


def _llm(mw: Any, kind: str) -> Any:
    """The task's model (rule 2): Critique for suggestions, else Writing &
    rephrasing. None when no model is set."""
    from src.ui import revise_chat
    try:
        return revise_chat.WindowHost(mw).llm("critique" if kind == pw.SUGGEST else "rephrase")
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage] model: {e}")
        return None


def _tier(llm: Any) -> str:
    from src.ai import model_tier
    try:
        return model_tier.tier_of(llm) if llm is not None else "mid"
    except Exception:                                       # noqa: BLE001
        return "mid"


def _background(mw: Any, fn, done) -> None:
    from src.ui.draft_worker import run
    run(mw, fn, done)


# ── The router ────────────────────────────────────────────────────────

def route(mw: Any, message: str, mode: str = "general") -> bool:
    """The call line in ``_handle_chat_message`` (after ``revise_chat.route``)."""
    if mode == "writer":
        return False
    try:
        return _route(mw, message)
    except Exception as e:                                  # noqa: BLE001 never block the chat
        print(f"[passage] {e}")
        return False


def _route(mw: Any, message: str) -> bool:
    job = _job(mw)
    if job is not None and job.running:
        if _STOP.match(message or ""):
            job.stopping = True
            _say(mw, "Stopping after the request in hand; what is done is kept.")
            return True
        if pw.kind_of(message):
            _say(mw, f"Still working on {job.label}. Say “stop” to stop it.")
            return True
        return False
    from src.ui import passage_hand
    hand = passage_hand.current(mw)
    if hand is None:
        return False
    from src.ui import draft_choice                   # A.61: "Revise it" was chosen
    chat_id = draft_choice.active_chat(mw)
    now = getattr(mw, "_draft_revise_message", None) == message
    mw._draft_revise_message = None
    revising = draft_choice.revising(mw, chat_id) and (now or pr.about_a_piece(message,
                                                                                in_hand=True))
    if not revising and not (pr.about_a_piece(message, in_hand=True)
                             or pw._REPHRASE.search(message or "")):
        return False
    kind = pw.kind_of(message)
    if revising:
        draft_choice.take_revising(mw, chat_id)
        kind = kind or pw.REVISE
    if not kind:
        return _ask_kind(mw, hand, message)
    return start(mw, hand, kind, message)


def _ask_kind(mw: Any, hand: Any, message: str) -> bool:
    from src.ui import chat_confirm
    chat = getattr(mw, "chat_widget", None)
    if not chat_confirm.can_ask(chat):
        return False

    def pick(kind: str):
        def go() -> str:
            from src.ui import passage_hand
            live = passage_hand.current(mw)
            if live is None:
                return "That passage is no longer in hand; ask again."
            start(mw, live, kind, message)
            return ""
        return go
    chat_confirm.choices(chat, f"What shall I do with {hand.label}?",
                         [("Rephrase it", pick(pw.REPHRASE)), ("Revise it", pick(pw.REVISE)),
                          ("Suggestions", pick(pw.SUGGEST))], now=True)
    return True


def _talk_llm(mw: Any) -> Any:
    """A.59: the model that talks a passage through before it is revised:
    the Critique model (rule 2); None when none is set (no talk)."""
    from src.ui import revise_chat
    try:
        return revise_chat.WindowHost(mw).llm("critique")
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage] talk model: {e}")
        return None


def start(mw: Any, hand: Any, kind: str, words: str, talked: bool = False) -> bool:
    """Run the work on ``hand``'s passage; the result is shown when it lands.
    A.59: Revise and Suggestions are talked through first (``talked`` once
    they have been, or when the writer said to just do it)."""
    from PyQt6.QtGui import QTextCursor
    ce = _ce(mw)
    ref = hand.ref()
    if ce is None or ref is None:
        return False
    chapter = getattr(ce, "chapter", None)
    project = getattr(ce, "project", None) or getattr(mw, "current_project", None)
    if not talked and kind in (pw.REVISE, pw.SUGGEST):
        from src.ai import passage_talk
        talker = None if passage_talk.JUST.search(words or "") else _talk_llm(mw)
        if talker is not None:
            from src.ui import passage_talk_ui
            return passage_talk_ui.begin(mw, hand, kind, words, talker, project=project,
                                         chapter=chapter, tier=_tier(talker))
    job = Job(ce=ce, editor=hand.editor, cursor=QTextCursor(hand.cursor), chapter=chapter,
              project=project, ref=ref, label=hand.label, kind=kind, words=words)
    text = hand.editor.toPlainText()
    llm = _llm(mw, kind)
    from src.ui import passage_changes
    if llm is None:
        res = pw.run(project, chapter, ref, kind, words, llm=None, text=text)
        passage_changes.show(mw, job, res)
        return True
    tier = _tier(llm)
    job.model, job.tier = str(getattr(llm, "model_name", "") or type(llm).__name__), tier
    job.running = True
    mw._passage_job = job
    flows = getattr(mw, "_draft_flows", None)
    if flows is None:
        flows = mw._draft_flows = {}
    flows[KEY] = job                     # closing the window stops it (draft_worker.stop_all)
    _say(mw, f"{VERB[kind]} {job.label}… (say “stop” to stop)")

    def work():
        return pw.run(project, chapter, ref, kind, words, llm=llm, tier=tier, text=text,
                      should_stop=lambda: job.stopping)

    def landed(res: Any) -> None:
        job.running = False
        if (getattr(mw, "_draft_flows", None) or {}).get(KEY) is job:
            mw._draft_flows.pop(KEY, None)
        if res is None:
            _say(mw, f"The work on {job.label} did not finish; nothing was changed.")
            return
        passage_changes.show(mw, job, res)
    _background(mw, work, landed)
    return True

"""The talk before a passage is revised, in the chat (A.59, 7 Dec).

``passage_chat.start`` hands **Revise** and **Suggestions** here when a
Critique model is set (Rephrase never comes here): the editor's first
question about the passage, with **Write the versions · Not now**; each
answer brings the next question, or the versions, written A.44's way
(``passage_chat.start`` with ``talked=True``) with what was settled and
the writer's own words.

The talk's answers are held for it: ``passage_hand.at_send`` asks
:func:`takes` first, so an answer naming another paragraph ("the problem
is the paragraph before") is not taken as a new passage. "Done with this"
lets the passage go and ends the talk; "stop", "not now", "leave it" end
it with nothing changed. The talk itself is not saved.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, List, Optional

from src.ai import passage_talk as pt, talk

_END = re.compile(r"^\s*(?:please\s+)?(?:stop|cancel|not now|never ?mind|leave it(?: as it is)?|"
                  r"leave it alone|don'?t (?:revise|change) it|no thanks)\s*[.!]*\s*$", re.I)
_USE = re.compile(r"^\s*(use it|use that|yes,? use it|take (it|that))\s*[.!]?\s*$", re.I)
_NOT = re.compile(r"^\s*(not this|not that|no,? not (this|that)( one)?)\s*[.!]?\s*$", re.I)

LINKS = ("Write the versions", "Not now")
LINKS_PROPOSAL = ("Use it", "Not this")
VERB = {"revise": "revise", "suggest": "give suggestions for"}


@dataclass
class Talk:
    kind: str
    asked: str                         # the writer's request ("revise this, it drags")
    label: str
    passage: str
    before: str
    after: str
    project: Any
    chapter: Any
    llm: Any
    tier: str
    private: List[str] = field(default_factory=list)
    turns: List[talk.Turn] = field(default_factory=list)
    settled: str = ""
    proposal: str = ""
    waiting: str = ""                  # "thinking", "talk" or "proposal"
    context: Optional[str] = None      # gathered once, in the background


def current(mw: Any) -> Optional[Talk]:
    return getattr(mw, "_passage_talk", None)


def _end(mw: Any) -> None:
    mw._passage_talk = None


def _say(mw: Any, words: str) -> None:
    from src.ui import passage_changes
    passage_changes._say(mw, words)


def _links(mw: Any, lead: str, options) -> bool:
    from src.ui import chat_confirm
    chat = getattr(mw, "chat_widget", None)
    if not chat_confirm.can_ask(chat):
        _say(mw, lead)
        return False
    chat_confirm.choices(chat, lead, options, now=True)
    return True


# ── Starting ──────────────────────────────────────────────────────────

def begin(mw: Any, hand: Any, kind: str, words: str, llm: Any, *, project: Any = None,
          chapter: Any = None, tier: str = "mid") -> bool:
    ref = hand.ref()
    if ref is None:
        return False
    text = hand.editor.toPlainText()
    from src.ai import privacy
    try:
        private = privacy.terms(project) if project is not None else []
    except Exception:                                       # noqa: BLE001
        private = []
    t = Talk(kind=kind, asked=words or "", label=hand.label, passage=ref.text,
             before=text[max(0, ref.start - 1200):ref.start], after=text[ref.end:ref.end + 800],
             project=project, chapter=chapter, llm=llm, tier=tier, private=list(private))
    mw._passage_talk = t
    _step(mw, t)
    return True


def _context(t: Talk) -> str:
    if t.context is None:
        try:
            from src.ai import beat_context as bx
            t.context = bx.for_revision(t.project, t.chapter, t.passage, tier=t.tier,
                                        private=t.private)
        except Exception as e:                              # noqa: BLE001
            print(f"[passage talk] story context: {e}")
            t.context = ""
    return t.context


def _step(mw: Any, t: Talk) -> None:
    from src.ui import passage_chat
    turns = list(t.turns)
    most = talk.most(t.tier)

    def work() -> Any:
        return pt.step(t.llm, t.passage, t.before, t.after, _context(t), turns, most=most,
                       kind=t.kind, private=t.private, asked_for=t.asked)

    def done(st: Any) -> None:
        if current(mw) is not t:
            return                                          # ended, or another talk began
        _on_step(mw, t, st)
    t.waiting = "thinking"
    passage_chat._background(mw, work, done)


def _on_step(mw: Any, t: Talk, st: Optional[pt.Step]) -> None:
    if st is None:
        _write(mw, t)                                       # A.44 as before
        return
    if st.settled:
        t.settled = st.settled
    if st.critique:
        _say(mw, f"The model's read: {st.critique}")
    if st.proposal:
        t.proposal = st.proposal
        t.turns.append(talk.Turn("model", f"I suggested: {st.proposal}"))
        t.waiting = "proposal"
        _links(mw, f"The model suggests: {st.proposal}",
               [(LINKS_PROPOSAL[0], lambda: _use(mw, t)), (LINKS_PROPOSAL[1], lambda: _not(mw, t))])
        return
    reading = ""
    if st.leave:
        reading = f"The model's reading: this passage could be left as it is. {st.leave}"
    elif st.elsewhere:
        reading = f"The model's reading: the problem may be elsewhere. {st.elsewhere}"
    if st.ready and not reading:
        _write(mw, t)
        return
    q = st.question or f"Shall I still {VERB.get(t.kind, 'revise')} {t.label}?"
    if reading:
        _say(mw, reading)
    t.turns.append(talk.Turn("model", (reading + " " if reading else "") + q))
    t.waiting = "talk"
    _links(mw, q, [(LINKS[0], lambda: _write_link(mw, t)), (LINKS[1], lambda: _not_now(mw, t))])


# ── Ending ────────────────────────────────────────────────────────────

def _write(mw: Any, t: Talk, use: str = "") -> str:
    if current(mw) is not t:
        return ""
    _end(mw)
    from src.ui import passage_chat, passage_hand
    hand = passage_hand.current(mw)
    if hand is None:
        return f"{t.label[:1].upper() + t.label[1:]} is no longer in hand; ask again."
    words = pt.words_for(t.asked, t.settled, t.turns, use=use)
    passage_chat.start(mw, hand, t.kind, words, talked=True)
    return ""


def _write_link(mw: Any, t: Talk) -> str:
    return _write(mw, t)


def _not_now(mw: Any, t: Talk) -> str:
    if current(mw) is not t:
        return ""
    _end(mw)
    return f"Not now, then: {t.label} is unchanged."


def _use(mw: Any, t: Talk) -> str:
    if current(mw) is not t or not t.proposal:
        return ""
    t.turns.append(talk.Turn("writer", "Use it."))
    return _write(mw, t, use=t.proposal)


def _not(mw: Any, t: Talk) -> str:
    if current(mw) is not t:
        return ""
    t.proposal = ""
    t.turns.append(talk.Turn("writer", "Not that change."))
    _step(mw, t)
    return ""


# ── The writer's reply ───────────────────────────────────────────────

def takes(mw: Any, message: str) -> bool:
    """True when the talk takes ``message`` (called first in
    ``passage_hand.at_send``)."""
    t = current(mw)
    if t is None:
        return False
    m = " ".join((message or "").split())
    from src.ui import passage_hand
    if passage_hand._LET_GO.match(m):
        _end(mw)
        return False                                        # at_send lets the passage go
    if t.waiting == "thinking":
        _say(mw, f"A moment: I am still thinking about {t.label}.")
        return True
    if _END.match(m):
        _say(mw, _not_now(mw, t))
        return True
    if t.waiting == "proposal":
        if _USE.match(m):
            out = _use(mw, t)
            if out:
                _say(mw, out)
            return True
        if _NOT.match(m):
            _not(mw, t)
            return True
        t.proposal = ""
    if pt.JUST.search(m) or re.match(r"^\s*write the versions\s*[.!]?\s*$", m, re.I):
        out = _write(mw, t)
        if out:
            _say(mw, out)
        return True
    t.turns.append(talk.Turn("writer", m))
    _step(mw, t)
    return True

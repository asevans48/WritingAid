"""Did that sound like them? The interview's one quiet line (piece T.6).

While Settings ▸ Data Collection ▸ *Tune the model's settings from my
use* and *Ask me about replies in the chat* are both ticked, an answer in
the interview may carry one line under it, in the quiet text role:

    Did that sound like Mara? Like them · Not like them · Not now

Links, not buttons, each with a tooltip in a sentence; asked **only when
``asking.may_ask`` allows it** (one question a day of any kind, in all,
with the chat's), and only under an answer of forty words or more, in
character (never an OOC: answer), whose episode was logged. One click
answers: the answer is joined to the answer's logged episode
(``sampling.log.join_human``: Like them +1, Not like them −0.5, their
names kept as labels), where it reaches the per-reply model's human head
and the measure's agreement check (``voice_goal.agreement``); the line
becomes "Thanks: noted.". **Not now** asks nothing more for seven days.
The line goes when the next question is sent (an unanswered one counts
towards the pause, never as a mark).

Mostly it is answered in bulk: an answer that does not get the line is
noted for **Look over replies** (``asking.offer``, the kind "interview",
read back from the kept interviews by ids only).

``interview_chat`` has only call lines into this module. The generation's
id is kept here, in memory, never with the kept interview.
"""

from __future__ import annotations

from html import escape
from typing import Any, Dict, Optional

from src.ai import asking

KIND = "interview"                       # asking.may_ask's kind
LINK = "iv:voice:"
LEAST_WORDS = 40
QUESTION = "Did that sound like {name}?"
ANSWERS = (("like", "Like them", "Like them: the answer sounded like this character."),
           ("unlike", "Not like them",
            "Not like them: the answer did not sound like this character."))
NOT_NOW = "Not now"
NOT_NOW_TIP = "Not now: no question about a reply for the next seven days."
THANKS = "Thanks: noted."
QUIET = "No questions about replies for a week."


def _state(chat: Any) -> Dict[str, Any]:
    st = getattr(chat, "_interview_voice", None)
    if st is None:
        st = {"q": None, "n": 0}
        chat._interview_voice = st
    return st


def _words(text: str) -> int:
    from src.ui.reply_feedback import words
    return words(text)


def after_answer(chat: Any, turn: Dict[str, Any], generation: str, project: Any,
                 interview: Optional[Dict[str, Any]]) -> bool:
    """An answer landed (the call line in ``interview_chat``'s ``done``).
    Puts the question under it when it may be asked, else notes it for
    Look over replies. True when the question was put."""
    try:
        from src.ai.sampling import switches
        if not generation or not switches.tuning_on() or turn.get("ooc"):
            return False
        answer = str(turn.get("answer") or "")
        if switches.questions_on():
            asking.note_reply()
        st = _state(chat)
        if switches.questions_on() and _words(answer) >= LEAST_WORDS \
                and asking.may_ask(KIND):
            st["n"] += 1
            st["q"] = {"i": st["n"], "turn": turn, "gen": generation, "project": project,
                       "done": "", "name": str((interview or {}).get("name") or "")}
            asking.asked(KIND)
            return True
        _offer(turn, generation, project, interview)
        return False
    except Exception as e:                                   # noqa: BLE001
        print(f"[interview voice] {type(e).__name__}")
        return False


def _offer(turn: Dict[str, Any], generation: str, project: Any,
           interview: Optional[Dict[str, Any]]) -> bool:
    """Noted quietly for Look over replies: ids only (the project, the
    character, the interview, the turn and a check of the answer)."""
    if interview is None:
        return False
    turns = interview.get("turns") or []
    i = next((k for k, t in enumerate(turns) if t is turn), -1)
    answer = str(turn.get("answer") or "")
    worth = None
    try:
        from src.ai.sampling import controller
        u = controller.unsure_of(generation)
        tried = controller.tried(generation)
        worth = asking.WORTH_TRYING if tried else (
            max(asking.WORTH_TODAY, float(u)) if u is not None else None)
    except Exception:                                        # noqa: BLE001
        tried = False
    return asking.offer(KIND, generation, project,
                        {"character": str(interview.get("character_id") or ""),
                         "interview": str(interview.get("id") or ""), "turn": i,
                         "check": asking.check_of(answer)},
                        words=_words(answer), worth=worth, today=not tried, task="spoken")


def html_under(chat: Any, turn: Dict[str, Any]) -> str:
    """The line under ``turn`` ("" for none)."""
    try:
        q = _state(chat).get("q")
        if q is None or q["turn"] is not turn:
            return ""
        from src.ui.reply_feedback import _style
        quiet, link, soft = _style()
        if q["done"]:
            return f"<div style='{quiet}'>{escape(q['done'])}</div>"
        lead = QUESTION.replace("{name}", q["name"] or "them")
        parts = [f"<a style='{link}' href='{LINK}{q['i']}:{key}' title='{escape(tip, True)}'>"
                 f"{escape(label)}</a>" for key, label, tip in ANSWERS]
        tail = (f" &nbsp;&nbsp; <a style='{soft}' href='{LINK}{q['i']}:not_now' "
                f"title='{escape(NOT_NOW_TIP, True)}'>{NOT_NOW}</a>")
        return (f"<div style='{quiet}; margin-top:3px;'>{escape(lead)} "
                + " &nbsp;·&nbsp; ".join(parts) + tail + "</div>")
    except Exception as e:                                   # noqa: BLE001
        print(f"[interview voice] {type(e).__name__}")
        return ""


def answer(chat: Any, i: int, what: str) -> str:
    """Follow one of the line's links; returns what the line now says."""
    q = _state(chat).get("q")
    if q is None or q["i"] != i or q["done"]:
        return ""
    if what in {k for k, _l, _t in ANSWERS}:
        from src.ai.sampling import log
        rec = asking.answer_record(KIND, what) or {"label": what}
        rec.pop("where", None)                               # asked in place, not looked over
        log.join_human(q["gen"], rec, q.get("project"))
        asking.answered(KIND)
        q["done"] = THANKS
    elif what == "not_now":
        asking.not_now(KIND)
        q["done"] = QUIET
    else:
        return ""
    return q["done"]


def on_link(chat: Any, href: str) -> bool:
    """The call line in ``interview_chat.on_link``: True when the link was this line's."""
    if not (href or "").startswith(LINK):
        return False
    try:
        idx, what = href[len(LINK):].split(":", 1)
        answer(chat, int(idx), what)
    except (ValueError, KeyError) as e:
        print(f"[interview voice] link: {e}")
    return True


def at_send(chat: Any) -> None:
    """The next question was sent: the line goes; one left unanswered
    counts towards the pause, never as a mark."""
    try:
        st = _state(chat)
        q = st.get("q")
        if q is not None and not q["done"]:
            asking.left(KIND)
        st["q"] = None
    except Exception as e:                                   # noqa: BLE001
        print(f"[interview voice] {type(e).__name__}")

"""How was this reply? One quiet line under some chat replies (piece T.1b).

While Settings ▸ Data Collection ▸ *Tune the model's settings from my
use* and *Ask me about replies in the chat* are both ticked, a chat reply
may carry one line, in the quiet text role, after any line
``reply_room.under`` adds:

    How was this reply? Good · Flat · Rambling · Repeats itself ·
    Off the point · Not now

Links, not buttons, each with a tooltip in a sentence. One click answers:
the answer is joined to the reply's logged episode
(``sampling.log.join_human``: Good +1, the four complaints −0.5 with
their names kept as labels), and the line becomes "Thanks: noted.". The
line fades with the next message. **Not now** asks nothing more for seven
days. An unanswered question is no signal.

* :func:`due`: whether a reply gets the question (no model call): a prose
  reply of :data:`LEAST_WORDS` words or more in the chat (not Write mode),
  never under a reply carrying its own answers (a question the chat is
  asking, a cut reply's **Go on**), and only when ``asking.may_ask``
  allows it; first a reply written with a setting being tried, then where
  the policy is least sure (:func:`_trying`, :func:`_unsure`, wired by
  T.5 to ``sampling.controller``), else at random (:data:`CHANCE`).
* :func:`under`: the call line in ``_on_chat_response``.
* :func:`at_send`: the call line at the top of ``_handle_chat_message``:
  the line fades, and what the writer's next message says with no
  question is logged by name (:func:`weak_signal`: the same message
  again, "shorter", "again", "no" and the like).
* :func:`signal`: **Go on** and **Put it in…** (``reply_room``), by name.
* :func:`on_link`: the call line in ``ChatWidget._on_chat_link_clicked``.

Nothing leaves the numbers: no text of the reply or the question is
stored, only a number and a label on an episode id.

**Show another way** (question T (k), answered yes 18 Dec; on since round
241) stands after *Not now* where the reply can be asked for again
(``another_way.offered``); following it writes the same message's reply
once more and the writer keeps one (``src/ui/another_way.py``).
"""

from __future__ import annotations

import html
import random
import re
from typing import Any, Dict, List, Optional, Tuple

from src.ai import asking

SCHEME = "howwas:"
KIND = "reply"                         # asking.may_ask's kind for this question
LEAST_WORDS = 40
CHANCE = 0.25                          # a reply neither tried nor among the least sure (T.5)
PAIRS = True                           # "Show another way" (question T (k): yes, 18 Dec)

LEAD = "How was this reply?"
ANSWERS: List[Tuple[str, str, str]] = [
    ("good", "Good", "Good: the reply was what you wanted, at the right length."),
    ("flat", "Flat", "Flat: the reply was dull or predictable, safe where it could have "
                     "surprised you."),
    ("rambling", "Rambling", "Rambling: the reply wandered or ran on longer than it needed."),
    ("repeats", "Repeats itself", "Repeats itself: the reply said the same thing, or used the "
                                  "same words, more than once."),
    ("off_point", "Off the point", "Off the point: the reply did not answer what you asked."),
]
NOT_NOW = "Not now"
NOT_NOW_TIP = "Not now: no question about a reply for the next seven days."
ANOTHER = "Show another way"
ANOTHER_TIP = ("Show another way: the same message answered again with one setting a little "
               "different, and you keep the one you prefer.")
THANKS = "Thanks: noted."
QUIET = "No questions about replies for a week."

#: The writer's next message, matched by rule (short messages only).
SAID: Dict[str, Tuple[str, ...]] = {
    "said_shorter": ("shorter", "shorter please", "make it shorter", "too long", "less",
                     "briefer", "be brief", "more concise", "shorten it", "tldr", "tl dr",
                     "keep it short", "cut it down"),
    "said_longer": ("longer", "make it longer", "more detail", "more please", "say more",
                    "expand", "expand on that", "go deeper"),
    "said_again": ("again", "try again", "again please", "another", "another one", "redo",
                   "redo it", "do it again", "once more", "one more time", "retry"),
    "said_no": ("no", "nope", "wrong", "not that", "thats wrong", "that is wrong",
                "no thats not it", "not right", "thats not right", "no thats wrong"),
}
SAID_MOST_WORDS = 6


# ── when it is asked ───────────────────────────────────────────────────

def words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9’']+", text or ""))


def is_prose(text: str) -> bool:
    """Prose, not a list, a table or code: most lines are sentences."""
    body = text or ""
    if "```" in body:
        return False
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    if not lines:
        return False
    listy = sum(1 for ln in lines if re.match(r"^(?:[-*•#>|]|\d+[.)]\s)", ln))
    return listy * 2 < len(lines)


def asks_back(text: str) -> bool:
    """The reply ends by asking the writer something: it has its own answer."""
    return (text or "").rstrip().rstrip("*_ ").endswith("?")


def _trying(generation_id: str) -> bool:
    """Whether the reply was written with a setting the controller was
    trying (T.5: ``controller.tried``)."""
    try:
        from src.ai.sampling import controller
        return controller.tried(generation_id)
    except Exception:                                        # noqa: BLE001
        return False


def _unsure(generation_id: str) -> Optional[float]:
    """How unsure the policy is about this reply (T.2b's ``unsure``), or
    None when no policy saw it (T.5: ``controller.unsure_of``)."""
    try:
        from src.ai.sampling import controller
        return controller.unsure_of(generation_id)
    except Exception:                                        # noqa: BLE001
        return None


def _least_sure(generation_id: str) -> bool:
    """T.5: the policy is among its least sure here (the top quarter of
    the recent replies it saw), so the question teaches most."""
    u = _unsure(generation_id)
    if u is None:
        return False
    try:
        from src.ai.sampling import controller
        line = controller.unsure_line()
    except Exception:                                        # noqa: BLE001
        return False
    return line is not None and u >= line


def due(text: str, *, generation_id: str, mode: str = "general", own_answers: bool = False,
        now: Optional[float] = None, rng: Any = None) -> bool:
    """Whether this reply gets the question. No model call."""
    from src.ai.sampling import switches
    if not switches.questions_on() or not generation_id:
        return False
    if mode == "writer" or own_answers or asks_back(text):
        return False
    if words(text) < LEAST_WORDS or not is_prose(text):
        return False
    if not asking.may_ask(KIND, now):
        return False
    if _trying(generation_id):
        return True
    if _least_sure(generation_id):
        return True
    return (rng or random).random() < CHANCE


def _own_answers(chat: Any) -> bool:
    """Whether a question with links was put under this reply (a change
    asked first, a cut reply's Go on), apart from Put it in…."""
    pending = list(getattr(chat, "_confirms", None) or [])
    seen = int(getattr(chat, "_feedback_seen", 0) or 0)
    if seen > len(pending):                                  # a new chat: its own list
        seen = 0
    chat._feedback_seen = len(pending)
    for q in pending[seen:]:
        labels = [str(w) for w in (q.get("words") or [])]
        if labels and (labels[0].startswith("Put it in") or labels[0] == "At the cursor"):
            continue
        return True
    return False


# ── the line ───────────────────────────────────────────────────────────

def _style() -> Tuple[str, str, str]:
    from src.ui import fonts
    from src.ui.styles import T
    from src.ui.ui_kit import PALETTE
    size = f"font-size:{fonts.px('hint')}px;"
    quiet = f"color:{T['text-soft']}; {size}"
    link = f"color:{PALETTE['primary']}; text-decoration:none; {size}"
    soft = f"color:{T['text-soft']}; text-decoration:none; {size}"
    return quiet, link, soft


def question_html(i: int, another: bool = False) -> str:
    quiet, link, soft = _style()
    parts = [f"<a style='{link}' href='{SCHEME}{i}:{key}' title='{html.escape(tip, True)}'>"
             f"{html.escape(label)}</a>" for key, label, tip in ANSWERS]
    tail = (f" &nbsp;&nbsp; <a style='{soft}' href='{SCHEME}{i}:not_now' "
            f"title='{html.escape(NOT_NOW_TIP, True)}'>{NOT_NOW}</a>")
    if PAIRS and another:
        tail += (f" &nbsp;·&nbsp; <a style='{soft}' href='{SCHEME}{i}:another' "
                 f"title='{html.escape(ANOTHER_TIP, True)}'>{ANOTHER}</a>")
    return (f"<p style='{quiet}'>{html.escape(LEAD)} " + " &nbsp;·&nbsp; ".join(parts)
            + tail + "</p>")


def note_html(words_: str) -> str:
    quiet, _l, _s = _style()
    return f"<p style='{quiet}'>{html.escape(words_)}</p>"


def _gone(chat: Any) -> bool:
    try:
        from PyQt6 import sip
        return chat is None or (isinstance(chat, sip.simplewrapper) and sip.isdeleted(chat))
    except Exception:                                        # noqa: BLE001
        return True


def _put(chat: Any, text: str) -> Optional[Tuple[int, int, str]]:
    """Append ``text`` (HTML) and return where it went, to change it later."""
    view = chat.chat_history
    doc = view.document()
    start = doc.characterCount() - 1
    view.append(text)
    end = doc.characterCount() - 1
    return start, end, _slice(chat, start, end)


def _slice(chat: Any, start: int, end: int) -> str:
    from PyQt6.QtGui import QTextCursor
    c = QTextCursor(chat.chat_history.document())
    c.setPosition(start)
    c.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
    return c.selectedText()


def _replace(chat: Any, where: Optional[Tuple[int, int, str]],
             new_html: str = "") -> Optional[Tuple[int, int, str]]:
    """The line at ``where`` becomes ``new_html`` ("" removes it), only if
    it is still there, unchanged. Returns where the new line is."""
    if where is None or _gone(chat):
        return None
    try:
        from PyQt6.QtGui import QTextCursor
        start, end, was = where
        doc = chat.chat_history.document()
        if end > doc.characterCount() - 1 or _slice(chat, start, end) != was:
            return None
        c = QTextCursor(doc)
        c.setPosition(start)
        c.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        c.removeSelectedText()
        if not new_html:
            return None
        before = doc.characterCount()
        c.insertBlock()
        c.insertHtml(new_html)
        new_end = start + (doc.characterCount() - before)
        return start, new_end, _slice(chat, start, new_end)
    except Exception as e:                                   # noqa: BLE001
        print(f"[reply feedback] {e}")
        return None


def show(chat: Any, generation_id: str, project: Any = None, found_reply: Any = None,
         again: Any = None) -> int:
    """Put the question under the latest reply (after anything queued
    before it); returns its number. ``again``: what *Show another way*
    needs (``another_way.offered``), None when it is not offered."""
    i = int(getattr(chat, "_feedback_n", 0) or 0) + 1
    chat._feedback_n = i
    q = {"i": i, "gen": generation_id, "project": project, "reply": found_reply,
         "done": False, "where": None, "again": again}
    chat._feedback_q = q

    def put():
        try:
            if _gone(chat) or getattr(chat, "_feedback_q", None) is not q:
                return
            q["where"] = _put(chat, question_html(i, bool(again)))
        except Exception as e:                               # never let a slot raise
            print(f"[reply feedback] question: {e}")
    try:
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(0, put)
    except Exception:                                        # noqa: BLE001
        put()
    return i


# ── the call lines ─────────────────────────────────────────────────────

def under(mw: Any, text: str, message: str = "") -> None:
    """After a chat reply is shown (and after ``reply_room.under``)."""
    try:
        from src.ui import tuned_row; tuned_row.say_pending(mw)   # T.5: what the controller says once (a refit due, back to shadow)
    except Exception:                                        # noqa: BLE001
        pass
    try:
        from src.ai.sampling import switches
        from src.ui import chat_confirm
        chat = getattr(mw, "chat_widget", None)
        if not chat_confirm.can_ask(chat):
            return
        own = _own_answers(chat)
        if not switches.tuning_on():
            return
        mode = getattr(mw, "_pending_mode", "") or "general"
        if mode == "writer":
            return
        worker = getattr(mw, "_chat_worker", None)
        gen = str(getattr(worker, "generation_id", "") or "")
        project = getattr(mw, "current_project", None)
        if switches.questions_on():
            asking.note_reply()
        if not gen:
            return
        chat._feedback_last = {"gen": gen, "message": message or "", "project": project}
        asked_here = due(text, generation_id=gen, mode=mode, own_answers=own)
        if not asked_here:                                   # T.1c: noted quietly for Look over replies
            from src.ui import look_over
            look_over.note(mw, text, gen, own_answers=own or asks_back(text),
                           trying=_trying(gen), unsure=_unsure(gen))
        if asked_here:
            found_reply = None
            try:
                from src.ai.retrieval import marks
                found_reply = marks.last_reply(project)
            except Exception:                                # noqa: BLE001
                pass
            from src.ui import another_way
            show(chat, gen, project, found_reply, another_way.offered(mw, text, message))
            asking.asked(KIND)
    except Exception as e:                                   # noqa: BLE001
        print(f"[reply feedback] {e}")


def _norm(text: str) -> str:
    t = (text or "").lower().replace("’", "'").replace("'", "")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", t)).strip()


def weak_signal(message: str, last_message: str) -> str:
    """What the next message says about the last reply, by rule; "" for
    nothing. The same text again (spaces and case apart) is asked_again."""
    from src.ui import reply_room
    if not (message or "").strip() or message == reply_room.GO_ON:
        return ""
    now = _norm(message)
    if last_message and now == _norm(last_message):
        return "asked_again"
    if len(now.split()) > SAID_MOST_WORDS:
        return ""
    for name, phrases in SAID.items():
        if now in phrases:
            return name
    return ""


def _log_once(chat: Any, gen: str, name: str, project: Any) -> bool:
    done = getattr(chat, "_feedback_logged", None)
    if done is None:
        done = set()
        chat._feedback_logged = done
    if (gen, name) in done:
        return False
    from src.ai.sampling import log, switches
    if not switches.tuning_on():
        return False
    if log.signal(gen, name, project):
        done.add((gen, name))
        return True
    return False


def at_send(mw: Any, message: str, mode: str = "general") -> None:
    """The writer sent a message: the question line fades, and what the
    message says about the last reply is logged by name."""
    try:
        chat = getattr(mw, "chat_widget", None)
        if _gone(chat):
            return
        chat._another = None                                 # T (k): not chosen, the first reply stands
        q = getattr(chat, "_feedback_q", None)
        if q is not None:
            if not q["done"]:
                asking.left(KIND)
            _replace(chat, q.get("where"), "")
            chat._feedback_q = None
        last = getattr(chat, "_feedback_last", None)
        if not last:
            return
        name = weak_signal(message, last.get("message", ""))
        if name:
            _log_once(chat, last["gen"], name, last.get("project"))
    except Exception as e:                                   # noqa: BLE001
        print(f"[reply feedback] at send: {e}")


def signal(mw: Any, name: str, generation_id: str) -> None:
    """**Go on** or **Put it in…** followed under a reply (``reply_room``)."""
    try:
        chat = getattr(mw, "chat_widget", None)
        if not generation_id or _gone(chat):
            return
        _log_once(chat, generation_id, name, getattr(mw, "current_project", None))
    except Exception as e:                                   # noqa: BLE001
        print(f"[reply feedback] signal: {e}")


def answer(chat: Any, i: int, what: str) -> str:
    """Follow one of the line's links; returns what the line now says
    ("" when nothing was done)."""
    q = getattr(chat, "_feedback_q", None)
    if q is None or q["i"] != i or q["done"]:
        return ""
    keys = {k for k, _l, _t in ANSWERS}
    if what in keys:
        from src.ai.sampling import log
        q["done"] = True
        log.join_human(q["gen"], what, q.get("project"))
        asking.answered(KIND)
        if what in ("good", "off_point") and q.get("reply") is not None:
            try:                                             # X.5 / X.8: what the search found
                from src.ai.retrieval import marks
                marks.signal(q["reply"], "question:good" if what == "good"
                             else "question:off_the_point")
            except Exception as e:                           # noqa: BLE001
                print(f"[reply feedback] found: {e}")
        words_ = THANKS
    elif what == "not_now":
        q["done"] = True
        asking.not_now(KIND)
        words_ = QUIET
    elif what == "another" and PAIRS and q.get("again"):
        from src.ui import another_way
        words_ = another_way.start(chat, q)
        if not words_:                                       # it could not begin: the question stays
            return ""
        q["done"] = True                                     # taken up: not left unanswered
        asking.answered(KIND)
    else:
        return ""
    got = _replace(chat, q.get("where"), note_html(words_))
    q["where"] = got
    return words_


def on_link(chat: Any, href: str) -> bool:
    if not href.startswith(SCHEME):
        return False
    try:
        idx, what = href[len(SCHEME):].split(":", 1)
        answer(chat, int(idx), what)
    except (ValueError, KeyError) as e:
        print(f"[reply feedback] link: {e}")
    return True

"""Show another way: the same message answered twice, and the writer keeps
one (question T (k); built round 241).

The link stands after *Not now* in "How was this reply?"
(``reply_feedback``), which is asked once a day at most and only while the
writer's two ticks are on. Nothing here runs until it is followed.

* :func:`keep`: the call line in ``ChatWorker.run``: what the reply was
  asked with (the fitted prompt, the history, the settings), kept on the
  worker in memory only when the reply was logged.
* :func:`offered`: what the link needs, or None when it is not offered: a
  reply that changed something in the project or read a web page is never
  asked for again (the first reply's changes are made already, and a page
  would be fetched twice).
* :func:`levels_near`: one setting moved one level from the first reply's
  (by chance, its probability logged). A model online takes the
  temperature only.
* :func:`start`: one more request, the same in every other way, on the
  same model, in the background. The chat waits for it as for any reply.
* :func:`landed`: the second reply under the first, with **Keep this one ·
  Keep the first**. Any tag in it that would change the project is taken
  out, never acted on.
* :func:`choose`: the pair is logged as ``chosen`` / ``discarded``
  (numbers and names only, never a word of either). The one kept is what
  the model is told it said; both stay in the chat to read. With no
  choice the first stands, and nothing is logged.

Private details are as in the first request: the same words go to the
same model.
"""

from __future__ import annotations

import random
import re
from typing import Any, Dict, List, Optional, Tuple

from PyQt6.QtCore import QThread, pyqtSignal

WRITING = "Writing it another way…"
LEAD = "**Another way:**"
KEEP_THIS = "Keep this one"
KEEP_FIRST = "Keep the first"
KEPT_THIS = "You kept the second reply. The chat goes on from it."
KEPT_FIRST = "You kept the first reply."
TOO_LATE = "The chat has gone on from the first reply, so nothing was changed."
BUSY = "The chat is still writing. Try the link again when it has finished."
FAILED = "It could not be written another way, so the first reply stands. {why}"

_TAG = re.compile(r"</?[a-z]+(?:_[a-z]+)+[^>]*>", re.I)
_BLOCK = re.compile(r"<([a-z]+(?:_[a-z]+)+)\b[^>]*>.*?</\1\s*>", re.I | re.S)
_running: set = set()                       # kept until each has ended


# ── what the first reply was asked with ────────────────────────────────

def keep(worker: Any, response: str, *, choice: Any = None, **asked: Any) -> None:
    try:
        worker.asked_with = None
        if getattr(worker, "generation_id", "") and choice is not None:
            worker.asked_with = dict(asked, raw=response or "", choice=choice)
    except Exception as e:                                   # noqa: BLE001
        print(f"[another way] {type(e).__name__}")


def offered(mw: Any, shown: str, message: str) -> Optional[Dict[str, Any]]:
    worker = getattr(mw, "_chat_worker", None)
    asked = getattr(worker, "asked_with", None)
    if not asked or not message or asked.get("web") or getattr(worker, "read_web", False):
        return None
    if _TAG.search(asked.get("raw") or ""):
        return None
    if not near(asked["choice"], asked.get("temperature")):
        return None
    return {"mw": mw, "worker": worker, "asked": asked, "first": shown, "message": message}


def near(choice: Any, temperature: Any) -> List[Tuple[int, ...]]:
    """The settings one level away in one setting that change the request."""
    from src.ai.sampling import features, knobs
    try:
        base = float(temperature)
    except (TypeError, ValueError):
        base = 0.7
    if base <= 0:
        return []
    was = tuple(choice.levels)
    now = knobs.settings_of(was, base)
    out = [lv for lv in features.neighbours(was) if knobs.settings_of(lv, base) != now]
    if getattr(choice, "engine", None) is None:              # online: the temperature alone is sent
        out = [lv for lv in out if lv[1:] == was[1:]]
    return out


def levels_near(choice: Any, temperature: Any, rng: Any = None) -> Tuple[Tuple[int, ...], float]:
    options = near(choice, temperature)
    return (rng or random).choice(options), 1.0 / len(options)


# ── the second reply ───────────────────────────────────────────────────

class AnotherWorker(QThread):
    """One more reply to the same message. It carries what the chat reads
    from a worker afterwards (``generation_id``, ``last_finish``, …)."""
    done = pyqtSignal(str, str)                              # (reply, why it failed)

    def __init__(self, first: Any, asked: Dict[str, Any], levels: Tuple[int, ...],
                 probability: float, message: str, project: Any):
        super().__init__()
        self.message, self.project = message, project
        self.context = getattr(first, "context", None) or {}
        self.mode = getattr(first, "mode", "general")
        self.plan = getattr(first, "plan", None)
        self.usage = getattr(first, "usage", None)
        self.model_name = getattr(first, "model_name", "")
        self._room = getattr(first, "_room", 1.0)
        self.asked, self.levels, self.probability = asked, levels, probability
        self.generation_id, self.last_finish, self.lookup_log = "", "", None

    def run(self) -> None:
        try:
            text = self._write()
            from src.ai import adapter
            if adapter.llm_failed(text):
                self.done.emit("", adapter.failure_words(text))
            else:
                self.done.emit(text or "", "")
        except Exception as e:                               # noqa: BLE001
            self.done.emit("", str(e))

    def _write(self) -> str:
        from dataclasses import replace
        from src.ai.sampling import capture, controller, knobs
        a, llm = self.asked, self.asked["llm"]
        first, base, most = a["choice"], a["temperature"], a["max_tokens"]
        rec = capture.start("chat", self.project)
        choice = replace(first, mode="another", why="", levels=tuple(self.levels),
                         probability=self.probability, policy="another", explored=False,
                         would=None, would_probability=None, unsure=None, segments="",
                         seq_run="", plan=None,
                         temperature=knobs.settings_of(self.levels, float(base)).temperature,
                         base_temperature=float(base),
                         episode=str(getattr(rec, "generation", "") or ""))
        same = dict(prompt=self.message, system_prompt=a["system_prompt"], max_tokens=most,
                    temperature=choice.temperature,
                    conversation_history=list(a["history"] or []),
                    continue_if_truncated=bool(a.get("go_on")))
        try:
            if a.get("lookups"):
                from src.ai import chat_fit, chat_room, manuscript_tools
                from src.ai.project_lookup import run_with_lookups
                part = chat_room.part_chars(llm, most)
                manuscript_tools.set_part_chars(part)
                text, self.lookup_log = controller.run(choice, llm, lambda: run_with_lookups(
                    llm=llm, project=self.project, rag_search=self.context.get("_rag_search"),
                    max_lookup_rounds=chat_room.rounds(self._room, a.get("reading")),
                    fit=lambda p, h: chat_fit.fit_history(llm, p, a["system_prompt"], h, most,
                                                          "assistant")[1],
                    tier=getattr(self.plan, "tier", "") or "", result_chars=2 * part, **same))
            else:
                text = controller.run(choice, llm, lambda: llm.generate_text(**same))
        except BaseException:
            capture.stop()
            raise
        self.last_finish = getattr(llm, "last_finish", "") or ""
        self.generation_id = capture.end(
            rec, text, llm=llm, temperature=base, max_tokens=most, prompt=self.message,
            finish=self.last_finish, lookup_log=self.lookup_log, choice=choice)
        return text


def _gone(chat: Any) -> bool:
    from src.ui import reply_feedback
    return reply_feedback._gone(chat)


def _note(chat: Any, words: str, keep_it: bool = True) -> None:
    from src.ui import chat_sessions_ui
    chat_sessions_ui.note(chat, words, keep=keep_it)


def start(chat: Any, q: Dict[str, Any]) -> str:
    """Follow the link. :data:`WRITING` when it has begun, else ""."""
    again = q["again"]
    mw = again["mw"]
    now = getattr(mw, "_chat_worker", None)
    if now is not None and hasattr(now, "isRunning") and now.isRunning():
        _note(chat, BUSY, False)
        return ""
    levels, probability = levels_near(again["asked"]["choice"], again["asked"]["temperature"])
    project = q.get("project")
    worker = AnotherWorker(again["worker"], again["asked"], levels, probability,
                           again["message"], project)
    state = dict(again, q=q, project=project, second=worker, shown=getattr(chat, "_shown", None),
                 length=len(getattr(chat, "_shown", None) or []))
    chat._another = state
    _running.add(worker)
    mw._chat_worker = worker                                 # the next message waits for it
    worker.done.connect(lambda text, why: _landed(chat, state, text, why))
    worker.finished.connect(lambda: _running.discard(worker))
    worker.start()
    return WRITING


def _landed(chat: Any, state: Dict[str, Any], text: str, why: str) -> None:
    try:
        landed(chat, state, text, why)
    except Exception as e:                                   # never let a slot raise
        print(f"[another way] {type(e).__name__}: {e}")


def _still(chat: Any, state: Dict[str, Any]) -> bool:
    """The chat on screen is the one it was asked in, at the same place,
    and the model's last words are still the first reply."""
    mw = state["mw"]
    if _gone(chat) or getattr(chat, "_another", None) is not state:
        return False
    if getattr(mw, "current_project", None) is not state["project"]:
        return False
    shown = getattr(chat, "_shown", None)
    if shown is not state["shown"] or len(shown or []) != state["length"]:
        return False
    turns = getattr(mw, "_chat_history", None) or []
    return bool(turns) and turns[-1].get("role") == "assistant" \
        and turns[-1].get("content") == state["first"]


def landed(chat: Any, state: Dict[str, Any], text: str, why: str = "") -> bool:
    """The second reply: shown with its two links. False when it was not
    (the chat has moved on, or nothing came); the first reply stands."""
    from src.ui import reply_feedback
    mw, q = state["mw"], state["q"]
    if getattr(mw, "_chat_worker", None) is state["second"]:
        mw._chat_worker = state["worker"]
    if _gone(chat):
        return False
    still = _still(chat, state)
    if still or getattr(chat, "_feedback_q", None) is q:
        q["where"] = reply_feedback._replace(chat, q.get("where"), "")
    if not still:
        return False
    body = _TAG.sub("", _BLOCK.sub("", text or "")).strip()
    if not body:
        chat._another = None
        _note(chat, FAILED.format(why=why).strip(), False)
        return False
    from src.ai import reply_checks
    body = reply_checks.under(body, state["project"], state["second"].lookup_log)
    state["text"] = body
    linked = body
    try:
        from src.ai.text_links import add_passage_links
        linked = add_passage_links(body, mw._chapters_for_links(), mw._current_chapter_id())
    except Exception:                                        # noqa: BLE001
        pass
    chat.add_message("Assistant", f"{LEAD}\n\n{linked}")
    said = getattr(chat, "_current_conversation", None)      # one answer a message: the first, for now
    if said and said[-1].get("role") == "assistant":
        said.pop()
    from src.ui import chat_confirm
    chat_confirm.choices(chat, "", [(KEEP_THIS, lambda: choose(chat, state, True)),
                                    (KEEP_FIRST, lambda: choose(chat, state, False))], now=True)
    chat._feedback_seen = len(chat._confirms)                # this question, not the next reply's own
    state["length"] = len(chat._shown)
    _save(mw)
    return True


def choose(chat: Any, state: Dict[str, Any], second: bool) -> str:
    if not _still(chat, state):
        _note(chat, TOO_LATE, False)
        return ""
    from src.ai.sampling import log
    mw, project = state["mw"], state["project"]
    one = getattr(state["worker"], "generation_id", "")
    two = state["second"].generation_id
    chat._another = None
    if one and two:                                          # a pair, or nothing
        log.join_human(two if second else one, "chosen", project)
        log.join_human(one if second else two, "discarded", project)
    if not second:
        _note(chat, KEPT_FIRST)
        _save(mw)
        return ""
    mw._chat_history[-1] = dict(mw._chat_history[-1], content=state["text"])
    said = getattr(chat, "_current_conversation", None)
    if said and said[-1].get("role") == "assistant":
        said[-1] = dict(said[-1], content=state["text"])
    mw._chat_worker = state["second"]                        # what the chat reads of the reply it has
    chat._feedback_last = {"gen": two, "message": state["message"], "project": project}
    _note(chat, KEPT_THIS)
    from src.ui import reply_room
    reply_room.under(mw, state["text"], state["message"])    # cut: Go on; prose: Put it in…
    chat._feedback_seen = len(getattr(chat, "_confirms", None) or [])
    _save(mw)
    return ""


def _save(mw: Any) -> None:
    from src.ui import chat_sessions_ui
    try:
        chat_sessions_ui.keep_active(mw)
        chat_sessions_ui.save(mw)
    except Exception as e:                                   # noqa: BLE001
        print(f"[another way] chats: {type(e).__name__}")


__all__ = ["keep", "offered", "near", "levels_near", "start", "landed", "choose",
           "AnotherWorker", "WRITING", "KEEP_THIS", "KEEP_FIRST"]

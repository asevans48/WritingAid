"""The story so far, seen and corrected in the chat (piece A.39, 4 Dec).

Typed only; nothing on screen (rule 13). :func:`route` is a call line in
``_handle_chat_message``:

* "show me the story so far", "summarise the story", "what is the story
  so far" — every chapter's summary, each marked with where it came from
  and whether its chapter has changed since. When chapters have no
  summary kept and a Book check model is set, it asks first: **Read them
  · Go on without** (one request a chapter, in the background, one at a
  time).
* "what do you have for chapter 5" — that one.
* "chapter 5's summary is wrong: …" / "change chapter 5's summary to …" —
  the writer's words kept, never overwritten by a model.
* "read chapter 5 again" — made afresh.

The host is the drafting chat's (``draft_chat.Host``).
"""

from __future__ import annotations

import re
from typing import Any

from src.ai import story_so_far as ssf

_UNIT = r"(?:chapter|part|episode|section)"
_SHOW = re.compile(r"(?i)^\s*(?:please\s+)?(?:show\s+(?:me\s+)?|what\s+is\s+|what'?s\s+|give\s+me\s+|"
                   r"summari[sz]e\s+)(?:the\s+)?(?:story\s+so\s+far|story|summaries|chapter\s+summaries)"
                   r"\s*(?:so\s+far)?\s*[.?!]?\s*$")
_ONE = re.compile(r"(?i)^\s*what\s+(?:do\s+you\s+have|have\s+you\s+got|is\s+your\s+summary)\s+for\s+"
                  + _UNIT + r"\s+(?P<n>\d{1,3})\s*[.?!]?\s*$")
_WRONG = re.compile(r"(?i)^\s*" + _UNIT + r"\s+(?P<n>\d{1,3})['’]s\s+summary\s+is\s+wrong\s*[:,.-]\s*"
                    r"(?P<words>.+)$", re.S)
_CHANGE = re.compile(r"(?i)^\s*(?:change|set|make)\s+" + _UNIT + r"\s+(?P<n>\d{1,3})['’]s\s+summary\s+"
                     r"(?:to|as)\s*[:,]?\s*(?P<words>.+)$", re.S)
_AGAIN = re.compile(r"(?i)^\s*(?:re-?read|read)\s+" + _UNIT + r"\s+(?P<n>\d{1,3})\s+again\s*[.!]?\s*$")


def changes_a_summary(message: str) -> bool:
    """It would take the place of a summary, at once (LF.27)."""
    return any(rx.match((message or "").strip()) for rx in (_WRONG, _CHANGE))


def _chapter(project: Any, n: str) -> Any:
    from src.ai import plan_changes
    return plan_changes.chapter_by_ref(project, n)


def route_host(host: Any, message: str) -> bool:
    project = getattr(host, "project", None)
    if project is None:
        return False
    t = (message or "").strip()
    store = ssf.store_for(project)
    w = host.word()
    for rx in (_WRONG, _CHANGE):
        m = rx.match(t)
        if m:
            ch = _chapter(project, m.group("n"))
            if ch is None:
                host.say(f"I could not find {w} {m.group('n')}.")
                return True
            ssf.correct(project, ch, m.group("words"), store)
            host.say(f"Kept your summary of {w} {m.group('n')}. A model will not change it; "
                     f"if the {w} changes I will say it may be out of date.")
            return True
    m = _AGAIN.match(t)
    if m:
        ch = _chapter(project, m.group("n"))
        if ch is None:
            host.say(f"I could not find {w} {m.group('n')}.")
            return True
        llm = host.llm("book")

        def work() -> Any:
            e = store.get(ch.id)
            if e is not None and e.by == ssf.WRITER:
                del store.entries[ch.id]                 # the writer asked: made afresh
            return ssf.summary(project, ch, llm, store, again=True)

        def done(e: Any) -> None:
            how = "the model's" if e is not None and e.by == ssf.MODEL else \
                "from its plan or scenes (no Book check model is set)"
            host.say(f"{w.capitalize()} {m.group('n')}, read again ({how}): "
                     f"{getattr(e, 'summary', '')}")
        host.background(work, done)
        return True
    m = _ONE.match(t)
    if m:
        ch = _chapter(project, m.group("n"))
        if ch is None:
            host.say(f"I could not find {w} {m.group('n')}.")
            return True
        e = store.get(ch.id)
        if e is None:
            s, _by = ssf.plain(project, ch)
            host.say(f"No summary of {w} {m.group('n')} is kept yet. From its "
                     f"{'plan' if _by == ssf.PLAN else 'scenes'}: {s}")
        else:
            host.say(f"{w.capitalize()} {m.group('n')}: {e.summary}"
                     + (" (The chapter has changed since.)" if e.stale(ch) else ""))
        return True
    if _SHOW.match(t):
        todo = ssf.missing(project, None, store)
        llm = host.llm("book")
        if todo and llm is not None:
            nums = [str(getattr(c, "number", "")) for c in todo]
            span = nums[0] if len(nums) == 1 else f"{nums[0]} to {nums[-1]}"

            def read() -> str:
                def work() -> int:
                    return ssf.read_all(project, todo, llm, store, progress=host.progress)

                def done(_n: Any) -> None:
                    host.say(ssf.shown(project, store))
                host.background(work, done)
                return f"Reading {len(todo)} {w}{'s' if len(todo) != 1 else ''}, one at a time."
            host.links(f"I have no summary of {w}{'s' if len(todo) != 1 else ''} {span} yet. "
                       f"Read them now ({len(todo)} request{'s' if len(todo) != 1 else ''} on "
                       "the Book check model), or go on without?",
                       [("Read them", read), ("Go on without", lambda: ssf.shown(project, store))])
            return True
        host.say(ssf.shown(project, store)
                 + (f"\n\n{store.unreadable}" if store.unreadable else ""))
        return True
    return False


def route(mw: Any, message: str, mode: str = "general") -> bool:
    """The call line in ``_handle_chat_message``. Never in Write mode."""
    if mode == "writer":
        return False
    from src.ui import beat_draft_ui                   # 6 Dec: a beat's answer is the beat's
    if beat_draft_ui.holds(mw, message):
        return False
    try:
        from src.ui import draft_chat
        return route_host(draft_chat.WindowHost(mw), message)
    except Exception as e:                                  # noqa: BLE001
        print(f"[story so far] {e}")
        return False

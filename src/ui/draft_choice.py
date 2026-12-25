"""A draft asked for when there is one already (A.61, 8 Dec).

The writer: "if the draft exists, it should ask whether the user wants to
create a new draft, redo the current draft, or perform revision work …
if redoing the draft, ask users if there are pieces to keep and follow
accordingly. if the user wants to revise, ask the user to highlight the
passage or provide sections to revise and then proceed with the revision"

When a draft of a chapter is asked for (typed, or **✍ Write a draft** on
Write's Draft ▾) and the chapter already holds text, the chat asks
first: **Revise it · Redo it · New draft · Write after it** (the last is
A.54's "write the beats after them", kept, rule 11). Typed answers work.

* **New draft** (the writer's answer, 8 Dec: "new draft, if one exists,
  creates a new draft. the user is asked if they want to wipe the existing
  draft or create a new one"): **Start a new draft · Wipe it**. A new
  draft leaves the one there as an earlier version (Draft ▾ ▸ Chapter ▸
  Earlier versions…) and the new one is written into a new draft, made the one in
  use; Wipe writes over the one there (``beat_draft.prepare``).
* **Redo it**: the draft in use written again from the plan (a copy of it
  saved among the drafts first), but first the pieces to keep: highlight one and
  say "keep this", or name it ("keep the opening", "keep the paragraph
  about the sails", "… in beat 3"); **Keep nothing** or **That's all**.
  Each kept piece goes into the new draft word for word, in the beat it
  came from (``beat_draft.place_keeps`` and ``put_keeps``).
* **Revise it**: the chat says how to name the passage (highlight it, or
  "revise the paragraph about …"), and the next passage named is revised
  (A.44's **Revise**, with no "which work?" question); "revise the
  chapter" is A.34's revision from the critique.
* **Write after it**: the beats go after the text there.

The choice waits in its chat (``holds``: the routes before the drafting
chat let its answers pass). Nothing is written to the project until the
writing starts.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional, Tuple

from src.ai.beat_draft import KEEP_HEAD  # noqa: F401  (the tests read it here)

BUTTON = "✍ Write a draft…"
BUTTON_SHORT = "✍ Draft"
LINKS_CHOICE = ("Revise it", "Redo it", "New draft", "Write after it")
LINKS_KEEP = ("Keep nothing", "That's all")
LINKS_NEW = ("Start a new draft", "Wipe it")
LINK_DONE = "That's all"
NOT_NOW = "Not now"

_REVISE = re.compile(r"(?i)^\s*(?:please\s+)?(?:revise|edit|work\s+on|improve)(?:\s+(?:it|this|"
                     r"the\s+draft|that))?\s*[.!]?\s*$")
_REDO = re.compile(r"(?i)^\s*(?:please\s+)?(?:redo|rewrite|re-?draft|re-?write|do\s+it\s+again)"
                   r"(?:\s+(?:it|this|the\s+draft|that))?\s*[.!]?\s*$")
_NEW = re.compile(r"(?i)^\s*(?:please\s+)?(?:(?:a\s+)?(?:new|fresh|clean)\s+(?:draft|one)|"
                  r"start\s+(?:fresh|over|again|anew)|from\s+scratch|write\s+a\s+new\s+one)"
                  r"\s*[.!]?\s*$")
_AFTER = re.compile(r"(?i)^\s*(?:please\s+)?(?:write\s+after\s+it|after\s+it|carry\s+on(?:\s+from"
                    r"\s+it)?|continue(?:\s+(?:it|from\s+it))?|go\s+on\s+from\s+it|add\s+to\s+it|"
                    r"keep\s+going)\s*[.!]?\s*$")
_WIPE = re.compile(r"(?i)^\s*(?:please\s+)?(?:wipe(?:\s+it(?:\s+out)?)?|write\s+over\s+it|"
                   r"overwrite(?:\s+it)?|replace\s+it|delete\s+it)\s*[.!]?\s*$")
_ANOTHER = re.compile(r"(?i)^\s*(?:please\s+)?(?:(?:start\s+)?a\s+new\s+(?:draft|one)|new\s+(?:draft|one)|"
                      r"keep\s+(?:it|both|the\s+old\s+one)|another\s+(?:draft|one)|start\s+a\s+new"
                      r"\s+one)\s*[.!]?\s*$")
_NOT_NOW = re.compile(r"(?i)^\s*(?:not\s+now|no(?:\s+thanks)?|cancel|never\s*mind|stop|leave\s+it)"
                      r"\s*[.!]?\s*$")
_NOTHING = re.compile(r"(?i)^\s*(?:keep\s+)?(?:nothing|none|no(?:thing)?\s+to\s+keep|no)\s*[.!]?\s*$")
_DONE = re.compile(r"(?i)^\s*(?:that'?s\s+(?:all|it|everything)|that\s+is\s+all|done|go(?:\s+ahead)?|"
                   r"write\s+it|ok(?:ay)?|nothing\s+else|no\s+more)\s*[.!]?\s*$")
_THIS = re.compile(r"(?i)^\s*(?:(?:and\s+|also\s+)?keep\s+)?(?:this|that|it|the\s+highlighted"
                   r"(?:\s+\w+)?|the\s+selection|what\s+i(?:'ve|\s+have)?\s+highlighted)"
                   r"(?:\s+(?:one|part|bit|passage|paragraph))?\s*(?:in\s+beat\s+\d+)?\s*[.!]?\s*$")
_IN_BEAT = re.compile(r"(?i)\s*,?\s*\b(?:in|into|for)\s+beat\s+(\d{1,3})\b")


def _s(x: Any) -> str:
    return " ".join(str(x if x is not None else "").split()).strip()


def _choices(owner: Any) -> Dict[str, "Choice"]:
    if not hasattr(owner, "_draft_choices"):
        owner._draft_choices = {}
    return owner._draft_choices


def _revising(owner: Any) -> Dict[str, bool]:
    if not hasattr(owner, "_draft_revising"):
        owner._draft_revising = {}
    return owner._draft_revising


def _label(host: Any, chapter: Any) -> str:
    return f"{host.word()} {getattr(chapter, 'number', '')}".strip()


def draft_text(host: Any, chapter: Any) -> str:
    """The chapter's text as the writer sees it (the open editor's when it
    is open here, else the saved text)."""
    state = _editor_state(host, chapter)
    if state is not None:
        return state[0]
    from src.ai.draft_brief import _text_of
    return _text_of(getattr(host, "project", None), chapter) or ""


def _editor_state(host: Any, chapter: Any) -> Optional[Tuple[str, Any, int]]:
    """(text, selection, cursor) of the open editor when it shows
    ``chapter``; None otherwise."""
    if getattr(host, "open_chapter", None) is not chapter:
        return None
    fn = getattr(host, "editor_state", None)
    if fn is None:
        return None
    try:
        return fn()
    except Exception as e:                                  # noqa: BLE001
        print(f"[draft choice] editor: {e}")
        return None


class Choice:
    """The draft there, and what the writer wants done with it."""

    def __init__(self, owner: Any, host: Any, chapter: Any,
                 proceed: Callable[[str, List[tuple], str], Any]):
        self.owner, self.host, self.chapter, self.proceed = owner, host, chapter, proceed
        self.project = host.project
        self.state = "choose"
        self.keeps: List[tuple] = []           # (text, where it stood, beat index or None)
        self.old = draft_text(host, chapter)

    # ── The question ───────────────────────────────────────────────

    def ask(self) -> None:
        words = len(self.old.split())
        label = _label(self.host, self.chapter)
        lead = (f"{label.capitalize()} already has a draft ({words:,} words). What would you "
                "like to do?\n"
                "• Revise it: work on the passages you choose.\n"
                "• Redo it: write it again from the plan, keeping the pieces you choose.\n"
                "• New draft: write a fresh one from the plan.\n"
                "• Write after it: go on from where it stops.\n"
                "What was there before is under Draft ▾ ▸ "
                f"{self.host.word().capitalize()} ▸ Earlier versions.")
        self.state = "choose"
        self.host.links(lead, [(LINKS_CHOICE[0], lambda: self.pick("revise")),
                               (LINKS_CHOICE[1], lambda: self.pick("redo")),
                               (LINKS_CHOICE[2], lambda: self.pick("new")),
                               (LINKS_CHOICE[3], lambda: self.pick("after"))])

    def pick(self, what: str) -> str:
        if _choices(self.owner).get(self.host.chat_id) is not self or self.state != "choose":
            return ""
        if what == "revise":
            self._drop()
            return self._revise()
        if what == "redo":
            return self._ask_keeps()
        if what == "new":
            return self._ask_new()
        self._drop()
        self.proceed("after", [], self.old)
        return ""

    # ── New draft: a new one beside it, or wiped ───────────────────

    def _ask_new(self) -> str:
        self.state = "new"
        word = self.host.word()
        self.host.links(
            "Keep the draft there as an earlier version and start a new one (Draft ▾ ▸ "
            f"{word.capitalize()} ▸ Earlier versions… has both), or wipe it and write the new "
            "draft over it?",
            [(LINKS_NEW[0], lambda: self._new("new")), (LINKS_NEW[1], lambda: self._new("wipe"))])
        return ""

    def _new(self, how: str) -> str:
        if self.state != "new":
            return ""
        self._drop()
        self.proceed(how, [], self.old)
        return ""

    def _drop(self) -> None:
        if _choices(self.owner).get(self.host.chat_id) is self:
            _choices(self.owner).pop(self.host.chat_id, None)
        self.state = "gone"

    # ── Revise ─────────────────────────────────────────────────────

    def _revise(self) -> str:
        _revising(self.owner)[self.host.chat_id] = True
        word = self.host.word()
        label = _label(self.host, self.chapter)
        if getattr(self.host, "open_chapter", None) is not self.chapter:
            self.host.say(f"Open {label} in Write first. Then highlight the passage you want to "
                          "work on and tell me what to change, or name it: “revise the "
                          "paragraph about …”.")
            return ""
        self.host.say("Highlight the passage you want to work on and tell me what to change "
                      "(“make this tenser”), or name it: “revise the paragraph about the "
                      "hatch”, “revise the opening”, “revise the last scene”. To revise the "
                      f"whole {word} from its critique, say “revise the {word}”. The draft "
                      "stays as it is until you accept a change.")
        return ""

    # ── Redo: the pieces to keep ───────────────────────────────────

    def _ask_keeps(self) -> str:
        self.state = "keep"
        self.host.links(
            "Are there pieces to keep from the draft there, word for word? (A copy of the "
            "whole draft is saved among the earlier versions first.) Highlight one in the "
            f"{self.host.word()} and say “keep this”, or name it (“keep the opening”, “keep the "
            "paragraph about the storm”; add “in beat 3” to say where it goes). Each piece goes "
            "into the new draft word for word.",
            [(LINKS_KEEP[0], self._keep_nothing), (LINKS_KEEP[1], self._keep_done)])
        return ""

    def _keep_nothing(self) -> str:
        if self.state != "keep":
            return ""
        self.keeps = []
        return self._keep_done()

    def _keep_done(self) -> str:
        if self.state != "keep":
            return ""
        keeps = list(self.keeps)
        self._drop()
        self.proceed("redo", keeps, self.old)
        return ""

    def keep(self, message: str) -> None:
        beat = None
        m = _IN_BEAT.search(message or "")
        if m:
            beat = int(m.group(1)) - 1
        words = _IN_BEAT.sub("", message or "").strip()
        state = _editor_state(self.host, self.chapter)
        text, sel = (state[0], state[1]) if state is not None else (self.old, None)
        got: Optional[Tuple[str, int, str]] = None
        if sel is not None and _THIS.match(message or ""):
            a, b = sel
            got = (text[a:b], a, "the highlighted passage")
        else:
            from src.ai import passage_ref as pr
            ask = re.sub(r"(?i)^\s*(?:and\s+|also\s+)?keep\s+", "", words) or words
            try:
                ref = pr.resolve(ask, self.old, project=self.project, chapter=self.chapter)
            except Exception as e:                          # noqa: BLE001
                print(f"[draft choice] keep: {e}")
                ref = None
            if ref is not None and ref.found and ref.sure and (ref.text or "").strip():
                got = (ref.text, ref.start, ref.label)
        if got is None or not got[0].strip():
            self.host.say("I could not tell which piece you mean. Highlight it in the "
                          f"{self.host.word()} and say “keep this”, or say “that's all”.")
            return
        piece, start, label = got[0].strip(), got[1], got[2]
        if any(k[0] == piece for k in self.keeps):
            self.host.say("That piece is kept already.")
            return
        self.keeps.append((piece, start, beat))
        n = len(piece.split())
        first = " ".join(piece.split()[:8])
        where = f", in beat {beat + 1}" if beat is not None else ""
        self.host.links(f"Keeping {label}, “{first}…” ({n:,} words{where}). Anything else? "
                        "Highlight it and say “keep this”, or name it.",
                        [(LINK_DONE, self._keep_done)])

    # ── Typed ──────────────────────────────────────────────────────

    def takes(self, text: str) -> bool:
        if self.state == "keep":
            return True
        if self.state == "new":
            return any(rx.match(text or "") for rx in (_WIPE, _ANOTHER, _NOT_NOW))
        if self.state != "choose":
            return False
        return any(rx.match(text or "") for rx in (_REVISE, _REDO, _NEW, _AFTER, _NOT_NOW))

    def on_message(self, text: str) -> bool:
        text = text or ""
        if self.state == "choose":
            for rx, what in ((_REVISE, "revise"), (_REDO, "redo"), (_NEW, "new"),
                             (_AFTER, "after")):
                if rx.match(text):
                    self.pick(what)
                    return True
            if _NOT_NOW.match(text):
                self._drop()
                self.host.say("Not now, then. The draft is as it was.")
                return True
            return False
        if self.state == "new":
            if _WIPE.match(text):
                self._new("wipe")
            elif _ANOTHER.match(text):
                self._new("new")
            elif _NOT_NOW.match(text):
                self._drop()
                self.host.say("Not now, then. The draft is as it was.")
            else:
                return False
            return True
        if self.state == "keep":
            if _NOT_NOW.match(text) and not _NOTHING.match(text):
                self._drop()
                self.host.say("Not now, then. The draft is as it was.")
            elif _NOTHING.match(text) and not self.keeps:
                self._keep_nothing()
            elif _DONE.match(text) or _NOTHING.match(text):
                self._keep_done()
            else:
                self.keep(text)
            return True
        return False


# ── Entry points ─────────────────────────────────────────────────────────

def has_draft(chapter: Any) -> bool:
    return bool((getattr(chapter, "content", "") or "").strip())


def offer(owner: Any, host: Any, chapter: Any, choice: Optional[str],
          proceed: Callable[[str, List[tuple], str], Any]) -> bool:
    """A draft asked for: False when the chapter is empty (nothing to ask);
    else the question (or, with ``choice`` given in the request, "redo" or
    "new", that one at once)."""
    if not has_draft(chapter):
        return False
    c = Choice(owner, host, chapter, proceed)
    _choices(owner)[host.chat_id] = c
    _revising(owner).pop(host.chat_id, None)
    if choice in ("redo", "new"):
        c.pick(choice)
    else:
        c.ask()
    return True


def route_open(owner: Any, host: Any, message: str) -> bool:
    """A typed answer to the choice waiting in this chat."""
    c = _choices(owner).get(host.chat_id)
    if c is None or c.project is not host.project or not c.takes(message):
        return False
    return c.on_message(message)


def holds(mw: Any, message: str) -> bool:
    """The routes before the drafting chat let an answer to the choice
    pass (as ``beat_draft_ui.holds``)."""
    try:
        choices = getattr(mw, "_draft_choices", None) or {}
        if not choices:
            return False
        chats = getattr(mw, "_chats", None)
        c = choices.get(getattr(chats, "active_id", "") or "")
        return c is not None and c.project is getattr(mw, "current_project", None) \
            and c.takes(message)
    except Exception as e:                                  # noqa: BLE001
        print(f"[draft choice] holds: {e}")
        return False


def revising(owner: Any, chat_id: str) -> bool:
    """**Revise it** was chosen in this chat and no passage revised since."""
    return bool(_revising(owner).get(chat_id or ""))


def take_revising(owner: Any, chat_id: str) -> bool:
    """Read once: the passage named next is revised without "which work?"."""
    return bool(_revising(owner).pop(chat_id or "", None))


def active_chat(mw: Any) -> str:
    try:
        from src.ui import chat_sessions_ui
        return chat_sessions_ui.chats(mw).active_id or ""
    except Exception:                                       # noqa: BLE001
        return getattr(getattr(mw, "_chats", None), "active_id", "") or ""

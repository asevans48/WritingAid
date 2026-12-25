"""Several chats per project, kept beside it, and kept inside the model's
context (asked for 3 Dec).

The writer: "allow new chats to be created and old chats to be deleted on
demand … note the size of the context in the chat window in small green
text, as <context size> / <total context size> … have a button for
compaction as well. Ensure we compact and create new chats as required to
avoid overrunning the context windows." They chose (3 Dec) to keep the
chats **beside the project**: one file, ``<project>.chats.json``, in the
project's folder. The project file is not touched (rule 11), and the chats
file is written only once a chat has a message in it.

* :class:`Chat`: one conversation: what the model is sent (``turns``),
  what the screen showed (``shown``: sender and words, never the links,
  which belong to the session that made them), and the last figures.
* :class:`Chats`: the project's chats, the active one, reading and saving.
  A file that cannot be read is never written over (rule 15): its chats
  are left as they are and this session's are not saved.
* :func:`usage_words`: "12,345 / 200,000" (a ratio, never a percentage).
* :func:`compact`: the earlier turns summarised into one, the last few kept
  word for word; with no model the earliest are left out instead.
* :func:`after_reply`: what to do when a reply lands: nothing, compact, or
  continue in a new chat that starts from the summary.

No Qt here.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

VERSION = 1
SUFFIX = ".chats.json"
SUMMARY_MARK = "[Conversation summary"          # as the chat's own compaction writes it
#: Compact when a request takes this share of the model's context.
COMPACT_AT = 0.75
#: 6 Dec (the writer): near the limit, a pop-up offers Compact now first.
ASK_AT = 0.6
#: After compacting, a chat whose turns still take this share continues in a new one.
NEW_CHAT_AT = 0.35
#: A chat compacted this many times continues in a new one.
MAX_COMPACTIONS = 3
#: Shown for a chat with no title (LF.8: "New chat" reads as a button). Never its stored title.
UNTITLED = "Untitled chat"
KEEP_RECENT = 4                                 # messages kept word for word (two turns)


def _now() -> str:
    return time.strftime("%Y-%m-%d %H:%M")


@dataclass
class Chat:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    title: str = ""
    created: str = field(default_factory=_now)
    updated: str = field(default_factory=_now)
    turns: List[Dict[str, Any]] = field(default_factory=list)
    shown: List[Dict[str, str]] = field(default_factory=list)
    used: int = 0                   # tokens the chat takes now (its last request and reply)
    room: int = 0                   # the model's whole context at that request
    compactions: int = 0
    continued_from: str = ""

    @property
    def empty(self) -> bool:
        return not self.turns and not self.shown

    def label(self) -> str:
        return self.title or UNTITLED

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "Chat":
        known = {k: d[k] for k in Chat.__dataclass_fields__ if k in d}
        return Chat(**known)


def title_from(message: str, limit: int = 40) -> str:
    """A chat's name from its first message: its opening words."""
    words = " ".join((message or "").split())
    if len(words) <= limit:
        return words
    cut = words[:limit].rsplit(" ", 1)[0]
    return (cut or words[:limit]) + "…"


def path_for(project_path: str) -> Optional[Path]:
    """``<project>.chats.json`` beside the project file (None with no file yet)."""
    if not project_path:
        return None
    p = Path(project_path)
    stem = p.name.split(".")[0] or "project"
    return p.parent / f"{stem}{SUFFIX}"


class Chats:
    """The open project's chats."""

    def __init__(self, project_path: str = ""):
        self.path = path_for(project_path)
        self.chats: List[Chat] = []
        self.active_id = ""
        self.unreadable = ""        # the reason, when the file could not be read
        self.load()
        if not self.chats:
            self.new()

    # ── Reading and saving ──────────────────────────────────────────

    def load(self) -> None:
        self.chats, self.unreadable = [], ""
        if self.path is None or not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            chats = [Chat.from_dict(c) for c in data.get("chats", [])]
        except Exception as e:                       # rule 15: unreadable is not empty
            self.unreadable = f"{type(e).__name__}: {e}"
            return
        self.chats = chats
        ids = {c.id for c in chats}
        self.active_id = data.get("active") if data.get("active") in ids else (
            chats[0].id if chats else "")

    def save(self) -> bool:
        """Write the chats that have something in them (atomic). Never
        writes over a file that could not be read, nor with no project file."""
        if self.path is None or self.unreadable:
            return False
        kept = [c for c in self.chats if not c.empty]
        if not kept and not self.path.exists():
            return False                             # nothing to keep: no file
        data = {"version": VERSION, "active": self.active_id,
                "chats": [asdict(c) for c in kept]}
        fd, tmp = tempfile.mkstemp(dir=str(self.path.parent), suffix=".chats.tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        except Exception:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        return True

    def moved_to(self, project_path: str) -> None:
        """The project was saved under a (new) name: its chats go with it."""
        new = path_for(project_path)
        if new != self.path:
            self.path, self.unreadable = new, ""
            if new is not None and new.exists():
                self.unreadable = "a chats file is already there"   # never write over it

    # ── The list ────────────────────────────────────────────────────

    @property
    def active(self) -> Chat:
        for c in self.chats:
            if c.id == self.active_id:
                return c
        if not self.chats:
            return self.new()
        self.active_id = self.chats[0].id
        return self.chats[0]

    def get(self, chat_id: str) -> Optional[Chat]:
        return next((c for c in self.chats if c.id == chat_id), None)

    def ordered(self) -> List[Chat]:
        """Newest first."""
        return sorted(self.chats, key=lambda c: (c.updated, c.created), reverse=True)

    def new(self, title: str = "", turns: Optional[List[Dict[str, Any]]] = None,
            continued_from: str = "") -> Chat:
        """A new chat, made the active one. An empty chat already open is
        reused rather than a second empty one made."""
        cur = self.get(self.active_id)
        if cur is not None and cur.empty and not turns:
            return cur
        c = Chat(title=title, turns=list(turns or []), continued_from=continued_from)
        self.chats.append(c)
        self.active_id = c.id
        return c

    def delete(self, chat_id: str) -> Chat:
        """Remove a chat; returns the chat now active (a new empty one when
        none is left)."""
        self.chats = [c for c in self.chats if c.id != chat_id]
        if self.active_id == chat_id or not self.get(self.active_id):
            rest = self.ordered()
            if rest:
                self.active_id = rest[0].id
            else:
                self.active_id = ""
                return self.new()
        return self.active

    def touch(self, chat: Chat, first_message: str = "") -> None:
        chat.updated = _now()
        if not chat.title and first_message:
            chat.title = title_from(first_message)


# ── The figure ──────────────────────────────────────────────────────────

def usage_words(used: int, room: int) -> str:
    """'12,345 / 200,000': the chat's context over the model's, as a ratio."""
    return f"{max(0, int(used)):,} / {int(room):,}" if room else f"{max(0, int(used)):,} / ?"


def measure(llm: Any, prompt: str, system: Optional[str],
            history: Optional[List[Dict[str, Any]]]) -> Tuple[int, int]:
    """(tokens of this request, the model's whole context). Never raises."""
    try:
        from src.ai import context_budget as cb
        return (cb.count_messages(llm, prompt, system, history),
                int(cb.context_of(llm)[0] or 0))
    except Exception:
        return 0, 0


def tokens_of(turns: List[Dict[str, Any]]) -> int:
    from src.ai import context_budget as cb
    return sum(cb.estimate(str(t.get("content") or "")) + cb.PER_MESSAGE for t in turns or [])


# ── Compacting ──────────────────────────────────────────────────────────

#: The summariser's instructions (S.20: moved here word for word from
#: ``chat_sessions_ui._summariser`` and registered in the prompt bank).
SUMMARY_SYSTEM = "You summarise conversations. Be concise and specific. Use names and details."
SUMMARY_JOB = "chat.compact"
from src.ai import prompt_standard as _ps                     # noqa: E402
_ps.register(SUMMARY_JOB, SUMMARY_SYSTEM)


def summary_system(llm: Any = None) -> str:
    """The summariser's system prompt: as before while S.20's switches are
    off; else from the bank with the house rules ("lines": the summary is kept
    as the chat's own message) once."""
    from src.ai import world_kind
    return world_kind.system(SUMMARY_JOB, SUMMARY_SYSTEM, llm, None, world_kind.LINES)


def _summary_prompt(turns: List[Dict[str, Any]]) -> str:
    lines = []
    for t in turns:
        role, text = t.get("role", ""), str(t.get("content") or "")
        if role == "system" and text.startswith(SUMMARY_MARK):
            lines.append(f"PRIOR SUMMARY: {text}")
        elif role in ("user", "assistant"):
            lines.append(f"{'Writer' if role == 'user' else 'Assistant'}: {text[:1500]}")
    return ("Summarise this conversation between a writer and their writing assistant, "
            "for the assistant to carry on from. Keep: decisions made, what was added or "
            "changed in the project, names and details agreed, questions still open, and "
            "what the writer asked for last. Plain sentences, at most 250 words.\n\n"
            + "\n".join(lines)[:24000])


def compact(turns: List[Dict[str, Any]], summarise: Optional[Callable[[str], str]],
            keep_recent: int = KEEP_RECENT) -> Tuple[List[Dict[str, Any]], int, str]:
    """(the turns compacted, how many messages were folded, how).

    The earlier messages become one summary message (``summarise`` is the
    model; a prior summary is carried into the new one); the last
    ``keep_recent`` stay word for word. With no model, or a model that gives
    nothing, the earlier messages are left out instead. Nothing to fold:
    the turns come back as they were."""
    turns = list(turns or [])
    if len(turns) <= keep_recent:
        return turns, 0, ""
    cut = len(turns) - keep_recent
    old, recent = turns[:cut], turns[cut:]
    real = [t for t in old if not str(t.get("content") or "").startswith(SUMMARY_MARK)]
    if not real:
        return turns, 0, ""
    summary = ""
    if summarise is not None:
        try:
            summary = (summarise(_summary_prompt(old)) or "").strip()
        except Exception:
            summary = ""
        if summary.startswith("Error"):
            summary = ""
    if summary:
        return ([{"role": "system", "content": f"{SUMMARY_MARK} of earlier messages]\n{summary}"}]
                + recent), len(real), "summarised"
    prior = [t for t in old if str(t.get("content") or "").startswith(SUMMARY_MARK)]
    return prior[-1:] + recent, len(real), "left out"


def nearly_full(used: int, room: int) -> bool:
    """Near the model's limit: when the chat says so and compacts itself."""
    return bool(room) and used >= COMPACT_AT * room


def after_reply(chat: Chat) -> str:
    """What the chat needs now: "" (nothing), "compact", or "new" (continue
    in a new chat that starts from the summary)."""
    if not nearly_full(chat.used, chat.room):
        return ""
    if chat.compactions >= MAX_COMPACTIONS:
        return "new"
    return "compact"


def wants_asking(chat: Chat) -> bool:
    """Between :data:`ASK_AT` and :data:`COMPACT_AT` of the model's
    context: the pop-up offers to compact now (asked once per compaction;
    the caller remembers, nothing is saved)."""
    return bool(chat.room) and ASK_AT * chat.room <= chat.used < COMPACT_AT * chat.room


def too_big_after(chat: Chat) -> bool:
    """After compacting: do its turns alone still take too much room?"""
    return bool(chat.room) and tokens_of(chat.turns) >= NEW_CHAT_AT * chat.room


def summary_of(turns: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The summary message to start a continuing chat with ([] if none)."""
    return [t for t in turns if str(t.get("content") or "").startswith(SUMMARY_MARK)][-1:]

"""The conversation about one beat before it is written (A.57, 7 Dec).

Each step is one request to the Plot model with the beat, the chapter's
beats, the chapter's last words and the whole conversation so far; it
answers with JSON:

* ``change`` / ``title`` / ``description``: what the writer's last reply
  does to the beat (A.56's kinds: none, minor, major, delete);
* ``settled``: what the writer has decided for this beat, as short notes
  (given to the beat's request when it is written);
* ``ready`` and ``question``: the next question, one at a time, critical
  where it helps (``talk.STANCE``), or ready to write.

Code ends the talk (``talk.MOST`` by tier). A reply that cannot be read
is None: the chat falls back to A.55's questions. No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

from src.ai import beat_reshape as br, talk


@dataclass
class Step:
    question: str = ""
    ready: bool = False
    settled: str = ""
    reading: Optional[br.Reshape] = None      # what the writer's last reply does to the beat


def _s(x: Any) -> str:
    return " ".join(str(x if x is not None else "").split()).strip()


def prompt_for(beat: Dict[str, Any], k: int, n: int, context: str,
               turns: Sequence[talk.Turn], *, most: int) -> str:
    last_is_writer = bool(turns) and turns[-1].who == "writer"
    parts = [talk.STANCE]
    if context.strip():
        parts.append(context.strip())
    parts.append(f"THE BEAT TO WRITE ({k + 1} of {n}): {_s(beat.get('text'))}\n"
                 f"THE PLAN FOR IT:\n{(beat.get('description') or '').strip()}")
    if k == n - 1:
        parts.append("(This is the chapter's last beat: how the chapter ends belongs to it.)")
    parts.append("THE CONVERSATION SO FAR:\n" + talk.render(turns))
    parts.append(
        f"You have asked {talk.asked(turns)} of at most {most} questions about this beat. "
        "Ask one question at a time, or say you are ready when you know enough to write it "
        "well (or the writer wants it written). You never write the prose here; never write "
        "the prose in your reply.\n"
        + ("About the writer's last reply only: does it say that WHAT HAPPENS should be "
           "different from the plan? Motives, feelings, what a character wants or hides, "
           "details, tone and how to write it are not changes: they go in settled, and "
           "change is none. minor: one fact of what happens changes (who is there, where, "
           "what is said, how it ends): give the plan's description with only that made, "
           "everything else word for word. major: the writer makes it a different event: a "
           "new short title (at most eight words) and description. delete: the writer wants "
           "the beat gone. A change from an earlier reply is not repeated. When unsure, none.\n"
           if last_is_writer else "There is no reply from the writer yet: change is none.\n")
        + 'Return JSON only: {"change": "none|minor|major|delete", "title": "", '
          '"description": "", "settled": "what the writer has decided for this beat, short '
          'notes", "ready": false, "question": "your next question, or empty when ready"}')
    return "\n\n".join(parts)


def step(llm: Any, beat: Dict[str, Any], k: int, n: int, context: str,
         turns: Sequence[talk.Turn], *, most: int, private: Sequence[str] = ()) -> Optional[Step]:
    """The next step of the talk, or None (no model, or a reply that is not
    a step)."""
    prompt = prompt_for(beat, k, n, context, turns, most=most)
    data = talk.ask_json(llm, prompt, "You are the writer's editor, talking about one beat "
                         "of their chapter before it is written.", private=private)
    if data is None or not ("ready" in data or "question" in data):
        return None
    q = talk.question_of(data)
    ready = bool(data.get("ready")) or not q or talk.asked(turns) >= most
    out = Step(question="" if ready else q, ready=ready, settled=_s(data.get("settled")))
    if turns and turns[-1].who == "writer" and not only_write(turns[-1].text):
        out.reading = _reading(data, beat, k, turns[-1].text)
    return out


_ONLY_WRITE = re.compile(r"(?i)\b(?:write\s+it|go\s+ahead|that'?s\s+(?:all|enough)|enough\s+"
                         r"(?:questions|talk)|let'?s\s+(?:write|go)|ready)\b")


def only_write(text: str) -> bool:
    """A short reply that only says to write ("That's enough, write it."):
    never read as a change (measured 7 Dec: a model repeated the last one)."""
    return len((text or "").split()) <= 7 and bool(_ONLY_WRITE.search(text or ""))


def _reading(data: Dict[str, Any], beat: Dict[str, Any], k: int, reply: str) -> Optional[br.Reshape]:
    kind = _s(data.get("change")).lower()
    if kind not in ("minor", "major", "delete"):
        return None
    if kind == "delete":
        return br.Reshape("delete", k, guidance=reply, by_model=True)
    desc = str(data.get("description") or "").strip()
    if not desc:
        return None
    if kind == "major":
        title = " ".join((_s(data.get("title")) or br.title_from(desc)).split()[:10])
    else:
        title = _s(beat.get("text"))
        desc = br.minor_description(beat.get("description") or "", reply, desc, title)
    return br.Reshape(kind, k, title=title, description=desc, guidance=reply, by_model=True)


def guidance(settled: str, turns: Sequence[talk.Turn]) -> str:
    """What the beat's request is given: what was settled, then the
    writer's own words (which outrank it)."""
    lines: List[str] = []
    if settled.strip():
        lines.append("Settled in the talk: " + settled.strip())
    words = talk.writer_words(turns)
    if words:
        lines.append("The writer's own words: " + " / ".join(words))
    return "\n".join(lines)

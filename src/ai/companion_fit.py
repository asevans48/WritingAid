"""The companion's reader pass and its judge, fitted to the model (piece X.11,
item 8; the X.10 sweep's last critique entry).

* **The reader pass** (``companion.reader_pass``): before X.11 the chapter
  was cut to its first and last 7,000 (compact) or 20,000 characters,
  whatever the model's room, and the reading did not say so; a 4,096-token
  model was refused. Now the chapter is the words asked about, **whole**
  when the room allows, else its opening and close; the story notes shrink
  first; the reply is planned first (700 tokens as before when the model
  can give them); the reading's last line says what was read, and when the
  reply was cut. The app's own Reader's eye goes through
  ``reader_eye.read_chapter`` (fitted in X.10); this older path is kept
  (rule 11) and fitted the same way.
* **The judge** (``companion.judge_notes``): its reply is planned (240
  tokens as before when the model can give them).

The prompts' words are unchanged (X.13). ``OLD_WAY`` sends each as before
(rule X2). No Qt here.
"""

from __future__ import annotations

from typing import Any, Tuple

from src.ai import check_room
from src.ai import context_budget as cb
from src.ai import request_budget as rb

#: X2: the requests before X.11, for comparison.
OLD_WAY = False

#: The reading: five sections of one to four short items each.
READER_REPLY = rb.Reply(words=300, format=40)
READER_WANT = 700
#: The judge: one short line a note at most.
JUDGE_REPLY = rb.Reply(words=90, format=20)
JUDGE_WANT = 240


def old_body(text: str, compact: bool) -> str:
    """The chapter as the reader pass cut it before X.11."""
    limit = 14000 if compact else 40000
    return text if len(text) <= limit else text[:limit // 2] + "\n[…]\n" + text[-limit // 2:]


def reader_request(llm: Any, text: str, title: str, memory: str, compact: bool,
                   system: str) -> Tuple[str, int, str]:
    """(the prompt, the reply to ask for, what was read) for the reader pass.
    Never raises."""
    from src.ai.companion import reader_prompt
    old = reader_prompt(old_body(text, compact), title, memory)
    if OLD_WAY:
        return old, READER_WANT, ""
    try:
        whole = reader_prompt(text, title, memory)
        body = (text or "").strip()
        spans = []
        if memory:
            spans.append(check_room.Span(memory, cb.KNOWN, keep="start",
                                         label="the story notes"))
        spans.append(check_room.Span(body, cb.WORDS, label="the chapter"))
        shaped = check_room.fit_prompt(llm, "critique", READER_REPLY, whole, spans,
                                       system=system, want=READER_WANT)
        return shaped.prompt, shaped.max_tokens, shaped.read
    except Exception as e:                                  # noqa: BLE001
        print(f"[companion fit] reader: {e}")
        return old, READER_WANT, ""


def reader_line(llm: Any, read: str, asked: Any, prompt: str, system: str) -> str:
    """The sentence after a reading: what was read, and a cut reply."""
    bits = [check_room.read_line(read), getattr(asked, "line", "") or ""]
    if not bits[1] and asked is not None:
        bits[1] = check_room.reply_line(llm, rb.need(llm, READER_REPLY), prompt, system)
    return " ".join(b for b in bits if b)


def judge_reply(llm: Any) -> int:
    """The judge's reply: 240 tokens as before when the model can give them."""
    if OLD_WAY:
        return JUDGE_WANT
    try:
        budget = rb.plan(llm, "critique", JUDGE_REPLY)
        cap = rb.output_limit(llm)
        return max(budget.reply_tokens, min(JUDGE_WANT, cap) if cap else JUDGE_WANT)
    except Exception:
        return JUDGE_WANT


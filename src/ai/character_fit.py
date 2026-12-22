"""The character tasks fitted to the model (piece X.11, item 8).

The writer, 11 Dec: the context must leave "enough room for input and
output tokes in the models the user configures for a task."

* **The personality snapshot** (``personality_assessor.assess_personality``,
  the Characters tab's *Assess personality*): before X.11 it sent a
  4,000-character sample of the chapter (its opening, middle and end)
  whatever the model's room, and said nothing about the rest. Now the
  chapter is the words asked about, **whole** when the room allows, else
  its opening and close, and the snapshot's assessment ends with a line
  saying what was read. The reply is planned first (1,500 tokens as
  before when the model can give them).
* **The character profile and a field written from the evidence**
  (``field_synthesizer``: Strengthen, Analyze and enrich): the reply is
  planned (the old figure kept when the model can give it), and the
  evidence and the reference shorten, each keeping its opening, when the
  model's room is short (:func:`small_request`).

The prompts' words are unchanged (X.13). ``OLD_WAY`` sends each as before
(rule X2). No Qt here.
"""

from __future__ import annotations

from typing import Any, List, Sequence, Tuple

from src.ai import check_room
from src.ai import context_budget as cb
from src.ai import request_budget as rb
from src.ai import request_fit

#: X2: the requests before X.11, for comparison.
OLD_WAY = False

#: The snapshot's answer: four short lines and a 2-3 paragraph assessment.
SNAPSHOT_REPLY = rb.Reply(words=350, format=40)
SNAPSHOT_WANT = 1500
#: The profile's answer: three 2-3 sentence fields and four short lists.
PROFILE_REPLY = rb.Reply(words=200, format=30)
#: A field written from the evidence (Strengthen, Analyze and enrich): 2-4
#: sentences.
FIELD_REPLY = rb.Reply(words=80)


def snapshot_request(llm: Any, system: str, lead: List[str], chapter_head: str,
                     chapter_text: str, old_prompt: str, tail: str = "") -> Tuple[str, int, str]:
    """(the prompt, the reply to ask for, the sentence saying what was read)
    for the personality snapshot. ``lead`` are the prompt's blocks before
    the chapter (the task line, the known card, the earlier snapshots);
    ``chapter_head`` the chapter's heading line. ``old_prompt`` is the
    prompt before X.11 (sent when ``OLD_WAY``). ``tail``: the format, after
    the chapter, never cut (S.18; "" as before). Never raises."""
    if OLD_WAY:
        return old_prompt, SNAPSHOT_WANT, ""
    try:
        parts = [cb.Part("task", lead[0], cb.NEVER)] if lead else []
        for i, block in enumerate(lead[1:]):
            head = block.split("\n", 1)[0] + "\n" if "\n" in block else ""
            parts.append(cb.Part(f"known {i}", block, cb.KNOWN,
                                 head.strip().rstrip(":").lower() or "what is known",
                                 head=head, keep="start"))
        head = f"{chapter_head}\n\n"
        parts.append(cb.Part("chapter", head + (chapter_text or ""), cb.WORDS, "the chapter",
                             head=head))
        if tail:
            parts.append(cb.Part("format", tail, cb.NEVER))
        shaped = request_fit.shape(llm, "characters", SNAPSHOT_REPLY, parts, system=system,
                                   want=SNAPSHOT_WANT)
        return shaped.prompt, shaped.max_tokens, check_room.read_line(shaped.read)
    except Exception as e:                                  # noqa: BLE001
        print(f"[character fit] snapshot: {e}")
        return old_prompt, SNAPSHOT_WANT, ""


def with_read(assessment: str, line: str) -> str:
    """The assessment with the sentence saying what was read after it."""
    if not line:
        return assessment
    return f"{(assessment or '').rstrip()}\n\n({line})"


def small_request(llm: Any, task: str, reply: rb.Reply, system: str, prompt: str,
                  blocks: Sequence[Tuple[str, str]], want: int) -> Tuple[str, int, str]:
    """(the prompt, the reply to ask for, the sentence when something was
    shortened) for a small request whose ``blocks`` ((text as it stands in
    ``prompt``, label), most important first) may shorten, each keeping its
    opening; the rest is never cut. A request that fits with ``want`` is sent
    as before. Never raises."""
    if OLD_WAY:
        return prompt, want, ""
    try:
        spans = [check_room.Span(text, cb.KNOWN, keep="start", label=label)
                 for text, label in blocks if text]
        found = [s for s in spans if prompt.find(s.text) >= 0]
        found.sort(key=lambda s: prompt.find(s.text))
        shaped = check_room.fit_prompt(llm, task, reply, prompt, found, system=system,
                                       want=want)
        line = ""
        if shaped.left_out:
            line = "To fit the model, it shortened " + "; ".join(shaped.left_out) + "."
        return shaped.prompt, shaped.max_tokens, line
    except Exception as e:                                  # noqa: BLE001
        print(f"[character fit] {task}: {e}")
        return prompt, want, ""

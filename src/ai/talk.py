"""A conversation with the writer before something is written (A.57, 7 Dec).

The writer: "the idea is to get to an organic conversation before the beat
is written. same with our editing and revision work via chat … which is
written when the models questions are answered. the questions can be
critical and force an event revision or make the user think more deeply
about what they are doing."

The shared part: who is talking (:class:`Turn`), how many questions a
model of each tier may ask before it writes (:data:`MOST`), the editor's
stance (:data:`STANCE`), and asking for one JSON step. Each use (the
beats, ``beat_talk``; the revision and the passage, A.58 and A.59) gives
its own subject and reads its own step. Code ends the talk: when the
model says it is ready, when it has asked its most, or when the writer
says to write. No Qt.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

#: Questions a model may ask before it writes, by tier (a small model's
#: questions get worse as a talk grows; a large one can hold more).
MOST = {"small": 2, "mid": 4, "large": 6, "frontier": 6, "none": 2}

STANCE = ("You are the writer's editor, talking with them before this is written. Ask one "
          "question at a time, and make it count: be critical where it helps, and make the "
          "writer think about what they are doing, not only fill in details. Ask whether it "
          "earns its place, what changes by its end, whose want drives it, whether it repeats "
          "something already done, whether a stronger choice is there. Say plainly when you "
          "think something does not work, and ask the writer what they mean to do about it. "
          "Do not flatter. Never write the prose yourself. Ask nothing the plan already "
          "answers. The writer's decisions are theirs: when they have answered, take the answer.")


@dataclass
class Turn:
    who: str                 # "model" or "writer"
    text: str


def most(tier: str) -> int:
    return MOST.get(tier or "mid", 4)


def asked(turns: Sequence[Turn]) -> int:
    return sum(1 for t in turns if t.who == "model")


def render(turns: Sequence[Turn]) -> str:
    if not turns:
        return "(nothing yet: ask your first question)"
    return "\n".join(f"{'You' if t.who == 'model' else 'The writer'}: {t.text.strip()}"
                     for t in turns)


def writer_words(turns: Sequence[Turn]) -> List[str]:
    return [t.text.strip() for t in turns if t.who == "writer" and t.text.strip()]


def ask_json(llm: Any, prompt: str, system: str, *, private: Sequence[str] = (),
             want: int = 700) -> Optional[Dict[str, Any]]:
    """One step of the talk as a dict, or None (no model, no reply, no JSON)."""
    if llm is None:
        return None
    if private:
        from src.ai import privacy
        prompt = privacy.redact(prompt, private)
        system = privacy.redact(system, private)
    try:
        reply = llm.generate_text(prompt, system_prompt=system, temperature=0.4,
                                  max_tokens=want) or ""
    except Exception as e:                                  # noqa: BLE001
        print(f"[talk] {e}")
        return None
    m = re.search(r"\{.*\}", reply, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except ValueError:
        from src.ai.tool_registry import loads
        data = loads(m.group(0))
    return data if isinstance(data, dict) else None


def question_of(data: Dict[str, Any]) -> str:
    """The step's question, one or two sentences ending in a question mark;
    "" when there is none."""
    q = " ".join(str(data.get("question") or "").split()).strip()
    return q if q.endswith("?") and 3 <= len(q.split()) <= 80 else ""

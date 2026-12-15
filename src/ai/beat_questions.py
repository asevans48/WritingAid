"""Questions about a beat before it is written (piece A.55, 6 Dec).

The writer: "the chat should ask questions on each beat to help it write
instead of offering three versions in chat." So before each beat is
written, the chat asks at most :data:`MOST` short questions about what
the beat and the plan leave open; the writer's answer goes into that
beat's request ("THE WRITER'S ANSWERS FOR THIS BEAT").

* :func:`rules` — with no model: how the chapter ends (the last beat),
  what has changed by the beat's end, where, who, and what the reader
  should feel, the first ones the beat does not already say.
* :func:`ask` — the Plot model's own questions about this beat (JSON),
  private words left out of what it is sent; the rules' when there is no
  model or its reply cannot be read.

No Qt.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Sequence

MOST = 2


def _s(x: Any) -> str:
    return " ".join(str(x if x is not None else "").split()).strip()


def rules(beat: Dict[str, Any], k: int, n: int) -> List[str]:
    """At most :data:`MOST` questions about what ``beat`` leaves open."""
    qs: List[str] = []
    if k == n - 1:
        qs.append("How should the chapter end: on an image, a line of dialogue, or a "
                  "question left open?")
    if not _s(beat.get("outcome") or beat.get("end")):
        qs.append("What has changed by the end of this beat?")
    if not _s(beat.get("place") or beat.get("where")):
        qs.append("Where does it happen?")
    if not (beat.get("people") or _s(beat.get("who"))):
        qs.append("Who is there, and whose eyes do we see it through?")
    qs.append("What should the reader feel by the end of this beat?")
    return qs[:MOST]


def _prompt(beat: Dict[str, Any], k: int, n: int, context: str, project: Any = None) -> str:
    people = ", ".join(beat.get("people") or []) or _s(beat.get("who"))
    lines = [f"THE BEAT ({k + 1} of {n}): {_s(beat.get('text'))}. {_s(beat.get('description'))}"]
    if people:
        lines.append(f"Who: {people}.")
    if _s(beat.get("place") or beat.get("where")):
        lines.append(f"Where: {_s(beat.get('place') or beat.get('where'))}.")
    if context:
        lines.append(context)
    from src.ai import prompt_mends as pm
    lines.append(pm.say(project, f"You are about to write this beat. Ask the writer at most "
                 f"{MOST} short "
                 "questions whose answers would help you write it well: only about what the "
                 "beat and the plan leave open (a feeling, a detail, a choice, how it ends), "
                 "never about what they already say. Each question one sentence, ending "
                 "with a question mark."
                 + (" This is the chapter's last beat: one question may be how the chapter "
                    "ends." if k == n - 1 else "")))
    lines.append('Return JSON only: {"questions": ["…?"]}')
    return "\n\n".join(lines)


def ask(llm: Any, beat: Dict[str, Any], k: int, n: int, *, context: str = "",
        private: Sequence[str] = (), project: Any = None) -> List[str]:
    """The Plot model's questions about the beat; the rules' without one."""
    if llm is None:
        return rules(beat, k, n)
    from src.ai import beat_prompts
    prompt = _prompt(beat, k, n, context, project)
    if private:
        from src.ai import privacy
        prompt = privacy.redact(prompt, private)
    try:
        reply = llm.generate_text(prompt, system_prompt=beat_prompts.system(
                                      "beat.questions", llm, project),
                                  temperature=0.3, max_tokens=300) or ""
    except Exception as e:                                  # noqa: BLE001
        print(f"[beat questions] {e}")
        reply = ""
    m = re.search(r"\{.*\}", reply, re.S)
    data: Any = None
    if m:
        try:
            data = json.loads(m.group(0))
        except ValueError:
            from src.ai.tool_registry import loads
            data = loads(m.group(0))
    qs = [_s(q) for q in (data or {}).get("questions", []) if isinstance(q, str)] \
        if isinstance(data, dict) else []
    # a model that puts two questions in one string: each its own
    qs = [part.strip() for q in qs for part in re.findall(r"[^?]+\?", q)]
    qs = [q for q in qs if 3 <= len(q.split()) <= 40]
    return qs[:MOST] or rules(beat, k, n)

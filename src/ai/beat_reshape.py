"""A beat reshaped while the writer thinks it through (piece A.56, 7 Dec).

The writer: "as users think through each beat, allow them to reshape it.
recommend a new length if changes to the event are made. some events may
be deleted. some may be completely changed including their title, some
may just be minor changes. the chat should pick up on this."

* :func:`typed` — the plain commands, no model: "delete this beat" ("drop
  beat 5", "remove it"), "rename this beat to …" ("call beat 3 …"),
  "change this beat to: …" ("replace beat 4 with …").
* :func:`read` — any other reply to a beat's question, read by the Plot
  model: only an answer (``none``), a fact of the plan changed
  (``minor``: the plan's description with it made), a different event
  (``major``: a new title and description), or the beat not wanted
  (``delete``). Unsure, or a reply it cannot read: ``none``, so the reply
  is written with, as before. Private words never reach it.

No Qt. The chat's side is ``src/ui/beat_draft_ui.py``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

KINDS = ("none", "minor", "major", "delete")


@dataclass
class Reshape:
    kind: str                 # "delete", "rename", "minor", "major" ("none": an answer)
    index: int                # the beat (0-based)
    title: str = ""
    description: str = ""
    guidance: str = ""        # the writer's reply, written with once the plan is changed
    by_model: bool = False    # read by the Plot model (shown as its reading)


def _s(x: Any) -> str:
    return " ".join(str(x if x is not None else "").split()).strip()


_THIS = r"(?:this\s+beat|the\s+current\s+beat|beat\s+(?P<n>\d{1,3}))"
_DELETE = re.compile(r"(?i)^\s*(?:please\s+)?(?:delete|drop|remove|cut|lose)\s+"
                     r"(?:" + _THIS + r"|this(?:\s+one)?|it)(?:\s+from\s+the\s+(?:plan|chapter))?"
                     r"\s*[.!]?\s*$")
_RENAME = re.compile(r"(?i)^\s*(?:please\s+)?(?:rename|retitle|call)\s+" + _THIS
                     + r"\s+(?:to\s+|as\s+)?(?P<t>.+?)\s*[.!]?\s*$")
_CHANGE = re.compile(r"(?i)^\s*(?:please\s+)?(?:change|replace|rewrite|turn)\s+" + _THIS
                     + r"\s*(?:to|into|with|so\s+that|:|—|–)\s*:?\s*(?P<d>.+?)\s*$", re.S)


def _index(m: "re.Match", current: int) -> int:
    n = m.groupdict().get("n")
    return int(n) - 1 if n else current


def title_from(description: str) -> str:
    """A short title from a new event's words: its first clause, at most
    six words ("Riach does not come. David …" → "Riach does not come")."""
    first = re.split(r"(?<=[.!?;])\s+|,\s+", _s(description), maxsplit=1)[0]
    first = re.sub(r"(?i)^(?:instead|now|rather)\s*,?\s*", "", first).strip(" .!?;:—–-")
    words = first.split()[:6]
    t = " ".join(words)
    return t[:1].upper() + t[1:] if t else "A new beat"


def typed(text: str, current: int, n: int) -> Optional[Reshape]:
    """A plain command to reshape a beat, or None (an answer)."""
    t = (text or "").strip()
    m = _DELETE.match(t)
    if m:
        return Reshape("delete", _index(m, current))
    m = _RENAME.match(t)
    if m:
        title = m.group("t").strip().strip("“”\"'‘’").strip()
        if title:
            return Reshape("rename", _index(m, current), title=title)
    m = _CHANGE.match(t)
    if m:
        desc = m.group("d").strip()
        if len(desc.split()) >= 3:
            return Reshape("major", _index(m, current), title=title_from(desc), description=desc)
    return None


_LABELS = ("Who", "Where", "Outcome")


def _new_names(plan: str, reply: str) -> List[str]:
    """Capitalised words of the reply, not at a sentence's start, that the
    plan does not hold: the names and places the change brings in."""
    out = []
    for sent in re.split(r"(?<=[.!?;])\s+", reply):
        for w in sent.split()[1:]:
            w = w.strip(".,;:!?“”\"'’()")
            if len(w) > 2 and w[:1].isupper() and w.lower() not in plan.lower():
                out.append(w)
    return out


def minor_description(plan: str, reply: str, rewritten: str, title: str = "") -> str:
    """The model's rewritten description when it keeps the change (the new
    names and places of the reply) and the plan's Who / Where / Outcome
    lines; else the plan as it was with the writer's words added as a
    "Change:" line. (Measured 7 Dec: Gemma 4 dropped "Virginia" from
    "bound for Virginia, not the Carolinas", and the plan's lines.)"""
    plan = (plan or "").strip()
    ok = bool(rewritten.strip()) and all(n.lower() in rewritten.lower()
                                         for n in _new_names(f"{title}\n{plan}", reply))
    for lab in _LABELS:
        if re.search(rf"(?im)^{lab}:", plan) and not re.search(rf"(?im)^{lab}:", rewritten):
            ok = False
    if ok:
        return rewritten.strip()
    return (plan + "\n" if plan else "") + "Change: " + reply.strip()


def _prompt(beat: Dict[str, Any], k: int, answer: str, project: Any = None) -> str:
    from src.ai import prompt_mends as pm
    return (f"THE BEAT ({k + 1}): {_s(beat.get('text'))}\n\n"
            f"THE PLAN FOR IT:\n{(beat.get('description') or '').strip()}\n\n"
            f"THE WRITER'S REPLY (to a question about this beat, before it is written):\n"
            f"{answer.strip()}\n\n"
            "Does the reply change what happens in the beat, or only say how to write it?\n"
            "- none: it says how to write it (a feeling, a detail, a tone, a line); what "
            "happens stays as planned.\n"
            "- minor: what happens stays, but a fact of the plan changes (who is there, where, "
            "what is said, how it ends). Give the plan's description with that change made "
            "and everything else kept, its Who/Where/Outcome lines too.\n"
            "- major: the reply makes it a different event. Give a new short title (at most "
            "eight words) and a description of the new event.\n"
            + pm.say(project, "- delete: the reply says this beat should not be in the "
                              "chapter.\n") +
            "When unsure, none.\n"
            'Return JSON only: {"change": "none|minor|major|delete", "title": "…", '
            '"description": "…"}')


def read(llm: Any, beat: Dict[str, Any], k: int, answer: str, *,
         private: Sequence[str] = (), project: Any = None) -> Optional[Reshape]:
    """The Plot model's reading of the writer's reply; None with no model
    or a reply it cannot read (the reply is then only an answer)."""
    if llm is None or not _s(answer):
        return None
    prompt = _prompt(beat, k, answer, project)
    if private:
        from src.ai import privacy
        prompt = privacy.redact(prompt, private)
    try:
        from src.ai import beat_prompts
        reply = llm.generate_text(prompt, system_prompt=beat_prompts.system(
                                      "beat.reshape", llm, project),
                                  temperature=0.1, max_tokens=600) or ""
    except Exception as e:                                  # noqa: BLE001
        print(f"[beat reshape] {e}")
        return None
    m = re.search(r"\{.*\}", reply, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except ValueError:
        from src.ai.tool_registry import loads
        data = loads(m.group(0))
    if not isinstance(data, dict):
        return None
    kind = _s(data.get("change")).lower()
    if kind not in KINDS:
        return None
    title, desc = _s(data.get("title")), str(data.get("description") or "").strip()
    if kind == "none":
        return Reshape("none", k, guidance=answer.strip(), by_model=True)
    if kind == "delete":
        return Reshape("delete", k, guidance=answer.strip(), by_model=True)
    if not desc:
        return None
    if kind == "major":
        title = " ".join((title or title_from(desc)).split()[:10])
    else:
        title = _s(beat.get("text"))
        desc = minor_description(beat.get("description") or "", answer, desc,
                                 _s(beat.get("text")))
    return Reshape(kind, k, title=title, description=desc, guidance=answer.strip(),
                   by_model=True)

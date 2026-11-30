"""Draft questions for the guest sheet with the writer's model (piece G.7).

The model is the one the package's "Draft in my voice" uses
(``word_suggest.get_llm``, rule 2), called the same way
(``submission_package.generate``: one call per guest, under the on-device
lock for a local model, compact prompts for one), with the manuscript's
own voice (G.13's ``project_voice(scope=…)``).

**What it is sent** is ``guest_sheet.model_facts`` and nothing else: the
guest's name and their page (personality, traits, what drives them, how
they see the world, how they talk; an invented character's backstory), the
questions the writer has already written, and the part's title, plan
summary, scenes and headings. Never the person's notes or secret, a real
person's fields (role, on the record, source, say it as), the sources, the
Avoid list, the script, or a guest whose source is off the record (sent as
"the guest", with no page).

The reply becomes questions with follow-ups; the writer's own questions
(typed or changed) and those ticked as asked stay first, the app's, an
earlier draft's and the [bracketed] ones give way, and the rest of the sheet is
kept (``guest_sheet.with_questions``). The package keeps the text it
replaces in Earlier versions. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from src.data import guest_sheet as gs

SYSTEM = ("You help a host prepare an interview. You write questions only from the facts "
          "you are given about the guest and the plan: never invent events, facts, numbers "
          "or quotes, and never ask about anything you were not told.")
ASK = ("Write six to eight questions for {name}, in the order the conversation should go: "
       "open, specific, one idea each, in the host's voice. Under each question, one or two "
       "follow-ups, each on its own line starting with '- '. Number the questions (1., 2., …). "
       "Don't repeat the questions already written. Answer with the questions only.")
MAX_TOKENS = 700
MIN_QUESTIONS = 2


def build_prompt(facts: Dict[str, Any], index: int, voice: str = "",
                 compact: bool = False) -> str:
    g = facts["guests"][index]
    what = facts.get("what") or "episode"
    head = f"THE {what.upper()}: “{facts.get('title') or '[Title]'}”"
    if facts.get("show") and facts.get("number"):
        head += f", {what} {facts['number']} of {facts['show']}"
    parts = [head + "."]
    if facts.get("summary"):
        parts.append("THE PLAN: " + facts["summary"][: (400 if compact else 1500)])
    if facts.get("points"):
        parts.append("WHAT IT COVERS, in order:\n" + "\n".join(f"- {p}" for p in facts["points"]))
    page = "\n".join(f"{label}: {v}" for label, v in g["page"])
    parts.append(f"THE GUEST: {g['name']}" + (f"\n{page[: (600 if compact else 2500)]}"
                                               if page else ""))
    if g["asked"]:
        parts.append("QUESTIONS ALREADY WRITTEN (keep clear of these):\n"
                     + "\n".join(f"- {q}" for q in g["asked"]))
    if voice:
        parts.append(voice[: (600 if compact else 2000)]
                     + "\n(Write the questions as this author would say them.)")
    parts.append(ASK.format(name=g["name"]))
    return "\n\n".join(parts)


_Q = re.compile(r"^\s*(?:\*\*)?(?:Q?\d+[.):]|[-*•]\s*Q\d*[.:])\s*(.+?)(?:\*\*)?\s*$")
_F = re.compile(r"^\s*(?:[-*•]|[a-z][.)])\s+(.+?)\s*$")


def parse_reply(reply: str) -> List[gs.Question]:
    """Numbered questions, each with the follow-up lines under it."""
    out: List[gs.Question] = []
    for line in (reply or "").splitlines():
        if not line.strip():
            continue
        m = _Q.match(line)
        if m and not line.startswith((" ", "\t")):
            text = m.group(1).strip().strip("*").strip()
            if text:
                out.append(gs.Question(text))
            continue
        f = _F.match(line)
        if f and out:
            text = f.group(1).strip().strip("*").strip()
            if text.lower().startswith("follow-up:"):
                text = text.split(":", 1)[1].strip()
            if text:
                out[-1].follow.append(text)
    return out


def draft(llm: Any, project: Any, scope: Optional[str], text: str,
          generated: str = "") -> Dict[str, Any]:
    """The sheet ``text`` with the model's questions for each guest:
    {"text", "model", "fit": None, "voice"}. Raises when there is no guest
    or the model's reply holds too few questions (the sheet is unchanged)."""
    from src.ai import submission_package as sp
    facts = gs.model_facts(project, scope, text, generated)
    made = gs.made_questions(generated)
    if not facts["guests"]:
        raise RuntimeError("choose a guest first")
    voice = ""
    voice_note: Dict[str, str] = {}
    try:
        from src.ai.writer_voice import project_voice
        from src.ai.format_voice import result_note
        from src.ai import media_package as mp
        v = project_voice(project, scope=mp.part(project, scope).ms_scope)   # G.13
        voice = v.to_prompt()
        voice_note = result_note(v)
    except Exception as e:
        print(f"[guest sheet] voice: {e}")
    compact = sp._is_local(llm)
    got = 0
    for i in range(len(facts["guests"])):
        reply = sp.generate(llm, build_prompt(facts, i, voice, compact), MAX_TOKENS,
                            system=SYSTEM)
        questions = parse_reply(reply)
        if len(questions) < MIN_QUESTIONS:
            continue
        text = gs.with_questions(text, i, questions, made[i] if i < len(made) else None)
        got += 1
    if not got:
        raise RuntimeError("the model's reply held too few questions to use")
    model = str(getattr(llm, "model", "") or "model")
    said = f"Questions drafted by {model}: check each before you ask it."
    if voice_note.get("voice"):
        said += " " + voice_note["voice"]
    return {"text": text, "model": model, "fit": None, "voice": said}

"""The conversation about a passage before it is revised (A.59, 7 Dec).

The writer: "same with our editing and revision work via chat. we want an
organic conversation centered around the revision which is written when
the models questions are answered. the questions can be critical and force
an event revision or make the user think more deeply about what they are
doing."

Before A.59, "revise this" (A.44) wrote the versions at once. Now
**Revise** and **Suggestions** start with a talk, as a beat does (A.57):
each step is one request to the Critique model with the passage, the
paragraphs around it, the story (``beat_context.for_revision``) and the
conversation so far. It answers with JSON:

* ``settled``: what the writer has decided about the passage, short notes
  (given to the versions with the writer's own words);
* ``leave``: the editor's reading that the passage should be left as it is,
  and why; ``elsewhere``: that the problem is elsewhere (named, with
  where). Both are shown as the model's reading, and the writer is asked;
  neither is acted on;
* ``ready`` and ``question``: the next question, one at a time, or ready;
* on the first step, ``critique``: the editor's read of the passage against
  the story (a person out of their page, a fact broken, the voice
  slipping, a genre promise missed), shown as the model's;
* when the writer asks for help (``beat_talk.asks_help``), ``proposal``:
  the change the editor would make, described, never written; **Use it**
  writes the versions with it.

**Rephrase** is never talked: it changes the words, not what they do.
Code ends the talk (``talk.MOST`` by tier). A reply that cannot be read is
None: the versions are written as A.44 writes them. No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, List, Sequence

from src.ai import talk
from src.ai.beat_talk import asks_help, guidance

#: "Just do it": the versions at once, with what is settled.
JUST = re.compile(r"(?i)\b(?:just\s+(?:do|revise|write|fix|suggest)\b|write\s+(?:them|the\s+"
                  r"versions|it\s+now)\b|no\s+questions\b|go\s+ahead\b|do\s+it\s+now\b|"
                  r"that'?s\s+(?:all|enough)\b|enough\s+(?:questions|talk)\b)")


@dataclass
class Step:
    question: str = ""
    ready: bool = False
    settled: str = ""
    leave: str = ""                # the model's reading: leave the passage as it is
    elsewhere: str = ""            # the model's reading: the problem is elsewhere
    critique: str = ""             # the first step's read of the passage
    proposal: str = ""             # the editor's change, described, when asked for


def _s(x: Any) -> str:
    return " ".join(str(x if x is not None else "").split()).strip()


CRITIQUE = ('"critique": before your first question, your honest read of this passage against '
            "what you are given, checked in this order: (1) WHO IS IN IT: does anyone act or "
            "speak against their page? (2) WHERE and THE WORLD: does it break what is set "
            "down? (3) THE VOICE: does it slip from the manuscript's voice (tense, person, "
            "manner)? (4) THE STORY and THE GENRE, when given: does it fail a promise, or repeat "
            "what is already told? Name the fault and where it comes from, the most important "
            "first, in one to three short sentences; empty when the passage holds.")

PROPOSE = ("The writer asks you to help. Describe the change you would make in proposal: what "
           "to change in the passage and how, in one to three sentences, drawn from the story, "
           "the people and the world above and from what the writer has said. Never write the "
           "revised prose. Then a question about it.")

READING = ("If you believe the passage should be left as it is, say why in leave (one "
           "sentence). If the problem is not in this passage but elsewhere (the scene before, "
           "a later paragraph, the plan), name it and where in elsewhere (one sentence). Both "
           "are empty unless you believe them. When the passage has a fault, never say leave.")

SYSTEM = ("You are the writer's editor, talking about one passage of their chapter before it "
          "is revised.")

WHAT = {"revise": "revised", "suggest": "given suggestions"}


def prompt_for(passage: str, before: str, after: str, context: str,
               turns: Sequence[talk.Turn], *, most: int, kind: str = "revise",
               help: bool = False, asked_for: str = "") -> str:
    from src.ai import request_fit
    return request_fit.text_of(parts_for(passage, before, after, context, turns, most=most,
                                         kind=kind, help=help, asked_for=asked_for))


def parts_for(passage: str, before: str, after: str, context: str,
              turns: Sequence[talk.Turn], *, most: int, kind: str = "revise",
              help: bool = False, asked_for: str = "") -> List[Any]:
    """X.9: the request as ranked parts: the passage and the format never
    cut; the text just before keeps its end and just after its start; the
    conversation keeps its latest turns; the story context the wider story."""
    from src.ai import context_budget as cb
    first = not turns
    parts: List[Any] = [talk.STANCE.replace("before this is written",
                                            f"before this passage is {WHAT.get(kind, 'revised')}")]
    if context.strip():
        parts.append(talk.context_part(context))
    if asked_for.strip():
        parts.append(f"WHAT THE WRITER ASKED: {asked_for.strip()}")
    if before.strip():
        head = "JUST BEFORE THE PASSAGE:\n"
        parts.append(cb.Part("before", head + "…" + before.strip(), cb.KNOWN,
                             "the text just before", head=head, keep="end"))
    parts.append("THE PASSAGE:\n" + passage.strip())
    if after.strip():
        head = "JUST AFTER IT:\n"
        parts.append(cb.Part("after", head + after.strip() + "…", cb.KNOWN,
                             "the text just after", head=head, keep="start"))
    parts.append(talk.conversation_part(turns))
    parts.append(
        f"You have asked {talk.asked(turns)} of at most {most} questions about this passage. "
        "Ask one question at a time: what the passage is for, what is wrong with it now, "
        "whether the problem is in the scene around it. Or say you are ready when you know "
        "enough to revise it well (or the writer wants it done). You never revise the text "
        "here; never write the revised prose in your reply.\n"
        + (READING + "\n" if not help else "")
        + (PROPOSE + "\n" if help else "")
        + (CRITIQUE + "\n" if first else "")
        + 'Return JSON only: {"settled": "what the writer has decided for this passage, short '
          'notes", "leave": "", "elsewhere": "", '
        + ('"critique": "", ' if first else "")
        + ('"proposal": "", ' if help else "")
        + '"ready": false, "question": "your next question, or empty when ready"}')
    return [p if isinstance(p, cb.Part) else cb.Part(f"said {i}", p) for i, p in enumerate(parts)]


def step(llm: Any, passage: str, before: str, after: str, context: str,
         turns: Sequence[talk.Turn], *, most: int, kind: str = "revise",
         private: Sequence[str] = (), asked_for: str = ""):
    """The next step of the talk, or None (no model, or a reply that is not
    a step)."""
    help = bool(turns) and turns[-1].who == "writer" and asks_help(turns[-1].text)
    prompt = parts_for(passage, before, after, context, turns, most=most, kind=kind,
                       help=help, asked_for=asked_for)
    data = talk.ask_json(llm, prompt, SYSTEM, private=private, task="passage talk")
    if data is None or not ("ready" in data or "question" in data):
        return None
    q = talk.question_of(data)
    ready = bool(data.get("ready")) or not q or talk.asked(turns) >= most
    out = Step(question="" if ready else q, ready=ready, settled=_s(data.get("settled")),
               leave=_s(data.get("leave")), elsewhere=_s(data.get("elsewhere")))
    if not turns:
        out.critique = _s(data.get("critique"))
    if help:
        prop = _s(data.get("proposal"))
        if len(prop.split()) >= 5:
            out.proposal = prop
            out.ready, out.leave, out.elsewhere = False, "", ""
    return out


def words_for(asked: str, settled: str, turns: Sequence[talk.Turn], use: str = "") -> str:
    """What the versions are given: the writer's request, then what was
    settled and their own words in the talk (``beat_talk.guidance``), and
    a suggestion they took."""
    lines: List[str] = [asked.strip()] if asked.strip() else []
    g = guidance(settled, [t for t in turns if not JUST.search(t.text or "")
                           or t.who != "writer"])
    if g:
        lines.append(g)
    if use.strip():
        lines.append("Make this change: " + use.strip())
    return "\n".join(lines)

"""The conversation about one beat before it is written (A.57, 7 Dec).

Each step is one request to the Plot model with the beat, the chapter's
beats, the chapter's last words and the whole conversation so far; it
answers with JSON:

* ``change`` / ``title`` / ``description``: what the writer's last reply
  does to the beat (A.56's kinds: none, minor, major, delete);
* ``settled``: what the writer has decided for this beat, as short notes
  (given to the beat's request when it is written);
* ``ready`` and ``question``: the next question, one at a time, critical
  where it helps (``talk.STANCE``), or ready to write;
* A.60: on the first step, ``critique``: the editor's read of the beat's
  plan against the story it is given (``beat_context``): what contradicts
  what is established, repeats, or changes nothing; shown as the model's;
* A.60: when the writer asks for help (:func:`asks_help`),
  ``proposal_title`` / ``proposal_description``: the editor's own version
  of the beat (a plan, never prose), offered with **Use it** / **Not this**.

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
    critique: str = ""                        # A.60: the first step's read of the beat
    proposal: Optional[br.Reshape] = None     # A.60: the editor's version, when asked for


def _s(x: Any) -> str:
    return " ".join(str(x if x is not None else "").split()).strip()


_HELP = re.compile(
    r"(?i)(?:\bhelp\s+(?:me\s+)?(?:with|develop|shape|write|plan|think|work|figure|build)\b"
    r"|\b(?:suggest|propose)\b|\bany\s+(?:ideas|thoughts|suggestions)\b"
    r"|\bwhat\s+(?:could|might|should|would)\s+(?:happen|go|be)\b"
    r"|\bhow\s+(?:could|might|should|would)\s+(?:this|it|the\s+beat)\s+(?:go|work|play)\b"
    r"|\b(?:develop|flesh\s+out|build\s+out)\s+(?:this|the|it)\b"
    r"|\byour\s+(?:version|idea|suggestion)\b)")


def asks_help(text: str) -> bool:
    """The writer asks the editor to develop the beat ("help me develop
    this beat", "what could happen here?", "any ideas?")."""
    return bool(_HELP.search(text or ""))


CRITIQUE = ('"critique": before your first question, your honest read of this beat\'s plan '
            "against what you are given, checked in this order: (1) HOW THE CHAPTER BEFORE "
            "ENDS, THE CHAPTER SO FAR and THE STORY SO FAR: does the beat repeat something "
            "already told? (2) WHO IS IN IT: does anyone act against their page (their nature, "
            "what they want, what is established about them), or appear where they cannot be? "
            "(3) WHERE and THE WORLD: does it break what is set down? (4) THE STORY and THE "
            "GENRE, when given: does it fail a promise, or leave nothing changed by its end? "
            "Name the fault and where it comes from, the most important first, in one to three "
            "short sentences; empty when the plan holds.")

PROPOSE = ("The writer asks you to help develop this beat. Give your version of it in "
           "proposal_title (at most eight words) and proposal_description (what happens, who "
           "is there, where, how it ends; a plan in two to four sentences, not prose), drawn "
           "from the story, the people and the world above and from what the writer has "
           "said; then a question about it. This is a suggestion: change is none.")


def prompt_for(beat: Dict[str, Any], k: int, n: int, context: str,
               turns: Sequence[talk.Turn], *, most: int, help: bool = False) -> str:
    from src.ai import request_fit
    return request_fit.text_of(parts_for(beat, k, n, context, turns, most=most, help=help))


def parts_for(beat: Dict[str, Any], k: int, n: int, context: str,
              turns: Sequence[talk.Turn], *, most: int, help: bool = False,
              short: str = "", project: Any = None) -> List[Any]:
    """X.9: the request as ranked parts: the stance, the beat and the
    format never cut; the conversation keeps its latest turns; the story
    context is the wider story.

    X.12: ``short`` (the first turn on a small model, P12): that format
    line in place of the full one, with no reading of a reply asked; the
    app's own words in the project's words (``project``: else the open
    one)."""
    from src.ai import context_budget as cb, prompt_mends as pm
    last_is_writer = bool(turns) and turns[-1].who == "writer"
    first = not turns
    short = short if first and not help else ""
    parts: List[Any] = [talk.STANCE]
    if context.strip():
        parts.append(talk.context_part(context))
    parts.append(f"THE BEAT TO WRITE ({k + 1} of {n}): {_s(beat.get('text'))}\n"
                 f"THE PLAN FOR IT:\n{(beat.get('description') or '').strip()}")
    if k == n - 1:
        parts.append(pm.say(project, "(This is the chapter's last beat: how the chapter ends "
                                     "belongs to it.)"))
    parts.append(talk.conversation_part(turns))
    if short:
        parts.append(
            f"You have asked {talk.asked(turns)} of at most {most} questions about this beat. "
            "Ask one question at a time, or say you are ready when you know enough to write it "
            "well (or the writer wants it written). You never write the prose here; never write "
            "the prose in your reply.\n" + pm.say(project, CRITIQUE) + "\n" + short)
        return [p if isinstance(p, cb.Part) else cb.Part(f"said {i}", p)
                for i, p in enumerate(parts)]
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
           if last_is_writer and not help else
           "" if help else "There is no reply from the writer yet: change is none.\n")
        + (PROPOSE + "\n" if help else "")
        + (pm.say(project, CRITIQUE) + "\n" if first else "")
        + 'Return JSON only: {"change": "none|minor|major|delete", "title": "", '
          '"description": "", "settled": "what the writer has decided for this beat, short '
          'notes", '
        + ('"critique": "", ' if first else "")
        + ('"proposal_title": "", "proposal_description": "", ' if help else "")
        + '"ready": false, "question": "your next question, or empty when ready"}')
    return [p if isinstance(p, cb.Part) else cb.Part(f"said {i}", p) for i, p in enumerate(parts)]


def step(llm: Any, beat: Dict[str, Any], k: int, n: int, context: str,
         turns: Sequence[talk.Turn], *, most: int, private: Sequence[str] = (),
         project: Any = None) -> Optional[Step]:
    """The next step of the talk, or None (no model, or a reply that is not
    a step)."""
    from src.ai import beat_prompts
    help = bool(turns) and turns[-1].who == "writer" and asks_help(turns[-1].text)
    prompt = parts_for(beat, k, n, context, turns, most=most, help=help,
                       short=beat_prompts.first_turn(llm), project=project)
    data = talk.ask_json(llm, prompt, beat_prompts.system("beat.talk", llm, project),
                         private=private, task="beat talk")
    if data is None or not ("ready" in data or "question" in data):
        return None
    q = talk.question_of(data)
    ready = bool(data.get("ready")) or not q or talk.asked(turns) >= most
    out = Step(question="" if ready else q, ready=ready, settled=_s(data.get("settled")))
    if not turns:
        out.critique = _s(data.get("critique"))
    if help:
        out.proposal = _proposal(data, k, turns[-1].text)
        if out.proposal is not None:
            return out                            # a suggestion: the reply was a request
    if turns and turns[-1].who == "writer" and not only_write(turns[-1].text):
        out.reading = _reading(data, beat, k, turns[-1].text)
    return out


def _proposal(data: Dict[str, Any], k: int, request: str) -> Optional[br.Reshape]:
    desc = str(data.get("proposal_description") or "").strip()
    if len(desc.split()) < 6:
        return None
    title = " ".join((_s(data.get("proposal_title")) or br.title_from(desc)).split()[:10])
    return br.Reshape("major", k, title=title, description=desc, guidance="", by_model=True)


def proposal_turn(p: br.Reshape) -> str:
    """The suggestion as the conversation remembers it."""
    return f"I suggested: “{p.title}”: {p.description}"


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

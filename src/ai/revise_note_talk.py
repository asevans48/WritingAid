"""The conversation about one critique note before the chapter is revised
(A.58, 7 Dec).

The writer: "we want an organic conversation centered around the revision
which is written when the models questions are answered. the questions can
be critical and force an event revision or make the user think more deeply
about what they are doing."

A.33 (``revise_talk``) shows the notes in rounds and reads the writer's
reply by plain rules. This module is the talk about one note at a time, as
``beat_talk`` is for a beat: each step is one request to the Critique
model with the note, its passage, the story (``beat_context.for_revision``)
and the whole conversation about the note so far. It answers with JSON:

* ``state``: what the writer's last reply does to the note: ``open`` (not
  decided yet), ``taken`` (do it; the writer's words outrank the
  proposal), ``refused``, ``left`` (for the writer), or ``reshaped`` (the
  writer's own version of the change, in ``fix``, becomes the proposal);
* ``push_back``: on the refusal of a major note, the editor's reason, said
  once; the writer's next answer stands (the code decides, not the model);
* ``settled``: what the writer has decided about the note, short notes
  (given to the revision with the writer's words);
* ``ready`` and ``question``: the next question, or ready;
* on the first step, ``critique``: the editor's read of the note against
  the story, shown as the model's ("The model's read: …");
* when the writer asks for help (``beat_talk.asks_help``), ``proposal``:
  the editor's own version of the change, offered with **Use it** /
  **Not this**.

Code ends the talk (``talk.MOST`` by tier). A reply that cannot be read is
None: the chat falls back to A.33's rounds. Nothing here is saved: the
note's state and words go in the session as A.33's do (no new fields).
No Qt.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

from src.ai import revise_notes as rn, talk
from src.ai.beat_talk import asks_help

STATES = ("open", "taken", "refused", "left", "reshaped")


@dataclass
class Step:
    question: str = ""
    ready: bool = False
    settled: str = ""
    state: str = "open"            # what the writer's last reply does to the note
    fix: str = ""                  # reshaped: the writer's version of the change
    push_back: str = ""            # refused, major: the editor's reason, once
    critique: str = ""             # the first step's read of the note
    proposal: str = ""             # the editor's version, when asked for


def _s(x: Any) -> str:
    return " ".join(str(x if x is not None else "").split()).strip()


CRITIQUE = ('"critique": before your first question, your honest read of this note against '
            "what you are given, checked in this order: (1) WHO IS IN IT: would the change make "
            "anyone act against their page (their nature, what they want, what is established "
            "about them)? (2) WHERE and THE WORLD: would it break what is set down? (3) THE "
            "WRITER'S DECISIONS and THE VOICE: is the thing the note finds a choice the writer "
            "made on purpose? (4) THE STORY and THE GENRE, when given: is the note right that "
            "the passage fails it? Say whether the note holds and why, in one to three short "
            "sentences; empty when it simply holds.")

PROPOSE = ("The writer asks you to help with this note. Give your own version of the change "
           "in proposal: what to change in the passage and how, in one to three sentences, "
           "drawn from the story, the people and the world above and from what the writer has "
           "said. Never write the revised prose itself. Then a question about it. This is a "
           "suggestion: state is open.")

READ = ("About the writer's last reply only: what does it do to the note? taken: they want "
        "it done (as proposed, or with their own words about how). reshaped: they want a "
        "different change from the one proposed (\"rather than\", \"instead\", their own fix): "
        "put their version in fix, in one or two sentences. refused: they say plainly not to "
        "change it. left: they will do it themselves. open: not decided yet; a question back "
        "to you is always open, and so is a doubt or a reason still being given. When unsure, "
        "open.")

PUSH = ("If the writer refuses this major note, you may give push_back: one or two sentences, "
        "your honest reason the note matters, ending in a question. Only when you believe it.")


def _note_lines(note: rn.Note, passage: str, k: int, n: int, word: str) -> str:
    head = f"THE NOTE ({k + 1} of {n}, {note.weight}): {_s(note.problem)}"
    if note.fix and note.fix != note.problem:
        head += f"\nPROPOSED: {_s(note.fix)}"
    if note.quote:
        head += f"\nABOUT: “{_s(note.quote)}”"
    if note.found == "whole" or not passage.strip():
        return head + f"\n(The note is about the whole {word}.)"
    return head + f"\nTHE PASSAGE:\n{passage.strip()}"


def prompt_for(note: rn.Note, passage: str, k: int, n: int, context: str,
               turns: Sequence[talk.Turn], *, most: int, help: bool = False,
               may_push: bool = False, word: str = "chapter") -> str:
    from src.ai import request_fit
    return request_fit.text_of(parts_for(note, passage, k, n, context, turns, most=most,
                                         help=help, may_push=may_push, word=word))


def parts_for(note: rn.Note, passage: str, k: int, n: int, context: str,
              turns: Sequence[talk.Turn], *, most: int, help: bool = False,
              may_push: bool = False, word: str = "chapter") -> List[Any]:
    """X.9: the request as ranked parts (as ``beat_talk.parts_for``); the
    note and its passage never cut."""
    from src.ai import context_budget as cb
    last_is_writer = bool(turns) and turns[-1].who == "writer"
    first = not turns
    parts: List[Any] = [talk.STANCE.replace("before this is written", "before this is revised")]
    if context.strip():
        parts.append(talk.context_part(context))
    parts.append(_note_lines(note, passage, k, n, word))
    parts.append(talk.conversation_part(turns))
    parts.append(
        f"You have asked {talk.asked(turns)} of at most {most} questions about this note. "
        "Ask one question at a time: not \"shall I do this?\" but what the writer means the "
        "passage to do, whether the note is right, what the change would cost. Or say you "
        "are ready when the note is decided. You never revise the text here; never write "
        "the revised prose in your reply.\n"
        + (READ + "\n" if last_is_writer and not help else
           "" if help else "There is no reply from the writer yet: state is open.\n")
        + (PUSH + "\n" if may_push and last_is_writer and not help else "")
        + (PROPOSE + "\n" if help else "")
        + (CRITIQUE + "\n" if first else "")
        + 'Return JSON only: {"state": "open|taken|reshaped|refused|left", "fix": "", '
          '"settled": "what the writer has decided about this note, short notes", '
        + ('"push_back": "", ' if may_push and last_is_writer and not help else "")
        + ('"critique": "", ' if first else "")
        + ('"proposal": "", ' if help else "")
        + '"ready": false, "question": "your next question, or empty when ready"}')
    return [p if isinstance(p, cb.Part) else cb.Part(f"said {i}", p) for i, p in enumerate(parts)]


SYSTEM = ("You are the writer's editor, talking about one note from the critique of their "
          "chapter before it is revised.")


def step(llm: Any, note: rn.Note, passage: str, k: int, n: int, context: str,
         turns: Sequence[talk.Turn], *, most: int, private: Sequence[str] = (),
         may_push: bool = False, word: str = "chapter") -> Optional[Step]:
    """The next step of the talk about ``note``, or None (no model, or a
    reply that is not a step)."""
    help = bool(turns) and turns[-1].who == "writer" and asks_help(turns[-1].text)
    prompt = parts_for(note, passage, k, n, context, turns, most=most, help=help,
                       may_push=may_push, word=word)
    data = talk.ask_json(llm, prompt, SYSTEM, private=private, task="revise: talk")
    if data is None or not ("ready" in data or "question" in data or "state" in data):
        return None
    q = talk.question_of(data)
    ready = bool(data.get("ready")) or not q or talk.asked(turns) >= most
    out = Step(question="" if ready else q, ready=ready, settled=_s(data.get("settled")))
    if not turns:
        out.critique = _s(data.get("critique"))
    if help:
        prop = _s(data.get("proposal"))
        if len(prop.split()) >= 5:
            out.proposal = prop
            return out                              # a suggestion: the reply was a request
    if turns and turns[-1].who == "writer":
        state = _s(data.get("state")).lower()
        out.state = state if state in STATES else "open"
        if out.state == "reshaped":
            out.fix = _s(data.get("fix"))
            if len(out.fix.split()) < 3:
                out.state = "taken"                 # no version given: the writer's words do
        if out.state == "refused" and may_push:
            pb = _s(data.get("push_back"))
            out.push_back = pb if len(pb.split()) >= 4 else ""
    return out


def proposal_turn(p: str) -> str:
    """The suggestion as the conversation remembers it."""
    return f"I suggested: {p}"


def words_for(settled: str, turns: Sequence[talk.Turn]) -> str:
    """What the revision is given for the note (``Note.words``, which the
    request writes as "The writer says: …"): the writer's own words (which
    outrank the proposal), then what was settled."""
    said = [w for w in talk.writer_words(turns) if not _only_move(w)]
    out = " / ".join(said)
    if settled.strip():
        out = (out + "; " if out else "") + "settled in the talk: " + settled.strip()
    return out


def _only_move(text: str) -> bool:
    """A reply that only says what to do with the note ("yes", "do it"),
    with nothing about how: not kept as the writer's words."""
    import re
    return bool(re.match(r"(?i)^\s*(yes|yeah|yep|ok|okay|sure|do it|do that|go ahead|fix it|"
                         r"agreed|right|please|use it|next)\s*[.!]?\s*$", text or ""))

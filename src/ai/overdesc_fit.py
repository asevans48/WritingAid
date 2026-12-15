"""Overly descriptive statements, fitted to the model (piece X.10).

Before X.10 the passage check asked for 1,400 tokens and the chapter check
for 1,200 whatever the model, and the chapter check sent the chapter's
first 12,000 characters (``text[:12000]``): a 4,096-token model refused
both, and a long chapter's end was never seen and never said.

Here (``review_passage`` and ``review_chapter`` call :func:`passage` and
:func:`chapter`):

* the reply is planned (``request_budget``); the old figure is kept when the
  request fits with it (``want``), so a roomy model is asked exactly as
  before;
* the passage check's notes (the voice, the style sheet, the taste, the
  characters) shrink first, then the scene around the passage (the text
  before keeps its end, the text after its opening); the numbered
  sentences shrink last, from their end, and the result says how many were
  read;
* the chapter check sends the whole chapter when the room allows (its
  opening and its end when not, and says so) and the candidates are never
  cut;
* the sentence about what was read goes in ``Review.note``, shown beside
  the result.

The prompt's words are unchanged (X.13). No Qt here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Sequence

from src.ai import check_room
from src.ai import context_budget as cb
from src.ai import request_budget as rb

TASK = "overly descriptive"
#: X2: the requests before X.10, for comparison.
OLD_WAY = False
PASSAGE_WANT, CHAPTER_WANT = 1400, 1200
OLD_EXCERPT = 12000
#: Words a judged sentence takes: the statement, the verdict, a WHY line and
#: (when overly descriptive) two expansions.
PER_JUDGED = 90
#: The chapter check writes no expansions: the statement, the verdict and
#: a WHY line.
PER_JUDGED_CHAPTER = 45
LEAST_WORDS = 300

_NOTES = ("THE AUTHOR'S VOICE", "STYLE SHEET", "THE AUTHOR'S TASTE",
          "CHARACTERS IN THIS PASSAGE")


@dataclass
class Sent:
    prompt: str
    max_tokens: int
    note: str = ""


def _reply(judged: int, per: int = PER_JUDGED) -> rb.Reply:
    return rb.Reply(words=max(LEAST_WORDS, min(1000, per * max(1, judged))))


def _section(prompt: str, title: str) -> str:
    """The body of ``=== TITLE ===`` in ``prompt`` (up to the next section)."""
    head = f"=== {title} ===\n"
    i = prompt.find(head)
    if i < 0:
        return ""
    i += len(head)
    j = prompt.find("\n\n=== ", i)
    return prompt[i:j if j >= 0 else len(prompt)]


def _numbered(prompt: str) -> str:
    return _section(prompt, "THE PASSAGE, SENTENCE BY SENTENCE")


def _read(shaped: Any, total: int) -> str:
    """How many of the numbered sentences went in."""
    sent = _numbered(shaped.prompt)
    n = sum(1 for line in sent.split("\n") if line.startswith("["))
    if total and n < total:
        return f"judged the first {n} of the passage's {total} sentences"
    return ""


def _left(shaped: Any, skip: str) -> List[str]:
    """The parts left out or shortened, by plain name; ``skip`` (the words
    asked about) is said by the read sentence instead."""
    from src.ai.report_fit import _plain
    return [_plain(x) for x in shaped.left_out if not x.startswith(skip)]


def _line(left: List[str], read: str = "") -> str:
    bits = [b for b in (read, ("left out " + "; ".join(left)) if left else "") if b]
    if not bits:
        return ""
    return check_room.read_line(" and ".join(bits))


def passage(llm: Any, ctx: Any, prompt: str, sentences: Sequence[str], judged: int,
            system: str) -> Sent:
    """The passage check's request, fitted."""
    if OLD_WAY:
        return Sent(prompt, PASSAGE_WANT)
    spans: List[check_room.Span] = []
    for title in _NOTES:
        body = _section(prompt, title)
        if body:
            spans.append(check_room.Span(body, cb.KNOWN, keep="start", label=title.lower()))
    scene = _section(prompt, "THE SCENE (already written — the passage is marked)")
    if scene:
        mark = scene.find("⟦PASSAGE START⟧")
        end = scene.find("⟦PASSAGE END⟧")
        if mark > 0:
            spans.append(check_room.Span(scene[:mark], cb.WIDER, keep="end",
                                         label="the text before the passage"))
        if end >= 0 and end + len("⟦PASSAGE END⟧") < len(scene):
            spans.append(check_room.Span(scene[end + len("⟦PASSAGE END⟧"):], cb.WIDER,
                                         keep="start", label="the text after the passage"))
    numbered = _numbered(prompt)
    if numbered:
        spans.append(check_room.Span(numbered, cb.WORDS, keep="start", label="the passage",
                                     items=numbered.split("\n"), joiner="\n"))
    try:
        shaped = check_room.fit_prompt(llm, TASK, _reply(judged), prompt, spans,
                                       system=system, want=PASSAGE_WANT)
    except Exception as e:                                  # noqa: BLE001
        print(f"[overdescription fit] {e}")
        return Sent(prompt, PASSAGE_WANT)
    if not shaped.changed:
        return Sent(prompt, shaped.max_tokens,
                    check_room.reply_line(llm, shaped.budget.need, prompt, system))
    return Sent(shaped.prompt, shaped.max_tokens,
                _line(_left(shaped, "the passage"), _read(shaped, len(sentences))))


def excerpt(text: str, compact: bool) -> str:
    """The chapter the cloud check looks through: all of it now (it is
    fitted to the model when sent); the first 12,000 characters before."""
    if compact:
        return ""
    return text[:OLD_EXCERPT] if OLD_WAY else text


def chapter(llm: Any, prompt: str, excerpt_text: str, judged: int, system: str) -> Sent:
    """The chapter check's request, fitted: the chapter keeps its opening and
    its end; the candidates and the format are never cut."""
    if OLD_WAY:
        return Sent(prompt, CHAPTER_WANT)
    spans = []
    body = excerpt_text.strip()
    if body:
        spans.append(check_room.Span(body, cb.WORDS, keep="ends", label="the chapter"))
    voice = _section(prompt, "THE AUTHOR'S VOICE")
    if voice:
        spans.insert(0, check_room.Span(voice, cb.KNOWN, keep="start", label="the voice"))
    try:
        shaped = check_room.fit_prompt(llm, TASK, _reply(judged, PER_JUDGED_CHAPTER), prompt,
                                       spans, system=system, want=CHAPTER_WANT)
    except Exception as e:                                  # noqa: BLE001
        print(f"[overdescription fit] {e}")
        return Sent(prompt, CHAPTER_WANT)
    if not shaped.changed:
        return Sent(prompt, shaped.max_tokens,
                    check_room.reply_line(llm, shaped.budget.need, prompt, system))
    read = ""
    total = len(body.split())
    if body:
        kept = _section(shaped.prompt, "THE CHAPTER (look here for other statements too)")
        n = len(kept.split()) if kept else 0
        if n < total:
            read = (f"looked through {n:,} of the text's {total:,} words (its opening and "
                    "its end) for other statements" if n else
                    "judged the word scan's candidates without the rest of the text")
    return Sent(shaped.prompt, shaped.max_tokens, _line(_left(shaped, "the chapter"), read))


def note_of(sent: Sent, cut: bool, got: int) -> str:
    """The sentence for ``Review.note``."""
    lines = [sent.note]
    if cut:
        lines.append(check_room.REPLY_CUT.format(got=got or sent.max_tokens))
    return " ".join(x for x in lines if x)


def ask(llm: Any, sent: Sent, system: str, temperature: float) -> check_room.Asked:
    if OLD_WAY:
        return check_room.Asked(llm.generate_text(sent.prompt, system,
                                                  max_tokens=sent.max_tokens,
                                                  temperature=temperature) or "")
    return check_room.ask(llm, sent.prompt, system, sent.max_tokens, temperature=temperature)


def whole_blocks(raw: str, cut: bool) -> str:
    """A cut reply's last block is not a whole judgement: dropped."""
    if not cut:
        return raw
    i = raw.rfind("STATEMENT")
    return raw[:i] if i > 0 else raw

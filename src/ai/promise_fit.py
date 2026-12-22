"""The promise check, fitted to the model (piece X.10, item 4; finding P7's
neighbour).

Before X.10 the check (``PromiseChecker.check_chapter``, the Analyze
window's Promises and the Critique's promise check) sent the chapter's
first 6,000 characters, whatever the chapter's length and the model's
room, and every character's card, and asked for 2,000 tokens. Here:

* the chapter is the words asked about, **whole** when the room allows,
  else its opening and close, and the result's summary says what was read;
* the character cards are items, those the chapter names first, and only
  as many as the room holds (each still capped at its own 200 characters);
* the plot outline and the earlier chapters' summary shrink before the
  chapter does;
* the reply is planned first (2,000 tokens as before when the model can
  give them); a reply cut at the model's limit is carried on, and when it
  is still cut the summary says so, so a cut answer is never read as a
  whole one.

The prompt's words are unchanged (X.13). No Qt here.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.ai import check_room
from src.ai import context_budget as cb
from src.ai import request_budget as rb

TASK = "promise check"
#: X2: the check before X.10 (the first 6,000 characters), for comparison.
OLD_WAY = False
OLD_CHARS = 6000
WANT = 2000
#: The answer: up to a few violations and inconsistencies with quotes, and
#: the four assessment lines.
REPLY = rb.Reply(words=500, format=rb.report_format(500))


def chapter(text: str) -> str:
    """The chapter as it goes into the prompt (all of it; :func:`check` fits)."""
    return (text or "")[:OLD_CHARS] if OLD_WAY else (text or "")


def _card_blocks(characters_text: str, characters: List[Dict[str, Any]],
                 chapter_text: str) -> Optional[List[str]]:
    """The cards as items (blank-line separated, as ``_format_characters``
    writes them), those the chapter names first; None when they cannot be
    told apart."""
    blocks = [b for b in characters_text.split("\n\n")]
    names = [str(c.get("name", "") or "") for c in characters]
    if len(blocks) < len(names) or not names:
        return None
    first = check_room.named_first(blocks[:len(names)], chapter_text, names)
    return first + blocks[len(names):]


def check(checker: Any, llm: Any, prompt: str, chapter_title: str, chapter_text: str,
          characters_text: str, characters: List[Dict[str, Any]],
          plot_outline: str = "", previous: str = "") -> Any:
    """Send the check's ``prompt`` fitted to ``llm`` and read the answer
    (``checker._parse_check_result``); the summary says when not all of the
    chapter was read or the answer was cut."""
    system = checker.PROMISE_CHECK_SYSTEM
    from src.ai import analysis_words                        # S.11: the standard
    if system == analysis_words.SYSTEMS["promises"]:
        system = analysis_words.system("promises", llm)
    prompt = analysis_words.prompt(None, prompt, chapter_text)
    if OLD_WAY:
        response = llm.generate_text(prompt, system, max_tokens=WANT, temperature=0.3)
        return checker._parse_check_result(response, chapter_title)
    spans = []
    items = _card_blocks(characters_text, characters, chapter_text) if characters else None
    if characters_text:
        spans.append(check_room.Span(characters_text, cb.KNOWN, label="the character cards",
                                     items=items, joiner="\n\n"))
    if plot_outline:
        spans.append(check_room.Span(plot_outline, cb.KNOWN, keep="start",
                                     label="the plot outline"))
    if previous:
        spans.append(check_room.Span(previous, cb.WIDER, keep="end",
                                     label="the earlier chapters' summary"))
    if chapter_text:
        spans.append(check_room.Span(chapter_text, cb.WORDS, keep="ends", label="the chapter"))
    shaped = check_room.fit_prompt(llm, TASK, REPLY, prompt, spans, system=system, want=WANT)
    sent = shaped.prompt if shaped.changed and shaped.fits else prompt
    response = llm.generate_text(sent, system, max_tokens=shaped.max_tokens, temperature=0.3)
    text = response if isinstance(response, str) else str(response or "")
    cut = ""
    if not text.startswith("Error generating text:"):
        from src.ai import model_room
        need = shaped.budget.need
        got = check_room.held(llm, shaped.max_tokens, sent, system)
        finish = model_room.finish_of(llm)
        if finish == "length" or (got < need and not finish and model_room.looks_cut(text)):
            try:
                text, _r, still = model_room.carry_on(llm, sent, system, text, temperature=0.3,
                                                      max_tokens=got or shaped.max_tokens,
                                                      finish=finish)
            except Exception as e:                          # noqa: BLE001
                print(f"[promise fit] carrying on: {e}")
                still = True
            if still:
                cut = check_room.REPLY_CUT.format(got=got or shaped.max_tokens)
    result = checker._parse_check_result(text, chapter_title)
    lines = []
    if shaped.changed and shaped.fits:
        if shaped.read:
            lines.append(check_room.read_line(shaped.read))
        left = [x for x in shaped.left_out if not x.startswith("the chapter ")]
        if left:
            lines.append("Left out to fit the model: " + "; ".join(left) + ".")
    if cut:
        lines.append(cut)
    if lines and result is not None:
        result.summary = " ".join(x for x in [(result.summary or "").strip()] + lines if x)
    return result

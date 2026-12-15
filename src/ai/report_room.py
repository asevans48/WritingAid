"""The critique reports' reply, sized by what they are asked for (piece X.3,
finding B1).

The eight reports of the Critique tab (pacing, voice, tension, plot,
dialogue, style, canon, grammar) tell the model "Keep it under 700 words"
(800 for two) and were given 900 tokens. 700 words is more than 900 tokens,
and the part the app reads back, the next revision pass, comes last, so it
was the part cut.

:func:`narrate` (one call line in ``_BaseAnalyzer._narrate``) reads the
words the prompt asks for, asks for the reply they need
(``request_budget``: the words in the model's own tokens, the report's
marks, a tenth more), held to the model's longest reply and half its
context. When that is not enough for this model, a cut reply is carried on
from where it stopped (``model_room.carry_on``), and a report still
unfinished says so in its last line, naming Settings ▸ Task Routing.
A prompt with no word limit keeps the report's own figure, as before.

The prompt is never changed here. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Optional

from src.ai import model_room
from src.ai import request_budget as rb

TASK = "critique report"
_WORDS = re.compile(r"Keep (?:it )?under ([\d,]+) words", re.I)


def words_asked(prompt: str) -> int:
    """The words the prompt's last "Keep (it) under N words" asks for; 0
    when it names none."""
    found = _WORDS.findall(prompt or "")
    if not found:
        return 0
    try:
        return int(found[-1].replace(",", ""))
    except ValueError:
        return 0


def reply_for(prompt: str) -> Optional[rb.Reply]:
    words = words_asked(prompt)
    if not words:
        return None
    return rb.Reply(words=words, format=rb.report_format(words))


def unfinished_line(tokens: int) -> str:
    return (f"*(The model stopped at its longest reply, {tokens:,} tokens, before the report "
            "was finished. A model with a longer reply, in Settings ▸ Task Routing, gives the "
            "whole report.)*")


def narrate(analyzer: Any, llm: Any, prompt: str, system: str) -> str:
    """The report's narrative for ``prompt``: asked for with the reply its
    words need, carried on when cut and the model cannot give it whole.
    X.10: the prompt is fitted to the model first (``report_fit.fit``), and
    the report ends with a line when not all of the chapter was read."""
    from src.ai import report_fit
    prompt = report_fit.fit(analyzer, llm, prompt, system)
    section = getattr(analyzer, "_section", None)
    if section is not None and getattr(section, "prompt", None) is not None:
        section.prompt = prompt                     # what was sent, for the rated rows
    text = _narrate(analyzer, llm, prompt, system)
    return report_fit.append(text, report_fit.said(analyzer))


def _narrate(analyzer: Any, llm: Any, prompt: str, system: str) -> str:
    reply = reply_for(prompt)
    if reply is None:
        from src.ai import report_fit
        if report_fit.canon_items(analyzer) is None:
            return analyzer._generate(llm, prompt, system, analyzer.max_tokens)
        reply = report_fit.reply_of(analyzer, prompt)      # X.10: by the characters or elements
        budget = rb.plan(llm, TASK, reply)
        tokens = max(budget.reply_tokens, min(int(analyzer.max_tokens or 0),
                                              rb.output_limit(llm) or int(analyzer.max_tokens or 0)))
    else:
        budget = rb.plan(llm, TASK, reply)
        tokens = budget.reply_tokens
    text = analyzer._generate(llm, prompt, system, tokens)
    finish = model_room.finish_of(llm)
    short = not budget.enough or not budget.fits(prompt, system)
    if not (finish == "length" or (short and not finish and model_room.looks_cut(text))):
        return text
    temperature = 0.3 if getattr(analyzer, "compact", False) else 0.5
    try:
        text, _rounds, still = model_room.carry_on(llm, prompt, system, text,
                                                   temperature=temperature,
                                                   max_tokens=tokens, finish=finish)
    except Exception as e:                                  # noqa: BLE001
        print(f"[report room] carrying on: {e}")
        still = True
    if still:
        text = (text.rstrip() + "\n\n" + unfinished_line(tokens)).strip()
    return text

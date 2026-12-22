"""The Analyze ▾ reports, fitted to the model (piece X.10, item 5).

Before X.10 the four reports with their own prompt (Prose profile fit,
Character check, Plot vs plan, Writing hints) read a chapter of over 3,000
words as its first 1,500 and last 500 words whatever the model, sent every
character card and the whole story plan, and asked for 2,048 tokens. The
note in the prompt said what was sampled; the report did not. Here:

* the chapter is read **whole** when the room allows, else its opening and
  close, and the prompt's note and the report's last line say how much;
* the records are items, most relevant first (the characters the chapter
  names; the plan's own parts in order), and only as many as the room
  holds;
* the reply is by the report's sections (``## …`` in the prompt), the old
  2,048 when the model can give it; a reply cut at the model's longest is
  carried on, and said when still cut.

The prompts' words are unchanged (X.13). No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, List, Optional

from src.ai import analysis_prompts as prompts
from src.ai import check_room
from src.ai import context_budget as cb
from src.ai import request_budget as rb

TASK = "analysis report"
#: X2: the sample before X.10, for comparison.
OLD_WAY = False
#: Tokens a section of the answer takes (a paragraph or a short list with
#: a quote).
PER_SECTION = 120
#: Writing hints has three sections, one of them five to eight hints long.
LEAST_SECTIONS = 6


def build(analyzer: Any, text: str) -> Optional[str]:
    """The report's prompt with the whole chapter in it."""
    prompts._whole.on = not OLD_WAY
    try:
        from src.ai import analysis_words                    # S.11: the kind's words
        return analysis_words.prompt(getattr(analyzer, "project", None),
                                     analyzer.prompt(text), text)
    finally:
        prompts._whole.on = False


def reply(prompt: str) -> rb.Reply:
    sections = len(re.findall(r"(?m)^## ", prompt or ""))
    return rb.Reply(per_item=PER_SECTION, items=max(sections, LEAST_SECTIONS))


def _spans(analyzer: Any, prompt: str, text: str) -> List[check_room.Span]:
    project = getattr(analyzer, "project", None)
    chapter = getattr(analyzer, "_chapter", None)
    spans: List[check_room.Span] = []
    rt = getattr(getattr(analyzer, "report_type", None), "value", "")
    try:
        if rt == "character_check":
            cards = prompts.character_context(project)
            if cards:
                names = [c.name for c in project.characters]
                blocks = cards.split("\n\n")
                items = check_room.named_first(blocks, text, names) \
                    if len(blocks) == len(names) else blocks
                spans.append(check_room.Span(cards, cb.KNOWN, label="the character profiles",
                                             items=items, joiner="\n\n"))
        elif rt == "plot_plan":
            plan = prompts.plot_context(project)
            if plan:
                spans.append(check_room.Span(plan, cb.KNOWN, label="the story plan",
                                             items=plan.split("\n\n"), joiner="\n\n"))
        if rt in ("plot_plan", "hints"):
            cp = prompts.chapter_plan_context(chapter)
            if cp:
                spans.append(check_room.Span(cp, cb.KNOWN, keep="start",
                                             label="the chapter plan"))
    except Exception as e:                                  # noqa: BLE001
        print(f"[analysis fit] records: {e}")
    if text:
        spans.append(check_room.Span(text, cb.WORDS, keep="ends", label="the chapter"))
    at = {id(s): prompt.find(s.text) for s in spans}
    return sorted([s for s in spans if at[id(s)] >= 0], key=lambda s: at[id(s)])


_READ = re.compile(r"read the first ([\d,]+) and last ([\d,]+) of ([\d,]+) words")


def _note(prompt: str, text: str, read: str) -> str:
    """The prompt's "(N words)" note made true: the sample's own words, as
    before X.10 ("Analyzed sample: first … + last … of … words")."""
    m = _READ.search(read or "")
    if not m:
        return prompt
    total = len(text.split())
    first, last = m.group(1).replace(",", ""), m.group(2).replace(",", "")
    return prompt.replace(f"({total} words)",
                          f"(Analyzed sample: first {first} + last {last} of {total} words)", 1)


def ask(analyzer: Any, text: str, section: Any, llm: Any) -> Optional[str]:
    """The report's narrative (None when it has nothing to check against);
    ``section.prompt`` is what was sent."""
    from src.ai import analysis_words, model_room
    if OLD_WAY:
        prompt = analyzer.prompt(text)
        if prompt is None:
            return None
        section.prompt = prompt
        return analyzer._generate(llm, prompt, analyzer.system, analyzer.max_tokens)
    prompt = build(analyzer, text)
    if prompt is None:
        return None
    system = analysis_words.report_system(analyzer)         # S.11: the bank and the house rules
    want = int(getattr(analyzer, "max_tokens", 2048) or 2048)
    shaped = check_room.fit_prompt(llm, TASK, reply(prompt), prompt,
                                   _spans(analyzer, prompt, text), system=system, want=want)
    sent, read, left = prompt, "", []
    if shaped.changed and shaped.fits:
        sent = _note(re.sub(r"\n{3,}", "\n\n", shaped.prompt), text, shaped.read)
        read = shaped.read
        left = [x for x in shaped.left_out if not x.startswith("the chapter ")]
    section.prompt = sent
    tokens = shaped.max_tokens
    out = analyzer._generate(llm, sent, system, tokens)
    finish = model_room.finish_of(llm)
    short = check_room.held(llm, tokens, sent, system) < shaped.budget.need
    lines: List[str] = []
    if finish == "length" or (short and not finish and model_room.looks_cut(out)):
        try:
            out, _r, still = model_room.carry_on(
                llm, sent, system, out, temperature=0.3 if analyzer.compact else 0.5,
                max_tokens=tokens, finish=finish)
        except Exception as e:                              # noqa: BLE001
            print(f"[analysis fit] carrying on: {e}")
            still = True
        if still:
            lines.append(f"*({check_room.REPLY_CUT.format(got=tokens)})*")
    if read or left:
        bits = ([f"it {read}"] if read else []) + \
               (["left out " + "; ".join(left)] if left else [])
        lines.insert(0, "*(To fit the model, " + " and ".join(bits) + ". A model with more "
                     "room, in Settings ▸ Task Routing, reads it whole.)*")
    for line in lines:
        out = ((out or "").rstrip() + "\n\n" + line).strip()
    return out

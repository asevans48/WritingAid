"""The Critique tab's reports, fitted to the model (piece X.10, findings B1,
B10, B17).

Before X.10 each report read the chapter's first 2,500 words (1,200 on a
small model; up to 12,000 on a large one, whatever its window), its
"manuscript context" was cut to 500 or 1,200 characters (which dropped the
characters and the chapter's position, built last), and nothing told the
writer what was read. Here, through three call lines in
``chapter_analysis_agent.py`` (over 3,000 lines) and ``report_room``:

* :func:`excerpt`: the chapter is the words asked about, read **whole**
  when the room allows; the label in the prompt says what was sent
  (:func:`label`), and the report's last line says when it was not all
  (:func:`said`);
* :func:`context_block`: the shared context as parts of its own: the
  manuscript context's position lines and characters before its long
  free-text fields, the story's promises once (the plot anchor lists them;
  the Plot report lists them itself), and what was found as items, sized
  by the room (its old figure stays as a ceiling);
* :func:`fit`: the request as ranked parts (``check_room``): what was
  found and the wider story shrink first, the chapter last, keeping its
  opening and close. A request that fits is sent as built;
* the Character and Worldbuilding reports ask for a reply by how many
  characters or elements they cover (:func:`reply_of`); when the model's
  longest reply is less, the report is carried on (``report_room``) and the
  repair pass still finds its tagged lines. A small model is asked about
  each in turn, as before, and the report now says so (:data:`COMPACT_LINE`).

No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, List, Optional, Sequence, Tuple

from src.ai import check_room
from src.ai import context_budget as cb
from src.ai import critique_prompts, prompt_standard
from src.ai import request_budget as rb

TASK = "critique report"
#: The most of the manuscript context and of what was found that is
#: useful, in characters (ceilings, never promises; X5). The manuscript
#: context's old cut (500 or 1,200) dropped its characters; what was found
#: keeps its old figures.
CONTEXT_MOST = 4000
FOUND_MOST = (800, 1500)
#: X2: the gathering before X.10, kept reachable for comparison until X.14.
OLD_WAY = False
_LABEL = re.compile(r"CHAPTER TEXT \(first ([\d,]+) words\):")

#: The manuscript context's lines, most useful first (B17).
_POSITION = ("Chapter ", "Previous chapter", "Next chapter")
_FIRST = ("Characters:",)
_PROMISES = ("Story Promises:",)


# ── The chapter ──────────────────────────────────────────────────────

def excerpt(analyzer: Any, text: str, words: int = 2500) -> str:
    """The chapter for a report's prompt: all of it, its words joined as
    before. :func:`fit` shortens it, by its opening and close, only when
    the model cannot take it whole."""
    if OLD_WAY:
        return old_excerpt(analyzer, text, words)
    tokens = (text or "").split()
    whole = " ".join(tokens)
    analyzer._x10_chapter = (whole, len(tokens), int(words or 0))
    analyzer._x10_read = ""
    return whole


def old_excerpt(analyzer: Any, text: str, words: int = 2500) -> str:
    """The excerpt before X.10: the first ``words`` (1,200 on a small model;
    up to 12,000 on a large one), the rest named in a line."""
    limit = min(words, 1200) if getattr(analyzer, "compact", False) else words
    from src.ai import context_plan
    limit = context_plan.excerpt_words(getattr(analyzer, "_llm", None), limit)
    tokens = (text or "").split()
    clipped = " ".join(tokens[:limit])
    if len(tokens) > limit:
        clipped += f"\n[… excerpt ends; chapter continues for {len(tokens) - limit} more words]"
    analyzer._x10_chapter = None
    return clipped


def label(prompt: str, total: int, read: str) -> str:
    """The prompt with its "CHAPTER TEXT (first N words):" line made true:
    unchanged when the chapter is N words or fewer and was read whole."""
    def swap(m: "re.Match") -> str:
        n = int(m.group(1).replace(",", ""))
        if read:
            return f"CHAPTER TEXT ({read[len('read '):] if read.startswith('read ') else read}):"
        if total > n:
            return f"CHAPTER TEXT (all {total:,} words):"
        from src.ai import prompt_mends            # X.13 (P8): the real figure, whatever it is
        if total and prompt_mends.on("true_figures"):
            return f"CHAPTER TEXT (all {total:,} words):"
        return m.group(0)
    return _LABEL.sub(swap, prompt, count=1)


# ── The shared context ───────────────────────────────────────────────

def _blocks(text: str) -> List[str]:
    """The manuscript context's blocks: a heading line with the lines under
    it ("- …", indented) kept together."""
    out: List[str] = []
    for line in (text or "").strip().split("\n"):
        if out and (line.startswith(("-", " ", "\t", "•")) or not line.strip()):
            out[-1] += "\n" + line
        else:
            out.append(line)
    return [b.rstrip() for b in out if b.strip()]


def manuscript_items(analyzer: Any, manuscript_context: str) -> List[str]:
    """The manuscript context's blocks, most useful first: where the chapter
    sits, then the characters, then the rest as written; the promises left
    out when the plot anchor already lists them (B17), and only as many as
    :data:`CONTEXT_MOST` holds (whole blocks)."""
    blocks = _blocks(manuscript_context)
    sp = getattr(analyzer, "story_planning", None)
    if getattr(sp, "promises", None):
        blocks = [b for b in blocks if not b.startswith(_PROMISES)]
    first = [b for b in blocks if b.startswith(_POSITION)]
    second = [b for b in blocks if b.startswith(_FIRST)]
    rest = [b for b in blocks if b not in first and b not in second]
    out, used = [], 0
    for b in first + second + rest:
        if used + len(b) > CONTEXT_MOST and out:
            if len(b) > CONTEXT_MOST // 2:          # a long free-text field: its start
                room = CONTEXT_MOST - used
                if room > 200:
                    out.append(b[:room].rstrip() + "…")
                    used = CONTEXT_MOST
            continue
        out.append(b)
        used += len(b) + 1
    return out


def _found_items(rag_context: str) -> Tuple[List[str], str]:
    text = (rag_context or "").strip()
    if "\n\n" in text:
        return [b for b in text.split("\n\n") if b.strip()], "\n\n"
    return [b for b in text.split("\n") if b.strip()], "\n"


def _without_anchor_promises(block: str) -> str:
    """The plot anchor without its "Active promises" lines (the Plot report
    lists the promises itself)."""
    return re.sub(r"\nActive promises:\n(?:- [^\n]*(?:\n|$))+", "\n", block).rstrip()


def context_block(analyzer: Any, parts: List[str], manuscript_context: str,
                  rag_context: str) -> str:
    """The SHARED CONTEXT block (``_format_context_block``'s end): ``parts``
    as built, then the manuscript context and what was found, each a part
    the fitting can shorten. Remembered on the analyzer for :func:`fit`."""
    if OLD_WAY:
        from src.ai.chapter_analysis_agent import _truncate
        ms_cap, rag_cap = (500, 800) if getattr(analyzer, "compact", False) else (1200, 1500)
        if manuscript_context:
            parts.append("MANUSCRIPT CONTEXT:\n" + _truncate(manuscript_context, ms_cap))
        if rag_context:
            parts.append("RELEVANT BACKGROUND (from RAG):\n" + _truncate(rag_context, rag_cap))
        analyzer._x10_context = []
        return "\n\n".join(parts)
    parts = list(parts)
    pieces: List[check_room.Span] = []
    sp = getattr(analyzer, "story_planning", None)
    from src.ai.chapter_analysis_agent import ReportType
    if getattr(analyzer, "report_type", None) == ReportType.PLOT and getattr(sp, "promises", None):
        parts = [_without_anchor_promises(p) if p.startswith("PLOT ANCHOR:") else p
                 for p in parts]
    for p in parts:
        if p.startswith(("AUTHOR CONTEXT:", "PLOT ANCHOR:")):
            pieces.append(check_room.Span(p, cb.KNOWN, keep="start", label=_name(p)))
        elif p.startswith("SURROUNDING CHAPTERS:"):
            pieces.append(check_room.Span(p, cb.WIDER, keep="ends", label="the chapters around it"))
    from src.ai import subproject_uses; manuscript_context, others = subproject_uses.split_critique(manuscript_context)   # J.11
    if manuscript_context:
        items = manuscript_items(analyzer, manuscript_context)
        if items:
            head = "MANUSCRIPT CONTEXT:\n"
            block = head + "\n".join(items)
            parts.append(block)
            pieces.append(check_room.Span(block, cb.KNOWN, label="the manuscript context",
                                          items=items, head=head))
    if others:                                           # J.11: whole, shortened by its end
        parts.append(others)
        pieces.append(check_room.Span(others, cb.WIDER, keep="start",
                                      label="what the other subprojects hold"))
    if rag_context:
        cap = FOUND_MOST[0] if getattr(analyzer, "compact", False) else FOUND_MOST[1]
        from src.ai.chapter_analysis_agent import _truncate
        found = _truncate(rag_context, cap)
        head = "RELEVANT BACKGROUND (from RAG):\n"
        items, joiner = _found_items(found)
        block = head + found
        parts.append(block)
        pieces.append(check_room.Span(block, cb.KNOWN, label="what was found", items=items,
                                      joiner=joiner, head=head))
    analyzer._x10_context = pieces
    return "\n\n".join(parts)


def _name(block: str) -> str:
    return block.split(":", 1)[0].strip().lower()


# ── The request ──────────────────────────────────────────────────────

def reply_of(analyzer: Any, prompt: str) -> rb.Reply:
    from src.ai import report_room
    reply = report_room.reply_for(prompt)
    if reply is not None:
        return reply
    n = canon_items(analyzer)
    if n is not None:
        per, rest = canon_reply(analyzer)
        return rb.Reply(per_item=per, items=max(1, n), tokens=rest)
    return rb.Reply(tokens=int(getattr(analyzer, "max_tokens", 900) or 900))


def canon_items(analyzer: Any) -> Optional[int]:
    """How many characters or world elements the Character or Worldbuilding
    report writes about (None for any other report)."""
    from src.ai.chapter_analysis_agent import ReportType
    rt = getattr(analyzer, "report_type", None)
    if rt == ReportType.CHARACTER:
        return len(getattr(analyzer, "_appearing", None) or [])
    if rt == ReportType.WORLDBUILDING:
        return (len(getattr(analyzer, "_referenced", None) or [])
                + len(getattr(analyzer, "_new_candidates", None) or []))
    return None


#: Tokens a character's section takes (five bullets with a quote, and its
#: tagged lines), and the sections after (ensemble, new people, the
#: recommendations); a world element's lines, and the sections after.
CHARACTER_REPLY = (235, 340)
WORLD_REPLY = (70, 400)


def canon_reply(analyzer: Any) -> Tuple[int, int]:
    from src.ai.chapter_analysis_agent import ReportType
    if getattr(analyzer, "report_type", None) == ReportType.CHARACTER:
        return CHARACTER_REPLY
    return WORLD_REPLY


def _spans(analyzer: Any, prompt: str) -> List[check_room.Span]:
    spans = list(getattr(analyzer, "_x10_context", None) or [])
    chapter = getattr(analyzer, "_x10_chapter", None)
    if chapter and chapter[0]:
        spans.append(check_room.Span(chapter[0], cb.WORDS, keep="ends", label="the chapter"))
    at = {id(s): prompt.find(s.text) for s in spans}
    return sorted([s for s in spans if at[id(s)] >= 0], key=lambda s: at[id(s)])


def fit(analyzer: Any, llm: Any, prompt: str, system: str) -> str:
    """The report's prompt for ``llm``: as built when it fits with the reply
    the report needs; else its found context, wider story and records
    shortened, and the chapter's middle left out, last. The label says what
    was sent; :func:`said` the sentence for the report. Never raises."""
    analyzer._x10_read = ""
    analyzer._x10_left = []
    chapter = getattr(analyzer, "_x10_chapter", None)
    total = chapter[1] if chapter else 0
    if OLD_WAY:
        return prompt
    try:
        shaped = check_room.fit_prompt(llm, TASK, reply_of(analyzer, prompt), prompt,
                                       _spans(analyzer, prompt), system=system)
    except Exception as e:                                  # noqa: BLE001
        print(f"[report fit] {e}")
        return label(prompt, total, "")
    sent = shaped.prompt if shaped.changed and shaped.fits else prompt
    if sent is not prompt:
        sent = re.sub(r"\n{3,}", "\n\n", sent)            # a part left out leaves no gap
    read = shaped.read if shaped.changed and shaped.fits else ""
    left = [x for x in (shaped.left_out if shaped.changed and shaped.fits else [])
            if not x.startswith("the chapter")]
    analyzer._x10_read = read
    analyzer._x10_left = left
    return label(sent, total, read)


def said(analyzer: Any) -> str:
    """The report's last line when the chapter was not all read, or a part
    was left out to fit the model ("" otherwise)."""
    read = getattr(analyzer, "_x10_read", "") or ""
    left = getattr(analyzer, "_x10_left", None) or []
    bits = []
    if read:
        bits.append(f"it {read}")
    if left:
        bits.append("left out " + "; ".join(_plain(x) for x in left))
    if not bits:
        return ""
    return ("*(To fit the model, " + " and ".join(bits) + ". A model with more room, in "
            "Settings ▸ Task Routing, reads it whole.)*")


def _plain(what: str) -> str:
    """"the plot anchor (left out)" → "the plot anchor"; "x (0 of 12 kept, …)"
    → "x"."""
    what = re.sub(r" \((?:left out|0 of \d+ kept[^)]*)\)$", "", what)
    return what if what.startswith("the ") else "the " + what


def append(narrative: str, line: str) -> str:
    if not line:
        return narrative
    return ((narrative or "").rstrip() + "\n\n" + line).strip()


# ── The Character and Worldbuilding reports ───────────────────────────

#: A small model is asked about each character or element in turn, with
#: the passages where it appears (as before X.10); the report now says so.
COMPACT_LINE = ("*(The model read the passages where each one appears, not all of the "
                "text.)*")


def chapter_words(texts: Sequence[str]) -> int:
    return sum(len((t or "").split()) for t in texts)


# ── The overall summary (item 3) ─────────────────────────────────────

OVERALL_TASK = "critique overall summary"
#: "3-5 short paragraphs"; the reply asked before X.10 stays when it is more.
OVERALL_REPLY = rb.Reply(words=400)
OVERALL_WANT = 900


def _chapter_block(c: Any, short: bool) -> str:
    from src.ai.chapter_analysis_agent import _truncate
    sec_lines = []
    for s in c.sections:
        summary = (s.summary or "").strip()
        if summary:
            if short:
                summary = _truncate(re.split(r"(?<=[.!?])\s", summary, maxsplit=1)[0], 160)
            sec_lines.append(f"  - [{s.report_type.value}] {summary}")
        if not short:
            for issue in (s.major_issues or [])[:2]:
                sec_lines.append(f"      ! {_truncate(issue, 160)}")
    return (f"{prompt_standard.words(None, 'Chapter:')} {c.chapter_title} "
            f"({c.word_count:,} words)\n"
            + ("\n".join(sec_lines) if sec_lines else "  (no sections)"))


def overall_prompt(report: Any, blocks: Sequence[str]) -> str:
    body = "\n\n".join(blocks)
    genre = prompt_standard.line(None, f"Genre profile: {report.genre.name}")
    head = """
A multi-chapter critique was run with these per-section summaries.
""".lstrip()
    tail = """
Write a single overall summary (3-5 short paragraphs) that:
- Names the manuscript-level pattern across these chapters.
- Calls out cross-chapter strengths.
- Flags cross-chapter risks (recurring weaknesses, drift).
- Recommends a prioritized revision pass.
Be specific; do not generalize beyond the data above.
""".strip()
    say = prompt_standard.words
    return (f"{say(None, head)}{genre} — {report.genre.notes}\n\n{body}\n\n"
            f"{say(None, tail)}").strip()


#: S.10: the text is in the prompt bank (``critique.overall``).
OVERALL_SYSTEM = critique_prompts.SYSTEMS["overall"]


def overall(orchestrator: Any, report: Any) -> str:
    """The rollup across **every** chapter's report (before X.10: the first
    eight, silently). Their summaries and two issues each when they fit; the
    summaries alone, each to its first sentence, when not; then as many
    chapters as fit, said. A cut reply is carried on, and said."""
    from src.ai import check_room
    from src.ai.chapter_analysis_agent import is_local_llm
    llm = orchestrator.primary_llm
    chapters = list(report.chapters)
    if OLD_WAY:
        chapters = chapters[:8]
    full = [_chapter_block(c, False) for c in chapters]
    system = prompt_standard.rules(                          # S.10: the standard
        prompt_standard.words(None, prompt_standard.bank("critique.overall", llm)),
        "critique", llm)
    prompt = overall_prompt(report, full)
    said_bits: List[str] = []
    shaped = check_room.fit_prompt(llm, OVERALL_TASK, OVERALL_REPLY, prompt, [],
                                   system=system, want=OVERALL_WANT)
    if not OLD_WAY and not shaped.fits:
        short = [_chapter_block(c, True) for c in chapters]
        body = "\n\n".join(short)
        prompt = overall_prompt(report, short)
        shaped = check_room.fit_prompt(
            llm, OVERALL_TASK, OVERALL_REPLY, prompt,
            [check_room.Span(body, cb.KNOWN, label="the chapters' reports", items=short,
                             joiner="\n\n")],
            system=system, want=OVERALL_WANT)
        kept = len(short)
        if shaped.changed:
            m = re.search(r"(\d+) of (\d+) kept", " ".join(shaped.left_out))
            kept = int(m.group(1)) if m else (0 if shaped.left_out else kept)
        said_bits.append("it was given each chapter's report summaries only"
                         if kept == len(short) else
                         f"it was given the report summaries of {kept} of {len(short)} chapters")
        prompt = shaped.prompt if shaped.changed else prompt
    orchestrator._overall_prompt, orchestrator._overall_system = prompt, system
    temperature = 0.3 if is_local_llm(llm) else 0.5
    try:
        got = check_room.ask(llm, prompt, system, shaped.max_tokens,
                             temperature=temperature, carry=True, need=shaped.budget.need)
    except Exception as e:                                  # noqa: BLE001
        return f"(overall summary unavailable: {e})"
    text = got.text.strip()
    if said_bits:
        text = append(text, "*(To fit the model, " + "; ".join(said_bits) + ". A model with "
                      "more room, in Settings ▸ Task Routing, reads them all.)*")
    if got.cut:
        text = append(text, f"*({got.line})*")
    return text

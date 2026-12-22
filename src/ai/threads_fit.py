"""Loose threads, fitted to the model (piece X.10, item 7, finding B4).

Before X.10 the book check's *Loose threads* sent the reverse outline cut
to 14,000 characters: on a long book that first dropped every setup and
payoff line (keeping the scene lines), then cut the outline's end, so the
payoffs the model was asked to find were not there and setups paid off
late were reported as loose. It asked for 500 tokens whatever the number
of setups, and followed only the first 40 setups.

Here (``editor.loose_threads`` calls :func:`ask`):

* the outline keeps every chapter's heading, setup and payoff lines; the
  scene lines are shortened first, then left out, then the change lines;
  the end of the book is never dropped;
* when even that does not fit the model, the book is read in parts (runs
  of chapters, each fitting); each setup is asked about in every part from
  its own chapter on, and is loose only when no part pays it off;
* every setup is followed, in groups the model's reply can answer (the
  reply is planned: a line for each setup in the group);
* a request that fits is the request before, but for its reply.

The prompt's words are unchanged (X.13). No Qt here.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import context_budget as cb
from src.ai import request_budget as rb

TASK = "loose threads"
#: X2: the request before X.10, for comparison.
OLD_WAY = False
OLD_CHARS, OLD_SETUPS, OLD_REPLY = 14000, 40, 500
#: The words of one answer line ("number | what a reader is left waiting
#: for, under 20 words").
LINE_WORDS = 22
#: Scene lines are first cut to this many characters, then left out.
SCENE_CHARS = (160, 80)


def prompt(outline: str, listing: str) -> str:
    from src.ai.reading_kind import words           # S.17: the kind's words (``kind_readings``)
    return (f"OUTLINE OF THE BOOK:\n{outline}\n\n"
            f"{words(None, 'SETUPS, with the chapter each appears in:')}\n{listing}\n\n"
            "Which of these setups does the rest of the outline never pay off, answer or "
            "return to? A setup that is paid off, even partly, is not listed. One line "
            "each, or the single word NONE:\n"
            "number | what a reader is left waiting for, under 20 words")


def _block(ch: Any, d: Dict[str, Any], scene_chars: Optional[int], changes: bool) -> str:
    """One chapter's lines, as ``chapter_digest.outline`` writes them;
    ``scene_chars``: None for whole scene lines, 0 to leave them out."""
    from src.ai.chapter_digest import title_of
    lines = [f"## {title_of(ch)} (reader's pull {(d.get('reader') or {}).get('pull', '?')}/5)"]
    for s in d.get("scenes", []):
        if scene_chars == 0:
            break
        line = (f"- [{s.get('pov') or '?'}] {s.get('what', '')}"
                + (f" → {s['purpose']}" if s.get("purpose") else " → (changes nothing)"))
        if scene_chars and len(line) > scene_chars:
            line = line[:scene_chars - 1].rstrip() + "…"
        lines.append(line)
    if changes:
        for c in d.get("changes", []):
            lines.append(f"  change: {c['who']}: {c['how']}")
    for s in d.get("setups", []):
        lines.append(f"  setup: {s['what']}")
    for s in d.get("payoffs", []):
        lines.append(f"  payoff: {s['what']}")
    return "\n".join(lines)


def outline(current: Sequence[Tuple[Any, Dict[str, Any]]], scene_chars: Optional[int] = None,
            changes: bool = True) -> str:
    return "\n\n".join(_block(ch, d, scene_chars, changes) for ch, d in current)


#: The outline's forms, fullest first: whole; scene lines shortened twice;
#: no scene lines; no change lines either.
FORMS = ((None, True), (SCENE_CHARS[0], True), (SCENE_CHARS[1], True), (0, True), (0, False))


def _reply(n: int) -> rb.Reply:
    return rb.Reply(words=LINE_WORDS * max(1, n))


def _group_size(llm: Any, count: int) -> int:
    """How many setups one reply can answer (a line each), at most all."""
    n = count
    while n > 1 and not rb.plan(llm, TASK, _reply(n)).enough:
        n = max(1, n * 3 // 4)
    return n


def _fits(llm: Any, text: str, system: str, reply_tokens: int) -> bool:
    return cb.count_messages(llm, text, system, None) <= cb.room(llm, reply_tokens)


def plan(llm: Any, current: Sequence[Tuple[Any, Dict[str, Any]]],
         setups: Sequence[Tuple[Any, Dict[str, Any]]], system: str
         ) -> List[Tuple[str, List[int], int, str]]:
    """The requests: (prompt, the setups' indexes in ``setups``, the reply's
    tokens, what the outline was in it: "" for whole). Never empty when
    there are setups."""
    from src.ai.chapter_digest import title_of
    size = _group_size(llm, len(setups))
    groups = [list(range(i, min(len(setups), i + size))) for i in range(0, len(setups), size)]
    order = {ch.id: k for k, (ch, _d) in enumerate(current)}

    def listing(idx: Sequence[int]) -> str:
        return "\n".join(f"{n}. [{title_of(setups[i][0])}] {setups[i][1]['what']}"
                         for n, i in enumerate(idx, 1))

    out: List[Tuple[str, List[int], int, str]] = []
    for idx in groups:
        budget = rb.plan(llm, TASK, _reply(len(idx)))
        tokens = max(OLD_REPLY, budget.reply_tokens)
        form, sent = None, ""
        for k, (scene_chars, changes) in enumerate(FORMS):
            text = prompt(outline(current, scene_chars, changes), listing(idx))
            if _fits(llm, text, system, tokens):
                form = k
                sent = text
                break
        if form is not None:
            said = ["", "the scene lines shortened", "the scene lines shortened",
                    "only the setups and payoffs (and what changes)",
                    "only the setups and payoffs"][form]
            out.append((sent, idx, tokens, said))
            continue
        # even the setups and payoffs alone do not fit: runs of chapters
        first = min(order.get(setups[i][0].id, 0) for i in idx)
        k = first
        while k < len(current):
            j = k + 1
            while j < len(current) and _fits(llm, prompt(outline(current[k:j + 1], 0, False),
                                                         listing(idx)), system, tokens):
                j += 1
            ask_idx = [i for i in idx if order.get(setups[i][0].id, 0) < j]
            text = prompt(outline(current[k:j], 0, False), listing(ask_idx)) if ask_idx else ""
            if ask_idx:
                out.append((text, ask_idx, tokens,
                            f"in parts: {title_of(current[k][0])} to "
                            f"{title_of(current[j - 1][0])}, only the setups and payoffs"))
            k = j
    return out


def ask(llm: Any, current: Sequence[Tuple[Any, Dict[str, Any]]],
        setups: Sequence[Tuple[Any, Dict[str, Any]]], system: str,
        parse: Any) -> Tuple[List[Tuple[int, str]], str]:
    """([(setup number from 1, why)] the model left unpaid in every request
    it was asked in, the sentence saying how the outline was read: "" when
    whole). Raises on a model error or an answer that can't be read."""
    from src.ai import check_room
    requests = plan(llm, current, setups, system)
    asked_in: Dict[int, int] = {}
    unpaid: Dict[int, List[str]] = {}
    said: List[str] = []
    cut_line = ""
    for text, idx, tokens, how in requests:
        got = check_room.ask(llm, text, system, tokens, temperature=0.1)
        reply = got.text
        try:
            from src.ai.output_sanitizer import strip_meta_tokens
            reply = strip_meta_tokens(reply)
        except Exception:
            pass
        if got.cut and "\n" in reply.strip():       # a cut last line is not a whole one
            reply = reply.strip().rsplit("\n", 1)[0]
            cut_line = got.line
        hits = parse(reply, len(idx))
        if hits is None:
            snippet = " ".join(reply.split())[:160]
            raise RuntimeError(f"the model's answer couldn't be read: “{snippet}”")
        for i in idx:
            asked_in[i] = asked_in.get(i, 0) + 1
        for number, why in hits:
            n = int(number)
            if 1 <= n <= len(idx):
                unpaid.setdefault(idx[n - 1], []).append(why)
        if how and how not in said:
            said.append(how)
    # loose: listed as unpaid in every request it was asked in
    loose = [(i + 1, whys[0]) for i, whys in sorted(unpaid.items())
             if len(whys) >= asked_in.get(i, 0)]
    parts = sum(1 for s in said if s.startswith("in parts"))
    if parts:
        read = f"read the outline in {parts} parts, only the setups and payoffs"
    else:
        read = ("read the outline with " + "; ".join(said)) if said else ""
    note = " ".join(x for x in (check_room.read_line(read), cut_line) if x)
    return loose, note

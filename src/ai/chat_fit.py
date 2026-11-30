"""The chats' requests fitted to their models (L.7).

The Assistant, the chapter planner, Plot's assistant and the interview
each keep their own fixed shortening as it was (so a request that fits is
sent exactly as before), and share two things:

- :func:`fold`: the planner's and Plot's fixed shortening, moved here
  unchanged except that it no longer takes turns off the screen: it says
  how many of the earliest turns are folded into the summary, and the chat
  sends the rest;
- :func:`fit_history` / :func:`fit_parts`: when the request does not fit
  the model's known context, the earlier turns are summarised by the chat's
  own model (once; the summary is kept and reused), the oldest left out
  when there is no model to summarise, and, last, the chapter in the
  request is read by its opening and close. A line in the chat says
  "Earlier messages are summarised for the model", once.

The screen and the saved chat keep every turn: only what is sent shrinks.

No Qt here.
"""

from __future__ import annotations

import re
import threading
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import context_budget as cb

_lock = threading.Lock()
_stores: Dict[str, Dict[str, Any]] = {}
_lines: Dict[str, List[str]] = {}

SUMMARY_SYSTEM = "You summarise conversations. Be concise and specific. Use names and details."
LEFT_OUT_LINE = ("The earliest messages are left out of what the model is sent, to fit it. "
                 "They are still here.")


def store(chat: str) -> Dict[str, Any]:
    """The chat's kept summary (``context_budget.compact_chat``'s store)."""
    with _lock:
        return _stores.setdefault(chat, {})


def _say(chat: str, line: str, once_key: str = "") -> None:
    st = store(chat)
    with _lock:
        if once_key:
            if st.get(once_key):
                return
            st[once_key] = True
        _lines.setdefault(chat, []).append(line)


def take_lines(chat: str) -> List[str]:
    """The lines to show in the chat after its answer (taken once)."""
    with _lock:
        return _lines.pop(chat, [])


def forget(chat: str = "") -> None:
    """Forget a chat's kept summary and lines (its Clear), or every chat's."""
    with _lock:
        if chat:
            _stores.pop(chat, None)
            _lines.pop(chat, None)
        else:
            _stores.clear()
            _lines.clear()


# ── The fixed shortening (planner and Plot), moved ───────────────────

def fold(turns: Sequence[Dict[str, Any]], summary: str, *, keep_recent: int,
         trigger_turns: int, max_chars: int) -> Tuple[int, str]:
    """(how many of ``turns`` are now folded into the summary, the summary).

    The planner's ``_maybe_compact_ai_history`` and Plot's
    ``_maybe_compact_history``, word for word in what they write: under the
    trigger nothing changes; past it, all but the last ``keep_recent``
    turns are summarised cheaply (questions kept to 240 characters, replies
    to their first 200 and last 100) and added to the summary, which is
    capped at its last 4,000 characters. The caller keeps every turn and
    sends ``turns[folded:]``."""
    n = len(turns)
    total_chars = sum(len(t.get('content') or '') for t in turns)
    if n <= trigger_turns and total_chars <= max_chars:
        return 0, summary
    cutoff = max(0, n - keep_recent)
    if cutoff <= 0:
        return 0, summary
    lines = []
    for turn in turns[:cutoff]:
        role = turn.get('role', '?')
        content = (turn.get('content') or '').strip()
        if not content:
            continue
        if role == 'user':
            lines.append(f"Q: {content[:240]}" + ("…" if len(content) > 240 else ""))
        else:
            body = content if len(content) <= 320 else \
                f"{content[:200].rstrip()} … {content[-100:].lstrip()}"
            lines.append(f"A: {body}")
    if lines:
        chunk = "\n".join(lines)
        summary = f"{summary}\n{chunk}" if summary else chunk
        if len(summary) > 4000:
            summary = "…[older context trimmed]…\n" + summary[-4000:]
    return cutoff, summary


# ── When the request does not fit ────────────────────────────────────

_CHAPTER = re.compile(r"(\n=== CURRENT CHAPTER CONTENT[^\n]*===\n)(.*?)(?=\n=== |\Z)", re.S)


def _summariser(llm: Any):
    def ask(prompt: str) -> str:
        got = llm.generate_text(prompt=prompt, system_prompt=SUMMARY_SYSTEM, max_tokens=300,
                                temperature=0.2, task_type="chat_compaction")
        return got if isinstance(got, str) else ""
    return ask


def fit_history(llm: Any, prompt: str, system: Optional[str],
                history: Optional[List[Dict[str, Any]]], max_tokens: int,
                chat: str) -> Tuple[Optional[str], List[Dict[str, Any]]]:
    """(system prompt, earlier turns) to send so the request fits the
    model's known context. A request that fits, or a model whose context is
    not known, comes back as it was (the same objects)."""
    history = history if history is not None else []
    ctx, _source, known = cb.context_of(llm)
    if not known or llm is None:
        return system, history
    limit = cb.room(llm, max_tokens)
    used = cb.count_messages(llm, prompt, system, history)
    if used <= limit:
        return system, history
    turns_tokens = sum(cb.count(llm, str(t.get("content") or "")) + cb.PER_MESSAGE
                       for t in history)
    rest = used - turns_tokens
    sent = list(history)
    if history:
        sent, how = cb.compact_chat(history, max(0, limit - rest), llm,
                                    summarise=_summariser(llm), store=store(chat))
        if "summarised" in how:
            _say(chat, cb.SUMMARISED_LINE, "said_summarised")
        elif how:
            _say(chat, LEFT_OUT_LINE, "said_left_out")
        used = cb.count_messages(llm, prompt, system, sent)
    if used > limit and system:
        m = _CHAPTER.search(system)
        if m:
            over = used - limit
            keep = max(0, cb.count(llm, m.group(2)) - over)
            shorter, read = cb.ends(m.group(2), keep, llm)
            if read:
                system = system[:m.start(2)] + shorter + system[m.end(2):]
                _say(chat, f"The model was given part of the chapter: it {read}.")
    return system, sent


#: Planner context headings by rank (the rest are rank 3).
_RANKS = (("RECENT CONVERSATION TURNS", cb.TURNS), ("EARLIER IN THIS CONVERSATION", cb.TURNS),
          ("CURRENT CHAPTER OUTLINE", cb.WORDS), ("PLOT", cb.WIDER), ("STORY", cb.WIDER),
          ("SUBPLOTS", cb.WIDER))
_LABELS = {cb.TURNS: "earlier messages", cb.WIDER: "the wider story"}


def fit_parts(blocks: Sequence[str], prompt: str, llm: Any, max_tokens: int,
              chat: str, joiner: str = "\n\n") -> str:
    """The planner's context blocks joined (``joiner.join(blocks)``, as
    before) when the request fits or the model's context is not known;
    otherwise shortened from the earlier turns up, the outline last."""
    joined = joiner.join(blocks)
    ctx, _source, known = cb.context_of(llm)
    if not known or llm is None:
        return joined
    limit = cb.room(llm, max_tokens)
    extra = cb.count(llm, prompt) + 16
    if cb.count(llm, joined) + extra + cb.PER_MESSAGE <= limit:
        return joined
    parts = []
    for i, block in enumerate(blocks):
        head = block.split("\n", 1)[0].upper()
        rank = next((r for key, r in _RANKS if head.startswith(key)), cb.KNOWN)
        label = head.rstrip(":").strip().capitalize() or _LABELS.get(rank, "notes")
        parts.append(cb.Part(name=f"b{i}", text=block, rank=rank, label=label))
    got = cb.fit(parts, limit, llm, joiner=joiner, extra_tokens=extra)
    if got.changed:
        bits = [x for x in got.left_out]
        if got.read:
            bits.append(f"the outline: {got.read}")
        if bits:
            _say(chat, "To fit the model, this was shortened: " + "; ".join(bits) + ".")
    return got.text


def show_lines(chat: str, chat_view: Any) -> int:
    """Append the chat's lines, faint and in italics, to a chat view that
    has ``append(html)`` (the Assistant's transcript). Returns how many."""
    import html
    lines = take_lines(chat)
    if not lines or chat_view is None:
        return 0
    try:
        from src.ui.ui_kit import PALETTE
        colour = PALETTE["ink_faint"]
    except Exception:
        colour = "gray"
    for line in lines:
        chat_view.append(f'<p style="color: {colour};"><i>{html.escape(line)}</i></p>')
    return len(lines)

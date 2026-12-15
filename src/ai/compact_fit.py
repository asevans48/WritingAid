"""The chat's Compact, fitted to the model (piece X.11).

Before X.11 the summary of a long chat was one request of up to 24,000
characters of conversation with a 500-token reply; a model with less room
(8,192 tokens) was refused, and the chat was not compacted. Here the
request is sent exactly as before when it fits; when it does not, the
conversation is summarised in rounds, oldest first, each round carrying the
summary so far ("PRIOR SUMMARY: …", the words ``chat_sessions`` already
uses for a summary carried into the next), so every message is read and
the last round's summary is the chat's.

The prompt's words are unchanged (X.13). ``OLD_WAY`` sends it as before
(rule X2). No Qt here.
"""

from __future__ import annotations

from typing import Any, List

from src.ai import context_budget as cb

#: X2: one request whatever its size, as before X.11.
OLD_WAY = False
#: Rounds at most (a chat folds at most ~24,000 characters at a time).
MOST_ROUNDS = 12


def _ask(client: Any, prompt: str, system: str, max_tokens: int, **kw: Any) -> str:
    got = client.generate_text(prompt=prompt, system_prompt=system, max_tokens=max_tokens,
                               **kw)
    return got if isinstance(got, str) else ""


def pieces(lines: List[str], room: int, llm: Any) -> List[str]:
    """``lines`` grouped into pieces of at most ``room`` tokens each, in
    order; a line longer than that alone is cut to its opening and close."""
    out: List[str] = []
    cur: List[str] = []
    used = 0
    for line in lines:
        n = cb.count(llm, line) + 1
        if n > room:
            line, _said = cb.ends(line, max(40, room - 8), llm)
            n = cb.count(llm, line) + 1
        if cur and used + n > room:
            out.append("\n".join(cur))
            cur, used = [], 0
        cur.append(line)
        used += n
    if cur:
        out.append("\n".join(cur))
    return out


def summarise(client: Any, prompt: str, system: str, max_tokens: int = 500, **kw: Any) -> str:
    """The summary ``prompt`` asks for: one request when it fits the model
    (as before), else in rounds. Never raises; "" when nothing came back."""
    try:
        if OLD_WAY:
            return _ask(client, prompt, system, max_tokens, **kw)
        ctx, _src, known = cb.context_of(client)
        room = cb.room(client, max_tokens)
        if not known or cb.count_messages(client, prompt, system, None) <= room \
                or "\n\n" not in prompt:
            return _ask(client, prompt, system, max_tokens, **kw)
        intro, body = prompt.split("\n\n", 1)
        fixed = cb.count_messages(client, intro + "\n\nPRIOR SUMMARY: \n", system, None)
        # each round carries the summary so far (at most one reply long)
        left = room - fixed - max_tokens
        if left < 200:
            return _ask(client, prompt, system, max_tokens, **kw)
        groups = pieces(body.split("\n"), left, client)
        if len(groups) > MOST_ROUNDS:
            groups = groups[-MOST_ROUNDS:]          # the newest matter most to what follows
        summary = ""
        for g in groups:
            ask = intro + "\n\n" + (f"PRIOR SUMMARY: {summary}\n" if summary else "") + g
            got = _ask(client, ask, system, max_tokens, **kw).strip()
            if not got or got.startswith("Error"):
                return summary or got
            summary = got
        return summary
    except Exception as e:                                  # noqa: BLE001
        print(f"[compact fit] {e}")
        return ""

"""Read-aloud's pass over the text, fitted to the model (piece X.9).

``tts_service.enhance_text_for_speech`` asks a model to mark a text's
pauses for the speech engine, and the model must give all of the text
back. Before X.9 the whole text went in one request with a reply of its
length in characters: a long chapter was refused by a small model, and on
any model whose longest reply is shorter than the text the reply was cut
and the rest of the chapter was never read aloud.

:func:`enhance` sends the text whole when it and its reply fit the model,
exactly as before; otherwise it sends it in pieces (at paragraph breaks,
``context_budget.pieces``), each with a reply its own length, and joins
them. A piece the model does not give back (an error, nothing, or a reply
much shorter than the piece) is kept as written: no word is lost.

No Qt here.
"""

from __future__ import annotations

from typing import Any, Callable, List, Optional

from src.ai import context_budget as cb
from src.ai import request_budget as rb

TASK = "read aloud: prepare for speech"
#: A reply's tokens for a piece of this many tokens: the same words with a
#: few more marks, and abbreviations written out.
GROWTH = 1.15
EXTRA = 60
#: A reply this much shorter than its piece was not given back whole.
SHORT = 0.6


def reply_for(llm: Any, text: str) -> rb.Reply:
    return rb.Reply(tokens=int(cb.count(llm, text) * GROWTH) + EXTRA)


def piece_tokens(llm: Any, instructions: str, system: str) -> int:
    """The longest piece one request can take: its reply must fit the
    model's longest reply, and the piece and its reply the context."""
    ctx, _src, _known = cb.context_of(llm)
    fixed = cb.count_messages(llm, instructions, system) + 16
    usable = ctx - ctx // cb.HOLD_BACK - fixed
    by_room = int(usable / (1 + GROWTH * rb.MARGIN))
    cap = rb.output_limit(llm)
    by_reply = int((cap - EXTRA) / (GROWTH * rb.MARGIN)) if cap else by_room
    return max(cb.SPLIT_LEAST // 2, min(by_room, by_reply, max(1, ctx // 2)))


def enhance(llm: Any, text: str, instructions: str, system: str, want: int,
            ask: Callable[[str, int], str], tail: str = "",
            clean: Optional[Callable[[str, str], str]] = None) -> str:
    """``text`` marked for speech: whole as before when it fits, else in
    pieces joined. ``ask(prompt, max_tokens)`` sends one request;
    ``instructions`` come before the text in each prompt. S.21: ``tail``
    (the format, when it is said last) comes after it, and ``clean(reply,
    piece)`` takes out of a reply what must never be read aloud; with
    neither, every request and reply is as before."""
    if tail or clean is not None:
        def asked(p: str, n: int, piece: str) -> str:
            reply = ask(p, n)
            return clean(reply, piece) if clean is not None and reply else reply
        return _enhance(llm, text, instructions, system, want, asked, tail)
    prompt = instructions + text
    budget = rb.plan(llm, TASK, reply_for(llm, text))
    if budget.enough and budget.fits(prompt, system):
        give = max(budget.reply_tokens, min(int(want), rb.output_limit(llm) or int(want),
                                            max(1, budget.context // 2)))
        if cb.count_messages(llm, prompt, system) <= cb.room(llm, give):
            return _given(ask(prompt, give), text)
        return _given(ask(prompt, budget.reply_tokens), text)
    pieces = cb.pieces(text, piece_tokens(llm, instructions, system), llm) or [text]
    out: List[str] = []
    for piece in pieces:
        b = rb.plan(llm, TASK, reply_for(llm, piece))
        out.append(_given(ask(instructions + piece, b.reply_tokens), piece))
    return "\n\n".join(out)


def _enhance(llm: Any, text: str, instructions: str, system: str, want: int,
             ask: Callable[[str, int, str], str], tail: str) -> str:
    """:func:`enhance` with the format after the text (S.21): the same
    fitting, with the format counted as part of the instructions."""
    prompt = instructions + text + tail
    budget = rb.plan(llm, TASK, reply_for(llm, text))
    if budget.enough and budget.fits(prompt, system):
        give = max(budget.reply_tokens, min(int(want), rb.output_limit(llm) or int(want),
                                            max(1, budget.context // 2)))
        if cb.count_messages(llm, prompt, system) <= cb.room(llm, give):
            return _given(ask(prompt, give, text), text)
        return _given(ask(prompt, budget.reply_tokens, text), text)
    pieces = cb.pieces(text, piece_tokens(llm, instructions + tail, system), llm) or [text]
    out: List[str] = []
    for piece in pieces:
        b = rb.plan(llm, TASK, reply_for(llm, piece))
        out.append(_given(ask(instructions + piece + tail, b.reply_tokens, piece), piece))
    return "\n\n".join(out)


def _given(reply: str, piece: str) -> str:
    """The model's piece, or the piece as written when the model did not
    give it back whole."""
    r = (reply or "").strip()
    if not r or r.startswith("Error generating text:"):
        return piece
    if len(r.split()) < SHORT * len(piece.split()):
        return piece
    return reply

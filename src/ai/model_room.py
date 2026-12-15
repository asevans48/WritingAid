"""One place that knows a model's room, and whether a reply was cut (A.38, 4 Dec).

The writer: "the response is also cut off … we should respect the
available prompt size and output token limits (32k resulted in a cut
off chapter)". The app already knows a model's context
(``context_budget.context_of``: Settings ▸ Models, the server's own
figure, a local model's), its longest reply (``model_limits.output_cap``)
and holds a request to them (``context_budget.guard``, L.7). What was
missing is a caller that asks for a reply sized to what is left, and
that notices when a reply was cut anyway.

* :func:`room` — (context, the longest reply, known) for a model.
* :func:`fit` — the ``max_tokens`` to send for a prompt: what is wanted,
  never more than the writer's setting, the model's reply limit or what
  is left of its context after the prompt.
* :func:`cut` — whether a reply was cut: the server's ``finish_reason``
  first (``"length"``), then the old look (no sentence end).
* :func:`carry_on` — a cut reply continued from its last whole sentence,
  up to three times; what is still unfinished is cut back to its last
  whole sentence and said, never kept mid-sentence.

No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Optional, Tuple

CHARS_PER_TOKEN = 4
#: A reply is never asked for below this many tokens.
LEAST = 256
#: Continuations of one cut reply, at most.
MOST_ROUNDS = 3
#: Sentence ends, with the marks prose may stop on.
_ENDS = '.!?"\'”’)…—*]。！？'
CONTINUE = ("Continue exactly from where you stopped, mid-sentence if need be. Do not repeat "
            "anything already written and do not start again. Write only the continuation.")


@dataclass
class Room:
    context: int
    reply: int          # the longest reply the model gives (0: not known)
    known: bool


def room(llm: Any) -> Room:
    try:
        from src.ai import context_budget as cb
        ctx, _src, known = cb.context_of(llm)
        reply = cb._output_cap(llm)
        return Room(int(ctx or 0), int(reply or 0), bool(known))
    except Exception:
        return Room(0, 0, False)


def tokens(text: str, llm: Any = None) -> int:
    """Tokens in ``text``, by the one counter (X.3, finding B11):
    ``context_budget.count`` (the model's own tokenizer when it is loaded).
    Without a tokenizer, never fewer than the characters ÷ 4 it was before,
    so a reply asked for here can only become more careful."""
    old = len(text or "") // CHARS_PER_TOKEN + 1
    try:
        from src.ai import context_budget as cb
        n = cb.count(llm, text or "")
        if cb._loaded_tokenizer(llm) is not None:
            return n + 1
        return max(old, n)
    except Exception:
        return old


def fit(llm: Any, prompt: str, system: Optional[str] = "", want: int = 2000,
        setting: int = 0) -> int:
    """The ``max_tokens`` to ask for: ``want``, held to the writer's
    ``setting`` (when given), the model's reply limit and what its context
    leaves after the prompt. Never under :data:`LEAST`."""
    out = int(want or LEAST)
    if setting:
        out = min(out, int(setting))
    r = room(llm)
    if r.reply:
        out = min(out, r.reply)
    if r.known and r.context:
        left = r.context - tokens(prompt, llm) - tokens(system or "", llm) - r.context // 10
        out = min(out, left)
    return max(LEAST, out)


def finish_of(llm: Any) -> str:
    """What the model's client last said about why its reply ended."""
    return str(getattr(llm, "last_finish", "") or getattr(inner(llm), "last_finish", "") or "")


def looks_cut(text: str) -> bool:
    t = (text or "").rstrip()
    return bool(t) and t[-1] not in _ENDS


def cut(text: str, finish: str = "", max_tokens: int = 0) -> bool:
    """Whether a reply was cut at the model's limit: the server's word
    when it gives one; else no sentence end, and (when ``max_tokens`` is
    given) the reply near that length, so a short reply that merely ends
    oddly is not taken for a cut one."""
    if not (text or "").strip():
        return False
    if finish:
        return finish == "length"
    if max_tokens and len(text) // CHARS_PER_TOKEN + 1 < 0.8 * max_tokens:   # as before X.3
        return False
    return looks_cut(text)


def last_whole(text: str) -> Tuple[str, str]:
    """(the text up to its last whole sentence, what came after)."""
    t = (text or "").rstrip()
    m = None
    for m in re.finditer(r"[.!?…][\"”’')\]]*(?=\s|$)", t):
        pass
    if m is None:
        return "", t
    return t[:m.end()], t[m.end():].strip()


def _seam(before: str, more: str) -> str:
    """``more`` without what repeats the end of ``before``."""
    more = (more or "").lstrip()
    tail = before[-200:]
    for n in range(min(len(tail), len(more)), 12, -1):
        if tail.endswith(more[:n]):
            return more[n:].lstrip()
    return more


def carry_on(llm: Any, prompt: str, system: Optional[str], text: str, *, temperature: float,
             max_tokens: int, finish: str = "") -> Tuple[str, int, bool]:
    """(the reply continued while it was cut, rounds, still cut). A reply
    still cut after :data:`MOST_ROUNDS` is cut back to its last whole
    sentence."""
    rounds = 0
    while rounds < MOST_ROUNDS and cut(text, finish) if finish else (
            rounds < MOST_ROUNDS and looks_cut(text)):
        rounds += 1
        history = [{"role": "user", "content": prompt}, {"role": "assistant", "content": text}]
        try:
            more = llm.generate_text(CONTINUE, system_prompt=system, temperature=temperature,
                                     max_tokens=max_tokens, conversation_history=history) or ""
        except Exception as e:                              # noqa: BLE001
            print(f"[model room] continuing: {e}")
            break
        if more.startswith("Error generating text:") or not more.strip():
            break
        more = _seam(text, more)
        glue = "" if text.endswith((" ", "\n")) or more[:1] in ",.;:!?—" else " "
        text = text + glue + more
        finish = finish_of(llm)
    still = cut(text, finish)
    if still:
        whole, _rest = last_whole(text)
        if whole:
            text = whole
    return text, rounds, still


def inner(llm: Any) -> Any:
    """The model a wrapper (a counter, a recorder) passes requests to: a
    setting meant for the client is set there."""
    seen = 0
    while seen < 4 and getattr(llm, "llm", None) is not None and \
            hasattr(getattr(llm, "llm"), "generate_text"):
        llm, seen = llm.llm, seen + 1
    return llm


class writing_prose:
    """A.38 (4 Dec): while open, the model is asked as for prose: a server
    whose setup lets thinking be turned off writes it with thinking off, so
    the allowance goes on the prose. Nothing changes for other models."""

    def __init__(self, llm: Any):
        self.llm = inner(llm)
        self.had = getattr(self.llm, "prose", None)

    def __enter__(self):
        try:
            self.llm.prose = True
        except Exception:                                   # noqa: BLE001
            pass
        return self

    def __exit__(self, *exc):
        try:
            if self.had is None:
                del self.llm.prose
            else:
                self.llm.prose = self.had
        except Exception:                                   # noqa: BLE001
            pass
        return False

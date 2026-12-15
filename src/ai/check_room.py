"""The critique and the checks, fitted to the model the writer picked
(piece X.10).

The writer, 11 Dec: the context must leave "enough room for input and
output tokes in the models the user configures for a task."

What every task of this area shares:

* :func:`spans_parts` cuts a prompt the task already builds into ranked
  ``context_budget.Part``\\ s by the pieces it names (the words asked
  about, the records, the wider story); the rest is never cut. Joined with
  ``""`` the parts are the prompt again, byte for byte, so a request that
  fits is sent exactly as before (``request_fit.shape``).
* :func:`held` is the reply the model will really give (its longest reply,
  and what its context leaves after the prompt), and :func:`reply_line`
  the plain sentence when that is less than the task asks for.
* :func:`read_line` says how much of the words asked about was read.
* :func:`ask` sends one request; a reply cut at the model's limit is
  carried on when the task's answer is prose, and its ``cut`` flag tells a
  parser it is not a whole answer (X6: never a cut reply read as an
  answer).
* :func:`with_line` puts such a sentence after a message (an error the
  writer sees, a reading's note).

No Qt here. Nothing here sends anything but the task's own request.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional, Sequence, Tuple

from src.ai import context_budget as cb
from src.ai import request_budget as rb

#: Shown when the model cannot give the reply a task asks for.
REPLY_SHORT = ("The model can reply with about {got:,} tokens here, less than the {asked:,} "
               "this asks for, so its answer may stop short. A model with a longer reply, "
               "in Settings ▸ Task Routing, gives the whole answer.")
#: Shown when a reply was still cut after it was carried on.
REPLY_CUT = ("The model stopped at its longest reply ({got:,} tokens), so this may be "
             "incomplete. A model with a longer reply, in Settings ▸ Task Routing, gives "
             "the whole answer.")


@dataclass
class Span:
    """A piece of a prompt that may be shortened: ``text`` must occur in the
    prompt as it stands (the first occurrence after the piece before)."""
    text: str
    rank: int = cb.WORDS
    keep: str = ""
    label: str = ""
    items: Optional[List[str]] = None
    joiner: str = "\n"
    head: str = ""


def spans_parts(prompt: str, spans: Sequence[Span]) -> List[cb.Part]:
    """``prompt`` as parts: each span where it is found (in order), the text
    between them never cut. A span not found is skipped. Joined with ""
    the parts are ``prompt`` exactly."""
    parts: List[cb.Part] = []
    at = 0
    for i, s in enumerate(spans):
        if not s.text:
            continue
        j = prompt.find(s.text, at)
        if j < 0:
            continue
        if j > at:
            parts.append(cb.Part(f"fixed {i}", prompt[at:j], cb.NEVER))
        parts.append(cb.Part(s.label or f"part {i}", s.text, s.rank, s.label or f"part {i}",
                             items=list(s.items) if s.items is not None else None,
                             joiner=s.joiner, head=s.head, keep=s.keep))
        at = j + len(s.text)
    if at < len(prompt):
        parts.append(cb.Part("fixed end", prompt[at:], cb.NEVER))
    return parts


def output_limit(llm: Any) -> int:
    try:
        return int(rb.output_limit(llm) or 0)
    except Exception:
        return 0


def held(llm: Any, asked: int, prompt: str = "", system: Optional[str] = None) -> int:
    """The reply the model will give for ``asked``: held to its longest
    reply and, when its context is known, to what the prompt leaves (as
    the last guard holds it). Never raises."""
    give = int(asked or 0)
    cap = output_limit(llm)
    if cap:
        give = min(give, cap)
    if prompt or system:
        try:
            ctx, _src, known = cb.context_of(llm)
            if known:
                left = ctx - ctx // cb.HOLD_BACK - cb.count_messages(llm, prompt, system, None)
                if left < give:
                    give = max(min(give, cb.MIN_REPLY), left)
        except Exception:
            pass
    return max(0, give)


def reply_line(llm: Any, asked: int, prompt: str = "", system: Optional[str] = None) -> str:
    """The plain sentence when the model cannot give the reply asked ("" when
    it can)."""
    got = held(llm, asked, prompt, system)
    if got and got < int(asked or 0):
        return REPLY_SHORT.format(got=got, asked=int(asked))
    return ""


def words_read(sent: int, total: int) -> str:
    """"read the first N of M words" when fewer than all were read, else ""."""
    if total and 0 <= sent < total:
        return f"read the first {sent:,} of {total:,} words"
    return ""


def read_line(read: str) -> str:
    """The sentence for a result: what the model was given of the words
    asked about ("" when it was given them all)."""
    read = (read or "").strip()
    if not read:
        return ""
    return (f"To fit the model, it {read}. A model with more room, in Settings ▸ Task "
            "Routing, reads it whole.")


def with_line(message: str, *lines: str) -> str:
    """``message`` with each non-empty sentence after it, in brackets."""
    extra = " ".join(x.strip() for x in lines if x and x.strip())
    if not extra:
        return message
    return f"{(message or '').rstrip()} ({extra})"


def fit_prompt(llm: Any, task: str, reply: rb.Reply, prompt: str, spans: Sequence[Span], *,
               system: Optional[str] = "", want: int = 0, split: bool = False):
    """``prompt`` fitted by its ``spans`` for a reply of ``reply``
    (``request_fit.shape``; a request that fits with ``want`` is sent as
    before). Returns the ``Shaped``."""
    from src.ai import request_fit
    return request_fit.shape(llm, task, reply, spans_parts(prompt, spans), system=system,
                             want=want, joiner="", split=split)


@dataclass
class Asked:
    text: str
    cut: bool = False            #: the reply stopped at the model's limit
    max_tokens: int = 0
    line: str = ""               #: the sentence for the writer when cut


def ask(llm: Any, prompt: str, system: Optional[str], max_tokens: int, *,
        temperature: float = 0.3, carry: bool = False, need: int = 0, **kw: Any) -> Asked:
    """One request. An "Error generating text" answer raises. A reply cut at
    the model's limit is carried on (``carry``: prose only) and, when
    still cut, flagged with :data:`REPLY_CUT`. ``need``: the reply the task
    needs, when more than ``max_tokens`` (the model's longest reply held it
    lower): a reply that ends without a sentence's end is then taken as cut."""
    from src.ai import model_room
    text = llm.generate_text(prompt, system, max_tokens=max_tokens, temperature=temperature,
                             **kw) or ""
    if text.startswith("Error generating text:"):
        raise RuntimeError(text.split(":", 1)[1].strip())
    got = held(llm, max_tokens, prompt, system)
    finish = model_room.finish_of(llm)
    short = got < max(int(max_tokens or 0), int(need or 0))
    cut = model_room.cut(text, finish, got) if not short else (
        finish == "length" or (not finish and model_room.looks_cut(text)))
    if cut and carry:
        try:
            text, _rounds, cut = model_room.carry_on(llm, prompt, system, text,
                                                     temperature=temperature,
                                                     max_tokens=got or max_tokens,
                                                     finish=finish)
        except Exception as e:                              # noqa: BLE001
            print(f"[check room] carrying on: {e}")
    return Asked(text, bool(cut), got, REPLY_CUT.format(got=got or max_tokens) if cut else "")


def named_first(items: Sequence[str], text: str, names: Sequence[str]) -> List[str]:
    """``items`` (one per name, same order) with those whose name is in
    ``text`` first, the rest after; each keeps its own order."""
    low = (text or "").lower()
    first, rest = [], []
    for item, name in zip(items, names):
        key = (name or "").split(" ")[0].lower()
        (first if key and key in low else rest).append(item)
    return first + rest


def split_blocks(text: str, sep: str = "\n\n") -> Tuple[List[str], str]:
    """(the blocks of ``text`` as items, the joiner) for a part of records."""
    return [b for b in (text or "").split(sep)], sep

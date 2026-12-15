"""A drafting or revising request fitted to its model (piece X.9).

The writer, 11 Dec: the context must leave "enough room for input and
output tokes in the models the user configures for a task."

Before X.9 each drafting and revising task built its prompt from amounts
set by the model's tier and left the last guard (``context_budget.guard``)
to lower the reply or refuse. Here, for one request:

1. the reply is decided first (``request_budget.plan`` with a ``Reply``
   saying what the task must produce);
2. the prompt is given as ranked ``context_budget.Part``\\ s and fitted to
   what the reply leaves (``Budget.fit``), the system prompt counted
   apart;
3. a request that fits is sent exactly as before: the same text, byte
   for byte, and the reply the task asked for (held to the model).

:func:`shape` does the three; :class:`Shaped` carries the prompt, the
reply to ask for and a plain sentence for the writer when something was
left out or shortened (:meth:`Shaped.line`), which is also noted for the
result being made (``context_budget.note_read``). :func:`parts_of`
turns a list of text blocks into parts by the heading each starts with.

The tier's figures stay as ceilings: the parts a task builds are still cut
to them first; the window then decides whether even that fits (X5).

No Qt here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

from src.ai import context_budget as cb
from src.ai import request_budget as rb


@dataclass
class Shaped:
    """One request, fitted: ``prompt`` to send, ``max_tokens`` to ask for."""
    prompt: str
    max_tokens: int
    budget: rb.Budget
    fitted: Optional[cb.Fitted] = None
    pieces: List[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return bool(self.fitted is not None and self.fitted.changed)

    @property
    def read(self) -> str:
        return self.fitted.read if self.fitted is not None else ""

    @property
    def left_out(self) -> List[str]:
        return list(self.fitted.left_out) if self.fitted is not None else []

    @property
    def fits(self) -> bool:
        return self.fitted is None or self.fitted.fits

    def line(self) -> str:
        """A plain sentence for the writer: what was shortened or left out
        to fit the model ("" when nothing was)."""
        if not self.changed:
            return ""
        bits = []
        if self.read:
            bits.append(f"the model was given part of the text ({self.read})")
        if self.left_out:
            bits.append("left out to fit the model: " + "; ".join(self.left_out))
        if not bits:
            return ""
        text = "; ".join(bits)
        return text[:1].upper() + text[1:] + "."


def text_of(parts: Sequence[cb.Part], joiner: str = "\n\n") -> str:
    """The parts joined as :func:`context_budget.fit` joins them."""
    return joiner.join(p.text for p in parts if p.text)


def shape(llm: Any, task: str, reply: rb.Reply, parts: Sequence[cb.Part], *,
          system: Optional[str] = "", want: int = 0, joiner: str = "\n\n",
          split: bool = False, extra_tokens: int = 0,
          history: Optional[Sequence[Dict[str, Any]]] = None) -> Shaped:
    """``parts`` fitted to ``llm`` for a reply of ``reply``.

    ``want`` is the reply the task asked for before X.9: when the request
    fits with it (held to the model's longest reply and half its context),
    it is asked for as before, if more than the need; otherwise the need
    is, and the parts are fitted to what it leaves. ``extra_tokens`` are
    sent besides the parts and the system prompt (a note added after, a
    frame's own text). Never raises."""
    budget = rb.plan(llm, task, reply)
    whole = text_of(parts, joiner)
    if llm is None:
        return Shaped(whole, max(budget.reply_tokens, int(want or 0)), budget)
    try:
        side = max(0, cb.count_messages(llm, "", system, history) - cb.PER_MESSAGE) \
            + int(extra_tokens or 0)
        if want and int(want) > budget.reply_tokens:
            held = min(int(want), rb.output_limit(llm) or int(want),
                       max(1, budget.context // 2))
            if held > budget.reply_tokens:
                room = cb.room(llm, held)
                if cb.count(llm, whole) + cb.PER_MESSAGE + side <= room:
                    budget.reply_tokens, budget.room = held, room
                    budget.enough = True
                    return Shaped(whole, held, budget)
        fitted = budget.fit(parts, joiner=joiner, split=split, extra_tokens=side)
    except Exception as e:                                  # noqa: BLE001
        print(f"[request fit] {task}: {e}")
        return Shaped(whole, budget.reply_tokens, budget)
    out = Shaped(fitted.text if fitted.changed else whole, budget.reply_tokens, budget, fitted,
                 list(fitted.pieces or []))
    if fitted.changed:
        cb.note_read(fitted.read, fitted.left_out)
    return out


def parts_of(blocks: Sequence[str], ranks: Dict[str, Any], default: Any = None) -> List[cb.Part]:
    """Text blocks as parts, each by the first key of ``ranks`` its first
    line starts with: ``ranks[key]`` is a rank or ``(rank, keep)``. A block
    no key matches takes ``default`` (never cut when None)."""
    out: List[cb.Part] = []
    for i, block in enumerate(blocks):
        if not block:
            continue
        first = block.split("\n", 1)[0]
        how = default
        name = f"part {i + 1}"
        for k, v in ranks.items():
            if first.startswith(k):
                how, name = v, k
                break
        rank, keep = (how if isinstance(how, tuple) else (how, ""))
        if rank is None:
            rank = cb.NEVER
        label = name.strip(" :=").lower()
        head = (first + "\n") if "\n" in block and rank != cb.NEVER else ""
        out.append(cb.Part(name, block, rank, label, head=head, keep=keep))
    return out

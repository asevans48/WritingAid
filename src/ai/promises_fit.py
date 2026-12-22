"""Open promises, fitted to the model (piece X.10, item 8, finding B5).

Before X.10 *Open promises* sent the first 5,000 characters of each of the
last eight earlier parts (1,800 of four on a small model): a promise made
in a part's closing lines ("next time we'll…"), where most are made, was
never seen, and nothing said so.

Here (``callbacks.ask_model`` calls :func:`fit`): each earlier part, and
the one being written, is sent whole when the room allows; when not, each
keeps its opening and its close (``keep="ends"``), never only its head;
when even that does not fit, the oldest parts are left out first, so the
number of parts is set by the room. The result says what was read.

The prompt's words are unchanged (X.13). No Qt here. (The brief's "by its
outline or digest where one exists" is not used: the answer's PROMISE line
quotes the part's exact words, which a digest does not hold.)
"""

from __future__ import annotations

from typing import Any, List, Sequence, Tuple

from src.ai import check_room
from src.ai import context_budget as cb
from src.ai import request_budget as rb

TASK = "open promises"
#: X2: the request before X.10, for comparison.
OLD_WAY = False
#: A line for each promise ("PROMISE | n | "the exact words" | what"), a
#: few promises.
LINE_WORDS, LINES = 35, 6


class Found(list):
    """The promises found, with ``read``: the sentence saying what the model
    was given ("" when every part was sent whole)."""

    def __init__(self, items: Sequence[Any] = (), read: str = "") -> None:
        super().__init__(items)
        self.read = read

    def __repr__(self) -> str:
        return f"Found({list.__repr__(self)}, read={self.read!r})"


def _reply() -> rb.Reply:
    return rb.Reply(words=LINE_WORDS * LINES)


def fit(llm: Any, series: Sequence[Any], now: str, what: str, local: bool,
        system: str = "") -> Tuple[str, List[Any], str, int]:
    """(prompt, the parts in it in order, what was read: "" when whole, the
    reply's tokens). ``system``: the one sent (S.17), else ``callbacks.SYSTEM``."""
    from src.ai import callbacks as cbk
    most = cbk._MAX_PARTS_LOCAL if local else cbk._MAX_PARTS
    chosen = sorted(series, key=lambda p: p.rank)[-most:]
    while True:
        prompt = cbk.build_prompt(chosen, now, what, local, cap=None)
        spans = [check_room.Span(p.text, cb.WORDS, keep="ends", label=f"part {i}")
                 for i, p in enumerate(chosen, 1) if p.text]
        if now:
            spans.append(check_room.Span(now, cb.WORDS, keep="ends", label="now"))
        try:
            shaped = check_room.fit_prompt(llm, TASK, _reply(), prompt, spans,
                                           system=system or cbk.SYSTEM, want=cbk.MAX_TOKENS)
        except Exception as e:                              # noqa: BLE001
            print(f"[promises fit] {e}")
            return cbk.build_prompt(chosen, now, what, local), chosen, "", cbk.MAX_TOKENS
        if shaped.fits or len(chosen) <= 1:
            break
        chosen = chosen[1:]                                 # the oldest part first
    dropped = len(sorted(series, key=lambda p: p.rank)[-most:]) - len(chosen)
    bits = []
    if shaped.changed:
        bits.append("read the opening and close of each part")
    if dropped:
        bits.append(f"left out the {dropped} oldest part{'s' if dropped != 1 else ''}")
    read = " and ".join(bits)
    return (shaped.prompt if shaped.changed else prompt), chosen, read, shaped.max_tokens

"""One budget for every request: the reply first (piece X.3).

The writer, 11 Dec: the context must leave "enough room for input and
output tokes in the models the user configures for a task. the models are
not set in stone and can be changed."

Before X.3 a task's reply was a literal (``max_tokens=900``) and its prompt
took what it took; ``context_budget.guard`` then lowered the reply to fit.
Here the reply is decided first, from what the task must produce, and the
prompt is given what is left:

* :class:`Reply`: what a task must produce (words, tokens, or so many items
  of so many tokens, plus its format's own tokens);
* :func:`need`: that in tokens, words turned into tokens by the model's own
  count of a fixed English sample (:func:`tokens_per_word`), with a tenth
  more;
* :func:`plan`: a :class:`Budget`: the reply to ask for (the need, held to
  the model's longest reply and to half its context), whether that is
  ``enough``, how many ``rounds`` of it the need takes, and the ``room``
  left for the prompt (``context_budget.room``); ``Budget.fit`` fits ranked
  parts to it (``context_budget.fit``);
* :data:`LEAST` and :func:`too_small`: the least each Settings ▸ Task
  Routing row's most demanding task needs, and a plain sentence when the
  model chosen for the row has less room than that.

The window decides how much; the tier decides how it is said (X5). A
context that is not known is sized by the careful figure, as ``fit`` does;
the guard still never refuses on a guess.

No Qt here.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, Optional, Sequence

from src.ai import context_budget as cb

#: An invented English sample (prose and speech) that every model's
#: tokens-per-word is measured on.
SAMPLE = (
    "The tide came in early that evening, and Mara carried the lantern down the "
    "harbour steps without a word. \"You'll want your coat,\" her brother called "
    "after her. She did not answer. The boats knocked together at their ropes; "
    "somewhere past the breakwater a bell was ringing, slow and uneven, as if the "
    "sea itself were counting. She set the lantern on the lowest step, knelt, and "
    "read the ledger's last page again by its light. Forty-two names. Eleven of them "
    "crossed out in a hand she knew. \"Not yet,\" she said aloud, to no one, and "
    "closed the book. Behind her the town's windows went dark one by one.\n\n"
    "1. WHERE IT WORKS — The opening sets the tide and the ledger in two lines.\n"
    "• Passage: \"Forty-two names. Eleven of them crossed out\"\n"
    "• How to strengthen: let the crossed-out names land before she closes the book.\n"
    "**[MAJOR]** The middle (the bell, the boats) repeats the opening's mood.\n"
    "\"Who wrote it?\" \"Not me.\" \"Then who?\" He shrugged. \"Ask the harbour-master.\"")

MARGIN = 1.1             #: a tenth more than the words' own tokens


def report_format(words: int) -> int:
    """The tokens a report's own marks take beyond its words (headings,
    bullets, bold, quotation marks, severity tags): a quarter of its
    words, measured on 12 Dec against the cached tokenizers."""
    return max(0, int(words)) // 4


@dataclass
class Reply:
    """What a task must produce. ``words``: prose asked for ("under 700
    words"); ``tokens``: a fixed size; ``per_item`` tokens for each of
    ``items`` (findings, rewrites); ``format``: the format's own tokens
    (headings, tags, JSON keys)."""
    words: int = 0
    tokens: int = 0
    per_item: int = 0
    items: int = 0
    format: int = 0


_per_word: Dict[int, float] = {}


def tokens_per_word(llm: Any = None) -> float:
    """Tokens a word for this model: its own tokenizer's count of
    :data:`SAMPLE` when one is loaded, else the careful estimate's."""
    tok = cb._loaded_tokenizer(llm)
    key = id(tok) if tok is not None else 0
    if key not in _per_word:
        _per_word[key] = cb.count(llm, SAMPLE) / max(1, len(SAMPLE.split()))
    return _per_word[key]


def need(llm: Any, reply: Reply) -> int:
    """Tokens ``reply`` needs from this model, a tenth over."""
    base = (int(reply.tokens or 0) + int(reply.per_item or 0) * int(reply.items or 0)
            + int(reply.words or 0) * tokens_per_word(llm) + int(reply.format or 0))
    return int(math.ceil(base * MARGIN))


def output_limit(llm: Any) -> int:
    """The model's longest reply (Settings ▸ Models), 0 when not known; a
    stand-in model's own ``output_tokens`` (a test's fake) first."""
    try:
        forced = int(getattr(llm, "output_tokens", 0) or 0) if llm is not None else 0
    except (TypeError, ValueError):
        forced = 0
    return forced or cb._output_cap(llm)


@dataclass
class Budget:
    """A request's budget: the reply first, then the prompt's room."""
    task: str
    need: int
    reply_tokens: int
    enough: bool
    rounds: int
    room: int
    context: int
    known: bool
    llm: Any = None

    def fit(self, parts: Sequence[cb.Part], **kw: Any) -> cb.Fitted:
        """``context_budget.fit`` with this budget's room."""
        return cb.fit(parts, self.room, self.llm, **kw)

    def fits(self, prompt: str, system: Optional[str] = None, history: Any = None) -> bool:
        """True when this request and the reply asked for fit the model (the
        guard will not lower the reply)."""
        return cb.count_messages(self.llm, prompt, system, history) <= self.room


def plan(llm: Any, task: str, reply: Reply, thinking: Optional[bool] = None) -> Budget:
    """The budget for one of ``task``'s requests to ``llm``. Never raises."""
    want = need(llm, reply)
    try:
        ctx, _source, known = cb.context_of(llm)
    except Exception:
        ctx, known = cb.CAREFUL["standard"], False
    give = want
    cap = output_limit(llm)
    if cap:
        give = min(give, cap)
    give = max(1, min(give, max(1, ctx // 2)))
    rounds = max(1, int(math.ceil(want / give)))
    try:
        room = cb.room(llm, give, thinking)
    except Exception:
        room = max(0, ctx - give - ctx // cb.HOLD_BACK)
    return Budget(task=task, need=want, reply_tokens=give, enough=want <= give, rounds=rounds,
                  room=max(0, room), context=ctx, known=bool(known), llm=llm)


# ── The least each Task Routing row needs ────────────────────────────

@dataclass(frozen=True)
class Least:
    """The least a row's most demanding task needs: its instructions (in
    tokens), the least useful amount of the words asked about, and its
    least reply. ``sweep`` names the task in ``tests/fits/tasks.py`` whose
    request the row is checked against; ``fixed`` is False where that
    request also carries lists the task shortens to fit (the row's figure
    is then below what the sweep sends at its largest)."""
    task: str
    sweep: str
    instructions: int
    words: int
    reply: int
    fixed: bool = True

    @property
    def tokens(self) -> int:
        return self.instructions + self.words + self.reply


#: Filled by hand from ``docs/publishing/task_table.md`` and the sweep's
#: requests at the Small tier (12 Dec); ``tests/test_request_budget.py``
#: checks each against what that task's builder really sends.
LEAST: Dict[str, Least] = {
    "model_for_rephrase": Least("the beat outline", "draft: outline", 3700, 0, 1300),
    "model_for_adaptation": Least("an adaptation's first draft", "adaptation", 790, 700, 1620),
    #                         (660 until round 297: S.23b's house rules for rewording add ~100)
    "model_for_plot": Least("the Plot assistant", "plot tab: discuss", 3350, 1500, 810,
                            fixed=False),
    "model_for_worldbuilding": Least("World check", "world check", 580, 300, 612),
    "model_for_character": Least("the Tests tab's readings", "tests tab: narration",
                                 1770, 700, 470),
    "model_for_critique": Least("the critique reports", "critique: pacing", 2810, 1700, 1720),
    "model_for_book": Least("loose threads", "loose threads", 3620, 0, 800),
    "model_for_voice": Least("the reading of your voice", "voice reading", 310, 1400, 340),
    #                     (260 until round 297: S.23b's house rules for the characters add ~50)
    "model_for_general": Least("the chat", "chat: general", 3300, 1500, 540, fixed=False),
}


def _spec_model(spec: str) -> Any:
    """A stand-in carrying the known context and longest reply of the model
    a Settings spec names, read without building it; None when neither is
    known."""
    try:
        from src.config.creativeos_config import parse_task_model_spec
        parsed = parse_task_model_spec(spec) or {}
    except Exception:
        return None
    if not parsed.get("kind"):
        return None
    ctx = cb._spec_context(parsed)
    out = 0
    try:
        from src.ai import model_limits
        key = model_limits.key_of_spec(parsed)
        out = int(model_limits.limits(key).get("output") or 0) if key else 0
    except Exception:
        out = 0
    if not ctx:
        return None
    m = cb.Known(ctx, str(parsed.get("model") or parsed.get("model_id") or ""))
    m.output_tokens = out
    return m


def too_small(setting_key: str, llm: Any) -> str:
    """A plain sentence when the model (built, or a Settings spec string)
    has less room than ``setting_key``'s most demanding task needs at the
    least; "" otherwise, and "" when its context is not known (never a
    warning on a guess)."""
    row = LEAST.get(setting_key)
    if row is None or llm is None or llm == "":
        return ""
    model = _spec_model(llm) if isinstance(llm, str) else llm
    if model is None:
        return ""
    try:
        ctx, _source, known = cb.context_of(model)
    except Exception:
        return ""
    if not known or not ctx:
        return ""
    usable = ctx - ctx // cb.HOLD_BACK
    cap_in = cb._input_cap(model) if not isinstance(model, cb.Known) else 0
    if cap_in:
        usable = min(usable, cap_in + row.reply)
    out = output_limit(model)
    if usable >= row.tokens and (not out or out >= row.reply):
        return ""
    if usable < row.tokens:
        why = (f"it needs about {row.tokens:,} tokens at the least and this model holds "
               f"about {usable:,}")
    else:
        why = (f"its reply needs about {row.reply:,} tokens and this model's longest reply "
               f"is {out:,}")
    return (f"Too small for {row.task}: {why}. A model with more room here, in "
            "Settings ▸ Task Routing, suits it better.")

"""The right amount, and the right material, for each model (piece A.7).

The writer: "make sure we can send appropriately sized contexts,
appropriate rules, and appropriate context for the prompt and tasks."

**The amount, by tier.** Before A.7 the chat gathered fixed amounts (15
characters, 25 plot events, a named chapter's first 8,000 characters,
the first 20 chapters, the previous chapter's last 500 characters…)
before the model was even chosen. Now each is multiplied by the tier's
:data:`FACTOR`: today's amounts are the mid tier's, so a mid model gets
exactly what it got; a small model half; large and frontier more (and
``chat_fit`` still shortens anything over the model's room).

The tier is read from the chat task's setting without building or
loading the model (``chat_preview.tier_for``), so the gathering, which
runs before the model is built, can ask it.

**The material, by the message.** What the writer's message names comes
first: a character, a faction or a place named in it is listed before
the rest, so a small model's shorter list still holds it
(:meth:`Plan.named_first`).

**The critique reads the whole chapter on large and frontier**
(:func:`excerpt_words`): 2,500 words before (1,200 compact), now up to
``model_profile.WHOLE_CHAPTER`` (12,000) where the room allows.

No Qt here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable, List

from src.ai import model_tier

FACTOR = {model_tier.SMALL: 0.5, model_tier.MID: 1.0, model_tier.LARGE: 2.0,
          model_tier.FRONTIER: 3.0}


@dataclass
class Plan:
    tier: str
    message: str = ""

    @property
    def factor(self) -> float:
        return FACTOR.get(self.tier, 1.0)

    def count(self, n: int) -> int:
        """Today's amount ``n`` for this tier (never under 1)."""
        return max(1, int(round(n * self.factor)))

    def named_first(self, items: Iterable[Any], attr: str = "name") -> List[Any]:
        """``items`` with those the message names first, in their order."""
        items = list(items or [])
        low = (self.message or "").lower()
        if not low:
            return items

        def named(x: Any) -> bool:
            name = str(getattr(x, attr, "") or "").strip().lower()
            return bool(name) and len(name) >= 3 and re.search(
                rf"(?<![\w]){re.escape(name)}(?![\w])", low) is not None
        return [x for x in items if named(x)] + [x for x in items if not named(x)]


def for_chat(mode: str, message: str = "") -> Plan:
    """The plan for the chat's gathering, by the chat task's tier."""
    try:
        from src.ai import chat_preview
        tier = chat_preview.tier_for(mode)
    except Exception:
        tier = model_tier.MID
    if tier == model_tier.NONE:
        tier = model_tier.MID                 # nothing is sent; gather as before
    return Plan(tier, message)


def room_scale(tier: str, scale: float) -> float:
    """A.2's multiplier of the chat's prompt budgets, kept for a small
    model to its share (it was never under 1 before A.7)."""
    if tier == model_tier.SMALL:
        return min(scale, FACTOR[model_tier.SMALL])
    return scale


def ceiling(llm: Any, amount_tokens: int, share: float = 0.5, reply_tokens: int = 0) -> int:
    """X.3, the window decides how much (finding B10): the tier's amount
    ``amount_tokens``, never more than ``share`` of the room the model's
    window leaves for a prompt with a reply of ``reply_tokens``
    (``context_budget.room``: its context, less the reply, thinking and a
    tenth; the careful figure when not known). Never below 0. Callers move
    to it in X.9 to X.11."""
    try:
        from src.ai import context_budget
        room = context_budget.room(llm, int(reply_tokens or 0))
        return max(0, min(int(amount_tokens or 0), int(room * share)))
    except Exception:
        return max(0, int(amount_tokens or 0))


def excerpt_words(llm: Any, words: int) -> int:
    """The words of a chapter a critique report reads: as before, else
    the whole chapter (up to 12,000 words) for a large or frontier model,
    no more than about half its room."""
    try:
        tier = model_tier.tier_of(llm)
        if tier not in (model_tier.LARGE, model_tier.FRONTIER):
            return words
        from src.ai import context_budget, model_profile
        room, _known = context_budget.room(llm, 2000), True
        fits = int(room * 0.5 * 0.75) if room else model_profile.WHOLE_CHAPTER
        return max(words, min(model_profile.WHOLE_CHAPTER, fits))
    except Exception:
        return words

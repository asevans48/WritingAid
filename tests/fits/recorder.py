"""A recording model for the sweep (piece X.1).

:class:`Recorder` stands for a model of any size: its context
(``context_tokens``), its longest reply (``output_tokens``) and its tier
are set apart from each other. Every request goes through the same last
guard as ``LLMClient.generate_text`` (``context_budget.guard``), after the
longest reply is applied as the guard applies the writer's figure from
Settings ▸ Models. What the guard **let through** is recorded in
:attr:`Recorder.sent`; a request the guard refused is recorded in
:attr:`Recorder.refused` and answered with the client's own failure
text, as the app would.

The reply is the builder's (a string, or a function of the request), so a
parser downstream never fails the sweep for the wrong reason.

Nothing is sent anywhere. No Qt here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Union

from src.ai import context_budget as cb
from src.ai.llm_client import LLMProvider

URL = "http://127.0.0.1:9/v1"          #: never asked: nothing is sent

#: The model's name for each tier (the server profile the sweep stores
#: gives each its prompt size; "fits-120b" is also set to Large in
#: Settings ▸ Models, so it is Large whatever its window: finding B10).
NAMES = {"small": "fits-4b", "mid": "fits-24b", "large": "fits-120b",
         "frontier": "fits-frontier"}        # X.14: a model no piece saw, set to Frontier
PROMPT_SIZE = {"small": "compact", "mid": "standard", "large": "large", "frontier": "large"}


@dataclass
class Sent:
    """One request as the guard let it through (or refused it)."""
    prompt: str
    system: Optional[str]
    history: List[Dict[str, Any]]
    max_tokens: int
    asked_tokens: int                 #: the reply the caller asked for
    refused: str = ""
    how: str = ""

    def text(self) -> str:
        """Everything the model reads, as one string."""
        turns = "\n".join(str(m.get("content") or "") for m in self.history or ())
        return "\n".join(x for x in (self.system or "", turns, self.prompt or "") if x)


Reply = Union[str, Callable[[str, Optional[str], int], str]]


@dataclass
class Recorder:
    """A fake client: context, longest reply and tier set independently."""
    context_tokens: int
    output_tokens: int
    tier: str = "mid"
    reply: Reply = "NONE"
    provider: Any = LLMProvider.SERVER
    server_url: str = URL
    sent: List[Sent] = field(default_factory=list)
    refused: List[Sent] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.model = NAMES[self.tier]
        self.compact_prompts = self.tier == "small"

    # the client's one way in
    def generate_text(self, prompt: str = "", system_prompt: Optional[str] = None,
                      max_tokens: int = 4096, temperature: float = 0.7, *args: Any,
                      **kw: Any) -> str:
        if system_prompt is None:
            system_prompt = kw.get("system")
        history = kw.get("conversation_history")
        if history is None and args:
            for a in args:
                if isinstance(a, list):
                    history = a
        asked = int(max_tokens or 0)
        reply = min(asked, self.output_tokens) if self.output_tokens else asked
        got = cb.guard(self, prompt, system_prompt, history, reply)
        one = Sent(got.prompt, got.system, list(got.history or []), int(got.max_tokens or 0),
                   asked, got.refused, got.how)
        if got.refused:
            self.refused.append(one)
            return f"Error generating text: {got.refused}"
        self.sent.append(one)
        r = self.reply
        if callable(r):
            return r(got.prompt, got.system, len(self.sent))
        return r

    @property
    def asked(self) -> List[Sent]:
        """Every request, sent or refused."""
        return self.sent + self.refused


def set_up_profiles() -> None:
    """Store the stand-in server's profile and each tier's choices (in the
    test's own settings folder)."""
    from src.ai import model_limits, server_profiles
    server_profiles.save(URL, {"route": "completions", "models": {
        NAMES[t]: {"prompt_size": PROMPT_SIZE[t]} for t in NAMES}})
    model_limits.set_tier(model_limits.server_key(URL, NAMES["large"]), "large")
    model_limits.set_tier(model_limits.server_key(URL, NAMES["frontier"]), "frontier")

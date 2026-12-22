"""The Tests tab's instructions brought to the standard (piece S.12).

Every test's prompt is a function that returns (system, user). With
:func:`standard` over it:

* its system prompt is a job of the prompt bank (``tests.pov`` …), registered
  where it is written, word for word;
* the house rules go after it, once, in their short wording: the whole
  answer is lines the app reads, so the model is told not to invent, never
  to "say so" outside those lines;
* the app's own words are the kind's: the system prompt, and only the lines
  of the request listed in :data:`APP_LINES`; never the passage, a fact, a
  card or anyone's lines.

A Novel's request is the same but for the house rules; each test asks for
the same lines, and its parser is untouched. The relationships reading and
the emotional arc are asked the same way and use it too. No Qt.
"""

from __future__ import annotations

import functools
import inspect
import re
from typing import Any, Callable, Tuple

from src.ai import prompt_bank, prompt_mends, prompt_standard

SWITCH = "rules_tests"

#: The lines of a test's request that are the app's and name a Novel's part.
APP_LINES = re.compile(
    r"^(?:WHAT HAS BEEN ESTABLISHED SO FAR \(|For each character above |KNOWS: <|"
    r"THE FACTS SO FAR \(|Then, for anything new |Then one line on whether |TRUST: <|"
    r"ISSUE: FLAT \| <|Quote only words that are in the |HOW THEY SPEAK \(their own lines |"
    r"THE SPEAKERS AND THEIR USUAL LINES |THE NARRATORS AND HOW THEY TELL IT |"
    r"WHAT HAPPENED BEFORE THIS |THE CHAPTER, BY SCENE |"
    r"For .{1,80} and for .{1,80}, one block exactly like this|"
    r".{1,80}'S USUAL LINES \(from elsewhere in the book\):$)")


def sent(job: str, system: str, user: str, compact: bool = False) -> Tuple[str, str]:
    """(system, user) as sent, for the open project's kind."""
    tier = "small" if compact else "mid"
    if prompt_standard.kinds():
        system = prompt_standard.words(None, system)
        user = "\n".join(prompt_standard.slots(None, ln) if APP_LINES.match(ln) else ln
                         for ln in user.split("\n"))
    if prompt_mends.on(SWITCH) and prompt_mends.on(f"rules_{job}"):
        from src.ai import house_rules
        system = house_rules.with_rules(system, "lines", tier).strip()
    return system, user


def register(job: str, system: str) -> str:
    prompt_bank.register(f"tests.{job}", system)
    return f"tests.{job}"


def standard(job: str, system: str) -> Callable:
    """Over a function that returns (``system``, user)."""
    name = register(job, system)

    def over(build: Callable) -> Callable:
        signature = inspect.signature(build)

        @functools.wraps(build)
        def built(*args: Any, **kwargs: Any) -> Tuple[str, str]:
            compact = bool(signature.bind(*args, **kwargs).arguments.get("compact", False))
            _own, user = build(*args, **kwargs)
            return sent(job, prompt_bank.get(name, "small" if compact else "mid"), user, compact)
        return built
    return over

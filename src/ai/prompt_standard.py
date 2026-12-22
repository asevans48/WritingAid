"""A prompt brought to the standard (pieces S.10 on; X.14 (b) and (c)).

right_context.md's standard asks four things of every prompt the app sends:
its instructions are in the prompt bank, the house rules ride with it once,
the app's own words are the kind of writing's ("episode" for a podcast),
and it ends with the task's own instructions. The groups brought to it use
these helpers, so each is done the same way:

* :func:`bank`: the job's instructions from the prompt bank for the model;
* :func:`rules`: the house rules after them, once (a switch a group);
* :func:`words`: the app's instructions in the kind's words;
* :func:`line`: a line the app wrote around the writer's own names and
  quotes ("Planned characters not named in chapter prose: Mara"): only the
  words before the first quote or the list of names change.

A Novel's words never change here. ``prompt_mends`` holds the switches:
``rules_critique``, ``rules_analyze`` … (the house rules on each group of
prompts that had none) and ``report_kind`` (the kind's words where X.13 left a Novel's). No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Tuple

from src.ai import prompt_mends

HEAD = "=== HOUSE RULES ==="


def tier(llm: Any) -> str:
    from src.ai import house_rules
    return house_rules.tier_for(llm)


def bank(job: str, llm: Any = None) -> str:
    """The job's instructions for ``llm``'s tier, from the prompt bank."""
    from src.ai import prompt_bank
    return prompt_bank.get(job, tier(llm))


def register(job: str, text: str) -> str:
    """``text`` (a module's own system prompt, where it was written) as a job
    of the prompt bank; gives the text back."""
    from src.ai import prompt_bank
    prompt_bank.register(job, text)
    return text


def system(job: str, llm: Any, task: str, switch: str, project: Any = None,
           skip: Tuple[str, ...] = ()) -> str:
    """A job's system prompt as sent: from the bank, in the kind's words, with
    the house rules for ``task`` once. ``task`` "lines": the whole answer is
    lines the app reads (``house_rules.PROSE_ONLY``)."""
    from src.ai.chat_short import say                       # X.13: the kind's words
    return rules(say(project, bank(job, llm)), task, llm, project, skip, switch)


def rules(system: str, task: str, llm: Any = None, project: Any = None,
          skip: Tuple[str, ...] = (), switch: str = "rules_critique") -> str:
    """``system`` with the house rules for ``task`` after it, once (while
    the group's ``switch`` is on)."""
    if not prompt_mends.on(switch):
        return system
    from src.ai import house_rules
    return house_rules.with_rules(system or "", task, tier(llm), project, skip).strip()


def kinds(project: Any = None, switch: str = "report_kind") -> bool:
    """The app's words change here: not a Novel, and the switch is on
    (S.15: a group of the last batch names its own, ``kind_drafting`` …)."""
    return prompt_mends.on(switch) and not prompt_mends.novel(project)


def words(project: Any, text: str, book: str = "book", switch: str = "report_kind") -> str:
    """The app's own ``text`` in the kind's words (a Novel's unchanged),
    while ``switch`` is on."""
    if not text or not kinds(project, switch):
        return text
    from src.ai.chat_short import say
    return say(project, text, book=book)


def slots(project: Any, text: str, switch: str = "report_kind") -> str:
    """A format line in the kind's words, the words inside its <…> too
    (``project_kind.say`` leaves a tag's inside alone)."""
    if not text or not kinds(project, switch):
        return text
    return words(project, text.replace("<", "\uf8f0").replace(">", "\uf8f1"), switch=switch) \
        .replace("\uf8f0", "<").replace("\uf8f1", ">")


_DEFAULT_GENRE = re.compile(r"\bGeneral Fiction\b")
_NAMES_FROM = re.compile(r": |[\"“»]")


def line(project: Any, text: str) -> str:
    """One line the app wrote, with the writer's names or quotes in it: its
    words up to the first quote, or the first ": " (a list of names), in the
    kind's words. "General Fiction" (the genre when none is set) is "General"
    for another kind."""
    if not text or not kinds(project):
        return text
    text = _DEFAULT_GENRE.sub("General", text)
    m = _NAMES_FROM.search(text)
    at = m.start() if m else len(text)
    return words(project, text[:at]) + text[at:]

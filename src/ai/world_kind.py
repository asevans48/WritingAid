"""S.20 (21 Dec): the world, the cards and the chat's helpers to the standard
(``docs/publishing/pieces/371-…``; the batch's rules in brief 366).

Eight requests written in their own modules, outside the prompt bank and the
house rules: canon's Fill with AI (``canon_from_critique``), the world check
(``world_check``), the character profile and Strengthen a field
(``field_synthesizer``), story memory's decisions (``story_memory``), the
chat's Compact (``chat_sessions``), the older index's search summary
(``rag_system``) and the export's plot summary (``summary_exporter``). Two
switches in ``prompt_mends``, both in ``OFF`` until S.23 measures them:

* ``rules_world``: each module's system prompt read from the bank (registered
  there word for word where it is written) and the house rules after it,
  once: ``"lines"`` where the app reads or keeps the whole answer (the card's
  lines, the check's JSON, the profile's lines, a field's text, the
  decisions, the chat's summary, the export's summary), the rules for every
  task (``"plot"``) for the search summary, which the writer reads. The two
  field prompts' formats move after the evidence, so each request ends with
  its own instructions (X7);
* ``kind_world``: the app's own lines in the kind's words ("a novelist" and
  "a fiction writer" are "a writer"; the field prompts' "the manuscript"; the
  search summary's "a specific scene or chapter"). The writer's names, text,
  cards and every label the app reads stay as they are. A Novel's words never
  change.

With both off every request is letter for letter what it was. The same ways
as ``reading_kind`` (S.17) and ``people_kind`` (S.18), through
``prompt_standard``. No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, Tuple

from src.ai import prompt_mends
from src.ai import prompt_standard as ps

WORDS = "kind_world"
RULES = "rules_world"
#: The house rules' task where the app reads or keeps the whole answer
#: ("do not invent", never "say so" outside the lines), and the rules for
#: every task where the writer reads the answer.
LINES = "lines"
EVERY = "plot"

_NOVELIST = re.compile(r"\b(an?) novelist\b|\b([Nn])ovelist\b")


def rules_on() -> bool:
    return prompt_mends.on(RULES)


def kinds(project: Any = None) -> bool:
    """The app's words change: not a Novel, and ``kind_world`` is on."""
    return ps.kinds(project, WORDS)


def _writer(text: str) -> str:
    """"a novelist" and "a fiction writer" are "a writer"."""
    from src.ai.chat_kind import _plain
    text = _NOVELIST.sub(lambda m: "a writer" if m.group(1) else
                         ("Writer" if m.group(2) == "N" else "writer"), text)
    return _plain(text)


def words(project: Any, text: str) -> str:
    """The app's own ``text`` in the kind's words (``kind_world``)."""
    if not text or not kinds(project):
        return text
    return ps.words(project, _writer(text), switch=WORDS)


def own(job: str, text: str, llm: Any = None) -> str:
    """The module's instructions: ``text`` as written, or (``rules_world``
    on) the bank's for the model's tier (registered from ``text``)."""
    if not rules_on():
        return text
    return ps.bank(job, llm) or text


def rules(text: str, task: str, llm: Any = None, project: Any = None) -> str:
    """``text`` with the house rules for ``task`` after it, once
    (``rules_world``)."""
    return ps.rules(text, task, llm, project, switch=RULES)


def system(job: str, text: str, llm: Any, project: Any, task: str = LINES,
           say: Any = None) -> str:
    """A system prompt as sent: its instructions (from the bank when
    ``rules_world`` is on), said as the module says them today (``say``),
    in the kind's words, then the house rules once. Off: ``say(text)``."""
    got = own(job, text, llm)
    if say is not None:
        got = say(got)
    return rules(words(project, got), task, llm, project)


def split_format(text: str, at: str) -> Tuple[str, str]:
    """(the instructions, the format) of a system prompt whose format starts
    at ``at``; while ``rules_world`` is off, (``text``, "")."""
    if not rules_on() or at not in (text or ""):
        return text, ""
    head, _, tail = text.partition(at)
    return head.rstrip(), (at + tail).strip()


def fill(template: str, **slots: str) -> str:
    """``template`` with its ``{slot}``s filled, the writer's names last, so
    nothing in a name is read as a slot or changed."""
    out = template
    for key in sorted(slots, key=lambda k: k == "name"):
        out = out.replace("{" + key + "}", slots[key])
    return out

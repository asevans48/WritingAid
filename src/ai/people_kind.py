"""S.18 (21 Dec): the character, voice and proofreading prompts to the standard
(``docs/publishing/pieces/369-…``; the batch's rules in brief 366).

Six requests written in their own modules, outside the prompt bank and the
house rules: the character arc (``character_analysis``), the personality
snapshot (``personality_assessor``), the character interview
(``character_interview``), voice naming (``voice_naming``), the voice reading
(``voice_profile``) and proofreading (``proofread``). Two switches in
``prompt_mends``, both in ``OFF`` until S.23 measures them:

* ``rules_people``: each module's system prompt read from the bank (registered
  there word for word where it is written) and the house rules after it,
  once: ``"critique"`` for the arc and the snapshot (the writer reads them),
  ``"lines"`` for voice naming, the voice reading and proofreading (the app
  reads every line), the chat's for the interview (without the rules that
  would speak against answering in the character's voice: see
  :data:`INTERVIEW_SKIP`). The snapshot's and proofreading's formats move
  after the text, so each request ends with its own instructions;
* ``kind_people``: the app's own lines in the kind's words (the arc's and the
  snapshot's; the other four say none of a Novel's). The writer's text,
  names, notes and every label the app reads in an answer stay as they are.
  A Novel's words never change.

With both off every request is letter for letter what it was. The same ways
as ``reading_kind`` (S.17), through ``prompt_standard``. No Qt here.
"""

from __future__ import annotations

from typing import Any, Callable, Optional, Tuple

from src.ai import prompt_mends
from src.ai import prompt_standard as ps

WORDS = "kind_people"
RULES = "rules_people"
CRITIQUE = "critique"
LINES = "lines"
#: The interview answers as the character, so the chat's rules that speak
#: against that are left out: "if the project does not say, say so" (the
#: prompt has its own: "answer as they plausibly would and keep it small"),
#: "quote the manuscript … and say which chapter" (a judging rule), and "keep
#: the writer's voice" (the answer is in the character's).
INTERVIEW_SKIP: Tuple[str, ...] = ("no_inventing", "quote_exactly", "the_writers_voice")
#: Voice naming reads the writer's voice across every project: no project's
#: words to call the parts.
NAMING_SKIP: Tuple[str, ...] = ("kind_words",)


def rules_on() -> bool:
    return prompt_mends.on(RULES)


def kinds(project: Any = None) -> bool:
    """The app's words change: not a Novel, and ``kind_people`` is on."""
    return ps.kinds(project, WORDS)


def words(project: Any, text: str, book: str = "book") -> str:
    """The app's own ``text`` in the kind's words (``kind_people``);
    ``book="manuscript"``: "the book" is the whole work, as "a novel" is
    (the arc: "across a season", "across the season")."""
    if not text or not kinds(project):
        return text
    from src.ai.chat_kind import _plain                 # "a fiction writer" is "a writer"
    return ps.words(project, _plain(text), book=book, switch=WORDS)


def own(job: str, text: str, llm: Any = None) -> str:
    """The module's instructions: ``text`` as written, or (``rules_people``
    on) the bank's for the model's tier (registered from ``text``)."""
    if not rules_on():
        return text
    return ps.bank(job, llm) or text


def rules(text: str, task: str, llm: Any = None, project: Any = None,
          skip: Tuple[str, ...] = (), tier: Optional[str] = None) -> str:
    """``text`` with the house rules for ``task`` after it, once
    (``rules_people``); ``tier`` the wording's, when not the model's."""
    if not rules_on():
        return text
    if tier is None:
        return ps.rules(text, task, llm, project, skip, switch=RULES)
    from src.ai import house_rules
    return house_rules.with_rules(text or "", task, tier, project, skip).strip()


def system(job: str, text: str, llm: Any, project: Any, task: str,
           say: Optional[Callable[[str], str]] = None, skip: Tuple[str, ...] = (),
           tier: Optional[str] = None) -> str:
    """A system prompt as sent: its instructions (from the bank when
    ``rules_people`` is on), said as the module says them today (``say``),
    then the house rules once. Off: ``say(text)``, as before."""
    got = own(job, text, llm)
    if say is not None:
        got = say(got)
    return rules(got, task, llm, project, skip, tier)


# ── The personality snapshot and proofreading: the format last ──────────

def split_format(text: str, at: str) -> Tuple[str, str]:
    """(the instructions, the format) of a system prompt whose format starts
    at ``at``; while ``rules_people`` is off, (``text``, "")."""
    if not rules_on() or at not in (text or ""):
        return text, ""
    head, _, tail = text.partition(at)
    return head.rstrip(), at + tail


def format_last() -> bool:
    """A request ends with its format, after the text (``rules_people``)."""
    return rules_on()


# ── The interview ────────────────────────────────────────────────────────

INTERVIEW = "character.interview"
INTERVIEW_OOC = "character.interview_ooc"


def _head(ooc: bool) -> str:
    """Prompt 5's opening as ``character_prompts`` writes it, with
    ``{name}`` and ``{point}`` for the character and the point."""
    from src.ai import character_prompts as cp
    if ooc:
        return cp.interview_ooc_system("{name}", "{point}", "", [], "", "") \
            .split("WHO THEY ARE", 1)[0]
    return cp.interview_system("{name}", "{point}", "", [], "", "").split("\n\nWHO YOU ARE", 1)[0]


ps.register(INTERVIEW, lambda: _head(False))
ps.register(INTERVIEW_OOC, lambda: _head(True))


def interview(text: str, name: str, point: str, ooc: bool, llm: Any, project: Any) -> str:
    """The interview's system prompt as sent: its opening from the bank and
    the chat's house rules after it, once (``rules_people``); the voice
    block, the notes and what they know as they were."""
    if not rules_on():
        return text
    built = _head(ooc).replace("{name}", name).replace("{point}", point)
    if text.startswith(built):
        job = INTERVIEW_OOC if ooc else INTERVIEW
        bank = ps.bank(job, llm) or _head(ooc)
        text = bank.replace("{name}", name).replace("{point}", point) + text[len(built):]
    if ps.HEAD in text:
        return text
    from src.ai import house_rules              # the chat's rules, without the chat's genre
    got = house_rules.lines("chat", ps.tier(llm), project, INTERVIEW_SKIP)  # part (A.51)
    if not got:
        return text
    return f"{text.rstrip()}\n\n{ps.HEAD}\n" + "\n".join(f"- {x}" for x in got)

"""S.17 (21 Dec): the book check's and the editor's readings to the standard
(``docs/publishing/pieces/368-…``; the batch's rules in brief 366).

Eleven requests that read a part or the whole work for the writer (the
chapter digest, the editorial letter, loose threads, open promises, the
opening hook, the reader's eye, scene tension, the series recap, story so
far, the scene moment and cross-manuscript continuity) were written in their
own modules, outside the prompt bank and the house rules, and five said a
Novel's words to every kind of writing. Two switches in ``prompt_mends``,
both in ``OFF`` until S.23 measures them:

* ``rules_readings``: each module's system prompt read from the bank (it is
  registered there word for word where it is written) and the house rules
  after it, once: task ``"lines"`` where the app parses the whole answer (the
  digest's lines, loose threads', open promises', the hook's, scene
  tension's, continuity's tagged lines), ``"critique"`` where the writer
  reads it (the editorial letter, the reader's eye, the recap, story so far,
  the scene moment);
* ``kind_readings``: the app's own lines in the kind's words. The writer's
  text, titles, names and every tag or label the app reads in an answer stay
  as they are. A Novel's words never change.

With both off every request is letter for letter what it was. The same ways
as S.16's ``chat_kind`` (whose ``_plain`` turns "a fiction writer" into "a
writer"), through ``prompt_standard``. No Qt here.
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, Optional

from src.ai import prompt_mends
from src.ai import prompt_standard as ps

WORDS = "kind_readings"
RULES = "rules_readings"
#: The house rules' task for an answer the app reads line by line, and for
#: one the writer reads.
LINES = "lines"
LETTER = "critique"


def rules_on() -> bool:
    return prompt_mends.on(RULES)


def own(job: str, text: str, llm: Any = None) -> str:
    """The module's instructions: ``text`` as written, or (``rules_readings``
    on) the bank's for the model's tier (registered from ``text``)."""
    if not rules_on():
        return text
    return ps.bank(job, llm) or text


def rules(text: str, task: str, llm: Any = None, project: Any = None) -> str:
    """``text`` with the house rules for ``task`` after it, once
    (``rules_readings``)."""
    return ps.rules(text, task, llm, project, switch=RULES)


def system(job: str, text: str, llm: Any, project: Any, task: str,
           say: Optional[Callable[[str], str]] = None) -> str:
    """A reading's system prompt as sent: its instructions (from the bank
    when ``rules_readings`` is on), said as the module says them today
    (``say``), then the house rules once. Off: ``say(text)``, as before."""
    got = own(job, text, llm)
    if say is not None:
        got = say(got)
    return rules(got, task, llm, project)


def measured(raw: str, sent: str) -> str:
    """The system a module sizes its request with: as before (``raw``)
    while ``rules_readings`` is off, else what is sent."""
    return sent if rules_on() else raw


def kinds(project: Any = None) -> bool:
    """The app's words change: not a Novel, and ``kind_readings`` is on."""
    return ps.kinds(project, WORDS)


def words(project: Any, text: str, book: str = "book") -> str:
    """The app's own ``text`` in the kind's words (``kind_readings``)."""
    if not text or not kinds(project):
        return text
    from src.ai.chat_kind import _plain                 # "a fiction writer" is "a writer"
    return ps.words(project, _plain(text), book=book, switch=WORDS)


def slots(project: Any, text: str, book: str = "book", keep: Iterable[str] = ()) -> str:
    """A format the app wrote, in the kind's words, the words inside its
    <…> too; ``keep`` (the writer's names in it) and every [TAG] as they are."""
    if not text or not kinds(project):
        return text
    held = [k for k in keep if k]
    work = text
    for i, k in enumerate(held):
        work = work.replace(k, chr(0xF8E0 + i))
    work = words(project, work.replace("<", "\uf8f0").replace(">", "\uf8f1"), book=book)
    work = work.replace("\uf8f0", "<").replace("\uf8f1", ">")
    for i, k in enumerate(held):
        work = work.replace(chr(0xF8E0 + i), k)
    return work

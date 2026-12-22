"""S.19 (21 Dec): the companion and the submission package to the standard
(``docs/publishing/pieces/370-…``; the batch's rules in brief 366).

Seven requests written in their own modules, outside the prompt bank and the
house rules: the companion's reader pass, judge notes, three fixes and fix
options (``companion``), and the submission package's synopsis, query letter
and blurb (``submission_package``). Three switches in ``prompt_mends``, all in
``OFF`` until S.23 measures them:

* ``rules_companion``: each companion request's system prompt read from the
  bank (registered there word for word where it is written; the reader pass
  reads S.17's ``reading.reader``, the fix options the passage critique's
  ``passage.critique``) and the house rules after it, once, task ``"lines"``
  (the app reads every answer line by line); the judge's notes are a model's
  judgement shown as a note (decision 3), so its rules also say "your
  judgement is a note";
* ``rules_package_book``: the package's system prompt from the bank
  (``package.book``) and the house rules once, task ``"lines"``, as Z.19 gave
  the article's pitch;
* ``kind_companion``: the app's own lines of both in the kind's words: the
  reader's "a novel in progress", "how the chapter reads", the three fixes'
  "open issues in a chapter", the fix options' "fiction editor", and the
  package's "THE BOOK: …, a literary fiction novel of …" ("THE SHOW: …, a
  literary fiction podcast of 30 episodes (about 75,000 words), …"). The
  writer's text, names, title, genre and byline and every label the app
  reads (``HOOKS:``, ``KEEP``, ``NOTE P<n>:``, ``PICK``, ``SUGGESTION 1``)
  stay as they are. A Novel's words never change.

With all three off every request is letter for letter what it was. The same
ways as ``reading_kind`` (S.17) and ``people_kind`` (S.18), through
``prompt_standard``. No Qt here.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from src.ai import prompt_mends
from src.ai import prompt_standard as ps

WORDS = "kind_companion"
RULES = "rules_companion"
PACKAGE = "rules_package_book"
LINES = "lines"

READER_JOB = "reading.reader"          # S.17 registered it in ``companion``
JUDGE_JOB = "companion.judge"
FIXES_JOB = "companion.fixes"
FIX_JOB = "passage.critique"           # the passage critique's, which the fix options send
PACKAGE_JOB = "package.book"


def kinds(project: Any = None) -> bool:
    """The app's words change: not a Novel, and ``kind_companion`` is on."""
    return ps.kinds(project, WORDS)


def words(project: Any, text: str, book: str = "book") -> str:
    """The app's own ``text`` in the kind's words (``kind_companion``)."""
    if not text or not kinds(project):
        return text
    from src.ai.chat_kind import _plain                 # "a fiction writer" is "a writer"
    return ps.words(project, _plain(text), book=book, switch=WORDS)


def slots(project: Any, text: str) -> str:
    """A format the app wrote, in the kind's words, the words inside its
    <…> too; every heading the app reads as it is."""
    if not text or not kinds(project):
        return text
    work = words(project, text.replace("<", "\uf8f0").replace(">", "\uf8f1"))
    return work.replace("\uf8f0", "<").replace("\uf8f1", ">")


def _note_rule(llm: Any, project: Any) -> str:
    """The house rules' "your judgement is a note" line, for the model's tier."""
    from src.ai import house_rules, model_tier
    rule = next((r for r in house_rules.RULES if r.name == "a_note_not_a_flag"), None)
    if rule is None:
        return ""
    tier = ps.tier(llm)
    small = tier in (model_tier.SMALL, model_tier.MID, model_tier.NONE, "")
    return ps.words(project, rule.short if small else rule.full)


def system(job: str, text: str, llm: Any, project: Any, switch: str = RULES,
           say: Optional[Callable[[str], str]] = None, note: bool = False) -> str:
    """A system prompt as sent: its instructions (from the bank while
    ``switch`` is on), said in the kind's words (``say``), then the house
    rules once, task "lines" (``note``: with "your judgement is a note").
    With everything off: ``text``, as before."""
    on = prompt_mends.on(switch)
    got = (ps.bank(job, llm) or text) if on else text
    if say is not None:
        got = say(got)
    if not on:
        return got
    out = ps.rules(got, LINES, llm, project, switch=switch)
    if note and ps.HEAD in out:
        line = _note_rule(llm, project)
        if line and line not in out:
            out = f"{out}\n- {line}"
    return out


def _say(project: Any) -> Optional[Callable[[str], str]]:
    return (lambda t: words(project, t)) if kinds(project) else None


# ── The companion ────────────────────────────────────────────────────────

def reader_system(llm: Any, project: Any) -> str:
    """The reader pass's system prompt (``companion.READER_SYSTEM`` while the
    switches are off); "a novel in progress" is "a work in progress" for
    another kind, as the reader's eye says it."""
    from src.ai.companion import READER_SYSTEM
    say = None
    if kinds(project):
        from src.ai import reader_eye
        say = lambda t: words(project, reader_eye._work(project, t))    # noqa: E731
    return system(READER_JOB, READER_SYSTEM, llm, project, RULES, say)


def reader_prompt(project: Any, prompt: str) -> str:
    """The reader pass's request with its own instructions (after the
    part's text) in the kind's words; the text and headings as they were."""
    if not kinds(project):
        return prompt
    from src.ai import reader_eye
    head, mark, ask = (prompt or "").rpartition(reader_eye._ASKED)
    return head + slots(project, mark + ask) if mark else prompt


def judge_system(llm: Any, project: Any) -> str:
    from src.ai.companion import JUDGE_SYSTEM
    return system(JUDGE_JOB, JUDGE_SYSTEM, llm, project, RULES, _say(project), note=True)


def fixes_system(llm: Any, project: Any) -> str:
    from src.ai.companion import FIXES_SYSTEM
    return system(FIXES_JOB, FIXES_SYSTEM, llm, project, RULES, _say(project))


def fix_system(llm: Any, project: Any) -> str:
    """The fix options' system: the passage critique's own (as before), from
    the bank, "an experienced editor" and "the episode around it" for a
    Podcast, the house rules once."""
    from src.ai.passage_critique import SYSTEM_PROMPT
    return system(FIX_JOB, SYSTEM_PROMPT, llm, project, RULES, _say(project))


# ── The submission package ───────────────────────────────────────────────

def package_system(llm: Any, project: Any, sent: str) -> str:
    """The package's system prompt: ``sent`` (as before) while
    ``rules_package_book`` and ``kind_companion`` are off."""
    from src.ai.submission_package import SYSTEM
    from src.ai.chat_short import say as _kind
    if not prompt_mends.on(PACKAGE) and not kinds(project):
        return sent
    return system(PACKAGE_JOB, SYSTEM, llm, project, PACKAGE,
                  lambda t: words(project, _kind(None, t)))


#: The kinds whose own name reads as what the work is ("a podcast", "a video
#: series"); another names its manuscript ("a series" of articles, "a paper").
_NAMED = ("podcast", "video_series", "editorial_series")


def _parts(project: Any, scope: Optional[str]) -> int:
    from src.ai.submission_package import _manuscript
    return len(getattr(_manuscript(project, scope), "chapters", None) or [])


def work(project: Any, scope: Optional[str]) -> Optional[Dict[str, str]]:
    """What the package's lines call the work for another kind than a Novel
    ({"head": "SHOW", "noun": "podcast", "parts": "30 episodes"}), or None
    (a Novel, or ``kind_companion`` off)."""
    if not kinds(project):
        return None
    try:
        from src.data import publishing_goal as pg
        from src.models import project_kind as pk
        k = pg.own_kind(project, scope)
        if k == pk.NOVEL:
            return None
        n = _parts(project, scope)
        noun = pk.label(k).lower() if k in _NAMED else pk.words_for(project, "manuscript", k)[0]
        part = pk.words_for(project, "chapter", k)[0 if n == 1 else 1]
        return {"head": pk.words_for(project, "book", k)[0].upper(), "noun": noun.lower(),
                "parts": f"{n:,} {part.lower()}"}
    except Exception:
        return None


def book_line(f: Dict[str, Any], told: Optional[Dict[str, str]], line: str) -> str:
    """The package's "THE BOOK: …" line (``line``, as before), or in the
    kind's words: "THE SHOW: <title>, a <genre> podcast of 30 episodes
    (about 75,000 words), by <byline>." The title, genre and byline are the
    writer's, as set."""
    if not told:
        return line
    from src.ai import submission_package as sp
    return (f"THE {told['head']}: {f['title']}, a {sp._genre_phrase(dict(f, kind=told['noun']))} "
            f"of {told['parts']} ({sp._words_about(f['words'])}), "
            f"by {f['byline'] or '[Your name]'}.")


#: The query template's bracketed line about the author: the app's.
_ABOUT = "[A few lines about you: why you wrote this book, and any writing credits.]"


def template(kind: str, f: Dict[str, Any], told: Optional[Dict[str, str]], filled: str,
             project: Any) -> str:
    """The filled-in template as sent: ``filled`` (as shown on screen), or for
    another kind the same facts with the work called by its kind ("a
    literary fiction podcast, complete at …"). The screen's template is
    untouched."""
    if not told or kind not in ("synopsis", "query", "blurb"):
        return filled
    from src.ai import submission_package as sp
    out = sp.TEMPLATES[kind](dict(f, kind=told["noun"]))
    return out.replace(_ABOUT, words(project, _ABOUT))

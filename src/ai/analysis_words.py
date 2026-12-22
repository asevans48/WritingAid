"""The Analyze ▾ reports' instructions brought to the standard (piece S.11).

* :data:`SYSTEMS`: the reports' system prompts, word for word as they were,
  registered in the prompt bank (``analyze.report``, ``analyze.promises``,
  ``analyze.claims``, ``analyze.hook``); :func:`system` gives one with the
  house rules, in the kind's words;
* :func:`prompt`: the app's own words of a report's prompt in the kind's
  words: what comes before the project's material and after the text asked
  about, and the line that gives its place. The records, the plan, the
  targets and the text are never touched;
* for another kind than a Novel the prose report's list of genres is that
  kind's (a podcast is not asked whether it is a space opera first).

A Novel's prompt is unchanged. What is asked, and how it is read, too. No Qt.
"""

from __future__ import annotations

import re
from typing import Any

from src.ai import prompt_bank, prompt_mends, prompt_standard

SYSTEMS = {
    "report": ("You are an experienced fiction editor. Answer in Markdown with the "
               "sections asked for, and quote the chapter exactly when you cite it."),
    "promises": """You are a continuity editor ensuring consistency in storytelling.
Your job is to check if chapter content adheres to the author's stated promises and maintains character consistency.

Be thorough but fair. Not every deviation is a violation - stories can have nuance.
Only flag genuine issues that would confuse or disappoint readers.

For each issue you find:
1. Quote the specific problematic text
2. Explain why it's an issue
3. Suggest how to address it
""",
    "claims": ("You are a fact-checker for a newspaper. You say which sentences state a "
               "specific fact that needs a source. You do not judge whether it is true."),
    "hook": ("You are an editor of video and podcast scripts. You judge what a viewer or "
             "listener hears, not how it reads. You are honest and specific."),
}
for _name, _text in SYSTEMS.items():
    prompt_bank.register(f"analyze.{_name}", _text)

SWITCH = "rules_analyze"
#: The reports whose whole answer is lines the app reads.
LINES = ("claims", "hook")


def system(name: str, llm: Any = None, project: Any = None) -> str:
    """The report's system prompt as sent."""
    text = prompt_standard.words(project, prompt_standard.bank(f"analyze.{name}", llm))
    if not prompt_mends.on(f"rules_analyze_{name}"):  # S.14: measured, and put back
        return text
    return prompt_standard.rules(text, "lines" if name in LINES else "critique", llm, project,
                                 switch=SWITCH)


def report_system(analyzer: Any) -> str:
    """The four reports with their own prompt: that, with how to put a
    finding before the house rules."""
    from src.ai.critique_prompts import sent
    text = prompt_standard.bank("analyze.report", getattr(analyzer, "_llm", None)) \
        if analyzer.system == SYSTEMS["report"] else analyzer.system
    return sent(analyzer, prompt_standard.words(getattr(analyzer, "project", None), text))


#: Where the project's material starts in each prompt.
_MATERIAL = re.compile(
    r"^(?:CHARACTER PROFILES|STORY PLAN \(|CHAPTER PLAN \(|PROJECT PROSE TARGETS|PROSE \(|"
    r"CHAPTER TEXT \(|STORY PROMISES TO CHECK)", re.M)
_PLACE = re.compile(r"^CHAPTER POSITION: Chapter \d+(?: of \d+)?$", re.M)

_GENRES = re.compile(r"Consider the full range: literary fiction, .*?, etc\. Explain")
#: The same sentence for the kinds that are not a Novel, by family.
GENRES = {
    "spoken": ("Consider the full range, true and made up: interview, documentary, true crime, "
               "history, science, news, memoir, conversation, comedy, drama, mystery, horror, "
               "satire, etc. Explain"),
    "article": ("Consider the full range: news report, feature, profile, investigation, "
                "explainer, opinion, essay, review, travel, memoir, science writing, satire, "
                "etc. Explain"),
}


def prompt(project: Any, text: str, body: str) -> str:
    """A report's prompt ``text`` over the writer's ``body``."""
    if not text or not prompt_standard.kinds(project):
        return text
    at = text.rfind(body) if body else -1
    end = at + len(body) if at >= 0 else len(text)
    first = _MATERIAL.search(text)
    start = min(first.start() if first else 0, at if at >= 0 else len(text))
    head, middle, tail = text[:start], text[start:end], text[end:]

    def say(part: str) -> str:
        genres = GENRES.get(prompt_mends.family(project))
        if genres:
            part = _GENRES.sub(genres, part)
        return prompt_standard.slots(project, part)
    middle = _PLACE.sub(lambda m: prompt_standard.words(project, m.group(0)), middle)
    return say(head) + middle + say(tail)

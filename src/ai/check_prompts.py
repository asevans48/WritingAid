"""X.13 (12 Dec): small plain faults in the critique and check prompts.

The 11 December reading (``docs/publishing/right_context.md``) found, in
this area:

* P7: a code comment sent to the model (``# Truncate if too long``, after
  the chapter in the promise check's prompt), and its promises labelled
  with emoji (:func:`promise_comment`, :func:`promise_labels`);
* P8: "CHAPTER TEXT (first 2500 words):" over a chapter that is shorter
  and sent whole (``report_fit.label`` fills in the real figure);
* P4: "anchor every action to a quote" said three times in one report:
  the system's bold rule, the format's last section and the editorial
  standards. :func:`report` keeps the format's (once, where the answer is
  shaped) and the standards';
* the passage critique asks for three rewrites while the editorial
  standards say "give one option", and its top-up and fix calls were sent
  without the rules of its first call (:func:`passage_system`);
* P10: the flag judges' answer line showed "1. KEEP / 2. DROP", which a
  small model can return as its answer (:func:`judge_answer_line`); the
  overly-descriptive verdict at temperature 0.7 (:func:`overdesc_temperature`).

Every change has a switch in ``prompt_mends`` (``comment_out``,
``true_figures``, ``anchor_once``, ``one_option``, ``judge_example``,
``overdesc_temp``, and ``kind_checks`` for the kind's words); with
``prompt_mends.OLD_WAY`` every request is as before. No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional, Tuple

from src.ai import prompt_mends
from src.ai.chat_short import say  # noqa: F401  (this area's kind's words)


# ── The promise check (P7) ───────────────────────────────────────────

COMMENT = "  # Truncate if too long"

OLD_LABELS = {"tone": "🎭 TONE", "plot": "📖 PLOT", "genre": "📚 GENRE",
              "character": "👤 CHARACTER"}
LABELS = {"tone": "TONE", "plot": "PLOT", "genre": "GENRE", "character": "CHARACTER"}


def promise_comment() -> str:
    """What follows the chapter in the promise check's prompt: the old code
    comment, or nothing."""
    return "" if prompt_mends.on("comment_out") else COMMENT


def promise_labels() -> Tuple[Dict[str, str], str]:
    """(the label of each kind of promise, the label of any other)."""
    if prompt_mends.on("comment_out"):
        return dict(LABELS), "PROMISE"
    return dict(OLD_LABELS), "📝"


# ── The critique reports (P4, P2) ────────────────────────────────────

#: The system's bold rule, said again by the format's last section.
_ANCHOR = re.compile(r"Every actionable suggestion must anchor to a specific [^—]*— [^.]*\. ")
#: The format's own words for it (each report's last section ends so).
_FORMAT_SAYS = "if you cannot name a specific passage"


def anchor_once(system: str, prompt: str) -> str:
    """``system`` without its "anchor every action to a quote" rule when the
    report's format says it (in its last section)."""
    if not prompt_mends.on("anchor_once") or _FORMAT_SAYS not in (prompt or ""):
        return system
    return _ANCHOR.sub("", system or "", count=1)


def report(analyzer: Any, prompt: str, system: str, project: Any = None) -> Tuple[str, str]:
    """A critique report's (prompt, system) as sent: the anchor rule once;
    the instructions in the kind's words (the system, the first line's
    "Chapter:" label and the format after the chapter; never the chapter,
    the context or the findings). A Novel's prompt is unchanged but the
    anchor rule."""
    from src.ai import critique_prompts                    # S.10: the standard
    system = anchor_once(system, prompt)
    if not prompt_mends.on("kind_checks") or prompt_mends.novel(project):
        return prompt, critique_prompts.sent(analyzer, system)
    prompt = critique_prompts.report(analyzer, prompt, project)
    system = say(project, system)
    chapter = getattr(analyzer, "_x10_chapter", None)
    whole = chapter[0] if chapter else ""
    at = prompt.rfind(whole) if whole else -1
    if at >= 0:
        head, body, tail = prompt[:at], whole, prompt[at + len(whole):]
        prompt = head + body + say(project, tail)
    lead = len(prompt) - len(prompt.lstrip())
    first, nl, rest = prompt[lead:].partition("\n")
    if first.startswith("Chapter:"):
        prompt = prompt[:lead] + say(project, first) + nl + rest
    return prompt, critique_prompts.sent(analyzer, system)


# ── The passage critique ─────────────────────────────────────────────

#: The editorial standards' "one option" line, and what the passage
#: critique says in its place (its options are its rewrites).
_ONE_OPTION = ("- Passage, effect, option: quote the passage, say what it does to a reader, and "
               "give one option for the author.")
_REWRITES = "- Passage and effect: quote the passage and say what it does to a reader."
_ONE_OPTION_COMPACT = "quote the passage, say its effect on a reader, give one option."
_REWRITES_COMPACT = "quote the passage and say its effect on a reader."


def without_one_option(system: str) -> str:
    """The standards' "give one option" taken out where three rewrites are
    asked for (the rewrites are the options)."""
    if not prompt_mends.on("one_option"):
        return system
    return (system or "").replace(_ONE_OPTION, _REWRITES).replace(_ONE_OPTION_COMPACT,
                                                                 _REWRITES_COMPACT)


def passage_system(first: str, bare: str) -> str:
    """The system prompt of the passage critique's top-up and fix calls:
    the first call's (``first``: its standards and house rules), or the bare
    one they had before."""
    return first if prompt_mends.on("one_option") and first else bare


# ── The flag judges (P10) ────────────────────────────────────────────

def judge_answer_line(yes: str, no: str, why_words: int = 12,
                      no_words: Optional[int] = None) -> str:
    """The judges' answer format: the old two example lines ("1. KEEP — …",
    "2. DROP — …"), or one line of placeholders a model cannot return as
    its answer."""
    no_words = why_words if no_words is None else no_words
    if not prompt_mends.on("judge_example"):
        return (f"1. {yes} — <why, under {why_words} words>\n"
                f"2. {no} — <why, under {no_words} words>")
    return (f"<item number>. {yes} or {no} — <why, under {max(why_words, no_words)} words>\n"
            f"(one line for every item, numbered as above)")


# ── Overly descriptive (P10) ─────────────────────────────────────────

def overdesc_temperature() -> float:
    """The passage verdict's temperature: 0.3, as the chapter's (0.7 before)."""
    return 0.3 if prompt_mends.on("overdesc_temp") else 0.7

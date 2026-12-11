"""The chat's lines about versions shown and versions left out, as proper
sentences (9 Dec).

The reasons a version was left out come from several checks and are
worded two ways: a phrase about the version ("it was the passage
unchanged", "switches to past tense", "retells “…”, which comes before
the passage") or a whole sentence ("“Mara” is still named after the
passage…"). Here a reason given for several versions is said once with
their number, a phrase gets a subject and a verb that agrees with it, and
a whole sentence is framed as the check's.
"""
from __future__ import annotations

import re
from typing import List

_NUMBERS = ("zero", "one", "two", "three", "four", "five", "six", "seven",
            "eight", "nine", "ten")
_IRREGULAR = {"was": "were", "is": "are", "has": "have", "does": "do"}
_ADVERBS = {"only", "also", "still", "now", "just"}
MOST_REASONS = 3


def number(n: int) -> str:
    return _NUMBERS[n] if 0 <= n < len(_NUMBERS) else f"{n:,}"


def _plural_verb(word: str) -> str:
    if word in _IRREGULAR:
        return _IRREGULAR[word]
    if re.search(r"(ch|sh|ss|x|z)es$", word):
        return word[:-2]
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word                                   # "re-wrapped", "said"


def _plural(phrase: str) -> str:
    """The phrase with its first verb made plural ("only" and the like
    passed over)."""
    words = phrase.split(" ")
    for i, w in enumerate(words):
        if w in _ADVERBS:
            continue
        words[i] = _plural_verb(w)
        break
    return " ".join(words)


def _is_phrase(reason: str) -> bool:
    """A phrase about the version: starts with a lower-case verb."""
    first = reason.split(" ", 1)[0]
    return bool(re.fullmatch(r"[a-z][a-z-]*", first)) and (
        first in _IRREGULAR or first in _ADVERBS or first.endswith(("s", "ed")))


def _clean(reason: str) -> str:
    reason = " ".join((reason or "").split())
    if reason.startswith("it "):
        reason = reason[3:]
    return reason.rstrip(".") if not reason.endswith("…") else reason


def _clause(reason: str, count: int, total: int) -> str:
    """One reason, for ``count`` of ``total`` versions left out."""
    if count == total:
        who = "it" if count == 1 else "both" if count == 2 else f"all {number(count)}"
    else:
        who = number(count)
    if reason.startswith("the model said"):
        return f"for {who}, {reason}"
    if not _is_phrase(reason):
        return f"{who} failed a check ({reason})"
    return f"{who} {reason if count == 1 else _plural(reason)}"


def left_out_line(reasons: List[str]) -> str:
    """'I left out two versions: both were the passage unchanged.' Empty
    when nothing was left out."""
    reasons = [r for r in (_clean(r) for r in reasons or []) if r]
    if not reasons:
        return ""
    total = len(reasons)
    counts: dict = {}
    for r in reasons:
        counts[r] = counts.get(r, 0) + 1
    groups = list(counts.items())
    shown = groups if len(groups) <= MOST_REASONS + 1 else groups[:MOST_REASONS]
    clauses = [_clause(r, c, total) for r, c in shown]
    rest = sum(c for _, c in groups[len(shown):])
    if rest:
        clauses.append(f"{number(rest)} for other reasons")
    if len(clauses) == 1:
        body = clauses[0]
    else:
        sep = "; " if any("," in c for c in clauses[:-1]) else ", "
        body = sep.join(clauses[:-1]) + f"{sep}and {clauses[-1]}"
    head = f"I left out {number(total)} version{'s' if total != 1 else ''}: "
    end = "" if body.endswith(("…", ".", "!", "?")) else "."
    return head + body + end


def lead_line(n: int, kind: str, label: str) -> str:
    """'Here is one revision of your selection, written by the model.
    Nothing changes until you choose.'"""
    if kind == "rephrase":
        what = "way to say" if n == 1 else "ways to say"
    else:
        what = "revision of" if n == 1 else "revisions of"
    verb = "is" if n == 1 else "are"
    return (f"Here {verb} {number(n)} {what} {label}, written by the model. "
            "Nothing changes until you choose.")

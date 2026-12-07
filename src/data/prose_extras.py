"""Prose Profile's fields added in N.14: point of view, comparable authors
and "do not write" rules.

They live on ``ProseProfile`` as extra fields (it allows them), set only
when the writer has typed something: an empty field is removed, so a
project that never uses them saves exactly as before (rule 11). No Qt.

* ``get(pp, name)`` / ``set_(pp, name, value)`` for ``point_of_view`` and
  ``comparable_authors`` (text);
* ``rules(pp)`` / ``set_rules(pp, rules)`` for ``avoid`` (a list of short
  rules, kept in order, no duplicates, no blanks);
* ``purposes(pp)`` / ``set_purposes(pp, items)`` for ``on_purpose`` (A.49:
  what the writer breaks in their genre on purpose; the same shape as
  ``avoid``);
* ``lines(pp)``: ``[(label, text)]`` of those that are set, for the
  prompts that already take the profile;
* ``broken(pp, text)``: ``[(rule, count)]`` for rules a plain scan can
  check (a word or short phrase found in the text).
"""

from __future__ import annotations

import re
from typing import Any, List, Tuple

TEXT_FIELDS = ("point_of_view", "comparable_authors")
RULES = "avoid"
ON_PURPOSE = "on_purpose"
LABELS = {"point_of_view": "Point of view", "comparable_authors": "Comparable authors",
          "avoid": "Do not write", "on_purpose": "On purpose"}


def _extra(pp: Any) -> dict:
    extra = getattr(pp, "__pydantic_extra__", None)
    if extra is None:
        return {}
    return extra


def get(pp: Any, name: str) -> str:
    if pp is None:
        return ""
    v = _extra(pp).get(name, "")
    return v if isinstance(v, str) else ""


def set_(pp: Any, name: str, value: str) -> None:
    extra = _extra(pp)
    value = (value or "").strip()
    if value:
        extra[name] = value
    else:
        extra.pop(name, None)


def _list(pp: Any, name: str) -> List[str]:
    if pp is None:
        return []
    v = _extra(pp).get(name, [])
    return [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []


def _set_list(pp: Any, name: str, items: List[str]) -> None:
    out: List[str] = []
    for x in items or []:
        x = str(x).strip()
        if x and x.lower() not in {o.lower() for o in out}:
            out.append(x)
    extra = _extra(pp)
    if out:
        extra[name] = out
    else:
        extra.pop(name, None)


def rules(pp: Any) -> List[str]:
    return _list(pp, RULES)


def set_rules(pp: Any, items: List[str]) -> None:
    _set_list(pp, RULES, items)


def purposes(pp: Any) -> List[str]:
    """What the writer breaks in their genre on purpose (A.49)."""
    return _list(pp, ON_PURPOSE)


def set_purposes(pp: Any, items: List[str]) -> None:
    _set_list(pp, ON_PURPOSE, items)


def lines(pp: Any) -> List[Tuple[str, str]]:
    out = [(LABELS[n], get(pp, n)) for n in TEXT_FIELDS if get(pp, n)]
    if rules(pp):
        out.append((LABELS[RULES], "; ".join(rules(pp))))
    if purposes(pp):
        out.append((LABELS[ON_PURPOSE], "; ".join(purposes(pp))))
    return out


_PLAIN = re.compile(r"^[\w'’ ,.!?;:-]{2,160}$")


def broken(pp: Any, text: str) -> List[Tuple[str, int]]:
    """Rules that are a word or a phrase of any length (A.17; before, up to
    four words), and how often the text has them, ignoring case, curly
    apostrophes and line breaks. A rule that reads as an instruction
    ("avoid adverbs") is not a phrase and is not checked here."""
    out = []
    low = " ".join((text or "").lower().replace("’", "'").split())
    for rule in rules(pp):
        phrase = rule.strip().strip('"“”').strip()
        if not phrase or not _PLAIN.match(phrase):
            continue
        if re.match(r"(?i)^(?:avoid|no|never|don'?t|do not|use|keep|limit|less|fewer)\b", phrase) \
                and len(phrase.split()) > 2:
            continue
        p = " ".join(phrase.lower().replace("’", "'").split()).rstrip(".!?;:,")
        n = len(re.findall(r"(?<!\w)" + re.escape(p) + r"(?!\w)", low))
        if n:
            out.append((rule, n))
    return out


def notes_with(pp: Any) -> str:
    """The profile's notes followed by the N.14 fields that are set (for a
    prompt builder that only passes the notes on)."""
    base = (getattr(pp, "notes", "") or "").strip()
    more = "\n".join(f"{label}: {text}" for label, text in lines(pp))
    return "\n".join(x for x in (base, more) if x)

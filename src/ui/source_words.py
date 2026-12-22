""""Source" reads "Reference" for Academic writing (piece Z.11b).

A journalist's source is a paper's reference, and its claims check says
"uncited", not "unsourced". ``say(project, text)`` gives a text in the
kind's word (``project_kind.word(project, "source")``, which a writer can
rename like any kind's word). For every kind whose word is "source" the
text comes back unchanged, character for character.

**Called on a named list of texts, and nowhere else** (danger 13b): the
word "source" is far too common to swap everywhere, so it is not one of
``project_kind.SWAPPED``. The places that call it are listed in ``PLACES``;
a test walks them for the five other kinds and finds every text unchanged.

For a paper, four phrases read as a citation does, whatever the word:
"🔗 Source" (the right-click entry) reads "🔗 Cite", "Link a source…"
reads "Add a citation…", "Unsourced claim(s)" reads "Uncited claim(s)",
and "unsourced" "uncited".
"""

from __future__ import annotations

import re
from typing import Any, Tuple

# The screens whose texts pass through ``say`` (Z.11b's reading list).
PLACES: Tuple[str, ...] = (
    "src/ui/sources_view.py", "src/ui/source_links_ui.py", "src/ui/claims_ui.py",
    "src/ui/attributions_tab.py", "src/ui/claims_report_ui.py",
    "src/ui/style_checks_menu.py",          # the claim check's label (style_checks.KINDS)
    "src/ui/people_ui.py", "src/ui/plot/timeline_by_date.py",   # found by the Z.18 sweep
    "src/ui/people_timeline_ui.py",
)

ACADEMIC = "academic"

# A paper's phrases, longest first. Each is a whole phrase on screen.
PHRASES: Tuple[Tuple[str, str], ...] = (
    ("🔗 Source:", "🔗 Reference:"),        # the hover tip names the linked reference
    ("🔗 Source", "🔗 Cite"),                # right-click ▸ 🔗 Source ▸
    ("Link a source…", "Add a citation…"),
    ("Unsourced claims", "Uncited claims"),
    ("Unsourced claim", "Uncited claim"),
    ("unsourced claims", "uncited claims"),
    ("unsourced claim", "uncited claim"),
    ("Unsourced", "Uncited"),
    ("unsourced", "uncited"),
    ("sourced", "cited"),                    # "sourced, still open, or answered"
)
_PHRASE = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(a) for a, _b in PHRASES) + r")(?!\w)")
_PHRASE_FOR = dict(PHRASES)
# "a source", "Sources", "SOURCES": the word, with an article before it.
_WORD = re.compile(r"(?P<art>\b(?:[Aa]n?|AN?) )?\b(?P<w>sources?|Sources?|SOURCES?)\b")


def _words(project: Any) -> Tuple[str, str, str]:
    """(kind, one, many): the kind and its word for a source."""
    try:
        from src.models import project_kind as pk
        kind = pk.kind_of(project)
        one, many = pk.words_for(project, "source")
        return kind, one, many
    except Exception:
        return "", "Source", "Sources"


def changes(project: Any) -> bool:
    """True when this project's texts read another word for "source"."""
    if project is None:
        return False
    kind, one, many = _words(project)
    return kind == ACADEMIC or (one.lower(), many.lower()) != ("source", "sources")


def _cased(src: str, target: str) -> str:
    letters = [c for c in src if c.isalpha()]
    if len(letters) > 1 and all(c.isupper() for c in letters):
        return target.upper()
    if src[:1].isupper():
        return target[:1].upper() + target[1:]
    return target[:1].lower() + target[1:]


def say(project: Any, text: str) -> str:
    """``text`` with the kind's word for a source. Unchanged for every kind
    whose word is "source" (the five kinds that are not Academic writing)."""
    if not text or not isinstance(text, str) or not changes(project):
        return text
    kind, one, many = _words(project)
    work = text
    if kind == ACADEMIC:
        work = _PHRASE.sub(lambda m: _PHRASE_FOR[m.group(0)], work)

    def swap(m: re.Match) -> str:
        src = m.group("w")
        new = _cased(src, many if src.lower().endswith("s") else one)
        art = m.group("art")
        if not art:
            return new
        a = art.strip()
        an = new[:1].lower() in "aeiou"
        word = "an" if an else "a"
        if a.isupper() and len(a) > 1:
            word = word.upper()
        elif a[:1].isupper():
            word = word[:1].upper() + word[1:]
        return f"{word} {new}"
    return _WORD.sub(swap, work)


def word_pattern(project: Any):
    """For the kind sweep (``harness_kind_sweep.left_over``): the pattern
    that finds "source" left on a screen of a project whose word is
    another, or None."""
    if not changes(project):
        return None
    return re.compile(r"\b(?:un)?sourc(?:es?|ed)\b", re.IGNORECASE)


__all__ = ["PLACES", "PHRASES", "say", "changes", "word_pattern"]

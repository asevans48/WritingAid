"""The editor's flags for the checks for the ear (piece F.5).

The other style checks read the paragraph as typed (F.4 then drops any flag
lying wholly on a cue or a label). The ear checks count words and read
whole sentences, so a speaker label or an inline cue would change what they
find: they read the paragraph with the script's marks blanked
(``script_marks.mask``, same length, so every offset still points at the
same word). A Novel's text is not blanked, and a Novel with none of these
ticked reads exactly as before (the other kinds keep their cache key).
"""

from __future__ import annotations

from typing import Any, Iterable, List, Set, Tuple

from src.utils.ear_checks import EAR_KIND_SET


def split(kinds: Iterable[str], rules: Any = None) -> Tuple[Set[str], Set[str]]:
    """(the other ticked kinds, the ticked ear kinds). None of the ear kinds
    run for a transcript brought in (G.8: ``rules._ear_off``, set by
    ``transcript_ui.attach``) until the writer turns them on for it."""
    kinds = set(kinds)
    ear = kinds & EAR_KIND_SET
    if ear and getattr(rules, "_ear_off", False):
        return kinds - ear, set()
    return kinds - ear, ear


def issues(rules: Any, text: str, ear: Set[str]) -> List[Any]:
    """The ear kinds' issues for one paragraph (cached beside the others)."""
    from src.data import script_marks
    from src.utils.style_checks import analyze_paragraph
    spoken = script_marks.mask(getattr(rules, "project", None), text)
    key = ("ear", spoken, frozenset(ear))
    cache = rules._style_cache
    found = cache.get(key)
    if found is None:
        found = analyze_paragraph(spoken, ear)
        for i in found:
            i.text = text[i.start:i.end]            # what is on the page
        if len(cache) > 4000:
            cache.clear()
        cache[key] = found
    return list(found)

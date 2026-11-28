"""The editor's flags for unsourced claims (piece F.8).

``claim_checks`` finds the sentences that state a fact, figure, date, quote
or allegation. This module turns them into the editor's style flags, kind
``"claim"`` ("Unsourced claims" in ✓ Checks ▾ ▸ Style checks), and drops
the ones a source is attached to:

* **Sourced** means a source link (F.7, ``source_links``) covers words of
  the sentence. In the open editor the links' live words are read from
  their text cursors (``source_links_ui.anchors``, kept on the
  highlighter); elsewhere from the links stored in the project's chapters.
  Attribution is per sentence, as an editor reads it: a link on the quote
  or on "said Mayor Ruiz" covers the sentence's claims.
* **Answered** ("Not a claim", "Common knowledge": ``claims_answers``) and
  "Ignore" are left out as every style flag's are.
* A Video series' or Podcast's cues are blanked first (F.4,
  ``script_marks.mask``), so ``[NOTE: source?]`` is not a claim.

**Only for a true story** (``source_links.applies``: Journalism, Editorial
series, or a project ticked "A true story"). For any other project, and
above all a Novel, ``split`` takes the kind away before anything runs, so
nothing is computed and every other flag (and cache key) is as before.

Drawn whether or not Style highlighting is on (a sourcing check, not a
style one), while ticked, and not while drafting (as every style check).
No Qt.
"""

from __future__ import annotations

from typing import Any, Iterable, List, Optional, Sequence, Set, Tuple

from src.utils.claim_checks import KIND, LABEL, Claim, find as _find

_LINKS_ATTR = "_source_anchors"            # set on the highlighter by source_links_ui


def applies(project: Any) -> bool:
    try:
        from src.data import source_links
        return source_links.applies(project)
    except Exception:
        return False


def split(rules: Any, kinds: Iterable[str]) -> Tuple[Set[str], bool]:
    """(the other ticked kinds, whether claims run here)."""
    kinds = set(kinds)
    if KIND not in kinds:
        return kinds, False
    kinds.discard(KIND)
    return kinds, applies(getattr(rules, "project", None))


def linked_words(rules: Any) -> List[str]:
    """The words pointed at a source: the open chapter's live links, or (with
    no editor) every link stored in the project."""
    anchors = getattr(rules, _LINKS_ATTR, None)
    if anchors:
        out = []
        for cur in list(anchors.values()):
            try:
                t = cur.selectedText().replace(" ", "\n").replace(" ", "\n")
            except Exception:
                continue
            if t.strip():
                out.append(t)
        return out
    project = getattr(rules, "project", None)
    cache = getattr(rules, "__dict__", {}).setdefault("_claim_links", {})
    key = id(project)
    if key not in cache:
        cache.clear()
        cache[key] = stored_links(project)
    return cache[key]


def stored_links(project: Any, chapter: Any = None) -> List[str]:
    try:
        from src.data import source_links as sl
        chapters = [chapter] if chapter is not None else [c for _s, c in sl.all_chapters(project)]
        return [a.content for c in chapters for a in sl.links_in(c) if (a.content or "").strip()]
    except Exception:
        return []


def _pieces(words: str) -> List[str]:
    return [p.strip() for p in words.split("\n") if len(p.strip()) >= 3]


def sourced(paragraph: str, claim: Claim, links: Sequence[str]) -> bool:
    """A link's words fall in the claim's sentence."""
    s0, e0 = claim.sentence
    for words in links:
        for piece in _pieces(words):
            at = paragraph.find(piece)
            while at >= 0:
                if at < e0 and at + len(piece) > s0:
                    return True
                at = paragraph.find(piece, at + 1)
    return False


def people(project: Any) -> List[str]:
    """F.9: the People's names (a true story's characters); a one-word name
    from them counts as a named person in an allegation."""
    try:
        from src.data import people_timeline
        return people_timeline.people_names(project)
    except Exception:
        return []


def claims_in(project: Any, paragraph: str, links: Sequence[str]) -> List[Claim]:
    """The paragraph's claims with no source attached (cues blanked)."""
    from src.data import script_marks
    spoken = script_marks.mask(project, paragraph)
    return [c for c in _find(spoken, people(project)) if not sourced(spoken, c, links)]


def issues(rules: Any, text: str) -> List[Any]:
    """The style flags for one paragraph's unsourced claims."""
    from src.data import script_marks
    from src.utils.style_checks import StyleIssue
    project = getattr(rules, "project", None)
    spoken = script_marks.mask(project, text)
    cache = getattr(rules, "_style_cache", None)
    names = tuple(people(project))
    key = ("claim", spoken) + ((names,) if names else ())
    found = cache.get(key) if cache is not None else None
    if found is None:
        found = _find(spoken, names)
        if cache is not None:
            if len(cache) > 4000:
                cache.clear()
            cache[key] = found
    links = linked_words(rules)
    out = []
    for c in found:
        if links and sourced(spoken, c, links):
            continue
        out.append(StyleIssue(KIND, c.start, c.end, text[c.start:c.end], c.message))
    return out


def only(rules: Any, text: str) -> List[Any]:
    """The claims alone, for a paragraph drawn with Style highlighting off
    (empty unless ticked here), with what the writer left out removed."""
    if KIND not in getattr(rules, "_style_kinds", ()) or not applies(getattr(rules, "project", None)):
        return []
    return _kept(rules, issues(rules, text))


def _kept(rules: Any, found: List[Any]) -> List[Any]:
    from src.utils.spell_checker import _apos
    ignored = getattr(rules, "_style_ignored", set())
    found = [i for i in found if (i.kind, _apos(i.text.strip().lower())) not in ignored]
    project = getattr(rules, "project", None)
    if found and project is not None and getattr(rules, "_hide_intended", True):
        from src.ai.intentional import hide_intended_issues
        found = hide_intended_issues(project, found)
    return found


def document_claims(project: Any, text: str, links: Optional[Sequence[str]] = None
                    ) -> List[Tuple[int, Claim, bool]]:
    """Every claim in a chapter's text, as (paragraph offset, claim, sourced),
    cues blanked. ``links``: the chapter's linked words."""
    from src.data import script_marks
    links = list(links or [])
    names = people(project)
    out = []
    pos = 0
    for para in text.split("\n"):
        spoken = script_marks.mask(project, para)
        for c in _find(spoken, names):
            out.append((pos, c, sourced(spoken, c, links)))
        pos += len(para) + 1
    return out

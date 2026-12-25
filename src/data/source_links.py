"""Which text points at which source (piece F.7).

A link is one of the chapter's **existing annotations** (F.0 §4), so no
field is added to any model and a Novel's file is unchanged:

    Annotation(annotation_type="attribution", referenced_type="source",
               referenced_id=<source id>, referenced_name=<its name, or
               "Unnamed source" off the record>, content=<the linked text>,
               line_number=<where it was last seen>)

**The anchor is the linked text itself** (``content``), with the line as a
hint for which copy it is when the same words appear twice. Annotations
were anchored by ``line_number`` alone, which does not follow edits. Now:

* while the chapter is open, the editor follows the linked words as the
  writer types around them, and inside them (``source_links_ui``);
* when the chapter is saved, each link takes the words it now covers and
  the line they are on (``settle``); a link whose words are gone is found
  again by its text (a cut and paste) or, if the text is deleted, goes
  quietly. The source stays.

An older app sees an ordinary attribution, listed on its Attributions
screen with the linked words and the source's name, and keeps it.

Only a true story uses links (``applies``: Journalism, Editorial series, or
a project ticked "A true story"); for any other project nothing here runs.

No Qt.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional, Tuple

ATTRIBUTION = "attribution"
SOURCE = "source"
MAX_QUOTE = 2000                     # a link covers a quote or a claim, not a chapter


def applies(project: Any) -> bool:
    """Sources are shown for this project (a true story)."""
    if project is None:
        return False
    try:
        from src.models import project_kind as pk
        return pk.true_story(project)
    except Exception:
        return False


def is_link(annotation: Any) -> bool:
    return (getattr(annotation, "annotation_type", "") == ATTRIBUTION
            and getattr(annotation, "referenced_type", None) == SOURCE)


def links_in(chapter: Any) -> List[Any]:
    return [a for a in (getattr(chapter, "annotations", None) or []) if is_link(a)]


def _clean_quote(text: str) -> str:
    return (text or "").replace(" ", "\n").replace(" ", "\n")


def make(chapter: Any, source: Dict[str, Any], quote: str, line: int) -> Any:
    """A new link on ``chapter`` from ``quote`` (at ``line``) to ``source``."""
    from src.models.project import Annotation
    from src.data import sources_store
    ann = Annotation(id=str(uuid.uuid4()), line_number=max(1, int(line or 1)),
                     annotation_type=ATTRIBUTION, content=_clean_quote(quote)[:MAX_QUOTE],
                     referenced_type=SOURCE, referenced_id=source.get("id"),
                     referenced_name=sources_store.outside_name(source))
    chapter.annotations.append(ann)
    return ann


def remove(chapter: Any, ids: Iterable[str]) -> int:
    ids = set(ids)
    before = len(chapter.annotations)
    chapter.annotations = [a for a in chapter.annotations if not (is_link(a) and a.id in ids)]
    return before - len(chapter.annotations)


def all_chapters(project: Any) -> List[Tuple[Optional[str], Any]]:
    try:
        return list(project.all_chapters())
    except Exception:
        ms = getattr(project, "manuscript", None)
        return [(None, c) for c in (getattr(ms, "chapters", None) or [])]


def uses(project: Any, sid: str) -> List[Tuple[Optional[str], Any, Any]]:
    """Every place ``sid`` is used: (manuscript scope, chapter, link), in
    reading order. A link whose words are no longer in its chapter's text
    is left out (it goes at that chapter's next save)."""
    out = []
    for scope, ch in all_chapters(project):
        text = getattr(ch, "content", "") or ""
        for a in links_in(ch):
            if a.referenced_id != sid:
                continue
            if text and a.content and a.content not in text:
                continue
            out.append((scope, ch, a))
    return out


def use_counts(project: Any) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for _scope, ch in all_chapters(project):
        text = getattr(ch, "content", "") or ""
        for a in links_in(ch):
            if text and a.content and a.content not in text:
                continue
            counts[a.referenced_id] = counts.get(a.referenced_id, 0) + 1
    return counts


def links_to(project: Any, sid: str) -> List[Any]:
    """Every link to ``sid`` as stored (words found or not)."""
    return [a for _scope, ch in all_chapters(project) for a in links_in(ch)
            if a.referenced_id == sid]


def unlink_all(project: Any, sid: str) -> List[str]:
    """Take every link to ``sid`` off the text (the text itself stays);
    returns the ids of the links taken off."""
    gone: List[str] = []
    for _scope, ch in all_chapters(project):
        ids = [a.id for a in links_in(ch) if a.referenced_id == sid]
        if ids:
            remove(ch, ids)
            gone.extend(ids)
    return gone


def rename(project: Any, source: Dict[str, Any]) -> int:
    """Every link to ``source`` shows its current outside name (so an
    older app's Attributions screen is up to date); returns how many
    changed."""
    from src.data import sources_store
    name = sources_store.outside_name(source)
    n = 0
    for _scope, ch in all_chapters(project):
        for a in links_in(ch):
            if a.referenced_id == source.get("id") and a.referenced_name != name:
                a.referenced_name = name
                n += 1
    return n


# ── Finding the words again ────────────────────────────────────────────

def line_of(text: str, at: int) -> int:
    return text.count("\n", 0, max(0, at)) + 1


def find(text: str, quote: str, line_hint: int = 1) -> Optional[Tuple[int, int]]:
    """(start, end) of the copy of ``quote`` in ``text`` nearest the line
    ``line_hint``, or None when the words are not there."""
    if not quote or not text:
        return None
    best, best_gap, at = None, None, text.find(quote)
    while at >= 0:
        gap = abs(line_of(text, at) - (line_hint or 1))
        if best_gap is None or gap < best_gap:
            best, best_gap = at, gap
        at = text.find(quote, at + 1)
    return None if best is None else (best, best + len(quote))


def _before_the_blank(project: Any, chapter: Any) -> str:
    from pathlib import Path
    from src.models import blank_version
    path = getattr(project, "project_path", None)
    try:
        return blank_version.words_before(chapter, Path(path).parent if path else None)
    except Exception as e:                       # noqa: BLE001 - it could not be read
        print(f"[source links] the version before was not read: {e}")
        return ""


def settle(project: Any, chapter: Any, text: str,
           live: Optional[Dict[str, Tuple[int, int]]] = None, *,
           force: bool = False) -> Dict[str, int]:
    """After an edit, before the chapter is saved: each link takes the
    words it now covers (``live``: link id → (start, end) in ``text``, from
    the open editor) and their line; a link with no live place is looked
    for by its words; one that is found nowhere goes, unless the version in
    use began blank and the one before it has the words. Returns counts
    {"kept", "moved", "dropped"}. Only for a true story."""
    counts = {"kept": 0, "moved": 0, "dropped": 0}
    if not (force or applies(project)) or chapter is None:
        return counts
    from src.data import sources_store
    names = {s["id"]: sources_store.outside_name(s) for s in sources_store.sources(project)}
    live = live or {}
    gone, left = [], None
    for a in links_in(chapter):
        span = live.get(a.id)
        if span is not None and span[1] > span[0] and text[span[0]:span[1]].strip():
            quote = text[span[0]:span[1]][:MAX_QUOTE]
            where = span
        else:
            where = find(text, a.content, a.line_number)
            if where is None:
                if left is None:                 # LF.8c: begun blank: the words are in the version before
                    left = _before_the_blank(project, chapter)
                if not (a.content and a.content in left):
                    gone.append(a.id)
                continue
            quote = text[where[0]:where[1]]
        line = line_of(text, where[0])
        changed = quote != a.content or line != a.line_number
        if a.referenced_id in names and a.referenced_name != names[a.referenced_id]:
            a.referenced_name = names[a.referenced_id]
            changed = True
        if changed:
            a.content = quote
            a.line_number = line
            a.updated_at = datetime.now()
            counts["moved"] += 1
        else:
            counts["kept"] += 1
    if gone:
        counts["dropped"] = remove(chapter, gone)
    return counts

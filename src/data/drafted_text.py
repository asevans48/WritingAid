"""Which text in a project a model wrote (piece A.16, 4 Dec).

The writer's voice is measured from what the writer wrote, never from
what a model wrote: without this, each drafted chapter would be measured
against the chapters drafted before it and the voice would drift toward
the model's.

**The record** is kept in ``<project>.drafted.json`` beside the project
file (``state_files``; written through ``safe_store``, as
``ratings_privacy`` keeps its file). The project file is not touched; the
record appears only when something is drafted or a chapter is marked;
an unreadable record is set aside and said, never taken for empty.

* :func:`record` — every landing of model prose: the chapter, the date,
  the model, how it came (Write mode, the long-form tags, the drafting
  flow) and each paragraph's text. One call line in the main window's
  ``_record_writer_insertion`` covers Write mode and the long-form tags.
* :func:`mark_not_mine` — a whole chapter marked "not my writing" (text
  a model wrote before this record existed, or a co-writer's).
* :func:`own_words` — the chapters' text with drafted paragraphs left
  out, and the figures (:class:`Own`). A drafted paragraph the writer has
  rewritten past the line (more than about a third of its words changed:
  ``rewrite_quality.similarity`` under :data:`REWRITTEN_BELOW`) is the
  writer's again; a lightly corrected one stays out; paragraphs the writer
  added are the writer's.
* :func:`voice_ready` — Enough, Thin or Not enough (:class:`Ready`), with
  the words for the chat. The two lines (:data:`THIN_BELOW`,
  :data:`ENOUGH_FROM`) are placeholders until A.17 measures them.

No Qt, no model.
"""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from src.data import safe_store

KIND = "drafted"
FORMAT_VERSION = 1
#: A drafted paragraph whose likeness to what is on the page now falls
#: under this counts as rewritten by the writer (question A.11 (k)).
REWRITTEN_BELOW = 0.65
#: The writer's own words: under THIN_BELOW is "not enough", from
#: ENOUGH_FROM is "enough", between is "thin". Measured in A.17 (its Outcome).
THIN_BELOW = 5000
ENOUGH_FROM = 14000

ENOUGH, THIN, NOT_ENOUGH = "enough", "thin", "not_enough"

_lock = threading.RLock()


def path_for(project: Any) -> Path:
    from src.data import state_files
    return state_files.own_path(project, KIND, KIND)


def _blank() -> Dict[str, Any]:
    return {"format_version": FORMAT_VERSION, "landings": [], "not_mine": []}


@dataclass
class Read:
    data: Dict[str, Any]
    unreadable: bool = False


def read(project: Any) -> Read:
    """The record; ``unreadable`` when the file was there but could not be
    read (it has been set aside by ``safe_store`` and the writer told)."""
    path = path_for(project)
    if not path.exists():
        return Read(_blank())
    data = safe_store.load(path, None, expect=dict)
    if data is None:
        return Read(_blank(), unreadable=True)
    data.setdefault("landings", [])
    data.setdefault("not_mine", [])
    return Read(data)


def _save(project: Any, data: Dict[str, Any]) -> bool:
    data["format_version"] = FORMAT_VERSION
    return bool(safe_store.save(path_for(project), data))


def paragraphs(text: str) -> List[str]:
    """Paragraphs: split on blank lines, else on line breaks."""
    text = (text or "").replace("\r\n", "\n").strip()
    if not text:
        return []
    parts = re.split(r"\n\s*\n", text) if re.search(r"\n\s*\n", text) else text.split("\n")
    return [p.strip() for p in parts if p.strip()]


def _norm(p: str) -> str:
    return " ".join(p.split()).lower()


def record(project: Any, chapter_id: str, prose: str, *, model: str = "", how: str = "") -> bool:
    """Keep a landing of model prose in ``chapter_id``. Returns whether it
    was kept (False: nothing to keep, or the record could not be written)."""
    paras = paragraphs(prose)
    if not chapter_id or not paras:
        return False
    with _lock:
        r = read(project)
        r.data["landings"].append({
            "chapter_id": str(chapter_id),
            "date": datetime.now().isoformat(timespec="seconds"),
            "model": str(model or ""),
            "how": str(how or ""),
            "paragraphs": paras,
        })
        return _save(project, r.data)


def mark_not_mine(project: Any, chapter_id: str, value: bool = True) -> bool:
    """A whole chapter marked as not the writer's (or, with False, as theirs again)."""
    with _lock:
        r = read(project)
        ids = [str(i) for i in r.data.get("not_mine") or []]
        if value and chapter_id not in ids:
            ids.append(str(chapter_id))
        elif not value and chapter_id in ids:
            ids.remove(chapter_id)
        else:
            return True
        r.data["not_mine"] = ids
        return _save(project, r.data)


def not_mine(project: Any) -> List[str]:
    return [str(i) for i in read(project).data.get("not_mine") or []]


# ── The writer's own words ─────────────────────────────────────────────

@dataclass
class Own:
    text_by_chapter: Dict[str, str] = field(default_factory=dict)   # the writer's own text
    words: int = 0                    # the writer's own words
    chapters: List[str] = field(default_factory=list)              # ids with any own words
    drafted_words: int = 0            # left out as drafted
    drafted_chapters: List[str] = field(default_factory=list)      # ids with drafted text left out
    not_mine: List[str] = field(default_factory=list)              # ids marked not the writer's
    unreadable: bool = False          # the record could not be read

    @property
    def text(self) -> str:
        return "\n\n".join(t for t in self.text_by_chapter.values() if t.strip())


def _count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9’']+", text or ""))


def _is_drafted(para: str, drafted: List[str], exact: set) -> bool:
    if _norm(para) in exact:
        return True
    from src.ai.rewrite_quality import similarity
    return any(similarity(para, d) >= REWRITTEN_BELOW for d in drafted)


def _chapters(project: Any) -> List[Any]:
    try:
        return [ch for _scope, ch in project.all_chapters()]
    except Exception:
        return list(getattr(getattr(project, "manuscript", None), "chapters", None) or [])


def own_words(project: Any, chapters: Optional[Iterable[Any]] = None) -> Own:
    """The writer's own text in ``chapters`` (all by default)."""
    from src.ai import adaptation
    r = read(project)
    by_ch: Dict[str, List[str]] = {}
    for land in r.data.get("landings") or []:
        if isinstance(land, dict):
            by_ch.setdefault(str(land.get("chapter_id", "")), []).extend(
                str(p) for p in land.get("paragraphs") or [])
    marked = set(str(i) for i in r.data.get("not_mine") or [])
    out = Own(unreadable=r.unreadable)
    for ch in (list(chapters) if chapters is not None else _chapters(project)):
        cid = str(getattr(ch, "id", ""))
        text = adaptation.text_of(project, ch) or ""
        if not text.strip():
            continue
        if cid in marked:
            out.not_mine.append(cid)
            out.drafted_words += _count(text)
            continue
        drafted = by_ch.get(cid) or []
        if not drafted:
            out.text_by_chapter[cid] = text
            out.words += _count(text)
            out.chapters.append(cid)
            continue
        exact = {_norm(d) for d in drafted}
        keep, left = [], 0
        for para in paragraphs(text):
            if _is_drafted(para, drafted, exact):
                left += _count(para)
            else:
                keep.append(para)
        if left:
            out.drafted_words += left
            out.drafted_chapters.append(cid)
        if keep:
            own = "\n\n".join(keep)
            out.text_by_chapter[cid] = own
            out.words += _count(own)
            out.chapters.append(cid)
    return out


# ── Enough to measure a voice? ─────────────────────────────────────────

@dataclass
class Ready:
    state: str                         # ENOUGH, THIN or NOT_ENOUGH
    own: Own
    words: str                         # for the chat, with the counts


def _nums(project: Any, ids: List[str]) -> str:
    by_id = {str(getattr(c, "id", "")): getattr(c, "number", None) for c in _chapters(project)}
    ns = [str(by_id.get(i) or "?") for i in ids]
    return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " and " + ns[-1]


def voice_ready(project: Any, own: Optional[Own] = None) -> Ready:
    """Whether there is enough of the writer's own text to measure a
    voice, with the words the chat says (the counts in them)."""
    own = own if own is not None else own_words(project)
    try:
        from src.models import project_kind as pk
        w = pk.word(project, "chapter")
    except Exception:
        w = "chapter"
    ws = w + "s"
    n = len(own.chapters)
    lead = (f"I can only measure your voice from what you wrote yourself. This project has "
            f"{own.words:,} of your own words in {n} {w if n == 1 else ws}")
    left = own.drafted_chapters + [i for i in own.not_mine if i not in own.drafted_chapters]
    if left:
        many = len(left) > 1
        lead += (f" ({ws if many else w} {_nums(project, left)} "
                 f"{'were' if many else 'was'} written by a model or marked not yours, and "
                 f"{'are' if many else 'is'} left out)")
    lead += "."
    if own.unreadable:
        lead += (" The record of drafted text could not be read, so some of these words may "
                 "be a model's.")
    if own.words >= ENOUGH_FROM:
        return Ready(ENOUGH, own, lead)
    if own.words >= THIN_BELOW:
        return Ready(THIN, own, lead + " That is enough for a rough match: the rhythm of your "
                     "sentences can be trusted, your favourite words less so.")
    return Ready(NOT_ENOUGH, own, lead + " That is too little to match your voice well. You "
                 "can paste a sample of your writing, point me to another of your projects, or "
                 "go on with no voice measured.")

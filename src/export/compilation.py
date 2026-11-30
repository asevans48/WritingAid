"""The whole project as one export: a compilation (piece F.14).

``build`` puts the manuscripts the writer ticked, in their order, into one
``Compilation``: the exporters read it as they read a manuscript (title,
author, chapters). Its chapter list holds, for each manuscript, a
``PartPage`` (its title, what it is called, its word count) and then its
chapters. Each exporter writes a part page where it meets one, and one
table of contents after the title page.

Nothing in the project is changed: a chapter without a title is given its
heading ("Chapter 3", numbered within its own manuscript) on a copy.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.utils.markdown_editor import strip_markdown


@dataclass
class PartPage:
    """Where one manuscript starts inside a compilation."""
    title: str
    call: str
    words: int
    scope: Optional[str] = None
    id: str = ""
    content: str = ""
    number: int = 0
    word_count: int = 0
    is_part: bool = True


@dataclass
class Compilation:
    title: str
    author: str
    call: str
    parts: List[PartPage] = field(default_factory=list)
    chapters: List[Any] = field(default_factory=list)
    total_word_count: int = 0


def is_part(item: Any) -> bool:
    return bool(getattr(item, "is_part", False))


def parts_of(manuscript: Any) -> Optional[List[PartPage]]:
    """The part pages when ``manuscript`` is a compilation, else None."""
    parts = getattr(manuscript, "parts", None)
    return parts if isinstance(manuscript, Compilation) and parts else None


def words_in(chapters: List[Any]) -> int:
    """Counted from the text, as the standard manuscript's title page counts."""
    return sum(len(strip_markdown(getattr(c, "content", "") or "").split())
               for c in chapters if not is_part(c))


def _headed(project: Any, chapters: List[Any]) -> List[Any]:
    """The chapters, each untitled one as a copy with its heading."""
    from src.models.project_kind import say
    out = []
    for i, ch in enumerate(chapters, 1):
        if (getattr(ch, "title", "") or "").strip():
            out.append(ch)
            continue
        heading = say(project, f"Chapter {getattr(ch, 'number', None) or i}")
        try:
            out.append(ch.model_copy(update={"title": heading}))
        except Exception:
            import copy
            dup = copy.copy(ch)
            dup.title = heading
            out.append(dup)
    return out


def build(project: Any, scopes: List[Optional[str]], title: str, call: str,
          calls: Optional[Dict[Optional[str], str]] = None) -> Compilation:
    """The manuscripts ``scopes`` (None = main), in that order, as one.
    ``calls`` gives each one's word on its part page (default: its stored
    call)."""
    from src.data import export_choices as ec
    main = project.get_main_manuscript()
    author = (getattr(main, "author", "") or "").strip()
    comp = Compilation(title=(title or "").strip() or getattr(project, "name", "") or "Untitled",
                       author=author, call=(call or "").strip() or "Collection")
    from src.models import project_kind as pk
    for scope in scopes:
        ms = project.get_manuscript_for(scope)
        if ms is None:
            continue
        chapters = list(ms.chapters or [])
        with pk.as_manuscript(project, scope):    # G.1: each part in its own kind's words
            part = PartPage(title=project.scope_label(scope) or getattr(ms, "title", "") or "",
                            call=(calls or {}).get(scope) or ec.call_for(project, scope),
                            words=words_in(chapters), scope=scope)
            comp.parts.append(part)
            comp.chapters.append(part)
            comp.chapters.extend(_headed(project, chapters))
    comp.total_word_count = sum(p.words for p in comp.parts)
    return comp

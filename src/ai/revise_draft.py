"""The AI's draft of a revised chapter, beside the main one (A.30, 4 Dec).

The writer, 4 Dec: "the revised text goes into the new draft from the AI
highlighted … the finished draft can be made the main draft through the
tool. we save the old draft once it is no longer main and allow the user
to delete it through the tool."

A chapter's drafts are ``Chapter.revisions``; the main one is
``active_revision_number`` (the app's "Current Draft"). ``add_revision``
makes a new draft the main one, so the AI's draft is added here without
that. No stored format changes: a draft is a ``ChapterRevision`` with its
file, as every other.

* :func:`add` appends the AI's draft, leaving the main one alone.
* :func:`text_of` / :func:`save` read and write its words.
* :func:`make_main` labels the draft that was main ("Main draft before
  the revision of 4 Dec") and makes the AI's draft main; the old one is
  kept.
* :func:`delete` removes a draft that is not main (file and entry); the
  caller asks first (rule 15).

No Qt.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

AI_LABEL = "AI revision of {date}"
WAS_MAIN = "Main draft before the revision of {date}"


def _date() -> str:
    d = datetime.now()
    return f"{d.day} {d.strftime('%b')}"


def _rev(chapter: Any, number: int) -> Any:
    return next((r for r in getattr(chapter, "revisions", None) or []
                 if r.revision_number == number), None)


def add(chapter: Any, text: str, project_dir: Optional[Path] = None, *,
        notes: str = "") -> Any:
    """The AI's draft appended as a new draft that is **not** main. Its
    file is written when the chapter has a folder."""
    from src.models.project import ChapterRevision
    from src.data import safe_store
    revs = list(getattr(chapter, "revisions", None) or [])
    if not revs:
        # the chapter has never been saved as a draft: its text is draft 1, and main
        first = ChapterRevision(revision_number=1, content=chapter.content or "",
                                word_count=len((chapter.content or "").split()),
                                is_original=True,
                                file_path=f"{chapter.folder_path}/revision_001.md"
                                if getattr(chapter, "folder_path", "") else "")
        chapter.revisions.append(first)
        chapter.active_revision_number = 1
        if project_dir and first.file_path:
            chapter.ensure_folder(project_dir)
            safe_store.write_text(Path(project_dir) / first.file_path, first.content)
    num = max(r.revision_number for r in chapter.revisions) + 1
    path = f"{chapter.folder_path}/revision_{num:03d}.md" if getattr(chapter, "folder_path", "") \
        else ""
    rev = ChapterRevision(revision_number=num, content=text, file_path=path,
                          notes=notes or AI_LABEL.format(date=_date()),
                          label=notes or AI_LABEL.format(date=_date()),
                          parent_revision_number=chapter.active_revision_number,
                          word_count=len((text or "").split()))
    chapter.revisions.append(rev)
    if project_dir and path:
        chapter.ensure_folder(project_dir)
        safe_store.write_text(Path(project_dir) / path, text)
    return rev


def text_of(chapter: Any, number: int, project_dir: Optional[Path] = None) -> Optional[str]:
    if project_dir:
        got = chapter.load_revision_content(Path(project_dir), number)
        if got is not None:
            return got
    rev = _rev(chapter, number)
    return rev.content if rev is not None else None


def save(chapter: Any, number: int, text: str, project_dir: Optional[Path] = None) -> bool:
    """The AI's draft's words as the writer has them now. Never the main draft."""
    from src.data import safe_store
    rev = _rev(chapter, number)
    if rev is None or number == chapter.active_revision_number:
        return False
    rev.content = text
    rev.word_count = len((text or "").split())
    if project_dir and rev.file_path:
        chapter.ensure_folder(project_dir)
        safe_store.write_text_if_changed(Path(project_dir) / rev.file_path, text)
    return True


def make_main(chapter: Any, number: int, main_text: str,
              project_dir: Optional[Path] = None) -> int:
    """The AI's draft (``number``) made main. ``main_text`` is the main
    draft's words as the editor holds them: kept in that draft's file
    first. Returns the old main draft's number (0 when nothing changed)."""
    from src.data import safe_store
    old = chapter.active_revision_number
    ai = _rev(chapter, number)
    if ai is None or number == old:
        return 0
    from src.models import missing_version
    chapter.content = main_text                  # set_active_revision reads the new one in
    held = bool(project_dir and getattr(chapter, "folder_path", "")
                and missing_version.holds(chapter, Path(project_dir)))   # LF.23b: not its own words
    old = chapter.active_revision_number         # a new one, when its file must be let be
    was = _rev(chapter, old)
    if was is None:                              # main never kept as a draft: keep it now
        from src.models.project import ChapterRevision
        was = ChapterRevision(revision_number=old, content=main_text,
                              file_path=f"{chapter.folder_path}/revision_{old:03d}.md"
                              if getattr(chapter, "folder_path", "") else "")
        chapter.revisions.append(was)
    if not held:
        was.content = main_text
        was.word_count = len((main_text or "").split())
    if not (was.label or "").strip():
        was.label = WAS_MAIN.format(date=_date())
    if project_dir and was.file_path and not held:
        chapter.ensure_folder(project_dir)
        safe_store.write_text(Path(project_dir) / was.file_path, main_text)
    if not chapter.set_active_revision(number, Path(project_dir) if project_dir else None):
        return 0
    return old


def delete(chapter: Any, number: int, project_dir: Optional[Path] = None) -> bool:
    """A draft that is not main, removed with its file. The main draft is
    never deleted."""
    if number == chapter.active_revision_number:
        return False
    rev = _rev(chapter, number)
    if rev is None:
        return False
    if project_dir and rev.file_path:
        f = Path(project_dir) / rev.file_path
        if f.exists():
            f.unlink()
    chapter.revisions = [r for r in chapter.revisions if r.revision_number != number]
    return True

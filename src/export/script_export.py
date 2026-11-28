"""The Script and Transcript exports (piece F.11).

For a **Video series** the Export menu's Publisher Ready becomes **Export
Script**: the scripts as written, with the speakers, the cues and the
section headings. For a **Podcast** it becomes **Export Transcript**: what
is said, with the speaker labels and headings kept and the cues left out
(``script_marks.transcript_text``). F.0 §3, answered: each kind's export
takes Publisher Ready's place, so no Export menu grows; Publisher Ready
comes back when the kind is set to Novel.

Both write with the app's existing exporter (Word first; plain text, RTF
and OpenDocument too), on copies of the chapters: the script is never
changed. A compilation (F.14: the whole project, a part page before each
season or series) is written the same way.

No Qt.
"""

from __future__ import annotations

from typing import Any, List, Optional

SCRIPT, TRANSCRIPT = "script", "transcript"
ARTICLE = "article"                  # F.12: Editorial series and Journalism (article_export)
FOR_KIND = {"video_series": SCRIPT, "podcast": TRANSCRIPT,
            "editorial_series": ARTICLE, "journalism": ARTICLE}
MENU = {SCRIPT: "Export &Script", TRANSCRIPT: "Export &Transcript", ARTICLE: "Export &Article"}
LABELS = {SCRIPT: "Script", TRANSCRIPT: "Transcript", ARTICLE: "Article"}
TIPS = {SCRIPT: "The scripts as written, with speakers, cues and section headings (in place "
                "of Publisher Ready for a video series)",
        TRANSCRIPT: "What is said, with the speaker labels and headings; cues left out (in "
                    "place of Publisher Ready for a podcast)",
        ARTICLE: "One part or the whole series for the web and newsletters (Markdown, HTML "
                 "or Word): headline, standfirst, byline, pull quotes and sources; in place "
                 "of Publisher Ready"}
FORMATS = {"docx": "Word (*.docx)", "txt": "Plain text (*.txt)", "rtf": "Rich Text (*.rtf)",
           "odt": "OpenDocument (*.odt)"}


def entry(project: Any) -> Optional[str]:
    """"script", "transcript", "article" (F.12), or None (Publisher Ready,
    as before)."""
    if project is None:
        return None
    try:
        from src.models import project_kind as pk
        return FOR_KIND.get(pk.kind_of(project))
    except Exception:
        return None


def chapters_for(project: Any, manuscript: Any, what: str) -> List[Any]:
    """Copies of the manuscript's chapters (part pages kept as they are):
    the script as written, or its transcript."""
    from src.ai.media_package import chapter_text
    from src.data import script_marks as sm
    from src.export.compilation import is_part
    out = []
    for ch in getattr(manuscript, "chapters", None) or []:
        if is_part(ch):
            out.append(ch)
            continue
        text = chapter_text(project, ch)
        if what == TRANSCRIPT:
            text = sm.transcript_text(project, text)
        out.append(ch.model_copy(update={"content": text}))
    return out


def export(project: Any, manuscript: Any, path: str, fmt: str, what: str) -> bool:
    """Write the Script or the Transcript of ``manuscript`` (a manuscript
    or a F.14 ``Compilation``) to ``path`` in ``fmt``."""
    if what not in (SCRIPT, TRANSCRIPT):         # the Article has its own (article_export)
        return False
    from src.export.manuscript_exporter import ManuscriptExporter
    chapters = chapters_for(project, manuscript, what)
    if not chapters:
        return False
    return ManuscriptExporter(manuscript).export_document(path, fmt, chapters, title_page=True)

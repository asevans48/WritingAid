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
PAPER = "paper"                      # Z.14: Academic writing (paper_export)
FOR_KIND = {"video_series": SCRIPT, "podcast": TRANSCRIPT,
            "editorial_series": ARTICLE, "journalism": ARTICLE,
            "academic": PAPER}              # Z.14: the paper's own (the article's in Z.11)
MENU = {SCRIPT: "Export &Script", TRANSCRIPT: "Export &Transcript", ARTICLE: "Export &Article",
        PAPER: "Export &Paper"}
LABELS = {SCRIPT: "Script", TRANSCRIPT: "Transcript", ARTICLE: "Article", PAPER: "Paper"}
TIPS = {SCRIPT: "The scripts as written, with speakers, cues and section headings (in place "
                "of Publisher Ready for a video series)",
        TRANSCRIPT: "What is said, with the speaker labels and headings; cues left out (in "
                    "place of Publisher Ready for a podcast)",
        ARTICLE: "One part or the whole series for the web and newsletters (Markdown, HTML "
                 "or Word): headline, standfirst, byline, pull quotes and sources; in place "
                 "of Publisher Ready",
        PAPER: "The paper or one section (Word, Markdown or HTML): title, authors, abstract, "
               "keywords, the sections and the references in your citation style; in place "
               "of Publisher Ready"}
FORMATS = {"docx": "Word (*.docx)", "txt": "Plain text (*.txt)", "rtf": "Rich Text (*.rtf)",
           "odt": "OpenDocument (*.odt)"}
# G.3: the save box's tick for the Script ("also the shot list"): a second
# Word entry, so no new box is opened before the save box.
WITH_SHOTS = "Word, also the shot list (*.docx)"


def save_types(what: str) -> list:
    """(label, format, also the shot list) for the save box, Word first;
    then (G.4) the teleprompter and the captions (``prompter_export``)."""
    from src.export import prompter_export as pe
    out = [(FORMATS["docx"], "docx", False)]
    if what == SCRIPT:
        out.append((WITH_SHOTS, "docx", True))
    out += [(v, k, False) for k, v in FORMATS.items() if k != "docx"]
    out += [(label, k, False) for k, (label, _ext) in pe.FORMATS.items()]
    return out


def extension(fmt: str) -> str:
    """The file's extension for a format of ``save_types``."""
    from src.export import prompter_export as pe
    return pe.extension(fmt) if fmt in pe.FORMATS else fmt


def known(fmt: str) -> bool:
    from src.export import prompter_export as pe
    return fmt in FORMATS or fmt in pe.FORMATS


def entry(project: Any) -> Optional[str]:
    """"script", "transcript", "article" (F.12), "paper" (Z.14), or None (Publisher Ready,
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


def shot_list_chapter(project: Any, manuscript: Any, chapters: List[Any]) -> Optional[Any]:
    """G.3: the shot list of every script in ``chapters``, as one more
    section at the end of the export (a copy; nothing is stored)."""
    from src.data import script_columns as sc
    from src.export.compilation import is_part
    blocks = []
    n = 0
    for ch in chapters:
        if is_part(ch):
            continue
        n += 1
        title = (getattr(ch, "title", "") or "").strip() or str(n)
        blocks.append(sc.shot_list_text(project, getattr(ch, "content", "") or "", title))
    if not blocks:
        return None
    last = next(c for c in reversed(chapters) if not is_part(c))
    body = "\n\n".join(b.replace("\n", "\n\n") for b in blocks)
    return last.model_copy(update={"id": f"{last.id}-shot-list", "title": sc.shot_name(project),
                                   "content": body})


def _prompter(fmt: str) -> bool:
    from src.export import prompter_export as pe
    return fmt in pe.FORMATS


def export(project: Any, manuscript: Any, path: str, fmt: str, what: str,
           shots: bool = False) -> bool:
    """Write the Script or the Transcript of ``manuscript`` (a manuscript
    or a F.14 ``Compilation``) to ``path`` in ``fmt``; with ``shots`` (the
    Script only, G.3) the shot list follows the scripts. A format of
    ``prompter_export`` (G.4) writes the teleprompter or the captions."""
    if what not in (SCRIPT, TRANSCRIPT):         # the Article and the Paper have their own
        return False
    from src.export.manuscript_exporter import ManuscriptExporter
    chapters = chapters_for(project, manuscript, SCRIPT if _prompter(fmt) else what)
    if not chapters:
        return False
    if _prompter(fmt):                           # G.4: the teleprompter, the captions
        from src.export import prompter_export as pe
        return pe.export(project, chapters, path, fmt,
                         title=getattr(manuscript, "title", "") or "")
    if shots and what == SCRIPT:
        extra = shot_list_chapter(project, manuscript, chapters)
        if extra is not None:
            chapters = chapters + [extra]
    return ManuscriptExporter(manuscript).export_document(path, fmt, chapters, title_page=True)

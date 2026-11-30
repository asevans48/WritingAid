"""P.7: the harness's screens for the reader's eye across the book.

No model is built and nothing is sent: a sample reading (as the book's job
or the Companion would keep it) is written to the readiness file of a
sample project saved under the harness's scratch HOME, then drawn. Drawn,
not counted (the Critique and the Companion are counted as ``critique``
and ``companion``; a column, a section of the letter and a line in the
Companion's Reader's eye are not counted controls; rule 13):

* ``reader_eye_scorecard``: the Critique with the Hooks and drop-offs row
  filled for both chapters ("▲2 ▼1");
* ``reader_eye_letter``: the editorial letter with its new section, "How a
  reader may feel, chapter by chapter";
* ``reader_eye_companion``: the Companion's Reader's eye showing the kept
  reading, "From an earlier reading · critic, 30 Nov · Read again", with
  where a reader is hooked.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREENS: Dict[str, Tuple[str, str]] = {
    "reader_eye_scorecard": ("page", "The Critique's Hooks and drop-offs row, from kept "
                                     "Reader's eye readings (P.7)"),
    "reader_eye_letter": ("page", "The editorial letter's section: how a reader may feel, "
                                  "chapter by chapter (P.7)"),
    "reader_eye_companion": ("panel", "The Companion's Reader's eye showing a kept reading, "
                                      "with Read again (P.7)"),
}


def _quote(text: str, words: str) -> Dict[str, Any]:
    at = text.find(words)
    return {"quote": words if at >= 0 else "", "start": at, "end": at + len(words) if at >= 0
            else -1}


def sample_reading(text: str) -> Dict[str, Any]:
    """A reading as ``reader_eye.read_chapter`` keeps it, of ``text``."""
    from src.ai import reader_eye
    words = [w for w in text.replace("\n", " ").split(". ") if len(w.split()) >= 5]
    first = (words[0] if words else text[:40]).strip()[:60]
    last = (words[-1] if words else text[-40:]).strip()[:60]
    middle = (words[len(words) // 2] if words else text[:40]).strip()[:60]
    return {"hooks": [dict(_quote(text, first), why="the first line puts a question in my head"),
                      dict(_quote(text, last), why="the ending turns, and I need the next page")],
            "dips": [dict(_quote(text, middle), why="the weather repeats what I already feel")],
            "beats": [dict(_quote(text, last), why="a small ache; it lands")],
            "questions": ["What is in the letter?"],
            "overall": "Tense and quick; it leaves me uneasy and wanting the next chapter.",
            "model": "critic", "size": "large", "date": "2026-11-30T14:05:00",
            "text_hash": reader_eye.text_hash(text), "v": reader_eye.VERSION}


def _project(h: Any):
    from src.ai import reader_eye
    folder = Path(tempfile.mkdtemp(prefix="reader_eye_", dir=os.environ["HOME"]))
    project = h._sample_project()
    project.project_path = str(folder / "Sample.writerproj")   # never saved: only its side file
    for ch in project.manuscript.chapters:
        reader_eye.keep(project, ch.id, sample_reading(ch.content or ""), None)
    return project


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    project = _project(h)
    if name == "reader_eye_companion":
        from src.ai import reader_eye
        ed = h._chapter_editor(project)
        panel = h.PANELS["companion"](ed)
        ed._show_right_panel(panel)
        ch = project.manuscript.chapters[0]
        kept = reader_eye.current(project, ch.id, ch.content or "")
        panel.set_reader_report(reader_eye.to_report(kept, earlier=True))
        return ed, panel
    from src.ai import editorial_letter
    from src.ai import readiness as rd
    from PyQt6.QtWidgets import QApplication
    from src.ui import background
    page = h._page("critique", project)
    h._show_full(page)
    sc = page.scorecard
    background.wait_all(15000)                    # the scan the page starts on showing
    QApplication.processEvents()
    report = rd.book_report(project, None)
    sc._render(report)
    if name == "reader_eye_letter":
        letter = editorial_letter.write(None, project, None, report, save=False)
        sc.issues.letter = dict(letter, stale=False)
        sc.issues.show_letter(sc._titles())
    return page, page

"""G.17: the harness's screens for readers' comments.

A Novel sample of two chapters, a Word file made in a scratch folder with
two readers' comments and one reader's tracked changes, and a list of
notes for a Podcast. Drawn, not counted (rule 13: Import Readers'
Comments… is one entry in File, not counted, and a link at the foot of the
Feedback tab; Readers shows only once something is brought in, so a
project that never imports keeps its Feedback counts; the preview is new
and its figures are put to the writer):

* ``readers_preview_novel``: the preview of a Word file: each reader and
  how many notes, how many were placed on their words, on their chapter or
  not at all, the tracked changes and the suggestions they make, and the
  first notes;
* ``readers_preview_podcast``: a list of notes for a Podcast (Whose notes,
  an episode named in front of a note, a page, quoted words);
* ``readers_feedback_novel``: the side panel's Feedback tab with Readers:
  the reader filter, Go through them on the fix card, Dismiss a reader's
  notes…, a comment on its words, a suggested change, the notes for the
  whole manuscript;
* ``readers_card_novel``: the Companion's Next fixes card on a reader's
  suggested change (✓ Accept, Decline).

Nothing is brought in: the store is read from a sample in memory and the
sample project is never saved.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREENS: Dict[str, Tuple[str, str]] = {
    "readers_preview_novel": ("dialog", "Import readers' comments: the preview of a Word file "
                                        "with comments and tracked changes (G.17)"),
    "readers_preview_podcast": ("dialog", "Import readers' comments: a list of notes for a "
                                          "podcast, Whose notes (G.17)"),
    "readers_feedback_novel": ("panel", "Write side panel: Feedback with Readers (G.17)"),
    "readers_card_novel": ("panel", "Write side panel: the Companion's card on a reader's "
                                    "suggested change (G.17)"),
}

ONE = ("Rain fell on the *old* pier all night. Mara watched the boats come in.\n\n"
       "It was very, very cold on the water.")
TWO = ("Tobin burned the letter in the stove. Nobody saw him do it.\n\n"
       "The gulls came back at dawn.")
NOTES = ("Notes from Dee Okafor\n\n"
         "- Episode 1: the cold open runs long; “Rain fell on the old pier” could go.\n"
         "- Ep. 2, p. 1: who is Tobin? He needs an introduction before the letter.\n"
         "- \"The gulls came back\" is a lovely last line.\n"
         "- The music cues are too loud in the mix.\n")


def _project(kind: str = "novel"):
    from src.models import project_kind as pk
    from src.models.project import Chapter, Manuscript, WriterProject
    p = WriterProject(name="Saga", manuscript=Manuscript(title="The Pier"))
    p.project_path = "/nonexistent/Saga.writerproj"
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="The Storm", content=ONE),
                             Chapter(id="c2", number=2, title="The Letter", content=TWO)]
    if kind != "novel":
        pk.set_kind(p, kind)
    return p


def _word_file() -> str:
    import docx
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    def change(par, kind, text, before=None):
        el = OxmlElement("w:ins" if kind == "insert" else "w:del")
        el.set(qn("w:id"), str(len(text) + (1 if kind == "insert" else 50)))
        el.set(qn("w:author"), "Ana Ruiz")
        el.set(qn("w:date"), "2026-11-20T10:00:00Z")
        r = OxmlElement("w:r")
        t = OxmlElement("w:t" if kind == "insert" else "w:delText")
        t.text = text
        t.set(qn("xml:space"), "preserve")
        r.append(t)
        el.append(r)
        (before._r.addprevious(el) if before is not None else par._p.append(el))
    d = docx.Document()
    d.add_heading("Chapter 1", level=1)
    p = d.add_paragraph()
    p.add_run("Rain fell on the ")
    change(p, "delete", "old ", before=p.add_run("pier all night. "))
    d.add_comment(p.add_run("Mara watched the boats come in."),
                  text="Lovely image. Keep it.", author="Ana Ruiz")
    d.add_paragraph()
    d.add_comment(d.add_paragraph().add_run("It was very, very cold on the water."),
                  text="Two verys?", author="Ben Ode")
    d.add_heading("Chapter 2", level=1)
    p = d.add_paragraph()
    p.add_run("Tobin burned the letter in the ")
    change(p, "delete", "stove")
    change(p, "insert", "fire")
    p.add_run(". ")
    d.add_comment(p.add_run("Nobody saw him do it."), text="Who is watching here?",
                  author="Ana Ruiz")
    d.add_comment(d.add_paragraph().add_run("A line since cut from the book."),
                  text="This drags.", author="Ben Ode")
    path = Path(tempfile.mkdtemp(prefix="harness-readers-")) / "The Pier - notes from Ana.docx"
    d.save(str(path))
    return str(path)


def _sample_store(p) -> Dict[str, Any]:
    """What bringing the Word file in would keep, in memory only."""
    from src.data import reader_import as ri
    plan = ri.plan(p, None, ri.read_file(_word_file()), when="2026-11-27T10:15:00")
    data: Dict[str, Any] = {"format_version": 1, "imports": [], "manuscripts": {}}
    part = data["manuscripts"].setdefault("main", {"notes": [], "chapters": {}})
    for n, (cid, note) in enumerate(plan.kept()):
        note = dict(note, id=f"n{n}", dismissed=False, state="")
        if cid is None:
            part["notes"].append(note)
        else:
            part["chapters"].setdefault(cid, {"notes": []})["notes"].append(note)
    part["notes"].append({"id": "w1", "kind": "note", "reader": "Ben Ode",
                          "text": "The title could be stronger; something about the sea?",
                          "quote": "", "offset": -1, "place": "", "when": "2026-11-27T10:15:00",
                          "dismissed": False})
    return data


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QApplication
    from src.data import reader_import as ri
    from src.data import reader_notes as rn
    from src.models import project_kind as pk
    from src.ui import kind_words
    from src.ui import readers_ui as ui
    kind = "podcast" if name.endswith("podcast") else "novel"
    p = _project(kind)
    pk.set_current(p)
    kind_words.install_filter()
    if name.startswith("readers_preview"):
        if kind == "podcast":
            path = Path(tempfile.mkdtemp(prefix="harness-readers-")) / "Night Shift notes.md"
            path.write_text(NOTES, encoding="utf-8")
            src = ri.read_file(str(path), ["episode"])
        else:
            src = ri.read_file(_word_file())
        dlg = ui.PreviewDialog(None, p, None, src)
        dlg.show()
        kind_words.relabel(dlg)
        QApplication.processEvents()
        dlg.raise_()
        return dlg, dlg
    data = _sample_store(p)
    original = rn.read
    rn.read = lambda project: data if project is p else original(project)   # memory only
    ed = h._chapter_editor(p)
    if name == "readers_card_novel":
        ui.go_through(ed)
        kind_words.relabel(ed)
        QApplication.processEvents()
        return ed, ed.companion.panel
    ed._show_right_panel(ed.feedback_widget)
    QApplication.processEvents()
    ed.readers_view.refresh()
    kind_words.relabel(ed)
    QApplication.processEvents()
    return ed, ed.feedback_widget

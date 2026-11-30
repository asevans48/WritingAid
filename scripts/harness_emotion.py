"""C.3: the harness's screens for emotion in the Critique and in Suggestions.

A small Novel sample (two chapters; the second has two scenes, Mara the
point of view). No model is run: a stand-in gives fixed replies. Drawn, not
counted (rule 13: the Critique is counted as "critique", where the Emotion
tick box now shows unticked; a tick box is not a counted control, and the
report's tab shows only after a run, as every report's does):

* ``emotion_report_novel``: Revise ▸ Critique with Emotion ticked and the
  report from a stand-in model: the arc (a strip per character and its
  list), the model's notes with Right · Not right;
* ``emotion_report_scan``: the same run with no model: the scan by scene,
  named as one, and its told notes;
* ``emotion_book_novel``: the scorecard's Whole manuscript row with
  Emotion across the book (one chapter read by the stand-in, one scanned);
* ``emotion_suggestions_novel``: the Improve window's Suggestions after the
  passage's emotion was read: a Show the feeling version, and a version
  with the rewrite check's "changes Mara's fear to …" note.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREENS: Dict[str, Tuple[str, str]] = {
    "emotion_report_novel": ("page", "Critique ▸ the Emotion report from a stand-in model: the "
                                     "arc strips, the model's notes (C.3)"),
    "emotion_report_scan": ("page", "Critique ▸ the Emotion report with no model: the scan by "
                                    "scene and its told notes (C.3)"),
    "emotion_book_novel": ("page", "Critique ▸ the Whole manuscript row with Emotion across "
                                   "the book (C.3)"),
    "emotion_suggestions_novel": ("page", "Improve ▸ Suggestions keeping the emotion: Show the "
                                          "feeling, and a changed feeling noted (C.3)"),
}

MODEL = "mlx-community/Cydonia-24B-v3.1-4bit"
EARLIER = ("\"I'll take the tide at six,\" Mara said. \"Don't wait up.\"\n"
           "\"You always say that,\" Jonah said. \"And I always wait.\"\n"
           "Mara laughed and pulled on her coat. She was glad of him, though she never said "
           "so.\n")
SCENE_1 = ("Mara's hands would not stop shaking. She pressed them flat against the rail and "
           "watched the black water where the boat had been.\n"
           "\"Don't,\" Mara said when Jonah touched her shoulder. \"Not now.\"\n"
           "Jonah stepped back. \"I only meant to help,\" he said quietly.\n")
SCENE_2 = ("Later, Mara laughed at the harbour lights. She felt happy for the first time in "
           "weeks.\n"
           "\"Look,\" Jonah said. \"The boats are home.\"\n")
ARC_REPLY = ("BEAT: 1 | Mara | fear | 4 | \"hands would not stop shaking\"\n"
             "BEAT: 1 | Jonah | tenderness | 2 | \"I only meant to help\"\n"
             "BEAT: 2 | Mara | joy | 3 | \"Mara laughed at the harbour lights\"\n"
             "BEAT: 2 | Jonah | calm | 2 | \"The boats are home\"\n"
             "ISSUE: JUMP | Mara | 2 | \"Mara laughed at the harbour lights\" | from fear at "
             "the rail to joy with nothing between\n"
             "ISSUE: TOLD | Mara | 2 | \"She felt happy for the first time\" | the joy is "
             "named, not shown\n")
EMOTION_REPLY = ("CHARACTER: Mara\nFELT: fear | 4\nSHOWN BY: \"hands would not stop shaking\" "
                 "[1]\nTOLD OR SHOWN: TOLD\nEND\n")
SUGGESTIONS_REPLY = """WHAT WORKS:
- The rail and the black water carry the fear.

WHAT DOESN'T WORK:
- "would not stop shaking" is close to naming it.

ORDER AND FLOW:
- In order.

SUGGESTION 1 (tightened):
Mara's hands shook. She pressed them flat against the rail and watched the black water where the boat had been.
WHY: Shorter, the same fear.

SUGGESTION 2 (restructured):
She pressed her hands flat against the rail, but they would not stop shaking, and the black water lay where the boat had been.
WHY: One sentence; changes nothing she feels.

SUGGESTION 3 (new focus):
Mara stood calm and steady at the rail, smiling at the black water where the boat had been.
WHY: A quieter moment.

SUGGESTION 4 (show the feeling):
Mara's knuckles whitened on the rail. Below, the black water lay where the boat had been, and she could not look away from it.
WHY: Her body carries it.
"""


class _StandIn:
    """A stand-in model: fixed replies by the prompt asked (nothing runs)."""
    model = MODEL
    compact_prompts = False

    def generate_text(self, prompt="", system_prompt="", **kw):
        if "THE CHAPTER, BY SCENE" in prompt:
            return ARC_REPLY
        if "THE PASSAGE (paragraphs numbered)" in prompt:
            return EMOTION_REPLY
        return SUGGESTIONS_REPLY


def _novel():
    from src.models import project_kind as pk
    from src.models.project import Chapter, Character, Manuscript, WriterProject
    folder = Path(tempfile.mkdtemp(prefix="emotion_", dir=os.environ.get("HOME")))
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(folder / "The Pier.writerproj")
    p.manuscript.chapters = [
        Chapter(id="c1", number=1, title="Low Tide", content=EARLIER),
        Chapter(id="c2", number=2, title="The Pier", content=SCENE_1 + "\n***\n\n" + SCENE_2)]
    p.manuscript.chapters[1].planning.pov_character = "Mara"
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              personality="guarded, quick to anger",
                              notes="a harbour pilot; lost her brother at sea"),
                    Character(id="j", name="Jonah", character_type="major",
                              notes="gentle, talks too much when nervous")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_current(p)
    return p


def _report(p: Any, llm: Any, index: int = 1):
    from src.ai.analysis_reports import AnalysisKind
    from src.ai.chapter_analysis_agent import CritiqueOrchestrator
    from src.ai.critique_parts import run_in_parts
    ch = p.manuscript.chapters[index]
    return run_in_parts(CritiqueOrchestrator(primary_llm=llm, project=p),
                        [{"title": ch.title, "text": ch.content, "index": index, "id": ch.id}],
                        [AnalysisKind.EMOTION], "default", "")


def _suggestions(h: Any, p: Any):
    from src.ai import character_tests as ct
    from src.ai import passage_critique as pc
    from src.ui import ui_kit
    from src.ui.improve_window import ImproveWindow
    from src.ui.overdescription_panel import ReviewWorker
    from src.ui.passage_critique_dialog import SuggestionWorker
    ch = p.manuscript.chapters[1]
    text = ch.content
    s, e = pc.expand_to_sentences(text, 0, text.index("been.") + 5)

    class _Now(SuggestionWorker):
        def __init__(self, *a):
            super().__init__(*a, llm_factory=lambda: (_StandIn(), ""),
                             search_factory=lambda project: None)

        def start(self):
            self.run()

    class _Scan(ReviewWorker):
        def __init__(self, *a):
            super().__init__(*a, llm_factory=lambda: (None, "AI is off"))

        def start(self):
            self.run()

    real = ct.choice
    ct.choice = lambda: ct.Choice(MODEL, "", "default")      # a Character tier, by name
    try:
        ui_kit._settings().remove("improve_window")
        win = ImproveWindow(text, s, e, p, ch, tab="suggestions", selection=(s, e),
                            suggestion_worker=_Now, review_worker=_Scan,
                            rephrase_dialog=h._sample_rephrase())
        win.show()
        shown = next((i for i, v in enumerate(win.versions) if v.kind == "show"), 0)
        win.version_list.setCurrentRow(shown)
    finally:
        ct.choice = real
    return win, win


def _scroll_to_report(g: Any, app: Any) -> None:
    """The report in view (the Critique's page scrolls; the report is last)."""
    from PyQt6.QtWidgets import QScrollArea
    area = g.findChild(QScrollArea)
    if area is not None:
        app.processEvents()
        area.verticalScrollBar().setValue(area.verticalScrollBar().maximum())
        app.processEvents()
    from src.ai.analysis_reports import AnalysisKind
    tab = (getattr(g, "_report_tabs", None) or {}).get(AnalysisKind.EMOTION)
    if tab is not None:                         # the arc at the top of the report's view
        browser = tab[0]
        bar = browser.verticalScrollBar()
        browser.find("The arc")
        browser.ensureCursorVisible()
        app.processEvents()
        bar.setValue(min(bar.maximum(), bar.value() + browser.viewport().height() // 2))
        app.processEvents()


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QApplication
    from src.ai import character_tests as ct
    from src.ai import emotion_report as er
    from src.ai.analysis_reports import AnalysisKind
    from src.ui import analysis_menu
    from src.ui.grader_widget import GraderWidget
    app = QApplication.instance()
    p = _novel()
    real = ct.choice
    ct.choice = lambda: None                   # the stand-in is the Critique's own model
    try:
        if name == "emotion_suggestions_novel":
            ct.choice = real
            return _suggestions(h, p)
        g = GraderWidget()
        g.set_project(p)
        g.emotion_box.setChecked(True)          # the writer's tick (kept for this project)
        if name == "emotion_book_novel":
            _report(p, _StandIn())               # chapter 2 read and kept; chapter 1 scanned
            from src.ai import readiness as rd
            sc = g.scorecard
            sc._render(rd.book_report(p))
            h._show_full(g)
            sc._select_row(sc._row_of(rd.BOOK_ROW), None)
            h._settle(app)
            return g, g
        report = _report(p, None if name == "emotion_report_scan" else _StandIn())
        g._on_critique_finished(report)
        h._show_full(g)
        analysis_menu._show_result(g, AnalysisKind.EMOTION)
        h._settle(app)
        _scroll_to_report(g, app)
        return g, g
    finally:
        ct.choice = real
        er._SCANS.clear()

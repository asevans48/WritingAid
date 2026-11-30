"""G.5: the harness's screens for the pacing map.

The Critique's Hook and retention report after a no-model run, scrolled
to the pacing map, on scripts from ``benchmark/spoken/pacing.json``. Drawn,
not counted (rule 13: the map is part of an existing report's text; the
limit is a number box in the Length row's Change… panel, drawn on the
``runtime_profile_<kind>`` screens):

* ``pacing_map_video_series``: a video with B-roll, visual, on-screen
  text and graphic cues, one stretch over 45 s marked;
* ``pacing_map_podcast``: an episode with music and two voices and a
  stretch of one voice over 3 min;
* ``pacing_map_no_cues``: a video with no cues: one finding, not one per
  stretch.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Tuple

SCREENS: Dict[str, Tuple[str, str]] = {
    "pacing_map_video_series": ("page", "Critique, Hook and retention: the pacing map of a "
                                        "video, a stretch over 45 s marked (G.5)"),
    "pacing_map_podcast": ("page", "Critique, Hook and retention: the pacing map of an "
                                   "episode, one voice over 3 min (G.5)"),
    "pacing_map_no_cues": ("page", "Critique, Hook and retention: a video with no cues, one "
                                   "finding (G.5)"),
}
SCRIPT_FOR = {"pacing_map_video_series": "harbour-wall", "pacing_map_podcast": "night-log",
              "pacing_map_no_cues": "desk-update"}


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QApplication, QTextBrowser
    from src.models import project_kind as pk
    from src.models.project import Character
    from src.ui import kind_words
    data = json.loads((h.ROOT / "benchmark" / "spoken" / "pacing.json").read_text(
        encoding="utf-8"))
    sc = next(s for s in data["scripts"] if s["id"] == SCRIPT_FOR[name])
    p = h._kind_project(sc["kind"])
    p.characters = [Character(id=f"s{i}", name=n, character_type="major")
                    for i, n in enumerate(data["speakers"])]
    for ch in p.manuscript.chapters:
        ch.content = sc["text"]
        ch.word_count = len(sc["text"].split())
    pk.set_current(p)
    kind_words.install_filter()
    from src.ai.analysis_reports import AnalysisKind
    from src.ai.chapter_analysis_agent import CritiqueOrchestrator
    from src.ai.critique_parts import run_in_parts
    from src.ui import analysis_menu
    from src.ui.grader_widget import GraderWidget
    g = GraderWidget()
    g.set_project(p)
    ch = p.manuscript.chapters[0]
    report = run_in_parts(CritiqueOrchestrator(primary_llm=None, project=p),
                          [{"title": ch.title, "text": ch.content, "index": 0, "id": ch.id}],
                          [AnalysisKind.HOOK], "default", "")
    g._on_critique_finished(report)
    h._show_full(g)
    analysis_menu._show_result(g, AnalysisKind.HOOK)
    kind_words.relabel(g)
    QApplication.processEvents()
    browser = g.results_tabs.currentWidget().findChild(QTextBrowser)
    if browser is not None:                      # the map's heading and strip at the top
        browser.scrollToAnchor("pacing-map")
        bar = browser.verticalScrollBar()
        bar.setValue(max(0, bar.value() - browser.fontMetrics().height() * 3))
    return g, g

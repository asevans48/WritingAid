"""M.2: the harness's screens for checks scored from your answers.

Drawn, not counted (rule 13: a Novel's Prose Profile, Critique and Write
are counted as "prose_profile", "critique" and "write", and M.2 adds no
button, section or menu item to them). A Podcast sample with answers
recorded in its scratch readiness file:

* ``scored_profile_podcast``: Revise ▸ Prose Profile ▸ Checks open, each
  answered check's figure under its tick box and the other scored checks
  (a trial check, a model's notes) below;
* ``scored_hook_podcast``: the Critique's Hook & Retention report with a
  fake model's reading: Right · Not right on each measure, issue and
  model's note, one already answered;
* ``scored_card_podcast``: Write with the next-fix card offering a trial
  of a check that starts off ("Try “Hard to say” on this episode?").
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

SCREENS: Dict[str, Tuple[str, str]] = {
    "scored_profile_podcast": ("page", "Prose Profile ▸ Checks open, a Podcast with answers: "
                                       "each check's figure from your answers (M.2)"),
    "scored_hook_podcast": ("page", "Critique, the Hook report with a model's reading: Right · "
                                    "Not right on each scored line (M.2)"),
    "scored_card_podcast": ("page", "Write, the next-fix card in a Podcast offering a trial of "
                                    "Hard to say (M.2)"),
}


class _FakeModel:
    model = "Cydonia-24B"

    def generate_text(self, prompt, system_prompt="", **kw):
        return ("HOOK: NO — it opens on the weather\nPROMISE: who cut the power\n"
                "KEPT: NO — the ending is about tea")


def _answers(p) -> None:
    from src.data import answer_scores as sc
    from src.data import check_outcomes as co
    co.record(p, "filler", co.ACCEPTED, 17)
    co.record(p, "filler", co.NOT_A_PROBLEM, 3)
    co.record(p, "adverbs", co.ACCEPTED, 4)
    co.record(p, "adverbs", co.NOT_A_PROBLEM, 2)
    co.record(p, "passive", co.ACCEPTED, 9)
    co.record(p, "passive", co.NOT_A_PROBLEM, 11)
    co.record(p, sc.trial_check("misheard"), co.ACCEPTED, 3)
    co.record(p, sc.model_check("hook", "Cydonia-24B"), co.ACCEPTED, 5)
    co.record(p, sc.model_check("hook", "Cydonia-24B"), co.NOT_A_PROBLEM, 2)


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    import os
    from pathlib import Path
    from src.models import project_kind as pk
    from src.ui import kind_words
    p = h._kind_project("podcast")
    folder = Path(os.environ["HOME"]) / "scored"
    folder.mkdir(parents=True, exist_ok=True)
    p.project_path = str(folder / f"{name}.writerproj")
    from src.data import readiness_state as rs
    rs.readiness_path(p).unlink(missing_ok=True)
    pk.set_current(p)
    kind_words.install_filter()
    _answers(p)
    if name == "scored_profile_podcast":
        w = h._page("prose_profile", p)
        w.checks_row.toggle()
        h._show_full(w)
        kind_words.relabel(w)
        from PyQt6.QtCore import QTimer
        from PyQt6.QtWidgets import QScrollArea
        scroll = w.findChild(QScrollArea)
        row = w.checks_row
        if scroll is not None:                    # the figures in view once laid out
            QTimer.singleShot(0, lambda: scroll.ensureWidgetVisible(row.figures["filler"],
                                                                     0, 200))
        return w, w
    if name == "scored_hook_podcast":
        import json
        from src.ai.analysis_reports import AnalysisKind
        from src.ai.chapter_analysis_agent import CritiqueOrchestrator
        from src.ai.critique_parts import run_in_parts
        from src.ui import analysis_menu, answer_scores_ui
        from src.ui.grader_widget import GraderWidget
        data = json.loads((h.ROOT / "benchmark" / "spoken" / "hooks.json").read_text("utf-8"))
        for ch, sc in zip(p.manuscript.chapters, data["scripts"]):
            ch.content = sc["text"]
            ch.word_count = len(ch.content.split())
        g = GraderWidget()
        g.set_project(p)
        ch = p.manuscript.chapters[0]
        report = run_in_parts(CritiqueOrchestrator(primary_llm=_FakeModel(), project=p),
                              [{"title": ch.title, "text": ch.content, "index": 0,
                                "id": ch.id}], [AnalysisKind.HOOK], "default", "")
        g._on_critique_finished(report)
        h._show_full(g)
        analysis_menu._show_result(g, AnalysisKind.HOOK)
        st = answer_scores_ui._state(g)               # one line already answered
        if st["items"]:
            answer_scores_ui.on_critique_link(g, "score:0:right")
        kind_words.relabel(g)
        tab = g._report_tabs.get(AnalysisKind.HOOK)
        if tab is not None:                           # the scored lines in view
            from PyQt6.QtCore import QTimer
            bar = tab[0].verticalScrollBar()
            QTimer.singleShot(0, lambda: bar.setValue(bar.maximum()))
        return g, g
    from src.ai import readiness as rd
    w = h._page("write", p)
    h._show_full(w)
    w.manuscript_tree.rebuild()
    kind_words.relabel(w)
    ce = w.current_chapter_editor
    ce._show_right_panel(ce.companion.panel)
    ce.companion.panel.open_section("fixes")
    queue = ce.companion.queue
    queue.set_report(rd.chapter_report(p, p.manuscript.chapters[0]), "")
    from PyQt6.QtCore import QTimer
    panel = ce.companion.panel
    QTimer.singleShot(0, lambda: panel.scroll.ensureWidgetVisible(panel.queue, 0, 160))
    return w, w

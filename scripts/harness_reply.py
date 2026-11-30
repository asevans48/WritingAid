"""G.10: the harness's screens for right of reply and corrections.

Drawn, not counted (rule 13: the Claims tab and a person's page are not
counted screens, and the package's and series page's counted figures are
taken on the count project, where no part is published):

* ``reply_view_journalism``: Critique ▸ Claims ▸ View: Right of reply, a
  two-part article; one person not asked, one asked with "Say so in the
  article" ticked (the sentence offered), one named person not on People;
* ``asked_person_journalism``: Story ▸ People, Dana Shaw's page with two
  requests for comment (one declined and ticked, one replied);
* ``corrections_package_journalism``: Publish ▸ Publishing, the Article
  package's Corrections for a published part (two corrections);
* ``corrections_series_journalism``: the series page, the published part
  marked "Published · ✎ 2".

The samples are drawn under the harness's HOME and never saved over
anything of the writer's.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

SCREENS: Dict[str, Tuple[str, str]] = {
    "reply_view_journalism": ("page", "Critique ▸ Claims ▸ View: Right of reply, a journalism "
                                      "project (G.10)"),
    "asked_person_journalism": ("page", "Story ▸ People ▸ a person's Asked for comment "
                                        "(G.10)"),
    "corrections_package_journalism": ("page", "Publish ▸ Publishing ▸ Article package ▸ "
                                               "Corrections, a published part (G.10)"),
    "corrections_series_journalism": ("page", "Critique ▸ series page, a corrected part "
                                              "marked (G.10)"),
}

ARTICLE = ("The council voted 5–2 on Tuesday to sell the reservoir to a private operator.\n"
           "Councillor Dana Shaw accused the mayor of hiding the audit from residents for "
           "most of the year.\n"
           "Mayor Ana Ruiz was accused of lying about the price by two former clerks.\n")
SECOND = "Paul Vance embezzled the fund, the court heard on Monday.\n"
CORRECTIONS = ("2 December 2026\n"
               "What was wrong: The article said the council voted 6–1.\n"
               "What it says now: The council voted 5–2.\n\n"
               "28 November 2026\n"
               "What was wrong: It gave the mayor's name as Ana Ruis.\n"
               "What it says now: Her name is Ana Ruiz.")


def _sample(h: Any, prefix: str):
    from src.data import right_of_reply as rr
    from src.models import project_kind as pk
    from src.models.project import Character
    p = h._kind_project("journalism")
    folder = Path(tempfile.mkdtemp(prefix=prefix, dir=os.environ["HOME"]))
    p.project_path = str(folder / "Water Rights.writerproj")
    first, second = p.manuscript.chapters[0], p.manuscript.chapters[1]
    first.title = "Who sold the reservoir, and what the council was told before the vote"
    first.content, second.content = ARTICLE, SECOND
    for ch in (first, second):
        ch.word_count = len(ch.content.split())
    p.characters = [Character(id="ds", name="Dana Shaw", character_type="major"),
                    Character(id="ar", name="Ana Ruiz", character_type="major")]
    rr.set_requests(p, "ds", [
        {"on": "10 Nov 2026", "how": "phone", "about": "the sale price", "answer": "replied",
         "replied_on": "11 Nov 2026"},
        {"on": "12 Nov 2026", "how": "email to her office", "about": "the audit and the vote",
         "answer": "declined", "say_so": True}])
    pk.set_current(p)
    return p


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from src.ui import kind_words
    p = _sample(h, "reply_")
    kind_words.install_filter()
    if name == "reply_view_journalism":
        from src.ai import claims_report
        from src.ai.chapter_analysis_agent import CritiqueOrchestrator
        from src.ai.critique_parts import run_in_parts
        from src.ui import analysis_menu, right_of_reply_ui
        from src.ui.grader_widget import GraderWidget
        first = p.manuscript.chapters[0]
        g = GraderWidget()
        g.set_project(p)
        report = run_in_parts(CritiqueOrchestrator(primary_llm=None, project=p),
                              [{"title": first.title, "text": first.content, "index": 0,
                                "id": first.id}], [claims_report.KIND], "default", "")
        g._on_critique_finished(report)
        h._show_full(g)
        analysis_menu._show_result(g, claims_report.KIND)
        right_of_reply_ui.show(g)
        kind_words.relabel(g)
        return g, g
    if name == "asked_person_journalism":
        w = h._page("characters", p)
        h._show_full(w)
        w.character_list.setCurrentRow(0)
        part = getattr(w.current_character_widget, "person_part", None)
        if part is not None:                            # the requests in view
            from PyQt6.QtWidgets import QApplication
            QApplication.processEvents()
            scroll = part.asked.parentWidget()
            while scroll is not None and not scroll.inherits("QScrollArea"):
                scroll = scroll.parentWidget()
            if scroll is not None:
                scroll.ensureWidgetVisible(part.asked, 0, 0)
        kind_words.relabel(w)
        return w, w
    from src.data import corrections
    from src.data import series_status as ss
    from src.data import submission_store as store
    ss.set_status(p, "c1", ss.PUBLISHED)
    ss.set_date(p, "c1", "2026-11-20")
    store.set_text(p, store.chapter_scope("c1"), corrections.DOC, CORRECTIONS)
    if name == "corrections_package_journalism":
        from src.ui.agent_manager_widget import AgentManagerWidget
        p.get_main_manuscript().author = "Ann Writer"
        w = AgentManagerWidget()
        w.set_project(p)
        w.load_data(p.agent_contacts)
        w.agent_list.setCurrentRow(0)
        view = w.package_view
        view.part_pick.setCurrentIndex(view.part_pick.findData("chapter:c1"))
        view.doc_pick.setCurrentIndex(view.doc_pick.findData(corrections.DOC))
        h._show_full(w)
        kind_words.relabel(w)
        return w, w
    from src.ai import readiness as rd
    from src.ui.grader_widget import GraderWidget
    g = GraderWidget()
    g.set_project(p)
    g.scorecard._render(rd.book_report(p))
    h._show_full(g)
    kind_words.relabel(g)
    return g, g

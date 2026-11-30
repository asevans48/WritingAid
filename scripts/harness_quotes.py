"""G.9: the harness's screens for the quote ledger.

The Critique's Claims report after a no-model run, shown in its second
view, **Quotes** (View: Claims · Quotes). Drawn, not counted (rule 13: the
Claims tab is not a counted screen; its new view is links and lines, no
button):

* ``quotes_view_journalism``: a two-part article; one quotation linked to
  its source (on the record, with a date) and set Approved by the speaker,
  one naming someone whose People source is off the record, a block
  quotation with none, and the first one given again in other words in
  part 2 (the long title wraps);
* ``quotes_view_podcast``: a Podcast ticked "A true story", the host
  quoting a statement in a script with cues and speaker labels.

The sample is drawn under the harness's HOME and never saved over anything
of the writer's.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

SCREENS: Dict[str, Tuple[str, str]] = {
    "quotes_view_journalism": ("page", "Critique ▸ Claims ▸ View: Quotes, the quote ledger of "
                                       "a journalism project (G.9)"),
    "quotes_view_podcast": ("page", "Critique ▸ Claims ▸ View: Quotes, a podcast ticked “A true "
                                    "story” (G.9)"),
}

ARTICLE = ("The council voted 5–2 on Tuesday to sell the reservoir to a private operator.\n"
           "“We had no choice, none at all, and the auditors told us so in writing,” said "
           "Mayor Ana Ruiz.\n"
           "Councillor Dana Shaw was not convinced. “Nobody on this council has seen the "
           "audit, not one of us,” Shaw said.\n"
           "In her letter to residents, Ruiz wrote:\n"
           "> The council has acted in good faith at every stage, and will publish every "
           "document once the sale is complete.\n")
AGAIN = "“We had no real choice at all,” Ruiz said later.\n"
SCRIPT = ("## Cold open\n[MUSIC: low drone]\n"
          "HOST: When I asked Walt about that night, he didn't hesitate.\n"
          "WALT: I told them twice. Nobody wrote it down.\n"
          "HOST: The water board's statement was short: “We have no record of any report "
          "from the night staff.”\n")


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from src.ai import claims_report
    from src.ai.chapter_analysis_agent import CritiqueOrchestrator
    from src.ai.critique_parts import run_in_parts
    from src.data import people_timeline as pt
    from src.data import quote_ledger as ql
    from src.data import source_links as sl
    from src.data import sources_store as store
    from src.models import project_kind as pk
    from src.models.project import Character
    from src.ui import analysis_menu, kind_words, quote_ledger_ui
    from src.ui.grader_widget import GraderWidget
    kind = "podcast" if name.endswith("podcast") else "journalism"
    p = h._kind_project(kind)
    if kind == "podcast":
        pk.set_true_story(p, True)
    folder = Path(tempfile.mkdtemp(prefix="quotes_", dir=os.environ["HOME"]))
    p.project_path = str(folder / "Water Rights.writerproj")
    first, second = p.manuscript.chapters[0], p.manuscript.chapters[1]
    first.title = ("Who sold the reservoir, and what the council was told before the vote"
                   if kind == "journalism" else "The night gate")
    first.content = ARTICLE if kind == "journalism" else SCRIPT
    second.content = AGAIN if kind == "journalism" else "HOST: Next week, the logbook.\n"
    p.characters = [Character(id="ar", name="Ana Ruiz", character_type="major"),
                    Character(id="ds", name="Dana Shaw", character_type="major"),
                    Character(id="wh", name="Walt Hensley", character_type="major")]
    pk.set_current(p)
    kind_words.install_filter()
    if kind == "journalism":
        ortiz = store.add(p, "Mayor Ana Ruiz", "person", about="Interviewed",
                          date="12 Nov 2026")
        sl.make(first, ortiz, "said Mayor Ana Ruiz", 2)
        off = store.add(p, "A council source", "person")
        store.update(p, off["id"], on_record=False)
        pt.set_person(p, "ds", source=off["id"])
        ql.set_state(p, ql.key_for("We had no choice, none at all, and the auditors told us "
                                   "so in writing"), ql.APPROVED)
    g = GraderWidget()
    g.set_project(p)
    report = run_in_parts(CritiqueOrchestrator(primary_llm=None, project=p),
                          [{"title": first.title, "text": first.content, "index": 0,
                            "id": first.id}], [claims_report.KIND], "default", "")
    g._on_critique_finished(report)
    h._show_full(g)
    analysis_menu._show_result(g, claims_report.KIND)
    quote_ledger_ui.show(g)
    kind_words.relabel(g)
    return g, g

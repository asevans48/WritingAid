"""G.15: the harness's screens for the release calendar.

The hybrid sample (``kind_samples.build_hybrid``: a Novel with "The Fall"
as a podcast season and a video series), with publish dates on parts of
all three manuscripts, a published episode with a link, and the season's
first episode adapted from the novel's second chapter. Drawn, not counted
(rule 13: the choice and the exports are links, the calendar a table in
the grid's place; a Novel of one manuscript sees nothing new):

* ``calendar_choice_podcast``: the season's series page, the choice above
  it ("Show: This season · Everything, by date");
* ``calendar_everything``: Everything, by date: every part of every
  manuscript by publish date, with What's next across them and the
  Adapted column;
* ``calendar_everything_novel``: the same, chosen from the novel's own
  series page (its columns turned on), in the novel's words.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kind_samples  # noqa: E402

SCREENS: Dict[str, Tuple[str, str]] = {
    "calendar_choice_podcast": ("page", "The season's series page with the choice above it: "
                                        "This season · Everything, by date (G.15)"),
    "calendar_everything": ("page", "Everything, by date: every part of the novel, the "
                                    "season and the video series by publish date (G.15)"),
    "calendar_everything_novel": ("page", "Everything, by date, chosen on the novel's own "
                                          "series page (G.15)"),
}


def _sample():
    from src.data import adapted_from as af
    from src.data import series_status as ss
    from src.models import project_kind as pk
    folder = Path(tempfile.mkdtemp(prefix="calendar_", dir=os.environ.get("HOME")))
    p = kind_samples.build_hybrid(folder)
    season, video = p.subprojects[0], p.subprojects[1]
    novel = p.get_main_manuscript().chapters
    af.link(p, season.manuscript.chapters[0].id, novel[1].id)
    ss.set_date(p, novel[0].id, "2026-11-20")
    ss.set_status(p, novel[0].id, ss.PUBLISHED)
    ss.set_date(p, novel[1].id, "2027-01-15")
    with pk.as_manuscript(p, season.id):
        first = season.manuscript.chapters[0].id
        ss.set_date(p, first, "2026-12-01")
        ss.set_status(p, first, ss.PUBLISHED)
        ss.set_link(p, first, "https://example.com/the-fall/1")
        ss.set_date(p, season.manuscript.chapters[1].id, "2026-12-08")
    with pk.as_manuscript(p, video.id):
        ss.set_date(p, video.manuscript.chapters[0].id, "2026-11-27")
        ss.set_status(p, video.manuscript.chapters[0].id, ss.RECORDED)
    return p, season.id


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from src.ai import readiness as rd
    from src.data import series_status as ss
    from src.models import project_kind as pk
    from src.ui import kind_words
    from src.ui import release_calendar_ui as ui
    from src.ui.grader_widget import GraderWidget
    p, season = _sample()
    pk.set_current(p)
    kind_words.install_filter()
    scope = None if name == "calendar_everything_novel" else season
    if scope is None:
        ss.set_shown(p, True)                       # the novel's columns, turned on
    else:
        p.activate_subproject(season)
    g = GraderWidget()
    g.set_project(p)
    sc = g.scorecard
    sc.manuscript_combo.setCurrentIndex(max(0, sc.manuscript_combo.findData(scope or "")))
    sc._render(rd.book_report(p, scope=scope))
    if name != "calendar_choice_podcast":
        ui.on_view_link(sc, "this-all")
    h._show_full(g)
    kind_words._STATE["active"] = True
    kind_words.relabel(g)
    return g, g

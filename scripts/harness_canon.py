"""G.12: the harness's screens for one canon across formats and the spoiler guard.

The hybrid sample (``kind_samples.build_hybrid``: a Novel with "The Fall"
as a podcast season and a video series), the season's first episode
adapted from the novel's second chapter and telling two facts differently,
its second episode giving away the novel's reveal before it is out. The
story read is a stand-in that answers as a model would (no model is run).
Drawn, not counted (the notes are lines and links in the Critique's list):

* ``canon_notes_podcast``: the Critique, the episode's row: Across formats
  under Continuity (the model's note and the number told differently, each
  with both places, Right · Not right);
* ``canon_spoiler_podcast``: the second episode's row: the spoiler guard's
  note with Meant · Fix · Not a spoiler;
* ``canon_sheet_novel``: the novel's style sheet, with the facts the
  season recorded under "From the project's other formats".
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kind_samples  # noqa: E402

SCREENS: Dict[str, Tuple[str, str]] = {
    "canon_notes_podcast": ("page", "The Critique, an episode's row: Across formats under "
                                    "Continuity, each note with both places (G.12)"),
    "canon_spoiler_podcast": ("page", "The Critique, an episode's row: the spoiler guard's "
                                      "note, Meant · Fix · Not a spoiler (G.12)"),
    "canon_sheet_novel": ("page", "The novel's style sheet with the other formats' facts "
                                  "(G.12)"),
}

PIER = ("Mara stood at the end of the pier. Her eyes were grey as slate. Three ships sailed "
        "out of Greywater at dawn, and she watched them until the last sail was gone.\n")
REVEAL = ("Tobias told her the truth on the chapel steps. Mara was the captain's daughter, "
          "and had been all along.\n")
LOW_TIDE = ("## Cold open\nHOST: Mara stood at the end of the pier, her blue eyes on the "
            "water. Four ships sailed out of Greywater at dawn.\n[MUSIC: low drone]\n")
CALL_LOG = ("HOST: Welcome back. Mara, the captain's daughter, picked up the phone at "
            "midnight. Nobody else in Greywater was awake.\n")


class StandIn:
    """Answers the story read as a model would for this sample."""
    model = "stand-in"

    def generate_text(self, prompt, system="", **kw):
        if "Outline this chapter" in prompt:
            return "SCENE | She | they wait | she decides to go | NONE\nREADER | 3 | fine | NONE"
        if "Look for three kinds of problem" not in prompt:
            n = len(re.findall(r"^\d+\. \[", prompt, re.M))
            return "\n".join(f"{i + 1}. REAL — weak" for i in range(n)) or "NONE"
        if "CHAPTER (Ash Road)" in prompt:
            return ("NONE\nFACT | Mara | was the captain's daughter | "
                    "\"Mara was the captain's daughter\"\n")
        if "CHAPTER (Chapter 12" in prompt:              # the novel's second chapter (G.19)
            return ('NONE\nFACT | Mara | grey eyes | "Her eyes were grey as slate"\n'
                    'FACT | Greywater | three ships sailed at dawn | '
                    '"Three ships sailed out of Greywater at dawn"\n')
        if "CHAPTER (Low Tide)" in prompt and "FACTS FROM THE PROJECT'S OTHER FORMATS" in prompt:
            return ('CONTINUITY | "her blue eyes on the water" | "Her eyes were grey as slate" '
                    '| Her eyes are grey in the novel\n'
                    'FACT | Mara | stands at the end of the pier | '
                    '"Mara stood at the end of the pier"\n')
        return "NONE"


def _sample():
    from src.ai import readiness as rd
    from src.data import adapted_from as af
    from src.data import series_status as ss
    from src.models import project_kind as pk
    folder = Path(tempfile.mkdtemp(prefix="canon_", dir=os.environ.get("HOME")))
    p = kind_samples.build_hybrid(folder)
    season = p.subprojects[0]
    novel = p.get_main_manuscript().chapters
    novel[1].content, novel[2].content = PIER, REVEAL
    season.manuscript.chapters[0].content = LOW_TIDE
    season.manuscript.chapters[1].content = CALL_LOG
    p.save_project(p.project_path)
    af.link(p, season.manuscript.chapters[0].id, novel[1].id)
    ss.set_date(p, novel[2].id, "2027-03-03")
    with pk.as_manuscript(p, season.id):
        ss.set_date(p, season.manuscript.chapters[1].id, "2027-01-12")
    llm = StandIn()
    rd.book_report(p, llm=llm)
    rd.book_report(p, scope=season.id, llm=llm)
    rd.book_report(p, llm=llm)                   # the novel, read against the season's facts
    return p, season.id, [c.id for c in season.manuscript.chapters]


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from src.ai import readiness as rd
    from src.models import project_kind as pk
    from src.ui import kind_words
    from src.ui.grader_widget import GraderWidget
    p, season, episodes = _sample()
    pk.set_current(p)
    kind_words.install_filter()
    scope = None if name == "canon_sheet_novel" else season
    if scope:
        p.activate_subproject(season)
    g = GraderWidget()
    g.set_project(p)
    sc = g.scorecard
    sc.manuscript_combo.setCurrentIndex(max(0, sc.manuscript_combo.findData(scope or "")))
    sc._render(rd.book_report(p, scope=scope))
    if name == "canon_sheet_novel":
        sc._select_chapter(rd.BOOK_ROW, None)
        sc.issues.show_style_sheet()
    else:
        sc._select_chapter(episodes[0 if name == "canon_notes_podcast" else 1], None)
    h._show_full(g)
    if name == "canon_sheet_novel":            # stays on the sheet when the page redraws
        sc._restore_selection = lambda: sc.issues.show_style_sheet()
        sc.issues.show_style_sheet()
    kind_words._STATE["active"] = True
    kind_words.relabel(g)
    return g, g

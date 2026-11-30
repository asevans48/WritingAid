"""G.11: the harness's screens for title variants and fit to length.

Drawn, not counted (rule 13: the lines and links are under the package's
text box; the packages' counted figures are taken on ``package_*``, where
the Standfirst shows only "＋ Another standfirst", a link):

* ``variants_headline_journalism``: Publish ▸ Publishing ▸ Article package
  ▸ Headline, three variants (the second marked to use, one too long, one
  promising seven where the text has five);
* ``variants_titles_video_series``: the Video package's Title options with
  their lengths and Use as the title, the video over its target (the
  Length line);
* ``fit_cut_podcast``: the Podcast package, an episode over its target,
  Where to cut open with the sections and the longest marked.

The samples are drawn under the harness's HOME and never saved over
anything of the writer's.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

SCREENS: Dict[str, Tuple[str, str]] = {
    "variants_headline_journalism": ("page", "Publish ▸ Publishing ▸ Article package ▸ "
                                             "Headline: variants, lengths, delivered (G.11)"),
    "variants_titles_video_series": ("page", "Video package ▸ Title options: lengths, Use as "
                                             "the title, the length over its target (G.11)"),
    "fit_cut_podcast": ("page", "Podcast package: an episode over its target, Where to cut "
                                "open (G.11)"),
}

ARTICLE = ("The council made seven mistakes before it sold the reservoir.\n\n"
           + "".join(f"## The {n}\n\n{t}\n\n" for n, t in (
               ("first", "Nobody on the council read the audit before the vote."),
               ("second", "The price was never checked against the valuation."),
               ("third", "Residents were not told the sale was on the agenda."),
               ("fourth", "The minutes of the March meeting were lost."),
               ("fifth", "The vote was held at night, with two members away.")))
           + "A lighthouse keeper later said he had warned them.")
HEADLINES = ("1. Seven mistakes before the reservoir sale\n"
             "2. How the council sold the reservoir without reading the audit\n"
             "3. The lighthouse keeper who warned them, and the secret sale nobody saw coming")
SCRIPT = ("## Cold open\n\nHOST: By morning a man was missing from the pier. "
          + "The night was quiet and the water was still. " * 4
          + "\n\n## The search\n\n"
          + "We walked the length of the harbour again and again in the dark. " * 36
          + "\n\n## What the watchman saw\n\nWALT: I saw a light on the water. " * 1
          + "It moved against the tide. " * 10
          + "\n\n## The end\n\nHOST: That is where we stop tonight. Next week, the boat.")


def _sample(h: Any, kind: str):
    from src.data import runtime
    from src.models import project_kind as pk
    from src.models.project import Character
    p = h._kind_project(kind)
    folder = Path(tempfile.mkdtemp(prefix="variants_", dir=os.environ["HOME"]))
    p.project_path = str(folder / "Night Shift.writerproj")
    first = p.manuscript.chapters[0]
    first.content = ARTICLE if kind == "journalism" else SCRIPT
    first.word_count = len(first.content.split())
    if kind == "journalism":
        p.get_main_manuscript().author = "Ann Writer"
        first.title = "Who sold the reservoir"
        first.planning.description = "How the council sold the reservoir without a vote"
    else:
        p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
        pk.set_current(p)
        runtime.set_target(p, runtime.CHAPTER, 1, 2)
    pk.set_current(p)
    return p


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from src.ai import article_package as ap
    from src.data import submission_store as store
    from src.data import title_variants as tv
    from src.ui import kind_words
    from src.ui.agent_manager_widget import AgentManagerWidget
    kind = {"variants_headline_journalism": "journalism",
            "variants_titles_video_series": "video_series",
            "fit_cut_podcast": "podcast"}[name]
    p = _sample(h, kind)
    doc = {"journalism": ap.HEADLINE, "video_series": "video_titles",
           "podcast": "podcast_summary"}[kind]
    if kind == "journalism":
        scope = store.chapter_scope("c1")
        store.set_use(p, scope, ap.HEADLINE, tv.use_value(ap.HEADLINE, HEADLINES, 1),
                      text=HEADLINES)
    kind_words.install_filter()
    w = AgentManagerWidget()
    w.set_project(p)
    w.load_data(p.agent_contacts)
    w.agent_list.setCurrentRow(0)
    view = w.package_view
    view.part_pick.setCurrentIndex(view.part_pick.findData("chapter:c1"))
    view.doc_pick.setCurrentIndex(view.doc_pick.findData(doc))
    if kind == "podcast":
        view.variants_part.cut_open = True
    view.variants_part.refresh()
    h._show_full(w)
    kind_words.relabel(w)
    return w, w

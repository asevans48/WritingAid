"""G.1: the harness's hybrid project (a kind for each manuscript).

One sample (``kind_samples.build_hybrid``): a Novel project with a podcast
season ("The Fall") and a video series, sharing one world. Drawn, not
counted (rule 13: a Novel's Write and Prose Profile are counted as
"write" and "prose_profile", and nothing is added to them):

* ``hybrid_write_novel``: Write with the novel open (the tree shows every
  manuscript; a Novel's words);
* ``hybrid_write_podcast``: Write with the podcast season open (an
  Episode's words, minutes, cues), checked for novel words left;
* ``hybrid_kind_menu``: the season's right-click ▸ Kind ▸, Podcast ticked;
* ``hybrid_profile_podcast``: Revise ▸ Prose Profile with the season open:
  the project's Kind (Novel), the line saying the season is a Podcast, and
  its words;
* ``hybrid_new_novella``: ＋ New novella…'s name box with the kind beside
  the name;
* ``hybrid_profile_voice`` (G.13): the same Prose Profile scrolled to the
  Voice row: which voice (Written · Novel, Spoken · Podcast, Video series)
  and Read for (a speaker), with what the voice was read from.
* ``hybrid_groups`` (J.4): Write with the novel open and the podcast and
  the video series under one group's heading, "Night Shift".
* ``hybrid_plot_shares`` and ``hybrid_plot_own`` (J.6): Plot with the
  podcast season open, its line under the heading: sharing the novel's
  plot ("Give it a plot of its own…"), then with a plot of its own
  ("Share … again…").
* ``hybrid_plot_linked`` (J.7): Plot with the novel open, bringing in the
  whole of the podcast season's plot and chosen parts of the video
  series': Bring in ▸ beside Add Event, and a group "From …" for each,
  its cards read only with their owner's chip.
* ``hybrid_timeline``, ``hybrid_timeline_box`` and ``hybrid_plot_on_timeline``
  (J.8): World ▸ History & Timeline with events connected to the
  subprojects (a chip per subproject in the list, Subproject: All ▾ in the
  filter row); a timeline event's box with its Appears in row; a plot
  event's box with On the project's timeline.
* ``hybrid_reads_from`` and ``hybrid_reads_preview`` (J.10): the novel's
  right-click ▸ Reads from ▸ (the season linked, so ticked "(linked)"; the
  series a tick away), and the chat's context preview with the block
  ("From other subprojects" on the RAG tab, each with its size).
* ``hybrid_add_project`` (J.12): File ▸ Add a Project as a Subproject…'s
  preview, adding an invented podcast project ("Harrow Road", with a
  season of its own) to the hybrid sample: what will be made, a tick and
  a name for each, its plot, what is not brought, Add and Cancel.
* ``hybrid_add_people`` (J.13): the same preview's second page, People
  and world: the invented project's characters (two with names the sample
  has: Keep mine, one set to Fill in), its factions and a timeline event,
  each with a tick, and "For all … with the same name".
* ``beside_part`` and ``beside_plot`` (J.9): the Beside window over Write
  with the novel open, showing the podcast season's first episode (its
  Plan fold) and the series' plot bringing in the season's. A new window,
  counted (``COUNTED``): agreed 10 Dec, decision 34.
* ``hybrid_tabs_series`` and ``hybrid_tabs_novel`` (B.3): the main tabs'
  two lines with the video series open (Write · Studio · Plot · Revise ·
  Publish) and with the novel open (today's order), the Studio chosen.
* ``hybrid_studio_shares`` and ``hybrid_studio_own`` (B.3): the Video
  Studio with the podcast season sharing the novel's Studio (its line and
  "Give it a Studio of its own…"), and the video series' own Studio, empty
  ("…'s Studio. Its cards are its own." over the Studio's empty state).
* ``hybrid_pull_grouped`` (B.4): Pull from chapter's box for a card of the
  video series' first video (adapted from the novel's first chapter): the
  list grouped, the series' own videos, Adapted from, then the novel and
  the podcast season under their names; opened on the source's text.
* ``studio_offer``, ``studio_offer_board`` and ``studio_offer_box`` (B.6):
  a Novel whose Studio has cards tied to its chapters (``offer_sample``):
  the Studio view and the Board view with the offer's line ("These cards
  can become a video series of their own. Make a video series… · Not
  now"), and the box that previews it (the name, the ticks, what stays,
  what will happen, Make the video series). Its Studio is also counted
  (``offer_counts``: "novel_offer video_studio", recorded under the
  baseline's ``kinds`` beside the hybrid entries).
* ``hybrid_bring_in_box`` (B.7): Bring in…'s box, opened in the video
  series' own Studio: From the novel's Studio (invented cards tied to its
  chapters, two ticked), Put them under, the line on shared files, Copy.
* ``hybrid_linked_strip``, ``hybrid_linked_board`` and ``hybrid_link_box``
  (B.8): the video series' own Studio linking all of the novel's cards: the
  Studio view's strip with the group "From …" after its own card, a linked
  card chosen (read-only); the Board view with the side panel open and
  "From … · 4 cards"; Bring in…'s box with Link chosen.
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
    "hybrid_write_novel": ("page", "Write in a hybrid project, the novel open: the tree with "
                                   "a podcast season and a video series (G.1)"),
    "hybrid_write_podcast": ("page", "Write in a hybrid project, the podcast season open: "
                                     "its own words, minutes and cues (G.1)"),
    "hybrid_kind_menu": ("page", "The tree's right-click on the podcast season ▸ Kind ▸, "
                                 "Podcast ticked (G.1)"),
    "hybrid_profile_podcast": ("page", "Prose Profile with the podcast season open: the "
                                       "project's Kind and the season's own (G.1)"),
    "hybrid_new_novella": ("dialog", "＋ New novella…'s name box with the kind beside the "
                                     "name (G.1)"),
    "hybrid_profile_voice": ("page", "Prose Profile with the podcast season open, at the "
                                     "Voice row: which voice and whose lines (G.13)"),
    "hybrid_groups": ("page", "Write in a hybrid project with the podcast and the video "
                              "series under one group's heading (J.4)"),
    "hybrid_plot_shares": ("page", "Plot with the podcast season open: the line saying it "
                                   "shares the novel's plot (J.6)"),
    "hybrid_plot_own": ("page", "Plot with the podcast season open and a plot of its own: the "
                                "line offering to share again (J.6)"),
    "hybrid_plot_linked": ("page", "Plot with the novel open, a whole link from the podcast "
                                   "season and a chosen-parts link from the video series (J.7)"),
    "hybrid_timeline": ("page", "World ▸ History & Timeline with events connected to the "
                                "subprojects: chips and Subproject: All ▾ (J.8)"),
    "hybrid_timeline_box": ("dialog", "A timeline event's box with its Appears in row: four "
                                      "connections and Change… ▾ (J.8)"),
    "hybrid_plot_on_timeline": ("dialog", "A plot event's box with On the project's timeline: "
                                          "two connected events, Connect… ▾ and Add (J.8)"),
    "hybrid_reads_from": ("page", "The tree's right-click on the novel ▸ Reads from ▸: the "
                                  "podcast season ticked “(linked)”, the video series a tick "
                                  "away (J.10)"),
    "hybrid_reads_preview": ("dialog", "The chat's context preview with the novel reading the "
                                       "podcast season: “From other subprojects” on the RAG tab "
                                       "with its size, and the block in the prompt (J.10)"),
    "hybrid_add_project": ("dialog", "Add a project as a subproject: the preview of an invented "
                                     "podcast project going into the hybrid sample (J.12)"),
    "hybrid_add_people": ("dialog", "Add a project as a subproject, page two, People and world: "
                                    "its characters and world entries, two with a name the "
                                    "sample has (J.13)"),
    "beside_part": ("dialog", "The Beside window: the podcast season's first episode, read "
                              "only, beside Write with the novel open (J.9)"),
    "beside_plot": ("dialog", "The Beside window: the video series' plot, with what it brings in "
                              "from the podcast season under “From …” (J.9)"),
    "hybrid_tabs_series": ("tabs", "The main tabs with the video series open: Write · Studio · "
                                   "Plot · Revise · Publish (B.3)"),
    "hybrid_tabs_novel": ("tabs", "The main tabs with the novel open: today's order, Studio "
                                  "last (B.3)"),
    "hybrid_studio_shares": ("page", "The Video Studio with the podcast season sharing the "
                                     "novel's Studio: its line, Give it a Studio of its own… "
                                     "(B.3)"),
    "hybrid_studio_own": ("page", "The Video Studio of the video series, its own and empty: "
                                  "the line naming it over the empty state (B.3)"),
    "hybrid_studio_shares_board": ("page", "The same sharing Studio in the Board view, the "
                                           "line above the board (B.3; drawn by B.11)"),
    "hybrid_studio_own_board": ("page", "The video series' own, empty Studio in the Board view "
                                        "(B.3; drawn by B.11)"),
    "hybrid_studio_give_box": ("dialog", "Give it a Studio of its own…: the box asking first, "
                                         "with the podcast season sharing the novel's Studio "
                                         "(B.3; drawn by B.11)"),
    "hybrid_pull_grouped": ("dialog", "Pull from chapter for a card of the video series: the "
                                      "grouped list (its videos, Adapted from, each other "
                                      "subproject) on the source's text (B.4)"),
    "studio_offer": ("page", "The Video Studio of a Novel whose cards are tied to its chapters: "
                             "the line offering a video series, the Studio view (B.6)"),
    "studio_offer_board": ("page", "The same Studio in the Board view, the line above the "
                                   "board (B.6)"),
    "studio_offer_box": ("dialog", "Make a video series: the preview, with the name, the ticks, "
                                   "what stays and what will happen (B.6)"),
    "hybrid_bring_in_box": ("dialog", "Bring in… in the video series' Studio: From the novel, "
                                      "its cards grouped by chapter with ticks, Put them under, "
                                      "Copy (B.7)"),
    "hybrid_linked_strip": ("page", "The video series' own Studio linking the novel's cards: "
                                    "the strip with its own card, then “From …” with the "
                                    "linked ones, one chosen and read-only (B.8)"),
    "hybrid_linked_board": ("page", "The same Studio in the Board view: the side panel open, "
                                    "“From … · 4 cards” (B.8)"),
    "hybrid_link_box": ("dialog", "Bring in… with Link chosen: the tick for all of its cards "
                                  "and new ones, Put them under off, Link (B.8)"),
}
COUNTED = ("beside_part", "beside_plot")      # J.9: a new window, counted under the baseline


def _timeline(p: Any) -> None:
    """J.8: invented events on the project's timeline, connected to the
    subprojects and to plot events in them."""
    from src.data import timeline_links as tl
    from src.models import subproject_plots as plots
    from src.models.project import PlotEvent
    from src.models.worldbuilding_objects import HistoricalEvent
    season, video = p.subprojects[0].id, p.subprojects[1].id
    if plots.state(p, season) != plots.OWN:
        plots.give_own(p, season)
    own = plots.plot_of(p, season)
    own.freytag_pyramid.events = [
        PlotEvent(id="ht1", title="The caller who knew the keeper", act=1,
                  description="A listener rings in.", outcome="The keeper's name is out.")]
    p.worldbuilding.historical_events = [
        HistoricalEvent(id="w1", name="The lighthouse is built", date="Year 1", timestamp=1,
                        description="Stone by stone, over a hard winter."),
        HistoricalEvent(id="w2", name="The great storm", date="Year 40", timestamp=40,
                        description="The pier went in a night.",
                        consequences="The town turned its back on the sea.",
                        key_figures=["The keeper"]),
        HistoricalEvent(id="w3", name="The keeper disappears", date="Year 41", timestamp=41),
        HistoricalEvent(id="w4", name="The tapes are found", date="Year 70", timestamp=70)]
    p.save_project(p.project_path)
    tl.connect(p, "w2", None)
    tl.connect(p, "w2", season)
    tl.connect(p, "w2", video)
    tl.connect(p, "w2", season, event="ht1")
    tl.connect(p, "w3", season, event="ht1")
    tl.connect(p, "w4", video)


class _Host:
    """Stands for the main window: the open project and the World screen."""

    def __init__(self, p: Any, world: Any):
        from PyQt6.QtWidgets import QWidget

        class Host(QWidget):
            pass
        self.widget = Host()
        self.widget.current_project = p
        self.widget.worldbuilding_widget = world
        world.setParent(self.widget)


def _linked(p: Any) -> None:
    """J.7: invented plots for the season and the series, then two links."""
    from src.data import plot_links
    from src.models import subproject_plots as plots
    from src.models.project import PlotEvent, StoryPromise, Subplot
    season, video = p.subprojects[0].id, p.subprojects[1].id
    for sid in (season, video):
        if plots.state(p, sid) != plots.OWN:
            plots.give_own(p, sid)
    own = plots.plot_of(p, season)
    own.freytag_pyramid.events = [
        PlotEvent(id="hl1", title="The caller who knew the keeper", act=1, stage="exposition",
                  intensity=30, description="A listener rings in with a name nobody has said "
                                            "aloud in thirty years."),
        PlotEvent(id="hl2", title="The tape from the lighthouse", act=2, stage="climax",
                  intensity=85)]
    own.subplots = [Subplot(id="hls1", title="The producer's doubts",
                            description="Whether to air the second tape.")]
    vown = plots.plot_of(p, video)
    vown.freytag_pyramid.events = [PlotEvent(id="hv1", title="The drone over the pier", act=1),
                                   PlotEvent(id="hv2", title="The cut that was never shown",
                                             act=3, stage="resolution")]
    vown.promises = [StoryPromise(id="hvp1", promise_type="tone", title="Quiet, cold, close")]
    p.save_project(p.project_path)
    plot_links.link_all(p, None, season)
    plot_links.link_items(p, None, video, events=["hv2"], promises=["hvp1"])


def _sample():
    folder = Path(tempfile.mkdtemp(prefix="hybrid_", dir=os.environ.get("HOME")))
    return kind_samples.build_hybrid(folder)


def build(h: Any, name: str):
    """(window, focus) for one hybrid screen; ``h`` is the harness module."""
    from src.models import project_kind as pk
    from src.ui import kind_words
    p = _sample()
    season = p.subprojects[0].id
    pk.set_current(p)
    kind_words.install_filter()
    if name == "hybrid_new_novella":
        from src.ui import subproject_words as sw          # J.2: the box as the editor opens it
        from src.ui.manuscript_kind_ui import NameAndKind
        dlg = NameAndKind(None, sw.NEW_TITLE, sw.say(sw.NAME_LABEL, p),
                          p.next_subproject_name(), p)
        dlg.show()
        return dlg, dlg
    if name in ("hybrid_profile_podcast", "hybrid_profile_voice"):
        p.activate_subproject(season)
        w = h._page("prose_profile", p)
        h._show_full(w)
        kind_words._STATE["active"] = True
        kind_words.relabel(w)
        w.setProperty("kinds_project", p)
        if name == "hybrid_profile_voice":
            from PyQt6.QtWidgets import QApplication, QScrollArea
            QApplication.processEvents()
            for area in w.findChildren(QScrollArea):
                area.ensureWidgetVisible(w.voice_row)
        return w, w
    if name in ("hybrid_plot_shares", "hybrid_plot_own"):    # J.6: whose plot
        from src.ui import subproject_plot_ui
        p.activate_subproject(season)
        if name == "hybrid_plot_own":
            subproject_plot_ui.plots.give_own(p, season)
        else:                                       # made by J.5's code: its own; share again
            subproject_plot_ui.plots.share_again(p, season)
        w = h._page("plot", p)
        w.load_data(p.story_planning)
        subproject_plot_ui.show_line(w, p)
        h._show_full(w)
        return w, w
    if name == "hybrid_plot_linked":                 # J.7: two links into the novel's plot
        from src.ui import plot_links_ui, subproject_plot_ui
        _linked(p)
        w = h._page("plot", p)
        w.load_data(p.story_planning)
        subproject_plot_ui.show_line(w, p)
        plot_links_ui.draw(w, p)
        h._show_full(w)
        from PyQt6.QtWidgets import QApplication, QScrollArea
        QApplication.processEvents()
        pm = w.plot_manager                          # down to the groups "From …"
        area = next(a for a in pm.findChildren(QScrollArea) if a.parentWidget() is pm)
        host = pm._links_host
        area.verticalScrollBar().setValue(host.mapTo(area.widget(), host.rect().topLeft()).y() - 8)
        return w, w
    if name in ("hybrid_timeline", "hybrid_timeline_box", "hybrid_plot_on_timeline"):   # J.8
        _timeline(p)
        world = h._page("world", p)
        from src.ui import project_title
        project_title._section(world, "history_widget")
        if name == "hybrid_timeline":
            h._show_full(world)
            world.history_widget._update_list()
            return world, world
        host = _Host(p, world).widget
        if name == "hybrid_timeline_box":
            from src.ui.worldbuilding.timeline_builder import HistoricalEventEditorDialog
            ev = next(e for e in world.history_widget.events if e.id == "w2")
            dlg = HistoricalEventEditorDialog(event=ev, parent=world.history_widget)
        else:
            from src.models import subproject_plots as plots
            from src.ui.plot.plot_event_editor import PlotEventEditor
            p.activate_subproject(season)
            ev = plots.plot_of(p, season).freytag_pyramid.events[0]
            dlg = PlotEventEditor(event=ev, parent=host)
        dlg._harness_host = host
        dlg.show()
        return dlg, dlg
    if name in ("hybrid_reads_from", "hybrid_reads_preview"):    # J.10
        from src.data import plot_links
        _linked(p)
        plot_links.unlink(p, None, p.subprojects[1].id)   # the series: a tick away
        if name == "hybrid_reads_preview":
            return _reads_preview(p)
    if name == "hybrid_add_project":               # J.12: the preview
        return _add_preview(p)
    if name == "hybrid_add_people":                # J.13: its second page
        return _add_preview(p, people=True)
    if name in COUNTED:                            # J.9: Beside over Write
        return _beside(h, p, name)
    if name in ("hybrid_tabs_series", "hybrid_tabs_novel"):   # B.3: Studio second in a series
        return _tabs(h, p, name)
    if name in ("hybrid_studio_shares", "hybrid_studio_own",   # B.3: whose Studio
                "hybrid_studio_shares_board", "hybrid_studio_own_board"):   # both views (B.11)
        return _studio(h, p, name)
    if name == "hybrid_studio_give_box":           # B.3's box, drawn by B.11
        return _give_box(p)
    if name == "hybrid_pull_grouped":              # B.4: the grouped list
        return _pull_grouped(p)
    if name in ("studio_offer", "studio_offer_board", "studio_offer_box"):   # B.6: the offer
        return _offer(h, name)
    if name == "hybrid_bring_in_box":              # B.7: Bring in…
        return _bring_in(p)
    if name in ("hybrid_linked_strip", "hybrid_linked_board", "hybrid_link_box"):   # B.8
        return _linked_cards(h, p, name)
    if name == "hybrid_groups":                    # J.4: one group over two subprojects
        from src.data import subproject_store
        gid = subproject_store.new_group(p, "Night Shift")
        for sp in p.subprojects:
            subproject_store.put(p, sp.id, gid)
    w = h._page("write", p)
    h._show_full(w)
    if name not in ("hybrid_write_novel", "hybrid_groups", "hybrid_reads_from"):
        from PyQt6.QtCore import QEvent
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()              # the novel's chapter opened, as a writer sees it
        w.switch_subproject(season)
        QApplication.processEvents()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)   # its editor gone
        kind_words._STATE["active"] = True
        kind_words.relabel(w)
        w.setProperty("kinds_project", p)
    w.manuscript_tree.rebuild()
    if name == "hybrid_reads_from":                # J.10: the novel's row ▸ Reads from ▸
        tree = w.manuscript_tree
        item = tree.manuscript_item(None)
        at = tree.viewport().mapToGlobal(tree.visualItemRect(item).center())
        menu, _actions = tree.manuscript_menu(None)
        sub = next(a.menu() for a in menu.actions()
                   if a.menu() is not None and a.text() == "Reads from")
        w._harness_menu = (menu, sub)
        sub.popup(at)
        sub.adjustSize()
        sub.aboutToHide.connect(w.close)
        return sub, sub
    if name == "hybrid_kind_menu":
        from src.ui import manuscript_kind_ui
        tree = w.manuscript_tree
        item = tree.manuscript_item(season)
        at = tree.viewport().mapToGlobal(tree.visualItemRect(item).center())
        menu, _actions = tree.manuscript_menu(season)
        kind = next(a.menu() for a in menu.actions()
                    if a.menu() is not None and a.text() == manuscript_kind_ui.KIND_MENU)
        w._harness_menu = (menu, kind)
        kind.popup(at)
        kind.adjustSize()
        kind.aboutToHide.connect(w.close)
        return kind, kind
    return w, w


def _add_preview(p: Any, people: bool = False):
    """J.12: the preview of adding an invented podcast project; J.13 (with
    ``people``): its second page, People and world."""
    from src.data import project_add as pa
    from src.ui import project_add_ui
    other = Path(tempfile.mkdtemp(prefix="harrow_", dir=os.environ.get("HOME")))
    src = kind_samples.build("podcast", other, "Harrow Road")
    if people:
        from src.models.project import Character
        from src.models.worldbuilding_objects import Faction, HistoricalEvent
        src.characters[0].motivations = "Wants the station's old tapes heard."
        src.characters.append(Character(
            id="ines", name="Ines Calder", character_type="major",
            personality="A night caller who knows the river's names."))
        src.worldbuilding.factions = [
            Faction(id="tl", name="The Tide League", faction_type="nation",
                    description="River towns that share one ferry and one grudge."),
            Faction(id="gl", name="The Gulls", faction_type="guild",
                    description="The pilots' guild.")]
        src.worldbuilding.historical_events = [HistoricalEvent(
            id="fl", name="The Flood of 1900", date="1900", event_type="disaster",
            description="The river rose over the low quay.", factions_involved=["tl"])]
        src.save_project(src.project_path)
    source, scratch = pa.read(src.project_path, p)
    plan = pa.plan(source, p, scratch)
    if people and plan.world.clashes():
        plan.world.clashes()[0].choice = "fill"
    dlg = project_add_ui.PreviewDialog(None, plan)
    dlg._harness_scratch = scratch
    dlg.show()
    if people:
        dlg.show_page(1)
    return dlg, dlg


def _reads_preview(p: Any):
    """J.10: the context preview as the chat shows it, the novel reading
    the season (its block, and the RAG tab's "From other subprojects")."""
    from src.ai import subproject_context as sc
    from src.ui.context_preview_dialog import build_context_preview, build_rag_summary
    from src.models import subproject_plots as plots
    season, video = p.subprojects[0].id, p.subprojects[1].id
    plots.plot_of(p, season).main_plot = ("A late-night show finds the town's oldest story is "
                                          "still being told.")
    p.subprojects[0].manuscript.chapters[0].planning.description = (
        "A caller rings in with a name nobody has said aloud in years.")
    p.save_project(p.project_path)
    sc.set_reads(p, None, video, True)              # the series, ticked by hand
    got = sc.block(p, None, room_tokens=1500)
    ctx = {"_subprojects_read": {"sizes": sc.sizes(got), "left_out": list(got.left_out),
                                 "names": [sc.name_of(p, r) for r in sc.reads_from(p, None)]}}
    dlg = build_context_preview(None, title="Chat (general) — context preview",
                                intro="This is exactly what the AI will see when you click Send.",
                                system_prompt="PROJECT CONTEXT:\n" + got.text,
                                user_block="What does the keeper know about the storm?",
                                rag_summary=build_rag_summary(ctx))
    dlg.tabs.setCurrentIndex(2)
    dlg.show()
    return dlg, dlg


def _beside(h: Any, p: Any, name: str):
    """J.9: the Beside window on the hybrid sample, its host a stand-in for
    the main window (the project and Write)."""
    from src.data import plot_links
    from src.models import subproject_plots as plots
    from src.models.project import PlotEvent, StoryEvent, Subplot
    from src.ui import beside_window
    season, video = p.subprojects[0].id, p.subprojects[1].id
    w = h._page("write", p)
    h._show_full(w)

    class Host:
        current_project = p
        manuscript_editor = w
    if name == "beside_part":
        ch = p.get_subproject(season).manuscript.chapters[0]
        ch.planning.outline = "A caller rings in with a name nobody has said aloud in years."
        ch.planning.events = [StoryEvent(id="hb1", text="The phone rings", order=0),
                              StoryEvent(id="hb2", text="The host goes quiet", order=1)]
        win = beside_window.show_part(Host(), season, ch.id)
        win.plan.set_open(True)
    else:
        for sid in (season, video):
            if plots.state(p, sid) != plots.OWN:
                plots.give_own(p, sid)
        own = plots.plot_of(p, season)
        own.main_plot = "A late-night show finds the town's oldest story is still being told."
        own.freytag_pyramid.events = [
            PlotEvent(id="hb3", title="The caller who knew the keeper", act=1,
                      description="A listener rings in.", outcome="The keeper's name is out."),
            PlotEvent(id="hb4", title="The tape from the lighthouse", act=2)]
        own.subplots = [Subplot(id="hb5", title="The producer's doubts",
                                description="Whether to air the second tape.")]
        vown = plots.plot_of(p, video)
        vown.freytag_pyramid.events = [PlotEvent(id="hb6", title="The drone over the pier", act=1,
                                                 outcome="The pier is seen whole, once.")]
        p.save_project(p.project_path)
        plot_links.link_all(p, video, season)
        win = beside_window.show_plot(Host(), video)
    win._harness_host = (w, Host)
    return win, win


def _tabs(h: Any, p: Any, name: str):
    """B.3: the two lines of tabs as the main window builds them, with the
    video series (or the novel) open and the Studio chosen."""
    from src.ui import screen_groups as sg
    from src.ui import studio_place
    win = h._main_tabs(p)
    if name == "hybrid_tabs_series":                 # after the pages (Write opens the novel)
        p.activate_subproject(p.subprojects[1].id)
    studio_place.apply(win)
    sg.show(win, win.video_studio_widget)
    h._show_full(win)
    if name == "hybrid_tabs_series":                 # the Studio follows, as on a switch
        from src.ui import kind_words, studio_follow, studio_own_ui
        studio_follow.follow(win.video_studio_widget)
        studio_own_ui.show_on(win.video_studio_widget, p)
        studio_own_ui.status_line(win.video_studio_widget)
        kind_words._STATE["active"] = True
        kind_words.relabel(win.video_studio_widget)
        win.video_studio_widget.setProperty("kinds_project", p)
    lines = getattr(win, "screen_lines", None)
    lines.refresh() if lines is not None else None
    return win, (lines.holder if lines is not None else win.tab_widget)


def _studio(h: Any, p: Any, name: str):
    """B.3: the Video Studio with the season sharing the novel's Studio, or
    the video series' own, empty Studio."""
    from src.models import subproject_studios as sps
    from src.ui import studio_own_ui
    season, video = p.subprojects[0].id, p.subprojects[1].id
    if name.startswith("hybrid_studio_shares"):
        if sps.state(p, season) == sps.OWN:          # made since B.1: its own; share again
            sps.share_again(p, season)
        p.activate_subproject(season)
    else:
        p.activate_subproject(video)
    w = h._page("video_studio", p)
    if name.endswith("_board"):                      # B.11: the Board view too
        from src.ui.video_studio import studio_view
        w.view_switch.setCurrentIndex(studio_view.BOARD)
        studio_view._remember(studio_view.STUDIO)    # the next Studio drawn opens as before
    studio_own_ui.show_on(w, p)
    studio_own_ui.status_line(w)
    h._show_full(w)
    from src.ui import kind_words                    # the open subproject's words, as the app
    kind_words._STATE["active"] = True
    kind_words.relabel(w)
    w.setProperty("kinds_project", p)
    return w, w


def _give_box(p: Any):
    """B.3's box (``subproject_plot_ui.ask``'s, as Give it a Studio of its
    own… opens it) for the podcast season sharing the novel's Studio, with
    invented cards tied to its episodes and the novel's chapters."""
    from PyQt6.QtWidgets import QMessageBox
    from src.models import subproject_studios as sps
    from src.ui import studio_own_ui, studio_words as words
    from src.video_studio.models import Scene, VideoStudio
    season = p.subprojects[0].id
    if sps.state(p, season) == sps.OWN:              # made since B.1: its own; share again
        sps.share_again(p, season)
    p.activate_subproject(None)
    if p.video_studio is None:
        p.video_studio = VideoStudio()
    parts = [ch.id for ch in p.get_manuscript_for(season).chapters][:2] + \
        [ch.id for ch in p.manuscript.chapters][:1]
    for i, cid in enumerate(parts):
        p.video_studio.add_scene(Scene(id=f"scene_give{i:04d}", name=f"Card {i + 1}",
                                       chapter_id=cid))
    p.activate_subproject(season)
    n = studio_own_ui.preview(p, season)
    text = words.give_text(p, words.name_of(p, season), words.first_name(p), n["cards"],
                           n["decks"], n["stay"], n["lines"], look_back=season in p._studios)
    box = QMessageBox()
    box.setWindowTitle(words.GIVE_TITLE)
    box.setText(text)
    go = box.addButton(words.GIVE_YES, QMessageBox.ButtonRole.AcceptRole)
    box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(go)
    box.show()
    return box, box


def _pull_grouped(p: Any):
    """B.4: Pull from chapter's box for a card under the series' first
    video, adapted from the novel's first chapter."""
    from src.data import adapted_from
    from src.ui.video_studio import part_choices
    from src.ui.video_studio.chapter_text_picker import ChapterTextPickerDialog
    from src.video_studio.models import Scene
    video = p.subprojects[1].id
    p.activate_subproject(video)
    first = p.manuscript.chapters[0]
    source = p.get_manuscript_for(None).chapters[0]
    for ch in p.manuscript.chapters:
        ch.content = ""                                # empty scripts, as the offer makes them
    adapted_from.link(p, first.id, source.id)
    card = Scene(id="scene_pull", name="Cold open", chapter_id=first.id)
    p.video_studio.add_scene(card)
    choices = part_choices.for_card(p, None, card)
    dlg = ChapterTextPickerDialog(chapters=part_choices.parts_of(choices),
                                  initial_chapter_id=part_choices.initial_for(p, card),
                                  scene=card, choices=choices)
    dlg.show()
    return dlg, dlg


# ── B.7: Bring in… ─────────────────────────────────────────────────────

BRING_CARDS = (("Cold open", 0), ("The lanterns", 0), ("Harbour at night", 1), ("Title card", -1))


def _novel_cards(p: Any) -> str:
    """The novel's Studio holding invented cards tied to its chapters; the
    video series given its own Studio and opened. Returns the series' id."""
    from src.models import subproject_studios as sps
    from src.video_studio.models import Scene, VideoStudio
    video = p.subprojects[1].id
    p.activate_subproject(None)
    if p.video_studio is None:
        p.video_studio = VideoStudio()
    chapters = p.manuscript.chapters
    for i, (name, at) in enumerate(BRING_CARDS):
        cid = chapters[at].id if (at >= 0 and at < len(chapters)) else None
        p.video_studio.add_scene(Scene(id=f"scene_bring{i:04d}", name=name, chapter_id=cid,
                                       target_duration_seconds=6.0 + i))
    if sps.state(p, video) != sps.OWN:
        sps.give_own(p, video)
    p.activate_subproject(video)
    return video


def _linked_cards(h: Any, p: Any, name: str):
    """B.8: the series' own Studio (one card of its own) linking all of the
    novel's cards."""
    from PyQt6.QtWidgets import QApplication
    from src.data import studio_links
    from src.ui import kind_words, studio_own_ui
    from src.ui.video_studio import bring_in_ui
    from src.video_studio.models import Scene
    _novel_cards(p)
    p.video_studio.add_scene(Scene(id="scene_own00001", name="Series opener",
                                   target_duration_seconds=5.0))
    p.save_project(p.project_path)
    if name == "hybrid_link_box":
        box = bring_in_ui.BringInBox(None, p)
        box.link_choice.setChecked(True)
        box.link_all.setChecked(True)
        box.show()
        return box, box
    studio_links.link(p, p.active_subproject_id, None)
    w = h._page("video_studio", p)

    class _Win:
        current_project = p
        video_studio_widget = w
    w._harness_win = _Win()
    bring_in_ui.install(w._harness_win)
    studio_own_ui.show_on(w, p)
    studio_own_ui.status_line(w)
    h._show_full(w)
    kind_words._STATE["active"] = True
    kind_words.relabel(w)
    w.setProperty("kinds_project", p)
    QApplication.processEvents()
    if name == "hybrid_linked_board":
        w.view_switch.setCurrentIndex(1)
        w._toggle_side_btn.setChecked(True)
        w._splitter.setSizes([900, 320])
    else:
        w.view_switch.setCurrentIndex(0)
        w.studio_view.refresh()
        QApplication.processEvents()
        w.studio_view.strip.choose("scene_bring0000")
    QApplication.processEvents()
    return w, w


def _bring_in(p: Any):
    """Bring in…'s box in the video series' own Studio, from the novel's
    Studio holding invented cards tied to its chapters (two ticked)."""
    from PyQt6.QtCore import Qt
    from src.models import subproject_studios as sps
    from src.ui.video_studio import bring_in_ui
    from src.video_studio.models import Scene, VideoStudio
    video = p.subprojects[1].id
    p.activate_subproject(None)
    if p.video_studio is None:
        p.video_studio = VideoStudio()
    chapters = p.manuscript.chapters
    for i, (name, at) in enumerate(BRING_CARDS):
        cid = chapters[at].id if (at >= 0 and at < len(chapters)) else None
        p.video_studio.add_scene(Scene(id=f"scene_bring{i:04d}", name=name, chapter_id=cid,
                                       target_duration_seconds=6.0 + i))
    if sps.state(p, video) != sps.OWN:
        sps.give_own(p, video)
    p.activate_subproject(video)
    box = bring_in_ui.BringInBox(None, p)
    for cid in ("scene_bring0000", "scene_bring0001"):
        item = box.items.get(cid)
        if item is not None:
            item.setCheckState(0, Qt.CheckState.Checked)
    box.show()
    return box, box


# ── B.6: the offer of a video series ───────────────────────────────────

OFFER_CARDS = (("c1", "Cold open"), ("c1", "The lanterns"), ("c2", "Harbour at night"),
               ("c2", "The truck"), ("c3", "Ash Road at dawn"), ("", "Title card"))


def offer_sample(folder: Any = None):
    """A saved Novel whose shared Studio has cards tied to its chapters,
    one card tied to none, a chapter's own video (never offered) and a line
    from a card to that video (one line that will not be drawn)."""
    from src.video_studio.models import Scene, SceneHop, VideoStudio
    folder = Path(folder or tempfile.mkdtemp(prefix="offer_", dir=os.environ.get("HOME")))
    p = kind_samples.build("novel", folder)
    if p.video_studio is None:
        p.video_studio = VideoStudio()
    kind_samples._video(p, folder)                     # the chapter's own video
    st = p.video_studio
    made = []
    for i, (cid, name) in enumerate(OFFER_CARDS):
        made.append(st.add_scene(Scene(id=f"scene_offer{i:04d}", name=name, chapter_id=cid,
                                       grid_col=i % 6, grid_row=i // 6 + 1)))
    video = next((s for s in st.scenes if s.id not in {m.id for m in made}), None)
    if video is not None:
        st.hops.append(SceneHop(from_scene_id=made[0].id, to_scene_id=video.id))
    st.hops.append(SceneHop(from_scene_id=made[0].id, to_scene_id=made[1].id))
    p.save_project(p.project_path)
    return p


def _offer(h: Any, name: str):
    from src.ui import studio_series_ui
    p = offer_sample()
    if name == "studio_offer_box":
        box = studio_series_ui.SeriesBox(None, p)
        box.show()
        return box, box
    from src.ui.video_studio import studio_view
    w = h._page("video_studio", p)
    if name == "studio_offer_board":
        w.view_switch.setCurrentIndex(studio_view.BOARD)
        studio_view._remember(studio_view.STUDIO)      # the next Studio drawn opens as before
    h._show_full(w)
    return w, w


def offer_counts(h: Any, app: Any) -> Dict[str, Any]:
    """B.6: the offer's Studio counted ("novel_offer video_studio"), as the
    hybrid's are."""
    try:
        p = offer_sample()
        p.characters = []
        p.story_planning.freytag_pyramid.events = []
        w = h._page("video_studio", p)
        h._show_full(w)
        h._settle(app)
        c = h.count_widget(w)
        w.close()
        return {"novel_offer video_studio": {k: c[k] for k in
                                             ("buttons", "menu_items", "sections",
                                              "inner_tabs")}}
    except Exception as e:                             # never dropped in silence
        return {"novel_offer video_studio": {"error": str(e)[:200]}}

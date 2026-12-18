"""J.10: what a model reads from the other subprojects
(subprojects.md, *What a model reads from the other subprojects*).

Fake models only; invented text only. The chat's prompts from before
this piece are in tests/data/j10_chat_before.json (tests/j10_prompts.py).
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import kind_samples  # noqa: E402

from src.ai import subproject_context as sc  # noqa: E402
from src.data import adapted_from, plot_links, subproject_store, timeline_links  # noqa: E402
from src.models import subproject_plots as plots  # noqa: E402
from src.models.project import PlotEvent, StoryPromise, Subplot  # noqa: E402


@pytest.fixture(autouse=True)
def _quiet_store():
    from src.data import safe_store
    safe_store._reset_for_tests()
    yield
    safe_store._reset_for_tests()


class Fake:
    """A model that counts every call made to it."""
    model = "fake"
    provider = "fake"
    context_tokens = 32768

    def __init__(self, compact: bool = False):
        self.calls = 0
        self.compact_prompts = compact

    def _call(self, *a, **k):
        self.calls += 1
        return "A summary."

    generate = generate_text = chat = invoke = complete = __call__ = _call


def _hybrid(tmp_path):
    p = kind_samples.build_hybrid(tmp_path)
    return p, p.subprojects[0].id, p.subprojects[1].id


def _own(p, sid):
    if plots.state(p, sid) != plots.OWN:
        plots.give_own(p, sid)
    return plots.plot_of(p, sid)


def _plots(p, season, video):
    """The season and the series with plots of their own (invented)."""
    own = _own(p, season)
    own.main_plot = "A late-night show finds the town's oldest story is still being told."
    own.freytag_pyramid.events = [
        PlotEvent(id="s1", title="The caller who knew the keeper", act=1,
                  description="A listener rings in.", outcome="The keeper's name is out."),
        PlotEvent(id="s2", title="The tape from the lighthouse", act=2,
                  description="The second tape plays.", outcome="Nobody sleeps.")]
    own.subplots = [Subplot(id="ss1", title="The producer's doubts",
                            description="Whether to air the second tape.")]
    own.promises = [StoryPromise(id="sp1", promise_type="tone", title="Quiet, cold, close")]
    vown = _own(p, video)
    vown.freytag_pyramid.events = [PlotEvent(id="v1", title="The drone over the pier", act=1)]
    p.save_project(p.project_path)
    return own, vown


def _summaries(p, season):
    """Stored summaries for the season's parts: the story so far for the
    first, a digest for the second (the parts are invented)."""
    from src.ai import chapter_digest, story_so_far
    from src.ai.readiness import text_hash
    from src.data import readiness_state as rs
    from src.models.project import Chapter
    sp = p.get_subproject(season)
    assert [c.id for c in sp.manuscript.chapters] == ["f1", "f2"]
    sp.manuscript.chapters.append(Chapter(id="f3", number=3, title="Static"))
    sp.manuscript.chapters[2].planning.description = "The host plays the tape on air."
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    store = story_so_far.store_for(p)
    store.put(sp.manuscript.chapters[0], "Walt tells the host he saw the truck leave.",
              story_so_far.WRITER)
    store.save()
    ch2 = sp.manuscript.chapters[1]

    def change(data):
        data.setdefault(chapter_digest.KEY, {}).setdefault(rs.scope_key(season), {})[ch2.id] = {
            "scenes": [{"pov": "Host", "what": "The host finds the same name twice in the log"}],
            "text_hash": text_hash(ch2.content), "v": chapter_digest.VERSION}
    rs.update(p, change)


# ── Which subprojects ──────────────────────────────────────────────────

def test_defaults_a_link_and_an_adaptation_each_tick_and_nothing_is_stored(tmp_path):
    p, season, video = _hybrid(tmp_path)
    _plots(p, season, video)
    assert sc.reads_from(p, None) == []
    assert not subproject_store.path(p).exists()
    plot_links.link_all(p, None, season)                 # the novel links the season's plot
    assert sc.reads_from(p, None) == [season]
    assert sc.defaults(p, None) == {season: sc.LINKED}
    assert adapted_from.link(p, "v1", "c1")              # the trailer is adapted from the novel
    assert sc.reads_from(p, video) == [None]
    assert sc.defaults(p, video) == {"main": sc.ADAPTED}
    assert "reads" not in subproject_store.load(p)       # no key until a tick is changed


def test_a_tick_by_hand_adds_an_untick_of_a_default_is_stored_off(tmp_path):
    p, season, video = _hybrid(tmp_path)
    _plots(p, season, video)
    plot_links.link_all(p, None, season)
    assert not sc.set_reads(p, None, season, True)       # already on: nothing written
    assert "reads" not in subproject_store.load(p)
    assert sc.set_reads(p, None, video, True)
    assert sc.reads_from(p, None) == [season, video]     # linked first, then by hand
    assert sc.why(p, None) == {season: sc.LINKED, video: sc.HAND}
    assert subproject_store.load(p)["reads"] == {"main": {"on": [video]}}
    assert sc.set_reads(p, None, season, False)
    assert sc.reads_from(p, None) == [video]
    assert subproject_store.load(p)["reads"] == {"main": {"on": [video], "off": [season]}}
    before = sc.stored(p)
    assert sc.set_reads(p, None, video, False)
    assert sc.set_reads(p, None, season, True)           # back to the default: key gone
    assert "reads" not in subproject_store.load(p)
    assert sc.restore(p, before)
    assert sc.reads_from(p, None) == [video]


def test_unknown_keys_are_kept_and_one_subproject_reads_nothing(tmp_path):
    p, season, video = _hybrid(tmp_path)
    subproject_store.change(p, lambda d: d.update({"later": {"x": 1}}))
    assert sc.set_reads(p, None, video, True)
    data = subproject_store.load(p)
    assert data["later"] == {"x": 1} and data["version"] == 1
    solo = kind_samples.build("novel", tmp_path / "solo")
    solo.subprojects.clear()
    assert sc.reads_from(solo, None) == []
    assert not sc.set_reads(solo, None, None, True)
    assert sc.block(solo, None, reads=["x"]).text == ""
    assert sc.search_scopes(solo, None) is None


def test_a_later_source_of_defaults_needs_no_second_store(tmp_path):
    p, season, video = _hybrid(tmp_path)
    fn = lambda project, scope: [video] if scope is None else []   # noqa: E731
    sc.add_default_source("cards", fn)
    try:
        assert sc.defaults(p, None) == {video: "cards"}
        assert sc.set_reads(p, None, video, False)
        assert sc.reads_from(p, None) == []
    finally:
        sc.DEFAULT_SOURCES[:] = [s for s in sc.DEFAULT_SOURCES if s[1] is not fn]


# ── The block ──────────────────────────────────────────────────────────

def _timeline(p, season):
    from src.models.worldbuilding_objects import HistoricalEvent
    p.worldbuilding.historical_events = [
        HistoricalEvent(id="w2", name="The great storm", date="Year 40", timestamp=40,
                        description="The pier went in a night.",
                        consequences="The town turned its back on the sea."),
        HistoricalEvent(id="w1", name="The lighthouse is built", date="Year 1", timestamp=1),
        HistoricalEvent(id="w9", name="Nothing to do with it", date="Year 5", timestamp=5)]
    p.save_project(p.project_path)
    timeline_links.connect(p, "w2", season, event="s1")
    timeline_links.connect(p, "w1", None)


def test_the_block_for_the_hybrid_sample(tmp_path):
    p, season, video = _hybrid(tmp_path)
    _plots(p, season, video)
    _summaries(p, season)
    _timeline(p, season)
    plot_links.link_items(p, None, season, events=["s2"])   # the novel brings in one event
    fake = Fake()
    got = sc.block(p, None, llm=fake, room_tokens=4000)
    t = got.text
    assert fake.calls == 0                                 # nothing is asked of a model
    assert t.startswith(sc.HEADING)
    assert "The Fall (Podcast)" in t
    assert "Plot: A late-night show finds the town's oldest story is still being told." in t
    assert "Act 1:\n- The caller who knew the keeper: A listener rings in. Outcome: The " \
           "keeper's name is out." in t
    assert "The tape from the lighthouse" not in t        # linked: given with its own plot
    assert "The producer's doubts (active): Whether to air the second tape." in t
    assert "[tone] Quiet, cold, close" in t
    a = t.index("Episode 1, Low Tide: Walt tells the host he saw the truck leave.")
    b = t.index("Episode 2, The Call Log: The host finds the same name twice in the log.")
    c = t.index("Episode 3, Static: Planned: The host plays the tape on air.")
    assert a < b < c                                       # in order: story, digest, plan
    assert "Night Shift: the series" not in t             # not read
    tl = t.index(sc.TIMELINE_HEAD)
    assert t.index("Year 1, The lighthouse is built") < t.index("Year 40, The great storm")
    assert tl > c and t.count("The great storm") == 1
    assert "What it does: The town turned its back on the sea." in t
    assert "In the plot: The caller who knew the keeper." in t
    assert "Nothing to do with it" not in t
    assert [n for n, _k in sc.sizes(got)] == ["The Fall", "the project's timeline"]


def test_nothing_private_and_nothing_held_back(tmp_path):
    from src.ai import story_so_far
    from src.data import reader_notes, series_status as ss, sources_store
    p, season, video = _hybrid(tmp_path)
    _plots(p, season, video)
    _summaries(p, season)
    plot_links.link_all(p, None, season)
    sources_store.add(p, "Ana Shaw", "person", reach="ana.shaw@example.org",
                      notes="met her behind the boathouse")
    reader_notes.add(p, season, [("f1", {"reader": "Priya Navarro", "text": "Loved it",
                                         "fp": "x1"})])
    sp = p.get_subproject(season)
    sp.manuscript.chapters[2].planning.description = (
        "Call ana.shaw@example.org; Priya Navarro said it drags; met her behind the boathouse.")
    store = story_so_far.store_for(p)
    store.put(sp.manuscript.chapters[0], "The host keeps the tape. Spoiler: the keeper lived.",
              story_so_far.WRITER)
    store.save()
    assert ss.set_date(p, "c1", "2026-01-10")             # the part being worked on
    assert ss.set_date(p, "f1", "2026-03-01")             # comes out later: held back
    assert ss.set_date(p, "f2", "2025-12-01")             # earlier: given
    t = sc.block(p, None, room_tokens=4000, part_id="c1").text
    for secret in ("ana.shaw@example.org", "behind the boathouse", "Priya Navarro",
                   "the keeper lived"):
        assert secret not in t, secret
    assert "The Call Log" in t and "Static" in t
    assert "Low Tide" not in t                             # held back by the spoiler guard
    assert "Low Tide" in sc.block(p, None, room_tokens=4000).text   # no part worked on


def test_fitting_drops_whole_subprojects_from_the_end_and_compact(tmp_path):
    p, season, video = _hybrid(tmp_path)
    _plots(p, season, video)
    _summaries(p, season)
    assert sc.set_reads(p, None, season, True)
    assert sc.set_reads(p, None, video, True)
    whole = sc.block(p, None)
    assert "The Fall" in whole.text and "Night Shift: the series" in whole.text
    assert whole.text.index("The Fall (Podcast)") < whole.text.index("Night Shift: the series")
    from src.ai import context_budget as cb
    fall_only = sc.block(p, None, reads=[season])
    room = cb.count(None, fall_only.text) + 5
    got = sc.block(p, None, room_tokens=room)
    assert got.left_out == ["Night Shift: the series"]
    assert got.text == fall_only.text and cb.count(None, got.text) <= room
    small = sc.block(p, None, room_tokens=cb.count(None, sc.HEADING) + 60)
    assert "The Fall (shortened)" in small.left_out or "The Fall" in small.left_out
    for line in small.text.split("\n")[1:]:                # every line whole
        assert line in whole.text
    local = sc.block(p, None, llm=Fake(compact=True))
    assert len(local.text) < len(whole.text)
    assert "The Fall (Podcast)" in local.text and "Night Shift: the series" in local.text
    assert "- The caller who knew the keeper: The keeper's name is out." in local.text
    assert "Plot: A late-night" not in local.text
    assert "- Episode 1, Low Tide: Walt tells the host he saw the truck leave." in local.text


def test_the_project_file_is_unchanged_and_nothing_is_written(tmp_path):
    p, season, video = _hybrid(tmp_path)
    path = Path(p.project_path)
    before = path.read_bytes()
    sc.block(p, None, reads=[season, video], room_tokens=2000)
    sc.reads_from(p, season)
    assert path.read_bytes() == before
    assert not subproject_store.path(p).exists()


def test_the_uses_table_and_a_tier_entry(monkeypatch):
    assert sc.ON == {"chat": True, "beat": False, "critique": True, "plot_ai": True}   # J.11's figures
    assert sc.use_on("chat") and not sc.use_on("beat")
    monkeypatch.setitem(sc.ON, "beat", {"local": False, "server": True})
    from src.ai import model_profile
    monkeypatch.setattr(model_profile, "on_device", lambda llm: llm == "here")
    assert sc.use_on("beat", "there") and not sc.use_on("beat", "here")


def test_the_preview_lists_what_was_given():
    from src.ui.context_preview_dialog import build_rag_summary
    assert build_rag_summary({}) == ""
    ctx = {"_subprojects_read": {"sizes": [("The Fall", 412)], "left_out": ["Night Shift"],
                                 "names": ["The Fall", "Night Shift"]}}
    text = build_rag_summary(ctx)
    assert "From other subprojects" in text
    assert "The Fall: about 412 tokens" in text and "Left out for room: Night Shift." in text


def test_the_scope_test_from_before_passes_unchanged():
    import test_subproject_ai_scope as old
    for name in dir(old):
        if name.startswith("test_"):
            getattr(old, name)()


# ── The chat, in a real main window ────────────────────────────────────

@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def win(app, monkeypatch):
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    import j10_prompts
    from PyQt6.QtWidgets import QToolTip
    from src.ui import screen_groups as sg
    style, tips = app.styleSheet(), QToolTip.palette()
    w = j10_prompts.window(app, monkeypatch.setattr)
    yield w
    sg.bring_all_back(w)
    j10_prompts.close(app, w)
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def test_the_chats_prompts_are_byte_for_byte_as_before(app, win, tmp_path):
    import j10_prompts
    saved = json.loads((ROOT / "tests" / "data" / "j10_chat_before.json").read_text("utf-8"))
    for key, name, novella in j10_prompts.CASES:
        p = j10_prompts.open_copy(app, win, tmp_path, name)
        if novella:
            win.manuscript_editor.switch_subproject(p.subprojects[0].id)
            app.processEvents()
        got = j10_prompts.prompts(win)
        for mode in j10_prompts.MODES:
            assert got[mode] == saved[key][mode], (key, mode)
        assert getattr(win, "_chat_reads", None) is None
        assert not subproject_store.path(p).exists()


def _reading(app, win, tmp_path):
    import j10_prompts
    p = j10_prompts.open_copy(app, win, tmp_path, "hybrid")
    fall = next(sp.id for sp in p.subprojects if sp.name == "The Fall")
    own = _own(p, fall)
    own.main_plot = "The keeper's daughter comes home to the flooded town."
    own.freytag_pyramid.events = [PlotEvent(id="f1e", title="The storm breaks", act=1,
                                            outcome="The pier is gone.")]
    p.save_project(p.project_path)
    assert sc.reads_from(p, None) == []
    assert sc.set_reads(p, None, fall, True)             # the novel reads The Fall
    return p, fall


def test_with_a_read_subproject_the_block_is_in_the_prompt_once(app, win, tmp_path):
    import j10_prompts
    from src.ai.retrieval import sites
    from src.ui.context_preview_dialog import build_rag_summary
    p, fall = _reading(app, win, tmp_path)
    got = j10_prompts.prompts(win)
    for mode in j10_prompts.MODES:
        assert got[mode].count(sc.HEADING) == 1, mode
        assert "The keeper's daughter comes home to the flooded town." in got[mode]
        assert "(the first subproject of this project)" in got[mode]
    assert win._chat_reads == {"", fall}                   # the search reads both
    rag = win._rag_system
    assert sites._chat_scope(win, rag) == {"", fall}
    assert sites._scope(rag) == {""}                       # the window's own filter is as it was
    found = sites.chat_found(win, "Who saw the truck leave the pier?", 1500)
    assert "The Fall › " in found                         # a passage of theirs, marked as theirs
    win._chat_reads = None
    assert "The Fall › " not in sites.chat_found(win, "Who saw the truck leave the pier?", 1500)
    win._build_chat_context(mode="general", user_message=j10_prompts.MESSAGE)
    ctx = win._build_chat_context(mode="general", user_message=j10_prompts.MESSAGE)
    assert "From other subprojects" in build_rag_summary(ctx)
    assert "The Fall: about" in build_rag_summary(ctx)
    win.manuscript_editor.switch_subproject(fall)         # The Fall reads nothing
    app.processEvents()
    ctx = win._build_chat_context(mode="general", user_message=j10_prompts.MESSAGE)
    assert "subproject_block" not in ctx and win._chat_reads is None
    assert "(a novella in this universe)" in ctx["manuscript_scope"]
    sc.set_reads(p, fall, None, True)
    ctx = win._build_chat_context(mode="general", user_message=j10_prompts.MESSAGE)
    assert "(a subproject of this project)" in ctx["manuscript_scope"]
    ctx = win._build_chat_context(mode="worldbuilding", user_message=j10_prompts.MESSAGE)
    assert win._chat_reads is None                        # Worldbuilding reads every one already


def _menu(win, scope):
    tree = win.manuscript_editor.manuscript_tree
    menu, actions = tree.manuscript_menu(scope)
    subs = [a.menu() for a in menu.actions() if a.menu() is not None
            and a.text() == "Reads from"]
    return tree, menu, (subs[0] if subs else None)


def test_reads_from_in_the_sidebar_ticks_and_undo(app, win, tmp_path):
    import j10_prompts
    p = j10_prompts.open_copy(app, win, tmp_path, "novel_plain")
    assert not p.subprojects
    assert _menu(win, None)[2] is None                    # one subproject: not there
    p = j10_prompts.open_copy(app, win, tmp_path, "hybrid")
    fall = next(sp.id for sp in p.subprojects if sp.name == "The Fall")
    series = next(sp.id for sp in p.subprojects if sp.name != "The Fall")
    _own(p, fall)
    p.save_project(p.project_path)
    plot_links.link_all(p, None, fall)
    tree, menu, sub = _menu(win, None)
    assert sub is not None
    texts = {a.text(): a for a in sub.actions()}
    assert set(texts) == {"The Fall (linked)", p.scope_label(series)}
    assert texts["The Fall (linked)"].isChecked()
    assert not texts[p.scope_label(series)].isChecked()
    assert "Nothing is copied" in sub.menuAction().toolTip()
    texts[p.scope_label(series)].trigger()                 # ticked by hand
    assert sc.reads_from(p, None) == [fall, series]
    assert "now read" in win.statusBar().currentMessage()
    tree.run_undo()
    assert sc.reads_from(p, None) == [fall]
    assert "reads" not in subproject_store.load(p)
    _t, _m, sub = _menu(win, None)
    next(a for a in sub.actions() if a.text() == "The Fall (linked)").trigger()
    assert sc.reads_from(p, None) == []
    assert subproject_store.load(p)["reads"] == {"main": {"off": [fall]}}
    tree.run_undo()
    assert sc.reads_from(p, None) == [fall]


def test_reads_from_is_greyed_in_an_unsaved_project(app, win, tmp_path):
    from src.models.project import Manuscript, WriterProject
    p = WriterProject(name="U", manuscript=Manuscript(title="Book"))
    p.create_subproject("Two")
    win.current_project = p
    win._load_project_into_ui()
    app.processEvents()
    _t, _m, sub = _menu(win, None)
    assert sub is not None and not sub.isEnabled()
    assert "Save the project first" in sub.menuAction().toolTip()

"""B.9: what the Studio's models read from the plot and the other
subprojects (subproject_studios.md, *Bring in ▸ Its plot, and what else
helps*). Fake models only; invented text only; no ffmpeg, no video backend.

The requests from before this piece are in ``tests/data/b9_studio_before.json``
(``tests/b9_prompts.py``, saved before any change, twice, identical). The
rich hybrid is ``b9_prompts.build``: B.1's ``hybrid_studio`` with The Fall
given a Studio and a plot of its own, an event of the first's plot linked,
a card linked from the first, a card copied from The Return, a card whose
text is Harbour Talk's, an Adapted from source, a journalism subproject
read by hand with private values planted, and publish dates.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

import b9_prompts as b9  # noqa: E402

from src.ai import context_budget as cb  # noqa: E402
from src.ai import studio_context as stc  # noqa: E402
from src.ai import subproject_context as sc  # noqa: E402
from src.data import (reader_notes, safe_store, series_status as ss,  # noqa: E402
                      studio_links, studio_sources, subproject_store)
from src.models import subproject_studios as sps  # noqa: E402
from src.video_studio import ai_director as ad  # noqa: E402
from src.video_studio.models import Scene  # noqa: E402

USES = ("ai_fill", "rewrite", "actions", "slides")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    safe_store._reset_for_tests()
    studio_links.forget_cache()
    stc.forget_cache()
    monkeypatch.setattr(stc, "ON", dict(stc.ON))          # a test's ticks never last
    yield
    safe_store._reset_for_tests()
    studio_links.forget_cache()
    stc.forget_cache()


def _all_on():
    for use in USES:
        stc.ON[use] = True


def _all_off():
    for use in USES:
        stc.ON[use] = False


class Fake:
    """A model that records every request and counts the calls."""
    model = "fake"
    provider = "fake"
    context_tokens = 32768

    def __init__(self, compact: bool = False, reply: str = "{}"):
        self.sent = []
        self.compact_prompts = compact
        self.reply = reply

    def generate_text(self, prompt="", system_prompt="", *a, **k):
        self.sent.append({"system": system_prompt or k.get("system", "") or "",
                          "prompt": prompt or "", "max_tokens": int(k.get("max_tokens", 0) or 0)})
        return self.reply

    generate = generate_text


def _hybrid(tmp_path):
    p, ids = b9.build(tmp_path)
    return p, ids["ledger"]


def _card(p, card_id=b9.TAPE_CARD):
    return sps.find_card(p, card_id)[1]


def _plant(p, ledger):
    """A reader's name (a reader note), summaries for Night Shift's parts,
    one of which comes out after the part worked on and gives a secret
    away."""
    from src.ai import story_so_far
    reader_notes.add(p, ledger, [("j1", {"reader": "Priya Navarro", "text": "Drags",
                                         "fp": "x1"})])
    c1, c2 = p.find_chapter("c1"), p.find_chapter("c2")
    c1.planning.description = "Spoiler: the harbourmaster lived."
    c2.planning.description = "Walt walks the road to the burned farm."
    p.save_project(p.project_path)
    store = story_so_far.store_for(p)
    store.put(c1, "The harbourmaster lived, and Walt knew.", story_so_far.WRITER)
    store.save()


# ── Which subprojects ──────────────────────────────────────────────────

def test_reads_holds_j10s_defaults_and_the_studios_three(tmp_path):
    p, ledger = _hybrid(tmp_path)
    why = sc.why(p, b9.FALL)
    assert why == {"main": sc.LINKED, b9.RETURN: stc.COPIED_CARDS,
                   b9.TALK: stc.CARD_TEXT, ledger: sc.HAND}
    assert stc.reads(p, b9.FALL) == [None, b9.RETURN, b9.TALK, ledger]
    assert "reads" in subproject_store.load(p)            # only the writer's own tick
    assert subproject_store.load(p)["reads"] == {b9.FALL: {"on": [ledger]}}
    # an untick in Reads from ▸ takes a Studio default away; nothing else changes
    assert sc.set_reads(p, b9.FALL, b9.RETURN, False)
    assert stc.reads(p, b9.FALL) == [None, b9.TALK, ledger]
    assert sc.set_reads(p, b9.FALL, b9.RETURN, True)       # back to the default: key tidied
    assert subproject_store.load(p)["reads"] == {b9.FALL: {"on": [ledger]}}


def test_cards_linked_alone_is_a_default(tmp_path):
    import shutil
    from src.models.project import WriterProject
    shutil.copytree(b9.BEFORE / "hybrid_studio", tmp_path / "h")
    path = next((tmp_path / "h").glob("*.writerproj"))
    p = WriterProject.load_project(str(path))
    sps.give_own(p, b9.FALL)
    p.save_project(str(path))
    assert sc.defaults(p, b9.FALL) == {}
    assert studio_links.link(p, b9.FALL, None)              # all of the first's cards
    assert sc.defaults(p, b9.FALL) == {"main": stc.LINKED_CARDS}
    from src.ui import reads_from_ui
    assert reads_from_ui.label(p, "main", stc.LINKED_CARDS) == "Night Shift (cards linked)"
    assert reads_from_ui.label(p, "main", stc.CARD_TEXT) == "Night Shift (cards' text)"
    # a project from before with nothing of phase B reads nothing new
    q = WriterProject.load_project(str(b9._copy(tmp_path / "n", "hybrid_studio")))
    assert sc.defaults(q, None) == {} and sc.defaults(q, b9.FALL) == {}


def test_defaults_need_no_sync_and_write_nothing(tmp_path):
    p, _l = _hybrid(tmp_path)
    side = [subproject_store.path(p), Path(str(p.project_path)),
            Path(p.project_path).with_name(Path(p.project_path).stem + ".studios.json")]
    before = [f.read_bytes() for f in side]
    open_studio = p.video_studio
    called = []
    real = sps.sync
    sps.sync = lambda project: called.append(1) or real(project)
    try:
        for _ in range(3):
            sc.defaults(p, b9.FALL)
            sc.defaults(p, None)
    finally:
        sps.sync = real
    assert not called                                   # a worker's thread may ask
    assert p.video_studio is open_studio
    assert [f.read_bytes() for f in side] == before


# ── The block ──────────────────────────────────────────────────────────

def test_the_blocks_parts_in_order(tmp_path):
    p, ledger = _hybrid(tmp_path)
    _plant(p, ledger)
    fake = Fake()
    t = stc.for_card(p, b9.FALL, _card(p), llm=fake)
    assert fake.sent == []                               # nothing is asked of a model
    a, b, c = t.index(stc.SOURCES_HEAD), t.index(stc.PLOT_HEAD), t.index(sc.HEADING)
    assert a < b < c
    assert "- Chapter 2, Ash Road (Night Shift): Planned: Walt walks the road to the " \
           "burned farm." in t                           # its name in its own words, its summary
    assert "The truck in the mud (from Night Shift): Low water shows the cab." in t
    assert "Night Shift (Novel)" in t and "The Ledger (Journalism)" in t
    # the card's own text (Harbour Talk's) is already in the request: no source repeats it
    assert "Episode 1, Low Tide" not in t[:c]


def test_each_part_left_out_when_empty_and_one_subproject_is_empty(tmp_path):
    p, ledger = _hybrid(tmp_path)
    f1 = p.find_chapter("f1")                            # no Adapted from source
    t = stc.for_part(p, b9.FALL, f1)
    assert stc.SOURCES_HEAD not in t and stc.PLOT_HEAD in t and sc.HEADING in t
    # the events this part touches (Walt) come first
    ev = t[t.index("Events"):]
    assert ev.index("Walt on the pier") < ev.index("The caller who knew the keeper")
    assert ev.index("The truck in the mud") < ev.index("The caller who knew the keeper")
    assert "Events (those this part touches first):" in t
    # nothing read and no plot: nothing at all
    for k in [r for r in stc.reads(p, b9.FALL)]:
        sc.set_reads(p, b9.FALL, k, False)
    assert stc.reads(p, b9.FALL) == []
    t2 = stc.for_part(p, b9.FALL, f1)
    assert sc.HEADING not in t2 and stc.PLOT_HEAD in t2
    # a project with one subproject gets an empty block
    from src.models.project import WriterProject
    n = WriterProject.load_project(str(b9._copy(tmp_path / "n", "novel_studio")))
    card = n.video_studio.scenes[0]
    assert stc.for_card(n, None, card) == "" and stc.for_part(n, None, n.manuscript.chapters[0]) == ""


def test_a_linked_plot_event_follows_its_owner(tmp_path):
    p, _l = _hybrid(tmp_path)
    assert "The truck in the mud (from Night Shift)" in stc.for_card(p, b9.FALL, _card(p))
    from src.models import plot_reading
    main = plot_reading.own_plot(p, None)
    main.freytag_pyramid.events[0].title = "The cab in the silt"
    t = stc.for_card(p, b9.FALL, _card(p))
    assert "The cab in the silt (from Night Shift)" in t and "The truck in the mud" not in t


def test_nothing_private_and_nothing_held_back_in_any_request(tmp_path):
    p, ledger = _hybrid(tmp_path)
    _plant(p, ledger)
    for part in ("f1", "f2"):                            # AI fill's parts, dated with The Tape
        assert ss.set_date(p, part, "2026-02-01")
    _all_on()
    fake = Fake()
    fall = p.get_subproject(b9.FALL).manuscript.chapters
    got = b9.requests(p, b9.TAPE_CARD, fall[0], fall[1], llm=fake,
                      slides_send=lambda r, d, a: b9.send_slides(
                          r, d, a, stc.SlidesBackground(p, b9.FALL, d)))
    for name, req in got.items():
        whole = req["system"] + req["prompt"]
        assert sc.HEADING in whole, name                 # the block is there
        for secret in b9.PRIVATE:
            assert secret not in whole, (name, secret)
        assert "Cold Case" not in whole[whole.index(sc.HEADING):], name   # held back (G.12)
    # Ash Road comes out before The Tape: its summary is given
    assert "Walt walks the road to the burned farm" in got["rewrite"]["prompt"]


def test_a_cards_own_text_held_back_while_a_use_is_on(tmp_path):
    _all_off()                       # B.10 turned uses on: start from every use off
    p, _l = _hybrid(tmp_path)
    c1 = p.find_chapter("c1")
    c1.content = "Night Shift's cold case: the keeper's ledger lies under the stair."
    held = Scene(id="scene_b9held001", name="The ledger", chapter_id="f3", prompt="A stair.")
    sps.of(p, b9.FALL).scenes.append(held)
    p.save_project(p.project_path)
    assert studio_sources.note(p, held.id, "main", "c1")   # its text: c1, out after f3
    assert studio_sources.text_for(p, held) == c1.content
    fake = Fake()
    ad.extract_actions_from_scene(held, studio_sources.text_for(p, held), p, fake)
    ad.rewrite_scene(held.model_copy(deep=True), studio_sources.part_for(p, held)[1], p, fake)
    assert all("keeper's ledger" in s["prompt"] for s in fake.sent)        # off: as today
    _all_on()
    fake = Fake()
    ad.extract_actions_from_scene(held, studio_sources.text_for(p, held), p, fake)
    ad.rewrite_scene(held.model_copy(deep=True), studio_sources.part_for(p, held)[1], p, fake)
    assert len(fake.sent) == 2
    assert not any("keeper's ledger" in s["prompt"] for s in fake.sent)
    assert stc.holds_back(p, held, c1) and not stc.holds_back(p, held, p.find_chapter("c2"))


def test_with_every_use_off_each_request_is_as_before(tmp_path, monkeypatch):
    _all_off()                       # B.10 turned uses on; off, each is as it was
    from src.ai import prompt_mends  # S.23b turned the Studio's words and house rules on
    monkeypatch.setattr(prompt_mends, "OFF", prompt_mends.OFF | prompt_mends.BATCH)
    saved = json.loads(b9.SAVED.read_text(encoding="utf-8"))
    got = b9.capture(tmp_path / "a")
    assert got == saved
    # and the slide agent through its panel's worker, with the background attached
    p, _l = _hybrid(tmp_path / "b")
    rec = b9.Recorder()
    deck = b9._deck("f3")
    b9.send_slides(rec, deck, b9.SLIDES_ASK, stc.SlidesBackground(p, b9.FALL, deck))
    assert rec.sent[0] == saved["hybrid"]["slides"]


def test_with_no_model_nothing_changes(tmp_path):
    p, _l = _hybrid(tmp_path)
    fall = p.get_subproject(b9.FALL).manuscript.chapters
    off = [(s.name, s.description, s.prompt) for s in
           ad.generate_scenes_for_chapter(fall[0], p, llm=None, prefer_planned_beats=False)]
    _all_on()
    on = [(s.name, s.description, s.prompt) for s in
          ad.generate_scenes_for_chapter(fall[0], p, llm=None, prefer_planned_beats=False)]
    assert off == on and on
    card = _card(p)
    assert ad.rewrite_scene(card, None, p, None) is card
    assert ad.extract_actions_from_scene(card, "", p, None) == []


def test_with_a_use_on_the_request_fits_at_every_size_and_the_reply_is_kept(tmp_path):
    from tests.fits import env, sweep
    from tests.fits.recorder import Recorder
    p, ledger = _hybrid(tmp_path / "p")
    _plant(p, ledger)
    fall = p.get_subproject(b9.FALL).manuscript.chapters

    def run(rec, on):
        for use in USES:
            stc.ON[use] = on
        return b9.requests(p, b9.TAPE_CARD, fall[0], fall[1], llm=rec,
                           slides_send=lambda r, d, a: b9.send_slides(
                               r, d, a, stc.SlidesBackground(p, b9.FALL, d)))

    given = 0
    with env.isolated(tmp_path / "env"):
        for case in sweep.cases() + [sweep.UNSEEN]:
            ctx, out, tier = case
            off = run(Recorder(ctx, out, tier), False)
            on = run(Recorder(ctx, out, tier), True)
            limit = ctx - ctx // cb.HOLD_BACK
            for name in off:
                a, b = off[name], on[name]
                assert b, (case, name)                  # never refused because of it
                assert b["max_tokens"] == a["max_tokens"], (case, name)   # the reply's room
                used_a = cb.count_messages(None, a["prompt"], a["system"]) + a["max_tokens"]
                used_b = cb.count_messages(None, b["prompt"], b["system"]) + b["max_tokens"]
                if used_a <= limit:
                    assert used_b <= limit, (case, name, used_b, limit)
                if sc.HEADING in b["prompt"] + b["system"]:
                    given += 1
                    assert stc.ASK in b["prompt"] + b["system"]
            if ctx >= 131072:                            # room enough: every use gives it
                assert all(sc.HEADING in on[n]["prompt"] + on[n]["system"] for n in on), case
    assert given


def test_a_local_model_gets_a_compact_block_naming_each_subproject(tmp_path):
    p, ledger = _hybrid(tmp_path)
    _plant(p, ledger)
    card = _card(p)
    full = stc.for_card(p, b9.FALL, card, llm=Fake())
    local = stc.for_card(p, b9.FALL, card, llm=Fake(compact=True))
    assert len(local) < len(full)
    for name in ("Night Shift (Novel)", "The Return (Novel)", "Harbour Talk (Podcast)",
                 "The Ledger (Journalism)"):
        assert name in local, name
    assert "Subplots:" in full and "Subplots:" not in local


def test_fitting_keeps_whole_lines_within_the_room(tmp_path):
    p, ledger = _hybrid(tmp_path)
    _plant(p, ledger)
    card = _card(p)
    whole = stc.for_card(p, b9.FALL, card)
    for room in (120, 200, 400):
        got = stc.build(p, b9.FALL, card=card, room_tokens=room)
        assert cb.count(None, got.text) <= room, room
        for line in got.text.split("\n"):
            assert line in whole, (room, line)
        if got.text != whole:
            assert got.left_out                          # said what was left out


# ── Shown as what it is ────────────────────────────────────────────────

def test_shown_only_while_a_use_is_on(tmp_path):
    from PyQt6.QtWidgets import QApplication, QLabel, QPushButton
    app = QApplication.instance() or QApplication([])  # noqa: F841
    p, ledger = _hybrid(tmp_path)
    _plant(p, ledger)
    card = _card(p)
    btn, label = QPushButton("Ask AI to improve"), QLabel("Generating 6 scene(s)…")
    btn.setToolTip("Rewrite the card.")
    _all_off()                       # B.10 turned uses on: start from every use off
    for use in USES:
        assert stc.shown(use, p, b9.FALL, card=card) == ""
        stc.tip(btn, use, p, scope=b9.FALL, card=card)
        stc.say(label, use, p, scope=b9.FALL, card=card)
    assert btn.toolTip() == "Rewrite the card." and label.text() == "Generating 6 scene(s)…"
    stc.ON["rewrite"] = True
    line = stc.shown("rewrite", p, b9.FALL, card=card)
    assert line.startswith("From other subprojects: Night Shift (")
    assert "plot" in line and "summary" in line and "The Ledger (summary)" in line
    stc.tip(btn, "rewrite", p, scope=b9.FALL, card=card)
    assert btn.toolTip() == "Rewrite the card.\n\n" + line


# ── Stored ─────────────────────────────────────────────────────────────

def test_nothing_is_written_and_fits_baseline_names_no_studio_request(tmp_path):
    p, ledger = _hybrid(tmp_path)
    folder = Path(p.project_path).parent

    def files():
        return {str(f): hashlib.sha1(f.read_bytes()).hexdigest()
                for f in sorted(folder.rglob("*")) if f.is_file()}
    before = files()
    _all_on()
    fall = p.get_subproject(b9.FALL).manuscript.chapters
    b9.requests(p, b9.TAPE_CARD, fall[0], fall[1], llm=Fake())
    stc.shown("ai_fill", p, b9.FALL, chapter=fall[0])
    assert files() == before
    base = json.loads((ROOT / "docs" / "publishing" / "fits_baseline.json").read_text())
    assert not [k for k in base if "studio" in k.lower() or "director" in k.lower()]
    from tests.fits import tasks
    assert "src/video_studio/ai_director.py" not in tasks.EXCLUDED    # S.9: in the sweep now
    assert len([n for n in tasks.TASKS if n.startswith("studio: ")]) >= 12


# ── B.10: measured, then on ────────────────────────────────────────────

def _b10():
    sys.path.insert(0, str(ROOT / "scripts"))
    import measure_studio_context as m
    return m


def test_b10_the_scoring_on_hand_made_answers():
    m = _b10()
    assert m.score_fact("gannet", "Wide on the Gannet Light in the storm.") == "kept"
    assert m.score_fact("gannet", "Wide on the Saltmarsh Lighthouse in the storm.") == "contradicted"
    assert m.score_fact("gannet", "Wide on the lighthouse in the storm.") == "ignored"
    assert m.score_fact("gannet", "The Lighthouse at night.") == "ignored"      # not a name
    assert m.score_fact("hand", "Corran grips the rope with both hands.") == "contradicted"
    assert m.score_fact("hand", "Corran, one-handed, pushes the door.") == "kept"
    assert m.score_fact("blue", "The bakery's blue door, flour on the step.") == "kept"
    assert m.score_fact("blue", "A green door with a brass bell.") == "contradicted"
    assert m.score_fact("drowned", "Her father drowned at the breakwater.") == "kept"
    assert m.score_fact("drowned", "Tomas survived the night.") == "contradicted"
    assert m.score_fact("tower", "Agnes holds the lantern while Pip rings.") == "kept"
    assert m.score_fact("tower", "Pip, alone in the tower, rings.") == "contradicted"
    assert m.score_fact("log", "The last line reads 'Light failed at two.'") == "kept"
    assert m.score_fact("log", "The last line reads \"All well at midnight\".") == "contradicted"
    # shown too early: the held-back episode's own words
    assert m.held_shown("Edwin Marr chained the doors.") and m.held_shown("the lifeboat secretary")
    assert not m.held_shown("The lifeboat shed stands dark.")
    assert m.intrusions("Marta Quill narrates over the podcast's theme.") == 3
    assert m.unknown_people(["Ilse Vell", "Corran", "fishermen", "Old Sam Petts"]) == ["Old Sam Petts"]
    assert m.unknown_places("the Gannet Light over Saltcote and the Skerry Light") == ["Skerry Light"]
    assert m.in_order("climb", "down", ["She climbs.", "She goes down."]) is True
    assert m.in_order("climb", "down", ["She goes down.", "She climbs."]) is False
    assert m.in_order("climb", "key", ["She climbs."]) is None
    # a title in title case is not a place's name; the project's names stay
    got = m.plain("Boats Turn Toward Light. They turn.\nAgnes At The Gannet Light. Close.")
    assert got == "boats turn toward light. They turn.\nAgnes at the Gannet light. Close."
    assert m.unknown_places(got) == [] and m.score_fact("gannet", got) == "kept"


def test_b10_the_rule_no_worse_on_every_count_and_every_model():
    m = _b10()
    base = {"kept": 2, "contradicted": 0, "held_shown": 0, "unknown_places": 0,
            "intrusions": 0, "failed": 0}
    assert m.decide("slides", dict(base), dict(base))["on"]                      # a tie: no worse
    assert m.decide("slides", dict(base, kept=3), base) == {"on": True, "worse": [],
                                                             "better": ["kept"]}
    got = m.decide("slides", dict(base, kept=4, intrusions=1), base)
    assert not got["on"] and got["worse"] == ["intrusions"]
    run = lambda w, wo: {"uses": {"slides": {"with": w, "without": wo}}}         # noqa: E731
    assert m.tier_decision([run(base, base), run(dict(base, kept=3), base)], "slides")
    assert not m.tier_decision([run(base, base), run(dict(base, failed=1), base)], "slides")
    assert not m.tier_decision([{"uses": {}}], "slides")                        # unmeasured: off


def test_b10_the_invented_project_plants_each_fact_outside_the_text_sent(tmp_path):
    m = _b10()
    p, ids = m.build(tmp_path / "p")
    assert p.active_subproject_id == ids["series"]
    assert sc.several(p) and len(p.get_manuscript_for(None).chapters) == 6
    # Reads from ▸ at its defaults: the novel, the season (a card's text) and The Ebb
    keys = [sc._key(r) for r in stc.reads(p, ids["series"])]
    assert set(keys) >= {"main", ids["tapes"], ids["ebb"]}
    for cid, facts in m.FILL:
        own = p.find_chapter_with_scope(cid)[1].content
        for key in facts:
            assert m.score_fact(key, own) != "kept", (cid, key)     # only outside the text sent
    held = p.find_chapter_with_scope(m.HELD_PART)[1]
    assert m.held_shown(held.content)


def test_b10_the_pipeline_with_a_fake_model_never_sends_the_held_back_part(tmp_path):
    m = _b10()
    p, _ids = m.build(tmp_path / "p")
    llm = m.Fake()
    taps = m.Taps(llm)
    table = dict(stc.ON)
    for run in (m.run_actions, m.run_slides):
        got = run(llm, taps, p)
        assert got["with"]["held_in_request"] == 0 == got["without"]["held_in_request"]
        assert all(row["with"]["block_sent"] and not row["without"]["block_sent"]
                   for row in got["rows"])
        assert m.decide(run.__name__[4:], got["with"], got["without"])["on"]
    assert stc.ON == table                                           # the switch put back
    assert not any(stc.ASK in x["prompt"] + x["system"]
                   for x in taps.log[1::2])                          # each "without" had none


def test_b10_on_holds_a_decision_and_its_run_for_every_use_and_tier():
    m = _b10()
    runs_dir = ROOT / "docs" / "publishing" / "tier_runs"
    for use in USES:
        entry = stc.ON[use]
        assert isinstance(entry, dict) and set(entry) == {"local", "server"}, use
        for tier in ("local", "server"):
            assert isinstance(entry[tier], bool), (use, tier)
            files = stc.DECIDED[use][tier]
            assert files, (use, tier)
            runs = [json.loads((runs_dir / name).read_text(encoding="utf-8")) for name in files]
            assert m.tier_decision(runs, use) is entry[tier], (use, tier)   # as measured
    assert stc.ON["ai_fill"] == {"local": False, "server": True}    # B.10 (a) and (b), 17–18 Dec


def test_b10_a_use_that_is_off_builds_todays_request(tmp_path, monkeypatch):
    """A server model's AI fill with its entry off (as it was until 17 Dec)
    sends the request saved before B.9, byte for byte; on (B.10 (a), 17
    Dec), it adds the block; the uses on there add the block."""
    from src.ai import prompt_mends  # S.23b turned the Studio's words and house rules on
    monkeypatch.setattr(prompt_mends, "OFF", prompt_mends.OFF | prompt_mends.BATCH)
    saved = json.loads(b9.SAVED.read_text(encoding="utf-8"))
    p, _l = _hybrid(tmp_path)
    fall = p.get_subproject(b9.FALL).manuscript.chapters
    assert stc.use_on("ai_fill", b9.Recorder())
    on = b9.requests(p, b9.TAPE_CARD, fall[0], fall[1], llm=None)        # a server model
    assert stc.ASK in on["ai_fill_prose"]["prompt"]
    monkeypatch.setitem(stc.ON, "ai_fill", {"local": False, "server": False})
    got = b9.requests(p, b9.TAPE_CARD, fall[0], fall[1], llm=None)
    assert not stc.use_on("ai_fill", b9.Recorder())
    assert got["ai_fill_prose"] == saved["hybrid"]["ai_fill_prose"]
    assert got["ai_fill_beats"] == saved["hybrid"]["ai_fill_beats"]
    for name in ("rewrite", "actions"):
        assert stc.ASK in got[name]["prompt"] and got[name] != saved["hybrid"][name], name
    # a model on this computer: AI fill off there since 18 Dec; the slides on
    local = Fake(compact=True)
    local.provider = None
    assert stc.use_on("ai_fill", local) is False and stc.use_on("slides", local)
    # a Novel (one subproject): every request as before, whatever the table says
    novel = b9.capture(tmp_path / "c")["novel"]
    assert novel == saved["novel"]

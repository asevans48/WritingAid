"""6 Dec, the writer's report: a plan told in the chat came into the Planner
out of order and every beat as rising action. The sample is A.37's (the
writer's own message). Fake models only."""

import json
import random

from src.ai import beat_arc as ba, chat_reach, draft_engine, plan_told as pt
from src.models.project import StoryEvent
from src.ui import plan_told_ui as ptu
from tests.test_plan_told import GOOD, SAMPLE, Host, Plot, _project

TOLD = pt.detect(SAMPLE)["told"]
TITLES = [b["title"] for b in GOOD["beats"]]


def _events(ch):
    return sorted(ch.planning.events, key=lambda e: e.order)


def _cards(ch):
    from src.ui import planner_outline as po
    from src.ui.outline_panel import _parse_beats
    return [po.bare_title(b.title) for b in _parse_beats(po.outline_for(ch))[1]]


def test_the_writers_plan_goes_in_as_told_with_one_climax():
    p, ch = _project()
    host = Host(p, ch, Plot(GOOD))                     # the model gave no stages
    assert ptu.route_host(host, SAMPLE)
    evs = _events(ch)
    assert [e.text for e in evs] == TITLES
    assert [e.stage for e in evs] == ["exposition"] + ["rising"] * 5 + [
        "climax", "falling", "resolution"]
    assert evs[6].text == "The Alpha behind him"
    places = [e.arc_position for e in evs]
    assert places == sorted(places) and len(set(places)) == len(places)
    assert "On the arc: Exposition 1 · rising 2 to 6 · climax 7 · falling 8 · resolution 9." \
        in host.said[-1]


def test_a_model_that_moves_beats_is_put_back_in_the_told_order():
    for seed in range(6):
        shuffled = json.loads(json.dumps(GOOD))
        random.Random(seed).shuffle(shuffled["beats"])
        plan = pt.read(Plot(shuffled), TOLD, "chapter 8")
        assert [b["text"] for b in plan.beats] == TITLES, seed


def test_an_old_outline_no_longer_comes_back_ahead_of_the_new_beats():
    p, ch = _project()
    from src.ai import plan_changes
    ch.planning.events = [StoryEvent(id="a", text="An old beat", order=0),
                          StoryEvent(id="b", text="Another old beat", order=1)]
    ch.planning.outline = plan_changes.outline_markdown(ch.planning.events)
    old = ch.planning.outline
    host = Host(p, ch, Plot(GOOD))
    ptu.route_host(host, SAMPLE)
    host.follow("Replace them")
    assert _cards(ch) == TITLES                           # before: the two old ones first
    assert "— climax" in ch.planning.outline
    host.applied[-1][2].undo()
    assert ch.planning.outline == old and [e.text for e in ch.planning.events] == \
        ["An old beat", "Another old beat"]


def test_adding_to_the_beats_leaves_the_outline_and_adds_after():
    p, ch = _project()
    from src.ai import plan_changes
    ch.planning.events = [StoryEvent(id="a", text="An old beat", order=0)]
    ch.planning.outline = plan_changes.outline_markdown(ch.planning.events)
    old = ch.planning.outline
    host = Host(p, ch, Plot(GOOD))
    ptu.route_host(host, SAMPLE)
    host.follow("Add to them")
    assert ch.planning.outline == old
    assert _cards(ch) == ["An old beat"] + TITLES


def test_the_models_stages_are_kept_where_they_fit_the_order():
    beats = [{"text": t, "stage": s} for t, s in [
        ("a", "exposition"), ("b", "rising"), ("c", "climax"), ("d", "rising"),
        ("e", "falling"), ("f", "resolution")]]
    got = [b["stage"] for b in ba.shape(beats)]
    assert got == ["exposition", "rising", "climax", "falling", "falling", "resolution"]
    # two climaxes: the one with the peak's words stays
    two = [{"text": "A quiet start", "stage": "rising"},
           {"text": "The argument", "stage": "climax"},
           {"text": "The Alpha attacks him from behind him", "stage": "climax"},
           {"text": "He wakes up", "stage": "falling"},
           {"text": "Whether to trust her", "stage": "resolution"}]
    assert [b["stage"] for b in ba.shape(two)] == [
        "rising", "rising", "climax", "falling", "resolution"]
    # exposition only as the opening; stage words the model may use
    odd = [{"text": "x", "stage": "rising action"}, {"text": "y", "stage": "exposition"},
           {"text": "z", "stage": "Climax"}, {"text": "w", "stage": "denouement"}]
    assert [b["stage"] for b in ba.shape(odd)] == ["rising", "rising", "climax", "resolution"]


def test_short_plans_keep_their_order_and_never_go_back():
    assert [b["stage"] for b in ba.shape([{"text": "one"}])] == ["rising"]
    assert [b["stage"] for b in ba.shape([{"text": "a", "stage": "climax"},
                                          {"text": "b", "stage": "rising"}])] == \
        ["climax", "climax"]
    assert ba.shape([]) == []


def test_with_no_model_he_wakes_starts_a_beat_and_the_arc_has_a_shape():
    plan = pt.plain(TOLD)
    texts = [b["description"] for b in plan.beats]
    assert any(t.startswith("He wakes up in Katherines trailer") for t in texts)
    stages = [b["stage"] for b in plan.beats]
    assert stages.count("climax") == 1 and stages[-1] == "resolution"
    c = stages.index("climax")
    assert "behind him" in plan.beats[c]["description"]
    assert stages[c + 1] == "falling"
    order = [ba._RANK[s] for s in stages]
    assert order == sorted(order)


def test_the_prompt_asks_for_the_stage_and_the_sentence_order():
    p = pt.prompt(TOLD, "chapter 8")
    assert '"stage": "exposition|rising|climax|falling|resolution"' in p
    assert "sentence by sentence" in p and "exactly one" in p


def test_the_chats_outline_gets_one_climax_and_places_in_order():
    beats = [draft_engine.beat_from({"title": t, "stage": s}, i) for i, (t, s) in enumerate(
        [("Opening", ""), ("Pressure", "rising"), ("More", "rising"),
         ("The Alpha attacks", "rising"), ("He wakes up", "falling")])]
    data = draft_engine.plan_data(beats)["replace_events"]
    stages = [b["stage"] for b in data]
    assert stages.count("climax") == 1 and stages[3] == "climax"
    places = [b["arc_position"] for b in data]
    assert places == sorted(places)
    p, ch = _project()
    chat_reach.update_chapter_plan(ch, {"replace_events": data})
    assert [e.arc_position for e in _events(ch)] == places

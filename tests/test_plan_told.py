"""A.37 (4 Dec): a plan told in the chat becomes the chapter's plan.

The sample is the writer's own message, word for word (a plan for a
made-up story; nothing private in it). Fake models only."""

import json

import pytest

from src.ai import plan_changes, plan_told as pt, prompt_bank as pb, model_tier as mt
from src.models.project import Chapter, Character, Manuscript, StoryEvent, WriterProject
from src.ui import draft_chat as dc, plan_told_ui as ptu

SAMPLE = ("Lets plan this chapter. The goal of matters of the occult is to bring in the cult in the park in more detail. Samuel is working in the office when an older woman comes in, dressed in a polka dot dress. She compains about the treatment of residents in the park. Her words peg her as someone who has lived way longer than the park has been around. This is an extension of the cult meeting Danny saw in the other trailer. The woman storms off, unable to get what she wants. Danny continues about his day until he gets another maintenance call from the same man whose water heater went out. He is angry, the water heater hasn't arrived when he demanded it. Danny has not entered it and jumps internally but points out that it takes time for something new to arrive. He fills in a purchase order as the man yells, claiming to have done everything Neely asked of him. On his way home that afternoon, he sees a group of people going into the forest that Neely owns. Knowing that the area is dangerous after his encounters, Samuel knows something is up as it would seem like suicide to him for people to just wander into the woods. Samuel sends a text to Katherine who does not respond. They walk a ways into the woods, coming to a mine. As Samuel looks for a place to get a better view, he hears a groan. The zombie-like miners, the Alpha who attacked him, is standing right behind him. He wakes up in Katherines trailer. This creates tension. Is she actually a plant for Neely? In reality she is a witch which Samuel does not know. She actually has a way to take some control over the zombies, hijacking Neely's bond for a short time. We end with Samuel questioning whether he should trust Katherine.")  # noqa: E501

GOOD = {"description": "The cult in the park comes into view. Samuel meets an old woman in a "
        "polka dot dress, follows people into Neely's forest and wakes in Katherine's trailer, "
        "unsure whether to trust her.",
        "beats": [
            {"title": "The woman in the polka dot dress", "happens": "An older woman complains "
             "about the treatment of residents in the park and storms off.",
             "who": ["Samuel"], "where": "the office"},
            {"title": "The water heater again", "happens": "The same man calls: the water "
             "heater has not arrived.", "who": ["Samuel"]},
            {"title": "The purchase order", "happens": "He fills in a purchase order as the "
             "man yells, claiming to have done everything Neely asked."},
            {"title": "People going into Neely's forest", "happens": "On his way home he sees "
             "a group of people going into the forest that Neely owns."},
            {"title": "A text to Katherine", "happens": "Samuel sends a text to Katherine, "
             "who does not respond.", "who": ["Samuel", "Katherine"]},
            {"title": "The mine", "happens": "They walk into the woods to a mine; he hears a "
             "groan."},
            {"title": "The Alpha behind him", "happens": "The Alpha who attacked him is "
             "standing right behind him."},
            {"title": "Waking in Katherine's trailer", "happens": "He wakes up in Katherine's "
             "trailer. In reality she is a witch, which Samuel does not know."},
            {"title": "Whether to trust her", "happens": "We end with Samuel questioning "
             "whether he should trust Katherine."}]}


class Plot:
    def __init__(self, reply):
        self.reply, self.prompts, self.systems = reply, [], []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        self.systems.append(system_prompt)
        return self.reply if isinstance(self.reply, str) else json.dumps(self.reply)


class Host(dc.Host):
    def __init__(self, project, open_chapter, plot=None):
        self.project, self.open_chapter, self.plot = project, open_chapter, plot
        self.said, self.offered, self.applied = [], [], []

    def say(self, text):
        self.said.append(text)

    def links(self, lead, options):
        self.offered.append((lead, list(options)))

    def llm(self, task):
        return self.plot if task == "plot" else None

    def apply(self, tag, data):
        from src.ai import chat_reach
        ch, missing = plan_changes.target(self.project, self.open_chapter, data)
        if missing:
            return missing
        change = chat_reach.update_chapter_plan(ch, data)
        self.applied.append((tag, data, change))
        return change.note

    def background(self, fn, done):
        done(fn())

    def progress(self, words):
        pass

    def follow(self, label):
        for _lead, opts in self.offered:
            for w, fn in opts:
                if w == label:
                    out = fn()
                    if out:
                        self.said.append(out)
                    return out
        raise AssertionError(f"no link {label!r}")


def _project(subproject=False):
    p = WriterProject(name="Teller", manuscript=Manuscript(title="Main"))
    p.characters = [Character(id=n.lower(), name=n, character_type="major") for n in ("Samuel", "Katherine", "Neely")]
    chapters = [Chapter(id=f"c{i}", number=i, title=t, content="")
                for i, t in enumerate(["Danny Disappears", "Matters of the Occult", "Problem!"], 7)]
    if subproject:
        sp = p.create_subproject("Rifle Creek")
        sp.manuscript.chapters = chapters
        p.activate_subproject(sp.id)
    else:
        p.manuscript.chapters = chapters
    return p, chapters[1]


# ── Seen in code ─────────────────────────────────────────────────────────

def test_the_writers_message_is_a_told_plan_for_the_open_chapter():
    found = pt.detect(SAMPLE)
    assert found["chapter"] == "this" and not found["replace"]
    assert found["told"].startswith("The goal of matters of the occult")
    assert pt.detect("Here is the plan for chapter 8: " + found["told"])["chapter"] == "8"
    assert pt.detect("Update the outline and description of chapter 8: "
                     + found["told"])["chapter"] == "8"
    p, _ch = _project()
    assert pt.detect("Plan Matters of the Occult. " + found["told"], p)["chapter"] == \
        "Matters of the Occult"


@pytest.mark.parametrize("message", [
    "how should I plan this chapter?",
    "outline this chapter with me",
    "write this chapter",
    "plan chapter 8.",
    "Lets plan this chapter with me. " + SAMPLE.split(". ", 1)[1],
    "Don't plan this chapter yet. " + SAMPLE.split(". ", 1)[1],
    "Write this chapter. " + SAMPLE.split(". ", 1)[1],
])
def test_what_is_not_a_told_plan(message):
    assert pt.detect(message) is None


def test_write_mode_never_takes_it():
    assert ptu.route(object(), SAMPLE, "writer") is False


# ── Applied ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("subproject", [False, True])
def test_a_good_plan_goes_in_the_open_chapter_with_one_undo(subproject):
    p, ch = _project(subproject)
    host = Host(p, ch, Plot(GOOD))
    assert ptu.route_host(host, SAMPLE)
    assert ch.planning.description.startswith("The cult in the park")
    titles = [e.text for e in sorted(ch.planning.events, key=lambda e: e.order)]
    assert titles == [b["title"] for b in GOOD["beats"]]
    reply = host.said[-1]
    assert reply.startswith("Updated chapter 8's plan: the description and 9 beats.")
    assert "{" not in reply and "<" not in reply
    assert "Samuel and Danny" in reply                      # the one question, nothing changed
    _tag, _data, change = host.applied[-1]
    change.undo()
    assert ch.planning.description == "" and ch.planning.events == []


def test_a_plan_that_holds_something_is_asked_first():
    p, ch = _project()
    ch.planning.description = "Old words."
    ch.planning.events = [StoryEvent(id="e1", text="The woman in the polka dot dress", order=0,
                                     completed=True),
                          StoryEvent(id="e2", text="An old beat", order=1)]
    host = Host(p, ch, Plot(GOOD))
    assert ptu.route_host(host, SAMPLE)
    lead, opts = host.offered[-1]
    assert [w for w, _f in opts] == ["Replace them", "Add to them", "Leave the plan"]
    assert "2 beats (1 ticked done)" in lead
    assert ch.planning.description == "Old words."            # nothing yet

    host.follow("Leave the plan")
    assert ch.planning.description == "Old words." and len(ch.planning.events) == 2

    host.follow("Add to them")
    assert ch.planning.description.startswith("Old words.")
    assert "The cult in the park" in ch.planning.description
    ids = [e.id for e in ch.planning.events]
    assert ids[:2] == ["e1", "e2"] and ch.planning.events[0].completed
    assert len(ch.planning.events) == 2 + 9

    host.applied[-1][2].undo()
    host.follow("Replace them")
    texts = [e.text for e in ch.planning.events]
    assert "An old beat" not in texts and len(texts) == 9
    kept = next(e for e in ch.planning.events if e.text == "The woman in the polka dot dress")
    assert kept.id == "e1" and kept.completed                # the tick survives


def test_a_beat_the_model_made_up_is_dropped_and_a_missing_event_said():
    bad = json.loads(json.dumps(GOOD))
    bad["beats"].insert(2, {"title": "Marcus arrives with a warning", "happens": "Marcus, "
                            "the old caretaker, warns him off.", "who": ["Marcus"]})
    bad["beats"] = [b for b in bad["beats"] if b["title"] != "The mine"]
    p, ch = _project()
    host = Host(p, ch, Plot(bad))
    ptu.route_host(host, SAMPLE)
    titles = [e.text for e in ch.planning.events]
    assert "Marcus arrives with a warning" not in titles
    reply = host.said[-1]
    assert "Marcus" in reply and "did not write" in reply
    plan = pt.read(Plot(bad), pt.detect(SAMPLE)["told"], "chapter 8")
    assert any("mine" in s for s in plan.missing)


def test_with_no_model_the_beats_are_the_writers_own_sentences():
    p, ch = _project()
    host = Host(p, ch, None)
    ptu.route_host(host, SAMPLE)
    reply = host.said[-1]
    assert "No model made this: I split your own words into beats." in reply
    told = pt.detect(SAMPLE)["told"]
    for e in ch.planning.events:
        assert e.description.split("\n")[0] in told
    assert ch.planning.description in told


def test_an_unreadable_reply_falls_back_to_the_writers_words():
    p, ch = _project()
    plot = Plot("I think this chapter should open with a storm.")
    host = Host(p, ch, plot)
    ptu.route_host(host, SAMPLE)
    assert len(plot.prompts) == 2                          # one repair request
    assert "No model made this" in host.said[-1]


def test_a_private_term_never_reaches_the_model(monkeypatch):
    from src.ai import privacy
    monkeypatch.setattr(privacy, "terms", lambda project: ["polka dot"])
    p, ch = _project()
    plot = Plot(GOOD)
    ptu.route_host(Host(p, ch, plot), SAMPLE)
    assert "polka dot" not in plot.prompts[0].lower()
    assert "Only what the writer said" in plot.systems[0] or "invent nothing" in plot.systems[0]


def test_a_chapter_that_is_not_found_is_asked_for():
    p, _ch = _project()
    host = Host(p, None, Plot(GOOD))
    assert ptu.route_host(host, SAMPLE)
    assert "Which chapter is this plan for?" in host.said[-1]


# ── The model's side ─────────────────────────────────────────────────────

CREATE = ('Here is the plan.\n<create_chapter>{"title": "Matters of the Occult", "description": '
          '"The cult comes into view.", "scene_list": ["opening: the woman in the polka dot '
          'dress", "close: whether to trust Katherine"]}</create_chapter>')


def test_a_new_chapter_for_this_chapter_is_held_and_a_new_one_still_made():
    shown, taken = ptu.found_in_reply(CREATE, SAMPLE)
    assert taken and "<create_chapter>" not in shown
    shown, taken = ptu.found_in_reply(CREATE, "Add a new chapter called Matters of the Occult")
    assert not taken and shown == CREATE
    shown, taken = ptu.found_in_reply(CREATE, "what do you think of the cult?")
    assert not taken


def test_bare_plan_json_in_a_reply_is_taken_out():
    reply = ('Updating the open chapter\'s plan.\n```json\n{"description": "The cult.", '
             '"beats": [{"title": "The woman", "happens": "She complains."}]}\n```')
    shown, taken = ptu.found_in_reply(reply, "update the plan of chapter 8 please")
    assert taken and "{" not in shown
    plan = ptu._as_plan(taken[0])
    assert plan.beats[0]["text"] == "The woman"


def test_the_small_models_prompt_has_the_tags_for_a_plan():
    assert pb.asks_to_add("Lets plan this chapter.")
    assert pb.asks_to_add("Outline chapter 8: …") and pb.asks_to_add("Map out the next chapter.")
    assert "<update_chapter_plan>" in pb.GENERAL_SMALL and "<update_chapter_plan>" in pb.GENERAL_MID


def test_a_novel_that_never_used_it_saves_unchanged(tmp_path):
    p, _ch = _project()
    before = p.model_dump_json(exclude={"updated_at"})
    pt.detect(SAMPLE, p)
    ptu.found_in_reply("Just an answer.", SAMPLE)
    assert p.model_dump_json(exclude={"updated_at"}) == before
    assert not [f for f in tmp_path.iterdir() if f.suffix != ".db"]   # nothing written beside it

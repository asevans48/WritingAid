"""A.51 (6 Dec): outlines and ideas read the genre's card; an owed moment
no beat holds is asked about once. Fake models; made-up text only."""

import json
import re
from types import SimpleNamespace as NS

import pytest

from src.ai import draft_prompts, house_rules, prompt_bank
from src.data import genre_cards as gc
from src.data import prose_extras as px
from src.models.project import (Chapter, Manuscript, ProseProfile, StoryEvent, WriterProject)

JOBS = (("draft.payoff", "interview"), ("draft.ideas", "ideas"), ("draft.outline", "outline"))
TIERS = ("small", "mid", "large", "frontier")

@pytest.fixture(autouse=True)
def every_use_on(monkeypatch):
    """These tests prove what each use does when on (A.53 turned some off)."""
    monkeypatch.setattr(gc, "OFF", ())



@pytest.fixture(autouse=True)
def none_of_mine(tmp_path, monkeypatch):
    monkeypatch.setattr(gc, "own_folder", lambda: tmp_path / "genre_cards")
    gc._PROBLEMS.clear()


def _project(genre="romance", beats=(), chapters=3):
    p = WriterProject(name="Love", manuscript=Manuscript(title="Love"))
    p.prose_profile = ProseProfile(genre=genre)
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, title=f"C{i}", content="")
                             for i in range(1, chapters + 1)]
    last = p.manuscript.chapters[-1]
    for k, b in enumerate(beats):
        last.planning.events.append(StoryEvent(id=f"e{k}", text=b, order=k))
    return p


def _today(job, tier, task, project):
    return house_rules.with_rules(prompt_bank.get(job, tier), task, tier, project)


# ── The prompts ───────────────────────────────────────────────────────

def test_no_genre_gives_todays_prompts():
    p = _project(genre="")
    for job, task in JOBS:
        for tier in TIERS:
            assert draft_prompts.system(job, tier, p, task=task) == _today(job, tier, task, p)
    assert draft_prompts.system("draft.outline", "large", None, task="outline") == \
        _today("draft.outline", "large", "outline", None)


def test_a_podcast_gives_todays_prompts():
    from src.models import project_kind as pk
    p = _project()
    pk.set_kind(p, "podcast")
    for job, task in JOBS:
        # X.12: in the podcast's own words ("episode" for "chapter")
        assert draft_prompts.system(job, "large", p, task=task) == \
            pk.say(p, _today(job, "large", task, p))


def test_the_chats_rules_are_unchanged_with_no_genre():
    p = _project(genre="")
    assert "THE GENRE" not in house_rules.block("chat", "large", p)
    assert "=== THE GENRE:" not in house_rules.block("writer", "large", _project())


def test_the_romance_outline_holds_the_promise_two_shapes_and_no_must():
    p = _project()
    prompt = draft_prompts.system("draft.outline", "large", p, task="outline")
    card = gc.load("romance")
    assert card.promise in prompt
    usual = next(s for s in card.shapes if s.usual)
    other = next(s for s in card.shapes if not s.usual)
    assert f"Often: {usual.name}" in prompt and f"Also: {other.name}" in prompt
    part = gc.for_task(p, "outline", "large")
    assert not re.search(r"\bmust\b", part, re.I)
    assert "as good an outline as keeping it" in part


def test_the_chat_gets_the_outline_part_once():
    block = house_rules.block("chat", "large", _project())
    assert block.count("=== THE GENRE: Romance") == 1
    assert block.startswith("=== HOUSE RULES ===")


def test_the_ideas_prompt_asks_for_a_departure_and_the_mark_is_kept():
    from src.ai import draft_ideas
    p = _project()
    prompt = draft_prompts.system("draft.ideas", "large", p, task="ideas")
    assert gc.IDEAS_DEPART in prompt
    assert gc.IDEAS_DEPART not in draft_prompts.system("draft.outline", "large", p,
                                                       task="outline")
    reply = json.dumps({"ideas": [
        {"kind": "reversal", "text": "She proposes first, and he refuses. (a departure)",
         "rests_on": "the plot", "serves": "the payoff", "adds": []}]})
    ideas = draft_ideas._parse(reply, "chapter")
    assert ideas and ideas[0].text.endswith(gc.DEPARTURE)


def test_on_purpose_lines_reach_the_outline():
    p = _project()
    px.set_purposes(p.prose_profile, ["no happy ending"])
    part = gc.for_task(p, "outline", "large")
    assert "no happy ending" in part and "the hopeful ending (" not in part


# ── Owed moments, by rule ─────────────────────────────────────────────

def _missing(p, chapter=None):
    return [c.id for _card, c in gc.owed_missing(gc.cards_for(p), p, chapter)]


def test_a_plan_holding_the_meeting_and_the_ending_misses_nothing_it_owes_there():
    p = _project(beats=["They meet at the ferry", "Declaration on the pier",
                        "Together at the wedding"])
    assert _missing(p) == []


def test_a_plan_without_the_ending_misses_it():
    p = _project(beats=["They meet at the ferry", "She says I love you on the pier"])
    assert _missing(p) == ["hopeful_ending"]
    assert _missing(p, p.manuscript.chapters[-1]) == ["hopeful_ending"]   # the end chapter


def test_a_chapter_is_asked_only_about_its_part_of_the_story():
    p = _project(beats=[])
    first = p.manuscript.chapters[0]
    assert _missing(p, first) == ["meeting"]                 # opening: the meeting only
    assert _missing(p, p.manuscript.chapters[1]) == []        # middle: nothing placed there


def test_no_happy_ending_on_purpose_misses_nothing():
    p = _project(beats=["They meet at the ferry", "She says I love you on the pier"])
    px.set_purposes(p.prose_profile, ["no happy ending"])
    assert _missing(p) == []


# ── The one-time question ─────────────────────────────────────────────

class _Host:
    def __init__(self):
        self.asked, self.applied, self.changed = [], [], 0

    def links(self, lead, options):
        self.asked.append((lead, dict(options)))

    def apply(self, tag, data):
        self.applied.append((tag, data))
        return "applied"

    def profile_changed(self):
        self.changed += 1


def _flow(p, chapter, tmp_path):
    from src.ai.draft_session import Sessions
    store = Sessions(str(tmp_path / "Love.json"))
    return NS(project=p, chapter=chapter, host=_Host(), store=store, label="chapter 3",
              save=lambda: store.save())


def test_yes_on_purpose_adds_the_line_and_only_then_the_project_keeps_it(tmp_path):
    from src.ui import genre_ask
    p = _project(beats=["They meet", "Declaration of love"])
    before = p.model_dump_json()
    flow = _flow(p, p.manuscript.chapters[-1], tmp_path)
    assert genre_ask.after_outline(flow) == 1
    lead, opts = flow.host.asked[0]
    assert lead == "No beat seems to hold the hopeful ending. On purpose?"
    assert list(opts) == ["Yes, on purpose", "Add a beat", "Leave it"]
    assert p.model_dump_json() == before                     # asking changes nothing
    said = opts["Yes, on purpose"]()
    assert "On purpose" in said and flow.host.changed == 1
    line = px.purposes(p.prose_profile)[0]
    assert gc.standing(gc.cards_for(p), [line]).is_broken("romance", "hopeful_ending")
    assert json.loads(p.model_dump_json())["prose_profile"]["on_purpose"] == [line]


def test_add_a_beat_goes_through_the_plan_changes_yes(tmp_path):
    from src.ui import genre_ask
    p = _project(beats=["They meet", "Declaration of love"])
    flow = _flow(p, p.manuscript.chapters[-1], tmp_path)
    genre_ask.after_outline(flow)
    flow.host.asked[0][1]["Add a beat"]()
    assert flow.host.applied == []                           # asked first
    lead, opts = flow.host.asked[-1]
    assert "The hopeful ending" in lead
    opts["Yes, add it"]()
    tag, data = flow.host.applied[0]
    assert tag == "update_chapter_plan" and data["chapter_id"] == "c3"
    assert data["add_events"][0]["text"] == "The hopeful ending"


def test_leave_it_changes_nothing_and_is_not_asked_again(tmp_path):
    from src.ui import genre_ask
    from src.ai.draft_session import Sessions
    p = _project(beats=["They meet", "Declaration of love"])
    before = p.model_dump_json()
    flow = _flow(p, p.manuscript.chapters[-1], tmp_path)
    genre_ask.after_outline(flow)
    flow.host.asked[0][1]["Leave it"]()
    assert p.model_dump_json() == before
    again = _flow(p, p.manuscript.chapters[-1], tmp_path)    # the drafting file, read anew
    assert again.store.genre_asked == ["romance.hopeful_ending"]
    assert genre_ask.after_outline(again) == 0 and again.host.asked == []


def test_at_most_two_are_asked(tmp_path, monkeypatch):
    from src.ui import genre_ask
    p = _project(beats=[])
    card = gc.load("romance")
    three = [(card, c) for c in card.conventions if c.owed]
    assert len(three) == 3
    monkeypatch.setattr(gc, "owed_missing", lambda *a, **k: three)
    flow = _flow(p, p.manuscript.chapters[-1], tmp_path)
    assert genre_ask.after_outline(flow) == 2 and len(flow.host.asked) == 2
    assert genre_ask.after_outline(flow) == 1                # the third, at the next outline


def test_the_drafting_file_gains_nothing_until_something_is_asked(tmp_path):
    from src.ui import genre_ask
    p = _project(genre="")
    flow = _flow(p, p.manuscript.chapters[-1], tmp_path)
    assert genre_ask.after_outline(flow) == 0
    assert not (tmp_path / "Love.drafting.json").exists()


def test_a_podcast_is_asked_nothing(tmp_path):
    from src.models import project_kind as pk
    from src.ui import genre_ask
    p = _project(beats=["They meet"])
    pk.set_kind(p, "podcast")
    flow = _flow(p, p.manuscript.chapters[-1], tmp_path)
    assert genre_ask.after_outline(flow) == 0


def test_an_outline_leaving_the_usual_shape_is_agreed_like_any_other():
    """No check refuses it: the session's gate knows nothing of genre."""
    from src.ai.draft_session import Session
    s = Session(target="chapter_outline")
    s.agree_outline([{"title": "Apart, and glad of it", "happens": "They part for good."}])
    assert s.outline["agreed"]


def test_with_no_model_the_chat_lists_what_the_genre_owes():
    from src.ai import prose_chat
    from src.ui import genre_ask
    assert prose_chat.detect("what does the genre usually owe?")["depth"] == "genre"
    p = _project(beats=["They meet at the ferry"])
    words = genre_ask.owed_words(p)
    assert "The hopeful ending" in words and "no beat or outline field" in words
    assert "the plan seems to hold it" in words
    assert genre_ask.owed_words(_project(genre="")).startswith("No genre card")

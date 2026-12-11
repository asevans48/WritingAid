"""A.60 (7 Dec, the writer): "help write beats on request as we go through
them … bring in the context, worldbuilding, characters, manuscript, and
chapter as relevant to help develop the beat which could result in changes
or even deletion. We will want to critique the beats and writing here …
The genre is also relevant as are other critical factors."

Written before the code. Fake models only; the made-up project of
tests/drafting_project.py (chapter 7, four beats)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402
from test_beat_talk import ASK1, ASK2, READY, TITLES, Editor, Owner, _beat_prompts, _titles  # noqa: E402
from test_draft_chat import Host  # noqa: E402
from test_draft_engine import Writer  # noqa: E402

from src.ai import beat_context as bx, beat_talk as bt, talk  # noqa: E402
from src.ui import beat_draft_ui as bu, draft_chat as dc  # noqa: E402


def _start(tmp_path, steps, tier="mid", **faults):
    p = dp.build(tmp_path, **faults)
    ch = p.manuscript.chapters[-1]
    w = Writer()
    host = Host(p, open_chapter=ch, writer=w)
    host.plot = Editor(steps)
    host.tier = lambda llm: tier
    owner = Owner()
    assert dc.route_host(owner, host, "write the chapter")
    host.click(host.offered[-1][1][0][0])                       # the recommended length
    return owner, host, p, ch, w


# ── What the talk knows ──────────────────────────────────────────────────

def test_the_talk_is_given_the_people_places_world_story_and_voice(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [ASK1, READY])
    pr = host.plot.prompts[0]
    assert "learned, kind when sober" in pr                      # Mr. Riach's page
    assert "trading to the Carolinas" in pr                      # the brig, a place
    assert "An orphan goes to claim his place" in pr             # the story's plot
    assert "First person, past tense" in pr                      # the voice
    assert "Whose eyes: David Balfour" in pr                     # the chapter's plan
    assert "THE CHAPTER'S BEATS" in pr and "<- THIS ONE" in pr


def test_the_genre_is_given_as_the_critique_reads_it(tmp_path, monkeypatch):
    from src.data import genre_cards
    seen = []

    def card(project, use, tier="large", mark=True, **kw):
        seen.append((use, mark))
        return "=== THE GENRE: Adventure ===\nWhat the reader came for: peril."
    monkeypatch.setattr(genre_cards, "for_task", card)
    owner, host, p, ch, w = _start(tmp_path, [ASK1, READY])
    assert "What the reader came for: peril." in host.plot.prompts[0]
    assert ("critique", False) in seen                           # no "(genre: …)" marks


def test_no_genre_card_no_genre_part(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [ASK1, READY])
    assert "=== THE GENRE" not in host.plot.prompts[0]


def test_the_chapter_written_so_far_is_given_to_the_next_beats_talk(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [READY, ASK1, READY])
    assert len(_beat_prompts(w)) == 1                            # beat 1 written at once
    pr = host.plot.prompts[1]                                    # beat 2's talk
    assert "THE CHAPTER SO FAR" in pr
    assert "(written)" in pr.split("THE CHAPTER'S BEATS", 1)[1].split("\n\n", 1)[0]


@pytest.mark.parametrize("tier", ["small", "mid", "large"])
def test_the_context_fits_the_tiers_room(tmp_path, tier):
    from src.ai.draft_brief import brief_for
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[-1]
    from src.ai import beat_draft as bd
    beats = bd.plan_beats(ch, 2400)
    text = bx.for_talk(p, ch, beats, 1, brief=brief_for(p, ch), written="word " * 5000,
                       tier=tier)
    assert len(text) <= bx.ROOM[tier] + 2000
    small = bx.for_talk(p, ch, beats, 1, brief=brief_for(p, ch), written="word " * 5000,
                        tier="small")
    assert len(small) <= len(text)


def test_the_world_the_beat_names_is_given(tmp_path):
    from src.ai.draft_brief import brief_for
    from src.ai import beat_draft as bd
    p = dp.build(tmp_path)
    p.worldbuilding.custom_encyclopedia = [
        {"title": "Carolinas", "category": "Places abroad",
         "summary": "Where boys kidnapped from Scotland are sold to the plantations."}]
    ch = p.manuscript.chapters[-1]
    beats = bd.plan_beats(ch, 2400)
    text = bx.for_talk(p, ch, beats, 2, brief=brief_for(p, ch), tier="mid")
    assert "sold to the plantations" in text


def test_a_private_term_never_reaches_the_talk(tmp_path, monkeypatch):
    from src.ai import privacy
    monkeypatch.setattr(privacy, "terms", lambda project: ["Plantation colonies"])
    owner, host, p, ch, w = _start(tmp_path, [ASK1, READY])
    dc.route_host(owner, host, "He wants to know about the Plantation colonies.")
    assert host.plot.prompts
    assert not any("Plantation colonies" in pr for pr in host.plot.prompts)


# ── The editor's read of the beat ────────────────────────────────────────

CRIT = {"change": "none", "settled": "", "ready": False,
        "critique": "Riach is kind here, but nothing in the beat costs him anything; it "
                    "repeats the comfort of beat 1.",
        "question": "What does Riach risk by helping him?"}


def test_the_first_step_asks_for_a_critique_and_later_ones_do_not():
    beat = {"text": "Mr. Riach tends him", "description": "He dresses his head."}
    first = bt.prompt_for(beat, 1, 4, "", [], most=4)
    later = bt.prompt_for(beat, 1, 4, "", [talk.Turn("model", "Why?"),
                                           talk.Turn("writer", "Because.")], most=4)
    assert '"critique"' in first and "act against their page" in first and "repeat" in first
    assert '"critique"' not in later


def test_the_critique_is_shown_as_the_models_before_its_question(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [CRIT, READY])
    lead = host.offered[-1][0]
    assert lead.startswith("Beat 1 of 4:")
    assert "The model's read: Riach is kind here" in lead
    assert lead.index("The model's read") < lead.index("What does Riach risk")


def test_a_critique_with_nothing_to_ask_still_waits_for_the_writer(tmp_path):
    crit_ready = dict(CRIT, ready=True, question="")
    owner, host, p, ch, w = _start(tmp_path, [crit_ready, ASK1])
    assert not _beat_prompts(w)                                  # not written over it
    lead = host.offered[-1][0]
    assert "The model's read:" in lead and "?" in lead.split("The model's read:", 1)[1]
    host.click("Write it")
    assert len(_beat_prompts(w)) == 1


def test_the_critique_can_end_in_a_deletion(tmp_path):
    crit = {"change": "none", "settled": "", "ready": False,
            "critique": "This beat repeats the end of the chapter before: they already "
                        "walked to the Hawes Inn.",
            "question": "Do you want it here at all?"}
    delete = {"change": "delete", "settled": "", "ready": False, "question": ""}
    owner, host, p, ch, w = _start(tmp_path, [crit, delete, READY], repeated_beat=True)
    assert "repeats the end of the chapter before" in host.offered[-1][0]
    dc.route_host(owner, host, "You're right, cut it.")
    assert [x for x, _f in host.offered[-1][1]] == list(bu.LINKS_DELETE)
    host.click("Delete it")
    assert "Uncle Ebenezer takes David to the Queensferry" not in _titles(ch)


def test_a_critique_is_read_from_the_step():
    m = Editor([CRIT])
    st = bt.step(m, {"text": "Mr. Riach tends him", "description": "x"}, 1, 4, "", [], most=4)
    assert st is not None and st.critique.startswith("Riach is kind")
    m2 = Editor([dict(CRIT, critique="Riach is kind.")])
    later = bt.step(m2, {"text": "Mr. Riach tends him", "description": "x"}, 1, 4, "",
                    [talk.Turn("model", "Why?"), talk.Turn("writer", "So.")], most=4)
    assert later is not None and later.critique == ""            # only the first step's


# ── Help on request: the editor's own version of the beat ────────────────

PROPOSE = {"change": "none", "settled": "", "ready": False,
           "proposal_title": "Riach bargains for the truth",
           "proposal_description": "Riach dresses his head and will say where the brig is "
                                   "bound only if David keeps his brandy secret; David "
                                   "agrees, and learns he is to be sold.",
           "question": "Does that bargain suit Riach as you see him?"}


@pytest.mark.parametrize("text, help", [
    ("help me develop this beat", True), ("Can you suggest how this beat could go?", True),
    ("what could happen here?", True), ("any ideas for this one?", True),
    ("Help me with the beat.", True), ("He wants to know where he is.", False),
    ("Riach helps him up and dresses the wound.", False)])
def test_a_request_for_help_is_known(text, help):
    assert bt.asks_help(text) is help


def test_asked_for_help_the_editor_proposes_and_the_writer_uses_it(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [ASK1, PROPOSE, READY])
    dc.route_host(owner, host, "Help me develop this beat.")
    assert "develop" in host.plot.prompts[1].lower() and "proposal_title" in host.plot.prompts[1]
    lead, links = host.offered[-1]
    assert "The model suggests" in lead and "Riach bargains for the truth" in lead
    assert "keeps his brandy secret" in lead
    assert [x for x, _f in links][:2] == list(bu.LINKS_PROPOSAL)
    host.click("Use it")
    assert _titles(ch)[0] == "Riach bargains for the truth"
    ev = sorted(ch.planning.events, key=lambda e: e.order)[0]
    assert "keeps his brandy secret" in ev.description
    labels = [x for x, _f in host.offered[-1][1]]
    if labels and labels[0].startswith("Make it about "):        # the length, as A.56
        host.click(labels[1])
    assert "Does that bargain suit Riach" in host.offered[-1][0]   # the talk goes on
    assert not _beat_prompts(w)


def test_not_this_keeps_the_plan_and_the_talk_remembers_the_suggestion(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [ASK1, PROPOSE, ASK2, READY])
    dc.route_host(owner, host, "any ideas for this one?")
    host.click("Not this")
    assert _titles(ch) == TITLES
    assert "Does that bargain suit Riach" in host.offered[-1][0]
    dc.route_host(owner, host, "He wants to know where he is.")
    assert "Riach bargains for the truth" in host.plot.prompts[-1]   # in the conversation


def test_a_typed_yes_uses_the_suggestion_and_a_reply_goes_on_talking(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [ASK1, PROPOSE, READY])
    dc.route_host(owner, host, "what could happen here?")
    assert dc.route_host(owner, host, "yes")
    assert _titles(ch)[0] == "Riach bargains for the truth"

    owner, host, p, ch, w = _start(tmp_path / "b", [ASK1, PROPOSE, ASK2, READY])
    dc.route_host(owner, host, "what could happen here?")
    assert dc.route_host(owner, host, "Closer, but Riach would never bargain; he is too proud.")
    assert _titles(ch) == TITLES
    assert "too proud" in host.plot.prompts[-1]


def test_a_suggestion_nobody_asked_for_is_not_offered(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [ASK1, PROPOSE, READY])
    dc.route_host(owner, host, "He wants to know where he is.")
    assert "The model suggests" not in host.offered[-1][0]
    assert _titles(ch) == TITLES


def test_a_help_request_with_no_suggestion_goes_on_talking(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [ASK1, ASK2, READY])
    dc.route_host(owner, host, "help me with this beat")
    assert "Would it be stronger" in host.offered[-1][0]
    assert not _beat_prompts(w)


def test_a_novel_that_never_talks_saves_unchanged(tmp_path):
    p = dp.build(tmp_path)
    before = p.model_dump_json(exclude={"updated_at"})
    h = Host(p, open_chapter=p.manuscript.chapters[6])
    dc.route_host(Owner(), h, "write the chapter")
    h.click("Not now")
    assert p.model_dump_json(exclude={"updated_at"}) == before

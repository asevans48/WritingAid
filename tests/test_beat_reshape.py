"""A.56 (7 Dec, the writer): "as users think through each beat, allow them
to reshape it. recommend a new length if changes to the event are made.
some events may be deleted. some may be completely changed including their
title, some may just be minor changes. the chat should pick up on this."

Written before the code. Fake models only; the made-up project of
tests/drafting_project.py (chapter 7, four beats)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402
from test_draft_chat import Host  # noqa: E402
from test_draft_engine import Writer  # noqa: E402

from src.ai import beat_draft as bd, beat_reshape as br, plan_changes  # noqa: E402
from src.ui import beat_draft_ui as bu, draft_chat as dc  # noqa: E402

TITLES = ["He wakes bound in the hold", "Mr. Riach tends him", "Bound for the Carolinas",
          "Moved to the forecastle"]


class Owner:
    pass


class Reader:
    """A Plot model: questions as usual, and its reading of an answer."""

    def __init__(self, reading=None):
        self.reading, self.prompts = reading, []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        if "THE WRITER'S REPLY" in prompt:
            return json.dumps(self.reading or {"change": "none"})
        if '"questions"' in prompt:
            return json.dumps({"questions": ["What should the reader feel?"]})
        return ""


def _asking(tmp_path, reading=None, beat=1):
    """The offer taken at the recommended length, and the chat asking about
    beat ``beat`` + 1 (the ones before it written)."""
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[6]
    w = Writer()
    host = Host(p, open_chapter=ch, writer=w)
    host.plot = Reader(reading)
    owner = Owner()
    assert dc.route_host(owner, host, "write the chapter")
    host.click(host.offered[-1][1][0][0])
    for _ in range(beat):
        host.click("Write it")
    assert host.offered[-1][0].startswith(f"Beat {beat + 1} of 4:")
    return owner, host, p, ch, w


def _titles(ch):
    return [e.text for e in sorted(ch.planning.events, key=lambda e: e.order)]


def _beat_prompts(w):
    return [pr for pr in w.prompts if "<- WRITE THIS" in pr]


def _labels(host):
    return [x for x, _f in host.offered[-1][1]]


# ── Typed: delete, rename, change ────────────────────────────────────────

@pytest.mark.parametrize("text, kind, index", [
    ("delete this beat", "delete", 1), ("Drop beat 4", "delete", 3), ("remove it", "delete", 1),
    ("cut this one.", "delete", 1),
    ("rename this beat to The surgeon's lantern", "rename", 1),
    ("Call beat 3 “Sold for the plantations”", "rename", 2),
    ("change this beat to: Hoseason comes down instead and tells him he is sold.", "major", 1),
    ("Replace beat 4 with David meeting Ransome on deck.", "major", 3),
    ("He should be terrified but too proud to cry out.", None, None),
    ("delete the line about rats", None, None)])
def test_a_reshape_typed_is_read(text, kind, index):
    r = br.typed(text, 1, 4)
    if kind is None:
        assert r is None
    else:
        assert r is not None and r.kind == kind and r.index == index


def test_deleting_this_beat_asks_first_then_takes_it_out_of_the_plan(tmp_path):
    owner, host, p, ch, w = _asking(tmp_path)
    assert dc.route_host(owner, host, "delete this beat")
    lead, opts = host.offered[-1]
    assert "Mr. Riach tends him" in lead and _labels(host) == list(bu.LINKS_DELETE)
    assert _titles(ch) == TITLES                                   # nothing yet
    host.click("Delete it")
    assert _titles(ch) == [TITLES[0], TITLES[2], TITLES[3]]
    assert "Mr. Riach tends him" not in (ch.planning.outline or "")  # the Planner's cards too


def test_a_deleted_beat_recommends_a_shorter_chapter(tmp_path):
    owner, host, p, ch, w = _asking(tmp_path)
    w_before = bu._runs(owner)[host.chat_id].want
    dc.route_host(owner, host, "delete this beat")
    host.click("Delete it")
    lead, opts = host.offered[-1]
    labels = _labels(host)
    assert labels[0].startswith("Make it about ") and labels[1] == f"Keep about {w_before:,} words"
    new = int(labels[0].split()[3].replace(",", ""))
    assert new < w_before
    host.click(labels[0])
    run = bu._runs(owner)[host.chat_id]
    assert run.want == new and abs(sum(b["words"] for b in run.beats) - new) <= new * 0.1
    assert host.offered[-1][0].startswith("Beat 2 of 3: “Bound for the Carolinas”")


def test_keep_the_length_spreads_it_over_the_beats_left(tmp_path):
    owner, host, p, ch, w = _asking(tmp_path)
    want = bu._runs(owner)[host.chat_id].want
    dc.route_host(owner, host, "delete this beat")
    host.click("Delete it")
    host.click(f"Keep about {want:,} words")
    run = bu._runs(owner)[host.chat_id]
    assert run.want == want and len(run.beats) == 3
    assert abs(sum(b["words"] for b in run.beats) - want) <= want * 0.1


def test_a_length_typed_after_a_change_is_taken(tmp_path):
    owner, host, p, ch, w = _asking(tmp_path)
    dc.route_host(owner, host, "delete this beat")
    host.click("Delete it")
    assert dc.route_host(owner, host, "2000 words")
    assert bu._runs(owner)[host.chat_id].want == 2000
    assert host.offered[-1][0].startswith("Beat 2 of 3:")


def test_keep_it_leaves_the_plan_and_asks_again(tmp_path):
    owner, host, p, ch, w = _asking(tmp_path)
    dc.route_host(owner, host, "delete this beat")
    host.click("Keep it")
    assert _titles(ch) == TITLES
    assert host.offered[-1][0].startswith("Beat 2 of 4: “Mr. Riach tends him”")


def test_a_later_beat_deleted_and_the_question_waits(tmp_path):
    owner, host, p, ch, w = _asking(tmp_path)
    dc.route_host(owner, host, "delete beat 4")
    host.click("Delete it")
    assert _titles(ch) == TITLES[:3]
    want = bu._runs(owner)[host.chat_id].want
    asked = sum('"questions"' in pr for pr in host.plot.prompts)
    host.click(f"Keep about {want:,} words")
    assert host.offered[-1][0].startswith("Beat 2 of 3: “Mr. Riach tends him”")
    assert sum('"questions"' in pr for pr in host.plot.prompts) == asked   # not asked again
    assert [x for x, _f in host.offered[-1][1]] == ["Write it", "Write the rest without asking"]


def test_a_beat_already_written_is_not_changed_from_the_chat(tmp_path):
    owner, host, p, ch, w = _asking(tmp_path)
    assert dc.route_host(owner, host, "delete beat 1")
    assert "already in the chapter" in host.said[-1]
    assert _titles(ch) == TITLES


def test_renaming_keeps_the_length_and_one_card(tmp_path):
    from src.ui import planner_outline
    owner, host, p, ch, w = _asking(tmp_path)
    want = bu._runs(owner)[host.chat_id].want
    n_offers = len(host.offered)
    assert dc.route_host(owner, host, "rename this beat to The surgeon's lantern")
    assert _titles(ch)[1] == "The surgeon's lantern"
    shown = planner_outline.outline_for(ch)
    assert "The surgeon's lantern" in shown and "Mr. Riach tends him" not in shown
    assert bu._runs(owner)[host.chat_id].want == want                # no new length
    assert not any("Make it about" in x for _l, o in host.offered[n_offers:] for x, _f in o)
    assert host.offered[-1][0].startswith("Beat 2 of 4: “The surgeon's lantern”")


def test_a_whole_new_event_by_typing(tmp_path):
    owner, host, p, ch, w = _asking(tmp_path)
    long = ("Riach does not come. David works his wrists free on a nail, climbs the ladder in "
            "the dark and finds Hoseason waiting at the hatch with a lantern, who tells him at "
            "length and without shame that he was sold, for how much, and to whom, and that "
            "the Carolinas will make a man of him or bury him.")
    assert dc.route_host(owner, host, f"change this beat to: {long}")
    ev = sorted(ch.planning.events, key=lambda e: e.order)[1]
    assert ev.text != "Mr. Riach tends him" and "Riach does not come" in ev.description
    assert len(ev.text.split()) <= 8
    assert any("Make it about " in x for x in _labels(host))         # it holds far more now
    host.click(_labels(host)[0])
    assert host.offered[-1][0].startswith(f"Beat 2 of 4: “{ev.text}”")
    host.click("Write it")
    assert "Riach does not come" in _beat_prompts(w)[-1]


# ── Read from the writer's answer by the Plot model ──────────────────────

def test_an_answer_that_is_only_an_answer_is_written_with(tmp_path):
    owner, host, p, ch, w = _asking(tmp_path, reading={"change": "none"})
    assert dc.route_host(owner, host, "He should be grateful but wary.")
    assert "grateful but wary" in _beat_prompts(w)[-1]
    assert _titles(ch) == TITLES
    assert host.offered[-1][0].startswith("Beat 3 of 4:")


def test_a_minor_change_read_from_an_answer_goes_in_the_plan_and_the_beat(tmp_path):
    reading = {"change": "minor", "title": "Mr. Riach tends him",
               "description": "Riach dresses his head, smelling of brandy, and is kind."}
    owner, host, p, ch, w = _asking(tmp_path, reading=reading)
    answer = "Riach should smell of brandy, but be kind."
    assert dc.route_host(owner, host, answer)
    ev = sorted(ch.planning.events, key=lambda e: e.order)[1]
    assert "smelling of brandy" in ev.description and ev.text == "Mr. Riach tends him"
    assert any("Beat 2's plan now reads" in s for s in host.said)
    pr = _beat_prompts(w)[-1]
    assert "smelling of brandy" in pr and answer in pr                # written with both
    assert host.offered[-1][0].startswith("Beat 3 of 4:")


def test_a_major_change_read_from_an_answer_renames_the_beat(tmp_path):
    reading = {"change": "major", "title": "Hoseason comes down",
               "description": "Not Riach but Hoseason comes down with the lantern; he is cold "
                              "and amused, and tells David he was sold."}
    owner, host, p, ch, w = _asking(tmp_path, reading=reading)
    answer = "Actually Riach shouldn't come at all; make it Hoseason, cold and amused."
    assert dc.route_host(owner, host, answer)
    assert _titles(ch)[1] == "Hoseason comes down"
    assert any("Beat 2 is now “Hoseason comes down”" in s for s in host.said)
    labels = _labels(host)
    if labels and labels[0].startswith("Make it about "):            # the length, if it moved
        host.click(labels[1])
    assert "Hoseason comes down" in _beat_prompts(w)[-1]


def test_a_deletion_read_from_an_answer_asks_first(tmp_path):
    owner, host, p, ch, w = _asking(tmp_path, reading={"change": "delete"})
    assert dc.route_host(owner, host, "We don't need this one; go straight to the Carolinas.")
    assert _labels(host) == list(bu.LINKS_DELETE) and _titles(ch) == TITLES
    assert "the model" in host.offered[-1][0] or "I read" in host.offered[-1][0]
    host.click("Keep it")
    assert _titles(ch) == TITLES


@pytest.mark.parametrize("reply", ["not json", json.dumps({"change": "sideways"}),
                                   json.dumps({"change": "major", "title": "", "description": ""})])
def test_a_reading_that_cannot_be_used_is_only_an_answer(reply):
    class Bad:
        def generate_text(self, *a, **k):
            return reply
    beat = {"text": "Mr. Riach tends him", "description": "Riach dresses his head."}
    r = br.read(Bad(), beat, 1, "He is kind.")
    assert r is None or r.kind == "none"


def test_no_plot_model_reads_nothing_and_the_answer_is_written_with(tmp_path):
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[6]
    w = Writer()
    host = Host(p, open_chapter=ch, writer=w)
    host.plot = None
    owner = Owner()
    dc.route_host(owner, host, "write the chapter")
    host.click(host.offered[-1][1][0][0])
    assert dc.route_host(owner, host, "Make Riach older than David expects.")
    assert "older than David expects" in _beat_prompts(w)[-1]
    assert _titles(ch) == TITLES


def test_private_words_never_reach_the_reading():
    m = Reader({"change": "none"})
    br.read(m, {"text": "The ledger", "description": "Ada reads Mr. Hale's ledger."}, 0,
            "Mr. Hale should be absent.", private=["Mr. Hale"])
    assert all("Mr. Hale" not in pr for pr in m.prompts)


# ── The length ──────────────────────────────────────────────────────────

def test_a_new_length_follows_what_the_beats_hold():
    beats = [{"description": "word " * 40} for _ in range(4)]
    assert bd.relength(2400, beats, beats[:3]) == 1800                 # one of four gone
    longer = beats[:1] + [{"description": "word " * 80}] + beats[2:]
    assert bd.relength(2400, beats, longer) > 2400
    same = beats[:1] + [{"description": "word " * 42}] + beats[2:]
    assert bd.relength(2400, beats, same) == 2400                      # a small change: none


# ── The plan: deleting and renaming keep the Planner's outline right ─────

def _plan(tmp_path):
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[6]
    pl = ch.planning
    pl.outline = ("Notes the writer typed before the beats.\n\n"
                  + plan_changes.outline_markdown(sorted(pl.events, key=lambda e: e.order))
                  + "\nA note at the end.\n")
    return ch, pl


def test_remove_events_takes_out_the_beat_and_its_card_only(tmp_path):
    from src.ai import chat_reach
    ch, pl = _plan(tmp_path)
    second = sorted(pl.events, key=lambda e: e.order)[1]
    change = chat_reach.update_chapter_plan(ch, {"remove_events": [second.id]})
    assert "Mr. Riach tends him" in change.note
    assert _titles(ch) == [TITLES[0], TITLES[2], TITLES[3]]
    assert "Mr. Riach tends him" not in pl.outline
    assert pl.outline.startswith("Notes the writer typed before the beats.")
    assert "A note at the end." in pl.outline
    assert "Beat 2: Bound for the Carolinas" in pl.outline            # numbered again
    change.undo()
    assert _titles(ch) == TITLES and "Mr. Riach tends him" in pl.outline


def test_renaming_rewrites_only_that_cards_heading(tmp_path):
    from src.ai import chat_reach
    ch, pl = _plan(tmp_path)
    second = sorted(pl.events, key=lambda e: e.order)[1]
    body_before = pl.outline.split("Beat 3:")[1]
    chat_reach.update_chapter_plan(ch, {"update_event": {"id": second.id,
                                                         "rename": "The surgeon's lantern"}})
    assert "Beat 2: The surgeon's lantern" in pl.outline and "Mr. Riach tends him" not in pl.outline
    assert pl.outline.split("Beat 3:")[1] == body_before               # the rest untouched
    assert pl.outline.startswith("Notes the writer typed before the beats.")


def test_a_novel_that_never_reshapes_saves_unchanged(tmp_path):
    p = dp.build(tmp_path)
    before = p.model_dump_json(exclude={"updated_at"})
    h = Host(p, open_chapter=p.manuscript.chapters[6])
    dc.route_host(Owner(), h, "write the chapter")
    h.click("Not now")
    assert p.model_dump_json(exclude={"updated_at"}) == before


@pytest.mark.parametrize("model_desc, kept", [
    # Gemma's, 7 Dec: the change itself lost
    ("Riach tells him the brig's course and the fate of boys sold there.", False),
    # the server's: the change made, the lines kept
    ("Riach tells him the brig's course and the fate of boys sold there.\nWho: Riach\n"
     "Where: the hold\nOutcome: Riach says they're bound for Virginia.", True)])
def test_a_minor_rewrite_that_loses_the_change_or_the_lines_keeps_the_plan(model_desc, kept):
    class M:
        def generate_text(self, *a, **k):
            return json.dumps({"change": "minor", "title": "Bound for the Carolinas",
                               "description": model_desc})
    plan = ("Riach tells him the brig's course and the fate of boys sold there.\n"
            "Who: Riach\nWhere: the hold\nOutcome: David knows he is to be sold")
    beat = {"text": "Bound for the Carolinas", "description": plan}
    reply = "Riach says they're bound for Virginia, not the Carolinas."
    r = br.read(M(), beat, 2, reply)
    assert r.kind == "minor"
    if kept:
        assert r.description == model_desc
    else:
        assert r.description.startswith(plan) and r.description.endswith("Change: " + reply)

"""6 Dec, the writer's request: a chapter written beat by beat from its
plan, each beat into the chapter, not the chat; long beats found and
split. Fake models only; the made-up project of tests/drafting_project.py."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402
from test_draft_chat import Host  # noqa: E402
from test_draft_engine import Writer  # noqa: E402

from src.ai import beat_draft as bd, beat_split as bs, draft_intent as di  # noqa: E402
from src.ui import beat_draft_ui as bu, draft_chat as dc  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


class Owner:
    pass


def _project(tmp_path):
    p = dp.build(tmp_path)
    p.worldbuilding.custom_encyclopedia = [
        {"title": "Carolinas", "category": "Research",
         "summary": "Plantation colonies where boys sold from Scotland were indentured."}]
    return p, p.manuscript.chapters[6]


def _all(host):
    """A.55: the recommended length, then the beats without asking."""
    _rec(host)
    host.click("Write the rest without asking")


def _rec(host):
    host.click(next(w for w in host.labels() if w.startswith("Write about ")))


def _start(tmp_path, message="Given the outline please write the chapter.", writer=None):
    p, ch = _project(tmp_path)
    host = Host(p, open_chapter=ch, writer=writer or Writer())
    owner = Owner()
    assert dc.route_host(owner, host, message)
    return owner, host, p, ch


# ── Getting in ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("message", [
    "Given the outline please write the chapter.", "write the chapter", "Write the full chapter.",
    "please write the chapter from the outline", "Using the plan, draft this chapter",
    "write chapter 7",
    # 6 Dec, the writer's second report: these went to the general chat
    "given the chapter outline, please write the chapter",
    "Given the chapter outline please write the chapter.",
    "given the chapter plan, write the chapter", "using the chapter outline, write the chapter",
    "Given the chapter's outline, please write the chapter.",
    "given the outline for this chapter, please write the chapter",
    "given the outline for this chapter, please write it",
    "Following the chapter outline, write this chapter.",
    "according to the outline, write the chapter", "based on my chapter plan write the chapter",
    "With the beats in the planner, write the chapter."])
def test_the_writers_words_ask_for_the_chapter(message):
    found = di.detect(message)
    assert found and found["target"] == "chapter_draft"


@pytest.mark.parametrize("message", [
    "outline the chapter from the text", "write the chapter's summary", "write chapter 7 from the text",
    "how do I write the chapter?", "write the chapter title",
    "write it", "please write it again", "given the outline, what happens next?",
    "given the chapter outline, is the ending earned?"])
def test_what_is_still_not_a_request_to_write(message):
    assert di.detect(message) is None


def test_a_chapter_with_beats_is_offered_beat_by_beat(tmp_path):
    _owner, host, _p, ch = _start(tmp_path)
    lead, opts = host.offered[-1]
    assert [w for w, _f in opts][1:] == list(bu.LINKS_OFFER)            # A.55: a length first
    assert "has 4 beats in its plan" in lead and "into the chapter" in lead
    assert ch.content == ""                                 # nothing yet


def test_talk_it_through_first_is_the_drafting_session_as_before(tmp_path):
    owner, host, _p, _ch = _start(tmp_path)
    host.click("Talk it through first")
    assert host.chat_id in dc._flows(owner)


def test_with_me_is_still_the_session_even_with_beats(tmp_path):
    p, ch = _project(tmp_path)
    host = Host(p, open_chapter=ch)
    assert dc.route_host(Owner(), host, "draft chapter 7 with me")
    assert [w for w, _f in host.offered[-1][1]] == ["Start", "Not now"]


def test_a_chapter_with_no_beats_is_planned_in_the_chat_first(tmp_path):
    # A.61 (the writer, 8 Dec): "a chapter without beats triggers the planning
    # in chat" (was: the session's Start · Not now offer)
    p, ch = _project(tmp_path)
    ch.planning.events = []
    host = Host(p, open_chapter=ch)
    owner = Owner()
    assert dc.route_host(owner, host, "write the chapter")
    assert any("plan it here first" in s for s in host.said)
    assert dc._flows(owner)[host.chat_id].session.target == "chapter_outline"


# ── Writing ──────────────────────────────────────────────────────────────

def test_each_beat_goes_into_the_chapter_in_order_and_never_into_the_chat(tmp_path):
    w = Writer()
    owner, host, p, ch = _start(tmp_path, writer=w)
    _all(host)
    titles = [e.text for e in sorted(ch.planning.events, key=lambda e: e.order)]
    lines = [s for s in host.said if s.startswith("Beat ") and " is in the " in s]
    assert [s.split(":")[0] for s in lines] == [f"Beat {k} of 4 is in the chapter"
                                                  for k in range(1, 5)]
    assert all(f"“{t}”" in s for t, s in zip(titles, lines))
    assert ch.content.strip() and len(ch.content.split()) > 400
    for para in ch.content.split("\n\n")[:3]:               # the prose is not in the chat
        assert not any(para[:60] in s for s in host.said)
    end = host.said[-1]
    assert end.startswith("Chapter 7 is written: 4 beats,")
    assert "Undo all" in host.labels()
    host.click("Undo all")
    assert ch.content == ""


def test_each_request_is_one_beat_with_the_story_around_it(tmp_path):
    w = Writer()
    _owner, host, p, ch = _start(tmp_path, writer=w)
    from src.ai import story_so_far
    story_so_far.up_to = lambda project, chapter, room: "Chapter 6: David is struck down."
    try:
        _all(host)
    finally:
        import importlib
        importlib.reload(story_so_far)
    beat_prompts = [pr for pr in w.prompts if "<- WRITE THIS" in pr]
    assert len(beat_prompts) == 4
    for k, pr in enumerate(beat_prompts):
        assert pr.count("<- WRITE THIS") == 1                    # one beat a request
        assert f"Write beat {k + 1} now" in pr
        assert "THE OUTLINE:" in pr and "WHO IS IN IT" in pr
        assert "THE STORY SO FAR" in pr and "David is struck down" in pr
    third = beat_prompts[2]                                      # "Bound for the Carolinas"
    assert "THE WORLD, AS THIS BEAT NAMES IT" in third and "Plantation colonies" in third
    assert "THE LAST WORDS WRITTEN" in beat_prompts[3] or \
        "THE CHAPTER SO FAR, AS WRITTEN" in beat_prompts[3]


def test_each_answer_is_asked_for_one_beats_room(tmp_path):
    seen = []

    class Sized(Writer):
        def generate_text(self, prompt, system_prompt="", **kw):
            if "<- WRITE THIS" in prompt:
                seen.append(kw.get("max_tokens"))
            return super().generate_text(prompt, system_prompt, **kw)
    _owner, host, _p, _ch = _start(tmp_path, writer=Sized())
    _all(host)
    assert seen and max(seen) <= 1200 * 3


def test_stop_and_go_on(tmp_path):
    owner, host, _p, ch = _start(tmp_path)
    w = bu.Writing(owner, host, ch)
    w.start(fresh=True)
    plain_write = w.run.write

    def write(k, answer=""):
        text = plain_write(k, answer)
        if k == 1:
            assert bu.route_open(owner, host, "stop")   # typed while beat 2 was written
        return text
    w.run.write = write
    host.click("Write the rest without asking")
    assert w.next == 2 and host.said[-1].startswith("Stopped after beat 2 of 4.")
    assert "Undo all" in host.labels()
    written = ch.content
    assert bu.route_open(owner, host, "go on")
    assert host.offered[-1][0].startswith("Beat 3 of 4:")    # A.55: asked about again
    host.click("Write the rest without asking")
    assert w.next == 4 and host.said[-1].startswith("Chapter 7 is written: 4 beats,")
    assert ch.content.startswith(written)
    assert host.chat_id not in bu._runs(owner)


def test_stop_while_writing_is_taken_and_other_messages_wait(tmp_path):
    owner, host, _p, ch = _start(tmp_path)
    w = bu.Writing(owner, host, ch)
    w.running = True
    bu._runs(owner)[host.chat_id] = w
    assert dc.route_host(owner, host, "stop")
    assert w.stopping and host.said[-1] == "Stopping after the beat being written."
    assert dc.route_host(owner, host, "what colour are David's eyes?")
    assert "your message waits" in host.said[-1]


def test_a_chapter_with_text_asks_first_and_writes_after_it(tmp_path):
    p, ch = _project(tmp_path)
    ch.content = "The writer's own opening, kept."
    host = Host(p, open_chapter=ch)
    owner = Owner()
    assert dc.route_host(owner, host, "write the chapter")
    # A.61 (8 Dec): the draft there is asked about first, before the length
    from src.ui import draft_choice
    assert [w for w, _f in host.offered[-1][1]] == list(draft_choice.LINKS_CHOICE)
    host.click("Write after it")
    _rec(host)
    host.click("Write the rest without asking")
    assert ch.content.startswith("The writer's own opening, kept.\n\n")
    assert len(ch.revisions) == 0
    host.click("Undo all")
    assert ch.content == "The writer's own opening, kept."


def test_start_fresh_keeps_the_writers_text_as_a_revision(tmp_path):
    p, ch = _project(tmp_path)
    ch.content = "The writer's own opening, kept."
    host = Host(p, open_chapter=ch)
    owner = Owner()
    dc.route_host(owner, host, "write the chapter")
    host.click("New draft")                        # A.61: was "Start fresh", after the length
    host.click("Start a new draft")
    _rec(host)
    host.click("Write the rest without asking")
    assert not ch.content.startswith("The writer's own opening")
    assert ch.revisions[0].content == "The writer's own opening, kept."
    assert ch.revisions[0].notes == "Your draft"   # A.61: its own draft; the new one in use
    host.click("Undo all")
    assert ch.content == "The writer's own opening, kept." and len(ch.revisions) == 0


def test_with_no_writing_model_nothing_is_written(tmp_path):
    p, ch = _project(tmp_path)
    host = Host(p, open_chapter=ch)
    host.writer = None
    dc.route_host(Owner(), host, "write the chapter")
    out = host.click(next(w for w in host.labels() if w.startswith("Write about ")))
    assert "choose one for Writing in Settings" in out and ch.content == ""


def test_a_private_term_never_reaches_the_model(tmp_path, monkeypatch):
    from src.ai import privacy
    monkeypatch.setattr(privacy, "terms", lambda project: ["Plantation colonies"])
    w = Writer()
    _owner, host, _p, _ch = _start(tmp_path, writer=w)
    _all(host)
    assert not any("Plantation colonies" in pr for pr in w.prompts)


# ── Long beats ───────────────────────────────────────────────────────────

LONG = ("Samuel continues about his day until he gets another maintenance call from the same "
        "man whose water heater went out. He is angry, the water heater hasn't arrived. Samuel "
        "points out that it takes time for something new to arrive. He fills in a purchase "
        "order as the man yells. On his way home that afternoon, he sees a group of people "
        "going into the forest that Neely owns.")


def test_a_long_beat_is_found_with_its_reasons_and_its_parts():
    longs = bs.long_beats([{"text": "The call", "description": LONG},
                           {"text": "Short", "description": "He wakes up in the trailer."}])
    assert [lb.index for lb in longs] == [0]
    lb = longs[0]
    assert "moves in time or place" in lb.words() and "5 sentences" in lb.words()
    assert lb.parts[0]["text"] == "The call"
    assert lb.parts[-1]["description"].startswith("On his way home that afternoon")
    assert 2 <= len(lb.parts) <= bs.MOST_PARTS
    assert " ".join(p["description"] for p in lb.parts) == " ".join(LONG.split())


def test_short_beats_and_notes_are_not_long():
    assert bs.reasons({"text": "a", "description": "He hears a groan. The Alpha is behind him."}) \
        == []
    assert bs.split({"text": "a", "description": "One thing happens."}) == \
        [{"text": "a", "description": "One thing happens."}]


def test_long_beats_are_offered_split_before_writing(tmp_path):
    p, ch = _project(tmp_path)
    ch.planning.events[1].description = LONG
    host = Host(p, open_chapter=ch)
    owner = Owner()
    dc.route_host(owner, host, "write the chapter")
    _rec(host)
    lead, opts = host.offered[-1]
    assert [w for w, _f in opts] == list(bu.LINKS_LONG)
    assert "Beat 2, “Mr. Riach tends him”" in lead
    host.click("Split them")
    host.click("Write the rest without asking")
    titles = [e.text for e in sorted(ch.planning.events, key=lambda e: e.order)]
    assert len(titles) > 4 and titles[0] == "He wakes bound in the hold"
    assert any(t.startswith("On his way home") for t in titles)
    assert host.said[-1].startswith("Chapter 7 is written:")


def test_split_beat_n_typed(tmp_path):
    p, ch = _project(tmp_path)
    ch.planning.events[1].description = LONG
    host = Host(p, open_chapter=ch)
    assert dc.route_host(Owner(), host, "split beat 2")
    assert host.said[-1].startswith("Beat 2 is now ")
    assert len(ch.planning.events) > 4
    assert dc.route_host(Owner(), host, "split beat 1")
    assert "nowhere to split" in host.said[-1]
    assert dc.route_host(Owner(), host, "split beat 40")
    assert "there is no beat 40" in host.said[-1]


def test_which_beats_are_too_long(tmp_path):
    p, ch = _project(tmp_path)
    host = Host(p, open_chapter=ch)
    assert dc.route_host(Owner(), host, "which beats are too long?")
    assert host.said[-1] == "No beat looks too long for one request."
    ch.planning.events[2].description = LONG
    dc.route_host(Owner(), host, "which beats are too long?")
    assert host.said[-1].startswith("Beat 3, ")


# ── Nothing changes unless used ──────────────────────────────────────────

def test_a_novel_that_never_used_it_saves_unchanged(tmp_path):
    p, ch = _project(tmp_path)
    before = p.model_dump_json(exclude={"updated_at"})
    host = Host(p, open_chapter=ch)
    dc.route_host(Owner(), host, "write the chapter")       # offered only
    bs.long_beats(bs.beats_of(ch))
    bd.plan_beats(ch)
    assert p.model_dump_json(exclude={"updated_at"}) == before


def test_the_world_part_names_only_what_the_beat_names(tmp_path):
    p, _ch = _project(tmp_path)
    assert "Carolinas" in bd.world_part(p, "Bound for the Carolinas")
    assert bd.world_part(p, "He wakes in the dark.") == "" or \
        "Carolinas" not in bd.world_part(p, "He wakes in the dark.")
    assert "Plantation" not in bd.world_part(p, "Bound for the Carolinas",
                                             private=["Plantation colonies"])


# ── Into the open editor ─────────────────────────────────────────────────

class _Editor:
    """The chapter editor's part the lander uses."""

    def __init__(self, chapter, text=""):
        from PyQt6.QtWidgets import QTextEdit
        self.chapter = chapter
        self.editor = QTextEdit()
        self.editor.setPlainText(text)
        self.saved = 0

    def save_to_model(self):
        self.chapter.content = self.editor.toPlainText()
        self.saved += 1


class _Window:
    def __init__(self):
        self.changed, self.snapshots = 0, []

    def _on_content_changed(self):
        self.changed += 1

    def _snapshot_chapter_as_draft(self, chapter):
        self.snapshots.append(chapter.content)


def test_beats_go_into_the_open_editor_and_undo_all_takes_them_out(app, tmp_path):
    p, ch = _project(tmp_path)
    ce, mw = _Editor(ch, "The writer's opening."), _Window()
    lander = bu.EditorLander(mw, ce, ch, False, p)
    lander.add("Beat one's prose.")
    lander.add("Beat two's prose.")
    assert ce.editor.toPlainText() == "The writer's opening.\n\nBeat one's prose.\n\nBeat two's prose."
    assert ch.content == ce.editor.toPlainText() and mw.changed == 2
    lander.undo()
    assert ce.editor.toPlainText() == "The writer's opening."
    ce.editor.undo()                                     # Ctrl+Z takes the undo back
    assert "Beat two's prose." in ce.editor.toPlainText()
    ce.editor.deleteLater()


def test_start_fresh_in_the_editor_keeps_the_writers_text_first(app, tmp_path):
    p, ch = _project(tmp_path)
    ch.content = "The writer's opening."
    ce, mw = _Editor(ch, "The writer's opening."), _Window()
    lander = bu.EditorLander(mw, ce, ch, True, p)
    lander.add("Beat one's prose.")
    assert ce.editor.toPlainText() == "Beat one's prose."
    # A.61: the writer's text is its own draft, and the new one is in use
    assert [r.content for r in ch.revisions] == ["The writer's opening.", ""]
    assert ch.active_revision_number == 2
    lander.undo()
    assert ce.editor.toPlainText() == "The writer's opening."
    assert not ch.revisions and ch.content == "The writer's opening."
    ce.editor.deleteLater()


def test_a_beat_after_the_writer_opened_another_chapter_goes_into_its_own(app, tmp_path):
    p, ch = _project(tmp_path)
    other = p.manuscript.chapters[5]
    ce, mw = _Editor(ch), _Window()
    lander = bu.EditorLander(mw, ce, ch, False, p)
    lander.add("Beat one's prose.")
    ce.chapter = other                                    # the writer opened chapter 6
    lander.add("Beat two's prose.")
    assert "Beat two's prose." not in ce.editor.toPlainText()
    assert ch.content.endswith("Beat two's prose.")
    ce.editor.deleteLater()


def test_the_transitions_are_smoothed_in_the_open_editor_and_ctrl_z_takes_them_back(app, tmp_path):
    p, ch = _project(tmp_path)
    ce, mw = _Editor(ch), _Window()
    lander = bu.EditorLander(mw, ce, ch, False, p)
    lander.add("One.\n\nTwo ends.")
    lander.add("Three begins.\n\nFour.")
    text = lander.text()
    i = text.index("Two ends.")
    j = text.index("Three begins.") + len("Three begins.")
    back = lander.replace([(i, j, "Two ends, and three begins.")])
    assert ce.editor.toPlainText() == "One.\n\nTwo ends, and three begins.\n\nFour."
    assert ch.content == ce.editor.toPlainText()
    lander.replace(back)
    assert ce.editor.toPlainText() == text
    ce.editor.undo()                                     # Ctrl+Z: the smoothing again
    assert "Two ends, and three begins." in ce.editor.toPlainText()
    ce.editor.deleteLater()

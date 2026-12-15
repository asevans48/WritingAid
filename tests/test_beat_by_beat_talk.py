"""A.55 (6 Dec, the writer's answers to A.54): written before the code.

"we would keep one final version per beat. the chat should ask questions
on each beat to help it write instead of offering three versions in chat.
the offer should suggest a chapter length with a recommendation. the user
can accept the length or provide their own. termination should be as
natural as possible. … users may ask the tool to improve transitions
between beats but we should try to ensure these are as good as possible"

Fake models only; the made-up project of tests/drafting_project.py."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402
from test_draft_chat import Host  # noqa: E402
from test_draft_engine import Writer  # noqa: E402

from src.ai import beat_draft as bd, beat_questions as bq, beat_seams as seams  # noqa: E402
from src.ui import beat_draft_ui as bu, draft_chat as dc  # noqa: E402


class Owner:
    pass


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path):
    p = dp.build(tmp_path)
    return p, p.manuscript.chapters[6]


def _offer(tmp_path, writer=None, plot=None):
    p, ch = _project(tmp_path)
    host = Host(p, open_chapter=ch, writer=writer or Writer())
    if plot is not None:
        host.plot = plot
    owner = Owner()
    assert dc.route_host(owner, host, "write the chapter")
    return owner, host, p, ch


def _beat_prompts(w):
    return [pr for pr in w.prompts if "<- WRITE THIS" in pr]


# ── The length: recommended, accepted or the writer's own ────────────────

def test_the_length_is_recommended_from_the_writers_own_chapters(tmp_path):
    p, ch = _project(tmp_path)
    words, why = bd.suggest_length(p, ch, bd.plan_beats(ch))
    lengths = sorted(len(c.content.split()) for c in p.manuscript.chapters if c.content.strip())
    mid = lengths[len(lengths) // 2]
    assert abs(words - mid) <= 100 and words % 100 == 0
    assert f"{lengths[0]:,}" in why and f"{lengths[-1]:,}" in why


def test_with_no_other_chapters_the_length_comes_from_the_beats(tmp_path):
    p, ch = _project(tmp_path)
    for c in p.manuscript.chapters:
        if c is not ch:
            c.content = ""
    words, why = bd.suggest_length(p, ch, bd.plan_beats(ch))
    assert 1500 <= words <= 6000 and "4 beats" in why


@pytest.mark.parametrize("text, words", [
    ("2500", 2500), ("about 4,000 words", 4000), ("3k", 3000), ("make it 3500 words please", 3500),
    ("2.5k words", 2500), ("hello", None), ("50", None), ("90000", None)])
def test_a_length_typed_is_read(text, words):
    assert bd.parse_length(text) == words


def test_the_offer_recommends_a_length_and_takes_it(tmp_path):
    owner, host, p, ch = _offer(tmp_path)
    lead, opts = host.offered[-1]
    labels = [x for x, _f in opts]
    rec = labels[0]
    assert rec.startswith("Write about ") and rec.endswith(" words")
    assert labels[1:] == ["Another length", "Talk it through first", "Not now"]
    assert "Recommended" in lead
    want = int(rec.split()[2].replace(",", ""))
    host.click(rec)
    w = bu._runs(owner)[host.chat_id]
    assert abs(sum(b["words"] for b in w.beats) - want) <= want * 0.1


def test_the_writer_gives_their_own_length(tmp_path):
    owner, host, p, ch = _offer(tmp_path)
    host.click("Another length")
    assert "How many words" in host.said[-1]
    assert dc.route_host(owner, host, "about 4,000 words")
    w = bu._runs(owner)[host.chat_id]
    assert abs(sum(b["words"] for b in w.beats) - 4000) <= 400


def test_a_length_typed_to_the_offer_is_taken(tmp_path):
    owner, host, p, ch = _offer(tmp_path)
    assert dc.route_host(owner, host, "2500 words")
    w = bu._runs(owner)[host.chat_id]
    assert abs(sum(b["words"] for b in w.beats) - 2500) <= 250


# ── Questions on each beat, one version each ─────────────────────────────

def test_the_chat_asks_about_each_beat_before_writing_it(tmp_path):
    w = Writer()
    owner, host, p, ch = _offer(tmp_path, writer=w)
    host.click(host.offered[-1][1][0][0])                    # the recommended length
    lead, opts = host.offered[-1]
    assert lead.startswith("Beat 1 of 4: “He wakes bound in the hold”")
    qs = [ln for ln in lead.split("\n") if ln.strip().endswith("?")]
    assert 1 <= len(qs) <= bq.MOST
    assert [x for x, _f in opts] == ["Write it", "Write the rest without asking"]
    assert ch.content == "" and not _beat_prompts(w)        # nothing written before the answer
    assert dc.route_host(owner, host, "He should be terrified but too proud to cry out.")
    first = _beat_prompts(w)[0]
    assert "THE WRITER'S ANSWERS FOR THIS BEAT" in first
    assert "too proud to cry out" in first
    assert ch.content.strip()                                # beat 1 is in the chapter
    assert host.offered[-1][0].startswith("Beat 2 of 4:")    # and beat 2 is asked about


def test_write_it_without_answering_and_the_rest_without_asking(tmp_path):
    w = Writer()
    owner, host, p, ch = _offer(tmp_path, writer=w)
    host.click(host.offered[-1][1][0][0])
    host.click("Write it")
    assert "THE WRITER'S ANSWERS FOR THIS BEAT" not in _beat_prompts(w)[0]
    assert host.offered[-1][0].startswith("Beat 2 of 4:")
    host.click("Write the rest without asking")
    assert len(_beat_prompts(w)) == 4                        # one version a beat
    assert host.said[-1].startswith("Chapter 7 is written: 4 beats,") or \
        any(s.startswith("Chapter 7 is written: 4 beats,") for s in host.said[-2:])


def test_stop_while_a_beat_is_asked_about(tmp_path):
    owner, host, p, ch = _offer(tmp_path)
    host.click(host.offered[-1][1][0][0])
    assert dc.route_host(owner, host, "stop")
    assert "Stopped" in host.said[-1] and ch.content == ""
    assert dc.route_host(owner, host, "go on")
    assert host.offered[-1][0].startswith("Beat 1 of 4:")


def test_the_rules_ask_what_the_beat_leaves_open_and_how_the_chapter_ends():
    open_beat = {"text": "A meeting", "description": "They meet.", "people": [], "place": "",
                 "outcome": ""}
    qs = bq.rules(open_beat, 0, 4)
    assert 1 <= len(qs) <= bq.MOST and all(q.endswith("?") for q in qs)
    last = bq.rules(open_beat, 3, 4)
    assert any("chapter end" in q for q in last)
    full = {"text": "A meeting", "description": "They meet.", "people": ["Ada"],
            "place": "the library", "outcome": "Ada knows"}
    assert not any("Where" in q for q in bq.rules(full, 1, 4))


class Asker:
    """A Plot model that asks its own questions."""

    def __init__(self, reply):
        self.reply, self.prompts = reply, []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        return self.reply


def test_a_plot_model_asks_its_own_questions_and_a_bad_reply_falls_back():
    beat = {"text": "Mr. Riach tends him", "description": "Riach dresses his head.",
            "people": ["David Balfour", "Mr. Riach"], "place": "The brig Covenant"}
    good = Asker(json.dumps({"questions": ["Is Riach kind, or kind only when sober?",
                                           "Does David trust him by the end?", "A third?"]}))
    qs = bq.ask(good, beat, 1, 4, context="The outline …")
    assert qs == ["Is Riach kind, or kind only when sober?", "Does David trust him by the end?"]
    bad = Asker("I think the beat is fine.")
    assert bq.ask(bad, beat, 1, 4) == bq.rules(beat, 1, 4)
    assert bq.ask(None, beat, 1, 4) == bq.rules(beat, 1, 4)


def test_private_words_never_reach_the_question_model():
    beat = {"text": "The ledger", "description": "Ada reads Mr. Hale's ledger.", "people": [],
            "place": ""}
    m = Asker(json.dumps({"questions": ["What does the ledger show?"]}))
    bq.ask(m, beat, 0, 3, private=["Mr. Hale"])
    assert "Mr. Hale" not in m.prompts[0]


# ── Each beat begins and ends as naturally as it can ─────────────────────

def test_each_request_says_how_to_begin_and_end_and_the_last_ends_the_chapter(tmp_path):
    w = Writer()
    owner, host, p, ch = _offer(tmp_path, writer=w)
    host.click(host.offered[-1][1][0][0])
    host.click("Write the rest without asking")
    prompts = _beat_prompts(w)
    assert all("HOW THIS BEAT BEGINS AND ENDS" in pr for pr in prompts)
    assert "Begin where the last words leave off" in prompts[1]
    assert "the chapter's last beat" in prompts[-1] and "the chapter's last beat" not in prompts[0]


def test_a_beat_that_repeats_the_last_line_loses_the_repeat():
    before = "He lay in the dark of the hold. The ship rolled under him and he was sick."
    text = ("The ship rolled under him and he was sick. A lantern swung into view. "
            "Mr. Riach knelt by him.")
    assert bd.tidy(text, before) == "A lantern swung into view. Mr. Riach knelt by him."
    assert bd.tidy("A lantern swung into view.", before) == "A lantern swung into view."


@pytest.mark.parametrize("ending, summary", [
    ("And so, he knew that nothing would ever be the same again.", True),
    ("Little did he know what the Carolinas held.", True),
    ("It was the beginning of a new life, for better or worse.", True),
    ("“Sleep,” Riach said, and blew out the lantern.", False),
    ("The hatch closed over him.", False)])
def test_a_summary_ending_is_found(ending, summary):
    assert bd.summary_ending("He lay still. " + ending) is summary


def test_a_summary_ending_is_mended_or_cut(tmp_path):
    class Summing(Writer):
        def generate_text(self, prompt, system_prompt="", **kw):
            if "<- WRITE THIS" in prompt:
                self.prompts.append(prompt)
                return ("He lay in the dark. Riach came down with a lantern.\n\n"
                        "And so, he knew that nothing would ever be the same again.")
            if "THE LAST PARAGRAPH" in prompt:
                self.prompts.append(prompt)
                return "Riach set the lantern down and did not look at him."
            if "Rewrite this one sentence" in prompt:      # X.12: sharpen has its own
                return ""                                   # system; it changes nothing here
            return super().generate_text(prompt, system_prompt, **kw)
    p, ch = _project(tmp_path)
    run = bd.Run(p, ch, Summing(), tier="mid")
    text = run.write(0)
    assert "nothing would ever be the same" not in text
    assert text.endswith("Riach set the lantern down and did not look at him.")


# ── Transitions between beats ────────────────────────────────────────────

BEATS = ["He woke in the dark.\n\nThe hold stank of tar. He could not move his hands.",
         "A lantern came down the ladder.\n\nRiach knelt and looked at his head. “You'll live,” "
         "he said.",
         "Later Riach told him where the brig was bound.\n\n“The Carolinas,” he said."]


def test_the_seams_are_found_where_the_beats_meet():
    text = "\n\n".join(BEATS)
    found = seams.find(text, BEATS)
    assert len(found) == 2
    s = found[0]
    assert text[s.start:s.end] == "The hold stank of tar. He could not move his hands.\n\n" \
                                  "A lantern came down the ladder."


def test_a_seam_the_writer_changed_is_left_alone():
    text = "\n\n".join(BEATS).replace("A lantern came down the ladder.",
                                      "Footsteps on the ladder; then a lantern.")
    assert len(seams.find(text, BEATS)) == 1


class Smoother:
    def __init__(self, reply):
        self.reply, self.prompts = reply, []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        return self.reply


def test_a_seam_is_smoothed_keeping_every_name_and_line_of_dialogue():
    text = "\n\n".join(BEATS)
    s = seams.find(text, BEATS)[1]
    good = Smoother("Riach knelt and looked at his head. “You'll live,” he said. Only later, "
                    "when the lantern burned low, did he say where the brig was bound.")
    assert seams.smooth(good, s, "") is not None
    lost = Smoother("He looked at the boy and said nothing, and later told him where they "
                    "were going.")
    assert seams.smooth(lost, s, "") is None                 # Riach and the line are gone
    assert seams.smooth(Smoother(""), s, "") is None


def test_improve_the_transitions_after_a_run_and_undo(tmp_path):
    w = Writer()
    owner, host, p, ch = _offer(tmp_path, writer=w)
    host.click(host.offered[-1][1][0][0])
    host.click("Write the rest without asking")
    before = ch.content
    count = {"n": 0}
    real = w.generate_text

    def smooth(prompt, system_prompt="", **kw):
        if "THE JOIN:" in prompt:
            count["n"] += 1
            join = prompt.split("THE JOIN:\n", 1)[1].split("\n\nWrite the join", 1)[0]
            return " ".join(join.split())                       # the two paragraphs as one
        return real(prompt, system_prompt, **kw)
    w.generate_text = smooth
    assert dc.route_host(owner, host, "improve the transitions between beats")
    assert count["n"] == 3                                       # three joins in four beats
    assert host.said[-1].startswith("Smoothed 3 of 3 transitions")
    assert ch.content != before and len(ch.content.split()) == len(before.split())
    host.click("Undo the transitions")
    assert ch.content == before


def test_improve_the_transitions_with_no_model_says_so(tmp_path):
    p, ch = _project(tmp_path)
    host = Host(p, open_chapter=ch)
    host.writer = None
    assert dc.route_host(Owner(), host, "improve the transitions between beats")
    assert "model" in host.said[-1]
    host.writer = Writer()                       # nothing written here, beats not named:
    assert not bu.route_open(Owner(), host, "improve the transitions")   # the general chat's


def test_two_questions_in_one_string_are_two():
    m = Asker(json.dumps({"questions": ["What does Riach say? How does David take it?"]}))
    assert bq.ask(m, {"text": "x", "description": "y"}, 0, 3) == \
        ["What does Riach say?", "How does David take it?"]


def test_a_sentence_is_not_cut_after_mr():
    assert bd._sentences("The silence after Mr. Riach left was heavy. He sat.") == \
        ["The silence after Mr. Riach left was heavy.", "He sat."]


# ── 6 Dec, the writer's report: answers taken by the routes before ──────
# "the next beats never write. answering also questions posed by the AI
# also leads to responses claiming the passage could not be found"

class _Win:
    """A window as the routes see it: the active chat and the project."""

    def __init__(self, owner, host):
        self.__dict__.update(owner.__dict__)
        self.current_project = host.project
        self._chats = type("C", (), {"active_id": host.chat_id})()


ANSWERS_THAT_LOOK_LIKE_A_PASSAGE = [
    "End on a line of dialogue, Riach's, at the opening of the hatch.",
    "The ending should be quiet: “Sleep,” he says.",
    "He should think “I will not cry out” and count the rats instead.",
]


@pytest.mark.parametrize("answer", ANSWERS_THAT_LOOK_LIKE_A_PASSAGE)
def test_an_answer_to_a_beats_question_is_the_beats_not_a_passages(tmp_path, answer):
    from src.ai import passage_ref as pr
    owner, host, p, ch = _offer(tmp_path)
    host.click(host.offered[-1][1][0][0])
    assert host.offered[-1][0].startswith("Beat 1 of 4:")
    assert pr.about_a_piece(answer, in_hand=True)             # what the passage route saw
    win = _Win(owner, host)
    assert bu.holds(win, answer)                              # now the beat's, first
    win._chats.active_id = "another chat"
    assert not bu.holds(win, answer)


def test_what_the_beats_do_not_wait_for_goes_on_to_the_other_routes(tmp_path):
    owner, host, p, ch = _offer(tmp_path)
    win = _Win(owner, host)
    assert not bu.holds(win, "rewrite the opening paragraph")   # the offer waits for a length
    assert bu.holds(win, "3000 words")
    host.click(host.offered[-1][1][0][0])
    assert dc.route_host(owner, host, "stop")
    assert not bu.holds(win, "rewrite the opening paragraph")   # stopped: only "go on"
    assert bu.holds(win, "go on")
    assert not bu.holds(_Win(Owner(), host), "go on")         # nothing written here


@pytest.mark.parametrize("module", ["passage_hand", "plan_told_ui", "story_so_far_ui"])
def test_the_routes_before_the_drafting_chat_step_aside(monkeypatch, module):
    import importlib
    mod = importlib.import_module(f"src.ui.{module}")
    monkeypatch.setattr(bu, "holds", lambda mw, message: True)
    touched = []

    class Spy:
        def __getattr__(self, name):
            touched.append(name)
            raise AssertionError(name)
    fn = getattr(mod, "at_send", None) or mod.route
    assert fn(Spy(), "Lets plan this chapter. He wakes in the hold.", "general") is False
    assert touched == []


class _Window:
    """The main window's chat as far as the routes go: the same order as
    ``MainWindow._handle_chat_message``, a real chapter editor."""

    def __init__(self, ce, project):
        from test_passage_changes import Chat
        self.manuscript_editor = type("M", (), {"current_chapter_editor": ce})()
        self.current_project = project
        self.chat_widget = Chat()
        self._chats = type("C", (), {"active_id": "chat1"})()
        self._story_project_path = "x"
        self.general = []

    def statusBar(self):
        return type("S", (), {"showMessage": lambda *a: None})()

    def _on_content_changed(self):
        pass

    def _snapshot_chapter_as_draft(self, chapter):
        pass

    def send(self, message, mode="general"):
        from src.ui import (draft_chat, passage_chat, passage_hand, plan_told_ui, revise_chat,
                            story_so_far_ui)
        for route in (passage_hand.at_send, plan_told_ui.route, story_so_far_ui.route,
                      draft_chat.route, revise_chat.route, passage_chat.route):
            if route(self, message, mode):
                return route.__module__
        self.general.append(message)
        return "general"

    def click(self, k=0):
        from src.ui import chat_confirm
        i = len(chat_confirm._pending(self.chat_widget)) - 1
        chat_confirm.on_link(self.chat_widget, f"{chat_confirm.SCHEME}{i}:{k}")

    def last_links(self):
        from src.ui import chat_confirm
        return chat_confirm._pending(self.chat_widget)[-1]["words"]


def test_in_the_window_every_beat_takes_its_answer_and_writes(app, tmp_path, monkeypatch):
    from src.ai import task_model
    from src.ui import draft_worker, passage_hand
    from src.ui.manuscript_editor import ChapterEditor
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    p, ch = _project(tmp_path)
    ce = ChapterEditor(ch, project=p)
    w = Writer()
    plot = Asker(json.dumps({"questions": ["How should it end: an image or a line of dialogue?"]}))
    monkeypatch.setattr(task_model, "for_task",
                        lambda task: {"rephrase": w, "plot": plot}.get(task))
    monkeypatch.setattr(draft_worker, "run", lambda mw, fn, done: done(fn()))
    mw = _Window(ce, p)
    try:
        assert mw.send("write the chapter") == "src.ui.draft_chat"
        assert mw.last_links()[0].startswith("Write about ")
        mw.click(0)
        for k, answer in enumerate(ANSWERS_THAT_LOOK_LIKE_A_PASSAGE + [
                "Close on the image of the forecastle lamp."]):
            assert mw.last_links() == ["Write it", "Write the rest without asking"], k
            assert mw.send(answer) == "src.ui.draft_chat", (k, answer)
        prompts = _beat_prompts(w)
        assert len(prompts) == 4                                  # every beat wrote
        assert all("THE WRITER'S ANSWERS FOR THIS BEAT" in pr for pr in prompts)
        assert "at the opening of the hatch" in prompts[0]
        assert len([x for x in ce.editor.toPlainText().split("\n\n") if x.strip()]) >= 4
        assert any(s.startswith("Chapter 7 is written: 4 beats,")
                   for s in mw.chat_widget.said) or \
            "Undo all" in mw.last_links()
        assert mw.general == []
        # with nothing waiting, the same words are the passage route's again
        assert not bu.holds(mw, ANSWERS_THAT_LOOK_LIKE_A_PASSAGE[0])
    finally:
        passage_hand.let_go(mw)
        ce.close()
        ce.deleteLater()


@pytest.mark.parametrize("fixed", [True, False])
def test_an_answer_the_passage_route_is_unsure_of_still_writes_the_beat(app, tmp_path,
                                                                        monkeypatch, fixed):
    """The writer's case: with the chapter holding text, an answer that
    describes people and a place read to the passage route as a passage it
    was not sure of, so it asked which, kept the message, and the beat never
    wrote. Without ``holds`` (``fixed`` False) the old fault is shown."""
    from src.ai import passage_ref as pr, task_model
    from src.ui import draft_worker, passage_hand
    from src.ui.manuscript_editor import ChapterEditor
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    p, ch = _project(tmp_path)
    ce = ChapterEditor(ch, project=p)
    w = Writer()
    monkeypatch.setattr(task_model, "for_task", lambda task: {"rephrase": w}.get(task))
    monkeypatch.setattr(draft_worker, "run", lambda mw, fn, done: done(fn()))
    monkeypatch.setattr(passage_hand, "_chat_llm", lambda mw: None)
    unsure = pr.Ref(how="described", sure=False, text="x", choices=[
        pr.Ref(start=0, end=5, text="one", how="described", label="paragraph 1"),
        pr.Ref(start=6, end=9, text="two", how="described", label="paragraph 2")])
    if not fixed:
        monkeypatch.setattr(bu, "holds", lambda mw, m: False)
    mw = _Window(ce, p)
    try:
        assert mw.send("write the chapter") == "src.ui.draft_chat"
        mw.click(0)
        mw.click(0)                                            # Write it: beat 1 is in
        assert len(_beat_prompts(w)) == 1 and ce.editor.toPlainText().strip()
        monkeypatch.setattr(pr, "about_a_piece", lambda m, **k: True)
        monkeypatch.setattr(pr, "resolve", lambda *a, **k: unsure)
        answer = ("The woman mentions that it is great to have her own water hookup but "
                  "her pipes barely work. Samuel says Danny is not available.")
        took = mw.send(answer)
        if fixed:
            assert took == "src.ui.draft_chat"
            assert answer[:40] in _beat_prompts(w)[1]          # beat 2 wrote with it
        else:
            assert took == "src.ui.passage_hand"               # the fault as reported
            assert len(_beat_prompts(w)) == 1
    finally:
        passage_hand.let_go(mw)
        ce.close()
        ce.deleteLater()


@pytest.mark.parametrize("message", [
    "given the chapter outline, please write the chapter",      # the writer's, 6 Dec
    "Given the outline, please write the chapter.",
    "given the outline for this chapter, please write it"])
def test_the_writers_request_reaches_the_beats_not_the_general_chat(app, tmp_path, monkeypatch,
                                                                    message):
    from src.ai import task_model
    from src.ui import draft_worker, passage_hand
    from src.ui.manuscript_editor import ChapterEditor
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    p, ch = _project(tmp_path)
    ce = ChapterEditor(ch, project=p)
    monkeypatch.setattr(task_model, "for_task", lambda task: {"rephrase": Writer()}.get(task))
    monkeypatch.setattr(draft_worker, "run", lambda mw, fn, done: done(fn()))
    mw = _Window(ce, p)
    try:
        assert mw.send(message) == "src.ui.draft_chat"
        assert mw.last_links()[0].startswith("Write about ") and mw.general == []
    finally:
        passage_hand.let_go(mw)
        ce.close()
        ce.deleteLater()

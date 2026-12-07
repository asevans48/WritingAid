"""A.24 (4 Dec): drafting through the chat, end to end on a stand-in window.
Fake models only."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402
from test_draft_engine import Writer  # noqa: E402

from src.ai import draft_intent as di  # noqa: E402
from src.ui import draft_chat as dc  # noqa: E402


GOOD_IDEA = {"kind": "subtext", "text": "Ransome boasts of life aboard while hiding the "
             "scars on his arms; David sees them only when he is moved forward.",
             "rests_on": "Ransome", "serves": "the payoff"}
BEATS = {"beats": [
    {"title": "He wakes bound in the hold", "happens": "Dark and pain; he is at sea.",
     "who": ["David Balfour"], "where": "The brig Covenant", "work": "setup", "words": 250},
    {"title": "Mr. Riach tends him", "happens": "Riach dresses his head.",
     "who": ["David Balfour", "Mr. Riach"], "where": "The brig Covenant",
     "work": "complicates", "words": 250},
    {"title": "Bound for the Carolinas", "happens": "Mr. Riach tells him the brig is bound for "
     "the Carolinas and what becomes of boys sold there.", "who": ["David Balfour",
     "Mr. Riach"], "where": "The brig Covenant", "work": "delivers", "payoff": True,
     "outcome": "David knows he was sold and is bound for slavery in the Carolinas",
     "words": 250}]}


class Plot:
    def __init__(self):
        self.prompts = []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        if "You offer a writer ideas" in system_prompt:
            return json.dumps({"ideas": [GOOD_IDEA]})
        if "You outline one chapter" in system_prompt:
            return json.dumps(BEATS)
        return ""


class Host(dc.Host):
    def __init__(self, project, chat_id="chat1", open_chapter=None, writer=None, book=None):
        self.project, self.chat_id, self.open_chapter = project, chat_id, open_chapter
        self.said, self.offered = [], []
        self.plot, self.writer, self.book = Plot(), writer or Writer(), book
        self.applied = []
        self.windows = []

    def say(self, text):
        self.said.append(text)

    def links(self, lead, options):
        self.offered.append((lead, list(options)))
        if lead:
            self.said.append(lead)

    def llm(self, task):
        return {"plot": self.plot, "rephrase": self.writer, "book": self.book}.get(task)

    def apply(self, tag, data):
        from src.ai import chat_reach, plan_changes
        ch, _ = plan_changes.target(self.project, self.open_chapter, data)
        change = chat_reach.update_chapter_plan(ch, data)
        self.applied.append((tag, data))
        return change.note

    def background(self, fn, done):
        done(fn())

    def progress(self, words):
        pass

    def open_beat_window(self, flow, beat, versions):
        self.windows.append(beat)
        flow.window_versions[beat] = versions
        flow.accept_beat(beat, versions[-1].text)

    def land(self, chapter, text):
        from src.ai import draft_engine
        draft_engine.land(self.project, chapter, text)
        return "landed"

    # ── for the tests ──
    def labels(self):
        return [w for _lead, opts in self.offered for w, _fn in opts]

    def click(self, label):
        """Follow a link: as in the chat, each question is answered once."""
        for k in range(len(self.offered) - 1, -1, -1):
            for w, fn in self.offered[k][1]:
                if w == label:
                    del self.offered[k]
                    words = fn()
                    if words:
                        self.said.append(words)
                    return words
        raise AssertionError(f"no link {label!r} in {self.labels()}")


def _project(tmp_path):
    p = dp.build(tmp_path)
    return p, p.manuscript.chapters[6]


def _answer_until_done(owner, host):
    flow = dc._flows(owner)[host.chat_id]
    replies = ["1. David goes from trusting his uncle's word to knowing he was sold to the ship "
               "and is bound for slavery in the Carolinas\n2. Mr. Riach tells him the brig is "
               "bound for the Carolinas and what becomes of boys sold there",
               "go on"]
    for r in replies:
        if flow.awaiting != "answers":
            break
        assert dc.route_host(owner, host, r)
    for _ in range(6):
        if flow.awaiting != "answers":
            break
        assert dc.route_host(owner, host, "go on")
    return flow


class Owner:
    pass


def test_the_whole_flow_end_to_end(tmp_path):
    p, ch = _project(tmp_path)
    owner, host = Owner(), None
    host = Host(p)
    assert dc.route_host(owner, host, "draft chapter 7 with me")
    assert "Start" in host.labels() and "Not now" in host.labels()
    host.click("Start")
    assert any("What I know for chapter 7" in s for s in host.said)
    while "Go on anyway" in host.labels() and not dc._flows(owner)[host.chat_id].awaiting:
        host.click("Go on anyway")
    flow = _answer_until_done(owner, host)
    if "Keep it" in host.labels():
        host.click("Keep it")
    if "Save to the project" in host.labels():
        host.click("Not now")
    assert "Yes" in host.labels()
    assert not host.writer.prompts                       # no prose before Write it
    host.click("Yes")
    host.click("Use 1")
    if "Leave them" in host.labels():
        host.click("Leave them")
    assert "Use this outline" in host.labels()
    assert not host.writer.prompts
    host.click("Use this outline")
    assert [e.text for e in ch.planning.events] == [b["title"] for b in BEATS["beats"]]
    assert any("What I am about to write" in s for s in host.said)
    assert "Write it" in host.labels() and not host.writer.prompts
    host.click("I'll choose each beat")
    host.click("Write it")
    assert host.writer.prompts and host.windows == [0, 1, 2]
    assert any(s.startswith("Written:") for s in host.said)
    assert "continuity read was skipped" in "\n".join(host.said)
    host.click("Put it in the chapter")
    assert ch.content.strip()
    assert flow.session.stage == "done"
    assert any(d.get("provenance") for d in flow.session.drafts)
    # The writer's take went in the prompt for the outline only once taken.
    assert "Ransome boasts" in host.plot.prompts[-1] or any(
        "IDEAS THE WRITER TOOK" in x for x in host.plot.prompts)


def test_not_now_changes_nothing(tmp_path):
    p, ch = _project(tmp_path)
    owner, host = Owner(), Host(p)
    dc.route_host(owner, host, "outline chapter 7 with me")
    host.click("Not now")
    assert not dc._flows(owner)
    from src.ai import draft_session
    assert not draft_session.path_for(p.project_path).exists()


def test_outline_only_ends_at_the_outline(tmp_path):
    p, ch = _project(tmp_path)
    owner, host = Owner(), Host(p)
    dc.route_host(owner, host, "outline chapter 7 with me")
    host.click("Start")
    while "Go on anyway" in host.labels() and not dc._flows(owner)[host.chat_id].awaiting:
        host.click("Go on anyway")
    flow = _answer_until_done(owner, host)
    if "Keep it" in host.labels():
        host.click("Keep it")
    if "Save to the project" in host.labels():
        host.click("Not now")
    host.click("No")
    host.click("Use this outline")
    assert flow.session.stage == "done" and "Write it" not in host.labels()
    assert not host.writer.prompts


def test_a_side_question_is_answered_as_usual(tmp_path):
    p, ch = _project(tmp_path)
    owner, host = Owner(), Host(p)
    dc.route_host(owner, host, "draft chapter 7")
    host.click("Talk it through first")         # 6 Dec: beats in the plan offer beat by beat
    while "Go on anyway" in host.labels() and not dc._flows(owner)[host.chat_id].awaiting:
        host.click("Go on anyway")
    flow = dc._flows(owner)[host.chat_id]
    assert flow.awaiting == "answers"
    assert not dc.route_host(owner, host, "What colour are Ebenezer's eyes in chapter 2?")
    assert "waits" in host.said[-1] and flow.awaiting == "answers"


def test_resuming_after_the_app_closed(tmp_path):
    p, ch = _project(tmp_path)
    owner, host = Owner(), Host(p)
    dc.route_host(owner, host, "draft chapter 7")
    host.click("Talk it through first")         # 6 Dec: beats in the plan offer beat by beat
    while "Go on anyway" in host.labels() and not dc._flows(owner)[host.chat_id].awaiting:
        host.click("Go on anyway")
    _answer_until_done(owner, host)
    stage = dc._flows(owner)[host.chat_id].session.stage
    # A new window: nothing in memory; the session is on disk.
    owner2, host2 = Owner(), Host(p)
    assert dc.route_host(owner2, host2, "go on")
    assert any("We were working on chapter 7" in s for s in host2.said)
    assert dc._flows(owner2)["chat1"].session.stage in (stage, "ideas", "outline")


def test_stop_ends_the_session(tmp_path):
    p, ch = _project(tmp_path)
    owner, host = Owner(), Host(p)
    dc.route_host(owner, host, "draft chapter 7")
    host.click("Talk it through first")         # 6 Dec: beats in the plan offer beat by beat
    assert dc.route_host(owner, host, "stop")
    assert "Stopped the session" in host.said[-1]
    assert not dc.route_host(owner, host, "hello there")


def test_a_message_that_is_not_a_request_is_left_alone(tmp_path):
    p, ch = _project(tmp_path)
    owner, host = Owner(), Host(p)
    assert not dc.route_host(owner, host, "How do I outline a chapter?")
    assert not host.said and not host.offered


# ── The intent ─────────────────────────────────────────────────────────

def test_requests_that_start_a_session():
    for text, target, ref in [
            ("draft chapter 7", "chapter_draft", "7"),
            ("Draft chapter seven for me", "chapter_draft", "7"),
            ("write the next chapter for me", "chapter_draft", "next"),
            ("outline chapter 3 with me", "chapter_outline", "3"),
            ("Let's outline this chapter", "chapter_outline", "this"),
            ("can you draft chapter 2?", "chapter_draft", "2"),
            ("please write the third chapter", "chapter_draft", "3"),
            ("help me plan chapter 12", "chapter_outline", "12"),
            ("outline the rest of the story", "story_outline", "")]:
        got = di.detect(text)
        assert got is not None, text
        assert (got["target"], got["chapter"]) == (target, ref), text


def test_what_is_not_a_request():
    for text in ["How do I outline a chapter?", "what should chapter 7 be about?",
                 "can you draft chapters?", "don't write chapter 7 yet",
                 "write chapter 7's summary", "redo the outline for this chapter from the text",
                 "outline this chapter from the text", "I wrote chapter 7 yesterday",
                 "The draft of chapter 7 is too long", "write a poem"]:
        assert di.detect(text) is None, text


def test_nothing_new_in_the_suggestions_or_the_screens():
    root = Path(__file__).resolve().parent.parent
    for f in ("src/ui/chat_widget.py", "src/ai/chat_reach.py"):
        text = (root / f).read_text(encoding="utf-8").lower()
        assert "draft chapter" not in text and "outline chapter 3 with me" not in text, f


def test_chat_confirm_choices_follow_once():
    from src.ui import chat_confirm

    class Chat:
        def __init__(self):
            self.msgs = []

        def add_message(self, who, text):
            self.msgs.append(text)
    c = Chat()
    hit = []
    chat_confirm._pending(c).append({"options": [lambda: hit.append(0) or "zero",
                                                 lambda: hit.append(1) or "one"],
                                     "done": False, "words": ["a", "b"]})
    assert chat_confirm.on_link(c, "confirm:0:1")
    assert hit == [1] and c.msgs == ["one"]
    chat_confirm.on_link(c, "confirm:0:0")
    assert hit == [1] and c.msgs[-1] == "That has been answered already."


def test_write_mode_keeps_its_own_flow():
    """A.11 (h): "write this chapter" typed in Write mode goes to Write mode."""
    class Window:
        pass
    assert dc.route(Window(), "write this chapter, keep it tense", "writer") is False

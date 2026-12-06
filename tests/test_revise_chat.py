"""A.34 (4 Dec): the revision in the chat, end to end on a stand-in host."""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402
from test_revise_engine import Good  # noqa: E402

from src.ai import revise_intent, revise_notes as rn, revise_session as rs  # noqa: E402
from src.ui import revise_chat as chat  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh():
    rs.forget_stores()
    yield
    rs.forget_stores()


class Owner:
    pass


class Stand(chat.Host):
    def __init__(self, project, chapter, *, writer=True, critic=True, report=None):
        self.project, self.open_chapter, self.chat_id = project, chapter, "c1"
        self.said, self.offered = [], []
        self._writer = Good() if writer else None
        self._critic = Good(reply="This passage needs the change.") if critic else None
        self.report = report
        self.reviewed = []
        self.drafting = False
        self.critiques = 0

    def say(self, text):
        if text:
            self.said.append(text)

    def links(self, lead, options):
        self.offered.append((lead, list(options)))

    def llm(self, task):
        return self._critic if task == "critique" else self._writer

    def background(self, fn, done):
        done(fn())

    def project_dir(self):
        return Path(self.project.project_path).parent

    def run_critique(self, chapter, done):
        self.critiques += 1
        done(self.report)
        return ""

    def readiness_notes(self, chapter):
        return []

    def open_review(self, chapter, session, number):
        self.reviewed.append(number)
        return "open"

    def draft_open(self, chapter):
        return self.drafting


def click(host, label):
    for lead, opts in reversed(host.offered):
        for words, fn in opts:
            if words == label:
                out = fn()
                if out:
                    host.say(out)
                return out
    raise AssertionError(f"no link {label!r} in {[o for _, os in host.offered for o, _ in os]}")


def _ready(tmp_path, **kw):
    p = dp.build(tmp_path, faulted=True)
    ch = p.manuscript.chapters[4]
    return p, ch, Stand(p, ch, report=dp.critique_report(), **kw)


def _say(owner, host, words):
    return chat.route_host(owner, host, words)


def test_the_intent():
    assert revise_intent.detect("revise chapter 7 from the critique") == {"chapter": 7}
    assert revise_intent.detect("go over the critique with me") == {"chapter": "this"}
    assert revise_intent.detect("fix what the critique found in this chapter")
    assert revise_intent.detect("apply the critique")
    assert revise_intent.detect("critique this chapter") is None
    assert revise_intent.detect("how do I revise from the critique?") is None
    assert revise_intent.detect("revise this") is None


def test_not_now_changes_nothing_and_makes_no_file(tmp_path):
    p, ch, host = _ready(tmp_path)
    owner = Owner()
    assert _say(owner, host, "go over the critique with me")
    click(host, "Not now")
    assert not rs.path_for(p.project_path).exists()
    assert ch.content == dp.faulted_chapter()


def test_start_to_landed_changes_and_nothing_before_revise_it(tmp_path):
    p, ch, host = _ready(tmp_path)
    owner = Owner()
    _say(owner, host, "revise chapter 5 from the critique")
    click(host, "Start")
    click(host, "Run it")
    assert host.critiques == 1
    assert any("notes I can work from" in s for s in host.said)
    # answer every round: take the first, refuse the second, take the rest
    refused = None
    for _ in range(10):
        flow = owner._revise_flows["c1"]
        if flow.awaiting != "talk":
            break
        r = flow.talk.current
        words = []
        for k, nid in r.numbers.items():
            if refused is None and k == 2:
                refused = nid
                words.append(f"{k} no")
            else:
                words.append(f"{k} yes")
        _say(owner, host, ", ".join(words))
    assert any("What I am about to change" in s for s in host.said)
    assert ch.revisions == [] or all(r.revision_number == ch.active_revision_number
                                     for r in ch.revisions)       # nothing yet
    writer = host._writer
    assert writer.prompts == []
    click(host, "Revise it")
    assert writer.prompts
    refused_note = next(n for n in flow.session.note_list() if n.id == refused)
    if refused_note.quote:
        assert all(refused_note.quote not in x.split("=== THE NOTES ===")[-1]
                   for x in writer.prompts)
    s = flow.session
    assert s.stage == "review" and s.drafts.get("revised")
    assert ch.content == dp.faulted_chapter()                     # the main draft untouched
    assert any(lead.endswith("to decide.") for lead, _ in host.offered)
    click(host, "Go through them")
    assert host.reviewed == [s.drafts["revised"]]


def _to_report(tmp_path, **kw):
    p, ch, host = _ready(tmp_path, **kw)
    owner = Owner()
    _say(owner, host, "go over the critique with me")
    click(host, "Start")
    click(host, "Run it")
    _say(owner, host, "do all the major ones")
    flow = owner._revise_flows["c1"]
    if flow.awaiting == "talk":
        _say(owner, host, "go on")
    return p, ch, host, owner, flow


def test_put_all_back_restores_the_text_exactly(tmp_path):
    from src.ai import revise_draft
    p, ch, host, owner, flow = _to_report(tmp_path)
    click(host, "Revise it")
    n = flow.session.drafts["revised"]
    assert revise_draft.text_of(ch, n, tmp_path) != ch.content
    click(host, "Put all back")
    assert " ".join(revise_draft.text_of(ch, n, tmp_path).split()) == " ".join(ch.content.split())


def test_what_is_left_to_accept(tmp_path):
    p, ch, host, owner, flow = _to_report(tmp_path)
    click(host, "Revise it")
    _say(owner, host, "what is left to accept?")
    assert re.search(r"\d+ of \d+ changes in chapter 5 are still to decide", host.said[-1])


def test_no_critique_model_goes_on_from_readiness_and_says_revising_needs_a_model(tmp_path):
    p, ch, host = _ready(tmp_path, critic=False, writer=False)
    owner = Owner()
    _say(owner, host, "go over the critique with me")
    click(host, "Start")
    assert host.critiques == 0
    assert any("readiness" in s for s in host.said)
    assert any("Revising needs a model set for Writing & rephrasing" in s for s in host.said)


def test_a_side_question_is_answered_and_the_session_waits(tmp_path):
    p, ch, host = _ready(tmp_path)
    owner = Owner()
    _say(owner, host, "go over the critique with me")
    click(host, "Start")
    click(host, "Run it")
    took = _say(owner, host, "what is the capital of scotland and why is it there?")
    assert took is False and "waits for your answers" in host.said[-1]
    assert owner._revise_flows["c1"].awaiting == "talk"


def test_stopping_mid_revision_lands_nothing_and_resuming_says_where(tmp_path):
    p, ch, host, owner, flow = _to_report(tmp_path)
    flow.stopping = True
    click(host, "Revise it")
    assert not flow.session.drafts.get("revised")
    owner2 = Owner()
    s = flow.session
    s.stage = "revising"
    flow.store.save()
    flow.stopping = False
    host2 = Stand(p, ch, report=dp.critique_report())
    _say(owner2, host2, "go on")
    assert any("We were revising chapter 5: the revision" in x for x in host2.said)


def test_a_chapter_edited_underneath_relocates_and_asks_again(tmp_path):
    p, ch, host, owner, flow = _to_report(tmp_path)
    ch.content = "A new opening line.\n\n" + ch.content
    host._writer.prompts.clear()
    click(host, "Revise it")
    assert host._writer.prompts == []
    assert any("changed since we planned" in s for s in host.said)
    assert any("What I am about to change" in s for s in host.said[-3:])


def test_write_mode_is_left_alone():
    class MW:
        pass
    assert chat.route(MW(), "go over the critique with me", "writer") is False


def test_an_open_draft_session_refuses_with_the_reason(tmp_path):
    p, ch, host = _ready(tmp_path)
    host.drafting = True
    owner = Owner()
    _say(owner, host, "revise chapter 5 from the critique")
    assert "drafting session open" in host.said[-1]
    assert host.offered == []


def test_drafting_is_refused_where_changes_are_pending(tmp_path):
    p, ch, host, owner, flow = _to_report(tmp_path)
    click(host, "Revise it")
    assert chat.pending_in(p, ch.id) > 0
    from src.ui import draft_chat

    class DHost(draft_chat.Host):
        def __init__(self):
            self.project, self.chat_id, self.open_chapter = p, "c2", ch
            self.said = []

        def say(self, text):
            self.said.append(text)

        def links(self, lead, options):
            raise AssertionError("no offer expected")

        def llm(self, task):
            return None
    h = DHost()
    assert draft_chat.route_host(Owner(), h, "draft chapter 5")
    assert "still to decide" in h.said[-1]


def test_nothing_new_in_the_chats_suggestions():
    import inspect
    from src.ui import revise_chat as rc
    src = inspect.getsource(rc)
    assert "suggestion_chips" not in src and "addAction" not in src

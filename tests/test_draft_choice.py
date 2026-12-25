"""A.61 (8 Dec, the writer): "lets add a draft button to the write module
which would do the same thing as the chat. it should actually open the
chat if it is not open, and start the conversation to write the draft. if
the draft exists, it should ask whether the user wants to create a new
draft, redo the current draft, or perform revision work. we should also
have the chat recognize if a draft exists when a draft is requested from
the chat … if redoing the draft, ask users if there are pieces to keep and
follow accordingly. if the user wants to revise, ask the user to highlight
the passage or provide sections to revise and then proceed with the
revision"

Written before the code. Fake models only; the made-up project of
tests/drafting_project.py (chapter 7, four beats, given a draft here)."""

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402
from test_draft_chat import Host  # noqa: E402
from test_draft_engine import Writer  # noqa: E402

from src.ai import beat_draft as bd, draft_intent  # noqa: E402
from src.ui import beat_draft_ui as bu, draft_chat as dc, draft_choice as dch  # noqa: E402

OLD = ("I came to myself in darkness, in great pain, bound hand and foot, and deafened by "
       "many unfamiliar noises.\n\n"
       "There sounded in my ears a roaring of water as of a huge mill-dam, the thrashing of "
       "heavy sprays, the thundering of the sails, and the shrill cries of seamen.\n\n"
       "The whole world now heaved giddily up, and now rushed giddily downward; and so sick "
       "and hurt was I in body, and my mind so much confounded, that it took me a long while "
       "to understand that I must be lying somewhere bound in the belly of that unlucky ship.")
PARAS = OLD.split("\n\n")


class Owner:
    pass


def _start(tmp_path, text=OLD, message="write chapter 7"):
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[6]
    ch.content = text
    w = Writer()
    host = Host(p, open_chapter=ch, writer=w)
    host.plot = None                                  # no talk: each beat written when asked
    owner = Owner()
    assert dc.route_host(owner, host, message)
    return owner, host, p, ch, w


def _beat_prompts(w):
    return [pr for pr in w.prompts if "<- WRITE THIS" in pr]


def _lead(host):
    return host.offered[-1][0]


def _labels(host):
    return [x for x, _f in host.offered[-1][1]]


def _take_length_and_write(host):
    host.click(_labels(host)[0])                      # the recommended length
    for _ in range(12):                               # each beat: written as the plan has it
        labels = _labels(host) if host.offered else []
        if "Write it" in labels:
            host.click("Write the rest without asking")
        else:
            break


# ── The chat sees the draft that is there ────────────────────────────────

def test_a_chapter_with_a_draft_asks_first(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    lead = _lead(host)
    assert "already has a draft" in lead and f"{len(OLD.split())} words" in lead
    assert _labels(host) == list(dch.LINKS_CHOICE)
    assert not _beat_prompts(w) and ch.content == OLD


def test_an_empty_chapter_is_offered_its_length_at_once(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, text="")
    assert "already has a draft" not in _lead(host)
    assert _labels(host)[0].startswith("Write about ")


def test_new_draft_asks_whether_to_start_a_new_one_or_wipe_it(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    host.click("New draft")
    assert _labels(host) == list(dch.LINKS_NEW)
    assert "wipe" in _lead(host).lower() and not _beat_prompts(w) and ch.content == OLD


def test_a_new_draft_is_its_own_draft_and_the_old_one_stays(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    assert not ch.revisions
    host.click("New draft")
    host.click("Start a new draft")
    assert _labels(host)[0].startswith("Write about ")
    _take_length_and_write(host)
    assert not any("already holds" in s for s in host.said)     # not asked twice
    assert len(_beat_prompts(w)) == 4 and PARAS[0] not in ch.content
    assert len(ch.revisions) == 2                                # 📄 Chapter ▾ ▸ Earlier versions…
    old, new = ch.revisions
    assert old.content == OLD and ch.active_revision_number == new.revision_number


def test_the_old_draft_survives_a_save_and_a_reload(tmp_path):
    """8 Dec: "start fresh" saved the old text as the draft in use, so a save
    wrote the new draft into it, and with no drafts before, the old text was
    lost. The old draft must still be there after saving and opening again."""
    from src.models.project import WriterProject
    owner, host, p, ch, w = _start(tmp_path)
    host.click("New draft")
    host.click("Start a new draft")
    _take_length_and_write(host)
    new_text = ch.content
    p.save_project(p.project_path)
    q = WriterProject.load_project(p.project_path)
    c = q.manuscript.chapters[6]
    pdir = Path(p.project_path).parent
    texts = [c.load_revision_content(pdir, r.revision_number) for r in c.revisions]
    assert OLD in texts and c.content.strip() == new_text.strip()


def test_wipe_it_writes_over_the_draft_with_no_new_one(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    host.click("New draft")
    host.click("Wipe it")
    _take_length_and_write(host)
    assert PARAS[0] not in ch.content and not ch.revisions
    host.click("Undo all")
    assert ch.content == OLD                                     # until then, Undo all


@pytest.mark.parametrize("typed, how", [("wipe it", "wipe"), ("write over it", "wipe"),
                                        ("start a new draft", "new"), ("keep it", "new")])
def test_new_or_wipe_can_be_typed(tmp_path, typed, how):
    owner, host, p, ch, w = _start(tmp_path)
    host.click("New draft")
    assert dc.route_host(owner, host, typed)
    _take_length_and_write(host)
    assert (len(ch.revisions) == 2) is (how == "new")


def test_redo_writes_over_the_draft_in_use_with_a_copy_saved(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    host.click("Redo it")
    host.click("Keep nothing")
    _take_length_and_write(host)
    copy = [r for r in ch.revisions if r.notes.startswith("Before the redo")]
    assert len(copy) == 1 and copy[0].content == OLD
    assert ch.active_revision_number != copy[0].revision_number


def test_write_after_it_goes_on_from_the_draft(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    n = len(ch.revisions)
    host.click("Write after it")
    _take_length_and_write(host)
    assert ch.content.startswith(PARAS[0]) and len(ch.content) > len(OLD)
    assert len(ch.revisions) == n


def test_not_now_typed_changes_nothing(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    assert dc.route_host(owner, host, "not now")
    assert ch.content == OLD and not _beat_prompts(w)
    assert not dc.route_host(owner, host, "redo")              # nothing waits for it now


@pytest.mark.parametrize("typed, then", [
    ("redo it", "keep"), ("Redo", "keep"), ("new draft", "new"), ("start fresh", "new"),
    ("write after it", "length"), ("carry on from it", "length"), ("revise it", "revise")])
def test_the_choice_can_be_typed(tmp_path, typed, then):
    owner, host, p, ch, w = _start(tmp_path)
    assert dc.route_host(owner, host, typed)
    lead = _lead(host) if host.offered else host.said[-1]
    if then == "keep":
        assert "pieces to keep" in lead
    elif then == "new":
        assert _labels(host) == list(dch.LINKS_NEW)
    elif then == "length":
        assert _labels(host)[0].startswith("Write about ")
    else:
        assert "highlight" in host.said[-1].lower()


# ── Redo: the pieces to keep ─────────────────────────────────────────────

def test_redo_asks_for_pieces_to_keep_and_keep_nothing_writes_fresh(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    host.click("Redo it")
    assert "pieces to keep" in _lead(host) and "highlight" in _lead(host).lower()
    assert _labels(host) == list(dch.LINKS_KEEP)
    host.click("Keep nothing")
    _take_length_and_write(host)
    assert len(_beat_prompts(w)) == 4 and PARAS[0] not in ch.content


def test_a_highlighted_piece_is_kept_word_for_word(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    s = OLD.index(PARAS[1])
    host.editor_state = lambda: (OLD, (s, s + len(PARAS[1])), s)
    host.click("Redo it")
    assert dc.route_host(owner, host, "keep this")
    assert any(x.startswith("Keeping ") for x in host.said)
    host.editor_state = lambda: (OLD, None, 0)
    host.click("That's all")
    _take_length_and_write(host)
    assert PARAS[1] in ch.content                                # word for word
    assert ch.content.count(PARAS[1]) == 1
    asked = [pr for pr in _beat_prompts(w) if dch.KEEP_HEAD in pr]
    assert len(asked) == 1 and PARAS[1] in asked[0]


def test_a_named_piece_is_kept(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    host.click("Redo it")
    assert dc.route_host(owner, host, "keep the first paragraph")
    assert dc.route_host(owner, host, "that's all")
    _take_length_and_write(host)
    assert PARAS[0] in ch.content
    first = _beat_prompts(w)[0]
    assert dch.KEEP_HEAD in first                                # the opening: beat 1


def test_a_piece_said_to_go_in_a_beat_goes_there(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    host.click("Redo it")
    dc.route_host(owner, host, "keep the first paragraph in beat 3")
    dc.route_host(owner, host, "done")
    _take_length_and_write(host)
    prompts = _beat_prompts(w)
    assert dch.KEEP_HEAD not in prompts[0] and dch.KEEP_HEAD in prompts[2]


def test_a_piece_that_cannot_be_found_asks_for_a_highlight(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    host.click("Redo it")
    assert dc.route_host(owner, host, "keep the bit with the dragon")
    assert "highlight" in host.said[-1].lower()
    assert not any(x.startswith("Keeping ") for x in host.said)


def test_while_choosing_pieces_a_message_is_the_choices(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    host.click("Redo it")
    win = _Window(owner, host)
    assert dch.holds(win, "keep the paragraph about the sails")
    assert bu.holds(win, "keep the paragraph about the sails")   # the routes before let it pass


def test_a_private_term_in_a_kept_piece_never_reaches_the_model(tmp_path, monkeypatch):
    from src.ai import privacy
    monkeypatch.setattr(privacy, "terms", lambda project: ["mill-dam"])
    owner, host, p, ch, w = _start(tmp_path)
    s = OLD.index(PARAS[1])
    host.editor_state = lambda: (OLD, (s, s + len(PARAS[1])), s)
    host.click("Redo it")
    dc.route_host(owner, host, "keep this")
    host.editor_state = lambda: (OLD, None, 0)
    host.click("That's all")
    _take_length_and_write(host)
    assert not any("mill-dam" in pr for pr in w.prompts)
    assert PARAS[1] in ch.content                                # still in the chapter


# ── Where a kept piece goes ──────────────────────────────────────────────

def test_the_marker_is_replaced_by_the_piece():
    out, how = bd.put_keeps("He woke.\n\n[[KEEP 1]]\n\nHe slept.", ["THE KEPT WORDS."])
    assert out == "He woke.\n\nTHE KEPT WORDS.\n\nHe slept." and how == ["placed"]


def test_with_no_marker_the_piece_goes_at_the_end_and_is_never_doubled():
    out, how = bd.put_keeps("He woke. He slept.", ["THE KEPT WORDS."])
    assert out.endswith("\n\nTHE KEPT WORDS.") and how == ["at the end"]
    out, how = bd.put_keeps("He woke. THE KEPT WORDS. He slept.", ["THE KEPT WORDS."])
    assert out.count("THE KEPT WORDS.") == 1 and how == ["written in"]


def test_a_piece_goes_in_the_beat_of_its_place_in_the_old_draft():
    beats = [{"text": f"Beat {i}"} for i in range(4)]
    old = "a " * 100 + "THE END PIECE"
    where = bd.place_keeps([("THE END PIECE", old.index("THE END PIECE"), None)], old, beats)
    assert where == {3: ["THE END PIECE"]}
    where = bd.place_keeps([("THE END PIECE", old.index("THE END PIECE"), 1)], old, beats)
    assert where == {1: ["THE END PIECE"]}


def test_a_piece_goes_in_the_beat_that_wrote_it_when_that_is_known():
    beats = [{"text": f"Beat {i}"} for i in range(3)]
    old = "AAA one.\n\nBBB two.\n\nCCC three."
    where = bd.place_keeps([("BBB two.", 0, None)], old, beats,
                           written=["AAA one.", "BBB two.", "CCC three."])
    assert where == {1: ["BBB two."]}


# ── Revise ───────────────────────────────────────────────────────────────

def test_revise_asks_for_a_highlight_or_a_section_and_writes_nothing(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    host.click("Revise it")
    said = host.said[-1].lower()
    assert "highlight" in said and "revise the paragraph about" in said
    assert dch.revising(owner, host.chat_id)
    assert not _beat_prompts(w) and ch.content == OLD


def test_the_next_passage_named_is_revised_without_asking_which_work(tmp_path):
    owner, host, p, ch, w = _start(tmp_path)
    host.click("Revise it")
    assert dch.take_revising(owner, host.chat_id) is True        # passage_chat reads it once
    assert dch.take_revising(owner, host.chat_id) is False


def test_revise_with_another_chapter_open_says_to_open_it(tmp_path):
    p = dp.build(tmp_path)
    ch7 = p.manuscript.chapters[6]
    ch7.content = OLD
    host = Host(p, open_chapter=p.manuscript.chapters[2], writer=Writer())
    host.plot = None
    owner = Owner()
    assert dc.route_host(owner, host, "write chapter 7")
    host.click("Revise it")
    assert "open" in host.said[-1].lower()


# ── Asked for in other words ─────────────────────────────────────────────

@pytest.mark.parametrize("message, chapter, choice", [
    ("redo the draft of chapter 7", "7", "redo"), ("rewrite chapter 7", "7", "redo"),
    ("rewrite this chapter", "this", "redo"), ("redo this chapter", "this", "redo"),
    ("write a new draft of chapter 7", "7", "new"), ("start a fresh draft", "this", "new"),
    ("write a draft", "this", None), ("write a draft of chapter 7", "7", None),
    ("please write another draft of this chapter", "this", "new")])
def test_the_requests_are_read(message, chapter, choice):
    got = draft_intent.detect(message)
    assert got is not None and got["target"] == "chapter_draft" and got["chapter"] == chapter
    assert got.get("choice") == choice


@pytest.mark.parametrize("message", [
    "rewrite this paragraph", "redo the outline for this chapter", "rewrite the opening",
    "how do I redo a draft?", "redo the last change"])
def test_not_a_draft_request(message):
    got = draft_intent.detect(message)
    assert got is None or got.get("choice") is None and got["target"] != "chapter_draft"


def test_redo_asked_for_goes_straight_to_the_pieces(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, message="redo the draft of chapter 7")
    assert "pieces to keep" in _lead(host)


def test_a_new_draft_asked_for_goes_straight_to_new_or_wipe(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, message="write a new draft of chapter 7")
    assert _labels(host) == list(dch.LINKS_NEW)


def test_redo_of_an_empty_chapter_just_writes(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, text="", message="redo the draft of chapter 7")
    assert _labels(host)[0].startswith("Write about ")


def test_a_chapter_with_no_beats_and_a_draft_asks_too(tmp_path):
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[4]                  # chapter 5: text, no beats
    host = Host(p, open_chapter=ch, writer=Writer())
    owner = Owner()
    assert dc.route_host(owner, host, "write chapter 5")
    assert "already has a draft" in _lead(host)
    host.click("New draft")
    host.click("Start a new draft")
    assert any("plan it here first" in x for x in host.said)    # the planning, at once
    assert "Start" not in host.labels()
    assert dc._flows(owner)[host.chat_id].session.target == "chapter_outline"


def test_an_empty_chapter_with_no_beats_is_planned_in_the_chat(tmp_path):
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[6]
    ch.planning.events = []
    host = Host(p, open_chapter=ch, writer=Writer())
    owner = Owner()
    assert dc.route_host(owner, host, "write chapter 7")
    assert any("plan it here first" in x for x in host.said)
    flow = dc._flows(owner)[host.chat_id]
    assert flow.session.target == "chapter_outline" and callable(flow.then_write)


def test_once_the_outline_is_agreed_the_beats_are_offered(tmp_path):
    from src.ai import plan_changes
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[6]
    beats = list(ch.planning.events)
    ch.planning.events = []
    host = Host(p, open_chapter=ch, writer=Writer())
    owner = Owner()
    dc.route_host(owner, host, "write chapter 7")
    flow = dc._flows(owner)[host.chat_id]
    ch.planning.events = beats                     # the outline agreed: beats in the plan

    class Out:
        beats = [{"text": e.text, "description": e.description} for e in ch.planning.events]
    flow.outline = Out()
    monkey = plan_changes                           # noqa: F841 (the plan is set above)
    host.apply = lambda tag, data: "The plan has 4 beats."
    flow._use_outline()
    assert any("Now the writing" in x for x in host.said)
    assert _labels(host)[0].startswith("Write about ")


def test_a_novel_that_only_asks_saves_unchanged(tmp_path):
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[6]
    ch.content = OLD
    p.save_project(p.project_path)
    from src.models.project import WriterProject
    p = WriterProject.load_project(p.project_path)
    before = p.model_dump_json(exclude={"updated_at"})
    host = Host(p, open_chapter=p.manuscript.chapters[6], writer=Writer())
    owner = Owner()
    dc.route_host(owner, host, "write chapter 7")
    host.click("Redo it")
    host.click("Keep nothing")
    host.click(_labels(host)[-1])                  # Not now
    assert p.model_dump_json(exclude={"updated_at"}) == before


# ── The button on Write ──────────────────────────────────────────────────

class _Chats:
    def __init__(self, cid):
        self.active_id = cid


class _Window:
    """What ``holds`` reads of the main window."""

    def __init__(self, owner, host):
        self._draft_choices = getattr(owner, "_draft_choices", {})
        self._beat_runs = getattr(owner, "_beat_runs", {})
        self._chats = _Chats(host.chat_id)
        self.current_project = host.project


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


@pytest.fixture
def no_languagetool(monkeypatch):
    import src.utils.proofing as pf
    monkeypatch.setattr(pf.LanguageToolEngine, "ensure_started", lambda self: False)


def test_the_button_is_first_in_draft_with_its_words(app, no_languagetool):
    from src.models.project import Chapter, WriterProject
    from src.ui import write_ribbon as wr
    from src.ui.manuscript_editor import ChapterEditor
    ce = ChapterEditor(Chapter(id="c1", number=1, title="One", content=OLD),
                       project=WriterProject(name="t"))
    try:
        btn = ce.write_draft_btn
        assert btn.text() == dch.BUTTON and not btn.text().startswith(" ")
        assert btn.toolTip().startswith("Write a draft")
        assert ce.write_ribbon.rows[wr.DRAFT].indexOf(btn) == 0         # LF.6: Draft ▾'s first
        line = ce.write_ribbon.line
        line.fill(wr.DRAFT)
        assert line.menus[wr.DRAFT].actions()[0].text() == dch.BUTTON == "✍ Write a draft…"
    finally:
        ce.close()
        ce.deleteLater()


def test_the_button_opens_the_chat_and_asks_for_the_draft(app, monkeypatch):
    from src.ui import chat_side, draft_button
    shown, said, routed = [], [], []

    class Chat:
        def add_message(self, who, text):
            said.append((who, text))

    chat = Chat()
    monkeypatch.setattr(chat_side, "show_chat", lambda w: shown.append(w) or chat)
    monkeypatch.setattr(dc, "ask_for_draft", lambda mw, chapter: routed.append(chapter) or True)

    class CE:
        chapter = object()

        def __init__(self, mw):
            self.mw = mw

        def window(self):
            return self.mw

    class MW:
        _chat_worker = None
        current_project = None
    mw = MW()
    ce = CE(mw)
    assert draft_button.start(ce)
    assert shown == [ce] and routed == [ce.chapter]
    assert said and said[0][0] == "You" and "draft" in said[0][1].lower()


def test_the_button_waits_while_the_chat_is_thinking(app, monkeypatch):
    from src.ui import chat_side, draft_button
    said = []

    class Chat:
        def add_message(self, who, text):
            said.append((who, text))
    monkeypatch.setattr(chat_side, "show_chat", lambda w: Chat())
    monkeypatch.setattr(dc, "ask_for_draft", lambda mw, chapter: pytest.fail("not while busy"))

    class Worker:
        def isRunning(self):
            return True

    class MW:
        _chat_worker = Worker()

    class CE:
        chapter = object()

        def window(self):
            return mw
    mw = MW()
    assert not draft_button.start(CE())
    assert said and "still thinking" in said[-1][1]


# ── Revise it, then the passage ──────────────────────────────────────────

def test_after_revise_it_a_passage_named_is_revised_and_another_message_is_not(monkeypatch):
    from src.ai import passage_work as pw
    from src.ui import passage_chat, passage_hand
    started = []
    monkeypatch.setattr(passage_hand, "current", lambda mw: object())
    monkeypatch.setattr(passage_chat, "start",
                        lambda mw, hand, kind, words: started.append(kind) or True)
    monkeypatch.setattr(passage_chat, "_ask_kind", lambda mw, hand, m: started.append("ask") or True)

    class MW:
        _chats = _Chats("chat1")
        _passage_job = None
    mw = MW()
    mw._draft_revising = {"chat1": True}
    mw._draft_revise_message = "the paragraph about the sails"   # taken at this send
    assert passage_chat._route(mw, "the paragraph about the sails")
    assert started == [pw.REVISE] and not dch.revising(mw, "chat1")

    started.clear()
    mw._draft_revising = {"chat1": True}
    assert not passage_chat._route(mw, "what time is it in the story?")
    assert started == [] and dch.revising(mw, "chat1")             # still waits for one


def test_a_saved_draft_with_no_file_yet_is_written_at_the_save(tmp_path):
    """The project's save writes a draft that holds text but has no file (a
    draft made before its chapter had a folder), never only the one in use."""
    from src.models.project import WriterProject
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[6]                  # never saved with text: no folder
    ch.content = OLD
    ch.add_revision(notes="Your draft")            # no folder, so no file yet
    ch.add_revision(notes="New one")
    ch.content = "The new draft."
    p.save_project(p.project_path)
    q = WriterProject.load_project(p.project_path)
    c = q.manuscript.chapters[6]
    pdir = Path(p.project_path).parent
    texts = [c.load_revision_content(pdir, r.revision_number) for r in c.revisions]
    assert texts == [OLD, "The new draft."]

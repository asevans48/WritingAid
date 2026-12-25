"""LF.8d: Chat's drafting and rewriting keep the writer's words (rule 15).

1. A chapter of a saved draft of the manuscript has no files; drafting in it
   never writes the main chapter's. 2. "Write the whole chapter" and "Replace
   chapter" keep the page as it is, not as it was last saved, or change nothing.

Invented text, in ``tmp_path``; no model runs."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.ai import beat_draft as bd  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models.project import Chapter, WriterProject  # noqa: E402
from src.ui import draft_chat, main_window, project_screens, writer_insert  # noqa: E402
from src.ui.main_window import MainWindow  # noqa: E402
from test_blank_version import (  # noqa: E402,F401
    TEXT, TYPED, _project, _type, app, fresh_session, no_languagetool, opened, said)

OWN = "The draft's own words."
KEPT = "Pre-rewrite draft"


def _files(root):
    return {f.relative_to(root).as_posix(): f.read_bytes()
            for f in (root / "chapters").rglob("*") if f.is_file()}


def _draft(tmp_path):
    """The project, a saved draft of its manuscript, and that draft's first
    chapter with words of its own."""
    p = _project(tmp_path)
    d = p.create_draft_from_current("Second")
    d.chapters[0].content = OWN
    p.save_project(p.project_path)
    return p, d, d.chapters[0]


def _versions(ch):
    return [r.content for r in ch.revisions]


# ── 1. A chapter of a saved draft of the manuscript ─────────────────────

@pytest.mark.parametrize("how", (bd.NEW, bd.REDO, bd.WIPE))
@pytest.mark.parametrize("by", ("prepare", "lander"))
def test_drafting_in_a_saved_draft_leaves_the_main_chapters_files(by, how, tmp_path):
    p, _d, ch = _draft(tmp_path)
    before = _files(tmp_path)
    if by == "prepare":
        bd.prepare(ch, how, tmp_path)
        assert ch.content == ""
    else:
        bd.Lander(p, ch, fresh=how).add("A new beat.")
        assert ch.content == "A new beat."
    assert _files(tmp_path) == before
    assert not ch.folder_path and not any(r.file_path for r in ch.revisions)
    if how != bd.WIPE:                                # asked first: wiped is wiped
        assert OWN in _versions(ch)
    p.save_project(p.project_path)
    assert _files(tmp_path) == before
    again = WriterProject.load_project(p.project_path)
    assert again.manuscript.chapters[0].content == TEXT
    if how != bd.WIPE:
        assert OWN in _versions(again.drafts[0].chapters[0])


@pytest.mark.parametrize("how", (bd.NEW, bd.REDO))
def test_one_that_was_given_the_main_chapters_folder_lets_it_go(how, tmp_path):
    """Older drafting, or chapters moved about in the draft, gave it one."""
    p, _d, ch = _draft(tmp_path)
    ch.relocate_to_number(1, tmp_path)
    for r in ch.revisions:
        r.file_path = f"{ch.folder_path}/revision_{r.revision_number:03d}.md"
    assert ch.folder_path == p.manuscript.chapters[0].folder_path
    before = _files(tmp_path)
    bd.Lander(p, ch, fresh=how).add("A new beat.")
    assert _files(tmp_path) == before and OWN in _versions(ch)
    number = next(r.revision_number for r in ch.revisions if r.content == OWN)
    assert ch.load_revision_content(tmp_path, number) == OWN      # not the main one's


def test_a_blank_version_lets_it_go_too(tmp_path):
    from src.ui import blank_version
    p, _d, ch = _draft(tmp_path)
    ch.relocate_to_number(1, tmp_path)
    before = _files(tmp_path)
    assert blank_version.new(SimpleNamespace(project=p), ch, tmp_path, "x") is not None
    assert _versions(ch)[-2:] == [OWN, ""] and _files(tmp_path) == before


def test_a_new_part_does_not_take_a_folder_another_still_has(tmp_path):
    p = _project(tmp_path)
    ch = Chapter(id="new", number=1, title="New", content="Never saved.")
    p.manuscript.chapters.append(ch)                  # not yet numbered
    before = _files(tmp_path)
    bd.Lander(p, ch, fresh=bd.NEW).add("A new beat.")
    assert _files(tmp_path) == before and "Never saved." in _versions(ch)


def test_the_same_from_the_page_as_the_chat_does_it(app, opened, tmp_path):  # noqa: F811
    """The draft opened on Write, and the chat handed its open chapter."""
    p, d, ch = _draft(tmp_path)
    o = opened(project=p)
    o.me.switch_to_draft(d)
    ce = o.me.current_chapter_editor
    assert ce.chapter is ch
    _type(ce, " And typed since.")
    before = _files(tmp_path)
    mw = SimpleNamespace(manuscript_editor=o.me, current_project=p,
                         _on_content_changed=lambda: None)
    host = draft_chat.WindowHost(mw)
    assert host.open_chapter is ch                    # what "Write a draft…" drafts
    lander = host.lander(ch, bd.NEW)
    lander.add("A new beat.")
    assert ce.editor.toPlainText() == "A new beat."
    assert OWN + " And typed since." in _versions(ch)
    assert _files(tmp_path) == before
    p.save_project(p.project_path)                    # (the main one's plan is written, as at any save)
    assert {k: v for k, v in _files(tmp_path).items() if not k.endswith("plan.md")} == before
    assert OWN + " And typed since." in _versions(
        WriterProject.load_project(p.project_path).drafts[0].chapters[0])


@pytest.mark.parametrize("how", (bd.NEW, bd.REDO))
@pytest.mark.parametrize("where", ("main", "novella"))
def test_a_part_never_saved_still_gets_its_folder_and_its_file(where, how, tmp_path):
    p = _project(tmp_path)
    ch = Chapter(id="new", number=1, title="New", content="Never saved.")
    if where == "main":
        ch.number = 3
        p.manuscript.chapters.append(ch)
    else:
        p.create_subproject("Side").manuscript.chapters.append(ch)
    before = _files(tmp_path)
    bd.Lander(p, ch, fresh=how).add("A new beat.")
    kept = [r for r in ch.revisions if r.content == "Never saved."][-1]
    assert (tmp_path / kept.file_path).read_text(encoding="utf-8") == "Never saved."
    after = _files(tmp_path)
    assert {k: after[k] for k in before} == before
    p.save_project(p.project_path)
    again = WriterProject.load_project(p.project_path).find_chapter("new")
    assert again.content == "A new beat."
    assert again.load_revision_content(tmp_path, kept.revision_number) == "Never saved."


# ── 2. "Write the whole chapter", and "Replace chapter" ─────────────────

class _Signal:
    def connect(self, _fn):
        pass


class _Worker:
    """Stands where the writing model's worker does."""
    started = []

    def __init__(self, **k):
        self.asked = k
        for name in ("progress", "plan_ready", "point_written", "finished", "error", "plain"):
            setattr(self, name, _Signal())

    def start(self):
        self.started.append(self)


class _Window:
    _dispatch_long_form_writing = MainWindow._dispatch_long_form_writing
    _snapshot_chapter_as_draft = MainWindow._snapshot_chapter_as_draft
    _on_long_form_point_written = MainWindow._on_long_form_point_written
    for _n in ("progress", "plan_ready", "finished", "error"):
        locals()[f"_on_long_form_{_n}"] = None
    _rag_initialized = False

    def __init__(self, o):
        self.manuscript_editor, self.current_project, self.says = o.me, o.p, []
        self.chat_widget = SimpleNamespace(add_message=lambda _who, words: self.says.append(words))

    def statusBar(self):
        return SimpleNamespace(showMessage=lambda *a: None)

    def _record_writer_insertion(self, **k):
        pass

    def write_whole(self, **params):
        self._dispatch_long_form_writing({"tool": "write_chapter_full", "params": params})

    def first_words(self, words="New prose."):
        self._on_long_form_point_written(0, "One", words, "")


@pytest.fixture
def page(opened, monkeypatch):  # noqa: F811
    monkeypatch.setattr(main_window, "LongFormWriterWorker", _Worker)
    monkeypatch.setattr(_Worker, "started", [])
    o = opened()
    o.mw = _Window(o)
    return o


def _kept(o):
    return [r for r in o.ch.revisions if r.notes.startswith(KEPT)]


def _on_disk(o, rev):
    return (o.dir / rev.file_path).read_text(encoding="utf-8")


def _whole(o):
    o.mw.write_whole()


def _replace(o):
    writer_insert.insert(o.mw, o.ce, "New prose.", "replace_chapter")


@pytest.mark.parametrize("ask", (_whole, _replace))
def test_what_was_typed_is_in_the_version_before(ask, page):
    o = page
    _type(o.ce, TYPED)
    words = o.ce.editor.toPlainText()
    assert o.ch.content == TEXT                       # not saved yet
    ask(o)
    (kept,) = _kept(o)
    assert kept.content == words == _on_disk(o, kept)
    if ask is _whole:
        assert o.ce.editor.toPlainText() == words and len(_Worker.started) == 1
        o.mw.first_words()
    assert o.ce.editor.toPlainText() == "New prose."
    o.ce.save_to_model()
    o.p.save_project(o.p.project_path)
    again = WriterProject.load_project(o.p.project_path).manuscript.chapters[0]
    assert again.content == "New prose."
    assert again.load_revision_content(o.dir, kept.revision_number) == words


def test_what_is_typed_while_it_plans_is_kept_too(page):
    o = page
    o.mw.write_whole()
    _type(o.ce, TYPED)
    words = o.ce.editor.toPlainText()
    o.mw.first_words()
    assert o.ce.editor.toPlainText() == "New prose."
    assert words in [r.content for r in _kept(o)] and words in [_on_disk(o, r) for r in _kept(o)]


def test_if_that_cannot_be_kept_the_new_words_go_after_it(page, monkeypatch):
    o = page
    o.mw.write_whole()
    _type(o.ce, TYPED)
    words = o.ce.editor.toPlainText()
    _full_disk(monkeypatch)
    o.mw.first_words()
    o.mw._on_long_form_point_written(1, "Two", "More prose.", "")
    assert o.ce.editor.toPlainText().startswith(words)
    assert o.ce.editor.toPlainText().endswith("New prose.\n\nMore prose.")
    assert any("after" in s for s in o.mw.says)


def test_it_is_kept_whatever_the_model_asked(page):
    o = page
    o.mw.write_whole(save_existing_as_draft=False)    # the writer never sees this
    assert [r.content for r in _kept(o)] == [TEXT]


def _full_disk(monkeypatch, nth=1):
    real, calls = safe_store.write_text, []

    def full(path, *a, **k):
        if Path(path).name.startswith("revision_"):
            calls.append(path)
        if len(calls) >= nth:
            raise OSError("the disk is full")
        return real(path, *a, **k)
    monkeypatch.setattr(safe_store, "write_text", full)


def _page_not_taken(monkeypatch, o):
    def broken():
        raise RuntimeError("not today")
    monkeypatch.setattr(o.ce, "save_to_model", broken)


def _not_filled(monkeypatch, o):
    held = project_screens._Held(o.p)                 # Write is not in ``filled``
    monkeypatch.setattr(o.mw, "_screens_held", held, raising=False)


@pytest.mark.parametrize("ask", (_whole, _replace))
@pytest.mark.parametrize("fault", ("save", "not filled", "disk 1", "disk 2"))
def test_when_it_cannot_be_kept_nothing_changes_and_nothing_is_sent(ask, fault, page, monkeypatch):
    o = page
    _type(o.ce, TYPED)
    words, before = o.ce.editor.toPlainText(), (_versions(o.ch), o.ch.active_revision_number)
    if fault == "save":
        _page_not_taken(monkeypatch, o)
    elif fault == "not filled":
        _not_filled(monkeypatch, o)
    else:
        _full_disk(monkeypatch, int(fault[-1]))
    if ask is _whole:
        ask(o)
        assert any("othing was changed" in s for s in o.mw.says)
    else:
        with pytest.raises(Exception, match="othing was changed"):
            ask(o)
    assert _Worker.started == [] and o.ce.editor.toPlainText() == words
    assert (_versions(o.ch), o.ch.active_revision_number) == before


def test_one_that_is_not_the_open_one_is_kept_as_it_was(page):
    o = page
    other = o.p.manuscript.chapters[1]
    _type(o.ce, TYPED)
    assert o.mw._snapshot_chapter_as_draft(other) is True
    assert _versions(other) == [TEXT] * 3 and o.ch.content == TEXT
    assert _versions(o.ch) == [TEXT]


def test_a_rewrite_in_a_saved_draft_leaves_the_main_chapters_files(opened, tmp_path, monkeypatch):  # noqa: F811
    p, d, ch = _draft(tmp_path)
    ch.relocate_to_number(1, tmp_path)                # as moving chapters in a draft does
    monkeypatch.setattr(main_window, "LongFormWriterWorker", _Worker)
    monkeypatch.setattr(_Worker, "started", [])
    o = opened(project=p)
    o.me.switch_to_draft(d)
    o.ce, o.ch, o.mw = o.me.current_chapter_editor, ch, _Window(o)
    _type(o.ce, TYPED)
    before = _files(tmp_path)
    o.mw.write_whole()
    assert [r.content for r in _kept(o)] == [OWN + TYPED] and _files(tmp_path) == before


# ── The writer is told, and nothing stored is new ───────────────────────

@pytest.mark.parametrize("fault", ("save", "disk 1"))
def test_a_beat_that_cannot_land_leaves_the_page_and_can_be_tried_again(fault, page, monkeypatch):
    from src.models.own_files import NotKept
    o = page
    o.mw._on_content_changed = lambda: None
    _type(o.ce, TYPED)
    words, before = o.ce.editor.toPlainText(), (_versions(o.ch), o.ch.active_revision_number)
    lander = draft_chat.WindowHost(o.mw).lander(o.ch, bd.NEW)
    with monkeypatch.context() as m:
        _page_not_taken(m, o) if fault == "save" else _full_disk(m)
        m.setattr(safe_store, "write_text_if_changed", safe_store.write_text) if fault != "save" else None
        with pytest.raises(NotKept):
            lander.add("A new beat.")
        assert o.ce.editor.toPlainText() == words
        assert len(o.ch.revisions) == len(before[0]) and o.ch.active_revision_number == before[1]
    lander.add("A new beat.")
    assert o.ce.editor.toPlainText() == "A new beat." and words in _versions(o.ch)


def test_the_chat_says_so_and_go_on_tries_again():
    from src.models.own_files import NOT_KEPT, NotKept
    from src.ui.beat_draft_ui import Writing
    said, tries = [], []

    def add(text):
        tries.append(text)
        if len(tries) == 1:
            raise NotKept()
    w = Writing.__new__(Writing)
    w.host = SimpleNamespace(say=said.append, word=lambda: "chapter", links=lambda *a: None)
    w.beats, w.run, w.next, w.words, w.stopping = [{"text": "One"}, {"text": "Two"}], None, 0, 0, True
    w.lander = SimpleNamespace(add=add, added=1)
    w._landed(0, "A new beat.")
    assert w.awaiting == "paused" and w.next == 0 and not w.running
    assert said == [NOT_KEPT + " Say “go on” to try again."]
    w._landed(0, "A new beat.")
    assert w.next == 1 and len(tries) == 2


def test_a_reply_put_in_place_of_the_text_says_so(page, monkeypatch):
    from src.models.own_files import NOT_KEPT
    from src.ui import reply_room
    o = page
    _type(o.ce, TYPED)
    words = o.ce.editor.toPlainText()
    _full_disk(monkeypatch)
    assert reply_room._put(o.mw, "New prose.", "replace_chapter") == NOT_KEPT
    assert o.ce.editor.toPlainText() == words


def test_a_whole_draft_that_cannot_be_put_in_is_offered_again():
    from src.models.own_files import NOT_KEPT, NotKept
    said, offered = [], []

    def land(_chapter, _text):
        raise NotKept()
    flow = draft_chat.Flow.__new__(draft_chat.Flow)
    flow.host = SimpleNamespace(land=land, say=said.append,
                                links=lambda lead, options: offered.append((lead, options[0][0])))
    flow.chapter, flow.report = None, SimpleNamespace(text="The draft.")
    flow._put()
    assert said == [NOT_KEPT] and offered == [("The draft.", "Put it in the chapter")]


def test_a_project_from_before_with_a_saved_draft_is_unchanged(tmp_path):
    p, _d, _ch = _draft(tmp_path)
    WriterProject.load_project(p.project_path).save_project(p.project_path)

    def stored():
        data = json.loads(Path(p.project_path).read_text(encoding="utf-8"))
        data.pop("updated_at")
        return data, _files(tmp_path)
    before = stored()
    WriterProject.load_project(p.project_path).save_project(p.project_path)
    assert stored() == before

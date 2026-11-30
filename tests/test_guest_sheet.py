"""G.7: the guest sheet in a Podcast's or Video series' package: the
guests from People / Characters, an introduction, questions in order with
follow-ups (moved, ticked), things to avoid; filled in without a model,
questions drafted with a (fake) model that is never sent a private field;
Insert into the script adds the host's lines and removes nothing; Copy and
Export; kept in submission.json with earlier versions."""

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from src.ai import guest_questions as gq
from src.ai import media_package as mp
from src.data import guest_sheet as gs
from src.data import safe_store
from src.data import submission_store as store
from src.models import project_kind as pk
from src.models.project import Chapter, ChapterPlanning, Character, Manuscript, WriterProject

SCRIPT = ("## Cold open\n"
          "NARRATOR: Nobody saw the truck leave the pier that night.\n"
          "[B-ROLL: the pier at night, rain]\n\n"
          "## The call\n"
          "HOST: Walt, you were on the gate.\n"
          "WALT: I told them twice. It was raining hard and the lamps were out.\n\n"
          "## What happened next\n"
          "HOST: Why did nobody listen?")

MARK = "PLANTED-PRIVATE"


@pytest.fixture(autouse=True)
def _no_real_settings(monkeypatch):
    import src.data.writer_contact as wc
    from src.ui import notify
    monkeypatch.setattr(notify, "_notify", lambda parent, title, text, kind, path: None)
    monkeypatch.setattr(wc, "load", lambda config=None: {"name": "Ann Writer", "phone": "",
                                                         "email": "", "address": ""})
    safe_store._reset_for_tests()
    yield
    pk.set_current(None)


def _project(tmp_path, kind="podcast"):
    path = tmp_path / "Night Shift.writerproj"
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(path)
    p.characters = [
        Character(id="w", name="Walt Hensley", character_type="major",
                  personality="A night watchman on the pier for thirty years.",
                  motivations="Wants the record put straight.",
                  notes=f"{MARK}-character-notes", secret=f"{MARK}-secret"),
        Character(id="m", name="Maria Ortiz", character_type="minor",
                  personality="The council clerk who kept the call log."),
    ]
    pk.set_kind(p, kind)
    c1 = Chapter(id="c1", number=1, title="Cold Case", content=SCRIPT,
                 folder_root=p.manuscript.folder_root)
    c1.planning = ChapterPlanning.model_validate(
        {"description": "Walt remembers the night the truck left",
         "scene_list": ["The gate at ten"], "notes": f"{MARK}-plan-notes"})
    c2 = Chapter(id="c2", number=2, title="The Pier", content="HOST: Last time, Walt.",
                 folder_root=p.manuscript.folder_root)
    p.manuscript.chapters = [c1, c2]
    return path, p


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


DOC = "podcast_guests"
C1 = "chapter:c1"


class _Fake:
    model = "fake-model"

    def __init__(self, reply):
        self.reply, self.prompts = reply, []

    def generate_text(self, prompt, system=None, max_tokens=0, temperature=0.0):
        self.prompts.append((prompt, system))
        return self.reply


REPLY = ("1. What did you see from the gate that night?\n"
         "   - How far away was the truck?\n"
         "2. Why did nobody write it down?\n"
         "- Who did you tell first?\n"
         "3. What changed for you after?\n")


# ── The sheet as text ─────────────────────────────────────────────────

def test_the_sheet_reads_and_writes_itself_and_keeps_what_it_does_not_know():
    text = ("A line of my own before anyone.\n\n"
            "## Walt Hensley\n*Night watchman · say it: HENZ-lee*\n\n"
            "**Introduction:** My guest today is Walt.\n\n"
            "A note I typed by hand.\n\n"
            "**Questions**\n1. ☐ What did you see?\n   - How far?\n   - In the rain?\n"
            "2. ☑ Why did you stay?\n\n**Avoid**\n- His divorce.\n")
    sheet = gs.parse(text)
    assert sheet.preamble == ["A line of my own before anyone."]
    g = sheet.guests[0]
    assert g.name == "Walt Hensley" and g.details.startswith("Night watchman")
    assert g.intro == "My guest today is Walt."
    assert [q.text for q in g.questions] == ["What did you see?", "Why did you stay?"]
    assert g.questions[0].follow == ["How far?", "In the rain?"]
    assert [q.asked for q in g.questions] == [False, True]
    assert g.avoid == ["His divorce."] and g.extra == ["A note I typed by hand."]
    again = gs.format_sheet(sheet)
    assert gs.format_sheet(gs.parse(again)) == again          # stable
    for line in ("A line of my own", "A note I typed by hand.", "HENZ-lee", "His divorce."):
        assert line in again                                  # nothing typed is lost
    # Other ways of writing a tick are read too.
    assert gs.parse("## A\n**Questions**\n- [x] Q one\n- [ ] Q two\n").guests[0].questions[0].asked


# ── Without a model ───────────────────────────────────────────────────

@pytest.mark.parametrize("kind", ["podcast", "video_series"])
def test_filled_in_from_the_page_and_the_plan(tmp_path, kind):
    _, p = _project(tmp_path, kind)
    doc = gs.DOCS[kind]
    assert doc in mp.docs(p) and mp.label(doc) == "Guest sheet" and mp.drafts_with_model(doc)
    text = mp.template(doc, p, C1)
    sheet = gs.parse(text)
    assert sheet.names() == ["Walt Hensley"]                  # who speaks and is not the host
    g = sheet.guests[0]
    assert "My guest today is Walt Hensley." in g.intro and "night watchman" in g.intro
    qs = [q.text for q in g.questions]
    assert "Tell us about “The gate at ten”." in qs          # the plan's scenes
    assert "Tell us about “The call”." not in qs              # headings only with no plan
    assert qs[-1] == "Where can people find you?" and any(gs.is_placeholder(q) for q in qs)
    assert g.avoid and gs.is_placeholder(g.avoid[0])
    assert MARK not in text                                    # notes and secret: not on it
    assert "{" not in text and "None" not in text
    # Nobody speaks: the sheet says how to choose, [bracketed].
    p.manuscript.chapters[0].content = "Just words."
    empty = mp.template(doc, p, C1)
    assert gs.parse(empty).guests == [] and "Guests ▾" in empty and empty.startswith("[")
    assert "only the guest's page and the plan go to a model" in mp.notes(doc, p, C1)


def test_a_real_persons_role_and_how_to_say_their_name(tmp_path):
    from src.data import people_timeline as pt
    _, p = _project(tmp_path)
    p.save_project(p.project_path)
    pk.set_true_story(p, True)
    pt.set_person(p, "w", role="Night watchman", say_as="HENZ-lee")
    g = gs.parse(mp.template(DOC, p, C1)).guests[0]
    assert g.details == "Night watchman · say it: HENZ-lee"
    assert "Walt Hensley, night watchman." in g.intro
    assert g.questions[0].text == "How did you come to be night watchman?"


# ── With a model: nothing private is sent ─────────────────────────────

def test_draft_questions_never_sends_a_private_field(tmp_path):
    from src.data import people_timeline as pt
    from src.data import sources_store
    _, p = _project(tmp_path)
    p.save_project(p.project_path)
    pk.set_true_story(p, True)
    src = sources_store.add(p, "Walt Hensley", "person", reach=f"{MARK}-phone",
                            notes=f"{MARK}-source-notes", about="Night watchman")
    pt.set_person(p, "w", role=f"{MARK}-role", on_record=f"{MARK}-on-record",
                  source=src["id"], say_as=f"{MARK}-say-as")
    from src.data import right_of_reply as rr                    # G.10: Asked for comment
    rr.set_requests(p, "w", [{"on": f"{MARK}-on", "how": f"{MARK}-how",
                              "about": f"{MARK}-about", "say_so": True}])
    made = mp.template(DOC, p, C1)
    store.put_draft(p, C1, DOC, made, "template")              # the app's sheet
    sheet = gs.parse(made)                                     # then the writer's changes
    sheet.guests[0].avoid = [f"{MARK}-avoid"]
    sheet.guests[0].extra = [f"{MARK}-typed-line"]
    sheet.guests[0].questions.insert(0, gs.Question("My own first question?"))
    sheet.guests[0].questions.insert(1, gs.Question(f"As {MARK}-role, what did you do?"))
    store.set_text(p, C1, DOC, gs.format_sheet(sheet))
    fake = _Fake(REPLY)
    got = mp.draft(fake, DOC, p, C1)
    prompt, system = fake.prompts[0]
    assert MARK not in prompt and MARK not in system           # the planted marker never
    assert "Walt Hensley" in prompt and "night watchman on the pier" in prompt   # the page
    assert "Walt remembers the night" in prompt and "The gate at ten" in prompt  # the plan
    assert "I told them twice" not in prompt                   # not the script
    assert "My own first question?" in prompt                  # what is already written
    assert "never invent" in system
    new = gs.parse(got["text"]).guests[0]
    assert [q.text for q in new.questions] == [
        "My own first question?", f"As {MARK}-role, what did you do?",    # the writer's, kept
        "What did you see from the gate that night?", "Why did nobody write it down?",
        "What changed for you after?"]                         # the app's gave way
    assert new.questions[2].follow == ["How far away was the truck?"]
    assert new.questions[3].follow == ["Who did you tell first?"]
    assert not any(gs.is_placeholder(q.text) for q in new.questions)   # bracketed gave way
    assert new.avoid == [f"{MARK}-avoid"] and f"{MARK}-typed-line" in new.extra   # kept
    assert got["model"] == "fake-model" and "drafted by fake-model" in got["voice"]


def test_an_off_the_record_guest_is_not_named_to_the_model(tmp_path):
    from src.data import people_timeline as pt
    from src.data import sources_store
    _, p = _project(tmp_path)
    p.save_project(p.project_path)
    pk.set_true_story(p, True)
    src = sources_store.add(p, "Walt Hensley", "person", on_record=False)
    pt.set_person(p, "w", source=src["id"])
    store.put_draft(p, C1, DOC, mp.template(DOC, p, C1), "template")
    fake = _Fake(REPLY)
    mp.draft(fake, DOC, p, C1)
    prompt = fake.prompts[0][0]
    assert "Walt" not in prompt and "Hensley" not in prompt and "watchman" not in prompt
    assert "THE GUEST: the guest" in prompt


def test_a_reply_with_too_few_questions_changes_nothing(tmp_path):
    _, p = _project(tmp_path)
    store.put_draft(p, C1, DOC, mp.template(DOC, p, C1), "template")
    with pytest.raises(RuntimeError):
        mp.draft(_Fake("I can't help with that."), DOC, p, C1)
    store.put_draft(p, C1, DOC, "[No guest chosen yet]\n", "template")
    with pytest.raises(RuntimeError):
        mp.draft(_Fake(REPLY), DOC, p, C1)
    assert gq.parse_reply("**1. One?**\n2) Two?\n  a) more\n")[1].follow == ["more"]


# ── On screen ─────────────────────────────────────────────────────────

def _settle(app):
    from src.ui import background
    for _ in range(6):
        background.wait_all(10000)
        app.processEvents()


def _tab(p, app, monkeypatch, model=False):
    from src.ui import submission_package_view as spv
    from src.ui.agent_manager_widget import AgentManagerWidget
    monkeypatch.setattr(spv, "ai_available", lambda: model)
    w = AgentManagerWidget()
    w.load_data(p.agent_contacts)
    w.set_project(p)
    w.resize(1024, 600)
    w.show()
    w.agent_list.setCurrentRow(0)
    _settle(app)
    return w, w.package_view


def _show_sheet(view, app, doc=DOC):
    view.doc_pick.setCurrentIndex(view.doc_pick.findData(doc))
    _settle(app)
    return view.guest_part


def test_the_sheet_saves_reopens_and_keeps_earlier_versions(tmp_path, app, monkeypatch):
    _, p = _project(tmp_path)
    p.save_project(p.project_path)
    w, view = _tab(p, app, monkeypatch)
    part = _show_sheet(view, app)
    assert part.isVisibleTo(w) and not view.editor.isVisibleTo(w)
    assert view.draft_btn.text() == "✍ Fill in"
    view._menu_state()
    assert view.act_copy.isVisible() and view.act_insert.isVisible()
    assert [b.name for b in part.boxes] == ["Walt Hensley"]
    box = part.boxes[0]
    # Tick the first question, move the last one to the top, add a follow-up, avoid.
    n = box.tree.topLevelItemCount()
    first = box.tree.topLevelItem(0).text(0)
    box.tree.topLevelItem(0).setCheckState(0, box.tree.topLevelItem(0).checkState(0).Checked)
    last = box.tree.topLevelItem(n - 1)
    for _ in range(n - 1):
        assert box.move(last, -1)
    box.tree.setCurrentItem(last)
    box.new_follow("And then?")
    box.avoid.setPlainText("His health")
    box.intro.setPlainText("Welcome, Walt.")
    view.flush()
    stored = gs.parse(store.text(p, C1, DOC)).guests[0]
    assert stored.questions[0].text == "Where can people find you?"
    assert stored.questions[0].follow == ["And then?"]
    assert stored.questions[1].text == first and stored.questions[1].asked
    assert stored.avoid == ["His health"] and stored.intro == "Welcome, Walt."
    # Add a second guest from Guests ▾; take them off again (kept in Earlier versions).
    part._fill_guests()
    names = [a.text() for a in part.guests_menu.actions()]
    assert names == ["Walt Hensley", "Maria Ortiz"]
    assert part.toggle("m", True)
    assert gs.parse(store.text(p, C1, DOC)).names() == ["Walt Hensley", "Maria Ortiz"]
    assert part.toggle("w", False, ask=lambda *_: False) is False      # No keeps him
    assert part.toggle("w", False, ask=lambda *_: True)
    doc = store.document(p, C1, DOC)
    assert gs.parse(doc["text"]).names() == ["Maria Ortiz"]
    assert any("Welcome, Walt." in v["text"] for v in doc["versions"])
    # Fill in again: the guests on the sheet are kept; the old text is a version.
    view.draft(use_model=False)
    _settle(app)
    doc = store.document(p, C1, DOC)
    assert gs.parse(doc["text"]).names() == ["Maria Ortiz"] and doc["versions"]
    # Restore the earlier version with Walt's changes.
    i = next(i for i, v in enumerate(doc["versions"]) if "Welcome, Walt." in v["text"])
    view.restore(i)
    assert [b.name for b in part.boxes] == ["Walt Hensley", "Maria Ortiz"]
    w.close()
    # Reopened in a new view: the sheet as stored.
    w2, view2 = _tab(p, app, monkeypatch)
    part2 = _show_sheet(view2, app)
    assert part2.boxes[0].intro.toPlainText() == "Welcome, Walt."
    assert part2.boxes[0].questions()[1].asked
    # Another document: the plain box is back, the sheet's entries hidden.
    view2.doc_pick.setCurrentIndex(view2.doc_pick.findData("podcast_summary"))
    _settle(app)
    assert view2.editor.isVisibleTo(w2) and not part2.isVisibleTo(w2)
    view2._menu_state()
    assert not view2.act_copy.isVisible()
    assert view2.act_model.text() == "Draft in my voice with the model"
    w2.close()


def test_draft_questions_on_screen_runs_off_the_gui_thread(tmp_path, app, monkeypatch):
    import threading
    from src.ai import word_suggest
    _, p = _project(tmp_path, "video_series")
    threads = []

    class Fake(_Fake):
        def generate_text(self, *a, **k):
            threads.append(threading.current_thread())
            return super().generate_text(*a, **k)
    monkeypatch.setattr(word_suggest, "get_llm", lambda: Fake(REPLY))
    w, view = _tab(p, app, monkeypatch, model=True)
    view.doc_pick.setCurrentIndex(view.doc_pick.findData("video_guests"))
    _settle(app)                    # an empty sheet: filled in first, without the model
    assert view.draft_btn.text() == "✍ Draft questions"
    assert store.document(p, C1, "video_guests")["source"] == "template"
    view.draft()
    _settle(app)
    assert threads and threading.main_thread() not in threads
    doc = store.document(p, C1, "video_guests")
    assert doc["source"] == "model" and doc["model"] == "fake-model" and doc["versions"]
    assert "drafted by fake-model" in view.status.text()
    qs = view.guest_part.boxes[0].questions()
    assert qs[0].text == "What did you see from the gate that night?"
    w.close()


def test_copy_and_export_word_and_markdown(tmp_path, app, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    _, p = _project(tmp_path)
    w, view = _tab(p, app, monkeypatch)
    _show_sheet(view, app)
    text = view.act_copy.trigger() or QApplication.clipboard().text()
    assert "## Walt Hensley" in text and "**Questions**" in text
    out = tmp_path / "out"
    out.mkdir()
    assert view.export(path=str(out / "sheet.md"), fmt="md")
    md = (out / "sheet.md").read_text(encoding="utf-8")
    assert md.startswith("# Guest sheet: Night Shift: Cold Case") and "1. ☐ " in md
    assert view.export(path=str(out / "sheet.docx"), fmt="docx")
    from docx import Document
    body = "\n".join(par.text for par in Document(str(out / "sheet.docx")).paragraphs)
    assert "Walt Hensley" in body and "☐" in body and "**" not in body
    # The whole package is for publishing: the guest sheet is left out of it.
    assert view.export(everything=True, path=str(out / "package.docx"), fmt="docx")
    whole = "\n".join(par.text for par in Document(str(out / "package.docx")).paragraphs)
    assert "Guest sheet" not in whole and "Where can people find you?" not in whole
    w.close()


# ── Insert into the script ────────────────────────────────────────────

def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.show()
    app.processEvents()
    return me


def _close(app, me):
    from src.ui import background
    me.close()
    me.deleteLater()
    background.wait_all(10000)
    app.processEvents()


def test_insert_adds_the_hosts_lines_and_removes_nothing(tmp_path, app, monkeypatch):
    from PyQt6.QtGui import QTextCursor
    from src.ui import guest_sheet_ui as ui
    _, p = _project(tmp_path)
    w, view = _tab(p, app, monkeypatch)
    _show_sheet(view, app)
    me = _editor(app, p)
    try:
        me.open_chapter("c2")                          # another part is open in Write
        app.processEvents()
        mw = SimpleNamespace(manuscript_editor=me)
        assert ui.insert_into_script(view, main_window=mw)
        ce = me.current_chapter_editor
        assert ce.chapter.id == "c1"                   # the sheet's part was opened
        after = ce.editor.toPlainText()
        assert after.startswith(SCRIPT)                # at the end, nothing removed
        added = after[len(SCRIPT):]
        assert "HOST: Where can people find you?" in added
        assert "HOST: Tell us about “The gate at ten”." in added
        assert "[NOTE: Follow-up" not in added         # the [bracketed] follow-up left out
        assert "HOST: [" not in added
        assert "at the end" in view.status.text()
        # Now at the cursor, with a highlight: the highlight is kept, the lines go after.
        doc = ce.editor.toPlainText()
        at = doc.index("I told them twice.")
        cur = ce.editor.textCursor()
        cur.setPosition(at)
        cur.setPosition(at + len("I told them twice."), QTextCursor.MoveMode.KeepAnchor)
        ce.editor.setTextCursor(cur)
        sheet = gs.parse(store.text(p, C1, DOC))
        sheet.guests[0].questions = [gs.Question("Who drove it?", follow=["Did you see?"])]
        store.set_text(p, C1, DOC, gs.format_sheet(sheet))
        view._load_text()
        assert ui.insert_into_script(view, main_window=mw)
        now = ce.editor.toPlainText()
        assert "I told them twice.\n\nHOST: Who drove it?\n\n[NOTE: Follow-up: Did you see?]" \
               "\n\n It was raining" in now
        assert now.replace("\n\nHOST: Who drove it?\n\n[NOTE: Follow-up: Did you see?]\n\n",
                           "") == doc                  # only added
        assert "at your cursor" in view.status.text()
        ce.editor.undo()                               # one step takes it out
        assert ce.editor.toPlainText() == doc
        # A whole season: choose one part first.
        view.part_pick.setCurrentIndex(0)
        _settle(app)
        assert not ui.insert_into_script(view, main_window=mw)
        assert "Choose one episode" in view.status.text()
    finally:
        _close(app, me)
        w.close()


def test_the_safety_check_counts_the_sheets(tmp_path):
    sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
    import check_project_safety as cps
    _, p = _project(tmp_path)
    p.save_project(p.project_path)
    store.put_draft(p, C1, DOC, mp.template(DOC, p, C1), "template")
    store.put_draft(p, C1, DOC, mp.template(DOC, p, C1) + "x", "template")
    lines, _problems = cps.check_side_files(p, {}, {}, Path(p.project_path).parent)
    assert "guest sheets: 1 (with 1 guest(s)); 1 earlier version(s) kept" in lines


# ── Rule 11: nothing changes until it is used ─────────────────────────

def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_each_kind_opens_its_package_and_saves_unchanged(tmp_path, app, monkeypatch, kind):
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    path, p = _project(tmp_path, kind)
    p.save_project(str(path))
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    files = _files(tmp_path)
    p = WriterProject.load_project(str(path))
    w, view = _tab(p, app, monkeypatch)
    w.close()
    p.save_project(str(path))
    now = _files(tmp_path)
    drafts = store.path_for(p).name
    for name, data in now.items():
        if name == drafts:                             # the first document is filled in (F.11)
            assert name not in files and "_guests" not in data.decode()
            continue
        assert files.get(name) == data, name


def test_a_novel_from_before_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        p = WriterProject.load_project(str(path))
        p.save_project(str(path))
        first = path.read_bytes()
        p = WriterProject.load_project(str(path))
        w, view = _tab(p, app, monkeypatch)
        assert view.doc_pick.count() == 4 and not view.guest_part.isVisibleTo(w)
        assert not any(gs.is_guest_doc(view.doc_pick.itemData(i))
                       for i in range(view.doc_pick.count()))
        w.close()
        assert "_guests" not in store.path_for(p).read_text()
        p.save_project(str(path))
        assert path.read_bytes() == first
    finally:
        shutil.rmtree(d, ignore_errors=True)

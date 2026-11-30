"""G.14: Start an adaptation.

A part's right-click in the manuscript tree ▸ Adapt into ▸ makes a new part
in another manuscript, linked Adapted from (G.2), empty and planned, its
plan the source's scenes (``src/ai/adaptation.py``); with a model, Draft it
writes a first draft one section at a time, shown until the writer accepts
or discards it (``src/ui/adaptation_ui.py``). Every model here is a fake.
"""

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import adaptation as ad
from src.data import adapted_from as af
from src.models import chapter_backups as cb
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

PIER = ("Mara ran to the pier. The storm broke at dusk and nobody saw the truck leave.\n\n"
        "“I told them twice about the lantern,” Walt said. Mara looked at the water.\n\n"
        "* * *\n\n"
        "At the station Dr. Voss counted three ships on the chart. “Three ships, and none "
        "of them came back,” she said.\n\n"
        "* * *\n\n"
        "Morning came grey over Ash Road. Mara burned the letter.\n")
STORM = "The storm came in off the sea. Walt shut the shutters and waited for Mara.\n"
SCRIPT = ("## Cold open\nHOST: Nobody saw the truck leave the pier that night.\n"
          "[B-ROLL: the pier at night]\n")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    from src.ui import adaptation_ui
    monkeypatch.setattr(adaptation_ui, "ask_new",
                        lambda *a, **k: pytest.fail("asked for a new manuscript unasked"))
    monkeypatch.setattr(adaptation_ui, "ask_discard",
                        lambda *a, **k: pytest.fail("asked about discarding unasked"))
    monkeypatch.setattr(adaptation_ui, "model_ready", lambda: True)
    monkeypatch.setattr(ad, "get_llm", lambda: pytest.fail("a model was asked for unasked"))
    pk.set_current(None)
    yield
    pk.set_current(None)
    pk.forget()
    cb.unpin_all()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


class FakeLLM:
    """Answers each section with a short script (or prose), and records the
    requests."""
    model = "fake-7b"

    def __init__(self, reply=None, hold=None):
        self.prompts, self.systems = [], []
        self.reply = reply
        self.hold = hold

    def generate_text(self, prompt, system="", max_tokens=0, temperature=0.0):
        self.prompts.append(prompt)
        self.systems.append(system)
        n = len(self.prompts)
        if self.hold is not None and n > 1:
            self.hold.wait(10)
        if self.reply is not None:
            return self.reply(n, prompt)
        return (f"## Part {n}\nHOST: Mara ran to the pier at dusk, section {n}.\n"
                f"MARA: I told them twice.\n[SOUND: rain]\n\nNOT PLACED: the letter's colour")


def _project(tmp_path, kind="novel", season="podcast", subproject=True):
    """A saved project: a novel (c1–c3) and a season "The Fall" (f1)."""
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(tmp_path / "Night Shift.writerproj")
    p.characters = [Character(id="m", name="Mara Quell", character_type="major"), Character(id="w", name="Walt Hensley", character_type="major")]
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="The Storm", content=STORM),
                             Chapter(id="c2", number=2, title="The Pier", content=PIER),
                             Chapter(id="c3", number=3, title="Ash Road", content=STORM)]
    if subproject:
        sp = p.create_subproject("The Fall")
        sp.manuscript.chapters = [Chapter(id="f1", number=1, title="Low Tide", content=SCRIPT)]
    p._normalize_manuscript_roots()
    pk.set_kind(p, kind)
    p.save_project(p.project_path)
    if subproject and season:
        assert pk.set_manuscript_kind(p, p.subprojects[0].id, season)
    return p


def _kind_json(p):
    path = pk.kind_path(p)
    return json.loads(path.read_text()) if path.exists() else None


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


def _editor(app, p, cid="c2"):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter(cid)
    me.show()
    app.processEvents()
    return me


def _close(app, me):
    from PyQt6.QtCore import QEvent
    from src.ui import background
    dlg = getattr(me, "_adaptation_dialog", None)
    try:
        if dlg is not None:
            dlg.close()
    except RuntimeError:
        pass
    background.wait_all(10000)
    app.processEvents()
    me.close()
    me.deleteLater()
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def _menu_for(tree, scope, cid, chosen=None):
    from PyQt6.QtWidgets import QMenu
    from src.ui import adapted_from_ui, adaptation_ui
    menu = QMenu()
    menu.addMenu(QMenu("Move to", menu))
    menu.addAction("Delete Chapter")
    tree._menu_target = (scope, cid)
    tree._menu_chapters = chosen
    try:
        adapted_from_ui.add_to_chapter_menu(tree, menu)
        adaptation_ui.add_to_chapter_menu(tree, menu)
    finally:
        tree._menu_target = None
        tree._menu_chapters = None
    return menu


def _sub(menu, title):
    return next((a.menu() for a in menu.actions() if a.menu() is not None
                 and a.text() == title), None)


def _wait(app, dlg, timeout=10.0):
    import time
    from src.ui import background
    end = time.time() + timeout
    while dlg._task is not None and time.time() < end:
        app.processEvents()
        time.sleep(0.01)
    background.wait_all(5000)
    app.processEvents()


def _start(app, me, ids, target):
    from src.ui import adaptation_ui as ui
    dlg = ui.start(me.manuscript_tree, ids, target)
    app.processEvents()
    return dlg


# ── The outline (no model) ─────────────────────────────────────────────

def test_the_outline_holds_every_scene_in_order_with_people_lines_and_length(tmp_path):
    from src.data import runtime
    p = _project(tmp_path)
    fall = p.subprojects[0].id
    with pk.as_manuscript(p, fall):
        assert runtime.set_target(p, runtime.CHAPTER, 18, 25)
    briefs = ad.scenes(p, ["c2"])
    assert [b.scene for b in briefs] == [1, 2, 3] and {b.of for b in briefs} == {3}
    text = ad.outline_text(p, fall, ["c2"], briefs)
    heads = [l for l in text.split("\n") if l.startswith("## [ ] ")]
    assert heads == ["## [ ] “The Pier”, scene 1: Mara ran to the pier. The storm broke at dusk…",
                     "## [ ] “The Pier”, scene 2: At the station Dr. Voss counted three ships on "
                     "the…",
                     "## [ ] “The Pier”, scene 3: Morning came grey over Ash Road. Mara burned the "
                     "letter."]
    assert text.startswith("Adapted from “The Pier” (Night Shift). Target: 18–25 min for each "
                           "episode. The source: ")
    assert "about 1 min said" in text.split("\n")[0] or "under 1 min said" in text.split("\n")[0]
    assert "People: Walt Hensley, Mara Quell." in text            # who speaks, who is named
    assert "> “I told them twice about the lantern,”" in text
    assert "> “Three ships, and none of them came back,”" in text
    assert "Chapter" not in text                                  # named by title in a podcast
    # Several parts: every scene of each, in the project's order.
    many = ad.scenes(p, ["c3", "c2", "c1"])
    assert [(b.source_id, b.scene) for b in many] == [("c1", 1), ("c2", 1), ("c2", 2), ("c2", 3),
                                                      ("c3", 1)]
    # A novel gets no target line, only the source's length.
    line = ad.target_line(p, None, ["f1"])
    assert line.startswith("The source: ") and "target" not in line.lower()
    assert [e.text for e in ad.events(briefs)] == [h[len("## [ ] "):] for h in heads]


# ── The menu ───────────────────────────────────────────────────────────

def test_the_trees_right_click_offers_each_other_manuscript_and_a_new_one(app, tmp_path):
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    pk.set_current(p)
    me = _editor(app, p)
    menu = _menu_for(me.manuscript_tree, None, "c2")
    titles = [a.text() for a in menu.actions() if not a.isSeparator()]
    assert titles == ["Move to", "Adapted from", "Adapt into", "Delete Chapter"]
    sub = _sub(menu, "Adapt into")
    assert [a.text() for a in sub.actions() if not a.isSeparator()] == [
        "📘 The Fall · Podcast", "＋ New manuscript…"]
    assert sub.actions()[0].toolTip() == "A new episode at the end of The Fall."
    assert all(a.isEnabled() for a in sub.actions())
    # from the season: the novel (its own manuscript is not offered)
    menu = _menu_for(me.manuscript_tree, sid, "f1")
    sub = _sub(menu, "Adapt into")
    assert [a.text() for a in sub.actions() if not a.isSeparator()] == [
        "📖 Night Shift · Novel", "＋ New manuscript…"]
    # a project of one manuscript: only a new one; an unsaved project: greyed, saying why
    (tmp_path / "one").mkdir()
    q = _project(tmp_path / "one", subproject=False)
    me2 = _editor(app, q, "c1")
    menu = _menu_for(me2.manuscript_tree, None, "c1")
    sub = _sub(menu, "Adapt into")
    assert [a.text() for a in sub.actions()] == ["＋ New manuscript…"]
    q.project_path = ""
    menu = _menu_for(me2.manuscript_tree, None, "c1")
    sub = _sub(menu, "Adapt into")
    assert not sub.actions()[0].isEnabled() and "Save the project first" in sub.menuAction().toolTip()
    assert not pk.kind_path(q).exists() or "adapted_from" not in _kind_json(q)
    _close(app, me2)
    _close(app, me)


# ── Making the part ────────────────────────────────────────────────────

def test_adapt_into_makes_a_new_planned_part_linked_and_open_and_leaves_the_source(app, tmp_path):
    from src.data import series_status as ss
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    pk.set_current(p)
    me = _editor(app, p)
    source_file = None
    for f in Path(tmp_path).rglob("*.md"):
        if "chapter_002" in str(f) and "subprojects" not in str(f) and "revision" in f.name:
            source_file = f
    before = source_file.read_bytes()
    said = []
    me.manuscript_tree.announce = lambda text, undo=True, undo_fn=None: said.append(text)
    dlg = _start(app, me, ["c2"], sid)
    fall = p.get_subproject(sid).manuscript
    assert [c.id for c in fall.chapters][0] == "f1" and len(fall.chapters) == 2   # never over one
    new = fall.chapters[1]
    assert new.number == 2 and new.title == "The Pier" and new.content == ""
    assert ss.status(p, sid, new) == ss.PLANNED and ss.entry(p, new.id)["status"] == ""
    assert [l.source for l in af.sources(p, new.id)] == ["c2"]                    # G.2's link
    assert "## [ ] “The Pier”, scene 3" in new.planning.outline
    assert len(new.planning.events) == 3
    from src.ai import plan_match                        # 7.3 reads them as the part's plan
    assert [e.text for e in plan_match.planned_events(new)][0].startswith("“The Pier”, scene 1")
    assert p.active_subproject_id == sid and me._current_chapter_id == new.id     # opened
    assert said[-1].startswith("Made episode 2 “The Pier” in The Fall, adapted from “The Pier” "
                               "(Night Shift).")
    assert dlg.isVisible() and dlg.draft_btn.isEnabled() and not dlg.accept_btn.isVisible()
    assert "scene 1" in dlg.view.toPlainText()
    reopened = WriterProject.load_project(p.project_path)                         # saved
    assert [c.title for c in reopened.get_subproject(sid).manuscript.chapters] == ["Low Tide",
                                                                                  "The Pier"]
    assert source_file.read_bytes() == before and p.find_chapter("c2").content == PIER
    _close(app, me)


def test_several_parts_go_into_one_new_part(app, tmp_path):
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    pk.set_current(p)
    me = _editor(app, p)
    me.manuscript_tree.announce = lambda *a, **k: None
    menu = _menu_for(me.manuscript_tree, None, "c2", chosen=[(None, "c1"), (None, "c2")])
    sub = _sub(menu, "Adapt into")
    assert "The 2 chosen parts become one new part." in sub.menuAction().toolTip()
    sub.actions()[0].trigger()                           # made once the menu has closed
    assert len(p.get_subproject(sid).manuscript.chapters) == 1
    for _ in range(3):
        app.processEvents()
    new = p.get_subproject(sid).manuscript.chapters[-1]
    assert new.title == "The Storm to The Pier"
    assert [l.source for l in af.sources(p, new.id)] == ["c1", "c2"]
    assert len(new.planning.events) == 4
    _close(app, me)


def test_new_manuscript_asks_a_name_and_kind_and_holds_the_part(app, tmp_path, monkeypatch):
    from src.ui import adaptation_ui as ui
    p = _project(tmp_path, subproject=False)
    pk.set_current(p)
    me = _editor(app, p)
    me.manuscript_tree.announce = lambda *a, **k: None
    asked = []
    monkeypatch.setattr(ui, "ask_new", lambda parent, project, scope: asked.append(scope)
                        or ("Night Shift: the podcast", "podcast"))
    dlg = _start(app, me, ["c2"], ui.NEW)
    assert asked == [None]
    sp = p.subprojects[0]
    assert sp.name == "Night Shift: the podcast" and pk.kind_of(p, sp.id) == "podcast"
    assert [c.title for c in sp.manuscript.chapters] == ["The Pier"]
    assert af.sources(p, sp.manuscript.chapters[0].id)[0].source == "c2"
    assert "Episode 1 “The Pier” in Night Shift: the podcast (Podcast)" in dlg.what.text()
    _close(app, me)


# ── The draft (a fake model) ───────────────────────────────────────────

def test_draft_it_holds_the_draft_until_accept_in_the_spoken_voice(app, tmp_path, monkeypatch):
    from src.ai import format_voice
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    pk.set_current(p)
    me = _editor(app, p)
    me.manuscript_tree.announce = lambda *a, **k: None
    llm = FakeLLM()
    monkeypatch.setattr(ad, "get_llm", lambda: llm)
    seen = []
    real = ad.voice_for
    monkeypatch.setattr(ad, "voice_for", lambda project, scope: seen.append(scope)
                        or real(project, scope))
    dlg = _start(app, me, ["c2"], sid)
    new_id = dlg.chapter_id
    source_before = _files(Path(tmp_path) / "chapters")
    dlg.draft()
    _wait(app, dlg)
    assert seen == [sid]                                            # the season's voice (G.13)
    assert len(llm.prompts) == 3                                    # one section a scene
    assert "speaker's lines after their label in capitals" in llm.prompts[0]
    assert "Keep every fact and invent none" in llm.prompts[0]
    assert "invent none" in llm.systems[0]
    assert "Three ships, and none of them came back" in llm.prompts[1]
    assert dlg.voice is not None and dlg.voice.to_prompt()[:120] in llm.prompts[0]
    new = p.find_chapter(new_id)
    assert new.content == "" and me.current_chapter_editor.editor.toPlainText() == ""
    assert dlg.accept_btn.isVisible() and dlg.discard_btn.isVisible()
    assert "Drafted by fake-7b: 3 section(s)" in dlg.status.text()
    assert format_voice.note(dlg.voice) in dlg.status.text()
    assert dlg.missing.text() == "What the model could not place: the letter's colour."
    assert "HOST: Mara ran to the pier at dusk, section 3." in dlg.view.toPlainText()
    assert dlg.accept_draft()
    text = me.current_chapter_editor.editor.toPlainText()
    assert text.startswith("## Part 1\nHOST: Mara ran to the pier at dusk, section 1.\n"
                           "MARA: I told them twice.\n[SOUND: rain]")   # a script, as written
    me._flush_current_chapter()
    assert p.find_chapter(new_id).content.strip() == text.strip()
    assert _files(Path(tmp_path) / "chapters") == source_before      # the original unchanged
    assert p.find_chapter("c2").content == PIER
    me.current_chapter_editor.editor.undo()                         # Ctrl+Z takes it out
    assert me.current_chapter_editor.editor.toPlainText() == ""
    _close(app, me)


def test_accept_never_writes_over_text_the_writer_typed_meanwhile(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    pk.set_current(p)
    me = _editor(app, p)
    me.manuscript_tree.announce = lambda *a, **k: None
    monkeypatch.setattr(ad, "get_llm", lambda: FakeLLM())
    dlg = _start(app, me, ["c1"], sid)
    dlg.draft()
    _wait(app, dlg)
    me.current_chapter_editor.editor.setPlainText("My own opening.")
    assert not dlg.accept_draft()
    assert me.current_chapter_editor.editor.toPlainText() == "My own opening."
    assert "on the clipboard" in dlg.status.text()
    assert QApplication.clipboard().text().startswith("## Part 1")
    _close(app, me)


def test_stop_keeps_what_is_drafted(app, tmp_path, monkeypatch):
    import threading
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    pk.set_current(p)
    me = _editor(app, p)
    me.manuscript_tree.announce = lambda *a, **k: None
    hold = threading.Event()
    llm = FakeLLM(hold=hold)
    monkeypatch.setattr(ad, "get_llm", lambda: llm)
    dlg = _start(app, me, ["c2"], sid)
    dlg.draft()
    import time
    end = time.time() + 10
    while not dlg.sections and time.time() < end:
        app.processEvents()
        time.sleep(0.01)
    dlg.stop()
    hold.set()
    _wait(app, dlg)
    assert len(dlg.sections) == 1 and "(stopped)" in dlg.status.text()
    assert len(llm.prompts) <= 2                                     # no third section asked
    assert dlg.accept_btn.isVisible()
    _close(app, me)


def test_discard_keeps_the_empty_planned_part_or_removes_it_when_asked(app, tmp_path,
                                                                     monkeypatch):
    from src.ui import adaptation_ui as ui
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    pk.set_current(p)
    me = _editor(app, p)
    me.manuscript_tree.announce = lambda *a, **k: None
    monkeypatch.setattr(ad, "get_llm", lambda: FakeLLM())
    dlg = _start(app, me, ["c2"], sid)
    new_id = dlg.chapter_id
    dlg.draft()
    _wait(app, dlg)
    answers = ["keep"]
    monkeypatch.setattr(ui, "ask_discard", lambda parent, text: answers.pop(0))
    assert dlg.discard() == "keep"
    new = p.find_chapter(new_id)
    assert new is not None and new.content == "" and new.planning.events
    assert me.current_chapter_editor.editor.toPlainText() == ""
    assert dlg.draft_btn.isVisible() and not dlg.accept_btn.isVisible()
    dlg.draft()
    _wait(app, dlg)
    answers.append("remove")
    assert dlg.discard() == "remove"
    assert p.find_chapter(new_id) is None and af.sources(p, new_id) == []
    assert [c.id for c in p.get_subproject(sid).manuscript.chapters] == ["f1"]
    assert af.adaptations(p, "c2") == [] and p.find_chapter("c2").content == PIER
    reopened = WriterProject.load_project(p.project_path)
    assert [c.id for c in reopened.get_subproject(sid).manuscript.chapters] == ["f1"]
    _close(app, me)


def test_a_failing_model_keeps_the_outline(app, tmp_path, monkeypatch):
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    pk.set_current(p)
    me = _editor(app, p)
    me.manuscript_tree.announce = lambda *a, **k: None
    monkeypatch.setattr(ad, "get_llm", lambda: FakeLLM(reply=lambda n, pr: "Error generating "
                                                                          "text: offline"))
    dlg = _start(app, me, ["c2"], sid)
    dlg.draft()
    _wait(app, dlg)
    assert "Couldn't make the draft (offline). The outline is unchanged." == dlg.status.text()
    assert "scene 1" in dlg.view.toPlainText() and not dlg.accept_btn.isVisible()
    assert p.find_chapter(dlg.chapter_id).content == ""
    _close(app, me)


def test_an_article_and_prose_are_asked_for_in_their_own_form(tmp_path):
    p = _project(tmp_path, season="journalism")
    sid = p.subprojects[0].id
    b = ad.scenes(p, ["c2"])
    first = ad.build_prompt(p, sid, b[0], 1, 3, 200)
    later = ad.build_prompt(p, sid, b[1], 2, 3, 200)
    assert "headline on a line starting #" in first and "headline" not in later
    assert "No speaker labels or cues" in first
    prose = ad.build_prompt(p, None, ad.scenes(p, ["f1"])[0], 1, 1, 200)
    assert "prose for a novel" in prose and "HOST: Nobody saw the truck" in prose
    assert ad.joined(p, None, [ad.Section(1, "", "One."), ad.Section(2, "", "Two.")]) == \
        "One.\n\n* * *\n\nTwo.\n"
    assert ad.parse_reply("Text here.\n\nNOT PLACED: the dog; the hour\n- the van") == \
        ("Text here.", ["the dog", "the hour", "the van"])
    assert ad.parse_reply("Text.\nNot placed: nothing") == ("Text.", [])
    assert ad.parse_reply("Only text.") == ("Only text.", [])


# ── A true story: the sources follow the words ─────────────────────────

def test_a_true_storys_source_links_are_carried_where_the_words_survive(app, tmp_path,
                                                                      monkeypatch):
    from src.data import source_links as sl
    from src.data import sources_store
    p = _project(tmp_path, kind="journalism")
    sid = p.subprojects[0].id
    walt = sources_store.add(p, "Walt Hensley")
    voss = sources_store.add(p, "Dr. Voss")
    c2 = p.find_chapter("c2")
    sl.make(c2, walt, "I told them twice about the lantern", 3)
    sl.make(c2, voss, "Three ships, and none of them came back", 7)
    p.save_project(p.project_path)
    text = ad.outline_text(p, sid, ["c2"])
    assert "Source: Walt Hensley (“I told them twice about the lantern”)" in text
    pk.set_current(p)
    me = _editor(app, p)
    me.manuscript_tree.announce = lambda *a, **k: None
    llm = FakeLLM(reply=lambda n, pr: ("HOST: Walt said it plainly: I told them twice about "
                                       "the lantern.\nNOT PLACED: nothing") if n == 1
                  else "HOST: The sea kept its ships.\nNOT PLACED: nothing")
    monkeypatch.setattr(ad, "get_llm", lambda: llm)
    dlg = _start(app, me, ["c2"], sid)
    dlg.draft()
    _wait(app, dlg)
    assert "quotes stay word for word" in llm.prompts[0]
    assert "Walt Hensley" not in llm.prompts[0].split("WHO IS IN IT")[0].split("THE SOURCE")[0]
    assert dlg.accept_draft()
    new = me.current_chapter_editor.chapter
    links = sl.links_in(new)
    assert [(l.referenced_id, l.content) for l in links] == [
        (walt["id"], "I told them twice about the lantern")]
    assert "1 source link(s) carried to the same words." in dlg.status.text()
    assert "Not in the draft, so not linked: Dr. Voss (“Three ships, and none of them came " \
           "back…”)." in dlg.status.text()
    assert len(sl.links_in(p.find_chapter("c2"))) == 2                # the source keeps its own
    _close(app, me)


# ── The model is the writer's choice ───────────────────────────────────

def test_adaptation_has_its_own_task_model_else_the_writing_model(monkeypatch):
    from src.config import creativeos_config as cc
    from src.ai import word_suggest
    from src.ai import task_llm
    assert "model_for_adaptation" in cc.TASK_MODEL_KEYS
    assert cc.SHARED_LLM_DEFAULTS["model_for_adaptation"] == ""
    assert cc.TASK_MODEL_LABELS["model_for_adaptation"] == "Adaptation drafts"
    assert "Writing & rephrasing" in cc.TASK_MODEL_HELP["model_for_adaptation"]
    monkeypatch.undo()                                   # the real get_llm, not the fixture's
    writing, own = object(), object()
    monkeypatch.setattr(word_suggest, "get_llm", lambda: writing)
    cfg = cc.get_creativeos_config()
    monkeypatch.setitem(cfg.settings, "model_for_adaptation", "")
    monkeypatch.setitem(cfg.settings, "model_for_general", "cloud:gemini")
    assert ad.get_llm() is writing                        # not the General model
    monkeypatch.setitem(cfg.settings, "model_for_adaptation", "cloud:claude")
    asked = []
    monkeypatch.setattr(task_llm, "build_task_llm_override",
                        lambda task, fallback=None: asked.append(task) or own)
    assert ad.get_llm() is own and asked == ["adaptation"]


# ── Nothing changes until it is used (rule 11) ─────────────────────────

@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_is_unchanged_byte_for_byte(app, tmp_path, kind, monkeypatch):
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    path = _project(tmp_path, kind, subproject=False).project_path

    def round_trip():
        p = WriterProject.load_project(path)
        pk.set_current(p)
        me = _editor(app, p, "c1")
        _menu_for(me.manuscript_tree, None, "c1")
        ad.outline_text(p, None, ["c1"])
        _close(app, me)
        p.save_project(path)
        pk.set_current(None)

    def files():                                         # each opening stamps "opened_at"
        return {k: v for k, v in _files(tmp_path).items()
                if "backup_" not in k and "companion_state" not in k}
    round_trip()
    before = files()
    round_trip()
    assert files() == before


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            p = WriterProject.load_project(str(path))
            pk.set_current(p)
            cid = p.manuscript.chapters[0].id
            me = _editor(app, p, cid)
            _menu_for(me.manuscript_tree, None, cid)
            _close(app, me)
            p.save_project(str(path))
            return p
        round_trip()
        first = path.read_bytes()
        names = sorted(f.name for f in d.iterdir())
        p = round_trip()
        assert path.read_bytes() == first
        assert not pk.kind_path(p).exists()
        assert [n for n in sorted(f.name for f in d.iterdir()) if n not in names
                and "readiness" not in n and "companion" not in n] == []
    finally:
        shutil.rmtree(d, ignore_errors=True)

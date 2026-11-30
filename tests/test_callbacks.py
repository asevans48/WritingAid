"""G.18: callbacks. Said before in the Companion (earlier parts that mention
the same people, places or topics; the promises still open), Insert a
callback, the model's promises as scored notes, and the package's
Mentioned list. Earlier parts only, by order and by date. Fake models only.
"""

import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import callbacks as cb
from src.ai import media_package as mp
from src.data import book_order as bo
from src.data import series_status as ss
from src.data import submission_store as store
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

E1 = ("HOST: Welcome to the show. Tonight I met Walt Hensley at the harbour. He told me about "
      "the lighthouse on Gull Point. We'll come back to the lighthouse in a later episode.\n"
      "HOST: Next week, the ferry timetable and why it changed.\n")
E2 = "HOST: This week, the ferry timetable. The ferry timetable changed in March.\n"
E3 = "HOST: Today the harbour council met. Walt was there, angry as ever.\n"
E4 = "HOST: Walt took us up the lighthouse at last.\n"


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import callbacks_ui, companion_panel, series_carry_ui
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    monkeypatch.setattr(callbacks_ui, "_ai_available", lambda: False)
    callbacks_ui._OPEN["open"] = False
    callbacks_ui._MODEL.clear()
    callbacks_ui._SAID.clear()
    series_carry_ui._OPEN["open"] = False
    pk.set_current(None)
    yield
    callbacks_ui._OPEN["open"] = False
    pk.set_current(None)
    pk.forget()
    cbk.unpin_all()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _podcast(tmp_path, texts=(E1, E2, E3, E4), kind="podcast"):
    p = WriterProject(name="The Fall", manuscript=Manuscript(title="The Fall"))
    p.project_path = str(tmp_path / "The Fall.writerproj")
    pk.set_kind(p, kind)
    titles = ("Low Tide", "The Ferry", "Council", "The Light")
    p.manuscript.chapters = [Chapter(id=f"e{i}", number=i, title=titles[i - 1], content=x)
                             for i, x in enumerate(texts, 1)]
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_current(p)
    return p


def _ch(p, cid):
    return p.find_chapter_with_scope(cid)[1]


# ── What is listed ──────────────────────────────────────────────────────

def test_a_planted_earlier_mention_is_listed_and_a_later_one_is_not(tmp_path):
    p = _podcast(tmp_path)
    said = cb.said_before(p, None, _ch(p, "e3"), E3)
    parts = [m.part.chapter_id for m in said.mentions]
    assert "e1" in parts                                   # Walt, in episode 1
    assert "e4" not in parts                               # later: never
    m = next(m for m in said.mentions if m.part.chapter_id == "e1")
    assert m.subject == "Walt Hensley" and "Walt Hensley" in m.sentence
    assert m.part.label == "Episode 1 “Low Tide”"
    assert cb.callback_mark(m) == "[callback: Episode 1, Walt Hensley]"
    assert all(p_.chapter_id not in ("e3", "e4") for p_ in said.parts)
    # The first episode has nothing earlier: not offered.
    assert not cb.offered(p, None, _ch(p, "e1"))
    assert cb.said_before(p, None, _ch(p, "e1"), E1).empty


def test_a_date_decides_where_both_are_set(tmp_path):
    p = _podcast(tmp_path)
    assert ss.set_date(p, "e3", "2026-12-08")
    assert ss.set_date(p, "e1", "2026-12-15")              # out after episode 3
    said = cb.said_before(p, None, _ch(p, "e3"), E3)
    assert "e1" not in [x.chapter_id for x in said.parts]
    assert ss.set_date(p, "e1", "2026-12-01")
    said = cb.said_before(p, None, _ch(p, "e3"), E3)
    m = next(m for m in said.mentions if m.part.chapter_id == "e1")
    assert m.part.when_text == "1 Dec 2026"


def test_another_format_counts_only_when_dated_before(tmp_path):
    p = _podcast(tmp_path)
    sp = p.create_subproject("Night Shift")
    sp.manuscript.chapters = [Chapter(id="v1", number=1, title="Trailer",
                                      content="Walt Hensley shows the camera his boat.\n")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    assert pk.set_manuscript_kind(p, sp.id, "video_series")
    said = cb.said_before(p, None, _ch(p, "e3"), E3)
    assert "v1" not in [x.chapter_id for x in said.parts]  # no dates: not earlier
    assert ss.set_date(p, "e3", "2026-12-08")
    with pk.as_manuscript(p, sp.id):
        assert ss.set_date(p, "v1", "2026-12-01")
    said = cb.said_before(p, None, _ch(p, "e3"), E3)
    v = next(m for m in said.mentions if m.part.chapter_id == "v1")
    assert v.part.label == "Video 1 “Trailer” (Night Shift)"
    assert cb.callback_mark(v) == "[callback: Video 1 of Night Shift, Walt Hensley]"
    with pk.as_manuscript(p, sp.id):
        assert ss.set_date(p, "v1", "2026-12-20")         # after: never
    said = cb.said_before(p, None, _ch(p, "e3"), E3)
    assert "v1" not in [x.chapter_id for x in said.parts]


def test_earlier_seasons_by_book_order_and_never_a_later_one(tmp_path):
    p = _podcast(tmp_path, texts=(E1, E2))
    s2 = p.create_subproject("Season 2")
    s2.manuscript.chapters = [Chapter(id="s1", number=1, title="Return", content=E3)]
    s3 = p.create_subproject("Season 3")
    s3.manuscript.chapters = [Chapter(id="t1", number=1, title="After", content=E4)]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    assert bo.set_order(p, [None, s2.id, s3.id])
    said = cb.said_before(p, s2.id, _ch(p, "s1"), E3)
    ids = [x.chapter_id for x in said.parts]
    assert "e1" in ids and "e2" in ids and "t1" not in ids
    assert any(m.part.chapter_id == "e1" for m in said.mentions)
    # The first season's first episode sees nothing of the later seasons.
    assert cb.earlier_parts(p, None, _ch(p, "e1")) == []


def test_an_open_promise_is_listed_until_a_later_part_mentions_it(tmp_path):
    p = _podcast(tmp_path)
    said = cb.said_before(p, None, _ch(p, "e3"), E3)
    open_ = [x.sentence for x in said.promises]
    assert any("lighthouse" in s for s in open_)            # not returned to yet
    assert not any("ferry" in s for s in open_)             # episode 2 returned to it
    assert any("ferry" in x.sentence and x.returned_in.chapter_id == "e2"
               for x in said.returned)
    lighthouse = next(x for x in said.promises if "lighthouse" in x.sentence)
    assert lighthouse.part.chapter_id == "e1" and lighthouse.about == "lighthouse"
    # This part returns to it: no longer open.
    said = cb.said_before(p, None, _ch(p, "e3"), E3 + "HOST: And the lighthouse? Still dark.\n")
    assert not any("lighthouse" in x.sentence for x in said.promises)
    # A later part (episode 4) is never read: on episode 3 it is still open.
    said = cb.said_before(p, None, _ch(p, "e3"), E3)
    assert any("lighthouse" in x.sentence for x in said.promises)


def test_the_promise_phrases_are_one_list():
    phrases = cb.promise_phrases()
    for p in ("next week", "in a later episode", "more on that later"):
        assert p in phrases
    assert cb.PROMISE_RE.search("More on that later, I promise.")
    assert cb.PROMISE_RE.search("We’ll come back to it.")          # a curly apostrophe


def test_a_regular_in_every_earlier_part_says_nothing(tmp_path):
    texts = ("HOST: Ana Ruiz here. The pier burned.\n", "HOST: Ana Ruiz here. The vote.\n",
             "HOST: Ana Ruiz here. The money.\n", "HOST: Ana Ruiz here. The pier again.\n")
    p = _podcast(tmp_path, texts=texts)
    said = cb.said_before(p, None, _ch(p, "e4"), texts[3])
    assert not any(m.subject == "Ana Ruiz" for m in said.mentions)


def test_insertion_never_replaces_text():
    assert cb.insertion("abc def", 3, "[x]") == (2, 3, "c [x]")
    assert cb.insertion("abc def", 4, "[x]") == (4, 5, "[x] d")
    assert cb.insertion("", 0, "[x]") == (0, 0, "[x]")


# ── The Companion ───────────────────────────────────────────────────────

def _editor(app, p, cid):
    from src.ui.manuscript_editor import ChapterEditor
    scope, ch = p.find_chapter_with_scope(cid)
    if scope:
        p.activate_subproject(scope)
    ed = ChapterEditor(ch, project=p)
    ed.resize(1024, 600)
    ed.show()
    app.processEvents()
    return ed


def test_said_before_in_the_companion_with_insert_a_callback(app, tmp_path):
    from src.ui import callbacks_ui
    p = _podcast(tmp_path)
    ed = _editor(app, p, "e3")
    panel = ed.companion.panel
    label = panel.said_before_label
    assert not label.isHidden() and "Said before ▸" in label.text()
    sections = len(panel.sections)
    callbacks_ui.on_link(panel, callbacks_ui.LINK)
    text = label.text()
    assert "Episode 1 “Low Tide”" in text and "Insert a callback" in text
    assert "Promises not yet returned to" in text and "not returned to yet" in text
    assert "Episode 4" not in text
    assert len(panel.sections) == sections                     # no new section
    # Insert a callback at the cursor (end of "angry"), nothing replaced.
    before = ed.editor.toPlainText()
    from PyQt6.QtGui import QTextCursor
    cur = ed.editor.textCursor()
    cur.setPosition(before.index("angry") + len("angry"))
    ed.editor.setTextCursor(cur)
    i = next(i for i, m in enumerate(panel._said_shown.mentions) if m.part.chapter_id == "e1")
    assert callbacks_ui.insert(panel, i)
    after = ed.editor.toPlainText()
    assert "angry [callback: Episode 1, Walt Hensley] as ever" in after
    assert after.replace(" [callback: Episode 1, Walt Hensley]", "") == before
    ed.editor.undo()
    assert ed.editor.toPlainText() == before
    # The first episode: no line.
    first = _editor(app, p, "e1")
    assert first.companion.panel.said_before_label.isHidden()


def test_open_goes_to_the_earlier_part_on_its_sentence(app, tmp_path):
    from src.ui import callbacks_ui
    from src.ui.manuscript_editor import ManuscriptEditor
    p = _podcast(tmp_path)
    w = ManuscriptEditor()
    w.set_project(p)
    w.load_manuscript(p.manuscript)
    w.open_chapter("e3")
    w.resize(1440, 900)
    w.show()
    app.processEvents()
    w.manuscript_tree.rebuild()
    panel = w.current_chapter_editor.companion.panel
    callbacks_ui._OPEN["open"] = True
    callbacks_ui.draw(panel)
    i = next(i for i, m in enumerate(panel._said_shown.mentions) if m.part.chapter_id == "e1")
    sentence = panel._said_shown.mentions[i].sentence
    assert callbacks_ui.open_mention(panel, i)
    app.processEvents()
    ce = w.current_chapter_editor
    assert ce.chapter.id == "e1"
    assert ce.editor.textCursor().selectedText() == sentence
    w.close()


def test_a_novel_sees_said_before_only_in_a_later_book(app, tmp_path):
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "Night Shift.writerproj")
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Storm",
                                     content="Mara Venn watched the lighthouse.\n"),
                             Chapter(id="c2", number=2, title="Pier",
                                     content="Mara Venn walked the pier.\n")]
    sp = p.create_subproject("Ash Road")
    sp.manuscript.chapters = [Chapter(id="a1", number=1, title="Return",
                                      content="Mara Venn came back.\n")]
    p.characters = [Character(id="m", name="Mara Venn", character_type="protagonist")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    ed = _editor(app, p, "c2")
    assert ed.companion.panel.said_before_label.isHidden()     # no series: as before
    assert not cb.offered(p, sp.id, _ch(p, "a1"))
    assert bo.set_order(p, [None, sp.id])
    later = _editor(app, p, "a1")
    label = later.companion.panel.said_before_label
    assert not label.isHidden()
    said = cb.said_before(p, sp.id, _ch(p, "a1"), "Mara Venn came back.\n")
    assert [m.part.label for m in said.mentions][:1] == ["Chapter 2 “Pier” (The Pier)"]


# ── With the writer's model ─────────────────────────────────────────────

class FakeLLM:
    model = "fake-reader"

    def __init__(self, reply):
        self.reply, self.prompts = reply, []

    def generate_text(self, prompt, system="", **kw):
        self.prompts.append(prompt)
        return self.reply


def _settle(app):
    from src.ui import background
    for _ in range(6):
        background.wait_all(10000)
        app.processEvents()


def test_the_models_promises_are_scored_notes(app, tmp_path, monkeypatch):
    from src.ai import task_llm
    from src.data import answer_scores
    from src.data import check_outcomes as co
    from src.ui import callbacks_ui
    p = _podcast(tmp_path)
    llm = FakeLLM('PROMISE | 1 | "He told me about the lighthouse on Gull Point" | the '
                  'lighthouse story\nPROMISE | 2 | "words that are not there at all" | x\n')
    monkeypatch.setattr(task_llm, "build_critique_llm", lambda *a, **k: llm)
    monkeypatch.setattr(callbacks_ui, "_ai_available", lambda: True)
    ed = _editor(app, p, "e3")
    panel = ed.companion.panel
    callbacks_ui.on_link(panel, callbacks_ui.LINK)
    assert "Ask the model for the promises left open" in panel.said_before_label.text()
    assert callbacks_ui.ask(panel)
    _settle(app)
    text = panel.said_before_label.text()
    assert "The model (fake-reader), a note" in text and "the lighthouse story" in text
    assert "words that are not there" not in text              # not in the part: dropped
    assert "Episode 4" not in llm.prompts[0] and "took us up" not in llm.prompts[0]
    assert "Right</a>" in text
    assert callbacks_ui.score(panel, 0, "right")
    check = answer_scores.model_check(cb.NOTE, "fake-reader")
    assert co.outcome(p, check, "script").answers == 1
    assert "you said right" in panel.said_before_label.text()
    assert not callbacks_ui.score(panel, 0, "right")           # once


def test_a_failed_model_keeps_the_plain_list(app, tmp_path, monkeypatch):
    from src.ai import task_llm
    from src.ui import callbacks_ui

    class Broken:
        model = "broken"

        def generate_text(self, *a, **k):
            raise RuntimeError("offline")
    monkeypatch.setattr(task_llm, "build_critique_llm", lambda *a, **k: Broken())
    monkeypatch.setattr(callbacks_ui, "_ai_available", lambda: True)
    p = _podcast(tmp_path)
    ed = _editor(app, p, "e3")
    panel = ed.companion.panel
    callbacks_ui.on_link(panel, callbacks_ui.LINK)
    callbacks_ui.ask(panel)
    _settle(app)
    text = panel.said_before_label.text()
    assert "answer (offline)" in text and "not returned to yet" in text


# ── The package ─────────────────────────────────────────────────────────

def test_the_package_lists_the_earlier_parts_mentioned_with_their_links(tmp_path):
    p = _podcast(tmp_path)
    assert ss.set_link(p, "e1", "https://example.org/ep1")
    notes = mp.template("podcast_notes", p, store.chapter_scope("e3"))
    assert "Mentioned\n- Episode 1 “Low Tide”: https://example.org/ep1" in notes
    assert notes.index("Mentioned") < notes.index("[Links and sources")
    assert "Mentioned" not in mp.template("podcast_notes", p, store.chapter_scope("e1"))
    assert "Mentioned" not in mp.template("podcast_notes", p, store.scope_key(None))


def test_a_videos_description_lists_them_too(tmp_path):
    p = _podcast(tmp_path, kind="video_series")
    desc = mp.template("video_description", p, store.chapter_scope("e3"))
    assert "Mentioned\n- Video 1 “Low Tide”: [link]" in desc


def test_the_models_description_keeps_the_apps_mentioned(tmp_path):
    p = _podcast(tmp_path, kind="video_series")
    llm = FakeLLM("A night at the harbour council, and Walt is angry about the sale. " * 3)
    out = mp.draft(llm, "video_description", p, store.chapter_scope("e3"))
    assert "Mentioned\n- Video 1 “Low Tide”: [link]" in out["text"]


# ── Nothing changes for a project from before ──────────────────────────

class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 28, 9, 0, 0)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_opens_shows_and_saves_unchanged(app, tmp_path, kind,
                                                                monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from src.ui import callbacks_ui
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        ch = q.manuscript.chapters[-1]
        ed = ChapterEditor(ch, project=q)
        panel = ed.companion.panel
        callbacks_ui._OPEN["open"] = True
        callbacks_ui.draw(panel)
        callbacks_ui._OPEN["open"] = False
        if kind != "novel":
            mp.template(mp.docs(q)[1], q, store.chapter_scope(ch.id)) \
                if mp.applies(q) else None
        q.save_project(path)
        pk.set_current(None)

    def files():
        return {k: v for k, v in _files(folder).items()
                if "backup_" not in k and "companion_state" not in k and "readiness" not in k}
    round_trip()
    before = files()
    round_trip()
    assert files() == before


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            for ch in q.manuscript.chapters:
                assert not cb.offered(q, None, ch)
            ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
            assert ed.companion.panel.said_before_label.isHidden()
            q.save_project(str(path))
            return q
        round_trip()
        first = path.read_bytes()
        q = round_trip()
        assert path.read_bytes() == first
        assert not pk.kind_path(q).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)

"""The writer's word on what was found (piece X.5): ``retrieval.marks``,
the chat Preview's rows (``found_rows``) and the Settings tick
(``found_settings``).

Invented text only; no model. ``conftest`` sends the log to a temporary
file and the tick to a throwaway store (off).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from src.ai import retrieval
from src.ai.retrieval import index, marks


@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


def _project(folder: Path):
    from src.models import worldbuilding_objects as w
    from src.models.project import (Chapter, Character, FreytagPyramid, Manuscript, PlotEvent,
                                    StoryPlanning, WorldBuilding, WriterProject)
    p = WriterProject(name="Invented", manuscript=Manuscript(title="Invented"))
    p.manuscript.chapters = [
        Chapter(id="c1", number=1, title="One", content=(
            "At the river ford the two sisters agreed to burn the copper ledger. "
            "Nobody else was told.\n\nRain came in off the estuary while Wenna "
            "counted lanterns on the quay and the gulls quarrelled over herring.")),
        Chapter(id="c2", number=2, title="Two", content=(
            "Morwenna rowed past the drowned chapel with a basket of cockles. "
            "The beacon smoke hung over the headland like wet wool."))]
    p.characters = [Character(id="k1", name="Wenna Tregear", character_type="major",
                              backstory="A ferry keeper who distrusts the oyster dredgers.")]
    wb = WorldBuilding()
    wb.factions = [w.Faction(id="f1", name="The Oyster Guild", faction_type=list(w.FactionType)[0],
                             description="Dredgers who own the oyster beds of the creek.")]
    p.worldbuilding = wb
    p.story_planning = StoryPlanning(freytag_pyramid=FreytagPyramid(events=[
        PlotEvent(id="e1", title="The beacon is lit",
                  description="Somebody lights the beacon on the headland at midnight.")]))
    folder.mkdir(parents=True, exist_ok=True)
    p.save_project(str(folder / "Invented.writerproj"))
    return p


@pytest.fixture
def proj(tmp_path):
    p = _project(tmp_path / "proj")
    yield p
    index.forget(p)


def _found(p, text="Wenna and the Oyster Guild at the copper ledger"):
    return retrieval.find(p, "chat", retrieval.build("chat", message=text, project=p))


def _window(p, found, *, tier="small", lookup_log=None):
    return NS(_chat_worker=NS(plan=NS(tier=tier, llm=NS(model="invented-4b")),
                              context={"_found": found}, lookup_log=lookup_log),
              current_project=p, chat_widget=NS())


def _marks_file(p) -> Path:
    return Path(p.project_path).with_name("Invented.found.json")


# ── tick off ──────────────────────────────────────────────────────────

def test_tick_off_no_log_no_links_no_file_whatever_is_clicked(qapp, proj):
    from src.ui import found_rows
    assert marks.on() is False
    f = _found(proj)
    assert f.items
    w = _window(proj, f)
    found_rows.after_reply(w, "Wenna Tregear keeps it.")
    assert not marks.log_path().exists()
    assert found_rows.for_preview(w, "old text") is None          # the tab reads as today
    r = marks.last_reply(proj)
    assert marks.mark(r, f.items[0], marks.NOT_FOR) == ""
    assert marks.mark(r, f.items[0], marks.USEFUL) == ""
    assert marks.toggle_missing(r, "plot_event:e1", "plot_event") is False
    marks.searched(proj)
    found_rows.rated(w.chat_widget, "good")
    assert not marks.log_path().exists()
    assert not _marks_file(proj).exists()


# ── tick on: the log ──────────────────────────────────────────────────

def _project_words(p, n=20):
    vocab = {"words", "chapter", "content", "faction", "character", "neighbour", "tokens",
             "parts", "items", "query", "names", "terms", "marks", "reply", "scope", "novel",
             "match", "event", "signal", "named", "weight"}
    text = " ".join(c.content for c in p.manuscript.chapters)
    text += " " + " ".join(c.backstory for c in p.characters)
    seen = []
    for word in re.findall(r"[A-Za-z]{5,}", text):
        word = word.lower()
        if word not in vocab and word not in seen:
            seen.append(word)
    assert len(seen) >= n
    return seen[:n]


def test_tick_on_a_reply_that_searched_writes_one_line_with_no_word_of_the_project(qapp, proj):
    from src.ui import found_rows
    marks.set_on(True)
    f = _found(proj)
    w = _window(proj, f)
    found_rows.after_reply(w, "Nothing here names anything.")
    rows = marks.read_log()
    assert len(rows) == 1
    line = rows[0]
    assert set(line) == {"v", "reply", "when", "task", "tier", "scope_kind", "query", "items",
                         "marks"}
    assert line["task"] == "chat" and line["tier"] == "small" and line["marks"] == []
    assert line["scope_kind"] == "novel"
    assert set(line["query"]) == {"names", "terms"} and line["query"]["names"] >= 1
    assert len(line["items"]) == len(f.items)
    for it, item in zip(line["items"], f.items):
        assert set(it) == {"kind", "rank", "parts", "tokens", "neighbour"}
        assert it["kind"] == item.kind and it["rank"] == item.rank and it["tokens"] > 0
    raw = marks.log_path().read_text(encoding="utf-8").lower()
    names = [c.name for c in proj.characters] + ["The Oyster Guild", "The beacon is lit",
                                                 "Invented", "One", "Two"]
    for name in names:
        assert not re.search(rf"\b{re.escape(name.lower())}\b", raw), name
    for word in _project_words(proj):
        assert word not in raw, word
    for item in f.items:                                   # no id names an item
        assert item.id.lower() not in raw and item.key not in raw
    # the rating knows its search and the task's model (finding P9)
    bits = found_rows.rating_bits(w.chat_widget)
    assert bits["record"] == line["reply"] and bits["model"] == "invented-4b"


def test_quiet_signals_are_logged_weak_and_never_name_an_item(qapp, proj):
    from src.ui import found_rows
    marks.set_on(True)
    f = _found(proj)
    lookups = [{"calls": [{"tool": "search_project", "params": {"query": "x"}}]}]
    w = _window(proj, f, lookup_log=lookups)
    found_rows.after_reply(w, "Wenna would never trust the Oyster Guild.")
    marks.searched(proj)                                   # within two minutes
    marks.searched(proj)                                   # once a reply
    found_rows.rated(w.chat_widget, "excellent")
    sig = [r for r in marks.read_log() if "signal" in r]
    kinds = sorted(r["signal"] for r in sig)
    assert kinds.count("named") >= 2                       # Wenna (by her short name), the guild
    assert "searched_itself" in kinds and kinds.count("searched_after") == 1
    assert "rating:excellent" in kinds
    assert all(r["weight"] == marks.WEAK for r in sig)
    raw = marks.log_path().read_text(encoding="utf-8")
    assert "Wenna" not in raw and "Oyster" not in raw


def test_the_writers_search_long_after_a_reply_is_no_signal(proj):
    marks.set_on(True)
    r = marks.new_reply(proj, _found(proj), when=1000.0)
    assert r is not None
    assert marks.searched(proj, now=1000.0 + marks.SOON + 1) is False


def test_a_reply_that_did_not_search_or_had_no_model_writes_nothing(proj):
    from src.ui import found_rows
    marks.set_on(True)
    found_rows.after_reply(_window(proj, None), "Hello.")
    found_rows.after_reply(NS(_chat_worker=NS(context={"_found": _found(proj)}),
                              current_project=proj, chat_widget=NS()), "A plain answer.")
    assert marks.read_log() == []


# ── private projects ──────────────────────────────────────────────────

def test_a_private_project_writes_no_log_line_and_its_own_marks_still_work(qapp, proj):
    from src.data import ratings_privacy
    marks.set_on(True)
    assert ratings_privacy.set_private(proj, True)
    f = _found(proj)
    r = marks.new_reply(proj, f, response="Wenna")
    assert marks.mark(r, f.items[0], marks.NOT_FOR) == marks.NOT_FOR
    assert marks.toggle_missing(r, "plot_event:e1", "plot_event") is True
    assert not marks.log_path().exists()
    data = json.loads(_marks_file(proj).read_text())
    assert data["not_for"] == [{"item": f.items[0].id, "task": "chat"}]
    assert data["should_find"][0]["item"] == "plot_event:e1"


def test_a_project_kept_on_the_writers_own_machines_writes_no_log_line(proj):
    from src.ai import own_machines
    marks.set_on(True)
    assert own_machines.set_kept(proj, True)
    try:
        marks.new_reply(proj, _found(proj))
        assert not marks.log_path().exists()
    finally:
        own_machines.set_kept(proj, False)


# ── a project's marks ─────────────────────────────────────────────────

def test_a_mark_writes_the_file_and_taking_the_only_mark_back_leaves_a_valid_file(proj):
    marks.set_on(True)
    f = _found(proj)
    r = marks.new_reply(proj, f)
    item = f.items[0]
    assert marks.mark(r, item, marks.USEFUL) == marks.USEFUL
    assert not _marks_file(proj).exists()                 # Useful is the log's alone
    assert marks.mark(r, item, marks.NOT_FOR) == marks.NOT_FOR
    data = json.loads(_marks_file(proj).read_text())
    assert data == {"v": 1, "not_for": [{"item": item.id, "task": "chat"}], "should_find": []}
    assert marks.not_for(proj, item.id, "chat")
    assert marks.mark(r, item, marks.NOT_FOR) == ""       # a second click takes it back
    data = json.loads(_marks_file(proj).read_text())
    assert data == {"v": 1, "not_for": [], "should_find": []}
    assert marks.toggle_missing(r, "plot_event:e1", "plot_event") is True
    data = json.loads(_marks_file(proj).read_text())
    assert data["should_find"] == [{"item": "plot_event:e1", "names": list(f.query_names),
                                    "task": "chat"}]
    assert marks.toggle_missing(r, "plot_event:e1", "plot_event") is False
    assert json.loads(_marks_file(proj).read_text())["should_find"] == []
    assert marks.project(proj) == {"v": 1, "not_for": [], "should_find": []}
    lines = [x for x in marks.read_log() if "mark" in x]
    assert [x["mark"] for x in lines] == ["useful", "useful", "not_for", "not_for",
                                          "should_find", "should_find"]
    for x in lines:                                       # no item's identity
        assert set(x) <= {"v", "reply", "when", "mark", "rank", "kind", "weight", "taken_back"}
    raw = marks.log_path().read_text()
    assert item.id not in raw and "plot_event:e1" not in raw and item.key not in raw


def test_a_project_never_marked_has_no_file_and_saves_byte_for_byte(qapp, tmp_path, monkeypatch):
    from datetime import datetime
    import src.models.project as model
    from src.models.project import WriterProject
    from src.ui import found_rows

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 12, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    marks.set_on(True)
    folder = tmp_path / "p"
    _project(folder)
    path = str(folder / "Invented.writerproj")

    def files():
        return {f: f.read_bytes() for f in sorted(folder.rglob("*"))
                if f.is_file() and "backup_" not in f.name}

    def round_trip():
        p = WriterProject.load_project(path)
        try:
            f = _found(p)
            w = _window(p, f)
            found_rows.after_reply(w, "Wenna Tregear.")
            view = found_rows.for_preview(w, "")
            assert view is not None and len(view.rows) == len(f.items)
            view.deleteLater()
        finally:
            index.forget(p)
        p.save_project(path)
    round_trip()
    before = files()
    round_trip()
    assert files() == before
    assert not any(f.name.endswith(".found.json") for f in folder.rglob("*"))


def test_an_unreadable_marks_file_is_set_aside_reported_once_and_no_marks_used(proj):
    from src.data import safe_store
    safe_store._reset_for_tests()
    told = []
    safe_store.set_notifier(told.append)
    try:
        marks.set_on(True)
        f = _found(proj)
        bad = _marks_file(proj)
        bad.write_text('{"v": 1, "not_for": [{"item": "' + f.items[0].id + '", "task": "chat"')
        r = marks.new_reply(proj, f)
        assert marks.state(r, f.items[0]) == ""             # no marks are used
        assert marks.project(proj) == {"v": 1, "not_for": [], "should_find": []}
        assert not bad.exists()
        aside = list(bad.parent.glob("Invented.found.json.unreadable-*"))
        assert len(aside) == 1 and '"not_for"' in aside[0].read_text()
        assert len(told) == 1 and "Invented.found.json" in told[0]
        marks.project(proj)
        assert len(told) == 1
        assert marks.mark(r, f.items[1], marks.NOT_FOR) == marks.NOT_FOR    # a new one is made
        assert json.loads(bad.read_text())["not_for"][0]["item"] == f.items[1].id
    finally:
        safe_store._reset_for_tests()


def test_an_unsaved_project_keeps_no_marks_file(tmp_path):
    from tests.test_search_mends import _project as small
    p = small()
    try:
        marks.set_on(True)
        f = _found(p, "copper ledger river ford")
        r = marks.new_reply(p, f)
        assert marks.mark(r, f.items[0], marks.NOT_FOR) == marks.NOT_FOR   # shown this session
        assert marks.path(p) is None
    finally:
        index.forget(p)


# ── Settings: the tick and Delete what was learned… ──────────────────

def _settings_host(qapp):
    from PyQt6.QtWidgets import QFormLayout, QWidget
    from src.ui import found_settings
    host = QWidget()
    form = QFormLayout(host)
    dlg = NS(config={})
    found_settings.add(dlg, form)
    dlg.host = host
    return dlg


def test_the_tick_is_off_until_ticked_and_is_saved_by_the_dialog(qapp):
    from src.ui import found_settings
    dlg = _settings_host(qapp)
    assert dlg.tune_found_cb.text() == "Tune what the app finds from my use"
    assert not dlg.tune_found_cb.isChecked()
    dlg.tune_found_cb.setChecked(True)
    updates = {}
    found_settings.save(dlg, updates)
    assert updates == {marks.SETTING: True}
    assert dlg.forget_found_btn.text() == "Delete what was learned about finding…"


def test_delete_what_was_learned_asks_first_and_removes_the_log_only(qapp, proj, monkeypatch):
    from src.ui import found_settings
    marks.set_on(True)
    f = _found(proj)
    r = marks.new_reply(proj, f)
    marks.mark(r, f.items[0], marks.NOT_FOR)
    assert marks.log_path().exists() and _marks_file(proj).exists()
    dlg = _settings_host(qapp)
    asked = []
    monkeypatch.setattr(found_settings, "ask", lambda parent: (asked.append(1), False)[1])
    dlg.forget_found_btn.click()
    assert asked == [1] and marks.log_path().exists()
    monkeypatch.setattr(found_settings, "ask", lambda parent: (asked.append(2), True)[1])
    dlg.forget_found_btn.click()
    assert asked == [1, 2]
    assert not marks.log_path().exists()
    assert _marks_file(proj).exists()                      # never a project's marks
    assert marks.not_for(proj, f.items[0].id, "chat")


# ── the Preview's rows ────────────────────────────────────────────────

def test_the_preview_shows_the_last_replys_items_as_rows_to_mark(qapp, proj):
    from src.ui import found_rows
    from src.ui.context_preview_dialog import build_context_preview
    marks.set_on(True)
    f = _found(proj)
    w = _window(proj, f)
    found_rows.after_reply(w, "Reply.")
    view = found_rows.for_preview(w, "the typed message's text")
    dlg = build_context_preview(None, rag_summary="the typed message's text", found_view=view)
    try:
        tabs = dlg.tabs
        names = [tabs.tabText(i) for i in range(tabs.count())]
        assert "🔍 RAG breakdown" in names and tabs.widget(names.index("🔍 RAG breakdown")) is view
        assert len(view.rows) == len(f.items)
        row = view.rows[0]
        assert f.items[0].name in row.title.text()
        assert "Useful" in row.links.text() and "Not for this" in row.links.text()
        assert view.now is not None and "typed message" in view.now.toPlainText()
        row._clicked(marks.NOT_FOR)
        assert "✓ Not for this" in row.links.text()
        assert marks.not_for(proj, f.items[0].id, "chat")
        row._clicked(marks.NOT_FOR)
        assert "✓" not in row.links.text()
        # Something missing? Find it…
        assert not view.find_box.isVisibleTo(view)
        view.open_find()
        assert view.find_box.isVisibleTo(view)
        view.field.setText("beacon headland midnight")
        view.search()
        labels = [view.results.item(i).text() for i in range(view.results.count())]
        assert any("The beacon is lit" in t for t in labels)
        at = next(i for i, t in enumerate(labels) if "The beacon is lit" in t)
        view._picked(view.results.item(at))
        assert view.results.item(at).text().startswith("✓ ")
        data = marks.project(proj)
        assert data["should_find"][0]["item"] == "plot_event:e1"
    finally:
        dlg.deleteLater()


def test_with_the_tick_off_the_preview_tab_reads_as_today(qapp, proj):
    from src.ui import found_rows
    from src.ui.context_preview_dialog import build_context_preview
    from PyQt6.QtWidgets import QTextEdit
    f = _found(proj)
    w = _window(proj, f)
    found_rows.after_reply(w, "Reply.")
    view = found_rows.for_preview(w, "today's text")
    assert view is None
    dlg = build_context_preview(None, rag_summary="today's text", found_view=view)
    try:
        tabs = dlg.tabs
        names = [tabs.tabText(i) for i in range(tabs.count())]
        pane = tabs.widget(names.index("🔍 RAG breakdown"))
        assert pane.findChild(QTextEdit).toPlainText() == "today's text"
    finally:
        dlg.deleteLater()


def test_before_any_reply_the_tab_is_as_today(qapp, proj):
    from src.ui import found_rows
    marks.set_on(True)
    assert found_rows.for_preview(NS(current_project=proj), "x") is None


def test_the_links_fit_at_1024_by_600_and_at_150_percent(qapp, proj):
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication
    from src.ui import found_rows
    from src.ui.context_preview_dialog import build_context_preview
    marks.set_on(True)
    f = _found(proj)
    w = _window(proj, f)
    found_rows.after_reply(w, "Reply.")
    for scale in (1.0, 1.5):
        app_font = QApplication.font()
        if scale != 1.0:
            big = QFont(app_font)
            big.setPointSizeF(app_font.pointSizeF() * scale)
            QApplication.setFont(big)
        try:
            view = found_rows.for_preview(w, "now")
            dlg = build_context_preview(None, rag_summary="now", found_view=view)
            dlg.resize(1024 - 40, 600 - 60)
            dlg.tabs.setCurrentWidget(view)
            dlg.show()
            qapp.processEvents()
            assert dlg.height() <= 600 and dlg.width() <= 1024
            for row in view.rows:
                links = row.links
                assert links.isVisible()
                right = links.mapTo(row, links.rect().topRight()).x()
                assert right <= row.width(), (scale, right, row.width())
                assert links.sizeHint().height() < 3 * links.fontMetrics().height()   # one line
            # narrow: the short words, before they wrap
            narrow = found_rows.FoundRow(marks.last_reply(proj), f.items[0], proj)
            narrow.resize(300, 80)
            narrow.show()
            qapp.processEvents()
            assert "Not this" in narrow.links.text()
            assert "Not for this" not in narrow.links.text()
            assert narrow.links.sizeHint().height() < 3 * narrow.links.fontMetrics().height()
            assert narrow.links.mapTo(narrow, narrow.links.rect().topRight()).x() <= narrow.width() <= 400
            narrow.close()
            narrow.deleteLater()
            dlg.close()
            dlg.deleteLater()
        finally:
            QApplication.setFont(app_font)


def test_the_chat_rating_keeps_the_record_id_and_old_ratings_still_read():
    from src.ai.conversation_store import ConversationMetadata, RatedConversation
    old = {"id": "x", "messages": [], "rating": "good",
           "metadata": {"project_name": "Invented", "model_name": "m"}}
    conv = RatedConversation(**old)
    assert conv.metadata.found_record is None
    m = ConversationMetadata(model_name="invented-4b", found_record="abc123")
    assert json.loads(m.model_dump_json())["found_record"] == "abc123"

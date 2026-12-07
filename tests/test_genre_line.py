"""A.49 (6 Dec): what the writer breaks on purpose, and the Genre line.

No model. ``On purpose`` is written only when used; the cards' words reach
the chat panel with a convention broken on purpose marked."""

import os
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import genre_cards as gc
from src.data import prose_extras as px
from src.models.project import Manuscript, ProseProfile, WriterProject

@pytest.fixture(autouse=True)
def every_use_on(monkeypatch):
    """These tests prove what each use does when on (A.53 turned some off)."""
    monkeypatch.setattr(gc, "OFF", ())



@pytest.fixture(autouse=True)
def none_of_mine(tmp_path, monkeypatch):
    """The writer's card folder is a scratch one (never ~/.creativeos)."""
    folder = tmp_path / "genre_cards"
    monkeypatch.setattr(gc, "own_folder", lambda: folder)
    gc._PROBLEMS.clear()
    yield folder
    gc._PROBLEMS.clear()


@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _novel():
    p = WriterProject(name="Book", manuscript=Manuscript(title="Book"))
    p.prose_profile = ProseProfile(tone="dark", genre="gothic romance")
    return p


# ── Stored format (rule 11) ───────────────────────────────────────────

def test_a_project_that_never_uses_on_purpose_saves_byte_for_byte():
    p = _novel()
    before = p.model_dump_json()
    px.set_purposes(p.prose_profile, [])
    assert p.model_dump_json() == before
    px.set_purposes(p.prose_profile, ["no happy ending"])
    import json
    assert json.loads(p.model_dump_json())["prose_profile"]["on_purpose"] == ["no happy ending"]
    px.set_purposes(p.prose_profile, [])
    assert p.model_dump_json() == before


def test_blanks_and_duplicates_are_dropped_and_order_kept():
    pp = ProseProfile()
    px.set_purposes(pp, ["  no happy ending ", "", "No Happy Ending", "the ghost is real"])
    assert px.purposes(pp) == ["no happy ending", "the ghost is real"]


def test_the_prompts_get_it_labelled_on_purpose():
    pp = ProseProfile()
    px.set_rules(pp, ["suddenly"])
    px.set_purposes(pp, ["no happy ending"])
    assert px.lines(pp)[-1] == ("On purpose", "no happy ending")
    assert "On purpose: no happy ending" in px.notes_with(pp)


# ── Standing or broken on purpose ─────────────────────────────────────

def test_no_happy_ending_breaks_the_romance_ending_and_no_other():
    cards = [gc.load("gothic"), gc.load("romance")]
    s = gc.standing(cards, ["no happy ending"])
    assert s.broken == {"romance": {"hopeful_ending"}}
    assert s.is_broken("romance", "hopeful_ending")
    assert not s.is_broken("romance", "meeting") and s.own == []


def test_a_line_that_matches_nothing_is_the_writers_own():
    s = gc.standing([gc.load("thriller")], ["second person throughout", "  "])
    assert s.broken == {} and s.own == ["second person throughout"]


def test_matching_is_whole_words_any_case():
    s = gc.standing([gc.load("gothic")], ["The GHOST is real"])
    assert s.broken == {"gothic": {"suspected_or_real"}}
    s = gc.standing([gc.load("gothic")], ["ghostly weather"])          # not "ghost"
    assert s.broken == {}


# ── The line's words ──────────────────────────────────────────────────

def _project(kind="novel"):
    p = _novel()
    if kind != "novel":
        from src.models import project_kind as pk
        pk.set_kind(p, kind)
    return p


def test_the_genre_line_names_the_genres_read():
    from src.ui import genre_line as gl
    p = _project()
    assert gl.line_text(p, "gothic romance") == "Read as Gothic and Romance."
    assert gl.line_text(p, "thriller") == "Read as Thriller."
    assert gl.line_text(p, "") == gl.NONE_READ == "No genre card is read for this."
    assert gl.line_text(p, "cookery") == gl.NONE_READ


def test_a_podcast_reads_no_card():
    from src.ui import genre_line as gl
    from src.models import project_kind as pk
    if not hasattr(pk, "set_kind"):
        pytest.skip("no set_kind")
    assert gl.line_text(_project("podcast"), "thriller") == gl.NONE_READ


def test_the_links_words_hold_every_convention_and_source_and_mark_a_break():
    from src.ui import genre_line as gl
    cards = [gc.load("gothic"), gc.load("romance")]
    text = gl.chat_text(cards, ["no happy ending", "second person throughout"])
    for card in cards:
        assert card.promise in text
        for c in card.conventions:
            assert c.name in text
            for d in c.departures:
                assert d.work in text
        for s in card.sources:
            assert s.title in text
    assert "The hopeful ending (you break this on purpose)" in text
    assert text.count("(you break this on purpose)") == 1
    assert "second person throughout" in text           # the writer's own line
    assert "not rules" in text


# ── The screen ────────────────────────────────────────────────────────

def _screen(app, genre="gothic romance", purposes=()):
    from src.ui.prose_profile_widget import ProseProfileWidget
    w = ProseProfileWidget()
    p = _project()
    w.set_project(p)
    pp = ProseProfile(genre=genre)
    px.set_purposes(pp, list(purposes))
    w.load_data(pp)
    return w, pp


def test_the_screen_loads_and_saves_on_purpose(app):
    w, pp = _screen(app, purposes=["no happy ending"])
    assert w.purpose_box.rules == ["no happy ending"]
    assert w.purpose_box.field.placeholderText().startswith("Something you break on purpose")
    w.purpose_box.field.setText("the ghost is real")
    w.purpose_box._add()
    from src.ui import prose_profile_page as ppp
    ppp.store(w, pp)
    assert px.purposes(pp) == ["no happy ending", "the ghost is real"]
    w.purpose_box._remove("del:0")
    w.purpose_box._remove("del:0")
    ppp.store(w, pp)
    assert "on_purpose" not in pp.model_dump_json()
    w.close()


def test_an_unused_screen_saves_the_profile_unchanged(app):
    from src.ui import prose_profile_page as ppp
    w, pp = _screen(app)
    before = pp.model_dump_json()
    ppp.store(w, pp)
    assert pp.model_dump_json() == before
    w.close()


def test_the_line_follows_the_field_and_the_link_fills_the_chat(app):
    w, _pp = _screen(app, purposes=["no happy ending"])
    line = w.page.genre_line
    assert "Read as Gothic and Romance." in line.text() and "What these expect" in line.text()
    w.genre_edit.setText("")
    assert "No genre card is read for this." in line.text()
    assert "What these expect" not in line.text()
    w.genre_edit.setText("thriller")
    assert "Read as Thriller." in line.text()
    said = []
    w.chat_widget = NS(add_message=lambda who, words: said.append((who, words)))
    w.genre_edit.setText("gothic romance")
    text = line.show_cards()
    assert said and said[0][1] == text and "(you break this on purpose)" in text
    w.close()


def test_an_unreadable_card_file_is_named_on_the_line(app, none_of_mine):
    none_of_mine.mkdir(parents=True)
    (none_of_mine / "romance.json").write_text("{ broken", encoding="utf-8")
    w, _pp = _screen(app)
    assert "romance.json" in w.page.genre_line.text()
    assert "Read as Gothic and Romance." in w.page.genre_line.text()
    w.close()


def test_the_button_count_rises_by_one_as_agreed(app):
    from PyQt6.QtWidgets import QPushButton
    w, _pp = _screen(app)
    w.show()
    app.processEvents()
    shown = [b.text() for b in w.findChildren(QPushButton) if b.isVisibleTo(w)]
    assert shown == ["+ Add", "+ Add"]
    import json
    from pathlib import Path
    base = json.loads((Path(__file__).resolve().parent.parent / "docs/publishing/"
                       "screens_baseline.json").read_text(encoding="utf-8"))
    assert base["screens"]["prose_profile"]["buttons"] == 2
    w.close()


@pytest.mark.parametrize("size", [(1024, 600), (960, 600)])
def test_the_page_fits_small_and_at_150(app, size):
    from src.ui.styles import get_modern_style
    before = app.styleSheet()
    app.setStyleSheet(get_modern_style())
    try:
        w, _pp = _screen(app, purposes=["no happy ending", "the ghost is real in the end"])
        w.genre_edit.setText("gothic romance with a long subgenre name that wraps")
        w.resize(*size)
        w.show()
        app.processEvents()
        for part in (w.page.genre_line, w.purpose_box, w.purpose_box.chips, w.rules_box):
            assert part.minimumSizeHint().width() < size[0] * 0.58, part
        assert w.page.genre_line.wordWrap() and w.purpose_box.chips.wordWrap()
        w.close()
    finally:
        app.setStyleSheet(before)


def test_the_chips_font_is_the_do_not_write_boxs_with_the_app_sheet(app):
    from src.ui.styles import get_modern_style
    before = app.styleSheet()
    app.setStyleSheet(get_modern_style())
    try:
        w, _pp = _screen(app, purposes=["no happy ending"])
        w.show()
        app.processEvents()
        for a, b in ((w.purpose_box.chips, w.rules_box.chips),
                     (w.purpose_box.field, w.rules_box.field),
                     (w.purpose_box.add_btn, w.rules_box.add_btn)):
            a.ensurePolished()
            b.ensurePolished()
            assert (a.font().family(), a.font().pointSizeF()) == \
                (b.font().family(), b.font().pointSizeF())
        w.close()
    finally:
        app.setStyleSheet(before)


def test_on_purpose_is_hidden_for_a_kind_with_no_genre_card_and_its_lines_kept(app):
    from src.models import project_kind as pk
    from src.ui import prose_profile_page as ppp
    from src.ui.prose_profile_widget import ProseProfileWidget
    w = ProseProfileWidget()
    p = _project()
    pk.set_kind(p, "podcast")
    w.set_project(p)
    pp = ProseProfile(genre="thriller")
    px.set_purposes(pp, ["no confrontation"])
    w.load_data(pp)
    w.show()
    app.processEvents()
    assert not w.purpose_box.isVisibleTo(w) and not w.purpose_label.isVisibleTo(w)
    assert "No genre card is read for this." in w.page.genre_line.text()
    ppp.store(w, pp)
    assert px.purposes(pp) == ["no confrontation"]           # hidden, not lost
    w.close()

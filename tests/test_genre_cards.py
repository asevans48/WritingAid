"""A.48 (6 Dec): the genre cards. No model, no Qt."""

import json
import re
from types import SimpleNamespace as NS

import pytest

from src.data import genre_cards as gc, genres


@pytest.fixture
def none_of_mine(tmp_path, monkeypatch):
    """The writer's folder is a scratch one (never ~/.creativeos)."""
    folder = tmp_path / "genre_cards"
    monkeypatch.setattr(gc, "own_folder", lambda: folder)
    gc._PROBLEMS.clear()
    return folder


def _project(genre, kind="novel"):
    from src.models import project_kind as pk
    p = NS(prose_profile=NS(genre=genre), project_path="")
    return p, kind


@pytest.fixture
def project(monkeypatch, none_of_mine):
    from src.models import project_kind as pk
    kinds = {}

    def kind_of(p, *a, **k):
        return kinds.get(id(p), "novel")
    monkeypatch.setattr(pk, "kind_of", kind_of)

    def make(genre, kind="novel"):
        p = NS(prose_profile=NS(genre=genre), project_path="")
        kinds[id(p)] = kind
        return p
    return make


def test_every_genre_the_app_knows_has_a_card(none_of_mine):
    assert set(gc.app_keys()) == set(genres.all_keys())
    for key in genres.all_keys():
        card = gc.load(key)
        assert card is not None and card.key == key and not card.own


@pytest.mark.parametrize("key", sorted(genres.all_keys()))
def test_a_card_has_every_part(key, none_of_mine):
    card = gc.load(key)
    assert card.promise.strip()
    assert len(card.conventions) >= 4
    ids = {s.id for s in card.sources} | {gc.CRAFT}
    for c in card.conventions:
        assert c.question.strip() and c.usually.strip(), c.id
        assert c.departures, f"{key}.{c.id} has no departure"
        assert c.sources and set(c.sources) <= ids, f"{key}.{c.id}: {c.sources}"
        assert c.words, c.id
        assert c.part in ("", "opening", "middle", "end"), c.id
        for d in c.departures:
            assert d.work and d.author and 1500 < d.year < 2030 and d.instead
    assert any(c.owed for c in card.conventions) or key == "literary"   # it owes no one moment
    assert 3 <= len(card.faults) <= 5
    assert len(card.shapes) >= 2 and sum(s.usual for s in card.shapes) == 1
    assert 2 <= len(card.register) <= 3
    assert len(card.short.split()) <= gc.SHORT_WORDS
    for s in card.sources:
        assert s.author and s.title and 1500 < s.year < 2030
    assert len({c.id for c in card.conventions}) == len(card.conventions)


@pytest.mark.parametrize("key", sorted(genres.all_keys()))
def test_no_convention_is_written_as_a_rule(key, none_of_mine):
    card = gc.load(key)
    for c in card.conventions:
        for words in (c.usually, c.question, c.name):
            assert not gc.RULE_WORDS.search(words), f"{key}.{c.id}: {words}"
    for r in card.register:
        assert not gc.RULE_WORDS.search(r.line), r.line
    assert not gc.RULE_WORDS.search(card.short)


@pytest.mark.parametrize("key", sorted(genres.all_keys()))
def test_no_card_quotes_a_book(key, none_of_mine):
    raw = (gc.HERE / f"{key}.json").read_text(encoding="utf-8")
    for m in re.finditer(r"[““]([^””]*)[””]|\\\"([^\\]*)\\\"", raw):
        quoted = (m.group(1) or m.group(2) or "").split()
        assert len(quoted) <= 6, f"{key}: {' '.join(quoted)}"


def test_siblings_are_not_the_same_card(none_of_mine):
    for a, b in (("horror", "gothic"), ("western", "frontier")):
        ca, cb = gc.load(a), gc.load(b)
        assert {c.id for c in ca.conventions}.isdisjoint({c.id for c in cb.conventions}) or \
            ca.promise != cb.promise
        assert ca.promise != cb.promise and ca.short != cb.short


# ── Which genres a project names ──────────────────────────────────────

def test_genres_in_the_order_typed(project):
    assert [c.key for c in gc.cards_for(project("gothic romance"))] == ["gothic", "romance"]
    assert [c.key for c in gc.cards_for(project("romance, gothic"))] == ["romance", "gothic"]
    assert [c.key for c in gc.cards_for(project("noir thriller"))] == ["thriller"]
    assert [c.key for c in gc.cards_for(project("science-fiction noir"))] == ["scifi", "thriller"]


def test_the_longer_name_wins(project):
    assert [c.key for c in gc.cards_for(project("planetary romance"))] == ["scifi"]


def test_a_misspelling_is_forgiven(project):
    assert [c.key for c in gc.cards_for(project("horro"))] == ["horror"]


def test_at_most_two(project):
    assert len(gc.cards_for(project("gothic romance mystery thriller"))) == 2


def test_no_genre_no_card(project):
    assert gc.cards_for(project("")) == []
    assert gc.cards_for(project("   ")) == []
    assert gc.cards_for(None) == []


def test_a_kind_without_genre_figures_gets_none(project):
    assert gc.cards_for(project("thriller", kind="podcast")) == []
    assert gc.cards_for(project("thriller", kind="video_series")) == []


# ── Two at once ───────────────────────────────────────────────────────

def test_a_blend_keeps_both_and_names_their_tension(none_of_mine):
    b = gc.blend([gc.load("gothic"), gc.load("romance")])
    assert [c.key for c in b.cards] == ["gothic", "romance"]
    assert b.name == "Gothic and Romance"
    assert len(b.tensions) == 1 and "romance" in b.tensions[0].lower()


def test_the_genre_typed_first_gives_the_tension(none_of_mine):
    ab = gc.blend([gc.load("mystery"), gc.load("thriller")]).tensions
    ba = gc.blend([gc.load("thriller"), gc.load("mystery")]).tensions
    assert len(ab) == 1 and len(ba) == 1 and ab != ba
    assert ab[0].startswith("Mystery") and ba[0].startswith("Thriller")


def test_a_blend_with_no_tension_written_has_none(none_of_mine):
    assert gc.blend([gc.load("horror"), gc.load("western")]).tensions == []
    assert gc.blend([gc.load("horror")]).tensions == []


def test_every_tension_names_a_genre_with_a_card(none_of_mine):
    keys = set(gc.app_keys())
    for card in gc.all_cards():
        for other, line in card.tensions:
            assert other in keys and other != card.key and line.endswith("?")


# ── The writer's own cards ────────────────────────────────────────────

def _write(folder, key, **change):
    folder.mkdir(parents=True, exist_ok=True)
    d = json.loads((gc.HERE / "mystery.json").read_text(encoding="utf-8"))
    d.update(change, key=key)
    (folder / f"{key}.json").write_text(json.dumps(d), encoding="utf-8")


def test_a_writers_file_replaces_the_apps_card(none_of_mine):
    _write(none_of_mine, "mystery", promise="My own promise.")
    card = gc.load("mystery")
    assert card.promise == "My own promise." and card.own
    assert "(your own card)" in gc.as_text(card)


def test_a_writers_new_key_adds_a_genre(project, none_of_mine):
    _write(none_of_mine, "cozy", name="Cozy", aliases=["cosy", "cozy"], promise="Tea and murder.")
    assert "cozy" in [c.key for c in gc.all_cards()]
    assert [c.key for c in gc.cards_for(project("a cosy village tale"))] == ["cozy"]


def test_an_unreadable_file_is_not_an_empty_card(none_of_mine):
    none_of_mine.mkdir(parents=True)
    (none_of_mine / "romance.json").write_text("{ not json", encoding="utf-8")
    card = gc.load("romance")
    assert card is not None and not card.own and card.conventions
    assert "romance.json" in gc.problems()


def test_loading_writes_nothing(none_of_mine, tmp_path):
    before = sorted(p.name for p in gc.HERE.iterdir())
    gc.all_cards()
    gc.cards_for(NS(prose_profile=NS(genre="gothic romance")))
    assert sorted(p.name for p in gc.HERE.iterdir()) == before
    assert not none_of_mine.exists()


# ── The words for the writer ──────────────────────────────────────────

def test_the_cards_words_hold_every_convention_and_source(none_of_mine):
    card = gc.load("romance")
    text = gc.as_text(card, broken={"hopeful_ending"})
    for c in card.conventions:
        assert c.name in text
    for s in card.sources:
        assert s.title in text
    assert "The hopeful ending (you break this on purpose)" in text
    assert "Regis (2003)" in text and "Romance Writers of America" in text


def test_the_uses_are_as_measured():
    """A.53: the critique on; outline and draft off until the writer says."""
    assert gc.on("critique") and not gc.on("outline") and not gc.on("draft")
    assert not gc.on("rephrase")

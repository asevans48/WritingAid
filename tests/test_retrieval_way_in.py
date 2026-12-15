"""One way in to the search (piece X.4): ``src/ai/retrieval``.

On X.2's invented project (X.1's, with facts planted in it). Invented text
only; no model.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from types import MethodType, SimpleNamespace as NS

import pytest

from src.ai import retrieval
from src.ai.retrieval import gather, index, query as rq, tasks

ROOT = Path(__file__).resolve().parents[1]
BEFORE = ROOT / "tests" / "data" / "x4_found_before.json"
BASELINE = ROOT / "docs" / "publishing" / "retrieval_baseline.json"
X2_FIGURE = 0.5388          #: overall nDCG at 10 after X.2 (round 177)


@pytest.fixture(scope="module")
def bench(tmp_path_factory):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from tests.fits.env import isolated
    from tests.retrieval import runners
    folder = tmp_path_factory.mktemp("way_in")
    with isolated(folder / "settings"):
        b = runners.Bench(folder / "bench")
        with b.library_on():
            yield b
    index.forget(b.big.project)
    del app


def _count(text):
    from src.ai import context_budget
    return context_budget.count(None, text)


# ── the index ─────────────────────────────────────────────────────────

def _small():
    from tests.test_search_mends import _project
    return _project()


def test_one_index_for_a_project_across_the_screens_paths(monkeypatch):
    from src.ai.enhanced_rag import EnhancedRAGSystem
    from src.ui import passage_critique_dialog, world_word_dialog, rephrase_dialog
    from src.video_studio import ai_director
    from src.ai.retrieval import sites
    built = []
    plain = EnhancedRAGSystem.rebuild_index
    monkeypatch.setattr(EnhancedRAGSystem, "rebuild_index",
                        lambda self, *a, **k: (built.append(self), plain(self, *a, **k))[1])
    p = _small()
    try:
        first = index.for_project(p)
        # passage critique
        passage_critique_dialog._project_search(p)("the copper ledger at the river ford")
        # World word
        ww = NS(project=p, selected_text="ledger", surrounding_before="the sisters burn the copper ",
                surrounding_after=" at the ford.", chapter=p.manuscript.chapters[0])
        world_word_dialog.WorldWordDialog._found_worldbuilding(ww)
        # Rephrase
        rd = NS(project=p, _rag=None)
        rd._get_rag = MethodType(rephrase_dialog.RephraseDialog._get_rag, rd)
        shared = rd._get_rag()
        # Strengthen and Analyze and enrich
        retrieval.find(p, "strengthen", retrieval.build("strengthen", kind="faction",
                                                         name="The Oyster Guild"))
        sites.enrich_found(p, "factions", p.worldbuilding.factions[0])
        # the editor's two search windows
        screen = index.for_screen(p)
        screen.search("ledger")
        # the Video Studio's director (the window's index)
        ai_director._gather_rag_context("the beacon on the headland", first)
        assert len(built) == 1 and built[0] is first
        assert shared._rag is first and screen._rag is first
    finally:
        index.forget(p)


def test_a_changed_chapter_is_found_after_touch():
    p = _small()
    try:
        rag = index.for_project(p)
        assert not retrieval.find(p, "lookup", "zebra mussel", kinds=["chapter"]).items
        p.manuscript.chapters[0].content += "\n\nA zebra mussel clung to the ferry's hull."
        index.touch(p)
        assert index.for_project(p) is rag
        got = retrieval.find(p, "lookup", "zebra mussel", kinds=["chapter"])
        assert any("zebra mussel" in i.text for i in got.items)
    finally:
        index.forget(p)


def test_a_refresh_gives_the_index_a_rebuild_gives():
    from src.ai.enhanced_rag import EnhancedRAGSystem
    p = _small()
    a = EnhancedRAGSystem(project=p)
    a.rebuild_index()
    p.characters[0].backstory = "A ferry keeper who once rowed the bishop across."
    p.worldbuilding.factions = []
    a.refresh_index()
    b = EnhancedRAGSystem(project=p)
    b.rebuild_index()

    def docs(r):
        return {k: d.content for k, d in r.search_engine.tfidf_index.documents.items()}
    assert docs(a) == docs(b)
    assert not any(k.startswith("faction_") for k in docs(a))


def test_the_windows_index_is_the_projects_and_screens_read_every_manuscript():
    from src.ai.enhanced_rag import EnhancedRAGSystem
    p = _small()
    mine = EnhancedRAGSystem(project=p)
    mine.rebuild_index()
    mine.chapter_scope_filter = {"some-novella"}
    try:
        index.adopt(p, mine)
        assert index.for_project(p) is mine
        # A screen sees chapters of every manuscript, as its own index did.
        hits = index.for_screen(p).search("copper ledger", source_types=["chapter_content"])
        assert hits
        assert mine.chapter_scope_filter == {"some-novella"}      # the window's own, untouched
    finally:
        index.forget(p)
    assert index.held() == 0 or index._entry(p) is None


# ── the query ─────────────────────────────────────────────────────────

def test_another_name_resolves_to_the_full_name(bench):
    q = retrieval.build("chat", message="Tell me about Iso.", project=bench.big.project,
                        rag=bench.rag_window)
    assert "Isolde Annear" in q.names and "Isolde Annear" in q.text


def test_a_name_already_written_is_not_added_twice(bench):
    q = retrieval.build("lookup", message="Tamsin compass barge", project=bench.big.project,
                        rag=bench.rag_window)
    assert q.text == "Tamsin compass barge"


def test_an_800_word_passage_gives_a_query_under_40_words(bench):
    words = " ".join(bench.big.chapter(12).content.split()[:800])
    assert len(words.split()) == 800
    q = retrieval.build("rephrase", selection=words, project=bench.big.project,
                        rag=bench.rag_window)
    assert 0 < rq.words(q.text) < 40
    assert len(q.terms) <= rq.TERMS


def test_proceed_after_a_turn_about_a_faction_asks_about_the_faction(bench):
    turns = [{"role": "user", "content": "Who works the gates at Tidewell?"},
             {"role": "assistant", "content": "Shall I tell you more about the Key Guild?"}]
    q = retrieval.build("chat", message="proceed", turns=turns, project=bench.big.project,
                        rag=bench.rag_window)
    assert "The Key Guild" in q.names and "Key Guild" in q.text
    found = retrieval.find(bench.big.project, "chat", q, rag=bench.rag_window)
    assert found.ids[0] == "faction:f4"


def test_a_message_with_its_own_words_borrows_nothing(bench):
    turns = [{"role": "assistant", "content": "Shall I tell you more about the Key Guild?"}]
    q = retrieval.build("chat", message="Who controls the sluices at night here?", turns=turns,
                        project=bench.big.project, rag=bench.rag_window)
    assert "Key Guild" not in q.text


def test_the_selected_word_reads_only_its_own_sentence():
    assert rq.own_sentence("Rain fell. Isolde rang the bell, and the ",
                           " lifted their oars. Night came.") == \
        "Isolde rang the bell, and the lifted their oars."


# ── find ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("task,room", [("world_word", 150), ("world_word", 600),
                                       ("chat", 300), ("chat", 1500), ("lookup", 400)])
def test_find_is_never_over_its_room(bench, task, room):
    for message in ("Tell me about the Oar Guild.", "What happens at Harrow Point?",
                    "the drowned bell's clapper"):
        f = retrieval.find(bench.big.project, task, message, room, rag=bench.rag_window)
        assert f.items, message
        assert _count(f.text()) <= room, (task, room, message)
        assert f.used <= room


def test_an_item_too_long_is_trimmed_around_its_matching_words():
    text = ("Faction: The Weir Guild. " + " ".join(f"Filler sentence {i}." for i in range(60))
            + " The wardens keep the iron keys to the sluices. " +
            " ".join(f"More filler {i}." for i in range(60)))
    cut = gather.around(text, ["sluices"], lambda t: len(t) <= 200)
    assert cut.startswith("Faction: The Weir Guild. …")
    assert "iron keys to the sluices." in cut and len(cut) <= 200
    # No match: whole sentences from the start, as found_cut cuts.
    assert gather.around(text, ["zebra"], lambda t: len(t) <= 80).startswith("Faction:")


def test_the_gathering_goes_on_past_a_long_item():
    from tests.test_search_mends import LONG
    p = _small()
    p.characters[0].backstory = LONG                      # 400 sentences about the ferry
    try:
        f = retrieval.find(p, "world_word", "Wenna ferry estuary oarsman Oyster Guild beacon", 300)
        assert f.items[0].id == "character:k1" and f.items[0].trimmed
        assert len(f.items) >= 2 and _count(f.text()) <= 300
    finally:
        index.forget(p)


def test_nothing_the_prompt_holds_is_found(bench):
    have = retrieval.Have.of(chapter_ids=["n14"], item_ids=["myth:m0", "place:p2"])
    f = retrieval.find(bench.big.project, "chat", "the drowned bell's clapper at Harrow Point",
                       have=have, rag=bench.rag_window)
    assert f.items
    for i in f.items:
        assert i.id not in have.item_ids
        assert not i.id.startswith("chapter_content:chcontent_n14_")
        assert i.id != "chapter_planning:chplan_n14"
    assert f.left_out.get("already in the prompt", 0) >= 1


def test_text_the_prompt_holds_is_not_found_again(bench):
    from tests.retrieval.project import SCENES
    held = next(c for c in bench.big.novel if c.id == "n14").content   # the clapper scene
    assert SCENES["n14"] in held
    f = retrieval.find(bench.big.project, "chat", "the drowned bell's clapper",
                       have=retrieval.Have.of(text=held), rag=bench.rag_window)
    assert "chapter_content:chcontent_n14_0" not in f.ids


def test_strengthen_never_gets_its_own_card(bench):
    from tests.retrieval import cases as cs
    for c in cs.by_task("strengthen"):
        own = bench._own_id(c)
        assert own
        f = retrieval.find(bench.big.project, "strengthen",
                           retrieval.build("strengthen", kind=c.kind, name=c.query),
                           have=retrieval.Have.of(item_ids=[own]), rag=bench.rag_window)
        assert own not in f.ids, c.name


def test_a_chapter_3_check_never_gets_chapter_20(bench):
    p = bench.big.project
    ch3 = next(c for c in bench.big.novel if c.id == "n03")
    text = " ".join(ch3.content.split()[:800])
    search = retrieval.provider(p, "critique", rag=bench.rag_window, chapter_from_query=True)
    out = search(text, ["chapter", "subplot", "character"], hops=1)
    assert out
    pos = gather._positions(p)
    f = retrieval.last()
    assert f is not None and f.items
    for i in f.items:
        assert "n03" not in i.id                  # its own chapter is in the prompt
        cid = i.id.split("_")[1] if i.id.startswith(("chapter_content:", "chapter_planning:")) else ""
        if cid in pos and pos[cid][0] == pos["n03"][0]:
            assert pos[cid][1] < pos["n03"][1], i.id
    # Without the bar, the same search does read later chapters.
    free = retrieval.find(p, "lookup", "river ford salt ledger", kinds=["chapter"],
                          rag=bench.rag_window)
    assert "chapter_content:chcontent_n20_0" in free.ids


def test_a_private_value_never_appears(monkeypatch):
    p = _small()
    from src.data import private_terms
    monkeypatch.setattr(private_terms, "terms", lambda project: ["Wenna Tregear", "copper ledger"])
    try:
        for task, q in (("chat", "Wenna ferry keeper"), ("world_word", "copper ledger river ford"),
                        ("lookup", "Wenna")):
            f = retrieval.find(p, task, q)
            assert f.items, task
            text = f.text()
            assert "Wenna Tregear" not in text and "copper ledger" not in text.lower()
            assert "[private]" in text
    finally:
        index.forget(p)


def test_blocks_are_labelled_by_what_they_are(bench):
    f = retrieval.find(bench.big.project, "world_word", "Oar Guild oarmasters bell",
                       rag=bench.rag_window)
    text = f.text()
    assert "[FROM YOUR WORLD · FACTION: The Oar Guild]" in text
    lines = retrieval.find(bench.big.project, "chat", "Oar Guild", rag=bench.rag_window).text()
    assert "  - [FROM YOUR WORLD · faction] The Oar Guild" in lines
    # Earlier chapters, in the project's own word.
    later = retrieval.find(bench.big.project, "rephrase", "river ford salt ledger", upto="n25",
                           rag=bench.rag_window)
    assert any(i.kind == "chapter_content" for i in later.items)
    assert "[FROM EARLIER CHAPTERS · CHAPTER_CONTENT:" in later.text()


def test_the_library_is_labelled_as_not_the_writers_story(bench):
    f = retrieval.find(bench.big.project, "world_word", "lighthouse keeper wicks", 2000,
                       rag=bench.rag_window)
    assert any(i.kind == "library" for i in f.items)
    assert "[REFERENCE, not your story · " in f.text()
    chat = retrieval.find(bench.big.project, "chat", "lighthouse keeper wicks", 2000,
                          rag=bench.rag_window)
    assert not any(i.kind == "library" for i in chat.items)       # the chat's row: no library


def test_the_record_holds_no_text_and_no_names(bench):
    f = retrieval.find(bench.big.project, "chat", "Tell me about the Oar Guild.",
                       rag=bench.rag_window)
    rec = json.dumps(f.record())
    assert f.items
    for i in f.items:
        assert i.name not in rec and i.text[:30] not in rec and i.id not in rec
    assert set(f.record()["items"][0]) == {"key", "kind", "rank", "score", "parts", "why",
                                           "trimmed"}


def test_every_row_names_where_it_came_from_and_real_kinds():
    from src.ai import search_kinds
    for r in tasks.ROWS.values():
        assert r.came_from and r.room > 0
        for g in r.groups:
            assert set(g.kinds) <= set(search_kinds.INDEX), (r.task, g.kinds)
    assert tasks.room("rephrase") == 1000             # no model: today's figure


def test_the_room_follows_a_small_window_and_keeps_todays_figure_on_a_large_one():
    small = NS(context_tokens=4096, output_tokens=512, model_name="tiny")
    large = NS(context_tokens=131072, output_tokens=4096, model_name="big")
    assert tasks.room("world_word", small) < 1500
    assert tasks.room("world_word", large) == 1500


# ── the main window's searches (src/ai/retrieval/sites.py) ──────────

def _window(bench):
    from tests.fits import chat_stand
    s = chat_stand.stand(bench.big, bench.big.chapter(12))
    s._rag_system, s._rag_initialized = bench.rag_window, True
    return s


def test_the_plot_chats_four_searches_are_one_into_their_own_keys(bench):
    from src.ai.retrieval import sites
    ctx = {}
    sites.chat_plot(_window(bench), "What does Bram want from the Oar Guild?", lambda n: n, ctx)
    assert {"rag_focused_characters", "rag_focused_worldbuilding"} <= set(ctx)
    assert "[FROM YOUR CHARACTERS · character]" in ctx["rag_focused_characters"]
    assert "[FROM YOUR WORLD · " in ctx["rag_focused_worldbuilding"]
    assert "character]" not in ctx["rag_focused_worldbuilding"].split(" (via")[0].split("\n")[0]


def test_the_planners_four_searches_are_one(bench):
    from src.ai.retrieval import sites
    ctx = {}
    sites.planner(_window(bench), "Where does Isolde take the barge?", ctx)
    assert "rag_focused_characters" in ctx and "rag_focused_worldbuilding" in ctx


def test_a_beat_never_reads_its_own_chapter_or_later(bench):
    from src.ai.retrieval import sites
    w = _window(bench)
    ch = next(c for c in bench.big.novel if c.id == "n14")
    search = sites.beat(w, ch)
    assert search("Owen hides the clapper at the Weir House", ["character", "place", "chapter"])
    f = retrieval.last()
    pos = gather._positions(bench.big.project)
    for i in f.items:
        assert "_n14" not in i.id
        cid = i.id.split("_")[1] if i.id.startswith("chapter_") else ""
        if cid in pos:
            assert pos[cid][1] < pos["n14"][1], i.id


def test_the_critiques_search_holds_the_chapter_it_reads(bench, monkeypatch):
    from src.ai.retrieval import rank, sites
    w = _window(bench)
    ch = next(c for c in bench.big.novel if c.id == "n20")
    out = sites.critique(w)(" ".join(ch.content.split()[:800]), ["chapter", "character"], hops=1)
    assert out and "_n20" not in " ".join(retrieval.last().ids)
    from src.ai import search_kinds          # the reports' "chapter" means the chapters' kinds now
    # X.6: with its scoring the eight characters this chapter names come
    # first (their own cards); the chapters' kinds are still searched,
    # as today's order shows.
    monkeypatch.setattr(rank, "ON", False)
    sites.critique(w)(" ".join(ch.content.split()[:800]), ["chapter", "character"], hops=1)
    assert any(i.kind in search_kinds.CHAPTER for i in retrieval.last().items)


def test_the_chats_search_keeps_what_it_found_for_x5(bench):
    from src.ai.retrieval import sites
    w = _window(bench)
    text = sites.chat_found(w, "Tell me about the Oar Guild.", 1500)
    assert text and w._last_found.ids[0] == "faction:f2"
    assert "chapter_content:chcontent_n11" not in " ".join(w._last_found.ids)   # the open chapter


# ── the score through find ────────────────────────────────────────────

@pytest.fixture(scope="module")
def measured(tmp_path_factory):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from tests.fits.env import isolated
    from tests.retrieval import runners
    folder = tmp_path_factory.mktemp("way_in_score")
    with isolated(folder / "settings"):
        yield runners.measure(folder / "bench")
    del app


def test_the_score_through_find_is_not_below_x2s_and_never_gives_a_never_item(measured):
    got = measured.as_dict()["overall"]
    assert got["ndcg@10"] >= X2_FIGURE
    assert got["never"] == 0.0


def test_the_cases_x4_was_to_make_pass(measured):
    rows = {r.name: r for r in measured.rows}
    for name in ("chat: one word after a question",):
        assert rows[name].ndcg10 > 0, name
    for r in measured.rows:
        if r.task in ("rephrase", "world_word", "strengthen"):
            assert r.never_hit == 0, r.name


# ── the old way, kept behind OLD_WAY ──────────────────────────────────

def _fp(text: str) -> str:
    return hashlib.sha1((text or "").encode("utf-8")).hexdigest()[:16] + f":{len(text or '')}"


def _old_outputs(b) -> dict:
    """What each moved call site sends with ``retrieval.OLD_WAY`` True."""
    from src.ai.enhanced_rag import EnhancedRAGSystem
    from src.ui import passage_critique_dialog, rephrase_dialog, world_word_dialog
    from src.video_studio import ai_director
    from tests.fits import chat_stand
    from tests.retrieval.project import SCENES
    p = b.big.project
    out = {}
    ch = b.big.chapter(12)
    for msg in ("Tell me about the Oar Guild.", "What happens at Harrow Point?"):
        ctx = chat_stand.context(b.big, ch, "general", msg)
        out[f"chat general {msg}"] = _fp(ctx.get("rag_context", "")) + " " + \
            _fp(ctx.get("reference_context", ""))
        ctx = chat_stand.context(b.big, ch, "plot", msg)
        out[f"chat plot {msg}"] = " ".join(_fp(ctx.get(k, "")) for k in (
            "rag_focused_characters", "rag_focused_worldbuilding", "rag_focused_subplots",
            "rag_focused_chapters"))
        s = chat_stand.stand(b.big, ch)           # the old '_rag_search' lambda's own call
        out[f"lookup {msg}"] = _fp(s._rag_top_chunks_per_type(
            query=msg, source_types=["character", "faction", "place"], top_k=6,
            max_chars_per_chunk=600, max_total_chars=2500))
    content = b.big.chapter(15).content
    at = content.find(SCENES["n14"])
    before, after = content[:at], content[at + len(SCENES["n14"]):]
    ww = NS(project=p, selected_text="clapper", surrounding_before=before,
            surrounding_after=after, chapter=b.big.chapter(15))
    out["world word"] = _fp(world_word_dialog.WorldWordDialog._get_rag_worldbuilding(ww))
    rd = NS(project=p, _rag=None, _rag_seen_keys=set(), original_text=SCENES["n14"],
            surrounding_before=before, surrounding_after=after)
    rd._get_rag = MethodType(rephrase_dialog.RephraseDialog._get_rag, rd)
    rd._rag_key = rephrase_dialog.RephraseDialog._rag_key
    out["rephrase"] = _fp(rephrase_dialog.RephraseDialog._get_rag_worldbuilding(rd))
    out["passage critique"] = _fp(passage_critique_dialog._project_search(p)(SCENES["n14"]))
    rag = EnhancedRAGSystem(project=p)
    rag.rebuild_index()
    out["director"] = _fp(ai_director._gather_rag_context("Owen hides the clapper", rag))
    return out


def test_with_old_way_each_moved_site_sends_what_it_sent_before(bench, monkeypatch):
    monkeypatch.setattr(retrieval, "OLD_WAY", True)
    got = _old_outputs(bench)
    want = json.loads(BEFORE.read_text(encoding="utf-8"))
    assert got == want


def test_with_old_way_the_score_is_x2s_exactly(tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from tests.fits.env import isolated
    from tests.retrieval import runners
    monkeypatch.setattr(retrieval, "OLD_WAY", True)
    with isolated(tmp_path / "settings"):
        got = runners.measure(tmp_path / "bench").as_dict()["overall"]
    assert got["ndcg@10"] == pytest.approx(X2_FIGURE, abs=1e-4)
    del app


# ── rule 11 ───────────────────────────────────────────────────────────

def test_a_project_opened_searched_and_saved_is_unchanged_and_holds_no_index(tmp_path, monkeypatch):
    from datetime import datetime
    import src.models.project as model
    from src.models.project import WriterProject
    from tests.fits import big_project

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 12, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    big = big_project.build(tmp_path / "p")

    def files():
        return {f: f.read_bytes() for f in sorted((tmp_path / "p").rglob("*"))
                if f.is_file() and "backup_" not in f.name}

    def round_trip():
        p = WriterProject.load_project(big.path)
        try:
            retrieval.find(p, "chat", "the ledger at the river ford")
            retrieval.find(p, "world_word", "lanterns", upto=p.manuscript.chapters[3].id)
        finally:
            index.forget(p)
        p.save_project(big.path)
    round_trip()
    before = files()
    round_trip()
    assert files() == before
    p = WriterProject.load_project(big.path)
    seen = files()
    try:
        retrieval.find(p, "chat", "the ledger at the river ford")
        assert files() == seen                           # searching writes nothing
    finally:
        index.forget(p)


if __name__ == "__main__":          # write the stored copies (made with OLD_WAY True)
    import tempfile
    from PyQt6.QtWidgets import QApplication
    _app = QApplication.instance() or QApplication([])
    from tests.fits.env import isolated
    from tests.retrieval import runners
    retrieval.OLD_WAY = True
    with tempfile.TemporaryDirectory() as tmp:
        with isolated(Path(tmp) / "settings"):
            b = runners.Bench(Path(tmp) / "bench")
            with b.library_on():
                BEFORE.write_text(json.dumps(_old_outputs(b), indent=1, sort_keys=True) + "\n",
                                  encoding="utf-8")
    print(f"wrote {BEFORE}")
    sys.exit(0)

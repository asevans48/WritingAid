"""The search's plain faults, mended (piece X.2: findings S1 to S4).

* S1: the search tool looked under kinds nothing carries;
* S2: the reference library found nothing for a sentence;
* S3: the gathering stopped at the first long item;
* S4: the chat cut its found context in the wrong unit, mid-item.

Invented text only; no model.
"""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from src.ai import found_cut, search_kinds

ROOT = Path(__file__).resolve().parents[1]

LONG = " ".join(f"The ferry crossed the grey estuary at dawn on day {i}, and the oarsman "
                f"counted every pilgrim twice." for i in range(400))


def _project():
    from src.models import worldbuilding_objects as w
    from src.models.project import (Chapter, Character, FreytagPyramid, Manuscript, PlotEvent,
                                    StoryPlanning, WorldBuilding, WriterProject)
    p = WriterProject(name="Invented", manuscript=Manuscript(title="Invented"))
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="One", content=(
        "At the river ford the two sisters agreed to burn the copper ledger. "
        "Nobody else was told.\n\nRain came in off the sea."))]
    p.characters = [Character(id="k1", name="Wenna Tregear", character_type="major",
                              backstory="A ferry keeper.")]
    wb = WorldBuilding()
    wb.factions = [w.Faction(id="f1", name="The Oyster Guild", faction_type=list(w.FactionType)[0],
                             description="Dredgers who own the oyster beds of the creek.")]
    p.worldbuilding = wb
    p.story_planning = StoryPlanning(freytag_pyramid=FreytagPyramid(events=[
        PlotEvent(id="e1", title="The beacon is lit",
                  description="Somebody lights the beacon on the headland at midnight.")]))
    return p


def _rag(project):
    from src.ai.enhanced_rag import EnhancedRAGSystem
    rag = EnhancedRAGSystem(project=project)
    rag.rebuild_index()
    return rag


# ── S1: the kinds ─────────────────────────────────────────────────────

def test_a_search_with_no_categories_finds_chapter_text_a_faction_and_a_plot_event():
    from src.ai import project_lookup
    rag = _rag(_project())
    asked = []

    def rag_search(q, kinds):
        asked.append(list(kinds))
        return "\n".join(f"[{r.source_type}] {r.source_name}"
                         for r in rag.search(q, top_k=6, source_types=kinds))
    run = lambda q: project_lookup._handle_search_project({"query": q}, None, rag_search)
    assert "[chapter_content]" in run("copper ledger river ford")
    assert "[faction] The Oyster Guild" in run("oyster beds dredgers")
    assert "[plot_event] The beacon is lit" in run("beacon headland midnight")
    assert asked[0] == list(search_kinds.PROJECT)
    assert "encyclopedia" not in asked[0]


def test_categories_the_model_asks_for_become_real_kinds():
    assert search_kinds.kinds_for(["chapter"]) == list(search_kinds.CHAPTER)
    assert search_kinds.kinds_for(["world"]) == list(search_kinds.WORLD)
    assert search_kinds.kinds_for(["Worldbuilding", "plot"]) == list(search_kinds.WORLD
                                                                      + search_kinds.PLOT)
    assert search_kinds.kinds_for(["factions", "faction"]) == ["faction"]
    assert search_kinds.kinds_for(["no such thing"]) == ["no such thing"]   # still finds nothing
    from src.ai import project_lookup
    got = project_lookup._handle_search_project(
        {"query": "x", "categories": ["encyclopedia"]}, None, lambda q, k: "")
    assert "lookup_encyclopedia" in got                  # the reference stays its own tool


def _produced_kinds() -> set:
    """Every kind ``rebuild_index`` gives, on X.1's project (every kind of
    element) with a story memory (the chapters' key points)."""
    from src.ai.enhanced_rag import EnhancedRAGSystem
    from tests.fits import big_project
    import tempfile
    big = big_project.build(Path(tempfile.mkdtemp()), save=False)
    memory = NS(get_key_points_for_context=lambda max_points=100: [
        NS(point_type="event", content="The ledger burned.", importance=1, chapter_id="n01")])
    rag = EnhancedRAGSystem(project=big.project, memory_manager=memory)
    rag.rebuild_index()
    return {d.source_type for d in rag.search_engine.tfidf_index.documents.values()}


def _named_lists(path: Path, marker: str):
    """The quoted names in each ``[...]`` list after ``marker`` in a file."""
    text = path.read_text(encoding="utf-8")
    for m in re.finditer(re.escape(marker) + r"\s*\[([^\]]*)\]", text):
        yield re.findall(r"['\"]([a-z_]+)['\"]", m.group(1))


def test_every_kind_named_anywhere_is_one_the_index_produces():
    produced = _produced_kinds()
    assert produced == set(search_kinds.INDEX)
    for kinds in search_kinds.CATEGORIES.values():
        assert set(kinds) <= produced
    from src.ui.main_window import MainWindow
    assert set(MainWindow.PROJECT_SOURCE_TYPES) == set(search_kinds.PROJECT)
    assert set(MainWindow.REFERENCE_SOURCE_TYPES) == {"encyclopedia"}
    mw = ROOT / "src" / "ui" / "main_window.py"
    named = [n for marker in ("source_types=", "world_types =")
             for lst in _named_lists(mw, marker) for n in lst]
    assert named and set(named) <= produced, set(named) - produced
    lf = ROOT / "src" / "ai" / "long_form_writer_agent.py"
    beat = [n for lst in _named_lists(lf, "query,") for n in lst]
    assert beat and set(beat) <= produced


def test_the_names_still_wrong_elsewhere_are_only_these():
    """Two callers outside X.2's mends still name kinds nothing carries.
    X.4 moves them to one way in; until then this list may only shrink."""
    produced = set(search_kinds.INDEX)
    critique = ROOT / "src" / "ai" / "chapter_analysis_agent.py"
    text = critique.read_text(encoding="utf-8")
    block = text[text.index("source_types_by_report: Dict"):]
    block = block[:block.index("\n        }\n")]
    wrong = {n for n in re.findall(r'"([a-z_]+)"', block)} - produced
    planner = ROOT / "src" / "ui" / "manuscript_editor.py"
    wrong |= {n for lst in _named_lists(planner, "source_types=") for n in lst} - produced
    assert wrong <= {"chapter", "theme", "tension"}, wrong


# ── S2: the reference library ─────────────────────────────────────────

@pytest.fixture
def library(tmp_path):
    from src.knowledge.knowledge_store import KnowledgeArticle, KnowledgeStore
    ks = KnowledgeStore(db_path=tmp_path / "knowledge.db")
    ks.add_articles_batch([
        KnowledgeArticle("Feudal tenure", "In medieval Europe great lords held land from the "
                         "king in return for knights, and let it to their tenants.", "custom"),
        KnowledgeArticle("Lighthouses", "A keeper's work was to trim the wicks and keep the "
                         "light turning through the night.", "custom"),
        KnowledgeArticle("Sea charts", "Sea-charts were drawn from soundings and compass "
                         "bearings.", "custom"),
    ])
    yield ks
    ks.close()


def _titles(found):
    return [a.title for a in found]


def test_the_sentences_in_right_context_find_their_articles(library):
    assert _titles(library.search("medieval lords")) == ["Feudal tenure"]
    assert _titles(library.search("how did medieval lords hold land"))[0] == "Feudal tenure"
    assert _titles(library.search("How did medieval lords hold land?"))[0] == "Feudal tenure"


def test_a_question_mark_an_apostrophe_or_a_hyphen_does_not_break_it(library):
    assert _titles(library.search("What was a keeper's work?"))[0] == "Lighthouses"
    assert _titles(library.search("how were sea-charts drawn?"))[0] == "Sea charts"
    assert _titles(library.search('"compass" (bearings) AND -soundings*'))[0] == "Sea charts"


def test_the_best_match_comes_first(library):
    got = _titles(library.search("lords land king knights light"))
    assert got[0] == "Feudal tenure" and "Lighthouses" in got


def test_only_stop_words_or_only_punctuation_returns_nothing(library):
    for q in ("the", "how did it", "?!", "'", "", "   ", "- - -"):
        assert library.search(q) == []


def test_the_phrase_fallback_stays_last(library):
    from src.knowledge import knowledge_store as ksm
    assert "phrase fallback" in ksm.KnowledgeStore.search.__doc__
    assert _titles(library.search("Feudal tenure", source="custom")) == ["Feudal tenure"]
    assert library.search("Feudal tenure", source="wikipedia") == []


# ── S3: the gathering goes on ─────────────────────────────────────────

def test_a_first_item_longer_than_the_room_does_not_empty_the_result():
    p = _project()
    from src.models import worldbuilding_objects as w
    p.worldbuilding.factions.insert(0, w.Faction(id="f0", name="The Ferry Guild", faction_type=list(w.FactionType)[0],
                                                 description=LONG))
    rag = _rag(p)
    first = rag.search("ferry oarsman pilgrim estuary", top_k=3)[0]
    assert first.source_id == "f0"                    # the long one is at the top
    got = rag.get_context_for_ai("ferry oarsman pilgrim estuary Wenna keeper", max_tokens=300)
    assert got.startswith("RELEVANT CONTEXT:")
    assert "Wenna Tregear" in got                     # the gathering went on past it
    from src.ai import context_budget
    assert context_budget.count(None, got) <= 300 + 20
    if "The Ferry Guild" in got:                      # trimmed: whole sentences only
        block = got.split("[FACTION: The Ferry Guild]\n", 1)[1].split("\n---\n")[0]
        assert block.rstrip().endswith(".")


def test_a_long_reference_article_is_trimmed_and_the_next_one_still_comes(tmp_path):
    from src.knowledge.knowledge_store import KnowledgeArticle, KnowledgeStore
    from src.knowledge import knowledge_store as ksm
    from tests.fits.tasks import patched
    ks = KnowledgeStore(db_path=tmp_path / "k.db")
    ks.add_articles_batch([KnowledgeArticle("Ferries", LONG + " ferry ferry ferry", "custom"),
                           KnowledgeArticle("Fords", "A ford is a shallow crossing of a river; "
                                            "a ferry is used where there is none.", "custom")])
    rag = _rag(_project())
    with patched((ksm, "_store", ks)):
        parts = rag._search_knowledge_store("ferry crossing", 300)
    ks.close()
    heads = [p.split("]")[0] for p in parts]
    assert sorted(heads) == ["[CUSTOM: Ferries", "[CUSTOM: Fords"]
    body = parts[heads.index("[CUSTOM: Ferries")].split("\n", 1)[1].rstrip()
    assert body.endswith(".") and len(body) <= 1500


def test_tokens_are_counted_by_the_models_own_counter():
    calls = []

    class Tok:
        def encode(self, text):
            calls.append(text)
            return text.split()
    llm = NS(_mlx_tokenizer=Tok())
    kept, used = found_cut.gather([("[A]\n", "one two three. four five.", "\n")], 100, llm)
    assert kept and calls and used == len("[A]\n one two three. four five.\n".split())


# ── S4: the chat's cut ────────────────────────────────────────────────

def _chat_lines(n=6, sentences=12):
    lines = []
    for i in range(n):
        body = " ".join(f"Sentence {j} of item {i} tells of the harbour, the bell and the tide."
                        for j in range(sentences))
        lines.append(f"  - [faction] Guild {i}: {body}")
    lines.append("  …3 more matches not shown to save tokens.")
    return "\n".join(lines)


def test_keep_whole_cuts_at_an_items_edge_or_a_sentences():
    text = _chat_lines()
    kept = found_cut.keep_whole(text, 260)
    assert kept and found_cut.count(kept) <= 260
    for line in kept.split("\n"):
        assert line.startswith("  - [faction] Guild ") or line.startswith("  …")
        assert line.rstrip().endswith(".")
    assert found_cut.keep_whole("short.", 100) == "short."
    assert found_cut.keep_whole("", 100) == ""


def test_keep_whole_keeps_the_heading_of_blocks():
    text = "RELEVANT CONTEXT:\n\n" + "\n---\n".join(
        f"[PLACE: P{i}]\n" + " ".join(f"Line {j} of place {i} is here." for j in range(30))
        for i in range(4))
    kept = found_cut.keep_whole(text, 200)
    assert kept.startswith("RELEVANT CONTEXT:\n\n[PLACE: P0]\n")
    assert found_cut.count(kept) <= 200
    for block in kept[len("RELEVANT CONTEXT:\n\n"):].split("\n---\n"):
        assert block.rstrip().endswith(".")


def test_no_found_item_is_cut_mid_sentence_in_the_chats_prompt():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from src.ui.main_window import ChatWorker
    ctx = {"rag_context": _chat_lines(20), "reference_context": _chat_lines(8)}
    prompt = ChatWorker("the harbour bell", ctx, "general")._build_context_prompt()
    start = prompt.index("RELEVANT PROJECT ELEMENTS")
    block = prompt[start:prompt.index("REAL-WORLD REFERENCE")]
    items = [ln for ln in block.split("\n") if ln.startswith("  - [")]
    assert items
    for ln in items:
        assert ln.rstrip().endswith("."), ln[-60:]
    # The cut is in tokens, the unit the chat fetched in: General mode keeps
    # about 1,500 tokens, not 1,500 characters.
    from src.ai import context_budget
    kept = "\n".join(items)
    assert 1_500 < len(kept) and context_budget.count(None, kept) <= 1_500
    del app


def test_the_chats_search_keeps_whole_sentences_in_each_item(tmp_path):
    from tests.fits import chat_stand
    p = _project()
    p.characters[0].backstory = " ".join(f"Wenna rowed the ferry on day {i}." for i in range(80))
    rag = _rag(p)
    big = NS(project=p, chat=[], _rag_system=rag)
    s = chat_stand.stand(big, p.manuscript.chapters[0])
    out = s._rag_top_chunks_per_type("Wenna ferry", list(search_kinds.PROJECT), top_k=6,
                                     max_chars_per_chunk=300, max_total_chars=2500)
    assert "Wenna Tregear" in out
    line = next(ln for ln in out.split("\n- ") if "Wenna Tregear" in ln)
    body = line.split(": ", 1)[1].split("  (related:")[0]
    assert len(body) <= 300 and body.rstrip().endswith(".")


def test_within_chars_keeps_an_item_with_one_long_sentence():
    one = "word " * 200
    got = found_cut.within_chars(one, 100)
    assert got.endswith(" …") and len(got) <= 102


# ── Rule 11 ───────────────────────────────────────────────────────────

def test_a_project_opened_and_saved_is_unchanged(tmp_path, monkeypatch):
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

    def round_trip():
        p = WriterProject.load_project(big.path)
        _rag(p).get_context_for_ai("ledger river ford", max_tokens=500)
        p.save_project(big.path)

    def files():
        return {f: f.read_bytes() for f in sorted((tmp_path / "p").rglob("*"))
                if f.is_file() and "backup_" not in f.name}
    round_trip()
    before = files()
    round_trip()
    assert files() == before

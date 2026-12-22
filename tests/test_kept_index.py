"""SP.16: the search's index kept between runs. What a search finds is the
same, item for item and score for score; only the passages that changed are
counted; nothing private and no sentence is kept. Counts, never times; the
store is in ``tmp_path``."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any, List, Tuple

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT, ROOT / "scripts", ROOT / "tests"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from src.ai.enhanced_rag import EnhancedRAGSystem  # noqa: E402
from src.ai.retrieval import kept_index, later  # noqa: E402
from src.data import kept_work  # noqa: E402
from src.utils import room  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv(kept_work.SWITCH, raising=False)
    kept_work.reset_for_tests()
    room.reset()
    room.set_for_tests(disk_mb=100)
    for k in kept_index.counts:
        kept_index.counts[k] = 0
    yield tmp_path
    kept_work.reset_for_tests()
    room.reset()


def turns(app, n: int = 40) -> None:
    from PyQt6.QtCore import QEvent
    for _ in range(n):
        app.processEvents()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def built(project: Any) -> EnhancedRAGSystem:
    """An index as the window builds it after a project opens (``later.Build``)."""
    rag = EnhancedRAGSystem(project=project)
    landed: List[Any] = []
    build = later.Build(project, rag, landed.append)
    build.finish()
    assert landed and not build.failed
    return rag


def new_run(app, project: Any) -> EnhancedRAGSystem:
    """What was kept is written; memory emptied, as in a new run of the app;
    a new index built."""
    turns(app)
    kept_work.reset_for_tests()
    for k in kept_index.counts:
        kept_index.counts[k] = 0
    return built(project)


def kept_files(home: Path) -> List[Path]:
    base = home / ".creativeos" / "kept"
    return sorted(base.rglob("*.json")) if base.exists() else []


def found(rag: EnhancedRAGSystem, query: str) -> List[Tuple[Any, ...]]:
    """Every item found, in order, with its score and its words."""
    return [(r.source_type, r.source_id, r.source_name, r.relevance_score, r.content,
             tuple(r.matched_terms)) for r in rag.search(query, top_k=10)]


@pytest.fixture
def small(home):
    """A saved novel of a few chapters, with names that meet in its text."""
    from src.models.project import Chapter, WriterProject
    import speed_samples
    path = speed_samples.build("small", home / "projects")
    project = WriterProject.load_project(str(path))
    project.project_path = str(path)
    return project


def keep_now(app, project, rag) -> None:
    kept_index.keep(project, rag)
    turns(app)


# ── The same search ────────────────────────────────────────────────────

def test_the_same_search_for_every_question_of_the_test_set(app, home):
    from tests.retrieval import cases, project as invented
    big = invented.build(home / "bench")
    project = big.project
    project.project_path = big.path
    fresh = built(project)
    keep_now(app, project, fresh)
    assert kept_files(home)
    again = new_run(app, project)
    assert kept_index.counts["words_counted"] == 0
    assert kept_index.counts["names_counted"] == 0
    asked = [c.query for c in cases.CASES if c.query]
    assert len(asked) > 20
    for q in asked:
        assert found(again, q) == found(fresh, q), q


def test_the_tables_are_the_same(app, small):
    fresh = built(small)
    keep_now(app, small, fresh)
    again = new_run(app, small)
    a, b = fresh.search_engine.tfidf_index, again.search_engine.tfidf_index
    assert a.idf_cache == b.idf_cache
    assert {d: c.tfidf_vector for d, c in a.documents.items()} == \
        {d: c.tfidf_vector for d, c in b.documents.items()}
    edges = lambda g: sorted((str(u), str(v), d.get("cooccur_count"), d.get("cooccur_score"),  # noqa: E731
                              d.get("cooccur_tier")) for u, v, _k, d in
                             g.graph.edges(keys=True, data=True))
    assert edges(fresh.knowledge_graph) == edges(again.knowledge_graph)


# ── Only what changed is counted ───────────────────────────────────────

def test_nothing_counted_when_nothing_changed(app, small):
    keep_now(app, small, built(small))
    new_run(app, small)
    assert kept_index.counts["words_counted"] == 0
    assert kept_index.counts["names_counted"] == 0
    assert kept_index.counts["words_kept"] > 0


def test_one_chapter_changed_counts_its_passages_only(app, small):
    keep_now(app, small, built(small))
    chapter = small.manuscript.chapters[0]
    chapter.content = chapter.content + "\n\nA new line about the harbour lamps."
    rag = new_run(app, small)
    changed = [c for c in rag.search_engine.tfidf_index.documents.values()
               if c.content and "harbour lamps" in c.content]
    assert changed
    assert kept_index.counts["words_counted"] == len(changed)
    assert kept_index.counts["words_kept"] > 0


def test_a_name_added_finds_names_again_but_not_words(app, small):
    from src.models.project import Character
    keep_now(app, small, built(small))
    small.characters.append(Character(id="ch-orrin", name="Orrin Vale", character_type="minor"))
    new_run(app, small)
    assert kept_index.counts["names_kept"] == 0 and kept_index.counts["names_counted"] > 0
    assert kept_index.counts["words_kept"] > 0
    # (the new character is a passage of its own: its words are counted)
    assert kept_index.counts["words_counted"] <= 2


def test_a_file_is_written_only_when_what_it_holds_changed(app, small):
    keep_now(app, small, built(small))
    first = {p: p.stat().st_mtime_ns for p in kept_files(home=Path(os.environ["HOME"]))}
    kept_work.written.clear()
    rag = new_run(app, small)
    keep_now(app, small, rag)
    assert kept_work.written == []
    assert {p: p.stat().st_mtime_ns for p in kept_files(Path(os.environ["HOME"]))} == first


def test_the_code_changed_uses_nothing_kept(app, small, monkeypatch):
    keep_now(app, small, built(small))
    monkeypatch.setattr(kept_index.KIND, "_code", "another version")
    new_run(app, small)
    assert kept_index.counts["words_kept"] == 0 and kept_index.counts["names_kept"] == 0


# ── Private, and no sentence ───────────────────────────────────────────

def test_a_private_passage_is_never_kept(app, small, monkeypatch, home):
    from src.ai import privacy
    chapter = small.manuscript.chapters[1]
    chapter.content = chapter.content + "\n\nShe kept the number for Wendeline Marsh."
    monkeypatch.setattr(privacy, "terms", lambda project: ["Wendeline Marsh"])
    keep_now(app, small, built(small))
    text = " ".join(p.read_text(encoding="utf-8") for p in kept_files(home)).lower()
    assert "wendeline" not in text and "marsh" not in text
    new_run(app, small)
    assert kept_index.counts["words_counted"] >= 1          # counted afresh, every time


def test_made_private_after_it_was_kept_is_gone_next_time(app, small, monkeypatch, home):
    from src.ai import privacy
    chapter = small.manuscript.chapters[1]
    chapter.content = chapter.content + "\n\nThe ferryman Quillon Abernathy waited."
    keep_now(app, small, built(small))
    assert "quillon" in " ".join(p.read_text() for p in kept_files(home)).lower()
    monkeypatch.setattr(privacy, "terms", lambda project: ["Quillon Abernathy"])
    keep_now(app, small, new_run(app, small))
    assert "quillon" not in " ".join(p.read_text() for p in kept_files(home)).lower()


def test_no_run_of_three_words_in_the_chapters_order(app, small, home):
    keep_now(app, small, built(small))
    kept = " ".join(p.read_text(encoding="utf-8") for p in kept_files(home)).lower()
    for chapter in small.manuscript.chapters:
        words = re.findall(r"[a-z']+", (chapter.content or "").lower())
        for i in range(len(words) - 2):
            three = " ".join(words[i:i + 3])
            assert three not in kept, three


# ── Damaged, off, closed ───────────────────────────────────────────────

def test_a_damaged_file_builds_the_index_as_before(app, small, home):
    fresh = built(small)
    keep_now(app, small, fresh)
    for p in kept_files(home):
        p.write_text("{not json", encoding="utf-8")
    again = new_run(app, small)
    assert kept_index.counts["words_kept"] == 0
    assert found(again, "the keeper and the lamp") == found(fresh, "the keeper and the lamp")


def test_off_reads_and_writes_nothing(app, small, home, monkeypatch):
    monkeypatch.setenv(kept_work.SWITCH, "off")
    keep_now(app, small, built(small))
    assert kept_files(home) == []
    new_run(app, small)
    assert kept_index.counts["words_kept"] == 0


def test_nothing_lands_for_a_project_let_go(app, small, home):
    rag = built(small)
    kept_index.keep(small, rag)
    kept_work.let_go(small)
    turns(app)
    assert kept_files(home) == []


def test_a_search_while_the_records_are_read_waits_for_the_whole_index(app, small):
    keep_now(app, small, built(small))
    kept_work.reset_for_tests()
    rag = EnhancedRAGSystem(project=small)
    landed: List[Any] = []
    build = later.Build(small, rag, landed.append)
    build.turn(0.0)                                    # one step: a file read, no more
    assert not rag._indexed
    later.ready(small)                                 # whoever asks finishes it first
    assert rag._indexed and landed


def test_nothing_in_or_beside_the_project_changes(app, small, home):
    folder = Path(small.project_path).parent
    before = {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}
    keep_now(app, small, built(small))
    new_run(app, small)
    after = {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}
    assert after == before

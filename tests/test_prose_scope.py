"""PC.1: Prose Profile's figures for the whole project, a subproject or a
part (``src/ai/prose_scope.py``).

Invented projects in ``tmp_path``; no model; counted, never timed. The
project's file is the same, byte for byte, after a whole-project run (a
test of what is stored)."""

from __future__ import annotations

import os
import pickle
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import prose_scope as ps  # noqa: E402
from src.ai import prose_snapshot  # noqa: E402

HARBOUR = ("Mara walked to the harbour in the rain. \"Is the ferry running?\" she asked "
           "quietly. The man shook his head slowly and pointed at the broken bridge. It had "
           "fallen in the night. ") * 12
LEDGER = ("Tomas counted the boats twice. Nobody had told him the river would rise so fast. "
          "He wrote the number down, crossed it out, and wrote it again with a careful "
          "hand. ") * 15
SCRIPT = ("NARRATOR: The tide came in at four. We waited on the pier with the recorder "
          "running. Nobody spoke for a long time, and then the call came through. ") * 14


@pytest.fixture(autouse=True)
def _fresh():
    ps.forget()
    ps.stop()
    prose_snapshot._CACHE.clear()
    yield
    ps.stop()
    ps.forget()


def _project(tmp_path, video=False, save=True):
    """A novel (c1, c2) and, with ``video``, a Video series "The Tapes" (v1)."""
    from src.models import project_kind as pk
    from src.models.project import Chapter, Manuscript, WriterProject
    p = WriterProject(name="Harbour", manuscript=Manuscript(title="Harbour"))
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="The Rain", content=HARBOUR),
                             Chapter(id="c2", number=2, title="The Count", content=LEDGER)]
    if video:
        sp = p.create_subproject("The Tapes")
        sp.manuscript.chapters = [Chapter(id="v1", number=1, title="Low Tide", content=SCRIPT)]
        p._normalize_manuscript_roots()
    if save:
        p.project_path = str(tmp_path / "Harbour.writerproj")
        p.save_project(p.project_path)
        if video:
            assert pk.set_manuscript_kind(p, p.subprojects[0].id, "video_series")
    return p


# ── Every part read ────────────────────────────────────────────────────

def test_a_part_on_disk_and_not_in_memory_is_read_and_counted(tmp_path):
    p = _project(tmp_path)
    c2 = p.manuscript.chapters[1]
    c2.content = ""                                    # not in memory
    assert ps.text_of(p, "main", c2) == LEDGER
    assert c2.content == ""                            # never written back onto the chapter
    res = ps.walk(p, ps.Scope.of_sub(None))
    assert res.complete and not res.unread
    assert res.snapshot.words == len(HARBOUR.split()) + len(LEDGER.split())
    assert c2.content == ""


def test_a_part_whose_file_is_gone_could_not_be_read(tmp_path):
    p = _project(tmp_path)
    c2 = p.manuscript.chapters[1]
    c2.content = ""
    folder = Path(p.project_path).parent / c2.folder_path
    for f in folder.glob("revision_*.md"):
        f.unlink()
    assert ps.text_of(p, "main", c2) is None           # not "" (rule 15)
    res = ps.walk(p, ps.Scope.of_sub(None))
    assert [(k, cid) for k, cid, _t in res.unread] == [("main", "c2")]
    assert res.snapshot.words == len(HARBOUR.split())  # counted without it, never as empty


def test_a_part_never_saved_and_empty_is_empty_not_unread(tmp_path):
    p = _project(tmp_path, save=False)
    p.manuscript.chapters[1].content = ""
    assert ps.text_of(p, "main", p.manuscript.chapters[1]) == ""


# ── Put together ───────────────────────────────────────────────────────

def test_one_part_combined_is_itself(tmp_path):
    p = _project(tmp_path, save=False)
    s = ps.measure_part(p, "main", p.manuscript.chapters[0])
    assert ps.combine([s]) is s
    assert ps.combine([s, None]) is s                  # a part not read is left out
    assert ps.combine([]) is None


def test_two_parts_combine_to_what_one_joined_text_gives(tmp_path):
    p = _project(tmp_path, save=False)
    a = ps.measure_part(p, "main", p.manuscript.chapters[0])
    b = ps.measure_part(p, "main", p.manuscript.chapters[1])
    both = ps.combine([a, b])
    joined = prose_snapshot.measure(p, HARBOUR + "\n\n" + LEDGER, "joined", None,
                                    remember=False)
    assert both.words == joined.words
    mine = {r.label: r for r in both.rows}
    for r in joined.rows:
        if r.label == "Length":                        # a whole has no part's target
            assert mine["Length"].value.startswith(f"{joined.words:,} words")
            assert mine["Length"].target == "" and mine["Length"].verdict == ""
            continue
        assert r.label in mine
        if r.label in ("Adverbs", "Passive voice"):    # per 1,000, weighted by words
            got = float(mine[r.label].value.split()[0])
            want = float(r.value.split()[0])
            assert abs(got - want) <= 0.15
        else:
            assert mine[r.label].value == r.value, r.label
        assert mine[r.label].verdict == r.verdict, r.label


def test_a_whole_is_put_together_from_wholes_as_from_parts(tmp_path):
    p = _project(tmp_path, save=False)
    a = ps.measure_part(p, "main", p.manuscript.chapters[0])
    b = ps.measure_part(p, "main", p.manuscript.chapters[1])
    c = ps.measure_part(p, "main", p.manuscript.chapters[0])
    flat = ps.combine([a, b, c])
    nested = ps.combine([ps.combine([a, b]), c])
    assert [(r.label, r.value, r.verdict) for r in flat.rows] == \
        [(r.label, r.value, r.verdict) for r in nested.rows]


def test_a_novel_and_a_video_series_each_in_its_own_kind(tmp_path):
    from src.models import project_kind as pk
    p = _project(tmp_path, video=True)
    sid = p.subprojects[0].id
    novel = ps.measure_part(p, "main", p.manuscript.chapters[0])
    video = ps.measure_part(p, sid, p.subprojects[0].manuscript.chapters[0])
    assert novel.counts["kind"] == pk.NOVEL
    assert video.counts["kind"] == "video_series"
    assert "minutes" in video.counts and "minutes" not in novel.counts
    res = ps.walk(p, ps.Scope.whole())
    assert res.complete and set(res.subs) == {"main", sid}
    shared = {r.label for r in novel.rows} & {r.label for r in video.rows}
    assert {r.label for r in res.snapshot.rows} <= shared
    assert res.subs[sid].counts["kind"] == "video_series"
    # The order: the main manuscript, then the subproject (the list's order).
    assert [k for k, _c in ps.parts(p, ps.Scope.whole())] == ["main", "main", sid]


def test_a_scope_is_named_in_its_own_words(tmp_path):
    p = _project(tmp_path, video=True)
    sid = p.subprojects[0].id
    assert ps.label(p, ps.Scope.whole()) == "Harbour"
    assert ps.label(p, ps.Scope.of_sub(sid)) == "The Tapes"
    assert ps.label(p, ps.Scope.of_part(None, "c2")) == "The Count"
    p.subprojects[0].manuscript.chapters[0].title = ""
    assert ps.label(p, ps.Scope.of_part(sid, "v1")) == "Video 1"        # a Video series' word


# ── Part by part, and stopped ──────────────────────────────────────────

def test_the_open_part_goes_first_and_its_live_text_is_used(tmp_path):
    p = _project(tmp_path, save=False)
    seen = []
    res = ps.walk(p, ps.Scope.of_sub(None), live={"c2": "Short. Typed now."},
                  first=("main", "c2"), send=lambda r: seen.append(r.done))
    assert list(res.parts) == [("main", "c2"), ("main", "c1")]
    assert res.parts[("main", "c2")].words == 3


def test_a_walk_stops_when_told(tmp_path):
    p = _project(tmp_path, save=False)
    asked = []

    def stopping():
        asked.append(1)
        return len(asked) > 1                          # yes, after the first part

    before = ps.MEASURED[0]
    assert ps.walk(p, ps.Scope.of_sub(None), stopping=stopping) is None
    assert ps.MEASURED[0] - before == 1


def test_a_run_stopped_or_for_a_project_closed_delivers_nothing(tmp_path):
    from PyQt6.QtWidgets import QApplication
    from src.ui import background
    app = QApplication.instance() or QApplication([])
    p = _project(tmp_path, save=False)
    got = []
    ps.run(p, ps.Scope.of_sub(None), None, got.append)
    ps.stop()
    background.wait_all(10000)
    app.processEvents()
    assert got == []
    open_ = {"yes": True}
    ps.run(p, ps.Scope.of_sub(None), None, got.append, still=lambda: open_["yes"])
    open_["yes"] = False                               # the project closed meanwhile
    background.wait_all(10000)
    app.processEvents()
    assert got == []
    ps.run(p, ps.Scope.of_sub(None), None, got.append)
    first = ps._RUN[0]
    ps.run(p, ps.Scope.of_sub(None), None, got.append)  # a new run stops the old
    assert first.stopping
    background.wait_all(10000)
    app.processEvents()
    assert len(got) == 1 and got[0].complete


# ── Nothing stored, nothing held ───────────────────────────────────────

def test_the_project_file_is_byte_for_byte_the_same_after_a_whole_run(tmp_path):
    p = _project(tmp_path, video=True)
    folder = Path(p.project_path).parent
    before = {f: f.read_bytes() for f in folder.rglob("*") if f.is_file()}
    p.manuscript.chapters[1].content = ""
    res = ps.walk(p, ps.Scope.whole())
    assert res.complete
    after = {f: f.read_bytes() for f in folder.rglob("*") if f.is_file()}
    assert after == before                             # no file written, none added


def test_no_part_text_is_held_in_the_store(tmp_path):
    p = _project(tmp_path, video=True)
    ps.walk(p, ps.Scope.whole())
    assert ps._FIGURES
    held = pickle.dumps(list(ps._FIGURES.items()))
    for sentence in ("Mara walked to the harbour", "Tomas counted the boats",
                     "The tide came in at four"):
        assert sentence.encode() not in held
    for key in ps._FIGURES:
        assert not any(isinstance(k, str) and len(k) > 64 for k in key)


# ── A large project on a small machine (PC.4) ──────────────────────────

def test_each_part_is_measured_once_and_the_same_text_not_again(tmp_path):
    p = _project(tmp_path, video=True)
    before = ps.MEASURED[0]
    assert ps.walk(p, ps.Scope.whole()).complete
    assert ps.MEASURED[0] - before == 3                # c1, c2 and v1, once each
    ps.walk(p, ps.Scope.whole())
    ps.walk(p, ps.Scope.of_sub(None))
    assert ps.MEASURED[0] - before == 3                # found in the store, not measured
    p.manuscript.chapters[0].content = LEDGER + HARBOUR
    ps.walk(p, ps.Scope.whole())
    assert ps.MEASURED[0] - before == 4                # only the part whose text changed


def test_after_stop_no_further_part_is_measured(tmp_path):
    from PyQt6.QtWidgets import QApplication
    from src.models.project import Chapter
    from src.ui import background
    app = QApplication.instance() or QApplication([])
    p = _project(tmp_path, save=False)
    p.manuscript.chapters += [Chapter(id=f"m{i}", number=3 + i, title=f"More {i}",
                                      content=(HARBOUR if i % 2 else LEDGER) + f" Day {i}.")
                              for i in range(6)]
    before = ps.MEASURED[0]
    task = ps.run(p, ps.Scope.of_sub(None), None, lambda _r: None)
    ps.stop()                                          # before the thread has its turn
    background.wait_all(10000)
    app.processEvents()
    assert task.stopping and not ps.running()
    assert ps.MEASURED[0] - before <= 1                # the part under way, if any, and no other


@pytest.mark.parametrize("cores, gb, showings, cache", [
    (2, 4.0, 10, 1000),                                # the floor: two cores and 4 GB
    (4, 4.0, 10, 1000),                                # little memory
    (2, 32.0, 10, 1000),                               # few cores
    (8, 0.0, 10, 1000),                                # the memory cannot be told
    (0, 16.0, 10, 1000),                               # the cores cannot be told
    (8, 16.0, 20, 4000),
])
def test_a_run_is_sized_to_the_machine(cores, gb, showings, cache):
    assert ps.sizing(cores, gb) == ps.Sizing(showings, cache)
    assert ps.every(40, showings) == 40 // showings
    assert ps.every(3, showings) == 1


def test_the_store_keeps_no_more_parts_than_the_machine_allows(tmp_path, monkeypatch):
    p = _project(tmp_path, video=True)
    monkeypatch.setattr(ps, "_SIZED", [ps.Sizing(10, 2)])
    assert ps.walk(p, ps.Scope.whole()).complete        # three parts measured
    assert 1 <= len(ps._FIGURES) <= 2


def test_another_project_opened_stops_the_run_and_drops_its_figures(tmp_path):
    from PyQt6.QtWidgets import QApplication
    from src.ui import background
    app = QApplication.instance() or QApplication([])
    a = _project(tmp_path)
    ps.walk(a, ps.Scope.of_sub(None))
    ps.let_go(a)                                       # the same project again: all kept
    assert ps._FIGURES
    task = ps.run(a, ps.Scope.of_sub(None), None, lambda _r: None)
    other = tmp_path / "other"
    other.mkdir()
    b = _project(other)
    ps.let_go(b)
    assert task.stopping and not ps.running()
    assert not ps._FIGURES
    background.wait_all(10000)
    app.processEvents()

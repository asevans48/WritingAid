"""P.7: reader's eye for the whole book. The Companion's Reader's eye kept per
chapter (where a reader is hooked, where they may put the book down, how the
chapter leaves them), read across a manuscript as a job ("And read it with a
reader's eye"), shown as one row of marks on the scorecard (Hooks and
drop-offs: information, never counted) and as a section of the editorial
letter, for a main manuscript and a novella; a kept reading is shown, not
asked again, in every tier; a smaller model never replaces a larger one's.

Fake models only: no model is loaded and the writer's box is never called.
"""

import json
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from src.ai import companion as cp
from src.ai import readiness as rd
from src.ai import reader_eye as re_
from src.data import job_store
from src.data import readiness_state as rs
from src.models.project import Chapter, Manuscript, Subproject, WriterProject

from test_job_queue import _quick, made, qapp, until, idle, runner_for  # noqa: F401,E402

CHAPTER = ("The bell rang twice before Mara reached the pier, and nobody rang it at night.\n"
           "She walked the long boards slowly. The wind was cold and the water was grey and "
           "the boats were the same boats they had always been, rocking, rocking.\n"
           "At the end of the pier a lantern was lit, and under it lay her brother's coat.\n")

REPLY = """HOOKS:
- "nobody rang it at night" — a rule broken in the first line; I need to know why
- "under it lay her brother's coat" — the ending turns everything
DIPS:
- "the boats were the same boats they had always been" — the description idles
QUESTIONS:
- Who rang the bell?
BEATS:
- "under it lay her brother's coat" — dread; it lands
- "a line that is nowhere in the chapter" — invented
OVERALL:
Uneasy and quick; it leaves me afraid for her brother."""


class Fake:
    def __init__(self, reply=REPLY, model="critic", compact=None, fail=0):
        self.reply, self.model, self.fail = reply, model, fail
        if compact is not None:
            self.compact_prompts = compact
        self.calls = []

    def generate_text(self, prompt="", system_prompt="", **kw):
        if self.fail:
            self.fail -= 1
            raise ConnectionError("Couldn't reach the model server")
        self.calls.append({"prompt": prompt, "system": system_prompt, **kw})
        return self.reply


def _project(tmp_path, n=3, novella=False, name="book"):
    p = WriterProject(name="Book", manuscript=Manuscript(title="Book"))
    p.project_path = str(tmp_path / f"{name}.writerproj")
    for i in range(n):
        p.manuscript.chapters.append(Chapter(
            id=f"c{i + 1}", number=i + 1, title=f"Chapter {i + 1}",
            content=CHAPTER.replace("pier", f"pier number {i + 1}"),
            folder_root=p.manuscript.folder_root))
    if novella:
        sp = Subproject(id="nov1", name="The Long Night",
                        manuscript=Manuscript(title="The Long Night"))
        for i in range(2):
            sp.manuscript.chapters.append(Chapter(
                id=f"n{i + 1}", number=i + 1, title=f"Night {i + 1}",
                content=CHAPTER.replace("pier", f"night pier {i + 1}")))
        p.subprojects.append(sp)
    return p


def _read(p, ch, llm=None):
    entry = re_.read_chapter(llm or Fake(), p, ch, ch.content)
    assert re_.keep(p, ch.id, entry)
    return entry


# ── The reading ────────────────────────────────────────────────────────

def test_the_companions_prompt_asks_for_hooks_and_an_older_answer_still_reads():
    assert "HOOKS:" in cp.reader_prompt("Some text.")
    r = cp.parse_reader(REPLY)
    assert r.hooks[0] == ("nobody rang it at night",
                          "a rule broken in the first line; I need to know why")
    old = REPLY.split("DIPS:", 1)[1]                      # an answer without HOOKS
    r = cp.parse_reader("DIPS:" + old)
    assert r.hooks == [] and r.dips and r.overall.startswith("Uneasy")


def test_a_reading_places_each_quote_and_keeps_an_invented_one_without_a_place(tmp_path):
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    e = re_.read_chapter(Fake(), p, ch, ch.content)
    hook = e["hooks"][0]
    assert ch.content[hook["start"]:hook["end"]] == "nobody rang it at night"
    assert e["dips"][0]["start"] > 0 and e["beats"][1]["start"] == -1     # invented: no place
    assert e["overall"].startswith("Uneasy") and e["questions"] == ["Who rang the bell?"]
    assert e["model"] == "critic" and e["text_hash"] == re_.text_hash(ch.content)
    assert "read" not in e                                 # the whole chapter was read


def test_an_unreadable_answer_or_an_error_raises(tmp_path):
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    with pytest.raises(RuntimeError):
        re_.read_chapter(Fake("I enjoyed it."), p, ch, ch.content)
    with pytest.raises(RuntimeError):
        re_.read_chapter(Fake("Error generating text: too long"), p, ch, ch.content)


def test_a_large_model_reads_the_whole_chapter_a_standard_one_the_companions_cut(tmp_path,
                                                                                 monkeypatch):
    from src.ai import model_profile
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    long_text = ch.content + ("Mara counted the boards again and again. " * 1500) + "THE END."
    std = Fake()
    re_.read_chapter(std, p, ch, long_text)
    assert "[…]" in std.calls[0]["prompt"] and len(std.calls[0]["prompt"]) < 45000
    monkeypatch.setattr(model_profile, "is_large", lambda llm: True)
    big = Fake()
    big.context_tokens = 131072          # X.3: an unknown context is sized by the careful figure
    e = re_.read_chapter(big, p, ch, long_text)
    assert "[…]" not in big.calls[0]["prompt"] and "THE END." in big.calls[0]["prompt"]
    assert "read" not in e


def test_a_reading_cut_to_fit_the_model_says_so(tmp_path, monkeypatch):
    from src.ai import context_budget
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    long_text = ch.content + ("Mara counted the boards again and again. " * 1500)
    monkeypatch.setattr(context_budget, "shrink_size",
                        lambda llm, build, system, start, reply, least=0, actual=None:
                        (build(6000), 6000))
    e = re_.read_chapter(Fake(), p, ch, long_text)
    assert e["read"].startswith("read the first ") and "words" in e["read"]


def test_a_project_of_another_kind_is_not_called_a_novel(tmp_path):
    from src.models import project_kind as pk
    p = _project(tmp_path, n=1)
    pk.set_kind(p, "podcast")
    fake = Fake()
    re_.read_chapter(fake, p, p.manuscript.chapters[0], p.manuscript.chapters[0].content)
    assert "novel" not in fake.calls[0]["system"]


# ── Keeping them (L5) ──────────────────────────────────────────────────

def test_a_smaller_model_never_replaces_a_larger_ones_reading(tmp_path):
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    big = dict(re_.read_chapter(Fake(), p, ch, ch.content), size="large")
    small = dict(re_.read_chapter(Fake(model="gemma-4"), p, ch, ch.content), size="compact",
                 date="2099-01-01T00:00:00")
    re_.keep(p, ch.id, big)
    re_.keep(p, ch.id, small)
    assert len(re_.readings(p, ch.id)) == 2
    assert re_.current(p, ch.id, ch.content)["model"] == "critic"     # the larger first
    assert re_.is_read(p, ch.id, ch.content, "compact")
    assert re_.is_read(p, ch.id, ch.content, "large")
    again = dict(big, overall="Calmer now.", date="2099-02-01T00:00:00")
    re_.keep(p, ch.id, again)                                        # the same model replaces
    rows = re_.readings(p, ch.id)
    assert len(rows) == 2 and [r["overall"] for r in rows if r["model"] == "critic"] == \
        ["Calmer now."]


def test_a_changed_chapter_has_no_current_reading(tmp_path):
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    _read(p, ch)
    assert re_.current(p, ch.id, ch.content + " More.") is None
    assert re_.work(p, None)[0] == 0
    ch.content += " More."
    assert re_.work(p, None) == (1, 1)


def test_at_most_four_readings_are_kept_per_chapter(tmp_path):
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    e = re_.read_chapter(Fake(), p, ch, ch.content)
    for n in range(7):
        re_.keep(p, ch.id, dict(e, model=f"m{n}"))
    assert len(re_.readings(p, ch.id)) == re_.MAX_PER_CHAPTER


# ── The scorecard's row ────────────────────────────────────────────────

def _row(report, cid):
    ch = next(c for c in report.chapters if c.chapter_id == cid)
    return ch.results.get("reader_eye")


def test_without_a_reading_the_row_needs_a_model_and_is_left_out_of_the_figure(tmp_path):
    p = _project(tmp_path, n=2)
    report = rd.book_report(p, None)
    r = _row(report, "c1")
    assert r.status == rd.Status.NEEDS_MODEL and "reader's eye" in r.message.lower()
    assert report.left_out["reader_eye"] == "information only"
    assert "reader_eye" not in report.counted


def test_hook_and_drop_off_points_appear_per_chapter_for_a_main_manuscript_and_a_novella(
        tmp_path):
    p = _project(tmp_path, n=2, novella=True)
    before = {s: rd.book_report(p, s).readiness for s in (None, "nov1")}
    for scope, ms in p.iter_manuscripts():
        for ch in ms.chapters:
            _read(p, ch)
    for scope, ids in ((None, ["c1", "c2"]), ("nov1", ["n1", "n2"])):
        report = rd.book_report(p, scope)
        for cid in ids:
            r = _row(report, cid)
            assert r.status == rd.Status.INFO
            assert re_.counts(r) == (2, 1)
            hook = next(i for i in r.items if i.kind == re_.HOOK)
            text = next(c for _s, m in p.iter_manuscripts() for c in m.chapters
                        if c.id == cid).content
            assert text[hook.start:hook.end] == "nobody rang it at night"
            assert "hooked here" in hook.reason
            assert "How it leaves a reader: Uneasy" in r.message and "critic" in r.message
        assert report.readiness == before[scope]          # information: the figure is unchanged
    stored = rs.load(p)["reader"]
    assert set(stored) == {rs.scope_key(None), rs.scope_key("nov1")}


def test_the_row_follows_a_new_reading_and_a_change_of_words(tmp_path):
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    assert _row(rd.book_report(p, None), "c1").status == rd.Status.NEEDS_MODEL
    _read(p, ch)                                           # kept after the scan was cached
    assert _row(rd.book_report(p, None), "c1").status == rd.Status.INFO
    ch.content += "\nShe ran.\n"
    assert _row(rd.book_report(p, None), "c1").status == rd.Status.NEEDS_MODEL


def test_the_book_check_never_asks_for_the_reading(tmp_path, monkeypatch):
    """The row reads what is kept; a model run of the book check sends no
    reader's-eye request (the job or the Companion makes the reading)."""
    p = _project(tmp_path, n=1)
    called = []
    monkeypatch.setattr(re_, "read_chapter", lambda *a, **k: called.append(1))
    rd.chapter_report(p, p.manuscript.chapters[0], checks=["reader_eye"], llm=Fake())
    assert not called


def test_the_rows_items_are_not_fixes(tmp_path):
    p = _project(tmp_path, n=1)
    _read(p, p.manuscript.chapters[0])
    report = rd.book_report(p, None)
    assert not [c for c in rd.fix_candidates_for(report) if c["kind"] == "reader_eye"]
    from src.ai import fix_queue
    assert not [e for e in fix_queue.entries(report.chapters[0]) if e.check == "reader_eye"]


def test_the_cell_shows_the_marks(qapp, tmp_path):
    from src.ui.scorecard_widget import ScorecardWidget
    p = _project(tmp_path, n=2)
    _read(p, p.manuscript.chapters[0])
    report = rd.book_report(p, None)
    sc = ScorecardWidget()
    try:
        spec = rd.REGISTRY["reader_eye"]
        cell = sc._cell(spec, _row(report, "c1"))
        assert cell.text() == "▲2 ▼1" and "Uneasy" in cell.toolTip()
        empty = sc._cell(spec, _row(report, "c2"))
        assert empty.text() == "–" and "Needs a model" in empty.toolTip()
    finally:
        sc.deleteLater()


# ── The editorial letter ───────────────────────────────────────────────

def test_the_letter_has_a_section_from_the_kept_readings(tmp_path):
    from src.ai import editorial_letter as el
    p = _project(tmp_path, n=2)
    report = rd.book_report(p, None)
    plain = el.write(None, p, None, report, save=False)
    assert "reader" not in plain                          # nothing kept: as before
    _read(p, p.manuscript.chapters[1])
    letter = el.write(None, p, None, report, save=False)
    assert [r["chapter"] for r in letter["reader"]] == ["c2"]
    entry = letter["reader"][0]
    assert entry["hooks"] == 2 and entry["dips"] == 1 and entry["effect"].startswith("Uneasy")
    palette = {"ink_faint": "#999", "ink_soft": "#666", "ink": "#000"}
    html = el.to_html(letter, {"c2": "Chapter 2"}, lambda c: f"go:{c}", palette)
    assert "How a reader may feel, chapter by chapter" in html and "go:c2" in html
    assert "one model reader's view" in html
    old = el.to_html(plain, {}, lambda c: c, palette)
    assert "How a reader may feel" not in old


def test_the_letter_with_a_model_sends_the_same_prompt_as_before(tmp_path):
    from src.ai import chapter_digest, editorial_letter as el
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    digests = chapter_digest.for_project(p)
    digests.entries[ch.id] = {"scenes": [{"pov": "Mara", "what": "she finds the coat",
                                          "purpose": "grief", "quote": "", "start": -1,
                                          "end": -1}], "text_hash": rd.text_hash(ch.content),
                              "v": chapter_digest.VERSION}
    digests._save(ch.id, digests.entries[ch.id])
    report = rd.book_report(p, None)

    class Letter:
        model = "critic"

        def __init__(self):
            self.prompts = []

        def generate_text(self, prompt, system, **kw):
            self.prompts.append(prompt)
            return "WORKS | the ending | Chapter 1\nCANNOT | prose"
    a = Letter()
    el.write(a, p, None, report, save=False)
    _read(p, ch)
    b = Letter()
    letter = el.write(b, p, None, report, save=False)
    assert a.prompts == b.prompts and letter["reader"]


# ── The job ────────────────────────────────────────────────────────────

def last_state(p):
    mine = [j for j in job_store.jobs(p) if j.get("kind") == job_store.KIND_READER]
    return mine[-1].get("state") if mine else ""


def _start(r, scope=None):
    assert r.start(scope, kind=job_store.KIND_READER)


def test_the_job_reads_each_chapter_once_and_a_changed_one_alone(qapp, tmp_path, made):
    p = _project(tmp_path)
    fake = Fake()
    sc, r = runner_for(made, p, lambda: fake)
    _start(r)
    assert until(qapp, lambda: last_state(p) == "done" and idle(r))
    assert len(fake.calls) == 3
    assert all(re_.current(p, ch.id, ch.content) for ch in p.manuscript.chapters)
    _start(r)
    assert until(qapp, lambda: last_state(p) == "done" and idle(r))
    assert len(fake.calls) == 3                            # nothing changed: nothing asked
    p.manuscript.chapters[1].content += "\nShe ran.\n"
    _start(r)
    assert until(qapp, lambda: last_state(p) == "done" and idle(r))
    assert len(fake.calls) == 4 and "She ran." in fake.calls[-1]["prompt"]
    assert "Reader's eye" in r.line()[0] or r.line()[0] == ""


def test_the_job_reads_a_novella(qapp, tmp_path, made):
    p = _project(tmp_path, n=1, novella=True)
    fake = Fake()
    sc, r = runner_for(made, p, lambda: fake)
    _start(r, "nov1")
    assert until(qapp, lambda: last_state(p) == "done" and idle(r))
    sp = p.subprojects[0]
    assert all(re_.current(p, ch.id, ch.content) for ch in sp.manuscript.chapters)
    assert re_.current(p, "c1", p.manuscript.chapters[0].content) is None
    assert rs.scope_key("nov1") in rs.load(p)["reader"]


def test_a_smaller_model_skips_chapters_a_larger_one_has_read(qapp, tmp_path, made,
                                                               monkeypatch):
    from src.ai import model_profile
    p = _project(tmp_path, n=2)
    ch = p.manuscript.chapters[0]
    re_.keep(p, ch.id, dict(re_.read_chapter(Fake(), p, ch, ch.content), size="large"))
    monkeypatch.setattr(model_profile, "size", lambda llm: "compact")
    fake = Fake(model="gemma-4")
    sc, r = runner_for(made, p, lambda: fake)
    _start(r)
    assert until(qapp, lambda: last_state(p) == "done" and idle(r))
    assert len(fake.calls) == 1 and "pier number 2" in fake.calls[0]["prompt"]


def test_the_job_waits_when_the_server_goes_and_carries_on(qapp, tmp_path, made):
    p = _project(tmp_path)
    fake = Fake(fail=1)
    sc, r = runner_for(made, p, lambda: fake)
    _start(r)
    assert until(qapp, lambda: last_state(p) == "waiting" and idle(r))
    assert not re_.readings(p, "c1")
    assert "Reader's eye waiting" in r.line()[0]
    job = [j for j in job_store.jobs(p) if j["kind"] == job_store.KIND_READER][-1]
    r.resume(job["id"])
    assert until(qapp, lambda: last_state(p) == "done" and idle(r))
    assert all(re_.current(p, ch.id, ch.content) for ch in p.manuscript.chapters)


def test_a_bad_answer_is_that_chapters_alone(qapp, tmp_path, made):
    p = _project(tmp_path, n=2)

    class OneBad(Fake):
        def generate_text(self, prompt="", system_prompt="", **kw):
            super().generate_text(prompt, system_prompt, **kw)
            return "I liked it." if "pier number 1" in prompt else REPLY
    fake = OneBad()
    sc, r = runner_for(made, p, lambda: fake)
    _start(r)
    assert until(qapp, lambda: last_state(p) == "done" and idle(r))
    assert re_.current(p, "c1", p.manuscript.chapters[0].content) is None
    assert re_.current(p, "c2", p.manuscript.chapters[1].content) is not None


def test_the_job_writes_no_chapter_and_not_the_project_file(qapp, tmp_path, made):
    p = _project(tmp_path, n=2)
    p.save_project(p.project_path)
    folder = Path(p.project_path).parent

    def files():
        return {str(f.relative_to(folder)): f.read_bytes() for f in folder.rglob("*")
                if f.is_file() and not f.name.endswith((".readiness.json", ".jobs.json"))}
    before = files()
    fake = Fake()
    sc, r = runner_for(made, p, lambda: fake)
    _start(r)
    assert until(qapp, lambda: last_state(p) == "done" and idle(r))
    assert files() == before and len(fake.calls) == 2


def test_one_start_queues_the_reader_job_after_the_check_when_ticked(qapp, tmp_path, made,
                                                                    monkeypatch):
    from src.ui import scorecard_model_run as smr
    p = _project(tmp_path, n=1)
    sc, r = runner_for(made, p, lambda: Fake())
    monkeypatch.setattr(smr, "confirm", lambda *a, **k: (True, False))
    monkeypatch.setattr(smr, "tests_on", lambda: False)
    monkeypatch.setattr(smr, "reader_on", lambda: True)
    sc.start_model_check()
    assert [j["kind"] for j in job_store.jobs(p)] == [job_store.KIND_BOOK,
                                                      job_store.KIND_READER]


def test_the_box_has_the_tick_and_nothing_is_written_until_it_is_ticked(qapp):
    from src.ui import scorecard_model_run as smr
    from src.ui.ui_kit import _settings
    box, keep, start = smr.make_box(None, 3, 3)
    try:
        assert box._reader.text() == smr.READER_TICK and not box._reader.isChecked()
        grid = box.layout()
        rows = {w: grid.getItemPosition(grid.indexOf(w))[0]
                for w in (keep, box._tests, box._reader)}
        assert rows[keep] < rows[box._tests] < rows[box._reader]
    finally:
        box.deleteLater()
    smr.set_reader(False)
    assert not _settings().contains(smr.READER_KEY)
    smr.set_reader(True)
    assert smr.reader_on()
    smr.set_reader(False)
    assert not smr.reader_on()


# ── The Companion ──────────────────────────────────────────────────────

def test_the_companion_shows_a_kept_reading_and_read_again_asks(qapp, tmp_path, monkeypatch):
    from src.ui import background
    from src.ui.manuscript_editor import ChapterEditor
    import src.ai.word_suggest as ws
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    _read(p, ch)
    fake = Fake(reply=REPLY.replace("Uneasy", "Restless"), model="gemma-4")
    monkeypatch.setattr(ws, "get_llm", lambda: fake)
    ed = ChapterEditor(ch, project=p)
    try:
        ed.companion._no_model = False
        ed.companion.run_reader_pass()
        background.wait_all(10000)
        qapp.processEvents()
        view = ed.companion.panel.reader_view.toPlainText()
        assert "From an earlier reading · critic" in view and "Read again" in view
        reads = lambda: [c for c in fake.calls if "first reader" in c["system"]]  # noqa: E731
        assert "Where a reader is hooked" in view and not reads()
        ed.companion.panel._reader_link(__import__("PyQt6.QtCore", fromlist=["QUrl"])
                                        .QUrl("again:"))
        background.wait_all(10000)
        qapp.processEvents()
        assert len(reads()) == 1
        assert "Restless" in ed.companion.panel.reader_view.toPlainText()
        assert {r["model"] for r in re_.readings(p, ch.id)} == {"critic", "gemma-4"}
    finally:
        ed.deleteLater()


def test_the_companion_without_a_model_shows_a_kept_reading_else_the_quick_pass(
        qapp, tmp_path):
    from src.ui import background
    from src.ui.manuscript_editor import ChapterEditor
    p = _project(tmp_path, n=2)
    _read(p, p.manuscript.chapters[0])
    for ch, expect in ((p.manuscript.chapters[0], "From an earlier reading"),
                       (p.manuscript.chapters[1], "Set up a local or cloud model")):
        ed = ChapterEditor(ch, project=p)
        try:
            ed.companion._no_model = True
            ed.companion.run_reader_pass()
            background.wait_all(10000)
            qapp.processEvents()
            assert expect in ed.companion.panel.reader_view.toPlainText()
        finally:
            ed.deleteLater()


# ── Rule 11 ────────────────────────────────────────────────────────────

def test_a_novel_from_before_opens_and_saves_byte_for_byte_with_readings_kept(monkeypatch):
    import shutil
    import src.models.project as model
    from test_project_compat import _v1_project_dir
    from test_tests_tab import Frozen
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        q = WriterProject.load_project(str(path))
        q.save_project(str(path))
        first = path.read_bytes()
        assert re_.work(q, None)[0] == len([c for c in q.manuscript.chapters
                                            if (c.content or "").strip()])
        ch = next(c for c in q.manuscript.chapters if (c.content or "").strip())
        re_.keep(q, ch.id, dict(re_.read_chapter(Fake(), q, ch, ch.content), v=re_.VERSION))
        rd.book_report(q, None)
        again = WriterProject.load_project(str(path))
        again.save_project(str(path))
        assert path.read_bytes() == first
        assert [c.content for c in again.manuscript.chapters] == \
            [c.content for c in q.manuscript.chapters]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_an_older_letter_and_readiness_file_read_as_before(tmp_path):
    from src.ai import editorial_letter as el
    p = _project(tmp_path, n=2)
    rs.readiness_path(p).parent.mkdir(parents=True, exist_ok=True)
    rs.readiness_path(p).write_text(json.dumps(
        {"letter": {"main": {"issues": [], "works": [], "book_hash": "x"}}}))
    letter = el.stored(p, None)
    assert letter is not None and "reader" not in letter
    assert re_.readings(p, "c1") == [] and re_.work(p, None) == (2, 2)


def test_the_safety_check_names_the_readings(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path, n=2, novella=True)
    assert cps._reader_line(p) == ""
    _read(p, p.manuscript.chapters[0])
    _read(p, p.subprojects[0].manuscript.chapters[0])
    assert cps._reader_line(p) == ("Reader's eye: 2 readings kept for 2 chapter(s) in 2 "
                                   "manuscript(s) (1 model(s))")

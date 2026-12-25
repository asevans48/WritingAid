"""L.5: read once, used by all. The job "Read for the Tests tab" (reads each
chapter once, skips a current one, reads a changed one alone, waits when the
server goes and carries on); the "From an earlier reading" block (in a
compact prompt only when the larger reading is current; absent from standard
prompts; nothing private); every tier shows what is stored (a current reading
with its model and date, a stale one "from before your changes" with Read
again); a smaller model never replaces a larger one's reading; a project from
before opens and saves unchanged.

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

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import read_for_tests as rft
from src.data import job_store
from src.data import readiness_state as rs
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

from test_job_queue import _quick, made, qapp, until, idle, runner_for  # noqa: F401,E402

SCENE_A = ("Mara walked down to the pier at dusk. The boats rocked against the posts and "
           "the gulls had gone quiet.\n"
           "\"Don't,\" Mara said when Jonah touched her shoulder. \"Not now.\"\n")
SCENE_B = ("The next morning the harbour was white with fog. Jonah carried the nets alone "
           "and said nothing to anyone.\n")
CHAPTER = SCENE_A + "\n* * *\n\n" + SCENE_B
TONE_REPLY = "TONE: calm | 2\nSHIFT: NONE\n"


class Fake:
    """Answers Tone; anything else is a reply no parser reads (that reading
    is left out, as a model's bad answer is)."""

    def __init__(self, model="critic", compact=None, fail=0, error=None):
        self.model, self.fail, self.error = model, fail, error
        if compact is not None:
            self.compact_prompts = compact
        self.calls = []

    def generate_text(self, prompt="", system_prompt="", **kw):
        if self.fail:
            self.fail -= 1
            raise self.error or ConnectionError("Couldn't reach the model server")
        self.calls.append({"prompt": prompt, "system": system_prompt, **kw})
        if kw.get("task_type") == "character_tone":
            return TONE_REPLY
        return "nothing a parser can read"


def _project(tmp_path, n=3, name="book"):
    p = WriterProject(name="Book", manuscript=Manuscript(title="Book"))
    p.project_path = str(tmp_path / f"{name}.writerproj")
    for i in range(n):
        p.manuscript.chapters.append(Chapter(
            id=f"c{i + 1}", number=i + 1, title=f"Chapter {i + 1}",
            content=CHAPTER.replace("nets", f"nets number {i + 1}"),
            folder_root=p.manuscript.folder_root))
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              notes="lost her brother at sea", secret="she sank the boat"),
                    Character(id="j", name="Jonah", character_type="major")]
    return p


def _tones(calls):
    return [c for c in calls if c.get("task_type") == "character_tone"]


# ── What a chapter is read for ─────────────────────────────────────────

def test_a_chapter_is_read_for_the_tests_that_read_a_chapter_or_a_scene(tmp_path):
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    kinds = [k for k, _ps in rft.passages(p, ch, ch.content)]
    assert kinds[:2] == [ct.KNOWS, ct.HOOK]
    assert kinds.count(ct.TONE) == 2 and kinds.count(ct.SETUPS) == 2     # one per scene
    pk.set_true_story(p, True)
    try:
        assert ct.KNOWS not in [k for k, _ps in rft.passages(p, ch, ch.content)]
    finally:
        pk.set_true_story(p, False)


def test_the_readings_are_of_the_words_the_tests_tab_reads(tmp_path):
    """A scene read by the job is found for the scene at the writer's cursor."""
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    got = rft.read_chapter(Fake(), p, ch, ch.content)
    tones = [r for r in got if r["kind"] == ct.TONE]
    assert len(tones) == 2 and all(r["by"] == ct.MODEL for r in tones)
    assert rft.keep(p, ch.id, "critic", got, ch.content, "large")
    stored = rft.book_readings(p, ch.id)
    assert {r["kind"] for r in stored} == {ct.TONE}
    assert all(r["book"] and r["size"] == "large" and r["chapter_hash"] for r in stored)
    a = ch.content.index("\"Don't")
    first = ct.latest(p, ch.id, ct.TONE, ch.content, a, a + 10)
    assert first is not None and first["start"] == 0


# ── The job ────────────────────────────────────────────────────────────

def _start(r, kind=job_store.KIND_TESTS):
    assert r.start(None, kind=kind)


def test_the_job_reads_each_chapter_once_skips_a_current_one_and_reads_a_changed_one_alone(
        qapp, tmp_path, made):
    p = _project(tmp_path)
    fake = Fake()
    sc, r = runner_for(made, p, lambda: fake)
    _start(r)
    assert until(qapp, lambda: last_state(p) == "done" and idle(r))
    assert len(_tones(fake.calls)) == 6                           # 3 chapters × 2 scenes
    for ch in p.manuscript.chapters:
        assert rft.is_read(p, ch.id, "critic", ch.content)
    first_requests = len(fake.calls)

    _start(r)                                                      # nothing changed
    assert until(qapp, lambda: last_state(p) == "done" and idle(r))
    assert len(fake.calls) == first_requests

    p.manuscript.chapters[1].content += "\nMara laughed for the first time in a year.\n"
    _start(r)
    assert until(qapp, lambda: last_state(p) == "done" and idle(r))
    new = fake.calls[first_requests:]
    assert len(new) == first_requests // 3                         # one chapter's requests
    assert len(_tones(new)) == 2 and any("Mara laughed" in c["prompt"] for c in new)
    # the project file and the chapters are never written by the job
    assert not Path(p.project_path).exists()


def last_state(p):
    mine = [j for j in job_store.jobs(p) if j.get("kind") == job_store.KIND_TESTS]
    return mine[-1].get("state") if mine else ""


def test_the_job_waits_when_the_server_goes_and_carries_on(qapp, tmp_path, made):
    p = _project(tmp_path)
    fake = Fake(fail=1)
    sc, r = runner_for(made, p, lambda: fake)
    _start(r)
    assert until(qapp, lambda: last_state(p) == "waiting" and idle(r))
    job = [j for j in job_store.jobs(p) if j["kind"] == job_store.KIND_TESTS][-1]
    assert "stopped answering" in job["why"]
    assert not rft.book_readings(p, "c1")                         # nothing half-kept
    text, _tip = r.line()
    assert "Read for the tests in Feedback waiting" in text
    r.resume(job["id"])
    assert until(qapp, lambda: last_state(p) == "done" and idle(r))
    assert all(rft.is_read(p, ch.id, "critic", ch.content) for ch in p.manuscript.chapters)


def test_one_start_runs_the_book_check_then_reads_for_the_tests_tab(qapp, tmp_path, made,
                                                                   monkeypatch):
    from src.ui import scorecard_model_run as smr
    p = _project(tmp_path, n=2)
    fake = Fake()
    sc, r = runner_for(made, p, lambda: fake)
    monkeypatch.setattr(smr, "confirm", lambda *a, **k: (True, False))
    monkeypatch.setattr(smr, "tests_on", lambda: True)
    sc.start_model_check()
    kinds = [j["kind"] for j in job_store.jobs(p)]
    assert kinds == [job_store.KIND_BOOK, job_store.KIND_TESTS]
    assert r.job_for(None)["kind"] == job_store.KIND_BOOK       # the scorecard shows the check
    assert until(qapp, lambda: all(j["state"] == "done" for j in job_store.jobs(p))
                 and idle(r), timeout=40)
    tone_at = [i for i, c in enumerate(fake.calls) if c.get("task_type") == "character_tone"]
    book_at = [i for i, c in enumerate(fake.calls) if not str(c.get("task_type") or "")
               .startswith("character_")]
    assert tone_at and book_at and max(book_at) < min(tone_at)


def test_unticked_the_book_check_alone_runs_and_nothing_is_written(qapp, tmp_path, made,
                                                                  monkeypatch):
    from src.ui import scorecard_model_run as smr
    from src.ui.ui_kit import _settings
    p = _project(tmp_path, n=1)
    sc, r = runner_for(made, p, lambda: Fake())
    box, _keep, start = smr.make_box(None, 1, 1)
    made["boxes"].append(box)
    assert not box._tests.isChecked()
    assert smr.TESTS_TICK == "And read it for the tests in Feedback"
    smr.set_tests(False)
    assert not _settings().contains(smr.TESTS_KEY)               # nothing until ticked
    monkeypatch.setattr(smr, "confirm", lambda *a, **k: (True, False))
    sc.start_model_check()
    assert [j["kind"] for j in job_store.jobs(p)] == [job_store.KIND_BOOK]


# ── The block ──────────────────────────────────────────────────────────

def _digest(p, ch, text, model="critic", size="large", read=None):
    from src.ai import chapter_digest
    from src.ai.readiness import text_hash
    entry = {"scenes": [{"pov": "Mara", "what": "Mara meets Jonah on the pier at dusk",
                         "purpose": "she refuses his help", "quote": "", "start": -1,
                         "end": -1},
                        {"pov": "Jonah", "what": "Jonah hauls the nets alone in the fog",
                         "purpose": "", "quote": "", "start": -1, "end": -1}],
             "slips": [], "setups": [], "payoffs": [],
             "changes": [{"who": "Jonah", "how": "stops offering help"}], "reader": None,
             "model": model, "text_hash": text_hash(text), "v": chapter_digest.VERSION}
    if size:
        entry["size"] = size
    if read:
        entry["read"] = read

    def change(data):
        data.setdefault(chapter_digest.KEY, {}).setdefault("main", {})[ch.id] = entry
    rs.update(p, change)


def _ledger(p, ch, text):
    from src.ai import story_ledger
    from src.ai.readiness import text_hash

    def change(data):
        data.setdefault(story_ledger.KEY, {}).setdefault("main", {})[ch.id] = {
            "text_hash": text_hash(text), "shown": "",
            "facts": [{"subject": "Jonah", "fact": "carries the nets alone",
                       "quote": "Jonah carried the nets"},
                      {"subject": "Mara", "fact": "a removed fact", "quote": "Mara walked",
                       "removed": True}]}
    rs.update(p, change)


@pytest.fixture
def block_on(monkeypatch):
    """The block as built, turned on for the two prompts it was made for
    (measured, it is off for both: ``EARLIER_FOR`` is empty)."""
    monkeypatch.setattr(cp, "EARLIER_FOR", cp.MEASURED)


def test_the_block_is_off_where_it_did_not_measure_at_least_as_well(tmp_path):
    from src.ai import who_knows
    assert cp.EARLIER_FOR == frozenset()
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    _digest(p, ch, ch.content)
    chars = cp.named_in(ch.content, p.characters)
    assert cp.EARLIER_HEAD not in who_knows.sent(p, ch, ch.content, chars, [], True)["user"]


def test_the_block_is_given_to_a_compact_prompt_only_when_the_larger_reading_is_current(
        tmp_path, block_on):
    from src.ai import facts_check, who_knows
    p = _project(tmp_path, n=2)
    ch = p.manuscript.chapters[1]
    text = ch.content
    assert cp.earlier_reading(p, ch, text, "knows") == ""         # nothing stored yet
    _digest(p, ch, text)
    _ledger(p, ch, text)
    block = cp.earlier_reading(p, ch, text, "knows")
    assert block.startswith(cp.EARLIER_HEAD)
    assert "Jonah hauls the nets alone in the fog" in block
    assert "Jonah: carries the nets alone" in block and "a removed fact" not in block
    # nothing private: no character's notes or secret, nothing but the chapter's reading
    assert "sank the boat" not in block and "lost her brother" not in block

    chars = cp.named_in(text, p.characters)
    small = who_knows.sent(p, ch, text, chars, [], compact=True)["user"]
    full = who_knows.sent(p, ch, text, chars, [], compact=False)["user"]
    assert cp.EARLIER_HEAD in small and cp.EARLIER_HEAD not in full

    passage = cp.Passage(SCENE_B.strip(), text.index("The next"), False, ch.title)
    seen = {}

    def ask(llm, passage, facts, names, compact, earlier=""):
        seen[compact] = earlier
        return {}
    import src.ai.facts_check as fcm
    real = fcm.ask
    fcm.ask = ask
    try:
        facts_check.read(None, p, passage, ch, text, True)
        facts_check.read(None, p, passage, ch, text, False)
    finally:
        fcm.ask = real
    assert cp.EARLIER_HEAD in seen[True] and seen[False] == ""

    # changed words: not current, so no block
    assert cp.earlier_reading(p, ch, text + "\nA new line.\n", "knows") == ""


def test_no_block_from_a_compact_model_or_a_reading_that_read_less(tmp_path, block_on):
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    _digest(p, ch, ch.content, model="gemma-4-26b-a4b-it-4bit", size=None)
    assert cp.earlier_reading(p, ch, ch.content, "knows") == ""            # its name says compact
    _digest(p, ch, ch.content, size="compact")
    assert cp.earlier_reading(p, ch, ch.content, "knows") == ""
    _digest(p, ch, ch.content, read="read the first 900 of 6,100 words")
    assert cp.earlier_reading(p, ch, ch.content, "knows") == ""
    _digest(p, ch, ch.content, model="critic", size=None)         # an older digest: by name
    assert cp.earlier_reading(p, ch, ch.content, "knows")
    assert cp.earlier_reading(p, ch, ch.content, key="tone") == ""  # not a test it helps


def test_a_digest_keeps_its_models_size(tmp_path):
    from src.ai import chapter_digest
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    llm = Fake(model="critic")
    llm.generate_text = lambda *a, **k: "SCENE | Mara | she waits | she goes | NONE"
    got = chapter_digest.read_chapter(llm, ch, ch.content)
    assert got["size"] in ("standard", "large")


# ── Every tier shows what is stored ────────────────────────────────────

@pytest.fixture
def quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel, test_result_card
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    monkeypatch.setattr(ct, "downloaded_models", lambda: [])
    monkeypatch.setattr(ct, "task_servers", lambda: [])
    ct.set_session(None)
    test_result_card.forget()
    pk.set_current(None)
    yield
    ct.set_session(None)
    test_result_card.forget()
    pk.set_current(None)


def _editor(qapp, p, chapter=0, at=None):
    from PyQt6.QtGui import QTextCursor
    from src.ui.manuscript_editor import ChapterEditor
    p.save_project(p.project_path)
    pk.set_current(p)
    ed = ChapterEditor(p.manuscript.chapters[chapter], project=p)
    ed.resize(1440, 900)
    ed.show()
    qapp.processEvents()
    c = QTextCursor(ed.editor.document())
    c.setPosition(at if at is not None else 5)
    ed.editor.setTextCursor(c)
    return ed


def _settle(qapp, ed):
    from test_tests_tab import _settle as settle
    settle(qapp, ed)


def _read_by_critic(p, ch):
    got = rft.read_chapter(Fake(), p, ch, ch.content)
    assert rft.keep(p, ch.id, "critic", got, ch.content, "large")


def test_with_no_model_a_current_reading_shows_with_its_model_and_date(qapp, tmp_path,
                                                                      quiet, monkeypatch):
    from src.ui import tests_tab
    p = _project(tmp_path, n=1)
    _read_by_critic(p, p.manuscript.chapters[0])
    monkeypatch.setattr(ct, "choice", lambda: None)
    ed = _editor(qapp, p)
    try:
        panel = ed.companion.panel
        assert not panel._tests                                   # not drawn on opening
        tests_tab.run(ed, ct.TONE)
        top = panel._tests[0]
        assert top["by"] == ct.MODEL and top["model"] == "critic" and top.get("_earlier")
        assert panel._tests[1]["by"] != ct.MODEL                  # the plain result, under it
        shown = panel.tests_label.text()
        assert "From an earlier reading · critic, " in shown
        assert "From before your changes" not in shown
    finally:
        ed.close()


def test_with_no_model_a_stale_reading_says_so_and_can_be_read_again(qapp, tmp_path, quiet,
                                                                    monkeypatch):
    from src.ui import tests_tab
    p = _project(tmp_path, n=1)
    _read_by_critic(p, p.manuscript.chapters[0])
    monkeypatch.setattr(ct, "choice", lambda: None)
    ed = _editor(qapp, p)
    try:
        from PyQt6.QtGui import QTextCursor
        c = QTextCursor(ed.editor.document())
        c.setPosition(4)
        c.insertText(" slowly")
        c.setPosition(5)
        ed.editor.setTextCursor(c)
        tests_tab.run(ed, ct.TONE)
        panel = ed.companion.panel
        top = panel._tests[0]
        assert top.get("_stale") and top["model"] == "critic"
        shown = panel.tests_label.text()
        assert "From before your changes" in shown and "Read again" in shown
        # Read again on it: the same test of the same scene as it reads now
        req = tests_tab.read_once_ui.request_for(ed, top)
        assert req["kind"] == ct.TONE and req["passage"].text.startswith("Mara slowly walked")
    finally:
        ed.close()


def test_the_box_off_shows_the_stored_reading_above_the_plain_result(qapp, tmp_path, quiet,
                                                                     monkeypatch):
    from src.ui import tests_tab
    p = _project(tmp_path, n=1)
    _read_by_critic(p, p.manuscript.chapters[0])
    monkeypatch.setattr(ct, "_settings_choice",
                        lambda: ct.Choice("critic", "server:http://127.0.0.1:9|critic",
                                          "Character"))
    monkeypatch.setattr(ct, "build_llm", lambda chosen: Fake(fail=5))
    ed = _editor(qapp, p)
    try:
        tests_tab.run(ed, ct.TONE)
        _settle(qapp, ed)
        panel = ed.companion.panel
        assert panel._tests[0].get("_earlier") and panel._tests[1].get("notice")
    finally:
        ed.close()


def test_a_smaller_models_reading_keeps_the_larger_ones_and_shares_its_card(qapp, tmp_path,
                                                                            quiet, monkeypatch):
    from src.ai import second_reading
    from src.ui import tests_tab
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    _read_by_critic(p, ch)
    gemma = Fake(model="mlx-community/gemma-4-26b-a4b-it-4bit", compact=True)
    monkeypatch.setattr(ct, "_settings_choice",
                        lambda: ct.Choice(gemma.model, "mlx:" + gemma.model, "Character"))
    monkeypatch.setattr(ct, "build_llm", lambda chosen: gemma)
    ed = _editor(qapp, p)
    try:
        tests_tab.run(ed, ct.TONE)
        _settle(qapp, ed)
        tones = [r for r in ct.stored(p, ch.id) if r["kind"] == ct.TONE]
        assert {r["model"] for r in tones} == {"critic", gemma.model}
        assert len([r for r in tones if r.get("book")]) == 2         # both of the box's kept
        panel = ed.companion.panel
        cards = second_reading.group(panel._tests)
        head = next(r for r in cards if r["kind"] == ct.TONE)
        assert head["model"] == "critic"                             # the larger first
        assert [o["model"] for o in head.get("_also") or []] == [gemma.model]
    finally:
        ed.close()


def test_the_writers_own_readings_never_push_out_the_books(tmp_path):
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    _read_by_critic(p, ch)
    for i in range(ct.MAX_PER_CHAPTER + 3):
        res = ct.result(ct.TONE, ct.MODEL, cp.Passage("Mara walked", 0), ch,
                        model=f"model {i}", items=[])
        ct.store(p, res)
    rows = ct.stored(p, ch.id)
    assert len([r for r in rows if not r.get("book")]) == ct.MAX_PER_CHAPTER
    assert len([r for r in rows if r.get("book")]) == 2
    # the job's next read by the same model replaces only its own
    got = rft.read_chapter(Fake(model="fast"), p, ch, ch.content)
    rft.keep(p, ch.id, "fast", got, ch.content, "large")
    _read_by_critic(p, ch)
    books = [r for r in ct.stored(p, ch.id) if r.get("book")]
    assert sorted(r["model"] for r in books) == ["critic", "critic", "fast", "fast"]


# ── A project from before ──────────────────────────────────────────────

def test_a_readiness_file_from_before_is_read_as_before(tmp_path):
    p = _project(tmp_path, n=1)
    ch = p.manuscript.chapters[0]
    old = ct.result(ct.TONE, ct.MODEL, cp.Passage("Mara walked", 0), ch, model="Cydonia",
                    items=[])
    ct.store(p, old)
    before = rs.path(p).read_bytes() if hasattr(rs, "path") else None
    assert rft.earlier(p, ch.id, ct.TONE, 0, 11, ch.content)["model"] == "Cydonia"
    assert rft.work(p, None)[0] == 1 and not rft.book_readings(p, ch.id)
    assert cp.earlier_reading(p, ch, ch.content, "knows") == ""
    if before is not None:
        assert rs.path(p).read_bytes() == before                  # reading writes nothing


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_opens_and_saves_unchanged(qapp, tmp_path, kind, quiet,
                                                          monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from test_tests_tab import Frozen, _files
    from src.ui import write_ribbon, tests_tab
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    monkeypatch.setattr(ct, "choice", lambda: None)
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
        write_ribbon.show_tab(ed, "Tests", remember=False)
        tests_tab.run(ed, ct.TONE)                                # no model: nothing stored
        q.save_project(path)
        ed.close()
        pk.set_current(None)

    def files():
        return {k: v for k, v in _files(folder).items()
                if "backup_" not in k and "companion_state" not in k}
    round_trip()
    before = files()
    round_trip()
    assert files() == before
    assert not any(k.endswith(".jobs.json") for k in before)


def test_the_safety_check_names_the_books_readings_and_the_jobs_kinds(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path, n=1)
    _read_by_critic(p, p.manuscript.chapters[0])
    assert "2 read for the Tests tab by the book's job" in cps._tests_line(p)

"""C.10: relationships across the book. On a character's page, 🤝 How they see ▸
lists each other character who shares a chapter; the card shows, with no
model, the chapters both appear in, the lines where each names the other and
the kept Who knows what lines where one assumes something about the other
(never empty); a job (8.1b's runner) reads each shared chapter with prompt 14
(only that chapter, the two cards and that chapter's C.9 lines), keeps the
reading per pair, per chapter, per model in the readiness file (C.1's Tests
key, kind "relation"), and reads a changed chapter again alone; the card
joins the readings into two lines, the turning points and the notes against
the writer's notes. Fake models only: no model is loaded and the box is never
called.
"""

import os
import shutil
import sys
from datetime import datetime
from html import unescape
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import prompts_relation as pr
from src.ai import relations as rel
from src.data import job_store
from src.data import readiness_state as rs
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, Subproject, WriterProject

from test_job_queue import _quick, made, qapp, until, idle, runner_for  # noqa: F401,E402

ONE = ("Mara mended the nets on the pier while Jonah watched the boats.\n"
       "\"Jonah, hand me the twine,\" Mara said.\n"
       "\"You never ask nicely,\" Jonah said. \"Mara always gives orders.\"\n")
TWO = ("Tobin rowed out alone. Nobody else was on the water that morning.\n"
       "\"Cold,\" Tobin said.\n")
THREE = ("Mara found Jonah at the end of the pier, the letter in his hand.\n"
         "\"You read it,\" Mara said. \"Jonah, you read my letter.\"\n"
         "\"I had to,\" Jonah said. \"I trusted you, Mara.\"\n"
         "She turned away from him and did not look back.\n")
FOUR = ("Mara and Jonah sat in the boat shed without speaking.\n"
        "\"I'm sorry,\" Jonah said at last.\n")


def _reply(a_trust=4, b_trust=4, turn="NONE", against="AGAINST: NONE", quote="mended the nets"):
    return (f"CHARACTER: Mara\n"
            f"TRUST: {a_trust} | \"{quote}\"\n"
            f"WARMTH: 3 | \"words that are nowhere in it\"\n"
            f"TENSION: - | \n"
            f"IN SHORT: she leans on him\n"
            f"END\n"
            f"CHARACTER: Jonah\n"
            f"TRUST: {b_trust} | \"{quote}\"\n"
            f"WARMTH: 2\n"
            f"TENSION: 3 | \"{quote}\"\n"
            f"END\n"
            f"TURN: {turn}\n"
            f"{against}\n")


class Fake:
    def __init__(self, reply=None, model="critic", fail=0, by_chapter=None):
        self.reply, self.model, self.fail = reply or _reply(), model, fail
        self.by_chapter = by_chapter or {}
        self.calls = []

    def generate_text(self, prompt="", system_prompt="", **kw):
        if self.fail:
            self.fail -= 1
            raise ConnectionError("Couldn't reach the model server")
        self.calls.append({"prompt": prompt, "system": system_prompt, **kw})
        for words, reply in self.by_chapter.items():
            if words in prompt:
                return reply
        return self.reply


def _project(tmp_path, name="book", kind=None, novella=False):
    p = WriterProject(name="Book", manuscript=Manuscript(title="Book"))
    p.project_path = str(tmp_path / f"{name}.writerproj")
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              personality="guarded", notes="She trusts no one on the island.",
                              secret="She burned the first boat."),
                    Character(id="j", name="Jonah", character_type="supporting",
                              notes="Loyal to Mara whatever she does."),
                    Character(id="t", name="Tobin", character_type="minor")]
    for i, text in enumerate((ONE, TWO, THREE, FOUR)):
        p.manuscript.chapters.append(Chapter(id=f"c{i + 1}", number=i + 1,
                                             title=["Nets", "Alone", "The Letter", "Shed"][i],
                                             content=text))
    if novella:
        sp = Subproject(id="nov1", name="The Long Night",
                        manuscript=Manuscript(title="The Long Night"))
        sp.manuscript.chapters.append(Chapter(id="n1", number=1, title="Night", content=FOUR))
        p.subprojects.append(sp)
    if kind:
        pk.set_kind(p, kind)
    return p


def _knows(p, cid, text, who="Mara", about="Jonah", belief="Jonah blames her for the storm",
           truth="OPEN", quote="\"You read it,\" Mara said"):
    at = text.find(quote.strip('"'))
    res = ct.result(ct.KNOWS, ct.MODEL, None, None, model="critic",
                    items=[{"field": "assumes", "name": who, "quote": quote.strip('"'),
                            "start": at, "end": at + len(quote.strip('"'))}],
                    people=[{"name": who, "knows": [], "doesnt": [], "too_soon": [],
                             "assumes": [{"belief": belief, "truth": truth, "about": about,
                                          "fi": None, "item": 0}]}])
    res.update(chapter_id=cid, start=0, end=len(text), fingerprint=cp.fingerprint(text))
    assert ct.store(p, res)
    return res


def _read(p, cid, llm=None):
    ch = next(c for c in p.manuscript.chapters if c.id == cid)
    entry = rel.read_chapter(llm or Fake(), p, ch, ch.content, "Mara", "Jonah")
    assert rel.keep(p, cid, entry)
    return entry


# ── The prompt in the one registry ────────────────────────────────────

def test_prompt_14_is_registered_from_its_own_module():
    assert "prompts_relation" in cp.PROMPT_MODULES
    p = cp.PROMPTS["relation"]
    assert (p.number, p.piece, p.max_tokens, p.reading) == (14, "C.10", 600, True)
    assert ct.TITLES[ct.RELATION] == "How they see each other"
    assert ct.RELATION in ct.NOT_CARDS


# ── Without a model ───────────────────────────────────────────────────

def test_the_chapters_both_appear_in_and_the_lines_naming_the_other(tmp_path):
    p = _project(tmp_path)
    shared = rel.together(p, "Mara", "Jonah")
    assert [t.chapter_id for t in shared] == ["c1", "c3", "c4"]
    one, three, four = shared
    assert (one.lines_a, one.lines_b) == (1, 1)
    assert "Jonah, hand me the twine" in one.said_a
    assert (three.lines_a, three.lines_b) == (1, 1) and "I trusted you, Mara" in three.said_b
    assert (four.lines_a, four.lines_b) == (0, 0)
    assert rel.partners(p, "Mara") == [("Jonah", 3)]
    assert rel.partners(p, "Tobin") == []


def test_the_plain_card_is_never_empty_and_shows_kept_assumptions(qapp, tmp_path):
    from src.ui import relation_page as rp
    p = _project(tmp_path)
    _knows(p, "c3", THREE)
    shared = rel.together(p, "Mara", "Jonah")
    text = unescape(rp.plain_html(p, "Mara", "Jonah", shared))
    assert "Together in 3 chapters" in text
    assert "Mara names Jonah in 1 line" in text and "Jonah names Mara in 1 line" in text
    assert "Mara assumes, about Jonah: Jonah blames her for the storm" in text
    assert "the story hasn't settled this yet" in text and "Who knows what, critic" in text
    rp.ROWS, keep_rows = 1, rp.ROWS
    try:
        assert "… and 2 more chapters" in unescape(rp.plain_html(p, "Mara", "Jonah", shared))
    finally:
        rp.ROWS = keep_rows
    none = unescape(rp.plain_html(p, "Mara", "Tobin", rel.together(p, "Mara", "Tobin")))
    assert "not named in the same chapter yet" in none
    assert rel.KIND not in str(rs.load(p))            # nothing kept by looking (T9)


def test_a_stale_assumption_is_shown_as_from_before_the_changes(qapp, tmp_path):
    from src.ui import relation_page as rp
    p = _project(tmp_path)
    _knows(p, "c3", THREE)
    p.manuscript.chapters[2].content = "The rain came. " + THREE
    shared = rel.together(p, "Mara", "Jonah")
    text = unescape(rp.plain_html(p, "Mara", "Jonah", shared))
    assert "read before your changes" in text
    assert rel.assumes_in(p, "c3", p.manuscript.chapters[2].content, "Mara", "Jonah")[0][
        "current"] is False


# ── Prompt 14 ─────────────────────────────────────────────────────────

def test_a_chapters_prompt_holds_only_that_chapter_the_cards_and_its_lines(tmp_path):
    p = _project(tmp_path)
    _knows(p, "c3", THREE)
    _knows(p, "c1", ONE, belief="Jonah will always fetch the twine",
           quote="Jonah, hand me the twine")
    fake = Fake()
    _read(p, "c3", fake)
    prompt = fake.calls[0]["prompt"]
    assert "I trusted you, Mara" in prompt and "mended the nets" not in prompt
    assert "boat shed" not in prompt                          # no other chapter
    assert "- Mara (protagonist): guarded; She trusts no one on the island." in prompt
    assert "- Jonah (character): Loyal to Mara whatever she does." in prompt
    assert "burned the first boat" not in prompt              # never the secret
    assert "Tobin" not in prompt
    assert "Mara assumes, about Jonah: Jonah blames her for the storm" in prompt
    assert "fetch the twine" not in prompt                    # another chapter's C.9 line
    assert "chapter 3: “The Letter”" in prompt
    assert fake.calls[0]["system"].startswith(pr.RELATION_SYSTEM)
    assert fake.calls[0]["max_tokens"] == 600 and fake.calls[0]["temperature"] == 0.2


def test_answers_parse_and_a_quote_not_in_the_text_is_dropped(tmp_path):
    p = _project(tmp_path)
    e = _read(p, "c1", Fake(_reply(turn="she starts to give orders | \"hand me the twine\"",
                                   against="AGAINST: Mara | she trusts Jonah here | "
                                           "\"hand me the twine\"\nAGAINST: Jonah | he mocks "
                                           "her | \"not in the chapter at all\"")))
    mara, jonah = e["sees"]["Mara"], e["sees"]["Jonah"]
    assert mara["of"] == "Jonah" and mara["trust"]["score"] == 4
    assert mara["trust"]["quote"] == "mended the nets" and mara["trust"]["start"] == \
        ONE.find("mended the nets")
    assert mara["warmth"] == {"score": 3, "quote": "", "start": -1, "end": -1}
    assert mara["tension"]["score"] is None and mara["short"] == "she leans on him"
    assert jonah["warmth"]["score"] == 2 and jonah["tension"]["score"] == 3
    assert e["turn"]["what"] == "she starts to give orders"
    assert e["turn"]["quote"] == "hand me the twine"
    assert [x["name"] for x in e["against"]] == ["Mara"]
    assert e["dropped"] == 2                       # warmth's quote, and the second note's
    assert e["pair"] == ["Jonah", "Mara"] and e["kind"] == "relation"
    assert e["text_hash"] == rel.text_hash(ONE) and e["size"]


def test_the_compact_answer_is_scaled_and_a_broken_one_raises(tmp_path, monkeypatch):
    got = pr.parse_relation(_reply(a_trust=3, b_trust=0), ONE, "Mara", "Jonah", compact=True)
    assert got["sees"]["Mara"]["trust"]["score"] == 5 and got["sees"]["Jonah"]["trust"][
        "score"] == 0
    with pytest.raises(cp.Unreadable):
        pr.parse_relation("They get on well, mostly.", ONE, "Mara", "Jonah")
    with pytest.raises(cp.Unreadable):
        pr.parse_relation("CHARACTER: Tobin\nTRUST: 3\nEND", ONE, "Mara", "Jonah")
    cut = pr.parse_relation("CHARACTER: Mara\nTRUST: 2 | \"mended the nets\"\nWARM", ONE,
                            "Mara", "Jonah")
    assert cut["sees"]["Mara"]["trust"]["score"] == 2 and "Jonah" not in cut["sees"]
    s, u = pr.relation_prompt("- Mara", "Mara", "Jonah", "chapter 1", ONE, [], compact=True)
    assert "0 to 3" in u and "IN SHORT" not in u


def test_a_dash_for_no_quote_is_not_dropped_and_a_turn_skips_a_chapter_not_shown(tmp_path):
    got = pr.parse_relation("CHARACTER: Mara\nTRUST: 4 | -\nTENSION: 0 | —\nEND\n"
                            "CHARACTER: Jonah\nTRUST: 3 | N/A\nEND", ONE, "Mara", "Jonah")
    assert got["dropped"] == 0 and got["sees"]["Jonah"]["trust"]["score"] == 3
    p = _project(tmp_path)
    _read(p, "c1", Fake(_reply(a_trust=5)))
    _read(p, "c3", Fake(_reply(a_trust="-", quote="I trusted you, Mara")))
    _read(p, "c4", Fake(_reply(a_trust=1, quote="sat in the boat shed")))
    ac = rel.across(p, "Mara", "Jonah")
    assert [t["chapter_id"] for t in ac.turns] == ["c4"]
    assert "Mara's trust in Jonah falls from 5 to 1" in ac.turns[0]["moves"]


def test_a_model_error_raises(tmp_path):
    p = _project(tmp_path)

    class Err(Fake):
        def generate_text(self, prompt="", system_prompt="", **kw):
            return "Error generating text: the key was refused"
    ch = p.manuscript.chapters[0]
    with pytest.raises(RuntimeError):
        rel.read_chapter(Err(), p, ch, ch.content, "Mara", "Jonah")


def test_a_long_chapter_for_a_small_model_sends_the_parts_that_name_them(tmp_path,
                                                                        monkeypatch):
    p = _project(tmp_path)
    filler = "The weather over the island was grey and the gulls cried. " * 40
    ch = p.manuscript.chapters[0]
    ch.content = "\n".join([filler] * 8 + [ONE] + [filler] * 8)
    monkeypatch.setattr(rel, "COMPACT_CHARS", 3000)
    monkeypatch.setattr(ct, "is_compact", lambda llm: True)
    fake = Fake()
    e = rel.read_chapter(fake, p, ch, ch.content, "Mara", "Jonah")
    assert "hand me the twine" in fake.calls[0]["prompt"]
    assert fake.calls[0]["prompt"].count("gulls cried") < 200
    assert e["read"].startswith("read the parts that name them")


# ── Kept: C.1's Tests key, kind "relation" ─────────────────────────────

def test_kept_per_pair_per_chapter_and_a_smaller_model_never_replaces_a_larger(tmp_path):
    p = _project(tmp_path)
    _knows(p, "c1", ONE)
    big = dict(_read(p, "c1"), size="large")
    rel.keep(p, "c1", big)
    small = rel.read_chapter(Fake(model="gemma-4"), p, p.manuscript.chapters[0], ONE,
                             "Mara", "Jonah")
    rel.keep(p, "c1", dict(small, size="compact"))
    rows = rel.readings(p, "c1", ["Mara", "Jonah"])
    assert {r["model"] for r in rows} == {"critic", "gemma-4"}
    assert rel.current(p, "c1", ONE, ["Jonah", "Mara"])["model"] == "critic"
    assert rel.is_read(p, "c1", ONE, ["Mara", "Jonah"], "large")
    assert not rel.is_read(p, "c1", ONE, ["Mara", "Tobin"], "compact")
    rel.keep(p, "c1", dict(big, date="2026-12-01 10:00"))            # the same model again
    assert len(rel.readings(p, "c1", ["Mara", "Jonah"])) == 2
    stored = ct.stored(p, "c1")
    assert [r["kind"] for r in stored].count("knows") == 1           # C.9's reading untouched
    assert rel.current(p, "c1", ONE + "x", ["Mara", "Jonah"]) is None


def test_the_tests_tabs_own_store_never_pushes_a_pair_out(tmp_path, monkeypatch):
    p = _project(tmp_path)
    _read(p, "c1")
    monkeypatch.setattr(ct, "MAX_PER_CHAPTER", 2)
    for kind in ("tone", "pace", "hook"):
        res = ct.result(kind, ct.MODEL, None, None, model="critic")
        res["chapter_id"] = "c1"
        ct.store(p, res)
    assert rel.readings(p, "c1", ["Mara", "Jonah"])
    from src.ai import read_for_tests
    read_for_tests.keep(p, "c1", "critic", [], ONE)
    assert rel.readings(p, "c1", ["Mara", "Jonah"])                  # L.5's keep leaves it


# ── Across the book ───────────────────────────────────────────────────

def test_across_joins_the_lines_turning_points_and_notes(tmp_path):
    p = _project(tmp_path)
    _read(p, "c1", Fake(_reply(a_trust=4, b_trust=4)))
    _read(p, "c3", Fake(_reply(a_trust=1, b_trust=4, quote="I trusted you, Mara",
                               turn="the letter breaks her trust | \"You read it\"",
                               against="AGAINST: Jonah | he blames her, not loyal | "
                                       "\"I trusted you, Mara\"")))
    ac = rel.across(p, "Mara", "Jonah")
    assert [x.trust for x in ac.lines["Mara"]] == [4, 1]
    assert [x.trust for x in ac.lines["Jonah"]] == [4, 4]
    assert ac.todo == 1 and ac.models == ["critic"]
    turn = ac.turns[0]
    assert turn["chapter_id"] == "c3" and turn["what"] == "the letter breaks her trust"
    assert "Mara's trust in Jonah falls from 4 to 1" in turn["moves"]
    assert ac.against[0]["name"] == "Jonah" and ac.against[0]["chapter_id"] == "c3"
    p.manuscript.chapters[2].content = THREE + "Later.\n"
    again = rel.across(p, "Mara", "Jonah")
    assert again.stale == ["c3"] and again.todo == 2


def test_the_model_card_and_right_not_right(qapp, tmp_path):
    from src.data import check_outcomes as co
    from src.ui import relation_page as rp
    p = _project(tmp_path)
    _read(p, "c1")
    _read(p, "c3", Fake(_reply(a_trust=1, quote="I trusted you, Mara",
                               against="AGAINST: Jonah | not loyal here | "
                                       "\"I trusted you, Mara\"")))
    ac = rel.across(p, "Mara", "Jonah")
    text = unescape(rp.model_html(p, ac))
    assert "How Mara sees Jonah" in text and "How Jonah sees Mara" in text
    assert "trust 4 → 1" in text and "Where it turns" in text
    assert "Against your notes" in text and "critic's note" in text
    assert "rel:right:0" in rp.model_html(p, ac)

    class Page:
        _project = p
        relation_across = ac

        def window(self):
            return None
    assert rp.answer(Page(), 0, False)
    out = co.outcome(p, "model:relation|critic")
    assert out.not_a_problem == 1


# ── The job ───────────────────────────────────────────────────────────

def _jobs(p):
    return [j for j in job_store.jobs(p) if j.get("kind") == job_store.KIND_RELATION]


def _state(p):
    mine = _jobs(p)
    return mine[-1].get("state") if mine else ""


def _start(r, scope=None):
    assert r.start(scope, kind=job_store.KIND_RELATION, pair=["Mara", "Jonah"])


def test_the_job_reads_each_shared_chapter_once_and_a_changed_one_alone(qapp, tmp_path, made):
    p = _project(tmp_path)
    fake = Fake()
    sc, r = runner_for(made, p, lambda: fake)
    _start(r)
    assert until(qapp, lambda: _state(p) == "done" and idle(r))
    assert len(fake.calls) == 3
    assert _jobs(p)[-1]["pair"] == ["Jonah", "Mara"]
    assert all(rel.current(p, c, t, ["Mara", "Jonah"]) for c, t in
               (("c1", ONE), ("c3", THREE), ("c4", FOUR)))
    _start(r)
    assert until(qapp, lambda: _state(p) == "done" and idle(r))
    assert len(fake.calls) == 3                            # nothing changed: nothing asked
    p.manuscript.chapters[3].content = FOUR + "\"Forget it,\" Mara said.\n"
    _start(r)
    assert until(qapp, lambda: _state(p) == "done" and idle(r))
    assert len(fake.calls) == 4 and "Forget it" in fake.calls[-1]["prompt"]


def test_two_pairs_are_two_jobs_and_a_novella_its_own(qapp, tmp_path, made):
    p = _project(tmp_path, novella=True)
    fake = Fake()
    sc, r = runner_for(made, p, lambda: fake)
    assert rel.scopes(p, "Mara", "Jonah") == [None, "nov1"]
    _start(r, "nov1")
    assert until(qapp, lambda: _state(p) == "done" and idle(r))
    assert len(fake.calls) == 1 and rel.current(p, "n1", FOUR, ["Mara", "Jonah"])
    assert rel.current(p, "c4", FOUR, ["Mara", "Jonah"]) is None
    assert r.job_for("nov1", job_store.KIND_RELATION, ["Mara", "Tobin"]) is None


def test_the_job_waits_when_the_server_goes_and_carries_on(qapp, tmp_path, made):
    p = _project(tmp_path)
    fake = Fake(fail=1)
    sc, r = runner_for(made, p, lambda: fake)
    _start(r)
    assert until(qapp, lambda: _state(p) == "waiting" and idle(r))
    assert "How they see each other waiting" in r.line()[0]
    r.resume(_jobs(p)[-1]["id"])
    assert until(qapp, lambda: _state(p) == "done" and idle(r))
    assert len(rel.across(p, "Mara", "Jonah").readings) == 3


def test_a_bad_answer_is_that_chapters_alone(qapp, tmp_path, made):
    p = _project(tmp_path)
    fake = Fake(by_chapter={"I trusted you": "I liked them both."})
    sc, r = runner_for(made, p, lambda: fake)
    _start(r)
    assert until(qapp, lambda: _state(p) == "done" and idle(r))
    ac = rel.across(p, "Mara", "Jonah")
    assert set(ac.readings) == {"c1", "c4"}


def test_the_job_writes_no_chapter_and_not_the_project_file(qapp, tmp_path, made):
    p = _project(tmp_path)
    p.save_project(p.project_path)
    folder = Path(p.project_path).parent

    def files():
        return {str(f.relative_to(folder)): f.read_bytes() for f in folder.rglob("*")
                if f.is_file() and not f.name.endswith((".readiness.json", ".jobs.json"))}
    before = files()
    fake = Fake()
    sc, r = runner_for(made, p, lambda: fake)
    _start(r)
    assert until(qapp, lambda: _state(p) == "done" and idle(r))
    assert files() == before and len(fake.calls) == 3


def test_nothing_is_read_in_a_true_story(tmp_path):
    p = _project(tmp_path, kind="journalism")
    assert rel.work(p, None, ["Mara", "Jonah"]) == (0, 0)
    report, _w = rel.run(p, None, ["Mara", "Jonah"], make_llm=lambda: Fake())
    assert report.chapters == [] and not report.read


# ── The character's page ──────────────────────────────────────────────

class _Runner:
    def __init__(self):
        self.started = []

    def jobs(self):
        return []

    def running_id(self):
        return None

    def start(self, scope, **kw):
        self.started.append((scope, kw))
        return True


def _page(p, character, runner=None):
    from PyQt6.QtWidgets import QMainWindow, QVBoxLayout, QWidget
    from src.ui import relation_page as rp
    win = QMainWindow()
    win.job_queue = runner
    holder = QWidget()
    win.setCentralWidget(holder)
    page = QWidget()
    page._project = p
    page.character = character
    QVBoxLayout(holder).addWidget(page)
    rp.attach_page(page, QVBoxLayout(page))
    return win, page


def test_the_page_lists_partners_and_draws_the_plain_card(qapp, tmp_path, monkeypatch):
    from src.ui import relation_page as rp
    p = _project(tmp_path)
    monkeypatch.setattr(rp, "_model", lambda: ("", ""))
    win, page = _page(p, p.characters[0])
    try:
        assert page.relation_btn.text() == "🤝 How they see ▸"
        assert page.relation_btn.isVisibleTo(page) and not page.relation_card.isVisibleTo(page)
        rp.fill(page, page.relation_menu)
        assert [a.text() for a in page.relation_menu.actions()] == \
            ["Jonah · 3 chapters together"]
        rp.show(page, "Jonah")
        text = unescape(page.relation_label.text())
        assert page.relation_card.isVisibleTo(page)
        assert "How Mara and Jonah see each other" in text
        assert rel.PLAIN_LINE in text and "Together in 3 chapters" in text
        win2, page2 = _page(p, p.characters[2])
        rp.fill(page2, page2.relation_menu)
        acts = page2.relation_menu.actions()
        assert acts[0].text() == "No one shares a chapter with them yet" and \
            not acts[0].isEnabled()
        win2.close()
    finally:
        win.close()


def test_hidden_in_a_true_story(qapp, tmp_path):
    p = _project(tmp_path, kind="journalism")
    win, page = _page(p, p.characters[0])
    try:
        assert not page.relation_btn.isVisibleTo(page)
    finally:
        win.close()


def test_with_the_server_the_link_starts_one_job_per_manuscript(qapp, tmp_path, monkeypatch):
    from src.ui import relation_page as rp
    p = _project(tmp_path, novella=True)
    monkeypatch.setattr(rp, "_model", lambda: ("home", "critic"))
    runner = _Runner()
    win, page = _page(p, p.characters[0], runner)
    try:
        rp.show(page, "Jonah")
        text = unescape(page.relation_label.text())
        assert "Read how they see each other" in text and "4 chapters, about" in text
        assert "on critic" in text and rel.NEEDS_SERVER not in text
        assert rp.start(page)
        assert [(s, kw["pair"], kw["kind"]) for s, kw in runner.started] == \
            [(None, ["Jonah", "Mara"], job_store.KIND_RELATION),
             ("nov1", ["Jonah", "Mara"], job_store.KIND_RELATION)]
    finally:
        win.close()


def test_a_local_model_is_offered_with_a_rough_time(qapp, tmp_path, monkeypatch):
    from src.ui import relation_page as rp
    p = _project(tmp_path)
    monkeypatch.setattr(rp, "_model", lambda: ("device", "mlx-community/Cydonia-24B-v3.1-4bit"))
    win, page = _page(p, p.characters[0], _Runner())
    try:
        rp.show(page, "Jonah")
        text = unescape(page.relation_label.text())
        assert rel.NEEDS_SERVER in text
        assert "3 chapters, about 4 minutes on Cydonia 24B" in text
    finally:
        win.close()


def test_an_online_model_asks_first_and_nothing_starts_on_cancel(qapp, tmp_path, monkeypatch):
    from src.ui import relation_page as rp
    p = _project(tmp_path)
    monkeypatch.setattr(rp, "_model", lambda: ("online", "Claude"))
    runner = _Runner()
    win, page = _page(p, p.characters[0], runner)
    asked = []
    try:
        rp.show(page, "Jonah")
        assert not rp.start(page, confirm=lambda n, t, w: asked.append((n, t, w)) or False)
        assert asked and asked[0][:2] == ("Claude", 3) and asked[0][2] > 0
        assert runner.started == []
        assert rp.start(page, confirm=lambda n, t, w: True) and len(runner.started) == 1
    finally:
        win.close()


def test_the_card_draws_kept_readings_with_no_model(qapp, tmp_path, monkeypatch):
    from src.ui import relation_page as rp
    p = _project(tmp_path)
    _read(p, "c1")
    _read(p, "c3")
    _read(p, "c4")
    monkeypatch.setattr(rp, "_model", lambda: ("", ""))
    win, page = _page(p, p.characters[1])
    try:
        rp.show(page, "Mara")
        text = unescape(page.relation_label.text())
        assert "As critic reads it" in text and "How Jonah sees Mara" in text
        assert rel.PLAIN_LINE not in text and "What the text shows" not in text
        assert "Together in 3 chapters" in text                   # the plain part stays
    finally:
        win.close()


def test_the_characters_widget_has_the_button_after_who_knows_what(qapp, tmp_path):
    from src.ui.characters_widget import CharactersWidget
    p = _project(tmp_path)
    w = CharactersWidget()
    try:
        w.set_project(p)
        w.load_data(p.characters)
        w.character_list.setCurrentRow(0)
        page = w.current_character_widget
        lay = getattr(page, "header_actions", None) or page.relation_btn.parentWidget().layout()
        order = [lay.itemAt(i).widget() for i in range(lay.count())]   # N.16: in the header
        assert order.index(page.relation_btn) == order.index(page.knows_btn) + 1
    finally:
        w.close()


# ── Rule 11 ───────────────────────────────────────────────────────────

class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 30, 9, 0, 0)


def test_a_novel_from_before_opens_and_saves_byte_for_byte_with_readings_kept(monkeypatch):
    import src.models.project as model
    from test_project_compat import _v1_project_dir
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        q = WriterProject.load_project(str(path))
        q.save_project(str(path))
        first = path.read_bytes()
        assert rel.partners(q, "Mara") == []                     # no characters: nothing
        q2 = q.model_copy(deep=True)                               # the same side files
        q2.characters = _project(Path(d)).characters
        ch = next(c for c in q2.manuscript.chapters if (c.content or "").strip())
        assert rel.keep(q2, ch.id, rel.read_chapter(Fake(), q2, ch, ch.content, "Mara",
                                                    "Jonah"))
        assert rel.readings(q2, ch.id, ["Mara", "Jonah"])
        again = WriterProject.load_project(str(path))
        again.save_project(str(path))
        assert path.read_bytes() == first
        assert [c.content for c in again.manuscript.chapters] == \
            [c.content for c in q.manuscript.chapters]
    finally:
        shutil.rmtree(d, ignore_errors=True)


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_draws_the_card_and_saves_unchanged(qapp, tmp_path, kind,
                                                                    monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from src.ui import relation_page as rp
    monkeypatch.setattr(model, "datetime", Frozen)
    monkeypatch.setattr(rp, "_model", lambda: ("", ""))
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def files():
        return {str(f.relative_to(folder)): f.read_bytes()
                for f in sorted(Path(folder).rglob("*")) if f.is_file()
                and "backup_" not in f.name and "companion_state" not in f.name}

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        if len(q.characters) >= 2:
            win, page = _page(q, q.characters[0])
            rp.fill(page, page.relation_menu)
            rp.show(page, q.characters[1].name)
            assert page.relation_label.text()
            win.close()
        q.save_project(path)
        pk.set_current(None)
    round_trip()
    before = files()
    round_trip()
    assert files() == before


def test_the_safety_check_counts_the_readings(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    _read(p, "c1")
    _read(p, "c3")
    line = cps._tests_line(p)
    assert "relation" in line and "2 relationship readings (1 pair)" in line

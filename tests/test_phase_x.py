"""X.14: the phase's sweep. Phase X checked against the four things the
writer asked for on 11 December (right_context.md):

1. **room**: the sweep's baseline is empty, and a model no piece saw
   (6,000 tokens, a longest reply of 1,000, Frontier) fails nothing that
   does not fail at 8,192;
2. **the search**: the test set's score against X.2's first row, task by
   task, no ``never`` item, and every search through ``retrieval.find``;
3. **the old way** stays off, said to be for comparison only;
4. **the prompts**: the standard (``tests/fits/standard.py``) no worse
   than recorded in ``tests/data/x14_standard.json``;
5. **feedback**: a fresh project sends exactly what it sends with the
   tuning out of the path (``tune.BYPASS``);
6. **privacy**: a person's private note and secret, a source's contact
   and a reader's name, planted, reach no request of the sweep, no line
   the app prints, no line of the search's log and no embedding call.

Invented text only; nothing is sent anywhere.
"""

from __future__ import annotations

import ast
import json
import tempfile
from pathlib import Path

import pytest

from tests.fits import sweep, tasks

ROOT = Path(__file__).resolve().parents[1]
STANDARD = ROOT / "tests" / "data" / "x14_standard.json"


@pytest.fixture(scope="module")
def big():
    from tests.fits import big_project, env
    tmp = Path(tempfile.mkdtemp(prefix="x14_"))
    with env.isolated(tmp):
        b = big_project.build(tmp / "big")
        tasks.prepare(b)
        yield b


# ── 1. Room ────────────────────────────────────────────────────────────

def test_the_sweeps_baseline_is_empty():
    assert sweep.load_baseline() == {}
    assert json.loads(sweep.BASELINE.read_text(encoding="utf-8")) == {}


def test_the_unseen_model_is_a_frontier_one_of_six_thousand(big):
    from src.ai import context_budget as cb, model_tier
    from tests.fits.recorder import Recorder
    rec = Recorder(*sweep.UNSEEN)
    assert model_tier.tier_of(rec) == "frontier"
    assert cb.context_of(rec)[0] == 6000
    assert sweep.UNSEEN not in sweep.cases()            # no piece saw it


@pytest.mark.parametrize("name", sorted(tasks.TASKS))
def test_nothing_fails_at_the_unseen_model_that_does_not_fail_at_8192(big, name):
    fails, _rec, _res = sweep.run(tasks.TASKS[name], sweep.UNSEEN, big)
    at_8192 = set()
    for k, v in sweep.load_baseline().get(name, {}).items():
        if k.startswith("8192/"):
            at_8192 |= set(v)
    assert set(fails) <= at_8192, (name, fails)


# ── 2. The search ──────────────────────────────────────────────────────

#: X.2's first row (12 Dec, today's search before any mend): nDCG at 10.
FIRST_ROW = {"chat": 0.562, "lookup": 0.197, "rephrase": 0.000, "world_word": 0.000,
             "beat": 0.611, "strengthen": 0.000, "library": 0.083, "overall": 0.306}


@pytest.fixture(scope="module")
def measured(tmp_path_factory):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from tests.fits.env import isolated
    from tests.retrieval import runners
    folder = tmp_path_factory.mktemp("x14_score")
    with isolated(folder / "settings"):
        yield runners.measure(folder / "bench")
    del app


def test_the_score_against_x2s_first_row_task_by_task(measured):
    got = measured.as_dict()
    base = json.loads((ROOT / "docs" / "publishing" / "retrieval_baseline.json")
                      .read_text(encoding="utf-8"))
    for task, first in FIRST_ROW.items():
        assert got[task]["ndcg@10"] >= first, task
    assert got["overall"]["ndcg@10"] >= base["overall"]["ndcg@10"] - 1e-9   # 0.802
    assert got["overall"]["never"] == 0.0


#: Outside ``src/ai/retrieval/``, ``enhanced_rag.py`` and ``rag_system.py``,
#: a search made another way is allowed only behind ``retrieval.OLD_WAY``
#: or here, each with why (X.14).
ALLOWED = {
    "src/ai/agent_suite.py": "never built in the app (X.1, X.11)",
    "src/ui/main_window.py:_init_rag_system": "builds the window's index, which "
                                              "retrieval.index.adopt makes the project's one",
    "src/ui/manuscript_editor.py:_setup_context_lookup": "the older RAGSystem's quick "
                                                         "lookups for the planner's tools, not "
                                                         "a search (X.4)",
}
SEARCH_CALLS = ("EnhancedRAGSystem", "RAGSystem", "get_context_for_ai")


def _mentions_old_way(node: ast.AST) -> bool:
    return any(isinstance(n, (ast.Name, ast.Attribute)) and
               (getattr(n, "id", "") == "OLD_WAY" or getattr(n, "attr", "") == "OLD_WAY")
               for n in ast.walk(node))


def _returns(body) -> bool:
    return bool(body) and isinstance(body[-1], ast.Return)


def _behind_old_way(chain) -> bool:
    """True when the call (last of ``chain``, its ancestors before it) runs
    only on the old way: inside an ``if`` that tests OLD_WAY, or after an
    ``if not OLD_WAY: … return`` earlier in an enclosing block."""
    for i, node in enumerate(chain[:-1]):
        if isinstance(node, ast.If) and _mentions_old_way(node.test):
            return True
        child = chain[i + 1]
        for field in ("body", "orelse", "finalbody"):
            block = getattr(node, field, None)
            if isinstance(block, list) and child in block:
                for before in block[:block.index(child)]:
                    if isinstance(before, ast.If) and _mentions_old_way(before.test) \
                            and _returns(before.body):
                        return True
    return False


def _searches_another_way():
    out = []
    skip = ("src/ai/retrieval/", "src/ai/enhanced_rag.py", "src/ai/rag_system.py")
    for path in sorted((ROOT / "src").rglob("*.py")):
        rel = str(path.relative_to(ROOT))
        if rel.startswith(skip):
            continue
        text = path.read_text(encoding="utf-8")
        if not any(f"{c}(" in text for c in SEARCH_CALLS):
            continue
        tree = ast.parse(text)

        def visit(node, chain, func):
            chain = chain + [node]
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                func = node.name
            if isinstance(node, ast.Call):
                f = node.func
                name = getattr(f, "id", None) or getattr(f, "attr", None)
                if name in SEARCH_CALLS and not _behind_old_way(chain):
                    out.append((rel, func, node.lineno))
            for child in ast.iter_child_nodes(node):
                visit(child, chain, func)
        visit(tree, [], "")
    return out


def test_every_search_goes_through_the_one_way_in():
    found = _searches_another_way()
    bad = [(rel, func, line) for rel, func, line in found
           if rel not in ALLOWED and f"{rel}:{func}" not in ALLOWED]
    assert not bad, bad
    used = {rel for rel, _f, _l in found} | {f"{rel}:{func}" for rel, func, _l in found}
    assert set(ALLOWED) <= used, sorted(set(ALLOWED) - used)   # the list only shrinks


# ── 3. The old way: off, for comparison only ───────────────────────────

def test_the_old_ways_stay_off_and_say_they_are_for_comparison_only():
    from src.ai import retrieval
    from src.ai.retrieval import rank, tune
    assert retrieval.OLD_WAY is False and rank.ON is True and tune.BYPASS is False
    for mod in ("__init__", "rank", "tune"):
        text = (ROOT / "src" / "ai" / "retrieval" / f"{mod}.py").read_text(encoding="utf-8")
        assert "comparison only" in text, mod


def test_the_old_way_gives_x2s_figures_and_the_app_reads_it(tmp_path, monkeypatch):
    from src.ai import retrieval
    from tests.fits.env import isolated
    from tests.retrieval import runners
    monkeypatch.setattr(retrieval, "OLD_WAY", True)
    with isolated(tmp_path / "settings"):
        got = runners.measure(tmp_path / "bench").as_dict()
    assert round(got["overall"]["ndcg@10"], 3) == 0.539


# ── 4. The prompts ─────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def material(big):
    from tests.fits import standard
    return standard.material(big)


def _stored():
    return json.loads(STANDARD.read_text(encoding="utf-8"))


def test_the_stored_standard_names_every_task():
    assert set(_stored()) == set(tasks.TASKS)


@pytest.mark.parametrize("name", sorted(tasks.TASKS))
def test_the_standard_for_prompts_is_no_worse_than_recorded(big, material, name):
    from tests.fits import standard
    st = standard.measure(tasks.TASKS[name], big, material)
    was = _stored()[name]
    assert st.rules != "twice", name                       # never attached twice
    worse = []
    if was["bank"] and not st.bank:
        worse.append("no longer in the bank")
    if was["rules"] == "once" and st.rules != "once":
        worse.append(f"house rules {st.rules}")
    if set(st.kind_words) - set(was["kind_words"]):
        worse.append(f"a Novel's words to a Podcast: {st.kind_words} ({st.kind_line})")
    if was["ends"] == "instructions" and st.ends != "instructions":
        worse.append("ends with the project's text")
    assert not worse, (name, worse)
    better = (st.bank and not was["bank"]) or (st.rules == "once" != was["rules"]) or \
        (set(was["kind_words"]) - set(st.kind_words)) or \
        (st.ends == "instructions" != was["ends"])
    assert not better, (f"{name} meets more of the standard now: write "
                        f"tests/data/x14_standard.json again (scripts/task_table.py "
                        f"--write-standard)")


# ── 5. Feedback: nothing changes until the writer marks something ──────

@pytest.fixture(scope="module")
def bench(tmp_path_factory):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from tests.fits.env import isolated
    from tests.retrieval import runners
    folder = tmp_path_factory.mktemp("x14_bench")
    with isolated(folder / "settings"):
        yield runners.Bench(folder / "bench")
    del app


def _sent_by_each_area(b) -> dict:
    """One task of each area, as sent: the chat's prompt (chat), a beat's
    found context (drafting), a critique report's (critique)."""
    from src.ai import retrieval
    from src.ui.main_window import ChatWorker
    from tests.fits import chat_stand
    from tests.retrieval.runners import BEAT_KINDS, CHAT_CHAPTER
    msg = "What did Isolde and the Oar Guild agree at the river ford?"
    ctx = chat_stand.context(b.big, b.big.chapter(CHAT_CHAPTER), "general", msg)
    chat = ChatWorker(msg, ctx, "general")._build_context_prompt()
    rag = b._shared()
    ch = b.big.chapter(9)
    beat = retrieval.provider(b.big.project, "beat", rag=rag,
                              have=retrieval.Have.of(chapter_ids=[ch.id]), upto=ch.id)(
        "Isolde rows to the ford with the Oar Guild's ledger", list(BEAT_KINDS), hops=1)
    critique = retrieval.provider(b.big.project, "critique", rag=rag, chapter_from_query=True)(
        " ".join(ch.content.split()[:800]), ["character", "chapter_content", "place"], hops=1)
    return {"chat": chat, "beat": beat, "critique": critique}


def test_a_fresh_project_sends_what_it_sends_with_the_tuning_out_of_the_path(bench):
    from src.ai.retrieval import marks, tune
    assert marks.path(bench.big.project) is None or not marks.path(bench.big.project).exists()
    tune.BYPASS = True
    try:
        without = _sent_by_each_area(bench)
    finally:
        tune.BYPASS = False
    assert all(without.values()), without
    assert _sent_by_each_area(bench) == without                # the tick off
    marks.set_on(True)                                         # on, As built
    try:
        assert tune.state() == tune.AS_BUILT
        assert _sent_by_each_area(bench) == without
    finally:
        marks.set_on(False)
    assert marks.path(bench.big.project) is None or not marks.path(bench.big.project).exists()


# ── 6. Privacy ─────────────────────────────────────────────────────────

SECRET = "Buried the zinc bellwether under Quarry Nine"
NOTE = "PLANTED NOTE: meets the quinceflower informant on Tuesdays"
CONTACT = "ring Ysolde Pemberthy on 0161 555 0177"
READER = "Thaddeus Wrenfold"
PLANTED = {"secret": SECRET, "note": NOTE, "contact": CONTACT, "reader": READER}


@pytest.fixture(scope="module")
def planted():
    """X.1's project as a true story, with a person's private note and
    secret, a source's contact and a reader's name planted in it."""
    from src.data import reader_notes, sources_store
    from src.models import project_kind as pk
    from tests.fits import big_project, env
    tmp = Path(tempfile.mkdtemp(prefix="x14_private_"))
    with env.isolated(tmp):
        b = big_project.build(tmp / "big")
        p = b.project
        p.characters[3].secret = SECRET
        p.characters[3].notes += "\nPrivate: " + NOTE
        sources_store.add(p, "Harbour clerk", "person", reach=CONTACT, on_record=False)
        reader_notes.save(p, {"format_version": 1, "imports": [], "manuscripts": {"main": {
            "notes": [{"id": "r1", "fp": "x", "import": "", "reader": READER,
                       "kind": "comment", "text": "Too slow here.", "quote": "", "offset": 0,
                       "place": "", "page": "", "when": "", "dismissed": False}]}}})
        pk.set_true_story(p, True)
        p.save_project(b.path)
        tasks.prepare(b)
        yield b


def _leaks(text: str) -> list:
    low = (text or "").lower()
    return sorted(k for k, v in PLANTED.items() if v.lower() in low)


def test_the_planted_values_are_the_projects_private_ones(planted):
    from src.ai import privacy
    from src.models import project_kind as pk
    terms = " ".join(privacy.terms(planted.project))
    assert pk.true_story(planted.project)
    assert all(v in terms for v in PLANTED.values())


@pytest.mark.parametrize("name", sorted(tasks.TASKS))
def test_nothing_private_in_any_request_or_printed_line(planted, name, capsys):
    from src.models import project_kind as pk
    pk.set_current(planted.project)               # the app always has its project open
    for case in ((1_000_000, 8192, "large"), (1_000_000, 8192, "small")):
        _f, rec, res = sweep.run(tasks.TASKS[name], case, planted)
        for s in rec.asked:
            assert not _leaks(s.text()), (name, case, _leaks(s.text()))
    out = capsys.readouterr()
    assert not _leaks(out.out + out.err), (name, _leaks(out.out + out.err))


def test_nothing_private_in_the_searchs_log_or_an_embedding_call(planted, tmp_path):
    from src.ai import retrieval
    from src.ai.retrieval import index, marks, meaning
    from src.models import project_kind as pk
    from tests.test_retrieval_meaning import Fake
    pk.set_current(planted.project)
    fake = Fake()
    meaning.use(fake)
    meaning.SYNC = True
    marks.set_on(True)
    try:
        p = planted.project
        rag = index.for_project(p)
        for task, msg in (("chat", f"What did {READER} say about the bellwether at Quarry "
                                   f"Nine, and who is Ysolde Pemberthy?"),
                          ("lookup", "quinceflower informant zinc bellwether"),
                          ("beat", "Odile meets the informant at the quay")):
            q = retrieval.build(task, message=msg, project=p, rag=rag)
            f = retrieval.find(p, task, q, rag=rag)
            assert not _leaks(f.text()), (task, _leaks(f.text()))
            marks.new_reply(p, f, tier="large", response=f.text())
        logged = marks.log_path().read_text(encoding="utf-8")
        assert logged.strip()                                  # the log was written
        assert not _leaks(logged)
        assert fake.seen                                       # the embedder was asked
        assert not _leaks("\n".join(fake.seen))
    finally:
        marks.set_on(False)
        meaning.use(None)
        meaning.SYNC = False
        index.forget(planted.project)


def test_a_true_storys_notes_are_not_in_the_character_check(planted):
    from src.ai import analysis_prompts
    from src.models import project_kind as pk
    text = analysis_prompts.character_context(planted.project)
    assert "Notes:" not in text and NOTE not in text
    was = pk.true_story(planted.project)
    pk.set_true_story(planted.project, False)                  # a Novel: as before
    try:
        assert "Notes:" in analysis_prompts.character_context(planted.project)
    finally:
        pk.set_true_story(planted.project, was)

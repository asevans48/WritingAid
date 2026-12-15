"""X.1: every task's request at every size of model.

Each task's builder (``tests/fits/tasks.py``) drives the task's own code to
the request it sends, on the invented big project, with a recording
model that has a set context, longest reply and tier. The sweep
(``tests/fits/sweep.py``) checks each request: it and its reply fit in
the context less a tenth; the task's instructions are whole; the reply is
what the task needs or the result says it is not; the words asked about
were all read or the result says so; nothing is refused from 8,192 up.

What fails today is in ``docs/publishing/fits_baseline.json``. A failure
not there fails this test; so does an entry there that now passes
("remove this entry"). The baseline only shrinks after X.1.

One test per task and context, so the four workers share the long tasks.
"""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

import pytest

from tests.fits import sweep, tasks
from tests.fits.recorder import Recorder

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def big():
    from tests.fits import big_project, env
    tmp = Path(tempfile.mkdtemp(prefix="fits_"))
    with env.isolated(tmp):
        b = big_project.build(tmp / "big")
        tasks.prepare(b)
        yield b


def _ids():
    return [(n, c) for n in sorted(tasks.TASKS) for c in sweep.CONTEXTS]


@pytest.mark.parametrize("name,context", _ids(), ids=[f"{n}@{c}" for n, c in _ids()])
def test_task_fits(big, name, context):
    task = tasks.TASKS[name]
    which = [case for case in sweep.cases() if case[0] == context]
    got = sweep.sweep_task(task, big, which)
    keys = {sweep.key(case) for case in which}
    base = {name: {k: v for k, v in sweep.load_baseline().get(name, {}).items() if k in keys}}
    problems = sweep.compare(name, got, base)
    assert not problems, "\n".join(problems)


# ── Nothing escapes ──────────────────────────────────────────────────

def _callers():
    out = set()
    for p in sorted((ROOT / "src").rglob("*.py")):
        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            continue
        if "generate_text(" in text:
            out.add(str(p.relative_to(ROOT)))
    return out


def test_every_request_has_a_builder():
    covered = {f for t in tasks.TASKS.values() for f in t.files}
    callers = _callers()
    missing = sorted(callers - covered - set(tasks.EXCLUDED))
    assert not missing, ("these files send a request no builder drives; add a builder in "
                         "tests/fits/tasks.py or, with a reason, to EXCLUDED: "
                         + ", ".join(missing))
    stale = sorted(set(tasks.EXCLUDED) - callers)
    assert not stale, "EXCLUDED names files that no longer send a request: " + ", ".join(stale)
    assert all(len(why) > 20 for why in tasks.EXCLUDED.values())
    assert len(tasks.EXCLUDED) <= 20, "the exclusion list is meant to stay short"


def test_every_task_names_its_setting_and_files():
    for t in tasks.TASKS.values():
        assert t.files and t.setting, t.name
        for f in t.files:
            assert (ROOT / f).exists(), f"{t.name}: {f}"


# ── The parts of the sweep ───────────────────────────────────────────

def test_the_big_project_builds_the_same_twice(tmp_path):
    from tests.fits import big_project, env
    with env.isolated(tmp_path):
        one = big_project.build(tmp_path / "one", save=False)
        two = big_project.build(tmp_path / "two", save=False)
        for a, b in zip(one.novel, two.novel):
            assert (a.title, a.content) == (b.title, b.content)
        assert one.chat == two.chat and one.report == two.report
        assert [c.name for c in one.project.characters] == \
               [c.name for c in two.project.characters]
        assert len(one.long.content.split()) >= big_project.LONG_WORDS * 0.95
        assert len(one.novel) == 30


def test_the_recorder_records_what_the_guard_let_through(tmp_path):
    from tests.fits import env
    with env.isolated(tmp_path):
        rec = Recorder(4096, 512, "small")
        history = [{"role": "user" if i % 2 == 0 else "assistant",
                    "content": "The tide turned at the quay again. " * 60} for i in range(40)]
        rec.generate_text("What next?", "Be brief.", max_tokens=3000,
                          conversation_history=history)
        assert len(rec.sent) == 1
        s = rec.sent[0]
        assert s.asked_tokens == 3000
        assert s.max_tokens <= 512                 # the model's longest reply, then the guard
        assert len(s.history) < len(history)       # the guard shortened the turns
        assert "What next?" in s.text()


def test_the_recorder_records_a_refusal(tmp_path):
    from tests.fits import env
    with env.isolated(tmp_path):
        rec = Recorder(4096, 512, "small")
        got = rec.generate_text("word " * 20000, "Be brief.", max_tokens=400)
        assert got.startswith("Error generating text:")
        assert rec.refused and not rec.sent
        assert "Task Routing" in rec.refused[0].refused


def test_a_builder_that_sends_nothing_fails_loudly(big):
    quiet = tasks.Task("quiet", "chat", ("src/ai/llm_client.py",), lambda llm, b: "",
                       setting="none")
    with pytest.raises(AssertionError, match="sent nothing"):
        sweep.run(quiet, (sweep.CONTEXTS[-1], sweep.OUTPUTS[-1], "large"), big)
    fails, _rec, _res = sweep.run(quiet, (8192, 2048, "small"), big)
    assert fails == ["nothing sent"]


def test_the_baseline_comparison_fails_both_ways():
    base = {"t": {"8192/2048/small": ["refused"]}}
    assert sweep.compare("t", {"8192/2048/small": ["refused"]}, base) == []
    new = sweep.compare("t", {"8192/2048/small": ["refused", "does not fit"]}, base)
    assert new and "new failure" in new[0]
    gone = sweep.compare("t", {"8192/2048/small": []}, base)
    assert gone and "remove this entry" in gone[0]


def test_the_checks_name_each_failure(big):
    """A request too long, instructions cut and a short reply are each named."""
    task = tasks.Task("probe", "chat", ("src/ai/llm_client.py",),
                      lambda llm, b: llm.generate_text("ASK " + "word " * 2000, "SYS",
                                                       max_tokens=100),
                      marks=("SYS", "A MARK NOT SENT"), need=500, setting="none")
    fails, _rec, _res = sweep.run(task, (1_000_000, 8192, "large"), big)
    assert fails == ["instructions cut", "reply below need"]


def test_the_baseline_names_known_tasks_and_cases():
    base = sweep.load_baseline()
    keys = {sweep.key(c) for c in sweep.cases()}
    words = {"does not fit", "instructions cut", "reply below need",
             "words not all read, not said", "refused", "nothing sent"}
    for name, cases in base.items():
        assert name in tasks.TASKS, f"fits_baseline.json names an unknown task: {name}"
        for k, fails in cases.items():
            assert k in keys and fails and set(fails) <= words, (name, k, fails)


def test_the_table_lists_every_task():
    table = (ROOT / "docs" / "publishing" / "task_table.md").read_text(encoding="utf-8")
    rows = {m.group(1) for m in re.finditer(r"^\| ([^|]+?) \|", table, re.M)}
    missing = sorted(set(tasks.TASKS) - rows)
    assert not missing, "task_table.md is out of date (scripts/task_table.py): " + \
        ", ".join(missing)


def test_the_sweep_puts_back_what_it_patched(tmp_path):
    """A static method patched for a run is a static method again after it
    (round 176: the readiness scanner's was left a plain method, and other
    tests on that worker failed)."""
    import inspect
    from src.ai import readiness as rd
    from tests.fits import env
    before = inspect.getattr_static(rd.Scanner, "_languagetool_ready")
    with env.isolated(tmp_path):
        pass
    assert inspect.getattr_static(rd.Scanner, "_languagetool_ready") is before
    assert isinstance(before, staticmethod)

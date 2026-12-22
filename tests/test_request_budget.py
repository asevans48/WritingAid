"""X.3: one budget for every request, the reply first.

``request_budget`` (the reply decided first, the prompt given what is left),
``Part.keep`` in ``context_budget``, the one counter in ``model_room``, the
careful figure for a context not known, ``[scene 1]`` in ``fit_numbered``,
``context_plan.ceiling``, and the three tasks moved onto it: the critique
reports' reply (B1), the drafting brief (B3) and world check (B2). The
Task Routing line (``task_room_line``) is built on a small form, never a
whole Settings window. Invented text only; no model is run.
"""

from __future__ import annotations

import glob
import hashlib
import json
import math
import os
import re
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import context_budget as cb
from src.ai import request_budget as rb

ROOT = Path(__file__).resolve().parents[1]
BEFORE = json.loads((ROOT / "tests" / "data" / "x3_requests_before.json").read_text())


def _h(s):
    return hashlib.sha256((s or "").encode()).hexdigest()


class Fake:
    """A model with a set context and longest reply (as the sweep's)."""
    provider = None

    def __init__(self, context=0, output=0):
        if context:
            self.context_tokens = context
        self.output_tokens = output
        self.model = "fake"


# ── need: words into tokens ──────────────────────────────────────────

PROSE = ("Mara walked along the harbour wall as the light went, thinking of the ledger and "
         "of the names in it. ") * 40
STORY = ("The boats knocked at their ropes. \"You'll want your coat,\" he said. She shook her "
         "head and went on down the steps, counting them under her breath; at the bottom the "
         "water was black and very still. ") * 25
REPORT = ("1. RHYTHM SNAPSHOT — The chapter moves at a steady cruise.\n"
          "• Passage: \"The tide came in early\"\n"
          "• How to strengthen: cut the second clause.\n"
          "**[MAJOR]** The middle drags.\n") * 20


def _tokenizers():
    import pwd                                   # the real home: the suite's HOME is scratch
    hub = Path(pwd.getpwuid(os.getuid()).pw_dir) / ".cache" / "huggingface" / "hub"
    found = []
    for pattern in ("models--google--gemma-4-E4B-it", "models--mlx-community--Cydonia-24B*",
                    "models--Qwen--Qwen2.5-7B-Instruct"):
        found += glob.glob(str(hub / pattern / "snapshots" / "*" / "tokenizer.json"))[:1]
    return found


class _Tok:
    def __init__(self, t):
        self.t = t

    def encode(self, text):
        return self.t.encode(text, add_special_tokens=False).ids


@pytest.mark.skipif(not _tokenizers(), reason="no tokenizer files cached here")
def test_need_is_never_under_the_true_count_and_within_half_again():
    """Read from cached tokenizer files (never a model loaded)."""
    from tokenizers import Tokenizer
    for path in _tokenizers():
        llm = NS(_hf_tokenizer=_Tok(Tokenizer.from_file(path)))
        for name, text, fmt in (("prose", PROSE, 0), ("story", STORY, 0),
                                ("report", REPORT, rb.report_format(len(REPORT.split())))):
            true = len(llm._hf_tokenizer.encode(text))
            got = rb.need(llm, rb.Reply(words=len(text.split()), format=fmt))
            assert true <= got <= 1.5 * true, (path, name, true, got)


def test_need_adds_a_tenth_and_counts_items_and_tokens():
    assert rb.need(None, rb.Reply(tokens=1000)) == 1100
    assert rb.need(None, rb.Reply(per_item=100, items=4, format=60)) == math.ceil(460 * 1.1)
    per = rb.tokens_per_word(None)
    assert 1.3 <= per <= 2.2                     # the careful estimate errs high
    assert rb.need(None, rb.Reply(words=100)) == math.ceil(100 * per * 1.1)


# ── plan ─────────────────────────────────────────────────────────────

def test_a_need_over_the_longest_reply_is_not_enough_and_takes_rounds():
    b = rb.plan(Fake(32768, 512), "t", rb.Reply(tokens=2000))
    assert b.need == 2200 and b.reply_tokens == 512 and not b.enough
    assert b.rounds == math.ceil(2200 / 512) == 5
    assert b.room == cb.room(Fake(32768, 512), 512) and b.known
    ok = rb.plan(Fake(32768, 8192), "t", rb.Reply(tokens=2000))
    assert ok.enough and ok.rounds == 1 and ok.reply_tokens == 2200


def test_the_reply_is_held_to_half_the_context_and_the_room_is_never_negative():
    for need in (10, 500, 3000, 20000, 200000):
        b = rb.plan(Fake(4096), "t", rb.Reply(tokens=need))
        assert b.room >= 0 and b.reply_tokens <= 2048
    big = rb.plan(Fake(4096), "t", rb.Reply(tokens=20000))
    assert not big.enough and big.rounds == math.ceil(22000 / 2048)


def test_a_context_not_known_is_sized_by_the_careful_figure():
    b = rb.plan(NS(model="x"), "t", rb.Reply(tokens=100))
    assert not b.known and b.context in cb.CAREFUL.values() and b.room > 0


def test_the_budget_fits_parts_to_its_room():
    b = rb.plan(Fake(4096), "t", rb.Reply(tokens=1000))
    parts = [cb.Part("rules", "Answer in one line.", cb.NEVER),
             cb.Part("passage", "Mara walked to the pier. " * 800, cb.WORDS, "the passage")]
    got = b.fit(parts)
    assert got.changed and got.fits and got.room == b.room
    assert got.text.startswith("Answer in one line.")


# ── Part.keep ────────────────────────────────────────────────────────

LONG = " ".join(f"Sentence {i} of the chapter before goes on here." for i in range(400)) + \
    " The very last line, where it ends."


def test_keep_end_keeps_the_last_sentences():
    parts = [cb.Part("rules", "Write the next scene.", cb.NEVER),
             cb.Part("before", "=== HOW IT ENDS ===\n" + LONG, cb.WIDER, "the chapter before",
                     head="=== HOW IT ENDS ===\n", keep="end")]
    got = cb.fit(parts, 300)
    before = got.get("before")
    assert got.fits and before.startswith("=== HOW IT ENDS ===\n[… ")
    assert before.endswith("The very last line, where it ends.")
    assert "Sentence 0 " not in before and "its end kept" in got.sent_line()


def test_keep_start_and_the_words_asked_about():
    parts = [cb.Part("rules", "Say what happens.", cb.NEVER),
             cb.Part("passage", LONG, cb.WORDS, "the passage", keep="start")]
    got = cb.fit(parts, 300)
    assert got.get("passage").startswith("Sentence 0 of the chapter before")
    assert got.read.startswith("read the first") and "left out here" in got.get("passage")
    parts[1].keep = "end"
    got = cb.fit(parts, 300)
    assert got.get("passage").rstrip().endswith("where it ends.")
    assert got.read.startswith("read the last")


def test_the_default_keep_is_todays_behaviour():
    """No ``keep``: the words asked about keep both ends; a wider part is
    left out whole, as before X.3."""
    parts = [cb.Part("rules", "Say what happens.", cb.NEVER),
             cb.Part("passage", LONG, cb.WORDS, "the passage"),
             cb.Part("before", "Earlier text. " * 600, cb.WIDER, "the chapter before")]
    got = cb.fit(parts, 600)
    assert got.get("before") == "" and "the chapter before (left out)" in got.left_out
    assert got.read.startswith("read the first") and " and last " in got.read


def test_a_request_that_fits_is_byte_for_byte_the_same():
    parts = [cb.Part("rules", "Say what happens.", cb.NEVER),
             cb.Part("before", "=== X ===\n" + LONG, cb.WIDER, head="=== X ===\n", keep="end"),
             cb.Part("passage", "A short passage.", cb.WORDS, keep="start")]
    got = cb.fit(parts, 100000)
    assert not got.changed and got.text == "\n\n".join(p.text for p in parts)


# ── One counter, the careful figure, [scene 1], the ceiling ──────────

def test_model_room_counts_with_context_budget_and_is_never_less_careful():
    from src.ai import model_room
    for text in (PROSE, STORY, REPORT, "x" * 999, ""):
        assert model_room.tokens(text) >= len(text) // 4 + 1
        assert model_room.tokens(text) >= cb.count(None, text)
    llm = NS(_mlx_tokenizer=NS(encode=lambda t: t.split()))
    assert model_room.tokens("one two three", llm) == 4          # its own count, plus one


def test_fit_numbered_reads_scene_lines_and_keeps_their_numbers():
    scenes = "\n".join(f"[scene {i}] " + "Mara rowed and the tide turned. " * 30
                       for i in range(1, 41))
    user = "Who knows what in each scene?\n\n" + scenes + "\n\nANSWER: one line a scene."
    got, said = cb.fit_numbered(Fake(4096), "You read for knowledge.", user, 500)
    assert said.startswith("read the first") and "[scene 1] " in got and "[scene 40] " in got
    assert "paragraphs left out here" in got and got.endswith("ANSWER: one line a scene.")


def test_a_context_not_known_uses_the_careful_figure_to_shrink():
    para = "\n".join(f"[{i}] " + "The lantern swung. " * 40 for i in range(1, 400))
    user = "Read these.\n" + para
    unknown = NS(model="never-met")
    assert not cb.context_of(unknown)[2]
    got, said = cb.fit_numbered(unknown, "", user, 500)
    assert said and len(got) < len(user)                         # before X.3: unchanged
    prompt, size = cb.shrink_size(unknown, lambda n: "x " * n, None, 100000, 500, least=100)
    assert size < 100000 and cb.count(unknown, prompt) <= cb.room(unknown, 500)
    small = "Read these.\n[1] One line."
    assert cb.fit_numbered(unknown, "", small, 500) == (small, "")


def test_the_ceiling_follows_the_window_not_the_tier():
    from src.ai import context_plan
    assert context_plan.ceiling(Fake(1_000_000), 6000) == 6000
    small = context_plan.ceiling(Fake(8192), 6000)
    assert small == int(cb.room(Fake(8192), 0) * 0.5) < 6000
    assert context_plan.ceiling(Fake(4096), 6000, reply_tokens=4000) == 0


# ── The Task Routing line ────────────────────────────────────────────

def test_too_small_names_the_task_and_task_routing():
    words = rb.too_small("model_for_critique", cb.Known(4096))
    assert "critique reports" in words and "Settings ▸ Task Routing" in words
    assert rb.too_small("model_for_critique", cb.Known(32768)) == ""
    assert rb.too_small("model_for_critique", NS(model="unknown")) == ""   # never on a guess
    assert rb.too_small("model_for_critique", None) == ""
    assert rb.too_small("not_a_row", cb.Known(1024)) == ""
    short_reply = Fake(32768, 300)
    assert "longest reply is 300" in rb.too_small("model_for_critique", short_reply)


def test_every_task_routing_row_has_a_least_figure():
    from src.config.creativeos_config import TASK_MODEL_KEYS
    assert set(rb.LEAST) == set(TASK_MODEL_KEYS)
    for key, row in rb.LEAST.items():
        assert row.tokens == row.instructions + row.words + row.reply > 0
        for word in ("chapter", "novel", "manuscript", "novella"):
            assert word not in row.task.lower(), (key, row.task)


def test_the_moved_tasks_least_replies_are_what_they_now_ask_for():
    from src.ai import report_room, world_check
    assert rb.LEAST["model_for_critique"].reply == rb.need(None, report_room.reply_for(
        "Keep it under 700 words."))
    assert rb.LEAST["model_for_worldbuilding"].reply == world_check.reply_tokens(Fake(1_000_000))


# ── On the sweep's invented project ──────────────────────────────────

@pytest.fixture(scope="module")
def big():
    from tests.fits import big_project, env, tasks
    tmp = Path(tempfile.mkdtemp(prefix="x3_"))
    with env.isolated(tmp):
        b = big_project.build(tmp / "big")
        tasks.prepare(b)
        yield b


def _instruction_tokens(sent, project_text):
    lines = [" ".join(x.split()) for x in sent.text().splitlines()]
    return cb.estimate("\n".join(x for x in lines if len(x) >= 3 and x not in project_text))


def test_each_least_row_matches_what_its_task_really_sends(big):
    from tests.fits import run_all, sweep, tasks
    text = run_all.project_text(big)
    for key, row in rb.LEAST.items():
        _f, rec, _r = sweep.run(tasks.TASKS[row.sweep], (1_000_000, 8192, "small"), big)
        sent = max(rec.sent, key=lambda s: s.max_tokens)
        got = _instruction_tokens(sent, text)
        if row.fixed:
            assert 0.85 * got <= row.instructions <= 1.15 * got, (key, row.instructions, got)
        else:
            assert row.instructions <= got, (key, row.instructions, got)


def test_model_room_fit_is_never_less_careful_on_the_sweeps_requests(big):
    from src.ai import model_room
    from tests.fits import sweep, tasks
    seen = 0
    for name in ("critique: pacing", "draft: beat", "passage critique", "chapter digest",
                 "plot tab: discuss", "relationships"):
        _f, rec, _r = sweep.run(tasks.TASKS[name], (32768, 8192, "mid"), big)
        for s in rec.sent:
            llm = Fake(32768)
            old = max(256, min(4000, 32768 - (len(s.prompt) // 4 + 1)
                               - (len(s.system or "") // 4 + 1) - 3276))
            assert model_room.fit(llm, s.prompt, s.system, want=4000) <= old, name
            seen += 1
    assert seen >= 6


def test_the_critique_report_asks_for_the_reply_its_words_need(big, monkeypatch):
    """B1: a roomy model is sent the same request as before X.3, but asked
    for the reply 700 words need, not 900. (X.10: the prompt now holds the
    whole chapter, so only its instructions are compared. X.13: with the
    anchor rule said once switched off; tests/test_x13_prompts.py.)"""
    from tests.fits import sweep, tasks
    from src.ai import prompt_mends
    monkeypatch.setattr(prompt_mends, "OFF", prompt_mends.OFF | {"anchor_once"}
                        | set(prompt_mends.STANDARD))          # S.10: the house rules
    for name in ("critique: pacing", "critique: plot", "critique: grammar"):
        for case in [(1_000_000, 8192, "large"), (131072, 8192, "large"),
                     (32768, 8192, "mid")]:
            _f, rec, _r = sweep.run(tasks.TASKS[name], case, big)
            was = BEFORE[f"{name}|{sweep.key(case)}"]
            assert [_h(s.system) for s in rec.sent] == [w[1] for w in was]
            assert len(rec.sent) == len(was)
            words = 800 if name in ("critique: plot",) else 700
            assert rec.sent[0].max_tokens == rb.need(rec, rb.Reply(
                words=words, format=rb.report_format(words))) > was[0][2] == 900


def test_a_critique_report_on_a_short_reply_is_carried_on_and_said(big):
    from tests.fits import sweep, tasks
    _f, rec, result = sweep.run(tasks.TASKS["critique: pacing"], (32768, 512, "mid"), big)
    assert len(rec.sent) > 1 and rec.sent[1].prompt.startswith("Continue exactly")
    narrative = result.sections[0].narrative
    assert "Settings ▸ Task Routing" in narrative and "512 tokens" in narrative


def test_report_room_reads_the_words_asked_and_leaves_others_alone():
    from src.ai import report_room
    assert report_room.words_asked("…\nKeep it under 700 words.\n") == 700
    assert report_room.words_asked("Keep under 800 words.") == 800
    assert report_room.words_asked("Answer in one line.") == 0

    class A:
        max_tokens = 333
        compact = False

        def _generate(self, llm, prompt, system, tokens):
            self.asked = tokens
            return "A whole answer."
    a = A()
    assert report_room.narrate(a, Fake(32768, 8192), "Answer in one line.", "") == \
        "A whole answer." and a.asked == 333


def test_world_check_is_asked_for_the_reply_its_verdict_needs(big, monkeypatch):
    from src.ai import prompt_mends, world_check as wc
    from tests.fits import sweep, tasks
    monkeypatch.setattr(prompt_mends, "OFF", prompt_mends.OFF | prompt_mends.BATCH)  # S.23
    for case in [(1_000_000, 8192, "large"), (32768, 8192, "mid")]:
        _f, rec, _r = sweep.run(tasks.TASKS["world check"], case, big)
        was = BEFORE[f"world check|{sweep.key(case)}"]
        assert [[_h(s.prompt), _h(s.system)] for s in rec.sent] == [w[:2] for w in was]
        assert all(s.max_tokens == wc.reply_tokens(rec) > 400 for s in rec.sent)


def test_a_cut_world_check_reply_is_not_read_as_no_conflict():
    from src.ai import world_check as wc
    item = {"kind": "Faction", "name": "Ash Wardens", "element_type": "faction",
            "record": "Faction: Ash Wardens", "passages": "The Ash Wardens came."}
    cut = '{"verdict": "conflict", "reason": "The record says they keep lant'
    assert not wc.readable(cut) and wc.read_reply(item, cut) is None
    assert wc.readable('{"verdict": "consistent", "reason": "fine"}')

    class M:
        def __init__(self, reply):
            self.reply = reply

        def generate_text(self, prompt, system, max_tokens=0, temperature=0.0):
            return self.reply
    assert wc.ask(M(cut), item) == (None, False)
    assert wc.ask(M('{"verdict": "consistent", "reason": "ok"}'), item) == (None, True)
    with pytest.raises(RuntimeError):
        wc.ask(M("Error generating text: the server is off"), item)


def test_the_world_check_chat_says_when_answers_could_not_be_read(tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from tests.test_world_check import _project, _window
    from src.ui import world_check_chat as wcc

    class Cut:
        calls = 0

        def generate_text(self, prompt, system, max_tokens=0, temperature=0.0):
            Cut.calls += 1
            return '{"verdict": "conflict", "reason": "cut off mid'
    w = _window(app, _project(tmp_path), monkeypatch, Cut())
    monkeypatch.setattr("src.ai.task_model.short", lambda llm: "Stand-in")
    wcc.run_chat(w, {"kind": "world_check", "scope": "manuscript"}, "check it")
    end = time.time() + 15
    while w._world_check.get("job") is not None and time.time() < end:
        app.processEvents()
        time.sleep(0.02)
    last = w.turns[-1]
    assert Cut.calls >= 1 and "could not be read" in last and "not taken as agreeing" in last
    w.close()


# ── The drafting brief (B3) ──────────────────────────────────────────

def _old_as_prompt(brief, room_chars=24000, only=None):
    """``Brief.as_prompt`` as it was before X.3 (each part cut from its
    start), to compare with."""
    from src.ai.draft_brief import ORDER, TITLES
    names = [n for n in ORDER if brief.parts.get(n) and (only is None or n in only)]
    out = []
    left = max(1000, int(room_chars))
    if "genre" in names and sum(len(brief.parts[n]) + len(TITLES[n]) + 10
                                for n in names) > left:
        names.remove("genre")
    for i, name in enumerate(names):
        share = left // max(1, len(names) - i)
        text = brief.parts[name]
        if len(text) > share:
            text = text[:max(0, share - 1)].rsplit(" ", 1)[0] + "…"
        out.append(f"=== {TITLES[name]} ===\n{text}")
        left -= len(text)
    return "\n\n".join(out)


def _sections(text):
    return dict(re.findall(r"=== (.+?) ===\n(.*?)(?=\n\n=== |\Z)", text, re.S))


def test_a_brief_that_fits_reads_exactly_as_before(big):
    from src.ai.draft_brief import brief_for
    from tests.fits import tasks
    ch = big.chapter(tasks.DRAFTED)
    b = brief_for(big.project, ch, large=False)
    for room in (40000, 24000):
        assert _h(b.as_prompt(room)) == BEFORE[f"brief|False|{room}"]
        assert b.as_prompt(room) == _old_as_prompt(b, room)


def test_the_chapter_before_keeps_how_it_ends_and_nothing_else_changes(big):
    from src.ai.draft_brief import brief_for
    from tests.fits import tasks
    ch = big.chapter(tasks.DRAFTED)
    b = brief_for(big.project, ch, large=True)
    whole = b.parts["before"]
    last_words = " ".join(whole.split()[-12:])
    for room in (40000, 24000, 9000, 6000, 4000):
        new, old = _sections(b.as_prompt(room)), _sections(_old_as_prompt(b, room))
        assert set(new) == set(old)
        for title in new:
            if title != "HOW THE CHAPTER BEFORE ENDS":
                assert new[title] == old[title], (room, title)
        before = new.get("HOW THE CHAPTER BEFORE ENDS")
        if before is not None and before != whole:
            assert before.startswith("…") and " ".join(before.split()[-12:]) == last_words
            # no longer than the old cut
            assert len(before) <= len(old["HOW THE CHAPTER BEFORE ENDS"])


def test_as_parts_ranks_the_parts_and_keeps_the_most_relevant_facts(big):
    from src.ai.draft_brief import brief_for
    from tests.fits import tasks
    ch = big.chapter(tasks.DRAFTED)
    b = brief_for(big.project, ch, large=True)
    who = b.people[0].name.split()[0]
    b.parts["facts"] = "\n".join(
        [f"- (1) An old fact {i} about the weather." for i in range(30)]
        + [f"- (2) {who} learned the ledger was forged."]
        + [f"- (3) A newer fact {i} about the boats." for i in range(30)])
    parts = {p.name: p for p in b.as_parts()}
    assert parts["plan"].rank == cb.WORDS and parts["before"].keep == "end"
    assert parts["people"].rank == cb.KNOWN and parts["story"].rank == cb.WIDER
    assert parts["facts"].items[0].endswith(f"{who} learned the ledger was forged.")
    assert parts["facts"].items[1] == "- (3) A newer fact 29 about the boats."
    assert all(p.text.startswith(f"=== {t} ===\n") for p, t in
               ((parts["plan"], "THE CHAPTER'S PLAN"), (parts["facts"],
                                                       "WHAT THE EARLIER CHAPTERS ESTABLISHED")))
    short = _sections(b.as_prompt(4000))["WHAT THE EARLIER CHAPTERS ESTABLISHED"]
    assert f"{who} learned the ledger was forged." in short
    lines = short.split("\n")
    assert lines == [x for x in b.parts["facts"].split("\n") if x in lines]   # in their order
    fitted = cb.fit(list(parts.values()), 3000)
    assert fitted.fits and fitted.get("plan") == parts["plan"].text      # the plan last to go


# ── Settings ▸ Task Routing: the line (a small form, never all of Settings)

def test_the_task_routing_line_shows_only_for_a_model_too_small(tmp_path):
    from PyQt6.QtWidgets import QApplication, QComboBox, QFormLayout, QWidget
    app = QApplication.instance() or QApplication([])
    from tests.fits import env
    with env.isolated(tmp_path):
        from src.ai import model_limits
        from src.config.creativeos_config import get_creativeos_config
        from src.ui import task_room_line
        url = "http://127.0.0.1:9/v1"
        cfg = get_creativeos_config()
        every = dict(cfg.settings.get(model_limits.SETTING) or {})
        every[model_limits.server_key(url, "tiny")] = {"context": 4096}
        every[model_limits.server_key(url, "roomy")] = {"context": 32768}
        cfg.settings[model_limits.SETTING] = every               # in memory only
        tiny, roomy = f"server:{url}|tiny", f"server:{url}|roomy"
        page = QWidget()
        form = QFormLayout(page)
        dialog = NS(_per_task_states={})
        for key in ("model_for_critique", "model_for_general"):
            combo = QComboBox()
            combo.addItem("(default)", "")
            combo.addItem("tiny", tiny)
            combo.addItem("roomy", roomy)
            form.addRow(key, combo)
            dialog._per_task_states[key] = {"combo": combo, "saved_spec": "",
                                            "custom_spec": ""}
        lines = task_room_line.add(dialog, form)
        page.resize(700, 400)
        page.show()
        app.processEvents()
        crit = lines["model_for_critique"]
        assert not crit.isVisible() and crit.text() == ""        # (default): nothing
        dialog._per_task_states["model_for_critique"]["combo"].setCurrentIndex(1)
        app.processEvents()
        assert crit.isVisible() and "critique reports" in crit.text()
        assert "Task Routing" in crit.text()
        assert form.getWidgetPosition(crit)[0] == form.getWidgetPosition(
            dialog._per_task_states["model_for_critique"]["combo"])[0] + 1
        dialog._per_task_states["model_for_critique"]["combo"].setCurrentIndex(2)
        app.processEvents()
        assert not crit.isVisible()
        assert not lines["model_for_general"].isVisible()
        page.close()

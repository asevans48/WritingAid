"""X.9: drafting and revising, fitted to the model the writer picked.

- the sweep: no drafting entry is left in the baseline (passage: suggest
  aside, X.10's: its request is the passage critique's);
- on a roomy model each drafting task sends the same text as before this
  piece (``tests/data/x9_requests_before.json``, made first);
- a beat on an 8,192-token model with a forty-beat outline asks the reply
  it needs, keeps its beat line, its format and the end of the text so far;
- the outline in rounds joins to one whole; a cut round is asked again,
  then said;
- a long scene adapted on a small model is adapted whole, in pieces;
- the Rephrase window on device passes the guard; a long passage with four
  options asks one option a request when one reply cannot hold them;
- the Rephrase chat keeps the newest versions when room is short;
- rule 11: a project from before opens and saves unchanged.

Invented text only; recording stand-in models only.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from tests.fits.recorder import Recorder

ROOT = Path(__file__).resolve().parents[1]
BEFORE = ROOT / "tests" / "data" / "x9_requests_before.json"

#: X.10's: its request is ``passage_critique``'s (X.10's item 6, B14). X.10
#: fitted it and removed its entries (12 Dec, round 185): none left.
LEFT_FOR_X10: set = set()
#: Requests meant to change on a roomy model too:
#: - ideas for the chapter: before, the brief's first 9,000 characters; now
#:   its parts, each within its share (brief item 3);
#: - read aloud: the chapter's reply is longer than the model's longest
#:   reply (8,192), so it is read in pieces instead of cut (finding B7's kin).
CHANGED_ON_PURPOSE = {"draft: ideas for the chapter", "read aloud: prepare for speech"}
#: X.12 (12 Dec, round 187): the drafting and revising prompts' words changed
#: on purpose (``src/ai/prompt_mends.py``); with its ``OLD_WAY`` each is sent
#: as before (``tests/test_x12_prompts.py`` proves it against these copies).
X12_CHANGED = {"draft: beat", "draft: way (write again)", "draft: mend", "draft: sharpen", "beat questions",
               "beat seams", "beat talk", "passage: rephrase",
               "passage: revise", "revise: chapter", "older long-form writer: plan",
               "older long-form writer: write", "rephrase window"}
#: X.13 (12 Dec, round 188): the passage critique's standards no longer ask for
#: "one option" beside three rewrites (``tests/test_x13_prompts.py`` proves the
#: rest against its own stored copies, with the switch off byte for byte).
X13_CHANGED = {"passage: suggest"}


@pytest.fixture(scope="module")
def big():
    from tests.fits import big_project, env, tasks
    tmp = Path(tempfile.mkdtemp(prefix="fits_"))
    with env.isolated(tmp):
        b = big_project.build(tmp / "big")
        tasks.prepare(b)
        yield b


def _h(s):
    return hashlib.sha256((s or "").encode()).hexdigest()


# ── The sweep ────────────────────────────────────────────────────────

def test_no_drafting_entry_is_left_in_the_baseline():
    from tests.fits import sweep, tasks
    base = sweep.load_baseline()
    left = sorted(n for n, cases in base.items() if cases and n in tasks.TASKS
                  and tasks.TASKS[n].area == "drafting" and n not in LEFT_FOR_X10)
    assert left == []


def test_the_baseline_only_shrank():
    """No entry was added by this piece (808 entries before it, 686 after)."""
    from tests.fits import sweep
    base = sweep.load_baseline()
    assert sum(len(v) for v in base.values()) <= 686


# ── The same request on a roomy model ────────────────────────────────

def _before():
    data = json.loads(BEFORE.read_text())
    return {k: v for k, v in data.items() if not k.startswith("_")}


@pytest.mark.parametrize("key", sorted(_before()))
def test_a_roomy_model_is_sent_what_it_was_before(big, key, monkeypatch):
    from tests.fits import sweep, tasks
    from src.ai import prompt_mends          # S.23 and S.23b turned the batch on; the copies
    monkeypatch.setattr(prompt_mends, "OFF",  # were made before S.15 (round 297)
                        prompt_mends.OFF | prompt_mends.BATCH)
    name, case_key = key.split("|")
    if name in CHANGED_ON_PURPOSE:
        pytest.skip("changed on purpose (see CHANGED_ON_PURPOSE)")
    if name in X12_CHANGED:
        pytest.skip("its words changed on purpose in X.12 (see X12_CHANGED)")
    if name in X13_CHANGED:
        pytest.skip("its words changed on purpose in X.13 (see X13_CHANGED)")
    c, o, t = case_key.split("/")
    from src.models import project_kind as pk
    pk.set_current(big.project)     # as when the copies were made (conftest clears it per test;
    #                                  with none open, a character's secret is sent: G.19)
    with tasks.as_recorded(name):           # round 297: the builder's input as when copied
        _f, rec, _r = sweep.run(tasks.TASKS[name], (int(c), int(o), t), big)
    was = _before()[key]
    got = [[_h(s.prompt), _h(s.system), _h(json.dumps(s.history, sort_keys=True))]
           for s in rec.sent]
    assert len(got) == len(was)
    for i, (w, g) in enumerate(zip(was, got)):
        for j, what in enumerate(("prompt", "system", "history")):
            if w[j] is not None:
                assert w[j] == g[j], f"request {i + 1}: the {what} changed"


# ── The beat on a small model, a long outline ────────────────────────

def _long_session(big, chapter, n):
    from src.ai import draft_session as ds
    names = [c.name for c in big.project.characters]
    beats = [{"id": f"x{i}", "text": f"Beat {i + 1}: {names[i % 6].split()[0]} at the quay",
              "description": "Something is found and something is lost. " * 3,
              "people": [names[i % 6]], "place": "Greywater", "time": "night",
              "marks": ["complicates"], "words": 400, "payoff": i == n - 1,
              "outcome": "", "leaves": "the lantern lit"} for i in range(n)]
    s = ds.Sessions(big.path).start(big.project, chapter)
    s.agree_payoff({"turns": "Mara stops trusting the ledger", "moment": "the last page",
                    "pays": "the debt", "opens": "who wrote it"})
    s.agree_outline(beats)
    s.approve("Write it")
    return s


def test_a_beat_on_a_small_model_with_forty_beats(big):
    from src.ai import context_budget as cb, draft_engine as de, draft_prompts
    ch = big.chapter(4)
    llm = Recorder(8192, 8192, "large", reply="The tide turned. " * 60)
    eng = de.Engine(big.project, ch, _long_session(big, ch, 40), llm=llm, tier="large",
                    versions=1)
    eng.running.text = big.long.content
    k = 30
    prompt = eng.request([k])
    want = eng.want([k])
    assert f"BEAT {k + 1}:" in prompt
    assert f"Write beat {k + 1} now" in prompt
    tail = " ".join(big.long.content.split()[-12:])
    assert tail in prompt
    eng._ask(prompt, "draft.beat", 0.7, want)
    sent = llm.sent[-1]
    assert sent.max_tokens >= want > 256
    system = draft_prompts.system("draft.beat", "large", big.project, task="long_form")
    used = cb.count_messages(llm, sent.prompt, system)
    assert used + sent.max_tokens <= 8192 - 8192 // cb.HOLD_BACK
    assert eng.fitted, "what was left out is noted for the writer"


# ── The outline in rounds ────────────────────────────────────────────

def _outline_case(big, reply):
    from src.ai import draft_engine as de, draft_session as ds
    from src.ai.draft_brief import brief_for
    ch = big.chapter(4)
    s = ds.Sessions(big.path).start(big.project, ch)
    llm = Recorder(32768, 512, "mid", reply=reply)
    brief = brief_for(big.project, ch)
    current = [{"id": f"o{i + 1}", "text": f"Beat {i + 1}", "description": "Mara finds it.",
                "words": 400} for i in range(12)]
    return llm, de.outline(llm, brief, s, tier="mid", current=current)


def test_the_outline_in_rounds_joins_to_one_whole(big):
    import re

    def reply(prompt, system, n):
        m = re.search(r"write only beats (\d+) to (\d+)", prompt)
        lo, hi = (int(m.group(1)), int(m.group(2))) if m else (1, 12)
        return json.dumps({"beats": [
            {"id": f"o{i - lo + 1}", "title": f"Beat {i}", "happens": "Mara finds the ledger.",
             "people": ["Mara Penhallow"], "place": "Greywater", "words": 400}
            for i in range(lo, hi + 1)]})
    llm, out = _outline_case(big, reply)
    rounds = [s for s in llm.sent if "THIS REPLY: write only beats" in s.prompt]
    assert len(rounds) > 1
    texts = [b["text"] for b in out.beats]
    assert texts[:12] == [f"Beat {i}" for i in range(1, 13)]
    ids = [b["id"] for b in out.beats]
    assert len(ids) == len(set(ids))


def test_a_cut_round_is_asked_again_then_said(big):
    from src.ai import draft_fit
    cut = '{"beats": [{"title": "Beat 1", "happens": "' + "and then " * 400
    llm, out = _outline_case(big, cut)
    assert len(llm.sent) >= 2
    assert llm.sent[0].prompt == llm.sent[1].prompt
    assert draft_fit.CUT_OUTLINE in out.said


# ── Adaptation in pieces ─────────────────────────────────────────────

def test_a_long_scene_on_a_small_model_is_adapted_whole(big):
    from tests.fits import sweep, tasks
    assert len(big.long.content.split()) >= 4000
    fails, rec, res = sweep.run(tasks.TASKS["adaptation"], (8192, 2048, "small"), big)
    assert fails == []
    assert len(rec.sent) > 1
    assert sweep.all_read(big.long.content, rec.sent)


# ── The Rephrase window ──────────────────────────────────────────────

class _Style:
    def __init__(self, value):
        self.value = value


def _device_agent(context):
    from src.ai.rephrasing_agent import RephrasingAgent
    agent = RephrasingAgent(use_local_model=True, local_model_id="invented/local-model")
    agent.context_tokens = context
    agent.calls = []

    def fake(p, max_tokens=500):
        agent.calls.append((p, max_tokens))
        i = len(agent.calls)
        return f"OPTION {i} (style):\nThe tide turned.\nEXPLANATION: plainer."
    agent._generate_local = fake
    return agent


def test_the_rephrase_window_on_device_passes_the_guard():
    from src.ai import rephrase_fit
    agent = _device_agent(4096)
    with pytest.raises(RuntimeError, match="too long"):
        rephrase_fit.ask(agent, "Rephrase this. " + "word " * 9000, [_Style("plain")],
                         "word " * 50, 0.7)
    assert agent.calls == []
    rephrase_fit.ask(agent, "Rephrase this: the tide turned.", [_Style("plain")],
                     "the tide turned", 0.7)
    assert agent.calls and agent.calls[0][1] >= rephrase_fit.WANT


def test_a_long_passage_with_four_options_asks_one_option_a_request():
    from src.ai import rephrase_fit
    from src.ai.rephrasing_agent import RephraseStyle
    agent = _device_agent(8192)
    agent.output_tokens = 1024
    passage = "Mara walked the harbour wall as the light went down. " * 60
    styles = list(RephraseStyle)[:4]
    out = rephrase_fit.ask(agent, "Rephrase this:\n" + passage, styles, passage, 0.7)
    assert len(agent.calls) == 4
    assert all(f"THIS REPLY: write only OPTION {i + 1}" in p
               for i, (p, _t) in enumerate(agent.calls))
    assert [ln for ln in out.splitlines() if ln.startswith("OPTION")] == \
        [f"OPTION {i} (style):" for i in range(1, 5)]


def test_a_short_passage_is_asked_as_before():
    from src.ai import rephrase_fit
    from src.ai.rephrasing_agent import RephraseStyle

    class Online:
        provider = None
        model = "invented"
        context_tokens = 131072

        def __init__(self):
            self.calls = []

        def generate_text(self, p, system, max_tokens=0, temperature=0.0):
            self.calls.append(max_tokens)
            return "OPTION 1 (x):\nThe tide.\nEXPLANATION: y"

    class Agent:
        use_local_model = False
        REPHRASE_SYSTEM = "You rephrase."

    a = Agent()
    a.llm = Online()
    rephrase_fit.ask(a, "Rephrase: the tide turned.", list(RephraseStyle)[:4],
                     "the tide turned", 0.7)
    assert a.llm.calls == [rephrase_fit.WANT]


def test_the_pytorch_cut_is_the_models_own_room():
    from src.ai import rephrase_fit
    from src.ai.rephrasing_agent import RephrasingAgent
    agent = RephrasingAgent(use_local_model=True, local_model_id="invented/local-model")
    agent.context_tokens = 4096
    assert rephrase_fit.input_room(agent, 800) == 4096 - 800 - 4096 // 10
    agent.context_tokens = 32768
    assert rephrase_fit.input_room(agent, 800) > 20000


def test_the_rephrase_chat_keeps_the_newest_versions():
    from src.ai import rewrite_chat as rc

    class Small:
        provider = None
        model = "invented"
        context_tokens = 4096
        output_tokens = 1024

    passage = "The tide turned at Greywater and Mara watched it go. " * 12
    versions = [(f"Option {i}", f"Version {i}. " + "The boats knocked at their ropes. " * 80)
                for i in range(1, 7)]
    prompt, tokens = rc.fitted_prompt(Small(), "You help.", [("Scene", "Rain. " * 2000)],
                                      passage, versions, [], "Make the second one plainer.")
    assert "[6] (Option 6)" in prompt
    assert "[1] (Option 1)" not in prompt
    assert "Make the second one plainer." in prompt
    assert tokens >= 256
    roomy = Small()
    roomy.context_tokens = 1_000_000
    roomy.output_tokens = 8192
    p2, t2 = rc.fitted_prompt(roomy, "You help.", [("Scene", "Rain.")], passage, versions,
                              [], "Make the second one plainer.")
    assert p2 == rc.build_chat_prompt([("Scene", "Rain.")], passage, versions, [],
                                      "Make the second one plainer.")
    assert t2 == rc.WANT


# ── Rule 11 ──────────────────────────────────────────────────────────

def test_a_project_from_before_opens_and_saves_unchanged(monkeypatch):
    from tests.test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ai import beat_context as bx
    from src.models.project import WriterProject

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 12, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        p = WriterProject.load_project(str(path))
        p.save_project(str(path))
        first = path.read_bytes()
        names = sorted(f.name for f in d.iterdir())
        p = WriterProject.load_project(str(path))
        bx.for_revision(p, p.manuscript.chapters[0], "Old prose.", tier="small",
                        llm=Recorder(4096, 512, "small"))
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert sorted(f.name for f in d.iterdir()) == names
    finally:
        shutil.rmtree(d, ignore_errors=True)

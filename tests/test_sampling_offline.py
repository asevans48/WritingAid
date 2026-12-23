"""Piece T.3: explored offline, and the per-reply policy.

No real model: the fake engine (``engines.FakeEngine``) and stand-ins.
The scripts are run on the fake engine into a temporary folder.
"""

from __future__ import annotations

import importlib.util
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from src.ai.sampling import features, gate, knobs, offline, policy  # noqa: E402

try:                                                                # noqa: SIM105
    import gymnasium  # noqa: F401
    HAS_GYM = True
except ImportError:                                                 # pragma: no cover
    HAS_GYM = False
needs_gym = pytest.mark.skipif(not HAS_GYM, reason="Gymnasium is a development dependency")
try:
    import sklearn  # noqa: F401
    HAS_SK = True
except ImportError:                                                 # pragma: no cover
    HAS_SK = False
needs_sk = pytest.mark.skipif(not HAS_SK, reason="scikit-learn is used by the scripts only")


def _script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ── the behaviour policy ──────────────────────────────────────────────

def test_the_behaviour_policy_logs_one_in_320_and_every_level_comes_up_at_its_rate():
    assert offline.BEHAVIOUR_P == pytest.approx(1 / 320)
    u = offline.Uniform()
    rng = np.random.default_rng(0)
    draws = [u.act(rng) for _ in range(32000)]
    assert {p for _, p in draws} == {1 / 320}
    lv = np.asarray([a for a, _ in draws])
    for j, n in enumerate(knobs.SIZES):
        counts = np.bincount(lv[:, j], minlength=n)
        expected = len(draws) / n
        # each level within four standard deviations of its rate
        sd = math.sqrt(len(draws) * (1 / n) * (1 - 1 / n))
        assert np.all(np.abs(counts - expected) < 4 * sd), (j, counts)
    actions = np.bincount([features.index_of(a) for a, _ in draws], minlength=320)
    assert actions.min() > 50 and actions.max() < 160           # all 320, about 100 each
    assert u.probability((2, 3, 0, 0)) == pytest.approx(1 / 320)


# ── the estimators against their formulas ─────────────────────────────

def _toy(n=6, seed=0):
    rng = np.random.default_rng(seed)
    levels = np.asarray([[int(rng.integers(k)) for k in knobs.SIZES] for _ in range(n)])
    a = np.asarray([features.index_of(x) for x in levels])
    c = np.tile(policy.standard_context("chat"), (n, 1))
    r = rng.normal(0.5, 0.2, n)
    return offline.Data(c, levels, a, r, np.full(n, 1 / 320), np.arange(n).astype(str),
                        ["chat"] * n, [{}] * n, np.ones(n), [str(i) for i in range(n)])


def test_ips_wis_dr_and_the_pseudo_inverse_follow_their_formulas():
    d = _toy(8)
    probs = offline.deterministic(d.a[[0, 0, 0, 3, 3, 3, 3, 0]])     # matches episodes 0 and 3
    q = np.random.default_rng(1).normal(0.4, 0.1, (8, 320))
    w = probs[np.arange(8), d.a] * 320
    assert offline.ips(d, probs) == pytest.approx(np.mean(w * d.r))
    assert offline.wis(d, probs) == pytest.approx(np.sum(w * d.r) / np.sum(w))
    want_dr = np.mean(np.sum(probs * q, 1) + w * (d.r - q[np.arange(8), d.a]))
    assert offline.dr(d, probs, q) == pytest.approx(want_dr)
    # the pseudo-inverse weight, by hand: Σ_j 1[a_ij = π_j] · n_j − 3
    pa = np.asarray(features.ALL)[probs.argmax(1)]
    g = np.sum((d.levels == pa) * np.asarray(knobs.SIZES), axis=1) - 3
    assert np.allclose(offline.pi_weights(d, probs), g)
    assert offline.pi(d, probs) == pytest.approx(np.mean(g * d.r))
    want = np.mean(np.sum(probs * q, 1) + g * (d.r - q[np.arange(8), d.a]))
    assert offline.dr_pi(d, probs, q) == pytest.approx(want)


def test_the_pseudo_inverse_is_exact_in_expectation_for_an_additive_reward():
    """Over every one of the 320 actions once (the behaviour's expectation),
    an additive reward's pseudo-inverse estimate is the target's value."""
    lv = np.asarray(features.ALL)
    f = [np.array([0.1, -0.2, 0.0, 0.3, 0.05]), np.array([0.0, 0.1, -0.1, 0.2]),
         np.array([0.3, 0.0, 0.1, -0.1]), np.array([-0.2, 0.1, 0.0, 0.4])]
    r = sum(f[j][lv[:, j]] for j in range(4))
    n = len(lv)
    d = offline.Data(np.tile(policy.standard_context("chat"), (n, 1)), lv, np.arange(n), r,
                     np.full(n, 1 / 320), np.arange(n).astype(str), ["chat"] * n, [{}] * n,
                     np.ones(n), [""] * n)
    target = (4, 1, 2, 3)
    probs = offline.deterministic([features.index_of(target)] * n)
    assert offline.pi(d, probs) == pytest.approx(sum(f[j][target[j]] for j in range(4)))
    # and a stochastic target (A.40's way, a mixture of temperatures)
    mix = offline.sampling_way_probs(n, 0.7)
    want = float(np.sum(mix[0] * r))
    assert offline.pi(d, mix) == pytest.approx(want)


def test_the_sampling_way_is_stood_for_by_its_nearest_levels():
    assert offline.nearest_level(0.9, 0.7) == 3          # 0.85 is nearer than 1.0
    assert offline.nearest_level(1.05, 0.7) == 4
    assert offline.nearest_level(0.9, 0.6) == 4          # 0.9 itself
    row = offline.sampling_way_probs(1, 0.7)[0]
    assert row.sum() == pytest.approx(1)
    assert row[features.index_of((3, 2, 2, 0))] == pytest.approx(1 / 3)
    assert row[features.index_of((4, 2, 2, 0))] == pytest.approx(2 / 3)
    s = offline.sampling_way_settings(1)
    assert (s.temperature, s.top_p, s.min_p, s.repetition_penalty) == (1.0, 0.95, 0.05, 1.0)


def _fake_task(theme="sea", length=100, tid="t"):
    from src.ai.sampling.env import Task
    return Task(id=tid, task="chat", theme=theme, length=length, max_tokens=2 * length,
                prompt="Tell me what a harbour sounds like at dawn, in a short paragraph.")


@needs_gym
def test_one_reply_scores_as_the_environment_does():
    from src.ai.sampling.engines import FakeEngine
    from src.ai.sampling.env import SamplingEnv, TaskSource
    task = _fake_task()
    env = SamplingEnv(FakeEngine(per_segment=False), TaskSource([task]))
    for lv, seed in (((2, 3, 0, 0), 5), ((4, 1, 2, 3), 9), ((0, 0, 3, 1), 11)):
        env.reset(seed=0, options={"task": task.id, "engine_seed": seed})
        _o, r, _t, _tr, info = env.step(np.asarray(lv))
        got = offline.one_reply(FakeEngine(per_segment=False), task,
                                knobs.settings_of(lv, 0.7), seed=seed)
        assert got["reward"] == pytest.approx(r)
        assert got["reward_parts"]["verifier"] == pytest.approx(info["reward_parts"]["verifier"])


def test_the_estimators_are_right_where_the_answer_is_known():
    """From the behaviour policy's data on the fake engine, the estimates of
    a fixed policy's value agree with running that policy 20,000 times,
    within their 95% intervals."""
    from src.ai.sampling.engines import FakeEngine
    task = _fake_task(length=60)
    eng = FakeEngine(per_segment=False)
    rng = np.random.default_rng(3)
    fixed = (4, 2, 1, 2)
    n = 8000
    L, R = [], []
    for i in range(n):
        lv, _p = offline.Uniform().act(rng)
        L.append(lv)
        R.append(offline.one_reply(eng, task, knobs.settings_of(lv, 0.7), seed=i)["reward"])
    c = features.context(task)
    d = offline.Data(np.tile(c, (n, 1)), np.asarray(L), np.asarray([features.index_of(x)
                                                                     for x in L]),
                     np.asarray(R), np.full(n, 1 / 320), np.arange(n).astype(str),
                     ["chat"] * n, [{}] * n, np.ones(n), [""] * n)
    half = np.arange(n) % 2 == 0                      # the reward model from the other half
    m = policy.Model()
    m.fit(d.c[~half], d.levels[~half], d.r[~half])
    ev = d.take(half)
    q = offline.q_matrix(m, ev.c[:1]).repeat(len(ev), axis=0)
    probs = offline.deterministic([features.index_of(fixed)] * len(ev))
    res = offline.evaluate(ev, {"fixed": probs}, q, reference="none", n_boot=800, seed=1)
    truth = np.mean([offline.one_reply(eng, task, knobs.settings_of(fixed, 0.7),
                                       seed=10 ** 6 + k)["reward"] for k in range(20000)])
    for est in ("ips", "wis", "dr"):                 # the brief's three
        v = res["values"]["fixed"][est]
        assert v["low"] <= truth <= v["high"], (est, v, truth)
    # the pseudo-inverse forms assume the reward adds up over the settings;
    # the fake engine's does not quite (measured: DR-PI about 0.045 high
    # for this action), so they are held to a bound, not to their interval
    for est in ("pi", "dr_pi"):
        assert abs(res["values"]["fixed"][est]["value"] - truth) < 0.08, (est, truth)
    # the doubly robust estimate with the pseudo-inverse weights is the tight one
    width = {e: res["values"]["fixed"][e]["high"] - res["values"]["fixed"][e]["low"]
             for e in ("ips", "dr", "dr_pi")}
    assert width["dr_pi"] < width["dr"] and width["dr_pi"] < width["ips"]


def test_the_offline_gate_reads_the_lower_end():
    up = {"differences": {"policy": {"dr_pi": {"value": 0.1, "low": 0.02, "high": 0.2},
                                     "dr": {"value": 0.1, "low": -0.3, "high": 0.4}}}}
    assert offline.passes_offline(up)
    assert not offline.passes_offline(up, estimate="dr")
    down = {"differences": {"policy": {"dr_pi": {"value": 0.1, "low": -0.01, "high": 0.2}}}}
    assert not offline.passes_offline(down)
    assert not offline.passes_offline({})


def test_the_live_gate_no_part_worse_and_one_better():
    better = {"value": 0.1, "low": 0.02, "high": 0.2}
    same = {"value": 0.0, "low": -0.05, "high": 0.05}
    worse = {"value": -0.1, "low": -0.2, "high": -0.02}
    assert offline.passes_ab({"a": better, "b": same}) == (True, ["a"], [])
    assert offline.passes_ab({"a": same, "b": same})[0] is False
    assert offline.passes_ab({"a": better, "b": worse})[0] is False
    # a part where lower is better
    assert offline.passes_ab({"hard": worse, "b": same},
                             higher_better={"hard": False})[1] == ["hard"]
    a = {"p1": [1.0, 1.0], "p2": [0.8], "p3": [0.9]}
    b = {"p1": [0.5], "p2": [0.5], "p3": [0.5]}
    got = offline.paired(a, b, n_boot=200)
    assert got["prompts"] == 3 and got["value"] == pytest.approx(np.mean([0.5, 0.3, 0.4]))


# ── the tree comparison ───────────────────────────────────────────────

def _synthetic(n, planted, seed):
    rng = np.random.default_rng(seed)
    task = _fake_task()
    c0 = features.context(task)
    lv = np.asarray([[int(rng.integers(k)) for k in knobs.SIZES] for _ in range(n)])
    c = np.tile(c0, (n, 1))
    c[:, features.CONTEXT_NAMES.index("log_prompt")] = rng.normal(0, 1, n)
    r = 0.5 + 0.08 * (lv[:, 0] - 2) - 0.05 * (lv[:, 1] == 0) + rng.normal(0, 0.05, n)
    if planted:                                   # top_p × min_p, which features lacks
        r = r + 0.35 * ((lv[:, 1] == 3) & (lv[:, 2] == 0)) - 0.35 * ((lv[:, 1] == 0)
                                                                      & (lv[:, 2] == 3))
    a = np.asarray([features.index_of(x) for x in lv])
    g = (np.arange(n) % 40).astype(str)
    return offline.Data(c, lv, a, r, np.full(n, 1 / 320), g, ["chat"] * n, [{}] * n,
                        np.ones(n), [""] * n)


@needs_sk
@pytest.mark.parametrize("planted", [True, False])
def test_the_trees_report_a_planted_interaction_the_features_lack_and_none_otherwise(planted):
    train, test = _synthetic(2400, planted, 0), _synthetic(800, planted, 1)
    m = policy.Model()
    m.fit(train.c, train.levels, train.r)
    w = m.verifier.mean()
    lin = np.asarray([features.phi(c, lv) @ w for c, lv in zip(test.c, test.levels)])
    got = offline.trees(train, test, lin, n_boot=300, seed=0)
    if planted:
        assert got["better"], got
        assert got["found"][0] == "top_p×min_p", got["found"]
    else:
        assert got["found"] == [], got
    assert "temperature×top_p" in got["sizes"]          # every candidate pair is reported


# ── the gate ──────────────────────────────────────────────────────────

def test_an_empty_gate_allows_nothing():
    for task in knobs.TASKS + ("critique", "unknown"):
        for model in ("fast", "critic", "coder", "gemma-4", ""):
            assert gate.allowed(task, model, table={}) is False
            assert gate.mode(task, model, table={}) is None


def test_the_gate_holds_only_what_passed_and_only_in_shadow():
    """T.3's runs: the chat on the box passed both gates (critic is the
    same model as fast); Gemma 4's chat is in shadow to gather answers;
    every entry is in shadow, none on, and only the chat has any."""
    assert set(gate.ON) == {("chat", "box", "fast"), ("chat", "box", "critic"),
                            ("chat", "mlx", gate.GEMMA_4)}
    assert all(e.mode == "shadow" for e in gate.ON.values())
    assert gate.mode("chat", "fast", "box") == "shadow"
    assert gate.mode("chat", "critic") == "shadow"
    assert not gate.allowed("chat", "coder")
    assert gate.mode("chat", gate.GEMMA_4, "mlx") == "shadow"
    for task in ("beat", "rephrase", "revise", "script", "article"):
        assert not gate.allowed(task, "fast")
    assert not gate.allowed("critique", "fast")
    from src.ai.sampling import switches
    assert all(e.policy in switches.LEARNED_NAMES for e in gate.ON.values())


def test_the_gate_reads_an_entry():
    table = {("chat", "box", "fast"): gate.Entry("shadow", "sampling_policy.npz", "run-1"),
             ("beat", "box", "fast"): gate.Entry("off", "x.npz", "run-1")}
    assert gate.allowed("chat", "fast", table=table)
    assert gate.mode("chat", "fast", "box", table=table) == "shadow"
    assert gate.mode("chat", "fast", "mlx", table=table) is None
    assert not gate.allowed("chat", "critic", table=table)
    assert not gate.allowed("beat", "fast", table=table)          # not a mode
    table[("critique", "box", "fast")] = gate.Entry("on", "x.npz", "r")
    assert not gate.allowed("critique", "fast", table=table)      # an exact task: never


def test_nothing_in_the_app_reads_the_gate_or_imports_offline():
    # T.5 (round 196): the gate is read by the controller and the per-model
    # row's store, and by nothing else; offline.py is still never imported.
    # The module's whole name: PC.11d's `src.ai.offline_load` is another module.
    import re
    readers = ("offline.py", "gate.py", "controller.py", "model_setup.py")
    for p in (ROOT / "src").rglob("*.py"):
        if p.parent.name == "sampling" and p.name in readers:
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        assert not re.search(r"sampling\.offline\b|import offline\b", text), p
        assert "sampling.gate" not in text and "sampling import gate" not in text, p
    for name in ("controller.py", "model_setup.py"):
        text = (ROOT / "src" / "ai" / "sampling" / name).read_text(encoding="utf-8")
        assert not re.search(r"^\s*(from|import)\s.*\b(offline|env)\b", text, re.M), name


def test_offline_and_gate_need_no_gymnasium_and_gate_no_sklearn():
    code = ("import sys\n"
            "class Block:\n"
            "    def find_spec(self, name, path=None, target=None):\n"
            "        if name.split('.')[0] in ('gymnasium', 'sklearn', 'torch'):\n"
            "            raise ImportError(name)\n"
            "sys.meta_path.insert(0, Block())\n"
            "import src.ai.sampling.gate, src.ai.sampling.offline\n"
            "print('ok')\n")
    got = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         timeout=120, cwd=str(ROOT))
    assert got.stdout.strip().endswith("ok"), got.stderr[-2000:]


# ── the invented prompts ──────────────────────────────────────────────

def test_the_prompts_are_split_by_source_and_the_ab_part_is_never_explored():
    import sampling_prompts as sp
    counts = sp.counts()
    assert sum(counts["chat"].values()) == 120
    for fam in sp.FAMILIES:
        rows = sp.items(fam)
        parts = {}
        for r in rows:
            parts.setdefault(r["source"], set()).add(r["part"])
        assert all(len(v) == 1 for v in parts.values()), fam       # a source on one side
        assert counts[fam]["ab"] > 0 and counts[fam]["eval"] > 0
        explored = {t.id for t in sp.tasks(fam)}
        assert not explored & {r["id"] for r in rows if r["part"] == "ab"}
    assert sp.items("chat") == sp.items("chat")                    # the same every time


def test_the_prompts_hold_nothing_from_a_project():
    import sampling_prompts as sp
    text = Path(sp.__file__).read_text(encoding="utf-8")
    assert ".writerproj" not in text and "creativeos" not in text


# ── the scripts, on the fake engine ───────────────────────────────────

@needs_gym
def test_explore_limit_five_writes_five_and_a_second_run_adds_none(tmp_path):
    ex = _script("sampling_explore")
    args = ["--engine", "fake", "--family", "chat", "--episodes", "5", "--limit", "5",
            "--runs", str(tmp_path), "--every", "100"]
    assert ex.main(args) == 0
    from src.ai.sampling import log
    steps = log.read(path=tmp_path / "chat-fake" / "explore.jsonl").steps
    assert len({s["episode"] for s in steps}) == 5
    assert {s["propensity"] for s in steps} == {1 / 320}
    assert {s["policy"] for s in steps} == {"explore-v1"}
    side = (tmp_path / "chat-fake" / "explore-text.jsonl").read_text().splitlines()
    assert len(side) == 5 and all(json.loads(x)["part"] in ("train", "eval") for x in side)
    assert ex.main(args) == 0
    assert len(log.read(path=tmp_path / "chat-fake" / "explore.jsonl").steps) == 5
    # carried on: the same episodes as one run of ten
    base = ["--engine", "fake", "--family", "chat", "--episodes", "10"]
    ex.main(base + ["--runs", str(tmp_path)])
    first = [json.loads(x)["levels"] for x in
             (tmp_path / "chat-fake" / "explore-text.jsonl").read_text().splitlines()]
    other = tmp_path / "other"
    ex.main(base + ["--runs", str(other)])
    second = [json.loads(x)["levels"] for x in
              (other / "chat-fake" / "explore-text.jsonl").read_text().splitlines()]
    assert first == second
    # nothing went to the app's own log
    assert not log.log_path().exists() or not log.read().steps


@needs_gym
def test_explore_hours_stops_in_time(tmp_path):
    from src.ai.sampling.engines import FakeEngine

    class Slow(FakeEngine):
        def write(self, settings, max_tokens):
            time.sleep(0.1)
            return super().write(settings, max_tokens)

    ex = _script("sampling_explore")
    t0 = time.time()
    ex.main(["--engine", "fake", "--family", "chat", "--episodes", "1000",
             "--hours", str(0.5 / 3600), "--runs", str(tmp_path)],
            engine=Slow(per_segment=False))
    took = time.time() - t0
    meta = json.loads((tmp_path / "chat-fake" / "meta.json").read_text())
    assert meta["parts"][-1]["stopped"] == "hours"
    assert 1 <= meta["parts"][-1]["added"] <= 8 and took < 5


@needs_gym
def test_a_run_of_other_prompts_is_never_pooled(tmp_path, monkeypatch):
    ex = _script("sampling_explore")
    args = ["--engine", "fake", "--family", "chat", "--episodes", "2", "--runs", str(tmp_path)]
    ex.main(args)
    import sampling_prompts as sp
    monkeypatch.setattr(sp, "PROMPT_VERSION", "t3-other")
    with pytest.raises(SystemExit):
        ex.main(args + ["--limit", "1"])


class _OnePart:
    """The fake engine with its verdict as one part (the score), so the
    live gate's "no part worse" is about the whole."""

    def __init__(self, engine):
        self.engine = engine

    def __getattr__(self, name):
        return getattr(self.engine, name)

    def verify(self, task, text, finish=""):
        from src.ai.sampling.verify import Verdict
        v = self.engine.verify(task, text, finish)
        return Verdict(score=v.score, parts={"quality": v.score}, hard_failure=v.hard_failure,
                       why=v.why)


class _SettingsOff:
    """The fake engine with the settings switched off: every reply is
    written at today's, whatever is asked."""

    def __init__(self, engine):
        self.engine = engine

    def __getattr__(self, name):
        return getattr(self.engine, name)

    def write(self, settings, max_tokens):
        return self.engine.write(knobs.settings_of(knobs.TODAY_LEVELS, 0.7), max_tokens)


def _end_to_end(tmp_path, family, engine_for):
    ex, le, ab = _script("sampling_explore"), _script("sampling_learn"), _script("sampling_ab")
    from src.ai.sampling.engines import FakeEngine
    runs = str(tmp_path)
    ex.main(["--engine", "fake", "--family", family, "--episodes", "1500", "--runs", runs,
             "--every", "10000"], engine=engine_for(FakeEngine(per_segment=False)))
    ex.main(["--engine", "fake", "--family", family, "--policy", "today", "--episodes", "150",
             "--runs", runs, "--every", "10000"], engine=engine_for(FakeEngine(per_segment=False)))
    folder = tmp_path / f"{family}-fake"
    got = le.learn([folder], trees=False, n_boot=400, report=tmp_path / "learn.json",
                   quiet=True)
    fam = got["families"][family]
    passed = fam["passes_offline"]
    result = {"offline": passed, "learn": got, "ab": None}
    if passed:                                     # the A/B only where the offline gate passed
        summary = ab.run_ab(ab.parser().parse_args(
            ["--engine", "fake", "--family", family, "--policy",
             str(folder / "sampling_policy.npz"), "--draws", "5", "--runs", runs,
             "--no-report", "--boot", "400"]), engine=engine_for(FakeEngine(per_segment=False)))
        result["ab"] = summary
    table = {}
    if passed and result["ab"]["passed"]:
        table[(family, "fake", "fake")] = gate.Entry("shadow", "sampling_policy.npz",
                                                     folder.name)
    result["table"] = table
    return result


@needs_gym
@pytest.mark.parametrize("family,theme", [("chat", "sea"), ("beat", "forest")])
def test_end_to_end_the_policy_passes_where_the_best_settings_differ(tmp_path, family, theme):
    import sampling_prompts as sp
    assert sp.FAKE_THEME[family] == theme
    got = _end_to_end(tmp_path, family, _OnePart)
    fam = got["learn"]["families"][family]
    assert got["offline"], fam["evaluate"]["differences"]["policy"]
    assert got["ab"]["passed"], got["ab"]["vs"]["today"]
    assert gate.mode(family, "fake", "fake", table=got["table"]) == "shadow"
    assert fam["choice"]["levels"] != list(knobs.TODAY_LEVELS)
    # the policy file is beside the run's log, under a name Delete what was learned… removes
    from src.ai.sampling import switches
    assert (tmp_path / f"{family}-fake" / "sampling_policy.npz").exists()
    assert "sampling_policy.npz" in switches.LEARNED_NAMES
    loaded = policy.Policy.load(tmp_path / f"{family}-fake" / "sampling_policy.npz")
    assert isinstance(loaded, policy.LinearPolicy) and loaded.run == f"{family}-fake"
    # shaping and costs are none of a one-step reward
    assert fam["shaping"]["share"] == 0.0


@needs_gym
def test_end_to_end_with_the_settings_switched_off_nothing_passes(tmp_path):
    got = _end_to_end(tmp_path, "chat", lambda e: _OnePart(_SettingsOff(e)))
    fam = got["learn"]["families"]["chat"]
    assert not got["offline"]
    d = fam["evaluate"]["differences"]["policy"]["dr_pi"]
    assert d["low"] <= 0.0                       # no gain that can be told from none
    assert got["table"] == {}


@needs_gym
def test_a_gain_that_trades_one_part_for_another_does_not_pass_live(tmp_path):
    """On the fake engine's own three parts, the sea's best settings stop
    the loop but drift off the theme: better in all, worse in one part, so
    the live gate (no part worse beyond noise) refuses it."""
    got = _end_to_end(tmp_path, "chat", lambda e: e)
    assert got["offline"]
    assert not got["ab"]["passed"]
    assert "part:on_theme" in got["ab"]["worse_vs_today"]
    assert "reward" in got["ab"]["better_vs_today"]

"""Piece T.2: the environment, its engines and its reward.

The environment's tests need Gymnasium (``requirements-dev.txt``); without
it they are skipped and say why. The engines', the reward's and the
"the app never imports Gymnasium" tests run either way. No real model is
run: the fake engine, and stand-ins for the box and for MLX.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from src.ai.sampling import knobs, log, reward as rw, telemetry
from src.ai.sampling.engines import (BoxEngine, FakeEngine, MlxEngine, Recorded, ReplayEngine,
                                     THEMES, chatml, segment_dict)
from src.ai.sampling.reward import MoveHistory, RewardConfig, Shield
from src.ai.sampling.telemetry import Segment

ROOT = Path(__file__).resolve().parent.parent

try:
    import gymnasium                                          # noqa: F401
    HAVE_GYM = True
except ImportError:                                           # pragma: no cover
    HAVE_GYM = False

needs_gym = pytest.mark.skipif(
    not HAVE_GYM, reason="Gymnasium is not installed: venv/bin/pip install -r requirements-dev.txt")

TODAY = knobs.TODAY_LEVELS


def _env(**kw):
    from src.ai.sampling.env import SamplingEnv
    engine = kw.pop("engine", None) or FakeEngine(per_segment=kw.pop("per_segment", True))
    return SamplingEnv(engine, **kw)


def _run(env, policy, seed, options=None):
    """One episode; ``policy(t, obs) -> action``. Returns the steps."""
    obs, info = env.reset(seed=seed, options=options)
    steps = []
    t = 0
    while True:
        a = policy(t, obs)
        obs, r, term, trunc, inf = env.step(a)
        steps.append({"obs": obs, "r": r, "term": term, "trunc": trunc, "info": inf})
        t += 1
        if term or trunc:
            return steps


def _ret(steps, gamma=1.0):
    return sum((gamma ** i) * s["r"] for i, s in enumerate(steps))


def _hold(levels):
    return lambda t, obs: np.array(levels)


# ── 1. the API ────────────────────────────────────────────────────────

@needs_gym
def test_check_env_passes_per_segment_and_one_step():
    from gymnasium.utils.env_checker import check_env
    check_env(_env(), skip_render_check=True)
    check_env(_env(per_segment=False), skip_render_check=True)


@needs_gym
def test_a_seed_repeats_an_episode_exactly():
    rng = np.random.default_rng(5)
    actions = [rng.integers(0, knobs.SIZES) for _ in range(20)]
    a, b = _env(), _env()
    sa = _run(a, lambda t, o: actions[t], seed=42)
    sb = _run(b, lambda t, o: actions[t], seed=42)
    assert a.text == b.text and len(sa) == len(sb)
    for x, y in zip(sa, sb):
        assert np.array_equal(x["obs"], y["obs"]) and x["r"] == y["r"]
        assert x["info"] == y["info"]
    sc = _run(a, lambda t, o: actions[t], seed=43)
    assert a.text != b.text or len(sc) != len(sb)


@needs_gym
def test_spaces_as_built():
    env = _env()
    assert env.observation_space.shape == (telemetry.OBS_DIM,) == (61,)
    assert env.observation_space.dtype == np.float32
    assert float(env.observation_space.low[0]) == -5.0
    assert list(env.action_space.nvec) == [5, 4, 4, 4]


@needs_gym
def test_observations_stay_in_space_for_500_random_episodes():
    env = _env()
    env.action_space.seed(1)
    for ep in range(500):
        obs, _ = env.reset(seed=1000 + ep)
        assert obs in env.observation_space
        while True:
            obs, r, term, trunc, info = env.step(env.action_space.sample())
            assert obs in env.observation_space and np.isfinite(obs).all()
            assert np.isfinite(r)
            assert not (term and trunc)
            if term or trunc:
                break


# ── 2. the limiter and the shield ─────────────────────────────────────

@needs_gym
def test_the_limiter_holds_whatever_the_action():
    env = _env(reward=RewardConfig(shield=False))
    env.action_space.seed(2)
    for ep in range(300):
        steps = _run(env, lambda t, o: env.action_space.sample(), seed=ep)
        prev, moved_before = None, (False,) * 4
        for i, s in enumerate(steps):
            applied = s["info"]["applied"]
            if i == 0:
                assert applied == s["info"]["target"]            # the first is as asked
            else:
                d = [a - b for a, b in zip(applied, prev)]
                assert all(abs(x) <= 1 for x in d)
                assert not any(m and x for m, x in zip(moved_before, d))   # a dwell of one
                moved_before = tuple(x != 0 for x in d)
                assert d == s["info"]["moves"]
            prev = applied


@needs_gym
def test_with_the_shield_on_still_one_level_a_segment():
    env = _env()
    env.action_space.seed(3)
    for ep in range(300):
        steps = _run(env, lambda t, o: env.action_space.sample(), seed=ep)
        for a, b in zip(steps, steps[1:]):
            assert all(abs(x - y) <= 1 for x, y in zip(b["info"]["applied"], a["info"]["applied"]))


@needs_gym
def test_the_shield_fires_on_a_looping_engine():
    env = _env(engine=FakeEngine(force_loop=True))
    steps = _run(env, _hold(TODAY), seed=7)
    fired = [i for i, s in enumerate(steps) if s["info"]["shielded"]]
    assert fired, "the shield never fired on a loop"
    i = fired[0]
    before, after = steps[i - 1]["info"]["applied"], steps[i]["info"]["applied"]
    assert after[0] == before[0] + 1 and after[3] == before[3] + 1   # temperature, penalty
    assert after[1:3] == before[1:3]
    assert steps[i]["info"]["reward_parts"]["shield"] == pytest.approx(-0.10)
    assert steps[i]["info"]["moves"] == [1, 0, 0, 1]
    assert not any(s["info"]["shielded"] for s in steps[:i])
    # the loop it could not break is a hard failure at the end
    assert steps[-1]["info"]["reward_parts"]["hard_failure"] == pytest.approx(-1.0)


def test_shield_due_and_recover():
    cfg = RewardConfig()
    sh = Shield(cfg)
    g = telemetry.Telemetry("chat")
    assert not sh.due(g)                                      # nothing written yet
    g.add(Segment(text="the tide comes in. the tide comes in. the tide comes in."))
    assert sh.due(g) and sh.due(g)                            # the loop rose; asked twice, same
    assert sh.recover((2, 3, 0, 0)) == (3, 3, 0, 1)
    assert sh.recover((4, 3, 0, 3)) == (4, 3, 0, 3) and sh.stuck == 1
    assert not Shield(RewardConfig(shield=False)).due(g)


def test_limiter_override_counts_from_before_the_segment():
    lim = knobs.Limiter()
    lim.apply((2, 3, 0, 0))
    applied, moves = lim.apply((1, 3, 0, 0))
    assert moves == (-1, 0, 0, 0)
    moves = lim.override((3, 3, 0, 1))                        # the shield, from (2, 3, 0, 0)
    assert moves == (1, 0, 0, 1) and lim.current == (3, 3, 0, 1)
    assert lim.dwell == (0, 2, 2, 0)
    applied, moves = lim.apply((4, 3, 0, 3))
    assert applied == (3, 3, 0, 1)                            # both just moved: they hold


# ── 3. the reward ─────────────────────────────────────────────────────

@needs_gym
def test_the_shaping_cannot_be_farmed():
    cfg = RewardConfig(band=(1.0, 1.6))
    env = _env(reward=cfg)
    env.action_space.seed(4)
    nonzero = 0
    for ep in range(1000):
        env.reset(seed=ep)
        phi_start = cfg.potential(env.gauges)
        assert phi_start == 0.0                               # nothing written yet
        total, t = 0.0, 0
        while True:
            _, r, term, trunc, info = env.step(env.action_space.sample())
            p = info["reward_parts"]["potential"]
            nonzero += p != 0.0
            total += (cfg.gamma ** t) * p
            t += 1
            if term or trunc:
                break
        assert total == pytest.approx(-phi_start, abs=1e-9)
    assert nonzero > 500                                      # the shaping did act


@needs_gym
def test_sitting_inside_the_band_does_not_beat_passing_the_verifier():
    seeds = range(60)
    sea = {"task": "chat-sea-0"}
    failing, passing = (0, 3, 0, 0), (4, 1, 1, 2)            # cold and looping; warm and penalised
    probe = _env()
    surp = []
    for s in seeds:
        _run(probe, _hold(failing), s, sea)
        surp.append(probe.gauges.average("surp_mean"))
    band = (min(surp) - 0.01, max(surp) + 0.01)
    env = _env(reward=RewardConfig(band=band))
    fail_r, pass_r, outside = [], [], 0
    for s in seeds:
        st = _run(env, _hold(failing), s, sea)
        fail_r.append(_ret(st, env.reward.gamma))
        assert st[-1]["info"]["verdict"]["score"] < 0.75
        st = _run(env, _hold(passing), s, sea)
        pass_r.append(_ret(st, env.reward.gamma))
        m = env.gauges.average("surp_mean")
        outside += not (band[0] <= m <= band[1])
    assert outside >= 50                                      # the passing one is outside the band
    assert np.mean(fail_r) < np.mean(pass_r)


@needs_gym
def test_alternating_scores_lower_than_holding_either_level():
    seeds = range(150)
    low, high = (2, 3, 0, 0), (2, 3, 1, 0)                    # min_p 0.00 against 0.02
    alt = lambda t, o: np.array(low if t % 2 == 0 else high)  # noqa: E731
    env = _env()
    for theme in ("sea", "forest", "city"):
        opts = {"task": f"beat-{theme}-{3 + ['sea', 'forest', 'city'].index(theme)}"}
        r_alt = np.mean([_ret(_run(env, alt, s, opts)) for s in seeds])
        r_low = np.mean([_ret(_run(env, _hold(low), s, opts)) for s in seeds])
        r_high = np.mean([_ret(_run(env, _hold(high), s, opts)) for s in seeds])
        assert r_alt < r_low and r_alt < r_high, (theme, r_alt, r_low, r_high)


@needs_gym
def test_three_versions_alike_score_lower_on_the_set_term():
    from src.ai.sampling import verify
    env = _env()
    cfg = env.reward

    def set_score(actions, seed):
        texts, verdicts = [], []
        for i, a in enumerate(actions):
            st = _run(env, _hold(a), 0, {"task": "chat-city-2", "engine_seed": seed,
                                          "version": (i + 1, len(actions))})
            texts.append(env.text)
            verdicts.append(verify.Verdict(**{k: v for k, v in st[-1]["info"]["verdict"].items()
                                              if k in ("score", "hard_failure")}))
        shares, parts = cfg.set_term(verdicts, verify.verify_set(texts))
        return sum(shares), parts

    same, spread = [], []
    for seed in range(20):
        s, parts = set_score([TODAY, TODAY, TODAY], seed)
        assert parts["twins"] < 0
        same.append(s)
        spread.append(set_score([TODAY, (3, 3, 0, 0), (1, 2, 2, 1)], seed)[0])
    assert np.mean(same) < np.mean(spread)


def test_reward_end_and_parts():
    cfg = RewardConfig(b=0.5)
    v = type("V", (), {"score": 0.9, "hard_failure": False})()
    r, parts = cfg.end(v, length_ratio=1.0, finished=True)
    assert parts == pytest.approx({"verifier": 0.4, "length_band": 0.2, "finished": 0.1,
                                   "hard_failure": 0.0})
    assert r == pytest.approx(0.7)
    r, parts = cfg.end(v, length_ratio=2.0, finished=False, unbroken_loop=True)
    assert parts["length_band"] == 0 and parts["finished"] == 0 and parts["hard_failure"] == -1


def test_reward_from_the_writer():
    cfg = RewardConfig()
    assert cfg.human({"label": "good", "worth": 1.0}) == 1.0
    assert cfg.human({"label": "rambling", "worth": -0.5, "where": "looked_over"}) == -0.5
    assert cfg.human({"label": "good", "worth": 0.5, "where": "looked_over",
                      "all_fine": True}) == 0.5
    assert cfg.human({"label": "chosen", "worth": 1.0, "rewrote": 0.25}) == 0.75
    assert RewardConfig(looked_over_weight=0.5).human(
        {"label": "good", "worth": 1.0, "where": "looked_over"}) == 0.5
    assert cfg.human(None) == 0.0
    assert set(cfg.signals) == set(log.SIGNALS)
    assert cfg.signals_worth(["put_in", "put_in", "go_on"]) == pytest.approx(0.7)
    steps = [{"step": 0, "reward": 0.1}, {"step": 1, "reward": 0.5,
                                          "human": {"label": "good", "worth": 1.0},
                                          "signals": ["said_again"]}]
    got = cfg.episode_return(steps)
    assert got["steps"] == pytest.approx(0.1 + 0.97 * 0.5)
    assert got["total"] == pytest.approx(got["steps"] + 1.0 - 0.3)


def test_reward_for_task_reads_the_baseline():
    data = {"groups": {"chat|box|fast": {"b": 0.82, "band": [0.3, 0.9], "n": 40}}}
    cfg = RewardConfig.for_task("chat", "box", "fast", data)
    assert cfg.b == 0.82 and cfg.band == (0.3, 0.9)
    assert RewardConfig.for_task("beat", "box", "fast", data) == RewardConfig()


def test_reversals_are_counted_within_two_segments():
    h = MoveHistory(2)
    assert h.add((1, 0, 0, 0)) == 0
    assert h.add((0, 0, 0, 0)) == 0
    assert h.add((-1, 0, 0, 0)) == 1                          # back two segments after
    assert h.add((0, 0, 0, 0)) == 0
    assert h.add((0, 0, 0, 0)) == 0
    assert h.add((1, 0, 0, 0)) == 0                           # three later: not a reversal


def test_seconds_over():
    assert rw.seconds_over({"predicted_ms": 2000}, 60, 60.0, 0.25) == pytest.approx(0.75)
    assert rw.seconds_over({"predicted_ms": 1000}, 60, 60.0, 0.25) == 0.0
    assert rw.seconds_over({}, 60, 60.0, 0.25) == 0.0


# ── 4. ends ───────────────────────────────────────────────────────────

@needs_gym
def test_terminated_and_truncated_never_both_and_a_cut_reply_is_truncated():
    from src.ai.sampling.env import Task, TaskSource
    short = Task(id="chat-short", task="chat", prompt="Tell me about the harbour.", length=120,
                 max_tokens=30, theme="sea")
    for per_segment in (True, False):
        env = _env(per_segment=per_segment, tasks=TaskSource([short]))
        steps = _run(env, _hold(TODAY), seed=1)
        last = steps[-1]
        assert last["trunc"] and not last["term"]
        assert env.gauges.tokens <= 30
        assert last["info"]["reward_parts"]["finished"] == 0.0
    env = _env()
    env.action_space.seed(9)
    for ep in range(200):
        for s in _run(env, lambda t, o: env.action_space.sample(), seed=ep):
            assert not (s["term"] and s["trunc"])


@needs_gym
def test_one_step_when_the_engine_cannot_change_settings_within_a_reply():
    env = _env(per_segment=False)
    assert env.segment_tokens is None
    for ep in range(20):
        assert len(_run(env, _hold(TODAY), seed=ep)) == 1
    env = _env(segment_tokens=None)
    assert len(_run(env, _hold(TODAY), seed=0)) == 1


# ── 5. something can be learned ───────────────────────────────────────

@needs_gym
def test_a_tabular_bandit_learns_to_beat_today_on_two_themes():
    """The proof that the environment carries a signal; nothing is kept."""
    import itertools
    arms = list(itertools.product(*[range(n) for n in knobs.SIZES]))
    today_i = arms.index(TODAY)
    env = _env(per_segment=False)
    rng = np.random.default_rng(0)
    chosen, gains = {}, {}
    for theme, task_id in (("sea", "chat-sea-0"), ("forest", "chat-forest-1"),
                           ("city", "chat-city-2")):
        opts = {"task": task_id}
        n = np.zeros(len(arms))
        s = np.zeros(len(arms))
        seed = 0
        for t in range(1200):
            if t < len(arms):
                i = t
            else:
                mean = s / np.maximum(n, 1)
                i = int(np.argmax(mean + 0.6 * np.sqrt(np.log(t + 1) / np.maximum(n, 1))))
            st = _run(env, _hold(arms[i]), seed, {**opts, "engine_seed": int(rng.integers(10**6))})
            seed += 1
            n[i] += 1
            s[i] += _ret(st)
        mean = np.where(n >= 3, s / np.maximum(n, 1), -np.inf)
        best = arms[int(np.argmax(mean))]
        chosen[theme] = best
        held = [10**7 + k for k in range(80)]                 # held-out engine seeds
        r_best = np.mean([_ret(_run(env, _hold(best), 0, {**opts, "engine_seed": k}))
                          for k in held])
        r_today = np.mean([_ret(_run(env, _hold(arms[today_i]), 0, {**opts, "engine_seed": k}))
                           for k in held])
        gains[theme] = r_best - r_today
    better = [t for t, g in gains.items() if g > 0.05]
    assert len(better) >= 2, gains
    assert len({chosen[t] for t in better}) == len(better), chosen  # different best settings


# ── 6. the log ────────────────────────────────────────────────────────

@needs_gym
def test_the_logging_wrappers_lines_read_back_as_the_same_transitions(tmp_path):
    from src.ai.sampling.env import LoggingWrapper
    path = tmp_path / "runs" / "explore.jsonl"
    env = LoggingWrapper(_env(), policy="explore-v1", path=path, set_id="s1")
    kept = []
    rng = np.random.default_rng(3)
    for ep in range(5):
        obs, _ = env.reset(seed=ep)
        while True:
            a = rng.integers(0, knobs.SIZES)
            env.set_propensity(1.0 / 320)
            nobs, r, term, trunc, info = env.step(a)
            kept.append((env.episode, obs, a, r, nobs, term, trunc, info))
            obs = nobs
            if term or trunc:
                break
    got = log.read(path=path)
    assert got.skipped == 0 and len(got) == len(kept) == env.written
    assert not log.log_path().exists()                        # the app's log was not written
    for row, (ep, obs, a, r, nobs, term, trunc, info) in zip(got.steps, kept):
        assert row["episode"] == ep and row["policy"] == "explore-v1"
        assert row["propensity"] == pytest.approx(1.0 / 320)
        assert row["target"] == [int(x) for x in a] and row["applied"] == info["applied"]
        assert np.allclose(row["obs"], obs, atol=1e-6)
        assert np.allclose(row["next_obs"], nobs, atol=1e-6)
        assert row["reward"] == pytest.approx(r, abs=1e-6)
        assert row["terminated"] == term and row["truncated"] == trunc
        assert row["shielded"] == info["shielded"] and row["set"] == "s1"
        assert row["reward_parts"] == pytest.approx(info["reward_parts"], abs=1e-6)
        assert row["obs_version"] == telemetry.OBS_VERSION
    assert set(got.steps[0]) <= log.STEP_KEYS


@needs_gym
def test_the_wrapper_writes_the_apps_log_only_while_the_tick_allows(monkeypatch):
    from src.ai.sampling.env import LoggingWrapper
    env = LoggingWrapper(_env(), policy="today")
    monkeypatch.setattr(log, "_FORCED", False)
    _run(env, _hold(TODAY), seed=0)
    assert env.written == 0 and not log.log_path().exists()
    monkeypatch.setattr(log, "_FORCED", True)
    steps = _run(env, _hold(TODAY), seed=0)
    assert env.written == len(steps) and len(log.read()) == len(steps)


def test_log_write_to_a_scripts_own_file_never_holds_text(tmp_path, monkeypatch):
    monkeypatch.setattr(log, "_FORCED", False)
    path = tmp_path / "own.jsonl"
    assert log.write({"episode": "e1", "step": 0, "task": "chat"}, path=path)
    assert not log.write({"episode": "e1", "task": "a sentence of text"}, path=path)
    assert not log.write({"episode": "e1", "text": "x"}, path=path)
    assert len(log.read(path=path)) == 1
    assert not log.write({"episode": "e1", "step": 0}, path=log.log_path())   # the app's: tick off


# ── 7. the engines ────────────────────────────────────────────────────

def test_the_fake_engine_answers_the_settings():
    e = FakeEngine(per_segment=False)
    req = {"theme": "sea", "length": 100}

    def stats(levels, seeds=range(30)):
        rep, surp, theme = [], [], []
        for s in seeds:
            e.start(req, s)
            seg = e.write(knobs.settings_of(levels, 0.7), 250)
            g = telemetry.Telemetry("chat")
            g.add(seg)
            rep.append(g.last()["rep4"])
            surp.append(g.last()["surp_mean"])
            theme.append(e.verify(req, seg.text, seg.finish_reason).parts["on_theme"])
        return np.mean(rep), np.mean(surp), np.mean(theme)

    cold, hot = stats((0, 3, 0, 0)), stats((4, 3, 0, 0))
    assert cold[0] > hot[0] and cold[1] < hot[1]              # colder: more repetition, less surprise
    pen = stats((2, 3, 0, 3))
    assert pen[0] < stats(TODAY)[0]                           # the penalty lowers repetition
    tight = stats((2, 0, 0, 0))
    assert tight[1] < stats(TODAY)[1]                         # a tight top_p: less surprise
    # the forest's few words are broken by a high penalty
    req = {"theme": "forest", "length": 100}
    assert stats((2, 3, 0, 3))[2] < stats(TODAY)[2]
    # deterministic for a seed; entropies and log-probabilities given
    e.start(req, 3)
    a = e.write(knobs.settings_of(TODAY, 0.7), 250)
    e.start(req, 3)
    b = e.write(knobs.settings_of(TODAY, 0.7), 250)
    assert a == b and len(a.logprobs) == len(a.tokens) == len(a.entropies)


def test_the_themes_have_different_best_settings():
    e = FakeEngine(per_segment=False)
    cands = [TODAY, (0, 3, 0, 0), (1, 0, 3, 0), (4, 3, 0, 3), (4, 1, 1, 2)]
    best = {}
    for theme in ("sea", "forest"):
        req = {"theme": theme, "length": 100}
        means = []
        for lv in cands:
            sc = []
            for s in range(16):
                e.start(req, s)
                seg = e.write(knobs.settings_of(lv, 0.7), 250)
                sc.append(e.verify(req, seg.text, seg.finish_reason).score)
            means.append(np.mean(sc))
        best[theme] = cands[int(np.argmax(means))]
        assert max(means) > means[0] + 0.05                   # today is not the best
    assert best["sea"] != best["forest"]


def test_the_replay_engine_plays_back_in_order():
    seg_a = Segment(text="one two", tokens=["one", "two"], logprobs=[-0.1, -0.2], finished=False,
                    finish_reason="segment", timings={})
    seg_b = Segment(text=" three.", tokens=["three", "."], logprobs=[-0.3, -0.1], finished=True,
                    finish_reason="stop", timings={})
    rec = {"request": {"theme": "sea"}, "segments": [segment_dict(seg_a), segment_dict(seg_b)],
           "applied": [list(TODAY), list(TODAY)], "engine": "mlx"}
    eng = ReplayEngine.from_records([json.loads(json.dumps(rec))])
    eng.start({}, 0)
    assert eng.write(knobs.settings_of(TODAY, 0.7), 48) == seg_a
    assert eng.write(knobs.settings_of((3, 3, 0, 0), 0.7), 48) == seg_b
    assert eng.mismatches == 1                                # it does not answer "what if"
    assert eng.write(knobs.settings_of(TODAY, 0.7), 48).finished
    with pytest.raises(IndexError):
        eng.start({}, 0)


@needs_gym
def test_a_replayed_episode_gives_the_same_steps():
    from src.ai.sampling.env import SamplingEnv
    fake = FakeEngine()
    env = _env(engine=fake)
    steps = _run(env, _hold(TODAY), seed=11)
    task = env.task

    class Recorder(FakeEngine):
        pass
    rec_engine = Recorder()
    segs = []
    orig = rec_engine.write
    rec_engine.write = lambda s, m: segs.append(orig(s, m)) or segs[-1]
    env2 = SamplingEnv(rec_engine)
    _run(env2, _hold(TODAY), seed=11)
    replay = ReplayEngine([Recorded(task.request, segs, [TODAY] * len(segs), "mlx")])
    replay.verify = fake.verify
    env3 = SamplingEnv(replay)
    again = _run(env3, _hold(TODAY), seed=11, options={"task": task})
    assert [s["r"] for s in again] == pytest.approx([s["r"] for s in steps])
    assert env3.text == env.text and replay.mismatches == 0


class _Box:
    """A stand-in for the writer's server."""

    def __init__(self, refuse_logprobs=False):
        self.calls = []
        self.refuse = refuse_logprobs
        self.busy = False
        self.overlap = False

    def __call__(self, url, payload):
        from src.ai import model_server
        if self.busy:
            self.overlap = True
        self.busy = True
        try:
            time.sleep(0.01)
            self.calls.append((url, json.loads(json.dumps(payload))))
            if self.refuse and payload.get("logprobs"):
                raise model_server.ServerError("Server error 400: logprobs", "bad", 400, "")
            timings = {"prompt_n": 2, "cache_n": 60, "prompt_ms": 5.0, "predicted_ms": 100.0,
                       "predicted_per_second": 60.0}
            if url.endswith("/completions") and not url.endswith("chat/completions"):
                n = sum(1 for u, _ in self.calls if u == url)
                text = " the gulls rose" if n == 1 else " over the harbour."
                return {"choices": [{"text": text, "finish_reason": "length" if n == 1 else "stop",
                                     "logprobs": {"content": [{"token": w, "logprob": -0.5}
                                                              for w in text.split()]}}],
                        "timings": timings}
            return {"choices": [{"message": {"content": "A whole reply."}, "finish_reason": "stop",
                                 "logprobs": {"content": [{"token": "A", "logprob": -0.2},
                                                          {"token": " whole", "logprob": -0.3},
                                                          {"token": " reply.", "logprob": -0.1}]}}],
                    "timings": timings}
        finally:
            self.busy = False


def test_the_box_engine_carries_a_reply_on_for_a_qwen_model():
    box = _Box()
    eng = BoxEngine("http://box:4000/v1", "fast", post=box)
    assert eng.per_segment
    eng.start({"messages": [{"role": "user", "content": "Tell me about gulls."}]}, seed=5)
    s1 = eng.write(knobs.settings_of((3, 2, 1, 2), 0.7), 48)
    s2 = eng.write(knobs.settings_of((3, 2, 1, 1), 0.7), 48)
    assert not s1.finished and s1.finish_reason == "segment" and s2.finished
    (u1, p1), (u2, p2) = box.calls
    assert u1 == "http://box:4000/v1/completions"
    assert p1["drop_params"] is True and p1["logprobs"] is True and p1["seed"] == 5
    assert p1["top_p"] == 0.95 and p1["min_p"] == 0.02 and p1["repetition_penalty"] == 1.10
    assert p1["prompt"].endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n")
    assert p2["prompt"].endswith("</think>\n\n the gulls rose")
    assert p2["repetition_penalty"] == 1.05
    assert s1.logprobs == [-0.5] * 3 and s1.timings["cache_share"] == pytest.approx(60 / 62)


def test_the_box_engine_is_one_step_otherwise_and_today_sends_nothing_extra():
    box = _Box()
    eng = BoxEngine("http://box:4000/v1", "coder", post=box)
    assert not eng.per_segment
    assert not BoxEngine("http://box:4000/v1", "fast", thinking=True, post=box).per_segment
    eng.start({"messages": [{"role": "user", "content": "Hi."}]}, seed=1)
    seg = eng.write(knobs.settings_of(TODAY, 0.7), 300)
    assert seg.finished and seg.text == "A whole reply." and seg.logprobs == [-0.2, -0.3, -0.1]
    url, p = box.calls[0]
    assert url.endswith("/chat/completions")
    assert set(p) == {"model", "max_tokens", "temperature", "seed", "logprobs", "messages"}
    assert eng.write(knobs.settings_of(TODAY, 0.7), 300).text == ""   # one reply, one step


def test_the_box_engine_asks_again_without_logprobs_when_refused():
    box = _Box(refuse_logprobs=True)
    eng = BoxEngine("http://box:4000/v1", "coder", post=box)
    eng.start({"prompt": "Hi."}, seed=1)
    seg = eng.write(knobs.settings_of(TODAY, 0.7), 50)
    assert seg.text == "A whole reply." and len(box.calls) == 2
    assert "logprobs" not in box.calls[1][1]


def test_the_box_engine_sends_one_request_at_a_time():
    box = _Box()
    engines = [BoxEngine("http://box:4000/v1", "coder", post=box) for _ in range(4)]

    def go(e):
        e.start({"prompt": "Hi."}, seed=1)
        e.write(knobs.settings_of(TODAY, 0.7), 50)
    threads = [threading.Thread(target=go, args=(e,)) for e in engines]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(box.calls) == 4 and not box.overlap


def test_chatml_writes_the_template():
    got = chatml([{"role": "system", "content": "S"}, {"role": "user", "content": "U"}], "so far")
    assert got == ("<|im_start|>system\nS<|im_end|>\n<|im_start|>user\nU<|im_end|>\n"
                   "<|im_start|>assistant\n<think>\n\n</think>\n\nso far")


class _R:
    def __init__(self, text, token, logprobs, finish=None):
        self.text, self.token, self.logprobs, self.finish_reason = text, token, logprobs, finish
        self.generation_tps, self.prompt_tps, self.prompt_tokens = 50.0, 500.0, 20


def test_the_mlx_engine_holds_the_lock_and_swaps_the_sampler_each_segment():
    from src.ai import device_lock
    made = []
    seen = []

    def make_sampler(temp, top_p, min_p):
        made.append((temp, top_p, min_p))
        return lambda lp: ("sampler", temp)

    def make_processors(repetition_penalty):
        return [lambda toks, logits: logits]

    def stream(model, tokenizer, prompt, max_tokens, sampler, logits_processors):
        lp = np.log(np.array([0.5, 0.25, 0.25]))
        for i in range(10):
            seen.append(sampler(lp))
            logits_processors[0]([], lp)
            yield _R(f" w{i}", i % 3, lp, "stop" if i == 9 else None)

    assert not device_lock.held()
    eng = MlxEngine(object(), object(), stream=stream, make_sampler=make_sampler,
                    make_processors=make_processors)
    eng.start({"prompt": "Write."}, seed=3)
    assert device_lock.held()
    a = eng.write(knobs.settings_of((1, 2, 1, 0), 0.7), 4)
    b = eng.write(knobs.settings_of((2, 2, 1, 2), 0.7), 4)
    c = eng.write(knobs.settings_of((2, 2, 1, 2), 0.7), 4)
    assert a.text == " w0 w1 w2 w3" and not a.finished and a.finish_reason == "segment"
    assert c.finished and c.text == " w8 w9"
    assert made[0] == (0.55, 0.95, 0.02) and made[1] == (0.7, 0.95, 0.02)
    assert seen[:4] == [("sampler", 0.55)] * 4 and seen[4] == ("sampler", 0.7)
    assert a.entropies[0] == pytest.approx(-(0.5 * np.log(0.5) + 0.5 * np.log(0.25)))
    assert a.logprobs[0] == pytest.approx(np.log(0.5))
    assert device_lock.held()                                 # held until close
    eng.close()
    assert not device_lock.held()


# ── 8. kept apart from the app ────────────────────────────────────────

def test_requirements_dev_holds_gymnasium_and_the_apps_does_not():
    dev = (ROOT / "requirements-dev.txt").read_text(encoding="utf-8").lower()
    app = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    assert "gymnasium" in dev and "gymnasium" not in app


def test_no_module_the_app_loads_calls_the_environment_or_the_test_engines():
    for f in (ROOT / "src").rglob("*.py"):
        if f.name in ("env.py", "engines.py"):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        assert "sampling.env" not in text and "sampling import env" not in text, f
        assert "FakeEngine" not in text and "ReplayEngine" not in text, f
    for name in ("reward.py", "engines.py"):
        assert "gymnasium" not in (ROOT / "src" / "ai" / "sampling" / name).read_text(
            encoding="utf-8")


def test_the_apps_modules_import_with_gymnasium_hidden():
    code = (
        "import sys\n"
        "class Block:\n"
        "    def find_spec(self, name, path=None, target=None):\n"
        "        if name.split('.')[0] == 'gymnasium':\n"
        "            raise ImportError(name)\n"
        "sys.meta_path.insert(0, Block())\n"
        "import src.ai.sampling.reward, src.ai.sampling.engines, src.ai.sampling.knobs\n"
        "import src.ai.sampling.telemetry, src.ai.sampling.verify, src.ai.sampling.log\n"
        "import src.ai.sampling.capture, src.ai.sampling.switches, src.ai.sampling.baseline\n"
        "import src.ai.llm_client, src.ai.task_server, src.ai.asking\n"
        "import src.ui.main_window, src.ui.reply_feedback, src.ui.look_over\n"
        "try:\n"
        "    import src.ai.sampling.env\n"
        "    print('env imported')\n"
        "except ImportError:\n"
        "    pass\n"
        "assert 'gymnasium' not in sys.modules\n"
        "print('ok')\n")
    got = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         timeout=300, cwd=str(ROOT),
                         env={**__import__("os").environ, "QT_QPA_PLATFORM": "offscreen"})
    assert got.stdout.strip().endswith("ok"), got.stderr[-3000:]
    assert "env imported" not in got.stdout                   # env.py needs it, and says so


def test_the_mlx_engine_asks_gemma_4_without_thinking():
    got = {}

    class Tok:
        chat_template = "{% if enable_thinking %}<|channel>{% endif %}"

        def apply_chat_template(self, messages, **kw):
            got.update(kw)
            return "PROMPT"

    def stream(model, tokenizer, prompt, **kw):
        got["prompt"] = prompt
        yield _R(" done", 0, np.log(np.array([1.0])), "stop")

    eng = MlxEngine(object(), Tok(), model_id="mlx-community/gemma-4-26b-a4b-it-4bit",
                    stream=stream, make_sampler=lambda **k: None,
                    make_processors=lambda **k: [])
    eng.start({"messages": [{"role": "user", "content": "Hi."}]}, seed=0)
    seg = eng.write(knobs.settings_of(TODAY, 0.7), 10)
    eng.close()
    assert got["enable_thinking"] is False and got["prompt"] == "PROMPT" and seg.finished

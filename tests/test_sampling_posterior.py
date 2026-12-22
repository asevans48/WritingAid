"""``sampling.posterior.LinearPosterior``: the formula tests of T.2b's brief
(built by X.8, which needed the model first). NumPy only; no model, no
fake engine (T.2b adds its own tests on the fake engine).
"""

from __future__ import annotations

import math
import subprocess
import sys

import numpy as np
import pytest

from src.ai.sampling import posterior
from src.ai.sampling.posterior import LinearPosterior


def _data(n=200, d=8, seed=1):
    rng = np.random.default_rng(seed)
    Phi = rng.normal(size=(n, d))
    w = rng.normal(size=d)
    r = Phi @ w + rng.normal(scale=0.3, size=n)
    return Phi, r, w


def test_the_mean_is_ridge_regression_solved_directly():
    Phi, r, _w = _data()
    prior = np.linspace(0.5, 2.0, Phi.shape[1])
    weights = np.random.default_rng(2).uniform(0.2, 1.0, size=len(r))
    post = LinearPosterior(prior).fit(Phi, r, weights)
    direct = np.linalg.solve(np.diag(prior) + (Phi * weights[:, None]).T @ Phi,
                             (Phi * weights[:, None]).T @ r)
    assert np.allclose(post.mean(), direct, atol=1e-9)


def test_the_spread_is_sigma_times_root_psi_a_inverse_psi_by_a_plain_inverse():
    Phi, r, _w = _data()
    post = LinearPosterior(np.ones(Phi.shape[1])).fit(Phi, r)
    psi = np.random.default_rng(3).normal(size=Phi.shape[1])
    plain = math.sqrt(post.sigma2) * math.sqrt(psi @ np.linalg.inv(post.A) @ psi)
    assert post.spread(psi) == pytest.approx(plain, rel=1e-9)
    means, spreads = post.predict_many(np.vstack([psi, psi]))
    assert spreads[0] == pytest.approx(plain, rel=1e-9)
    assert means[0] == pytest.approx(post.predict(psi), rel=1e-9)


def test_one_at_a_time_with_rho_one_equals_fit():
    Phi, r, _w = _data()
    a = LinearPosterior(np.ones(Phi.shape[1]), rho=1.0)
    for phi, y in zip(Phi, r):
        a.update(phi, y)
    b = LinearPosterior(np.ones(Phi.shape[1]), rho=0.999).fit(Phi, r)
    assert np.allclose(a.A, b.A, atol=1e-8) and np.allclose(a.b, b.b, atol=1e-8)
    assert np.allclose(a.mean(), b.mean(), atol=1e-8)
    assert a.sigma2 == pytest.approx(b.sigma2, abs=1e-8)


def test_no_data_means_the_prior_mean_zero_and_sigma_at_its_start():
    post = LinearPosterior(np.ones(5))
    assert np.allclose(post.mean(), 0.0)
    assert post.sigma2 == posterior.SIGMA2_START
    assert post.spread(np.ones(5)) == pytest.approx(0.5 * math.sqrt(5))


def test_the_posterior_alone_follows_a_reversal_and_drifts_back_toward_the_prior():
    rng = np.random.default_rng(4)
    post = LinearPosterior(np.ones(2), rho=0.999)
    for _ in range(3000):
        x = rng.normal(size=2)
        post.update(x, 1.0 * x[0])
    assert post.mean()[0] == pytest.approx(1.0, abs=0.1)
    for _ in range(4000):
        x = rng.normal(size=2)
        post.update(x, -1.0 * x[0])
    assert post.mean()[0] == pytest.approx(-1.0, abs=0.15)
    # No new data (only an uninformative zero vector): back toward the prior, never away.
    before = abs(post.mean()[0])
    for _ in range(2000):
        post.update(np.zeros(2), 0.0)
    after = abs(post.mean()[0])
    assert after <= before


def test_the_posterior_alone_stays_symmetric_and_positive_definite_after_100000_updates():
    rng = np.random.default_rng(5)
    post = LinearPosterior(np.ones(6), rho=0.999)
    X = rng.normal(size=(100_000, 6))
    y = X[:, 0] - X[:, 1] + rng.normal(scale=0.5, size=100_000)
    for x, r in zip(X, y):
        post.update(x, r)
    assert np.allclose(post.A, post.A.T)
    assert np.all(np.linalg.eigvalsh(post.A) > 0)
    assert post.refused == 0 and post.count == 100_000


def test_a_nan_or_infinite_value_is_refused_and_changes_nothing():
    post = LinearPosterior(np.ones(3))
    post.update(np.array([1.0, 0.0, 0.0]), 1.0)
    A, b = post.A.copy(), post.b.copy()
    assert post.update(np.array([1.0, 0.0, 0.0]), float("nan")) is False
    assert post.update(np.array([float("inf"), 0.0, 0.0]), 1.0) is False
    assert post.update(np.array([1.0, 0.0, 0.0]), 1.0, weight=float("nan")) is False
    assert np.array_equal(post.A, A) and np.array_equal(post.b, b)
    assert post.refused == 3 and post.count == 1


def test_kept_and_read_back_the_same_and_another_features_version_is_refused():
    Phi, r, _w = _data(n=50, d=4)
    post = LinearPosterior(np.ones(4), rho=0.999, features_version=3)
    for phi, y in zip(Phi, r):
        post.update(phi, y)
    back = posterior.from_arrays(post.to_arrays(), 3)
    assert back is not None
    assert np.allclose(back.mean(), post.mean()) and back.sigma2 == post.sigma2
    assert back.count == post.count
    assert posterior.from_arrays(post.to_arrays(), 4) is None


def test_select_prefers_the_prior_that_fits_held_out_data():
    Phi, r, _w = _data(n=300, d=6)
    best, scores = posterior.select(Phi, r, grid=(0.3, 1.0, 3.0, 1e4))
    assert set(scores) == {0.3, 1.0, 3.0, 1e4}
    assert best != 1e4                     # a prior that pins every weight to 0 fits worst


def test_the_report_names_the_largest_weights():
    Phi, r, w = _data(n=300, d=4)
    post = LinearPosterior(np.ones(4)).fit(Phi, r)
    text = posterior.report(post, ["a", "b", "c", "d"], top=2)
    biggest = ["a", "b", "c", "d"][int(np.argmax(np.abs(post.mean())))]
    assert text.splitlines()[1].strip().startswith(biggest)


def test_the_module_imports_with_torch_sklearn_and_gymnasium_hidden():
    code = ("import sys\n"
            "class Block:\n"
            "    def find_spec(self, name, path=None, target=None):\n"
            "        if name.split('.')[0] in ('torch', 'sklearn', 'gymnasium'):\n"
            "            raise ImportError(name)\n"
            "sys.meta_path.insert(0, Block())\n"
            "import src.ai.sampling.posterior, src.ai.retrieval.tune\n"
            "print('ok')\n")
    got = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         timeout=120)
    assert got.stdout.strip().endswith("ok"), got.stderr[-2000:]


# ══ T.2b: the features, the two heads and the choice ══════════════════
#
# NumPy and the fake engine only. The fake-engine tests need Gymnasium
# (the environment computes the reward's end parts) and are skipped, with
# the reason, when it is missing.

import time
from pathlib import Path

from src.ai.sampling import features, knobs, policy, telemetry
from src.ai.sampling.policy import Fixed, LinearPolicy, Model

try:
    import gymnasium                                          # noqa: F401
    HAVE_GYM = True
except ImportError:                                           # pragma: no cover
    HAVE_GYM = False

needs_gym = pytest.mark.skipif(
    not HAVE_GYM, reason="Gymnasium is not installed: venv/bin/pip install -r requirements-dev.txt")

TODAY = knobs.TODAY_LEVELS


def _ctx(task="chat", length=200, engine="box"):
    return features.context({"task": task, "max_tokens": length,
                             "prompt": "an invented request of a few words"}, engine=engine)


def _filled(n=400, seed=0, tasks=("chat",), gain=None):
    """A model with ``n`` episodes spread over every action and the given
    tasks; the reward is ``gain(levels)`` plus noise (0 when not given)."""
    rng = np.random.default_rng(seed)
    m = Model()
    for e in range(n):
        t = tasks[e % len(tasks)]
        a = features.ALL[int(rng.integers(len(features.ALL)))]
        r = (gain(t, a) if gain else 0.0) + rng.normal(scale=0.2)
        m.observe(_ctx(t), a, verifier=r)
    return m


# ── the features ──────────────────────────────────────────────────────

def test_the_features_as_built_sizes_names_and_zero_for_today():
    assert features.CONTEXT_DIM == 14
    assert features.MAIN_DIM == 13 and features.PAIR_DIM == 36
    # version 2 (T.3): each level times the prompt's length, 13 more
    assert features.ACTION_DIM == 13 + 13 * 6 + 13 + 36 + 36 * 6 + 13 == 369
    assert features.DIM == len(features.NAMES) == 383
    assert features.FEATURES_VERSION == 2
    assert len(set(features.NAMES)) == features.DIM
    assert len(features.ALL) == 320 and features.ALL[features.TODAY_INDEX] == TODAY
    for task in knobs.TASKS:
        c = _ctx(task)
        U = features.action_matrix(c)
        assert U.shape == (320, features.ACTION_DIM)
        assert not U[features.TODAY_INDEX].any()                 # today is all zeros
        assert all(U[k].any() for k in range(320) if k != features.TODAY_INDEX)
        for k in (0, 17, 160, 319):
            assert np.array_equal(U[k], features.action_part(c, features.ALL[k]))
        x = features.phi(c, features.ALL[5])
        assert np.array_equal(x[:features.CONTEXT_DIM], c) and x.size == features.DIM
    assert features.prior()[:14].tolist() == [0.01] * 14
    assert set(features.prior()[14:].tolist()) == {1.0}


def test_the_context_from_a_task_an_observation_a_log_row_and_none():
    c = _ctx("beat", length=300, engine="mlx")
    assert c[0] == 1.0 and features.task_of(c) == "beat"
    assert c[features.CONTEXT_NAMES.index("task=beat")] == 1.0
    assert c[features.CONTEXT_NAMES.index("engine=box")] == 0.0
    assert c[features.CONTEXT_NAMES.index("log_length")] == pytest.approx(
        (math.log1p(300) - features.LENGTH_CENTRE) / features.LENGTH_SCALE)
    g = telemetry.Telemetry("beat", max_tokens=300, prompt="an invented request of a few words",
                            engine="mlx")
    obs = g.obs()
    assert np.allclose(features.context(obs), c, atol=1e-6)
    assert np.allclose(features.context({"obs": obs.tolist(), "engine": "mlx"}), c, atol=1e-6)
    assert np.allclose(features.context(g.values()), c)
    unknown = features.context({"task": "critique", "max_tokens": 50})
    assert features.task_of(unknown) is None
    with pytest.raises(ValueError):
        features.context([0.0] * 5)


def test_neighbours_are_one_level_away_in_one_setting_on_the_grid():
    for a in features.ALL:
        near = features.neighbours(a)
        assert len(near) == len(set(near))
        for n in near:
            diff = [abs(x - y) for x, y in zip(a, n)]
            assert sorted(diff) == [0, 0, 0, 1]
            knobs.check_levels(n)
    assert len(features.neighbours(TODAY)) == 5      # temperature ±1, top_p −1, min_p +1, rep +1
    assert features.describe(TODAY) == "today"


# ── the formulas, with the real features ──────────────────────────────

def test_gain_and_spread_are_the_brief_formulas_by_a_plain_inverse():
    m = _filled(300, tasks=("chat", "beat"), gain=lambda t, a: 0.1 * (a[0] - 2))
    c = _ctx("chat")
    gain, spread = m.gains(c)
    U = features.action_matrix(c)
    A = m.verifier.A
    w = np.linalg.solve(A, m.verifier.b)                       # ridge, solved directly
    S = np.linalg.inv(A)[14:, 14:]
    for k in (3, 77, 250):
        u = U[k]
        assert gain[k] == pytest.approx(u @ w[14:], abs=1e-9)
        assert spread[k] == pytest.approx(math.sqrt(m.verifier.sigma2 * (u @ S @ u)), rel=1e-9)
    assert gain[features.TODAY_INDEX] == 0.0 and spread[features.TODAY_INDEX] == 0.0


def test_model_fit_equals_observing_in_order():
    rng = np.random.default_rng(8)
    C = [_ctx(("chat", "beat")[i % 2]) for i in range(120)]
    L = [features.ALL[int(rng.integers(320))] for _ in range(120)]
    r = rng.normal(size=120)
    a = Model(rho=policy.RHO_APP)
    assert a.fit(C, L, r) == 120 and a.verifier.rho == policy.RHO_APP
    b = Model()
    for c, lv, y in zip(C, L, r):
        b.observe(c, lv, verifier=y)
    assert np.allclose(a.verifier.mean(), b.verifier.mean(), atol=1e-10)
    assert np.array_equal(a.seen, b.seen)


def test_one_episode_at_a_time_equals_fit_with_the_real_features():
    rng = np.random.default_rng(7)
    rows = [features.phi(_ctx(("chat", "beat")[i % 2]), features.ALL[int(rng.integers(320))])
            for i in range(300)]
    Phi = np.vstack(rows)
    r = rng.normal(size=300)
    a = LinearPosterior(features.prior())
    for x, y in zip(Phi, r):
        a.update(x, y)
    b = LinearPosterior(features.prior(), rho=policy.RHO_APP).fit(Phi, r)
    assert np.allclose(a.A, b.A, atol=1e-8) and np.allclose(a.mean(), b.mean(), atol=1e-8)


# ── the choice ────────────────────────────────────────────────────────

def test_no_data_means_today_for_every_context_with_probability_one_and_gain_zero():
    pol = LinearPolicy(Model())
    for task in knobs.TASKS:
        for engine in ("box", "mlx"):
            for length in (30, 300, 3000):
                ch = pol.act(_ctx(task, length, engine))
                assert ch == policy.Choice(TODAY, 1.0, 0.0, 0.0, False)
    # every action allowed changes nothing: none beats today at the low end
    assert pol.act(_ctx(), allowed=np.ones(320, bool)).levels == TODAY
    assert pol.act(features.context({"task": "critique"})).levels == TODAY   # an exact task


def test_an_action_must_beat_today_at_the_low_end():
    a = (4, 0, 3, 3)
    rng = np.random.default_rng(3)
    m = Model()
    c = _ctx("chat")
    for _ in range(600):
        m.observe(c, TODAY, verifier=rng.normal(scale=0.15))
    for _ in range(3):                                            # three lucky episodes
        m.observe(c, a, verifier=0.6)
    pol = LinearPolicy(m)
    assert pol.act(c).levels == TODAY
    for _ in range(197):                                          # two hundred in all
        m.observe(c, a, verifier=0.3 + rng.normal(scale=0.15))
    ch = pol.act(c)
    assert ch.levels == a and ch.gain - ch.spread > 0 and ch.probability == 1.0


def test_the_spread_shrinks_only_where_there_is_data():
    m = Model()
    c = _ctx("chat")
    seen, unseen = (3, 3, 0, 0), (4, 3, 0, 0)
    _g, before = m.gains(c)
    U = features.action_matrix(c)
    q_unseen = U[features.index_of(unseen)] @ m.verifier.cov()[14:, 14:] @ U[features.index_of(unseen)]
    rng = np.random.default_rng(1)
    for k in range(500):                       # half at today: the gain is against today
        m.observe(c, seen if k % 2 else TODAY, verifier=rng.normal(scale=0.2))
    _g, after = m.gains(c)
    i, j = features.index_of(seen), features.index_of(unseen)
    assert after[i] < 0.2 * before[i]
    q_after = U[j] @ m.verifier.cov()[14:, 14:] @ U[j]
    assert q_after == pytest.approx(q_unseen, rel=1e-9)          # nothing learned about it
    assert after[j] == pytest.approx(before[j] * math.sqrt(m.verifier.sigma2 / 0.25), rel=1e-9)


def test_shared_structure_finds_the_best_temperature_from_fewer_episodes_than_actions():
    worth = {0: -0.3, 1: -0.1, 2: 0.0, 3: 0.3, 4: 0.1}           # only temperature matters
    for seed in range(5):
        m = _filled(300, seed=seed, gain=lambda t, a: worth[a[0]])
        ch = LinearPolicy(m).act(_ctx("chat"))
        assert ch.levels[0] == 3, (seed, ch)
        assert ch.gain > 0.15


def test_forgetting_follows_a_reversal_and_drifts_back_toward_the_prior():
    m = Model(rho=policy.RHO_APP)
    c = _ctx("chat")
    a = (3, 3, 0, 0)
    i = features.index_of(a)
    rng = np.random.default_rng(2)
    for k in range(3000):
        lv = a if k % 2 else TODAY
        m.observe(c, lv, verifier=(0.5 if lv == a else 0.0) + rng.normal(scale=0.1))
    assert m.gains(c)[0][i] == pytest.approx(0.5, abs=0.1)
    for k in range(3000):
        lv = a if k % 2 else TODAY
        m.observe(c, lv, verifier=(-0.5 if lv == a else 0.0) + rng.normal(scale=0.1))
    assert m.gains(c)[0][i] == pytest.approx(-0.5, abs=0.1)
    last = start = abs(m.gains(c)[0][i])
    for k in range(5):                                            # time passing, no new data
        for _ in range(400):
            m.verifier.update(np.zeros(features.DIM), 0.0)
        now = abs(m.gains(c)[0][i])
        assert now <= last + 1e-12
        last = now
    assert last < start


def test_a_stays_symmetric_and_positive_definite_after_20000_updates():
    # 20,000 updates (S.14 (c), the writer, 20 Dec): the learner forgets at
    # 0.999 an update, so this is twenty times its memory; 100,000 took 120 s.
    rng = np.random.default_rng(11)
    post = LinearPosterior(features.prior(), rho=policy.RHO_APP)
    ctxs = [_ctx(t, L, e) for t in knobs.TASKS for L in (60, 600) for e in ("box", "mlx")]
    mats = [np.hstack([np.tile(c, (320, 1)), features.action_matrix(c)]) for c in ctxs]
    for _ in range(20_000):
        x = mats[int(rng.integers(len(mats)))][int(rng.integers(320))]
        post.update(x, float(rng.normal()))
    assert np.allclose(post.A, post.A.T)
    assert np.all(np.linalg.eigvalsh(post.A) > 0)
    assert post.refused == 0 and post.count == 20_000


def test_the_human_head_counts_only_where_it_has_answers():
    gain = lambda t, a: 0.3 if a == (3, 3, 0, 0) else 0.0
    m = Model()
    rng = np.random.default_rng(4)
    for t in ("chat", "beat"):
        for k in range(400):
            a = (3, 3, 0, 0) if k % 2 else TODAY
            m.observe(_ctx(t), a, verifier=gain(t, a) + rng.normal(scale=0.1))
    pol = LinearPolicy(m)
    chat, beat = _ctx("chat"), _ctx("beat")
    v_chat, v_beat = pol.act(chat), pol.act(beat)
    assert v_chat.levels == v_beat.levels == (3, 3, 0, 0)
    g0, s0 = m.gains(chat)
    # Fewer answers than HUMAN_MIN: the verifier head's choice alone, exactly.
    for k in range(policy.HUMAN_MIN - 1):
        a = (3, 3, 0, 0) if k % 2 else TODAY
        m.observe(chat, a, human=-0.5 if a != TODAY else 1.0, label="flat" if a != TODAY else "good")
    g1, s1 = m.gains(chat)
    assert np.array_equal(g0, g1) and np.array_equal(s0, s1)
    # Enough answers, all against the change: the chat goes back; the beat does not move.
    for k in range(60):
        a = (3, 3, 0, 0) if k % 2 else TODAY
        m.observe(chat, a, human=-0.5 if a != TODAY else 1.0, label="flat" if a != TODAY else "good")
    assert m.uses_human(chat) and not m.uses_human(beat)
    assert pol.act(chat).levels != (3, 3, 0, 0)
    assert pol.act(beat) == v_beat
    w = m.complaint_weights()                                     # report only
    assert set(w) == set(policy.COMPLAINTS)
    assert w["flat"][14:] @ features.action_part(chat, (3, 3, 0, 0)) > 0.5


def test_exploration_rate_neighbours_envelope_and_probability():
    m = _filled(1200, tasks=("chat", "beat"),
                gain=lambda t, a: 0.3 if a[0] == 3 else 0.0)
    pol = LinearPolicy(m, seed=5)
    for task, eps in (("beat", policy.EPSILON), ("chat", policy.EPSILON_CHAT)):
        c = _ctx(task)
        base = pol.act(c)
        assert base.levels[0] == 3
        _g, spread = m.gains(c)
        widest = max(features.neighbours(base.levels), key=lambda n: spread[features.index_of(n)])
        n, tried = 20_000, 0
        for _ in range(n):
            ch = pol.act(c, explore=True)
            knobs.check_levels(ch.levels)                         # inside the envelope
            if ch.explored:
                tried += 1
                assert ch.probability == pytest.approx(eps)
                assert ch.levels == widest
                assert sorted(abs(x - y) for x, y in zip(ch.levels, base.levels)) == [0, 0, 0, 1]
            else:
                assert ch.levels == base.levels and ch.probability == pytest.approx(1 - eps)
        sd = math.sqrt(eps * (1 - eps) / n)
        assert abs(tried / n - eps) < 4 * sd
    assert pol.act(_ctx("beat"), explore=False).probability == 1.0


def test_a_nan_reward_is_refused_and_changes_nothing():
    m = _filled(50)
    before = {k: v.copy() for k, v in m.to_arrays().items()}
    c = _ctx("chat")
    assert m.observe(c, (3, 3, 0, 0), verifier=float("nan")) is False
    assert m.observe(c, (3, 3, 0, 0), verifier=0.1, human=float("inf")) is False
    bad = c.copy()
    bad[3] = float("nan")
    assert m.observe(bad, (3, 3, 0, 0), verifier=0.1) is False
    assert m.observe(c, (9, 9, 9, 9), verifier=0.1) is False
    after = m.to_arrays()
    for k in before:
        if k != "settings":                                       # holds the refused count
            assert np.array_equal(before[k], after[k]), k
    assert m.refused == 4


def test_saved_and_loaded_gives_the_same_choices_and_another_version_gives_fixed(tmp_path):
    m = _filled(900, tasks=("chat", "beat", "rephrase"),
                gain=lambda t, a: 0.2 * (a[0] == 4) - 0.1 * (a[3] == 3))
    m.observe(_ctx("chat"), (4, 3, 0, 0), human=1.0, label="good")
    pol = LinearPolicy(m)
    path = tmp_path / "policies" / "sampling_policy.npz"
    assert policy.save(pol, path, run="fake-test-run") and path.exists()
    assert not list(path.parent.glob("*.tmp"))                    # swapped in, nothing left
    back = policy.Policy.load(path)
    assert isinstance(back, LinearPolicy)
    for task in ("chat", "beat", "rephrase", "revise"):
        c = _ctx(task)
        assert back.act(c) == pol.act(c)
        assert back.unsure(c) == pytest.approx(pol.unsure(c))
    assert back.model.answers.tolist() == m.answers.tolist()
    assert back.run == "fake-test-run"
    with np.load(path) as z:
        arrays = {k: z[k] for k in z.files}
    for key in ("features_version", "obs_version"):
        other = dict(arrays)
        other[key] = np.array([int(arrays[key][0]) + 1])
        p = tmp_path / f"{key}.npz"
        np.savez(p, **other)
        assert isinstance(policy.Policy.load(p), Fixed)
    assert isinstance(policy.Policy.load(tmp_path / "missing.npz"), Fixed)
    (tmp_path / "junk.npz").write_bytes(b"not a policy")
    assert isinstance(policy.Policy.load(tmp_path / "junk.npz"), Fixed)
    f = Fixed()
    assert f.act(_ctx(), explore=True) == policy.Choice(TODAY, 1.0, 0.0, 0.0, False)
    assert f.unsure(_ctx()) == 0.0


def test_unsure_is_the_largest_spread_among_the_best_three():
    m = _filled(600, tasks=("chat",), gain=lambda t, a: 0.2 * (a[0] == 3))
    pol = LinearPolicy(m)
    c = _ctx("chat")
    score, _g, spread = pol.scores(c)
    top = np.argsort(-score, kind="stable")[:3]
    assert pol.unsure(c) == pytest.approx(float(spread[top].max()))
    assert pol.unsure(features.context({"task": "critique"})) == 0.0
    # where it has seen less, it is less sure
    assert LinearPolicy(Model()).unsure(c) > pol.unsure(c)


def test_act_takes_under_2_ms_and_update_under_5_ms():
    m = _filled(500, tasks=("chat", "beat"))
    pol = LinearPolicy(m, seed=1)
    c = _ctx("chat")
    rng = np.random.default_rng(0)
    acts, updates = [], []
    for _ in range(200):
        t = time.perf_counter()
        m.observe(c, features.ALL[int(rng.integers(320))], verifier=float(rng.normal()),
                  human=1.0, label="good")                       # both heads at once
        updates.append(time.perf_counter() - t)
        t = time.perf_counter()
        pol.act(c, explore=True)
        acts.append(time.perf_counter() - t)
    assert float(np.median(acts)) < 0.002, np.median(acts)
    assert float(np.median(updates)) < 0.005, np.median(updates)


def test_episodes_from_logged_steps_and_learn():
    obs = telemetry.Telemetry("chat", max_tokens=200, prompt="an invented ask",
                              engine="box").obs().tolist()
    rows = [
        {"episode": "e1", "step": 0, "engine": "box", "task": "chat", "obs": obs,
         "applied": [3, 3, 0, 0], "terminated": False, "truncated": False,
         "reward_parts": {"potential": 0.1}},
        {"episode": "e1", "step": 1, "engine": "box", "task": "chat", "obs": obs,
         "applied": [4, 3, 0, 0], "terminated": True, "truncated": False,
         "reward_parts": {"potential": -0.1, "moves": -0.02, "verifier": 0.3,
                          "length_band": 0.2, "finished": 0.1, "hard_failure": 0.0},
         "human": {"label": "rambling", "worth": -0.5, "where": "looked_over"}},
        {"episode": "e2", "step": 0, "engine": "box", "task": "chat", "obs": obs,
         "applied": [2, 3, 0, 0], "terminated": False, "truncated": True,
         "reward_parts": {"verifier": -0.1, "hard_failure": -1.0},
         "human": {"label": "good", "worth": 0.5, "where": "looked_over", "all_fine": True}},
        {"episode": "e3", "step": 0, "obs": [1, 2], "applied": [2, 3, 0, 0]},   # unreadable
    ]
    eps = policy.episodes(rows)
    assert [e["episode"] for e in eps] == ["e1", "e2"]
    e1, e2 = eps
    assert e1["levels"] == (3, 3, 0, 0)                            # the first step's: one decision
    assert e1["verifier"] == pytest.approx(0.6)                   # the end parts only
    assert e1["human"] == pytest.approx(-0.5) and e1["label"] == "rambling"
    assert e2["verifier"] == pytest.approx(-1.1)
    assert e2["human"] == pytest.approx(0.5) and e2["label"] == "good"
    assert features.task_of(e1["c"]) == "chat"
    m = Model()
    assert m.learn(rows) == 2
    assert m.verifier.count == 2 and m.human.count == 2
    assert m.answers[knobs.TASKS.index("chat")] == 2


def test_the_report_names_weights_and_each_familys_choice():
    m = _filled(900, tasks=("chat", "beat", "rephrase"),
                gain=lambda t, a: 0.3 * (a[0] == 3))
    m.observe(_ctx("chat"), (3, 3, 0, 0), human=-0.5, label="flat")
    text = policy.report(m)
    assert "The verifier head:" in text and "The human head (1 answers):" in text
    for t in knobs.TASKS:
        assert f"  {t}" in text
    assert "temp+0.15" in text and "of 320 allowed" in text
    assert "complaint flat (report only)" in text
    assert "today" in text                                       # a family with no data stays


def test_select_chooses_a_prior_strength_on_the_real_features():
    rng = np.random.default_rng(9)
    Phi = np.vstack([features.phi(_ctx(("chat", "beat")[i % 2]),
                                  features.ALL[int(rng.integers(320))]) for i in range(400)])
    r = 0.3 * Phi[:, features.NAMES.index("temp+0.15")] + rng.normal(scale=0.2, size=400)
    best, scores = posterior.select(Phi, r, grid=(0.3, 1.0, 3.0), prior=features.prior(),
                                    features_version=features.FEATURES_VERSION)
    assert best in (0.3, 1.0, 3.0) and set(scores) == {0.3, 1.0, 3.0}


def test_the_three_modules_import_with_torch_sklearn_and_gymnasium_hidden():
    code = ("import sys\n"
            "class Block:\n"
            "    def find_spec(self, name, path=None, target=None):\n"
            "        if name.split('.')[0] in ('torch', 'sklearn', 'gymnasium'):\n"
            "            raise ImportError(name)\n"
            "sys.meta_path.insert(0, Block())\n"
            "import src.ai.sampling.features, src.ai.sampling.posterior, src.ai.sampling.policy\n"
            "from src.ai.sampling import policy\n"
            "print(policy.LinearPolicy().act(policy.standard_context('chat')).levels)\n"
            "print('ok')\n")
    got = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         timeout=120, cwd=str(Path(__file__).resolve().parent.parent))
    assert got.stdout.strip().endswith("ok"), got.stderr[-2000:]
    assert "(2, 3, 0, 0)" in got.stdout


def test_nothing_in_the_app_calls_the_new_modules_yet():
    root = Path(__file__).resolve().parent.parent / "src"
    for p in root.rglob("*.py"):
        if p.parent.name == "sampling":
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        assert "sampling.policy" not in text and "sampling.features" not in text, p


# ── on the fake engine ────────────────────────────────────────────────

#: Each family is given one theme, because the observation holds no theme
#: and the context could not tell them apart otherwise (T.2's note).
def _fake_tasks():
    from src.ai.sampling.env import Task
    return [
        Task(id="chat-sea", task="chat", theme="sea", length=100, max_tokens=200,
             prompt="Tell me what a harbour sounds like at dawn, in a short paragraph."),
        Task(id="beat-forest", task="beat", theme="forest", length=120, max_tokens=240,
             prompt="Write the beat where the owl is heard before it is seen."),
        Task(id="rephrase-city", task="rephrase", theme="city", length=70, max_tokens=140,
             prompt="Say again, more plainly: the bell rang over the crowd."),
    ]


class _Fake:
    def __init__(self):
        from src.ai.sampling.engines import FakeEngine
        from src.ai.sampling.env import SamplingEnv, TaskSource
        self.tasks = _fake_tasks()
        self.env = SamplingEnv(FakeEngine(per_segment=False), TaskSource(self.tasks))

    def episode(self, task, levels, seed):
        obs, _ = self.env.reset(seed=0, options={"task": task.id, "engine_seed": int(seed)})
        _o, _r, _term, _trunc, info = self.env.step(np.array(levels))
        parts = info["reward_parts"]
        return obs, sum(parts[k] for k in policy.END_PARTS)


@pytest.fixture(scope="module")
def fake_model():
    fake = _Fake()
    rng = np.random.default_rng(0)
    m = Model()
    for e in range(3000):                                         # 1,000 a family, at random
        task = fake.tasks[e % 3]
        a = features.ALL[int(rng.integers(320))]
        obs, r = fake.episode(task, a, int(rng.integers(10 ** 9)))
        m.observe(features.context(obs), a, verifier=r)
    return fake, m


@needs_gym
def test_a_tasks_context_is_the_one_its_episode_starts_with():
    fake = _Fake()
    for task in fake.tasks:
        obs, _ = fake.env.reset(seed=0, options={"task": task.id})
        assert np.allclose(features.context(obs), features.context(task), atol=1e-6)


@needs_gym
def test_on_the_fake_engine_the_interval_is_honest(fake_model):
    """Between 85% and 99% of held-out gains lie within two spreads. The
    held-out gain is measured from 100 paired engine seeds, so its own
    standard error is counted with the spread."""
    fake, m = fake_model
    rng = np.random.default_rng(5)
    inside = total = 0
    seeds = [10 ** 8 + k for k in range(100)]
    for task in fake.tasks:
        c = features.context(task)
        gain, spread = m.gains(c)
        today = np.array([fake.episode(task, TODAY, s)[1] for s in seeds])
        for k in rng.choice(320, 30, replace=False):
            d = np.array([fake.episode(task, features.ALL[k], s)[1] for s in seeds]) - today
            true, se = d.mean(), d.std(ddof=1) / math.sqrt(len(seeds))
            total += 1
            inside += abs(gain[k] - true) <= 2 * math.hypot(spread[k], se)
    share = inside / total
    assert 0.85 <= share <= 0.99, share


@needs_gym
def test_on_the_fake_engine_the_choice_beats_today_where_it_should(fake_model):
    fake, m = fake_model
    pol = LinearPolicy(m)
    seeds = [10 ** 7 + k for k in range(80)]
    got = {}
    for task in fake.tasks:
        ch = pol.act(features.context(task))
        g = np.mean([fake.episode(task, ch.levels, s)[1] - fake.episode(task, TODAY, s)[1]
                     for s in seeds])
        got[task.theme] = (ch.levels, g)
    assert got["sea"][1] > 0.1 and got["forest"][1] > 0.1, got
    assert got["sea"][0][0] > 2 and got["forest"][0][0] < 2, got    # opposite temperatures
    assert got["city"][1] > -0.05, got                            # no harm where today is right

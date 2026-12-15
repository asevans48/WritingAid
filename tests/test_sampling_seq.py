"""T.4: the per-segment policy. The fake engines and stand-ins only; every
text is invented; every file is a scratch one. No model is run."""

from __future__ import annotations

import math
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from src.ai.sampling import knobs, log, seq, telemetry
from src.ai.sampling.telemetry import Segment

ROOT = Path(__file__).resolve().parent.parent


def _obs(levels=(2, 3, 0, 0), moves=(0, 0, 0, 0), task="chat", rep_text="", segs=1):
    g = telemetry.Telemetry(task, max_tokens=600, prompt="tell me about the harbour", engine="mlx")
    for _ in range(segs):
        g.add(Segment(text=rep_text or "a quiet harbour with gulls and old boats tied up",
                      logprobs=[-0.5] * 10), applied=levels, moves=moves, dwell=(0,) * 4)
    return g.obs()


def _open_support(n=1000):
    sup = seq.Support(n_min=20)
    sup.counts[:] = n
    return sup


# ── the moves ─────────────────────────────────────────────────────────

def test_81_moves_and_masks_at_edges_and_in_the_dwell():
    assert len(seq.MOVES) == 81 and seq.MOVES[seq.HOLD_INDEX] == (0, 0, 0, 0)
    m = seq.move_mask((2, 3, 0, 0), (False,) * 4)
    assert m.sum() == 3 * 2 * 2 * 2                          # top_p at the top, min_p and penalty at 0
    mv = np.asarray(seq.MOVES)
    assert not m[(mv[:, 1] == 1)].any() and not m[(mv[:, 3] == -1)].any()
    d = seq.move_mask((2, 1, 1, 1), (True, False, False, True))   # temperature and penalty dwell
    assert not d[mv[:, 0] != 0].any() and not d[mv[:, 3] != 0].any() and d[seq.HOLD_INDEX]
    assert seq.levels_of(_obs((4, 0, 3, 2))) == (4, 0, 3, 2)
    assert seq.dwelling(_obs(moves=(1, 0, 0, -1))) == (True, False, False, True)
    assert seq.target_of((2, 3, 0, 0), (1, -1, 0, 1)) == (3, 2, 0, 1)
    assert seq.move_of((4, 3, 0, 0), (2, 3, 1, 0)) == (1, 0, -1, 0)


def test_the_move_part_is_zero_for_hold_and_the_fast_q_matches():
    o = _obs()
    U = seq.move_part(o)
    assert U.shape == (81, seq.MOVE_DIM) and not U[seq.HOLD_INDEX].any()
    wm = np.random.default_rng(1).normal(size=seq.MOVE_DIM)
    G, T, LV = seq._parts(o[None, :], None)
    assert np.allclose(seq._q_moves(G, T, LV, wm)[0], U @ wm)
    assert len(seq.NAMES) == seq.DIM == seq.STATE_DIM + seq.MOVE_DIM + 1


# ── the fitted-Q target, worked by hand ───────────────────────────────

def test_fitted_q_target_on_three_transitions_by_hand():
    """Q(s', m) = 1.0 + 0.5 · [m raises the penalty]: the best next value
    is 1.5 where the penalty may rise and 1.0 at its top. No bootstrap
    past ``terminated``; a bootstrap through ``truncated``."""
    fqi = seq.LinearFQI(gamma=0.97)
    fqi.support = _open_support()
    fqi.w = np.zeros(seq.DIM)
    fqi.w[seq.NAMES.index("const")] = 1.0
    fqi.w[seq.NAMES.index("repetition_penalty:up")] = 0.5
    s = _obs()
    nxt = [_obs((2, 3, 0, 0)), _obs((2, 3, 0, 1)), _obs((2, 3, 0, 3))]
    data = seq.Transitions(
        obs=np.vstack([s, s, s]), move=np.array([seq.HOLD_INDEX] * 3),
        reward=np.array([0.10, -0.20, 0.30]), next_obs=np.vstack(nxt),
        terminated=np.array([False, True, False]), truncated=np.array([False, False, True]),
        shielded=np.array([False, False, False]))
    want = [0.10 + 0.97 * 1.5, -0.20, 0.30 + 0.97 * 1.0]
    assert np.allclose(fqi.targets(data), want)
    # a dwelling penalty may not rise: its best next value is 1.0
    data.next_obs[0] = _obs((2, 3, 0, 1), moves=(0, 0, 0, 1))
    assert math.isclose(float(fqi.targets(data)[0]), 0.10 + 0.97 * 1.0)


def test_iql_losses_on_a_batch_by_hand():
    from src.ai.sampling import offline_seq as osq
    batch = dict(q1=[1.0, 2.0, 0.5], q2=[1.2, 1.8, 0.4], q_target_min=[1.0, 1.8, 0.4],
                 v=[0.8, 2.0, 0.4], v_next=[1.0, 1.0, 1.0], logp=[-1.0, -2.0, -0.5],
                 r=[0.0, 1.0, 0.5], terminated=[0.0, 1.0, 0.0])
    got = osq.iql_losses(**batch, gamma=0.5, tau=0.7, beta=1.0)
    # Eq. 5: u = [0.2, −0.2, 0] → [0.7·0.04, 0.3·0.04, 0]
    assert math.isclose(got["v"], (0.028 + 0.012) / 3, rel_tol=1e-9)
    # Eq. 6: targets [0.5, 1.0, 1.0]
    assert math.isclose(got["q"], (0.25 + 1 + 0.25) / 3 + (0.49 + 0.64 + 0.36) / 3, rel_tol=1e-9)
    # Eq. 7 (as a loss): −mean(exp(β u) · log π)
    want = (math.exp(0.2) * 1.0 + math.exp(-0.2) * 2.0 + 0.5) / 3
    assert math.isclose(got["pi"], want, rel_tol=1e-9)
    big = osq.iql_losses(**dict(batch, q_target_min=[100.0, 1.8, 0.4]), gamma=0.5, tau=0.7,
                         beta=1.0)
    assert math.isclose(big["pi"], (100.0 * 1.0 + math.exp(-0.2) * 2.0 + 0.5) / 3)  # clipped at 100
    assert np.allclose(osq.expectile_loss(np.array([-2.0, 2.0]), 0.9), [0.4, 3.6])
    torch = pytest.importorskip("torch")
    t = {k: torch.tensor(v, dtype=torch.float32) for k, v in batch.items()}
    tg = osq.iql_losses(**t, gamma=0.5, tau=0.7, beta=1.0)
    for k in ("v", "q", "pi"):
        assert math.isclose(float(tg[k]), got[k], rel_tol=1e-5)


# ── the policy ────────────────────────────────────────────────────────

def _forced_policy(**weights):
    w = np.zeros(seq.DIM)
    for name, x in weights.items():
        w[seq.NAMES.index(name.replace("__", ":"))] = x
    Ainv = np.eye(seq.DIM) * 1e-6
    return seq.SegPolicy(w, Ainv, 0.01, seq.Scaler(), _open_support())


def test_impossible_moves_are_never_chosen():
    pol = _forced_policy(repetition_penalty__up=1.0, temperature__down=1.0, top_p__up=1.0)
    st = pol.act(_obs((2, 2, 0, 1)))
    assert st.move == (-1, 1, 0, 1) and st.why == "move"
    assert pol.act(_obs((0, 3, 0, 3))).move == (0, 0, 0, 0)         # every one at its edge
    st = pol.act(_obs((2, 2, 0, 1), moves=(-1, 0, 0, 1)))           # temperature and penalty dwell
    assert st.move == (0, 1, 0, 0)
    for lv in [(a, b, c, d) for a in range(5) for b in range(4) for c in range(4) for d in range(4)
               if (a + b + c + d) % 7 == 0]:
        for dw in ((False,) * 4, (True, False, True, False)):
            o = _obs(lv, moves=tuple(1 if x else 0 for x in dw))
            mv = pol.act(o).move
            assert seq.move_mask(lv, dw)[seq.move_index(mv)]


def test_unseen_moves_are_not_allowed():
    sup = seq.Support(n_min=20)
    sup.counts[:] = 0
    pol = seq.SegPolicy(_forced_policy(repetition_penalty__up=1.0).w, np.eye(seq.DIM) * 1e-6,
                        0.01, seq.Scaler(), sup)
    assert pol.act(_obs()).move == (0, 0, 0, 0)


def test_a_kept_policy_reads_back_and_other_versions_or_junk_are_none(tmp_path, monkeypatch):
    pol = _forced_policy(repetition_penalty__up=1.0)
    p = tmp_path / "seq.npz"
    assert seq.save(pol, p, run="seg-test")
    got = seq.load(p)
    assert got is not None and got.run == "seg-test"
    o = _obs()
    assert got.act(o) == pol.act(o)
    (tmp_path / "junk.npz").write_bytes(b"not a policy")
    assert seq.load(tmp_path / "junk.npz") is None and seq.load(tmp_path / "none.npz") is None
    monkeypatch.setattr(seq, "SEQ_VERSION", seq.SEQ_VERSION + 1)
    assert seq.load(p) is None


def test_seq_imports_and_acts_with_pytorch_hidden_in_under_2_ms():
    code = (
        "import sys, time\n"
        "for name in ('torch', 'gymnasium', 'sklearn'):\n"
        "    sys.modules[name] = None\n"
        "import numpy as np\n"
        "from src.ai.sampling import seq, telemetry\n"
        "from src.ai.sampling.telemetry import Segment\n"
        "g = telemetry.Telemetry('chat', max_tokens=600, prompt='a harbour', engine='mlx')\n"
        "g.add(Segment(text='gulls over the old harbour wall', logprobs=[-0.4]*6),"
        " applied=(2,3,0,0), moves=(0,0,0,0), dwell=(0,0,0,0))\n"
        "o = g.obs()\n"
        "sup = seq.Support(); sup.counts[:] = 100\n"
        "rng = np.random.default_rng(0)\n"
        "A = rng.normal(size=(seq.DIM, seq.DIM)) * 0.01; A = A @ A.T + np.eye(seq.DIM) * 0.1\n"
        "pol = seq.SegPolicy(rng.normal(size=seq.DIM), A, 0.05, seq.Scaler(), sup)\n"
        "pol.act(o)\n"
        "ts = []\n"
        "for _ in range(200):\n"
        "    t = time.perf_counter(); pol.act(o); ts.append(time.perf_counter() - t)\n"
        "ts.sort(); print(ts[100] * 1000)\n"
        "assert 'torch' not in [m for m in sys.modules if sys.modules[m] is not None]\n")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True,
                         timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    assert float(out.stdout.strip().splitlines()[-1]) < 2.0


def test_nothing_the_app_imports_imports_offline_seq_or_env():
    for path in (ROOT / "src").rglob("*.py"):
        if path.name in ("offline_seq.py", "env.py", "offline.py"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "offline_seq" not in text, path
    for name in ("seq.py", "segments.py", "controller.py", "gate.py"):
        text = (ROOT / "src" / "ai" / "sampling" / name).read_text(encoding="utf-8")
        assert "import gymnasium" not in text and "import torch" not in text
        assert "sampling.env" not in text and "offline_seq" not in text


# ── the behaviour policy ──────────────────────────────────────────────

def test_the_behaviour_holds_six_in_ten_and_logs_the_joint_probability():
    from src.ai.sampling import offline_seq as osq
    beh = osq.SegmentBehaviour(SimpleNamespace(act=lambda c: SimpleNamespace(levels=(3, 2, 1, 2))))
    rng = np.random.default_rng(0)
    holds, n = 0, 20000
    for _ in range(n):
        mv, p = beh.move(rng, (2, 1, 1, 1), (False,) * 4)
        holds += mv[0] == 0
        assert math.isclose(p, float(beh.move_probs((2, 1, 1, 1), (False,) * 4)
                                     [seq.move_index(mv)]))
    assert abs(holds / n - 0.6) < 0.015
    assert math.isclose(beh.move_probs((2, 3, 0, 0), (False,) * 4).sum(), 1.0)
    edge = beh.setting_probs(0, 4, False)
    assert edge == {0: 0.6, 1: pytest.approx(0.4)}
    assert beh.setting_probs(2, 4, True) == {0: 1.0}
    firsts = [beh.first(np.random.default_rng([1, i]), np.zeros(14)) for i in range(4000)]
    share = sum(1 for lv, p, src in firsts if src == "policy") / len(firsts)
    assert abs(share - 0.5) < 0.03
    lv, p, _ = next(f for f in firsts if f[2] == "policy")
    assert lv == (3, 2, 1, 2) and math.isclose(p, 0.5 + 0.5 / 320)
    lv, p, _ = next(f for f in firsts if f[2] == "uniform" and f[0] != (3, 2, 1, 2))
    assert math.isclose(p, 0.5 / 320)


# ── a fake engine built to drift ──────────────────────────────────────

LOOP = "the bell rang again and".split()
LOOPW = set(LOOP) | {"then"}


class DriftEngine:
    """On theme at first; from the third segment a loop may start, and it
    goes on until the repetition penalty rises; a higher penalty costs some
    of the theme. ``drift=False``: no loop ever."""
    name = "fake"
    gauge_engine = "mlx"
    per_segment = True
    tokens_per_s = 0.0

    def __init__(self, drift=True, segments=6):
        self.drift, self.n = drift, segments

    def start(self, request, seed):
        self.rng = np.random.default_rng(seed)
        self.k, self.looping = 0, False

    def write(self, settings, max_tokens):
        self.k += 1
        pen = knobs.LEVELS["repetition_penalty"].index(settings.repetition_penalty)
        if self.drift and self.k >= 3 and not self.looping and self.rng.random() < 0.7:
            self.looping = True
        if pen >= 1:
            self.looping = False
        theme = 0.95 - 0.25 * pen
        words, lps = [], []
        while len(words) < min(48, max_tokens):
            if self.looping and self.rng.random() < 0.9:
                words += LOOP + ["then"]
                lps += [-0.02] * 6
            else:
                for _ in range(6):
                    if self.rng.random() < theme:
                        words.append(f"t{int(self.rng.integers(80))}")
                        lps.append(-1.5)
                    else:
                        words.append(f"o{int(self.rng.integers(200))}")
                        lps.append(-2.5)
        words, lps = words[:48], lps[:48]
        fin = self.k >= self.n
        return Segment(text=" ".join(words) + " ", tokens=words, logprobs=lps, entropies=None,
                       finished=fin, finish_reason="stop" if fin else "segment",
                       timings={"tokens_per_s": 0.0})

    def verify(self, request, text, finish=""):
        from src.ai.sampling.verify import Verdict
        w = text.split()
        loop = sum(1 for x in w if x in LOOPW) / max(1, len(w))
        rest = max(1, len(w) - sum(1 for x in w if x in LOOPW))
        th = sum(1 for x in w if x.startswith("t")) / rest
        return Verdict(score=th * (1 - loop), parts={"not_looping": 1 - loop, "on_theme": th})

    def close(self):
        pass


T3 = SimpleNamespace(act=lambda c: SimpleNamespace(levels=knobs.TODAY_LEVELS))


def _env(drift=True, segments=6):
    pytest.importorskip("gymnasium")
    from src.ai.sampling.env import SamplingEnv, Task, TaskSource
    tasks = TaskSource([Task(id=f"chat-{i}", task="chat", prompt=f"tell me about thing {i}",
                             length=48 * segments, max_tokens=100 * segments) for i in range(12)])
    return SamplingEnv(DriftEngine(drift, segments), tasks, segment_tokens=48)


def _collect(tmp, drift, n, segments=6, seed=0):
    from src.ai.sampling import offline_seq as osq
    from src.ai.sampling.env import LoggingWrapper
    path = Path(tmp) / f"explore-{drift}-{segments}.jsonl"
    env = LoggingWrapper(_env(drift, segments), policy=osq.BEHAVIOUR, path=path)
    beh = osq.SegmentBehaviour(T3)
    groups = {}
    for i in range(n):
        rng = np.random.default_rng([seed, i])
        task = f"chat-{int(rng.integers(12))}"
        lv, p, _ = beh.first(rng, np.zeros(14))
        osq.run_episode(env, first=lv, first_p=p, mover=osq.behaviour_mover(beh, rng),
                        task=task, engine_seed=int(rng.integers(2 ** 31)), seed=i)
        groups[env.episode] = task
    return osq.episodes_from(log.read(path=path).steps, groups)


def _live(arm, drift, n=120, segments=6, base=10 ** 6):
    from src.ai.sampling import offline_seq as osq
    env = _env(drift, segments)
    return [osq.run_episode(env, first=arm.first(None), mover=osq.arm_mover(arm),
                            task=f"chat-{j % 12}", engine_seed=base + j, seed=j)
            for j in range(n)]


@pytest.fixture(scope="module")
def drift_data(tmp_path_factory):
    pytest.importorskip("gymnasium")
    tmp = tmp_path_factory.mktemp("seq")
    return {True: _collect(tmp, True, 1500), False: _collect(tmp, False, 600)}


def test_on_a_drifting_engine_the_policy_beats_holding_t3s_choice(drift_data):
    from src.ai.sampling import offline_seq as osq
    fqi = seq.LinearFQI().fit(osq.transitions(drift_data[True]))
    arms = osq.arms(T3, seq.SegPolicy.from_fqi(fqi))
    pol = _live(arms["policy"], True)
    held = _live(arms["held"], True)
    gain = np.mean([r["return"] for r in pol]) - np.mean([r["return"] for r in held])
    assert gain > 0.1, gain
    assert np.mean([r["reversals"] for r in pol]) <= 0.3
    assert np.mean([r["shielded"] for r in pol]) <= np.mean([r["shielded"] for r in held])


def test_on_an_engine_that_does_not_drift_it_holds_throughout(drift_data):
    from src.ai.sampling import offline_seq as osq
    fqi = seq.LinearFQI().fit(osq.transitions(drift_data[False]))
    arms = osq.arms(T3, seq.SegPolicy.from_fqi(fqi))
    got = _live(arms["policy"], False, n=60)
    assert sum(r["moves"] for r in got) == 0 and sum(r["reversals"] for r in got) == 0


def test_with_kappa_raised_the_moves_fall_and_never_rise(drift_data):
    from src.ai.sampling import offline_seq as osq
    tr = osq.transitions(drift_data[True])
    fqi = seq.LinearFQI().fit(tr)
    states = tr.obs[::3]
    counts = []
    for k in (0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 50.0):
        pol = seq.SegPolicy.from_fqi(fqi, kappa=k)
        counts.append(sum(1 for o in states if pol.act(o).why == "move"))
    assert all(a >= b for a, b in zip(counts, counts[1:])), counts
    assert counts[0] > counts[-1]


def test_the_estimators_agree_with_running_the_policy(tmp_path):
    """FQE on a three-segment drifting engine and PDWIS on a two-segment
    one (where enough episodes follow a fixed arm) against runs of each arm."""
    from src.ai.sampling import offline_seq as osq
    for segments, est in ((3, "fqe"), (2, "pdwis")):
        eps = _collect(tmp_path, True, 2000, segments=segments, seed=5)
        train, test = eps[:1200], eps[1200:]
        fqi = seq.LinearFQI().fit(osq.transitions(train))
        arms = osq.arms(T3, seq.SegPolicy.from_fqi(fqi))
        ev = osq.evaluate(test, arms, osq.SegmentBehaviour(T3), n_boot=60, keys=("reward",))
        for name in ("policy", "held"):
            runs = [r["return"] for r in _live(arms[name], True, n=300, segments=segments,
                                               base=10 ** 7)]
            live, se = float(np.mean(runs)), float(np.std(runs) / np.sqrt(len(runs)))
            got = ev[est]["reward"][name]
            assert got["low"] - 2 * se - 0.01 <= live <= got["high"] + 2 * se + 0.01, \
                (segments, est, name, got, live)


def test_the_offline_gate_reads_the_interval_reversals_and_shield():
    from src.ai.sampling import offline_seq as osq
    res = {"fqe": {"reward": {"policy-held": {"value": 0.05, "low": 0.01, "high": 0.09}},
                   "reversals": {"policy": {"value": 0.2}},
                   "shielded": {"policy": {"value": 0.1}, "today": {"value": 0.2}}}}
    assert osq.passes_offline(res)["passed"]
    res["fqe"]["reward"]["policy-held"]["low"] = -0.01
    assert not osq.passes_offline(res)["passed"]
    res["fqe"]["reward"]["policy-held"]["low"] = 0.01
    res["fqe"]["reversals"]["policy"]["value"] = 0.31
    assert not osq.passes_offline(res)["passed"]
    res["fqe"]["reversals"]["policy"]["value"] = 0.2
    res["fqe"]["shielded"]["policy"]["value"] = 0.3
    assert not osq.passes_offline(res)["passed"]


def test_explore_learn_and_ab_by_segment_end_to_end(tmp_path):
    """The three scripts' ``--segments`` modes on the fake engine: resumable,
    nothing in the app's log, a policy file and figures."""
    pytest.importorskip("gymnasium")
    sys.path.insert(0, str(ROOT / "scripts"))
    import sampling_ab
    import sampling_explore
    import sampling_learn
    runs = tmp_path / "runs"
    argv = ["--segments", "--family", "chat", "--engine", "fake", "--runs", str(runs),
            "--every", "1000"]
    assert sampling_explore.main(argv + ["--episodes", "40", "--limit", "25"]) == 0
    assert sampling_explore.main(argv + ["--episodes", "40"]) == 0
    folder = runs / "seg-chat-fake"
    side = [ln for ln in (folder / "explore-text.jsonl").read_text().splitlines() if ln]
    assert len(side) == 40
    assert not log.log_path().exists()
    out = sampling_learn.learn_segments(folder, n_boot=5, iql_seeds=0, report=tmp_path / "r.json",
                                        quiet=True)
    assert (folder / "seq_policy.npz").exists() and out["episodes"] == 40
    assert "gate" in out and "additivity" in out and "moving_states_by_kappa" in out["policy_moves"]
    got = sampling_ab.main(["--segments", "--family", "chat", "--engine", "fake", "--runs",
                            str(runs), "--policy", str(folder / "seq_policy.npz"), "--draws", "2",
                            "--prompts", "2", "--report", str(tmp_path / "ab.json"), "--boot",
                            "50"])
    assert got == 0
    import json
    ab = json.loads((tmp_path / "ab.json").read_text())
    assert set(ab["arms"]) == {"policy", "held", "today"} and ab["gate_against"] == "held"
    assert all(not k.startswith("reward:") for k in ab["worse_vs_held"])


# ── in the app: a stand-in engine ─────────────────────────────────────

class StandIn:
    """An engine that writes numbered words, records the settings of each
    segment, and can fail at a given segment."""
    name = "mlx"
    gauge_engine = "mlx"
    per_segment = True

    def __init__(self, segments=6, fail_at=None, loop_from=None):
        self.n, self.fail_at, self.loop_from = segments, fail_at, loop_from
        self.settings, self.started, self.closed = [], 0, 0

    def start(self, request, seed):
        self.k = 0
        self.started += 1

    def write(self, settings, max_tokens):
        self.k += 1
        if self.fail_at is not None and self.k == self.fail_at:
            raise RuntimeError("the engine stopped")
        self.settings.append(settings)
        if self.loop_from is not None and self.k >= self.loop_from:
            words = ("round and round we go " * 10).split()[:max_tokens]
        else:
            words = [f"w{self.k}x{i}" for i in range(max_tokens)]
        fin = self.k >= self.n
        return Segment(text=" ".join(words) + " ", tokens=words, logprobs=[-1.0] * len(words),
                       entropies=[1.0] * len(words), finished=fin,
                       finish_reason="stop" if fin else "segment", timings={})

    def close(self):
        self.closed += 1


class AskedPolicy:
    def __init__(self, target_fn):
        self.asked, self.fn = [], target_fn

    def act(self, obs):
        lv = seq.levels_of(obs)
        self.asked.append(lv)
        t = self.fn(lv)
        return seq.Step(seq.move_of(t, lv), tuple(t), 0.1, 0.01, "move")


def test_the_policy_is_asked_between_segments_and_the_limiter_holds():
    from src.ai.sampling import segments
    pol = AskedPolicy(lambda lv: (4, 0, 3, 3))           # asks for far levels every time
    plan = segments.Plan(mode="on", policy=pol, first=(2, 3, 0, 0), base_temperature=0.7)
    eng = StandIn(segments=6)
    text = segments.write(plan, eng, {"prompt": "p"}, max_tokens=1000)
    assert len(pol.asked) == 5 and plan.steps == 6 and eng.closed == 1
    assert text.split()[0] == "w1x0" and text.split()[-1] == "w6x47"
    lv = plan.applied
    assert lv[0] == (2, 3, 0, 0)
    for a, b in zip(lv, lv[1:]):
        assert all(abs(x - y) <= 1 for x, y in zip(a, b))
    for a, b, c in zip(lv, lv[1:], lv[2:]):           # a setting that moved holds the next segment
        for i in range(4):
            if b[i] != a[i]:
                assert c[i] == b[i]
    assert eng.settings[0].temperature == 0.7 and plan.moves > 0 and plan.reversals == 0


def test_the_shield_acts_in_the_app_when_a_loop_forms():
    from src.ai.sampling import segments
    pol = AskedPolicy(lambda lv: lv)                    # holds
    plan = segments.Plan(mode="on", policy=pol, first=(2, 3, 0, 0))
    eng = StandIn(segments=6, loop_from=2)
    segments.write(plan, eng, {"prompt": "p"}, max_tokens=1000)
    assert plan.shielded >= 1
    raised = [s.repetition_penalty for s in eng.settings]
    assert max(raised) > 1.0
    assert plan.fields()["shielded"] == plan.shielded


def test_in_shadow_every_segment_is_at_todays_settings():
    from src.ai.sampling import segments
    pol = AskedPolicy(lambda lv: (4, 0, 3, 3))
    plan = segments.Plan(mode="shadow", policy=pol, first=(4, 0, 3, 3), base_temperature=0.7)
    eng = StandIn(segments=5, loop_from=2)
    segments.write(plan, eng, {"prompt": "p"}, max_tokens=1000)
    assert all(s == knobs.settings_of(knobs.TODAY_LEVELS, 0.7) for s in eng.settings)
    assert plan.would_moves > 0 and plan.moves == 0 and plan.shielded == 0
    assert plan.would_shield >= 1


def test_cancel_stops_at_a_segment_and_keeps_what_was_written():
    from src.ai.sampling import segments
    hit = {}

    def fn(lv):
        if len(pol.asked) == 3:
            hit["cancelled"] = segments.cancel(threading.get_ident())
        return lv
    pol = AskedPolicy(fn)
    plan = segments.Plan(mode="on", policy=pol, first=(2, 3, 0, 0))
    eng = StandIn(segments=10)
    with segments.planned(plan):
        assert segments.current() is plan
        text = segments.write(plan, eng, {"prompt": "p"}, max_tokens=2000)
    assert segments.current() is None and hit["cancelled"]
    assert plan.stopped and plan.steps == 3 and text.split()[-1] == "w3x47"
    assert eng.closed == 1


def test_a_failure_part_way_keeps_the_text_and_writes_the_rest_at_todays_settings():
    from src.ai.sampling import segments
    pol = AskedPolicy(lambda lv: (3, 3, 0, 1))
    plan = segments.Plan(mode="on", policy=pol, first=(1, 2, 1, 0), base_temperature=0.7)
    eng = StandIn(segments=8, fail_at=4)
    asked = []

    def rest(so_far, left):
        asked.append((so_far, left))
        return "and the rest at today's settings."
    text = segments.write(plan, eng, {"prompt": "p"}, max_tokens=500, fallback=rest)
    assert plan.fell_back and plan.steps == 3
    assert text.startswith("w1x0") and text.endswith("today's settings.")
    assert asked[0][0].split()[-1] == "w3x47" and asked[0][1] == 500 - 3 * 48
    # a policy that raises: the remaining segments at today's settings
    bad = SimpleNamespace(act=lambda o: 1 / 0)
    plan2 = segments.Plan(mode="on", policy=bad, first=(3, 3, 0, 1), base_temperature=0.7)
    eng2 = StandIn(segments=4)
    segments.write(plan2, eng2, {"prompt": "p"}, max_tokens=1000)
    assert plan2.policy_failed and eng2.settings[-1] == knobs.settings_of(knobs.TODAY_LEVELS, 0.7)


def test_run_mlx_keeps_each_segment_in_the_recording(tmp_path, monkeypatch):
    from src.ai.sampling import capture, segments
    monkeypatch.setattr(log, "_FORCED", True)
    proj = tmp_path / "P.json"
    proj.write_text("{}", encoding="utf-8")
    rec = capture.start("chat", SimpleNamespace(project_path=str(proj), name="P"))
    assert rec is not None
    plan = segments.Plan(mode="on", policy=AskedPolicy(lambda lv: lv), first=(2, 3, 0, 0))
    text = segments.run_mlx(plan, None, None, "<prompt>", 300, engine=StandIn(segments=4))
    assert len(rec.passes) == plan.steps == 4
    assert sum(len(p.tokens) for p in rec.passes) == len(text.split())
    capture.stop()


def _seq_file(folder: Path, run: str) -> None:
    pol = _forced_policy(repetition_penalty__up=1.0)
    assert seq.save(pol, folder / f"{run}.npz", run=run)


def test_the_controller_puts_segments_on_the_choice_and_the_plan_on_the_thread(
        tmp_path, monkeypatch):
    """A gate entry with ``segments`` for Gemma 4: shadow first, on by the
    writer's word; the plan is on the thread only inside ``applied``; a
    reply with lookups is never in segments; no worker left running."""
    import shutil
    from src.ai import model_limits
    from src.ai.sampling import capture, controller, gate, model_setup, segments, switches

    class _Store(dict):
        def get(self, key, default=None):
            return dict.get(self, key, default)

        def set(self, key, value):
            self[key] = value
    store = _Store()
    monkeypatch.setattr(model_limits, "_config", lambda: store)
    folder = tmp_path / "policies"
    folder.mkdir()
    shutil.copy(ROOT / "src" / "ai" / "sampling" / "policies" / "chat-gemma-4.npz",
                folder / "chat-gemma-4.npz")
    _seq_file(folder, "seg-chat-gemma-4")
    monkeypatch.setattr(controller, "POLICY_DIR", folder)
    table = {("chat", "mlx", gate.GEMMA_4): gate.Entry("shadow", "sampling_policy.npz",
                                                       "chat-gemma-4", True,
                                                       "seg-chat-gemma-4")}
    monkeypatch.setattr(gate, "ON", table)
    controller._reset_for_tests()
    switches._config().set(switches.TUNING, True)
    from src.ai.llm_client import LLMClient, LLMProvider
    g = LLMClient.__new__(LLMClient)
    g.provider = LLMProvider.MLX_LOCAL
    g.model = gate.GEMMA_4
    g.hf_config = SimpleNamespace(model_id=gate.GEMMA_4)
    proj = tmp_path / "P.json"
    proj.write_text("{}", encoding="utf-8")
    project = SimpleNamespace(project_path=str(proj), name="P", characters=[], places=[])
    ctx = {"temperature": 0.7, "prompt": "Tell me about the harbour keeper's evenings.",
           "max_tokens": 1024}
    rec = capture.start("chat", project)
    ch = controller.settings_for("chat", llm=g, context=ctx, rec=rec)
    assert ch.mode == "shadow" and ch.segments == "shadow" and ch.seq_run == "seg-chat-gemma-4"
    assert segments.current() is None
    seen = {}
    with controller.applied(ch, g):
        seen["plan"] = segments.current()
    assert seen["plan"] is not None and seen["plan"].mode == "shadow"
    assert segments.current() is None
    assert controller.whole(ch).segments == "" and controller.whole(ch).plan is None
    with controller.applied(controller.whole(ch), g):
        assert segments.current() is None
    capture.stop()
    model_setup.save(model_setup.identity(g)[2], on=["chat"])
    rec = capture.start("chat", project)
    on = controller.settings_for("chat", llm=g, context=ctx, rec=rec)
    capture.stop()
    assert on.mode == "on" and on.segments == "on"
    # the same entry without segments, or the box: no segments
    monkeypatch.setattr(gate, "ON", {("chat", "mlx", gate.GEMMA_4): gate.Entry(
        "shadow", "sampling_policy.npz", "chat-gemma-4")})
    controller._reset_for_tests()
    rec = capture.start("chat", project)
    plain = controller.settings_for("chat", llm=g, context=ctx, rec=rec)
    capture.stop()
    assert plain.segments == "" and plain.mode in ("shadow", "on")
    assert controller.drain(5.0)
    assert not [t for t in threading.enumerate() if t.name == "sampling-learn" and t.is_alive()]


def test_the_shipped_gate_has_no_segments_unless_a_policy_file_is_shipped():
    from src.ai.sampling import controller, gate
    for key, e in gate.ON.items():
        if e.segments:
            assert e.seq_run and (controller.POLICY_DIR / f"{e.seq_run}.npz").exists()
            assert seq.load(controller.POLICY_DIR / f"{e.seq_run}.npz") is not None
    assert gate.Entry("shadow", "p", "r").segments is False


def test_with_the_tick_off_the_mlx_call_is_as_before(monkeypatch):
    """No plan unless the controller put one: the call line is the old one."""
    from src.ai.sampling import segments
    assert segments.current() is None
    src = (ROOT / "src" / "ai" / "llm_client.py").read_text(encoding="utf-8")
    assert "_segments.current()" in src and "elif _capture.active() is not None" in src

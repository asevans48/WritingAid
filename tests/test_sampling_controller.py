"""T.5: the controller in the app (shadow, then on where it won), the
monitor, the learner and the per-model row. No real model: a fake server
and stand-ins; every text is invented; every file is a scratch one."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from src.ai.sampling import (capture, controller, features, gate, knobs, log, model_setup,
                             monitor, policy, switches)

ROOT = Path(__file__).resolve().parent.parent
BEFORE = json.loads((Path(__file__).parent / "fixtures" / "sampling_requests_before.json")
                    .read_text(encoding="utf-8"))
URL = "http://stand-in:4000/v1"
PROMPT = "Tell me about the keeper's daughter and why she left the island so young."   # 14 words
REPLY_TEXT = ("The keeper's daughter left because the lamp kept her awake, and the island "
              "had nothing in it but wind, gulls and her father's silences at supper.")
REPLY = {"choices": [{"message": {"content": REPLY_TEXT}, "finish_reason": "stop"}]}


class _Store(dict):
    def get(self, key, default=None):
        return dict.get(self, key, default)

    def set(self, key, value):
        self[key] = value


@pytest.fixture
def server(monkeypatch):
    import io
    import urllib.request

    class _Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    state = SimpleNamespace(sent=[], reply=REPLY)

    def fake_urlopen(req, timeout=None):
        state.sent.append(req.data.decode("utf-8"))
        return _Resp(json.dumps(state.reply).encode())
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    return state


@pytest.fixture
def limits(monkeypatch):
    """The models' setup (``model_limits``) in a throwaway store."""
    from src.ai import model_limits
    store = _Store()
    monkeypatch.setattr(model_limits, "_config", lambda: store)
    return store


def _tick(tuning=True, questions=False):
    switches._config().set(switches.TUNING, tuning)
    switches._config().set(switches.QUESTIONS, questions)


def _client(model="fast", **attrs):
    from src.ai.llm_client import LLMClient, LLMProvider
    c = LLMClient.__new__(LLMClient)
    c.provider = LLMProvider.SERVER
    c.server_url = URL
    c.model = model
    c.api_key = ""
    c.enable_conversation_logging = False
    c._current_messages = []
    for k, v in attrs.items():
        setattr(c, k, v)
    return c


def _project(tmp_path, name="Harbour"):
    path = tmp_path / f"{name}.json"
    path.write_text("{}", encoding="utf-8")
    return SimpleNamespace(project_path=str(path), name=name, characters=[], places=[])


def _chat(c, project, *, max_tokens=600, temperature=0.7, prompt=PROMPT, task="chat"):
    """The chat's reply path as ``ChatWorker.run`` has it: start, choose,
    one request with the choice on the client, end."""
    rec = capture.start(task, project)
    choice = controller.settings_for(task, llm=c, context={
        "temperature": temperature, "prompt": prompt, "max_tokens": max_tokens}, rec=rec)
    text = controller.run(choice, c, lambda: c.generate_text(
        prompt, "You help a writer.", max_tokens=max_tokens, temperature=choice.temperature))
    gid = capture.end(rec, text, llm=c, temperature=temperature, max_tokens=max_tokens,
                      prompt=prompt, finish=getattr(c, "last_finish", ""), choice=choice)
    return choice, gid


def _sent(server, i=-1):
    d = json.loads(server.sent[i])
    d.pop("logprobs", None)                 # T.1's, while recording (not part of the choice)
    return d


def _today_request():
    return json.loads(BEFORE["server"][0])


def _wide_policy_dir(tmp_path, run="chat-fast", spread=50.0):
    """A copy of the shipped chat policy whose training range takes in any
    request (for the rates of trying on other kinds of task)."""
    folder = tmp_path / "policies"
    folder.mkdir(exist_ok=True)
    with np.load(controller.POLICY_DIR / "chat-fast.npz", allow_pickle=False) as z:
        arrays = {k: z[k] for k in z.files}
    arrays["range_spread"] = np.full(features.CONTEXT_DIM, spread)
    np.savez(folder / f"{run}.npz", **arrays)
    return folder


def _context(max_tokens=600, prompt=PROMPT, task="chat", engine="box"):
    return [float(x) for x in features.context({"task": task, "max_tokens": max_tokens,
                                                "prompt": prompt}, engine=engine)]


# ── the starting policy ───────────────────────────────────────────────

def test_the_starting_policies_ship_with_the_app_figures_only():
    for run in ("chat-fast", "chat-gemma-4"):
        p = controller.gated_path(run)
        assert p.exists() and p.stat().st_size < 100_000, p
        with np.load(p, allow_pickle=False) as z:
            assert {"range_mean", "range_spread", "baseline_v", "verifier.A"} <= set(z.files)
            texts = [k for k in z.files if z[k].dtype.kind in "US"]
            assert texts == ["run"]                          # its own name only, no text
        pol = controller.policy_for(run)
        assert isinstance(pol, policy.LinearPolicy) and pol.run == run
    for (_t, _e, _m), entry in gate.ON.items():
        assert controller.gated_path(entry.run).exists()


# ── today, byte for byte ──────────────────────────────────────────────

def test_with_the_tick_off_the_request_is_byte_for_byte_today(server, tmp_path, limits):
    c = _client()
    hist = [{"role": "user", "content": "Earlier."}, {"role": "assistant", "content": "Yes."}]
    rec = capture.start("chat", _project(tmp_path))
    assert rec is None
    choice = controller.settings_for("chat", llm=c, context={"temperature": 0.7,
                                                             "prompt": "x"}, rec=rec)
    assert choice.mode == "today" and choice.why == "tuning_off" and choice.sampling == {}
    controller.run(choice, c, lambda: c._generate_server(
        "Tell me about Odile.", "You help a writer.", 300, choice.temperature, hist))
    assert server.sent == BEFORE["server"][:1]
    assert not log.log_path().exists()


@pytest.mark.parametrize("why", ["fixed", "not_gated", "exact"])
def test_fixed_an_empty_gate_and_an_exact_task_send_todays_request(why, server, tmp_path,
                                                                   limits, monkeypatch):
    _tick()
    c = _client()
    task = "chat"
    if why == "fixed":
        model_setup.save(model_setup.server_key(URL, "fast"), fixed=True)
    elif why == "not_gated":
        monkeypatch.setattr(gate, "ON", {})
    else:
        task = "critique"
    hist = [{"role": "user", "content": "Earlier."}, {"role": "assistant", "content": "Yes."}]
    rec = capture.start(task, _project(tmp_path))
    choice = controller.settings_for(task, llm=c, context={"temperature": 0.7,
                                                           "prompt": "x"}, rec=rec)
    assert choice.mode == "today" and choice.why == why
    controller.run(choice, c, lambda: c._generate_server(
        "Tell me about Odile.", "You help a writer.", 300, choice.temperature, hist))
    assert _sent(server) == _today_request()
    capture.stop()


def test_the_temperature_is_sent_as_it_came(server, tmp_path, limits):
    c = _client()
    choice = controller.settings_for("chat", llm=c, context={"temperature": 1})
    assert choice.temperature == 1 and isinstance(choice.temperature, int)


# ── every fallback, and why ───────────────────────────────────────────

def _why(tmp_path, monkeypatch, **kw):
    c = _client(kw.pop("model", "fast"))
    rec = capture.start("chat", kw.pop("project", None) or _project(tmp_path))
    try:
        return controller.settings_for("chat", llm=c, context=dict(
            {"temperature": 0.7, "prompt": PROMPT, "max_tokens": 600}, **kw), rec=rec)
    finally:
        capture.stop()


def test_each_fallback_gives_today_and_says_why(tmp_path, limits, monkeypatch):
    assert _why(tmp_path, monkeypatch).why == "tuning_off"
    _tick()
    from src.data import ratings_privacy
    priv = _project(tmp_path, "Kept")
    ratings_privacy.set_private(priv.project_path, True)
    assert _why(tmp_path, monkeypatch, project=priv).why == "not_logged"
    assert _why(tmp_path, monkeypatch, model="coder").why == "not_gated"
    assert _why(tmp_path, monkeypatch, max_tokens=6000).why == "out_of_range"
    model_setup.save(model_setup.server_key(URL, "fast"), fixed=True)
    assert _why(tmp_path, monkeypatch).why == "fixed"
    model_setup.save(model_setup.server_key(URL, "fast"), fixed=False)
    monkeypatch.setattr(controller, "POLICY_DIR", tmp_path / "none")
    controller._reset_for_tests()
    assert _why(tmp_path, monkeypatch).why == "no_policy"
    monkeypatch.undo()


def test_another_features_version_or_junk_is_no_policy(tmp_path, limits, monkeypatch):
    _tick()
    folder = tmp_path / "policies"
    folder.mkdir()
    (folder / "chat-fast.npz").write_bytes(b"not a policy")
    monkeypatch.setattr(controller, "POLICY_DIR", folder)
    controller._reset_for_tests()
    assert _why(tmp_path, monkeypatch).why == "no_policy"
    controller._reset_for_tests()
    monkeypatch.setattr(features, "FEATURES_VERSION", features.FEATURES_VERSION + 1)
    monkeypatch.setattr(controller, "POLICY_DIR", ROOT / "src" / "ai" / "sampling" / "policies")
    assert _why(tmp_path, monkeypatch).why == "no_policy"


def test_an_exception_inside_the_policy_never_reaches_the_caller(tmp_path, limits,
                                                                monkeypatch):
    _tick()

    def boom(*a, **k):
        raise RuntimeError("inside the policy")
    monkeypatch.setattr(policy.LinearPolicy, "act", boom)
    got = _why(tmp_path, monkeypatch)
    assert got.mode == "today" and got.why == "error" and got.sampling == {}
    monkeypatch.setattr(features, "context", boom)
    assert _why(tmp_path, monkeypatch).why == "error"


def test_the_why_is_logged(server, tmp_path, limits):
    _tick()
    _chat(_client("coder"), _project(tmp_path))
    row = log.read().steps[-1]
    assert row["controller"]["why"] == "not_gated" and row["policy"] == "today"
    assert row["applied"] == list(knobs.TODAY_LEVELS)


# ── for one request only ──────────────────────────────────────────────

def test_the_choice_is_on_the_client_for_one_request_only(server, tmp_path, limits):
    _tick()
    key = model_setup.server_key(URL, "fast")
    model_setup.turn_on(key, "chat")
    c = _client()
    choice, _gid = _chat(c, _project(tmp_path))
    assert choice.mode == "on" and choice.sampling
    sent = _sent(server)
    for k, v in choice.sampling.items():
        assert sent[k] == v
    assert sent["temperature"] == choice.temperature
    assert getattr(c, "sampling", None) in (None, {})       # taken off after it
    c._generate_server("Hi.", None, 50, 0.7)                 # the next request is today's
    after = json.loads(server.sent[-1])
    assert not {"top_p", "min_p", "repetition_penalty"} & set(after)
    # an error inside the request still takes it off; a way's own sampling comes back
    c.sampling = {"top_p": 0.95}
    with pytest.raises(RuntimeError):
        controller.run(choice, c, lambda: (_ for _ in ()).throw(RuntimeError("down")))
    assert c.sampling == {"top_p": 0.95}


# ── shadow and on ─────────────────────────────────────────────────────

def test_shadow_sends_today_and_logs_what_it_would_use(server, tmp_path, limits):
    _tick()
    choice, gid = _chat(_client(), _project(tmp_path))
    assert choice.mode == "shadow" and gid
    assert _sent(server)["temperature"] == 0.7
    assert not {"top_p", "min_p", "repetition_penalty"} & set(_sent(server))
    row = log.read().steps[-1]
    assert row["policy"] == "today" and row["propensity"] == 1.0
    assert row["applied"] == list(knobs.TODAY_LEVELS)
    ctl = row["controller"]
    assert ctl["mode"] == "shadow" and ctl["run"] == "chat-fast"
    assert len(ctl["would"]) == 4 and ctl["would_probability"] == 1.0
    assert ctl["would"] != list(knobs.TODAY_LEVELS)          # the policy would change it here
    assert REPLY_TEXT[:30] not in log.log_path().read_text(encoding="utf-8")


def test_on_sends_the_policys_settings_and_logs_the_probability(server, tmp_path, limits):
    _tick()
    model_setup.turn_on(model_setup.server_key(URL, "fast"), "chat")
    # what the policy chooses before the reply: the reply's episode is then learned from,
    # which may move the choice for the next one (S.14: the refitted policy's margin is small)
    want = tuple(controller.policy_for("chat-fast").act(_context()).levels)
    choice, gid = _chat(_client(), _project(tmp_path))
    assert choice.levels == want
    row = log.read().steps[-1]
    assert row["applied"] == list(choice.levels) and row["propensity"] == 1.0
    assert row["policy"] == "linear-v1:chat-fast" and row["controller"]["mode"] == "on"
    controller.drain()


def test_critic_takes_the_same_entry_and_gemma_its_own(tmp_path, limits, monkeypatch):
    _tick()
    assert _why(tmp_path, monkeypatch, model="critic").mode == "shadow"
    from src.ai.llm_client import LLMClient, LLMProvider
    g = LLMClient.__new__(LLMClient)
    g.provider = LLMProvider.MLX_LOCAL
    g.model = gate.GEMMA_4
    g.hf_config = SimpleNamespace(model_id=gate.GEMMA_4)
    rec = capture.start("chat", _project(tmp_path))
    got = controller.settings_for("chat", llm=g, context={"temperature": 0.7,
                                                          "prompt": PROMPT,
                                                          "max_tokens": 1024}, rec=rec)
    capture.stop()
    assert got.mode == "shadow" and got.run == "chat-gemma-4" and got.engine == "mlx"


# ── trying ────────────────────────────────────────────────────────────

def _draws(n, task="chat", tmp_path=None, model="fast", max_tokens=600):
    rec = SimpleNamespace(generation="g")
    c = _client(model)
    out = []
    for _ in range(n):
        out.append(controller.settings_for(task, llm=c, context={
            "temperature": 0.7, "prompt": PROMPT, "max_tokens": max_tokens}, rec=rec))
    return out


def test_trying_on_a_chat_reply_only_with_the_questions_ticked(limits):
    _tick(questions=False)
    model_setup.turn_on(model_setup.server_key(URL, "fast"), "chat")
    assert not any(ch.explored for ch in _draws(400))
    _tick(questions=True)
    got = _draws(3000)
    tried = [i for i, ch in enumerate(got) if ch.explored]
    assert 0 < len(tried) <= 0.1 * len(got)                   # one in ten at most
    assert all(b - a >= controller.TRY_GAP for a, b in zip(tried, tried[1:]))
    best = got[0].levels if not got[0].explored else got[1].levels
    for i in tried:                                            # one setting, one level away
        assert sum(abs(x - y) for x, y in zip(got[i].levels, best)) == 1
        assert got[i].probability == pytest.approx(policy.EPSILON_CHAT)


def test_trying_with_versions_and_never_for_an_exact_task(tmp_path, limits, monkeypatch):
    _tick()
    monkeypatch.setattr(controller, "POLICY_DIR", _wide_policy_dir(tmp_path))
    monkeypatch.setattr(gate, "ON", {**gate.ON, ("rephrase", "box", "fast"): gate.Entry(
        "on", "sampling_policy.npz", "chat-fast")})
    controller._reset_for_tests()
    got = _draws(4000, task="rephrase")
    rate = sum(ch.explored for ch in got) / len(got)
    assert 0.03 < rate < 0.07                                  # 0.05
    assert all(ch.probability == pytest.approx(0.05) for ch in got if ch.explored)
    monkeypatch.setattr(gate, "ON", {**gate.ON, ("critique", "box", "fast"): gate.Entry(
        "on", "x.npz", "chat-fast")})
    assert all(ch.why == "exact" and not ch.explored for ch in _draws(300, task="critique"))


# ── answers reach the learner once ────────────────────────────────────

def test_an_answer_a_weak_signal_and_a_chosen_version_reach_learn_once(server, tmp_path,
                                                                      limits, monkeypatch):
    _tick(questions=True)
    seen = []
    monkeypatch.setattr(controller, "learn", lambda item: seen.append(
        (item["kind"], item.get("label"), item["generation"])) or True)
    proj = _project(tmp_path)
    _c1, g1 = _chat(_client(), proj)
    _c2, g2 = _chat(_client(), proj)
    _c3, g3 = _chat(_client(), proj)
    assert controller.drain()
    seen.clear()
    from src.ui import reply_feedback as rf
    chat = SimpleNamespace(_feedback_q={"i": 1, "gen": g1, "project": proj, "reply": None,
                                        "done": False, "where": None})
    assert rf.answer(chat, 1, "rambling")                      # T.1b's question
    log.signal(g2, "go_on", proj)                              # a weak signal
    log.join_human(g3, "chosen", proj)                         # a version chosen
    log.join_human(g3, "chosen", proj)                         # the same again: not twice
    log.signal(g2, "go_on", proj)
    assert controller.drain()
    assert sorted(seen) == sorted([("answer", "rambling", g1), ("answer", "go_on", g2),
                                   ("answer", "chosen", g3)])


# ── the learner ───────────────────────────────────────────────────────

def _episode(i, mode="shadow", v=1.0, r=0.1, levels=knobs.TODAY_LEVELS):
    return {"kind": "episode", "generation": f"gen{i:04d}", "task": "chat", "engine": "box",
            "model": "fast", "key": model_setup.server_key(URL, "fast"), "run": "chat-fast",
            "mode": mode, "c": _context(), "levels": list(levels), "explored": False,
            "unsure": 0.02, "r": r, "v": v}


def test_learn_never_runs_during_a_reply(tmp_path, limits, monkeypatch):
    _tick()
    calls = []
    monkeypatch.setattr(controller, "learn", lambda item: calls.append(item) or True)
    choice = controller.Choice(task="chat", mode="on", levels=(1, 2, 2, 3))
    c = _client()
    with controller.applied(choice, c):
        before = dict(c.sampling)
        controller._put(_episode(1))
        time.sleep(0.3)
        assert calls == [] and c.sampling == before          # the reply's request untouched
    assert controller.drain() and len(calls) == 1


def test_with_the_tick_off_nothing_updates(tmp_path, limits):
    _tick(tuning=False)
    assert controller.learn(_episode(1)) is False
    assert not controller.live_path("chat-fast").exists()
    assert "chat-fast" not in controller._live


def test_the_saved_model_survives_a_restart(tmp_path, limits):
    _tick()
    for i in range(controller.SAVE_EVERY):
        assert controller.learn(_episode(i))
    p = controller.live_path("chat-fast")
    assert p.exists() and p.parent == log.log_path().parent
    count = controller._live["chat-fast"].model.verifier.count
    controller._reset_for_tests()                              # the app closed and opened
    again = controller.policy_for("chat-fast")
    assert again is not controller._load_gated("chat-fast")
    assert again.model.verifier.count == count
    assert again.model.verifier.rho == policy.RHO_APP
    # the gated file it started from is never changed
    gated = controller._load_gated("chat-fast")
    assert gated.model.verifier.count < count
    assert p in switches.learned_paths()                       # Delete what was learned… takes it


def test_the_bound_stops_it_and_says_so_once(tmp_path, limits, monkeypatch):
    _tick()
    monkeypatch.setattr(controller, "_past_bound", lambda live, gated, states: True)
    assert controller.learn(_episode(1))
    words = controller.pending_words()
    assert len(words) == 1 and "refit is due" in words[0] and "chat replies on fast" in words[0]
    count = controller._live["chat-fast"].model.verifier.count
    assert controller.learn(_episode(2)) is False             # it learns no more
    assert controller._live["chat-fast"].model.verifier.count == count
    assert controller.pending_words() == []


def test_the_bound_counts_differing_choices():
    pol = controller.policy_for("chat-fast")
    states = [_context(m) for m in range(450, 770, 10)]
    assert controller._past_bound(pol, pol, states) is False
    other = policy.Fixed()
    assert controller._past_bound(other, pol, states) is True


# ── the monitor ───────────────────────────────────────────────────────

def test_forty_poor_episodes_send_it_back_and_restore_the_gated_file(tmp_path, limits):
    _tick()
    key = model_setup.server_key(URL, "fast")
    model_setup.turn_on(key, "chat")
    for i in range(controller.SAVE_EVERY):                     # a live model kept beside the log
        controller.learn(_episode(i, mode="on", levels=(1, 2, 2, 3)))
    assert controller.live_path("chat-fast").exists()
    sent = None
    for i in range(20, 60):                                    # poor, while it is on
        controller.learn(_episode(i, mode="on", v=0.2, r=-0.8, levels=(1, 2, 2, 3)))
        if model_setup.mode("chat", "box", "fast", key)[0] == "shadow":
            sent = i
            break
    assert sent is not None                                    # within forty episodes on
    assert model_setup.mode("chat", "box", "fast", key)[0] == "shadow"
    assert "chat" in model_setup.sent_back(key)
    assert not controller.live_path("chat-fast").exists()
    assert controller.previous_path("chat-fast").exists()      # kept aside, not lost
    assert controller.policy_for("chat-fast") is controller._load_gated("chat-fast")
    words = controller.pending_words()
    assert ("Settings while it writes: back to fixed for chat replies on fast "
            "(it was doing worse).") in words                  # (the bound may have spoken too)
    # a later good run does not turn it on by itself
    for i in range(60, 120):
        controller.learn(_episode(i, mode="shadow", v=1.0, r=0.3))
    assert model_setup.mode("chat", "box", "fast", key)[0] == "shadow"
    # nothing says it is on again; what it learned in shadow may say a refit is due (S.14:
    # the refitted policy chooses further from today's settings, which these episodes used)
    assert all(w.startswith("Settings while it writes: a refit is due")
               for w in controller.pending_words())


def test_the_monitor_line():
    e = {}
    for i in range(39):
        monitor.record(e, {"kind": "episode", "generation": f"g{i}", "mode": "on", "v": 0.0})
    assert monitor.check(e, baseline=0.97) == (False, "")      # fewer than forty
    monitor.record(e, {"kind": "episode", "generation": "g39", "mode": "on", "v": 0.0})
    assert monitor.check(e, baseline=0.97) == (True, "verifier")
    good = {}
    for i in range(40):
        monitor.record(good, {"kind": "episode", "generation": f"g{i}", "mode": "on",
                              "v": 0.97 if i % 2 else 0.96})
    assert monitor.check(good, baseline=0.965)[0] is False
    # answers: Good far less often than at today's settings
    a = {}
    for i in range(60):
        monitor.record(a, {"kind": "episode", "generation": f"t{i}", "mode": "today", "v": 1})
        monitor.record(a, {"kind": "answer", "generation": f"t{i}", "h": 1.0, "label": "good"})
    for i in range(40):
        monitor.record(a, {"kind": "episode", "generation": f"o{i}", "mode": "on", "v": 1})
        monitor.record(a, {"kind": "answer", "generation": f"o{i}",
                           "h": 1.0 if i < 10 else -0.5, "label": "x"})
    assert monitor.check(a, baseline=1.0) == (True, "answers")
    f = monitor.figures(a)
    assert f["answers_today"] == 60 and f["good_today"] == 1.0 and f["good_on"] == 0.25


# ── the questions (T.1b, T.1c) ────────────────────────────────────────

def test_trying_and_unsure_reach_the_questions(server, tmp_path, limits):
    _tick()
    from src.ui import reply_feedback as rf
    choice, gid = _chat(_client(), _project(tmp_path))
    assert rf._trying(gid) is False
    u = rf._unsure(gid)
    assert u is not None and u == pytest.approx(choice.unsure)
    controller._remember("tried", {"explored": True, "unsure": 0.5})
    assert rf._trying("tried") is True
    assert rf._unsure("nothing") is None
    controller.drain()


# ── the per-model row ─────────────────────────────────────────────────

@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


def test_the_row_is_greyed_with_the_tick_off_or_nothing_gated(qapp, limits):
    from src.ui import tuned_row
    row = tuned_row.TunedRow()
    row.show_model("box", "fast", model_setup.server_key(URL, "fast"))
    assert not row.fixed.isEnabled() and not row.tuned.isEnabled()
    assert tuned_row.OFF_TIP in row.fixed.toolTip()
    _tick()
    row.refresh()
    assert row.fixed.isEnabled() and row.tuned.isChecked()
    assert "Chat replies: in shadow" in row.line.text() and "Turn on" in row.line.text()
    row.show_model("box", "coder", model_setup.server_key(URL, "coder"))
    assert row.fixed.isChecked() and not row.fixed.isEnabled()
    assert tuned_row.NOTHING in row.line.text()
    row.deleteLater()


def test_fixed_stops_that_model_only_and_is_stored_only_when_changed(qapp, limits):
    from src.ui import tuned_row
    _tick()
    fast, critic = model_setup.server_key(URL, "fast"), model_setup.server_key(URL, "critic")
    row = tuned_row.TunedRow()
    row.show_model("box", "fast", fast)
    assert row.save() == [] and limits == {}                   # nothing changed: nothing written
    row.set_fixed(True)
    assert limits == {}                                        # kept in the row until OK
    assert row.save() == [fast]
    assert model_setup.mode("chat", "box", "fast", fast) == (None, "fixed")
    assert model_setup.mode("chat", "box", "critic", critic) == ("shadow", "")
    row.show_model("box", "fast", fast)
    row.set_fixed(False)
    row.save()
    assert model_setup.tuned(fast)
    assert "sampling" not in (limits.get("model_limits") or {}).get(fast, {})
    row.deleteLater()


def test_turn_on_and_back_to_shadow(qapp, limits):
    from src.ui import tuned_row
    _tick()
    key = model_setup.server_key(URL, "fast")
    row = tuned_row.TunedRow()
    row.show_model("box", "fast", key)
    row.on_link("tuned:on:chat")
    assert "Chat replies: tuned" in row.line.text() and "Back to shadow" in row.line.text()
    assert model_setup.mode("chat", "box", "fast", key)[0] == "shadow"   # not until OK
    row.save()
    assert model_setup.mode("chat", "box", "fast", key)[0] == "on"
    row.show_model("box", "fast", key)
    row.on_link("tuned:shadow:chat")
    row.save()
    assert model_setup.mode("chat", "box", "fast", key)[0] == "shadow"
    row.deleteLater()


def test_the_row_in_the_server_box_saves_with_ok(qapp, limits, monkeypatch):
    from src.ui.task_server_dialog import TaskServerDialog
    _tick()
    import src.ai.task_server as ts
    monkeypatch.setattr(ts, "remember_key", lambda *a, **k: None)
    dlg = TaskServerDialog("General chat", "server:http://10.0.0.50:4000/v1|fast")
    try:
        dlg.show_result({"ok": True, "message": "Connected.", "models": ["critic", "fast"],
                         "profile": {"route": "completions", "listed": ["critic", "fast"],
                                     "one_at_a_time": True, "models": {}}})
        dlg._show_setup("fast")
        row = dlg.tuned_row
        assert row.model == "fast" and row.key == model_setup.server_key(
            "http://10.0.0.50:4000/v1", "fast")
        row.on_link("tuned:on:chat")
        monkeypatch.setattr(dlg, "replaced", lambda: [])
        dlg._ok()
        assert model_setup.turned_on(row.key) == ["chat"]
    finally:
        dlg.deleteLater()


def test_the_row_on_the_models_page_follows_the_chosen_model(qapp, limits):
    from src.ui import local_models_page as lmp
    _tick()
    from PyQt6.QtWidgets import QWidget
    from src.ui import tuned_row
    host = QWidget()
    dlg = SimpleNamespace(tuned_row=tuned_row.TunedRow(host))
    lmp.show_tuned(dlg, SimpleNamespace(model_id=gate.GEMMA_4))
    assert dlg.tuned_row.engine == "mlx" and "Chat replies" in dlg.tuned_row.line.text()
    server = lmp.ServerModel(model_setup.server_key(URL, "fast"), "fast", URL, "fast")
    lmp.show_tuned(dlg, server)
    assert dlg.tuned_row.engine == "box" and dlg.tuned_row.key == server.model_id
    dlg.tuned_row.set_fixed(True)
    dlg.tier_edits, dlg.limit_edits = {}, {}
    assert lmp.save(dlg) == [server.model_id]
    assert not model_setup.tuned(server.model_id)


FIT = r"""
import json
from PyQt6.QtWidgets import QApplication, QScrollArea, QWidget, QFormLayout
app = QApplication([])
from src.ui import fonts, theme
fonts.apply(app)
theme.apply_palette(app)
from src.ui.styles import get_modern_style
app.setStyleSheet(get_modern_style())
from src.ai.sampling import switches
class S(dict):
    def get(self, k, d=None): return dict.get(self, k, d)
store = S({switches.TUNING: True})
switches._config = lambda: store
from src.ui.task_server_dialog import TaskServerDialog
from src.ui import tuned_row
out = {}
dlg = TaskServerDialog("General chat", "server:http://10.0.0.50:4000/v1|fast")
dlg.show_result({"ok": True, "message": "Connected.", "models": ["critic", "coder", "fast"],
                 "profile": {"route": "completions", "listed": ["critic", "coder", "fast"],
                             "one_at_a_time": True, "models": {}}})
dlg._show_setup("fast")
dlg.resize(min(dlg.sizeHint().width(), 1000), 560)
dlg.show()
for _ in range(5): app.processEvents()
area = dlg.findChild(QScrollArea)
row = dlg.tuned_row
inner = area.widget() if area else dlg
right = row.mapTo(inner, row.rect().topRight()).x()
out["box"] = [dlg.width(), dlg.height(), area.horizontalScrollBar().maximum() if area else 0,
              right, inner.width(), row.line.text().count("tuned:on:")]
host = QWidget(); form = QFormLayout(host)
r2 = tuned_row.TunedRow(host); form.addRow(tuned_row.LABEL, r2)
r2.show_model("mlx", "mlx-community/gemma-4-26b-a4b-it-4bit", "mlx-community/gemma-4-26b-a4b-it-4bit")
host.resize(420, 200); host.show()
for _ in range(5): app.processEvents()
out["page"] = [r2.mapTo(host, r2.rect().topRight()).x(), host.width(), r2.line.height() > 0]
print(json.dumps(out))
"""


@pytest.mark.parametrize("theme_name", ["light", "nocturne"])
@pytest.mark.parametrize("scale", ["1", "1.5"])
def test_both_boxes_fit_1024_by_600_and_150_percent(theme_name, scale, tmp_path):
    env = dict(os.environ, WRITINGAID_THEME=theme_name, QT_QPA_PLATFORM="offscreen",
               QT_SCALE_FACTOR=scale, HOME=str(tmp_path))
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n" + FIT],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=180)
    assert out.returncode == 0, out.stderr[-2000:]
    got = json.loads(out.stdout.strip().splitlines()[-1])
    w, h, hmax, right, inner, links = got["box"]
    assert h <= 600 and w * float(scale) <= 1024 * 1.0 + 1, got
    assert hmax == 0 and right <= inner + 1 and links == 1, got
    pr, pw, shown = got["page"]
    assert pr <= pw + 1 and shown, got


# ── what the app may import ───────────────────────────────────────────

HIDDEN = r"""
import sys
class Block:
    def find_spec(self, name, path=None, target=None):
        if name.split('.')[0] in ('torch', 'sklearn', 'gymnasium'):
            raise ImportError('hidden: ' + name)
        return None
sys.meta_path.insert(0, Block())
sys.path.insert(0, '.')
from src.ai.sampling import controller, monitor, model_setup, switches, log, capture
import src.ui.tuned_row, src.ui.reply_feedback
class S(dict):
    def get(self, k, d=None): return dict.get(self, k, d)
switches._config = lambda: S({switches.TUNING: True})
from types import SimpleNamespace
from src.ai.llm_client import LLMClient, LLMProvider
c = LLMClient.__new__(LLMClient)
c.provider = LLMProvider.SERVER; c.server_url = 'http://x:1/v1'; c.model = 'fast'
c.api_key = ''; c.enable_conversation_logging = False; c._current_messages = []
c._generate_server = lambda *a, **k: 'A reply about the harbour at dusk, quiet and grey.'
rec = SimpleNamespace(generation='g1')
ch = controller.settings_for('chat', llm=c, context={'temperature': 0.7,
     'prompt': 'Tell me about the keeper and the lamp and why it never goes out at night.',
     'max_tokens': 600}, rec=rec)
text = controller.run(ch, c, lambda: c.generate_text('hi', 'sys', max_tokens=600,
                                                     temperature=ch.temperature))
assert ch.mode == 'shadow', ch
assert not [m for m in sys.modules if m.split('.')[0] in ('torch', 'sklearn', 'gymnasium')]
assert 'src.ai.sampling.offline' not in sys.modules and 'src.ai.sampling.env' not in sys.modules
print('ok', ch.mode)
"""


def test_the_app_chats_with_pytorch_sklearn_and_gymnasium_hidden(tmp_path):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", HOME=str(tmp_path))
    out = subprocess.run([sys.executable, "-c", HIDDEN], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=180)
    assert out.returncode == 0, out.stderr[-2000:]
    assert out.stdout.strip().splitlines()[-1] == "ok shadow"


def test_no_worker_is_left_running(server, tmp_path, limits):
    _tick()
    _chat(_client(), _project(tmp_path))
    assert controller.drain()
    import threading
    assert not [t for t in threading.enumerate() if t.name == "sampling-learn"]


def test_a_novel_project_file_is_untouched(server, tmp_path, limits):
    _tick()
    from src.models.project import Chapter, Manuscript, WriterProject
    folder = tmp_path / "novel"
    folder.mkdir()
    p = WriterProject(name="Harbour", manuscript=Manuscript(title="Harbour"))
    p.manuscript.chapters = [Chapter(id="c1", number=1, content="The tide came in.",
                                     title="One")]
    path = folder / "Harbour.writerproj"
    p.save_project(str(path))
    files = {x: x.read_bytes() for x in folder.rglob("*") if x.is_file()}
    p.project_path = str(path)
    _chat(_client(), p)
    assert controller.drain()
    assert {x: x.read_bytes() for x in folder.rglob("*") if x.is_file()} == files


# ── the two scripts ───────────────────────────────────────────────────

def test_the_shadow_report_reads_the_log(server, tmp_path, limits, capsys):
    sys.path.insert(0, str(ROOT / "scripts"))
    import sampling_shadow_report as rep
    _tick()
    proj = _project(tmp_path)
    _c, g = _chat(_client(), proj)
    _chat(_client(), proj, max_tokens=6000)                    # outside its range
    _chat(_client("coder"), proj)                              # not gated
    log.join_human(g, "good", proj)
    assert controller.drain()
    got = rep.report()
    fast = got["chat · fast (box)"]
    assert fast["episodes"] == 2 and fast["in_shadow"] == 1 and fast["answers"] == 1
    assert fast["out_of_range_share"] == 0.5 and fast["differs_share"] == 1.0
    assert fast["good_today"] == 1.0 and fast["today_because"] == {"out_of_range": 1}
    assert got["chat · coder (box)"]["today_because"] == {"not_gated": 1}
    assert rep.main([]) == 0
    printed = capsys.readouterr().out
    assert "chat · fast (box)" in printed and REPLY_TEXT[:20] not in printed


def test_ship_puts_the_range_and_todays_score_beside_the_policy(server, tmp_path, limits):
    sys.path.insert(0, str(ROOT / "scripts"))
    import sampling_refit
    _tick()
    proj = _project(tmp_path)
    for n in (500, 650, 700):
        _chat(_client(), proj, max_tokens=n)
    assert controller.drain()
    run = tmp_path / "runs" / "chat-test"
    run.mkdir(parents=True)
    import shutil
    shutil.copy(controller.gated_path("chat-fast"), run / "sampling_policy.npz")
    for stem in ("explore", "today"):
        shutil.copy(log.log_path(), run / f"{stem}.jsonl")
    out = tmp_path / "shipped"
    got = sampling_refit.ship("chat-test", runs=tmp_path / "runs", to=out, quiet=True)
    with np.load(got, allow_pickle=False) as z:
        assert int(z["range_n"][0]) == 6
        assert z["range_mean"].shape == (features.CONTEXT_DIM,)
        assert 0.0 <= float(z["baseline_v"][0]) <= 1.0
        assert str(z["run"][0]) == "chat-test"
    assert isinstance(policy.Policy.load(got), policy.LinearPolicy)
    again = sampling_refit.ship("chat-test", runs=tmp_path / "runs", to=out, quiet=True)
    assert again == got and len(list(out.glob("chat-test-*.npz"))) == 1   # the old one kept

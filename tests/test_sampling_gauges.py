"""T.1: the gauges, the four settings and the log. No real model: a fake
server and stand-ins for the MLX functions; every text is invented."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import time
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.ai.sampling import capture, knobs, log, telemetry, verify
from src.ai.sampling.telemetry import Segment, Telemetry

BEFORE = json.loads((Path(__file__).parent / "fixtures" / "sampling_requests_before.json")
                    .read_text(encoding="utf-8"))
REPLY = {"choices": [{"message": {"content": "A reply."}, "finish_reason": "stop"}]}


# ── stand-ins ──────────────────────────────────────────────────────────

class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def server(monkeypatch):
    """A fake server: every request's body, and a reply that may carry
    log-probabilities and timings."""
    import urllib.request
    state = SimpleNamespace(sent=[], reply=REPLY, refuse_logprobs=False)

    def fake_urlopen(req, timeout=None):
        body = req.data.decode("utf-8")
        state.sent.append(body)
        if state.refuse_logprobs and '"logprobs"' in body:
            import urllib.error
            raise urllib.error.HTTPError(req.full_url, 400, "bad", {}, io.BytesIO(b"no"))
        return _Resp(json.dumps(state.reply).encode())
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    return state


def _client(**attrs):
    from src.ai.llm_client import LLMClient, LLMProvider
    c = LLMClient.__new__(LLMClient)
    c.provider = LLMProvider.SERVER
    c.server_url = "http://stand-in:4000/v1"
    c.model = "fast"
    c.api_key = ""
    c.enable_conversation_logging = False
    c._current_messages = []
    for k, v in attrs.items():
        setattr(c, k, v)
    return c


def _task_client():
    from src.ai.task_server import TaskServerClient
    return TaskServerClient.__new__(TaskServerClient)


def _today_requests():
    """The same requests the saved file was made with, before T.1."""
    hist = [{"role": "user", "content": "Earlier."}, {"role": "assistant", "content": "Yes."}]
    c = _client()
    c._generate_server("Tell me about Odile.", "You help a writer.", 300, 0.7, hist)
    c.sampling = {"top_p": 0.95, "min_p": 0.05}
    c._generate_server("Tell me about Odile.", "You help a writer.", 300, 0.7, None)
    t = _task_client()
    msgs = [{"role": "user", "content": "Tell me about Odile."}]
    t._completion("http://stand-in:4000/v1", "fast", "", msgs, 300, 0.7, 60, True, None)
    t._completion("http://stand-in:4000/v1", "fast", "", msgs, 300, 0.7, 60, False, None)


@pytest.fixture
def mlx(monkeypatch):
    """Stand-ins for mlx_lm's generate, stream_generate, make_sampler and
    make_logits_processors, and mlx_vlm's generate."""
    seen = SimpleNamespace(generate=[], processors=[], stream=[], vlm=[])
    lm = types.ModuleType("mlx_lm")

    def generate(model, tok, **k):
        seen.generate.append(k)
        return "words"
    lm.generate = generate

    def stream_generate(model, tok, prompt, **k):
        seen.stream.append(k)
        import mlx.core as mx
        lp = mx.log(mx.array([0.5, 0.25, 0.25]))
        for i, (piece, token) in enumerate([("Wor", 0), ("ds", 1)]):
            yield SimpleNamespace(text=piece, token=token, logprobs=lp, finish_reason=None,
                                  generation_tps=40.0, prompt_tps=200.0, prompt_tokens=10)
        yield SimpleNamespace(text="", token=2, logprobs=lp, finish_reason="stop",
                              generation_tps=40.0, prompt_tps=200.0, prompt_tokens=10)
    lm.stream_generate = stream_generate
    su = types.ModuleType("mlx_lm.sample_utils")
    su.make_sampler = lambda **k: ["sampler", k]

    def make_logits_processors(**k):
        seen.processors.append(k)
        return ["processors", k]
    su.make_logits_processors = make_logits_processors
    lm.sample_utils = su
    vlm = types.ModuleType("mlx_vlm")

    def vlm_generate(model, tok, prompt, **k):
        seen.vlm.append(k)
        return "words"
    vlm.generate = vlm_generate
    monkeypatch.setitem(sys.modules, "mlx_lm", lm)
    monkeypatch.setitem(sys.modules, "mlx_lm.sample_utils", su)
    monkeypatch.setitem(sys.modules, "mlx_vlm", vlm)
    from src.ai import chat_template_fallbacks as ctf
    monkeypatch.setattr(ctf, "apply_chat_template_safe", lambda *a, **k: "PROMPT")
    return seen


def _mlx_client(**attrs):
    from src.ai.llm_client import HuggingFaceConfig, LLMClient
    c = LLMClient.__new__(LLMClient)
    c._mlx_model, c._mlx_tokenizer = "m", "t"
    c.hf_config = HuggingFaceConfig(model_id="m/gemma-4", use_local=True)
    for k, v in attrs.items():
        setattr(c, k, v)
    return c


def _project(tmp_path, name="Harbour"):
    path = tmp_path / f"{name}.json"
    path.write_text("{}", encoding="utf-8")
    return SimpleNamespace(project_path=str(path), name=name, characters=[], places=[])


# ── 1. with sampling unset, byte for byte ─────────────────────────────

def test_with_sampling_unset_the_server_requests_are_as_they_were(server):
    _today_requests()
    assert server.sent == BEFORE["server"]


def test_with_the_log_allowed_but_nothing_recording_the_requests_are_as_they_were(
        server, monkeypatch):
    monkeypatch.setattr(log, "_FORCED", True)
    _today_requests()
    assert server.sent == BEFORE["server"]


def test_with_sampling_unset_the_mlx_call_is_as_it_was(mlx):
    assert _mlx_client()._generate_mlx_loaded("p", "sys", 20, 0.8) == "words"
    assert [{"generate": dict(k, sampler=list(k["sampler"]))} for k in mlx.generate] \
        == BEFORE["mlx"]
    assert mlx.processors == [] and mlx.stream == []


def test_today_sends_no_extra_field():
    for task in knobs.TASKS:
        point = knobs.today(task, "fast", 0.7)
        assert point.levels == knobs.TODAY_LEVELS
        assert point.settings.sampling() == {}
        assert point.settings.temperature == 0.7


# ── 2. repetition_penalty reaches both engines ────────────────────────

def test_repetition_penalty_reaches_the_server(server):
    _client(sampling={"repetition_penalty": 1.1})._generate_server("Hi.", None, 50, 0.7)
    t = _task_client()
    t.sampling = {"repetition_penalty": 1.18}
    t._completion("http://stand-in:4000/v1", "fast", "", [{"role": "user", "content": "Hi."}],
                  50, 0.7, 60, True, None)
    first, second = (json.loads(b) for b in server.sent)
    assert first["repetition_penalty"] == 1.1 and "logprobs" not in first
    assert second["repetition_penalty"] == 1.18
    assert second["chat_template_kwargs"] == {"enable_thinking": False}


def test_repetition_penalty_reaches_mlx_as_a_logits_processor(mlx):
    c = _mlx_client(sampling={"repetition_penalty": 1.1, "min_p": 0.05})
    assert c._generate_mlx_loaded("p", None, 20, 0.7) == "words"
    assert mlx.processors == [{"repetition_penalty": 1.1}]
    call = mlx.generate[0]
    assert call["logits_processors"] == ["processors", {"repetition_penalty": 1.1}]
    assert call["sampler"] == ["sampler", {"temp": 0.7, "min_p": 0.05}]


def test_repetition_penalty_of_one_sends_nothing_to_mlx(mlx):
    _mlx_client(sampling={"repetition_penalty": 1.0})._generate_mlx_loaded("p", None, 20, 0.7)
    assert "logits_processors" not in mlx.generate[0] and mlx.processors == []


def test_repetition_penalty_reaches_the_vlm_fallback(mlx):
    def broken(*a, **k):
        raise RuntimeError("a model mlx_lm cannot run")
    sys.modules["mlx_lm"].generate = broken
    _mlx_client(sampling={"repetition_penalty": 1.05})._generate_mlx_loaded("p", None, 20, 0.6)
    assert mlx.vlm[0]["repetition_penalty"] == 1.05 and mlx.vlm[0]["temperature"] == 0.6


def test_settings_of_the_grid():
    s = knobs.settings_of((4, 0, 3, 3), 0.7)
    assert s == knobs.Settings(1.0, 0.80, 0.10, 1.18)
    assert s.sampling() == {"top_p": 0.80, "min_p": 0.10, "repetition_penalty": 1.18}
    assert knobs.settings_of((0, 3, 0, 0), 0.5).temperature == 0.3       # held at 0.3
    assert knobs.settings_of((4, 3, 0, 0), 1.2).temperature == 1.3       # held at 1.3
    assert knobs.settings_of((2, 3, 0, 0), 0.2).temperature == 0.2       # today is never moved
    with pytest.raises(ValueError):
        knobs.settings_of((5, 0, 0, 0))
    assert knobs.family("chat") == "prose" and knobs.family("critique") == "exact"
    assert knobs.SIZES == (5, 4, 4, 4)


# ── 3. the gauges ─────────────────────────────────────────────────────

LOOPED = ("The tide came in. " * 6) + "She waited by the door and the tide came in again."
VARIED = ("Odile climbed the spiral stair each evening to polish the great lens. Below her "
          "the harbour lights came on one by one, and a ferry pushed out against the swell. "
          "She counted the boats, wrote the weather in her book, and listened for the bell.")


def test_a_looped_text_against_a_varied_one():
    a, b = Telemetry("chat"), Telemetry("chat")
    ga, gb = a.add(Segment(LOOPED)), b.add(Segment(VARIED))
    assert ga["loop"] == 1.0 and gb["loop"] == 0.0
    assert ga["rep4"] > 0.5 and gb["rep4"] == 0.0
    assert ga["distinct3"] < gb["distinct3"]
    assert ga["longest_repeat"] > gb["longest_repeat"]


def test_a_name_repeated_is_not_a_loop():
    text = ("Captain Mara Quill Vane opened the gate. Then Captain Mara Quill Vane crossed the "
            "yard, and Captain Mara Quill Vane knocked twice.")
    plain, named = Telemetry("chat"), Telemetry("chat", names=["Captain Mara Quill Vane"])
    assert plain.add(Segment(text))["rep4"] > 0
    assert named.add(Segment(text))["rep4"] == 0.0


def test_text_copied_from_its_prompt_and_quoted_text_left_out():
    prompt = "Rewrite this: the old ferryman rowed slowly across the grey river at dawn."
    copied = "the old ferryman rowed slowly across the grey river at dawn, and sang."
    assert Telemetry("rephrase", prompt=prompt).add(Segment(copied))["copied"] > 0.5
    quoted = Telemetry("revise", prompt=prompt,
                       quoted=["the old ferryman rowed slowly across the grey river at dawn"])
    assert quoted.add(Segment(copied))["copied"] == 0.0
    assert Telemetry("chat", prompt=prompt).add(Segment(VARIED))["copied"] == 0.0


def test_with_and_without_log_probabilities():
    t = Telemetry("chat", max_tokens=10)
    g = t.add(Segment("Yes, it was.", tokens=["Yes", ",", " it", " was", "."],
                      logprobs=[-0.01, -0.02, -1.0, -2.0, -0.001]))
    assert g["has_logprobs"] == 1.0 and g["has_entropy"] == 0.0
    assert g["surp_mean"] == pytest.approx((0.01 + 0.02 + 1.0 + 2.0 + 0.001) / 5)
    assert g["surp_max"] == 2.0 and g["surp_certain"] == pytest.approx(3 / 5)
    assert g["share_used"] == pytest.approx(0.5)
    g2 = t.add(Segment(" No.", tokens=[" No", "."], logprobs=[-0.5, -0.5],
                       entropies=[0.7, 0.9], finished=False, finish_reason="length"))
    assert g2["surp_change"] == pytest.approx(0.5 - g["surp_mean"])
    assert g2["has_entropy"] == 1.0 and g2["ent_mean"] == pytest.approx(0.8)
    assert t.average("surp_mean") == pytest.approx((g["surp_mean"] + 0.5) / 2)
    bare = Telemetry("chat").add(Segment("Yes, it was."))
    assert bare["has_logprobs"] == 0.0 and bare["surp_mean"] == 0.0
    assert bare["has_entropy"] == 0.0


def test_latency_and_early_checks():
    t = Telemetry("chat", usual_speed=60.0, barred=["suddenly"], private=["Rue Lamarck 14"])
    g = t.add(Segment("Suddenly she left for Rue Lamarck 14. A shiver ran down her spine.",
                      timings={"tokens_per_s": 30.0, "prompt_ms": 100.0, "predicted_ms": 300.0,
                               "cache_share": 0.5}))
    assert g["speed_ratio"] == pytest.approx(0.5) and g["prompt_share"] == pytest.approx(0.25)
    assert g["cache_share"] == 0.5 and g["barred"] == 1.0 and g["flag"] == 1.0
    assert g["stock_per_100"] > 0


def test_the_gauges_are_quick():
    t = Telemetry("chat", names=["Odile"], prompt=VARIED, max_tokens=6000)
    seg = Segment(VARIED, tokens=VARIED.split(), logprobs=[-0.3] * len(VARIED.split()))
    t.add(seg)
    start = time.perf_counter()
    for _ in range(50):
        t.add(seg)
    per = (time.perf_counter() - start) / 50
    assert per < 0.005            # about 0.3 ms here; generous for a busy test machine


# ── 4. the layout and its version ─────────────────────────────────────

#: Pinned: change OBS_LAYOUT and this test fails until OBS_VERSION is raised
#: and the new layout's hash is added here.
LAYOUTS = {1: "6dc3"}


def test_the_layout_and_the_vector_agree():
    t = Telemetry("beat", kind="spoken", engine="mlx", max_tokens=400, version=(2, 3))
    t.add(Segment(VARIED), applied=(1, 2, 3, 0), moves=(-1, 0, 1, 0), dwell=(0, 2, 0, 5))
    x = t.obs()
    assert x.shape == (telemetry.OBS_DIM,) == (len(telemetry.OBS_LAYOUT),)
    assert len(set(telemetry.OBS_LAYOUT)) == telemetry.OBS_DIM
    v = t.values()
    for i, name in enumerate(telemetry.OBS_LAYOUT):
        assert x[i] == pytest.approx(max(-5.0, min(5.0, v[name])), abs=1e-6)
    assert x[telemetry.INDEX["task_beat"]] == 1 and x[telemetry.INDEX["kind_spoken"]] == 1
    assert x[telemetry.INDEX["engine_mlx"]] == 1
    assert x[telemetry.INDEX["move_temperature"]] == -1
    assert x[telemetry.INDEX["level_min_p"]] == pytest.approx(1.0)
    import numpy as np
    scaled = t.obs((np.ones(telemetry.OBS_DIM), np.full(telemetry.OBS_DIM, 0.5)))
    assert scaled.dtype == np.float32 and float(scaled.min()) >= -5 and float(scaled.max()) <= 5


def test_a_changed_layout_needs_a_changed_version():
    digest = hashlib.sha256("\n".join(telemetry.OBS_LAYOUT).encode()).hexdigest()[:4]
    assert telemetry.OBS_VERSION in LAYOUTS, "add the new version's hash to LAYOUTS"
    assert LAYOUTS[telemetry.OBS_VERSION] == digest, (
        f"OBS_LAYOUT changed (now {digest}): raise OBS_VERSION and pin the new hash")


# ── 5. the limiter ────────────────────────────────────────────────────

def test_the_limiter():
    lim = knobs.Limiter()
    applied, moves = lim.apply((0, 0, 3, 3))                 # the first segment: as asked
    assert applied == (0, 0, 3, 3) and moves == (0, 0, 0, 0)
    applied, moves = lim.apply((4, 3, 3, 0))                 # then one level a segment
    assert applied == (1, 1, 3, 2) and moves == (1, 1, 0, -1)
    applied, moves = lim.apply((4, 3, 0, 0))                 # a dwell of one: those hold
    assert applied == (1, 1, 2, 2) and moves == (0, 0, -1, 0)
    assert lim.dwell == (1, 1, 0, 1)
    applied, moves = lim.apply((4, 3, 0, 0))
    assert applied == (2, 2, 2, 1) and moves == (1, 1, 0, -1)
    lim.reset()
    assert lim.current == knobs.TODAY_LEVELS and lim.segments == 0


# ── 6. verify calls the existing checks ───────────────────────────────

def test_verify_for_the_chat_gives_the_existing_checks_parts(tmp_path):
    from src.ai import adapter, reply_checks
    from src.ai.output_sanitizer import is_degenerate_output
    from src.ai.rewrite_quality import stock_phrases_in
    proj = _project(tmp_path)
    text = "A shiver ran down her spine. Her heart pounded in her chest. She went to Ch 4"
    got = verify.verify("chat", text, project=proj, finish="stop", avoid=[])
    house = reply_checks.notes(proj, text, None)
    stock = stock_phrases_in(text, [])
    want = {"answered": 0.0 if adapter.llm_failed(text) else 1.0,
            "prose": 0.0 if is_degenerate_output(text) else 1.0, "finished": 1.0,
            "house_rules": 1 / (1 + len(house)),
            "stock": 1.0 if not stock else 0.5 if len(stock) == 1 else 0.0}
    assert got.parts == want and not got.hard_failure
    assert got.score == pytest.approx(sum(want.values()) / len(want))
    cut = verify.verify("chat", text, project=proj, finish="length", avoid=[])
    assert cut.parts["finished"] == 0.0
    assert verify.verify("chat", "", avoid=[]).hard_failure


def test_verify_for_a_rewrite_gives_check_rewrites_parts():
    from src.ai.rewrite_quality import check_rewrite
    original = "Mara walked to the door. She opened it slowly and looked out at the rain."
    candidate = "Mara crossed to the door. She eased it open and looked out at the rain."
    got = verify.verify("rephrase", candidate, original=original, known_names=["Mara"],
                        avoid=[])
    chk = check_rewrite(original, candidate, known_names=["Mara"], avoid=[])
    assert got.parts == verify.rewrite_parts(chk)
    assert got.parts["serious"] == (1.0 if chk.ok else 0.0)


def test_verify_for_a_beat_gives_draft_checks_parts():
    from src.ai import draft_checks
    text = "Mara crossed the yard and knocked twice on the smithy door"
    beat = draft_checks.Beat(title="The smithy", people=["Mara", "Tobin"])
    got = verify.verify("beat", text, beat=beat, known_names=["Mara", "Tobin"])
    found = draft_checks.check(text, beat=beat, known_names=["Mara", "Tobin"])
    assert got.parts == verify.beat_parts(found)
    assert got.parts["plan"] == 0.0 and got.parts["prose"] == 0.0     # Tobin missing; stopped


def test_verify_set_scores_versions_together():
    a = "She left the house at dawn and walked to the harbour in the rain."
    got = verify.verify_set([a, a, "Rain fell on the harbour as she arrived, late and cold."])
    assert got.parts["twins"] == pytest.approx(2 / 3)
    assert got.parts["openings"] == pytest.approx(2 / 3)


# ── 7. the log ────────────────────────────────────────────────────────

def _step(**over):
    row = {"episode": "e1", "generation": "g1", "step": 0, "engine": "box", "model": "fast",
           "task": "chat", "family": "prose", "obs": [0.1, 0.2], "target": [2, 3, 0, 0],
           "applied": [2, 3, 0, 0], "propensity": 1.0, "policy": "today",
           "verdict": {"score": 0.9, "hard_failure": False, "parts": {}, "why": []},
           "gauges": {"surp_mean": 0.4, "has_logprobs": 1.0}, "temperature": 0.7}
    row.update(over)
    return row


def test_nothing_is_written_while_the_log_is_not_enabled(tmp_path):
    assert log.ENABLED() is False
    assert log.write(_step()) is False
    assert not log.log_path().exists()
    assert capture.start("chat") is None


def test_nothing_is_written_for_a_project_that_keeps_its_ratings_to_itself(
        tmp_path, monkeypatch):
    from src.data import ratings_privacy
    monkeypatch.setattr(log, "_FORCED", True)
    proj = _project(tmp_path)
    assert ratings_privacy.set_private(proj.project_path, True)
    assert log.write(_step(), proj) is False and capture.start("chat", proj) is None
    assert not log.log_path().exists()


def test_nothing_is_written_for_a_private_project(tmp_path, monkeypatch):
    from src.ai import own_machines
    monkeypatch.setattr(log, "_FORCED", True)
    proj = _project(tmp_path)
    monkeypatch.setattr(own_machines, "kept", lambda p=None: True)
    assert log.write(_step(), proj) is False and capture.start("chat", proj) is None
    assert not log.log_path().exists()


def test_an_exact_task_and_write_mode_are_not_recorded(monkeypatch):
    monkeypatch.setattr(log, "_FORCED", True)
    assert capture.start("critique") is None and capture.start("writer") is None
    assert capture.start("chat") is not None


def test_a_chat_reply_is_logged_with_no_text(tmp_path, server, monkeypatch):
    monkeypatch.setattr(log, "_FORCED", True)
    planted = "The lighthouse keeper hid the brass key under the third step"
    server.reply = {"choices": [{"message": {"content": planted + "."}, "finish_reason": "stop",
                                 "logprobs": {"content": [
                                     {"token": "The", "logprob": -0.2},
                                     {"token": " lighthouse", "logprob": -1.5}]}}],
                    "timings": {"prompt_n": 10, "cache_n": 30, "prompt_ms": 50,
                                "predicted_ms": 150, "predicted_per_second": 60}}
    proj = _project(tmp_path)
    c = _client()
    rec = capture.start("chat", proj)
    text = c.generate_text(planted, "You help a writer.", max_tokens=300, temperature=0.7)
    assert text == planted + "."
    sent = json.loads(server.sent[-1])
    assert sent["logprobs"] is True                          # only while recording
    gid = capture.end(rec, text, llm=c, temperature=0.7, max_tokens=300, prompt=planted,
                      finish=c.last_finish)
    assert gid and capture.active() is None
    raw = log.log_path().read_text(encoding="utf-8")
    assert "lighthouse" not in raw and "brass" not in raw and planted not in raw
    rows = log.read()
    assert len(rows) == 1
    row = rows.steps[0]
    assert row["task"] == "chat" and row["model"] == "fast" and row["engine"] == "box"
    assert row["applied"] == list(knobs.TODAY_LEVELS) and row["propensity"] == 1.0
    assert row["policy"] == "today" and row["obs_version"] == telemetry.OBS_VERSION
    assert len(row["obs"]) == telemetry.OBS_DIM
    assert row["gauges"]["has_logprobs"] == 1.0
    assert row["gauges"]["surp_mean"] == pytest.approx(0.85)
    assert row["verdict"]["hard_failure"] is False and row["human"] is None
    # the next request, not recording, is today's again
    c._generate_server("Hi.", None, 50, 0.7)
    assert "logprobs" not in json.loads(server.sent[-1])


def test_logprobs_never_at_temperature_zero_and_a_refusal_asks_as_before(server, monkeypatch):
    monkeypatch.setattr(log, "_FORCED", True)
    capture.start("chat")
    _client()._generate_server("Hi.", None, 50, 0.0)
    assert "logprobs" not in json.loads(server.sent[-1])
    server.refuse_logprobs = True
    assert _client()._generate_server("Hi.", None, 50, 0.7) == "A reply."
    assert "logprobs" in json.loads(server.sent[-2]) and "logprobs" not in json.loads(server.sent[-1])
    capture.stop()


def test_the_task_server_asks_for_logprobs_only_while_recording(server, monkeypatch):
    monkeypatch.setattr(log, "_FORCED", True)
    msgs = [{"role": "user", "content": "Hi."}]
    rec = capture.start("chat")
    _task_client()._completion("http://stand-in:4000/v1", "fast", "", msgs, 50, 0.7, 60, True,
                               None)
    sent = json.loads(server.sent[-1])
    assert sent["logprobs"] is True and sent["chat_template_kwargs"]
    assert len(rec.passes) == 1
    capture.stop()
    _task_client()._completion("http://stand-in:4000/v1", "fast", "", msgs, 50, 0.7, 60, True,
                               None)
    assert server.sent[-1] == BEFORE["server"][2].replace("Tell me about Odile.", "Hi.") \
        .replace('"max_tokens": 300', '"max_tokens": 50')


def test_mlx_recording_keeps_tokens_logprobs_and_entropy(mlx, monkeypatch):
    pytest.importorskip("mlx.core")
    monkeypatch.setattr(log, "_FORCED", True)
    rec = capture.start("chat")
    assert _mlx_client()._generate_mlx_loaded("p", None, 20, 0.7) == "Words"
    assert mlx.generate == [] and mlx.stream[0]["sampler"] == ["sampler", {"temp": 0.7}]
    p = rec.passes[0]
    assert p.engine == "mlx" and p.tokens == ["Wor", "ds"]
    assert p.logprobs == pytest.approx([-0.6931, -1.3863], abs=1e-3)
    assert p.entropies[0] == pytest.approx(1.0397, abs=1e-3)       # of (0.5, 0.25, 0.25)
    assert p.finish == "stop"
    capture.stop()


def test_a_human_answer_is_joined_later(monkeypatch):
    monkeypatch.setattr(log, "_FORCED", True)
    assert log.write(_step(generation="g7"))
    assert log.write(_step(generation="g8", episode="e2"))
    assert log.join_human("g7", "rambling")
    assert not log.join_human("g7", "a sentence the writer typed")
    got = log.read()
    by = {r["generation"]: r for r in got}
    assert by["g7"]["human"] == {"label": "rambling", "worth": -0.5}
    assert by["g8"]["human"] is None and got.answers == 1


def test_a_damaged_line_is_skipped_and_counted(monkeypatch):
    monkeypatch.setattr(log, "_FORCED", True)
    assert log.write(_step())
    with open(log.log_path(), "a", encoding="utf-8") as f:
        f.write('{"v": 1, "episode": "e9", "step"\n')
        f.write("not json at all\n")
    assert log.write(_step(generation="g2"))
    got = log.read()
    assert len(got) == 2 and got.skipped == 2


def test_a_line_holding_text_or_an_unknown_field_is_refused(monkeypatch):
    monkeypatch.setattr(log, "_FORCED", True)
    assert not log.write(_step(model="a model name with words in it"))
    assert not log.write(_step(reply="The keeper hid the key."))
    assert not log.write(_step(gauges={"note": "she wept by the window"}))
    assert not log.log_path().exists()


def test_a_generation_still_succeeds_when_the_log_cannot_be_written(
        tmp_path, server, monkeypatch):
    blocker = tmp_path / "a_file"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setattr(log, "log_path", lambda: blocker / "sampling_log.jsonl")
    monkeypatch.setattr(log, "_FORCED", True)
    c = _client()
    rec = capture.start("chat")
    text = c.generate_text("Hello there.", None, max_tokens=50, temperature=0.7)
    assert text == "A reply."
    assert capture.end(rec, text, llm=c, temperature=0.7, max_tokens=50) == ""
    assert capture.active() is None


# ── 8. the baseline ───────────────────────────────────────────────────

def test_the_baseline_and_band_from_the_log(tmp_path, monkeypatch):
    from src.ai.sampling import baseline
    monkeypatch.setattr(log, "_FORCED", True)
    for i in range(10):
        log.write(_step(generation=f"g{i}", episode=f"e{i}",
                        verdict={"score": 0.5 + i * 0.05, "hard_failure": i == 0, "parts": {},
                                 "why": []},
                        gauges={"surp_mean": 0.1 * i, "has_logprobs": 1.0}))
    log.write(_step(generation="x", policy="explore-v1"))         # not today: left out
    result = baseline.compute(log.read().steps)
    row = result["groups"]["chat|box|fast"]
    assert row["n"] == 10 and row["hard_failures"] == 1 and row["few"]
    assert row["b"] == pytest.approx(sum(0.5 + i * 0.05 for i in range(10)) / 10, abs=1e-4)
    passed = [0.1 * i for i in range(10) if i != 0 and 0.5 + i * 0.05 >= baseline.PASSED]
    assert row["band_n"] == len(passed)
    assert row["band"][0] <= row["band"][1]
    assert baseline.save(result)
    assert baseline.for_task("chat", "box", "fast")["b"] == row["b"]


def test_the_baseline_script_runs_on_a_log(tmp_path, monkeypatch):
    import importlib.util
    monkeypatch.setattr(log, "_FORCED", True)
    log.write(_step())
    spec = importlib.util.spec_from_file_location(
        "sampling_baseline", Path(__file__).resolve().parent.parent / "scripts"
        / "sampling_baseline.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out, report = tmp_path / "b.json", tmp_path / "report.json"
    assert mod.main(["--log", str(log.log_path()), "--out", str(out),
                     "--report", str(report)]) == 0
    assert json.loads(out.read_text())["groups"]["chat|box|fast"]["n"] == 1
    assert json.loads(report.read_text())["read"]["steps"] == 1


# ── 9. the app never imports Gymnasium ────────────────────────────────

def test_no_module_the_app_loads_imports_gymnasium():
    folder = Path(__file__).resolve().parent.parent / "src" / "ai" / "sampling"
    for f in folder.glob("*.py"):
        if f.name == "env.py":
            continue
        assert "gymnasium" not in f.read_text(encoding="utf-8"), f.name

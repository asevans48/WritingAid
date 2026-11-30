"""Before the box pieces: three fixes (piece S.2).

1. An empty answer after thinking is asked once more with thinking off, at
   the same allowance; where thinking is on the allowance includes room for
   it; Always on is not overridden; Always off never thinks; a request that
   fits and is answered is sent as before.
2. Tests can never load a real model (``tests/run_guards.py``).
3. No LanguageTool server outlives its test process.

A stand-in server on 127.0.0.1; no real model; the fake "servers" in the
LanguageTool tests are sleeping Python processes this test starts.
"""

import os
import signal
import subprocess
import sys
import textwrap
import time
import types
from pathlib import Path

import pytest

from src.ai import box_route, model_server, server_profiles, task_model, task_server
from src.ai.context_budget import THINKING
from src.config import creativeos_config as cc
from tests import run_guards
from tests.test_server_as_connection import Box, FakeLLM, client, setup_model

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def cfg(tmp_path, monkeypatch):
    folder = tmp_path / "creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / "no_legacy.json")
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    monkeypatch.setattr(box_route, "POLL_FIRST", 0.05)
    task_model.forget()
    server_profiles.reset_memory(answered_too=True)
    yield cc.get_creativeos_config()
    task_model.forget()
    server_profiles.reset_memory(answered_too=True)
    task_server.set_notifier(None)


@pytest.fixture
def boxes():
    made = []

    def make(**kw):
        b = Box(**kw)
        made.append(b)
        return b
    yield make
    for b in made:
        b.close()


@pytest.fixture
def notices():
    said = []
    task_server.set_notifier(said.append)
    yield said
    task_server.set_notifier(None)


def thinks_away(payload):
    """The box's `fast` as L.4 met it: with thinking on, the whole allowance
    goes on thinking and nothing is answered; with it off, an answer."""
    if (payload.get("chat_template_kwargs") or {}).get("enable_thinking") is False:
        return {"choices": [{"message": {"content": "Mara: fear 5."},
                             "finish_reason": "stop"}]}
    return {"choices": [{"message": {"content": "", "reasoning_content": "Let me think…"},
                         "finish_reason": "length"}]}


def posts(box):
    return [r[3] for r in box.posts_to("/v1/chat/completions")]


# ── 1. Thinking ──────────────────────────────────────────────────────

def test_an_empty_answer_after_thinking_is_asked_once_more_with_thinking_off(boxes, notices):
    """No setup (L.4's case): a 700-token reading spent thinking gets its
    answer from one more ask with thinking off, at the same allowance, and
    nothing is said."""
    box = boxes(reply=thinks_away)
    got = client(box.url, model="fast").generate_text("Read this passage.", max_tokens=700)
    assert got == "Mara: fear 5."
    first, second = posts(box)
    assert "chat_template_kwargs" not in first and first["max_tokens"] == 700
    assert second["chat_template_kwargs"] == {"enable_thinking": False}
    assert second["max_tokens"] == 700                  # not doubled
    assert second["messages"] == first["messages"]
    assert notices == []


def test_a_request_that_fits_and_is_answered_is_sent_as_before(boxes):
    """No setup and an answer: one request, byte for byte what model_server
    sent before S.2 (rule 11)."""
    box, old = boxes(), boxes()
    msgs = [{"role": "system", "content": "Be brief."}, {"role": "user", "content": "Hello"}]
    model_server.chat(old.url, "fast", msgs, max_tokens=700, temperature=0.4)
    assert client(box.url, model="fast").generate_text(
        "Hello", "Be brief.", max_tokens=700, temperature=0.4) == "Blue."
    assert box.bodies == old.bodies and len(box.bodies) == 1


def test_where_thinking_is_on_the_allowance_has_room_for_it(boxes):
    """Test saw the model think and thinking stays on for a long read: the
    allowance asked for is the reply's plus L.7's 2,048 for the thinking."""
    box = boxes(think=True)
    setup_model(box.url, "fast", thinks=True, thinking_off=True)
    client(box.url, model="fast").generate_text("Read this passage.", max_tokens=700)
    (only,) = posts(box)
    assert only["max_tokens"] == 700 + THINKING and "chat_template_kwargs" not in only
    client(box.url, model="fast").generate_text("Name a colour.", max_tokens=100)
    short = posts(box)[-1]                               # thinking off: no room added
    assert short["max_tokens"] == 100 and short["chat_template_kwargs"]


def test_a_set_up_model_that_still_thinks_its_answer_away_is_asked_again_with_it_off(boxes):
    box = boxes(reply=thinks_away)
    setup_model(box.url, "fast", thinks=True, thinking_off=True)
    got = client(box.url, model="fast").generate_text("Read this passage.", max_tokens=700)
    assert got == "Mara: fear 5."
    first, second = posts(box)
    assert first["max_tokens"] == second["max_tokens"] == 700 + THINKING
    assert second["chat_template_kwargs"] == {"enable_thinking": False}


def test_always_on_is_not_overridden(boxes, notices):
    """Test saw it think and the "Thinking can be turned off" tick is clear:
    never asked with thinking off; an empty answer is no answer, said."""
    box = boxes(reply=thinks_away)
    setup_model(box.url, "fast", thinks=True, thinking_off=False)
    llm = client(box.url, model="fast", stand_in=FakeLLM())
    assert llm.generate_text("Read this passage.", max_tokens=700) == "the stand-in's answer"
    (only,) = posts(box)
    assert "chat_template_kwargs" not in only and only["max_tokens"] == 700 + THINKING
    assert "thinking" in notices[0]


def test_always_off_never_thinks(boxes):
    box = boxes(reply=thinks_away)
    setup_model(box.url, "fast", thinks=True, thinking_off=True, always_off=True)
    llm = client(box.url, model="fast")
    assert llm.generate_text("Read the chapter.", max_tokens=4000) == "Mara: fear 5."
    assert llm.generate_text("Name a colour.", max_tokens=50) == "Mara: fear 5."
    sent = posts(box)
    assert len(sent) == 2
    assert all(p["chat_template_kwargs"] == {"enable_thinking": False} for p in sent)
    assert [p["max_tokens"] for p in sent] == [4000, 50]     # no thinking room


def test_still_empty_with_thinking_off_is_no_answer_and_said(boxes, notices):
    box = boxes(reply=lambda p: {"choices": [{"message": {"content": ""},
                                              "finish_reason": "stop"}]})
    llm = client(box.url, model="fast", stand_in=FakeLLM())
    assert llm.generate_text("Read this.", max_tokens=700) == "the stand-in's answer"
    assert len(posts(box)) == 2
    assert "thinking off" in notices[0] and not task_server.is_down(box.url)


def test_the_context_guard_and_the_request_agree_on_thinking():
    """L.7's room and S.2's allowance use the same rule."""
    on = {"thinks": True, "thinking_off": True, "always_off": False}
    assert task_server.thinking_off_for(on, 100) and not task_server.thinking_off_for(on, 700)
    assert task_server.thinking_room(on, False) == THINKING
    assert task_server.thinking_room({"thinks": None}, False) == 0     # no setup
    assert task_server.thinking_always_on({"thinks": True, "thinking_off": False})
    assert not task_server.thinking_always_on({"thinks": None, "thinking_off": False})


# ── 2. No real model in a test ───────────────────────────────────────

LIBRARY_LOADERS = [
    ("mlx_lm", lambda m: m.load("mlx-community/gemma-4-12b-it-4bit")),
    ("mlx_lm.utils", lambda m: m.load("mlx-community/gemma-4-12b-it-4bit")),
    ("mlx_vlm", lambda m: m.load("mlx-community/gemma-4-12b-it-4bit")),
    ("transformers", lambda m: m.AutoModelForCausalLM.from_pretrained("google/gemma-2b")),
    ("transformers", lambda m: m.pipeline("text-generation", model="google/gemma-2b")),
    ("diffusers", lambda m: m.DiffusionPipeline.from_pretrained("some/pipeline")),
    ("peft", lambda m: m.PeftModel.from_pretrained(None, "some/adapter")),
    ("mlx_audio.tts.utils", lambda m: m.load_model("some/voice")),
]


@pytest.mark.parametrize("module,call", LIBRARY_LOADERS,
                         ids=["mlx_lm", "mlx_lm.utils", "mlx_vlm", "transformers",
                              "pipeline", "diffusers", "peft", "mlx_audio"])
def test_each_library_loader_raises_under_pytest(module, call, refused_model_loads):
    mod = pytest.importorskip(module)
    with pytest.raises(run_guards.RealModelInTest, match="real model"):
        call(mod)
    assert refused_model_loads


def test_the_apps_mlx_loader_is_caught(refused_model_loads):
    pytest.importorskip("mlx_lm")
    from src.ai import mlx_utils
    with pytest.raises(Exception, match="real model"):
        mlx_utils.load_mlx_model("mlx-community/no-such-model-4bit")
    assert any("mlx_lm.load" in a for a in refused_model_loads)


def test_the_trained_model_loader_is_caught(refused_model_loads, monkeypatch, tmp_path):
    """model_cache's trained-model path (the tokenizer faked: not weights)."""
    transformers = pytest.importorskip("transformers")
    monkeypatch.setattr(transformers.AutoTokenizer, "from_pretrained",
                        classmethod(lambda cls, *a, **k: "tok"))
    from src.ai import model_cache
    entry = types.SimpleNamespace(path=str(tmp_path / "trained"), base_model="", id="mine",
                                  framework="transformers", is_adapter=False,
                                  metadata={})
    cache = model_cache.LoadedModelCache(max_ram_gb=1.0)
    with pytest.raises(run_guards.RealModelInTest):
        cache._load(entry)
    assert refused_model_loads


def test_a_caught_guard_error_is_still_recorded(refused_model_loads):
    """Code that swallows the error does not hide the load: the autouse
    fixture fails such a test (this one asked to see the attempts)."""
    mod = pytest.importorskip("mlx_lm")
    try:
        mod.load("x/y")
    except Exception:
        pass
    assert len(refused_model_loads) == 1


def test_a_test_that_hands_in_a_fake_passes(monkeypatch):
    fake = types.ModuleType("mlx_lm")
    fake.load = lambda model_id, **k: ("fake model", "fake tokenizer")
    monkeypatch.setitem(sys.modules, "mlx_lm", fake)
    from src.ai import mlx_utils
    monkeypatch.setattr(mlx_utils, "guard_torchvision_if_mismatched", lambda: None)
    monkeypatch.setattr(mlx_utils, "ensure_torchvision_usable", lambda: None)
    assert mlx_utils._load_with_fallback("m/fake") == ("fake model", "fake tokenizer")
    assert run_guards.attempts == []


# ── 3. No LanguageTool server left behind ────────────────────────────

SLEEPER = [sys.executable, "-c", "import time; time.sleep(120)"]


def _env():
    env = dict(os.environ)
    env.pop(run_guards.RUN_FILE_ENV, None)
    env["PYTHONPATH"] = str(ROOT)
    return env


def _stop(pid):
    try:
        os.kill(pid, signal.SIGKILL)
    except OSError:
        pass


def test_the_language_tool_library_is_watched():
    server = pytest.importorskip("language_tool_python.server")
    assert getattr(server.LanguageTool._start_local_server, "_writingaid_watched", False)


def test_a_server_started_by_a_killed_test_process_is_stopped(tmp_path):
    """A stand-in test process starts a "server" through the same wrapper
    LanguageTool's start goes through, then is killed (no atexit, no
    teardown): the server is gone within a few seconds."""
    script = tmp_path / "test_process.py"
    script.write_text(textwrap.dedent(f"""
        import subprocess, sys, time
        from tests import run_guards

        class Tool:
            def _start_local_server(self):
                self._server = subprocess.Popen({SLEEPER!r})

        tool = Tool()
        run_guards._watched_start(Tool._start_local_server)(tool)
        print(tool._server.pid, flush=True)
        time.sleep(120)
    """))
    proc = subprocess.Popen([sys.executable, str(script)], stdout=subprocess.PIPE, text=True,
                            env=_env(), cwd=str(ROOT))
    pid = None
    try:
        pid = int(proc.stdout.readline().strip())
        made = run_guards._start_time(pid)
        assert made is not None                          # running
        time.sleep(0.6)                                  # the watcher is up
        assert not run_guards.wait_gone(pid, made, 0.2)  # still running while its parent is
        proc.send_signal(signal.SIGKILL)
        proc.wait(10)
        assert run_guards.wait_gone(pid, made, 10)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(5)
        if pid:
            _stop(pid)
        proc.stdout.close()


def test_the_sweep_stops_only_recorded_servers_of_this_run():
    ours = subprocess.Popen(SLEEPER)
    other = subprocess.Popen(SLEEPER)                    # started by something else
    try:
        records = [(ours.pid, run_guards._start_time(ours.pid))]
        reused = [(other.pid, run_guards._start_time(other.pid) - 100)]   # id reused
        assert run_guards.sweep(reused) == []
        assert run_guards.sweep(records, wait=5) == [ours.pid]
        assert ours.wait(5) is not None
        assert other.poll() is None                      # never touched
    finally:
        for p in (ours, other):
            if p.poll() is None:
                p.kill()
            p.wait(5)


def test_a_server_whose_parent_is_the_writers_main_py_is_never_stopped(tmp_path):
    app = tmp_path / "main.py"
    app.write_text(textwrap.dedent(f"""
        import subprocess, time
        server = subprocess.Popen({SLEEPER!r})
        print(server.pid, flush=True)
        time.sleep(120)
    """))
    proc = subprocess.Popen([sys.executable, str(app)], stdout=subprocess.PIPE, text=True,
                            env=_env())
    pid = None
    try:
        pid = int(proc.stdout.readline().strip())
        made = run_guards._start_time(pid)
        assert run_guards.sweep([(pid, made)], wait=1) == []
        assert not run_guards.wait_gone(pid, made, 0.3)
    finally:
        proc.kill()
        proc.wait(5)
        if pid:
            _stop(pid)
        proc.stdout.close()


def test_the_retry_stores_nothing(boxes, cfg):
    """Rule 11: the retry with thinking off writes no setting and no profile
    (nothing in a project is read or written by any of S.2)."""
    box = boxes(reply=thinks_away)
    client(box.url, model="fast").generate_text("Read this passage.", max_tokens=700)
    assert not Path(cc.CREATIVEOS_CONFIG_FILE).exists()
    assert not server_profiles.has(box.url)

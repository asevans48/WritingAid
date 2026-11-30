"""Two fixes from the try of V.6 and L.1 to L.3 against the writer's box
(30 Nov). No network: ``urlopen`` is replaced.

1. A port that drops the connection (the box's firewall on a closed port;
   a machine that is off) timed out while *connecting*. That was read as a
   slow answer: "didn't answer within 2025 seconds", asked three times with
   waits, 77 s before the stand-in. Nothing answering is "off" at once.
2. A stand-in that is itself a server (General's, on the same box) is
   named with its address, so the notice never reads as the same server.
"""

import urllib.error

import pytest

from src.ai import model_server, task_server
from src.config import creativeos_config as cc


@pytest.fixture(autouse=True)
def cfg(tmp_path, monkeypatch):
    folder = tmp_path / "creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / "no_legacy.json")
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    task_server.reset()
    said = []
    task_server.set_notifier(said.append)
    yield said
    task_server.reset()
    task_server.set_notifier(None)


class Stand:
    model = "home-model"

    def __init__(self):
        self.asked = 0

    def generate_text(self, prompt, system_prompt=None, **kw):
        self.asked += 1
        return "from the stand-in"


def _urlopen_raising(exc, calls):
    def urlopen(req, timeout=None):
        calls.append(req.full_url)
        raise exc
    return urlopen


def test_a_connection_that_times_out_is_unreachable_not_a_slow_answer(monkeypatch):
    calls = []
    monkeypatch.setattr(model_server.urllib.request, "urlopen",
                        _urlopen_raising(urllib.error.URLError(TimeoutError()), calls))
    with pytest.raises(model_server.ServerError) as e:
        model_server._request("http://10.9.9.9:4999/v1/models", timeout=900)
    assert e.value.kind == "unreachable"
    assert "within" not in str(e.value) and "10.9.9.9:4999" in str(e.value)


def test_a_reply_that_times_out_is_still_a_time_out(monkeypatch):
    calls = []
    monkeypatch.setattr(model_server.urllib.request, "urlopen",
                        _urlopen_raising(TimeoutError(), calls))
    with pytest.raises(model_server.ServerError) as e:
        model_server._request("http://10.9.9.9:4000/v1/models", timeout=120)
    assert e.value.kind == "timeout" and "120 seconds" in str(e.value)


def test_a_server_that_takes_no_connection_is_asked_once_and_stood_in_for(monkeypatch, cfg):
    calls = []
    monkeypatch.setattr(model_server.urllib.request, "urlopen",
                        _urlopen_raising(urllib.error.URLError(TimeoutError()), calls))
    waits = []
    monkeypatch.setattr(task_server, "_sleep", lambda s: waits.append(s))
    stand = Stand()
    c = task_server.TaskServerClient("http://10.9.9.9:4999", "fast", task="voice",
                                     fallback=lambda: stand)
    assert c.generate_text("Name it.", max_tokens=20) == "from the stand-in"
    assert len(calls) == 1 and waits == [] and c.last_tries == 1
    assert task_server.is_down("http://10.9.9.9:4999")
    assert len(cfg) == 1 and "nothing answered" in cfg[0] and "within" not in cfg[0]
    assert c.generate_text("Again.", max_tokens=20) == "from the stand-in"
    assert len(calls) == 1                       # down: not asked again for five minutes


def test_a_stand_in_that_is_another_server_is_named_with_its_address(monkeypatch, cfg):
    calls = []
    monkeypatch.setattr(model_server.urllib.request, "urlopen",
                        _urlopen_raising(urllib.error.URLError(ConnectionRefusedError()),
                                         calls))
    other = task_server.TaskServerClient("http://10.9.9.9:4000", "fast", task="general")
    monkeypatch.setattr(other, "generate_text", lambda *a, **k: "from General's server")
    c = task_server.TaskServerClient("http://10.9.9.9:4999", "fast", task="voice",
                                     fallback=lambda: other)
    assert c.generate_text("Name it.", max_tokens=20) == "from General's server"
    assert "so fast on 10.9.9.9:4000 is used instead" in cfg[0]


def test_a_stand_in_on_this_computer_is_named_as_before(monkeypatch, cfg):
    calls = []
    monkeypatch.setattr(model_server.urllib.request, "urlopen",
                        _urlopen_raising(urllib.error.URLError(ConnectionRefusedError()),
                                         calls))
    c = task_server.TaskServerClient("http://10.9.9.9:4999", "fast", task="voice",
                                     fallback=Stand)
    c.generate_text("Name it.", max_tokens=20)
    assert "so home-model is used instead for now" in cfg[0]


def test_a_tasks_address_takes_any_name_its_machine_lists_not_only_the_one_set_up(
        monkeypatch, cfg):
    """The box lists its names on the completions port only; the /tasks
    address, tested with ``fast``, refused ``critic``."""
    from src.ai import box_route, server_profiles
    comp, tasks = "http://10.9.9.9:4000/v1", "http://10.9.9.9:8000"
    how = {"post": "/tasks", "fetch": "/tasks/{job_id}", "in": "query", "prompt": "prompt",
           "model": "model", "system": "", "max_tokens": "", "drop": False}
    server_profiles.save(comp, {"route": "completions", "listed": ["critic", "coder", "fast"]})
    server_profiles.save(tasks, {"route": "tasks", "tasks": how, "models": {"fast": {}}})
    assert task_server.known_names(tasks) == ["critic", "coder", "fast"]
    asked = []
    monkeypatch.setattr(box_route, "ask", lambda at, prompt, model, **k: asked.append(model)
                        or "OK")
    c = task_server.TaskServerClient(tasks, "critic", task="book")
    assert c.generate_text("Reply OK.", max_tokens=10) == "OK" and asked == ["critic"]
    bad = task_server.TaskServerClient(tasks, "no-such-model", task="book")
    bad.for_job = True
    assert "no model called “no-such-model” (it has critic, coder, fast)" in \
        bad.generate_text("Reply OK.", max_tokens=10)
    assert asked == ["critic"]                       # never sent


def test_with_nothing_listed_no_name_is_refused(cfg):
    from src.ai import server_profiles
    server_profiles.save("http://10.9.9.9:8000", {"route": "tasks", "models": {"fast": {}}})
    assert task_server.known_names("http://10.9.9.9:8000") == []

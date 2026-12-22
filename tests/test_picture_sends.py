"""PC.11b: the picture generator asks first (question PC (g)). Every picture
send passes ``ImageGenerationAgent``: for a project kept on the writer's own
machines nothing goes to an online backend or an online prompt model, and a
private value never goes anywhere. A fake backend and a fake prompt model;
no picture is made. Each test failed before the piece."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from src.ai import image_generation_agent as iga
from src.ai import own_machines, privacy


def _agent(monkeypatch, provider="openai_dalle", enhance=False):
    import tempfile
    agent = iga.ImageGenerationAgent.__new__(iga.ImageGenerationAgent)
    agent.settings = {"image_generation_enabled": True, "image_provider": provider,
                      "use_prompt_enhancement": enhance, "image_output_dir": tempfile.mkdtemp(),
                      "image_seed": 5}
    agent._image_generator = None
    agent._prompt_llm = None
    sent = []

    def backend(**kw):
        sent.append(kw)
        return Path(kw["save_path"])
    monkeypatch.setattr(agent, "_generate_with_dalle", backend)
    monkeypatch.setattr(agent, "_generate_with_mlx", backend)
    monkeypatch.setattr(agent, "_generate_with_pytorch", backend)
    from src.ai import picture_sends
    monkeypatch.setattr(picture_sends, "_settings",
                        lambda settings=None: settings if settings is not None else agent.settings)
    return agent, sent


class OnlineModel:
    """A prompt model that says it is Claude."""
    provider = SimpleNamespace(value="claude")

    def __init__(self, reply="an enhanced harbour"):
        self.asked, self.reply = [], reply

    def generate_text(self, prompt, system_prompt=None, **kw):
        self.asked.append((prompt, system_prompt))
        return self.reply


@pytest.fixture(autouse=True)
def _scratch_output(tmp_path, monkeypatch):
    monkeypatch.setattr(iga.Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.setattr(privacy, "terms", lambda project=None: [])


def test_a_kept_project_never_reaches_an_online_backend(monkeypatch):
    agent, sent = _agent(monkeypatch, "openai_dalle")
    monkeypatch.setattr(own_machines, "kept", lambda project=None: True)
    assert agent.generate_scene_image("a harbour at dawn", enhance=False) is None
    assert sent == []
    assert "stays on your own machines" in agent.last_refusal
    monkeypatch.setattr(own_machines, "kept", lambda project=None: False)
    assert agent.generate_scene_image("a harbour at dawn", enhance=False) is not None
    assert len(sent) == 1 and agent.last_refusal == ""


def test_a_backend_on_this_computer_is_never_refused(monkeypatch):
    agent, sent = _agent(monkeypatch, "local_mlx")
    monkeypatch.setattr(own_machines, "kept", lambda project=None: True)
    assert agent.generate_scene_image("a harbour", enhance=False) is not None
    assert len(sent) == 1


def test_a_kept_project_never_asks_an_online_prompt_model(monkeypatch):
    agent, sent = _agent(monkeypatch, "local_mlx", enhance=True)
    model = OnlineModel()
    monkeypatch.setattr(agent, "_get_prompt_llm", lambda: model)
    monkeypatch.setattr(own_machines, "kept", lambda project=None: True)
    monkeypatch.setattr(own_machines, "_say", lambda message: None)
    assert agent.enhance_prompt("a harbour") == "a harbour"
    assert agent._enhance_scene_prompt("a harbour") == "a harbour"
    assert model.asked == []
    monkeypatch.setattr(own_machines, "kept", lambda project=None: False)
    assert agent.enhance_prompt("a harbour") == "an enhanced harbour"
    assert len(model.asked) == 1


def test_the_guards_answer_is_never_drawn(monkeypatch):
    agent, sent = _agent(monkeypatch, "local_mlx", enhance=True)
    model = OnlineModel(reply="Error generating text: This project stays on your machines…")
    model.provider = SimpleNamespace(value="mlx_local")
    monkeypatch.setattr(agent, "_get_prompt_llm", lambda: model)
    agent.generate_scene_image("a harbour")
    assert sent and not sent[0]["prompt"].startswith("Error")
    assert sent[0]["prompt"].startswith("a harbour")


def test_a_private_value_reaches_neither_the_backend_nor_the_prompt_model(monkeypatch):
    agent, sent = _agent(monkeypatch, "local_mlx", enhance=True)
    model = OnlineModel(reply="Ruth Okafor at 555-0199 by the harbour")
    model.provider = SimpleNamespace(value="mlx_local")
    monkeypatch.setattr(agent, "_get_prompt_llm", lambda: model)
    monkeypatch.setattr(privacy, "terms", lambda project=None: ["555-0199"])
    agent.generate_scene_image("Ruth Okafor at 555-0199 by the harbour")
    assert "555-0199" not in model.asked[0][0]
    assert "555-0199" not in sent[0]["prompt"]


# ── PC.11c: "enhance prompt" with Local SLM stays on this computer ─────
#
# A fake network: any attempt to reach a host is recorded and fails the
# test. Fake local models; nothing is loaded or downloaded. Dangers 1, 2 and
# 3 failed before the piece (Local SLM was built as Hugging Face's online
# service, ``LLMProvider.HUGGINGFACE``, and kept by the agent for good).

import socket

from src.ai import prompt_model, task_llm
from src.data import model_sources
from src.utils import room

MODEL = "mlx-community/Invented-Prompt-Model-4bit"


@pytest.fixture
def no_network(monkeypatch):
    tried = []

    def refuse(*a, **k):
        tried.append(a[:2])
        raise OSError("the test's network is off")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    yield tried
    assert tried == [], f"something tried to go online: {tried}"


class LocalModel:
    """A prompt model on this computer (MLX), loaded by nobody."""
    provider = SimpleNamespace(value="mlx_local")

    def __init__(self, model_id=MODEL, reply="an enhanced harbour"):
        self.hf_config = SimpleNamespace(model_id=model_id)
        self.asked, self.reply, self.unloads = [], reply, 0

    def generate_text(self, prompt, system_prompt=None, **kw):
        self.asked.append(prompt)
        return self.reply

    def unload(self):
        self.unloads += 1


class NoClient:
    """Stands in for ``LLMClient`` in the agent: records any client built."""
    built = []

    def __init__(self, provider=None, **kw):
        NoClient.built.append(provider)
        raise AssertionError(f"the agent built an LLMClient itself ({provider})")


@pytest.fixture
def local(monkeypatch, no_network):
    """Local SLM chosen; the box's model on disk unless a test says not;
    plenty of memory; AI Settings' local model off. ``built`` records each
    model built, ``told`` each sentence the writer is shown."""
    built, told = [], []
    NoClient.built = []
    monkeypatch.setattr(iga, "LLMClient", NoClient)
    monkeypatch.setattr(own_machines, "_local_settings", lambda: ("", {}))
    monkeypatch.setattr(model_sources, "on_disk", lambda model_id: "yes")

    def build(model_id, force_mlx=None):
        llm = LocalModel(model_id)
        built.append(llm)
        return llm
    monkeypatch.setattr(task_llm, "_build_local_llm", build)
    monkeypatch.setattr(prompt_model, "_say", told.append)
    monkeypatch.setattr(prompt_model, "_held_now", lambda model_id: False)
    room.set_for_tests(memory=16.0, free=8.0)
    agent, sent = _agent(monkeypatch, "local_mlx", enhance=True)
    agent.settings.update(prompt_llm_provider="local", prompt_llm_model_id=MODEL)
    yield SimpleNamespace(agent=agent, sent=sent, built=built, told=told,
                          tried=no_network)
    room.reset()


def test_local_slm_is_never_hugging_faces_online_service(local):
    """Danger 1: with "local", no online client is built and nothing sent."""
    assert local.agent.enhance_prompt("a harbour") == "an enhanced harbour"
    assert local.agent._enhance_scene_prompt("a harbour") == "an enhanced harbour"
    assert NoClient.built == []
    assert len(local.built) == 2 and all(m.provider.value == "mlx_local" for m in local.built)
    assert local.built[0].hf_config.model_id == MODEL


@pytest.mark.parametrize("disk", ["no", "part"])
def test_a_model_not_on_disk_is_never_built_or_fetched(local, monkeypatch, disk):
    """Danger 2: not (all) on disk: nothing built, nothing fetched, the
    prompt as written, the writer told which model and where to get it."""
    monkeypatch.setattr(model_sources, "on_disk", lambda model_id: disk)
    assert local.agent.enhance_prompt("a harbour") == "a harbour"
    assert local.agent.generate_scene_image("a harbour") is not None
    assert local.sent[0]["prompt"].startswith("a harbour")
    assert local.built == [] and NoClient.built == []
    assert local.told and MODEL in local.told[0] and "Local Models" in local.told[0]


def test_ai_settings_local_model_is_the_second_choice(local, monkeypatch):
    """Question PC.11c (a): the box's model when on disk, else AI Settings'."""
    monkeypatch.setattr(own_machines, "_local_settings", lambda: ("invented/general-model", {}))
    monkeypatch.setattr(model_sources, "on_disk",
                        lambda model_id: "yes" if model_id == "invented/general-model" else "no")
    assert prompt_model.choose(local.agent.settings) == ("invented/general-model", "")
    local.agent.enhance_prompt("a harbour")
    assert [m.hf_config.model_id for m in local.built] == ["invented/general-model"]


def test_the_prompt_model_is_let_go_after_each_enhance(local):
    """Danger 3: unloaded once for each enhance, and not held by the agent."""
    local.agent.enhance_prompt("a harbour")
    local.agent.generate_scene_image("a harbour at dusk")
    assert [m.unloads for m in local.built] == [1, 1]
    assert local.agent._prompt_llm is None


@pytest.mark.parametrize("memory,free", [(4.0, 3.0), (0.0, None), (16.0, 1.5)])
def test_a_small_or_full_machine_loads_no_prompt_model(local, memory, free):
    """Danger 4: under 8 GB (or not known), or under 2 GB free: none loaded."""
    room.set_for_tests(memory=memory, free=free)
    assert local.agent.enhance_prompt("a harbour") == "a harbour"
    assert local.built == [] and local.told


def test_the_enhance_goes_through_the_device_lock(monkeypatch, no_network, tmp_path):
    """Danger 5: built as every local model is (``task_llm._build_local_llm``,
    MLX here): its load takes the device lock (M.1) and its generate the
    lock's in-use mark."""
    from src.ai import device_lock, mlx_utils
    marks = []
    monkeypatch.setattr(device_lock, "acquire", lambda *a, **k: marks.append("acquire"))
    monkeypatch.setattr(device_lock, "held", lambda: True)
    monkeypatch.setattr(device_lock, "touch", lambda *a, **k: marks.append("touch"))
    monkeypatch.setattr(mlx_utils, "can_use_mlx", lambda: True)
    monkeypatch.setattr(mlx_utils, "_reuse_loaded", lambda model_id, use_slot: None)
    monkeypatch.setattr(mlx_utils, "_load_holding_locks",
                        lambda model_id, use_slot: (object(), object()))
    monkeypatch.setattr(own_machines, "_local_settings", lambda: ("", {}))
    monkeypatch.setattr(model_sources, "on_disk", lambda model_id: "yes")
    monkeypatch.setattr(prompt_model, "_held_now", lambda model_id: False)
    room.set_for_tests(memory=16.0, free=8.0)
    try:
        llm = prompt_model.local({"prompt_llm_model_id": MODEL})
        assert llm is not None and llm.provider.value == "mlx_local"
        assert marks[0] == "acquire"            # the load waited for the device lock
        marks.clear()
        monkeypatch.setattr(llm, "_generate_mlx_loaded", lambda *a, **k: "a lit harbour")
        assert llm.generate_text("a harbour") == "a lit harbour"
        assert "touch" in marks                 # the generate held the in-use lock
        prompt_model.let_go(llm)
        assert not llm.has_loaded_local_model()
    finally:
        room.reset()


def test_nothing_is_built_when_the_agent_is_made(monkeypatch, no_network):
    """Danger 6: no model at start, in Settings or when the agent is made."""
    built = []
    monkeypatch.setattr(task_llm, "_build_local_llm", lambda *a, **k: built.append(a))
    monkeypatch.setattr(iga, "LLMClient", NoClient)
    NoClient.built = []
    fake = SimpleNamespace(get_settings=lambda: {"use_prompt_enhancement": True,
                                                 "prompt_llm_provider": "local",
                                                 "prompt_llm_model_id": MODEL})
    monkeypatch.setattr(iga, "get_genai_config", lambda: fake)
    agent = iga.ImageGenerationAgent()
    assert prompt_model.TOOLTIP                 # what Settings reads
    assert agent._prompt_llm is None and built == [] and NoClient.built == []


def test_no_model_or_enhance_off_draws_the_prompt_as_written(local, monkeypatch):
    """Danger 7: the box unticked, or no model named anywhere."""
    local.agent.settings["use_prompt_enhancement"] = False
    assert local.agent.enhance_prompt("a harbour") == "a harbour"
    local.agent.settings.update(use_prompt_enhancement=True, prompt_llm_model_id="")
    assert local.agent.enhance_prompt("a harbour") == "a harbour"
    assert local.built == [] and len(local.told) == 1


def test_a_kept_project_may_use_the_model_on_this_computer(local, monkeypatch):
    """Danger 8: a model on this computer is not online: it runs for a kept
    project, and nothing goes online."""
    monkeypatch.setattr(own_machines, "kept", lambda project=None: True)
    assert local.agent.enhance_prompt("a harbour") == "an enhanced harbour"
    assert local.built[0].asked == ["a harbour"]


def test_settings_says_local_slm_is_on_this_computer():
    assert "on this computer" in prompt_model.TOOLTIP
    assert "Nothing is sent online" in prompt_model.TOOLTIP

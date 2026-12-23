"""PC.11e: Settings ▸ Image Generation read again after Settings is saved.

A fake genai config in ``tmp_path``; no picture or prompt model is loaded
or run (the backends and the enhance are fakes)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from src.ai import image_generation_agent as iga
from src.ai import prompt_model
from src.config import genai_config as gc

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def config(tmp_path, monkeypatch):
    """The settings file in a scratch folder; no generator kept yet."""
    cfg = gc.GenAIConfig(config_dir=tmp_path)
    cfg.update_settings({"prompt_llm_provider": "local",
                         "prompt_llm_model_id": "invented/first-model",
                         "image_model_id": "invented/picture-one",
                         "image_generation_enabled": True,
                         "use_prompt_enhancement": False})
    monkeypatch.setattr(gc, "_genai_config", cfg)
    monkeypatch.setattr(iga, "_image_generation_agent", None)
    return cfg


@pytest.mark.parametrize("key,value", [
    ("prompt_llm_provider", "claude"),                     # Provider
    ("prompt_llm_model_id", "invented/second-model"),      # Local Model
    ("image_model_id", "invented/picture-two"),            # Model
])
def test_a_changed_value_is_used_next_time_with_no_restart(config, key, value):
    first = iga.get_image_generation_agent()
    config.update_settings({key: value})
    assert iga.settings_saved() is True
    second = iga.get_image_generation_agent()
    assert second is not first
    assert second.settings[key] == value
    assert iga.get_image_generation_agent() is second      # kept again


def test_an_unchanged_save_keeps_the_kept_generator(config):
    first = iga.get_image_generation_agent()
    config.update_settings({"prompt_llm_model_id": "invented/first-model"})
    assert iga.settings_saved() is False
    assert iga.get_image_generation_agent() is first


def test_none_kept_none_made(config):
    config.update_settings({"prompt_llm_provider": "claude"})
    assert iga.settings_saved() is False
    assert iga._image_generation_agent is None


def test_a_picture_in_progress_is_not_cut_off(config, monkeypatch):
    """Saved mid-picture: that picture finishes with the values it began
    with, its local prompt model is let go once, after its enhance (as
    PC.11c), and the next picture reads the new values."""
    agent = iga.get_image_generation_agent()
    agent.settings["use_prompt_enhancement"] = True
    events = []

    class LocalModel:
        pass
    held = LocalModel()
    agent._prompt_llm = held
    monkeypatch.setattr(prompt_model, "is_local", lambda llm: llm is held)
    monkeypatch.setattr(prompt_model, "let_go", lambda llm: events.append("let go"))

    def enhance(prompt):
        config.update_settings({"prompt_llm_model_id": "invented/second-model"})
        events.append(("dropped", iga.settings_saved()))
        events.append(("enhancing with", agent.settings["prompt_llm_model_id"],
                       agent._prompt_llm is held))
        return prompt

    def draw(prompt, save_path=None, seed=None):
        events.append(("drawing with", agent.settings["prompt_llm_model_id"]))
        return Path("invented.png")
    monkeypatch.setattr(agent, "_enhance_scene_prompt_now", enhance)
    monkeypatch.setattr(agent, "_generate_image", draw)

    assert agent.generate_scene_image("a harbour") == Path("invented.png")
    assert events == [("dropped", True),
                      ("enhancing with", "invented/first-model", True),
                      "let go",
                      ("drawing with", "invented/first-model")]
    nxt = iga.get_image_generation_agent()
    assert nxt is not agent and nxt.settings["prompt_llm_model_id"] == "invented/second-model"


def test_settings_save_calls_it():
    """The call line is in the dialog's save of the Image Generation page,
    after the values are written (the dialog is not built)."""
    tree = ast.parse((ROOT / "src/ui/settings_dialog.py").read_text(encoding="utf-8"))
    fn = next(n for n in ast.walk(tree)
              if isinstance(n, ast.FunctionDef) and n.name == "_save_genai_settings")
    calls = [c.func for c in ast.walk(fn) if isinstance(c, ast.Call)]
    names = [getattr(f, "attr", getattr(f, "id", "")) for f in calls]
    assert "update_settings" in names and "settings_saved" in names
    lines = {getattr(f, "attr", getattr(f, "id", "")): f.lineno for f in calls}
    assert lines["settings_saved"] > lines["update_settings"]

"""A.4 (2 Dec): five tiers of model, the adapter's frame, Disable all AI on
every route, failures never shown as answers, leaked tokens cleaned once,
one parameter parser, and no prompt changed. Fake models only."""

import os
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import src.config.creativeos_config as cc
from src.ai import adapter, model_limits as ml, model_tier as mt
from src.ai.llm_client import LLMProvider


@pytest.fixture(scope="module", autouse=True)
def _one_app():
    """One QApplication for the whole file: a test that made its own and
    dropped it left the next window test with none (it aborted)."""
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture(autouse=True)
def scratch(tmp_path, monkeypatch):
    folder = tmp_path / "creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / "no_legacy.json")
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    yield tmp_path


class Fake:
    def __init__(self, provider, model="", url="", context=0, reply="An answer."):
        self.provider, self.model, self.server_url = provider, model, url
        self.hf_config = NS(model_id=model) if provider in (LLMProvider.MLX_LOCAL,) else None
        if context:
            self.context_tokens = context
        self.reply, self.asked = reply, []

    def generate_text(self, prompt="", system_prompt=None, **kw):
        self.asked.append((prompt, system_prompt))
        return self.reply


def _off(monkeypatch, off=True):
    import src.config.ai_config as ac
    s = {"disable_all_ai": off, "default_llm": "claude", "claude_api_key": "k",
         "prefer_local_model": True, "enable_local_models": True,
         "local_model_id": "mlx-community/gemma-4-E2B-it-4bit"}
    cfg = NS(is_ai_disabled=lambda: off, get_settings=lambda: dict(s), settings=s,
             get_api_key=lambda name: "k", get_model=lambda name: "m")
    monkeypatch.setattr(ac, "get_ai_config", lambda: cfg)
    return cfg


# ── The tiers ────────────────────────────────────────────────────────

def test_the_five_tiers_from_a_built_model():
    assert mt.tier_of(None) == mt.NONE
    assert mt.tier_of(Fake(LLMProvider.MLX_LOCAL, "mlx-community/gemma-4-E2B-it-4bit")) == mt.SMALL
    assert mt.tier_of(Fake(LLMProvider.MLX_LOCAL, "mlx-community/gemma-4-31b-it-4bit")) == mt.MID
    assert mt.tier_of(Fake(LLMProvider.MLX_LOCAL, "my-own-model")) == mt.SMALL     # no size: small
    assert mt.tier_of(Fake(LLMProvider.SERVER, "gpt-oss-120b", "http://10.9.9.9:4000/v1")) \
        == mt.LARGE
    assert mt.tier_of(Fake(LLMProvider.SERVER, "critic", "http://10.9.9.9:4000/v1")) == mt.MID
    assert mt.tier_of(Fake(LLMProvider.CLAUDE, "claude-opus-4-7")) == mt.FRONTIER
    assert mt.tier_of(Fake(LLMProvider.CHATGPT, "gpt-3.5-turbo")) == mt.MID          # older, smaller
    assert mt.tier_of(Fake(LLMProvider.SERVER, "gpt-oss-120b", "http://10.9.9.9:4000/v1",
                           context=8192)) == mt.SMALL                                # a small window


def test_the_tiers_from_a_setting_without_building_it():
    assert mt.tier_of_spec("") == mt.NONE
    assert mt.tier_of_spec("mlx:unsloth/gemma-4-E4B-it-UD-MLX-4bit") == mt.SMALL
    assert mt.tier_of_spec("mlx:darthcrawl/skyfall-31b-v4.2-mlx-4bit") == mt.MID
    assert mt.tier_of_spec("cloud:claude") == mt.FRONTIER
    assert mt.tier_of_spec("server:http://10.9.9.9:4000/v1|critic") == mt.MID
    assert mt.tier_of_spec("my-trained-model") == mt.SMALL                     # trained here


def test_the_writers_own_tier_wins_and_automatic_takes_it_away():
    llm = Fake(LLMProvider.MLX_LOCAL, "mlx-community/gemma-4-E2B-it-4bit")
    key = mt.key_of(llm)
    assert ml.set_tier(key, "mid") and mt.tier_of(llm) == mt.MID
    assert ml.limits(key)["set"] is False                                      # not a figure
    assert ml.set_tier(key, "") and mt.tier_of(llm) == mt.SMALL
    assert key not in (cc.get_creativeos_config().get(ml.SETTING, {}) or {})   # nothing left
    claude = Fake(LLMProvider.CLAUDE, "claude-opus-4-7")
    ml.set_tier(mt.key_of(claude), "large")
    assert mt.tier_of(claude) == mt.LARGE
    assert mt.tier_of_spec({"kind": "cloud", "provider": "claude", "model": "claude-opus-4-7"}) \
        == mt.LARGE
    assert not ml.set_tier(key, "enormous")


def test_the_tiers_stand_beside_todays_three_sizes():
    from src.ai import model_profile as mp
    for llm in (Fake(LLMProvider.MLX_LOCAL, "mlx-community/gemma-4-E2B-it-4bit"),
                Fake(LLMProvider.MLX_LOCAL, "mlx-community/gemma-4-31b-it-4bit"),
                Fake(LLMProvider.CLAUDE, "claude-opus-4-7")):
        assert mt.old_size(mt.tier_of(llm), mp.on_device(llm)) == mp.size(llm)


def test_one_parameter_parser():
    from src.ai import mlx_utils as mu
    assert mu.parameter_billions("mlx-community/Mixtral-8x7B-Instruct-v0.1-4bit") == 56.0
    assert mu.parameter_billions("mlx-community/gemma-4-26b-a4b-it-4bit") == 26.0
    assert mu.parameter_billions("unsloth/gemma-4-E4B-it-UD-MLX-4bit") == 4.0


# ── The adapter's frame ──────────────────────────────────────────────

def test_a_plan_carries_the_tier_and_changes_nothing_yet(monkeypatch):
    _off(monkeypatch, False)
    p = adapter.plan("general", llm=Fake(LLMProvider.CLAUDE, "claude-opus-4-7"))
    assert p.tier == mt.FRONTIER and p.has_model
    assert (p.prompt, p.rules, p.tools, p.context) == (None, None, None, None)
    assert adapter.plan("general").tier == mt.NONE and "No model" in adapter.plan("general").why
    assert adapter.plan("plot", spec="cloud:gemini").tier == mt.FRONTIER
    adapter.register_plain("zz_test_task", lambda: "a plain result")
    try:
        assert adapter.plan("zz_test_task").plain() == "a plain result"
    finally:
        adapter.PLAIN.pop("zz_test_task", None)


def test_disable_all_ai_holds_on_every_route(monkeypatch):
    _off(monkeypatch, True)
    from src.ai import default_models, task_llm, task_model
    cc.get_creativeos_config().set("model_for_plot", "cloud:claude")    # a task's own setting
    p = adapter.plan("plot", llm=Fake(LLMProvider.CLAUDE, "claude-opus-4-7"))
    assert p.tier == mt.NONE and p.why == adapter.OFF_WORDS and not p.has_model
    assert task_model.chosen("plot") is None
    assert task_model.for_task("plot") is None and task_model.for_task("general") is None
    assert task_llm.build_task_llm_override("plot") is None
    assert task_llm.build_critique_llm() is None
    s = {"default_llm": "claude", "prefer_local_model": False}
    assert default_models.chat(s) is None
    for route in ("standard", "world_word", "field_synth", "cloud_only", "personality",
                  "rephrase_speakers", "bare", "video"):
        assert getattr(default_models, route)() is None, route


# ── Failures and leaked tokens ───────────────────────────────────────

def test_a_failure_is_named_as_one():
    assert adapter.llm_failed("Error generating text: Connection refused")
    assert not adapter.llm_failed("An answer about errors generating text.")
    assert adapter.failure_words("Error generating text: Connection refused") == \
        "The model did not answer: Connection refused"


def test_leaked_tokens_are_cleaned_once_and_a_clean_reply_is_untouched():
    from src.ai.output_sanitizer import clean_reply
    clean = "  Mara ran.\n\n\n\nThen she stopped.  "
    assert clean_reply(clean) is clean                                        # byte for byte
    marked = "[PASSAGE START]Mara ran.[PASSAGE END]"
    assert clean_reply(marked) == marked                                      # the feature's own
    leaked = clean_reply("Mara ran to the pier at dawn.<|end|>")
    assert leaked == "Mara ran to the pier at dawn." and "<|" not in leaked
    assert clean_reply("<think>plan it</think>Mara ran.") == "Mara ran."
    spam = "<|channel|><|message|><|end|><|channel|><|message|><|end|>" * 3
    assert clean_reply(spam) == spam                                          # left for the check


def test_the_chat_says_a_failure_and_never_shows_it_as_an_answer(monkeypatch):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    _off(monkeypatch, False)
    from src.ai import default_models, task_model
    from src.ui.main_window import ChatWorker
    failing = Fake(LLMProvider.CLAUDE, "claude-opus-4-7",
                   reply="Error generating text: Connection refused")
    monkeypatch.setattr(task_model, "chosen", lambda *a, **k: None)
    monkeypatch.setattr(default_models, "chat", lambda *a, **k: failing)
    worker = ChatWorker("Hi", {}, "general")
    out = {}
    worker.finished.connect(lambda *a: out.setdefault("reply", a))
    worker.error.connect(lambda e: out.setdefault("error", e))
    worker.run()
    assert out == {"error": "The model did not answer: Connection refused"}
    assert worker.plan.tier == mt.FRONTIER
    assert app is not None


def test_the_prompt_sent_by_tier(monkeypatch):
    """A.4 proved no prompt changed; A.6 (3 Dec: "the new prompts can go
    live before measured") gives small and mid models their own general
    prompt. Large and frontier still get the prompt as before; every tier
    gets the house rules; the message is the same."""
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])   # kept: a dropped one is freed at once
    _off(monkeypatch, False)
    from src.ai import default_models, prompt_bank, task_model
    from src.ui.main_window import ChatWorker
    monkeypatch.setattr(task_model, "chosen", lambda *a, **k: None)
    sent, tiers = [], []
    for llm in (Fake(LLMProvider.MLX_LOCAL, "mlx-community/gemma-4-E2B-it-4bit", context=32768),
                Fake(LLMProvider.MLX_LOCAL, "mlx-community/gemma-4-31b-it-4bit", context=32768),
                Fake(LLMProvider.SERVER, "gpt-oss-120b", "http://10.9.9.9:4000/v1",
                     context=32768),
                Fake(LLMProvider.CLAUDE, "claude-opus-4-7", context=32768)):
        monkeypatch.setattr(default_models, "chat", lambda *a, _l=llm, **k: _l)
        worker = ChatWorker("What should I call the cat?", {}, "general")
        worker.run()
        sent.append(llm.asked[-1])
        tiers.append(worker.plan.tier)
    assert tiers == [mt.SMALL, mt.MID, mt.LARGE, mt.FRONTIER]
    assert len({m for m, _s in sent}) == 1                              # the same message
    small, mid, large, frontier = (s for _m, s in sent)
    # A.9: a small model is given the tags only when the message asks to add something
    assert small.startswith(prompt_bank.chat_system("general", mt.SMALL, "", "What should I call the cat?"))
    assert "<create_character>" not in small
    assert mid.startswith(prompt_bank.GENERAL_MID)
    assert large == frontier and large.startswith(ChatWorker.SYSTEM_PROMPTS["general"])
    assert len(small) < len(mid) < len(large) / 2
    assert "=== HOUSE RULES ===" in small and "=== HOUSE RULES ===" in frontier

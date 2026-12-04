"""Today's default model, as each place built it (piece L.1).

Before L.1 a dozen places built their own ``LLMClient`` from AI Settings
(the local model when it is preferred, else the default cloud provider),
each a little differently. L.1 sends every one of them to its task's
model first (``task_model``); with the task's setting empty each still
gets exactly the model it got before, built exactly as before. That
building now lives here, moved without change, so that no feature builds
a client itself (rule L3; ``tests/test_any_task_on_any_model.py`` fails
when one does). The differences between the functions below are the
differences there were between the places: kept, not tidied, so nothing
a writer has changes (rule 11).
"""

from __future__ import annotations

from typing import Any, Dict, Optional


def _off() -> bool:
    from src.ai.adapter import ai_off
    return ai_off()


def _config():
    from src.config.ai_config import get_ai_config
    return get_ai_config()


def _wants_local(s: Dict[str, Any]) -> bool:
    return bool(s.get("prefer_local_model", False) and s.get("enable_local_models", False)
                and s.get("local_model_id", ""))


def _local(s: Dict[str, Any]):
    """The local model from AI Settings, as the chat built it."""
    from src.ai.llm_client import LLMClient, LLMProvider, HuggingFaceConfig
    local_model_id = s.get("local_model_id", "")
    is_mlx = "mlx" in local_model_id.lower()
    hf_config = HuggingFaceConfig(
        model_id=local_model_id, use_local=True,
        device=s.get("local_model_device", "auto"),
        quantization=s.get("local_model_quantization", "none")
        if s.get("local_model_quantization") != "none" else None,
        trust_remote_code=s.get("local_model_trust_remote_code", False))
    provider = LLMProvider.MLX_LOCAL if is_mlx else LLMProvider.HUGGINGFACE_LOCAL
    return LLMClient(provider=provider, hf_config=hf_config)


def _cloud(cfg, key_name: str, provider_name: str, model_name: str, bare: bool = False):
    """The cloud provider's client, or None without a key. ``bare``: the
    provider alone (the long-form writer and the insertion edit built it so)."""
    from src.ai.llm_client import LLMClient
    from src.ai.provider_names import provider_for_name
    api_key = cfg.get_api_key(key_name)
    if not api_key:
        return None
    provider = provider_for_name(provider_name)
    from src.ai.task_llm import kept_home              # L.6: never online for a kept project
    if bare:
        return kept_home(LLMClient(provider=provider))
    return kept_home(LLMClient(provider=provider, api_key=api_key,
                               model=cfg.get_model(model_name)))


def chat(settings: Dict[str, Any], cfg=None):
    """The Assistant's chat (``ChatWorker``): None means no key for the
    default provider (the chat says so)."""
    if _off():                                      # A.4: Disable all AI holds here too
        return None
    cfg = cfg or _config()
    if _wants_local(settings):
        return _local(settings)
    name = settings.get("default_llm", "claude")
    return _cloud(cfg, name, name, name)


def bare():
    """Long-form writing and the insertion edit in the Assistant."""
    cfg = _config()
    if cfg.is_ai_disabled():
        return None
    s = cfg.get_settings()
    if _wants_local(s):
        return _local(s)
    name = s.get("default_llm", "claude")
    return _cloud(cfg, name, name, name, bare=True)


def video():
    """Video Studio's text work."""
    cfg = _config()
    if cfg.is_ai_disabled():
        return None
    return standard(cfg)


def standard(cfg=None):
    """The project summary, shortening a long chat, the Rephrase window's
    speaker detection, a character's Strengthen profile."""
    if _off():                                      # A.4: Disable all AI holds here too
        return None
    cfg = cfg or _config()
    s = cfg.get_settings()
    if _wants_local(s):
        return _local(s)
    name = s.get("default_llm", "claude").lower()
    return _cloud(cfg, name, name, name)


def world_word():
    """The world-word window: the cloud first unless the local model is
    preferred, then the local model when it is on."""
    if _off():                                      # A.4: Disable all AI holds here too
        return None
    cfg = _config()
    s = cfg.get_settings()
    if _wants_local(s):
        return _local(s)
    name = s.get("default_llm", "claude").lower()
    llm = _cloud(cfg, name, name, name)
    if llm is None and s.get("enable_local_models", False) and s.get("local_model_id", ""):
        llm = _local(s)
    return llm


def field_synth():
    """Worldbuilding's field suggestions: None with the local model
    preferred (they then use the model already in memory)."""
    if _off():                                      # A.4: Disable all AI holds here too
        return None
    cfg = _config()
    s = cfg.get_settings()
    if s.get("prefer_local_model", False) and s.get("enable_local_models", False):
        return None
    name = s.get("default_llm", "claude").lower()
    return _cloud(cfg, name, name, name)


def cloud_only():
    """The default cloud provider (the chapter planner, Plot's assistant,
    the Rephrase window's agent); with no key, the local model when local
    models are on (A.8: a writer with only a local model was told no AI
    was set up)."""
    if _off():                                      # A.4: Disable all AI holds here too
        return None
    cfg = _config()
    s = cfg.get_settings()
    name = s.get("default_llm", "claude")
    llm = _cloud(cfg, name, name.lower(), name)
    if llm is None and s.get("enable_local_models", False) and s.get("local_model_id", ""):
        return _local(s)                         # A.8: no online model: the one on this computer
    return llm


def personality():
    """A character's Personality assessment: the cloud first, else the
    on-device model on Apple silicon."""
    if _off():                                      # A.4: Disable all AI holds here too
        return None
    from src.ai.llm_client import LLMClient, LLMProvider
    from src.ai.mlx_utils import can_use_mlx
    from src.ai.provider_names import provider_for_name
    cfg = _config()
    settings = cfg.get_settings()
    provider = settings.get("default_llm", "claude")
    api_key = cfg.get_api_key(provider)
    if api_key:
        return LLMClient(provider=provider_for_name(provider), api_key=api_key,
                         model=settings.get(f"{provider}_model", None))
    if can_use_mlx():
        local_model = settings.get("local_model_id", "mlx-community/Qwen2.5-7B-Instruct-4bit")
        return LLMClient(provider=LLMProvider.MLX_LOCAL, model=local_model)
    return None


def rephrase_speakers():
    """The Rephrase window's multi-speaker detector."""
    if _off():                                      # A.4: Disable all AI holds here too
        return None
    from src.ai.llm_client import LLMClient, LLMProvider, HuggingFaceConfig
    cfg = _config()
    s = cfg.get_settings()
    if (s.get("prefer_local_model", False) and s.get("enable_local_models", False)
            and s.get("local_model_id")):
        mid = s["local_model_id"]
        is_mlx = "mlx" in mid.lower()
        hf = HuggingFaceConfig(
            model_id=mid, use_local=True,
            device=s.get("local_model_device", "auto"),
            quantization=(s.get("local_model_quantization")
                          if s.get("local_model_quantization") not in ("none", None) else None),
            trust_remote_code=s.get("local_model_trust_remote_code", False))
        provider = LLMProvider.MLX_LOCAL if is_mlx else LLMProvider.HUGGINGFACE_LOCAL
        return LLMClient(provider=provider, hf_config=hf)
    name = s.get("default_llm", "claude").lower()
    return _cloud(cfg, name, name, name)


def embeddings(provider_name: str) -> Optional[Any]:
    """The cloud client the project's search index may use for embeddings
    (not a writing task; unchanged by L.1)."""
    return _cloud(_config(), provider_name, provider_name, provider_name)

"""The chat's context preview shows the system prompt that is sent (A.6).

Before A.6 the preview showed ``SYSTEM_PROMPTS[mode]``, while Write mode
sent ``WRITER_SYSTEM_PROMPT`` (or the outline one): two different texts.
:func:`system` asks the prompt bank, as the chat does, at the tier of the
chat task's model read from the settings (never building it).
"""

from __future__ import annotations

from typing import Any, Dict


def tier_for(mode: str) -> str:
    from src.ai import adapter, model_tier
    if adapter.ai_off():
        return model_tier.NONE
    task = {"writer": "rephrase", "chapter_focus": "plot"}.get(mode, "general")
    if mode == "worldbuilding":                  # X.13: its own model when one is set
        from src.ai import chat_short
        task = chat_short.chat_task(mode)
    try:
        from src.config.creativeos_config import get_creativeos_config
        spec = (get_creativeos_config().resolve_task_model(task) or {}).get("spec") or {}
        if spec.get("kind"):
            return model_tier.tier_of_spec(spec)
    except Exception:
        pass
    try:
        from src.ai import model_profile
        size, where = model_profile._default_size()
        if size is None:
            return model_tier.NONE
        return model_tier.SMALL if where == "device" else model_tier.FRONTIER
    except Exception:
        return model_tier.MID


def system(mode: str, context: Dict[str, Any]) -> str:
    from src.ai import chat_short, prompt_bank
    return chat_short.say((context or {}).get("_project"),     # X.13: in the kind's words
                          prompt_bank.chat_system(mode, tier_for(mode),
                                                  (context or {}).get("writer_output_mode") or ""))

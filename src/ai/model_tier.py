"""Five tiers of model (piece A.4, 2 Dec).

The writer chose five tiers (checklist A.4 (a), 2 Dec): **none, small, mid,
large, frontier**, worked out from what the app already knows, with the
writer's own choice per model in Settings ▸ Models.

| Tier | What it is |
|---|---|
| none | no model for the task, or AI switched off in Settings |
| small | a model on this computer under :data:`SMALL_BELOW` billion parameters, or any model whose context is under :data:`SMALL_CONTEXT` tokens |
| mid | :data:`SMALL_BELOW` to under :data:`LARGE_FROM` billion, on this computer or the writer's server |
| large | :data:`LARGE_FROM` billion and over on the writer's server, or its Prompt size set to Large |
| frontier | Claude, ChatGPT, Gemini (their older, smaller models: mid) |

The order of the evidence:

1. the writer's choice for that model (Settings ▸ Models, kept with the
   model's limits as ``tier``; Automatic keeps none);
2. a context under :data:`SMALL_CONTEXT` tokens: small;
3. online: frontier, or mid for a name in :data:`OLDER_ONLINE`;
4. the writer's server: its Prompt size Large, or the parameters in the
   name; a server whose name gives no size: mid;
5. this computer: the parameters in the name; no size in the name:
   small.

**A.4 changes no reply.** Nothing reads the tier to change a prompt yet:
``model_profile.size`` (compact / standard / large) still decides every
prompt, exactly as before. A.6 and A.7 use the tier. :func:`old_size`
says how the two line up.

:func:`tier_of_spec` answers from a task's setting without building or
loading the model. No Qt here.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

NONE, SMALL, MID, LARGE, FRONTIER = "none", "small", "mid", "large", "frontier"
TIERS = (NONE, SMALL, MID, LARGE, FRONTIER)
CHOOSABLE = (SMALL, MID, LARGE, FRONTIER)        # what the writer may set
WORDS = {NONE: "No model", SMALL: "Small", MID: "Mid", LARGE: "Large", FRONTIER: "Frontier"}
AUTOMATIC = ""                                   # the writer's choice when none is set

SMALL_BELOW = 12.0        # billions: under this on this computer, small
LARGE_FROM = 100.0        # billions: from this on the writer's server, large
SMALL_CONTEXT = 16_000    # tokens: under this, small whatever else

ONLINE_PROVIDERS = {"claude", "chatgpt", "gemini"}
DEVICE_PROVIDERS = {"mlx_local", "huggingface_local"}
#: Online models smaller than today's frontier, by a word in their name.
OLDER_ONLINE = ("gpt-3.5", "claude-instant", "claude-2", "claude-3-haiku", "gemini-1.0",
                "gemini-pro-vision")


def _provider(llm: Any) -> str:
    provider = getattr(llm, "provider", None)
    value = getattr(provider, "value", provider)
    return value.lower() if isinstance(value, str) else ""


def _name(llm: Any) -> str:
    return (getattr(llm, "model", "") or
            getattr(getattr(llm, "hf_config", None), "model_id", "") or "")


def _billions(name: str) -> Optional[float]:
    from src.ai.model_profile import params_in
    got = params_in(name or "")
    return got[0] if got else None


def _by_size(n: Optional[float], unknown: str) -> str:
    if n is None:
        return unknown
    if n < SMALL_BELOW:
        return SMALL
    if n >= LARGE_FROM:
        return LARGE
    return MID


def _online(name: str) -> str:
    low = (name or "").lower()
    return MID if any(w in low for w in OLDER_ONLINE) else FRONTIER


# ── The writer's own choice ─────────────────────────────────────────────

def chosen(key: str) -> str:
    """The tier the writer set for the model kept under ``key``, or ""."""
    if not key:
        return AUTOMATIC
    try:
        from src.ai import model_limits
        got = str(model_limits.saved(key).get("tier") or "").strip().lower()
        return got if got in CHOOSABLE else AUTOMATIC
    except Exception:
        return AUTOMATIC


def key_of(llm: Any) -> str:
    """The key the model's choice is kept under: as its limits (L.9), and
    ``online:<provider>|<model>`` for an online model."""
    try:
        from src.ai import model_limits
        p = _provider(llm)
        if p in ONLINE_PROVIDERS:
            return model_limits.online_key(p, _name(llm))
        return model_limits.key_of(llm)
    except Exception:
        return ""


def key_of_spec(spec: Dict[str, Any]) -> str:
    try:
        from src.ai import model_limits
        if (spec or {}).get("kind") == "cloud":
            return model_limits.online_key(spec.get("provider") or "", spec.get("model") or "")
        return model_limits.key_of_spec(spec)
    except Exception:
        return ""


# ── From a built model ──────────────────────────────────────────────────

def _context(llm: Any) -> Tuple[int, bool]:
    try:
        from src.ai import context_budget
        ctx, _src, known = context_budget.context_of(llm)
        return int(ctx or 0), bool(known)
    except Exception:
        return 0, False


def tier_of(llm: Any) -> str:
    """This model's tier (the order is in the module's notes). Never raises."""
    if llm is None:
        return NONE
    try:
        mine = chosen(key_of(llm))
        if mine:
            return mine
        p = _provider(llm)
        if not p:                                   # a stand-in client (a test's fake)
            forced = getattr(llm, "compact_prompts", None)
            return SMALL if forced is True else MID
        ctx, known = _context(llm)
        if known and 0 < ctx < SMALL_CONTEXT:
            return SMALL
        if p in ONLINE_PROVIDERS:
            return _online(_name(llm))
        if p == "server":
            from src.ai.model_profile import LARGE as OLD_LARGE, server_size
            if server_size(getattr(llm, "server_url", "") or "", _name(llm)) == OLD_LARGE:
                return LARGE
            return _by_size(_billions(_name(llm)), MID)
        if p in DEVICE_PROVIDERS:
            return _by_size(_billions(_name(llm)), SMALL)
        return _by_size(_billions(_name(llm)), MID)  # the Hugging Face service
    except Exception:
        return MID


# ── From a task's setting, without building it ──────────────────────────

def tier_of_spec(spec: Any) -> str:
    """The tier of the model a setting names, read without building or
    loading it; ``none`` for an empty setting."""
    try:
        if isinstance(spec, str):
            from src.config.creativeos_config import parse_task_model_spec
            spec = parse_task_model_spec(spec)
        spec = spec or {}
        kind = spec.get("kind", "")
    except Exception:
        return NONE
    if not kind:
        return NONE
    mine = chosen(key_of_spec(spec))
    if mine:
        return mine
    if kind == "cloud":
        provider = (spec.get("provider") or "").lower()
        if provider == "server":
            return MID
        return _online(spec.get("model") or "")
    if kind == "server":
        from src.ai.model_profile import LARGE as OLD_LARGE, server_size
        if server_size(spec.get("url") or "", spec.get("model") or "") == OLD_LARGE:
            return LARGE
        return _by_size(_billions(spec.get("model") or ""), MID)
    if kind in ("hf", "mlx", "local"):
        return _by_size(_billions(spec.get("model_id") or ""), SMALL)
    if kind == "trained":                      # a model trained here: on this computer
        return SMALL
    return MID


# ── How the tiers line up with the three prompt sizes ───────────────────

def old_size(tier: str, on_device: bool = False) -> Optional[str]:
    """The ``model_profile`` size a tier stands beside today: small is
    compact, mid is compact on this computer and standard elsewhere, large
    is large, frontier is standard (as every online model has been)."""
    if tier == NONE:
        return None
    if tier == SMALL:
        return "compact"
    if tier == MID:
        return "compact" if on_device else "standard"
    if tier == LARGE:
        return "large"
    return "standard"

"""Resolve the LLMClient that should handle a given writing-tool task.

The writing tool lets users pick a per-task model in CreativeOS
settings (``model_for_plot``, ``model_for_rephrase``, etc.). Most call
sites already route through ``AgentSuite.get_llm_for_task`` for that,
but a handful of UI surfaces (notably the Critique/Grader worker)
build their own ``LLMClient`` straight from settings without ever
consulting an AgentSuite. This helper exists so those surfaces can
honour the same per-task preference without dragging the full
AgentSuite into every worker thread.

The chosen model can be ANY kind, not just a trained one — see
``creativeos_config.parse_task_model_spec``. Supported kinds:
    * trained (LoRA / fine-tune from the Training Studio)
    * hf      (local HuggingFace transformer)
    * mlx     (local MLX model, Apple Silicon)
    * local   (auto-detect mlx/hf based on the model id)
    * cloud   (Claude / ChatGPT / OpenAI / Gemini)
    * server  (the task's own OpenAI-compatible server, V.6: see
               ``task_server``; when it doesn't answer, the task's default
               chain stands in and the writer is told once)

Returns ``None`` when no per-task preference is set (or the chosen
model can't be constructed) so the caller's existing fallback path
runs unchanged.
"""

from __future__ import annotations

from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from src.ai.llm_client import LLMClient


# Why the most recent model construction failed (shown to the user).
_last_error: str = ""


def _build_local_llm(model_id: str,
                     force_mlx: Optional[bool] = None
                     ) -> Optional["LLMClient"]:
    """Construct an LLMClient for a local HF/MLX model id or path.

    ``force_mlx`` overrides the substring-based MLX detection — used
    when the user picked an explicit ``hf:`` or ``mlx:`` kind in
    settings; ``None`` falls back to the heuristic.
    """
    if not model_id:
        return None
    try:
        from src.config.ai_config import get_ai_config
        from src.ai.llm_client import (
            LLMClient, LLMProvider, HuggingFaceConfig,
        )
        from src.ai.mlx_utils import can_use_mlx

        local_settings = get_ai_config().get_local_model_settings()
        quantization = local_settings.get("quantization", "none")
        if quantization == "none":
            quantization = None
        trust = local_settings.get("trust_remote_code", True)

        hf_config = HuggingFaceConfig(
            model_id=model_id,
            use_local=True,
            device="auto",
            quantization=quantization,
            trust_remote_code=trust,
        )
        if force_mlx is True:
            use_mlx = can_use_mlx()
        elif force_mlx is False:
            use_mlx = False
        else:
            use_mlx = ("mlx" in model_id.lower()) and can_use_mlx()
        provider = (LLMProvider.MLX_LOCAL if use_mlx
                    else LLMProvider.HUGGINGFACE_LOCAL)
        return LLMClient(provider=provider, hf_config=hf_config)
    except Exception as e:
        global _last_error
        _last_error = f"Couldn't load the local model '{model_id}': {e}"
        print(f"[task_llm] Could not build local LLM '{model_id}': {e}")
        return None


def _build_cloud_llm(provider_name: str,
                     model_override: Optional[str] = None
                     ) -> Optional["LLMClient"]:
    """Construct an LLMClient for a cloud provider.

    ``provider_name`` is one of ``claude`` / ``chatgpt`` / ``openai`` /
    ``gemini`` (case-insensitive). ``model_override`` lets the caller
    pin a specific model id — falls back to whatever the user has
    configured in AI Settings for that provider.
    """
    try:
        from src.config.ai_config import get_ai_config
        from src.ai.llm_client import LLMClient, LLMProvider
    except Exception as e:
        print(f"[task_llm] cloud LLM imports failed: {e}")
        return None
    name = (provider_name or "").strip().lower()
    from src.ai.provider_names import provider_for_name
    provider = provider_for_name(name, None)
    if provider is None:
        print(f"[task_llm] unknown cloud provider '{provider_name}'")
        return None
    cfg = get_ai_config()
    api_key = cfg.get_api_key(name)
    if not api_key:
        print(f"[task_llm] no API key configured for '{name}' — "
              f"falling back to default LLM")
        return None
    model = model_override or cfg.get_model(name)
    try:
        llm = LLMClient(provider=provider, api_key=api_key,
                         model=model)
    except Exception as e:
        print(f"[task_llm] Could not build cloud LLM '{name}': {e}")
        return None
    return kept_home(llm)


def kept_home(llm):
    """L.6: for a project kept on the writer's own machines, an online model
    is never used: the model at home is, and the writer is told (else None,
    the plain result). Any other model, or an unticked project, unchanged."""
    from src.ai import own_machines
    if llm is not None and own_machines.is_online(llm) and own_machines.kept():
        return own_machines.instead(own_machines.name_of(llm))
    return llm


def _default_chain(task: str):
    """What ``task`` uses with its own setting empty: the General task's
    model (unless that is the task itself), else the default model. A
    task server that doesn't answer falls back to this (V.6)."""
    def build():
        if task != "every_task":                  # L.8: Every task first
            try:
                from src.config.creativeos_config import EVERY_TASK_KEY, get_creativeos_config
                spec = (get_creativeos_config().get(EVERY_TASK_KEY, "") or "").strip()
                if spec:
                    llm = build_llm_from_spec(spec, task="every_task")
                    if llm is not None:
                        return llm
            except Exception:
                pass
        if task != "general":
            try:
                from src.config.creativeos_config import get_creativeos_config
                if (get_creativeos_config().get("model_for_general", "") or "").strip():
                    llm = build_task_llm_override("general")
                    if llm is not None:
                        return llm
            except Exception:
                pass
        return build_default_llm()
    return build


def build_task_llm_override(task: str, fallback=None) -> Optional["LLMClient"]:
    """Return an ``LLMClient`` for the user-chosen task model, or ``None``.

    ``task`` should be one of: ``rephrase``, ``plot``, ``worldbuilding``,
    ``character``, ``critique``, ``voice``, ``general``. Unknown tasks
    return ``None``. Resolves any spec kind — trained, local HF/MLX,
    cloud, or the task's own server. ``fallback`` (optional, a function
    returning a model) is what a task server hands over to when it
    doesn't answer; by default the task's default chain.
    """
    from src.ai.adapter import ai_off
    if ai_off():                                    # A.4: Disable all AI holds on every route
        return None
    try:
        from src.config.creativeos_config import get_creativeos_config
        cfg = get_creativeos_config()
        res = cfg.resolve_task_model(task)
    except Exception as e:
        print(f"[task_llm] resolve_task_model failed: {e}")
        return None

    spec = (res or {}).get("spec") or {"kind": ""}
    kind = spec.get("kind", "")
    if not kind:
        return None

    if kind == "trained":
        trained = (res or {}).get("trained_model") or {}
        path = trained.get("path", "")
        return _build_local_llm(path)
    if kind in ("hf", "mlx", "local"):
        force_mlx = None
        if kind == "mlx":
            force_mlx = True
        elif kind == "hf":
            force_mlx = False
        return _build_local_llm(spec.get("model_id", ""),
                                  force_mlx=force_mlx)
    if kind == "cloud":
        return _build_cloud_llm(spec.get("provider", ""),
                                  model_override=spec.get("model"))
    if kind == "server":
        from src.ai import task_server
        # The notice names the task whose setting holds the server (L.1):
        # General's server, reached through an empty task, is General's.
        holder = {"general": "general", "every": "every_task"}.get(
            (res or {}).get("source"), task)                          # L.8: Every task's
        return task_server.build(spec, holder, fallback or _default_chain(holder))
    return None


def build_llm_from_spec(spec_str: str, fallback=None, task: str = "") -> Optional["LLMClient"]:
    """Build an ``LLMClient`` straight from a model spec string
    (``trained:<name>``, ``mlx:<id>``, ``hf:<id>``, ``local:<id>``,
    ``cloud:<provider>[:<model>]``, ``server:<address>|<model>``). ``None``
    for an empty or unresolvable spec. ``fallback``: what a server spec
    hands over to when the server doesn't answer (default: the default
    model). ``task``: the task whose setting holds the spec, named in the
    notice when a server doesn't answer (L.1)."""
    try:
        from src.config.creativeos_config import (
            parse_task_model_spec, load_trained_models,
        )
    except Exception:
        return None
    spec = parse_task_model_spec(spec_str or "")
    kind = spec.get("kind", "")
    if kind == "trained":
        entry = next((m for m in load_trained_models()
                      if m.get("name") == spec.get("name")), None)
        return _build_local_llm(entry.get("path", "")) if entry else None
    if kind in ("hf", "mlx", "local"):
        force = {"mlx": True, "hf": False}.get(kind)
        return _build_local_llm(spec.get("model_id", ""), force_mlx=force)
    if kind == "cloud":
        return _build_cloud_llm(spec.get("provider", ""),
                                model_override=spec.get("model"))
    if kind == "server":
        from src.ai import task_server
        return task_server.build(spec, task, fallback or build_default_llm)
    return None


def build_critique_llm(spec_override: str = "") -> Optional["LLMClient"]:
    """The model for critique / analysis reports.

    Resolution: an explicit ``spec_override`` (the picker in the Critique
    tab) → the ``model_for_critique`` task setting → the legacy
    ``model_for_plot`` setting the critique used before it had its own
    task → ``None`` (caller uses the global default model).
    """
    from src.ai.adapter import ai_off
    if ai_off():                                    # A.4: Disable all AI holds on every route
        return None
    if spec_override:
        llm = (build_llm_from_spec(spec_override, fallback=lambda: build_critique_llm(""),
                                   task="critique")
               if _is_server(spec_override) else build_llm_from_spec(spec_override))
        if llm is not None:
            return llm
    try:
        from src.config.creativeos_config import get_creativeos_config
        cfg = get_creativeos_config()
        if (cfg.get("model_for_critique", "") or "").strip():
            spec = cfg.get("model_for_critique", "")
            llm = (build_llm_from_spec(spec, fallback=_critique_rest, task="critique")
                   if _is_server(spec) else build_llm_from_spec(spec))
            if llm is not None:
                return llm
        if (cfg.get("model_for_plot", "") or "").strip():
            return build_task_llm_override("plot")
    except Exception as e:
        print(f"[task_llm] critique model resolution failed: {e}")
    return None


def _is_server(spec: str) -> bool:
    return (spec or "").strip().startswith("server:")


def _critique_rest():
    """The critique's chain after its own setting (a critique server that
    doesn't answer hands over to this): the plot task model, else the
    default model."""
    try:
        from src.config.creativeos_config import get_creativeos_config
        if (get_creativeos_config().get("model_for_plot", "") or "").strip():
            llm = build_task_llm_override("plot")
            if llm is not None:
                return llm
    except Exception:
        pass
    return build_default_llm()


def build_default_llm() -> Optional["LLMClient"]:
    """The user's default model from AI Settings: the configured local
    model when "prefer local" is on, otherwise the default cloud
    provider. ``None`` when AI is disabled or nothing is configured."""
    global _last_error
    _last_error = ""
    try:
        from src.config.ai_config import get_ai_config
        cfg = get_ai_config()
        if cfg.is_ai_disabled():
            _last_error = "AI features are turned off in Settings."
            return None
        settings = cfg.get_settings()
    except Exception as e:
        print(f"[task_llm] AI settings unavailable: {e}")
        return None
    local_id = settings.get("local_model_id", "")
    if (settings.get("prefer_local_model", False)
            and settings.get("enable_local_models", False) and local_id):
        llm = _build_local_llm(local_id)
        if llm is not None:
            return llm
        local_error = _last_error
        cloud = _build_cloud_llm(settings.get("default_llm", "claude"))
        _last_error = "" if cloud is not None else local_error
        return cloud
    return _build_cloud_llm(settings.get("default_llm", "claude"))


def no_model_message() -> str:
    """User-facing explanation for when no model can be built."""
    if _last_error:
        return (f"{_last_error}\n\nCheck the model under Settings › Local Models, "
                f"pick a different one, or add a cloud API key under Settings › "
                f"AI Configuration.")
    return ("No AI model is configured.\n\nAdd an API key under Settings › AI "
            "Configuration, or enable a local model (Settings › Local Models).")

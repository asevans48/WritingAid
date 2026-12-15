"""CreativeOS configuration — shared LLM settings + tool registry.

CreativeOS is the launcher shell that hosts individual tools (Writing Tool
today, Business Agents and Online Platform tomorrow). This module owns:

  * The shared LLM/model preferences applied across every tool by default
  * The tool registry (id, name, description, icon, launcher callback,
    availability flag)
  * Persistence to ``~/.creativeos/config.json``
  * Backwards-compat migration from the old ``~/.writer_platform`` dir

Per-tool configs live in their own files (e.g. the Writing Tool keeps
``~/.writer_platform/ai_config.json``). When a tool launches, it reads
the shared LLM defaults from this module and merges them with its own
overrides, so a user can change the model in one place and have every
tool pick it up — while still letting any tool deviate when it needs to.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


# Where the shared OS config lives. Per-tool dirs sit alongside.
CREATIVEOS_DIR = Path.home() / ".creativeos"
CREATIVEOS_CONFIG_FILE = CREATIVEOS_DIR / "config.json"

# Legacy Writing Tool config we migrate from on first launch
LEGACY_WRITER_DIR = Path.home() / ".writer_platform"
LEGACY_WRITER_CONFIG = LEGACY_WRITER_DIR / "ai_config.json"


# ── Shared LLM defaults ──────────────────────────────────────

# These are the keys the OS owns. Any tool can override any of them by
# writing to its own config file, but if the tool has no opinion it
# falls back to these.
SHARED_LLM_DEFAULTS: Dict[str, Any] = {
    # Cloud provider keys (also stored in OS keychain when possible)
    "claude_api_key": "",
    "chatgpt_api_key": "",
    "gemini_api_key": "",
    "huggingface_token": "",

    # Provider preference
    "default_llm": "claude",  # claude | chatgpt | gemini | server
    "claude_model": "claude-opus-4-7",
    "openai_model": "gpt-4-turbo-preview",
    "gemini_model": "gemini-pro",

    # Your own OpenAI-compatible model server (default_llm = "server")
    "server_url": "",
    "server_model": "",
    "server_api_key": "",

    # Local model preferences
    "prefer_local_model": False,
    "enable_local_models": False,
    "local_model_id": "",
    "local_model_device": "auto",
    "local_model_quantization": "none",
    "local_model_trust_remote_code": False,

    # Master switch
    "disable_all_ai": False,

    # Per-task model overrides. Each is the *name* of a registered trained
    # model (see ``trained_models.json``) or empty string to fall back to
    # the global ``local_model_id`` / cloud default. The Writing Tool reads
    # these via ``resolve_task_model()``.
    #
    # Tasks:
    #   * rephrase     — sentence-level rewriting in the manuscript editor
    #   * plot         — outline / plot generation
    #   * worldbuilding — generate world elements (locations, factions, lore)
    #   * character    — character profiles, backstories, voice
    #   * critique     — critique / analysis reports (Critique tab)
    #   * voice        — voice profiling (V.6): naming voice groups, the
    #                    Critique's voice reading and voice checks, and the
    #                    model-made voice profiles. Empty = today's models
    #                    (Rephrase for names, the Critique's for the rest).
    #   * general      — fallback for chat / lookup
    #   * adaptation   — Start an adaptation's first drafts (G.14). Empty =
    #                    the Writing & rephrasing model, as before.
    #   * book         — Book check & long reads (L.1): the book check with
    #                    a model, proofreading inside it, the editorial
    #                    letter. Empty = the Critique & analysis model (and,
    #                    with none, the default model).
    "model_for_rephrase": "",
    "model_for_adaptation": "",
    "model_for_plot": "",
    "model_for_worldbuilding": "",
    "model_for_character": "",
    "model_for_critique": "",
    "model_for_book": "",
    "model_for_voice": "",
    "model_for_general": "",

    # Multi-model memory management. Both the writing tool's per-task
    # cache (``AgentSuite._task_local_llms``) AND the global
    # ``LoadedModelCache`` honour these limits so the user can't blow
    # past the configured headroom by routing through different surfaces.
    #
    #   max_loaded_models    — hard cap on simultaneously-loaded local
    #                          models. LRU evicts the least-recently-used
    #                          model when the cap is hit. 1 = "always
    #                          one at a time" (slow but minimal RAM);
    #                          higher = faster task switching at the
    #                          cost of more RAM. Default 2 keeps
    #                          existing behaviour.
    #   model_cache_ram_pct  — soft cap on aggregate model RAM as a
    #                          percentage of the system's *available*
    #                          RAM (not total — leaves headroom for
    #                          other apps). When estimated usage
    #                          exceeds this, LRU evicts even if
    #                          ``max_loaded_models`` hasn't been hit.
    #                          Default 60% matches the previous hard-
    #                          coded value.
    "max_loaded_models": 2,
    "allow_oversized_local_models": False,
    "model_cache_ram_pct": 60,

    # Transfer-learning data collection (opt-in). Each flag gates one
    # source-type pipeline in the unified learning DB.
    "enable_rephrase_data_collection": False,
    "enable_chat_data_collection": False,  # already used by chat history
    "enable_worldbuilding_data_collection": False,
    "enable_character_data_collection": False,
    "enable_plot_data_collection": False,

    # Built-in base models the user has hidden from the Training Studio's
    # picker. List of HuggingFace ids from MLX_MODELS / PYTORCH_MODELS.
    # Empty list = show every catalog entry.
    "excluded_base_models": [],
}


# Tasks that the writing tool can route to a dedicated trained model.
# Order is the order shown in the settings UI.
TASK_MODEL_KEYS: List[str] = [
    "model_for_rephrase",
    "model_for_adaptation",
    "model_for_plot",
    "model_for_worldbuilding",
    "model_for_character",
    "model_for_critique",
    "model_for_book",
    "model_for_voice",
    "model_for_general",
]

TASK_MODEL_LABELS: Dict[str, str] = {
    "model_for_rephrase": "Writing & rephrasing",
    "model_for_adaptation": "Adaptation drafts",
    "model_for_plot": "Plot / outline generation",
    "model_for_worldbuilding": "Worldbuilding",
    "model_for_character": "Character generation",
    "model_for_critique": "Critique & analysis",
    "model_for_book": "Book check & long reads",
    "model_for_voice": "Voice profiling",
    "model_for_general": "General chat / lookup",
    "model_for_every_task": "Every task",          # L.8: not one task; see EVERY_TASK_KEY
}

# L.8: the model every task uses unless its own row says otherwise. Not in
# TASK_MODEL_KEYS (it is not a task); absent from the settings until the
# writer chooses one. The chain: the task's own choice, then this, then
# General's, then the app's own model.
EVERY_TASK_KEY = "model_for_every_task"

# A line of help for a task's row in Settings (its tooltip), where the
# label alone does not say what the task covers.
TASK_MODEL_HELP: Dict[str, str] = {
    "model_for_adaptation": ("Start an adaptation's first drafts (the manuscript tree's "
                             "right-click ▸ Adapt into ▸ … ▸ Draft it). (default) uses the "
                             "Writing & rephrasing model."),
    "model_for_book": ("The book check with a model, the proofreading inside it, and the "
                       "editorial letter: the long reads of the whole book. (default) uses "
                       "the Critique & analysis model (and, with none set, your default "
                       "model)."),
    "model_for_voice": ("Naming your voice groups, the Critique's reading of your voice and "
                        "its voice checks, and the voice profiles. (default) keeps today's "
                        "models: the Writing & rephrasing model for names and profiles, the "
                        "Critique & analysis model for the rest."),
}


# Where the registry of locally-trained models lives.
TRAINED_MODELS_REGISTRY = CREATIVEOS_DIR / "trained_models.json"
TRAINED_MODELS_DIR = CREATIVEOS_DIR / "trained_models"


# ── Per-task model spec format ───────────────────────────────
# Each ``model_for_<task>`` setting is a string. Historically it stored
# only a Training Studio "name" (i.e. registered trained model); now it
# carries an arbitrary model spec so the user can route a task to ANY
# model — trained, local HuggingFace, local MLX, or a cloud provider.
#
# Format (backwards-compatible): ``"<kind>:<value>"``
#   - ``""``                    → fall back to global default
#   - ``"<bare_name>"``         → legacy: treated as ``trained:<bare_name>``
#                                 so existing settings keep working
#   - ``"trained:<name>"``      → trained model registered in trained_models.json
#   - ``"hf:<model_id>"``       → local HuggingFace transformer (e.g. mistralai/...)
#   - ``"mlx:<model_id>"``      → local MLX model (Apple Silicon only)
#   - ``"local:<model_id>"``    → auto-detect (mlx if id contains "mlx",
#                                 else hf) — useful when the user pastes
#                                 an id from the catalog without prefix
#   - ``"cloud:<provider>"`` /
#     ``"cloud:<provider>:<model>"``
#                                → cloud provider (claude / chatgpt / openai /
#                                 gemini), with optional explicit model id;
#                                 omit the model to use the default the
#                                 user configured in AI Settings
#   - ``"server:<address>|<model>"``
#                                → a task's own OpenAI-compatible server
#                                 (V.6): its address and model name (the
#                                 model may be empty: the server's
#                                 default). Its optional key is kept
#                                 beside the other keys, by address
#                                 (``task_server.key_for``), never in the
#                                 spec. An older app reads this as an
#                                 unknown trained-model name, misses, and
#                                 falls through to its next tier.
#
# All consumers should use ``parse_task_model_spec`` rather than
# substring-matching the raw string.

# Valid kinds. Kept here so settings UI and resolver agree on the set.
TASK_MODEL_KINDS = (
    "trained", "hf", "mlx", "local", "cloud", "server",
)

# Between a task server's address and its model name in a spec (V.6).
TASK_SERVER_SEP = "|"

# Cloud providers we know how to construct LLMClient for.
TASK_CLOUD_PROVIDERS = ("claude", "chatgpt", "openai", "gemini", "server")


def parse_task_model_spec(spec: str) -> Dict[str, Any]:
    """Parse a per-task model setting string into its components.

    Returns a dict with ``kind`` and the kind-appropriate fields:
      - trained: ``{"kind": "trained", "name": str}``
      - hf:      ``{"kind": "hf", "model_id": str}``
      - mlx:     ``{"kind": "mlx", "model_id": str}``
      - local:   ``{"kind": "local", "model_id": str}``  (auto-detect mlx/hf)
      - cloud:   ``{"kind": "cloud", "provider": str, "model": str|None}``
      - server:  ``{"kind": "server", "url": str, "model": str}``  (V.6)
      - empty:   ``{"kind": ""}``  (caller should fall back to default)

    Unknown / malformed specs are treated as legacy bare trained-model
    names so old configs keep working — the registry lookup will simply
    miss and the resolver will fall through to the next tier.
    """
    s = (spec or "").strip()
    if not s:
        return {"kind": ""}
    # Cloud has up to two colons (cloud:claude:claude-opus-4-5) — must
    # be parsed before the generic single-split path.
    if s.startswith("cloud:"):
        rest = s[len("cloud:"):]
        if ":" in rest:
            provider, model = rest.split(":", 1)
        else:
            provider, model = rest, None
        return {
            "kind": "cloud",
            "provider": provider.strip().lower(),
            "model": (model.strip() if model else None) or None,
        }
    # A task's own server (V.6): the address holds colons, so it is split
    # on the separator, not on ":".
    if s.startswith("server:"):
        rest = s[len("server:"):]
        url, _sep, model = rest.partition(TASK_SERVER_SEP)
        return {"kind": "server", "url": url.strip(), "model": model.strip()}
    # Other prefixes: single colon split.
    if ":" in s:
        kind, value = s.split(":", 1)
        kind = kind.strip().lower()
        value = value.strip()
        if kind == "trained":
            return {"kind": "trained", "name": value}
        if kind == "hf":
            return {"kind": "hf", "model_id": value}
        if kind == "mlx":
            return {"kind": "mlx", "model_id": value}
        if kind == "local":
            return {"kind": "local", "model_id": value}
        # Unknown prefix → fall through and treat the whole string as a
        # legacy trained-model name (the prefix is just part of the name).
    return {"kind": "trained", "name": s}


def format_task_model_spec(kind: str, **fields) -> str:
    """Inverse of ``parse_task_model_spec``. Used by the settings UI
    to serialise a user pick back to the storage string."""
    if not kind:
        return ""
    if kind == "trained":
        return f"trained:{fields.get('name', '').strip()}"
    if kind in ("hf", "mlx", "local"):
        return f"{kind}:{fields.get('model_id', '').strip()}"
    if kind == "cloud":
        provider = fields.get("provider", "").strip().lower()
        model = (fields.get("model") or "").strip()
        if model:
            return f"cloud:{provider}:{model}"
        return f"cloud:{provider}"
    if kind == "server":
        url = (fields.get("url") or "").strip()
        model = (fields.get("model") or "").strip()
        return f"server:{url}{TASK_SERVER_SEP}{model}" if url else ""
    return ""


# ── Tool registry ────────────────────────────────────────────

@dataclass
class CreativeOSTool:
    """One tool that can be launched from the CreativeOS launcher."""
    id: str                  # short stable id (e.g. "writing")
    name: str                # display name
    description: str         # one-line tagline
    icon: str = "🛠"         # emoji / unicode glyph for the launcher tile
    available: bool = True   # False -> rendered as "Coming soon"
    config_subdir: Optional[str] = None  # tool-specific config dir name
    launcher: Optional[Callable[[], Any]] = field(default=None, repr=False)
    keywords: List[str] = field(default_factory=list)  # for "Ask AI what to do"


def default_tools() -> List[CreativeOSTool]:
    """The built-in tool list. Launcher callbacks are wired separately
    so this module stays import-safe (no circular deps with UI code).
    """
    return [
        CreativeOSTool(
            id="writing",
            name="Writing Tool",
            description="Long-form writing with worldbuilding, drafts, and AI.",
            icon="✍️",
            available=True,
            config_subdir="writer_platform",
            keywords=["write", "novel", "story", "manuscript", "chapter",
                      "draft", "worldbuilding", "character"],
        ),
        CreativeOSTool(
            id="training",
            # Dataset Curation (decision 38): the id stays "training" so
            # older settings and launcher layouts still find it.
            name="Dataset Curation",
            description=("Gather, curate, split and export training and "
                         "validation sets from your writing and other "
                         "sources."),
            icon="🎓",
            available=True,
            keywords=["dataset", "curation", "corpus", "export", "train",
                      "training", "validation", "fine-tune", "finetune",
                      "lora", "transfer", "learning", "huggingface", "dvc",
                      "model", "custom"],
        ),
        CreativeOSTool(
            id="model_hub",
            name="Local Models Hub",
            description=("Browse, load, test, and delete every local "
                         "model — trained or pretrained. Single source "
                         "of truth across CreativeOS."),
            icon="🧠",
            available=True,
            keywords=["model", "models", "hub", "load", "unload", "delete",
                      "local", "registered", "trained", "pretrained",
                      "cache", "ram", "gpu", "loaded", "registry",
                      "test", "evaluate", "swap"],
        ),
        CreativeOSTool(
            id="business_agents",
            name="Business Agents",
            description="Marketing copy, emails, briefs — coming soon.",
            icon="💼",
            available=False,
            keywords=["email", "marketing", "copy", "brief", "business"],
        ),
        CreativeOSTool(
            id="online_platform",
            name="Online Platform",
            description="Connect to your CreativeOS account — coming soon.",
            icon="☁️",
            available=False,
            keywords=["online", "cloud", "sync", "account", "share"],
        ),
    ]


# ── Trained-model registry (locally fine-tuned models) ──────

def load_trained_models() -> List[Dict[str, Any]]:
    """Read the locally-trained models registry, returning [] if missing."""
    if not TRAINED_MODELS_REGISTRY.exists():
        return []
    try:
        with open(TRAINED_MODELS_REGISTRY, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception as e:
        print(f"[CreativeOS] Could not read trained models registry: {e}")
        return []


def save_trained_models(models: List[Dict[str, Any]]) -> bool:
    """Persist the registry."""
    try:
        TRAINED_MODELS_REGISTRY.parent.mkdir(parents=True, exist_ok=True)
        with open(TRAINED_MODELS_REGISTRY, 'w', encoding='utf-8') as f:
            json.dump(models, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"[CreativeOS] Could not save trained models registry: {e}")
        return False


def delete_trained_model(name: str, *, remove_files: bool = True) -> bool:
    """Remove a trained model and propagate the deletion everywhere.

    Steps:
      1. Drop the entry from ``trained_models.json``.
      2. Optionally wipe the model directory on disk.
      3. Clear any per-task model setting (``model_for_rephrase``,
         ``model_for_general``, etc.) that still points at this name —
         the writing tool falls back through general → global cleanly,
         so a deleted task model just reverts to the default.
      4. Best-effort: invalidate any in-process AgentSuite's cached
         LLM clients so a stale handle to the now-deleted model isn't
         used on the next dispatch.

    Returns True if anything was removed from the registry.
    """
    import shutil

    models = load_trained_models()
    target = next((m for m in models if m.get("name") == name), None)
    if target is None:
        return False

    # 1. Drop from registry
    new_models = [m for m in models if m.get("name") != name]
    save_trained_models(new_models)

    # 2. Wipe the model directory (best-effort)
    if remove_files:
        path = target.get("path", "")
        if path:
            try:
                p = Path(path)
                if p.exists() and p.is_dir():
                    shutil.rmtree(p)
            except Exception as e:
                print(f"[CreativeOS] Could not remove model dir {path}: {e}")

    # 3. Reset any per-task settings pointing at this name. The
    # resolver in CreativeOSConfig.resolve_task_model already cascades
    # task → general → global, so clearing is the right behavior:
    # a deleted task model silently reverts to the default.
    cfg = get_creativeos_config()
    changed = False
    for key in TASK_MODEL_KEYS:
        if cfg.settings.get(key) == name:
            cfg.settings[key] = ""
            changed = True
    if changed:
        cfg.save()

    # 4. Invalidate any live AgentSuite caches. We don't hold a
    # reference to suites from here, so this is best-effort via the
    # gc — most apps have a single AgentSuite instance.
    try:
        import gc
        from src.ai.agent_suite import AgentSuite
        for obj in gc.get_objects():
            if isinstance(obj, AgentSuite):
                try:
                    obj.reset_task_llm_cache()
                except Exception:
                    pass
    except Exception:
        # Agent suite not loaded in this process — fine.
        pass

    # 5b. Drop the model's test history. Orphaned test records
    # for a deleted model serve no purpose and would clutter
    # downstream stats. Best-effort — failures don't block deletion.
    try:
        from src.data.model_test_store import delete_all_for_model
        delete_all_for_model(name)
    except Exception:
        pass

    # 5. Evict from the process-wide LoadedModelCache so the Model
    # Hub / Training Studio test runner / Writing Tool agent suite
    # can't return a tokenizer+model pair that no longer corresponds
    # to a registry entry. Without this, deleting a model via the
    # Training Studio's Manage Trained Models dialog leaves stale
    # weights in cache memory; subsequent test runs on OTHER models
    # can fail because the cache key for the deleted entry is still
    # present, occupying RAM budget that isn't actually free.
    try:
        from src.ai.model_cache import get_default_cache
        # Build a synthetic registry-style entry just to compute the
        # cache key. The cache uses (kind, id, path) as its key, so
        # we only need those three fields; the model class doesn't
        # matter here.
        from src.data.model_registry import KIND_TRAINED, ModelEntry
        synthetic = ModelEntry(
            id=name,
            kind=KIND_TRAINED,
            display_name=name,
            path=str(target.get("path") or ""),
        )
        get_default_cache().evict(synthetic)
    except Exception:
        # Cache module not loaded yet, or eviction raced with another
        # caller — either way the worst case is a stale entry that
        # the LRU policy will evict on its own.
        pass

    return True


def register_trained_model(name: str, path: str, base_model: str,
                           dataset_size: int, notes: str = "",
                           *,
                           intent: str = "",
                           genres: Optional[List[str]] = None,
                           tones: Optional[List[str]] = None,
                           continued_from: str = "") -> Dict[str, Any]:
    """Add a newly-trained model to the registry (or update by name).

    Args:
        intent: training intent ("voice", "rephrase", "plot",
            "worldbuilding", "character", "chat") so the test-step
            picker can group models by task. Empty string for legacy /
            unknown entries — they'll show under "Uncategorized".
        genres: canonical genre keys the model was trained on.
        tones: canonical tone keys (if the user opted in).
        continued_from: name of the prior trained model this one was
            fine-tuned on top of, or empty for from-base runs. Lets the
            UI surface a training lineage (Model B ← Model A ← base).
    """
    from datetime import datetime as _dt
    models = load_trained_models()
    entry = {
        "name": name,
        "path": str(path),
        "base_model": base_model,
        "dataset_size": dataset_size,
        "created_at": _dt.now().isoformat(timespec='seconds'),
        "notes": notes,
        "intent": intent or "",
        "genres": list(genres) if genres else [],
        "tones": list(tones) if tones else [],
        "continued_from": continued_from or "",
    }
    # Replace any existing entry with the same name
    models = [m for m in models if m.get("name") != name]
    models.append(entry)
    save_trained_models(models)
    return entry


# ── Config object ────────────────────────────────────────────

class CreativeOSConfig:
    """Loads / saves CreativeOS-level config and brokers it to tools."""

    def __init__(self):
        self.config_dir = CREATIVEOS_DIR
        self.config_file = CREATIVEOS_CONFIG_FILE
        self.settings: Dict[str, Any] = SHARED_LLM_DEFAULTS.copy()
        self._keys_seen: Dict[Any, Any] = {}     # K.1: the keys as loaded
        self._load()

    # ── persistence ──

    def _load(self) -> None:
        """Read the OS config from disk; migrate from the legacy Writing
        Tool config if no OS config exists yet so existing users don't
        have to reconfigure their LLM.
        """
        self.config_dir.mkdir(parents=True, exist_ok=True)

        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                merged = SHARED_LLM_DEFAULTS.copy()
                merged.update(loaded)
                self.settings = merged
                self._fill_keys()
                self._with_write()
                return
            except Exception as e:
                print(f"[CreativeOS] Could not read {self.config_file}: {e}")
                # fall through to defaults

        # First launch — try to inherit from the Writing Tool config
        if LEGACY_WRITER_CONFIG.exists():
            try:
                with open(LEGACY_WRITER_CONFIG, 'r', encoding='utf-8') as f:
                    legacy = json.load(f)
                migrated = SHARED_LLM_DEFAULTS.copy()
                # Only carry over keys we own
                for k in SHARED_LLM_DEFAULTS:
                    if k in legacy:
                        migrated[k] = legacy[k]
                self.settings = migrated
                self.save()
                print(f"[CreativeOS] Migrated LLM settings from "
                      f"{LEGACY_WRITER_CONFIG}")
            except Exception as e:
                print(f"[CreativeOS] Migration from legacy config failed: {e}")

    def save(self) -> bool:
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
            # Temporary file, then swap: an interrupted save leaves the old
            # settings whole (piece 0.4).
            from src.data.safe_store import write_text
            from src.config import key_store            # K.1: keys to the keychain
            data = key_store.for_file(self.settings, self.config_file,
                                      self.settings, getattr(self, "_keys_seen", None))
            write_text(self.config_file,
                       json.dumps(data, indent=2, ensure_ascii=False))
            return True
        except Exception as e:
            print(f"[CreativeOS] Could not save config: {e}")
            return False

    def _with_write(self) -> None:
        """Until the two have saved as one, take each shared setting from
        where the writer chose it, Write's file included (in memory only;
        ``shared_settings``, 2 Dec)."""
        try:
            from src.config import shared_settings
            shared_settings.merge_from_write(self.settings)
        except Exception as e:
            print(f"[CreativeOS] Write's settings not merged: {type(e).__name__}")

    def _fill_keys(self) -> None:
        """K.1: each key through ``key_store.key`` (the keychain first, once
        the keys have moved; this file second)."""
        try:
            from src.config import key_store
            self._keys_seen = {}
            key_store.fill(self.settings, self.settings, self._keys_seen)
        except Exception as e:
            print(f"[CreativeOS] Keys not read from the keychain: {type(e).__name__}")

    # ── accessors ──

    def get(self, key: str, default: Any = None) -> Any:
        return self.settings.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.settings[key] = value
        self.save()

    def update(self, **kwargs) -> None:
        self.settings.update(kwargs)
        self.save()

    def has_llm_configured(self) -> bool:
        """Return True iff the user has set up *some* LLM access path."""
        if self.settings.get("disable_all_ai"):
            return False
        if any(self.settings.get(k) for k in (
                "claude_api_key", "chatgpt_api_key", "gemini_api_key")):
            return True
        if self.settings.get("enable_local_models") and \
                self.settings.get("local_model_id"):
            return True
        return False

    def shared_llm_settings(self) -> Dict[str, Any]:
        """Return a copy of the shared LLM defaults the OS holds."""
        return {k: self.settings.get(k, v)
                for k, v in SHARED_LLM_DEFAULTS.items()}

    def resolve_task_model(self, task: str) -> Dict[str, Any]:
        """Resolve which model the writing tool should use for a given task.

        Resolution chain (first match wins):
          1. The task-specific override, if set AND it points to
             something that resolves cleanly (trained model dir exists,
             cloud provider known, etc.).
          2. The ``model_for_general`` override, same check.
          3. ``spec={"kind":""}`` — caller falls back to the global
             ``local_model_id`` or its cloud provider.

        Returns a richer dict than the original implementation so
        callers can build ANY kind of LLM client — trained, local
        HuggingFace, local MLX, or cloud — not just the trained ones
        the picker historically restricted to. Backwards compat is
        preserved: bare names in ``model_for_*`` are interpreted as
        legacy trained-model references, and the ``trained_model``
        key in the returned dict is still set when the spec resolves
        to a registered trained model (so ``AgentSuite`` and friends
        keep working unchanged).

        Returned shape::

            {
              "source": "task" | "every" | "general" | "fallback",
              "spec":   {<parsed_task_model_spec>},
              "trained_model": <registry entry|None>,
              "fallback_local_model_id": <global local_model_id>,
            }
        """
        key = f"model_for_{task}" if not task.startswith("model_for_") else task
        registry = load_trained_models()
        by_name = {e.get("name", ""): e for e in registry}

        def _resolve(spec_str: str):
            """Try to interpret ``spec_str``. Returns
            ``(spec_dict, trained_entry_or_None)`` on success, or
            ``(None, None)`` when the spec points at something that
            doesn't exist (the caller falls through to the next tier).
            """
            spec = parse_task_model_spec(spec_str)
            kind = spec.get("kind", "")
            if not kind:
                return None, None
            if kind == "trained":
                entry = by_name.get(spec.get("name", ""))
                if not entry:
                    return None, None
                path = entry.get("path", "")
                if path and not Path(path).exists():
                    # Registered but the directory was removed —
                    # treat as broken pointer.
                    return None, None
                return spec, entry
            if kind in ("hf", "mlx", "local"):
                if not spec.get("model_id"):
                    return None, None
                return spec, None
            if kind == "cloud":
                if spec.get("provider") not in TASK_CLOUD_PROVIDERS:
                    return None, None
                return spec, None
            if kind == "server":
                if not spec.get("url"):
                    return None, None
                return spec, None
            return None, None

        source = "fallback"
        chosen_spec = None
        trained_entry = None
        if key in TASK_MODEL_KEYS:
            chosen_spec, trained_entry = _resolve(
                (self.settings.get(key) or "").strip())
            if chosen_spec is not None:
                source = "task"
        if chosen_spec is None:                   # L.8: Every task, before General
            chosen_spec, trained_entry = _resolve(
                (self.settings.get(EVERY_TASK_KEY) or "").strip())
            if chosen_spec is not None:
                source = "every"
        if chosen_spec is None:
            chosen_spec, trained_entry = _resolve(
                (self.settings.get("model_for_general") or "").strip())
            if chosen_spec is not None and source == "fallback":
                source = "general"

        return {
            "source": source,
            "spec": chosen_spec or {"kind": ""},
            "trained_model": trained_entry,
            "fallback_local_model_id": self.settings.get(
                "local_model_id", ""),
        }

    def excluded_base_models(self) -> List[str]:
        """Return the HF ids the user has hidden from the training picker."""
        v = self.settings.get("excluded_base_models", [])
        return list(v) if isinstance(v, (list, tuple)) else []

    def set_excluded_base_models(self, ids: List[str]) -> None:
        """Persist the set of catalog ids the user wants to hide.

        Called by the "Manage built-in models" dialog after the user
        toggles checkboxes. Deduplicates and sorts for stability.
        """
        clean = sorted({str(i).strip() for i in ids if str(i).strip()})
        self.set("excluded_base_models", clean)

    def task_settings(self, task: str) -> Dict[str, Any]:
        """Return shared LLM settings overridden for one task.

        Layered:
          • Local kinds (trained / hf / mlx / local) flip
            ``enable_local_models`` / ``prefer_local_model`` on and
            stamp ``local_model_id`` so call sites that build their
            own LLMClient from settings (notably the chat panel's
            local path) pick the right model.
          • Cloud kind flips local off and stamps the cloud
            provider + model so callers that respect the shared
            settings dict route correctly.
          • Empty kind / fallback returns the shared defaults
            unchanged so the caller behaves as if no per-task
            preference were set.

        Always sets a private ``__task_model_source`` hint
        ("task" / "general" / "fallback") so callers can log which
        override actually fired.
        """
        s = self.shared_llm_settings()
        res = self.resolve_task_model(task)
        s["__task_model_source"] = res.get("source", "fallback")
        spec = res.get("spec") or {"kind": ""}
        kind = spec.get("kind", "")
        trained = res.get("trained_model")

        if kind == "trained" and trained and trained.get("path"):
            s["local_model_id"] = trained["path"]
            s["enable_local_models"] = True
            s["prefer_local_model"] = True
            s["__trained_model_name"] = trained.get("name", "")
        elif kind in ("hf", "mlx", "local"):
            s["local_model_id"] = spec.get("model_id", "")
            s["enable_local_models"] = True
            s["prefer_local_model"] = True
            # Tell downstream MLX-vs-HF detection what to use when
            # the kind is explicit. ``local`` defers to substring
            # heuristics (default behaviour), so don't stamp here.
            if kind == "mlx":
                s["__force_mlx"] = True
            elif kind == "hf":
                s["__force_mlx"] = False
        elif kind == "cloud":
            s["enable_local_models"] = False
            s["prefer_local_model"] = False
            s["default_llm"] = spec.get("provider", "")
            if spec.get("model"):
                s["__cloud_model_override"] = spec.get("model")
        return s


# ── Singleton ────────────────────────────────────────────────

_instance: Optional[CreativeOSConfig] = None


def get_creativeos_config() -> CreativeOSConfig:
    global _instance
    if _instance is None:
        _instance = CreativeOSConfig()
    return _instance


# ── Tool config helpers ──────────────────────────────────────

def apply_shared_llm_to_tool_settings(tool_settings: Dict[str, Any],
                                      shared: Optional[Dict[str, Any]] = None,
                                      override: bool = False) -> Dict[str, Any]:
    """Merge shared LLM defaults into a tool's settings dict.

    By default the tool's existing values WIN (the tool can deviate).
    Pass ``override=True`` to push the shared values down even if the
    tool already had its own — useful when the user explicitly clicks
    "apply OS settings to this tool" in the future.
    """
    if shared is None:
        shared = get_creativeos_config().shared_llm_settings()
    out = dict(tool_settings or {})
    for k, v in shared.items():
        if override or k not in out or out[k] in ("", None):
            out[k] = v
    return out

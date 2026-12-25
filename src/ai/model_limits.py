"""Each model's limits and what it is for (Settings ▸ Models, 2 Dec).

The writer asked for the Local Models page to work as Cline's model setup
does: a short list of the models that matter, each with what it is and
what it is good for; models added from an OpenAI-compatible server or from
Hugging Face; and, for every model, its context window, the most it is
sent (input) and the longest reply it is asked for (output), which the app
then keeps to.

* **About a model** (:data:`ABOUT`, :func:`about`): what it is, what it is
  good for in this app, and the most context it can take.
* **The short list** (:func:`shortlist`): the models on this computer, the
  Gemma 4 family, Cydonia and Skyfall, the writer's own and any a setting
  uses. Nothing leaves the catalog: "Show every model" lists the rest.
* **Limits** (:func:`limits`): the writer's figures, kept in the app's
  settings file (``~/.creativeos/config.json``) under ``model_limits`` by
  model (an on-device model by its id, a server's by
  ``server:<address>|<model>``); written only when the writer saves a
  figure. With none saved, a model on this computer gets a starting
  figure (:func:`starting`): the context **fitted to this computer**
  (:func:`fits`: the memory left after the model's weights and room for
  the system and the app, divided by what each token of context holds,
  from the model's own shape), never more than its window; and replies
  up to 8,192 tokens (more than any feature asks for). A server's or an
  online model's figures are what the app knew before until the writer
  sets them: a server may be on the writer's own network or anywhere, so
  its memory is not this computer's and nothing is fitted (the 2 Dec
  answer to L.9 (b)).
* **Warnings** (:func:`memory_warning`, :func:`disk_warning`): when a model
  and its context may not fit in this computer's memory, or a download in
  the disk's free room. The writer can still set any figure.
* **Kept to** in ``context_budget``: the context in :func:`context_budget.
  context_of`, the input in :func:`context_budget.room`, the output in
  :func:`context_budget.guard` (every request goes through it).

No Qt here.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence

SETTING = "model_limits"

ON_DEVICE_CONTEXT = 32_768        #: a model on this computer's starting context
DEFAULT_OUTPUT = 8_192            #: the starting longest reply (no feature asks for more)
ADDED_CONTEXT = 32_768            #: a server model's starting figure in the Add box
FIELDS = ("context", "input", "output")
WORDS = ("description", "uses", "name")       # name: what the lists call it (N.18)

#: The families always on the short list (the writer's choice, 2 Dec).
FEATURED = ("gemma-4", "cydonia", "skyfall")


@dataclass(frozen=True)
class About:
    what: str
    uses: str
    window: int = 0               # the most context the model can take, tokens


_G4_SMALL = 131_072
_G4_LARGE = 262_144

#: What each model is and what it is good for here, by id (MLX and PyTorch).
ABOUT: Dict[str, About] = {
    # Gemma 4
    "mlx-community/gemma-4-E2B-it-4bit": About(
        "Google's smallest Gemma 4: quick and light, about 1.4 GB.",
        "Rephrasing, word suggestions and proofreading on a small machine; quick drafts.",
        _G4_SMALL),
    "unsloth/gemma-4-E4B-it-UD-MLX-4bit": About(
        "Google's Gemma 4 E4B: fast, sees pictures as well as words.",
        "Everyday chat, rephrasing, the thesaurus and short critiques.",
        _G4_SMALL),
    "mlx-community/gemma-4-26b-a4b-it-4bit": About(
        "Gemma 4 26B mixture of experts: only 4B work on each word, so it is quick for "
        "its size.",
        "Critique, plot and world questions, character interviews: good quality at speed.",
        _G4_LARGE),
    "mlx-community/gemma-4-26b-a4b-it-8bit": About(
        "The same 26B Gemma 4 at 8-bit: closer to full quality, twice the memory.",
        "As the 4-bit, a little more careful; for a machine with 48 GB or more.",
        _G4_LARGE),
    "mlx-community/gemma-4-31b-it-4bit": About(
        "Google's largest Gemma 4: the best quality on this computer, slower.",
        "Deep critique, continuity, long reads, nuanced dialogue and worldbuilding.",
        _G4_LARGE),
    "mlx-community/gemma-4-31b-it-8bit": About(
        "The 31B Gemma 4 at 8-bit: closer to full quality, twice the memory.",
        "As the 4-bit, for a machine with 64 GB or more.",
        _G4_LARGE),
    "google/gemma-4-E2B-it": About(
        "Google's smallest Gemma 4 (full precision).",
        "Rephrasing, word suggestions and quick drafts.", _G4_SMALL),
    "google/gemma-4-E4B-it": About(
        "Google's Gemma 4 E4B (full precision): fast, sees pictures as well as words.",
        "Everyday chat, rephrasing and short critiques.", _G4_SMALL),
    "google/gemma-4-26b-a4b-it": About(
        "Gemma 4 26B mixture of experts (full precision).",
        "Critique, plot and world questions at speed.", _G4_LARGE),
    "google/gemma-4-31b-it": About(
        "Google's largest Gemma 4 (full precision).",
        "Deep critique, continuity and long reads.", _G4_LARGE),
    # Creative tunes
    "mlx-community/Cydonia-24B-v3.1-4bit": About(
        "TheDrummer's creative-writing tune of Mistral Small 24B: a strong fiction voice.",
        "Drafting prose, character voice and dialogue, long-form fiction.",
        131_072),
    "darthcrawl/skyfall-31b-v4.2-mlx-4bit": About(
        "TheDrummer's creative tune of Magistral Small: it thinks before it answers, so it "
        "is slower; about 18 GB.",
        "Character voice and interviews, the tests in Feedback, careful long-form fiction.",
        131_072),
    # Others the writer has on this computer
    "mlx-community/Qwen3-30B-A3B-4bit": About(
        "Qwen 3 30B mixture of experts: quick for its size.",
        "Planning, outlines and questions about the story.", 40_960),
    "mlx-community/Qwen3.6-35B-A3B-4bit": About(
        "Qwen 3.6 35B mixture of experts: quick, careful with instructions.",
        "Planning, checks and long structured answers.", 262_144),
    "mlx-community/gemma-3-12b-it-4bit": About(
        "Google's Gemma 3 12B.", "Creative writing and dialogue on a mid-sized machine.",
        131_072),
    "mlx-community/gemma-3-27b-it-4bit": About(
        "Google's Gemma 3 27B.", "Careful creative writing and critique.", 131_072),
}


def featured(model_id: str) -> bool:
    low = (model_id or "").lower()
    return any(f in low for f in FEATURED)


def shortlist(models: Sequence[Any], downloaded: Iterable[str] = (),
              in_use: Iterable[str] = (), own: Iterable[str] = ()) -> List[Any]:
    """The models listed by default, in the catalog's order: those on this
    computer, the featured families, the writer's own and any in use."""
    keep = set(downloaded) | set(in_use) | set(own)
    return [m for m in models if m.model_id in keep or featured(m.model_id)]


def in_use_ids() -> set:
    """Model ids a setting names: every task's (Every task too) and the
    active local model. Read only."""
    ids: set = set()
    try:
        from src.config.creativeos_config import get_creativeos_config, parse_task_model_spec
        cfg = get_creativeos_config()
        for k, v in dict(cfg.settings).items():
            if k == "model_for_meaning":         # X.7b: an embedding model, never a writing one
                continue
            if k.startswith("model_for_") and isinstance(v, str) and v:
                mid = parse_task_model_spec(v).get("model_id")
                if mid:
                    ids.add(mid)
        if cfg.get("local_model_id"):
            ids.add(cfg.get("local_model_id"))
    except Exception:
        pass
    return ids


def about(model_id: str, fallback: Any = None) -> About:
    """What a model is and is for; a model not in :data:`ABOUT` is described
    from its catalog entry (``fallback``) or the writer's own words."""
    mine = saved(model_id)
    known = ABOUT.get(model_id)
    what = mine.get("description") or (known.what if known else "") or \
        (getattr(fallback, "description", "") or "")
    uses = mine.get("uses") or (known.uses if known else "") or \
        (getattr(fallback, "best_for", "") or "")
    return About(what, uses, window_of(model_id))


def window_of(model_id: str) -> int:
    """The most context a model can take: the table's figure, else its own
    ``config.json`` (read from disk, never loading it), else 0."""
    known = ABOUT.get(model_id)
    if known and known.window:
        return known.window
    if not model_id or is_server_key(model_id):
        return 0
    if model_id in _windows:
        return _windows[model_id]
    try:
        from src.ai.context_budget import declared
        from src.ai.mlx_utils import _local_config
        n = declared(_local_config(model_id))
    except Exception:
        n = 0
    if n:                                     # read once (each request asks)
        _windows[model_id] = n
    return n


_windows: Dict[str, int] = {}


# ── The keys ─────────────────────────────────────────────────────────

def server_key(url: str, model: str) -> str:
    try:
        from src.ai import model_server
        url = model_server.normalize_url(url)
    except Exception:
        url = (url or "").strip().rstrip("/")
    return f"server:{url}|{(model or '').strip()}"


def is_server_key(key: str) -> bool:
    return (key or "").startswith("server:")


def online_key(provider: str, model: str) -> str:
    """The key an online model's words are kept under (N.18): the name the
    writer gave it, what it is, what it is good for."""
    return f"online:{(provider or '').strip()}|{(model or '').strip()}"


def name_of(key: str) -> str:
    """The name the writer gave a model, or ""."""
    return str(saved(key).get("name") or "").strip()


def key_of(llm: Any) -> str:
    """The key a built model's limits are kept under, or ""."""
    if llm is None:
        return ""
    provider = getattr(getattr(llm, "provider", None), "value", getattr(llm, "provider", ""))
    provider = provider.lower() if isinstance(provider, str) else ""
    if provider == "server":
        return server_key(getattr(llm, "server_url", "") or "", getattr(llm, "model", "") or "")
    if provider in ("mlx_local", "huggingface_local"):
        return getattr(getattr(llm, "hf_config", None), "model_id", "") or \
            getattr(llm, "model", "") or ""
    return ""


def key_of_spec(spec: Dict[str, Any]) -> str:
    kind = (spec or {}).get("kind", "")
    if kind == "server":
        return server_key(spec.get("url") or "", spec.get("model") or "")
    if kind in ("hf", "mlx", "local"):
        return spec.get("model_id") or ""
    return ""


# ── The figures ──────────────────────────────────────────────────────

def _config():
    from src.config.creativeos_config import get_creativeos_config
    return get_creativeos_config()


def _all() -> Dict[str, Any]:
    try:
        got = _config().get(SETTING, {})
        return got if isinstance(got, dict) else {}
    except Exception:
        return {}


def _int(v: Any) -> int:
    try:
        return max(0, int(v or 0))
    except (TypeError, ValueError):
        return 0


def saved(key: str) -> Dict[str, Any]:
    """What the writer saved for this model (a copy; {} when nothing)."""
    got = _all().get(key or "")
    return copy.deepcopy(got) if isinstance(got, dict) else {}


def starting(key: str, size_gb: float = 0.0) -> Dict[str, int]:
    """The starting figures for a model the writer has not set: a model on
    this computer gets the context that fits this computer (:func:`fits`),
    never more than its window, and replies up to :data:`DEFAULT_OUTPUT`;
    a server's model nothing (as before)."""
    if not key or is_server_key(key):
        return {"context": 0, "input": 0, "output": 0}
    window = window_of(key)
    fitted = fits(key, size_gb)
    if fitted is None:                        # the weights' size is not known
        context = min(window, ON_DEVICE_CONTEXT) if window else ON_DEVICE_CONTEXT
    else:
        context = min(window or WINDOW_UNKNOWN, max(LEAST_CONTEXT, fitted))
    return {"context": context, "input": 0, "output": DEFAULT_OUTPUT}


# ── Fitting this computer ────────────────────────────────────────────

GB = 1024 ** 3
LEAST_CONTEXT = 4_096        #: never started below this, even when it may not fit
WINDOW_UNKNOWN = 32_768      #: the most started when a model's window is not known
KV_BYTES = 2                 #: a cached key or value number (16-bit, as MLX keeps them)
#: When a model's shape is not known (not downloaded): bytes each token of
#: context holds, per GB of weights. From the models here: Cydonia 13 GB,
#: 160 KB a token; Gemma 4 31B 17 GB, 160 KB; Qwen 3 30B 15 GB, 96 KB.
GUESS_PER_GB = 12 * 1024


def ram_bytes() -> int:
    """This computer's memory, in bytes (0 when not known)."""
    global _ram
    if _ram is None:
        try:
            import os
            _ram = int(os.sysconf("SC_PAGE_SIZE")) * int(os.sysconf("SC_PHYS_PAGES"))
        except Exception:
            _ram = 0
    return _ram


_ram: Optional[int] = None


def headroom(ram: int) -> int:
    """Memory kept for the system and the app itself: a fifth, at least 6 GB."""
    return max(6 * GB, ram // 5)


def weights_bytes(model_id: str, size_gb: float = 0.0) -> int:
    """The model's weights: its files on disk when downloaded (or its own
    folder), else the catalog's size; 0 when neither is known."""
    try:
        from pathlib import Path
        path = Path(model_id).expanduser()
        if path.is_dir():
            return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
        from src.data import model_sources
        if model_sources.on_disk(model_id) == "yes":
            # The newest snapshot's weights (the cache may hold older ones too).
            snaps = [s for s in (model_sources.cache_dir(model_id) / "snapshots").iterdir()
                     if s.is_dir()]
            newest = max(snaps, key=lambda s: s.stat().st_mtime)
            n = sum(f.stat().st_size for f in newest.rglob("*")
                    if f.suffix in (".safetensors", ".bin", ".npz", ".gguf"))
            if n:
                return n
    except Exception:
        pass
    return int(float(size_gb or 0) * GB)


def kv_shape(model_id: str) -> Optional[Dict[str, int]]:
    """What each token of context holds, from the model's ``config.json``:
    ``per_token`` bytes for the layers that keep every token, and
    ``windowed`` bytes a token for the layers that keep only the last
    ``window`` tokens (Gemma's sliding layers). Layers that keep a fixed
    state (Qwen 3.6's linear layers) hold next to nothing. None when the
    config is not on this computer."""
    try:
        from src.ai.mlx_utils import _local_config
        c = _local_config(model_id)
    except Exception:
        c = None
    if not isinstance(c, dict):
        return None
    t = c.get("text_config") if isinstance(c.get("text_config"), dict) else c
    layers = _int(t.get("num_hidden_layers"))
    heads = _int(t.get("num_attention_heads"))
    kv = _int(t.get("num_key_value_heads")) or heads
    dim = _int(t.get("head_dim")) or (_int(t.get("hidden_size")) // heads if heads else 0)
    if not (layers and kv and dim):
        return None
    types = t.get("layer_types") if isinstance(t.get("layer_types"), list) else []
    full = sum(1 for x in types if x == "full_attention") if types else layers
    sliding = sum(1 for x in types if x == "sliding_attention") if types else 0
    g_kv = _int(t.get("num_global_key_value_heads")) or kv
    g_dim = _int(t.get("global_head_dim")) or dim
    return {"per_token": full * g_kv * g_dim * 2 * KV_BYTES,
            "windowed": sliding * kv * dim * 2 * KV_BYTES,
            "window": _int(t.get("sliding_window"))}


def kv_bytes(model_id: str, context: int, size_gb: float = 0.0) -> int:
    """Memory the model's cache holds at ``context`` tokens."""
    shape = kv_shape(model_id)
    if shape is None:
        return int(weights_bytes(model_id, size_gb) / GB * GUESS_PER_GB * context)
    held = min(context, shape["window"]) if shape["window"] else context
    return shape["per_token"] * context + shape["windowed"] * held


def fits(model_id: str, size_gb: float = 0.0) -> Optional[int]:
    """The longest context this computer holds beside the model (rounded
    down to 1,024; 0 when the weights alone leave no room); None when the
    weights' size or the memory is not known."""
    cache_key = (model_id, float(size_gb or 0))
    if cache_key in _fitted:
        return _fitted[cache_key]
    ram = ram_bytes()
    weights = weights_bytes(model_id, size_gb)
    if not ram or not weights:
        return None
    left = ram - headroom(ram) - weights
    if left <= 0:
        got = 0
    else:
        shape = kv_shape(model_id)
        if shape is None:
            per = weights / GB * GUESS_PER_GB
            fixed = 0
        else:
            per = shape["per_token"]
            fixed = shape["windowed"] * shape["window"] if shape["window"] else 0
            if not shape["window"]:
                per += shape["windowed"]
        got = int((left - fixed) // per) if per > 0 else WINDOW_UNKNOWN * 32
        got = max(0, got // 1024 * 1024)
    _fitted[cache_key] = got
    return got


_fitted: Dict[Any, int] = {}


def memory_need(model_id: str, context: int, size_gb: float = 0.0) -> Dict[str, int]:
    """Bytes: the weights, the cache at ``context``, the room kept, all of
    them, and this computer's memory."""
    ram = ram_bytes()
    weights = weights_bytes(model_id, size_gb)
    cache = kv_bytes(model_id, context, size_gb)
    keep = headroom(ram) if ram else 0
    return {"weights": weights, "cache": cache, "headroom": keep,
            "need": weights + cache + keep, "ram": ram}


def _gb(n: int) -> str:
    return f"{n / GB:.1f} GB" if n < 10 * GB else f"{n / GB:.0f} GB"


def memory_warning(model_id: str, context: int, size_gb: float = 0.0) -> str:
    """A sentence when the model and its context may not fit in this
    computer's memory; "" when they fit or nothing is known (a server's
    model is never on this computer, so never warned about)."""
    if not model_id or is_server_key(model_id):
        return ""
    got = memory_need(model_id, context, size_gb)
    if not got["ram"] or not got["weights"]:
        return ""
    if got["weights"] + got["headroom"] > got["ram"]:
        return (f"⚠ This model may not fit in this computer's memory: its weights are about "
                f"{_gb(got['weights'])} of {_gb(got['ram'])}, and the system and the app need "
                f"about {_gb(got['headroom'])}. It may be very slow or fail to load.")
    if got["need"] > got["ram"]:
        room = fits(model_id, size_gb) or 0
        return (f"⚠ There may be too little memory for this context: about "
                f"{_gb(got['need'])} needed of {_gb(got['ram'])} (the model "
                f"{_gb(got['weights'])}, {context:,} tokens of context {_gb(got['cache'])}, the "
                f"system and the app {_gb(got['headroom'])}). About {room:,} tokens fit.")
    return ""


def disk_warning(model_id: str, size_gb: float, free: Optional[int] = None) -> str:
    """A sentence when a download may not fit in the disk's free room."""
    need = int(float(size_gb or 0) * GB)
    if not need:
        return ""
    try:
        from src.data import model_sources
        have_now = model_sources.bytes_on_disk(model_id)
        free = model_sources.free_bytes() if free is None else free
    except Exception:
        return ""
    need -= have_now
    if free and need > free:
        return (f"⚠ There may be too little room on the disk: the download needs about "
                f"{_gb(need)} and {_gb(free)} is free.")
    return ""


def limits(key: str, size_gb: float = 0.0) -> Dict[str, Any]:
    """The figures used: the writer's over the starting ones. ``"set"`` says
    whether the writer saved any; 0 means none (input: the context less the
    reply)."""
    out: Dict[str, Any] = dict(starting(key, size_gb))
    mine = saved(key)
    for f in FIELDS:
        if _int(mine.get(f)):
            out[f] = _int(mine.get(f))
    out["set"] = any(_int(mine.get(f)) for f in FIELDS)
    return out


def save(key: str, context: int = 0, input: int = 0, output: int = 0,   # noqa: A002
         description: Optional[str] = None, uses: Optional[str] = None,
         name: Optional[str] = None) -> bool:
    """Keep the writer's figures (and words) for a model. Only
    ``model_limits`` changes in the settings file."""
    if not key:
        return False
    try:
        cfg = _config()
        every = copy.deepcopy(_all())
        entry = dict(every.get(key) or {}) if isinstance(every.get(key), dict) else {}
        for f, v in (("context", context), ("input", input), ("output", output)):
            if _int(v):
                entry[f] = _int(v)
            else:
                entry.pop(f, None)
        for f, v in (("description", description), ("uses", uses), ("name", name)):
            if v is not None:
                if v.strip():
                    entry[f] = v.strip()
                else:
                    entry.pop(f, None)
        if entry:
            every[key] = entry
        else:
            every.pop(key, None)
        if every == _all():
            return True
        cfg.set(SETTING, every)
        return True
    except Exception as e:
        print(f"[model limits] not saved: {type(e).__name__}")
        return False


def set_tier(key: str, tier: str) -> bool:
    """Keep the writer's tier for a model (A.4): small, mid, large or
    frontier; "" (Automatic) takes the choice away. Written only when the
    writer sets one; the rest of the model's entry is kept."""
    if not key:
        return False
    tier = (tier or "").strip().lower()
    try:
        from src.ai.model_tier import CHOOSABLE
        if tier and tier not in CHOOSABLE:
            return False
        cfg = _config()
        every = copy.deepcopy(_all())
        entry = dict(every.get(key) or {}) if isinstance(every.get(key), dict) else {}
        if (entry.get("tier") or "") == tier:
            return True
        if tier:
            entry["tier"] = tier
        else:
            entry.pop("tier", None)
        if entry:
            every[key] = entry
        else:
            every.pop(key, None)
        cfg.set(SETTING, every)
        return True
    except Exception as e:
        print(f"[model limits] tier not saved: {type(e).__name__}")
        return False


def set_fields(key: str, **fields: Any) -> bool:
    """Keep other fields of a model's setup beside its limits (T.5: the
    settings while it writes, ``sampling``, ``sampling_on``,
    ``sampling_back``). ``None`` takes a field away. Written only when
    something changes; the rest of the entry is kept."""
    if not key:
        return False
    try:
        cfg = _config()
        every = copy.deepcopy(_all())
        entry = dict(every.get(key) or {}) if isinstance(every.get(key), dict) else {}
        before = dict(entry)
        for f, v in fields.items():
            if v is None:
                entry.pop(f, None)
            else:
                entry[f] = copy.deepcopy(v)
        if entry == before:
            return True
        if entry:
            every[key] = entry
        else:
            every.pop(key, None)
        cfg.set(SETTING, every)
        return True
    except Exception as e:
        print(f"[model limits] not saved: {type(e).__name__}")
        return False


def forget(key: str) -> bool:
    every = copy.deepcopy(_all())
    if key not in every:
        return True
    every.pop(key)
    try:
        _config().set(SETTING, every)
        return True
    except Exception:
        return False


def same_as_starting(key: str, context: int, input: int, output: int,  # noqa: A002
                     size_gb: float = 0.0) -> bool:
    s = starting(key, size_gb)
    return (_int(context), _int(input), _int(output)) == (s["context"], s["input"], s["output"])


# ── What the guard asks ──────────────────────────────────────────────

def for_llm(llm: Any) -> Dict[str, Any]:
    """The limits of a built model ({} for an online model or none)."""
    if llm is None or getattr(llm, "context_tokens", 0):
        return {}                                     # a test's fake, a caller's own
    key = key_of(llm)
    return limits(key) if key else {}


def output_cap(llm: Any) -> int:
    try:
        return _int(for_llm(llm).get("output"))
    except Exception:
        return 0


def input_cap(llm: Any) -> int:
    try:
        return _int(for_llm(llm).get("input"))
    except Exception:
        return 0


def words(n: int) -> str:
    """"32,768 tokens" or "32K" style, for the page."""
    n = _int(n)
    if not n:
        return "not known"
    return f"{n // 1024}K" if n % 1024 == 0 and n >= 4096 else f"{n:,}"

"""What size of prompt a model gets, from the model, not the place (L.3).

Rule L1: **one feature, one card, three prompt sizes.** A prompt size may
add lines to an answer (a larger model reads more and may fill more); it
may never add a card, a button or a screen, and every parser reads the
answers of all three sizes. A line a small model can't fill is left out.

Rule L2: **the size comes from the model.** :func:`size` answers
``"compact"``, ``"standard"`` or ``"large"``, from, in order:

1. the writer's choice for that model on its server (the A server… box ▸
   Prompt size, kept in ``task_server_profiles`` by L.2);
2. the client's ``compact_prompts`` attribute (as before);
3. the context size the server reported to Test: under
   :data:`COMPACT_CONTEXT` tokens, compact;
4. the parameters in the model's name ("26B", "-24B-", "120b", "e4b"):
   under :data:`COMPACT_BELOW` billion, compact; :data:`LARGE_FROM` billion
   and over, large; otherwise standard;
5. where it runs, as before: on this computer compact, anything else
   standard.

Steps 3 and 4 are read only for a model on a server the writer has set up
(Test pressed, or its models set up in the A server… box, so the server
has a stored profile). Every other model, and a server never set up, is
sized exactly as before (rule 11: with no model setup changed, every prompt
is byte for byte what it was). An online model's name is not read (asked in
checklist section 3).

**Large prompts (8.3, measured on the writer's box).** Large behaves as
standard everywhere except where a feature asks :func:`is_large` and gives
the model more to read, always through ``context_budget`` (L.7), so a large
prompt shrinks by itself on a model with less room: the story read, the
chapter digest and tension by scene read the whole chapter (up to
:data:`WHOLE_CHAPTER` words) in place of 3,500. ``is_local_llm`` (and every
caller's "compact") is still true only for compact. The figures are in
``docs/publishing/server_prompts.md``.

:func:`on_device` is the other question the old ``is_local_llm`` answered:
does this model hold weights on this computer (the on-device lock)? A
server is never on the device, whatever its size.

No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional, Tuple

COMPACT, STANDARD, LARGE = "compact", "standard", "large"
SIZES = (COMPACT, STANDARD, LARGE)

#: Under this many billion parameters a model gets compact prompts. A guess
#: from the models the app has met (Gemma 4 26B and Cydonia 24B follow the
#: compact prompts best); 8.3 may move it from what it measures.
COMPACT_BELOW = 40.0
#: From this many billion parameters, on the writer's own server, a model
#: gets the large prompts (once 8.3 writes them). 8.3 may move it.
LARGE_FROM = 100.0
#: A context under this many tokens gets compact prompts whatever the name:
#: the full prompts (a 24,000-character outline, 1,200-word pieces) and a
#: reply do not fit in less.
COMPACT_CONTEXT = 16000

ON_DEVICE_PROVIDERS = {"mlx_local", "huggingface_local"}
SERVER_PROVIDER = "server"

# "26b", "-24B-", "120b", "e4b" (Gemma's effective size), "0.5b"; not the
# "a3b" of a mixture's active parameters, nor "4bit", nor a version number.
_PARAMS = re.compile(r"(?<![a-z0-9.])([ea]?)(\d+(?:\.\d+)?)b(?![a-z])")
_MIXTURE = re.compile(r"(?<![a-z0-9.])(\d+)x(\d+(?:\.\d+)?)b(?![a-z])")


# ── Reading a model ──────────────────────────────────────────────────

def _provider(llm: Any) -> str:
    provider = getattr(llm, "provider", None)
    value = getattr(provider, "value", provider)
    return value.lower() if isinstance(value, str) else ""


def on_device(llm: Any) -> bool:
    """True when the model holds weights on this computer (MLX, local
    Hugging Face): the one question the on-device lock needs. A server is
    never on the device. A stand-in client with no provider at all (a test's
    fake) follows its ``compact_prompts``, as it did before."""
    if llm is None:
        return False
    if getattr(llm, "provider", None) is None:
        forced = getattr(llm, "compact_prompts", None)
        return forced if isinstance(forced, bool) else False
    return _provider(llm) in ON_DEVICE_PROVIDERS


def params_in(name: str) -> Optional[Tuple[float, str]]:
    """(billions of parameters, the words that said so) from a model's
    name, or None. "gemma-4-e4b" → (4, "e4b"); "Qwen3-30B-A3B" → (30,
    "30b"); "Mixtral-8x7B" → (56, "8x7b"); "critic" → None."""
    low = (name or "").lower()
    best: Optional[Tuple[float, str]] = None
    for m in _MIXTURE.finditer(low):
        n = float(m.group(1)) * float(m.group(2))
        if best is None or n > best[0]:
            best = (n, m.group(0))
    for m in _PARAMS.finditer(low):
        if m.group(1) == "a":                         # active parameters, not the size
            continue
        n = float(m.group(2))
        if n <= 0:
            continue
        if best is None or n > best[0]:
            best = (n, m.group(0))
    return best


def automatic(name: str, context: Any = None) -> Tuple[str, str]:
    """(size, the words that say why) for a model on a server set to
    Automatic: steps 3 and 4, then standard."""
    try:
        ctx = int(context) if context else 0
    except (TypeError, ValueError):
        ctx = 0
    if 0 < ctx < COMPACT_CONTEXT:
        return COMPACT, f"from a context of {ctx:,}"
    found = params_in(name)
    if found is not None:
        n, said = found
        if n < COMPACT_BELOW:
            return COMPACT, f"from {said}"
        if n >= LARGE_FROM:
            return LARGE, f"from {said}"
        return STANDARD, f"from {said}"
    return STANDARD, "the name gives no size"


def _server_setup(url: str, name: str) -> Tuple[bool, str, Any]:
    """(the server has a stored profile, the writer's choice, its context)."""
    try:
        from src.ai import server_profiles
        if not url or not server_profiles.has(url):
            return False, "auto", None
        choice = server_profiles.model(url, name or "").get("prompt_size") or "auto"
        return True, choice, server_profiles.get(url).get("context")
    except Exception:
        return False, "auto", None


def server_size(url: str, name: str) -> Optional[str]:
    """The size for model ``name`` on the server at ``url`` when the writer
    has set that server up (steps 1, 3 and 4), else None (as before)."""
    stored, choice, context = _server_setup(url, name)
    if not stored:
        return None
    if choice in SIZES:
        return choice
    return automatic(name, context)[0]


def size(llm: Any) -> str:
    """``"compact"``, ``"standard"`` or ``"large"`` for this model (the
    order is in the module's notes). Never raises."""
    if llm is None:
        return STANDARD
    try:
        is_server = _provider(llm) == SERVER_PROVIDER
        url = getattr(llm, "server_url", "") if is_server else ""
        name = getattr(llm, "model", "") or ""
        stored, choice, context = _server_setup(url, name) if url else (False, "auto", None)
        if stored and choice in SIZES:                       # 1. the writer's choice
            return choice
        forced = getattr(llm, "compact_prompts", None)       # 2. as before
        if isinstance(forced, bool):
            return COMPACT if forced else STANDARD
        if stored:                                           # 3 and 4, a server set up
            return automatic(name, context)[0]
        return COMPACT if _provider(llm) in ON_DEVICE_PROVIDERS else STANDARD   # 5.
    except Exception:
        return STANDARD


def is_compact(llm: Any) -> bool:
    """The question every feature asks (``is_local_llm`` answers it)."""
    return size(llm) == COMPACT


#: 8.3: words of a chapter a large model is given to read in one request
#: (the story read, the digest, tension by scene), in place of 3,500. Lifted
#: only through ``context_budget`` (L.7): fewer when the model's known
#: context has less room. A 12,000-word chapter is about 16,000 tokens.
WHOLE_CHAPTER = 12000


def is_large(llm: Any) -> bool:
    """8.3: True when this model gets the large prompts. Never raises."""
    return size(llm) == LARGE


def chapter_words(llm: Any, compact: bool, compact_words: int, standard_words: int) -> int:
    """8.3: the starting cut for a chapter read: the feature's compact or
    standard figure as before, :data:`WHOLE_CHAPTER` for a large model."""
    if compact:
        return compact_words
    return WHOLE_CHAPTER if is_large(llm) else standard_words


# ── Without building the model (the book check's estimate) ───────────

def size_of_spec(spec: Any) -> Tuple[Optional[str], str]:
    """(size, where) for a task's model setting without building it: where
    is "device", "server" or "online"; (None, "") for no model."""
    try:
        if isinstance(spec, str):
            from src.config.creativeos_config import parse_task_model_spec
            spec = parse_task_model_spec(spec)
        kind = (spec or {}).get("kind", "")
    except Exception:
        return None, ""
    if kind in ("trained", "hf", "mlx", "local"):
        return COMPACT, "device"
    if kind == "cloud":
        return STANDARD, "online"
    if kind == "server":
        got = server_size(spec.get("url") or "", spec.get("model") or "")
        return got or STANDARD, "server"
    return None, ""


def _default_size() -> Tuple[Optional[str], str]:
    """The default model's size, as ``task_llm.build_default_llm`` picks it."""
    try:
        from src.config.ai_config import get_ai_config
        cfg = get_ai_config()
        if cfg.is_ai_disabled():
            return None, ""
        s = cfg.get_settings()
    except Exception:
        return None, ""
    if s.get("prefer_local_model") and s.get("enable_local_models") and s.get("local_model_id"):
        return COMPACT, "device"
    return STANDARD, "online"


def book_spec(spec_override: str = "") -> Any:
    """The setting a whole-book run's model comes from (Book check & long
    reads, the Critique tab's own picker, the Critique's model, then the
    Plot model), or None for the default model. Read, never built (L.6
    reads it too)."""
    try:
        from src.config.creativeos_config import get_creativeos_config
        cfg = get_creativeos_config()
        for spec in ((cfg.get("model_for_book", "") or "").strip(), (spec_override or "").strip(),
                     (cfg.get("model_for_critique", "") or "").strip()):
            if spec and size_of_spec(spec)[0]:
                return spec
        if (cfg.get("model_for_plot", "") or "").strip():
            spec = (cfg.resolve_task_model("plot") or {}).get("spec") or {}
            if size_of_spec(spec)[0]:
                return spec
    except Exception:
        pass
    return None


def book_size(spec_override: str = "") -> Tuple[Optional[str], str]:
    """(size, where) of the model the book check will use (Book check &
    long reads, else the Critique's chain, else the default model), read
    from the settings without building it."""
    spec = book_spec(spec_override)
    return size_of_spec(spec) if spec else _default_size()

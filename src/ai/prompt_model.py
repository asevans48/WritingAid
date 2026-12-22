""""Enhance prompt" with Local SLM: a model on this computer (piece PC.11c).

Settings ▸ Image Generation ▸ Prompt Enhancement can ask a model to enrich
a picture's prompt before it is drawn. Its first Provider, **Local SLM**
(stored as ``"local"``), was built as Hugging Face's online service
(``LLMProvider.HUGGINGFACE``), so a prompt with a character's or a place's
words in it could go online. Here it means a model on this computer, as
every other "local" in the app does:

* **Which model** (:func:`choose`): the box's own **Local Model** when it is
  on this computer (a folder, or a finished download in the Hugging Face
  cache, ``model_sources.on_disk``), else AI Settings' local model when
  local models are on and it is on this computer; else none.
* **Never downloaded by this.** A model not on disk is not fetched: the
  prompt is drawn as written and the status line says so once.
* **Sized to the machine** (:func:`room_words`): none is loaded on a machine
  with under 8 GB of memory, or while under 2 GB is free, since a picture
  model is loaded straight after.
* **Built the way the app builds a local model** (``task_llm._build_local_llm``:
  MLX on a Mac that can, else transformers on this computer), only when a
  prompt is enhanced, on the thread that enhances it.
* **Let go after each enhance** (:func:`let_go`): the client is unloaded, and
  the shared copy too when this enhance was what loaded it, so the prompt
  model and the picture model are never in memory together.

Nothing is stored; no setting is added or rewritten. No Qt.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

TOOLTIP = ("A model on this computer: the Local Model below if it is downloaded, else "
           "the local model in AI Settings. Nothing is sent online.")

LEAST_MEMORY_GB = 8.0         # under this machine's memory, no prompt model is loaded
LEAST_FREE_GB = 2.0           # nor while under this much is free
LOCAL_PROVIDERS = ("mlx_local", "huggingface_local")
WHERE_TO_GET = "Settings ▸ Local Models"


def _settings(settings: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if settings is not None:
        return settings
    try:
        from src.config.genai_config import get_genai_config
        return get_genai_config().get_settings()
    except Exception:
        return {}


def candidates(settings: Optional[Dict[str, Any]] = None) -> List[str]:
    """The model ids to try, in order: the box's Local Model, then AI
    Settings' local model (when local models are on). Empty ids left out."""
    out: List[str] = []
    own = str(_settings(settings).get("prompt_llm_model_id", "") or "").strip()
    if own:
        out.append(own)
    try:
        from src.ai import own_machines
        general = (own_machines._local_settings()[0] or "").strip()     # noqa: SLF001
    except Exception:
        general = ""
    if general and general not in out:
        out.append(general)
    return out


def on_this_computer(model_id: str) -> bool:
    """Whether all of ``model_id`` is on this computer, asked without going
    online: a folder, or a finished snapshot in the Hugging Face cache
    (``"part"`` is not enough: loading it would fetch the rest)."""
    if not model_id:
        return False
    try:
        if Path(model_id).expanduser().is_dir():
            return True
    except (OSError, ValueError):
        pass
    try:
        from src.data import model_sources
        return model_sources.on_disk(model_id) == "yes"
    except Exception:
        return False


def choose(settings: Optional[Dict[str, Any]] = None) -> Tuple[str, str]:
    """(model id, "") for the first candidate on this computer; else ("",
    the sentence to tell the writer)."""
    ids = candidates(settings)
    for model_id in ids:
        if on_this_computer(model_id):
            return model_id, ""
    if not ids:
        return "", ("No model on this computer is set for enhancing a picture's prompt, so "
                    "it is drawn as written.")
    return "", (f"The model for enhancing a picture's prompt ({ids[0]}) is not on this "
                f"computer, so the prompt is drawn as written; nothing was downloaded. "
                f"Download it in {WHERE_TO_GET}, or choose one you have.")


def room_words() -> str:
    """"" when the machine has room for a prompt model now; else why not."""
    try:
        from src.utils import room
        total = room.memory_gb()
        free = room.free_gb()
    except Exception:
        return ""
    if total < LEAST_MEMORY_GB:
        return (f"This computer has under {LEAST_MEMORY_GB:.0f} GB of memory, so a "
                "picture's prompt is drawn as written, not enhanced: the picture model "
                "needs the room.")
    if free is not None and free < LEAST_FREE_GB:
        return (f"Under {LEAST_FREE_GB:.0f} GB of memory is free just now, so the picture's "
                "prompt is drawn as written, not enhanced.")
    return ""


def _say(message: str) -> None:
    try:
        from src.ai import own_machines
        own_machines._say(message)                                     # noqa: SLF001
    except Exception:
        print(f"[prompt model] {message}")


def _held_now(model_id: str) -> bool:
    """Whether the app already holds ``model_id`` (the chat's model, say):
    then letting go of the prompt model leaves that copy alone."""
    try:
        from src.ai.mlx_utils import get_mlx_cache
        if get_mlx_cache().is_loaded(model_id):
            return True
    except Exception:
        pass
    try:
        from src.ai import llm_client
        return any(k and k[0] == model_id for k in llm_client._HF_SHARED)  # noqa: SLF001
    except Exception:
        return False


def is_local(llm: Any) -> bool:
    p = getattr(llm, "provider", None)
    return str(getattr(p, "value", p) or "") in LOCAL_PROVIDERS


def local(settings: Optional[Dict[str, Any]] = None) -> Any:
    """The prompt model on this computer for "Local SLM", or None (the
    writer told once why). Builds nothing it cannot find on disk, never an
    online client."""
    model_id, why = choose(settings)
    if not model_id:
        _say(why)
        return None
    short = room_words()
    if short:
        _say(short)
        return None
    held = _held_now(model_id)
    from src.ai import task_llm
    llm = task_llm._build_local_llm(model_id)                          # noqa: SLF001
    if llm is None:
        _say(f"The model for enhancing a picture's prompt ({model_id}) could not be "
             "loaded, so the prompt is drawn as written.")
        return None
    if not is_local(llm):                        # never: but never online either
        let_go(llm)
        return None
    try:
        llm._prompt_model_was_held = held       # read by let_go
    except Exception:
        pass
    return llm


def let_go(llm: Any) -> None:
    """Unload a prompt model on this computer, and the app's shared copy of
    it when this enhance loaded it. Anything else is left as it is."""
    if llm is None or not is_local(llm):
        return
    try:
        llm.unload()
    except Exception as e:
        print(f"[prompt model] unload failed: {e}")
    if getattr(llm, "_prompt_model_was_held", True):
        return
    model_id = getattr(getattr(llm, "hf_config", None), "model_id", "") or ""
    try:
        from src.ai.mlx_utils import get_mlx_cache, release_mlx_memory
        cache = get_mlx_cache()
        if model_id and cache.is_loaded(model_id):
            cache.unload()
            release_mlx_memory()
    except Exception:
        pass
    try:
        from src.ai import llm_client
        if model_id and any(k and k[0] == model_id for k in llm_client._HF_SHARED):  # noqa: SLF001
            llm_client.release_shared_hf_models()
    except Exception:
        pass

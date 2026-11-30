"""A task's own model server (piece V.6).

Any task in Settings ▸ Per-Task Models can use its own OpenAI-compatible
server (llama.cpp, vLLM, Ollama, LM Studio…), separate from the app-wide
one (``ai_config`` ``server_url`` / ``server_model`` / ``server_api_key``,
which keeps working as before, ``cloud:server``). The task's setting holds
``server:<address>|<model>`` (``creativeos_config.parse_task_model_spec``);
the optional key is kept the way the cloud keys are kept, in the settings
file (``~/.creativeos/config.json``), under ``task_server_keys`` by
address, never inside the spec. An older app ignores that key. Since K.1
the key itself is in the system keychain once Settings has moved the keys
(``config.key_store``; the file keeps the address with an empty value).

**When the server does not answer** the request goes to the task's
default chain instead (what the task would use with its own setting
empty), the writer is told once in a quiet status message, and for a few
minutes later requests go straight there without waiting on the server
again. The app is never blocked (model work runs on background threads)
and nothing is sent to another server without that message. The
app-wide server's key is never sent to a task's server.

A server task holds no weights, so it never takes the on-device model
lock and never counts towards ``max_loaded_models``.

No Qt here: notices go through :func:`set_notifier` (the main window
installs one, ``ui/model_notice.py``).
"""

from __future__ import annotations

import threading
import time
from typing import Any, Callable, Dict, List, Optional

from src.ai.llm_client import LLMClient, LLMProvider

KEYS_SETTING = "task_server_keys"     # in ~/.creativeos/config.json, by address
DOWN_FOR = 300.0                      # seconds a silent server is skipped

_lock = threading.Lock()
_down: Dict[str, float] = {}          # address -> when it last failed
_told: set = set()                    # addresses the writer was told about
_notifier: Optional[Callable[[str], None]] = None


# ── The spec and the key ─────────────────────────────────────────────

def spec_for(url: str, model: str = "") -> str:
    from src.config.creativeos_config import format_task_model_spec
    return format_task_model_spec("server", url=url, model=model)


def address(url: str) -> str:
    """The address as it is stored and compared (``…/v1``)."""
    from src.ai import model_server
    return model_server.normalize_url(url)


def _config():
    from src.config.creativeos_config import get_creativeos_config
    return get_creativeos_config()


def key_for(url: str) -> str:
    """The key saved for this server, or ""."""
    try:
        keys = _config().get(KEYS_SETTING, {})
        return str((keys if isinstance(keys, dict) else {}).get(address(url), "") or "")
    except Exception:
        return ""


def remember_key(url: str, key: str) -> bool:
    """Keep (or, when empty, forget) a server's key beside the other keys."""
    at = address(url)
    if not at:
        return False
    try:
        cfg = _config()
        keys = cfg.get(KEYS_SETTING, {})
        keys = dict(keys) if isinstance(keys, dict) else {}
        key = (key or "").strip()
        if key:
            if keys.get(at) == key:
                return True
            keys[at] = key
        elif at in keys:
            keys.pop(at)
        else:
            return True
        cfg.set(KEYS_SETTING, keys)
        return True
    except Exception as e:
        print(f"[task server] key not saved: {e}")
        return False


def describe(spec: Dict[str, Any]) -> str:
    """"qwen3.5-122b on 192.168.1.50:8080" for a parsed server spec."""
    url = (spec.get("url") or "").strip()
    shown = url.split("://", 1)[-1].rstrip("/")
    if shown.endswith("/v1"):
        shown = shown[:-3]
    model = (spec.get("model") or "").strip()
    return f"{model or 'the server’s default model'} on {shown}"


# ── Notices ──────────────────────────────────────────────────────────

def set_notifier(fn: Optional[Callable[[str], None]]) -> None:
    global _notifier
    _notifier = fn


def _notice(at: str, message: str) -> None:
    with _lock:
        if at in _told:
            return
        _told.add(at)
    print(f"[task server] {message}")
    fn = _notifier
    if fn is not None:
        try:
            fn(message)
        except Exception as e:                 # a closed window: the console has it
            print(f"[task server] notice not shown: {e}")


def is_down(url: str) -> bool:
    at = address(url)
    with _lock:
        when = _down.get(at)
    return when is not None and time.monotonic() - when < DOWN_FOR


def _mark_down(at: str) -> None:
    with _lock:
        _down[at] = time.monotonic()


def _mark_up(at: str) -> None:
    with _lock:
        _down.pop(at, None)
        _told.discard(at)


def reset() -> None:
    """Forget which servers were down and who was told (tests, Settings)."""
    with _lock:
        _down.clear()
        _told.clear()


# ── The client ───────────────────────────────────────────────────────

class TaskServerClient(LLMClient):
    """An ``LLMClient`` for a task's own server that falls back to the
    task's default chain when the server does not answer."""

    def __init__(self, url: str, model: str = "", api_key: str = "", *,
                 task: str = "", fallback: Optional[Callable[[], Any]] = None,
                 timeout: Optional[float] = None):
        super().__init__(provider=LLMProvider.SERVER, api_key=api_key or "",
                         model=model or "", server_url=url)
        self.task = task
        self.timeout = timeout
        self._fallback_fn = fallback
        self._fallback: Any = None
        self._fallback_built = False
        self.last_used = ""                    # "server" or "fallback"

    def fallback_llm(self):
        if not self._fallback_built:
            self._fallback_built = True
            try:
                self._fallback = self._fallback_fn() if self._fallback_fn else None
            except Exception as e:
                print(f"[task server] fallback model unavailable: {e}")
                self._fallback = None
        return self._fallback

    def _use_fallback(self, why: str, prompt, system_prompt, max_tokens, temperature,
                      conversation_history, kwargs) -> str:
        fb = self.fallback_llm()
        where = describe({"url": self.server_url, "model": self.model})
        if fb is None:
            _notice(self.server_url, f"The {self._task_words()} server ({where}) didn’t "
                                     f"answer: {why} No other model is set up to stand in.")
            return f"Error generating text: {why}"
        name = getattr(fb, "model", "") or "the default model"
        _notice(self.server_url, f"The {self._task_words()} server ({where}) didn’t answer, "
                                 f"so {name} is used instead for now. ({why})")
        self.last_used = "fallback"
        if conversation_history:
            kwargs = dict(kwargs, conversation_history=conversation_history)
        return fb.generate_text(prompt, system_prompt, max_tokens=max_tokens,
                                temperature=temperature, **kwargs)

    def _task_words(self) -> str:
        try:
            from src.config.creativeos_config import TASK_MODEL_LABELS
            label = TASK_MODEL_LABELS.get(f"model_for_{self.task}", "")
        except Exception:
            label = ""
        return f"“{label}”" if label else "task’s"

    def generate_text(self, prompt: str, system_prompt: Optional[str] = None,
                      max_tokens: int = 4096, temperature: float = 0.7,
                      task_type: str = "general",
                      conversation_history: Optional[List[Dict[str, str]]] = None,
                      continue_if_truncated: bool = False, max_continuations: int = 2) -> str:
        from src.ai import model_server
        extra = {}
        if continue_if_truncated:
            extra = {"continue_if_truncated": True, "max_continuations": max_continuations}
        if is_down(self.server_url):
            return self._use_fallback("It did not answer a few minutes ago.", prompt,
                                      system_prompt, max_tokens, temperature,
                                      conversation_history, extra)
        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.extend(conversation_history or [])
        messages.append({"role": "user", "content": prompt})
        try:
            kw = {} if self.timeout is None else {"timeout": self.timeout}
            reply = model_server.chat(self.server_url, self.model, messages,
                                      api_key=self.api_key, max_tokens=max_tokens,
                                      temperature=temperature, **kw)
        except model_server.ServerError as e:
            _mark_down(self.server_url)
            return self._use_fallback(str(e), prompt, system_prompt, max_tokens,
                                      temperature, conversation_history, extra)
        except Exception as e:                  # never break the caller
            return f"Error generating text: {e}"
        _mark_up(self.server_url)
        self.last_used = "server"
        return reply


def build(spec: Dict[str, Any], task: str = "",
          fallback: Optional[Callable[[], Any]] = None) -> Optional[TaskServerClient]:
    """The client for a parsed ``server:`` spec, or None without an address."""
    url = (spec.get("url") or "").strip()
    if not url:
        return None
    try:
        return TaskServerClient(url, spec.get("model") or "", key_for(url), task=task,
                                fallback=fallback)
    except Exception as e:
        print(f"[task server] not built: {e}")
        return None


# ── Settings' Test link ──────────────────────────────────────────────

def test(url: str, key: str = "", timeout: float = 10) -> Dict[str, Any]:
    """``{"ok", "message", "models"}``: the server's models (``/v1/models``)
    or why it could not be reached. Lists only; no model is asked."""
    from src.ai import model_server
    if not (url or "").strip():
        return {"ok": False, "message": "Enter the server's address first.", "models": []}
    try:
        models = model_server.list_models(url, key, timeout=timeout)
    except model_server.ServerError as e:
        return {"ok": False, "message": str(e), "models": []}
    except Exception as e:
        return {"ok": False, "message": f"Couldn't reach the server: {e}", "models": []}
    if not models:
        return {"ok": True, "message": f"Connected to {address(url)}; it lists no models "
                                       "(leave the name blank for its default).",
                "models": []}
    shown = ", ".join(models[:6]) + ("…" if len(models) > 6 else "")
    return {"ok": True, "message": f"Connected. Models: {shown}", "models": models}

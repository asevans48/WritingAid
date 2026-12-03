"""One home for the settings the launcher and Write share (2 Dec).

The writer: "the decisions made in the launcher settings should carry
over to the write module. right now they are overwritten. please do not
overwrite the model I added in the launcher settings or the huggingface
token I added in the writing tool settings. These settings are unified".

**Before:** Write's settings (``~/.writer_platform/ai_config.json``) were
laid over the launcher's (``~/.creativeos/config.json``), so Write's old
copy of a model always won, and Write's Save never told the launcher.
The Hugging Face token lived in two places under two names.

**Now:**

* The models, keys, server and local-model settings in :data:`SYNCED` have
  one home, the launcher's settings (keys in the keychain as before, K.1).
  Write reads them from there (:func:`overlay`) and its Save writes them
  there (:func:`push`), as well as into its own file (an older app still
  reads that).
* Until the two have saved as one (:data:`MARK` not yet in the
  launcher's settings), each setting is merged (:func:`merge_from_write`):
  a value wins over a blank, and where both files hold a value, the file
  saved more recently wins (the latest decision; a "prefer local" left
  off when the server was made the main model is a decision too).
  Nothing is written until either window saves.
* Each window reads the settings again when it opens (:func:`fresh`,
  :func:`fresh_config`), so one never saves an old copy over the other's.
* The Hugging Face token is one token (:func:`hf_token`): the keychain
  first, then the launcher's file, then Write's. Saving it from either
  window puts it in the keychain (:func:`store_hf_token`).
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

SYNCED = ("claude_api_key", "chatgpt_api_key", "gemini_api_key", "default_llm",
          "claude_model", "openai_model", "gemini_model", "server_url", "server_model",
          "server_api_key", "prefer_local_model", "enable_local_models", "local_model_id",
          "local_model_device", "local_model_quantization", "local_model_trust_remote_code",
          "disable_all_ai")
MARK = "shared_with_write"          # in the launcher's settings: the two are one
WRITE_HF = "huggingface_api_key"    # Write's old name for the token in its file


def _write_file() -> Dict[str, Any]:
    """Write's own settings file as it is on disk ({} when absent)."""
    try:
        from src.config import creativeos_config as cc
        path = cc.LEGACY_WRITER_CONFIG
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
    except Exception as e:
        print(f"[shared settings] Write's settings not read: {type(e).__name__}")
    return {}


def _blank(v: Any) -> bool:
    return v is None or (isinstance(v, str) and not v.strip())


def launcher_is_newer() -> bool:
    """True when the launcher's file was saved after Write's (or Write has
    none)."""
    try:
        from src.config import creativeos_config as cc
        w, c = cc.LEGACY_WRITER_CONFIG, cc.CREATIVEOS_CONFIG_FILE
        if not w.is_file():
            return True
        if not c.is_file():
            return False
        return c.stat().st_mtime >= w.stat().st_mtime
    except Exception:
        return True


def merge_from_write(settings: Dict[str, Any], write: Optional[Dict[str, Any]] = None,
                     launcher_newer: Optional[bool] = None) -> Dict[str, Any]:
    """Before the two are one: each shared setting from Write's file where
    the launcher's is blank, or where Write's file is the newer and they
    differ (in memory only). Returns what was taken."""
    if settings.get(MARK):
        return {}
    write = _write_file() if write is None else write
    newer = launcher_is_newer() if launcher_newer is None else launcher_newer
    taken: Dict[str, Any] = {}
    for k in SYNCED:
        if k not in write or _blank(write[k]):
            continue
        mine, theirs = settings.get(k), write[k]
        if _blank(mine) or (not newer and mine != theirs):
            settings[k] = theirs
            taken[k] = theirs
    if _blank(settings.get("huggingface_token")) and not _blank(write.get(WRITE_HF)):
        settings["huggingface_token"] = write[WRITE_HF]
        taken["huggingface_token"] = "(from Write)"
    return taken


def overlay(tool_settings: Dict[str, Any], shared: Optional[Dict[str, Any]] = None
            ) -> Dict[str, Any]:
    """Write's settings with the shared ones from their home on top."""
    if shared is None:
        from src.config.creativeos_config import get_creativeos_config
        shared = get_creativeos_config().settings
    out = dict(tool_settings or {})
    for k in SYNCED:
        if k in shared:
            out[k] = shared[k]
    return out


def push(settings: Dict[str, Any]) -> bool:
    """Write's Save: the shared settings it holds go to their home too."""
    vals = {k: settings[k] for k in SYNCED if k in settings}
    if not vals:
        return False
    try:
        from src.config.creativeos_config import get_creativeos_config
        cfg = get_creativeos_config()
        cfg.update(**vals, **{MARK: True})
        return True
    except Exception as e:
        print(f"[shared settings] not shared with the launcher: {type(e).__name__}")
        return False


def fresh_config() -> Any:
    """The launcher's settings, read again from disk (another window, or
    another app, may have saved since)."""
    from src.config.creativeos_config import get_creativeos_config
    cfg = get_creativeos_config()
    try:
        cfg._load()
    except Exception as e:
        print(f"[shared settings] not read again: {type(e).__name__}")
    return cfg


def fresh(tool_settings: Dict[str, Any]) -> Dict[str, Any]:
    """Write's settings before its Settings opens: the shared ones as
    they are now."""
    return overlay(tool_settings, fresh_config().settings)


# ── The Hugging Face token ───────────────────────────────────────────────

def hf_token(settings: Optional[Dict[str, Any]] = None) -> str:
    """The one token: the keychain, else the launcher's file, else Write's."""
    try:
        from src.config.credential_manager import get_credential_manager
        got = get_credential_manager().get_huggingface_token()
        if got:
            return got
    except Exception:
        pass
    if settings is None:
        try:
            from src.config.creativeos_config import get_creativeos_config
            settings = get_creativeos_config().settings
        except Exception:
            settings = {}
    got = (settings or {}).get("huggingface_token") or ""
    return got or (_write_file().get(WRITE_HF) or "")


def on_disk(key: str) -> Any:
    """A value as the launcher's file holds it (not the merged one)."""
    try:
        from src.config import creativeos_config as cc
        data = json.loads(cc.CREATIVEOS_CONFIG_FILE.read_text(encoding="utf-8"))
        return data.get(key, "") if isinstance(data, dict) else ""
    except Exception:
        return ""


def store_hf_token(token: str, file_value: str = "", was: str = "") -> str:
    """Save the token from either window: into the keychain, read back.
    Returns what the launcher's file should hold: what it held before when
    the keychain has it (a token is never copied into a file), else the
    token itself (no keychain: the file keeps it, as before)."""
    token = (token or "").strip()
    try:
        from src.config.credential_manager import get_credential_manager
        m = get_credential_manager()
        if not token:                            # cleared by the writer: cleared everywhere
            if was:                              # (never on a token that was not shown)
                m.store_huggingface_token("")
            return ""
        if token and m.store_huggingface_token(token) and m.get_huggingface_token() == token:
            return file_value if file_value == token or not file_value else token
    except Exception:
        pass
    return token

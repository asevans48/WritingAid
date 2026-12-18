"""Where a local model comes from (piece L.8): a HuggingFace id or link the
Local Models Hub downloads, or a server's address saved by name.

No Qt here.

* ``read_address(text)``: ``("hf", "org/name")`` for an id or a
  huggingface.co link (any page under the model), ``("server", url)`` for
  an http(s) address of another kind, else ``ValueError`` with words for
  the writer.
* **Saved servers**: ``list_servers()``, ``save_server(name, url, model)``,
  ``remove_server(url, model)`` in ``~/.creativeos/model_servers.json``
  (written only when a server is saved). A server's key is kept where the
  task servers' keys are (``task_server.remember_key``), never here.
  ``server_spec(server)`` is the ``server:<address>|<model>`` setting a
  task holds.
* **On disk**: ``cache_dir(hf_id)``, ``bytes_on_disk(hf_id)``,
  ``on_disk(hf_id)`` ("yes", "part", "no"), ``free_bytes()``, and
  ``size_of(hf_id)`` (asks HuggingFace for the files' sizes; call it off
  the screen's thread). A download runs in its own process:
  ``download_command(hf_id)``, ``python -m src.data.model_download``.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HF_HOSTS = ("huggingface.co", "www.huggingface.co", "hf.co")
_ID = re.compile(r"^[A-Za-z0-9][\w.\-]*/[\w.\-]+$")


def servers_path() -> Path:
    return Path.home() / ".creativeos" / "model_servers.json"


# ── Reading what the writer typed ───────────────────────────────────────

def read_address(text: str) -> Tuple[str, str]:
    """``("hf", id)`` or ``("server", url)``; ``ValueError`` otherwise."""
    s = (text or "").strip()
    if not s:
        raise ValueError("Type a HuggingFace id (org/name), a huggingface.co link, "
                         "or a server's address (http://…).")
    low = s.lower()
    if low.startswith(("http://", "https://")) or low.startswith(HF_HOSTS):
        from urllib.parse import urlparse
        u = urlparse(s if "://" in s else "https://" + s)
        host = (u.hostname or "").lower()
        if host in HF_HOSTS:
            parts = [p for p in u.path.split("/") if p]
            if parts and parts[0] in ("models", "spaces", "datasets"):
                if parts[0] != "models":
                    raise ValueError("That link is not a model: the Hub downloads models.")
                parts = parts[1:]
            if len(parts) >= 2 and _ID.match(f"{parts[0]}/{parts[1]}"):
                return "hf", f"{parts[0]}/{parts[1]}"
            raise ValueError("That huggingface.co link does not name a model "
                             "(huggingface.co/org/name).")
        if not host:
            raise ValueError("That address has no host (http://host:port).")
        return "server", s.rstrip("/")
    if _ID.match(s):
        return "hf", s
    raise ValueError("Not a HuggingFace id (org/name), link or server address.")


# ── Saved servers ───────────────────────────────────────────────────────

def list_servers() -> List[Dict[str, str]]:
    """Every saved server ``{"name", "url", "model"}``. An unreadable file
    is reported and read as none, and is never written over (rule 15)."""
    path = servers_path()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"[model sources] {path} could not be read: {e}")
        return []
    out = []
    for s in data if isinstance(data, list) else []:
        if isinstance(s, dict) and s.get("url"):
            out.append({"name": str(s.get("name") or s["url"]), "url": str(s["url"]),
                        "model": str(s.get("model") or "")})
    return out


def _readable() -> bool:
    path = servers_path()
    if not path.exists():
        return True
    try:
        return isinstance(json.loads(path.read_text(encoding="utf-8")), list)
    except (OSError, ValueError):
        return False


def _write(servers: List[Dict[str, str]]) -> None:
    path = servers_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(servers, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def save_server(name: str, url: str, model: str) -> Dict[str, str]:
    """Save (or rename) a server; the same address and model is one entry."""
    url = (url or "").strip().rstrip("/")
    if not url:
        raise ValueError("A server needs its address.")
    if not _readable():
        raise ValueError(f"{servers_path()} could not be read, so it was left as it is.")
    entry = {"name": (name or "").strip() or url, "url": url, "model": (model or "").strip()}
    servers = [s for s in list_servers()
               if not (s["url"] == entry["url"] and s["model"] == entry["model"])]
    servers.append(entry)
    _write(servers)
    return entry


def remove_server(url: str, model: str) -> bool:
    if not _readable():
        return False
    servers = list_servers()
    kept = [s for s in servers if not (s["url"] == url and s["model"] == model)]
    if len(kept) == len(servers):
        return False
    _write(kept)
    return True


def server_spec(server: Dict[str, str]) -> str:
    from src.config.creativeos_config import format_task_model_spec
    return format_task_model_spec("server", url=server.get("url", ""),
                                  model=server.get("model", ""))


def server_label(server: Dict[str, str]) -> str:
    model = server.get("model") or "any model"
    name = server.get("name") or server.get("url", "")
    return f"{name} ({model} at {server.get('url', '')})" if name != server.get("url") \
        else f"{model} at {server.get('url', '')}"


# ── On disk ─────────────────────────────────────────────────────────────

def hub_cache() -> Path:
    try:
        from huggingface_hub import constants
        return Path(constants.HF_HUB_CACHE)
    except Exception:
        return Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub"


def cache_dir(hf_id: str) -> Path:
    return hub_cache() / ("models--" + hf_id.replace("/", "--"))


def bytes_on_disk(hf_id: str) -> int:
    """The bytes of the model's files in the HuggingFace cache, finished or
    not (``*.incomplete``): what a download has fetched so far."""
    blobs = cache_dir(hf_id) / "blobs"
    total = 0
    try:
        for f in blobs.iterdir():
            try:
                total += f.stat().st_size
            except OSError:
                pass
    except OSError:
        return 0
    return total


def on_disk(hf_id: str) -> str:
    """"yes" (a finished snapshot, nothing half-fetched), "part", or "no"."""
    root = cache_dir(hf_id)
    if not root.exists():
        return "no"
    blobs = root / "blobs"
    try:
        half = any(p.name.endswith(".incomplete") for p in blobs.iterdir())
    except OSError:
        half = False
    snaps = root / "snapshots"
    try:
        done = any(any(s.iterdir()) for s in snaps.iterdir())
    except OSError:
        done = False
    if done and not half:
        return "yes"
    return "part" if bytes_on_disk(hf_id) else "no"


def free_bytes(where: Optional[Path] = None) -> int:
    where = where or hub_cache()
    probe = where
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    try:
        return shutil.disk_usage(str(probe)).free
    except OSError:
        return 0


def size_of(hf_id: str, timeout: float = 15) -> int:
    """The model's files' total size in bytes, from HuggingFace (0 when it
    cannot be told). Asks the network: call it off the screen's thread."""
    try:
        from huggingface_hub import HfApi
        info = HfApi().model_info(hf_id, files_metadata=True, timeout=timeout)
        siblings = list(info.siblings or [])
        from src.ai.retrieval import embedding_models        # X.7b: only what is fetched
        siblings = embedding_models.fetched(hf_id, siblings)
        return sum(int(getattr(s, "size", 0) or 0) for s in siblings)
    except Exception as e:
        print(f"[model sources] size of {hf_id}: {e}")
        return 0


def size_words(n: int) -> str:
    if n <= 0:
        return "unknown size"
    gb = n / 1024 ** 3
    return f"{gb:.1f} GB" if gb >= 1 else f"{n / 1024 ** 2:.0f} MB"


def download_command(hf_id: str) -> List[str]:
    return [sys.executable, "-m", "src.data.model_download", hf_id]


def project_root() -> str:
    return str(Path(__file__).resolve().parent.parent.parent)

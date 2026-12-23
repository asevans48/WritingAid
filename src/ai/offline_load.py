"""A local model loaded offline when all of its files are on this computer
(piece PC.11d, from question PC.11c (d)).

No Qt. Nothing here downloads, and nothing here changes the process's
environment.

``transformers``, ``diffusers``, ``mlx_lm`` and ``mlx_vlm`` take a Hugging
Face id and, before using the copy in the cache, may ask Hugging Face by
name whether its files are current. When every file is already here that
question is not needed, so it is not asked:

* ``where(model_id)``: the folder holding the model's files, or None. A
  local folder is itself; a Hugging Face id is its cached snapshot when
  ``model_sources.on_disk`` says "yes" (a finished snapshot, nothing
  half-fetched) and the snapshot can be found without going online.
* ``pretrained(kind, model_id, *args, **kwargs)``: ``kind.from_pretrained``
  with ``local_files_only=True`` when ``where`` finds the model. Should
  that load say a file is missing (an ``OSError``), it is made once more
  exactly as before, which may fetch the file. Not found: exactly as
  before.
* ``mlx(load, model_id, *args, **kwargs)``: ``load`` (``mlx_lm.load`` or
  ``mlx_vlm.load``) given the snapshot's folder when ``where`` finds it,
  since both use a folder that exists without asking anyone; a missing
  file: once more with the id, as before. Not found: the id, as before.

Why not ``HF_HUB_OFFLINE``: ``huggingface_hub`` reads it once, when it is
first imported, and it would hold for every thread at once (the chat, a
download in the Local Models Hub). Each load here is told for itself.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Optional

from src.data import model_sources


def _snapshot(model_id: str) -> Optional[Path]:
    """The cached snapshot's folder for the id, read from the cache's own
    files (``refs/main``, else the only snapshot there), or None."""
    root = model_sources.cache_dir(model_id)
    snaps = root / "snapshots"
    try:
        ref = (root / "refs" / "main").read_text(encoding="utf-8").strip()
    except OSError:
        ref = ""
    if ref:
        folder = snaps / ref
        if _filled(folder):
            return folder
    try:
        found = [p for p in snaps.iterdir() if _filled(p)]
    except OSError:
        return None
    return found[0] if len(found) == 1 else None


def _filled(folder: Path) -> bool:
    try:
        return folder.is_dir() and any(folder.iterdir())
    except OSError:
        return False


def where(model_id: str) -> Optional[Path]:
    """The folder with all of the model's files on this computer, or None."""
    text = str(model_id or "").strip()
    if not text:
        return None
    try:
        local = Path(text).expanduser()
        if local.is_dir():
            return local
    except (OSError, ValueError):
        return None
    try:
        if model_sources.on_disk(text) != "yes":
            return None
    except Exception:
        return None
    return _snapshot(text)


def _local_folder(model_id: str) -> bool:
    try:
        return Path(str(model_id)).expanduser().is_dir()
    except (OSError, ValueError):
        return False


def pretrained(kind: Any, model_id: str, *args: Any, **kwargs: Any) -> Any:
    """``kind.from_pretrained(model_id, ...)``, offline when all of it is here."""
    if kwargs.get("local_files_only") or kwargs.get("revision") or where(model_id) is None:
        return kind.from_pretrained(model_id, *args, **kwargs)
    try:
        return kind.from_pretrained(model_id, *args, local_files_only=True, **kwargs)
    except OSError as e:
        if _local_folder(model_id):
            raise
        print(f"[models] {model_id}: a file is not on this computer ({e}); "
              f"loading as before")
        return kind.from_pretrained(model_id, *args, **kwargs)


def mlx(load: Callable[..., Any], model_id: str, *args: Any, **kwargs: Any) -> Any:
    """``load(model_id, ...)`` for MLX, given the folder when all of it is here."""
    folder = where(model_id)
    if folder is None or kwargs.get("revision") or _local_folder(model_id):
        return load(model_id, *args, **kwargs)
    try:
        return load(str(folder), *args, **kwargs)
    except OSError as e:
        print(f"[models] {model_id}: a file is not on this computer ({e}); "
              f"loading as before")
        return load(model_id, *args, **kwargs)

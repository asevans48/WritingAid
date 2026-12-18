"""An embedding model: known, added and checked (piece X.7b).

The one place that knows which models are embedding models, the kind
**Search by meaning** uses (``meaning``). An embedding model turns text
into numbers and cannot write a word, so it is never offered for writing.

* :func:`is_embedding`: its files on this computer mark it
  (``modules.json`` or ``config_sentence_transformers.json``, as
  ``meaning.local_models`` reads them); else it is in :data:`KNOWN`; else
  in the writer's own list. **The files on disk always win:** a model
  added as a writing model whose files mark an embedding model is one.
* :func:`can_run`: whether the app's loader (``meaning.LocalEmbedder``)
  runs it right, and why not, in plain words.
* :data:`KNOWN`: the few the loader is known to run right, with what
  each is and how much is downloaded (sizes asked of Hugging Face on
  15 Dec 2026 for the files :func:`files_for` fetches).
* **The writer's own list** (:func:`own`, :func:`add_own`,
  :func:`remove_own`): ``~/.creativeos/embedding_models.json``, written
  through a temporary file and only when the writer adds one. Never
  ``custom_models.json``: an app from before this piece reads that file
  and would offer the model for writing.
* :func:`files_for`: the patterns a download fetches (only what is read).
* :func:`about_kind`: Hugging Face's word on an id nothing here knows
  (asks the network: off the screen's thread).
* :func:`try_model`: the Local Models Hub's Test (three invented
  sentences), on the calling thread, never the screen's.

No Qt; nothing here imports ``torch`` or ``transformers``.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

FILE = "embedding_models.json"
KIND_WORDS = "Search by meaning"
WHAT = ("Finds your notes and passages by what they mean, for the search that gathers "
        "what a model is given. It cannot write.")
READS = "Reads the first 512 tokens of each item."
SERVER_TOO = "It can be used from your own server."


@dataclass(frozen=True)
class Known:
    name: str
    what: str
    mb: int = 0            #: about how much is downloaded (0: not known)


#: The models the loader is known to run right (average or first-token
#: pooling, no step after it, no code of their own). The first is the one
#: offered when none is on this computer.
KNOWN: Dict[str, Known] = {
    "BAAI/bge-small-en-v1.5": Known("bge-small-en-v1.5", "Small and quick, for English.", 128),
    "BAAI/bge-base-en-v1.5": Known("bge-base-en-v1.5", "Larger, a little better, for English.",
                                   419),
    "intfloat/e5-small-v2": Known("e5-small-v2", "Small and quick, for English.", 128),
    "intfloat/e5-base-v2": Known("e5-base-v2", "Larger, for English.", 420),
    "intfloat/multilingual-e5-small": Known("multilingual-e5-small",
                                            "For writing in more than English.", 491),
    "sentence-transformers/all-MiniLM-L6-v2": Known("all-MiniLM-L6-v2",
                                                    "The smallest, for English.", 87),
}
FIRST = "BAAI/bge-small-en-v1.5"

#: The modules the loader runs (``modules.json``'s types, their last part).
RUNS = ("Transformer", "Pooling", "Normalize")
#: What a download fetches besides the weights: the settings, the
#: tokenizer and the pooling.
BASE_PATTERNS = ("*.json", "*.txt", "*.model", "1_Pooling/*")


# ── Its files on this computer ─────────────────────────────────────────

def _hub() -> Path:
    from src.ai.retrieval import meaning
    return meaning.hub_root()


def snapshot(model_id: str) -> Optional[Path]:
    """The newest snapshot folder of the model in the Hugging Face cache,
    or None when it is not on this computer."""
    if not model_id or "/" not in model_id:
        return None
    snaps = _hub() / ("models--" + model_id.replace("/", "--")) / "snapshots"
    try:
        found = [s for s in snaps.iterdir() if s.is_dir() and any(s.iterdir())]
    except OSError:
        return None
    if not found:
        return None
    return max(found, key=lambda s: s.stat().st_mtime)


def _marked(snap: Path) -> bool:
    return (snap / "modules.json").exists() or \
        (snap / "config_sentence_transformers.json").exists()


def marked_on_disk(model_id: str) -> bool:
    """True when the model's own files on this computer say it is an
    embedding model."""
    if not model_id or "/" not in model_id:
        return False
    snaps = _hub() / ("models--" + model_id.replace("/", "--")) / "snapshots"
    try:
        return any(_marked(s) for s in snaps.iterdir())
    except OSError:
        return False


def here(model_id: str) -> bool:
    """On this computer (a finished snapshot)."""
    return snapshot(model_id) is not None


def is_embedding(model_id: str) -> bool:
    """Its files, else :data:`KNOWN`, else the writer's own list."""
    if not model_id:
        return False
    if marked_on_disk(model_id):
        return True
    return model_id in KNOWN or model_id in own_ids()


def _read(path: Path) -> Any:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def can_run(model_id: str) -> Tuple[bool, str]:
    """``(True, "")`` when the app's loader runs the model right; else
    ``(False, why)`` in plain words. A model not yet here: yes when it is
    in :data:`KNOWN`, else it is checked once it is downloaded."""
    snap = snapshot(model_id)
    if snap is None:
        if model_id in KNOWN:
            return True, ""
        return False, "It is checked once it is downloaded."
    try:
        cfg = _read(snap / "config.json") if (snap / "config.json").exists() else {}
    except (OSError, ValueError):
        return False, f"Its settings could not be read. {SERVER_TOO}"
    if isinstance(cfg, dict) and cfg.get("auto_map"):
        return False, f"It needs its own code, which the app does not run. {SERVER_TOO}"
    pooling_dir = "1_Pooling"
    if (snap / "modules.json").exists():
        try:
            modules = _read(snap / "modules.json")
        except (OSError, ValueError):
            return False, f"Its list of steps could not be read. {SERVER_TOO}"
        seen_pooling = False
        for m in modules if isinstance(modules, list) else []:
            kind = str((m or {}).get("type", "")).rsplit(".", 1)[-1]
            if kind == "Pooling":
                seen_pooling = True
                pooling_dir = (m or {}).get("path") or pooling_dir
                continue
            if kind not in RUNS:
                if seen_pooling and kind == "Dense":
                    return False, f"It has a step after the pooling. {SERVER_TOO}"
                return False, f"It has a step ({kind or 'unnamed'}) the app does not run. " \
                              f"{SERVER_TOO}"
    pool = snap / pooling_dir / "config.json"
    if pool.exists():
        try:
            p = _read(pool)
        except (OSError, ValueError):
            return False, f"Its pooling could not be read. {SERVER_TOO}"
        modes = {k[len("pooling_mode_"):] for k, v in (p or {}).items()
                 if k.startswith("pooling_mode_") and v}
        if p.get("include_prompt") is False:
            modes.add("without_prompt")
        if "lasttoken" in modes:
            return False, f"It takes the last token. {SERVER_TOO}"
        if not modes <= {"cls_token", "mean_tokens"} or len(modes) > 1:
            return False, f"It pools its numbers in a way the app does not run. {SERVER_TOO}"
    return True, ""


def size_mb(model_id: str) -> int:
    """About how many MB: on this computer, what is there; else KNOWN's."""
    if here(model_id):
        try:
            from src.data import model_sources
            n = model_sources.bytes_on_disk(model_id)
            if n:
                return max(1, round(n / 1024 ** 2))
        except Exception:
            pass
    k = KNOWN.get(model_id)
    return k.mb if k else 0


def name_of(model_id: str) -> str:
    entry = next((e for e in own() if e.get("id") == model_id), None)
    if entry and entry.get("name"):
        return str(entry["name"])
    k = KNOWN.get(model_id)
    return k.name if k else model_id.split("/")[-1]


def what_of(model_id: str) -> str:
    entry = next((e for e in own() if e.get("id") == model_id), None)
    if entry and entry.get("description"):
        return str(entry["description"])
    k = KNOWN.get(model_id)
    return k.what if k else ""


# ── The writer's own list ──────────────────────────────────────────────

def own_path() -> Path:
    from src.config.creativeos_config import CREATIVEOS_DIR
    return Path(CREATIVEOS_DIR) / FILE


_said: set = set()


def _say_once(message: str) -> None:
    if message in _said:
        return
    _said.add(message)
    print(f"[embedding models] {message}")


def _load() -> Tuple[List[Dict[str, Any]], bool]:
    """(entries, readable). A missing file is an empty list; an unreadable
    one is left as it is, said once, and read as none (rule 15)."""
    path = own_path()
    if not path.exists():
        return [], True
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        items = data.get("models") if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise ValueError("not a list of models")
    except (OSError, ValueError) as e:
        _say_once(f"Your list of embedding models ({path}) could not be read, so it was "
                  f"left as it is: {e}")
        return [], False
    return [i for i in items if isinstance(i, dict) and i.get("id")], True


def own() -> List[Dict[str, Any]]:
    """The embedding models the writer added: ``{"id", "name", "description"}``."""
    return _load()[0]


def own_ids() -> List[str]:
    return [str(e["id"]) for e in own()]


def _write(entries: List[Dict[str, Any]]) -> None:
    path = own_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps({"version": 1, "models": entries}, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    os.replace(tmp, path)


def add_own(model_id: str, name: str = "", description: str = "") -> Dict[str, Any]:
    """Add (or rename) one; the file is written whole. ValueError when the
    file could not be read (it is never written over)."""
    from src.data.model_sources import read_address
    kind, model_id = read_address(model_id)
    if kind != "hf":
        raise ValueError("An embedding model is added by its Hugging Face id.")
    entries, readable = _load()
    if not readable:
        raise ValueError(f"{own_path()} could not be read, so it was left as it is.")
    entry = {"id": model_id, "name": (name or "").strip(),
             "description": (description or "").strip()}
    entry = {k: v for k, v in entry.items() if v or k == "id"}
    kept = [e for e in entries if e.get("id") != model_id]
    _write(kept + [entry])
    return entry


def remove_own(model_id: str) -> bool:
    entries, readable = _load()
    if not readable:
        return False
    kept = [e for e in entries if e.get("id") != model_id]
    if len(kept) == len(entries):
        return False
    _write(kept)
    return True


# ── The ones to list ───────────────────────────────────────────────────

def on_this_computer() -> List[str]:
    """Embedding models whose files are here (``meaning.local_models``)."""
    from src.ai.retrieval import meaning
    return meaning.local_models()


def listed() -> List[str]:
    """Those on this computer, then those the writer added (not here)."""
    out = list(on_this_computer())
    out += [m for m in own_ids() if m not in out]
    return out


def runnable_here() -> List[str]:
    """On this computer and run right by the loader: what the Task Routing
    row offers."""
    return [m for m in on_this_computer() if can_run(m)[0]]


# ── Downloading only what is read ──────────────────────────────────────

def files_for(model_id: str, names: Optional[Iterable[str]] = None) -> List[str]:
    """The patterns a download of an embedding model fetches: the
    settings, the tokenizer, the pooling and one copy of the weights
    (``pytorch_model.bin`` only when the repository has no safetensors;
    with no list of its files, the safetensors)."""
    weights = "model.safetensors"
    if names is not None:
        names = list(names)
        if "model.safetensors" not in names and "pytorch_model.bin" in names:
            weights = "pytorch_model.bin"
    return list(BASE_PATTERNS) + [weights]


def matches(path: str, patterns: Sequence[str]) -> bool:
    """As ``huggingface_hub`` filters a download (fnmatch on the path)."""
    return any(fnmatch(path, p) for p in patterns)


def patterns_for(model_id: str, names: Optional[Iterable[str]] = None) -> Optional[List[str]]:
    """What a download of ``model_id`` fetches: None (the whole repository,
    as before) for a writing model; :func:`files_for` for an embedding
    model. With no ``names``, the repository's file list is asked of
    Hugging Face (call it off the screen's thread; the downloader runs in
    its own process)."""
    if not is_embedding(model_id):
        return None
    if names is None:
        names = _repo_files(model_id)
    return files_for(model_id, names)


def _repo_files(model_id: str) -> Optional[List[str]]:
    """The repository's file names, asked of Hugging Face (None: no answer)."""
    try:
        from huggingface_hub import HfApi
        return list(HfApi().list_repo_files(model_id))
    except Exception as e:
        print(f"[embedding models] files of {model_id}: {e}")
        return None


def fetched(model_id: str, siblings: Sequence[Any]) -> List[Any]:
    """Of a repository's files (``model_info(...).siblings``), those a
    download fetches: all of them for a writing model."""
    names = [getattr(s, "rfilename", "") for s in siblings]
    patterns = patterns_for(model_id, names)
    if patterns is None:
        return list(siblings)
    return [s for s, n in zip(siblings, names) if matches(n, patterns)]


def not_embedding(ids: Iterable[str]) -> List[str]:
    """``ids`` without the embedding models (one read of the writer's
    list): what every list of writing models keeps (step 6)."""
    mine = set(own_ids())
    return [m for m in ids if not (m in KNOWN or m in mine or marked_on_disk(m))]


def about_kind(model_id: str, timeout: float = 8) -> str:
    """Hugging Face's word on the model: "embedding", "writing", or "" (not
    known: no answer is never "no"). Asks the network: call it off the
    screen's thread."""
    try:
        from huggingface_hub import HfApi
        tag = getattr(HfApi().model_info(model_id, timeout=timeout), "pipeline_tag", "") or ""
    except Exception as e:
        print(f"[embedding models] kind of {model_id}: {e}")
        return ""
    if tag in ("sentence-similarity", "feature-extraction"):
        return "embedding"
    return "writing" if tag else ""


def known_kind(model_id: str) -> str:
    """"embedding" when this computer can tell (its files, KNOWN, the
    writer's list), else "" (ask :func:`about_kind`)."""
    return "embedding" if is_embedding(model_id) else ""


# ── The Hub's Test ─────────────────────────────────────────────────────

SAMPLES = ("The ferryman rowed the travellers across the river at dawn.",
           "At first light the boatman carried the passengers over the water.",
           "The baker counted the loaves cooling on the shelf.")


def try_model(model_id: str, embedder: Any = None) -> Dict[str, Any]:
    """Embed the three invented sentences; never on the screen's thread
    (a model on this computer waits for the on-device lock). Returns the
    figures and a sentence saying what came back."""
    from src.ai.retrieval import meaning
    e = embedder or meaning.LocalEmbedder(model_id)
    t0 = time.perf_counter()
    try:
        first = meaning._unit(e.embed([SAMPLES[0]]))
        load_s = time.perf_counter() - t0
        t1 = time.perf_counter()
        rest = meaning._unit(e.embed(list(SAMPLES[1:])))
        query_s = (time.perf_counter() - t1) / 2
    finally:
        if embedder is None:
            try:
                e.close()                        # never left loaded
            except Exception:
                pass
    import numpy as np
    vecs = np.vstack([first, rest])
    same, other1, other2 = (float(vecs[0] @ vecs[1]), float(vecs[0] @ vecs[2]),
                            float(vecs[1] @ vecs[2]))
    nearer = same > max(other1, other2)
    words = (f"Each text became {vecs.shape[1]} numbers. The two sentences that mean the same "
             f"came out {'nearer each other' if nearer else 'no nearer each other'} "
             f"({same:.2f}) than the third ({max(other1, other2):.2f}).")
    if not nearer:
        words += " It may not suit Search by meaning."
    return {"dims": int(vecs.shape[1]), "same": same, "other": max(other1, other2),
            "nearer": nearer, "load_s": load_s, "query_s": query_s, "words": words}


def _reset_for_tests() -> None:
    _said.clear()

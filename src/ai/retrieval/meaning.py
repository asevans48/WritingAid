"""Finding by meaning, the writer's choice (piece X.7).

A question that names nobody and shares no word with its answer ("what
did they agree at the river?" against a treaty's entry) cannot be found
by words. Here the project's index is compared by meaning as well, with
an embedding model **the writer chooses** in Settings ▸ Task Routing,
**Search by meaning** (:data:`SETTING`; rule 2). It is Off until chosen,
and only a model on this computer or on the writer's own server is
offered: no online provider (the project's text would leave the
writer's machines).

* :func:`embed`: texts → unit vectors through the chosen route, in
  batches of :data:`BATCH`, one request at a time; a model on this
  computer waits for the on-device lock (M.1).
* **The store** (:func:`store_root`): the app's own data folder
  (``~/.creativeos/meaning/``), one folder per model (by a hash of its
  name) and one file per project (by a hash of its path): the vectors by
  the hash of the text embedded, so an unchanged item is never embedded
  twice. Nothing is stored in or beside a project. :func:`forget` deletes
  a model's vectors (when the writer leaves it in Settings) or one
  project's entry.
* **Private details** are taken out (``privacy.redact``) before a text is
  embedded.
* **In the background:** :func:`start` embeds the index on a thread of
  its own, never the screen's. Until it is done, and whenever the model
  does not answer, the search is by words alone, and that is said once
  (:func:`_say_once`).
* :func:`nearest`: one matrix product over the index's vectors.
* :func:`fuse`: reciprocal rank fusion (k :data:`K`) of the word order in
  use and the meaning order; :func:`join` does it for ``gather._pool``,
  putting the parts on each item (:data:`PART_KEYS`).

**The gate** (:data:`GATE_PASSED`): as X.6's, against the word order in
use (``scripts/measure_retrieval.py --meaning SPEC``). It failed with
``bge-small-en-v1.5`` (15 Dec, :data:`MEASURED`); the Settings row is
shown all the same (the writer's word, X.7b) and stays Off until chosen
(``src/ui/meaning_row.py``). Which models are embedding models, and which
the loader runs right: ``embedding_models``.

With the setting Off nothing here loads a model, imports ``torch`` or
``transformers``, or writes a file. No Qt here.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
import weakref
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

#: The setting (``~/.creativeos/config.json``): "" or absent is Off; else a
#: ``server:<url>|<model>`` spec or ``hf:<model id>`` (a model on this computer).
SETTING = "model_for_meaning"

#: The test set's verdict on finding by meaning (the gate, as X.6's). False:
#: measured on 15 Dec 2026 (X.7b's step 0) with ``BAAI/bge-small-en-v1.5``
#: and the gate failed (0.802 with words alone, 0.700 fused; the chat fell
#: 0.127). It stays the writer's choice, Off until chosen.
GATE_PASSED = False
#: True: show the Settings row even though the gate has not passed (the
#: writer's own word; question X.7 (a)). Since X.7b the row is always shown.
SHOW_ROW = True

#: What the measure found, by the setting's value: the model, overall nDCG
#: at 10 with words alone and fused with meaning, and the gate's verdict.
#: Written by a session that runs ``scripts/measure_retrieval.py --meaning``.
MEASURED: Dict[str, Dict[str, Any]] = {
    "hf:BAAI/bge-small-en-v1.5": {"model": "BAAI/bge-small-en-v1.5", "words": 0.802,
                                  "fused": 0.700, "passed": False, "date": "2026-12-15"},
}


def measured_line(spec: str) -> str:
    """What the measure found for this choice, in a sentence ("" for Off)."""
    spec = (spec or "").strip()
    if not spec:
        return ""
    got = MEASURED.get(spec)
    if not got:
        return "Not measured on the app's test set."
    words, fused = float(got["words"]), float(got["fused"])
    if fused - words > 0.005:
        return (f"On the app's test set it found more than words alone: "
                f"{words:.2f} to {fused:.2f}.")
    if words - fused > 0.005:
        return (f"On the app's test set it found less than words alone: "
                f"{words:.2f} to {fused:.2f}.")
    return "On the app's test set it found no more than words alone."

K = 60                   #: reciprocal rank fusion's constant
BATCH = 16               #: texts a request
POOL = 50                #: meaning's nearest items taken into the fusion
TEXT_CHARS = 2000        #: an item's text embedded, at most
MIN_SIMILARITY = 0.0     #: an item below this likeness is not taken from meaning
QUERY_TIMEOUT = 8.0      #: seconds a query's request may take
INDEX_TIMEOUT = 120.0    #: seconds a batch's request may take
QUIET_AFTER_FAIL = 60.0  #: seconds the search keeps to words after the model did not answer
STORE_DIR = "meaning"
VERSION = 1

#: The parts finding by meaning adds to ``Item.parts`` (only when it took part).
PART_KEYS = ("meaning", "meaning_rank", "fused")

#: When set (tests, the measure), the search waits for the index to be
#: embedded on the calling thread instead of in the background.
SYNC = False


# ── the setting ───────────────────────────────────────────────────────

def _config():
    from src.config.creativeos_config import get_creativeos_config
    return get_creativeos_config()


def store_root() -> Path:
    """The app's own data folder for the vectors (never a project's)."""
    from src.config.creativeos_config import CREATIVEOS_DIR
    return Path(CREATIVEOS_DIR) / STORE_DIR


def chosen() -> str:
    """The writer's choice ("" for Off)."""
    if _override is not None:
        return _override.name
    try:
        return str(_config().get(SETTING, "") or "").strip()
    except Exception:
        return ""


def on() -> bool:
    """True when a model is chosen for finding by meaning (cheap: reads the
    setting only)."""
    return bool(chosen())


# ── saying it once ────────────────────────────────────────────────────

_said: set = set()
_notifier: Optional[Callable[[str], None]] = None


def set_notifier(fn: Optional[Callable[[str], None]]) -> None:
    global _notifier
    _notifier = fn


def _say_once(key: str, message: str) -> None:
    if key in _said:
        return
    _said.add(key)
    print(f"[meaning] {message}")
    if _notifier is not None:
        try:
            _notifier(message)
        except Exception:
            pass


# ── the embedders ─────────────────────────────────────────────────────

class Embedder:
    """``embed(texts, query=False) -> array`` (rows: one text each)."""
    name = ""

    def embed(self, texts: Sequence[str], query: bool = False) -> np.ndarray:  # pragma: no cover
        raise NotImplementedError

    def close(self) -> None:
        pass


def _unit(rows: Any) -> np.ndarray:
    m = np.asarray(rows, dtype=np.float32)
    if m.ndim == 1:
        m = m.reshape(1, -1)
    n = np.linalg.norm(m, axis=1, keepdims=True)
    n[n == 0] = 1.0
    return m / n


def prefixes(model: str) -> Tuple[str, str]:
    """What a model of this family wants before a query and a document."""
    low = (model or "").lower()
    if "nomic" in low:
        return "search_query: ", "search_document: "
    if "e5" in low.replace("-", " ").split() or "/e5" in low or "multilingual-e5" in low:
        return "query: ", "passage: "
    if "bge" in low and "m3" not in low:
        return "Represent this sentence for searching relevant passages: ", ""
    return "", ""


class ServerEmbedder(Embedder):
    """The writer's own server's ``/v1/embeddings`` (OpenAI's shape), with
    the key the app keeps for that address."""

    def __init__(self, url: str, model: str, spec: str = ""):
        from src.ai import task_server
        self.url = task_server.address(url)
        self.model = model
        self.name = spec or task_server.spec_for(url, model)

    def embed(self, texts: Sequence[str], query: bool = False) -> np.ndarray:
        import urllib.request
        from src.ai import task_server
        q, d = prefixes(self.model)
        body = json.dumps({"model": self.model,
                           "input": [(q if query else d) + t for t in texts]}).encode("utf-8")
        req = urllib.request.Request(self.url.rstrip("/") + "/embeddings", data=body,
                                     headers={"Content-Type": "application/json"})
        key = task_server.key_for(self.url)
        if key:
            req.add_header("Authorization", "Bearer " + key)
        timeout = QUERY_TIMEOUT if query else INDEX_TIMEOUT
        with urllib.request.urlopen(req, timeout=timeout) as resp:        # noqa: S310 (the writer's server)
            data = json.loads(resp.read().decode("utf-8"))
        rows = sorted(data.get("data") or [], key=lambda r: r.get("index", 0))
        if len(rows) != len(texts):
            raise ValueError(f"the server gave {len(rows)} vectors for {len(texts)} texts")
        return _unit([r["embedding"] for r in rows])


class LocalEmbedder(Embedder):
    """A model on this computer, read with ``transformers`` from the files
    already there (never fetched), its last layer averaged. Holds the
    on-device lock while loaded; unloaded after :data:`IDLE_S` unused."""

    IDLE_S = 120.0

    def __init__(self, model_id: str, spec: str = ""):
        self.model_id = model_id
        self.name = spec or f"hf:{model_id}"
        self._model = None
        self._tok = None
        self._device = "cpu"
        self._took_lock = False
        self._cls = False
        self._timer: Optional[threading.Timer] = None
        self._lock = threading.RLock()

    def _load(self) -> None:
        if self._model is not None:
            return
        from src.ai import device_lock
        self._took_lock = not device_lock.held()
        device_lock.acquire()
        from src.utils.heavy_imports import load_quietly
        load_quietly("torch", "transformers:AutoTokenizer")
        import torch
        from transformers import AutoModel, AutoTokenizer
        self._tok = AutoTokenizer.from_pretrained(self.model_id, local_files_only=True)
        model = AutoModel.from_pretrained(self.model_id, local_files_only=True)
        self._device = "mps" if getattr(torch.backends, "mps", None) and \
            torch.backends.mps.is_available() else "cpu"
        self._model = model.to(self._device).eval()
        self._cls = self._pooling_is_cls()

    def _pooling_is_cls(self) -> bool:
        """The model's own pooling, when its files say (a sentence-embedding
        model's ``1_Pooling/config.json``): the first token's vector, or
        the average (the default)."""
        try:
            from huggingface_hub import try_to_load_from_cache
            path = try_to_load_from_cache(self.model_id, "1_Pooling/config.json")
            if isinstance(path, str) and os.path.exists(path):
                with open(path, encoding="utf-8") as fh:
                    return bool(json.load(fh).get("pooling_mode_cls_token"))
        except Exception:
            pass
        return False

    def embed(self, texts: Sequence[str], query: bool = False) -> np.ndarray:
        with self._lock:
            self._load()
            import torch
            q, d = prefixes(self.model_id)
            enc = self._tok([(q if query else d) + t for t in texts], padding=True,
                            truncation=True, max_length=512, return_tensors="pt").to(self._device)
            with torch.no_grad():
                out = self._model(**enc).last_hidden_state
            if self._cls:
                pooled = out[:, 0]
            else:
                mask = enc["attention_mask"].unsqueeze(-1).to(out.dtype)
                pooled = (out * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
            vecs = pooled.float().cpu().numpy()
            self._idle_later()
            return _unit(vecs)

    def _idle_later(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
        self._timer = threading.Timer(self.IDLE_S, self.close)
        self._timer.daemon = True
        self._timer.start()

    def close(self) -> None:
        """Unload the model, and let go of the on-device lock if this took it
        and nothing else on the device is loaded."""
        with self._lock:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            if self._model is None:
                return
            self._model = None
            self._tok = None
            try:
                import gc
                gc.collect()
                import torch
                if self._device == "mps":
                    torch.mps.empty_cache()
            except Exception:
                pass
            if self._took_lock:
                try:
                    from src.ai import device_lock, mlx_utils
                    if not mlx_utils._anything_loaded():
                        device_lock.release()
                except Exception:
                    pass
                self._took_lock = False


def hub_root() -> Path:
    """Where models already on this computer are kept (Hugging Face's cache)."""
    env = os.environ.get("HF_HUB_CACHE") or (
        os.path.join(os.environ["HF_HOME"], "hub") if os.environ.get("HF_HOME") else "")
    return Path(env) if env else Path.home() / ".cache" / "huggingface" / "hub"


def local_models() -> List[str]:
    """The embedding models already on this computer: a sentence-embedding
    model's own files mark one (``modules.json`` or
    ``config_sentence_transformers.json``). Nothing is fetched."""
    out: List[str] = []
    root = hub_root()
    try:
        folders = sorted(p for p in root.iterdir() if p.name.startswith("models--"))
    except OSError:
        return out
    for folder in folders:
        snaps = folder / "snapshots"
        try:
            found = any((s / "modules.json").exists() or
                        (s / "config_sentence_transformers.json").exists()
                        for s in snaps.iterdir())
        except OSError:
            continue
        if found:
            out.append(folder.name[len("models--"):].replace("--", "/"))
    return out


def embedder_for(spec: str) -> Optional[Embedder]:
    """The embedder for a setting's value; None for Off, an online
    provider, or a server the project may not be sent to."""
    from src.config.creativeos_config import parse_task_model_spec
    p = parse_task_model_spec(spec)
    if p.get("kind") == "server" and p.get("url") and p.get("model"):
        try:
            from src.ai import own_machines
            if not own_machines.is_home_address(p["url"]) and own_machines.kept():
                return None
        except Exception:
            pass
        return ServerEmbedder(p["url"], p["model"], spec)
    if p.get("kind") in ("hf", "local") and p.get("model_id"):
        return LocalEmbedder(p["model_id"], spec)
    return None                      # cloud, trained, mlx chat models: never


_override: Optional[Embedder] = None
_built: Dict[str, Embedder] = {}


def use(embedder: Optional[Embedder]) -> None:
    """Tests and the measure: this embedder instead of the setting's (None
    puts the setting back)."""
    global _override
    _override = embedder


def current() -> Optional[Embedder]:
    """The embedder chosen, built once per setting."""
    if _override is not None:
        return _override
    spec = chosen()
    if not spec:
        return None
    if spec not in _built:
        e = embedder_for(spec)
        if e is None:
            _say_once("route:" + spec, "The model chosen for Search by meaning cannot be used "
                      "here; the search is by words.")
            return None
        _built[spec] = e
    return _built[spec]


_one = threading.Lock()        #: one request at a time


def embed(texts: Sequence[str], embedder: Optional[Embedder] = None, query: bool = False,
          batch: Optional[int] = None, each: Optional[Callable[[int, np.ndarray], None]] = None) -> np.ndarray:
    """``texts`` as unit vectors, in batches, one request at a time.
    ``each(start, vectors)`` is called after every batch (the store is
    written as it goes, so a failure keeps what was done)."""
    e = embedder or current()
    if e is None:
        raise RuntimeError("no model is chosen for Search by meaning")
    parts = []
    batch = max(1, int(batch or BATCH))
    for i in range(0, len(texts), batch):
        chunk = list(texts[i:i + batch])
        with _one:
            vecs = _unit(e.embed(chunk, query=query))
        if vecs.shape[0] != len(chunk):
            raise ValueError("the model gave a vector count that does not match")
        if each is not None:
            each(i, vecs)
        parts.append(vecs)
    if not parts:
        return np.zeros((0, 0), dtype=np.float32)
    return np.vstack(parts)


# ── the store ─────────────────────────────────────────────────────────

def _h(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def project_key(project: Any) -> str:
    """A hash of the project's path ("" for a project not yet saved: its
    vectors are kept in memory only)."""
    p = str(getattr(project, "project_path", "") or "")
    if not p:
        return ""
    try:
        p = str(Path(p).resolve())
    except Exception:
        pass
    return _h(p)[:16]


def model_dir(model: str) -> Path:
    return store_root() / _h(model)[:16]


def store_path(model: str, pkey: str) -> Path:
    return model_dir(model) / f"{pkey}.npz"


def load_store(model: str, pkey: str) -> Dict[str, np.ndarray]:
    """The vectors kept for this model and project, by text hash. Missing:
    none. Unreadable: set aside (``safe_store``'s way; the writer is told
    once), and none."""
    if not pkey:
        return {}
    path = store_path(model, pkey)
    if not path.exists():
        return {}
    try:
        with np.load(path, allow_pickle=False) as data:
            if int(data["v"]) != VERSION or str(data["model"]) != model:
                raise ValueError("not this model's vectors")
            hashes = [str(h) for h in data["hashes"]]
            vecs = np.asarray(data["vectors"], dtype=np.float32)
        if vecs.ndim != 2 or len(hashes) != vecs.shape[0]:
            raise ValueError("the vectors do not match their hashes")
        return {h: vecs[i] for i, h in enumerate(hashes)}
    except Exception as e:
        from src.data import safe_store
        safe_store._set_aside(path, e)
        return {}


def save_store(model: str, pkey: str, vectors: Dict[str, np.ndarray]) -> bool:
    """Write the vectors safely (a temporary file swapped in)."""
    if not pkey or not vectors:
        return False
    path = store_path(model, pkey)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        hashes = sorted(vectors)
        mat = np.vstack([vectors[h] for h in hashes]).astype(np.float32)
        tmp = path.with_name(path.name + f".tmp-{os.getpid()}-{threading.get_ident()}.npz")
        np.savez(tmp, v=np.int64(VERSION), model=np.str_(model), hashes=np.array(hashes),
                 vectors=mat)
        os.replace(tmp, path)
        return True
    except Exception as e:
        print(f"[meaning] the vectors could not be kept: {e}")
        return False


def forget(model: Optional[str] = None, project: Any = None) -> bool:
    """Delete what was kept: a model's vectors for every project, one
    project's entry for every model, or both together. True when
    something went."""
    import shutil
    root = store_root()
    gone = False
    dirs = [model_dir(model)] if model else (
        [p for p in root.iterdir() if p.is_dir()] if root.exists() else [])
    pkey = project_key(project) if project is not None else ""
    for d in dirs:
        if not d.exists():
            continue
        if project is None:
            shutil.rmtree(d, ignore_errors=True)
            gone = True
        elif pkey:
            f = d / f"{pkey}.npz"
            if f.exists():
                f.unlink()
                gone = True
    for spec in [s for s in _built if project is None and (model is None or s == model)]:
        try:
            _built.pop(spec).close()
        except Exception:
            pass
    with _state_lock:
        for rag in list(_indexes):
            idx = getattr(rag, "_x7_meaning", None)
            if idx is not None and (model is None or idx.model == model):
                try:
                    del rag._x7_meaning
                except Exception:
                    pass
    return gone


# ── the index ─────────────────────────────────────────────────────────

@dataclass
class MeaningIndex:
    model: str
    pkey: str
    vectors: Dict[str, np.ndarray] = field(default_factory=dict)  #: text hash → vector
    signature: Any = None
    cids: List[str] = field(default_factory=list)                #: rows of ``matrix``
    hash_of: Dict[str, str] = field(default_factory=dict)        #: chunk id → text hash
    matrix: Optional[np.ndarray] = None
    ready: bool = False
    failed_at: float = 0.0
    embedded: int = 0           #: texts embedded by this index (the rest came from the store)
    thread: Optional[threading.Thread] = None


_state_lock = threading.RLock()
_indexes: "weakref.WeakSet" = weakref.WeakSet()   #: rags with a meaning index (for forget)
_queries: Dict[Tuple[str, str], np.ndarray] = {}
QUERIES_KEPT = 64


def _texts(rag: Any, project: Any) -> Dict[str, Tuple[str, str]]:
    """chunk id → (hash, text to embed): the item's name and its text,
    private details out."""
    from src.ai import privacy
    from src.ai.retrieval import rank
    private = privacy.terms(project) if project is not None else []
    out: Dict[str, Tuple[str, str]] = {}
    for cid, c in list(rag.search_engine.tfidf_index.documents.items()):
        text = ((c.source_name or "") + "\n" + rank._body(c.content or "")).strip()
        text = privacy.redact(text, private)[:TEXT_CHARS]
        if text:
            out[cid] = (_h(text), text)
    return out


def _project_of(rag: Any) -> Any:
    return getattr(rag, "project", None)


def _index_of(rag: Any, model: str, project: Any) -> MeaningIndex:
    idx: Optional[MeaningIndex] = getattr(rag, "_x7_meaning", None)
    pkey = project_key(project)
    if idx is None or idx.model != model or idx.pkey != pkey:
        idx = MeaningIndex(model=model, pkey=pkey, vectors=load_store(model, pkey))
        rag._x7_meaning = idx
        try:
            _indexes.add(rag)
        except TypeError:
            pass
    return idx


def build(rag: Any, project: Any = None, embedder: Optional[Embedder] = None) -> bool:
    """Embed every item of ``rag`` not yet embedded for the chosen model, on
    this thread; keep the vectors as it goes. True when the index is ready.
    A failure leaves the store as it was after the last whole batch and the
    search on words."""
    from src.ai.retrieval import index as ix, rank
    e = embedder or current()
    if e is None:
        return False
    project = project if project is not None else _project_of(rag)
    with _state_lock:
        idx = _index_of(rag, e.name, project)
    try:
        if not getattr(rag, "_indexed", True):
            with ix.lock(project):
                rag.rebuild_index()
        with ix.lock(project):
            sig = rank._signature(rag)
            texts = _texts(rag, project)
    except Exception as ex:
        print(f"[meaning] the index could not be read: {ex}")
        return False
    missing = sorted({h: t for h, t in texts.values() if h not in idx.vectors}.items())
    if missing:
        def keep(start: int, vecs: np.ndarray) -> None:
            for j, row in enumerate(vecs):
                idx.vectors[missing[start + j][0]] = row
            idx.embedded += len(vecs)
            save_store(idx.model, idx.pkey, idx.vectors)
        try:
            embed([t for _h_, t in missing], e, each=keep)
        except Exception as ex:
            idx.failed_at = time.monotonic()
            idx.ready = False
            _say_once("index:" + e.name, f"The model for Search by meaning did not answer "
                      f"({str(ex)[:120]}); the search is by words until it does.")
            return False
    cids = [cid for cid in texts if texts[cid][0] in idx.vectors]
    mat = np.vstack([idx.vectors[texts[c][0]] for c in cids]) if cids else \
        np.zeros((0, 1), dtype=np.float32)
    with _state_lock:
        idx.cids, idx.matrix, idx.signature = cids, mat, sig
        idx.hash_of = {c: texts[c][0] for c in cids}
        idx.ready = True
        idx.failed_at = 0.0
    return True


def start(rag: Any, project: Any = None) -> Optional[threading.Thread]:
    """Embed the index in the background (never the screen's thread); does
    nothing when it is already being done or the setting is Off."""
    e = current()
    if e is None:
        return None
    project = project if project is not None else _project_of(rag)
    with _state_lock:
        idx = _index_of(rag, e.name, project)
        if idx.thread is not None and idx.thread.is_alive():
            return idx.thread
        if idx.failed_at and time.monotonic() - idx.failed_at < QUIET_AFTER_FAIL:
            return None
        t = threading.Thread(target=build, args=(rag, project, e), daemon=True,
                             name="meaning-index")
        idx.thread = t
    t.start()
    return t


def wait(rag: Any, timeout: Optional[float] = None) -> bool:
    """Wait for ``rag``'s background embedding (tests, the measure)."""
    idx = getattr(rag, "_x7_meaning", None)
    t = getattr(idx, "thread", None)
    if t is not None:
        t.join(timeout)
    return bool(idx is not None and idx.ready)


def ready(rag: Any) -> Optional[MeaningIndex]:
    """The meaning index when it is ready for ``rag`` as it is now; else
    None, and its embedding is started (in the background, or here with
    :data:`SYNC`)."""
    from src.ai.retrieval import rank
    e = current()
    if e is None:
        return None
    idx: Optional[MeaningIndex] = getattr(rag, "_x7_meaning", None)
    try:
        sig = rank._signature(rag)
    except Exception:
        return None
    if idx is not None and idx.model == e.name and idx.ready and idx.signature == sig:
        return idx
    if idx is not None and idx.failed_at and time.monotonic() - idx.failed_at < QUIET_AFTER_FAIL:
        return None
    if SYNC:
        return getattr(rag, "_x7_meaning", None) if build(rag, None, e) else None
    start(rag)
    return None


def query_vector(text: str, e: Optional[Embedder] = None) -> Optional[np.ndarray]:
    e = e or current()
    if e is None or not (text or "").strip():
        return None
    key = (e.name, text)
    got = _queries.get(key)
    if got is not None:
        return got
    try:
        vec = embed([text], e, query=True)[0]
    except Exception as ex:
        _say_once("query:" + e.name, f"The model for Search by meaning did not answer "
                  f"({str(ex)[:120]}); the search is by words until it does.")
        return None
    if len(_queries) >= QUERIES_KEPT:
        _queries.clear()
    _queries[key] = vec
    return vec


def nearest(idx: MeaningIndex, qvec: np.ndarray, k: int = POOL,
            allow: Optional[Callable[[str], bool]] = None) -> List[Tuple[str, float]]:
    """The ``k`` items nearest ``qvec`` by meaning: (chunk id, likeness),
    best first. One matrix product."""
    if idx.matrix is None or not len(idx.cids) or qvec is None or \
            idx.matrix.shape[1] != qvec.shape[0]:
        return []
    sims = idx.matrix @ qvec.astype(np.float32)
    order = np.argsort(-sims, kind="stable")
    out: List[Tuple[str, float]] = []
    for i in order:
        cid = idx.cids[int(i)]
        s = float(sims[int(i)])
        if s < MIN_SIMILARITY:
            break
        if allow is not None and not allow(cid):
            continue
        out.append((cid, s))
        if len(out) >= k:
            break
    return out


def fuse(words: Sequence[str], meaning: Sequence[str], k: int = K
         ) -> List[Tuple[str, float, int, int]]:
    """Reciprocal rank fusion: each id's ``1/(k + its words rank) + 1/(k +
    its meaning rank)`` (a list it is not in adds nothing). Returns (id,
    fused, words rank, meaning rank), best first; ranks from 1, 0 when
    absent. Ties keep the word order, then the meaning order."""
    wr = {i: n for n, i in enumerate(dict.fromkeys(words), 1)}
    mr = {i: n for n, i in enumerate(dict.fromkeys(meaning), 1)}
    ids = list(wr) + [i for i in mr if i not in wr]
    scored = []
    for pos, i in enumerate(ids):
        f = (1.0 / (k + wr[i]) if i in wr else 0.0) + (1.0 / (k + mr[i]) if i in mr else 0.0)
        scored.append((i, f, wr.get(i, 0), mr.get(i, 0), pos))
    scored.sort(key=lambda x: (-x[1], x[4]))
    return [(i, f, w, m) for i, f, w, m, _p in scored]


def join(rag: Any, query_text: str, kinds: Optional[Sequence[str]], results: List[Any],
         parts: Dict[str, Dict[str, float]]) -> List[Any]:
    """The word order ``results`` (``ContextResult``s, best first) fused with
    the meaning order; ``parts`` (by item id) gains :data:`PART_KEYS`.
    The word order unchanged whenever meaning cannot take part."""
    idx = ready(rag)
    if idx is None:
        return results
    from src.ai import privacy
    project = _project_of(rag)
    qvec = query_vector(privacy.redact(query_text, privacy.terms(project)) if project is not None
                        else query_text)
    if qvec is None:
        if idx is not None:
            idx.failed_at = time.monotonic()
        return results
    docs = rag.search_engine.tfidf_index.documents
    kind_set = set(kinds) if kinds is not None else None
    scopes = getattr(getattr(rag, "_scope_override", None), "scopes",
                     getattr(rag, "chapter_scope_filter", None))

    def allow(cid: str) -> bool:
        c = docs.get(cid)
        if c is None or (kind_set is not None and c.source_type not in kind_set):
            return False
        if scopes is not None:
            try:
                return bool(rag._in_scope(c.metadata, scopes))
            except Exception:
                return True
        return True

    near = nearest(idx, qvec, POOL, allow)
    if not near:
        return results
    from src.ai.enhanced_rag import ContextResult
    from src.ai.retrieval import rank
    by_id: Dict[str, Any] = {}
    for r in results:
        by_id.setdefault(f"{r.source_type}:{r.source_id}", r)
    words_ids = list(by_id)
    sim_of: Dict[str, float] = {}
    meaning_ids: List[str] = []
    for cid, s in near:
        c = docs[cid]
        iid = f"{c.source_type}:{c.source_id}"
        if iid in sim_of:
            continue
        sim_of[iid] = s
        meaning_ids.append(iid)
        if iid not in by_id:
            by_id[iid] = ContextResult(content=c.content, source_type=c.source_type,
                                       source_name=c.source_name, relevance_score=0.0,
                                       matched_terms=[], match_type="meaning",
                                       metadata=c.metadata, source_id=c.source_id)
    fused = fuse(words_ids, meaning_ids)
    best = 2.0 / (K + 1)
    out = []
    for iid, f, w, m in fused:
        r = by_id[iid]
        p = parts.get(iid)
        if p is None:                      # found by meaning alone: no word part
            p = parts[iid] = {k: 0.0 for k in rank.PART_KEYS + ("score",)}
        p["meaning"] = round(sim_of.get(iid, 0.0), 6)
        p["meaning_rank"] = m
        p["fused"] = round(f, 6)
        r.relevance_score = round(f / best, 6)
        out.append(r)
    return out


def _reset_for_tests() -> None:
    """Forget every index, query and override (tests)."""
    global _override
    with _state_lock:
        for rag in list(_indexes):
            idx = getattr(rag, "_x7_meaning", None)
            t = getattr(idx, "thread", None)
            if t is not None:
                t.join(10)
        _indexes.clear()
    for e in list(_built.values()):
        try:
            e.close()
        except Exception:
            pass
    _built.clear()
    _queries.clear()
    _said.clear()
    _override = None

"""The search's index kept between runs (piece SP.16; speed.md, *Work kept*).

Each time a project opened, every passage of it was counted again: its words
(``TFIDFIndex.idf_steps``) and the names found in it
(``KnowledgeGraph.cooccurrence_steps``). Since SP.10 an edit counts only the
passages that changed, but only within one run. Here what was worked out for
each passage is kept through ``src/data/kept_work.py``, by a hash of the
passage's text, so that the next run counts only the passages that changed.

* **What is kept for a passage:** its words with each one's share (the
  ``_compute_tf`` of its text), and the names found in it with a hash of the
  list of names they were looked for among (a name added or changed: found
  again for every passage, the words not). No sentence, no order: the
  writer's own words with a number each, in the app's folder, never the
  project's (the writer's yes to SP.13 (b), 20 Dec).
* **Private passages are never kept:** one that holds any of the project's
  private values (``privacy.terms``) is counted afresh every time, and a
  passage made private after it was kept is gone from the file the next
  time it is written.
* **Used passage by passage,** and only where the passage's own hash is the
  same. Everything made from the counts (each word's weight, the names'
  scores, the scoring's tables) is made as before.
* **Sixteen small files** for a project, by the first letter of each
  passage's hash, so that no file is large: each is read in a turn of the
  index's own (``load_steps``), and written in a quiet turn, only when what
  it holds has changed.
* **Read and written through ``kept_work``:** in the app's folder, found by
  the code that made it, off when the store is off, within the machine's
  room. Search by meaning keeps its own vectors (``meaning``): not here.

No Qt here.
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, Iterator, List, Optional, Tuple

from src.data import kept_work

KIND = kept_work.Kind("index", (
    "ai/semantic_search.py", "ai/knowledge_graph.py", "ai/enhanced_rag.py",
    "ai/retrieval/later.py", "ai/retrieval/kept_index.py", "ai/privacy.py",
))
SHARDS = "0123456789abcdef"
KEPT = "_kept_index"            # where a rag keeps what was read for it

# For the tests: how many passages were taken from what was kept, and how many
# were counted afresh, since the last ``counts.clear()``.
counts: Dict[str, int] = {"words_kept": 0, "words_counted": 0, "names_kept": 0,
                          "names_counted": 0}


def text_hash(text: str) -> str:
    return hashlib.sha1((text or "").encode("utf-8")).hexdigest()[:24]


def names_hash(looked_for: Tuple[str, ...]) -> str:
    return hashlib.sha1("\n".join(looked_for).encode("utf-8")).hexdigest()[:16]


class Kept:
    """What was read for one index: words and names by a passage's hash, and
    which hashes each file held (so a file is written only when that
    changes)."""

    def __init__(self) -> None:
        self.words: Dict[str, Any] = {}
        self.names: Dict[str, Tuple[str, Any]] = {}      # hash → (names' hash, names)
        self.held: Dict[str, Tuple[frozenset, frozenset]] = {}
        self.hashes: Dict[str, str] = {}                 # text → its hash, worked out once

    def hash_of(self, text: str) -> str:
        h = self.hashes.get(text)
        if h is None:
            if len(self.hashes) > 50000:
                self.hashes.clear()
            h = self.hashes[text] = text_hash(text)
        return h


def _of(owner: Any) -> Optional[Kept]:
    return getattr(owner, KEPT, None)


# ── Reading, in the index's first turns ────────────────────────────────

STEP_PASSAGES = 200             # passages' records read in one step of the build


def load_steps(rag: Any, project: Any) -> Iterator[None]:
    """The kept files read, a step for every few hundred passages read (a
    file read and found empty or missing takes no step of its own, so a
    project with nothing kept builds in the steps it took before); then the
    index's own parts are told where to look."""
    kept = Kept()
    since = 0
    for shard in SHARDS:
        got = kept_work.get(project, KIND, ["shard", shard]) if project is not None else None
        words_held, names_held = set(), set()
        if isinstance(got, dict) and isinstance(got.get("p"), dict):
            for h, rec in got["p"].items():
                if not isinstance(rec, dict):
                    continue
                w = rec.get("w")
                if isinstance(w, dict):
                    kept.words[h] = w
                    words_held.add(h)
                n, nf = rec.get("n"), rec.get("nf")
                if isinstance(n, list) and isinstance(nf, str):
                    kept.names[h] = (nf, n)
                    names_held.add((h, nf))
        kept.held[shard] = (frozenset(words_held), frozenset(names_held))
        since += len(words_held)
        if since >= STEP_PASSAGES:
            since = 0
            yield
    setattr(rag, KEPT, kept)
    engine = getattr(rag, "search_engine", None)
    if engine is not None:
        setattr(engine.tfidf_index, KEPT, kept)
    graph = getattr(rag, "knowledge_graph", None)
    if graph is not None:
        setattr(graph, KEPT, kept)


# ── Asked by the index's parts ─────────────────────────────────────────

def words_for(tfidf: Any, text: str) -> Optional[Dict[str, float]]:
    """A passage's words with their shares, kept from an earlier run, or
    None (then they are counted, as before)."""
    kept = _of(tfidf)
    if kept is None or not kept.words:
        counts["words_counted"] += 1
        return None
    w = kept.words.get(kept.hash_of(text))
    if w is None:
        counts["words_counted"] += 1
        return None
    counts["words_kept"] += 1
    return dict(w)


def names_for(graph: Any, text: str, looked_for: Tuple[str, ...],
              stamp: List[Optional[str]]) -> Optional[Tuple[str, ...]]:
    """The names found in a passage, kept from an earlier run for this same
    list of names, or None (then they are looked for, as before). ``stamp``
    holds the list's hash once worked out, so it is worked out once."""
    kept = _of(graph)
    if kept is None or not kept.names:
        counts["names_counted"] += 1
        return None
    if not stamp:
        stamp.append(names_hash(looked_for))
    got = kept.names.get(kept.hash_of(text))
    if got is None or got[0] != stamp[0]:
        counts["names_counted"] += 1
        return None
    counts["names_kept"] += 1
    return tuple(got[1])


# ── Keeping, in quiet turns ────────────────────────────────────────────

def keep(project: Any, rag: Any) -> None:
    """What the finished index counted is kept, file by file, each in a
    quiet turn and only when what it would hold has changed. Asked on the
    window's own thread when the index is ready, and after a refresh."""
    if project is None or rag is None or kept_work.off():
        return
    try:
        tfidf = rag.search_engine.tfidf_index
        graph = rag.knowledge_graph
    except AttributeError:
        return
    kept = _of(rag)
    if kept is None:
        kept = Kept()
        setattr(rag, KEPT, kept)
    from src.ai import privacy
    private = privacy.terms(project)
    makers = [(shard, _maker(tfidf, graph, kept, shard, private)) for shard in SHARDS]

    def one(i: int) -> None:
        """Each file in a quiet turn of its own: the next is asked for only
        once this one has been made (16 at once were one pause of 65 ms)."""
        if i >= len(makers):
            return
        shard, make = makers[i]

        def made() -> Optional[Dict[str, Any]]:
            try:
                return make()
            finally:
                one(i + 1)
        kept_work.later(project, KIND, ["shard", shard], made)
    one(0)


def _records(tfidf: Any, graph: Any, kept: Kept, shard: str, private: List[str]
             ) -> Dict[str, Dict[str, Any]]:
    from src.ai import privacy
    names_for_, found = getattr(graph, "_names_found", (None, {}))
    nf = names_hash(names_for_) if names_for_ else None
    out: Dict[str, Dict[str, Any]] = {}
    for _doc, (text, words) in list((getattr(tfidf, "_counted", {}) or {}).items()):
        h = kept.hash_of(text)
        if h[0] != shard:
            continue
        if private and privacy.carries(text, private):
            continue                                 # never kept: counted afresh each time
        rec: Dict[str, Any] = {"w": dict(words)}
        names = found.get(text) if isinstance(found, dict) else None
        if names is not None and nf is not None:
            rec["n"], rec["nf"] = sorted(names), nf
        out[h] = rec
    return out


def _maker(tfidf: Any, graph: Any, kept: Kept, shard: str, private: List[str]):
    """What one file is to hold, or None when it holds that already."""
    def make() -> Optional[Dict[str, Any]]:
        records = _records(tfidf, graph, kept, shard, private)
        held = _held(records)
        if held == kept.held.get(shard, (frozenset(), frozenset())):
            return None
        kept.held[shard] = held
        return {"p": records}
    return make


def _held(records: Dict[str, Dict[str, Any]]) -> Tuple[frozenset, frozenset]:
    return (frozenset(records),
            frozenset((h, r["nf"]) for h, r in records.items() if "nf" in r))

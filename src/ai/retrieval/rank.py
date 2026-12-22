"""The search's scoring with no model (piece X.6, finding S9).

Today's search scores by plain TF-IDF (``semantic_search.TFIDFIndex``):
"ruling" does not find "rules", a character's other name finds nothing,
a match in an item's name counts no more than one in its text, and five
pieces of one chapter can fill the list. Here, with no model and nothing
new installed:

1. **Words** (:func:`words`): lower case, the TF-IDF index's stop list,
   numbers kept, each word reduced to its stem (NLTK's Snowball stemmer,
   which needs no download; a short suffix stripper when it does not
   load). An item has two fields: its **name** (with the other names it
   goes by) and its **text**.
2. **BM25** (k1 :data:`K1`, b :data:`B`) over the two fields, a word in
   the name counted :data:`NAME_WEIGHT` times (one field of
   3 × name + text, as BM25F does).
3. **Names:** the query's names (``Query.names``, full names) match an
   item by any of its other names; the item *named* by one gets
   :data:`NAME_EXACT`, an item whose text names one gets
   :data:`NAME_MENTION` (a possessive or plural still matches).
4. **A prior by kind for each task** (:data:`PRIORS`), set by hand from
   X.2's failures: a multiplier between 0.5 and 1.5.
5. **Nearness in the story** for chapter text when the task has a place
   in the story: up to :data:`NEAR_MAX` for the piece nearest it.
6. **Variety:** maximal marginal relevance (λ :data:`LAMBDA`) over the
   first :data:`MMR_TOP`, so one chapter's pieces do not crowd out the
   rest.

**The score**, between 0 and 1, and its parts (each a short key that
X.5's log keeps and X.8 learns from)::

    bm25    the item's BM25 over the best item's for this query (0 to 1)
    name    NAME_EXACT, NAME_MENTION or 0
    kind    the task's prior for the item's kind (0.5 to 1.5)
    near    1 to NEAR_MAX (1 for anything that is not chapter text)
    score = (W_BM25 · bm25 + W_NAME · name) · kind · near / (KIND_MAX · NEAR_MAX)
    variety_rank   the item's place after the pass for variety (1 = first)

**The gate.** :data:`ON` is True only when the test set said so
(:func:`gate`: nDCG at 10 up by at least 0.03 overall, down by no more
than 0.02 for any task, and no ``never`` item given). With ``ON`` False
the order is today's, but every item still carries these parts.

No Qt here. NumPy is not needed.
"""

from __future__ import annotations

import math
import re
import threading
from collections import Counter
from dataclasses import dataclass, field
from typing import (Any, Callable, Dict, FrozenSet, Iterator, List, Mapping, Optional, Sequence,
                    Tuple)

from src.ai.retrieval import stemmer

#: The gate (see :func:`gate`). True: the search's order is this module's.
#: False gives X.4's TF-IDF order: for comparison only (X.14), it stays
#: True in the app (``scripts/measure_retrieval.py --rank off``).
ON = True

K1 = 1.2
B = 0.75
NAME_WEIGHT = 3            #: a word in an item's name counts this many times
NAME_EXACT = 1.0           #: the item is named by one of the query's names
NAME_MENTION = 0.5         #: the item's text names one of the query's names
W_BM25 = 0.6
W_NAME = 0.4
NEAR_MAX = 1.1
KIND_MIN, KIND_MAX = 0.5, 1.5
LAMBDA = 0.7
MMR_TOP = 30
LIKES_KEPT = 200_000      #: likenesses kept between searches, at most
NEIGHBOUR_MIN = 0.15        #: a graph neighbour passes at this score on X.6's scale (today's 0.05 on TF-IDF's; see the Outcome)

#: The parts of a score, as :class:`Scored.parts` and ``Item.parts`` hold them.
PART_KEYS = ("bm25", "name", "kind", "near", "variety_rank")

#: A prior by kind for each task (a kind not named is 1.0), set by hand
#: from X.2's failures (its Outcome, "The cases today's search still
#: fails"). Each is between KIND_MIN and KIND_MAX.
_WORLD = ("place", "faction", "culture", "technology", "historical_event", "flora", "fauna",
          "myth", "star_system", "military", "economy", "political_system")
PRIORS: Dict[str, Dict[str, float]] = {
    # A world word or a passage's world context wants the world's cards,
    # not plans and plot lines that share its words.
    "world_word": {**{k: 1.3 for k in _WORLD}, "character": 1.2,
                   "chapter_planning": 0.7, "plot_event": 0.8, "themes": 0.6},
    "rephrase": {**{k: 1.2 for k in _WORLD}, "character": 1.1,
                 "chapter_planning": 0.7, "themes": 0.6},
    # Strengthen wants what *else* the project says about an element: the
    # scenes and other cards that name it, more than its siblings.
    "strengthen": {"chapter_content": 1.3, "character": 1.2, "themes": 0.6},
    "enrich": {"chapter_content": 1.3, "character": 1.2, "themes": 0.6},
    # The chat: a short item ("Story Themes") must not head every list.
    "chat": {"themes": 0.6, "chapter_planning": 0.9},
    "lookup": {"themes": 0.6},
}

_STOP = frozenset({
    'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had',
    'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'shall',
    'can', 'need', 'dare', 'ought', 'used', 'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by',
    'from', 'as', 'into', 'through', 'during', 'before', 'after', 'above', 'below', 'between',
    'under', 'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how',
    'all', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only',
    'own', 'same', 'so', 'than', 'too', 'very', 'just', 'and', 'but', 'if', 'or', 'because',
    'until', 'while', 'this', 'that', 'these', 'those', 'it', 'its'})   # TFIDFIndex's list
_TOKEN = re.compile(r"[a-z0-9]+")


# ── words ─────────────────────────────────────────────────────────────

_SUFFIXES = ("ational", "ization", "fulness", "iveness", "ations", "nesses", "ments", "ingly",
             "ation", "ings", "ness", "ment", "edly", "ies", "ing", "ers", "est", "ed",
             "er", "ly", "s")


def suffix_stem(word: str) -> str:
    """A plain suffix stripper, for when NLTK's stemmer does not load.
    A final "e" goes too, so "rules" and "ruling" meet at "rul"."""
    if len(word) <= 4 or word.isdigit():
        return word
    stem = word
    for suf in _SUFFIXES:
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            stem = word[:-len(suf)]
            if suf == "ies":
                stem += "y"
            elif suf in ("ing", "ed", "er", "est") and len(stem) > 3 and stem[-1] == stem[-2]:
                stem = stem[:-1]                  # "running" → "run"
            break
    return stem[:-1] if len(stem) > 3 and stem.endswith("e") else stem


_stem_fn = stemmer.load() or suffix_stem
_stems: Dict[str, str] = {}


def stem(word: str) -> str:
    s = _stems.get(word)
    if s is None:
        s = word if word.isdigit() else _stem_fn(word)
        _stems[word] = s
    return s


def words(text: str) -> List[str]:
    """``text``'s words as the scoring counts them: lower case, no stop
    words, stems, numbers kept."""
    out = []
    for t in _TOKEN.findall((text or "").lower()):
        if t in _STOP or (len(t) <= 2 and not t.isdigit()):
            continue
        out.append(stem(t))
    return out


def _fold_name(name: str) -> str:
    n = " ".join(_TOKEN.findall((name or "").lower()))
    return n[4:] if n.startswith("the ") else n


# ── the index ─────────────────────────────────────────────────────────

@dataclass
class _Doc:
    id: str                  #: ``kind:source id``
    kind: str
    tf: Dict[str, float]     #: 3 × name + text
    length: float
    norm: float              #: the length of ``tf`` as a vector (for likeness)
    text_folded: str         #: lower-case words, space-separated (a name's mention, as a phrase)
    names: FrozenSet[str]    #: its name and other names, folded


@dataclass
class Index:
    """BM25 over every item of a ``rag``'s index, with the project's
    names; built when the index's text changes (each item's words kept by
    its text's hash, so a refresh re-reads only what changed)."""
    docs: Dict[str, _Doc] = field(default_factory=dict)       #: chunk id → doc
    df: Dict[str, int] = field(default_factory=dict)
    postings: Dict[str, List[str]] = field(default_factory=dict)
    named: Dict[str, List[str]] = field(default_factory=dict)  #: folded name → chunk ids it names
    table: Dict[str, List[str]] = field(default_factory=dict)  #: folded full name → its names, folded
    avg_len: float = 1.0
    signature: Any = None
    by_hash: Dict[Tuple[str, str, str], _Doc] = field(default_factory=dict)
    likes: Dict[Tuple[str, str], float] = field(default_factory=dict)   #: likeness, kept
    ahead: bool = False      #: made before anyone asked (``later``): the names are read again then

    def idf(self, term: str) -> float:
        n = len(self.docs)
        d = self.df.get(term, 0)
        return math.log(1.0 + (n - d + 0.5) / (d + 0.5))

    def variants(self, name: str) -> List[str]:
        """A query name's names, folded (itself first)."""
        folded = _fold_name(name)
        out = [folded] if folded else []
        for v in self.table.get(folded, ()):
            if v and v not in out:
                out.append(v)
        return out


_lock = threading.RLock()


def _signature(rag: Any) -> Any:
    eng = rag.search_engine
    return (len(eng.tfidf_index.documents), hash(frozenset(eng._document_hashes.items())))


def _body(content: str) -> str:
    first, _, rest = (content or "").partition("\n")
    return rest if rest.strip() and first.rstrip().endswith(":") else content


def name_table(project: Any) -> Dict[str, List[str]]:
    """Each named thing's folded full name → every name it goes by,
    folded (``query._name_table``: ``canon_index``'s other names)."""
    from src.ai.retrieval.query import _name_table
    out: Dict[str, List[str]] = {}
    for full, variants in _name_table(project).items():
        names = [_fold_name(full)] + [_fold_name(v) for v in variants]
        out[_fold_name(full)] = [n for n in dict.fromkeys(names) if n]
    return out


def index_of(rag: Any) -> Index:
    """The BM25 index of ``rag``, built or brought up to date. A
    character's other names live in their card's notes and a world
    element's in its card, so the names are read again whenever the
    index's text changes."""
    with _lock:
        if not getattr(rag, "_indexed", True):
            rag.rebuild_index()
        sig = _signature(rag)
        idx: Optional[Index] = getattr(rag, "_x6_rank_index", None)
        if idx is not None and idx.signature == sig and not idx.ahead:
            return idx
        table = name_table(getattr(rag, "project", None))
        same_names = idx is not None and idx.table == table
        kept = idx.by_hash if same_names else {}
        if same_names and idx.signature == sig:        # made ahead, and nothing has changed since
            idx.ahead = False
            return idx
        idx = Index(signature=sig, table=table)
        for _ in _fill(rag, idx, kept):
            pass
        try:
            rag._x6_rank_index = idx
        except Exception:
            pass
        return idx


def ahead(rag: Any) -> Iterator[None]:
    """:func:`index_of`'s tables, made an item at a time before anyone has
    asked (SP.10, 6: in the index's own turns, ``later``; ``rag`` is still only
    that build's). Not answered from before the last step."""
    idx = Index(signature=_signature(rag), table=name_table(getattr(rag, "project", None)), ahead=True)
    yield
    yield from _fill(rag, idx, {})
    rag._x6_rank_index = idx


def _fill(rag: Any, idx: Index, kept: Mapping[Tuple[str, str, str], _Doc]) -> Iterator[None]:
    hashes = rag.search_engine._document_hashes
    for cid, chunk in rag.search_engine.tfidf_index.documents.items():
        key = (cid, hashes.get(cid, ""), chunk.source_name or "")
        doc = kept.get(key)
        if doc is None:
            doc = _make_doc(chunk, idx.table)
            yield
        idx.by_hash[key] = doc
        idx.docs[cid] = doc
    total = 0.0
    for cid, doc in idx.docs.items():
        total += doc.length
        for t in doc.tf:
            idx.df[t] = idx.df.get(t, 0) + 1
            idx.postings.setdefault(t, []).append(cid)
        for n in doc.names:
            idx.named.setdefault(n, []).append(cid)
        yield
    idx.avg_len = total / max(1, len(idx.docs))


def _make_doc(chunk: Any, table: Mapping[str, List[str]]) -> _Doc:
    name = chunk.source_name or ""
    own = _fold_name(name)
    names = [own] + list(table.get(own, ()))
    name_words = words(" ".join(dict.fromkeys(names)))
    text_words = words(_body(chunk.content or ""))
    tf: Dict[str, float] = {}
    for t, c in Counter(name_words).items():
        tf[t] = tf.get(t, 0.0) + NAME_WEIGHT * c
    for t, c in Counter(text_words).items():
        tf[t] = tf.get(t, 0.0) + c
    return _Doc(id=f"{chunk.source_type}:{chunk.source_id}", kind=chunk.source_type, tf=tf,
                length=float(NAME_WEIGHT * len(name_words) + len(text_words)),
                norm=math.sqrt(sum(v * v for v in tf.values())),
                text_folded=" " + " ".join(_TOKEN.findall((chunk.content or "").lower())) + " ",
                names=frozenset(n for n in names if n))


# ── scoring ───────────────────────────────────────────────────────────

def bm25(idx: Index, cid: str, q_terms: Mapping[str, int]) -> float:
    """The item's BM25 for the query's words (each counted as often as
    the query says it)."""
    doc = idx.docs.get(cid)
    if doc is None:
        return 0.0
    norm = K1 * (1 - B + B * doc.length / (idx.avg_len or 1.0))
    s = 0.0
    for t, qc in q_terms.items():
        f = doc.tf.get(t, 0.0)
        if f:
            s += qc * idx.idf(t) * f * (K1 + 1) / (f + norm)
    return s


def name_part(idx: Index, cid: str, q_names: Sequence[str]) -> float:
    """NAME_EXACT when the item is named by one of ``q_names`` (by any of
    their names), NAME_MENTION when its text names one (a possessive or
    a plural still matches), else 0."""
    doc = idx.docs.get(cid)
    if doc is None:
        return 0.0
    best = 0.0
    for qn in q_names:
        variants = idx.variants(qn)
        if doc.names & set(variants):
            return NAME_EXACT
        if best:
            continue
        for v in variants:
            if len(v) >= 3 and (f" {v} " in doc.text_folded or f" {v}s " in doc.text_folded):
                best = NAME_MENTION       # "Isolde's" folds to "isolde s"; "pilots" to "pilots"
                break
    return best


def _named_candidates(idx: Index, q_names: Sequence[str]) -> set:
    """The items a query name can reach: those it names, and those whose
    words hold every word of one of its names."""
    out: set = set()
    for qn in q_names:
        for v in idx.variants(qn):
            out.update(idx.named.get(v, ()))
            ws = words(v)
            if not ws:
                continue
            lists = sorted((idx.postings.get(w, []) for w in ws), key=len)
            if not lists[0]:
                continue
            common = set(lists[0])
            for other in lists[1:]:
                common &= set(other)
            out.update(common)
    return out


def prior(task: str, kind: str) -> float:
    v = PRIORS.get(task, {}).get(kind, 1.0)
    return max(KIND_MIN, min(KIND_MAX, v))


def nearness(meta: Mapping[str, Any], at: Optional[Tuple[str, int]],
             pos: Mapping[str, Tuple[str, int]]) -> float:
    """1 to NEAR_MAX for chapter text when the task has a place in the
    story (``at``: its manuscript and place); 1 otherwise."""
    if at is None:
        return 1.0
    cid = (meta or {}).get("chapter_id") or ""
    if not cid or cid not in pos:
        return 1.0
    scope, n = pos[cid]
    if scope != at[0]:
        return 1.0
    span = max(1, max((p for s, p in pos.values() if s == scope), default=1))
    return 1.0 + (NEAR_MAX - 1.0) * max(0.0, 1.0 - abs(at[1] - n) / span)


def combine(bm25_n: float, name: float, kind: float, near: float) -> float:
    """The documented sum: between 0 and 1."""
    raw = (W_BM25 * bm25_n + W_NAME * name) * kind * near
    return max(0.0, min(1.0, raw / (KIND_MAX * NEAR_MAX)))


def likeness(a: _Doc, b: _Doc) -> float:
    """The cosine of two items' words."""
    if not a.norm or not b.norm:
        return 0.0
    x, y = (a.tf, b.tf) if len(a.tf) <= len(b.tf) else (b.tf, a.tf)
    dot = sum(v * y.get(t, 0.0) for t, v in x.items())
    return dot / (a.norm * b.norm)


def variety(order: List[Tuple[str, float]], like: Callable[[str, str], float],
            lam: Optional[float] = None, top: Optional[int] = None) -> List[str]:
    """``order`` (id, score; best first) after maximal marginal relevance
    over its first ``top``: each next pick is the one with the best
    ``lam · score − (1 − lam) · its likeness to one already picked``;
    the rest follow in their order."""
    lam = LAMBDA if lam is None else lam
    top = MMR_TOP if top is None else top
    head, tail = order[:top], order[top:]
    left = {cid: s for cid, s in head}
    place = {cid: i for i, (cid, _s) in enumerate(head)}
    nearest = {cid: 0.0 for cid in left}         # each one's likeness to the nearest picked
    picked: List[str] = []
    while left:
        best = max(left, key=lambda c: (lam * left[c] - (1 - lam) * nearest[c], -place[c]))
        picked.append(best)
        del left[best]
        for c in left:
            nearest[c] = max(nearest[c], like(c, best))
    return picked + [cid for cid, _s in tail]


@dataclass
class Scored:
    cid: str               #: the index's chunk id
    item_id: str           #: ``kind:source id``
    score: float
    parts: Dict[str, float]


def score(rag: Any, task: str, query: Any, kinds: Optional[Sequence[str]] = None,
          at: Optional[Tuple[str, int]] = None,
          pos: Optional[Mapping[str, Tuple[str, int]]] = None,
          scopes: Any = "rag") -> List[Scored]:
    """Every item of ``kinds`` (all when None) that the query's words or
    names reach, best first after the pass for variety, each with its
    score and parts. ``query`` is a ``retrieval.Query`` (or text);
    ``at``/``pos``: the task's place in the story and every chapter's
    (``gather._positions``). ``scopes``: the manuscripts that may be
    read ("rag": the index's own filter for this thread)."""
    from src.ai.retrieval.query import Query
    q = query if isinstance(query, Query) else Query(text=str(query or ""))
    idx = index_of(rag)
    q_terms = Counter(words(q.text))
    names = [n for n in q.names if n]
    if not q_terms and not names:
        return []
    kind_set = set(kinds) if kinds is not None else None
    if scopes == "rag":
        scopes = getattr(getattr(rag, "_scope_override", None), "scopes",
                         getattr(rag, "chapter_scope_filter", None))
    docs = rag.search_engine.tfidf_index.documents

    cands: set = set()
    for t in q_terms:
        cands.update(idx.postings.get(t, ()))
    reach = cands | (_named_candidates(idx, names) if names else set())
    raw: Dict[str, Tuple[float, float]] = {}
    for cid in reach:
        doc = idx.docs.get(cid)
        if doc is None or (kind_set is not None and doc.kind not in kind_set):
            continue
        b = bm25(idx, cid, q_terms) if cid in cands else 0.0
        nm = name_part(idx, cid, names) if names else 0.0
        if b <= 0 and nm <= 0:
            continue
        if scopes is not None:
            try:
                if not rag._in_scope(docs[cid].metadata, scopes):
                    continue
            except Exception:
                pass
        raw[cid] = (b, nm)
    if not raw:
        return []
    top_b = max(b for b, _n in raw.values()) or 1.0
    pos = pos or {}
    scored: Dict[str, Scored] = {}
    for cid, (b, nm) in raw.items():
        doc = idx.docs[cid]
        k = prior(task, doc.kind)
        nr = nearness(docs[cid].metadata, at, pos)
        s = combine(b / top_b, nm, k, nr)
        scored[cid] = Scored(cid, doc.id, s, {"bm25": round(b / top_b, 6), "name": nm,
                                              "kind": k, "near": round(nr, 6)})
    order = sorted(((cid, sc.score) for cid, sc in scored.items()), key=lambda x: (-x[1], x[0]))
    def like(a: str, b: str) -> float:
        key = (a, b) if a < b else (b, a)
        v = idx.likes.get(key)
        if v is None:
            if len(idx.likes) > LIKES_KEPT:
                idx.likes.clear()
            v = idx.likes[key] = likeness(idx.docs[a], idx.docs[b])
        return v
    final = variety(order, like)
    out = []
    for n, cid in enumerate(final, 1):
        sc = scored[cid]
        sc.parts["variety_rank"] = n
        out.append(sc)
    return out


# ── the gate ──────────────────────────────────────────────────────────

RISE = 0.03          #: overall nDCG at 10 must rise by at least this
TASK_FALL = 0.02     #: and fall for no task by more than this


def gate(before: Mapping[str, Mapping[str, float]], after: Mapping[str, Mapping[str, float]],
         metric: str = "ndcg@10") -> Tuple[bool, str]:
    """Whether the new scoring may be switched on: ``before`` and
    ``after`` are the measure's tables (``Report.as_dict()``: task →
    figures, with "overall"). Returns (passes, the reason in a line)."""
    b_all = before.get("overall", {}).get(metric, 0.0)
    a_all = after.get("overall", {}).get(metric, 0.0)
    for task, fig in before.items():
        if task == "overall":
            continue
        a = after.get(task, {}).get(metric)
        if a is None:
            return False, f"no figure for {task}"
        if fig.get(metric, 0.0) - a > TASK_FALL + 1e-9:
            return False, f"{task} falls {fig.get(metric, 0.0) - a:.3f}"
    if any(f.get("never", 0.0) > 0 for f in after.values()):
        return False, "a never item was given"
    if a_all - b_all < RISE - 1e-9:
        return False, f"overall rises {a_all - b_all:.3f}, under {RISE}"
    return True, f"overall rises {a_all - b_all:.3f}"

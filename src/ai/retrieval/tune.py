"""The search tuned from the writer's word (piece X.8).

X.5 keeps what the writer says about what was found (:mod:`.marks`). This
module acts on it, at three levels:

1. **At once, in this project** (:class:`Plan`; on whenever the project
   has marks, whatever the tick says): an item marked *Not for this* for a
   task is left out of that task here; an item picked as *Something
   missing* is put first for that task whenever one of the names recorded
   with the mark is in the query. The Preview lists both, each with
   **Put back** (:func:`put_back`).
2. **Learned corrections to the order** (:class:`Model`): a Bayesian
   linear model (``sampling.posterior.LinearPosterior``) on the numbers
   behind each found item's score (:func:`features`, about sixty), with
   the order as built as the reference. An item's correction is the part
   of its learned mean surer than :data:`KAPPA` spreads,
   ``sign(m) · max(0, |m| − κ·s)``, never more than :data:`CAP`. With no
   marks every correction is 0 and the order is exactly as built.
3. **How much is found** (:func:`room_factors`): each task's share of the
   room, moved one step (a tenth of today's) after every twenty marks for
   the task, within half to twice today's; and whether neighbours are
   followed.

Levels 2 and 3 work only while the tick *Tune what the app finds from my
use* is on, and start **in shadow** (Settings ▸ Data Collection ▸ *What the
app finds*: **As built**): what they would have done is computed and
logged beside each reply's line ("would"), and nothing sent changes. The
writer turns them on (**Tuned from my use**) only when :func:`check`
allows it: at least :data:`LEAST_MARKS` marks, the tuned order better on
the held-out marks (every fifth reply) with a bootstrap interval above 0,
and X.2's test set not falling by more than :data:`TESTSET_FALL`. Tuned
goes back to As built by itself (:func:`_maybe_revert`) when, over the
last :data:`LAST` marks, *Not for this* is more frequent than it was as
built, and says so once.

Everything learned is worked out from the app's own log
(``marks.read_log``: no text, no names), a mark at a time with forgetting
(:data:`RHO`); nothing is kept anywhere else but the writer's choice and
the one note. *Delete what was learned…* deletes the log, and so resets
levels 2 and 3 (:func:`forget`).

:data:`BYPASS` True takes this module out of the search altogether, for
X.14's comparison.

NumPy only. No Qt.
"""

from __future__ import annotations

import copy
import math
import os
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, FrozenSet, List, Optional, Sequence, Tuple

import numpy as np

from src.ai.retrieval import marks

#: True: the search never calls this module. For comparison only (X.14:
#: a fresh project sends exactly the same either way); False in the app.
BYPASS = False

FEATURES_VERSION = 1
SETTING = "found_tuning"                 #: the writer's choice; absent means As built
NOTE = "found_tuning_note"               #: said once, after going back by itself
AS_BUILT, TUNED = "as_built", "tuned"
CHOICES = {AS_BUILT: "As built", TUNED: "Tuned from my use"}

KAPPA = 1.0              #: a correction is the part of the mean surer than this many spreads
CAP = 0.25               #: and never more than this (the scores lie in 0 to 1)
RHO = 0.999              #: forgetting, a mark at a time
PRIOR = 25.0             #: the prior's precision on every weight (see the Outcome)
WINDOW = 20              #: corrections reorder the first this many of a task's list
STEP = 0.1               #: level 3: a tenth of today's share a step
LOW, HIGH = 0.5, 2.0     #: never outside half to twice today's
EVERY = 20               #: one step after every twenty marks for the task
EVEN = 0.2               #: within 20% of each other, nothing moves
NEIGHBOURS_OFF = 0.7     #: narrowed this far: neighbours are not followed
NEIGHBOURS_ON = 1.3      #: widened this far: neighbours are followed
HOLD = 5                 #: every fifth reply is held out for the check
LEAST_MARKS = 100        #: Tuned can be chosen only from this many marks
LAST = 50                #: the last this many marks under Tuned are watched
TESTSET_FALL = 0.01      #: X.2's test set may not fall by more than this
BOOT = 1000              #: bootstrap resamples

#: What each mark asks of the item it is about.
TARGET = {marks.USEFUL: 1.0, marks.NOT_FOR: -1.0, marks.SHOULD_FIND: 1.0}
STRONG = frozenset(TARGET)

#: The search tasks by family (X.4's rows), for the kind × family features.
FAMILIES: Dict[str, str] = {
    "chat": "chat", "chat_plot": "chat", "planner": "chat", "chat_reference": "chat",
    "lookup": "lookup",
    "rephrase": "passage", "world_word": "passage", "passage_critique": "passage",
    "beat": "writing",
    "critique": "critique",
    "strengthen": "element", "enrich": "element", "director": "element",
}
FAMILY_NAMES = ("chat", "lookup", "passage", "writing", "critique", "element")
KIND_GROUPS = ("character", "chapter", "chapter_notes", "world", "plot", "reference", "other")
RANK_EDGES = (2, 4, 7)            #: rank as built: 1 | 2–3 | 4–6 | 7+ (1 is the reference)
LENGTH_EDGES = (100, 250, 500)    #: tokens: under 100 | 100–249 | 250–499 | 500+ (under 100 is the reference)

#: Forced model (the test-set check, tests): applied whatever the tick and choice say.
FORCE: Optional["Model"] = None


def kind_group(kind: str) -> str:
    from src.ai import search_kinds as sk
    if kind in sk.CHARACTER:
        return "character"
    if kind == "chapter_content":
        return "chapter"
    if kind in sk.CHAPTER:
        return "chapter_notes"
    if kind in sk.WORLD:
        return "world"
    if kind in sk.PLOT:
        return "plot"
    if kind in sk.REFERENCE or kind == "library":
        return "reference"
    return "other"


def _names() -> List[str]:
    out = [f"kind={k}" for k in KIND_GROUPS]
    out += [f"kind={k}×{f}" for f in FAMILY_NAMES for k in KIND_GROUPS]
    out += ["bm25", "words", "name_exact", "name_mention", "near", "meaning_present", "meaning",
            "neighbour_hop1", "neighbour_hop2"]
    out += ["rank_2_3", "rank_4_6", "rank_7_up"]
    out += ["tokens_100_249", "tokens_250_499", "tokens_500_up"]
    out += ["found"]
    return out


#: A name for every feature, in order.
NAMES: Tuple[str, ...] = tuple(_names())
D = len(NAMES)
_AT = {n: i for i, n in enumerate(NAMES)}


def features(task: str, item: Dict[str, Any]) -> np.ndarray:
    """The numbers behind one found item, all known at search time and all
    in X.5's log: ``item`` is a log line's item (``kind``, ``parts``,
    ``neighbour``, ``tokens``, ``rank`` or ``built``), or ``{"kind": …,
    "missing": True}`` for an item the writer said should have been found
    (only its kind is known). A ``meaning`` part that is missing is taken
    as absent (``meaning_present`` 0), never as a likeness of 0."""
    x = np.zeros(D)
    g = kind_group(str(item.get("kind", "")))
    x[_AT[f"kind={g}"]] = 1.0
    fam = FAMILIES.get(task)
    if fam:
        x[_AT[f"kind={g}×{fam}"]] = 1.0
    if item.get("missing"):
        return x
    parts = item.get("parts") or {}

    def part(k: str) -> float:
        try:
            v = float(parts.get(k, 0.0) or 0.0)
        except (TypeError, ValueError):
            return 0.0
        return v if math.isfinite(v) else 0.0
    x[_AT["bm25"]] = min(1.0, max(0.0, part("bm25")))
    x[_AT["words"]] = min(1.0, max(0.0, part("words")))
    name = part("name")
    x[_AT["name_exact"]] = 1.0 if name >= 0.99 else 0.0
    x[_AT["name_mention"]] = 1.0 if 0.0 < name < 0.99 else 0.0
    near = part("near")
    x[_AT["near"]] = min(1.0, max(0.0, (near - 1.0) / 0.1)) if near else 0.0
    if "meaning" in parts:
        x[_AT["meaning_present"]] = 1.0
        x[_AT["meaning"]] = min(1.0, max(0.0, part("meaning")))
    hop = str(item.get("neighbour", "") or "")
    if hop == "hop1":
        x[_AT["neighbour_hop1"]] = 1.0
    elif hop:
        x[_AT["neighbour_hop2"]] = 1.0
    rank = int(item.get("built") or item.get("rank") or 1)
    for edge, nm in zip(RANK_EDGES, ("rank_2_3", "rank_4_6", "rank_7_up")):
        if rank >= edge:
            last = nm
    if rank >= RANK_EDGES[0]:
        x[_AT[last]] = 1.0
    tokens = int(item.get("tokens") or 0)
    for edge, nm in zip(LENGTH_EDGES, ("tokens_100_249", "tokens_250_499", "tokens_500_up")):
        if tokens >= edge:
            lastl = nm
    if tokens >= LENGTH_EDGES[0]:
        x[_AT[lastl]] = 1.0
    x[_AT["found"]] = 1.0
    return x


# ── the writer's choice ────────────────────────────────────────────────

def state() -> str:
    """As built (the start) or Tuned."""
    try:
        got = marks._config().get(SETTING, AS_BUILT)
    except Exception:
        return AS_BUILT
    return TUNED if got == TUNED else AS_BUILT


def set_state(value: str) -> None:
    marks._config().set(SETTING, TUNED if value == TUNED else AS_BUILT)


def note_once() -> str:
    """The note left when Tuned went back to As built by itself ("" when
    none); cleared once read."""
    try:
        cfg = marks._config()
        got = str(cfg.get(NOTE, "") or "")
        if got:
            cfg.set(NOTE, "")
        return got
    except Exception:
        return ""


# ── what is learned from the log ───────────────────────────────────────

@dataclass
class Event:
    """One mark or signal about one item (or, for a missing one, its kind)."""
    reply: str
    task: str
    what: str
    rank: int
    phi: np.ndarray
    target: float
    weight: float
    held: bool
    tuned: bool
    kind: str = ""

    @property
    def strong(self) -> bool:
        return self.what in STRONG


@dataclass
class Model:
    """What is learned: the posterior over :func:`features` (level 2) and
    each task's room and neighbours (level 3), worked out from the events."""
    post: Any
    events: List[Event] = field(default_factory=list)
    factors: Dict[str, float] = field(default_factory=dict)

    @property
    def marks(self) -> int:
        """Marks the writer made (Useful, Not for this, Something missing),
        less those taken back."""
        return sum(1 for e in self.events if e.strong)

    def correction(self, task: str, item: Dict[str, Any]) -> float:
        return self.corrections(task, [item])[0]

    def corrections(self, task: str, items: Sequence[Dict[str, Any]]) -> List[float]:
        """Each item's correction. The ``found`` feature (the level every
        found item shares, which takes up how often the writer marks Useful
        at all) is left out: it moves every item alike and so says nothing
        about the order."""
        if not items or self.post is None or self.post.count == 0:
            return [0.0] * len(items)
        Phi = np.vstack([features(task, it) for it in items])
        Phi[:, _AT["found"]] = 0.0
        return [float(c) for c in corrected(*self.post.predict_many(Phi))]

    def factor(self, task: str) -> float:
        return float(self.factors.get(task, 1.0))

    def neighbours(self, task: str) -> Optional[bool]:
        f = self.factor(task)
        if f <= NEIGHBOURS_OFF + 1e-9:
            return False
        if f >= NEIGHBOURS_ON - 1e-9:
            return True
        return None

    def save(self, path: Path) -> None:
        """For the test-set check in a process of its own."""
        import json
        arrays = self.post.to_arrays() if self.post is not None else {}
        np.savez(path, factors=np.array(json.dumps(self.factors)), **arrays)

    @staticmethod
    def load(path: Path) -> Optional["Model"]:
        import json
        from src.ai.sampling import posterior
        try:
            with np.load(path, allow_pickle=False) as z:
                arrays = {k: z[k] for k in z.files}
            post = posterior.from_arrays(arrays, FEATURES_VERSION)
            if post is None:
                return None
            factors = json.loads(str(arrays["factors"]))
            return Model(post=post, factors={k: float(v) for k, v in factors.items()})
        except Exception:
            return None


def corrected(m: np.ndarray, s: np.ndarray) -> np.ndarray:
    """``sign(m) · max(0, |m| − κ·s)``, held within ±:data:`CAP`."""
    m = np.asarray(m, dtype=float)
    s = np.asarray(s, dtype=float)
    c = np.sign(m) * np.maximum(0.0, np.abs(m) - KAPPA * s)
    return np.clip(c, -CAP, CAP)


def new_posterior(rho: float = RHO):
    from src.ai.sampling import posterior
    return posterior.LinearPosterior(np.full(D, PRIOR), rho=rho,
                                     features_version=FEATURES_VERSION)


class _Reader:
    """Turns the log's lines into events, a line at a time."""

    def __init__(self):
        self.replies: Dict[str, Tuple[Dict[str, Any], int]] = {}
        self.ordinal = 0
        self.events: List[Event] = []
        self.cancelled = False

    def _item(self, line: Dict[str, Any], rank: int) -> Optional[Dict[str, Any]]:
        for it in line.get("items") or []:
            if isinstance(it, dict) and int(it.get("rank", 0) or 0) == rank:
                return it
        return None

    def _event(self, rid: str, what: str, item: Dict[str, Any], target: float,
               weight: float, rank: int = 0, kind: str = "") -> None:
        line, n = self.replies[rid]
        task = str(line.get("task", "") or "")
        tuned = bool((line.get("tuning") or {}).get("on"))
        self.events.append(Event(reply=rid, task=task, what=what, rank=rank,
                                 phi=features(task, item), target=target, weight=weight,
                                 held=(n % HOLD == HOLD - 1), tuned=tuned,
                                 kind=kind or str(item.get("kind", ""))))

    def line(self, row: Dict[str, Any]) -> None:
        if not isinstance(row, dict):
            return
        rid = str(row.get("reply", "") or "")
        if isinstance(row.get("items"), list):
            self.replies[rid] = (row, self.ordinal)
            self.ordinal += 1
            return
        if rid not in self.replies:
            return
        line = self.replies[rid][0]
        rank = int(row.get("rank", 0) or 0)
        if "mark" in row:
            what = str(row.get("mark", ""))
            if what not in STRONG:
                return
            if row.get("taken_back"):
                kind = str(row.get("kind", "") or "")
                for i in range(len(self.events) - 1, -1, -1):
                    e = self.events[i]
                    if e.reply == rid and e.what == what and e.rank == rank and \
                            (what != marks.SHOULD_FIND or e.kind == kind):
                        del self.events[i]
                        self.cancelled = True
                        break
                return
            if what == marks.SHOULD_FIND:
                kind = str(row.get("kind", "") or "")
                self._event(rid, what, {"kind": kind, "missing": True}, TARGET[what], 1.0,
                            0, kind)
                return
            it = self._item(line, rank)
            if it is not None and not it.get("word"):
                self._event(rid, what, it, TARGET[what], 1.0, rank)
            return
        sig = str(row.get("signal", "") or "")
        weight = float(row.get("weight", marks.WEAK) or marks.WEAK)
        if sig == "named":
            it = self._item(line, rank)
            if it is not None and not it.get("word"):
                self._event(rid, sig, it, 1.0, weight, rank)
            return
        sign = {"rating:excellent": 1.0, "rating:good": 1.0, "rating:poor": -1.0,
                "rating:bad": -1.0, "question:good": 1.0,
                "question:off_the_point": -1.0}.get(sig)
        if sign is not None:
            for it in line.get("items") or []:
                if isinstance(it, dict) and not it.get("word"):
                    self._event(rid, sig, it, sign, weight, int(it.get("rank", 0) or 0))


def learn(events: Sequence[Event], *, held_out: bool = False, rho: float = RHO):
    """The posterior from ``events`` in order (without the held-out ones
    when ``held_out``)."""
    post = new_posterior(rho)
    for e in events:
        if held_out and e.held:
            continue
        post.update(e.phi, e.target, e.weight)
    return post


def room_factors(events: Sequence[Event]) -> Dict[str, float]:
    """Level 3: for each task, its share of the room as a multiple of
    today's. After every :data:`EVERY` marks for the task, more *Something
    missing* than *Not for this* widens by a step, the reverse narrows,
    and within :data:`EVEN` of each other nothing moves; never outside
    :data:`LOW` to :data:`HIGH`."""
    out: Dict[str, float] = {}
    blocks: Dict[str, List[str]] = {}
    for e in events:
        if not e.strong or not e.task:
            continue
        block = blocks.setdefault(e.task, [])
        block.append(e.what)
        if len(block) < EVERY:
            continue
        missing = block.count(marks.SHOULD_FIND)
        nf = block.count(marks.NOT_FOR)
        blocks[e.task] = []
        f = out.get(e.task, 1.0)
        most = max(missing, nf)
        if most == 0 or abs(missing - nf) <= EVEN * most:
            continue
        f = f + STEP if missing > nf else f - STEP
        out[e.task] = round(min(HIGH, max(LOW, f)), 6)
    return {k: v for k, v in out.items() if abs(v - 1.0) > 1e-9}


def model_from(lines: Sequence[Dict[str, Any]]) -> Model:
    """What is learned from ``lines`` (a log, read whole)."""
    r = _Reader()
    for row in lines:
        r.line(row)
    return Model(post=learn(r.events), events=list(r.events), factors=room_factors(r.events))


# The app's model, kept and brought up to date a line at a time.
_lock = threading.RLock()
_kept: Dict[str, Any] = {}


def _reset_for_tests() -> None:
    global FORCE
    with _lock:
        _kept.clear()
    FORCE = None


def model() -> Model:
    """The model learned from the app's log, brought up to date with the
    lines added since it was last asked (a mark at a time; a mark taken
    back, or a log that shrank, means working it out again from the
    start)."""
    path = marks.log_path()
    try:
        st = os.stat(path)
        key = (st.st_ino, st.st_dev)
        size = st.st_size
    except OSError:
        with _lock:
            _kept.clear()
        return Model(post=new_posterior())
    with _lock:
        if _kept.get("key") != key or size < _kept.get("offset", 0):
            _kept.clear()
            _kept.update(key=key, offset=0, reader=_Reader(), post=new_posterior())
        if size > _kept["offset"] or "factors" not in _kept:
            _read_from(path, _kept)
            _kept["factors"] = room_factors(_kept["reader"].events)
        rd: _Reader = _kept["reader"]
        try:
            _kept["post"]._solve()        # worked out once, shared by the snapshots
        except Exception:
            pass
        # A snapshot: an update replaces the posterior's arrays, never changes them in place.
        m = Model(post=copy.copy(_kept["post"]), events=list(rd.events),
                  factors=dict(_kept["factors"]))
    _maybe_revert(m)
    return m


def _read_from(path: Path, kept: Dict[str, Any]) -> None:
    import json
    try:
        with open(path, "rb") as f:
            f.seek(kept["offset"])
            data = f.read()
    except OSError:
        return
    end = data.rfind(b"\n")
    if end < 0:
        return
    rd: _Reader = kept["reader"]
    post = kept["post"]
    for raw in data[:end].splitlines():
        try:
            row = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        before = len(rd.events)
        rd.line(row)
        if rd.cancelled:
            rd.cancelled = False
            post = learn(rd.events)
            continue
        for e in rd.events[before:]:
            post.update(e.phi, e.target, e.weight)
    kept["post"] = post
    kept["offset"] += end + 1


def forget() -> None:
    """*Delete what was learned…*: levels 2 and 3 start again (the log is
    deleted by the caller) and the choice goes back to As built. A
    project's own marks (level 1) are kept."""
    with _lock:
        _kept.clear()
    try:
        cfg = marks._config()
        if cfg.get(SETTING, None) not in (None, AS_BUILT):
            cfg.set(SETTING, AS_BUILT)
        if cfg.get(NOTE, ""):
            cfg.set(NOTE, "")
    except Exception:
        pass


def _rate(evs: Sequence[Event]) -> float:
    return sum(1 for e in evs if e.what == marks.NOT_FOR) / len(evs) if evs else 0.0


def _maybe_revert(m: Model) -> bool:
    """Tuned goes back to As built by itself when, over the last
    :data:`LAST` marks made under it, *Not for this* is more frequent than
    it was as built; says so once (:func:`note_once`)."""
    if FORCE is not None or state() != TUNED:
        return False
    strong = [e for e in m.events if e.strong]
    tuned = [e for e in strong if e.tuned][-LAST:]
    built = [e for e in strong if not e.tuned]
    if len(tuned) < LAST or _rate(tuned) <= _rate(built):
        return False
    set_state(AS_BUILT)
    msg = (f"What the app finds went back to As built by itself: over your last {LAST} "
           f"marks, Not for this came {_rate(tuned):.0%} of the time, against "
           f"{_rate(built):.0%} before it was tuned.")
    try:
        marks._config().set(NOTE, msg)
    except Exception:
        pass
    print(f"[found tuning] {msg}")
    return True


# ── level 1 and the plan for one search ────────────────────────────────

def _fold(name: str) -> str:
    return " ".join(str(name or "").split()).lower()


@dataclass
class Plan:
    """What tuning does to one search."""
    task: str
    not_for: FrozenSet[str] = frozenset()
    should_find: Tuple[Tuple[str, FrozenSet[str]], ...] = ()
    model: Optional[Model] = None          #: None: levels 2 and 3 not worked out (tick off)
    tuned: bool = False                    #: levels 2 and 3 applied (else only "would have")

    @property
    def learns(self) -> bool:
        return self.model is not None and self.model.post is not None \
            and self.model.post.count > 0

    def first(self, names: Sequence[str]) -> List[str]:
        """The items to put first: picked as missing for this task with a
        name now in the query."""
        asked = {_fold(n) for n in names if _fold(n)}
        return [item for item, recorded in self.should_find if recorded & asked]

    def factor(self) -> float:
        return self.model.factor(self.task) if self.model is not None else 1.0

    def room(self, room: int, task: str, llm: Any) -> int:
        if not self.tuned or self.model is None:
            return room
        f = self.factor()
        if abs(f - 1.0) < 1e-9:
            return room
        from src.ai.retrieval import tasks as tk
        try:
            return int(tk.room(task, llm, figure=int(round(room * f))))
        except Exception:
            return int(round(room * f))

    def neighbours(self, built: bool) -> bool:
        if not self.tuned or self.model is None:
            return built
        got = self.model.neighbours(self.task)
        return built if got is None else got

    def window(self, top: int) -> int:
        """How many of the list to consider: more than ``top`` only when
        corrections are applied, so one can lift an item from below."""
        return max(top, WINDOW) if (self.tuned and self.learns) else top

    def record(self) -> Dict[str, Any]:
        """For the log's line: only what differs from as built."""
        out: Dict[str, Any] = {}
        if self.model is None:
            return out
        f = self.factor()
        if abs(f - 1.0) > 1e-9:
            out["room"] = round(f, 3)
        nb = self.model.neighbours(self.task)
        if nb is not None:
            out["neighbours"] = nb
        if out or self.tuned:
            out["on"] = bool(self.tuned)
        return out


def plan(project: Any, task: str) -> Optional[Plan]:
    """What tuning does to ``task``'s search in ``project``, or None when it
    does nothing (no marks here, and the tick off)."""
    if BYPASS:
        return None
    nf: FrozenSet[str] = frozenset()
    sf: Tuple[Tuple[str, FrozenSet[str]], ...] = ()
    try:
        if project is not None and marks.path(project) is not None \
                and marks.path(project).exists():
            data = marks.project(project)
            nf = frozenset(str(r.get("item")) for r in data.get("not_for", [])
                           if r.get("task") == task)
            sf = tuple((str(r.get("item")),
                        frozenset(_fold(n) for n in (r.get("names") or []) if _fold(n)))
                       for r in data.get("should_find", []) if r.get("task") == task)
    except Exception as e:                           # noqa: BLE001
        print(f"[found tuning] the project's marks: {e}")
    m: Optional[Model] = None
    tuned = False
    if FORCE is not None:
        m, tuned = FORCE, True
    elif marks.on():
        try:
            m = model()
            tuned = state() == TUNED
        except Exception as e:                       # noqa: BLE001
            print(f"[found tuning] {e}")
            m = None
    if not nf and not sf and m is None:
        return None
    return Plan(task=task, not_for=nf, should_find=sf, model=m, tuned=tuned)


def item_dict(item: Any) -> Dict[str, Any]:
    """A found item as the log keeps it (for its features)."""
    return {"kind": item.kind, "parts": dict(item.parts or {}),
            "neighbour": marks._neighbour(item), "tokens": marks._tokens(item.text),
            "built": int(getattr(item, "built", 0) or 0) or 1}


def order(p: Plan, items: List[Any], top: int) -> List[Any]:
    """Level 2 on one list (a group's matches, or its neighbours): each
    item's correction worked out (kept on ``item.tune``: the "would have"
    when as built). Applied only when Tuned: the order as built put on 0 to
    1 by rank over :data:`WINDOW`, plus the correction, sorted (ties keep
    the order as built). Items put first at the writer's word stay first.
    Returns the first ``top``."""
    if not items:
        return items
    if p.learns:
        free = [it for it in items if not getattr(it, "pinned", False)]
        for it, c in zip(free, p.model.corrections(p.task, [item_dict(it) for it in free])):
            it.tune = float(c)
    if not (p.tuned and p.learns):
        return items[:top]
    pinned = [it for it in items if getattr(it, "pinned", False)]
    free = [it for it in items if not getattr(it, "pinned", False)]
    keyed = [(-(1.0 - i / WINDOW + it.tune), i, it) for i, it in enumerate(free)]
    keyed.sort(key=lambda t: (t[0], t[1]))
    return (pinned + [it for _k, _i, it in keyed])[:top]


def put_back(project: Any, task: str, item_id: str, what: str) -> bool:
    """**Put back** in the Preview: the writer's mark on ``item_id`` for
    ``task`` in this project is removed (``what``: "left out" or "first").
    When the reply it was made on is still open in this session, the mark
    is taken back there too, so the log says so. True when done."""
    if not item_id:
        return False
    with marks._lock:
        replies = list(marks._replies.values())
    for r in reversed(replies):
        if r.project is not project or r.task != task:
            continue
        if what == "left out":
            for it in list(getattr(r.found, "items", None) or []):
                if it.id == item_id and r.marks.get(it.key) == marks.NOT_FOR and marks.on():
                    marks.mark(r, it, marks.NOT_FOR)          # a second click takes it back
                    return not marks.not_for(project, item_id, task)
        elif item_id in r.missing and marks.on():
            kind = item_id.split(":", 1)[0]
            marks.toggle_missing(r, item_id, kind)
    if marks.path(project) is None:
        return False
    if what == "left out":
        return marks._set_not_for(project, item_id, task, False)
    with marks._lock:
        data = marks.project(project)
        rows = [x for x in data["should_find"]
                if not (x.get("item") == item_id and x.get("task") == task)]
        if rows == data["should_find"]:
            return True
        data["should_find"] = rows
        return marks._save(project, data)


# ── the check ──────────────────────────────────────────────────────────

GAIN = {marks.USEFUL: 2.0, "named": 1.0, "": 0.5, marks.NOT_FOR: 0.0}


def _ndcg(gains: Sequence[float], k: int = 10) -> float:
    dcg = sum(g / math.log2(i + 2) for i, g in enumerate(gains[:k]))
    ideal = sorted(gains, reverse=True)
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal[:k]))
    return dcg / idcg if idcg > 0 else 0.0


@dataclass
class Check:
    marks: int
    replies: int = 0                       #: held-out replies with a mark on what they were given
    gain: float = 0.0                      #: the tuned order's nDCG at 10 less the built order's
    low: float = 0.0
    high: float = 0.0
    testset: Optional[Tuple[float, float]] = None   #: (as built, tuned) overall nDCG at 10
    allowed: bool = False
    why: str = ""


def held_out(lines: Sequence[Dict[str, Any]], seed: int = 0) -> Check:
    """The held-out part of the check: learned from four replies in five,
    the fifth's lists ordered as built and as tuned, each scored by the
    writer's marks (Useful 2, named by the reply 1, unmarked 0.5, Not for
    this 0), and the mean gain with a bootstrap interval."""
    rd = _Reader()
    for row in lines:
        rd.line(row)
    post = learn(rd.events, held_out=True)
    m = Model(post=post, events=rd.events)
    out = Check(marks=sum(1 for e in rd.events if e.strong))
    said: Dict[str, Dict[int, str]] = {}
    for e in rd.events:
        if e.held and e.rank and e.what in (marks.USEFUL, marks.NOT_FOR, "named"):
            got = said.setdefault(e.reply, {})
            if got.get(e.rank) in (marks.USEFUL, marks.NOT_FOR) and e.what == "named":
                continue
            got[e.rank] = e.what
    diffs = []
    for rid, by_rank in said.items():
        if not any(v in (marks.USEFUL, marks.NOT_FOR) for v in by_rank.values()):
            continue
        line = rd.replies[rid][0]
        task = str(line.get("task", "") or "")
        items = [it for it in line.get("items") or [] if isinstance(it, dict)
                 and not it.get("word")]
        items.sort(key=lambda it: int(it.get("built") or it.get("rank") or 0))
        if len(items) < 2:
            continue
        gains = [GAIN.get(by_rank.get(int(it.get("rank", 0) or 0), ""), 0.5) for it in items]
        cs = m.corrections(task, items)
        keyed = sorted(range(len(items)), key=lambda i: (-(1.0 - i / WINDOW + cs[i]), i))
        diffs.append(_ndcg([gains[i] for i in keyed]) - _ndcg(gains))
    out.replies = len(diffs)
    if diffs:
        d = np.asarray(diffs)
        out.gain = float(d.mean())
        rng = np.random.default_rng(seed)
        means = d[rng.integers(0, len(d), size=(BOOT, len(d)))].mean(axis=1)
        out.low, out.high = float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))
    return out


def check(lines: Optional[Sequence[Dict[str, Any]]] = None,
          testset: Optional[Callable[[Model], Optional[Tuple[float, float]]]] = None) -> Check:
    """Whether *Tuned from my use* may be chosen: at least
    :data:`LEAST_MARKS` marks, the held-out interval's low end above 0, and
    X.2's test set (``testset``: (as built, tuned), run only when the rest
    passes) not falling by more than :data:`TESTSET_FALL`."""
    lines = marks.read_log() if lines is None else lines
    c = held_out(lines)
    if c.marks < LEAST_MARKS:
        c.why = f"Tuned can be chosen once there are {LEAST_MARKS} marks."
        return c
    if c.replies == 0 or c.low <= 0:
        c.why = "On the marks held back, tuning would not yet do surely better."
        return c
    if testset is None:
        c.why = "The test set has not been checked yet."
        return c
    try:
        got = testset(model_from(lines))
    except Exception as e:                           # noqa: BLE001
        print(f"[found tuning] the test set: {e}")
        got = None
    if got is None:
        c.why = "The test set could not be checked."
        return c
    c.testset = (float(got[0]), float(got[1]))
    if c.testset[1] < c.testset[0] - TESTSET_FALL:
        c.why = "Tuning would make the app's own test set worse."
        return c
    c.allowed = True
    return c


def testset_in_process(m: Model) -> Tuple[float, float]:
    """X.2's test set as built and with ``m`` forced on: (overall nDCG at
    10 as built, tuned). Builds the invented project in a scratch folder;
    used by the script's child process and by tests, never in the app's
    own process (it borrows the app's settings stores)."""
    import tempfile
    global FORCE
    from PyQt6.QtWidgets import QApplication
    from tests.fits.env import isolated
    from tests.retrieval.runners import measure
    app = QApplication.instance() or QApplication([])     # noqa: F841 (the chat's worker)

    def run(folder: Path) -> float:
        with isolated(folder / "settings"):
            return measure(folder / "bench").overall().ndcg10

    with tempfile.TemporaryDirectory(prefix="tune_check_") as tmp:
        FORCE = None
        before = run(Path(tmp) / "a")
        FORCE = m
        try:
            after = run(Path(tmp) / "b")
        finally:
            FORCE = None
    return float(before), float(after)


def testset_by_script(m: Model, timeout: float = 300.0) -> Optional[Tuple[float, float]]:
    """X.2's test set run in a process of its own, with a scratch home
    (``scripts/retrieval_tune_report.py --testset``), so the app's own
    settings are never touched. None when it cannot be run."""
    import json
    import subprocess
    import sys
    import tempfile
    root = Path(__file__).resolve().parents[3]
    script = root / "scripts" / "retrieval_tune_report.py"
    if not script.exists():
        return None
    with tempfile.TemporaryDirectory(prefix="tune_model_") as tmp:
        path = Path(tmp) / "model.npz"
        m.save(path)
        env = dict(os.environ, HOME=tmp, QT_QPA_PLATFORM="offscreen")
        try:
            got = subprocess.run([sys.executable, str(script), "--testset", str(path)],
                                 cwd=str(root), env=env, capture_output=True, text=True,
                                 timeout=timeout)
        except (OSError, subprocess.SubprocessError):
            return None
    for line in reversed((got.stdout or "").splitlines()):
        if line.startswith("{"):
            try:
                d = json.loads(line)
                return float(d["before"]), float(d["after"])
            except (ValueError, KeyError):
                return None
    return None


def summary(c: Check, current: str) -> str:
    """The one line under the choice in Settings."""
    n = c.marks
    marks_said = f"{n} mark{'s' if n != 1 else ''} so far"
    if current == TUNED:
        return f"Tuned from your marks ({marks_said})."
    if n < LEAST_MARKS:
        return f"{marks_said}. {c.why}"
    held = ""
    if c.replies:
        held = (f" On the marks held back, tuned would score {c.gain:+.3f} "
                f"({c.low:+.3f} to {c.high:+.3f}).")
    test = ""
    if c.testset is not None:
        test = f" Test set: {c.testset[0]:.3f} as built, {c.testset[1]:.3f} tuned."
    tail = " Tuned from my use can be chosen." if c.allowed else f" {c.why}"
    return f"{marks_said}.{held}{test}{tail}"


__all__ = ["BYPASS", "FEATURES_VERSION", "NAMES", "SETTING", "AS_BUILT", "TUNED", "CHOICES",
           "features", "state", "set_state", "note_once", "Model", "model", "model_from",
           "learn", "room_factors", "forget", "Plan", "plan", "order", "put_back", "Check",
           "check", "held_out", "testset_in_process", "testset_by_script", "summary"]

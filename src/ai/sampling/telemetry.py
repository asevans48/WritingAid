"""The gauges read from a piece of generated text (piece T.1).

:class:`Segment` is what an engine gives back for one stretch of a reply
(on the box today, the whole reply). :class:`Telemetry` takes segments
one by one (:meth:`Telemetry.add`) and keeps every gauge of the design's
observation table (sampling_controller.md, *The observation*) for the last
segment and as a running average over the episode. :meth:`Telemetry.obs`
is the flat vector in :data:`OBS_LAYOUT` order; :data:`OBS_VERSION` is
raised whenever the layout changes (a test pins both).

The repetition gauges count **words** (lower-cased, from the text), not
an engine's own tokens, so that the same reply reads alike on the box
and on this computer, whose tokenizers differ. The project's names and
text quoted from the passage being revised are left out of them:
repeating a name is not a loop. The surprisal gauges use the engine's
own tokens and log-probabilities when it gives them; the flags
``has_logprobs`` and ``has_entropy`` say when it does not (the gauge is
then 0).

On the box the reported log-probability is of the distribution after
temperature (T.1's probe), so its surprisal depends on the temperature;
on this computer it is the model's own and the entropy is true entropy.

No Qt, no model call; under 1 ms a segment.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Dict, Iterable, List, NamedTuple, Optional, Sequence, Tuple

from src.ai.sampling import knobs

OBS_VERSION = 1

CERTAIN_NATS = 0.05          # a token under this surprisal: the model was "certain"
WINDOW = 200                 # the distinct-n-gram window, in words
COPY_N = 6                   # a run of this many words shared with the prompt is copied
KINDS: Tuple[str, ...] = ("written", "spoken", "article")
ENGINES: Tuple[str, ...] = ("box", "mlx")


class Segment(NamedTuple):
    text: str
    tokens: Optional[List[str]] = None          # the engine's own; None: words of the text
    logprobs: Optional[List[float]] = None      # of each written token; None if none given
    entropies: Optional[List[float]] = None     # true entropy per token; this computer only
    finished: bool = True                       # the model stopped by itself
    finish_reason: str = "stop"                 # "stop" | "length" | "segment"
    timings: Optional[Dict[str, float]] = None  # prompt_ms, predicted_ms, tokens_per_s, cache_share


_SURPRISAL = ("surp_mean", "surp_spread", "surp_max", "surp_certain", "surp_change")

#: The observation, in order. Change it and raise :data:`OBS_VERSION`.
OBS_LAYOUT: Tuple[str, ...] = (
    # the task (fixed for the episode)
    *(f"task_{t}" for t in knobs.TASKS),
    *(f"kind_{k}" for k in KINDS),
    *(f"engine_{e}" for e in ENGINES),
    "thinking", "log_prompt_tokens", "log_max_tokens", "version_index", "version_count",
    # progress
    "share_used", "segment_number", "log_tokens_so_far",
    # surprisal: the last segment, then the running average
    "has_logprobs", *_SURPRISAL, *(f"avg_{n}" for n in _SURPRISAL),
    # entropy (this computer only)
    "has_entropy", "ent_mean", "ent_var", "avg_ent_mean",
    # repetition
    "distinct2", "distinct3", "rep4", "avg_rep4", "longest_repeat", "copied", "loop",
    # length and finish
    "length_ratio", "finished",
    # latency
    "speed_ratio", "prompt_share", "cache_share",
    # the settings applied
    *(f"level_{n}" for n in knobs.NAMES), *(f"move_{n}" for n in knobs.NAMES),
    *(f"dwell_{n}" for n in knobs.NAMES),
    # checks that can be read early
    "stock_per_100", "barred", "flag",
)
OBS_DIM = len(OBS_LAYOUT)
INDEX: Dict[str, int] = {n: i for i, n in enumerate(OBS_LAYOUT)}

_WORD = re.compile(r"[a-z0-9’']+")
_LINE_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def words_of(text: str) -> List[str]:
    return _WORD.findall((text or "").lower().replace("’", "'"))


def _grams(words: Sequence[str], n: int) -> List[Tuple[str, ...]]:
    return [tuple(words[i:i + n]) for i in range(len(words) - n + 1)]


def _mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def _sd(xs: Sequence[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


class Telemetry:
    """The gauges for one episode (one generated text)."""

    def __init__(self, task: Any = "chat", *, max_tokens: int = 0, prompt: str = "",
                 names: Iterable[str] = (), quoted: Iterable[str] = (),
                 kind: str = "written", engine: str = "box", thinking: bool = False,
                 prompt_tokens: int = 0, version: Tuple[int, int] = (1, 1),
                 usual_speed: float = 0.0, barred: Iterable[str] = (),
                 private: Iterable[str] = ()):
        self.task = knobs.task_name(task) or "chat"
        self.max_tokens = int(max_tokens or 0)
        self.kind = kind if kind in KINDS else "written"
        self.engine = engine if engine in ENGINES else "box"
        self.thinking = bool(thinking)
        self.prompt_tokens = int(prompt_tokens or 0) or len(words_of(prompt))
        self.version = (int(version[0]), max(1, int(version[1])))
        self.usual_speed = float(usual_speed or 0.0)
        self.barred = [b.lower() for b in barred if isinstance(b, str) and b.strip()]
        self.private = [p for p in private if isinstance(p, str) and p.strip()]
        # Words that never count as repetition: the names' own words and
        # every n-gram of the quoted text.
        self._skip_words = {w for n in names if isinstance(n, str) for w in words_of(n)}
        quoted_words = [words_of(q) for q in quoted if isinstance(q, str)]
        self._quoted4 = {g for qw in quoted_words for g in _grams(qw, 4)}
        quoted_copy = {g for qw in quoted_words for g in _grams(qw, COPY_N)}
        self._prompt_copy = {g for g in _grams(words_of(prompt), COPY_N)} - quoted_copy
        self.text = ""
        self.segments = 0
        self.tokens = 0                      # engine tokens (or words) so far
        self._words: List[str] = []          # every word written, for the counts
        self._seen4: set = set()
        self._lines: Counter = Counter()
        self._last: Dict[str, float] = {}
        self._sums: Dict[str, float] = {}
        self._prev_surp: Optional[float] = None
        self.applied: Tuple[int, ...] = knobs.TODAY_LEVELS
        self.moves: Tuple[int, ...] = (0,) * len(knobs.NAMES)
        self.dwell: Tuple[int, ...] = (0,) * len(knobs.NAMES)
        self.finished = False

    # ── one segment ────────────────────────────────────────────────────

    def add(self, seg: Segment, *, applied: Optional[Sequence[int]] = None,
            moves: Optional[Sequence[int]] = None, dwell: Optional[Sequence[int]] = None
            ) -> Dict[str, float]:
        """Read the gauges of one more segment; returns the last segment's."""
        text = seg.text or ""
        new_words = words_of(text)
        n_tok = len(seg.tokens) if seg.tokens else (len(seg.logprobs) if seg.logprobs
                                                    else len(new_words))
        g: Dict[str, float] = {}

        # surprisal
        lps = [float(x) for x in (seg.logprobs or []) if x is not None and math.isfinite(x)]
        if lps:
            s = [-x for x in lps]
            g["has_logprobs"] = 1.0
            g["surp_mean"] = _mean(s)
            g["surp_spread"] = _sd(s)
            g["surp_max"] = max(s)
            g["surp_certain"] = sum(1 for x in s if x < CERTAIN_NATS) / len(s)
            g["surp_change"] = 0.0 if self._prev_surp is None else g["surp_mean"] - self._prev_surp
            self._prev_surp = g["surp_mean"]
        else:
            g["has_logprobs"] = 0.0
            for n in _SURPRISAL:
                g[n] = 0.0

        # entropy
        ents = [float(x) for x in (seg.entropies or []) if x is not None and math.isfinite(x)]
        g["has_entropy"] = 1.0 if ents else 0.0
        g["ent_mean"] = _mean(ents)
        g["ent_var"] = _sd(ents) ** 2

        # repetition (words; names and quoted text left out)
        before = len(self._words)
        all_words = self._words + new_words
        counted = [w for w in all_words[-WINDOW:] if w not in self._skip_words]
        g["distinct2"] = self._distinct(counted, 2)
        g["distinct3"] = self._distinct(counted, 3)
        start = max(0, before - 3)
        seg4 = []
        for i in range(start, len(all_words) - 3):
            gram = tuple(all_words[i:i + 4])
            seg4.append(gram)
        repeated, run, longest = 0, 0, 0
        considered = 0
        for gram in seg4:
            if gram in self._quoted4 or any(w in self._skip_words for w in gram):
                run = 0
                self._seen4.add(gram)
                continue
            considered += 1
            if gram in self._seen4:
                repeated += 1
                run += 1
                longest = max(longest, run + 3)
            else:
                run = 0
            self._seen4.add(gram)
        g["rep4"] = repeated / considered if considered else 0.0
        g["longest_repeat"] = math.log1p(longest)
        if self._prompt_copy and len(new_words) >= COPY_N:
            grams = _grams(new_words, COPY_N)
            g["copied"] = sum(1 for x in grams if x in self._prompt_copy) / len(grams)
        else:
            g["copied"] = 0.0
        for line in _LINE_SPLIT.split(text):
            key = " ".join(words_of(line))
            if len(key.split()) >= 3:
                self._lines[key] += 1
        g["loop"] = 1.0 if self._lines and max(self._lines.values()) >= 3 else 0.0
        self._words = all_words

        # progress, length and finish
        self.tokens += n_tok
        self.segments += 1
        self.text += text
        self.finished = bool(seg.finished)
        g["share_used"] = self.tokens / self.max_tokens if self.max_tokens else 0.0
        g["length_ratio"] = g["share_used"]
        g["finished"] = 1.0 if seg.finished else 0.0

        # latency
        t = seg.timings or {}
        speed = float(t.get("tokens_per_s") or 0.0)
        g["speed_ratio"] = speed / self.usual_speed if speed and self.usual_speed else 0.0
        p_ms, d_ms = float(t.get("prompt_ms") or 0.0), float(t.get("predicted_ms") or 0.0)
        g["prompt_share"] = p_ms / (p_ms + d_ms) if p_ms + d_ms > 0 else 0.0
        g["cache_share"] = float(t.get("cache_share") or 0.0)

        # checks that can be read early
        n_words = max(1, len(new_words))
        try:
            from src.ai.rewrite_quality import stock_phrases_in
            g["stock_per_100"] = 100.0 * len(stock_phrases_in(text)) / n_words
        except Exception:                                    # noqa: BLE001
            g["stock_per_100"] = 0.0
        low = " " + " ".join(new_words) + " "
        g["barred"] = float(sum(low.count(f" {b} ") for b in self.barred))
        g["flag"] = 1.0 if self.private and any(p.lower() in text.lower()
                                                for p in self.private) else 0.0

        # the settings applied
        if applied is not None:
            self.applied = knobs.check_levels(applied)
        if moves is not None:
            self.moves = tuple(int(m) for m in moves)
        if dwell is not None:
            self.dwell = tuple(int(d) for d in dwell)

        for k, v in g.items():
            self._sums[k] = self._sums.get(k, 0.0) + v
        self._last = g
        return dict(g)

    @staticmethod
    def _distinct(words: Sequence[str], n: int) -> float:
        grams = _grams(words, n)
        return len(set(grams)) / len(grams) if grams else 1.0

    # ── reading ────────────────────────────────────────────────────────

    def last(self) -> Dict[str, float]:
        return dict(self._last)

    def average(self, name: str) -> float:
        return self._sums.get(name, 0.0) / self.segments if self.segments else 0.0

    def values(self) -> Dict[str, float]:
        """Every gauge by its :data:`OBS_LAYOUT` name, unscaled."""
        g = self._last
        v: Dict[str, float] = {n: 0.0 for n in OBS_LAYOUT}
        for t in knobs.TASKS:
            v[f"task_{t}"] = 1.0 if self.task == t else 0.0
        for k in KINDS:
            v[f"kind_{k}"] = 1.0 if self.kind == k else 0.0
        for e in ENGINES:
            v[f"engine_{e}"] = 1.0 if self.engine == e else 0.0
        v["thinking"] = 1.0 if self.thinking else 0.0
        v["log_prompt_tokens"] = math.log1p(self.prompt_tokens) / 10.0
        v["log_max_tokens"] = math.log1p(self.max_tokens) / 10.0
        v["version_index"] = (self.version[0] - 1) / max(1, self.version[1] - 1) \
            if self.version[1] > 1 else 0.0
        v["version_count"] = math.log(self.version[1])
        v["segment_number"] = math.log1p(self.segments)
        v["log_tokens_so_far"] = math.log1p(self.tokens) / 10.0
        for k in ("share_used", "has_logprobs", *_SURPRISAL, "has_entropy", "ent_mean",
                  "ent_var", "distinct2", "distinct3", "rep4", "longest_repeat", "copied",
                  "loop", "length_ratio", "finished", "speed_ratio", "prompt_share",
                  "cache_share", "stock_per_100", "barred", "flag"):
            v[k] = float(g.get(k, 0.0))
        for k in _SURPRISAL:
            v[f"avg_{k}"] = self.average(k)
        v["avg_ent_mean"] = self.average("ent_mean")
        v["avg_rep4"] = self.average("rep4")
        for i, n in enumerate(knobs.NAMES):
            v[f"level_{n}"] = self.applied[i] / max(1, knobs.SIZES[i] - 1)
            v[f"move_{n}"] = float(self.moves[i])
            v[f"dwell_{n}"] = math.log1p(self.dwell[i])
        return v

    def obs(self, scaler: Any = None) -> "Any":
        """The flat vector (``numpy.float32``) in :data:`OBS_LAYOUT` order,
        scaled by ``scaler`` (``(mean, spread)`` arrays, or an object with
        ``.mean`` and ``.spread``) when given, and held in ``[-5, 5]``."""
        import numpy as np
        v = self.values()
        x = np.array([v[n] for n in OBS_LAYOUT], dtype=np.float64)
        if scaler is not None:
            mean = getattr(scaler, "mean", None)
            spread = getattr(scaler, "spread", None)
            if mean is None and isinstance(scaler, (tuple, list)):
                mean, spread = scaler
            mean = np.asarray(mean, dtype=np.float64)
            spread = np.asarray(spread, dtype=np.float64)
            x = (x - mean) / np.where(spread > 0, spread, 1.0)
        x = np.nan_to_num(x, nan=0.0, posinf=5.0, neginf=-5.0)
        return np.clip(x, -5.0, 5.0).astype(np.float32)

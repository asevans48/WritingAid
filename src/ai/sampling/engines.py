"""The engines a sampling episode runs on (piece T.2).

An engine writes one stretch of a reply at the settings it is given
(sampling_controller.md, *The engine*)::

    engine.start(request, seed)
    seg = engine.write(settings, max_tokens)     # a telemetry.Segment
    engine.close()

``per_segment`` says whether the settings may change within one reply.
When it is false, the environment makes each episode one step.

* :class:`FakeEngine`: a seeded Markov text maker over a small
  vocabulary with three themes, whose repetition and surprisal answer the
  four settings the way a model's do. For tests, and for the one test
  that a learner improves on it. **Nothing is trained on it for use.**
* :class:`ReplayEngine`: episodes written before, played back in order.
  It does not answer "what if": a different setting is not simulated
  (``mismatches`` counts the segments asked for at other settings).
* :class:`BoxEngine`: the writer's server, one request at a time, the
  log-probabilities asked for. On a Qwen model of the box with thinking
  off, ``per_segment`` is true by T.1's carry-on route: ``/v1/completions``
  with the prompt written in ChatML (an empty think block) ending in the
  reply so far, and ``drop_params: true``. Otherwise the chat route,
  one step a reply.
* :class:`MlxEngine`: this computer, in-process, holding the on-device
  model's lock (M.1) from :meth:`MlxEngine.start` to
  :meth:`MlxEngine.close`; one generation kept open across segments, its
  sampler and logits processors swapped at each segment (no new prefill),
  true entropy from the whole distribution.

The app may import :class:`BoxEngine` and :class:`MlxEngine` (T.5); it
never imports the fake or the replay engine. No Qt.
"""

from __future__ import annotations

import math
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Protocol, Sequence, Tuple

from src.ai.sampling import knobs
from src.ai.sampling.telemetry import Segment
from src.ai.sampling.verify import Verdict


class Engine(Protocol):
    name: str                         # "fake" | "replay" | "box" | "mlx"
    per_segment: bool                 # can settings change within a reply?
    gauge_engine: str                 # how the gauges file it: "box" or "mlx"

    def start(self, request: Any, seed: int) -> None: ...
    def write(self, settings: knobs.Settings, max_tokens: int) -> Segment: ...
    def close(self) -> None: ...


def segment_dict(seg: Segment) -> Dict[str, Any]:
    """A segment as plain JSON (for a script's own runs, which may keep
    their invented text; the app's log never holds it)."""
    return {"text": seg.text, "tokens": seg.tokens, "logprobs": seg.logprobs,
            "entropies": seg.entropies, "finished": bool(seg.finished),
            "finish_reason": seg.finish_reason, "timings": dict(seg.timings or {})}


def segment_from(d: Dict[str, Any]) -> Segment:
    return Segment(text=str(d.get("text") or ""), tokens=d.get("tokens"),
                   logprobs=d.get("logprobs"), entropies=d.get("entropies"),
                   finished=bool(d.get("finished", True)),
                   finish_reason=str(d.get("finish_reason") or "stop"),
                   timings=dict(d.get("timings") or {}))


def _request_get(request: Any, key: str, default: Any = None) -> Any:
    if isinstance(request, dict):
        return request.get(key, default)
    return getattr(request, key, default)


# ── the fake engine ───────────────────────────────────────────────────

FUNCTION_WORDS: Tuple[str, ...] = (
    "the", "a", "of", "and", "in", "on", "to", "with", "was", "she", "he", "they",
    "then", "slowly", "again", "under", "past")
OFF_WORDS: Tuple[str, ...] = (
    "thing", "stuff", "very", "really", "nice", "maybe", "perhaps", "okay", "kind",
    "just", "lot", "somehow")
STOP = "."
END = "<end>"


@dataclass(frozen=True)
class Theme:
    """What a task can ask the fake engine to write about. ``loop`` is how
    strongly each word pulls one favourite next word (a loop at low
    temperature); ``off`` is how much the off-theme words weigh (drift at
    high temperature); ``boost`` is the theme words' own pull."""
    name: str
    words: Tuple[str, ...]
    boost: float
    loop: float
    off: float


#: Three themes whose best settings differ: the sea loops (it wants a
#: repetition penalty or more temperature); the forest drifts off its few
#: words (it wants the tail cut, and a penalty breaks it); the city is
#: about right at today's settings.
THEMES: Dict[str, Theme] = {
    "sea": Theme("sea", ("tide", "salt", "harbour", "gull", "wave", "rope", "boat", "shore"),
                 boost=2.2, loop=4.2, off=-0.5),
    "forest": Theme("forest", ("pine", "moss", "fern", "owl", "root"),
                    boost=1.8, loop=0.3, off=0.8),
    "city": Theme("city", ("tram", "brick", "lamp", "street", "rain", "window", "crowd", "bell"),
                  boost=2.2, loop=1.6, off=0.2),
}
ALL_THEME_WORDS: Tuple[str, ...] = tuple(w for t in THEMES.values() for w in t.words)
VOCAB: Tuple[str, ...] = FUNCTION_WORDS + ALL_THEME_WORDS + OFF_WORDS + (STOP, END)
_INDEX = {w: i for i, w in enumerate(VOCAB)}
REPETITION_WINDOW = 20        # tokens the penalty looks back over (MLX's default)


class FakeEngine:
    """A seeded Markov text maker standing in for a model.

    The "model" (its transition table) is fixed by ``model_seed``; a reply's
    draws come from the ``seed`` given to :meth:`start`, so the same seed
    and the same settings write the same text, as a model at low
    temperature writes the same reply again. ``force_loop`` writes one line
    over and over whatever the settings (for the shield's test)."""

    name = "fake"
    gauge_engine = "mlx"                   # it reports true entropy, as MLX does

    def __init__(self, *, per_segment: bool = True, model_seed: int = 20261211,
                 force_loop: bool = False, tokens_per_s: float = 60.0):
        import numpy as np
        self.per_segment = bool(per_segment)
        self.force_loop = bool(force_loop)
        self.tokens_per_s = float(tokens_per_s)
        g = np.random.default_rng(model_seed)
        n = len(VOCAB)
        base = g.normal(0.0, 0.6, (n, n))
        fn = [_INDEX[w] for w in FUNCTION_WORDS]
        content = [_INDEX[w] for w in ALL_THEME_WORDS + OFF_WORDS]
        stop, end = _INDEX[STOP], _INDEX[END]
        # a little grammar: content after a function word; a function word
        # or a full stop after content; a capital start after a stop
        for i in range(n):
            if i in fn:
                base[i, content] += 1.5
                base[i, fn] -= 1.0
                base[i, stop] -= 3.0
            else:
                base[i, fn] += 1.2
                base[i, stop] += 2.6
        base[stop, stop] -= 6.0
        base[:, end] = -30.0                  # only after a full stop (in _logits)
        self._base = base
        # each word's favourite next word: the loop at low temperature
        self._favourite = g.integers(0, n - 2, n)
        self._theme_mask = {name: np.isin(np.arange(n), [_INDEX[w] for w in t.words])
                            for name, t in THEMES.items()}
        self._off_mask = np.isin(np.arange(n), [_INDEX[w] for w in OFF_WORDS])
        self._np = np
        self._rng = None
        self._theme = THEMES["city"]
        self._length = 120
        self._written: List[int] = []
        self._closed = True

    # ── the engine ──

    def start(self, request: Any, seed: int) -> None:
        np = self._np
        self._rng = np.random.default_rng(int(seed))
        name = str(_request_get(request, "theme", "city") or "city")
        self._theme = THEMES.get(name, THEMES["city"])
        self._length = max(8, int(_request_get(request, "length", 120) or 120))
        self._written = [_INDEX[STOP]]                         # a reply begins as a sentence
        self._closed = False
        self._first = True

    def _logits(self, prev: int) -> Any:
        np = self._np
        t = self._theme
        row = self._base[prev].copy() + 3.0                     # mostly positive (the penalty's sign)
        row[self._theme_mask[t.name]] += t.boost
        for other, mask in self._theme_mask.items():
            if other != t.name:
                row[mask] -= 1.5
        row[self._off_mask] += t.off
        row[self._favourite[prev]] += t.loop
        if prev == _INDEX[STOP]:
            n = len(self._written) - 1
            row[_INDEX[END]] = 6.0 + 10.0 * (n / self._length - 1.0)
        return row

    def write(self, settings: knobs.Settings, max_tokens: int) -> Segment:
        np = self._np
        if self._rng is None or self._closed:
            raise RuntimeError("start the engine first")
        temp = max(0.05, float(settings.temperature))
        top_p, min_p = float(settings.top_p), float(settings.min_p)
        rp = float(settings.repetition_penalty)
        words: List[str] = []
        lps: List[float] = []
        ents: List[float] = []
        finished = False
        loop_line = ("the", "tide", "comes", "in", STOP) if self.force_loop else None
        for _ in range(max(0, int(max_tokens))):
            prev = self._written[-1]
            logits = self._logits(prev)
            if rp != 1.0:
                recent = set(self._written[-REPETITION_WINDOW:]) - {_INDEX[STOP]}
                for i in recent:
                    logits[i] = logits[i] / rp if logits[i] > 0 else logits[i] * rp
            z = logits / temp
            z = z - z.max()
            p = np.exp(z)
            p /= p.sum()
            logp = np.log(np.maximum(p, 1e-30))
            keep = np.ones_like(p, dtype=bool)
            if min_p > 0:
                keep &= p >= min_p * p.max()
            if top_p < 1.0:
                order = np.argsort(-p, kind="stable")
                cum = np.cumsum(p[order])
                cut = order[cum - p[order] >= top_p]           # past the nucleus
                keep[cut] = False
            q = np.where(keep, p, 0.0)
            q /= q.sum()
            u = self._rng.random()
            if loop_line is not None:
                word = loop_line[len(self._written) % len(loop_line)]
                i = _INDEX.get(word, _INDEX["the"])
            else:
                i = int(np.searchsorted(np.cumsum(q), u, side="right"))
                i = min(i, len(VOCAB) - 1)
            if VOCAB[i] == END:
                finished = True
                break
            words.append(VOCAB[i])
            lps.append(float(logp[i]))
            ents.append(float(-(p * logp).sum()))
            self._written.append(i)
        text = " ".join(words).replace(" .", ".")
        if text and self._written and len(self._written) - len(words) > 1:
            text = " " + text                                  # carried on from before
        n = len(words)
        timings = {"prompt_ms": 120.0 if self._first else 8.0,
                   "predicted_ms": 1000.0 * n / self.tokens_per_s,
                   "tokens_per_s": self.tokens_per_s,
                   "cache_share": 0.0 if self._first else 0.9}
        self._first = False
        reason = "stop" if finished else "segment"         # the cut is the environment's
        return Segment(text=text, tokens=words, logprobs=lps, entropies=ents,
                       finished=finished, finish_reason=reason, timings=timings)

    def close(self) -> None:
        self._closed = True

    # ── its verifier: on theme, not looping, the right length ──

    def verify(self, task: Any, text: str, finish: str = "") -> Verdict:
        theme = THEMES.get(str(_request_get(task, "theme", "city") or "city"), THEMES["city"])
        length = max(8, int(_request_get(task, "length", 120) or 120))
        words = [w for w in re.findall(r"[a-z<>]+", (text or "").lower())]
        if not words:
            return Verdict(score=0.0, parts={"on_theme": 0.0, "not_looping": 0.0,
                                             "right_length": 0.0},
                           hard_failure=True, why=["empty"])
        content = [w for w in words if w not in FUNCTION_WORDS]
        share = sum(1 for w in content if w in theme.words) / len(content) if content else 0.0
        on_theme = min(1.0, max(0.0, (share - 0.5) / 0.4))
        grams = [tuple(words[i:i + 3]) for i in range(len(words) - 2)]
        distinct3 = len(set(grams)) / len(grams) if grams else 1.0
        not_looping = min(1.0, max(0.0, (distinct3 - 0.6) / 0.32))
        n = len(words) + (text or "").count(".")
        if finish == "stop":
            right = 1.0 if 0.6 <= n / length <= 1.5 else 0.5
        else:
            right = 0.0
        parts = {"on_theme": on_theme, "not_looping": not_looping, "right_length": right}
        return Verdict(score=sum(parts.values()) / 3.0, parts=parts)


# ── the replay engine ─────────────────────────────────────────────────

@dataclass
class Recorded:
    """One episode written before: its request, the levels each segment
    was written at, and the segments."""
    request: Any
    segments: List[Segment]
    applied: List[Tuple[int, ...]] = field(default_factory=list)
    gauge_engine: str = "box"


class ReplayEngine:
    """Plays recorded episodes back, one after another, in order. Each
    :meth:`start` takes the next episode (the seed is ignored); each
    :meth:`write` gives its next segment whatever the settings, and counts
    in ``mismatches`` a segment asked for at other levels than it was
    written at. It never invents a segment: past the last one it gives an
    empty, finished one."""

    name = "replay"

    def __init__(self, episodes: Iterable[Recorded], *, per_segment: bool = True,
                 base_temperature: float = 0.7):
        self.episodes: List[Recorded] = list(episodes)
        self.per_segment = bool(per_segment)
        self.base_temperature = float(base_temperature)
        self.gauge_engine = self.episodes[0].gauge_engine if self.episodes else "box"
        self.mismatches = 0
        self._next = 0
        self._current: Optional[Recorded] = None
        self._seg = 0

    @classmethod
    def from_records(cls, records: Iterable[Dict[str, Any]], **kw: Any) -> "ReplayEngine":
        """From a script's own JSON episodes: ``{"request", "segments":
        [segment_dict…], "applied": [[levels]…], "engine"}``."""
        eps = [Recorded(request=r.get("request") or {},
                        segments=[segment_from(s) for s in (r.get("segments") or [])],
                        applied=[tuple(int(x) for x in a) for a in (r.get("applied") or [])],
                        gauge_engine=str(r.get("engine") or "box"))
               for r in records if isinstance(r, dict)]
        return cls(eps, **kw)

    def __len__(self) -> int:
        return len(self.episodes)

    def start(self, request: Any, seed: int) -> None:
        if self._next >= len(self.episodes):
            raise IndexError("no recorded episode left to replay")
        self._current = self.episodes[self._next]
        self.gauge_engine = self._current.gauge_engine
        self._next += 1
        self._seg = 0

    @property
    def request(self) -> Any:
        return self._current.request if self._current else None

    def write(self, settings: knobs.Settings, max_tokens: int) -> Segment:
        ep = self._current
        if ep is None:
            raise RuntimeError("start the engine first")
        if self._seg >= len(ep.segments):
            return Segment(text="", tokens=[], logprobs=[], entropies=None, finished=True,
                           finish_reason="stop", timings={})
        if self._seg < len(ep.applied):
            want = knobs.settings_of(ep.applied[self._seg], self.base_temperature)
            if want != settings:
                self.mismatches += 1
        seg = ep.segments[self._seg]
        self._seg += 1
        return seg

    def close(self) -> None:
        self._current = None


# ── the box ───────────────────────────────────────────────────────────

#: The box's Qwen models (T.1: ``fast`` is a Qwen 3.8 "flash"; ``critic``
#: took the same route and shared its cache). Any model whose name says
#: Qwen is taken as one too.
CARRY_ON_MODELS: Tuple[str, ...] = ("fast", "critic")
_box_lock = threading.Lock()          # one request at a time, from this process


def is_qwen(model: str) -> bool:
    m = (model or "").lower()
    return m in CARRY_ON_MODELS or "qwen" in m


def chatml(messages: Sequence[Dict[str, str]], reply_so_far: str = "",
           thinking: bool = False) -> str:
    """The prompt in the Qwen model's own template, ending in the reply so
    far; thinking off is an empty think block (T.1's carry-on route)."""
    out = []
    for m in messages:
        role = str(m.get("role") or "user")
        out.append(f"<|im_start|>{role}\n{m.get('content') or ''}<|im_end|>\n")
    out.append("<|im_start|>assistant\n")
    if not thinking:
        out.append("<think>\n\n</think>\n\n")
    return "".join(out) + (reply_so_far or "")


def _logprobs_of(choice: Dict[str, Any]) -> Tuple[Optional[List[str]], Optional[List[float]]]:
    lp = choice.get("logprobs") or {}
    if not isinstance(lp, dict):
        return None, None
    content = lp.get("content")
    if isinstance(content, list) and content:
        toks = [str(c.get("token", "")) for c in content if isinstance(c, dict)]
        vals = [float(c["logprob"]) for c in content
                if isinstance(c, dict) and isinstance(c.get("logprob"), (int, float))]
        return (toks or None), (vals if len(vals) == len(content) else None)
    toks, vals = lp.get("tokens"), lp.get("token_logprobs")
    if isinstance(toks, list) and isinstance(vals, list) and len(toks) == len(vals) and toks:
        if all(isinstance(v, (int, float)) for v in vals):
            return [str(t) for t in toks], [float(v) for v in vals]
        return [str(t) for t in toks], None
    return None, None


def _timings_of(data: Dict[str, Any], elapsed_ms: float, n: int) -> Dict[str, float]:
    t = data.get("timings") if isinstance(data.get("timings"), dict) else {}
    if t:
        pn, cn = float(t.get("prompt_n") or 0.0), float(t.get("cache_n") or 0.0)
        return {"prompt_ms": float(t.get("prompt_ms") or 0.0),
                "predicted_ms": float(t.get("predicted_ms") or 0.0),
                "tokens_per_s": float(t.get("predicted_per_second") or 0.0),
                "cache_share": cn / (pn + cn) if pn + cn > 0 else 0.0}
    return {"prompt_ms": 0.0, "predicted_ms": elapsed_ms,
            "tokens_per_s": 1000.0 * n / elapsed_ms if elapsed_ms > 0 and n else 0.0,
            "cache_share": 0.0}


class BoxEngine:
    """The writer's server (an OpenAI-compatible address ending in ``/v1``).

    ``per_segment`` is true for a Qwen model of the box with thinking off
    (T.1's carry-on route), unless ``carry_on`` says otherwise. ``post``
    stands in for the network in tests: ``post(url, payload) -> dict``.
    One request at a time; the seed is sent but does not repeat a reply on
    the box (T.1), so a comparison there is by many draws."""

    name = "box"
    gauge_engine = "box"

    def __init__(self, url: str, model: str, api_key: str = "", *,
                 carry_on: Optional[bool] = None, thinking: bool = False,
                 timeout: float = 120.0, post: Optional[Callable[[str, Dict[str, Any]],
                                                                  Dict[str, Any]]] = None):
        from src.ai import model_server
        self.url = model_server.normalize_url(url)
        self.model = model
        self._key = api_key
        self.thinking = bool(thinking)
        self.timeout = float(timeout)
        self.per_segment = (is_qwen(model) and not self.thinking) if carry_on is None \
            else bool(carry_on and not self.thinking)
        self._post = post
        self._messages: List[Dict[str, str]] = []
        self._so_far = ""
        self._seed = 0
        self._done = False
        self._ask_logprobs = True
        self.requests = 0

    def _send(self, route: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self.url}/{route}"
        with _box_lock:
            self.requests += 1
            if self._post is not None:
                return self._post(url, payload)
            from src.ai import model_server
            return model_server._request(url, self._key, payload, timeout=self.timeout)

    def start(self, request: Any, seed: int) -> None:
        msgs = _request_get(request, "messages")
        if not msgs:
            prompt = str(_request_get(request, "prompt", "") or "")
            msgs = [{"role": "user", "content": prompt}]
        self._messages = [dict(m) for m in msgs]
        self._so_far = ""
        self._seed = int(seed)
        self._done = False

    def _payload(self, settings: knobs.Settings, max_tokens: int) -> Dict[str, Any]:
        p: Dict[str, Any] = {"model": self.model, "max_tokens": int(max_tokens),
                             "temperature": float(settings.temperature), "seed": self._seed}
        p.update(settings.sampling())
        if self._ask_logprobs and float(settings.temperature) > 0:
            p["logprobs"] = True                 # refused at temperature 0 (T.1)
        return p

    def write(self, settings: knobs.Settings, max_tokens: int) -> Segment:
        from src.ai import model_server
        if self._done:
            return Segment(text="", tokens=[], logprobs=None, finished=True,
                           finish_reason="stop", timings={})
        p = self._payload(settings, max_tokens)
        if self.per_segment:
            route = "completions"
            p.update({"prompt": chatml(self._messages, self._so_far, self.thinking),
                      "drop_params": True})
        else:
            route = "chat/completions"
            p["messages"] = self._messages
        t0 = time.perf_counter()
        try:
            data = self._send(route, p)
        except model_server.ServerError as e:
            if e.kind != "bad" or "logprobs" not in p:
                raise
            self._ask_logprobs = False           # asked again without, as the app does
            p.pop("logprobs", None)
            data = self._send(route, p)
        elapsed = (time.perf_counter() - t0) * 1000.0
        choice = (data.get("choices") or [{}])[0] or {}
        if self.per_segment:
            text = str(choice.get("text") or "")
        else:
            text = model_server.reply_text(data)
        toks, lps = _logprobs_of(choice)
        reason = str(choice.get("finish_reason") or "")
        finished = reason == "stop" or (not self.per_segment and reason != "length")
        if self.per_segment and reason == "length":
            reason = "segment"
        self._so_far += text
        self._done = finished or not self.per_segment
        n = len(toks) if toks else len(text.split())
        return Segment(text=text, tokens=toks, logprobs=lps, entropies=None,
                       finished=finished, finish_reason="stop" if finished else
                       (reason or "length"), timings=_timings_of(data, elapsed, n))

    def close(self) -> None:
        self._done = True


# ── this computer ─────────────────────────────────────────────────────

class _Swappable:
    """A sampler and logits processors that can change between segments of
    one open generation."""

    def __init__(self):
        self.sampler: Optional[Callable] = None
        self.processors: List[Callable] = []

    def sample(self, logprobs: Any) -> Any:
        return self.sampler(logprobs)

    def process(self, tokens: Any, logits: Any) -> Any:
        for f in self.processors:
            logits = f(tokens, logits)
        return logits


def _lp_and_entropy(lp: Any, token: int) -> Tuple[float, float]:
    """The written token's log-probability and the entropy of the whole
    distribution, from MLX's (or a stand-in's) log-probability vector."""
    try:
        import mlx.core as mx                                     # noqa: F401
        if type(lp).__module__.startswith("mlx"):
            return (float(lp[token].item()), float((-(mx.exp(lp) * lp).sum()).item()))
    except Exception:                                             # noqa: BLE001
        pass
    import numpy as np
    v = np.asarray(lp, dtype=np.float64).ravel()
    return float(v[int(token)]), float(-(np.exp(v) * v).sum())


class MlxEngine:
    """The on-device model, in-process. ``model`` and ``tokenizer`` are a
    loaded pair (``mlx_utils.load_mlx_model``); ``stream``, ``make_sampler``
    and ``make_processors`` stand in for ``mlx_lm``'s in tests. The prompt
    is the request's ``prompt`` or its ``messages`` through the
    tokenizer's chat template."""

    name = "mlx"
    gauge_engine = "mlx"
    per_segment = True

    def __init__(self, model: Any, tokenizer: Any, *, model_id: str = "", max_reply: int = 4096,
                 stream: Optional[Callable] = None, make_sampler: Optional[Callable] = None,
                 make_processors: Optional[Callable] = None):
        self.model, self.tokenizer = model, tokenizer
        self.model_id = model_id
        self.max_reply = int(max_reply)
        self._stream, self._make_sampler, self._make_processors = (
            stream, make_sampler, make_processors)
        self._gen = None
        self._swap = _Swappable()
        self._took_lock = False
        self._done = True
        self._first = True

    def _funcs(self) -> Tuple[Callable, Callable, Callable]:
        if self._stream is None or self._make_sampler is None or self._make_processors is None:
            from src.ai.mlx_utils import guard_torchvision_if_mismatched
            guard_torchvision_if_mismatched()
            from src.utils.heavy_imports import load_quietly
            load_quietly("mlx_lm")
            from mlx_lm import stream_generate
            from mlx_lm.sample_utils import make_logits_processors, make_sampler
            self._stream = self._stream or stream_generate
            self._make_sampler = self._make_sampler or make_sampler
            self._make_processors = self._make_processors or make_logits_processors
        return self._stream, self._make_sampler, self._make_processors

    def _prompt(self, request: Any) -> str:
        prompt = _request_get(request, "prompt")
        msgs = _request_get(request, "messages")
        if msgs and hasattr(self.tokenizer, "apply_chat_template"):
            # the app's own way in: Gemma 4's thinking off, as the app asks
            from src.ai.chat_template_fallbacks import apply_chat_template_safe
            return apply_chat_template_safe(self.tokenizer, list(msgs),
                                            model_id=self.model_id)
        return str(prompt or "")

    def start(self, request: Any, seed: int) -> None:
        from src.ai import device_lock
        self.close()
        self._took_lock = not device_lock.held()
        device_lock.acquire()                                     # held until close()
        try:
            stream, _, _ = self._funcs()
            try:
                import mlx.core as mx
                mx.random.seed(int(seed) % (2 ** 31))
            except Exception:                                     # noqa: BLE001
                pass
            self._swap = _Swappable()
            self._gen = iter(stream(self.model, self.tokenizer, self._prompt(request),
                                    max_tokens=self.max_reply, sampler=self._swap.sample,
                                    logits_processors=[self._swap.process]))
            self._done = False
            self._first = True
        except Exception:
            self.close()
            raise

    def write(self, settings: knobs.Settings, max_tokens: int) -> Segment:
        if self._gen is None or self._done:
            return Segment(text="", tokens=[], logprobs=[], entropies=[], finished=True,
                           finish_reason="stop", timings={})
        _, make_sampler, make_processors = self._funcs()
        self._swap.sampler = make_sampler(temp=float(settings.temperature),
                                          top_p=float(settings.top_p),
                                          min_p=float(settings.min_p))
        rp = float(settings.repetition_penalty)
        self._swap.processors = list(make_processors(repetition_penalty=rp)) if rp != 1.0 \
            else []
        text, toks, lps, ents = "", [], [], []
        finished, reason = False, "segment"
        tps, prompt_tps, prompt_n = 0.0, 0.0, 0
        t0 = time.perf_counter()
        for _ in range(max(0, int(max_tokens))):
            try:
                r = next(self._gen)
            except StopIteration:
                finished, reason = True, "stop"
                break
            text += r.text or ""
            if r.finish_reason is None or r.text:
                try:
                    lp, ent = _lp_and_entropy(r.logprobs, r.token)
                    toks.append(r.text or "")
                    lps.append(lp)
                    ents.append(ent)
                except Exception:                                 # noqa: BLE001
                    pass
            tps = float(getattr(r, "generation_tps", 0.0) or 0.0)
            prompt_tps = float(getattr(r, "prompt_tps", 0.0) or 0.0)
            prompt_n = int(getattr(r, "prompt_tokens", 0) or 0)
            if r.finish_reason:
                finished = r.finish_reason == "stop"
                reason = "stop" if finished else "length"
                break
        total = (time.perf_counter() - t0) * 1000.0
        p_ms = 1000.0 * prompt_n / prompt_tps if self._first and prompt_tps else 0.0
        self._first = False
        if finished or reason == "length":
            self._done = True
        return Segment(text=text, tokens=toks or None, logprobs=lps or None,
                       entropies=ents or None, finished=finished, finish_reason=reason,
                       timings={"prompt_ms": p_ms, "predicted_ms": max(0.0, total - p_ms),
                                "tokens_per_s": tps, "cache_share": 0.0 if p_ms else 1.0})

    def close(self) -> None:
        gen, self._gen = self._gen, None
        self._done = True
        if gen is not None:
            try:
                gen.close()
            except Exception:                                     # noqa: BLE001
                pass
        if self._took_lock:
            from src.ai import device_lock
            device_lock.release()
            self._took_lock = False

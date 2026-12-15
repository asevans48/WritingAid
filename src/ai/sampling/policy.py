"""The per-reply policy (piece T.2b): two heads, one choice.

sampling_controller.md, *The per-reply model, exactly*.

* :class:`Model`: two :class:`posterior.LinearPosterior` heads on the same
  features (``features.phi``): ``verifier`` (every episode; target
  ``R_end``, the end parts of the reward) and ``human`` (only episodes the
  writer answered; target the answer's worth, ``RewardConfig.human``).
  A head for each complaint (flat, rambling, repeats, off the point) is
  kept **for the report only**; none enters the choice. They learn from
  the same answered episodes as the human head (target 1 for their own
  label, else 0), so they share its precision ``A`` and keep only their
  own ``b`` (:meth:`Model.complaint_weights`): an answer costs one
  matrix solve, not five. It counts how
  often each level of each setting was seen per task family (the
  ``allowed`` envelope) and how many answers each family has.
  For a context ``c`` and an action with action part ``u`` (today's is
  zero)::

      gain   = u·w_v + h·(u·w_h)                                h = 1.0
      spread = sqrt(σ_v²·uᵀA_v⁻¹u + h²·σ_h²·uᵀA_h⁻¹u)

  The human term enters only for a family with at least
  :data:`HUMAN_MIN` answers; before that the choice is the verifier
  head's alone (section 3 of the checklist asks about the figure).
* :class:`LinearPolicy`: ``act(c, allowed, explore)`` takes the allowed
  action with the best ``score = gain − κ·spread`` (κ = 1.0) **only if
  that score is above 0**, else today (whose score is exactly 0). With
  ``explore``, with probability ε (0.05; 0.1 for a chat reply,
  question T (d)) the neighbour (one level away in one setting) with the
  largest spread. Returns :class:`Choice`. ``unsure(c)``: the largest
  spread among the best three actions (T.1b's question, T.1c's worth).
* :class:`Fixed`: today's settings, probability 1.
* :meth:`Policy.load` / :func:`save`: one ``.npz``; a file of another
  ``features.FEATURES_VERSION`` or ``telemetry.OBS_VERSION``, or one that
  cannot be read, gives :class:`Fixed`. Written to a temporary file and
  swapped in.
* :func:`episodes` and :meth:`Model.learn`: logged steps (``log.read``)
  to one row per episode: the first step's context and applied levels,
  the last step's end parts, the answer and its label.
* :func:`report`: the twenty largest weights against their spread, by
  name, and for each task family the action chosen, its gain and spread.

NumPy only: the app may import it. No Qt, no Gymnasium, no model call.
"""

from __future__ import annotations

import io
import math
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, NamedTuple, Optional, Sequence, Tuple

import numpy as np

from src.ai.sampling import features, knobs, posterior, telemetry
from src.ai.sampling.posterior import LinearPosterior

KAPPA = 1.0               # spreads taken off the gain: the low end of the interval
H = 1.0                   # the human head's weight beside the verifier's
N_MIN = 20                # each level of an action seen this often for the family
HUMAN_MIN = 20            # answers a family needs before the human head counts
EPSILON = 0.05            # the chance of trying a neighbour
EPSILON_CHAT = 0.10       # on a chat reply (question T (d): one in ten at most)
RHO_APP = 0.999           # the forgetting factor in the app (1.0 offline)
COMPLAINTS: Tuple[str, ...] = ("flat", "rambling", "repeats", "off_point")
END_PARTS: Tuple[str, ...] = ("verifier", "length_band", "finished", "hard_failure")
POLICY_VERSION = 1

_ALL = np.asarray(features.ALL)                                   # (320, 4)
_MAXLV = max(knobs.SIZES)


class Choice(NamedTuple):
    levels: Tuple[int, ...]
    probability: float        # of the action taken, under the policy that took it
    gain: float               # over today
    spread: float
    explored: bool


def _quad(U: np.ndarray, S: np.ndarray) -> np.ndarray:
    """``uᵀSu`` for every row ``u`` of ``U`` (one matrix product, not einsum's loops)."""
    return np.sum((U @ S) * U, axis=1)


def _today_choice() -> Choice:
    return Choice(features.TODAY, 1.0, 0.0, 0.0, False)


def _head(rho: float, f: Any = features) -> LinearPosterior:
    return LinearPosterior(f.prior(), rho=rho, features_version=f.FEATURES_VERSION)


def feats_of(arrays: Dict[str, Any]) -> Any:
    """The features set a kept model was learned on: ``features`` when the
    file names none, T.6's ``voice_features`` for "voice"; None for a set
    this app does not know."""
    got = arrays.get("features_set") if hasattr(arrays, "get") else None
    if got is None:
        return features
    name = str(np.asarray(got).ravel()[0])
    from src.ai.sampling import voice_features
    return voice_features if name == voice_features.SET else None


class Model:
    """The two heads (and the complaint heads, for the report)."""

    def __init__(self, rho: float = 1.0, *, kappa: float = KAPPA, h: float = H,
                 n_min: int = N_MIN, human_min: int = HUMAN_MIN, feats: Any = None):
        #: The features set: ``features`` (the six families), or T.6's
        #: ``voice_features`` (the two that ask for a voice).
        self.f = feats if feats is not None else features
        self.rho = float(rho)
        self.kappa = float(kappa)
        self.h = float(h)
        self.n_min = int(n_min)
        self.human_min = int(human_min)
        self.verifier = _head(rho, self.f)
        self.human = _head(rho, self.f)
        #: The complaint heads' ``b`` (they share the human head's ``A``).
        self.complaints: Dict[str, np.ndarray] = {k: np.zeros(self.f.DIM) for k in COMPLAINTS}
        self.seen = np.zeros((len(self.f.TASKS), len(knobs.NAMES), _MAXLV), dtype=np.int64)
        self.answers = np.zeros(len(self.f.TASKS), dtype=np.int64)
        self.refused = 0

    # ── learning ──

    def observe(self, c: Sequence[float], levels: Sequence[int], *,
                verifier: Optional[float] = None, human: Optional[float] = None,
                label: Optional[str] = None, weight: float = 1.0) -> bool:
        """One episode: its verifier reward, and the writer's answer's worth
        (and label) when there is one; either may come alone (an answer
        arrives later than its episode). A NaN or infinite value, a context
        or levels that cannot be read, refuse the whole call: nothing
        changes and False is returned."""
        try:
            c = np.asarray(c, dtype=float).ravel()
            lv = knobs.check_levels(levels)
            if c.shape != (self.f.CONTEXT_DIM,) or not np.all(np.isfinite(c)):
                raise ValueError("context")
            for v in (verifier, human, weight):
                if v is not None and not math.isfinite(float(v)):
                    raise ValueError("not finite")
            if verifier is None and human is None:
                raise ValueError("nothing to learn")
        except (TypeError, ValueError):
            self.refused += 1
            return False
        x = self.f.phi(c, lv)
        fam = self.f.task_of(c)
        ok = True
        if verifier is not None:
            ok = self.verifier.update(x, float(verifier), weight)
            if ok and fam is not None:
                f = self.f.TASKS.index(fam)
                for i, level in enumerate(lv):
                    self.seen[f, i, level] += 1
        if ok and human is not None:
            if self.human.update(x, float(human), weight):
                if fam is not None:
                    self.answers[self.f.TASKS.index(fam)] += 1
                rho = self.human.rho
                for k in COMPLAINTS:
                    self.complaints[k] = rho * self.complaints[k] + \
                        float(weight) * x * (1.0 if label == k else 0.0)
            else:
                ok = False
        if not ok:
            self.refused += 1
            return False
        self.ready()
        return True

    def ready(self) -> None:
        """Work out each head's ``A⁻¹`` now (an update runs in a background
        step), so that :meth:`gains`, and so a choice at the start of a
        reply, never has to."""
        for head in (self.verifier, self.human):
            head._solve()

    def fit(self, contexts: Sequence[Sequence[float]], levels: Sequence[Sequence[int]],
            verifier: Sequence[float]) -> int:
        """Every episode in order with no forgetting (``ρ = 1``, offline, as
        T.3 fits); the number taken in."""
        rho = self.verifier.rho
        self.verifier.rho = 1.0
        try:
            return sum(bool(self.observe(c, lv, verifier=float(r)))
                       for c, lv, r in zip(contexts, levels, verifier))
        finally:
            self.verifier.rho = rho

    def learn(self, steps: Iterable[Dict[str, Any]], config: Any = None) -> int:
        """Every episode in ``steps`` (``log.read``'s rows); the number taken in."""
        n = 0
        for ep in episodes(steps, config):
            n += bool(self.observe(ep["c"], ep["levels"], verifier=ep["verifier"],
                                   human=ep["human"], label=ep["label"]))
        return n

    # ── what it says ──

    def uses_human(self, c: Sequence[float]) -> bool:
        fam = self.f.task_of(c)
        return fam is not None and self.h != 0 and \
            int(self.answers[self.f.TASKS.index(fam)]) >= self.human_min

    def gains(self, c: Sequence[float]) -> Tuple[np.ndarray, np.ndarray]:
        """(gain, spread) over today for all 320 actions, in ``self.f.ALL``'s order."""
        c = np.asarray(c, dtype=float)
        U = self.f.action_matrix(c)
        C = self.f.CONTEXT_DIM
        w, Ainv = self.verifier._solve()
        gain = U @ w[C:]
        var = self.verifier.sigma2 * _quad(U, Ainv[C:, C:])
        if self.uses_human(c):
            wh, Ah = self.human._solve()
            gain = gain + self.h * (U @ wh[C:])
            var = var + self.h ** 2 * self.human.sigma2 * _quad(U, Ah[C:, C:])
        return gain, np.sqrt(np.maximum(var, 0.0))

    def allowed(self, c: Sequence[float]) -> np.ndarray:
        """The actions each of whose levels was seen at least ``n_min``
        times for the context's task family; today always."""
        mask = np.zeros(len(self.f.ALL), dtype=bool)
        fam = self.f.task_of(c)
        if fam is not None:
            seen = self.seen[self.f.TASKS.index(fam)]
            counts = seen[np.arange(len(knobs.NAMES))[None, :], _ALL]       # (320, 4)
            mask = np.all(counts >= self.n_min, axis=1)
        mask[self.f.TODAY_INDEX] = True
        return mask

    def complaint_weights(self) -> Dict[str, np.ndarray]:
        """Each complaint head's posterior mean, ``A_h⁻¹ b_k``: for reports only."""
        Ainv = self.human._solve()[1]
        return {k: Ainv @ b for k, b in self.complaints.items()}

    # ── keeping it ──

    def to_arrays(self) -> Dict[str, np.ndarray]:
        out: Dict[str, np.ndarray] = {}
        heads = {"verifier": self.verifier, "human": self.human}
        for name, head in heads.items():
            for key, arr in head.to_arrays().items():
                out[f"{name}.{key}"] = arr
        out["complaints"] = np.vstack([self.complaints[k] for k in COMPLAINTS])
        out["seen"] = self.seen.copy()
        out["answers"] = self.answers.copy()
        out["settings"] = np.array([self.rho, self.kappa, self.h, float(self.n_min),
                                    float(self.human_min), float(self.refused)])
        out["features_version"] = np.array([self.f.FEATURES_VERSION])
        if self.f is not features:                   # T.6: which set (none: features)
            out["features_set"] = np.array([str(self.f.SET)])
        out["obs_version"] = np.array([telemetry.OBS_VERSION])
        out["policy_version"] = np.array([POLICY_VERSION])
        return out

    @classmethod
    def from_arrays(cls, arrays: Dict[str, Any]) -> Optional["Model"]:
        """None for another features or observation version, or anything unreadable."""
        try:
            f = feats_of(arrays)
            if f is None:
                return None
            if int(np.asarray(arrays["features_version"]).ravel()[0]) != f.FEATURES_VERSION:
                return None
            if int(np.asarray(arrays["obs_version"]).ravel()[0]) != telemetry.OBS_VERSION:
                return None
            s = np.asarray(arrays["settings"], dtype=float).ravel()
            m = cls(float(s[0]), kappa=float(s[1]), h=float(s[2]), n_min=int(s[3]),
                    human_min=int(s[4]), feats=f)
            m.refused = int(s[5])

            def head(name: str) -> LinearPosterior:
                part = {k.split(".", 1)[1]: arrays[k] for k in arrays
                        if k.startswith(name + ".")}
                got = posterior.from_arrays(part, f.FEATURES_VERSION)
                if got is None or got.d != f.DIM:
                    raise ValueError(name)
                return got

            m.verifier = head("verifier")
            m.human = head("human")
            comp = np.asarray(arrays["complaints"], dtype=float)
            if comp.shape != (len(COMPLAINTS), f.DIM) or not np.all(np.isfinite(comp)):
                return None
            m.complaints = {k: comp[i].copy() for i, k in enumerate(COMPLAINTS)}
            seen = np.asarray(arrays["seen"], dtype=np.int64)
            answers = np.asarray(arrays["answers"], dtype=np.int64)
            if seen.shape != m.seen.shape or answers.shape != m.answers.shape:
                return None
            m.seen, m.answers = seen, answers
            m.ready()
            return m
        except Exception:
            return None


# ── the policies ──────────────────────────────────────────────────────

class Policy:
    """What chooses the settings for a reply."""

    name = "policy"

    def act(self, c: Sequence[float], allowed: Any = None, explore: bool = False, **_kw: Any
            ) -> Choice:
        raise NotImplementedError

    def unsure(self, c: Sequence[float]) -> float:
        return 0.0

    @staticmethod
    def load(path: Any) -> "Policy":
        """The policy kept at ``path``; :class:`Fixed` when there is none,
        it cannot be read, or it was kept for another features or
        observation version."""
        try:
            with np.load(Path(path), allow_pickle=False) as z:
                arrays = {k: z[k] for k in z.files}
            model = Model.from_arrays(arrays)
            if model is None:
                return Fixed()
            eps = arrays.get("epsilon")
            kw = {}
            if eps is not None:
                e = np.asarray(eps, dtype=float).ravel()
                kw = {"epsilon": float(e[0]), "epsilon_chat": float(e[1])}
            pol = LinearPolicy(model, **kw)
            if "run" in arrays:
                pol.run = str(np.asarray(arrays["run"]).ravel()[0])
            return pol
        except Exception:
            return Fixed()


class Fixed(Policy):
    """Today's settings, probability 1: every fallback."""

    name = "fixed"

    def act(self, c: Sequence[float] = (), allowed: Any = None, explore: bool = False,
            **_kw: Any) -> Choice:
        return _today_choice()


class LinearPolicy(Policy):
    """The cautious choice from :class:`Model`."""

    name = "linear-v1"

    def __init__(self, model: Optional[Model] = None, *, epsilon: float = EPSILON,
                 epsilon_chat: float = EPSILON_CHAT, seed: Optional[int] = None):
        self.model = model if model is not None else Model()
        self.epsilon = float(epsilon)
        self.epsilon_chat = float(epsilon_chat)
        self.rng = np.random.default_rng(seed)
        self.run = ""                 # the run it was learned from (T.3), kept in the file

    def _mask(self, c: Sequence[float], allowed: Any) -> np.ndarray:
        if allowed is None:
            return self.model.allowed(c)
        arr = np.asarray(allowed)
        if arr.dtype == bool and arr.shape == (len(self.model.f.ALL),):
            mask = arr.copy()
        else:
            mask = np.zeros(len(self.model.f.ALL), dtype=bool)
            for lv in allowed:
                mask[self.model.f.index_of(lv)] = True
        mask[self.model.f.TODAY_INDEX] = True
        return mask

    def scores(self, c: Sequence[float]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        gain, spread = self.model.gains(c)
        score = gain - self.model.kappa * spread
        score[self.model.f.TODAY_INDEX] = 0.0
        return score, gain, spread

    def act(self, c: Sequence[float], allowed: Any = None, explore: bool = False, *,
            epsilon: Optional[float] = None, rng: Optional[np.random.Generator] = None
            ) -> Choice:
        fam = self.model.f.task_of(c)
        if fam is None:                           # an exact task, or none: the controller is off
            return _today_choice()
        score, gain, spread = self.scores(c)
        mask = self._mask(c, allowed)
        masked = np.where(mask, score, -np.inf)
        best = int(np.argmax(masked))
        k = best if masked[best] > 0.0 else self.model.f.TODAY_INDEX
        if not explore:
            return Choice(self.model.f.ALL[k], 1.0, float(gain[k]), float(spread[k]), False)
        eps = epsilon if epsilon is not None else (
            self.epsilon_chat if fam == "chat" else self.epsilon)
        rng = rng if rng is not None else self.rng
        if eps > 0 and rng.random() < eps:
            near = [self.model.f.index_of(n) for n in self.model.f.neighbours(self.model.f.ALL[k])]
            j = max(near, key=lambda i: spread[i])
            return Choice(self.model.f.ALL[j], float(eps), float(gain[j]), float(spread[j]), True)
        return Choice(self.model.f.ALL[k], float(1.0 - eps), float(gain[k]), float(spread[k]), False)

    def unsure(self, c: Sequence[float]) -> float:
        """The largest spread among the best three actions by score."""
        if self.model.f.task_of(c) is None:
            return 0.0
        score, _gain, spread = self.scores(c)
        top = np.argsort(-score, kind="stable")[:3]
        return float(spread[top].max())


def save(policy: LinearPolicy, path: Any, run: str = "") -> bool:
    """Keep ``policy`` at ``path`` (``.npz``), written to a temporary file
    beside it and swapped in, so an interrupted write leaves the old file
    whole. ``run`` names the run it was learned from. False when it could
    not be written."""
    path = Path(path)
    arrays = policy.model.to_arrays()
    arrays["epsilon"] = np.array([policy.epsilon, policy.epsilon_chat])
    arrays["run"] = np.array([str(run or policy.run or "")])
    buf = io.BytesIO()
    np.savez(buf, **arrays)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(buf.getvalue())
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        return True
    except OSError as e:
        print(f"[sampling policy] could not keep the policy: {type(e).__name__}")
        return False


# ── from the log ──────────────────────────────────────────────────────

def episodes(steps: Iterable[Dict[str, Any]], config: Any = None) -> List[Dict[str, Any]]:
    """One row per episode, in the order first seen: ``c`` (from the first
    step's observation, unscaled, and its engine), ``levels`` (the first
    step's applied levels: one decision a reply), ``verifier`` (the sum of
    the last step's end parts, or None when the episode has not ended),
    ``human`` (``config.human(answer)``, ``RewardConfig()`` when not
    given) and ``label``. Rows that cannot be read are left out."""
    if config is None:
        from src.ai.sampling.reward import RewardConfig
        config = RewardConfig()
    by: Dict[str, List[Dict[str, Any]]] = {}
    for row in steps:
        if not isinstance(row, dict):
            continue
        ep = str(row.get("episode") or row.get("generation") or "")
        if ep:
            by.setdefault(ep, []).append(row)
    out: List[Dict[str, Any]] = []
    for ep, rows in by.items():
        rows = sorted(rows, key=lambda r: int(r.get("step") or 0))
        first, last = rows[0], rows[-1]
        try:
            engine = first.get("engine") if first.get("engine") in ("box", "mlx") else None
            c = features.context(first["obs"], engine=engine)
            levels = knobs.check_levels(first.get("applied") or first.get("target"))
        except (KeyError, TypeError, ValueError):
            continue
        verifier = None
        if last.get("terminated") or last.get("truncated"):
            parts = last.get("reward_parts") or {}
            verifier = float(sum(float(parts.get(k, 0.0) or 0.0) for k in END_PARTS))
        answer = next((r.get("human") for r in rows if isinstance(r.get("human"), dict)), None)
        human = float(config.human(answer)) if answer is not None else None
        label = str(answer.get("label") or "") if answer is not None else None
        if answer is not None and answer.get("all_fine"):
            label = "good"
        out.append({"episode": ep, "c": c, "levels": levels, "verifier": verifier,
                    "human": human, "label": label, "task": first.get("task")})
    return out


# ── the report ────────────────────────────────────────────────────────

def standard_context(task: str, engine: str = "box", length: int = 300) -> np.ndarray:
    """A context for ``task`` at a usual length, for the report."""
    return features.context({"task": task, "max_tokens": length, "prompt": ""}, engine=engine)


def report(model: Model, contexts: Optional[Dict[str, Sequence[float]]] = None,
           top: int = 20) -> str:
    """The ``top`` features with the largest weight against their spread,
    by name; for each task family (or each of ``contexts``) the action
    chosen, its gain and spread, and how many actions are allowed; the
    complaint heads' three largest weights each (for reading only)."""
    lines = ["The verifier head:",
             posterior.report(model.verifier, features.NAMES, top)]
    if model.human.count:
        lines += [f"The human head ({model.human.count} answers):",
                  posterior.report(model.human, features.NAMES, min(top, 10))]
    pol = LinearPolicy(model)
    ctxs = contexts if contexts is not None else {t: standard_context(t) for t in features.TASKS}
    lines.append("Chosen, per task (gain and spread over today):")
    for name, c in ctxs.items():
        ch = pol.act(c)
        n_allowed = int(model.allowed(c).sum())
        lines.append(f"  {name:10s} {features.describe(ch.levels):40s} "
                     f"{ch.gain:+.3f} ± {ch.spread:.3f}  ({n_allowed} of 320 allowed)")
    for k, w in model.complaint_weights().items():
        if model.human.count:
            order = np.argsort(-np.abs(w[features.CONTEXT_DIM:]))[:3] + features.CONTEXT_DIM
            words = ", ".join(f"{features.NAMES[i]} {w[i]:+.2f}" for i in order)
            lines.append(f"  complaint {k} (report only): {words}")
    return "\n".join(lines)


__all__ = ["Model", "Policy", "LinearPolicy", "Fixed", "Choice", "save", "episodes", "report",
           "KAPPA", "H", "N_MIN", "HUMAN_MIN", "EPSILON", "EPSILON_CHAT", "RHO_APP",
           "COMPLAINTS"]

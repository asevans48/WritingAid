"""A Bayesian linear model on structured features (T.2b's ``posterior.py``).

Built by piece X.8 exactly as the T.2b brief specifies it (its step 2),
because X.8 needed it before phase T started. It holds nothing about
sampling or about the search: the features live with their users
(``sampling/features.py`` for T.2b, ``retrieval/tune.py`` for X.8).

The model: ``r = φ·w + noise``, noise variance ``σ²``, prior
``w ~ N(0, Λ⁻¹)`` with ``Λ`` diagonal (``prior``).

* State: ``A`` (the precision, starts at ``Λ``), ``b``, a count, and a
  running estimate of ``σ²`` (starts :data:`SIGMA2_START`, never under
  :data:`SIGMA2_FLOOR`).
* :meth:`LinearPosterior.update`::

      A ← ρ·A + (1 − ρ)·Λ + weight·φφᵀ
      b ← ρ·b + weight·φ·r

  with the forgetting factor ``ρ`` (1.0 offline; 0.999 in the app). The
  ``(1 − ρ)·Λ`` term keeps the prior from being forgotten.
* :meth:`LinearPosterior.fit`: the same result as updating in order with
  ``ρ = 1``.
* :meth:`LinearPosterior.mean` ``= A⁻¹b`` (by Cholesky; an update that
  would leave ``A`` not positive definite is refused and the last good
  state kept); :meth:`predict`; :meth:`spread` ``(ψ) = σ·sqrt(ψᵀA⁻¹ψ)``.
* :meth:`to_arrays` and :func:`from_arrays`, stamped with the caller's
  ``FEATURES_VERSION``; a NaN or infinite reward or feature is refused and
  counted.
* :func:`select`: the prior's strength chosen by held-out
  log-likelihood over a small grid (T.3 uses it on real data).
* :func:`report`: the features with the largest weight against their
  spread, by name.

NumPy only. No Qt.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

SIGMA2_START = 0.25
SIGMA2_FLOOR = 0.01
#: The start of ``σ²`` counts as this many observations in its running
#: estimate, so a few lucky replies cannot make the model sure of itself.
SIGMA2_WEIGHT = 10.0


class LinearPosterior:
    """``r = φ·w + noise`` with a Gaussian prior and forgetting."""

    def __init__(self, prior: Sequence[float], rho: float = 1.0,
                 sigma2: float = SIGMA2_START, features_version: int = 0):
        self.prior = np.asarray(prior, dtype=float).copy()
        if self.prior.ndim != 1 or not np.all(self.prior > 0):
            raise ValueError("the prior is a vector of positive precisions")
        self.d = int(self.prior.size)
        self.rho = float(rho)
        self.sigma2_start = float(sigma2)
        self.features_version = int(features_version)
        self.A = np.diag(self.prior)
        self.b = np.zeros(self.d)
        self.count = 0
        self.refused = 0
        self.sigma2 = max(SIGMA2_FLOOR, float(sigma2))
        self._s2_n = 0.0           # forgotten weight of the residuals seen
        self._s2_sum = 0.0         # forgotten sum of weight · residual²
        self._cache: Optional[Tuple[np.ndarray, np.ndarray]] = None   # (mean, A⁻¹)
        #: The mean alone: an update needs only this, so ``A⁻¹`` (the
        #: costly part) is worked out only when a spread is asked for (T.2b).
        self._w: Optional[np.ndarray] = None

    # ── the posterior ────────────────────────────────────────────────

    def _weights(self) -> np.ndarray:
        """``A⁻¹b`` without forming ``A⁻¹``."""
        if self._w is None:
            np.linalg.cholesky(self.A)                 # raises when not positive definite
            self._w = np.linalg.solve(self.A, self.b)
        return self._w

    def _solve(self) -> Tuple[np.ndarray, np.ndarray]:
        if self._cache is None:
            L = np.linalg.cholesky(self.A)             # raises when not positive definite
            Linv = np.linalg.inv(L)
            Ainv = Linv.T @ Linv
            if self._w is None:
                self._w = Ainv @ self.b
            self._cache = (self._w, Ainv)
        return self._cache

    def mean(self) -> np.ndarray:
        """``A⁻¹b``, the posterior mean of the weights."""
        return self._weights().copy()

    def cov(self) -> np.ndarray:
        """``A⁻¹`` (times ``σ²``, the weights' covariance)."""
        return self._solve()[1].copy()

    def predict(self, phi: Sequence[float]) -> float:
        return float(np.asarray(phi, dtype=float) @ self._weights())

    def spread(self, psi: Sequence[float]) -> float:
        """``σ·sqrt(ψᵀA⁻¹ψ)``: how unsure the model is of ``ψ·w``."""
        psi = np.asarray(psi, dtype=float)
        q = float(psi @ self._solve()[1] @ psi)
        return math.sqrt(self.sigma2) * math.sqrt(max(0.0, q))

    def predict_many(self, Phi: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """(means, spreads) for each row of ``Phi`` at once."""
        Phi = np.atleast_2d(np.asarray(Phi, dtype=float))
        w, Ainv = self._solve()
        q = np.einsum("ij,jk,ik->i", Phi, Ainv, Phi)
        return Phi @ w, math.sqrt(self.sigma2) * np.sqrt(np.maximum(q, 0.0))

    # ── learning ─────────────────────────────────────────────────────

    def update(self, phi: Sequence[float], r: float, weight: float = 1.0) -> bool:
        """One observation. False (and nothing changed) when it is refused:
        a NaN or infinite value, a weight not above 0, or a step that would
        leave ``A`` not positive definite."""
        phi = np.asarray(phi, dtype=float)
        if (phi.shape != (self.d,) or not np.all(np.isfinite(phi)) or not math.isfinite(r)
                or not math.isfinite(weight) or weight <= 0):
            self.refused += 1
            return False
        resid = float(r) - self.predict(phi)
        rho = self.rho
        A = rho * self.A + (1.0 - rho) * np.diag(self.prior) + weight * np.outer(phi, phi)
        A = 0.5 * (A + A.T)
        b = rho * self.b + weight * phi * float(r)
        old = (self.A, self.b, self._cache, self._w)
        self.A, self.b, self._cache, self._w = A, b, None, None
        try:
            np.linalg.cholesky(A)                      # positive definite, or refused
        except np.linalg.LinAlgError:
            self.A, self.b, self._cache, self._w = old
            self.refused += 1
            return False
        self.count += 1
        self._s2_n = rho * self._s2_n + weight
        self._s2_sum = rho * self._s2_sum + weight * resid * resid
        self.sigma2 = max(SIGMA2_FLOOR, (self.sigma2_start * SIGMA2_WEIGHT + self._s2_sum)
                          / (SIGMA2_WEIGHT + self._s2_n))
        return True

    def fit(self, Phi: np.ndarray, r: Sequence[float],
            weights: Optional[Sequence[float]] = None) -> "LinearPosterior":
        """Every row in order with ``ρ = 1`` (the same as :meth:`update`
        one at a time with ``ρ = 1``)."""
        Phi = np.atleast_2d(np.asarray(Phi, dtype=float))
        r = np.asarray(r, dtype=float)
        weights = np.ones(len(r)) if weights is None else np.asarray(weights, dtype=float)
        rho, self.rho = self.rho, 1.0
        try:
            for phi, y, w in zip(Phi, r, weights):
                self.update(phi, float(y), float(w))
        finally:
            self.rho = rho
        return self

    # ── keeping it ───────────────────────────────────────────────────

    def to_arrays(self) -> Dict[str, np.ndarray]:
        return {
            "A": self.A.copy(), "b": self.b.copy(), "prior": self.prior.copy(),
            "scalars": np.array([self.rho, self.sigma2_start, self.sigma2, self._s2_n,
                                 self._s2_sum, float(self.count), float(self.refused)]),
            "features_version": np.array([self.features_version]),
        }


def from_arrays(arrays: Dict[str, Any], features_version: int) -> Optional[LinearPosterior]:
    """The posterior kept by :meth:`LinearPosterior.to_arrays`, or None when
    it was kept for another ``FEATURES_VERSION`` or cannot be read."""
    try:
        if int(np.asarray(arrays["features_version"]).ravel()[0]) != int(features_version):
            return None
        s = np.asarray(arrays["scalars"], dtype=float).ravel()
        post = LinearPosterior(arrays["prior"], rho=float(s[0]), sigma2=float(s[1]),
                               features_version=features_version)
        A = np.asarray(arrays["A"], dtype=float)
        b = np.asarray(arrays["b"], dtype=float)
        if A.shape != (post.d, post.d) or b.shape != (post.d,) or not np.all(np.isfinite(A)) \
                or not np.all(np.isfinite(b)):
            return None
        post.A, post.b = A, b
        post.sigma2, post._s2_n, post._s2_sum = float(s[2]), float(s[3]), float(s[4])
        post.count, post.refused = int(s[5]), int(s[6])
        post._solve()
        return post
    except Exception:
        return None


def _loglik(post: LinearPosterior, Phi: np.ndarray, r: np.ndarray) -> float:
    m, s = post.predict_many(Phi)
    var = post.sigma2 + s * s
    return float(np.sum(-0.5 * np.log(2 * math.pi * var) - 0.5 * (r - m) ** 2 / var))


def select(Phi: np.ndarray, r: Sequence[float], grid: Iterable[float] = (0.3, 1.0, 3.0),
           prior: Optional[Sequence[float]] = None, folds: int = 5,
           features_version: int = 0) -> Tuple[float, Dict[float, float]]:
    """The prior's strength (a multiplier on ``prior``, 1 by default for
    every feature) with the best held-out log-likelihood over ``folds``
    folds: (the best, {each: its log-likelihood})."""
    Phi = np.atleast_2d(np.asarray(Phi, dtype=float))
    r = np.asarray(r, dtype=float)
    base = np.ones(Phi.shape[1]) if prior is None else np.asarray(prior, dtype=float)
    n = len(r)
    idx = np.arange(n)
    scores: Dict[float, float] = {}
    for lam in grid:
        total = 0.0
        for k in range(max(2, folds)):
            test = idx % max(2, folds) == k
            if not test.any() or test.all():
                continue
            post = LinearPosterior(base * float(lam), features_version=features_version)
            post.fit(Phi[~test], r[~test])
            total += _loglik(post, Phi[test], r[test])
        scores[float(lam)] = total
    best = max(scores, key=lambda k: scores[k])
    return best, scores


def report(post: LinearPosterior, names: Sequence[str], top: int = 20) -> str:
    """The ``top`` features with the largest weight, each against its spread."""
    w = post.mean()
    sd = np.sqrt(np.maximum(np.diag(post.cov()), 0.0)) * math.sqrt(post.sigma2)
    order = np.argsort(-np.abs(w))[:top]
    lines = [f"{post.count} observations, σ {math.sqrt(post.sigma2):.3f}"]
    for i in order:
        name = names[i] if i < len(names) else f"#{i}"
        lines.append(f"  {name:32s} {w[i]:+.3f} ± {sd[i]:.3f}")
    return "\n".join(lines)


__all__ = ["LinearPosterior", "from_arrays", "select", "report", "SIGMA2_START",
           "SIGMA2_FLOOR"]

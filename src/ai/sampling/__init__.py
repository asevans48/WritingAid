"""Settings tuned as it writes (phase T).

T.1's gauges, settings and log; T.1b's switches; T.2's reward and
engines (and ``env.py``, the only module that imports Gymnasium, which
the app never imports); T.2b's per-reply model (``features``,
``posterior``, built first by X.8, and ``policy``). Apart from
``env.py``, NumPy only; nothing here may import PyTorch, scikit-learn or
Gymnasium.
"""

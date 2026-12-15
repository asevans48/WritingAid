"""Hold out a validation set from an exported JSONL training set
(Dataset Curation's export, decision 38).

The split is the one training used before it moved to its own tool:
rows are grouped by their content, so copies of a row (the user-voice
oversample, an identical rewrite) never straddle the two files, and the
validation side keeps one copy of each. No Qt.

``split_file(path, fraction)`` rewrites ``path`` with the training rows
and writes ``<stem>.val.jsonl`` beside it; ``val_path(path)`` names it.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

SEED = 42


def val_path(path: Path) -> Path:
    """``set.jsonl`` → ``set.val.jsonl``; ``set.dpo.jsonl`` → ``set.dpo.val.jsonl``."""
    name = path.name
    stem = name[:-len(".jsonl")] if name.endswith(".jsonl") else path.stem
    return path.with_name(f"{stem}.val.jsonl")


def row_key(rec: Dict[str, Any]) -> str:
    """A row's content key: copies share it. Preference pairs are keyed
    by their prompt, so every pair for one prompt stays on one side."""
    if "prompt" in rec and ("chosen" in rec or "rejected" in rec):
        text = str(rec.get("prompt") or "")
        return hashlib.sha1(" ".join(text.split()).lower().encode("utf-8")).hexdigest()
    from src.ai.training_insights import row_content_key
    return row_content_key(rec)


def split_rows(rows: List[Dict[str, Any]], fraction: float, *,
               seed: int = SEED) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """(training rows, validation rows), in their order. The validation
    side is empty when there are too few unique rows to spare one."""
    from src.ai.training_insights import grouped_split_indices
    keys = [row_key(r) for r in rows]
    train_idx, eval_idx = grouped_split_indices(keys, fraction, seed=seed, min_eval=1)
    return [rows[i] for i in train_idx], [rows[i] for i in eval_idx]


def split_file(path: Path, fraction: float, *, seed: int = SEED) -> Tuple[int, int, Path]:
    """Split ``path`` in place. Returns ``(n_train, n_val, validation
    file)``. With nothing to hold out, ``path`` is left as it was and no
    validation file is written. A line that is not JSON raises
    ``ValueError`` before anything is written."""
    path = Path(path)
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    rows = []
    for n, line in enumerate(lines, 1):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise ValueError(f"line {n} is not JSON: {e}") from e
    train, val = split_rows(rows, fraction, seed=seed)
    out = val_path(path)
    if not val:
        return len(rows), 0, out
    dump = lambda rs: "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs)  # noqa: E731
    out.write_text(dump(val), encoding="utf-8")
    path.write_text(dump(train), encoding="utf-8")
    return len(train), len(val), out

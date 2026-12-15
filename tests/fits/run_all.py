"""Every task in every case, on the invented big project (piece X.1).

Used by ``scripts/fits_baseline.py`` and ``scripts/task_table.py``; the
test (``tests/test_every_task_fits.py``) runs task by task instead. Run
with ``HOME`` set to a scratch folder and ``QT_QPA_PLATFORM=offscreen``:
nothing here reaches a real model, a real project or the writer's
settings (``env.isolated``).
"""

from __future__ import annotations

import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


@dataclass
class TaskRun:
    name: str
    failures: Dict[str, List[str]] = field(default_factory=dict)   #: by case key
    first: Dict[str, Any] = field(default_factory=dict)            #: by case key: first Sent
    asked: Dict[str, int] = field(default_factory=dict)            #: by case key: largest reply asked
    given: Dict[str, int] = field(default_factory=dict)            #: by case key: smallest reply given
    requests: Dict[str, int] = field(default_factory=dict)         #: by case key
    seconds: float = 0.0


def run_all(names: Optional[Iterable[str]] = None, progress: Any = None,
            extra: Iterable[Any] = (), keep: Optional[Dict[str, Any]] = None) -> Dict[str, TaskRun]:
    """Every case for each task; ``extra`` cases are run too, kept in
    ``first`` and (since X.14) in ``failures`` under their own key. ``keep`` receives the big project's
    own text (for the table's count of instruction words)."""
    from tests.fits import env
    tmp = Path(tempfile.mkdtemp(prefix="fits_"))
    out: Dict[str, TaskRun] = {}
    with env.isolated(tmp):
        from tests.fits import big_project, sweep, tasks
        big = big_project.build(tmp / "big")
        tasks.prepare(big)
        if keep is not None:
            keep["project_text"] = project_text(big)
        for name in (list(names) if names else sorted(tasks.TASKS)):
            task = tasks.TASKS[name]
            tr = TaskRun(name)
            t0 = time.time()
            for case in sweep.cases():
                fails, rec, _res = sweep.run(task, case, big)
                k = sweep.key(case)
                tr.failures[k] = fails
                tr.requests[k] = len(rec.asked)
                if rec.sent:
                    tr.first[k] = rec.sent[0]
                    tr.asked[k] = max(s.asked_tokens for s in rec.sent)
                    tr.given[k] = min(s.max_tokens for s in rec.sent)
            for case in extra:
                try:
                    fails, rec, _res = sweep.run(task, case, big)
                except AssertionError:
                    continue
                tr.failures[sweep.key(case)] = fails          # X.14: the unseen model's too
                if rec.sent:
                    tr.first[sweep.key(case)] = rec.sent[0]
            tr.seconds = time.time() - t0
            out[name] = tr
            if progress:
                progress(tr)
    return out


def project_text(big: Any) -> str:
    """The invented project's own words, one string, spaces normalised."""
    parts = [c.content for c in big.novel]
    for sub in (big.podcast, big.series):
        parts += [c.content for c in sub.manuscript.chapters]
    parts += [t["content"] for t in big.chat] + [big.report, big.story_so_far]
    parts += list(big.digests.values())
    return " ".join(" ".join(parts).split())

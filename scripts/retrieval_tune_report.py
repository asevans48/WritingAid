#!/usr/bin/env python3
"""The check behind *Tuned from my use* (piece X.8), printed.

    HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen venv/bin/python scripts/retrieval_tune_report.py --log PATH
    ... scripts/retrieval_tune_report.py --log PATH --no-testset   # the held-out part only
    ... scripts/retrieval_tune_report.py --testset MODEL.npz       # (the app's child process)

Reads a log of what was found and the writer's marks (X.5's
``found_log.jsonl``; ``--log``, by default the app's own, read only) and
prints: how many marks; on the marks held out (every fifth reply) the
tuned order's nDCG at 10 against the order as built, with a bootstrap
interval; X.2's test set as built and tuned (run in a process of its
own, with a scratch home); each task's room and neighbours (level 3);
the features with the largest learned weight; and whether *Tuned from my
use* may be chosen. Runs no model and writes nothing.

``--testset MODEL.npz``: load a model kept by ``tune.Model.save``, run the
test set as built and with it forced on, and print one JSON line
``{"before": …, "after": …}`` (what the app's Settings asks for).
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.utils.scratch_settings import for_script as _scratch  # noqa: E402
_scratch()   # never the writer's own preferences (12 Dec)
os.chdir(ROOT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["WRITINGAID_NO_KEYCHAIN"] = "1"          # never the real keychain


def _read(path: Path):
    out = []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return out
    for raw in text.splitlines():
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        if isinstance(row, dict):
            out.append(row)
    return out


def child(model_path: str) -> int:
    from src.ai.retrieval import tune
    m = tune.Model.load(Path(model_path))
    if m is None:
        print(json.dumps({"error": "the model could not be read"}))
        return 1
    before, after = tune.testset_in_process(m)
    print(json.dumps({"before": round(before, 4), "after": round(after, 4)}))
    return 0


def main(argv: list) -> int:
    if "--testset" in argv:
        i = argv.index("--testset")
        return child(argv[i + 1])
    real_home = Path(os.path.expanduser("~" + os.environ.get("USER", "")))
    if "--log" in argv:
        log = Path(argv[argv.index("--log") + 1])
    else:
        log = real_home / ".creativeos" / "found_log.jsonl"     # read only
    lines = _read(log)
    from src.ai.retrieval import tune
    from src.ai.sampling import posterior
    run_test = None if "--no-testset" in argv else tune.testset_by_script
    c = tune.check(lines, testset=run_test)
    m = tune.model_from(lines)
    print(f"log: {log} ({len(lines)} lines)")
    print(f"marks: {c.marks} (Tuned needs {tune.LEAST_MARKS})")
    if c.replies:
        print(f"held out: {c.replies} replies; tuned − as built, nDCG at 10: {c.gain:+.4f} "
              f"(95% interval {c.low:+.4f} to {c.high:+.4f})")
    else:
        print("held out: no held-out reply has a mark on what it was given")
    if c.testset is not None:
        print(f"test set: {c.testset[0]:.4f} as built, {c.testset[1]:.4f} tuned "
              f"(may fall by {tune.TESTSET_FALL} at most)")
    else:
        print("test set: not run")
    if m.factors:
        for task, f in sorted(m.factors.items()):
            nb = m.neighbours(task)
            print(f"room: {task} × {f:.1f}" + ("" if nb is None else
                                               f", neighbours {'followed' if nb else 'not followed'}"))
    else:
        print("room: every task as built")
    if m.post is not None and m.post.count:
        print(posterior.report(m.post, tune.NAMES, top=12))
    print(f"Tuned from my use: {'may be chosen' if c.allowed else 'not yet'}"
          + ("" if c.allowed else f" ({c.why})"))
    return 0


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="tune_report_home_") as _home:
        if "--testset" not in sys.argv:
            os.environ["HOME"] = _home          # the child's own scratch home; the log is read by path
        sys.exit(main(sys.argv[1:]))

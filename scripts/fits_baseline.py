#!/usr/bin/env python3
"""Run every task's request at every size of model, and say what fails
(piece X.1).

    HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen venv/bin/python scripts/fits_baseline.py
    ... scripts/fits_baseline.py --write-baseline     # write docs/publishing/fits_baseline.json
    ... scripts/fits_baseline.py "chat: general"      # one task

Uses a recording stand-in model and the invented big project only; it
sends nothing to any model. The baseline is written only when asked, and
only X.1 writes it whole: a later piece removes entries that now pass,
never adds (right_context.md).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.utils.scratch_settings import for_script as _scratch  # noqa: E402
_scratch()   # never the writer's own preferences (12 Dec)
os.chdir(ROOT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["WRITINGAID_NO_KEYCHAIN"] = "1"          # never the real keychain
if Path.home().resolve() == Path(os.path.expanduser("~" + os.environ.get("USER", ""))).resolve():
    import tempfile                                   # never the writer's own settings
    os.environ["HOME"] = tempfile.mkdtemp(prefix="fits_home_")


def main(argv: list) -> int:
    write = "--write-baseline" in argv
    names = [a for a in argv if not a.startswith("--")]
    from tests.fits import run_all, sweep

    def show(tr):
        bad = {k: v for k, v in tr.failures.items() if v}
        print(f"{tr.name:44s} {tr.seconds:5.1f}s  {len(bad):2d} of {len(tr.failures)} cases fail",
              flush=True)

    runs = run_all.run_all(names or None, progress=show)
    results = {n: tr.failures for n, tr in runs.items()}
    if write:
        if names:
            print("--write-baseline needs every task; give no task names.")
            return 2
        sweep.write_baseline(results)
        print(f"wrote {sweep.BASELINE.relative_to(ROOT)}")
        return 0
    base = sweep.load_baseline()
    problems = [p for n, got in results.items() for p in sweep.compare(n, got, base)]
    for p in problems:
        print(p)
    print(f"{len(problems)} differences from the baseline")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

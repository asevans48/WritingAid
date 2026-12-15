#!/usr/bin/env python3
"""X.12: run any measure with the drafting and revising prompts as before
this piece, or with some of its mends put back (``src/ai/prompt_mends.py``).

    # the prompts as before X.12 (the "before" of a measure written after it)
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_x12.py --x12-script measure_seams.py --x12-old \\
        --box critic --key-stdin --label seams-before
    # every mend but these two
    … scripts/measure_x12.py --x12-script measure_revise.py --x12-off format_last,why …

Every argument but the ``--x12-…`` ones goes to the measure unchanged. One
model at a time, never beside the tests; invented text only (the
measures' own).
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main(argv):
    script, old, off, rest = "", False, [], []
    it = iter(argv)
    for a in it:
        if a == "--x12-script":
            script = next(it)
        elif a == "--x12-old":
            old = True
        elif a == "--x12-off":
            off = [x for x in next(it).split(",") if x]
        else:
            rest.append(a)
    if not script:
        print("--x12-script names the measure to run")
        return 2
    sys.path.insert(0, str(HERE.parent))
    from src.ai import prompt_mends as pm
    unknown = [x for x in off if x not in pm.CHANGES]
    if unknown:
        print(f"unknown mends: {unknown}; they are {', '.join(pm.CHANGES)}")
        return 2
    pm.OLD_WAY = old
    pm.OFF = set(off)
    print(f"[x12] {script}: {'as before X.12' if old else 'mends off: ' + (','.join(off) or 'none')}",
          flush=True)
    path = HERE / script
    sys.argv = [str(path)] + rest
    sys.path.insert(0, str(HERE))
    try:
        runpy.run_path(str(path), run_name="__main__")
    except SystemExit as e:
        return int(e.code or 0)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

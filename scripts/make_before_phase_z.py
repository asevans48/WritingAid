#!/usr/bin/env python3
"""Z.1: two projects saved by the code as it was before phase Z.

Phase Z's proof that "a project from before opens unchanged"
(docs/publishing/articles_and_papers.md, danger 6, rule 2) opens a copy of
one of these, beside phase J's four (``tests/fixtures/before_phase_j``).
Run once, before any phase Z code is called by the app, into
``tests/fixtures/before_phase_z/``:

* ``journalism``: a Journalism project (``kind_samples.build``: three
  articles and a novella, sources with private details, People, a
  standfirst);
* ``editorial_series``: an Editorial series project, built the same way.

All made up. ``made.json`` beside them names the commit the code was at
and whether the working tree held uncommitted work.

Usage::

    HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen venv/bin/python scripts/make_before_phase_z.py
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
OUT = ROOT / "tests" / "fixtures" / "before_phase_z"
KINDS = ("journalism", "editorial_series")


def main() -> int:
    import kind_samples as ks
    if OUT.exists() and any(OUT.iterdir()):
        print(f"{OUT} already holds projects; nothing written.")
        return 1
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                            text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True,
                                text=True).stdout.strip())
    work = Path(tempfile.mkdtemp(prefix="before-z-"))
    try:
        for kind in KINDS:
            folder = work / kind
            ks.build(kind, folder)
            shutil.copytree(folder, OUT / kind)
            print(f"saved {kind}: {sorted(x.name for x in (OUT / kind).iterdir())}")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    (OUT / "made.json").write_text(json.dumps(
        {"commit": commit, "uncommitted_work": dirty,
         "note": "Saved by scripts/make_before_phase_z.py before any phase Z code was called "
                 "by the app (src/data/part_forms.py existed, imported by nothing)."},
        indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

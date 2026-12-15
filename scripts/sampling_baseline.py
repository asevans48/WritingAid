"""The baseline ``b`` and the surprisal band per task family and model,
from the sampling log (piece T.1).

    venv/bin/python scripts/sampling_baseline.py [--log PATH] [--out PATH]
        [--report PATH] [--label NAME]

* ``--log``: the log to read (default: the app's own,
  ``~/.creativeos/sampling_log.jsonl``, read only).
* ``--out``: the small file the reward reads (default: beside the app's
  log). ``--no-out`` writes none.
* ``--report``: a copy for the plan (default:
  ``docs/publishing/tier_runs/<date>-sampling-baseline[-label].json``).

No model is run. No text is read: the log holds none.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--log", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--no-out", action="store_true")
    ap.add_argument("--report", type=Path, default=None)
    ap.add_argument("--label", default="")
    args = ap.parse_args(argv)

    from src.ai.sampling import baseline, log
    got = log.read(path=args.log)
    result = baseline.compute(got.steps)
    result["read"] = {"steps": len(got.steps), "skipped": got.skipped, "answers": got.answers,
                      "when": time.strftime("%Y-%m-%d %H:%M")}
    for key, row in result["groups"].items():
        band = row["band"]
        print(f"{key}: n {row['n']}{' (few)' if row['few'] else ''}, b {row['b']}, "
              f"band {band if band else 'none (no log-probabilities)'}, "
              f"hard failures {row['hard_failures']}")
    if not result["groups"]:
        print("No step at today's settings in the log.")
    print(f"{len(got.steps)} steps read, {got.skipped} lines skipped, "
          f"{got.answers} answers joined.")
    if not args.no_out:
        target = args.out or baseline.path()
        print(("Saved " if baseline.save(result, target) else "Could not save ") + str(target))
    report = args.report or (ROOT / "docs" / "publishing" / "tier_runs" /
                             f"{time.strftime('%Y-%m-%d')}-sampling-baseline"
                             f"{'-' + args.label if args.label else ''}.json")
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(f"Report: {report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

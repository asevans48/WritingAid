#!/usr/bin/env python3
"""How often the voice measure and the writer agree (piece T.6).

    venv/bin/python scripts/sampling_voice_agreement.py            # the app's log
    venv/bin/python scripts/sampling_voice_agreement.py --log FILE

Reads the transition log (``~/.creativeos/sampling_log.jsonl`` by
default; read only, never written) and, for each family that asks for a
voice, counts the logged answers that carry a voice fit and the writer's
"Like them" or "Not like them" (from the line under an interview answer or
from Look over replies). The measure says "like them" when the answer is
within about one and a half times the voice's own band
(``voice_goal.LIKE_AT``, ``in_band`` of 2/3 or more). Under four in five
agreement, with :data:`voice_goal.AGREE_MIN` answers or more, the voice
part is off for that task (``voice_goal.voice_on``) until the measure is
mended (decision 3). Numbers only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def report(log_path: Optional[Path] = None) -> dict:
    from src.ai.sampling import knobs, log, voice_goal
    rows = log.read(path=log_path).steps
    out = {}
    for task in knobs.VOICE_TASKS:
        a = voice_goal.agreement(rows, task)
        out[task] = {"answers": a.answers, "agree": a.agree,
                     "share": round(a.share, 3) if a.share is not None else None,
                     "like_measured_like": a.like_measured_like,
                     "unlike_measured_unlike": a.unlike_measured_unlike,
                     "voice_part": "off" if a.off else "on",
                     "needs": voice_goal.AGREE_MIN}
    return out


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--log", default="", help="a log file (default: the app's own)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    import contextlib
    with contextlib.redirect_stdout(sys.stderr):        # import notes stay off the figures
        got = report(Path(args.log) if args.log else None)
    if args.json:
        print(json.dumps(got, indent=1))
        return 0
    words = {"spoken": "Interview answers", "voiced": "Writing in your voice"}
    for task, r in got.items():
        if not r["answers"]:
            print(f"{words[task]}: no answers yet.")
            continue
        print(f"{words[task]}: the measure and you agree on {r['agree']} of {r['answers']} "
              f"({r['share']:.0%}); the voice part is {r['voice_part']}"
              + ("" if r["answers"] >= r["needs"] else
                 f" (it can be switched off from {r['needs']} answers)") + ".")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

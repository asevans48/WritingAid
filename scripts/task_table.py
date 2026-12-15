#!/usr/bin/env python3
"""Write docs/publishing/task_table.md: every task, its model setting, the
words in its instructions, the reply it asks for and its ceilings, whether
it searches, and how many of the eighteen size cases fail (piece X.1);
since X.14 also how each task meets the standard for prompts
(``tests/fits/standard.py``) and the cases at X.14's unseen model.

    HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen venv/bin/python scripts/task_table.py
    … scripts/task_table.py --write-standard   # also tests/data/x14_standard.json (X.14)

Uses the sweep's recording model and the invented big project only.
"""

from __future__ import annotations

import json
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

OUT = ROOT / "docs" / "publishing" / "task_table.md"
STANDARD = ROOT / "tests" / "data" / "x14_standard.json"
BIG = (1_000_000, 8192)


def instruction_words(sent, project: str) -> int:
    """Words in the request's lines that are not the project's own text."""
    if sent is None:
        return 0
    n = 0
    for line in sent.text().splitlines():
        line = " ".join(line.split())
        if len(line) < 3 or line in project:
            continue
        n += len(line.split())
    return n


def main() -> int:
    from tests.fits import run_all, standard, sweep, tasks
    keep: dict = {}
    extra = [(BIG[0], BIG[1], "small"), sweep.UNSEEN]
    runs = run_all.run_all(extra=extra, keep=keep,
                           progress=lambda tr: print(f"{tr.name:44s} {tr.seconds:5.1f}s",
                                                     flush=True))
    project = keep["project_text"]
    matched = [sweep.key(c) for c in sweep.cases()][:18]
    large = sweep.key((BIG[0], BIG[1], "large"))
    small = sweep.key((BIG[0], BIG[1], "small"))
    rows = []
    for name in sorted(runs, key=lambda n: (tasks.TASKS[n].area, n)):
        tr, t = runs[name], tasks.TASKS[name]
        failing = sum(1 for k in matched if tr.failures.get(k))
        asked = max(tr.asked.values()) if tr.asked else 0
        lowest = min(tr.given.values()) if tr.given else 0
        rows.append((name, t.area, t.setting.replace("|", "/"),
                     instruction_words(tr.first.get(small), project),
                     instruction_words(tr.first.get(large), project),
                     asked, lowest, "yes" if t.searches else "", failing))
    print("the standard for prompts …", flush=True)
    std = standard.measure_all(progress=lambda st: print(f"  {st.name}", flush=True))
    if "--write-standard" in sys.argv:        # X.14: what tests/test_phase_x.py holds to
        STANDARD.write_text(json.dumps(
            {n: {"bank": st.bank, "rules": st.rules, "kind_words": st.kind_words,
                 "ends": st.ends} for n, st in sorted(std.items())}, indent=1) + "\n",
            encoding="utf-8")
        print(f"wrote {STANDARD.relative_to(ROOT)}")
    lines = [
        "# Every task's request (pieces X.1 and X.14)",
        "",
        "Written by `scripts/task_table.py` from the sweep (`tests/test_every_task_fits.py`) on "
        "the invented big project. Do not edit by hand: run the script.",
        "",
        "* **Instructions, short / full**: words in the request that are not the project's own "
        "text (its chapters, chat, reports, digests), at a million-token context, as a Small "
        "model and as a Large one. Lists the app builds from the project's notes (characters, "
        "places) count as instructions here.",
        "* **Reply asked**: the most tokens the task asks for in one request; **lowest given**: "
        "the least it was given in any case (the model's longest reply and the guard lower it).",
        "* **Fails**: how many of the eighteen size cases (six contexts by three longest "
        "replies, at the matching tier) fail a check; `fits_baseline.json` says which and why.",
        "",
        "* **The standard** (X.14, `tests/fits/standard.py`; right_context.md's standard for "
        "prompts, read from what is sent at a million-token context): **Bank**, its "
        "instructions come from the prompt bank; **House rules**, every request carries them "
        "once (`none`, `some` or `twice` otherwise); **Kind**, sent for a Podcast it says no "
        "word a Novel would use (\u2717 and the words, listed below, otherwise); **Ends**, its "
        "last request ends with the task's own words (its format), not the project's text.",
        "",
        "| Task | Area | Model setting | Instructions, short / full | Reply asked | "
        "Lowest given | Searches | Fails (of 18) | Bank | House rules | Kind | Ends |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        st = std[r[0]]
        lines.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]:,} / {r[4]:,} | {r[5]:,} | {r[6]:,} | "
                     f"{r[7]} | {r[8]} | {'yes' if st.bank else ''} | {st.rules} | "
                     f"{'yes' if not st.kind_words else '\u2717 ' + ', '.join(st.kind_words)} | "
                     f"{st.ends} |")
    total = sum(1 for r in rows if r[8])
    unseen = sweep.key(sweep.UNSEEN)
    bad_unseen = sorted(n for n in runs if runs[n].failures.get(unseen))
    meets = [n for n in std if std[n].meets]
    lines += ["", f"{len(rows)} tasks; {total} fail in at least one size case. At X.14's "
              f"unseen model ({sweep.UNSEEN[0]:,} tokens, a longest reply of "
              f"{sweep.UNSEEN[1]:,}, Frontier) {len(bad_unseen)} fail"
              + (f": {', '.join(bad_unseen)}." if bad_unseen else "."), "",
              f"**The standard:** {len(meets)} of {len(std)} tasks meet all four; "
              f"{sum(st.bank for st in std.values())} are in the bank; "
              f"{sum(st.rules == 'once' for st in std.values())} carry the house rules once "
              f"on every request; {sum(not st.kind_words for st in std.values())} say no "
              f"Novel's word to a Podcast; {sum(st.ends == 'instructions' for st in std.values())} "
              f"end with their own words.", "",
              "## Tasks that do not meet the standard, and why", ""]
    for name in sorted(std):
        if not std[name].meets:
            lines.append(f"- **{name}**: {standard.why(std[name])}.")
    lines.append("")
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

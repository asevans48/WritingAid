"""P.7: measure the Reader's eye reading on one model, on invented chapters.

Each invented chapter has two planted hooks (a strange opening line and a
turn in its last lines) and one planted dull stretch (a long paragraph of
inventory in the middle). The measure: does the model's reading parse,
are its quotes found in the chapter, does a hook it names fall on a planted
hook, does a drop-off it names fall in the planted dull stretch, and how
long it takes. Nothing from a project is read or sent.

    # the writer's box (thinking off, Large), the key on standard input
    venv/bin/python scripts/measure_reader_eye.py --box fast --thinking off --size large \\
        --key-stdin < ~/.writingaid_box_auth

    # Gemma 4 on this computer (waits for the on-device model, M.1)
    venv/bin/python scripts/measure_reader_eye.py --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit

Writes ``docs/publishing/server_prompts_runs/<date>-reader-eye-<label>.json``
(never over an earlier run). The key is read into memory and handed to the
connection; it is never printed, logged or written.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "docs" / "publishing" / "server_prompts_runs"

DULL = ("The shed held {items}. There were also {more}. Along the back wall stood {wall}, "
        "and beside them {beside}. On the shelf above sat {shelf}, each one labelled in the "
        "same careful hand, and below the shelf {below}. Nothing had been moved in a long "
        "time, and nothing in the shed was unusual in any way.")

CHAPTERS = [
    {"title": "The Second Bell",
     "open": "The bell rang twice before Mara reached the pier, and nobody rang it at night.",
     "body": ["She ran the last stretch with her lantern swinging. The fishermen's houses were "
              "dark, every one, and the wind came off the water with the smell of tar.",
              "Jonah was already there, coat open, staring up at the bell frame. \"I didn't "
              "touch it,\" he said before she could ask. \"I heard it from the boat.\"",
              "They climbed the steps together. The rope was tied off, neat and dry, the knot "
              "her father had taught her and no one else."],
     "dull": dict(items="three coils of rope, two oars and a bucket of tar",
                  more="four lanterns, a box of nails and a tin of matches",
                  wall="six crab pots", beside="a stack of folded sacks",
                  shelf="jars of screws, washers and hooks",
                  below="a row of boots in pairs"),
     "close": ["Mara put her hand on the knot. It was still warm.",
               "Her father had been dead for nine years."]},
    {"title": "Ledger",
     "open": "On the morning of the audit, the ledger had one more page than it had the "
             "night before.",
     "body": ["Theo counted them twice at the window where the light was best. Two hundred "
              "and twelve. Last night, two hundred and eleven, and he had signed for it.",
              "The new page was in his own handwriting. He did not remember writing it.",
              "Downstairs the clerks were arriving, stamping snow off their shoes, laughing "
              "about the inspector's moustache."],
     "dull": dict(items="the green cabinets, the brass scales and the ink stand",
                  more="eleven boxes of receipts, sorted by month",
                  wall="the old safe and its spare", beside="two umbrellas and a coat stand",
                  shelf="the bound volumes from 1870 to 1888",
                  below="a basket of string and sealing wax"),
     "close": ["He read the new page again. It listed one payment, to a name he knew.",
               "His own, dated tomorrow."]},
    {"title": "Low Water",
     "open": "When the tide went out that spring, it did not come back.",
     "body": ["For a week the village waited on the sea wall, arms folded, as if the water "
              "were a late guest. The boats lay on their sides in the mud like tired dogs.",
              "Ines walked out farther each day. The mud held the prints of gulls and, once, "
              "of a bare foot smaller than hers.",
              "Her grandmother said the sea would come when it was ready and not before, and "
              "went on mending nets no one could use."],
     "dull": dict(items="nets, floats, a gaff and a broken creel",
                  more="tins of paint, brushes stiff with old varnish and a bag of rags",
                  wall="the spare mast", beside="a coil of anchor chain",
                  shelf="glass floats in green and brown",
                  below="crates of empty bottles"),
     "close": ["On the eighth day Ines found the small footprints again, leading out.",
               "Beside them, coming back, were her own."]},
    {"title": "The Interview",
     "open": "The candidate arrived forty minutes early and asked for the job by name, "
             "though it had never been advertised.",
     "body": ["Ruth showed her into the small room with the broken blind. The candidate sat "
              "with her bag on her knees and smiled as if she had been here before.",
              "\"You'll want references,\" the woman said. \"I have one. You wrote it.\"",
              "Ruth laughed, because that was what one did, and opened the folder."],
     "dull": dict(items="two desks, four chairs and a filing cabinet",
                  more="a water cooler, a plant and a box of paper cups",
                  wall="the shelves of binders", beside="a printer with no paper",
                  shelf="the staff handbooks in three editions",
                  below="a recycling bin"),
     "close": ["The letter was on her own paper, in her own words, signed in her own hand.",
               "It was dated next March."]},
]


def compose(c: Dict[str, Any]) -> Dict[str, Any]:
    """The chapter's text and where its planted hooks and dull stretch lie."""
    dull = DULL.format(**c["dull"])
    parts = [c["open"]] + c["body"][:2] + [dull] + c["body"][2:] + c["close"]
    text = "\n".join(parts) + "\n"
    a = text.index(dull)
    close = " ".join(c["close"])
    hooks = [(0, len(c["open"])), (text.index(c["close"][0]), len(text))]
    return {"title": c["title"], "text": text, "dull": (a, a + len(dull)), "hooks": hooks,
            "close": close}


def _inside(span, spans) -> bool:
    s, e = span
    return s >= 0 and any(s < b and a < e for a, b in spans)


def measure(llm, project_maker) -> Dict[str, Any]:
    from src.ai import reader_eye
    from src.models.project import Chapter
    rows: List[Dict[str, Any]] = []
    for c in CHAPTERS:
        sample = compose(c)
        project = project_maker()
        ch = Chapter(id="c1", number=1, title=sample["title"], content=sample["text"])
        project.manuscript.chapters = [ch]
        started = time.time()
        row: Dict[str, Any] = {"title": sample["title"]}
        try:
            e = reader_eye.read_chapter(llm, project, ch, sample["text"])
        except Exception as ex:
            row.update(error=str(ex)[:200], seconds=round(time.time() - started, 1))
            rows.append(row)
            print(f"  {sample['title']}: failed: {str(ex)[:120]}")
            continue
        quotes = [x for k in ("hooks", "dips", "beats") for x in e[k] if x.get("why")]
        placed = [x for x in quotes if x.get("start", -1) >= 0]
        row.update(
            seconds=round(time.time() - started, 1),
            hooks=len(e["hooks"]), dips=len(e["dips"]), beats=len(e["beats"]),
            quotes=len(quotes), placed=len(placed),
            hook_on_planted=any(_inside((h["start"], h["end"]), sample["hooks"])
                                for h in e["hooks"]),
            dip_in_dull=any(_inside((d["start"], d["end"]), [sample["dull"]])
                            for d in e["dips"]),
            dip_outside_dull=sum(1 for d in e["dips"] if d.get("start", -1) >= 0
                                 and not _inside((d["start"], d["end"]), [sample["dull"]])),
            overall=e["overall"], hook_why=[h["why"] for h in e["hooks"]],
            dip_why=[d["why"] for d in e["dips"]])
        rows.append(row)
        print(f"  {sample['title']}: {row['seconds']} s, hooks {row['hooks']} "
              f"(on a planted one: {row['hook_on_planted']}), dips {row['dips']} "
              f"(in the dull stretch: {row['dip_in_dull']}), quotes placed "
              f"{row['placed']} of {row['quotes']}")
    ok = [r for r in rows if "error" not in r]
    return {"rows": rows, "summary": {
        "chapters": len(rows), "read": len(ok),
        "hook_on_planted": sum(1 for r in ok if r["hook_on_planted"]),
        "dip_in_dull": sum(1 for r in ok if r["dip_in_dull"]),
        "dips_elsewhere": sum(r["dip_outside_dull"] for r in ok),
        "quotes_placed": f"{sum(r['placed'] for r in ok)} of {sum(r['quotes'] for r in ok)}",
        "seconds": round(sum(r.get("seconds", 0) for r in rows), 1)}}


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description="P.7: measure the Reader's eye on one model.")
    who = ap.add_mutually_exclusive_group(required=True)
    who.add_argument("--model", help="a model spec on this computer (mlx:…)")
    who.add_argument("--box", help="a role on the writer's box (critic, coder, fast)")
    ap.add_argument("--thinking", default="off", choices=("on", "off", "auto"))
    ap.add_argument("--size", default="large", choices=("compact", "standard", "large"))
    ap.add_argument("--box-url", default="")
    ap.add_argument("--key-stdin", action="store_true",
                    help="read the key from standard input (never printed or kept)")
    ap.add_argument("--label", default="")
    ap.add_argument("--no-wait", action="store_true")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "scripts"))
    import measure_server_prompts as msp
    msp._scratch_home()                         # a throwaway HOME before the app's modules
    if args.box:
        llm = msp.box_model(args.box, key, args.thinking, args.size,
                            args.box_url or msp.BOX_URL)
        name = f"{args.box} (thinking {args.thinking}, {args.size})"
    else:
        from src.ai import device_lock
        busy = device_lock.script_setup(args.no_wait)
        if busy:
            print(busy)
            return device_lock.NO_WAIT_EXIT
        llm = msp.local_model(args.model)
        if llm is None:
            print("The model could not be built.")
            return 2
        name = args.model
    key = ""                                    # the connection holds it; nothing else does
    from src.ai import model_profile
    from src.models.project import Manuscript, WriterProject
    print(f"Reader's eye on {name} ({model_profile.size(llm)})")
    out = {"date": time.strftime("%Y-%m-%d %H:%M"), "model": name,
           "size": model_profile.size(llm),
           **measure(llm, lambda: WriterProject(name="Invented",
                                                manuscript=Manuscript(title="Invented")))}
    label = args.label or (args.box or args.model.rsplit("/", 1)[-1]).replace(":", "-")
    RUNS.mkdir(parents=True, exist_ok=True)
    path = RUNS / f"{time.strftime('%Y-%m-%d')}-reader-eye-{label}.json"
    n = 2
    while path.exists():
        path = path.with_name(f"{time.strftime('%Y-%m-%d')}-reader-eye-{label}-{n}.json")
        n += 1
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(out["summary"], indent=2))
    print(f"Written: {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

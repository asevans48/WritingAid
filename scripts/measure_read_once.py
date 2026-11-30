"""L.5: does a small model answer better from a large model's reading?

Two steps, on the benchmark samples only (invented: nothing from a project):

1. **The large reading**, on the writer's box (one request at a time):
   each Who knows what sample's last chapter and each Check against the
   facts passage is outlined (the chapter digest, as the book check makes
   it) and its facts listed (the story read), as a large model::

       venv/bin/python scripts/measure_read_once.py --read --box fast \\
           --key-stdin < ~/.writingaid_box_auth

   The readings go to ``docs/publishing/server_prompts_runs/<date>-read-once-readings.json``.

2. **The small model with and without the block** ("From an earlier
   reading", ``character_prompts.earlier_reading``)::

       venv/bin/python scripts/measure_read_once.py --score \\
           --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit

   Gemma 4 is asked each sample twice, compact, as the Tests tab asks it
   (``score_character_tests``' own scorers), once without the block and once
   with the block made from step 1. The figures go to
   ``server_prompts_runs/<date>-read-once-<model>.json``.

The key (``--key-stdin``) is read from standard input into memory and handed
to the connection; it is never printed, logged or written. ``HOME`` is moved
to a throwaway folder before anything is imported (as
``measure_server_prompts.py`` does).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from measure_server_prompts import (BOX_URL, RUNS, Requests, _scratch_home,  # noqa: E402
                                    box_model, local_model)


def _out(label: str) -> Path:
    RUNS.mkdir(parents=True, exist_ok=True)
    base = RUNS / f"{time.strftime('%Y-%m-%d')}-{label}.json"
    n, path = 2, base
    while path.exists():
        path = base.with_name(f"{base.stem}-{n}.json")
        n += 1
    return path


def _latest_readings() -> Path:
    got = sorted(RUNS.glob("*-read-once-readings*.json"))
    if not got:
        raise SystemExit("No large readings yet: run --read on the box first.")
    return got[-1]


def _samples():
    """(id, project, chapter, text) for each sample: the knows projects' last
    chapters, and each facts passage as a chapter of its own."""
    import score_character_tests as sct
    from src.models.project import Chapter, Manuscript, WriterProject
    out = []
    for d in sct.load_knows()["projects"]:
        p, chapter, text, _facts, _here = sct._knows_material(d)
        out.append(("knows:" + d["id"], p, chapter, text))
    for f in sct.load_facts()["passages"]:
        p = WriterProject(name=f["id"], manuscript=Manuscript(title=f["id"]))
        ch = Chapter(id="f1", number=1, title=f["id"], content=f["passage"])
        p.manuscript.chapters = [ch]
        out.append(("facts:" + f["id"], p, ch, f["passage"]))
    return out


def read(llm: Any, req: Requests) -> Dict[str, Any]:
    """Step 1: the large model's digest and facts of each sample."""
    from src.ai import chapter_digest, story_read
    from src.ai.readiness import text_hash
    readings: Dict[str, Any] = {}
    for sid, p, ch, text in _samples():
        req.part = sid
        row: Dict[str, Any] = {"text_hash": text_hash(text)}
        try:
            row["digest"] = chapter_digest.read_chapter(llm, ch, text)
        except Exception as e:
            row["digest_error"] = str(e)[:200]
        try:
            found = story_read.read_chapter(llm, p, ch, text)
            row["facts"] = [{k: f.get(k) for k in ("subject", "fact", "quote")}
                            for f in found.get("facts") or []]
        except Exception as e:
            row["facts_error"] = str(e)[:200]
        readings[sid] = row
        print(f"  {sid}: {len((row.get('digest') or {}).get('scenes') or [])} scenes, "
              f"{len(row.get('facts') or [])} facts")
    return readings


def score(llm: Any, readings: Dict[str, Any]) -> Dict[str, Any]:
    """Step 2: the small model's figures without and with the block."""
    import score_character_tests as sct
    from src.ai import character_prompts as cp
    from src.ai import facts_check as fc
    from src.ai import read_for_tests as rft
    from src.ai.readiness import text_hash
    by_hash = {r["text_hash"]: r for r in readings.values() if r.get("digest")}

    def block_for(text: str) -> str:
        r = by_hash.get(text_hash(text))
        return rft.format_block(r["digest"], r.get("facts") or []) if r else ""

    real_earlier, real_ask = cp.earlier_reading, fc.ask
    out: Dict[str, Any] = {}
    for with_block in (False, True):
        label = "with" if with_block else "without"
        if with_block:
            cp.earlier_reading = lambda project, chapter, text, key="": (
                block_for(text) if key in cp.MEASURED else "")

            def ask(llm_, passage, facts, names, compact, earlier=""):
                return real_ask(llm_, passage, facts, names, compact,
                                earlier=block_for(passage.text))
            fc.ask = ask
        try:
            t = time.time()
            out[f"knows_{label}"] = sct.score_knows_model(llm, compact=True)
            out[f"facts_{label}"] = sct.score_facts_model(llm, compact=True)
            out[f"seconds_{label}"] = round(time.time() - t, 1)
        finally:
            cp.earlier_reading, fc.ask = real_earlier, real_ask
        for k in ("knows", "facts"):
            row = out[f"{k}_{label}"]
            print(f"  {k} {label}: " + ", ".join(f"{n} {row[n]}" for n in (
                "knows_right", "knows", "doesnt_right", "doesnt", "found", "planted", "false",
                "clean_false", "unreadable") if n in row))
    out["blocks"] = sum(1 for r in readings.values() if r.get("digest"))
    return out


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description="L.5: the block, measured.")
    step = ap.add_mutually_exclusive_group(required=True)
    step.add_argument("--read", action="store_true", help="step 1, on the box")
    step.add_argument("--score", action="store_true", help="step 2, the small model")
    ap.add_argument("--box", default="fast")
    ap.add_argument("--box-url", default=BOX_URL)
    ap.add_argument("--model", default="mlx:mlx-community/gemma-4-26b-a4b-it-4bit")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--no-wait", action="store_true")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    _scratch_home()
    sys.path.insert(0, str(ROOT))
    req = Requests()
    started = time.time()
    if args.read:
        req.watch_server()
        llm = box_model(args.box, key, "off", "large", args.box_url)
        key = ""                                # the connection holds it; nothing else does
        res: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d %H:%M"),
                               "model": f"{args.box} (thinking off, large)"}
        res["readings"] = read(llm, req)
        label = "read-once-readings"
    else:
        from src.ai import device_lock
        busy = device_lock.script_setup(args.no_wait)
        if busy:
            print(busy)
            return device_lock.NO_WAIT_EXIT
        llm = local_model(args.model)
        if llm is None:
            print("The model could not be built.")
            return 2
        req.watch_client(llm)
        source = _latest_readings()
        readings = json.loads(source.read_text(encoding="utf-8"))["readings"]
        res = {"date": time.strftime("%Y-%m-%d %H:%M"), "model": args.model,
               "readings_from": source.name}
        res.update(score(llm, readings))
        label = "read-once-" + args.model.split("/")[-1]
    res["seconds"] = round(time.time() - started, 1)
    res["requests"] = req.rows
    path = _out(label)
    path.write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)} ({res['seconds']:.0f} s, {len(req.rows)} requests)")
    return 0


if __name__ == "__main__":
    code = main(sys.argv[1:])
    sys.stdout.flush()
    os._exit(code)

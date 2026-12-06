"""What the writer's server tells about its room (piece A.38, step 1).

One request at a time, made-up text only. Reads the server key from
stdin (``--key-stdin``), never from a command line:

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; } | \\
        venv/bin/python scripts/measure_room.py --url http://10.0.0.50:4000/v1 \\
        --model critic --key-stdin

It asks:

1. ``/models``: what the server says of the model (any context figure);
2. a long piece of prose with a small ``max_tokens`` (200): does the
   reply stop there, and does ``finish_reason`` say ``length``;
3. the same with a large one (8,000): how many tokens the model really
   gives, how many of them went on thinking (``usage`` against the words
   shown), and why it stopped;
4. the same, with thinking asked off.

The figures are written to ``docs/publishing/tier_runs/<date>-room-<label>.json``.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASK = ("Write the opening of a short story, about 3,000 words, in plain past-tense prose: a "
       "lighthouse keeper on a northern island finds a rowing boat on the shingle with no one "
       "in it. No headings, no notes; only the story.")


def _post(url: str, key: str, body: dict, timeout: int = 900) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _get(url: str, key: str) -> dict:
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def _one(url, key, model, max_tokens, thinking_off=False) -> dict:
    body = {"model": model, "messages": [{"role": "user", "content": ASK}],
            "max_tokens": max_tokens, "temperature": 0.8}
    if thinking_off:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    t0 = time.time()
    try:
        data = _post(url.rstrip("/") + "/chat/completions", key, body)
    except Exception as e:                                  # noqa: BLE001
        return {"max_tokens": max_tokens, "thinking_off": thinking_off, "error": str(e)[:300]}
    ch = (data.get("choices") or [{}])[0]
    msg = ch.get("message") or {}
    text = msg.get("content") or ""
    thought = msg.get("reasoning_content") or msg.get("reasoning") or ""
    usage = data.get("usage") or {}
    return {"max_tokens": max_tokens, "thinking_off": thinking_off,
            "seconds": round(time.time() - t0, 1), "finish_reason": ch.get("finish_reason"),
            "completion_tokens": usage.get("completion_tokens"),
            "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get(
                "reasoning_tokens"),
            "words_shown": len(text.split()), "thinking_words": len(thought.split()),
            "think_tag_in_text": "<think>" in text, "ends": text.rstrip()[-40:]}


def main(argv) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--label", default="box")
    a = ap.parse_args(argv)
    key = sys.stdin.read().strip() if a.key_stdin else ""
    out = {"date": date.today().isoformat(), "model": a.model, "steps": []}
    try:
        models = _get(a.url.rstrip("/") + "/models", key)
        out["models"] = [{k: v for k, v in m.items() if k != "permission"}
                         for m in models.get("data") or [] if m.get("id") == a.model] or \
            [m.get("id") for m in models.get("data") or []]
    except Exception as e:                                  # noqa: BLE001
        out["models"] = f"error: {e}"
    for mt, off in ((200, False), (8000, False), (8000, True)):
        step = _one(a.url, key, a.model, mt, off)
        print(json.dumps(step), flush=True)
        out["steps"].append(step)
    path = ROOT / "docs/publishing/tier_runs" / f"{out['date']}-room-{a.label}.json"
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"saved {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

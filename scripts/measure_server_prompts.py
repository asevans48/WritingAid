"""8.3: measure the prompt sizes on one model, on the benchmark samples only.

    # Gemma 4 on this computer (compact prompts; waits for the on-device model, M.1)
    venv/bin/python scripts/measure_server_prompts.py --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit \\
        --parts tests,misses --label gemma4

    # a role on the writer's box, thinking on, off, or as the app does by default
    venv/bin/python scripts/measure_server_prompts.py --box critic --thinking off \\
        --size large --parts tests,misses,long --key-stdin < ~/.writingaid_box_auth

    # one online model (section 3 asks which, and how its key is given)
    venv/bin/python scripts/measure_server_prompts.py --online claude:claude-sonnet-4-5 \\
        --parts tests,misses,long --key-stdin < path/to/key-file

**Parts** (``--parts``, comma-separated):

* ``tests``: the Tests tab's model readings (``score_character_tests``'s
  scorers; ``--tests`` chooses which), each on ``--sample`` items spread
  over its benchmark file.
* ``misses``: ``measure_misses``'s proofreading (``--limit`` passages, one
  seeded copy each, the built-in rules without LanguageTool, so the
  model's share shows), the story read on ``--cases`` short books, and with
  ``--editor`` the planted structural flaws and the letter.
* ``long``: the long read. The story cases' last chapter is put after about
  ``--long-words`` words of the clean benchmark passages, so the planted
  contradiction lies past the standard prompt's 3,500 words; the story read
  and the chapter digest are scored on it (caught; and whether the digest's
  outline reaches the last scene).
* ``pieces``: proofreading the clean passages joined into one chapter, in
  pieces of ``--piece-words`` (the standard 1,200 unless given).

**Thinking** (``--thinking``, for ``--box``): ``on`` (the setup says the
model thinks and thinking cannot be turned off: every request thinks, with
2,048 more tokens allowed, S.2), ``off`` (Always off) or ``auto`` (the
app's default after Test: off for a question of 400 tokens or fewer).
**Size** (``--size``): the A server… box's Prompt size for that role
(``standard`` or ``large``; ``compact`` to compare).

**The key** (``--key-stdin``) is read from standard input into memory and
handed to the connection; it is never printed, logged or written. The run
uses a throwaway settings folder (``HOME`` is moved before anything is
imported), so nothing is written to the writer's settings, and a box's
client never stands in with another model (a failure is counted).

Each run writes ``docs/publishing/server_prompts_runs/<date>-<label>.json``
(a new name if one exists; never over an earlier run) with the figures,
every request's time and tokens, and the model's settings. No project of
the writer's is read; one request at a time; never alongside the tests.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "docs" / "publishing" / "server_prompts_runs"
BOX_URL = "http://10.0.0.50:4000/v1"
REAL_HOME = Path.home()

#: The Tests tab's readings measured by default: short answers, each one
#: request a passage.
DEFAULT_TESTS = ("pov", "cold", "wants", "tone", "senses", "facts", "hook", "engage", "setups",
                 "knows")
_LIST_KEYS = ("passages", "openings", "manuscripts", "projects")


def _scratch_home() -> str:
    """Move HOME to a throwaway folder before the app's modules are imported,
    keeping the model and LanguageTool caches where they are."""
    home = tempfile.mkdtemp(prefix="server-prompts-")
    os.environ.setdefault("HF_HOME", str(REAL_HOME / ".cache" / "huggingface"))
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("LTP_PATH", str(REAL_HOME / ".cache" / "language_tool_python"))
    os.environ["HOME"] = home
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    return home


# ── Every request, timed ──────────────────────────────────────────────

class Requests:
    """Each request's seconds, tokens and how it ended."""

    def __init__(self):
        self.rows: List[Dict[str, Any]] = []
        self.part = ""

    def watch_server(self) -> None:
        from src.ai import model_server
        original = model_server.chat_data

        def chat_data(url, model, messages, **kw):
            t = time.time()
            data = original(url, model, messages, **kw)
            row: Dict[str, Any] = {"part": self.part, "seconds": round(time.time() - t, 2),
                                   "max_tokens": kw.get("max_tokens"),
                                   "thinking_off": bool((kw.get("extra") or {}).get(
                                       "chat_template_kwargs"))}
            try:
                u = data.get("usage") or {}
                row["prompt_tokens"] = u.get("prompt_tokens")
                row["completion_tokens"] = u.get("completion_tokens")
                row["reasoning_chars"] = len(model_server.reasoning_of(data))
                row["finish"] = model_server.finish_reason(data)
                tm = data.get("timings") or {}
                if tm:
                    row["write_tps"] = tm.get("predicted_per_second")
                    row["read_tps"] = tm.get("prompt_per_second")
            except Exception:
                pass
            self.rows.append(row)
            return data
        model_server.chat_data = chat_data

    def watch_client(self, llm: Any) -> None:
        """For a model not on a server: the time of each generate_text."""
        original = llm.generate_text

        def generate_text(prompt, system_prompt=None, *a, **kw):
            t = time.time()
            reply = original(prompt, system_prompt, *a, **kw)
            self.rows.append({"part": self.part, "seconds": round(time.time() - t, 2),
                              "max_tokens": kw.get("max_tokens"),
                              "prompt_chars": len(prompt or "") + len(system_prompt or ""),
                              "reply_chars": len(reply or ""),
                              "error": bool(reply and reply.startswith("Error generating"))})
            return reply
        llm.generate_text = generate_text

    def summary(self, part: str) -> Dict[str, Any]:
        rows = [r for r in self.rows if r["part"] == part]
        if not rows:
            return {"requests": 0}
        secs = [r["seconds"] for r in rows]
        out: Dict[str, Any] = {"requests": len(rows), "seconds": round(sum(secs), 1),
                               "mean_s": round(sum(secs) / len(secs), 1),
                               "longest_s": max(secs)}
        made = [r.get("completion_tokens") for r in rows if r.get("completion_tokens")]
        if made:
            out["completion_tokens"] = sum(made)
            out["mean_completion"] = round(sum(made) / len(made))
        rates = [r["write_tps"] for r in rows if r.get("write_tps")]
        if rates:
            out["write_tps"] = round(sum(rates) / len(rates), 1)
        reads = [r["read_tps"] for r in rows if r.get("read_tps")]
        if reads:
            out["read_tps"] = round(sum(reads) / len(reads), 1)
        out["thought"] = sum(1 for r in rows if r.get("reasoning_chars"))
        out["cut_off"] = sum(1 for r in rows if r.get("finish") == "length")
        out["errors"] = sum(1 for r in rows if r.get("error"))
        return out


# ── The model ─────────────────────────────────────────────────────────

def box_model(role: str, key: str, thinking: str, size: str, url: str = BOX_URL):
    """The box's role as the app asks it, with its setup in the throwaway
    settings: thinking and Prompt size as given. Never stands in."""
    from src.ai import server_profiles, task_server
    setup = {"thinks": True, "prompt_size": size,
             "thinking_off": thinking in ("off", "auto"), "always_off": thinking == "off"}
    server_profiles.save(url, {"route": "completions", "one_at_a_time": True,
                               "tested": time.strftime("%Y-%m-%dT%H:%M"),
                               "listed": ["critic", "coder", "fast"],
                               "models": {role: setup}})
    llm = task_server.TaskServerClient(url, role, api_key=key, task="critique", fallback=None)
    llm.for_job = True                       # a failure is a failure, never another model
    return llm


def online_model(spec: str, key: str):
    """``claude:<model>``, ``chatgpt:<model>`` or ``gemini:<model>``, with the
    key given (never read from the keychain)."""
    from src.ai.llm_client import LLMClient, LLMProvider
    provider, _, name = spec.partition(":")
    return LLMClient(provider=LLMProvider(provider), api_key=key, model=name)


def local_model(spec: str):
    from src.ai import task_llm
    return task_llm.build_llm_from_spec(spec)


# ── The parts ─────────────────────────────────────────────────────────

def sample(data: Dict[str, Any], n: int) -> Dict[str, Any]:
    """``n`` items spread evenly over the benchmark file's list."""
    for key in _LIST_KEYS:
        items = data.get(key)
        if isinstance(items, list) and n and n < len(items):
            step = len(items) / n
            return dict(data, **{key: [items[int(i * step)] for i in range(n)]})
    return data


def part_tests(llm: Any, tests: List[str], n: int, req: Requests) -> Dict[str, Any]:
    import score_character_tests as sct
    loaders = {"who": sct.load, "pov": sct.load_pov, "cold": sct.load_cold,
               "wants": sct.load_wants, "tone": sct.load_tone, "knows": sct.load_knows,
               "senses": sct.load_senses, "facts": sct.load_facts, "hook": sct.load_hook,
               "engage": sct.load_engage, "setups": sct.load_setups}
    scorers = {"who": sct.score_model, "pov": sct.score_pov_model,
               "cold": sct.score_cold_model, "wants": sct.score_wants_model,
               "tone": sct.score_tone_model, "knows": sct.score_knows_model,
               "senses": sct.score_senses_model, "facts": sct.score_facts_model,
               "hook": sct.score_hook_model, "engage": sct.score_engage_model,
               "setups": sct.score_setups_model}
    out: Dict[str, Any] = {}
    for t in tests:
        req.part = f"tests:{t}"
        data = sample(loaders[t](), n if t != "knows" else 0)
        print(f"[{time.strftime('%H:%M:%S')}] {t} …", flush=True)
        try:
            out[t] = scorers[t](llm, data=data, progress=lambda m: print("  " + m, flush=True))
        except Exception as e:
            out[t] = {"failed": str(e)[:300]}
        out[t]["_requests"] = req.summary(req.part)
    return out


def part_misses(llm: Any, limit: int, cases: int, editor: bool, req: Requests) -> Dict[str, Any]:
    import measure_misses as mm
    from src.ai import readiness as rd
    rd.Scanner._languagetool_ready = staticmethod(lambda: False)
    passages = mm.seeded_passages(1)
    if limit:
        step = max(1, len(passages) // limit)
        passages = passages[::step][:limit]
    out: Dict[str, Any] = {"passages": len(passages)}
    req.part = "misses:rules"
    out["rules"] = mm.score_errors(passages)
    req.part = "misses:proofread"
    out["errors"] = mm.score_errors(passages, llm)
    out["errors"]["_requests"] = req.summary(req.part)
    req.part = "misses:story"
    out["story"] = mm.score_story(llm, cases)
    out["story"]["_requests"] = req.summary(req.part)
    if editor:
        req.part = "misses:editor"
        out["editor"] = mm.score_editor(llm)
        out["editor"]["_requests"] = req.summary(req.part)
    return out


def filler(words: int) -> str:
    """About ``words`` words of the clean benchmark passages, as paragraphs."""
    paras: List[str] = []
    total = 0
    for path in sorted((ROOT / "benchmark" / "clean").glob("*.txt")):
        for para in path.read_text(encoding="utf-8").split("\n"):
            if not para.strip():
                continue
            paras.append(para.strip())
            total += len(para.split())
            if total >= words:
                return "\n\n".join(paras)
    return "\n\n".join(paras)


def long_cases(words: int, limit: int = 0) -> List[Dict[str, Any]]:
    import measure_misses as mm
    pad = filler(words)
    out = []
    for c in mm.story_cases(limit or None):
        chapters = list(c["chapters"])
        chapters[-1] = pad + "\n\n" + chapters[-1]
        out.append(dict(c, chapters=chapters, last=c["chapters"][-1]))
    return out


def part_long(llm: Any, words: int, cases: int, req: Requests) -> Dict[str, Any]:
    """The story read and the digest on a last chapter past the 3,500 words."""
    import measure_misses as mm
    from src.ai import chapter_digest
    from src.models.project import Chapter
    padded = long_cases(words, cases)
    mm_cases = mm.story_cases
    mm.story_cases = lambda limit=None: padded
    try:
        req.part = "long:story"
        story = mm.score_story(llm, None)
        story["_requests"] = req.summary(req.part)
    finally:
        mm.story_cases = mm_cases
    req.part = "long:digest"
    reached = read = 0
    notes: List[str] = []
    for c in padded:
        text = c["chapters"][-1]
        pad = text[:len(text) - len(c["last"])]
        tail = set(w.strip(".,;:!?“”\"'’") for w in c["last"].split() if w[:1].isupper())
        tail = {w for w in tail if len(w) > 2 and w not in pad}   # the case's own names
        try:
            got = chapter_digest.read_chapter(llm, Chapter(id="c3", number=3, title="Chapter 3"),
                                              text)
        except Exception as e:
            notes.append(f"{c['id']}: {str(e)[:80]}")
            continue
        read += 1
        said = " ".join(" ".join(str(v) for v in s.values()) if isinstance(s, dict) else str(s)
                        for s in got.get("scenes", []))
        hit = any(name in said for name in tail)
        reached += hit
        if not hit:
            notes.append(f"{c['id']}: the outline stops before the last scene")
        print(f"  digest {c['id']}: {'reaches' if hit else 'stops short'} "
              f"({got.get('read', 'whole chapter')})", flush=True)
    digest = {"read": read, "reached_last_scene": reached, "notes": notes,
              "_requests": req.summary(req.part)}
    return {"words_before": len(filler(words).split()), "story": story, "digest": digest}


def part_pieces(llm: Any, piece_words: int, limit: int, req: Requests) -> Dict[str, Any]:
    """Proofreading the seeded passages joined into one chapter, in pieces."""
    import measure_misses as mm
    from src.ai import proofread
    from src.ai import readiness as rd
    rd.Scanner._languagetool_ready = staticmethod(lambda: False)
    passages = mm.seeded_passages(1)
    if limit:
        passages = passages[:limit]
    text, clean, ins = "", "", []
    for p in passages:
        lead = text + ("\n" if text else "")
        for i in p["insertions"]:
            ins.append(dict(i, start=i["start"] + len(lead), end=i["end"] + len(lead)))
        text = lead + p["text"]
        clean = clean + ("\n" if clean else "") + p["clean"]
    joined = [{"name": "joined", "text": text, "clean": clean, "insertions": ins}]
    if piece_words:
        proofread.CHUNK_WORDS = piece_words
    req.part = "pieces"
    got = mm.score_errors(joined, llm)
    got["_requests"] = req.summary(req.part)
    got["words"] = len(text.split())
    got["piece_words"] = proofread.CHUNK_WORDS
    return got


# ── The run ───────────────────────────────────────────────────────────

def _out_path(label: str) -> Path:
    RUNS.mkdir(parents=True, exist_ok=True)
    base = f"{time.strftime('%Y-%m-%d')}-{label}"
    path = RUNS / f"{base}.json"
    n = 2
    while path.exists():                       # never over an earlier run
        path = RUNS / f"{base}-{n}.json"
        n += 1
    return path


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description="8.3: measure the prompt sizes on one model.")
    who = ap.add_mutually_exclusive_group(required=True)
    who.add_argument("--model", help="a model spec on this computer (mlx:…, hf:…)")
    who.add_argument("--box", help="a role on the writer's box (critic, coder, fast)")
    who.add_argument("--online", help="claude:<model>, chatgpt:<model> or gemini:<model>")
    ap.add_argument("--box-url", default=BOX_URL)
    ap.add_argument("--thinking", choices=("on", "off", "auto"), default="auto")
    ap.add_argument("--size", choices=("compact", "standard", "large"), default="standard",
                    help="the box's Prompt size for the role")
    ap.add_argument("--key-stdin", action="store_true",
                    help="read the key from standard input (never printed or kept)")
    ap.add_argument("--parts", default="tests,misses")
    ap.add_argument("--tests", default=",".join(DEFAULT_TESTS))
    ap.add_argument("--sample", type=int, default=6, help="items per test")
    ap.add_argument("--limit", type=int, default=6, help="proofreading passages")
    ap.add_argument("--cases", type=int, default=6, help="story cases")
    ap.add_argument("--editor", action="store_true")
    ap.add_argument("--long-words", type=int, default=3800)
    ap.add_argument("--piece-words", type=int, default=0)
    ap.add_argument("--label", default="")
    ap.add_argument("--no-wait", action="store_true")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    _scratch_home()
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "scripts"))
    req = Requests()
    if args.box:
        req.watch_server()
        llm = box_model(args.box, key, args.thinking, args.size, args.box_url)
        name = f"{args.box} (thinking {args.thinking}, {args.size})"
    elif args.online:
        llm = online_model(args.online, key)
        req.watch_client(llm)
        name = args.online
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
        name = args.model
    key = ""                                    # the connection holds it; nothing else does
    from src.ai import model_profile
    res: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d %H:%M"), "model": name,
                           "size": model_profile.size(llm), "thinking": args.thinking,
                           "args": {k: v for k, v in vars(args).items() if k != "key_stdin"}}
    parts = [p.strip() for p in args.parts.split(",") if p.strip()]
    started = time.time()
    if "tests" in parts:
        res["tests"] = part_tests(llm, [t for t in args.tests.split(",") if t], args.sample, req)
    if "misses" in parts:
        res["misses"] = part_misses(llm, args.limit, args.cases, args.editor, req)
    if "long" in parts:
        res["long"] = part_long(llm, args.long_words, args.cases, req)
    if "pieces" in parts:
        res["pieces"] = part_pieces(llm, args.piece_words, args.limit, req)
    res["seconds"] = round(time.time() - started, 1)
    res["requests"] = req.rows
    path = _out_path(args.label or (args.box or args.online or args.model or "run")
                     .replace("/", "_").replace(":", "_")
                     + (f"-think-{args.thinking}-{args.size}" if args.box else ""))
    path.write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)} ({res['seconds']:.0f} s, {len(req.rows)} requests)")
    return 0


if __name__ == "__main__":
    code = main(sys.argv[1:])
    sys.stdout.flush()
    os._exit(code)

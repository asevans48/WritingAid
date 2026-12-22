"""Stage 1 of the sampling controller: explore, on invented prompts only
(piece T.3).

    # the box: the key on stdin, never on the command line
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        HOME=$(mktemp -d) venv/bin/python scripts/sampling_explore.py \\
        --family chat --engine box --model fast --key-stdin --episodes 3000 --hours 4
    # this computer (Gemma 4, waiting for the on-device model's lock)
    HOME=$(mktemp -d) HF_HOME=~/.cache/huggingface venv/bin/python \\
        scripts/sampling_explore.py --family chat --engine mlx --episodes 1500
    # today's settings, for the baseline and the on-policy check
    … scripts/sampling_explore.py --family chat --engine box --model fast --policy today \\
        --episodes 360

**The behaviour policy:** each setting's level uniformly at random, so
every one of the 320 actions has probability 1/320, logged with it; one
decision a reply (one step an episode). ``--policy today`` runs today's
settings instead (probability 1, policy "today"), for ``b``, the band
and the off-policy estimates' check.

* Only the ``train`` and ``eval`` prompts of ``sampling_prompts`` are
  used; the ``ab`` prompts are never explored.
* **A fixed list of seeds:** episode ``i``'s prompt, action and engine
  seed come from ``(--seed, i)`` alone, so the run is the same however
  it is cut into parts, and **resumable**: it reads its own log and
  carries on from the next episode. ``--episodes`` is the total wanted;
  ``--limit`` how many to add in this part; ``--hours`` stops in time.
  ``--max-tokens`` gives every reply that many at most (T.5 (a): 2,000 on
  the box, as the app's chat asks), else each prompt's own figure.
* **One request at a time.** If the box stops answering, it waits and
  tries again gently (30 s, then longer), and gives up after 30 minutes
  down; ``--no-wait`` gives up at once (and does not wait for the
  on-device model's lock).
* The steps go to the run's own log, ``runs/sampling/<run>/explore.jsonl``
  (or ``today.jsonl``), through ``env.LoggingWrapper(path=…)``: never the
  app's log. The invented text is kept beside it (``…-text.jsonl``,
  ``engines.segment_dict``), so episodes can be replayed.
* Coverage (how often each level of each setting was tried) is printed
  as it goes and at the end.

**Per segment (T.4, ``--segments``):** each reply is written 48 tokens
a segment at the app's own length (``--max-tokens``: 2,000 on the box,
1,024 on this computer, as the app asks), with the limiter and the
shield on as in use. The first segment's levels are T.3's per-reply
choice (``--first-policy``) in half the episodes and a uniform draw in
the other half; after it each setting holds with probability 0.6, else
moves one level (``offline_seq.SegmentBehaviour``); the probability of
each choice is logged. The run is ``seg-<family>-<model>``; resumable in
the same way (an episode cut part-way is written again from its start,
and the learner drops the unfinished one).

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        HOME=$(mktemp -d) venv/bin/python scripts/sampling_explore.py --segments \\
        --family chat --engine box --model fast --key-stdin --episodes 4000 --hours 4

Imports Gymnasium (``env.py``): a development dependency.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

BOX_URL = "http://10.0.0.50:4000/v1"
GEMMA = "mlx-community/gemma-4-26b-a4b-it-4bit"
RUNS = ROOT / "runs" / "sampling"
SEED = 20261212
DOWN_LIMIT_S = 30 * 60
WAITS = (30, 60, 120, 240, 300)


def run_dir(args: argparse.Namespace) -> Path:
    base = Path(args.runs) if args.runs else RUNS
    name = args.run or f"{args.family}-{args.model or args.engine}"
    return base / name


def files(folder: Path, policy: str) -> Dict[str, Path]:
    stem = "today" if policy == "today" else "explore"
    return {"log": folder / f"{stem}.jsonl", "text": folder / f"{stem}-text.jsonl",
            "meta": folder / "meta.json"}


def done_episodes(log_path: Path) -> int:
    """Episodes already in the run's log (each ended)."""
    from src.ai.sampling import log
    seen = set()
    for s in log.read(path=log_path).steps:
        if s.get("terminated") or s.get("truncated"):
            seen.add(s.get("episode"))
    return len(seen)


def read_levels(log_path: Path) -> List[List[int]]:
    from src.ai.sampling import log
    return [list(s.get("applied") or []) for s in log.read(path=log_path).steps
            if s.get("step") == 0]


def make_engine(args: argparse.Namespace, key: str = "") -> Any:
    from src.ai.sampling import engines
    if args.engine == "fake":
        return engines.FakeEngine(per_segment=bool(getattr(args, "segments", False)))
    if args.engine == "box":
        # one decision a reply: the env is given segment_tokens=None
        return engines.BoxEngine(args.url, args.model, key, timeout=args.timeout)
    if args.engine == "mlx":
        from src.ai import device_lock, mlx_utils
        device_lock.configure(no_wait=bool(args.no_wait))
        device_lock.set_role("script", "sampling_explore")
        mlx_utils.guard_torchvision_if_mismatched()
        model, tok = mlx_utils.load_mlx_model(args.model_id)
        return engines.MlxEngine(model, tok, model_id=args.model_id)
    raise SystemExit(f"unknown engine {args.engine}")


class Keep:
    """The engine, keeping the segments of the episode being written (the
    invented text, kept beside the run for replays)."""

    def __init__(self, engine: Any):
        self.engine = engine
        self.segments: List[Any] = []

    def __getattr__(self, name: str) -> Any:
        return getattr(self.engine, name)

    def start(self, request: Any, seed: int) -> None:
        self.segments = []
        self.engine.start(request, seed)

    def write(self, settings: Any, max_tokens: int) -> Any:
        seg = self.engine.write(settings, max_tokens)
        self.segments.append(seg)
        return seg

    def close(self) -> None:
        self.engine.close()


def _meta(folder: Path, args: argparse.Namespace, engine: Any) -> Dict[str, Any]:
    import sampling_prompts as sp
    from src.ai.sampling import features, telemetry
    path = folder / "meta.json"
    meta: Dict[str, Any] = {}
    if path.exists():
        meta = json.loads(path.read_text(encoding="utf-8"))
        if meta.get("prompt_version") != sp.PROMPT_VERSION:
            raise SystemExit(f"{folder} was run with prompts {meta.get('prompt_version')}, "
                             f"not {sp.PROMPT_VERSION}: start a new run, never pool them")
        if meta.get("seed") != args.seed:
            raise SystemExit(f"{folder} was run with seed {meta.get('seed')}, not {args.seed}")
    meta.update({"family": args.family, "engine": args.engine, "model": args.model,
                 "model_id": args.model_id if args.engine == "mlx" else "",
                 "seed": args.seed, "prompt_version": sp.PROMPT_VERSION,
                 "obs_version": telemetry.OBS_VERSION,
                 "features_version": features.FEATURES_VERSION,
                 "one_decision_a_reply": True,
                 "route": ("completions (ChatML, thinking off)" if args.engine == "box"
                           and getattr(engine, "per_segment", False) else args.engine)})
    meta.setdefault("parts", [])
    return meta


def explore(args: argparse.Namespace, engine: Any = None, key: str = "") -> Dict[str, Any]:
    import numpy as np
    import sampling_prompts as sp
    from src.ai.sampling import engines as eng_mod, knobs, offline
    from src.ai.sampling.env import LoggingWrapper, SamplingEnv, TaskSource
    from src.ai.sampling.reward import RewardConfig

    folder = run_dir(args)
    folder.mkdir(parents=True, exist_ok=True)
    paths = files(folder, args.policy)
    fake = args.engine == "fake"
    tasks = sp.tasks(args.family, ("train", "eval"), fake=fake)
    if not tasks:
        raise SystemExit(f"no prompts for {args.family}")
    if args.max_tokens:                  # T.5 (a): at the app's own longest reply
        import dataclasses
        tasks = [dataclasses.replace(t, max_tokens=int(args.max_tokens)) for t in tasks]
    engine = engine if engine is not None else make_engine(args, key)
    kept = Keep(engine)
    meta = _meta(folder, args, engine)
    verifier = None if fake else sp.verifier(args.family)
    env = SamplingEnv(kept, TaskSource(tasks), segment_tokens=None,
                      reward=RewardConfig(), verifier=verifier)
    model = args.model or getattr(engine, "name", args.engine)
    wrapped = LoggingWrapper(env, policy="today" if args.policy == "today" else offline.BEHAVIOUR,
                             model=model, path=paths["log"])
    behaviour = offline.Uniform()
    start = done_episodes(paths["log"])
    want = int(args.episodes)
    stop_at = want if args.limit is None else min(want, start + int(args.limit))
    t0 = time.time()
    levels_seen = read_levels(paths["log"])
    added, down_since, reason = 0, None, "done"
    i = start
    print(f"{folder.name}: {start} episodes already, running to {stop_at} "
          f"({args.policy}, {args.engine} {model}, prompts {sp.PROMPT_VERSION})", flush=True)
    while i < stop_at:
        if args.hours is not None and time.time() - t0 >= float(args.hours) * 3600.0:
            reason = "hours"
            break
        rng = np.random.default_rng([int(args.seed), int(i)])
        task = tasks[int(rng.integers(len(tasks)))]
        if args.policy == "today":
            levels, p = knobs.TODAY_LEVELS, 1.0
        else:
            levels, p = behaviour.act(rng)
        engine_seed = int(rng.integers(2 ** 31))
        try:
            wrapped.reset(seed=int(i), options={"task": task.id, "engine_seed": engine_seed})
            wrapped.set_propensity(p)
            _obs, r, term, trunc, info = wrapped.step(np.asarray(levels))
        except KeyboardInterrupt:
            reason = "interrupted"
            break
        except Exception as e:                                    # noqa: BLE001
            now = time.time()
            down_since = down_since or now
            if args.no_wait or now - down_since >= DOWN_LIMIT_S:
                reason = f"engine failed ({type(e).__name__})"
                break
            wait = WAITS[min(len(WAITS) - 1, sum(1 for w in WAITS if now - down_since > w))]
            print(f"  episode {i}: {type(e).__name__}: {str(e)[:120]}; waiting {wait} s",
                  flush=True)
            time.sleep(wait)
            continue
        down_since = None
        rec = {"i": int(i), "episode": wrapped.episode, "task_id": task.id,
               "part": sp.part_of(args.family, task.id), "seed": engine_seed,
               "levels": list(info["applied"]), "engine": getattr(engine, "gauge_engine", ""),
               "prompt_version": sp.PROMPT_VERSION, "text": env.text,
               "verdict": info.get("verdict"), "reward": float(r),
               "finish_reason": info.get("finish_reason")}
        rec["segments"] = [eng_mod.segment_dict(sg) for sg in kept.segments]
        with open(paths["text"], "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        levels_seen.append(list(info["applied"]))
        added += 1
        i += 1
        if added % int(args.every) == 0:
            cov = offline.coverage(levels_seen)
            least = min(min(v) for v in cov.values())
            rate = (time.time() - t0) / added
            print(f"  {i} episodes; the least-tried level {least} times; "
                  f"{rate:.1f} s an episode", flush=True)
    cov = offline.coverage(levels_seen)
    took = time.time() - t0
    meta["parts"].append({"policy": args.policy, "from": start, "to": i, "added": added,
                          "seconds": round(took, 1), "stopped": reason,
                          **({"max_tokens": int(args.max_tokens)} if args.max_tokens else {}),
                          "when": time.strftime("%Y-%m-%d %H:%M"),
                          "requests": int(getattr(engine, "requests", added) or added)})
    meta[f"coverage_{args.policy}"] = cov
    tmp = paths["meta"].with_suffix(".tmp")
    tmp.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    tmp.replace(paths["meta"])
    print(f"{folder.name}: {added} added in {took / 60:.1f} min ({reason}); {i} in all", flush=True)
    for name, counts in cov.items():
        print(f"  {name:20s} {counts}")
    return {"added": added, "total": i, "stopped": reason, "coverage": cov, "folder": folder,
            "seconds": took}


APP_MAX_TOKENS = {"box": 2000, "mlx": 1024, "fake": 240}
USUAL_SPEED = {"box": 57.0, "mlx": 47.0, "fake": 0.0}
POLICIES = ROOT / "src" / "ai" / "sampling" / "policies"
TIER_RUNS = ROOT / "docs" / "publishing" / "tier_runs"


def first_policy_path(args: argparse.Namespace) -> Optional[Path]:
    """T.3's per-reply policy for the first segment: ``--first-policy``, or
    the shipped one for this family and engine when there is one."""
    if args.first_policy:
        return Path(args.first_policy)
    name = {("chat", "box"): "chat-fast", ("chat", "mlx"): "chat-gemma-4"}.get(
        (args.family, args.engine))
    p = POLICIES / f"{name}.npz" if name else None
    return p if p is not None and p.exists() else None


def band_for(family: str, engine: str, model: str) -> Optional[tuple]:
    """The surprisal band T.3 measured at today's settings (its baseline
    figures in ``tier_runs``), or None."""
    key = f"{family}|{'box' if engine == 'box' else 'mlx'}|"
    for p in sorted(TIER_RUNS.glob("*-sampling-baseline-*.json"), reverse=True):
        try:
            groups = json.loads(p.read_text(encoding="utf-8")).get("groups", {})
        except (OSError, ValueError):
            continue
        for k, g in groups.items():
            if k.startswith(key) and (engine != "box" or k.endswith(f"|{model}")) \
                    and g.get("band"):
                return tuple(float(x) for x in g["band"])
    return None


def segment_reward(args: argparse.Namespace) -> Any:
    from src.ai.sampling.reward import RewardConfig
    band = None if args.engine == "fake" else band_for(args.family, args.engine, args.model)
    return RewardConfig(band=band, latency_prompt=args.engine == "box")


def explore_segments(args: argparse.Namespace, engine: Any = None, key: str = "") -> Dict[str, Any]:
    """The per-segment exploring run (T.4, step 1)."""
    import dataclasses
    import numpy as np
    import sampling_prompts as sp
    from src.ai.sampling import engines as eng_mod, features, offline, offline_seq, seq
    from src.ai.sampling.env import LoggingWrapper, SamplingEnv, TaskSource
    from src.ai.sampling.policy import LinearPolicy, Policy

    folder = run_dir(args)
    folder.mkdir(parents=True, exist_ok=True)
    paths = files(folder, args.policy)
    fake = args.engine == "fake"
    base_tasks = sp.tasks(args.family, ("train", "eval"), fake=fake)
    if not base_tasks:
        raise SystemExit(f"no prompts for {args.family}")
    max_tokens = int(args.max_tokens or APP_MAX_TOKENS[args.engine])
    tasks = [dataclasses.replace(t, max_tokens=max_tokens) for t in base_tasks]
    engine = engine if engine is not None else make_engine(args, key)
    kept = Keep(engine)
    meta = _meta(folder, args, engine)
    fp = first_policy_path(args)
    first = Policy.load(fp) if fp is not None else None
    if first is not None and not isinstance(first, LinearPolicy):
        first = None
    behaviour = offline_seq.SegmentBehaviour(first)
    if args.policy == "today":
        behaviour = offline_seq.SegmentBehaviour(None, hold=1.0)
    cfg = segment_reward(args)
    usual = USUAL_SPEED[args.engine] if args.usual_speed is None else float(args.usual_speed)
    meta.update({"one_decision_a_reply": False, "segments": True, "segment_tokens": 48,
                 "max_tokens": max_tokens, "first_policy": str(fp.name) if fp else None,
                 "behaviour": behaviour.name if args.policy != "today" else "today",
                 "hold": behaviour.hold, "first_from_policy": behaviour.from_policy,
                 "band": list(cfg.band) if cfg.band else None, "usual_speed": usual,
                 "latency_prompt": cfg.latency_prompt})
    tmp = paths["meta"].with_suffix(".tmp")                # written at the start too
    tmp.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    tmp.replace(paths["meta"])
    verifier = None if fake else sp.verifier(args.family)
    env = SamplingEnv(kept, TaskSource(tasks), segment_tokens=48, reward=cfg,
                      verifier=verifier, usual_speed=usual)
    model = args.model or getattr(engine, "name", args.engine)
    wrapped = LoggingWrapper(env, policy="today" if args.policy == "today" else behaviour.name,
                             model=model, path=paths["log"])
    gauge_engine = getattr(engine, "gauge_engine", "box")
    ctx_engine = "box" if gauge_engine == "box" else "mlx"
    start = done_episodes(paths["log"])
    want = int(args.episodes)
    stop_at = want if args.limit is None else min(want, start + int(args.limit))
    t0 = time.time()
    added, steps, down_since, reason = 0, 0, None, "done"
    levels_seen = read_levels(paths["log"])
    i = start
    print(f"{folder.name}: {start} episodes already, running to {stop_at} "
          f"(per segment, {args.engine} {model}, {max_tokens} tokens at most, first from "
          f"{fp.name if fp else 'today'}, prompts {sp.PROMPT_VERSION})", flush=True)
    while i < stop_at:
        if args.hours is not None and time.time() - t0 >= float(args.hours) * 3600.0:
            reason = "hours"
            break
        if (folder / "stop").exists():                  # a clean pause: touch <run>/stop
            (folder / "stop").unlink()
            reason = "paused"
            break
        rng = np.random.default_rng([int(args.seed), int(i)])
        ti = int(rng.integers(len(tasks)))
        task = tasks[ti]
        c3 = features.context(base_tasks[ti], engine=ctx_engine)    # T.3's range, as it learned
        if args.policy == "today":
            lv0, p0, src = tuple(task.today.levels), 1.0, "today"
        else:
            lv0, p0, src = behaviour.first(rng, c3)
        engine_seed = int(rng.integers(2 ** 31))
        moves: List[List[int]] = []
        shielded = 0
        try:
            wrapped.reset(seed=int(i), options={"task": task.id, "engine_seed": engine_seed})
            _obs, r, term, trunc, info = wrapped.step(np.asarray(lv0), propensity=p0)
            total = float(r)
            n = 1
            while not (term or trunc):
                lv = env.limiter.current
                dw = env.limiter.moved_last
                if args.policy == "today":
                    mv, p = seq.HOLD, 1.0
                else:
                    mv, p = behaviour.move(rng, lv, dw)
                _obs, r, term, trunc, info = wrapped.step(np.asarray(seq.target_of(lv, mv)),
                                                          propensity=p)
                moves.append(list(mv))
                shielded += int(bool(info.get("shielded")))
                total += float(r)
                n += 1
        except KeyboardInterrupt:
            reason = "interrupted"
            break
        except Exception as e:                                    # noqa: BLE001
            now = time.time()
            down_since = down_since or now
            if args.no_wait or now - down_since >= DOWN_LIMIT_S:
                reason = f"engine failed ({type(e).__name__})"
                break
            wait = WAITS[min(len(WAITS) - 1, sum(1 for w in WAITS if now - down_since > w))]
            print(f"  episode {i}: {type(e).__name__}: {str(e)[:120]}; waiting {wait} s",
                  flush=True)
            time.sleep(wait)
            continue
        down_since = None
        rec = {"i": int(i), "episode": wrapped.episode, "task_id": task.id,
               "part": sp.part_of(args.family, task.id), "seed": engine_seed,
               "first": list(lv0), "first_from": src, "first_p": p0, "moves": moves,
               "steps": n, "shielded": shielded, "engine": gauge_engine,
               "prompt_version": sp.PROMPT_VERSION, "text": env.text,
               "verdict": info.get("verdict"), "return": total,
               "finish_reason": info.get("finish_reason")}
        rec["segments"] = [eng_mod.segment_dict(sg) for sg in kept.segments]
        with open(paths["text"], "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        levels_seen.append(list(lv0))
        added += 1
        steps += n
        i += 1
        if added % int(args.every) == 0:
            rate = (time.time() - t0) / added
            print(f"  {i} episodes; {steps / added:.1f} segments an episode; "
                  f"{rate:.1f} s an episode", flush=True)
    took = time.time() - t0
    meta["parts"].append({"policy": args.policy, "from": start, "to": i, "added": added,
                          "steps": steps, "seconds": round(took, 1), "stopped": reason,
                          "when": time.strftime("%Y-%m-%d %H:%M"),
                          "requests": int(getattr(engine, "requests", steps) or steps)})
    meta[f"coverage_{args.policy}"] = offline.coverage(levels_seen)
    tmp = paths["meta"].with_suffix(".tmp")
    tmp.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    tmp.replace(paths["meta"])
    print(f"{folder.name}: {added} added in {took / 60:.1f} min ({reason}); {i} in all; "
          f"{steps} segments", flush=True)
    return {"added": added, "total": i, "stopped": reason, "folder": folder,
            "seconds": took, "steps": steps}


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--family", default="chat")
    ap.add_argument("--engine", default="box", choices=("box", "mlx", "fake"))
    ap.add_argument("--model", default="", help="the box's model name (fast, critic…)")
    ap.add_argument("--model-id", default=GEMMA, help="the MLX model (this computer)")
    ap.add_argument("--url", default=BOX_URL)
    ap.add_argument("--key-stdin", action="store_true",
                    help="read the box's key from the first line of stdin")
    ap.add_argument("--policy", default="explore", choices=("explore", "today"))
    ap.add_argument("--episodes", type=int, default=1500, help="the total wanted")
    ap.add_argument("--limit", type=int, default=None, help="at most this many added now")
    ap.add_argument("--hours", type=float, default=None)
    ap.add_argument("--no-wait", action="store_true")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--run", default="")
    ap.add_argument("--runs", default="")
    ap.add_argument("--timeout", type=float, default=180.0)
    ap.add_argument("--every", type=int, default=100)
    ap.add_argument("--segments", action="store_true",
                    help="T.4: per segment, at the app's own length")
    ap.add_argument("--max-tokens", type=int, default=None)
    ap.add_argument("--first-policy", default="")
    ap.add_argument("--usual-speed", type=float, default=None)
    return ap


def main(argv: Optional[List[str]] = None, engine: Any = None) -> int:
    args = parser().parse_args(argv)
    if args.engine == "mlx" and not args.model:
        args.model = "gemma-4"
    if args.engine == "fake" and not args.model:
        args.model = "fake"
    key = ""
    if args.engine == "box" and engine is None:
        if not args.key_stdin:
            raise SystemExit("the box's key goes on stdin: --key-stdin")
        key = sys.stdin.readline().strip()
    if args.segments:
        if not args.run:
            args.run = f"seg-{args.family}-{args.model or args.engine}"
        got = explore_segments(args, engine=engine, key=key)
    else:
        got = explore(args, engine=engine, key=key)
    return 0 if got["stopped"] in ("done", "hours", "paused") else 4


if __name__ == "__main__":
    raise SystemExit(main())

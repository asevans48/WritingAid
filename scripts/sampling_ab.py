"""The live A/B of a learned per-reply policy (piece T.3, step 8).

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        HOME=$(mktemp -d) venv/bin/python scripts/sampling_ab.py \\
        --family chat --engine box --model fast --key-stdin \\
        --policy runs/sampling/chat-fast/sampling_policy.npz --draws 8

Run **only for a family and model whose offline interval's lower end is
above today** (``sampling_learn.py`` says). On the ``ab`` prompts of
``sampling_prompts`` (never explored), three arms, interleaved so the
box's drift falls on all alike:

* ``policy``: the learned policy's choice for the prompt;
* ``today``: today's fixed settings;
* ``sampling``: A.40's "sampling" way with its exact values (0.9, 1.0 and
  1.05 in turn, ``top_p`` 0.95, ``min_p`` 0.05).

The box's seed does not repeat a reply (T.1), so each arm is drawn
``--draws`` times on every prompt and compared by its mean. Reported:
each verifier part, the reward and its parts, the **set term** (the
draws of one prompt and arm scored as a set: twins and same openings),
the speed and length; the policy less each other arm per prompt, with a
bootstrap interval over prompts. **Passed** (``offline.passes_ab``)
against *today*: no part worse beyond noise and at least one better, and
no slower than the reward's allowance (25%).

**Per segment (T.4, ``--segments``):** the arms are ``policy`` (the
per-segment policy, ``--policy`` a ``seq_policy.npz``, after T.3's first
segment), ``held`` (T.3's per-reply choice held for the reply,
``--first-policy``) and ``today``, each written 48 tokens a segment at
the app's length with the limiter and the shield on; the gate is against
``held`` (a per-segment policy that does not beat choosing once is not
worth its risk), with moves, reversals and the shield's rate beside it.
Written to ``ab-seg.jsonl`` in the per-segment run's folder.

Resumable: every reply is one line in ``runs/sampling/<run>/ab.jsonl``
(with its invented text). Figures (no text) to
``docs/publishing/tier_runs/<date>-sampling-<label>.json``.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

ARMS = ("policy", "today", "sampling")
SPEED_ALLOWANCE = 0.25
DOWN_LIMIT_S = 30 * 60


def _done(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def plan(tasks: List[Any], draws: int) -> List[tuple]:
    """(draw, task index, arm) in a fixed interleaved order: each draw
    visits every prompt, each prompt's arms in an order that turns."""
    order = []
    for k in range(int(draws)):
        for ti in range(len(tasks)):
            rot = (k + ti) % len(ARMS)
            for arm in ARMS[rot:] + ARMS[:rot]:
                order.append((k, ti, arm))
    return order


def settings_for(arm: str, task: Any, k: int, pol: Any, engine_name: str):
    from src.ai.sampling import features, knobs, offline
    base = task.today.base_temperature
    if arm == "today":
        return knobs.settings_of(knobs.TODAY_LEVELS, base), list(knobs.TODAY_LEVELS)
    if arm == "sampling":
        return offline.sampling_way_settings(k), None
    c = features.context(task, engine=engine_name)
    lv = pol.act(c).levels
    return knobs.settings_of(lv, base), list(lv)


def run_ab(args: argparse.Namespace, engine: Any = None, key: str = "") -> Dict[str, Any]:
    import sampling_prompts as sp
    from src.ai.sampling import offline
    from src.ai.sampling.policy import Policy
    from sampling_explore import make_engine

    folder = (Path(args.runs) if args.runs else ROOT / "runs" / "sampling") / (
        args.run or f"{args.family}-{args.model or args.engine}")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "ab.jsonl"
    fake = args.engine == "fake"
    tasks = sp.tasks(args.family, ("ab",), fake=fake)
    if args.prompts:
        tasks = tasks[:int(args.prompts)]
    pol = Policy.load(args.policy)
    engine = engine if engine is not None else make_engine(args, key)
    verifier = None if fake else sp.verifier(args.family)
    gauge_engine = getattr(engine, "gauge_engine", "box")
    ctx_engine = "box" if gauge_engine == "box" else "mlx"
    done = {(r["k"], r["task_id"], r["arm"]) for r in _done(path)}
    t0 = time.time()
    down_since = None
    stopped = "done"
    for k, ti, arm in plan(tasks, args.draws):
        task = tasks[ti]
        if (k, task.id, arm) in done:
            continue
        if args.hours is not None and time.time() - t0 >= args.hours * 3600:
            stopped = "hours"
            break
        settings, levels = settings_for(arm, task, k, pol, ctx_engine)
        try:
            got = offline.one_reply(engine, task, settings, verifier=verifier,
                                    seed=1000003 * (k + 1) + ti)
        except KeyboardInterrupt:
            stopped = "interrupted"
            break
        except Exception as e:                                    # noqa: BLE001
            now = time.time()
            down_since = down_since or now
            if args.no_wait or now - down_since >= DOWN_LIMIT_S:
                stopped = f"engine failed ({type(e).__name__})"
                break
            print(f"  {type(e).__name__}: {str(e)[:120]}; waiting 60 s", flush=True)
            time.sleep(60)
            continue
        down_since = None
        rec = {"k": k, "task_id": task.id, "arm": arm, "levels": levels,
               "settings": settings.as_dict(), "prompt_version": sp.PROMPT_VERSION, **got}
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        done.add((k, task.id, arm))
    rows = [r for r in _done(path) if r["task_id"] in {t.id for t in tasks}]
    summary = summarise(rows, n_boot=args.boot)
    summary.update({"family": args.family, "engine": args.engine, "model": args.model,
                    "policy": str(args.policy), "draws": args.draws, "prompts": len(tasks),
                    "stopped": stopped, "seconds": round(time.time() - t0, 1),
                    "requests": int(getattr(engine, "requests", 0) or 0),
                    "prompt_version": sp.PROMPT_VERSION, "when": time.strftime("%Y-%m-%d %H:%M")})
    report = args.report or (ROOT / "docs" / "publishing" / "tier_runs" /
                             f"{time.strftime('%Y-%m-%d')}-sampling-{args.label or args.model}.json")
    if not args.no_report:
        Path(report).parent.mkdir(parents=True, exist_ok=True)
        Path(report).write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
        print(f"Figures: {report}")
    return summary


def summarise(rows: List[Dict[str, Any]], n_boot: int = 2000, arms: tuple = ARMS,
              others: tuple = ("today", "sampling"), gate_against: str = "today",
              verifier_only: bool = False) -> Dict[str, Any]:
    """Per arm, the means; the policy less each other arm with its
    interval over prompts; and the gate against ``gate_against``."""
    import numpy as np
    from src.ai.sampling import offline, verify
    ARMS = arms                                                    # noqa: N806
    by: Dict[str, Dict[str, Dict[str, List[float]]]] = {a: {} for a in ARMS}
    texts: Dict[str, Dict[str, List[str]]] = {a: {} for a in ARMS}
    for r in rows:
        arm, t = r["arm"], r["task_id"]
        vals = {"reward": r["reward"], "score": r["score"], "tokens": r["tokens"],
                "seconds": r["seconds"], "tokens_per_s": r["tokens_per_s"],
                "hard_failure": 1.0 if r["hard_failure"] else 0.0}
        for k in ("moves", "reversals", "shielded", "steps"):
            if k in r:
                vals[k] = float(r[k])
        for k, v in (r.get("verdict") or {}).get("parts", {}).items():
            vals[f"part:{k}"] = v
        for k, v in (r.get("reward_parts") or {}).items():
            vals[f"reward:{k}"] = v
        for k, v in vals.items():
            by[arm].setdefault(k, {}).setdefault(t, []).append(float(v))
        texts[arm].setdefault(t, []).append(r.get("text") or "")
    for arm in ARMS:
        for t, xs in texts[arm].items():
            if len(xs) >= 2:
                s = verify.verify_set(xs)
                by[arm].setdefault("set", {})[t] = [float(s.score)]
    out: Dict[str, Any] = {"arms": {}, "vs": {}}
    for arm in ARMS:
        out["arms"][arm] = {k: float(np.mean([np.mean(v) for v in per.values()]))
                            for k, per in sorted(by[arm].items()) if per}
        out["arms"][arm]["replies"] = sum(len(v) for v in by[arm].get("reward", {}).values())
    lower_better = {"hard_failure": False, "seconds": False}
    gate_parts = [k for k in by["policy"] if k.startswith("part:") or k.startswith("reward:")
                  or k in ("reward", "set", "hard_failure")]
    if verifier_only:
        # T.4: the verifier's parts and the reward; moves, reversals and the
        # shield are judged by their own limits, not as parts that must not worsen
        gate_parts = [k for k in gate_parts if not k.startswith("reward:")]
    for other in others:
        diffs = {k: offline.paired(by["policy"].get(k, {}), by[other].get(k, {}),
                                   n_boot=n_boot) for k in set(by["policy"]) | set(by[other])}
        out["vs"][other] = diffs
        passed, better, worse = offline.passes_ab(
            {k: diffs[k] for k in gate_parts if k in diffs},
            higher_better={k: lower_better.get(k, True) for k in gate_parts})
        sp_p = out["arms"]["policy"].get("tokens_per_s") or 0.0
        sp_o = out["arms"][other].get("tokens_per_s") or 0.0
        slow = bool(sp_o) and sp_p < sp_o * (1 - SPEED_ALLOWANCE)
        out[f"passed_vs_{other}"] = bool(passed and not slow)
        out[f"better_vs_{other}"] = better
        out[f"worse_vs_{other}"] = worse
        out[f"slower_vs_{other}"] = slow
    out["passed"] = out[f"passed_vs_{gate_against}"]
    out["gate_against"] = gate_against
    return out


SEG_ARMS = ("policy", "held", "today")


def run_ab_segments(args: argparse.Namespace, engine: Any = None, key: str = "") -> Dict[str, Any]:
    """The live A/B of a per-segment policy (T.4, step 6)."""
    import dataclasses
    import numpy as np
    import sampling_prompts as sp
    import sampling_explore as ex
    from src.ai.sampling import features, offline_seq as osq, seq
    from src.ai.sampling.env import SamplingEnv, TaskSource
    from src.ai.sampling.policy import LinearPolicy, Policy

    folder = (Path(args.runs) if args.runs else ROOT / "runs" / "sampling") / (
        args.run or f"seg-{args.family}-{args.model or args.engine}")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "ab-seg.jsonl"
    fake = args.engine == "fake"
    base = sp.tasks(args.family, ("ab",), fake=fake)
    if args.prompts:
        base = base[:int(args.prompts)]
    max_tokens = int(args.max_tokens or ex.APP_MAX_TOKENS[args.engine])
    tasks = [dataclasses.replace(t, max_tokens=max_tokens) for t in base]
    step_policy = seq.load(args.policy)
    if step_policy is None:
        raise SystemExit(f"no per-segment policy at {args.policy}")
    args.segments = True
    fp = ex.first_policy_path(args)
    first = Policy.load(fp) if fp is not None else None
    first = first if isinstance(first, LinearPolicy) else None
    arms = osq.arms(first, step_policy)
    engine = engine if engine is not None else ex.make_engine(args, key)
    verifier = None if fake else sp.verifier(args.family)
    cfg = ex.segment_reward(args)
    usual = ex.USUAL_SPEED[args.engine] if args.usual_speed is None else float(args.usual_speed)
    env = SamplingEnv(engine, TaskSource(tasks), segment_tokens=48, reward=cfg,
                      verifier=verifier, usual_speed=usual)
    ctx_engine = "box" if getattr(engine, "gauge_engine", "box") == "box" else "mlx"
    done = {(r["k"], r["task_id"], r["arm"]) for r in _done(path)}
    order = []
    for k in range(int(args.draws)):
        for ti in range(len(tasks)):
            rot = (k + ti) % len(SEG_ARMS)
            for arm in SEG_ARMS[rot:] + SEG_ARMS[:rot]:
                order.append((k, ti, arm))
    t0 = time.time()
    down_since = None
    stopped = "done"
    for k, ti, arm in order:
        task = tasks[ti]
        if (k, task.id, arm) in done:
            continue
        if args.hours is not None and time.time() - t0 >= args.hours * 3600:
            stopped = "hours"
            break
        a = arms[arm]
        c3 = features.context(base[ti], engine=ctx_engine)
        lv0 = a.first(c3)
        try:
            t1 = time.time()
            got = osq.run_episode(env, first=lv0, mover=osq.arm_mover(a), task=task.id,
                                  engine_seed=1000003 * (k + 1) + ti, seed=k)
            secs = time.time() - t1
        except KeyboardInterrupt:
            stopped = "interrupted"
            break
        except Exception as e:                                    # noqa: BLE001
            now = time.time()
            down_since = down_since or now
            if args.no_wait or now - down_since >= DOWN_LIMIT_S:
                stopped = f"engine failed ({type(e).__name__})"
                break
            print(f"  {type(e).__name__}: {str(e)[:120]}; waiting 60 s", flush=True)
            time.sleep(60)
            continue
        down_since = None
        v = got.get("verdict") or {}
        tokens = int(env.gauges.tokens) if env.gauges is not None else 0
        rec = {"k": k, "task_id": task.id, "arm": arm, "levels": list(lv0),
               "prompt_version": sp.PROMPT_VERSION, "reward": got["return"],
               "score": float(v.get("score", 0.0)), "verdict": v,
               "hard_failure": bool(v.get("hard_failure")), "reward_parts": got["parts"],
               "tokens": tokens, "seconds": round(secs, 3),
               "tokens_per_s": tokens / secs if secs > 0 else 0.0,
               "moves": got["moves"], "reversals": got["reversals"],
               "shielded": got["shielded"], "steps": got["steps"], "text": got["text"]}
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        done.add((k, task.id, arm))
    rows = [r for r in _done(path) if r["task_id"] in {t.id for t in tasks}]
    summary = summarise(rows, n_boot=args.boot, arms=SEG_ARMS, others=("held", "today"),
                        gate_against="held", verifier_only=True)
    summary.update({"family": args.family, "engine": args.engine, "model": args.model,
                    "policy": str(args.policy), "first_policy": str(fp.name) if fp else None,
                    "draws": args.draws, "prompts": len(tasks), "max_tokens": max_tokens,
                    "stopped": stopped, "seconds": round(time.time() - t0, 1),
                    "requests": int(getattr(engine, "requests", 0) or 0),
                    "prompt_version": sp.PROMPT_VERSION, "when": time.strftime("%Y-%m-%d %H:%M")})
    report = args.report or (ROOT / "docs" / "publishing" / "tier_runs" /
                             f"{time.strftime('%Y-%m-%d')}-sampling-seg-"
                             f"{args.label or args.model}.json")
    if not args.no_report:
        Path(report).parent.mkdir(parents=True, exist_ok=True)
        Path(report).write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
        print(f"Figures: {report}")
    return summary


def table(summary: Dict[str, Any]) -> str:
    """A short markdown table for ``sampling_runs.md``."""
    arms = tuple(summary["arms"])
    against = summary.get("gate_against", "today")
    keys = sorted({k for a in summary["arms"].values() for k in a
                   if k.startswith("part:") or k in ("reward", "set", "score", "tokens",
                                                     "tokens_per_s", "hard_failure", "moves",
                                                     "reversals", "shielded")})
    lines = ["| | " + " | ".join(arms) + f" | policy − {against} |",
             "|---|" + "---|" * (len(arms) + 1)]
    for k in keys:
        d = summary["vs"][against].get(k) or {}
        ci = (f"{d['value']:+.3f} [{d['low']:+.3f}, {d['high']:+.3f}]"
              if d and math.isfinite(d.get("low", float("nan"))) else "")
        lines.append(f"| {k} | " + " | ".join(f"{summary['arms'][a].get(k, float('nan')):.3f}"
                                              for a in arms) + f" | {ci} |")
    return "\n".join(lines)


def parser() -> argparse.ArgumentParser:
    from sampling_explore import BOX_URL, GEMMA
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--family", default="chat")
    ap.add_argument("--engine", default="box", choices=("box", "mlx", "fake"))
    ap.add_argument("--model", default="")
    ap.add_argument("--model-id", default=GEMMA)
    ap.add_argument("--url", default=BOX_URL)
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--policy", type=Path, required=True)
    ap.add_argument("--draws", type=int, default=8)
    ap.add_argument("--prompts", type=int, default=0, help="only the first N ab prompts")
    ap.add_argument("--hours", type=float, default=None)
    ap.add_argument("--no-wait", action="store_true")
    ap.add_argument("--run", default="")
    ap.add_argument("--runs", default="")
    ap.add_argument("--label", default="")
    ap.add_argument("--report", type=Path, default=None)
    ap.add_argument("--no-report", action="store_true")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--timeout", type=float, default=180.0)
    ap.add_argument("--segments", action="store_true", help="T.4: a per-segment policy")
    ap.add_argument("--first-policy", default="")
    ap.add_argument("--max-tokens", type=int, default=None)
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
        got = run_ab_segments(args, engine=engine, key=key)
    else:
        got = run_ab(args, engine=engine, key=key)
    print(table(got))
    g = got.get("gate_against", "today")
    print(f"passed against {g}: {got['passed']} (better: {got[f'better_vs_{g}']}; "
          f"worse: {got[f'worse_vs_{g}']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

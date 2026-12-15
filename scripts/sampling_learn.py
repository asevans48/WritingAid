"""Stage 2 of the sampling controller, offline: learn the per-reply policy
and judge it without running anything (piece T.3).

    venv/bin/python scripts/sampling_learn.py runs/sampling/chat-fast [more runs…] \\
        [--label fast] [--report PATH] [--no-trees] [--boot 2000]

The runs named must be of one engine and model (``meta.json``) and one
prompt version; their families are learned together (one model per
engine and model: the families share the settings' main effects and
differ through the crossed features).

1. ``b`` and the band for each family from the run's own episodes at
   today's settings (``today.jsonl``, ``baseline.compute``), so they are
   from the same prompts; ``b`` is taken off every reward (it moves no
   choice).
2. On the ``train`` prompts only: ``posterior.select`` chooses the
   prior's strength, then ``Model.fit``; ``policy.report``.
3. On the ``eval`` prompts (explored, never learned from): IPS, WIS and
   doubly robust estimates of the policy, *today* and A.40's "sampling"
   way (stood for by its nearest levels), each with a 95% bootstrap
   interval over prompts, and the policy's difference from *today*
   (also against today run at its own settings on the same prompts).
   **The first gate** (``offline.passes_offline``) per family.
4. The tree comparison (``offline.trees``), the share of the reward's
   spread that is shaping and costs, each verifier part per level, the
   action chosen per family.
5. The policy file, ``sampling_policy.npz``, beside the first run's log
   (or in ``--policy-dir``)
   (``switches.LEARNED_NAMES``), with the run's name in it; the figures
   (no text) to ``docs/publishing/tier_runs/<date>-sampling-learn-<label>.json``.

No model is run.

**Per segment (T.4, ``--segments``):** one run of
``sampling_explore.py --segments`` (``runs/sampling/seg-<family>-<model>``).
On the ``train`` prompts: ``seq.LinearFQI`` (γ 0.97) and its policy
(``seq.SegPolicy``, ``--kappa``); on the ``eval`` prompts: fitted-Q
evaluation and per-decision weighted importance sampling of the policy,
T.3's choice held for the reply (``held``) and *today*, each with a
bootstrap interval over prompts, with the moves, reversals and shield's
rate per episode beside them, the reward's parts, how often each move
was chosen, whether a move's value adds up over the settings
(``offline_seq.additivity``), and the network comparison
(``offline_seq.IQL``, three seeds; kept only if better beyond the
interval on all three **and** the data holds 30,000 steps). **The
offline gate** (``offline_seq.passes_offline``). The policy file
``seq_policy.npz`` beside the run's log; figures (no text) to
``tier_runs/<date>-sampling-learn-seg-<label>.json``.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

GRID = (0.3, 1.0, 3.0)


def _sidecar(path: Path) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and rec.get("episode"):
            out[str(rec["episode"])] = rec
    return out


def load_run(folder: Path) -> Dict[str, Any]:
    """A run's meta, its explore and today steps, and each episode's prompt
    and part (from the text kept beside the log)."""
    from src.ai.sampling import log
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    out: Dict[str, Any] = {"meta": meta, "folder": folder}
    for stem in ("explore", "today"):
        steps = log.read(path=folder / f"{stem}.jsonl").steps
        side = _sidecar(folder / f"{stem}-text.jsonl")
        out[stem] = steps
        out[f"{stem}_task"] = {ep: rec["task_id"] for ep, rec in side.items()}
        out[f"{stem}_part"] = {ep: rec["part"] for ep, rec in side.items()}
    return out


def _split(run: Dict[str, Any], stem: str, part: str, b: float):
    from src.ai.sampling import offline
    groups = {ep: t for ep, t in run[f"{stem}_task"].items()
              if run[f"{stem}_part"].get(ep) == part}
    return offline.data_from(run[stem], groups, b=b)


def _ci(x: Dict[str, float]) -> str:
    if not x or not math.isfinite(x.get("value", float("nan"))):
        return "n/a"
    return f"{x['value']:+.3f} [{x['low']:+.3f}, {x['high']:+.3f}]"


def learn(folders: Sequence[Path], *, label: str = "", trees: bool = True, n_boot: int = 2000,
          seed: int = 0, save: bool = True, report: Optional[Path] = None,
          quiet: bool = False, policy_dir: Optional[Path] = None) -> Dict[str, Any]:
    import numpy as np
    from src.ai.sampling import baseline, features, knobs, offline, policy, posterior
    from src.ai.sampling.posterior import LinearPosterior

    say = (lambda *a: None) if quiet else (lambda *a: print(*a, flush=True))
    runs = [load_run(Path(f)) for f in folders]
    engines = {(r["meta"]["engine"], r["meta"]["model"]) for r in runs}
    versions = {r["meta"]["prompt_version"] for r in runs}
    if len(engines) != 1 or len(versions) != 1:
        raise SystemExit(f"one engine and model and one prompt version, please: {engines} "
                         f"{versions}")
    engine, model_name = engines.pop()
    out: Dict[str, Any] = {"engine": engine, "model": model_name,
                           "prompt_version": versions.pop(),
                           "runs": [str(Path(r["folder"]).name) for r in runs],
                           "when": time.strftime("%Y-%m-%d %H:%M"), "families": {}}

    # 1. b and the band from the runs' own episodes at today's settings
    today_steps = [s for r in runs for s in r["today"]]
    base = baseline.compute(today_steps)
    out["baseline"] = base["groups"]
    b_of: Dict[str, float] = {}
    for row in base["groups"].values():
        if isinstance(row.get("b"), (int, float)):
            b_of[row["task"]] = float(row["b"])

    per: Dict[str, Dict[str, Any]] = {}
    for r in runs:
        fam = r["meta"]["family"]
        b = b_of.get(fam, 0.0)
        per[fam] = {"run": r, "b": b,
                    "train": _split(r, "explore", "train", b),
                    "eval": _split(r, "explore", "eval", b),
                    "today_train": _split(r, "today", "train", b),
                    "today_eval": _split(r, "today", "eval", b)}
    train = offline.Data.join(*(p["train"] for p in per.values()),
                              *(p["today_train"] for p in per.values()))
    if not len(train):
        raise SystemExit("no ended episode on a train prompt")

    # 2. the prior's strength, then the model, on the train prompts only
    Phi = np.vstack([features.phi(c, lv) for c, lv in zip(train.c, train.levels)])
    lam, scores = posterior.select(Phi, train.r, GRID, prior=features.prior(),
                                   features_version=features.FEATURES_VERSION)
    out["lambda"] = lam
    out["lambda_loglik"] = {str(k): round(v, 2) for k, v in scores.items()}
    model = policy.Model()
    model.verifier = LinearPosterior(features.prior() * lam, rho=1.0,
                                     features_version=features.FEATURES_VERSION)
    model.human = LinearPosterior(features.prior() * lam, rho=1.0,
                                  features_version=features.FEATURES_VERSION)
    model.fit(train.c, train.levels, train.r)
    out["sigma"] = math.sqrt(model.verifier.sigma2)
    out["n_train"] = len(train)
    pol = policy.LinearPolicy(model)
    say(f"{engine} {model_name}: {len(train)} train episodes, λ {lam} "
        f"(log-likelihood {out['lambda_loglik']}), σ {out['sigma']:.3f}")

    ctxs = {}
    for fam, p in per.items():
        d = p["eval"] if len(p["eval"]) else p["train"]
        if len(d):
            ctxs[fam] = np.median(d.c, axis=0)
    say(policy.report(model, ctxs))

    # 3. on the eval prompts, per family
    chosen = {}
    for fam, p in per.items():
        ev = p["eval"]
        res: Dict[str, Any] = {"b": p["b"], "n_explore": len(p["train"]) + len(ev),
                               "n_eval": len(ev), "n_today_eval": len(p["today_eval"])}
        if len(ev):
            q = offline.q_matrix(model, ev.c)
            base_t = knobs.TASK_TEMPERATURE.get(fam, 0.7)
            pols = {"policy": offline.policy_probs(pol, ev.c),
                    "today": offline.today_probs(len(ev)),
                    "sampling": offline.sampling_way_probs(len(ev), base_t)}
            onp = {"today": p["today_eval"]} if len(p["today_eval"]) else None
            res["evaluate"] = offline.evaluate(ev, pols, q, on_policy=onp, n_boot=n_boot,
                                               seed=seed)
            res["passes_offline"] = offline.passes_offline(res["evaluate"])
            acts = [features.index_of(pol.act(c).levels) for c in ev.c]
            names, counts = np.unique(acts, return_counts=True)
            res["actions"] = {features.describe(features.ALL[int(a)]): int(n)
                              for a, n in zip(names, counts)}
            chosen[fam] = acts
            ch = pol.act(ctxs[fam])
            res["choice"] = {"levels": list(ch.levels), "describe": features.describe(ch.levels),
                             "gain": ch.gain, "spread": ch.spread,
                             "allowed": int(model.allowed(ctxs[fam]).sum())}
        explored = offline.Data.join(p["train"], ev)
        res["coverage"] = offline.coverage(explored.levels)
        res["least_tried"] = min(min(v) for v in res["coverage"].values()) if len(explored) else 0
        res["levels"] = offline.level_table(explored)
        res["shaping"] = offline.shaping_share(p["run"]["explore"])
        res["score_mean"] = float(explored.score.mean()) if len(explored) else None
        res["score_share_full"] = float(np.mean(explored.score >= 0.999)) if len(explored) \
            else None
        res["reward_sd"] = float(np.std(explored.r)) if len(explored) else None
        # how much of the reward the settings explain at all (train prompts)
        tr = p["train"]
        if len(tr) > 20:
            pred_full = np.array([features.phi(c, lv) @ model.verifier.mean()
                                  for c, lv in zip(tr.c, tr.levels)])
            pred_ctx = np.array([c @ model.verifier.mean()[:features.CONTEXT_DIM]
                                 for c in tr.c])
            sst = float(np.sum((tr.r - tr.r.mean()) ** 2)) or 1.0
            res["r2_settings"] = float((np.sum((tr.r - pred_ctx) ** 2)
                                        - np.sum((tr.r - pred_full) ** 2)) / sst)
        out["families"][fam] = res
        e = res.get("evaluate") or {}
        d = (e.get("differences") or {}).get("policy") or {}
        say(f"\n{fam}: b {p['b']:.3f}; explored {res['n_explore']} (eval {len(ev)}), "
            f"least-tried level {res['least_tried']}; V=1 in "
            f"{100 * (res['score_share_full'] or 0):.0f}%; reward spread {res['reward_sd'] or 0:.3f}"
            f"; shaping share {res['shaping']['share']:.1%}")
        if e:
            for name, v in e["values"].items():
                say(f"  {name:9s} " + "  ".join(f"{k} {_ci(x)}" for k, x in v.items()))
            say("  policy − today: " + "  ".join(f"{k} {_ci(x)}" for k, x in d.items()))
            ds = (e.get("differences") or {}).get("sampling") or {}
            say("  sampling − today: " + "  ".join(f"{k} {_ci(x)}" for k, x in ds.items()))
            say(f"  chosen: {res['choice']['describe']} (gain {res['choice']['gain']:+.3f} ± "
                f"{res['choice']['spread']:.3f}, optimistic); actions on eval prompts "
                f"{res['actions']}; passes offline: {res['passes_offline']}")
    distinct = {tuple(sorted(set(v))) for v in chosen.values()}
    out["one_action_for_all"] = len(chosen) > 1 and len(distinct) == 1 and \
        len(next(iter(distinct))) == 1

    # 4. the tree comparison
    if trees:
        test = offline.Data.join(*(p["eval"] for p in per.values()))
        if len(test) >= 30 and len(train) >= 100:
            w = model.verifier.mean()
            lin = np.array([features.phi(c, lv) @ w for c, lv in zip(test.c, test.levels)])
            tr = offline.trees(train, test, lin, n_boot=n_boot, seed=seed)
            out["trees"] = tr
            top = sorted(tr["sizes"].items(), key=lambda x: -x[1])[:5]
            say(f"\ntrees: held-out squared error {tr['mse_trees']:.4f} against the linear "
                f"model's {tr['mse_linear']:.4f} (linear less trees {tr['gap']:+.4f} "
                f"[{tr['gap_low']:+.4f}, {tr['gap_high']:+.4f}]); better: {tr['better']}; "
                f"largest pairs {[(k, round(v, 4)) for k, v in top]}; "
                f"found (missing from features): {tr['found']}")

    # 5. the policy file, beside the first run's log
    run_name = "+".join(out["runs"])
    if save:
        target = Path(policy_dir or runs[0]["folder"]) / "sampling_policy.npz"
        pol.run = run_name
        out["policy_file"] = str(target.relative_to(ROOT)) if str(target).startswith(
            str(ROOT)) else str(target)
        out["policy_saved"] = policy.save(pol, target, run=run_name)
    rep = report
    if rep is None and save:
        rep = ROOT / "docs" / "publishing" / "tier_runs" / (
            f"{time.strftime('%Y-%m-%d')}-sampling-learn-{label or model_name}.json")
    if rep is not None:
        rep.parent.mkdir(parents=True, exist_ok=True)
        rep.write_text(json.dumps(out, indent=1, default=_plain) + "\n", encoding="utf-8")
        say(f"\nFigures: {rep}")
    out["model"] = model
    out["policy"] = pol
    return out


def _plain(x: Any) -> Any:
    try:
        import numpy as np
        if isinstance(x, np.generic):
            return x.item()
        if isinstance(x, np.ndarray):
            return x.tolist()
    except Exception:                                             # noqa: BLE001
        pass
    if isinstance(x, Path):
        return str(x)
    return str(x)


IQL_STEPS = 30000           # the network's data threshold (sampling_controller.md)


def learn_segments(folder: Path, *, label: str = "", n_boot: int = 200, save: bool = True,
                   report: Optional[Path] = None, kappa: float = 1.0, iql_seeds: int = 3,
                   iql_steps: int = 20000, quiet: bool = False) -> Dict[str, Any]:
    """The per-segment learner and its offline judgement (T.4, steps 2 to 6)."""
    import numpy as np
    import sampling_prompts as sp
    from src.ai.sampling import features, log, offline_seq as osq, seq
    from src.ai.sampling.policy import LinearPolicy, Policy
    import sampling_explore as ex

    say = (lambda *a: None) if quiet else (lambda *a: print(*a, flush=True))
    if (folder / "meta.json").exists():
        meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    else:                                       # a part still running: from the run's name
        _seg, fam, mod = (folder.name.split("-", 2) + ["", ""])[:3]
        eng = "fake" if mod == "fake" else ("mlx" if mod.startswith("gemma") else "box")
        meta = {"family": fam, "engine": eng, "model": mod,
                "first_policy": {("chat", "box"): "chat-fast.npz",
                                 ("chat", "mlx"): "chat-gemma-4.npz"}.get((fam, eng)),
                "band": list(ex.band_for(fam, eng, mod) or []) or None}
    family, engine, model = meta["family"], meta["engine"], meta.get("model", "")
    side = _sidecar(folder / "explore-text.jsonl")
    groups = {eid: r["task_id"] for eid, r in side.items()}
    ctx_engine = "box" if engine == "box" else "mlx"
    fake = engine == "fake"
    base = {t.id: t for t in sp.tasks(family, ("train", "eval"), fake=fake)}
    contexts = {tid: features.context(t, engine=ctx_engine) for tid, t in base.items()}
    steps = log.read(path=folder / "explore.jsonl").steps
    eps = osq.episodes_from(steps, groups, contexts)
    parts = {tid: sp.part_of(family, tid) for tid in base}
    split = osq.split_by_prompt(eps, parts)
    train, test = split.get("train", []), split.get("eval", [])
    first = None
    fp = meta.get("first_policy")
    if fp:
        got = Policy.load(ex.POLICIES / fp)
        first = got if isinstance(got, LinearPolicy) else None
    behaviour = osq.SegmentBehaviour(first, hold=float(meta.get("hold", osq.HOLD_P)))
    from src.ai.sampling.reward import RewardConfig
    cfg = RewardConfig(band=tuple(meta["band"]) if meta.get("band") else None)
    tr, te = osq.transitions(train), osq.transitions(test)
    say(f"{folder.name}: {len(eps)} finished episodes ({len(train)} train, {len(test)} eval), "
        f"{len(tr)} + {len(te)} moves")
    t0 = time.time()
    fqi = seq.LinearFQI().fit(tr)
    pol = seq.SegPolicy.from_fqi(fqi, kappa=kappa, run=folder.name)
    say(f"  fitted-Q: {fqi.iterations_run} iterations, σ² {fqi.sigma2:.4f}, "
        f"{time.time() - t0:.0f} s")
    arms = osq.arms(first, pol)
    result = osq.evaluate(test, arms, behaviour, n_boot=n_boot, cfg=cfg)
    gate = osq.passes_offline(result)
    pd = osq.PDWIS(test, behaviour, cfg)
    ess = {a: pd.ess(arms[a]) for a in arms}
    # the reward's parts and the checks, point estimates (FQE)
    part_keys = sorted({k for e in test for t in range(len(e.steps))
                        for k in osq.step_counts(e, t, cfg) if k.startswith(("part:", "check:"))
                        or k == "score"})
    parts_fqe = {k: {a: osq.FQE(test, key=k, cfg=cfg).value(arms[a]) for a in arms}
                 for k in part_keys}
    # how often the policy moves, by setting and way, over the eval states
    counts: Dict[str, int] = {}
    held_states = 0
    for o in te.obs:
        st = pol.act(o)
        if st.why != "move":
            held_states += 1
            continue
        for i, m in enumerate(st.move):
            if m:
                k = f"{seq.knobs.NAMES[i]}:{'up' if m > 0 else 'down'}"
                counts[k] = counts.get(k, 0) + 1
    kappas = {}
    for kk in (0.0, 0.5, 1.0, 2.0, 4.0):
        pk = seq.SegPolicy.from_fqi(fqi, kappa=kk)
        kappas[str(kk)] = int(sum(1 for o in te.obs if pk.act(o).why == "move"))
    loose = osq.arms(first, seq.SegPolicy.from_fqi(fqi, kappa=0.0))   # the least cautious
    loose_ev = osq.evaluate(test, loose, behaviour, n_boot=max(30, n_boot // 2), cfg=cfg,
                            keys=("reward", "shielded", "moves", "reversals"),
                            against=("held",))["fqe"]
    add = osq.additivity(tr, te) if len(tr) and len(te) else {}
    say(f"  offline: policy − held {result['fqe']['reward'].get('policy-held')}; "
        f"gate {gate['passed']}; adds up: {add.get('adds_up')}")
    # the network comparison
    iql: Dict[str, Any] = {"run": False}
    if iql_seeds > 0:
        try:
            import torch  # noqa: F401
            iql = {"run": True, "seeds": {}, "steps_in_data": len(tr), "threshold": IQL_STEPS}
            for sd in range(int(iql_seeds)):
                net = osq.IQL(seed=sd, steps=iql_steps).fit(tr)
                arm = osq.Arm("iql", arms["policy"]._first, net)
                both = {"policy": arm, "held": arms["policy"]}       # IQL less the linear one
                got = osq.evaluate(test, both, behaviour, n_boot=max(50, n_boot // 2), cfg=cfg,
                                   keys=("reward",), against=("held",))
                d = got["fqe"]["reward"]["policy-held"]
                iql["seeds"][str(sd)] = {"iql_minus_linear": d, "losses": net.history[-1]}
                say(f"  IQL seed {sd}: IQL − linear {d['value']:+.4f} "
                    f"[{d['low']:+.4f}, {d['high']:+.4f}]")
            better = all(v["iql_minus_linear"]["low"] > 0 for v in iql["seeds"].values())
            iql["better_on_all_seeds"] = better
            iql["kept"] = bool(better and len(tr) >= IQL_STEPS)
        except ImportError:
            iql = {"run": False, "why": "PyTorch is not installed"}
    out = {"run": folder.name, "family": family, "engine": engine, "model": model,
           "episodes": len(eps), "train_episodes": len(train), "eval_episodes": len(test),
           "train_moves": len(tr), "eval_moves": len(te), "kappa": kappa,
           "fqi": {"iterations": fqi.iterations_run, "sigma2": fqi.sigma2, "gamma": fqi.gamma,
                   "n_min": fqi.n_min},
           "offline": result, "gate": gate, "pdwis_ess": ess, "parts": parts_fqe,
           "policy_moves": {"held_states": held_states, "states": int(len(te)),
                            "by_setting": counts, "moving_states_by_kappa": kappas},
           "additivity": add, "kappa0": loose_ev, "iql": iql, "seq_version": seq.SEQ_VERSION,
           "kept": "network" if iql.get("kept") else "linear",
           "when": time.strftime("%Y-%m-%d %H:%M")}
    if save:
        seq.save(pol, folder / "seq_policy.npz", run=folder.name)
    rep = report or (ROOT / "docs" / "publishing" / "tier_runs" /
                     f"{time.strftime('%Y-%m-%d')}-sampling-learn-seg-{label or folder.name}.json")
    if report is not False:
        Path(rep).parent.mkdir(parents=True, exist_ok=True)
        Path(rep).write_text(json.dumps(out, indent=1, default=_plain) + "\n", encoding="utf-8")
        say(f"Figures: {rep}")
    return out


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("runs", nargs="+", type=Path)
    ap.add_argument("--label", default="")
    ap.add_argument("--report", type=Path, default=None)
    ap.add_argument("--no-trees", action="store_true")
    ap.add_argument("--no-save", action="store_true")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--policy-dir", type=Path, default=None,
                    help="where the policy file goes (default: beside the first run's log)")
    ap.add_argument("--segments", action="store_true", help="T.4: the per-segment policy")
    ap.add_argument("--kappa", type=float, default=1.0)
    ap.add_argument("--iql-seeds", type=int, default=3)
    ap.add_argument("--iql-steps", type=int, default=20000)
    args = ap.parse_args(argv)
    if args.segments:
        for folder in args.runs:
            learn_segments(folder, label=args.label, n_boot=min(args.boot, 200),
                           save=not args.no_save, report=args.report, kappa=args.kappa,
                           iql_seeds=args.iql_seeds, iql_steps=args.iql_steps)
        return 0
    learn(args.runs, label=args.label, trees=not args.no_trees, n_boot=args.boot,
          save=not args.no_save, report=args.report, policy_dir=args.policy_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

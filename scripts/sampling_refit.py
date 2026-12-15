"""The policy the app starts from, and a refit when the app has learned
far enough (piece T.5, step 10). Run by hand; the only place a policy is
made from scratch.

    venv/bin/python scripts/sampling_refit.py ship chat-fast [chat-gemma-4 …]
    venv/bin/python scripts/sampling_refit.py refit chat-fast [--log PATH] [--dry-run]

* ``ship RUN``: copies T.3's gated policy (``runs/sampling/<RUN>/
  sampling_policy.npz``) to ``src/ai/sampling/policies/<RUN>.npz``,
  compressed, with what the app needs beside it: the range of the
  requests it was trained on (``range_mean``, ``range_spread``: each
  context number's mean and spread over the run's episodes) and today's
  verifier score on the run's prompts (``baseline_v``). Figures only: no
  prompt, no reply. An older file of the same name is kept, dated.
* ``refit RUN``: for an entry whose live model reached its bound or was
  sent back to shadow. T.3's learning again (``sampling_learn.learn``) on
  the invented episodes, **plus the app's own log** for that task and
  model (its episodes' rewards and the writer's answers, read only), then
  the same gates: T.3's offline gate on the invented eval prompts, and
  the bound (the new policy's choices differ from the one in use on no
  more than a fifth of the app's recent requests). Passed: the new file
  is written in place of the old, and the old one is kept beside it,
  dated. Not passed: nothing is written, and it says why.

The app's log is only read (``~/.creativeos/sampling_log.jsonl`` by
default). No model is run.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

RUNS = ROOT / "runs" / "sampling"


def _contexts(folder: Path) -> List[Any]:
    from src.ai.sampling import features, log
    out = []
    for stem in ("explore", "today"):
        for row in log.read(path=folder / f"{stem}.jsonl").steps:
            if int(row.get("step") or 0) != 0:
                continue
            engine = row.get("engine") if row.get("engine") in ("box", "mlx") else None
            try:
                out.append(features.context(row["obs"], engine=engine))
            except (KeyError, TypeError, ValueError):
                continue
    return out


def _today_score(folder: Path) -> Optional[float]:
    from src.ai.sampling import log
    xs = [float(r["verdict"]["score"]) for r in log.read(path=folder / "today.jsonl").steps
          if isinstance(r.get("verdict"), dict)
          and isinstance(r["verdict"].get("score"), (int, float))]
    return sum(xs) / len(xs) if xs else None


def _keep_old(target: Path) -> Optional[Path]:
    if not target.exists():
        return None
    dated = target.with_name(f"{target.stem}-{time.strftime('%Y-%m-%d-%H%M')}{target.suffix}")
    shutil.copy2(target, dated)
    return dated


def _write(target: Path, arrays: Dict[str, Any]) -> None:
    import numpy as np
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            np.savez_compressed(fh, **arrays)
        os.chmod(tmp, 0o644)                       # a file of the app's, read by anyone
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def ship_arrays(policy_file: Path, contexts: Sequence[Any], today_v: Optional[float],
                run: str) -> Dict[str, Any]:
    import numpy as np
    with np.load(policy_file, allow_pickle=False) as z:
        arrays = {k: z[k] for k in z.files}
    C = np.vstack(contexts) if len(contexts) else np.zeros((0, 14))
    arrays["range_mean"] = C.mean(axis=0) if len(C) else np.zeros(C.shape[1])
    arrays["range_spread"] = C.std(axis=0) if len(C) else np.zeros(C.shape[1])
    arrays["range_n"] = np.array([len(C)])
    arrays["baseline_v"] = np.array([float(today_v) if today_v is not None else float("nan")])
    arrays["run"] = np.array([run])
    return arrays


def ship(run: str, *, runs: Path = RUNS, to: Optional[Path] = None, quiet: bool = False
         ) -> Path:
    from src.ai.sampling import controller, policy
    folder = runs / run
    src = folder / "sampling_policy.npz"
    if not isinstance(policy.Policy.load(src), policy.LinearPolicy):
        raise SystemExit(f"{src} is not a policy the app can read")
    target = (to or controller.POLICY_DIR) / f"{run}.npz"
    arrays = ship_arrays(src, _contexts(folder), _today_score(folder), run)
    old = _keep_old(target)
    _write(target, arrays)
    if not quiet:
        print(f"{run}: {target} ({target.stat().st_size:,} bytes; trained on "
              f"{int(arrays['range_n'][0])} requests; today's verifier "
              f"{float(arrays['baseline_v'][0]):.3f})" + (f"; the old one kept as {old.name}"
                                                          if old else ""))
    return target


def app_rows(task: str, engine: str, model: str, path: Optional[Path] = None
             ) -> List[Dict[str, Any]]:
    """The app's own episodes for this entry, each with its reward worked
    out as the app's learner works it out (``controller.ended``)."""
    from src.ai.sampling import log
    from src.ai.sampling.reward import RewardConfig
    out = []
    for row in log.read(task=task, engine=engine, model=model, path=path).steps:
        if not isinstance(row.get("controller"), dict) or not isinstance(row.get("verdict"),
                                                                        dict):
            continue
        out.append(row)
    cfg = RewardConfig()
    for row in out:
        g = row.get("gauges") or {}

        class _V:
            score = float(row["verdict"].get("score") or 0.0)
            hard_failure = bool(row["verdict"].get("hard_failure"))
        r, _parts = cfg.end(_V(), length_ratio=float(g.get("length_ratio") or 0.0),
                            finished=bool(g.get("finished", 1.0)), b=0.0)
        row["_r"] = r
    return out


def refit(run: str, *, runs: Path = RUNS, log_path: Optional[Path] = None,
          dry_run: bool = False, quiet: bool = False, n_boot: int = 500) -> Dict[str, Any]:
    import numpy as np
    import sampling_learn
    from src.ai.sampling import controller, features, gate, knobs, policy
    say = (lambda *a: None) if quiet else (lambda *a: print(*a, flush=True))
    folder = runs / run
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    task, engine = meta["family"], meta["engine"]
    models = [m for (t, e, m), en in gate.ON.items() if en.run == run and t == task]
    learned = sampling_learn.learn([folder], label=f"refit-{run}", trees=False, n_boot=n_boot,
                                   save=False, quiet=True, report=None)
    model = learned["model"]
    fam = learned["families"].get(task) or {}
    b = float(fam.get("b") or 0.0)
    rows = [r for m in models for r in app_rows(task, engine, m, log_path)]
    taken = answers = 0
    contexts = list(_contexts(folder))
    for row in rows:
        try:
            c = features.context(row["obs"], engine=engine)
            lv = knobs.check_levels(row.get("applied") or knobs.TODAY_LEVELS)
        except (KeyError, TypeError, ValueError):
            continue
        if tuple(lv) != tuple(knobs.TODAY_LEVELS):
            contexts.append(c)        # only requests written with other settings widen the range:
        human = None                  # at today's they teach nothing about the settings there
        if isinstance(row.get("human"), dict):
            from src.ai.sampling.reward import RewardConfig
            human = float(RewardConfig().human(row["human"]))
            answers += 1
        taken += bool(model.observe(c, lv, verifier=float(row["_r"]) - b, human=human,
                                    label=(row.get("human") or {}).get("label")))
    new = policy.LinearPolicy(model)
    new.run = run
    old = controller.policy_for(run) if controller.gated_path(run).exists() else policy.Fixed()
    passed_offline = bool(fam.get("passes_offline"))
    recent = [features.context(r["obs"], engine=engine) for r in rows[-controller.STATES:]]
    differ = sum(tuple(new.act(c).levels) != tuple(old.act(c).levels) for c in recent)
    within = not recent or differ <= controller.BOUND * len(recent)
    out = {"run": run, "task": task, "engine": engine, "models": models,
           "app_episodes": taken, "app_answers": answers, "passes_offline": passed_offline,
           "differs_on": differ, "of": len(recent), "within_bound": within,
           "passed": passed_offline and within}
    say(f"{run}: {taken} of the app's episodes taken in ({answers} answered); offline gate "
        f"{'passed' if passed_offline else 'not passed'}; differs from the policy in use on "
        f"{differ} of {len(recent)} recent requests ({'within' if within else 'past'} the "
        "bound)")
    if not out["passed"]:
        say("Not passed: nothing written.")
        return out
    if dry_run:
        say("Passed (dry run): nothing written.")
        return out
    target = controller.gated_path(run)
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "p.npz"
        policy.save(new, raw, run=run)
        today = _today_score(folder)
        arrays = ship_arrays(raw, contexts, today, run)
    kept = _keep_old(target)
    _write(target, arrays)
    out["written"] = str(target)
    out["kept"] = str(kept) if kept else None
    say(f"Passed: {target} written; the old one kept as {kept.name if kept else '(none)'}. "
        "Turn the entry on again from the model's row when you are ready.")
    return out


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("ship")
    s.add_argument("runs", nargs="+")
    r = sub.add_parser("refit")
    r.add_argument("run")
    r.add_argument("--log", type=Path, default=None)
    r.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "ship":
        for run in a.runs:
            ship(run)
        return 0
    res = refit(a.run, log_path=a.log, dry_run=a.dry_run)
    return 0 if res.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Voice as a goal, explored offline and judged (piece T.6).

On X.13b's **invented** cast and writers only (``tests/voices/cast.py``),
one request at a time, never with the tests:

    # the box: the key on stdin, never on the command line
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        venv/bin/python scripts/sampling_voice.py explore --family spoken \\
        --box critic --key-stdin --episodes 1500
    … explore --family spoken --policy today --episodes 150     # today's settings
    venv/bin/python scripts/sampling_voice.py learn --family spoken --model critic
    { … } | venv/bin/python scripts/sampling_voice.py ab --family spoken --box critic \\
        --key-stdin --draws 6
    venv/bin/python scripts/sampling_voice.py explore --family spoken --fake --episodes 40

**The families** (``knobs.VOICE_TASKS``):

* ``spoken``: the interview, through the app's own path
  (``character_interview.ask``: the voice block, the fact check), twenty
  invented questions to each of six invented characters, at the end of
  chapter 3 and at the end of the book (240 requests). Split by question:
  twelve explored and learned from (``train``), four explored and never
  learned from (``eval``, the offline estimates), four never explored
  (``ab``, the live A/B).
* ``voiced``: a beat drafted in each invented writer's voice (the voice
  brief, ``draft_voice.voice_brief``, as ``measure_x13b`` sends it, 450
  words), fifteen invented beats for each of three writers, split by beat.

**The behaviour:** each setting's level uniformly at random (1/320,
logged); ``--policy today`` runs today's settings (probability 1), for
``b`` and a check of the estimators. The settings are put on the client
for each request (``LLMClient.sampling``) and the temperature on the
request; with today's levels nothing extra is sent. A fixed list of seeds,
resumable from the run's own file (``runs/sampling/voice-<family>-<model>/``,
git-ignored, with the invented text beside the numbers). If the box stops
answering it waits and tries again (30 s, then longer) and gives up after
30 minutes down.

**The reward** is the app's (``controller.ended``): ``R_end`` from the
verdict (``verify.verify`` for the family: the family's own checks, the
fact check, the voice part from ``voice_goal``), with the length band at
nought weight for these two families (the interview asks for no length;
the voice goal is not the plan's).

``learn`` fits ``policy.Model`` on ``voice_features`` (λ chosen from 0.3,
1, 3), judges it on the eval prompts (DR-PI with a bootstrap interval by
prompt, as T.3), reports the settings chosen for the clipped, the florid
and an in-between voice, and writes the figures to
``docs/publishing/tier_runs/`` and the policy beside the run.
``ab`` runs the policy, today and A.40's "sampling" way interleaved on
the ``ab`` prompts, ``--draws`` each, and applies T.3's live gate.

Imports nothing the app does not (no Gymnasium); ``offline.py`` (scripts
only) for the estimators.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
RUNS = ROOT / "runs" / "sampling"
TIER_RUNS = ROOT / "docs" / "publishing" / "tier_runs"
SEED = 20261213
DOWN_LIMIT_S = 30 * 60
WAITS = (30, 60, 120, 240, 300)
PARTS = ("train", "eval", "ab")
PROMPT_VERSION = "t6-1"
GEMMA = "mlx-community/gemma-4-26b-a4b-it-4bit"

WRITER_BEATS = (
    "Someone comes home late and finds the door unlocked.",
    "Two people who have quarrelled meet by chance at a market.",
    "A letter arrives addressed to someone who died years ago.",
    "A child asks a question at dinner that nobody wants to answer.",
    "Someone waits on a platform for a train that is very late.",
    "An old friend turns up at the door asking for money.",
    "A storm cuts the power during a family argument.",
    "Someone finds a photograph of themselves they do not remember being taken.",
    "Two neighbours argue over a fallen tree.",
    "A woman sells the house she grew up in and walks through it one last time.",
    "A man tries to apologise and keeps getting interrupted.",
    "Someone gets lost on the way to a job interview.",
    "A dog follows someone home and will not leave.",
    "Two strangers share a table in a crowded café.",
    "A teacher finds a note left on her desk.",
)
DRAFT_SYSTEM = ("You draft fiction for a writer, in the writer's voice. Write prose only: no "
                "title, no heading, no notes, no summary before or after.")
VOICED_TOKENS = 1400
VOICED_WORDS = 450


def part_of_source(i: int) -> str:
    """The same split as ``sampling_prompts``: three of five to train, one
    each to eval and ab."""
    return PARTS[min(2, max(0, (i % 5) - 2))]


# ── the requests ──────────────────────────────────────────────────────

def cases(family: str) -> List[Dict[str, Any]]:
    from tests.voices import cast as C
    out: List[Dict[str, Any]] = []
    if family == "spoken":
        import measure_x13b as mx
        names = [p.name for p in C.CAST]
        for k, q in enumerate(mx.QUESTIONS):
            for i, p in enumerate(C.CAST):
                other, other2 = names[(i + 1) % 6], names[(i + 3) % 6]
                for point in ("c3", "end"):
                    out.append({"id": f"sp-{k:02d}-{p.said[:4]}-{point}", "source": f"q{k:02d}",
                                "part": part_of_source(k), "name": p.name, "point": point,
                                "question": q.format(other=other, other2=other2)})
        return out
    if family == "voiced":
        for k, beat in enumerate(WRITER_BEATS):
            for w in range(len(C.WRITERS)):
                out.append({"id": f"vo-{k:02d}-w{w}", "source": f"b{k:02d}",
                            "part": part_of_source(k), "writer": w, "beat": beat})
        return out
    raise SystemExit(f"unknown family {family}")


class Requests:
    """What each request needs, built once: the invented project, the
    voices asked for."""

    def __init__(self, family: str):
        from tests.voices import cast as C
        self.family = family
        self.project = C.project(tempfile.mkdtemp(prefix="t6-cast-")) if family == "spoken" \
            else None
        self._targets: Dict[Tuple[str, str], Any] = {}
        self._writers: Dict[int, Any] = {}

    def character(self, name: str) -> Any:
        return next(c for c in self.project.characters if c.name == name)

    def target(self, case: Dict[str, Any]) -> Any:
        from src.ai.sampling import voice_goal
        if self.family == "spoken":
            key = (case["name"], case["point"])
            if key not in self._targets:
                self._targets[key] = voice_goal.spoken_target(
                    self.project, self.character(case["name"]), None, case["point"])
            return self._targets[key]
        w = int(case["writer"])
        if w not in self._writers:
            from tests.voices import cast as C
            self._writers[w] = voice_goal.voiced_target(C.WRITERS[w].text)
        return self._writers[w]

    def writer_prompt(self, case: Dict[str, Any]) -> str:
        import measure_x13b as mx
        from src.ai import draft_voice as dv
        p = mx.writer_project(int(case["writer"]))
        brief = dv.voice_brief(p, None, "mid", 6000, beat_text=case["beat"])
        return (f"{brief}\n\nTHE BEAT: {case['beat']}\n\nWrite this beat in about "
                f"{VOICED_WORDS} words.")


def context_for(req: Requests, case: Dict[str, Any], target: Any, engine: str) -> Any:
    from src.ai.sampling import voice_features as vfe
    measures = target.measures if target is not None else None
    if req.family == "spoken":
        from src.ai import character_prompts as cp
        return vfe.context("spoken", measures=measures, engine=engine,
                           max_tokens=cp.PROMPTS["interview"].max_tokens,
                           prompt=case["question"], kind="spoken")
    return vfe.context("voiced", measures=measures, engine=engine, max_tokens=VOICED_TOKENS,
                       prompt=req.writer_prompt(case), kind="written")


# ── one reply at given settings ───────────────────────────────────────

def _put_settings(llm: Any, settings: Any) -> None:
    from src.ai import model_room
    inner = model_room.inner(llm)
    extra = settings.sampling() if settings is not None else {}
    inner.sampling = dict(extra) if extra else None


def one(llm: Any, req: Requests, case: Dict[str, Any], settings: Any) -> Dict[str, Any]:
    """One reply at ``settings`` (a ``knobs.Settings``), scored as the app
    scores it."""
    from src.ai import model_room
    from src.ai.sampling import verify, voice_goal
    from src.ai.sampling.reward import RewardConfig
    target = req.target(case)
    _put_settings(llm, settings)
    t0 = time.time()
    if req.family == "spoken":
        import dataclasses
        from src.ai import character_interview as ci
        from src.ai import character_prompts as cp
        old = cp.PROMPTS["interview"]
        cp.PROMPTS["interview"] = dataclasses.replace(old, temperature=settings.temperature)
        try:
            turn = ci.ask(llm, req.project, req.character(case["name"]), None, case["point"],
                          [], case["question"])
        finally:
            cp.PROMPTS["interview"] = old
        text = turn["answer"]
        against = len(turn.get("against") or [])
        max_tokens = old.max_tokens
        extra = {"against": against}
    else:
        prompt = req.writer_prompt(case)
        text = llm.generate_text(prompt, DRAFT_SYSTEM, max_tokens=VOICED_TOKENS,
                                 temperature=settings.temperature) or ""
        if text.startswith("Error generating text:"):
            raise RuntimeError(text[:200])
        max_tokens = VOICED_TOKENS
        extra = {}
    secs = time.time() - t0
    _put_settings(llm, None)
    finish = model_room.finish_of(llm)
    cut = model_room.cut(text, finish, max_tokens)
    v = verify.verify(req.family, text, finish="length" if cut else "stop", private=(),
                      avoid=(), voice=target, **extra)
    term = voice_goal.term(target, text)
    r, parts = RewardConfig(length_band_weight=0.0).end(v, length_ratio=0.0, finished=not cut,
                                                        b=0.0)
    return {"text": text, "verdict": v.as_dict(), "reward": r, "reward_parts": parts,
            "voice": voice_goal.log_fields(target, term), "seconds": round(secs, 2),
            "finish": finish, "cut": bool(cut), **extra}


# ── models ────────────────────────────────────────────────────────────

class Fake:
    """The plumbing only: a few of the character's lines, more of them
    the higher the temperature; never trained on for use."""
    model = "fake"

    def __init__(self):
        self.sampling = None
        self.last_finish = "stop"

    def generate_text(self, prompt="", system_prompt="", max_tokens=200, temperature=0.7,
                      *a, **k):
        from tests.voices import cast as C
        rng = random.Random(hash((prompt, temperature, str(self.sampling))) & 0xFFFF)
        for p in C.CAST:
            if p.name in (system_prompt or "")[:300]:
                n = 3 + int(6 * float(temperature))
                return " ".join(rng.choice(p.all_lines()) for _ in range(n))
        w = C.WRITERS[0].text.split(". ")
        return ". ".join(rng.choice(w) for _ in range(40))


def build_llm(args: argparse.Namespace, key: str) -> Any:
    if args.fake:
        return Fake()
    if args.engine == "mlx":
        from src.ai import device_lock, mlx_utils
        device_lock.configure(no_wait=False)
        device_lock.set_role("script", "sampling_voice")
        mlx_utils.guard_torchvision_if_mismatched()
        import measure_server_prompts as msp
        return msp.local_model(f"mlx:{args.model_id}")
    import measure_server_prompts as msp
    return msp.box_model(args.box, key, "auto", "standard")


def _scratch_home() -> None:
    real = Path.home()
    os.environ.setdefault("HF_HOME", str(real / ".cache" / "huggingface"))
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    if not os.environ.get("T6_KEEP_HOME"):
        os.environ["HOME"] = tempfile.mkdtemp(prefix="sampling-voice-")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def model_name(args: argparse.Namespace) -> str:
    if args.fake:
        return "fake"
    return "gemma-4" if args.engine == "mlx" else args.box


def run_dir(args: argparse.Namespace) -> Path:
    base = Path(args.runs) if args.runs else RUNS
    return base / (args.run or f"voice-{args.family}-{model_name(args)}")


def read_rows(path: Path) -> List[Dict[str, Any]]:
    out = []
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _engine_of(args: argparse.Namespace) -> str:
    return "mlx" if (args.engine == "mlx" or args.fake) else "box"


# ── explore ───────────────────────────────────────────────────────────

def explore(args: argparse.Namespace, llm: Any) -> Dict[str, Any]:
    import numpy as np
    from src.ai.sampling import knobs, offline
    folder = run_dir(args)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / ("today.jsonl" if args.policy == "today" else "explore.jsonl")
    meta_path = folder / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    if meta.get("prompt_version") not in (None, PROMPT_VERSION):
        raise SystemExit(f"{folder} holds prompts {meta.get('prompt_version')}: never pooled")
    meta.update(family=args.family, model=model_name(args), engine=_engine_of(args),
                prompt_version=PROMPT_VERSION, seed=args.seed)
    meta.setdefault("parts", [])
    req = Requests(args.family)
    pool = [c for c in cases(args.family) if c["part"] in ("train", "eval")]
    done = read_rows(path)
    start = len(done)
    stop_at = int(args.episodes) if args.limit is None else min(int(args.episodes),
                                                                 start + int(args.limit))
    behaviour = offline.Uniform()
    base = knobs.TASK_TEMPERATURE[args.family]
    t0 = time.time()
    added, down_since, reason, i = 0, None, "done", start
    levels_seen = [r["levels"] for r in done]
    print(f"{folder.name}: {start} already, running to {stop_at} ({args.policy}, "
          f"{model_name(args)})", flush=True)
    while i < stop_at:
        if args.hours is not None and time.time() - t0 >= float(args.hours) * 3600:
            reason = "hours"
            break
        if (folder / "stop").exists():
            (folder / "stop").unlink()
            reason = "paused"
            break
        rng = np.random.default_rng([int(args.seed), int(i), 1 if args.policy == "today" else 0])
        case = pool[int(rng.integers(len(pool)))]
        if args.policy == "today":
            levels, p = knobs.TODAY_LEVELS, 1.0
        else:
            levels, p = behaviour.act(rng)
        settings = knobs.settings_of(levels, base)
        try:
            got = one(llm, req, case, settings)
        except KeyboardInterrupt:
            reason = "interrupted"
            break
        except Exception as e:                                    # noqa: BLE001
            now = time.time()
            down_since = down_since or now
            if now - down_since >= DOWN_LIMIT_S or args.fake:
                reason = f"failed ({type(e).__name__}: {str(e)[:100]})"
                break
            wait = WAITS[min(len(WAITS) - 1, sum(1 for w in WAITS if now - down_since > w))]
            print(f"  {i}: {type(e).__name__}: {str(e)[:120]}; waiting {wait} s", flush=True)
            time.sleep(wait)
            continue
        down_since = None
        target = req.target(case)
        c = context_for(req, case, target, _engine_of(args))
        row = {"i": i, "id": case["id"], "source": case["source"], "part": case["part"],
               "levels": list(levels), "p": float(p), "policy": args.policy,
               "c": [round(float(x), 6) for x in c], **got,
               "prompt_version": PROMPT_VERSION}
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        levels_seen.append(list(levels))
        added += 1
        i += 1
        if added % int(args.every) == 0:
            cov = offline.coverage(np.asarray(levels_seen))
            least = min(min(v) for v in cov.values())
            print(f"  {i}; least-tried level {least}; {(time.time() - t0) / added:.1f} s each; "
                  f"last reward {got['reward']:+.3f}", flush=True)
    took = time.time() - t0
    meta["parts"].append({"policy": args.policy, "from": start, "to": i, "added": added,
                          "seconds": round(took, 1), "stopped": reason,
                          "when": time.strftime("%Y-%m-%d %H:%M")})
    tmp = meta_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    tmp.replace(meta_path)
    print(f"{folder.name}: {added} added in {took / 60:.1f} min ({reason}); {i} in all",
          flush=True)
    return {"added": added, "total": i, "stopped": reason, "seconds": took}


# ── learn ─────────────────────────────────────────────────────────────

def _data(rows: List[Dict[str, Any]], b: float = 0.0) -> Any:
    import numpy as np
    from src.ai.sampling import features, offline
    if not rows:
        from src.ai.sampling import voice_features as vfe
        return offline.Data(np.zeros((0, vfe.CONTEXT_DIM)), np.zeros((0, 4), dtype=int),
                            np.zeros(0, dtype=int), np.zeros(0), np.zeros(0),
                            np.zeros(0, dtype=object), [], [], np.zeros(0), [])
    return offline.Data(np.asarray([r["c"] for r in rows], dtype=float),
                        np.asarray([r["levels"] for r in rows], dtype=int),
                        np.asarray([features.index_of(r["levels"]) for r in rows], dtype=int),
                        np.asarray([float(r["reward"]) - b for r in rows], dtype=float),
                        np.asarray([float(r["p"]) for r in rows], dtype=float),
                        np.asarray([r["source"] for r in rows], dtype=object),
                        [r.get("family", "") for r in rows],
                        [dict((r.get("verdict") or {}).get("parts") or {}) for r in rows],
                        np.asarray([float((r.get("verdict") or {}).get("score") or 0.0)
                                    for r in rows]),
                        [str(r["i"]) for r in rows])


def q_matrix(model: Any, C: Any) -> Any:
    import numpy as np
    w = model.verifier.mean()
    f = model.f
    k = f.CONTEXT_DIM
    out = np.empty((len(C), len(f.ALL)))
    for i, c in enumerate(np.atleast_2d(C)):
        out[i] = float(c @ w[:k]) + f.action_matrix(c) @ w[k:]
    return out


def voices_to_report(family: str) -> Dict[str, Any]:
    """The clipped, the florid and an in-between voice's measures."""
    from src.ai import voice_fit as vf
    from tests.voices import cast as C
    if family == "spoken":
        pick = {"clipped (Brann Kell)": "Brann Kell", "florid (Ottoline Vasey)": "Ottoline Vasey",
                "in between (Edmund Hesketh)": "Edmund Hesketh",
                "slangy (Pip Larkin)": "Pip Larkin", "evasive (Corvin Ashe)": "Corvin Ashe",
                "blunt (Marta Quill)": "Marta Quill"}
        return {k: vf.as_dict(vf.vector(C.by_name(n).all_lines())) for k, n in pick.items()}
    names = ("long sentences (writer 1)", "short and plain (writer 2)",
             "present tense, second person (writer 3)")
    return {names[i]: vf.as_dict(vf.vector(w.text)) for i, w in enumerate(C.WRITERS)}


def learn(args: argparse.Namespace) -> Dict[str, Any]:
    import numpy as np
    from src.ai.sampling import features, knobs, offline, policy, posterior
    from src.ai.sampling import voice_features as vfe
    from src.ai.sampling.posterior import LinearPosterior
    folder = run_dir(args)
    explored = read_rows(folder / "explore.jsonl")
    today_rows = read_rows(folder / "today.jsonl")
    if not explored:
        raise SystemExit(f"nothing explored in {folder}")
    b = statistics.mean(float(r["verdict"]["score"]) for r in today_rows) if today_rows else 0.0
    train = [r for r in explored if r["part"] == "train"]
    evalr = [r for r in explored if r["part"] == "eval"]
    dtr, dev = _data(train), _data(evalr)
    Phi = np.vstack([vfe.phi(c, lv) for c, lv in zip(dtr.c, dtr.levels)])
    lam, scores = posterior.select(Phi, dtr.r, prior=vfe.prior(),
                                   features_version=vfe.FEATURES_VERSION)
    model = policy.Model(feats=vfe)
    model.verifier = LinearPosterior(vfe.prior() * lam, rho=1.0,
                                     features_version=vfe.FEATURES_VERSION)
    model.human = LinearPosterior(vfe.prior() * lam, rho=1.0,
                                  features_version=vfe.FEATURES_VERSION)
    model.fit(dtr.c, dtr.levels, dtr.r)
    pol = policy.LinearPolicy(model)
    pol.run = folder.name
    probs = {"today": offline.today_probs(len(dev)), "policy": offline.policy_probs(pol, dev.c),
             "sampling": offline.sampling_way_probs(len(dev), knobs.TASK_TEMPERATURE[args.family])}
    on_today = _data([r for r in today_rows if r["part"] == "eval"])
    result = offline.evaluate(dev, probs, q_matrix(model, dev.c),
                              on_policy={"today": on_today} if len(on_today) else None,
                              n_boot=args.boot)
    passed = offline.passes_offline(result)
    chosen: Dict[str, Any] = {}
    for label, ms in voices_to_report(args.family).items():
        c = vfe.standard_context(args.family, ms, engine=_engine_of(args))
        ch = pol.act(c)
        chosen[label] = {"settings": features.describe(ch.levels), "levels": list(ch.levels),
                         "gain": round(ch.gain, 4), "spread": round(ch.spread, 4),
                         "temperature": knobs.settings_of(ch.levels,
                                                          knobs.TASK_TEMPERATURE[args.family]
                                                          ).temperature}
    acts = [features.describe(pol.act(c).levels) for c in dev.c]
    counts: Dict[str, int] = {}
    for a in acts:
        counts[a] = counts.get(a, 0) + 1
    cov = offline.coverage(np.asarray([r["levels"] for r in explored]))
    parts = sorted({k for r in explored for k in (r["verdict"].get("parts") or {})})
    means = {k: round(statistics.mean(float(r["verdict"]["parts"].get(k, 0.0))
                                      for r in explored if k in r["verdict"]["parts"]), 4)
             for k in parts}
    vshare = [r["voice"]["share"] for r in explored if (r.get("voice") or {}).get("share")
              is not None]
    pfile = folder / "sampling_policy.npz"
    policy.save(pol, pfile, run=folder.name)
    # the range of the requests it was trained on, and today's V (as T.5 ships)
    with np.load(pfile, allow_pickle=False) as z:
        arrays = {k: z[k] for k in z.files}
    C = np.vstack([dtr.c, dev.c])
    arrays["range_mean"] = C.mean(axis=0)
    arrays["range_spread"] = C.std(axis=0)
    arrays["range_n"] = np.array([len(C)])
    arrays["baseline_v"] = np.array([b])
    np.savez(pfile, **arrays)
    out = {"family": args.family, "model": model_name(args), "prompt_version": PROMPT_VERSION,
           "explored": len(explored), "today": len(today_rows), "train": len(train),
           "eval": len(evalr), "lambda": lam, "lambda_scores": scores, "b": round(b, 4),
           "coverage": cov, "offline": result, "passed_offline": passed, "chosen": chosen,
           "actions_on_eval": counts, "part_means": means,
           "voice_share_mean": round(statistics.mean(vshare), 4) if vshare else None,
           "report": policy_report(model, args.family), "when": time.strftime("%Y-%m-%d %H:%M")}
    if not args.fake:
        TIER_RUNS.mkdir(parents=True, exist_ok=True)
        dest = TIER_RUNS / f"{time.strftime('%Y-%m-%d')}-sampling-voice-learn-{args.family}-" \
                           f"{model_name(args)}.json"
        dest.write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")
        print(f"written {dest.relative_to(ROOT)}")
    d = (result.get("differences") or {}).get("policy", {}).get("dr_pi") or {}
    print(f"{args.family} on {model_name(args)}: λ {lam}; policy − today (DR-PI) "
          f"{d.get('value', float('nan')):+.3f} [{d.get('low', float('nan')):+.3f}, "
          f"{d.get('high', float('nan')):+.3f}]; passed offline: {passed}")
    for k, v in chosen.items():
        print(f"  {k:40s} {v['settings']:40s} {v['gain']:+.3f} ± {v['spread']:.3f}")
    print("  actions on eval:", counts)
    return out


def policy_report(model: Any, family: str) -> str:
    from src.ai.sampling import posterior
    return posterior.report(model.verifier, model.f.NAMES, 15)


# ── the live A/B ──────────────────────────────────────────────────────

AB_ARMS = ("policy", "today", "sampling")


def ab(args: argparse.Namespace, llm: Any) -> Dict[str, Any]:
    import numpy as np
    from src.ai.sampling import knobs, offline, policy
    folder = run_dir(args)
    pol = policy.Policy.load(folder / "sampling_policy.npz")
    if not isinstance(pol, policy.LinearPolicy):
        raise SystemExit("no policy to test")
    req = Requests(args.family)
    pool = [c for c in cases(args.family) if c["part"] == "ab"]
    if args.cases:
        step = max(1, len(pool) // args.cases)
        pool = pool[::step][:args.cases]
    path = folder / "ab.jsonl"
    done = {(r["id"], r["arm"], r["draw"]) for r in read_rows(path)}
    base = knobs.TASK_TEMPERATURE[args.family]
    t0 = time.time()
    n = 0
    plan = [(case, d, arm) for d in range(args.draws) for case in pool for arm in AB_ARMS]
    print(f"A/B {args.family} on {model_name(args)}: {len(pool)} prompts × {args.draws} × 3; "
          f"{len(done)} done", flush=True)
    down_since = None
    k = 0
    while k < len(plan):
        case, d, arm = plan[k]
        if (case["id"], arm, d) in done:
            k += 1
            continue
        target = req.target(case)
        c = context_for(req, case, target, _engine_of(args))
        if arm == "policy":
            levels = pol.act(c).levels
            settings = knobs.settings_of(levels, base)
        elif arm == "today":
            levels = knobs.TODAY_LEVELS
            settings = knobs.settings_of(levels, base)
        else:
            levels = None
            settings = offline.sampling_way_settings(d)
        try:
            got = one(llm, req, case, settings)
        except KeyboardInterrupt:
            break
        except Exception as e:                                    # noqa: BLE001
            now = time.time()
            down_since = down_since or now
            if now - down_since >= DOWN_LIMIT_S or args.fake:
                print(f"giving up: {e}")
                break
            wait = WAITS[min(len(WAITS) - 1, sum(1 for w in WAITS if now - down_since > w))]
            print(f"  {type(e).__name__}: {str(e)[:100]}; waiting {wait} s", flush=True)
            time.sleep(wait)
            continue
        down_since = None
        row = {"id": case["id"], "source": case["source"], "arm": arm, "draw": d,
               "levels": list(levels) if levels else None, "settings": settings.as_dict(),
               **got}
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        n += 1
        k += 1
        if n % 30 == 0:
            print(f"  {n} in {(time.time() - t0) / 60:.1f} min", flush=True)
    return ab_figures(args, folder)


def ab_figures(args: argparse.Namespace, folder: Path) -> Dict[str, Any]:
    from src.ai.sampling import offline
    rows = read_rows(folder / "ab.jsonl")
    by: Dict[str, Dict[str, Dict[str, List[float]]]] = {}
    parts = set()
    for r in rows:
        vals = dict((r.get("verdict") or {}).get("parts") or {})
        parts |= set(vals)
        vals["score"] = float(r["verdict"]["score"])
        vals["reward"] = float(r["reward"])
        vals["words"] = float((r.get("voice") or {}).get("words") or 0)
        vals["copied"] = float((r.get("voice") or {}).get("copied") or 0.0)
        vals["in_band"] = float((r.get("voice") or {}).get("in_band") or 0.0)
        vals["seconds"] = float(r.get("seconds") or 0.0)
        for k, v in vals.items():
            by.setdefault(r["arm"], {}).setdefault(k, {}).setdefault(r["id"], []).append(float(v))
    keys = sorted(parts) + ["score", "reward", "in_band", "copied", "words", "seconds"]
    means = {arm: {k: round(statistics.mean(x for xs in by.get(arm, {}).get(k, {}).values()
                                            for x in xs), 4)
                   for k in keys if by.get(arm, {}).get(k)} for arm in AB_ARMS}
    diffs = {}
    for other in ("today", "sampling"):
        diffs[other] = {k: offline.paired(by.get("policy", {}).get(k, {}),
                                          by.get(other, {}).get(k, {}), n_boot=2000)
                        for k in keys}
    gate_parts = {k: diffs["today"][k] for k in sorted(parts) + ["score", "reward"]}
    passed, better, worse = offline.passes_ab(gate_parts)
    secs = diffs["today"].get("seconds", {})
    slower = means.get("policy", {}).get("seconds", 0) > 1.25 * max(
        1e-9, means.get("today", {}).get("seconds", 0))
    out = {"family": args.family, "model": model_name(args), "rows": len(rows),
           "prompts": len({r["id"] for r in rows}), "means": means, "policy_less": diffs,
           "passed": bool(passed and not slower), "better": better, "worse": worse,
           "slower": bool(slower), "when": time.strftime("%Y-%m-%d %H:%M")}
    if not args.fake:
        dest = TIER_RUNS / f"{time.strftime('%Y-%m-%d')}-sampling-voice-ab-{args.family}-" \
                           f"{model_name(args)}.json"
        dest.write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")
        print(f"written {dest.relative_to(ROOT)}")
    r = diffs["today"]["reward"]
    print(f"A/B {args.family}: policy − today reward {r['value']:+.3f} [{r['low']:+.3f}, "
          f"{r['high']:+.3f}]; better {better}; worse {worse}; passed {out['passed']}")
    return out


# ── main ──────────────────────────────────────────────────────────────

def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=("explore", "learn", "ab", "figures"))
    ap.add_argument("--family", default="spoken", choices=("spoken", "voiced"))
    ap.add_argument("--box", default="critic")
    ap.add_argument("--engine", default="box", choices=("box", "mlx"))
    ap.add_argument("--model-id", default=GEMMA)
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--policy", default="explore", choices=("explore", "today"))
    ap.add_argument("--episodes", type=int, default=1500)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--hours", type=float, default=None)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--run", default="")
    ap.add_argument("--runs", default="")
    ap.add_argument("--every", type=int, default=50)
    ap.add_argument("--draws", type=int, default=6)
    ap.add_argument("--cases", type=int, default=0)
    ap.add_argument("--boot", type=int, default=2000)
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    args = parser().parse_args(argv)
    key = ""
    if args.what in ("explore", "ab") and not args.fake and args.engine == "box":
        if not args.key_stdin:
            raise SystemExit("the box's key goes on stdin: --key-stdin")
        key = sys.stdin.readline().strip()
    _scratch_home()
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(HERE))
    from src.utils import spelling_varieties as sv
    sv._state.update(british=True, period=False, loaded=True)
    if args.what == "learn":
        learn(args)
        return 0
    if args.what == "figures":
        ab_figures(args, run_dir(args))
        return 0
    llm = build_llm(args, key)
    if args.what == "explore":
        got = explore(args, llm)
        return 0 if got["stopped"] in ("done", "hours", "paused") else 4
    ab(args, llm)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

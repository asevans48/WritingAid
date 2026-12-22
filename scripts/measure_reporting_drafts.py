#!/usr/bin/env python3
"""Z.5: an article drafted from its reporting: how many made-up things a draft
holds with today's wording and with the new.

The twelve invented pieces of ``benchmark/nonfiction/reporting.json`` (Z.4;
none of the writer's text). For each, the piece's cards become the outline
cards of a part with the piece's form in a copy of the Journalism fixture
from before phase Z (its people, other parts and kind file cleared, so the
cards are the only facts it holds), with **two facts left out on purpose**:
the first two figures or dates after the first card, each put as "(not known
yet)". The part is then drafted as the app drafts it (``beat_draft.Run``'s
engine: its brief, its request and its system prompt; ``Engine._ask``), the
whole piece in one request with each card a marked beat (the engine's own
request for a group of beats), one version, no revisions, temperature 0.75.

Variants (``prompt_mends`` switches; the rest as the app has them):

* ``today``: ``form`` and ``reporting`` off: the article line of X.12;
* ``form``: ``reporting`` off: the form's own line (Z.3);
* ``new``: both on: the form's line and the one sentence (Z.5).

Counted for each draft:

* ``made_up``: what Z.4's check lists (``reporting_check.found``): figures,
  dates, names and quotations not in the cards;
* ``changed``: quotations listed as changed (the card's words differ);
* ``tk``: TKs written, at most two (two facts were left out);
* ``covered``: cards (beats) given text, of the cards;
* ``words`` and ``in_range``: the draft's words against the form's length.

Rounds: each variant ``--rounds`` times (one after the other, piece by
piece). Noise, as X.13 and S.14 judged it: the widest gap between the
rounds of ``today``. A variant is worse when its mean made-up per draft is
above the highest round of ``today`` by more than the noise, or another
count falls the same way.

Usage (one model at a time, nothing else running; the key on stdin only)::

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_reporting_drafts.py --box fast --key-stdin --label box-fast
    HOME=$(mktemp -d) venv/bin/python scripts/measure_reporting_drafts.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label gemma-4
    venv/bin/python scripts/measure_reporting_drafts.py --server http://127.0.0.1:PORT/v1 \\
        --only 1 --rounds 1 --out /tmp/x.json         # the tests' stand-in server
    venv/bin/python scripts/measure_reporting_drafts.py --fake --out /tmp/x.json

Refuses to start while a ``pytest`` process is running. Written to
``docs/publishing/tier_runs/<date>-reporting-<label>.json`` (or ``--out``).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))

BENCH = ROOT / "benchmark" / "nonfiction" / "reporting.json"
FIXTURE = ROOT / "tests" / "fixtures" / "before_phase_z" / "journalism"
RUNS = ROOT / "docs" / "publishing" / "tier_runs"
VARIANTS = {"today": {"form", "reporting"}, "form": {"reporting"}, "new": set()}
LEFT_OUT = "(not known yet)"
TEMPERATURE = 0.75
COLUMNS = ("piece", "form", "variant", "round", "made_up", "changed", "tk", "covered", "cards",
           "words", "low", "high", "in_range", "told", "seconds")
_MARKER = re.compile(r"^\s*\[\[\s*beat\s+\d+\s*\]\]\s*$", re.M | re.I)
_CARD = re.compile(r"^##\s*\[[ xX]?\]\s*Beat\s+\d+\s*:\s*(.+)$", re.M)


def pytest_running() -> bool:
    """A ``pytest`` process is running (this script's own command holds no
    such word, so it never finds itself)."""
    try:
        out = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True,
                             timeout=10).stdout
    except Exception:                                       # noqa: BLE001
        return False
    me = str(os.getpid())
    for line in out.splitlines():
        pid, _, cmd = line.strip().partition(" ")
        if pid != me and re.search(r"\bpytest\b", cmd) and "measure_reporting_drafts" not in cmd:
            return True
    return False


# ── The pieces ────────────────────────────────────────────────────────

def cards_of(text: str) -> List[Tuple[str, str]]:
    """(title, text) for each "## [ ] Beat N: Title" card."""
    out: List[Tuple[str, str]] = []
    marks = list(_CARD.finditer(text))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        out.append((m.group(1).strip(), text[m.end():end].strip()))
    return out


def leave_out(cards: str, n: int = 2) -> Tuple[str, List[str]]:
    """The cards with the first ``n`` figures or dates after the first card
    put as :data:`LEFT_OUT` (the card's heading is never touched); and the
    words taken out."""
    from src.utils import not_in_reporting as nir
    pairs = cards_of(cards)
    taken: List[str] = []
    out: List[Tuple[str, str]] = []
    for k, (title, body) in enumerate(pairs):
        if k > 0:
            for it in nir.items(body):
                if len(taken) >= n:
                    break
                if it.kind not in (nir.FIGURE, nir.DATE) or it.words in taken \
                        or it.words not in body:
                    continue
                body = body.replace(it.words, LEFT_OUT, 1)
                taken.append(it.words)
        out.append((title, body))
    return "\n".join(f"## [ ] Beat {k + 1}: {t}\n{b}" for k, (t, b) in enumerate(out)), taken


def build(piece: Dict[str, Any], i: int, work: Path):
    """A project holding the piece's cards as one part's outline, with its form."""
    from src.data import part_forms as pf
    from src.models import project_kind as pk
    from src.models.project import StoryEvent, WriterProject
    d = work / f"piece{i}"
    shutil.copytree(FIXTURE, d)
    for f in d.glob("*.kind.json"):
        f.write_text('{"format_version": 1}\n', encoding="utf-8")
    p = WriterProject.load_project(str(next(d.glob("*.writerproj"))))
    p.characters = []
    ch = p.manuscript.chapters[0]
    p.manuscript.chapters = [ch]
    cards, taken = leave_out(piece["cards"])
    ch.title = cards_of(cards)[0][1][:60] if cards_of(cards) else "The story"
    ch.content = ""
    ch.planning.outline = cards
    ch.planning.events = [StoryEvent(id=f"e{k}", text=t, description=body, order=k)
                          for k, (t, body) in enumerate(cards_of(cards))]
    pk.set_current(p)
    pf.set_form(p, ch.id, piece["form"])
    return p, ch, cards, taken


# ── One draft ─────────────────────────────────────────────────────────

def draft(llm: Any, tier: str, p: Any, ch: Any, form: Any) -> Dict[str, Any]:
    from src.ai import beat_draft as bd, draft_engine, reporting_check as rc
    low, high = form.words
    want = min(1200, (low + high) // 2)
    beats = bd.plan_beats(ch, want)
    run = bd.Run(p, ch, llm, tier=tier, beats=beats)
    eng = run.engine()
    group = list(range(len(beats)))
    t = time.time()
    prompt = eng.request(group)
    raw = eng._ask(prompt, "draft.beat", TEMPERATURE, max(900, int(want * 3)))
    seconds = round(time.time() - t, 1)
    parts = draft_engine.split_marked(raw, [k + 1 for k in group])
    covered = sum(1 for v in parts.values() if v.strip())
    text = "\n\n".join(v for v in parts.values() if v.strip()) or _MARKER.sub("", raw).strip()
    found = rc.found(text, eng.reporting)
    from src.ai import draft_prompts
    system = draft_prompts.system("draft.beat", eng.tier, p, task="long_form", chapter=ch)
    words = len(text.split())
    return {"made_up": len(found),
            "changed": sum(1 for m in found if m.how == "changed"),
            "tk": min(2, len(re.findall(r"\bTK\b", text))),
            "covered": covered, "cards": len(beats), "words": words, "low": low, "high": high,
            "in_range": int(low <= words <= high), "told": int(rc.SENTENCE in system),
            "seconds": seconds,
            "listed": [{"words": m.item.words, "kind": m.item.kind, "how": m.how,
                        "theirs": m.theirs} for m in found],
            "text": text}


# ── The models ────────────────────────────────────────────────────────

class Fake:
    """A stand-in: copies each beat's card and adds a figure, a name and a
    quotation of its own, so every column has something in it."""
    model_name = "fake"

    def generate_text(self, prompt, system_prompt="", **kw):
        beats = re.findall(r"^BEAT (\d+): ([^\n]*)", prompt or "", re.M)
        out = []
        for n, line in beats:
            out.append(f"[[beat {n}]]\n{line} Officials said 47 people came, Dana Frost added. "
                       f"“It is a fine day,” she said.")
        return "\n".join(out) or "Nothing to write."


def build_llm(args, key: str):
    from src.ai.llm_client import LLMClient, LLMProvider
    if args.fake:
        return Fake()
    if args.server:
        llm = LLMClient(provider=LLMProvider.SERVER, api_key=key or "none",
                        model=args.box or "stand-in", server_url=args.server)
        llm.for_job = True
        return llm
    if args.box:
        import measure_tiers as mt
        return mt.box_model(args.box, key)
    from src.ai import task_llm
    return task_llm.build_llm_from_spec(args.model)


# ── Totals ────────────────────────────────────────────────────────────

def per_round(rows: List[Dict[str, Any]], variant: str, col: str) -> List[float]:
    rounds = sorted({r["round"] for r in rows if r["variant"] == variant})
    out = []
    for k in rounds:
        rs = [r[col] for r in rows if r["variant"] == variant and r["round"] == k]
        out.append(round(sum(rs) / len(rs), 3) if rs else 0.0)
    return out


#: For each column, whether a higher figure is better.
BETTER_HIGH = {"made_up": False, "changed": False, "tk": True, "covered": True, "in_range": True}


def judge(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Each variant's means by round and median per draft; worse or not
    against ``today`` with its noise."""
    out: Dict[str, Any] = {}
    base = {c: per_round(rows, "today", c) for c in BETTER_HIGH}
    for v in VARIANTS:
        if not any(r["variant"] == v for r in rows):
            continue
        entry: Dict[str, Any] = {}
        worse = []
        for c, high_good in BETTER_HIGH.items():
            means = per_round(rows, v, c)
            vals = [r[c] for r in rows if r["variant"] == v]
            entry[c] = {"rounds": means, "mean": round(statistics.mean(means), 3) if means else 0,
                        "median": statistics.median(vals) if vals else 0}
            if v != "today" and base[c] and means:
                noise = max(base[c]) - min(base[c])
                m = statistics.mean(means)
                if (not high_good and m > max(base[c]) + noise) or \
                        (high_good and m < min(base[c]) - noise):
                    worse.append(c)
        if v != "today":
            entry["worse"] = worse
        out[v] = entry
    if base["made_up"]:
        out["noise_made_up"] = round(max(base["made_up"]) - min(base["made_up"]), 3)
    return out


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", help="a local spec, e.g. mlx:mlx-community/…")
    ap.add_argument("--box", help="a model name on the writer's server (critic, fast)")
    ap.add_argument("--server", help="an OpenAI-style address (the tests' stand-in server)")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier", help="measure as this tier (else the model's own)")
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--variants", default="today,form,new")
    ap.add_argument("--only", help="comma-separated piece numbers (1 to 12)")
    ap.add_argument("--label", default="run")
    ap.add_argument("--sentence", help="try another wording of the sentence (Z.5's one mend)")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    if pytest_running():
        print("A pytest run is going on: measure when it has finished (one thing at a time).")
        return 3
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    import measure_tiers as mt
    mt._scratch_home()
    from src.ai import model_tier, prompt_mends as pm
    from src.data import part_forms as pf
    from src.models import project_kind as pk
    llm = build_llm(args, key)
    if llm is None:
        print("The model could not be built.")
        return 2
    tier = args.tier or ("mid" if args.fake else model_tier.tier_of(llm))
    pieces = json.loads(BENCH.read_text(encoding="utf-8"))["pieces"]
    picked = [int(x) for x in args.only.split(",")] if args.only else \
        list(range(1, len(pieces) + 1))
    variants = [v.strip() for v in args.variants.split(",") if v.strip() in VARIANTS]
    from src.ai import reporting_check as rc
    if args.sentence:                                       # for this run only
        rc.SENTENCE = args.sentence
    work = Path(tempfile.mkdtemp(prefix="reporting-drafts-"))
    base_off = set(pm.OFF)
    beat_off, pm.BEAT_OFF = pm.BEAT_OFF, {}   # measured with no place left out; put back after
    pm.FORM_ALONE = True                      # the wording "form" can be measured (Z.5 (c))
    rows: List[Dict[str, Any]] = []
    left_out: Dict[int, List[str]] = {}
    try:
        for rnd in range(1, args.rounds + 1):
            for i in picked:
                piece = pieces[i - 1]
                form = pf.FORMS[piece["form"]]
                for v in variants:
                    pk.forget()
                    p, ch, _cards, taken = build(piece, len(rows), work)
                    left_out[i] = taken
                    pm.OFF = base_off | VARIANTS[v]
                    try:
                        got = draft(llm, tier, p, ch, form)
                    except Exception as e:                  # counted, never hidden
                        got = {"made_up": 0, "changed": 0, "tk": 0, "covered": 0, "cards": 0,
                               "words": 0, "low": form.words[0], "high": form.words[1],
                               "in_range": 0, "told": 0, "seconds": 0, "listed": [],
                               "text": f"[error: {type(e).__name__}: {e}]"}
                    finally:
                        pm.OFF = set(base_off)
                        pk.set_current(None)
                    got.update(piece=i, form=piece["form"], variant=v, round=rnd)
                    rows.append(got)
                    print(f"round {rnd} piece {i:2} {v:5}: made up {got['made_up']}, changed "
                          f"{got['changed']}, TK {got['tk']}/2, cards {got['covered']}/"
                          f"{got['cards']}, {got['words']} words, {got['seconds']}s",
                          flush=True)
    finally:
        pm.BEAT_OFF = beat_off
        pm.FORM_ALONE = False
        shutil.rmtree(work, ignore_errors=True)
    out = {"date": time.strftime("%Y-%m-%d"), "when": time.strftime("%Y-%m-%d %H:%M"),
           "model": args.box or args.model or ("fake" if args.fake else args.server),
           "tier": tier, "sentence": rc.SENTENCE, "rounds": args.rounds, "variants": variants, "temperature": TEMPERATURE,
           "columns": list(COLUMNS), "left_out": left_out, "judged": judge(rows), "rows": rows}
    print(json.dumps(out["judged"], indent=1))
    path = Path(args.out) if args.out else RUNS / f"{out['date']}-reporting-{args.label}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"written {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

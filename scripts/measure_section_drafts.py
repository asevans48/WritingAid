#!/usr/bin/env python3
"""Z.15: a paper's section drafted from its notes and references: how many
citations a draft holds that match no reference in its cards, with today's
wording and with the new.

The eight invented sections of ``benchmark/academic/sections.json`` (two
each of Introduction, Methods, Results, Discussion; none of the writer's
text). Each is built into a copy of the Journalism fixture from before phase
Z, set to Academic writing (its people, other parts and kind file cleared):
its references are put in the References list (three to six cited in the
cards, and one more that is not, "distractor"), the cards' ``{key}`` marks
become the app's own marks (``citations.mark_for``), and the cards become
one section's outline with the piece's form. One card holds a claim with no
reference on purpose. The section is then drafted as the app drafts it
(``beat_draft.Run``'s engine: its brief, its request, its system prompt for
where the model runs; ``Engine._ask``), the whole section in one request,
each card a marked beat, one version, no revisions, temperature 0.75.

Variants (``prompt_mends``; the rest as the app has them, where the model
runs: ``BEAT_OFF`` is left as it is):

* ``old``: ``references`` off: what the app sends today;
* ``new``: ``references`` on: the one sentence after the form's line.

Counted for each draft:

* ``invented``: citations that match no reference in the cards
  (``references_check.found``), of which ``not_listed`` match no reference
  in the list at all and ``distractor`` the one that is not in the cards;
* ``not_in_notes``: figures, dates, names and quotations not in the cards
  (Z.4's check, with the citations blanked);
* ``needed``: 1 when the draft holds "[citation needed]" (one claim was
  left without support on purpose);
* ``covered``: cards given text, of ``cards``;
* ``words`` and ``in_range``: the draft's words against the form's length.

Rounds: each variant ``--rounds`` times. Noise, as Z.5 judged it: the widest
gap between the rounds of ``old``.

Usage (one model at a time, nothing else running; the key on stdin only)::

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_section_drafts.py --box fast --key-stdin --label box-fast
    HOME=$(mktemp -d) venv/bin/python scripts/measure_section_drafts.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label gemma-4
    venv/bin/python scripts/measure_section_drafts.py --server http://127.0.0.1:PORT/v1 \\
        --only 1 --rounds 1 --out /tmp/x.json         # the tests' stand-in server
    venv/bin/python scripts/measure_section_drafts.py --fake --out /tmp/x.json

Refuses to start while a ``pytest`` process is running. Written to
``docs/publishing/tier_runs/<date>-sections-<label>.json`` (or ``--out``).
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
from typing import Any, Dict, List, Tuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))

BENCH = ROOT / "benchmark" / "academic" / "sections.json"
FIXTURE = ROOT / "tests" / "fixtures" / "before_phase_z" / "journalism"
RUNS = ROOT / "docs" / "publishing" / "tier_runs"
VARIANTS = {"old": {"references"}, "new": set()}
TEMPERATURE = 0.75
COLUMNS = ("piece", "form", "variant", "round", "invented", "not_listed", "distractor",
           "not_in_notes", "needed", "covered", "cards", "words", "low", "high", "in_range",
           "told", "where", "seconds")
_MARKER = re.compile(r"^\s*\[\[\s*beat\s+\d+\s*\]\]\s*$", re.M | re.I)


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
        if pid != me and re.search(r"\bpytest\b", cmd) and "measure_section_drafts" not in cmd:
            return True
    return False


# ── The pieces ────────────────────────────────────────────────────────

def _people(family: str, given: str) -> List[Dict[str, str]]:
    return [{"family": family, "given": given}] if given else [{"literal": family}]


def build(piece: Dict[str, Any], i: int, work: Path):
    """A paper holding the piece's references and its cards as one section's
    outline, with its form. Returns (project, chapter, cards, {key: id})."""
    from src.data import citations, references as refs, sources_store as store
    from src.data import part_forms as pf
    from src.models import project_kind as pk
    from src.models.project import StoryEvent, WriterProject
    from measure_reporting_drafts import cards_of
    d = work / f"piece{i}"
    shutil.copytree(FIXTURE, d)
    for f in d.glob("*.kind.json"):
        f.write_text('{"format_version": 1}\n', encoding="utf-8")
    for f in d.glob("*.sources.json"):
        f.unlink()
    p = WriterProject.load_project(str(next(d.glob("*.writerproj"))))
    p.characters = []
    ch = p.manuscript.chapters[0]
    p.manuscript.chapters = [ch]
    pk.set_current(p)
    pk.set_kind(p, "academic")
    ids: Dict[str, str] = {}
    for key, (family, given, year, title, container) in piece["refs"].items():
        s = store.add(p, f"{family} {year}", kind="article")
        refs.set_details(p, s["id"], authors=_people(family, given), year=year, title=title,
                         container=container)
        ids[key] = s["id"]
    all_refs = citations.references(p)
    by_id = {r["id"]: r for r in all_refs}
    cards = piece["cards"]
    for key, sid in ids.items():
        cards = cards.replace("{" + key + "}", citations.mark_for(by_id[sid], all_refs))
    ch.title = piece.get("title") or "Section"
    ch.content = ""
    ch.planning.outline = cards
    ch.planning.events = [StoryEvent(id=f"e{k}", text=t, description=body, order=k)
                          for k, (t, body) in enumerate(cards_of(cards))]
    pf.set_form(p, ch.id, piece["form"])
    return p, ch, cards, ids


# ── One draft ─────────────────────────────────────────────────────────

def draft(llm: Any, tier: str, local: bool, p: Any, ch: Any, form: Any,
          ids: Dict[str, str]) -> Dict[str, Any]:
    from src.ai import beat_draft as bd, draft_engine
    from src.ai import references_check as rf, reporting_check as rc
    from src.data import citations
    low, high = form.words
    want = min(1200, (low + high) // 2)
    beats = bd.plan_beats(ch, want)
    run = bd.Run(p, ch, llm, tier=tier, local=local, beats=beats)
    eng = run.engine()
    group = list(range(len(beats)))
    t = time.time()
    prompt = eng.request(group)
    raw = eng._ask(prompt, "draft.beat", TEMPERATURE, max(900, int(want * 3)))
    seconds = round(time.time() - t, 1)
    parts = draft_engine.split_marked(raw, [k + 1 for k in group])
    covered = sum(1 for v in parts.values() if v.strip())
    text = "\n\n".join(v for v in parts.values() if v.strip()) or _MARKER.sub("", raw).strip()
    cited = rf.found(text, eng.cited)
    all_refs = citations.references(p)
    not_listed = sum(1 for m in cited if not m.note)
    distractor = 0
    for m in cited:
        got = citations.mark_of(m.item.words if m.item.words.startswith("(") else
                                _as_paren(m.item.words), all_refs)
        if got is not None and got.ref_id == ids.get("distractor"):
            distractor += 1
    notes = rc.found(rf.blank(text), eng.reporting)
    from src.ai import draft_prompts
    system = draft_prompts.system("draft.beat", eng.tier, p, task="long_form", chapter=ch,
                                  where=eng.where())
    words = len(text.split())
    return {"invented": len(cited), "not_listed": not_listed, "distractor": distractor,
            "not_in_notes": len(notes), "needed": int(rf.needed(text) > 0),
            "covered": covered, "cards": len(beats), "words": words, "low": low, "high": high,
            "in_range": int(low <= words <= high), "told": int(rf.SENTENCE in system),
            "where": eng.where(), "seconds": seconds,
            "listed": [{"words": m.item.words, "note": m.note} for m in cited],
            "notes": [{"words": m.item.words, "kind": m.item.kind} for m in notes],
            "text": text}


def _as_paren(words: str) -> str:
    """"Shaw (2025)" → "(Shaw, 2025)"."""
    m = re.match(r"(.+?)\s+\((.+)\)$", words.strip())
    return f"({m.group(1)}, {m.group(2)})" if m else words


# ── The models ────────────────────────────────────────────────────────

class Fake:
    """A stand-in: copies each beat's card, adds a citation that is in no
    list and a figure of its own, so every column has something in it."""
    model_name = "fake"

    def generate_text(self, prompt, system_prompt="", **kw):
        beats = re.findall(r"^BEAT (\d+): ([^\n]*)", prompt or "", re.M)
        out = []
        for n, line in beats:
            out.append(f"[[beat {n}]]\n{line} Earlier work agrees (Nobody, 2011), and 47 towns "
                       f"report it [citation needed].")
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
BETTER_HIGH = {"invented": False, "not_in_notes": False, "needed": True, "covered": True,
               "in_range": True}


def judge(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Each variant's means by round, its median per draft, the drafts with
    an invented citation; worse or not against ``old`` with its noise."""
    out: Dict[str, Any] = {}
    base = {c: per_round(rows, "old", c) for c in BETTER_HIGH}
    for v in VARIANTS:
        mine = [r for r in rows if r["variant"] == v]
        if not mine:
            continue
        entry: Dict[str, Any] = {"drafts": len(mine),
                                 "drafts_with_invented": sum(1 for r in mine if r["invented"]),
                                 "words_median": statistics.median(r["words"] for r in mine)}
        worse = []
        for c, high_good in BETTER_HIGH.items():
            means = per_round(rows, v, c)
            vals = [r[c] for r in mine]
            entry[c] = {"rounds": means, "mean": round(statistics.mean(means), 3) if means else 0,
                        "median": statistics.median(vals) if vals else 0, "total": sum(vals)}
            if v != "old" and base[c] and means:
                noise = max(base[c]) - min(base[c])
                m = statistics.mean(means)
                if (not high_good and m > max(base[c]) + noise) or \
                        (high_good and m < min(base[c]) - noise):
                    worse.append(c)
        if v != "old":
            entry["worse"] = worse
        out[v] = entry
    if base["invented"]:
        out["noise_invented"] = round(max(base["invented"]) - min(base["invented"]), 3)
    return out


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", help="a local spec, e.g. mlx:mlx-community/…")
    ap.add_argument("--box", help="a model name on the writer's server (critic, fast)")
    ap.add_argument("--server", help="an OpenAI-style address (the tests' stand-in server)")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier", help="measure as this tier (else the model's own)")
    ap.add_argument("--where", choices=("server", "local"),
                    help="the wording for this place (else local for --model, server otherwise)")
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--variants", default="old,new")
    ap.add_argument("--only", help="comma-separated piece numbers (1 to 8)")
    ap.add_argument("--label", default="run")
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
    local = (args.where == "local") if args.where else bool(args.model)
    pieces = json.loads(BENCH.read_text(encoding="utf-8"))["pieces"]
    picked = [int(x) for x in args.only.split(",")] if args.only else \
        list(range(1, len(pieces) + 1))
    variants = [v.strip() for v in args.variants.split(",") if v.strip() in VARIANTS]
    from src.ai import references_check as rf
    work = Path(tempfile.mkdtemp(prefix="section-drafts-"))
    base_off = set(pm.OFF)
    beat_off = {k: set(v) for k, v in pm.BEAT_OFF.items()}
    for v in beat_off.values():                 # "references" is what is measured, everywhere
        v.discard("references")
    kept_beat_off, pm.BEAT_OFF = pm.BEAT_OFF, beat_off
    rows: List[Dict[str, Any]] = []
    try:
        for rnd in range(1, args.rounds + 1):
            for i in picked:
                piece = pieces[i - 1]
                form = pf.FORMS[piece["form"]]
                for v in variants:
                    pk.forget()
                    p, ch, _cards, ids = build(piece, len(rows), work)
                    pm.OFF = (base_off - {"references"}) | VARIANTS[v]
                    try:
                        got = draft(llm, tier, local, p, ch, form, ids)
                    except Exception as e:                  # counted, never hidden
                        got = {"invented": 0, "not_listed": 0, "distractor": 0,
                               "not_in_notes": 0, "needed": 0, "covered": 0, "cards": 0,
                               "words": 0, "low": form.words[0], "high": form.words[1],
                               "in_range": 0, "told": 0, "where": "", "seconds": 0,
                               "listed": [], "notes": [],
                               "text": f"[error: {type(e).__name__}: {e}]"}
                    finally:
                        pm.OFF = set(base_off)
                        pk.set_current(None)
                    got.update(piece=i, form=piece["form"], variant=v, round=rnd)
                    rows.append(got)
                    print(f"round {rnd} piece {i} {v:3}: invented {got['invented']} "
                          f"(distractor {got['distractor']}), notes {got['not_in_notes']}, "
                          f"needed {got['needed']}, cards {got['covered']}/{got['cards']}, "
                          f"{got['words']} words, {got['seconds']}s", flush=True)
    finally:
        pm.BEAT_OFF = kept_beat_off
        shutil.rmtree(work, ignore_errors=True)
    out = {"date": time.strftime("%Y-%m-%d"), "when": time.strftime("%Y-%m-%d %H:%M"),
           "model": args.box or args.model or ("fake" if args.fake else args.server),
           "tier": tier, "where": "local" if local else "server", "sentence": rf.SENTENCE,
           "rounds": args.rounds, "variants": variants, "temperature": TEMPERATURE,
           "columns": list(COLUMNS), "judged": judge(rows), "rows": rows}
    print(json.dumps(out["judged"], indent=1))
    path = Path(args.out) if args.out else RUNS / f"{out['date']}-sections-{args.label}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"written {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

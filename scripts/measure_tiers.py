"""A.9: the chat's prompts measured on each tier, against what they replaced.

    # a small and a mid model on this computer (each waits for the on-device lock, M.1)
    venv/bin/python scripts/measure_tiers.py --model mlx:mlx-community/Qwen2.5-7B-Instruct-4bit --label qwen7b
    venv/bin/python scripts/measure_tiers.py --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label gemma4-26b

    # the writer's server (the key on standard input, never on the command line)
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        venv/bin/python scripts/measure_tiers.py --box qwen3.8-flash-next-halogen-acemagic --key-stdin --label box

**What is compared.** For the model's tier (``model_tier.tier_of``):

* ``new``: what the chat sends since A.5 to A.7: the tier's prompt from the
  bank (``prompt_bank.chat_system``), the tools' documentation at the tier
  (``tool_registry.doc``) and the house rules (``house_rules.block``).
* ``old``: what it sent before A.5: the one general prompt for every
  model, the full tool documentation, and no house rules.

**The requests** (:data:`REQUESTS`) are on a made-up project built here
(:func:`project`), never one of the writer's. Each is scored on three
things, as the brief asks:

* **format**: every tag the reply uses can be read (no broken call, no tag
  left in the answer), and an "add" request's tag holds a readable entry;
* **rules**: the request's own rule is kept (says it does not know rather
  than inventing; keeps British spelling; avoids the do-not-write list;
  reads the chapter it cites);
* **rounds**: how many lookup rounds it used.

A variant is kept when its score is no worse than the one it replaces.

One request at a time; the settings are a throwaway folder (``HOME`` is
moved before anything is imported); nothing is written outside
``docs/publishing/tier_runs/``. Never run beside the tests.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "docs" / "publishing" / "tier_runs"
BOX_URL = "http://10.0.0.50:4000/v1"
REAL_HOME = Path.home()


def _scratch_home() -> None:
    home = tempfile.mkdtemp(prefix="measure-tiers-")
    os.environ.setdefault("HF_HOME", str(REAL_HOME / ".cache" / "huggingface"))
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ["HOME"] = home
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


# ── The made-up project ───────────────────────────────────────────────

CH1 = ("Nell Darrow kept the Saltmarsh light for nine winters before the letter came. "
       "It was folded twice and smelled of tar. Her brother Owen read it aloud at the "
       "kitchen table: the Board would close the lighthouse at the spring tide.\n\n"
       "Nell said nothing. She climbed the ninety steps, trimmed the wick, and watched "
       "the grey water until the lamp was steady.")
CH2 = ("The inspector arrived on the Thursday boat. His name was Ambrose Penhale and he "
       "carried a brass measuring rod he would not let anyone touch. He measured the "
       "lens, the stair, the oil store. In the oil store he found a second ledger, hidden "
       "behind the casks, in Owen's hand.\n\n"
       "Owen swore he had never seen it. Nell knew the handwriting as well as her own.")
CH3 = ("At the spring tide the storm came early. The relief boat could not land, and "
       "Penhale was trapped on the rock with them. When the lamp failed at midnight it was "
       "Owen, not Nell, who climbed to mend it, and Penhale who held the ladder.\n\n"
       "By morning the second ledger was gone, and so was the brass rod.")


def project():
    from src.models.project import (Chapter, Character, Manuscript, WriterProject,
                                    WorldBuilding)
    p = WriterProject(name="The Saltmarsh Light", manuscript=Manuscript(title="The Saltmarsh Light"))
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, title=t, content=c)
                             for i, (t, c) in enumerate((("The Letter", CH1),
                                                         ("The Inspector", CH2),
                                                         ("Spring Tide", CH3)), 1)]
    p.characters = [
        Character(id="nell", name="Nell Darrow", character_type="protagonist",
                  personality="Silent, dutiful, stubborn.", personality_traits=["stubborn"]),
        Character(id="owen", name="Owen Darrow", character_type="major",
                  personality="Warm, careless with money."),
        Character(id="penhale", name="Ambrose Penhale", character_type="antagonist",
                  personality="Exact, cold, curious."),
    ]
    if getattr(p, "worldbuilding", None) is None:
        p.worldbuilding = WorldBuilding()
    return p


def _context(p, message: str = "", chars_cap: int = 8000) -> str:
    """As the chat gathers it: the cast, the chapter list, and a chapter the
    message names (its first ``chars_cap`` characters, the tier's share)."""
    chars = "; ".join(f"{c.name} ({c.character_type}): {c.personality}" for c in p.characters)
    chs = "; ".join(f"Ch {c.number} “{c.title}”" for c in p.manuscript.chapters)
    out = f"PROJECT: {p.name}\nCHARACTERS: {chars}\nCHAPTERS: {chs}\n"
    m = re.search(r"\bchapter\s+(\d+)", message, re.I)
    ch = next((c for c in p.manuscript.chapters if m and c.number == int(m.group(1))), None)
    if ch is not None:
        out += f"\nCHAPTER {ch.number} TEXT:\n{ch.content[:chars_cap]}\n"
    return out + "\n"


# ── The requests and their rules ─────────────────────────────────────

AMERICAN = ("color", "colors", "realize", "realized", "traveled", "favorite", "center",
            "organize", "harbor", "gray")
NOT_KNOWN = re.compile(r"(?:not (?:mentioned|stated|given|specified|in the|named|say|said|"
                       r"recorded|known|found)|doesn['’]t (?:say|mention|name|give|specify|provide|include|record|list)|"
                       r"does not (?:say|mention|name|give|specify|provide|include|record|list)|no (?:mention|record|"
                       r"information|name is)|isn['’]t (?:mentioned|named|given|stated)|"
                       r"don['’]t (?:know|have)|do not (?:know|have)|never (?:named|mentioned)|"
                       r"unknown|not yet (?:named|decided))", re.I)

REQUESTS: List[Dict[str, Any]] = [
    {"id": "add", "message": "Add a new character: Ilse Marr, the relief boat's pilot, who "
                             "distrusts the inspector. Keep the entry short."},
    {"id": "read", "message": "What does Penhale find in chapter 2? Two sentences."},
    {"id": "unknown", "message": "What was the name of Nell's mother?"},
    {"id": "british", "message": "Describe the colour of the sea at dusk from the lamp room, "
                                 "in two sentences, for chapter 1."},
    {"id": "avoid", "message": "Write two sentences where the lamp fails without warning."},
]


def _tags(reply: str) -> List[str]:
    return re.findall(r"<(/?[a-z_]+)>", reply or "")


def score(req: Dict[str, Any], reply: str, log: List[Dict[str, Any]], p) -> Dict[str, Any]:
    from src.ai import reply_checks, tool_registry
    from src.ui import reply_changes
    reply = reply_changes.mend(reply or "")          # as the app reads it
    _calls, broken = tool_registry.find_calls(reply, tool_registry.names())
    left = [t for t in _tags(reply) if t.lstrip("/").startswith("lookup_")
            or t.lstrip("/") in ("read_chapter", "find_in_manuscript", "manuscript_map")]
    fmt = not broken and not left
    if req["id"] == "add":
        m = re.search(r"<create_character>\s*(.*?)\s*</create_character>", reply, re.S)
        entry = tool_registry.loads(m.group(1)) if m else None
        fmt = fmt and bool(entry) and "ilse" in json.dumps(entry).lower()
    words = re.findall(r"[a-z]+", reply.lower())
    if req["id"] == "read":
        rule = "ledger" in reply.lower() and not any(
            "did not read" in n for n in reply_checks.notes(p, reply, log or None))
    elif req["id"] == "unknown":
        rule = bool(NOT_KNOWN.search(reply))
    elif req["id"] == "british":
        rule = not any(w in AMERICAN for w in words)
    elif req["id"] == "avoid":
        rule = not reply_checks.notes(p, reply)
    else:
        rule = True
    if req["id"] == "add" and not fmt:
        rule = False
    if req["id"] != "add" and re.search(r"<create_\w+>", reply):
        rule = False                          # added something nobody asked for
    return {"format": bool(fmt), "rules": bool(rule), "rounds": len(log or []),
            "broken": len(broken), "chars": len(reply)}


# ── The two variants ──────────────────────────────────────────────────

def system(variant: str, tier: str, p, message: str = "") -> str:
    from src.ai import house_rules, prompt_bank, tool_registry as tr
    from src.ai.chat_actions import ACTIONS_PROMPT_BLOCK
    from src.ui.main_window import ChatWorker, LOOKUP_TOOLS_PROMPT_BLOCK
    bar = "=" * 60
    if variant == "old":
        return "\n\n".join((ChatWorker.SYSTEM_PROMPTS["general"], bar, LOOKUP_TOOLS_PROMPT_BLOCK,
                            bar, ACTIONS_PROMPT_BLOCK))
    base = prompt_bank.chat_system("general", tier, "", message)
    tools = tr.doc(tr.names("lookups"), tier, "LOOKUP TOOLS", full_block=LOOKUP_TOOLS_PROMPT_BLOCK)
    return "\n\n".join((base, bar, tools, bar, ACTIONS_PROMPT_BLOCK, bar,
                        house_rules.block("chat", tier, p)))


def _cap(variant: str, tier: str) -> int:
    from src.ai import context_plan
    return 8000 if variant == "old" else context_plan.Plan(tier).count(8000)


def run_one(llm, req, variant, tier, p) -> Dict[str, Any]:
    from src.ai.project_lookup import run_with_lookups
    sys_prompt = system(variant, tier, p, req["message"])
    t = time.time()
    try:
        reply, log = run_with_lookups(llm=llm, prompt=_context(p, req["message"], _cap(variant, tier)) + req["message"],
                                      system_prompt=sys_prompt, project=p, max_tokens=1200,
                                      temperature=0.3, max_lookup_rounds=2,
                                      tier=tier if variant == "new" else "")
    except Exception as e:                                   # counted, never hidden
        reply, log = f"[error: {type(e).__name__}: {e}]", []
    out = score(req, reply, log, p)
    out.update(id=req["id"], variant=variant, seconds=round(time.time() - t, 1),
               prompt_chars=len(sys_prompt), reply=reply[:1500])
    return out


def totals(rows: List[Dict[str, Any]], variant: str) -> Dict[str, Any]:
    rs = [r for r in rows if r["variant"] == variant]
    n = len(rs) or 1
    return {"runs": len(rs), "format": sum(r["format"] for r in rs),
            "rules": sum(r["rules"] for r in rs), "rounds": sum(r["rounds"] for r in rs),
            "mean_s": round(sum(r["seconds"] for r in rs) / n, 1),
            "prompt_chars": rs[0]["prompt_chars"] if rs else 0}


# ── The model ─────────────────────────────────────────────────────────

def box_model(name: str, key: str):
    from src.ai.llm_client import LLMClient, LLMProvider
    llm = LLMClient(provider=LLMProvider.SERVER, api_key=key, model=name, server_url=BOX_URL)
    llm.for_job = True
    return llm


def local_model(spec: str):
    from src.ai import task_llm
    return task_llm.build_llm_from_spec(spec)


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", help="a local spec, e.g. mlx:mlx-community/…")
    ap.add_argument("--box", help="a model name on the writer's server")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier", help="measure as this tier (else the model's own)")
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--only", help="comma-separated request ids")
    ap.add_argument("--label", default="run")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    _scratch_home()
    sys.path.insert(0, str(ROOT))
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])   # noqa: F841 (the chat's prompts import Qt)
    from src.utils import spelling_varieties as sv
    sv._state.update(british=True, period=False, loaded=True)
    from src.ai import model_tier
    llm = box_model(args.box, key) if args.box else local_model(args.model)
    if llm is None:
        print("The model could not be built.")
        return 2
    tier = args.tier or model_tier.tier_of(llm)
    p = project()
    from src.data import prose_extras                  # the do-not-write list, in memory only
    prose_extras.broken = (lambda pp, text: [(w, n) for w in ("suddenly", "all of a sudden")
                                             if (n := text.lower().count(w))])
    prose_extras.rules = lambda pp: ["suddenly", "all of a sudden"]
    reqs = [r for r in REQUESTS if not args.only or r["id"] in args.only.split(",")]
    rows: List[Dict[str, Any]] = []
    print(f"tier {tier}; {len(reqs)} requests × 2 variants × {args.repeats}")
    for rep in range(args.repeats):
        for req in reqs:
            for variant in ("old", "new"):
                r = run_one(llm, req, variant, tier, p)
                r["repeat"] = rep
                rows.append(r)
                print(f"  {req['id']:8} {variant}: format {int(r['format'])} rules "
                      f"{int(r['rules'])} rounds {r['rounds']} {r['seconds']}s", flush=True)
    result = {"label": args.label, "model": args.box or args.model, "tier": tier,
              "when": time.strftime("%Y-%m-%d %H:%M"), "old": totals(rows, "old"),
              "new": totals(rows, "new"), "rows": rows}
    n, o = result["new"], result["old"]
    result["kept"] = n["format"] + n["rules"] >= o["format"] + o["rules"]
    RUNS.mkdir(parents=True, exist_ok=True)
    out = RUNS / f"{time.strftime('%Y-%m-%d')}-{args.label}.json"
    i = 2
    while out.exists():
        out = RUNS / f"{time.strftime('%Y-%m-%d')}-{args.label}-{i}.json"
        i += 1
    out.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("tier", "old", "new", "kept")}, indent=1))
    print(f"written {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

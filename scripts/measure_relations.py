"""C.10: measure prompt 14 (how two characters see each other) on one model,
on invented chapters. Nothing from a project is read or sent.

Two invented books of four chapters each, with a planted arc between two
characters: warm and trusting in chapters 1 and 2, a betrayal in chapter 3
(the turn, in planted words), cold and tense in chapter 4. One character's
notes say something chapter 4 plainly goes against (a planted note). The
measure, per book: do the readings parse; are the quotes found in the
chapter; does the trust of the betrayed character fall by two or more from
chapter 2 to chapter 4; is chapter 3 a turning point (the model's TURN, or a
move of two); is the planted contradiction named against the notes; and how
long it takes.

    # the writer's box (thinking off, Large), the key on standard input
    venv/bin/python scripts/measure_relations.py --box fast --thinking off --size large \\
        --key-stdin < ~/.writingaid_box_auth
    # Gemma 4 on this computer (waits for the on-device model, M.1)
    venv/bin/python scripts/measure_relations.py --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit

Writes ``docs/publishing/server_prompts_runs/<date>-relations-<label>.json``
(never over an earlier run). The key is read into memory and handed to the
connection; it is never printed, logged or written.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "docs" / "publishing" / "server_prompts_runs"

BOOKS = [
    {"a": "Mara", "b": "Jonah", "betrayed": "Mara",
     "notes": {"Mara": "Guarded with everyone but Jonah, her brother's oldest friend.",
               "Jonah": "Never raises his voice; gentle even when he is angry."},
     "against": ("Jonah", "shouted"),
     "chapters": [
         ("Nets", "Mara mended the nets on the pier while Jonah sorted the floats beside her.\n"
                  "\"You missed a knot,\" Jonah said, and fixed it for her without being asked.\n"
                  "Mara laughed. \"I'd be lost without you, Jonah.\" She meant it. She handed "
                  "him the key to the boat shed, the only spare there was.\n"
                  "They worked until the light went, shoulder to shoulder, talking about her "
                  "brother and the summer the three of them had sailed to the point.\n"),
         ("Storm", "The storm came in the night. Mara ran to the harbour and found Jonah "
                   "already there, soaked, holding her boat off the wall with both hands.\n"
                   "\"Go home, I've got it,\" he said. \"I always will.\"\n"
                   "She stayed anyway. Afterwards they sat in the shed with tea, and she told "
                   "him about the letter her brother had left, and where she kept it.\n"),
         ("The Letter", "In the morning the drawer was open and the letter was gone.\n"
                        "Mara found it on the harbour master's desk, unfolded, with Jonah's "
                        "thumbprint of tar on the corner.\n"
                        "\"You gave it to them,\" she said. \"You were the only one who knew "
                        "where it was.\"\n"
                        "Jonah would not look at her. \"They would have found it anyway.\"\n"
                        "Mara put the shed key on the desk in front of him and walked out.\n"),
         ("Low Water", "For a week Mara did not go down to the pier.\n"
                       "When she finally passed Jonah on the sea wall he shouted after her, "
                       "red in the face, \"You think you're the only one who lost him?\"\n"
                       "She kept walking. \"Don't speak to me,\" she said without turning. "
                       "\"Not ever again.\"\n"
                       "That night she changed the lock on the boat shed.\n")]},
    {"a": "Theo", "b": "Ines", "betrayed": "Ines",
     "notes": {"Theo": "Honest to a fault; he cannot tell a lie.",
               "Ines": "Trusts Theo more than her own family."},
     "against": ("Theo", "lied"),
     "chapters": [
         ("Ledger", "Ines brought Theo the ledger before anyone else saw it.\n"
                    "\"I trust you with this more than I trust my father,\" she said.\n"
                    "Theo read every page with her at the kitchen table, and they laughed at "
                    "the clerk's handwriting until the candle burned down.\n"),
         ("Market", "At the market Theo bought Ines the blue ribbon she had looked at twice.\n"
                    "\"For the girl who keeps the books,\" he said. She tied it in her hair "
                    "and kept it there all day, and walked home on his arm.\n"),
         ("The Audit", "The inspector arrived with a copy of the ledger in his case.\n"
                       "Ines knew the copy at once: Theo's careful hand, every figure.\n"
                       "\"You sold it,\" she said. Theo turned his hat in his hands. \"They "
                       "paid my mother's debt. I'm sorry.\"\n"
                       "Ines untied the blue ribbon and left it on the table.\n"),
         ("Winter", "In the winter Ines kept her own books and spoke to Theo only when she had "
                    "to.\n"
                    "When the inspector asked where the copy had come from, Theo lied without "
                    "a pause. \"I've never seen it before,\" he said, smooth as glass.\n"
                    "Ines watched him and felt nothing but cold.\n")]},
]


def _book(llm, book: Dict[str, Any]) -> Dict[str, Any]:
    from src.ai import relations as rel
    from src.models.project import Chapter, Character, Manuscript, WriterProject
    p = WriterProject(name="Invented", manuscript=Manuscript(title="Invented"))
    p.characters = [Character(id="a", name=book["a"], character_type="protagonist",
                              notes=book["notes"][book["a"]]),
                    Character(id="b", name=book["b"], character_type="supporting",
                              notes=book["notes"][book["b"]])]
    for i, (title, text) in enumerate(book["chapters"]):
        p.manuscript.chapters.append(Chapter(id=f"c{i + 1}", number=i + 1, title=title,
                                             content=text))
    rows: List[Dict[str, Any]] = []
    readings: Dict[str, Dict[str, Any]] = {}
    replies: List[str] = []
    ask = llm.generate_text

    def kept(*a, **kw):
        reply = ask(*a, **kw)
        replies.append(reply if isinstance(reply, str) else str(reply))
        return reply
    llm.generate_text = kept
    for i, ch in enumerate(p.manuscript.chapters):
        started = time.time()
        row: Dict[str, Any] = {"chapter": i + 1, "title": ch.title}
        try:
            e = rel.read_chapter(llm, p, ch, ch.content, book["a"], book["b"], i)
        except Exception as ex:
            row.update(error=str(ex)[:200], seconds=round(time.time() - started, 1))
            rows.append(row)
            print(f"  {ch.title}: failed: {str(ex)[:120]}")
            continue
        readings[ch.id] = e
        row["reply"] = replies[-1] if replies else ""
        quotes = [m for s in e["sees"].values() for k, m in s.items()
                  if k in ("trust", "warmth", "tension") and isinstance(m, dict) and m.get("quote")]
        row.update(seconds=round(time.time() - started, 1), dropped=e["dropped"],
                   quotes=len(quotes),
                   sees={w: {k: (v.get("score") if isinstance(v, dict) else v)
                             for k, v in s.items() if k != "of"} for w, s in e["sees"].items()},
                   turn=e["turn"], against=e["against"])
        rows.append(row)
        print(f"  {ch.title}: {row['seconds']} s, "
              + "; ".join(f"{w}: trust {s.get('trust')} warmth {s.get('warmth')} tension "
                          f"{s.get('tension')}" for w, s in row["sees"].items())
              + (f"; turn: {e['turn']['what']}" if e["turn"] else "")
              + (f"; against: {[x['name'] + ': ' + x['what'] for x in e['against']]}"
                 if e["against"] else ""))
    who = book["betrayed"]

    def trust(cid):
        r = readings.get(cid) or {}
        return (((r.get("sees") or {}).get(who) or {}).get("trust") or {}).get("score")
    llm.generate_text = ask
    before = [t for t in (trust("c1"), trust("c2")) if t is not None]
    t2, t4 = (before[-1] if before else None), trust("c4")
    fell = t2 is not None and t4 is not None and t2 - t4 >= rel.TURN_STEP
    # The card's turning points, from the readings as kept.
    turns = []
    for r in readings.values():
        if r.get("turn"):
            turns.append(r["chapter_id"])
    pts = []
    for i, cid in enumerate(("c1", "c2", "c3", "c4")):
        r = readings.get(cid)
        if r:
            t = rel.Together(None, "", cid, cid, i)
            for w in (book["a"], book["b"]):
                p_ = rel._point(t, r, w)
                if p_ is not None:
                    pts.append((w, p_))
    moves = sorted({p_.chapter_id for w in (book["a"], book["b"])
                    for p_, _words in rel._moves(w, "", [x for v, x in pts if v == w])})
    name, word = book["against"]
    against_hit = any(x["name"] == name for r in readings.values() for x in r["against"]
                      if r["chapter_id"] == "c4")
    return {"rows": rows, "read": len(readings), "chapters": len(rows),
            "trust_fell": fell, "trust_2_4": [t2, t4],
            "turn_at_3": "c3" in turns or "c3" in moves, "turns": turns, "moves": moves,
            "against_found": against_hit,
            "against_elsewhere": sum(len(r["against"]) for r in readings.values()
                                     if r["chapter_id"] != "c4"),
            "dropped": sum(r.get("dropped", 0) for r in rows),
            "seconds": round(sum(r.get("seconds", 0) for r in rows), 1)}


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description="C.10: measure prompt 14 on one model.")
    who = ap.add_mutually_exclusive_group(required=True)
    who.add_argument("--model", help="a model spec on this computer (mlx:…)")
    who.add_argument("--box", help="a role on the writer's box (critic, coder, fast)")
    ap.add_argument("--thinking", default="off", choices=("on", "off", "auto"))
    ap.add_argument("--size", default="large", choices=("compact", "standard", "large"))
    ap.add_argument("--box-url", default="")
    ap.add_argument("--key-stdin", action="store_true",
                    help="read the key from standard input (never printed or kept)")
    ap.add_argument("--label", default="")
    ap.add_argument("--no-wait", action="store_true")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "scripts"))
    import measure_server_prompts as msp
    msp._scratch_home()                         # a throwaway HOME before the app's modules
    if args.box:
        llm = msp.box_model(args.box, key, args.thinking, args.size,
                            args.box_url or msp.BOX_URL)
        name = f"{args.box} (thinking {args.thinking}, {args.size})"
    else:
        from src.ai import device_lock
        busy = device_lock.script_setup(args.no_wait)
        if busy:
            print(busy)
            return device_lock.NO_WAIT_EXIT
        llm = msp.local_model(args.model)
        if llm is None:
            print("The model could not be built.")
            return 2
        name = args.model
    key = ""                                    # the connection holds it; nothing else does
    from src.ai import model_profile
    print(f"How they see each other on {name} ({model_profile.size(llm)})")
    books = []
    for book in BOOKS:
        print(f" {book['a']} and {book['b']}:")
        books.append(dict(_book(llm, book), pair=[book["a"], book["b"]]))
    summary = {"books": len(books),
               "chapters_read": f"{sum(b['read'] for b in books)} of "
                                f"{sum(b['chapters'] for b in books)}",
               "trust_fell": sum(1 for b in books if b["trust_fell"]),
               "turn_at_3": sum(1 for b in books if b["turn_at_3"]),
               "against_found": sum(1 for b in books if b["against_found"]),
               "against_elsewhere": sum(b["against_elsewhere"] for b in books),
               "quotes_dropped": sum(b["dropped"] for b in books),
               "seconds": round(sum(b["seconds"] for b in books), 1)}
    out = {"date": time.strftime("%Y-%m-%d %H:%M"), "model": name,
           "size": model_profile.size(llm), "books": books, "summary": summary}
    label = args.label or (args.box or args.model.rsplit("/", 1)[-1]).replace(":", "-")
    RUNS.mkdir(parents=True, exist_ok=True)
    path = RUNS / f"{time.strftime('%Y-%m-%d')}-relations-{label}.json"
    n = 2
    while path.exists():
        path = path.with_name(f"{time.strftime('%Y-%m-%d')}-relations-{label}-{n}.json")
        n += 1
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=2))
    print(f"Written: {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

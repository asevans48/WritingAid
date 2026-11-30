"""Who knows what's card in Details (piece C.9), drawn inside C.1's card
(``tests_cards.card_html``): the same heading, notice, Try again and Go to
as every other test (T4).

* "Reads the whole chapter, whatever is highlighted." (the kind's word).
* **Without a model**, per character in the chapter: **May know** (the
  earlier facts whose scene they were in, "chapter 2, was there"), **Told**
  (your notes say so), **Wasn't there** (with who was), **Your notes**
  (story-memory lines naming them, read when the card is drawn), and the
  scan's **Speaks of it** with Go to, Right · Not right · **Meant** (told off
  the page), counted under "scan", shown only at two in five (T6). With no
  facts recorded, the line saying where they come from.
* **With a model** (prompt 13): Knows · Doesn't know · Assumes, every quote
  with Go to; a false assumption is "a false belief: the reader knows
  otherwise (chapter 2)", an open one "the story hasn't settled this yet";
  assumptions about another character grouped under their name; **Too
  soon** as the model's note with Right · Not right · Meant; the IRONY lines
  under the characters. A reading made from other facts or notes says so.
* **＋ Note who knows…** on every card (and beside each "too soon"): the
  writer types a line, kept in story memory (``who_knows.note_who_knows``);
  nothing else is written.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.ai import character_tests as ct
from src.ai import prompts_knows as pk13
from src.ai import who_knows as wk

LINKS = frozenset({"knowsnote"})
NOTE = "＋ Note who knows…"
NOTE_TIP = ("Note who knows: type a line (“Mara was told about the letter by Jonah”); it is "
            "kept in story memory, which every model tool reads, so the card stops asking.")
FALSE_WORDS = "a false belief: the reader knows otherwise"
OPEN_WORDS = "the story hasn't settled this yet"


def _tc():
    from src.ui import tests_cards
    return tests_cards


def _ce(panel: Any) -> Any:
    return _tc()._ce(panel)


def _project(panel: Any) -> Any:
    ce = _ce(panel)
    return getattr(ce, "project", None) if ce is not None else None


def _chapter(panel: Any, res: Dict[str, Any]) -> Any:
    ce = _ce(panel)
    chapter = getattr(ce, "chapter", None) if ce is not None else None
    if chapter is not None and getattr(chapter, "id", "") == res.get("chapter_id"):
        return chapter
    return None


def _fact(res: Dict[str, Any], fi: Any) -> Dict[str, Any]:
    facts = res.get("facts") or []
    return facts[fi] if isinstance(fi, int) and 0 <= fi < len(facts) else {}


def _fact_words(res: Dict[str, Any], fi: int, there: bool = False) -> str:
    tc = _tc()
    f = _fact(res, fi)
    if not f:
        return ""
    where = f.get("label") or ""
    if there:
        names = ", ".join(f.get("there") or []) or pk13.NO_ONE
        where = f"{where}; there: {names}" if where else f"there: {names}"
    return tc._e(f.get("text", "")) + (tc._faint(f" ({tc._e(where)})") if where else "")


def _listed(label: str, words: List[str]) -> str:
    tc = _tc()
    shown = words[-wk.SHOWN:]
    more = len(words) - len(shown)
    line = tc._faint(label + ": ") + " · ".join(shown)
    return line + (tc._faint(f" · {more} earlier not shown") if more > 0 else "")


def _note_link(res: Dict[str, Any], person: int, item: int = -1, words: str = NOTE) -> str:
    return _tc()._small_link(f"knowsnote:{res['_id']}:{person}:{item}", words, NOTE_TIP)


def _meant(panel: Any, res: Dict[str, Any], note: str) -> str:
    """Right · Not right · Meant (they were told off the page)."""
    tc = _tc()
    links = tc._scored(panel, res, note)
    if panel._tests_said.get((res["_id"], note)) in ("right", "wrong", "meant"):
        return links
    return links.replace("</span>", " · " + tc._small_link(
        f"score:{res['_id']}:{note}:meant", "Meant",
        "Meant: they were told off the page") + "</span>", 1)


def _noted(panel: Any, res: Dict[str, Any], item: int) -> Optional[str]:
    return panel._tests_said.get((res["_id"], f"note{item}"))


def _notes_line(panel: Any, name: str, chapter: Any) -> List[str]:
    tc = _tc()
    notes = wk.notes_for(_project(panel), name, chapter)
    if not notes:
        return []
    return [tc._faint("Your notes: ") + " · ".join(f"“{tc._e(n)}”" for n in notes[-wk.SHOWN:])]


def _plain_person(panel: Any, res: Dict[str, Any], n: int, p: Dict[str, Any],
                  chapter: Any) -> List[str]:
    tc = _tc()
    e = tc._e
    name = p.get("name", "")
    out = [f"<b>{e(name)}</b>"]
    if p.get("may"):
        out.append(_listed("May know (was there)", [_fact_words(res, fi) for fi in p["may"]]))
    if p.get("told"):
        out.append(_listed("Told (your notes say)", [_fact_words(res, fi) for fi in p["told"]]))
    if p.get("wasnt"):
        out.append(_listed("Wasn't there", [_fact_words(res, fi, there=True)
                                            for fi in p["wasnt"]]))
    if res.get("facts") and not (p.get("may") or p.get("told") or p.get("wasnt")):
        out.append(tc._faint("No recorded fact is about them or anyone they have met."))
    notes = _notes_line(panel, name, chapter)
    if not res.get("facts") and not notes:
        out.append(tc._faint("No note of yours names them yet."))
    out += notes
    items = res.get("items") or []
    for i in p.get("speaks") or []:
        if not (0 <= i < len(items)):
            continue
        it = items[i]
        line = ("Speaks of it: " + tc._go(res, f"{i}:q", it.get("quote", "")) + " — "
                + e(wk.speaks_line(name, _fact(res, it.get("fi"))))
                + _meant(panel, res, f"s{i}"))
        said = _noted(panel, res, i)
        line += " · " + (tc._faint("noted in story memory") if said else
                         _note_link(res, n, i))
        out.append(line)
    return out


def _model_person(panel: Any, res: Dict[str, Any], n: int, p: Dict[str, Any],
                  chapter: Any) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    items = res.get("items") or []
    name = p.get("name", "")
    out = [f"<b>{e(name)}</b>"]

    def go(i: Any) -> str:
        if not isinstance(i, int) or not (0 <= i < len(items)):
            return ""
        return " " + tc._go(res, f"{i}:q", items[i].get("quote", ""))

    knows = []
    for k in p.get("knows") or []:
        words = e(_fact(res, k.get("fi")).get("text") or k.get("fact", ""))
        words += go(k.get("item")) if k.get("item", -1) >= 0 else faint(" (from before)")
        knows.append(words)
    if knows:
        out.append(_listed("Knows", knows))
    doesnt = []
    for d in p.get("doesnt") or []:
        words = _fact_words(res, d.get("fi")) or e(d.get("fact", ""))
        if d.get("why"):
            words += faint(f" — {e(d['why'])}")
        doesnt.append(words)
    if doesnt:
        out.append(_listed("Doesn't know", doesnt))
    plain, about = [], {}
    for a in p.get("assumes") or []:
        words = e(a.get("belief", "")) + go(a.get("item"))
        if a.get("truth") == pk13.FALSE:
            where = _fact(res, a.get("fi")).get("label")
            words += faint(f" — {FALSE_WORDS}" + (f" ({e(where)})" if where else ""))
        elif a.get("truth") == pk13.OPEN:
            words += faint(f" — {OPEN_WORDS}")
        if a.get("about"):
            about.setdefault(a["about"], []).append(words)
        else:
            plain.append(words)
    if plain:
        out.append(faint("Assumes: ") + " · ".join(plain))
    for who, said in about.items():
        out.append(faint(f"Assumes, about {e(who)}: ") + " · ".join(said))
    for t in p.get("too_soon") or []:
        i = t.get("item", -1)
        if not (isinstance(i, int) and 0 <= i < len(items)):
            continue
        line = ("<b>Too soon</b>: " + tc._go(res, f"{i}:q", items[i].get("quote", ""))
                + (f" — {e(t['what'])}" if t.get("what") else "") + faint(" (the model's note)")
                + _meant(panel, res, f"t{i}"))
        said = _noted(panel, res, i)
        line += " · " + (faint("noted in story memory") if said else _note_link(res, n, i))
        out.append(line)
    out += _notes_line(panel, name, chapter)
    return out


def lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    project = _project(panel)
    chapter = _chapter(panel, res)
    out = [faint(e(wk.whole_line(project)))]
    by = res.get("by")
    if by == ct.MODEL and chapter is not None:
        ce = _ce(panel)
        try:
            if wk.is_stale(project, res, chapter, ce.editor.toPlainText()):
                out.append(faint("The facts or your notes have changed since this was read."))
        except Exception as ex:
            print(f"[knows] {ex}")
    if res.get("none_facts"):
        out.append(e(wk.NO_FACTS))
    people = res.get("people") or []
    for n, p in enumerate(people):
        out += (_model_person if by == ct.MODEL else _plain_person)(panel, res, n, p, chapter)
    for name in res.get("not_read") or []:
        out.append(f"<b>{e(name)}</b>: " + faint("not read"))
    irony = res.get("irony") or []
    if irony:
        out.append(faint("What the reader knows and they don't:"))
        for r in irony:
            out.append(f"&nbsp;&nbsp;<b>{e(r.get('name'))}</b>: {e(r.get('what'))}")
    if res.get("unmatched"):
        k = res["unmatched"]
        out.append(faint(f"{k} dropped: not one of the facts, and no words quoted"))
    out.append(_note_link(res, -1))
    if by != ct.MODEL:
        out.append(faint(e(wk.SCAN_CANNOT)))
        if by == ct.SCAN:
            out.append(faint(e(ct.SCAN_LINE + (f" ({res['figure']})" if res.get("figure")
                                                 else ""))))
        elif res.get("scan") == "off" and res.get("figure"):
            out.append(faint(e(wk.NOT_SHOWN.format(figure=res["figure"]))))
    return out


# ── ＋ Note who knows… ────────────────────────────────────────────────

def ask_line(parent: Any, prefill: str = "") -> Optional[str]:
    """The writer's line, in a one-line box (None when cancelled)."""
    from PyQt6.QtWidgets import QInputDialog
    text, ok = QInputDialog.getText(parent, "Note who knows",
                                    "A line for story memory (every model tool reads it):",
                                    text=prefill)
    return text.strip() if ok and text.strip() else None


def _prefill(res: Dict[str, Any], person: int, item: int) -> str:
    people = res.get("people") or []
    if not (0 <= person < len(people)):
        return ""
    name = people[person].get("name", "")
    items = res.get("items") or []
    if 0 <= item < len(items) and items[item].get("field") == "speaks":
        fact = _fact(res, items[item].get("fi")).get("text", "")
        return f"{name} was told: {fact}" if fact else f"{name} was told "
    return f"{name} was told " if name else ""


def on_link(panel: Any, what: str, parts: List[str], res: Dict[str, Any]) -> None:
    """``knowsnote:<card>:<person>:<item>``: ＋ Note who knows…."""
    if what != "knowsnote":
        return
    try:
        person = int(parts[2]) if len(parts) > 2 else -1
        item = int(parts[3]) if len(parts) > 3 else -1
    except ValueError:
        person, item = -1, -1
    note(panel, res, person, item)


def note(panel: Any, res: Dict[str, Any], person: int = -1, item: int = -1,
         line: Optional[str] = None) -> bool:
    """Ask for the line (unless given) and keep it in story memory."""
    tc = _tc()
    ce = _ce(panel)
    project = _project(panel)
    if project is None:
        return False
    if line is None:
        line = ask_line(ce, _prefill(res, person, item))
    if not line:
        return False
    entry = wk.note_who_knows(project, line)
    if entry is None:
        panel._tests_said[(res["_id"], "status")] = "Story memory already has a line like that."
        tc.draw(panel)
        return False
    if item >= 0:
        panel._tests_said[(res["_id"], f"note{item}")] = "noted"
    panel._tests_said[(res["_id"], "status")] = f"Kept in story memory: “{entry.text}”"
    try:
        panel.refresh_memory()                   # the Companion's Story memory list
        panel.memory_changed.emit()              # the project has unsaved changes
    except Exception as ex:
        print(f"[knows] {ex}")
    tc.draw(panel)
    return True

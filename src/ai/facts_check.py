"""Check against the facts (piece C.14; tests_tab.md T1 to T11; prompt 16 in
``prompts_facts``).

Asked for by the writer (28 Nov 2026), one of the eight. The book check
reads each chapter against the facts before it, with a model, when the book
is checked; this is the quick form while writing: **this passage** (the
highlight, or the scene at the cursor), against what is already established.

* **The facts** (``earlier_facts``): the style sheet's facts (the story
  ledger) from the chapters **before** this one, never this one or a later
  one, through C.9's ``who_knows.facts_up_to`` (in a later book of a series
  the earlier books' first, G.16); and the **character pages** of the people
  named in the passage (``page_facts``: their Physical description, a
  sentence each; never the Backstory, the notes or the secret).
* **From the book check** (``book_check``): when the chapter's stored
  Continuity result was made by a model from the chapter as it is now,
  against the facts as they are now (``Ledger.is_current``), its findings in
  these words are shown, "from the book check", with no new call.
* **The scans, without a model** (T1, T6):
  - **Touches a fact** (``touches``): a sentence that names a fact's subject
    (or follows a sentence naming them, in the same paragraph) and shares its
    words (``spoiler_guard.fact_words``; a thing named, "the grey mare", is
    enough, a person needs another of the fact's words), set beside the fact
    and its quote:
    "touches a fact: check it". It finds where to look; it does not say the
    two differ.
  - **Differs from their page** (``page_differs``): a colour of the eyes,
    hair, beard, brows or skin, or an age or height, said of a character that
    is not the one on their page ("grey eyes" beside "green eyes"); a note,
    Right · Not right · Meant, counted under "scan".
  Each is shown only at two in five on the marked passages (T6).
* **With a model** (``model_facts``, prompt 16): each AGAINST with the
  passage's words and the fact's own quote; NEW lines listed as "this
  passage establishes", **never written to the style sheet** (the book check
  does that when it reads the chapter).
* **Stored**: a model's reading as C.1's (kind ``"facts"``, with the facts'
  fingerprint, ``facts_fp``); nothing else. The ledger is not written.

Nothing here changes the text (rule 5). Hidden in a true story with the other
character tests: its facts are claims and sources (F.8's report). No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import prompts_facts as pf

FACTS = "facts"
TOUCH_SHOWN = 8                  # touches shown; the rest counted
SCAN_CANNOT = ("Whether these really differ, and what this passage establishes: a model reads "
               "this.")
NO_FACTS = ("No facts are recorded yet: the book check records them when it reads each "
            "{chapter} with a model. Compared with the character pages only.")
NOT_SHOWN = "{what}: the scan is not shown ({figure})."


def chapter_word(project: Any) -> str:
    from src.ai import who_knows
    return who_knows.chapter_word(project)


# ── The facts ──────────────────────────────────────────────────────────

def earlier_facts(project: Any, chapter: Any, text: Optional[str] = None) -> List[Dict[str, Any]]:
    """The style sheet's facts from the chapters before ``chapter`` (C.9's
    ``facts_up_to`` without this chapter's own), in reading order."""
    from src.ai import who_knows
    return [f for f in who_knows.facts_up_to(project, chapter, text) if not f.get("here")]


def page_facts(characters: Sequence[Any]) -> List[Dict[str, Any]]:
    """The pages of the people named here: their Physical description, a
    sentence each. Not the Backstory (it can tell what a reader learns only
    later; checklist section 3 asks), never the secret or the notes."""
    out = []
    for c in characters:
        desc = (getattr(c, "physical_description", "") or "").strip()
        for said in cp._sentences_of(desc):
            text = said if said.lower().startswith(c.name.lower()) else f"{c.name}: {said}"
            out.append({"subject": c.name, "fact": said, "text": text,
                        "label": pf.PAGE, "page": True, "quote": "", "chapter_id": "",
                        "start": -1})
    return out


def _slim(f: Dict[str, Any]) -> Dict[str, Any]:
    out = {k: f.get(k) for k in ("subject", "fact", "text", "label", "chapter_id", "start")}
    out["quote"] = str(f.get("quote", ""))[:240]
    if f.get("page"):
        out["page"] = True
    if f.get("timeline"):
        out["timeline"] = True
    return out


def fingerprint(facts: Sequence[Dict[str, Any]]) -> str:
    lines = [pf.fact_line(n, f) for n, f in enumerate(facts, 1)]
    return cp.fingerprint("\n".join(lines)) if lines else ""


# ── Who a sentence is about ────────────────────────────────────────────

def _sentences(text: str) -> List[Tuple[int, int]]:
    from src.utils import pair_checks as pc
    out = []
    for a, b in pc.sentences(text or ""):
        seg = text[a:b]
        lead = len(seg) - len(seg.lstrip())
        out.append((a + lead, a + len(seg.rstrip())))
    return [(a, b) for a, b in out if b > a]


def _names_rx(names: Sequence[str]):
    index = cp.name_index(names)
    if not index:
        return None, {}
    alts = "|".join(sorted((re.escape(v) for v in index), key=len, reverse=True))
    return re.compile(rf"\b({alts})\b"), index


def attributed(text: str, names: Sequence[str]) -> List[Dict[str, Any]]:
    """Each sentence with the characters it names (``named``: [(name,
    offset)]) and those it is about (``about``): the ones it names, or, when
    it names none, the last one named earlier in the same paragraph (a
    "she" or "his" that follows them)."""
    rx, index = _names_rx(names)
    out = []
    last = ""
    para_end = -1
    for a, b in _sentences(text):
        if a > para_end:                          # a new paragraph: nothing carried
            last = ""
            nl = text.find("\n", a)
            para_end = len(text) if nl < 0 else nl
        named = [(index[m.group(1)], a + m.start()) for m in rx.finditer(text[a:b])] \
            if rx is not None else []
        about = list(dict.fromkeys(n for n, _o in named)) or ([last] if last else [])
        if named:
            last = named[-1][0]
        out.append({"start": a, "end": b, "named": named, "about": about})
    return out


# ── The scan: touches a fact ───────────────────────────────────────────

def _content(text: str) -> Set[str]:
    from src.ai import spoiler_guard
    return set(spoiler_guard._content(text))


def touches(text: str, facts: Sequence[Dict[str, Any]], names: Sequence[str]) -> List[Dict[str, Any]]:
    """Sentences of ``text`` that name a fact's subject (or are about them)
    and share its words: for each fact the sentence sharing the most (the
    first on a tie), in the order they come. {fi, start, end, quote,
    shared}; offsets in ``text``."""
    from src.ai import spoiler_guard
    rows = attributed(text, names)
    for r in rows:
        r["words"] = _content(text[r["start"]:r["end"]])
    index = cp.name_index(names)
    out = []
    for fi, f in enumerate(facts):
        if f.get("timeline") or f.get("page"):
            continue
        subject, said, quote = spoiler_guard.fact_words(f)
        if not subject:
            continue
        other = (said | quote) - subject
        raw = str(f.get("subject", "")).strip()
        person = index.get(raw) or next((index[w] for w in raw.split() if w in index), "")
        best, score = None, 0
        for r in rows:
            names_it = subject <= r["words"] or (person and person in r["about"])
            if not names_it:
                continue
            # A person named is common: their fact's other words are needed too.
            # A thing named ("the grey mare", "the cellar key") is itself the place
            # to look.
            shared = len(other & r["words"]) + (0 if person else 1)
            if shared > score:
                best, score = r, shared
        if best is not None:
            out.append({"fi": fi, "start": best["start"], "end": best["end"],
                        "quote": text[best["start"]:best["end"]], "shared": score})
    out.sort(key=lambda t: (t["start"], t["fi"]))
    return out


# ── The scan: differs from their page ──────────────────────────────────

# Colours a page gives the eyes, hair, beard, brows or skin, and the words
# that tell the same one (grey and gray; blond, fair and golden).
_COLOURS = {"black": "black", "white": "white", "grey": "grey", "gray": "grey",
            "silver": "grey", "green": "green", "blue": "blue", "brown": "brown",
            "chestnut": "brown", "hazel": "hazel", "amber": "amber", "red": "red",
            "auburn": "red", "ginger": "red", "copper": "red", "blond": "blond",
            "blonde": "blond", "fair": "blond", "golden": "blond", "gold": "blond",
            "flaxen": "blond", "yellow": "blond", "violet": "violet", "pale": "pale",
            "dark": "", "olive": "olive", "freckled": ""}
# Colours that are near enough not to be told as different.
_NEAR = [{"grey", "white"}, {"hazel", "brown"}, {"hazel", "green"}, {"hazel", "amber"},
         {"amber", "brown"}, {"blond", "white"}, {"pale", "white"}]
_FEATURES = {"eyes": "eyes", "eye": "eyes", "hair": "hair", "curls": "hair", "locks": "hair",
             "beard": "beard", "moustache": "moustache", "mustache": "moustache",
             "eyebrows": "brows", "brows": "brows", "skin": "skin"}
_HYPHEN = {"eyed": "eyes", "haired": "hair", "bearded": "beard", "skinned": "skin"}
_LINKS = {"was", "were", "is", "are", "had", "have", "has", "turned", "gone", "grown", "went",
          "looked", "seemed", "of", "a", "so", "very", "quite", "as", "bright", "deep", "pale",
          "light", "dark"}
_WORD = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)*")


def _colour(word: str) -> str:
    return _COLOURS.get(word.lower(), "")


def colours(text: str) -> List[Tuple[str, str, int, int]]:
    """(feature, colour, start, end) said in ``text``: "green eyes", "eyes
    were grey", "red-haired"."""
    out = []
    for a, b in _sentences(text):
        toks = [(m.group(0).lower(), a + m.start(), a + m.end())
                for m in _WORD.finditer(text[a:b])]
        for i, (w, s, e) in enumerate(toks):
            if "-" in w:
                head, _, tail = w.rpartition("-")
                if tail in _HYPHEN and _colour(head.split("-")[-1]):
                    out.append((_HYPHEN[tail], _colour(head.split("-")[-1]), s, e))
                continue
            c = _colour(w)
            if not c:
                continue
            feat = None
            for j in range(i + 1, min(i + 4, len(toks))):          # "green flecked eyes"
                if toks[j][0] in _FEATURES:
                    feat = (_FEATURES[toks[j][0]], toks[j][2])
                    break
                if _colour(toks[j][0]) or toks[j][0] in ("and", "with", "but"):
                    break
            if feat is None:                                       # "eyes were grey"
                for j in range(i - 1, max(-1, i - 4), -1):
                    if toks[j][0] in _FEATURES:
                        feat = (_FEATURES[toks[j][0]], -1)
                        s = toks[j][1]
                        break
                    if toks[j][0] not in _LINKS:
                        break
            if feat is not None:
                out.append((feat[0], c, s, feat[1] if feat[1] > 0 else e))
    return out


def _number(word: str) -> Optional[int]:
    from src.utils import pair_checks as pc
    w = word.lower()
    if w.isdigit():
        return int(w)
    if "-" in w:
        parts = [pc._UNITS.get(p) for p in w.split("-")]
        if all(p is not None for p in parts) and len(parts) == 2 and parts[0] >= 20:
            return parts[0] + parts[1]
    return pc._UNITS.get(w) if w != "dozen" else None


_NUM = r"(\d{1,3}|[a-z]+(?:-[a-z]+)?)"
_AGE = [re.compile(rf"\b{_NUM}[\s-]+years?[\s-]+old\b", re.I),
        re.compile(rf"\baged?\s+{_NUM}\b", re.I)]
_HEIGHT = [re.compile(rf"\b{_NUM}\s+(?:feet|foot)(?:\s+(\w+))?\s+tall\b", re.I),
           re.compile(rf"\b{_NUM}[\s-]+(?:feet|foot)\b", re.I)]


def numbers(text: str) -> List[Tuple[str, int, int, int]]:
    """(``"age"`` or ``"height"``, the number, start, end): "thirty-four
    years old", "aged 34", "six feet tall"."""
    out, taken = [], []
    for what, patterns in (("age", _AGE), ("height", _HEIGHT)):
        for rx in patterns:
            for m in rx.finditer(text or ""):
                n = _number(m.group(1))
                if n is None or any(a < m.end() and m.start() < b for a, b in taken):
                    continue
                taken.append((m.start(), m.end()))
                out.append((what, n, m.start(), m.end()))
    out.sort(key=lambda t: t[2])
    return out


def page_of(character: Any) -> Dict[str, Set[Any]]:
    """{feature: the colours (or numbers) their Physical description gives}."""
    desc = (getattr(character, "physical_description", "") or "").strip()
    out: Dict[str, Set[Any]] = {}
    for feat, c, _s, _e in colours(desc):
        out.setdefault(feat, set()).add(c)
    for what, n, _s, _e in numbers(desc):
        out.setdefault(what, set()).add(n)
    return out


def _alike(a: Any, b: Any) -> bool:
    if a == b:
        return True
    return isinstance(a, str) and isinstance(b, str) and {a, b} in _NEAR


def page_words(feature: str, values: Sequence[Any]) -> str:
    """"green eyes", "aged 34", "6 feet tall"."""
    vals = sorted(str(v) for v in values)
    said = " or ".join(vals)
    if feature == "age":
        return f"aged {said}"
    if feature == "height":
        return f"{said} feet tall"
    return f"{said} {feature}"


def page_differs(text: str, characters: Sequence[Any]) -> List[Dict[str, Any]]:
    """A colour or a number said of a character here that is not the one on
    their page: {name, feature, said, page, start, end, quote}; offsets in
    ``text``. Same colour (or a near one) is not a note."""
    pages = {c.name: page_of(c) for c in characters}
    pages = {n: p for n, p in pages.items() if p}
    if not pages:
        return []
    names = [c.name for c in characters]
    found = [(f, v, s, e) for f, v, s, e in colours(text)] + \
        [(f, v, s, e) for f, v, s, e in numbers(text)]
    if not found:
        return []
    rows = attributed(text, names)
    out = []
    seen = set()
    for feat, value, s, e in sorted(found, key=lambda t: t[2]):
        row = next((r for r in rows if r["start"] <= s < r["end"]), None)
        if row is None:
            continue
        before = [n for n, at in row["named"] if at <= s]
        owner = before[-1] if before else (row["named"][0][0] if row["named"]
                                           else (row["about"][0] if row["about"] else ""))
        page = pages.get(owner, {}).get(feat)
        if not page or any(_alike(value, p) for p in page):
            continue
        key = (owner, feat, value)
        if key in seen:
            continue
        seen.add(key)
        out.append({"name": owner, "feature": feat, "said": value, "page": sorted(page, key=str),
                    "start": s, "end": e, "quote": text[s:e]})
    return out


def differs_line(item: Dict[str, Any]) -> str:
    """"Mara's eyes: “grey” here; their page says green eyes."."""
    feat = item.get("feature", "")
    name = item.get("name", "")
    said = item.get("said")
    what = {"age": "age", "height": "height"}.get(feat, feat)
    return (f"{name}'s {what}: “{said}” here; their page says "
            f"{page_words(feat, item.get('page') or [])}.")


# ── From the book check (no call) ──────────────────────────────────────

def book_check(project: Any, passage: cp.Passage, chapter: Any,
               text: str) -> Optional[Dict[str, Any]]:
    """The chapter's stored Continuity result when a model made it from the
    chapter as it is now (``text``, the editor's) against the facts as they
    are now: {model, items: [{quote, start, end, reason}] in these words}.
    None otherwise."""
    cid = getattr(chapter, "id", "") or ""
    if project is None or not cid or not text:
        return None
    a, b = passage.start, passage.end
    if not (0 <= a <= b <= len(text)) or text[a:b] != passage.text:
        return None
    try:
        from src.ai import story_ledger
        from src.ai.readiness import Status, text_hash
        from src.data import readiness_state as rs
        scope, _ch = project.find_chapter_with_scope(cid)
        entry = rs.stored_chapter(project, scope, cid)
        t_hash = text_hash(text)
        if entry.get("text_hash") != t_hash:
            return None
        result = (entry.get("results") or {}).get("continuity")
        if not isinstance(result, dict) or not str(result.get("tier", "")).startswith("model"):
            return None
        if result.get("status") in (Status.COULD_NOT_CHECK, Status.NEEDS_MODEL):
            return None
        if not story_ledger.for_project(project, scope).is_current(chapter, text, t_hash):
            return None
        dismissed = rs.dismissed_keys(project)
    except Exception as e:
        print(f"[facts] the book check not read: {e}")
        return None
    items = []
    for it in result.get("items") or []:
        if not isinstance(it, dict) or it.get("key", "") in dismissed:
            continue
        s, e = it.get("start", -1), it.get("end", -1)
        if not (isinstance(s, int) and isinstance(e, int) and a <= s < b):
            continue
        quote = str(it.get("text", ""))
        if cp.find_quote(text[s:max(e, s + len(quote))], quote) is None:
            continue
        items.append({"quote": quote, "start": s, "end": e, "reason": str(it.get("reason", ""))})
    model = str(result.get("tier", ""))[len("model:"):].strip() or "the book check"
    return {"model": model, "short": ct.short_name(model), "items": items}


def from_book_check(project: Any, passage: cp.Passage, chapter: Any,
                    text: str) -> Optional[Dict[str, Any]]:
    """With a model chosen: the book check's current findings as the card,
    with no new call (not stored again). None when there are none to use."""
    book = book_check(project, passage, chapter, text)
    if book is None:
        return None
    chars = cp.named_in(passage.text, ct.characters(project))
    facts = [_slim(f) for f in earlier_facts(project, chapter, text) + page_facts(chars)]
    items = [dict(it, field="book") for it in book["items"]]
    return ct.result(FACTS, ct.MODEL, passage, chapter, model=book["model"], items=items,
                     facts=facts, from_book_check=True)


# ── Without a model (T1) ───────────────────────────────────────────────

def plain_facts(project: Any, passage: cp.Passage, chapter: Any = None, notice: str = "",
                text: str = "") -> Dict[str, Any]:
    """The scans (each when it has earned its place, T6), the facts they
    were set beside, and the book check's current findings; never empty."""
    text = text or passage.text
    people = ct.characters(project)
    chars = cp.named_in(passage.text, people)
    earlier = earlier_facts(project, chapter, text)
    pages = page_facts(chars)
    facts = earlier + pages
    items: List[Dict[str, Any]] = []
    touch_on, page_on = pf.touch_scan_meets(), pf.page_scan_meets()
    more_touches = 0
    if touch_on and earlier:
        got = touches(passage.text, facts, [c.name for c in people])
        more_touches = max(0, len(got) - TOUCH_SHOWN)
        for t in got[:TOUCH_SHOWN]:
            items.append({"field": "touch", "fi": t["fi"], "quote": t["quote"],
                          "start": passage.start + t["start"], "end": passage.start + t["end"]})
    if page_on and chars:
        for d in page_differs(passage.text, chars):
            items.append(dict(d, field="page", start=passage.start + d["start"],
                              end=passage.start + d["end"]))
    scan = touch_on or page_on
    book = book_check(project, passage, chapter, text) if chapter is not None else None
    more: Dict[str, Any] = {}
    if not earlier:
        more["none_facts"] = True
    if book is not None:
        items += [dict(it, field="book") for it in book["items"]]     # last: Go to reaches them
        more["book"] = {k: book[k] for k in ("model", "short")}
    return ct.result(FACTS, ct.SCAN if scan else ct.NOTES_BY, passage, chapter, notice=notice,
                     items=items, facts=[_slim(f) for f in facts],
                     pages=[c.name for c in chars if page_of(c)],
                     touch="on" if touch_on else "off", page="on" if page_on else "off",
                     more_touches=more_touches,
                     figure="; ".join([pf.touch_scan_figure(), pf.page_scan_figure()]), **more)


# ── With a model ───────────────────────────────────────────────────────

def chosen(facts: Sequence[Dict[str, Any]], passage_text: str, names: Sequence[str],
           compact: bool) -> List[int]:
    """The facts sent (30, or 12 compact): those whose subject is named in
    the passage first (the latest when there are more), then the latest
    others; in the order given (reading order, the pages last)."""
    limit = pf.FACTS_COMPACT if compact else pf.FACTS_FULL
    words = _content(passage_text)
    rx, index = _names_rx(names)
    here = {index[m.group(1)] for m in rx.finditer(passage_text or "")} if rx is not None else set()
    named, rest = [], []
    for i, f in enumerate(facts):
        raw = str(f.get("subject", "")).strip()
        subject = _content(raw)
        person = index.get(raw) or next((index[w] for w in raw.split() if w in index), "")
        hit = f.get("page") or (subject and subject <= words) or (person and person in here)
        (named if hit else rest).append(i)
    keep = named[-limit:]
    if len(keep) < limit:
        keep += rest[-(limit - len(keep)):] if limit > len(keep) else []
    return sorted(keep)


def ask(llm: Any, passage: cp.Passage, facts: Sequence[Dict[str, Any]], names: Sequence[str],
        compact: bool, earlier: str = "") -> Dict[str, Any]:
    """Prompt 16 on a passage, given its facts (the app's and the scorer's):
    the parsed answer, each AGAINST's fact as an index into ``facts``.
    Raises ``cp.Unreadable``."""
    keep = chosen(facts, passage.text, names, compact)
    system, user = pf.facts_prompt([facts[i] for i in keep], passage.numbered(), compact,
                                   earlier=earlier if compact else "")
    got = pf.parse_facts(ct._ask(llm, FACTS, system, user), passage, len(keep), compact)
    for a in got["against"]:
        a["fi"] = keep[a["fn"]]
    got["facts"], got["keep"] = list(facts), keep
    return got


def read(llm: Any, project: Any, passage: cp.Passage, chapter: Any, text: str,
         compact: bool) -> Dict[str, Any]:
    """Prompt 16 on a passage of the project: the facts gathered, then
    ``ask``. Raises ``cp.Unreadable``."""
    people = ct.characters(project)
    chars = cp.named_in(passage.text, people)
    facts = earlier_facts(project, chapter, text) + page_facts(chars)
    block = cp.earlier_reading(project, chapter, text or passage.text, FACTS) if compact \
        else ""                                   # L.5
    return ask(llm, passage, facts, [c.name for c in people], compact, earlier=block)


def model_facts(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                text: str = "") -> Dict[str, Any]:
    """Prompt 16 on the highlight or the scene. Raises ``cp.Unreadable`` (and
    whatever the model raises)."""
    text = text or passage.text
    compact = ct.is_compact(llm)
    got = read(llm, project, passage, chapter, text, compact)
    items: List[Dict[str, Any]] = []
    for a in got["against"]:
        items.append({"field": "against", "fi": a["fi"], "quote": a["quote"],
                      "start": passage.start + a["start"], "end": passage.start + a["end"],
                      "what": a["what"]})
    for n in got["new"]:
        items.append({"field": "new", "subject": n["subject"], "fact": n["fact"],
                      "quote": n["quote"],
                      "start": passage.start + n["start"] if n["start"] >= 0 else -1,
                      "end": passage.start + n["end"] if n["start"] >= 0 else -1})
    facts = got["facts"]
    more: Dict[str, Any] = {}
    if not any(not f.get("page") for f in facts):
        more["none_facts"] = True
    return ct.result(FACTS, ct.MODEL, passage, chapter, model=ct.model_name(llm), items=items,
                     facts=[_slim(f) for f in facts], sent=got["keep"],
                     facts_fp=fingerprint(facts), none=got["none"], compact=compact,
                     dropped=got["dropped"], unmatched=got["unmatched"], **more)


def is_stale(project: Any, res: Dict[str, Any], chapter: Any, text: str) -> bool:
    """A model's reading made from other facts (or pages) than there are now."""
    if res.get("by") != ct.MODEL or "facts_fp" not in res or chapter is None:
        return False
    a, b = res.get("start", -1), res.get("end", -1)
    if not (isinstance(a, int) and isinstance(b, int) and 0 <= a <= b <= len(text or "")):
        return False
    chars = cp.named_in(text[a:b], ct.characters(project))
    facts = earlier_facts(project, chapter, text) + page_facts(chars)
    return fingerprint(facts) != res.get("facts_fp")

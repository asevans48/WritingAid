"""Setups and payoffs, on a passage (piece C.18; tests_tab.md T1 to T11;
prompt 20 in ``prompts_setups``).

Asked for by the writer (28 Nov 2026), the last of the eight. The book check
asks of the whole book which setups are never paid off
(``readiness_checks.editor.loose_threads``, from each chapter digest's
``setups`` and ``payoffs``); this asks the smaller question while writing a
scene: what am I setting up here, what am I paying off, and does the rest of
the manuscript come back to it? It is the book check's own tools asked about
a passage (tests_tab.md, *The four the book check already does*): no second
copy of a scan or a list, nothing counted toward readiness.

* **The scan** (``scan``, no model), over the manuscript's text: each named
  thing in the passage (a name capitalised inside a sentence, or a thing the
  passage names after "the", "a", "her" … twice or more) that no other
  chapter mentions (**only here**), that an earlier chapter mentions first
  (**returns here**), or that a later chapter mentions again (**comes back
  later**). Names and things, not questions or threats. Each part is shown
  only at two in five on the marked manuscripts (T6).
* **The book check's reading**: the setups and payoffs the chapter's digest
  recorded inside these words, when the digest was made from the chapter as
  it is now (``from_digest``); shown "from the book check", read, never made
  or written.
* **With a model** (``model_setups``, prompt 20): given the passage and the
  earlier setups the book check recorded and has not seen paid off
  (``earlier_setups``; never a later chapter), what the passage sets up and
  which earlier setups it pays off.
* **Then the app, not the model, looks ahead** (``look_ahead``): each new
  setup's distinctive words in the later chapters' stored readings and text:
  "returns in chapter 9", or "not returned to in what has been read" (put as
  a question, with Right · Not right · Meant).
* **A series of a spoken or nonfiction kind**: G.18's promise phrases
  ("more on that later"): the earlier parts' promises this passage returns
  to, and the ones made here, looked ahead the same way.
* **Stored**: a model's reading as C.1's (kind ``"setups"``); a scan
  nothing; the chapter digests are never written. Later chapters and the
  book check's own reading ride under ``_ahead`` and ``_book``, never kept.

Earlier and later follow the book order of a series (G.16) and the publish
dates where both parts have one (G.18). Nothing here changes the text
(rule 5) or counts toward readiness. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import callbacks as cb
from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import prompts_setups as ps

SETUPS = "setups"
TITLE = "Setups and payoffs"
MAX_THINGS = 12                  # named things listed by the scan
THING_TIMES = 2                  # a thing the passage names this often, or more
SCAN_CANNOT = ("What this sets up (a question, a threat, a promise, a secret) and what it "
               "pays off: a model reads this.")
NOT_RETURNED = "not returned to in what has been read"

# "the brass key", "her locket": a thing named after one of these.
_DET = r"(?i:the|a|an|his|her|their|my|its|our|your|this|that)"
_THING = re.compile(rf"(?<![\w'’]){_DET}\s+([a-z][a-z'’-]+)(?:\s+([a-z][a-z'’-]+))?\b")
# Words that follow "the" and are not a thing anyone sets up.
_PLAIN = set("""man woman men women boy girl people person child children someone others rest
hand hands eye eyes face head arm arms leg legs foot feet mouth lips hair shoulder shoulders
voice breath back neck heart skin finger fingers knee knees
door room floor wall walls side way time day days night nights morning evening afternoon
moment moments minute minutes hour hours year years week weeks month months
thing things place end edge air world life word words kind sort lot bit top bottom
same other others first last next most least whole half""".split())
_VERBS = set("""said says asked was were is are am be been had has have went came stood sat ran
saw took made felt knew began did got gave held kept left put told thought found brought fell
rose lay set shook spoke struck threw wore wrote broke caught drew drove ate grew hung hid led
lit lost meant met paid read rang sang sank slept slid spun stole stuck swung tore woke won
would could should might must will can may shall does do""".split())


# ── The kind's words ───────────────────────────────────────────────────

def scope_of(project: Any, chapter: Any) -> Optional[str]:
    cid = getattr(chapter, "id", "") or ""
    try:
        scope, ch = project.find_chapter_with_scope(cid)
        if ch is not None:
            return scope
    except Exception:
        pass
    return None


def chapter_word(project: Any, scope: Optional[str] = None, plural: bool = False) -> str:
    try:
        from src.models import project_kind as pk
        with pk.as_manuscript(project, scope):
            return pk.word(project, "chapter", plural)
    except Exception:
        return "chapters" if plural else "chapter"


def series_kind(project: Any, scope: Optional[str] = None) -> bool:
    """A series of a spoken or nonfiction kind (a Video series, Podcast,
    Editorial series or Journalism manuscript): G.18's promises are read."""
    return project is not None and not cb.is_novel(project, scope)


def _masked(project: Any, scope: Optional[str], text: str) -> str:
    """What is read, at the same offsets: a script's cues, labels and
    headings blanked (``script_marks.mask``); a Novel's text as it is."""
    try:
        from src.data import script_marks
        from src.models import project_kind as pk
        with pk.as_manuscript(project, scope):
            return script_marks.mask(project, text or "")
    except Exception:
        return text or ""


# ── Earlier and later parts ────────────────────────────────────────────

def _chapters_of(project: Any, scope: Optional[str]) -> List[Any]:
    try:
        ms = project.get_manuscript_for(scope)
        return list(getattr(ms, "chapters", None) or [])
    except Exception:
        return []


def _part(project: Any, scope: Optional[str], ch: Any, number: int, here: Optional[str],
          live: Optional[str] = None) -> Dict[str, Any]:
    from src.ai import adaptation
    other = (scope or None) != (here or None)
    try:
        _label, short = cb.labels(project, scope, ch, number, other)
    except Exception:
        short = f"Chapter {number}"
    raw = live if live is not None else adaptation.text_of(project, ch)
    return {"scope": scope, "chapter": ch, "id": getattr(ch, "id", "") or "", "number": number,
            "label": short[:1].lower() + short[1:], "raw": raw or "",
            "heard": cb.heard(project, scope, raw or "")}


def parts(project: Any, chapter: Any) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """(earlier, later) parts of this chapter, each oldest first: the books
    before it in the series' order and the chapters before it in its own
    manuscript; the chapters after it and the books after. Where this part
    and another both have a publish date, the date decides (G.18)."""
    if project is None or chapter is None:
        return [], []
    scope = scope_of(project, chapter)
    cid = getattr(chapter, "id", "") or ""
    earlier: List[Dict[str, Any]] = []
    later: List[Dict[str, Any]] = []
    for s in cb.earlier_books(project, scope):
        for i, ch in enumerate(_chapters_of(project, s), 1):
            earlier.append(_part(project, s, ch, i, scope))
    own = _chapters_of(project, scope)
    ids = [getattr(c, "id", "") for c in own]
    at = ids.index(cid) if cid in ids else len(own)
    for i, ch in enumerate(own, 1):
        if i - 1 < at:
            earlier.append(_part(project, scope, ch, i, scope))
        elif i - 1 > at:
            later.append(_part(project, scope, ch, i, scope))
    for s in cb.later_books(project, scope):
        for i, ch in enumerate(_chapters_of(project, s), 1):
            later.append(_part(project, s, ch, i, scope))
    mine = cb.date_of(project, scope, cid)[0]
    if mine is not None:                                # the dates decide
        def when(p):
            return cb.date_of(project, p["scope"], p["id"])[0]
        moved_back = [p for p in earlier if when(p) is not None and when(p) > mine]
        moved_on = [p for p in later if when(p) is not None and when(p) < mine]
        earlier = [p for p in earlier if p not in moved_back] + moved_on
        later = moved_back + [p for p in later if p not in moved_on]
    return earlier, later


def _digest(project: Any, part: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The part's chapter digest, when it was made from its words as they are
    now (read, never made)."""
    try:
        from src.ai import chapter_digest
        return chapter_digest.for_project(project, part["scope"],
                                          texts={part["id"]: part["raw"]}).get(part["chapter"],
                                                                                part["raw"])
    except Exception as e:
        print(f"[setups] a stored outline not read: {e}")
        return None


# ── Words that match ───────────────────────────────────────────────────

def _character_words(project: Any) -> Tuple[List[str], set]:
    """The names of the characters with a page (and their parts): they are
    everywhere, so they neither make a thing nor match one."""
    names: List[str] = []
    for c in ct.characters(project):
        full = " ".join(str(c.name).split())
        names.append(full)
        names += [w for w in re.findall(r"[A-Z][A-Za-z'’-]+", full) if len(w) > 2]
    keys = set()
    for n in names:
        keys |= cb.distinctive_keys(n)
    return names, keys


class Matcher:
    """Whether some words speak of a setup: a name it gives (not a
    character's), a thing it names ("a pistol": the scan's rule), or its
    distinctive words (two, or one when it has only one), in one sentence
    (G.18's ``returns``)."""

    def __init__(self, words: str, skip_names: Sequence[str] = (), skip_keys: set = frozenset()):
        lowered = {n.lower() for n in skip_names}
        self.names = [n for n in cb.names_in(" " + (words or ""))
                      if n.lower() not in lowered]
        self.nouns = list(dict.fromkeys(_base(n) for n, _a, _b in nouns_in(words or "")))
        self.keys = cb.distinctive_keys(words or "") - set(skip_keys)

    @property
    def empty(self) -> bool:
        return not (self.names or self.keys or self.nouns)

    def __call__(self, sentence: str) -> bool:
        if any(_noun_rx(n).search(sentence or "") for n in self.nouns):
            return True
        return cb.returns(sentence or "", self.names, self.keys)


def look_ahead(project: Any, words: str, later: Sequence[Dict[str, Any]]
               ) -> Dict[str, Any]:
    """Where a setup's words come back after this chapter: {"in": "chapter 9",
    "id", "by": "outline" (a later digest's payoff or setup) or "text", "quote"};
    {"none": True} when no later part says them; {"last": True} when there is
    no later part; {"cannot": True} when the words have nothing distinctive."""
    if not later:
        return {"last": True}
    names, keys = _character_words(project)
    match = Matcher(words, names, keys)
    if match.empty:
        return {"cannot": True}
    for part in later:
        d = _digest(project, part)
        for found in list((d or {}).get("payoffs", []) or []) + list((d or {}).get("setups", [])
                                                                    or []):
            if not isinstance(found, dict):
                continue
            if match(f"{found.get('what', '')}. {found.get('quote', '')}"):
                return {"in": part["label"], "id": part["id"], "by": "outline",
                        "quote": str(found.get("quote") or "")[:200],
                        "what": str(found.get("what") or "")[:160]}
        for _at, sentence in cb.sentences(part["heard"]):
            if match(sentence):
                return {"in": part["label"], "id": part["id"], "by": "text",
                        "quote": sentence[:200]}
    return {"none": True}


def ahead_words(ahead: Optional[Dict[str, Any]], project: Any = None,
                scope: Optional[str] = None) -> str:
    """"returns in chapter 9" / "not returned to in what has been read"."""
    ahead = ahead or {}
    if ahead.get("in"):
        how = " (the book check's outline)" if ahead.get("by") == "outline" else ""
        return f"returns in {ahead['in']}{how}"
    if ahead.get("last"):
        return f"nothing after this {chapter_word(project, scope)} yet"
    if ahead.get("cannot"):
        return "nothing distinctive in its words to look for"
    return NOT_RETURNED


def open_question(ahead: Optional[Dict[str, Any]]) -> bool:
    """A setup not returned to: put as a question (Right · Not right · Meant)."""
    return bool((ahead or {}).get("none"))


# ── The scan ───────────────────────────────────────────────────────────

def _key(word: str) -> str:
    from src.ai import plan_match
    return plan_match._key(word)


def _plain_word(w: str) -> bool:
    """A word after "the" that is not a thing (a stop word, a body part, a
    time, a verb)."""
    low = w.lower().replace("’", "'").strip("'-")
    if len(low) < 3 or low in cb._STOP or low in _PLAIN or low in _VERBS:
        return True
    from src.ai import plan_match
    if low in plan_match._STOP:
        return True
    return low.endswith("ly") or (low.endswith("ed") and len(low) > 4)


def _base(noun: str) -> str:
    """"coins" → "coin" (the regex finds both); "glass" stays."""
    w = noun.lower().replace("’", "'")
    return w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w


def _noun_rx(noun: str) -> "re.Pattern[str]":
    return re.compile(r"(?<![\w'’])" + re.escape(noun) + r"(?:s|es)?(?:['’]s)?(?![\w'’])",
                      re.I)


def nouns_in(text: str) -> List[Tuple[str, int, int]]:
    """Each thing named after "the", "a", "her" …: (noun, start, end), the
    span holding the determiner and any word before the noun."""
    out = []
    for m in _THING.finditer(text or ""):
        w1, w2 = m.group(1), m.group(2)
        owner = bool(w2) and re.search(r"['’]s$", w2) is not None
        if w2 and not owner and not _plain_word(w2):  # "the brass key", "a few coins"
            if w2.lower().endswith("s") and not _plain_word(w1):
                out.append((w1, m.start(), m.end(1)))  # "the diary runs": either may be it
            out.append((w2, m.start(), m.end(2)))
        elif not _plain_word(w1):                     # "the key was", "the keeper's"
            out.append((w1, m.start(), m.end(1)))
    return out


def things(project: Any, text: str, skip_names: Sequence[str] = ()) -> List[Dict[str, Any]]:
    """The named things in ``text`` (offsets in it), in order: {label, kind:
    "name" | "thing", word (what is looked for), start, end, count}. A name
    capitalised inside a sentence (not a character with a page); a thing
    named after "the", "a", "her" … that the text uses twice or more."""
    lowered = {n.lower() for n in skip_names}
    out: List[Dict[str, Any]] = []
    seen: set = set()
    for name in cb.names_in(text or ""):
        if name.lower() in lowered or any(w.lower() in lowered for w in name.split()):
            continue
        m = cb.alias_rx(name).search(text or "")
        if m is None or name.lower() in seen:
            continue
        seen.add(name.lower())
        out.append({"label": name, "kind": "name", "word": name, "start": m.start(),
                    "end": m.start() + len(name), "count": len(cb.alias_rx(name).findall(text))})
    nouns: Dict[str, Dict[str, Any]] = {}
    for noun, a, b in nouns_in(text):
        k = _key(noun)
        got = nouns.get(k)
        if got is None:
            nouns[k] = {"label": text[a:b], "kind": "thing", "word": _base(noun), "start": a,
                        "end": b}
        elif " " in text[a:b].split(None, 1)[-1] and " " not in got["label"].split(None, 1)[-1]:
            got["label"] = text[a:b]                  # "the brass key" over "the key"
    for k, t in nouns.items():
        t["count"] = len(_noun_rx(t["word"]).findall(text or ""))
        if t["count"] >= THING_TIMES:
            out.append(t)
    out.sort(key=lambda t: t["start"])
    return out


def _mentions(t: Dict[str, Any], heard: str) -> bool:
    if t["kind"] == "name":
        return cb.says(heard, [t["word"]])
    return bool(_noun_rx(t["word"]).search(heard or ""))


def scan_texts(text: str, earlier: Sequence[Dict[str, Any]], later: Sequence[Dict[str, Any]],
               skip_names: Sequence[str] = ()) -> List[Dict[str, Any]]:
    """The scan on words and parts (the app's and the scorer's): each named
    thing with ``part`` "only" | "returns" | "later", ``first`` (the earliest
    part that names it) and ``again`` (the nearest later one), labels."""
    out = []
    for t in things(None, text, skip_names):
        first = next((p for p in earlier if _mentions(t, p["heard"])), None)
        again = next((p for p in later if _mentions(t, p["heard"])), None)
        part = "returns" if first else "later" if again else "only"
        out.append(dict(t, part=part, first=first["label"] if first else "",
                        first_id=first["id"] if first else "",
                        again=again["label"] if again else "",
                        again_id=again["id"] if again else ""))
    return out[:MAX_THINGS]


def scan(project: Any, passage: cp.Passage, chapter: Any = None,
         split: Optional[Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]] = None
         ) -> List[Dict[str, Any]]:
    """The scan on the passage, over the manuscript's other parts (offsets in
    the passage)."""
    scope = scope_of(project, chapter) if chapter is not None else None
    earlier, later = split if split is not None else parts(project, chapter)
    names, _keys = _character_words(project)
    return scan_texts(_masked(project, scope, passage.text), earlier, later, names)


def part_line(item: Dict[str, Any]) -> str:
    """"only here" / "first in chapter 2" / "again in chapter 9"."""
    bits = []
    if item.get("first"):
        bits.append(f"first in {item['first']}")
    if item.get("again"):
        bits.append(f"again in {item['again']}")
    return "; ".join(bits) or "only here"


# ── The book check's reading of these words (read, never made) ─────────

def from_digest(project: Any, passage: cp.Passage, chapter: Any, text: str,
                later: Sequence[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The setups and payoffs the chapter's digest recorded inside these
    words, when it is current: {model, short, setups: [{what, quote, start,
    end (in the chapter), ahead}], payoffs: [...]}; None otherwise."""
    cid = getattr(chapter, "id", "") or ""
    if project is None or not cid or not text:
        return None
    scope = scope_of(project, chapter)
    d = _digest(project, {"scope": scope, "chapter": chapter, "id": cid, "raw": text})
    if not d:
        return None
    a, b = passage.start, passage.end
    found: Dict[str, Any] = {"model": str(d.get("model", "") or ""), "setups": [], "payoffs": []}
    found["short"] = ct.short_name(found["model"])
    for key in ("setups", "payoffs"):
        for s in d.get(key, []) or []:
            if not isinstance(s, dict):
                continue
            s0, e0 = s.get("start", -1), s.get("end", -1)
            if not (isinstance(s0, int) and isinstance(e0, int) and a <= s0 < e0 <= b):
                continue
            if cp.find_quote(text[s0:e0], str(s.get("quote") or "")) is None:
                continue
            item = {"what": str(s.get("what") or "")[:160], "quote": text[s0:e0], "start": s0,
                    "end": e0}
            if key == "setups":
                item["ahead"] = look_ahead(project, f"{item['what']}. {item['quote']}", later)
            found[key].append(item)
    return found if found["setups"] or found["payoffs"] else None


# ── The earlier setups the book check recorded ─────────────────────────

def earlier_setups(project: Any, chapter: Any, earlier: Sequence[Dict[str, Any]],
                   text: str = "") -> List[Dict[str, Any]]:
    """The setups the chapter digests before this one recorded, oldest
    first, less those a later (still earlier) digest's payoff answers; for a
    series of a spoken or nonfiction kind, the earlier parts' promises not
    returned to before this one. [{what, quote, label, number, id, promise}].
    Never a later chapter's."""
    names, keys = _character_words(project)
    digests = [(p, _digest(project, p)) for p in earlier]
    out: List[Dict[str, Any]] = []
    for i, (p, d) in enumerate(digests):
        for s in (d or {}).get("setups", []) or []:
            if not isinstance(s, dict) or not s.get("what"):
                continue
            match = Matcher(f"{s.get('what', '')}. {s.get('quote', '')}", names, keys)
            paid = not match.empty and any(
                match(f"{q.get('what', '')}. {q.get('quote', '')}")
                for _p, d2 in digests[i + 1:] for q in (d2 or {}).get("payoffs", []) or []
                if isinstance(q, dict))
            if not paid:
                out.append({"what": str(s["what"])[:160], "quote": str(s.get("quote") or "")[:200],
                            "label": p["label"], "number": p["number"], "id": p["id"],
                            "promise": False})
    scope = scope_of(project, chapter)
    if series_kind(project, scope) and chapter is not None:
        for pr in promises_before(project, chapter, text):
            out.append({"what": f"a promise: {pr['about'] or pr['sentence']}"[:160],
                        "quote": pr["sentence"][:200], "label": pr["label"],
                        "number": pr["number"], "id": pr["id"], "promise": True})
    return out


def for_prompt(earlier: Sequence[Dict[str, Any]], compact: bool) -> List[Dict[str, Any]]:
    """The nearest of them, up to the prompt's limit, in the book's order."""
    most = ps.earlier_max(compact)
    return list(earlier)[-most:] if len(earlier) > most else list(earlier)


# ── G.18's promises, for a series ──────────────────────────────────────

def promises_before(project: Any, chapter: Any, text: str) -> List[Dict[str, Any]]:
    """The earlier parts' promises (G.18's phrases) not returned to before
    this part: [{sentence, about, label, number, id, phrase}], nearest first."""
    scope = scope_of(project, chapter)
    try:
        said = cb.said_before(project, scope, chapter, text or "")
    except Exception as e:
        print(f"[setups] promises not read: {e}")
        return []
    here = [p for p in said.returned if getattr(p.returned_in, "label", "") == "this one"]
    out = []
    for p in list(said.promises) + here:
        out.append({"sentence": p.sentence, "about": p.about, "phrase": p.phrase,
                    "label": p.part.short[:1].lower() + p.part.short[1:],
                    "number": p.part.number, "id": p.part.chapter_id})
    return out


def promises(project: Any, passage: cp.Passage, chapter: Any, text: str,
             later: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """For a series: the earlier promises these words return to
    (``field`` "back") and the promises made here (``field`` "promise", with
    where they are returned to after this part). Offsets in the chapter."""
    scope = scope_of(project, chapter)
    if not series_kind(project, scope):
        return []
    heard = _masked(project, scope, passage.text)
    known = cb.known_names(project)
    out: List[Dict[str, Any]] = []
    for pr in promises_before(project, chapter, text):
        names, keys, _shown = cb.about(pr["about"] or "", pr["sentence"], known)
        if (names or keys) and cb.returns(heard, names, keys):
            out.append({"field": "back", "quote": pr["sentence"], "label": pr["label"],
                        "about": pr["about"], "id": pr["id"], "start": -1, "end": -1})
    sentences = cb.sentences(heard)
    for j, (at, sentence) in enumerate(sentences):
        m = cb.PROMISE_RE.search(sentence)
        if not m:
            continue
        before = sentences[j - 1][1] if j else ""
        names, keys, shown = cb.about(sentence, before, known)
        words = " ".join(names + shown) if (names or shown) else ""
        ahead = look_ahead(project, words, later) if words else {"cannot": True}
        out.append({"field": "promise", "quote": sentence, "phrase": m.group(0).lower(),
                    "about": ", ".join(names) or ", ".join(shown[:4]),
                    "start": passage.start + at, "end": passage.start + at + len(sentence),
                    "ahead": ahead})
    return out


# ── Without a model (T1) ───────────────────────────────────────────────

def _scan_items(project: Any, passage: cp.Passage, chapter: Any, split) -> List[Dict[str, Any]]:
    items = []
    for t in scan(project, passage, chapter, split):
        if not ps.part_meets(t["part"]):
            continue
        items.append(dict(t, field=t["part"], quote=passage.text[t["start"]:t["end"]],
                          start=passage.start + t["start"], end=passage.start + t["end"]))
    return items


def _context(project: Any, passage: cp.Passage, chapter: Any, text: str):
    split = parts(project, chapter) if chapter is not None else ([], [])
    book = from_digest(project, passage, chapter, text, split[1]) if chapter is not None \
        else None
    return split, book


def plain_setups(project: Any, passage: cp.Passage, chapter: Any = None, notice: str = "",
                 text: str = "") -> Dict[str, Any]:
    """The scan's named things (each part shown when it has earned its
    place, T6), the book check's reading of these words when current, a
    series' promises. Never empty."""
    text = text or passage.text
    split, book = _context(project, passage, chapter, text)
    on = ps.scan_meets()
    items = _scan_items(project, passage, chapter, split) if on else []
    items += promises(project, passage, chapter, text, split[1]) if chapter is not None else []
    return ct.result(SETUPS, ct.SCAN if on else ct.NOTES_BY, passage, chapter, notice=notice,
                     items=items, scan_on=on, figure=ps.scan_figure(),
                     later_parts=len(split[1]), _book=book)


def from_book_check(project: Any, passage: cp.Passage, chapter: Any,
                    text: str) -> Optional[Dict[str, Any]]:
    """With a model chosen: the book check's reading of these words as the
    card, with no new call (not stored again). None when there is none."""
    split, book = _context(project, passage, chapter, text)
    if not book:
        return None
    items = promises(project, passage, chapter, text, split[1])
    return ct.result(SETUPS, ct.MODEL, passage, chapter, model=book["model"], items=items,
                     from_book=True, later_parts=len(split[1]), _book=book)


# ── With a model ───────────────────────────────────────────────────────

def read(llm: Any, passage: cp.Passage, earlier: Sequence[Dict[str, Any]],
         compact: bool) -> Dict[str, Any]:
    """Prompt 20 on a passage (the app's and the scorer's): the parsed
    answer, offsets in the passage. ``earlier``: already cut to the limit.
    Raises ``cp.Unreadable``."""
    system, user = ps.setups_prompt(earlier, passage.numbered(), compact)
    return ps.parse_setups(ct._ask(llm, SETUPS, system, user), passage, len(earlier), compact)


def model_setups(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                 text: str = "") -> Dict[str, Any]:
    """Prompt 20 on the highlight or the scene at the cursor, then the app
    looks ahead (no second call). Raises ``cp.Unreadable`` (and whatever the
    model raises)."""
    text = text or passage.text
    compact = ct.is_compact(llm)
    split = parts(project, chapter) if chapter is not None else ([], [])
    earlier = for_prompt(earlier_setups(project, chapter, split[0], text), compact)
    got = read(llm, passage, earlier, compact)
    items = []
    for s in got["setups"]:
        items.append(dict(s, field="setup", start=passage.start + s["start"],
                          end=passage.start + s["end"],
                          ahead=look_ahead(project, s["quote"], split[1])))
    for p in got["payoffs"]:
        e = earlier[p["number"] - 1]
        items.append(dict(p, field="payoff", start=passage.start + p["start"],
                          end=passage.start + p["end"],
                          earlier={"what": e["what"], "label": e["label"], "quote": e["quote"],
                                   "id": e["id"], "promise": e["promise"]}))
    items += promises(project, passage, chapter, text, split[1]) if chapter is not None else []
    return ct.result(SETUPS, ct.MODEL, passage, chapter, model=ct.model_name(llm), items=items,
                     setup_none=got["setup_none"], payoff_none=got["payoff_none"],
                     given=len(earlier), compact=compact,
                     dropped=got["dropped"] + got["bad_number"], bad_number=got["bad_number"],
                     later_parts=len(split[1]),
                     _book=from_digest(project, passage, chapter, text, split[1])
                     if chapter is not None else None)

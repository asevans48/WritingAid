"""Who knows what, and what they assume (piece C.9; tests_tab.md T1 to T11;
prompt 13 in ``prompts_knows``).

Asked for by the writer (28 Nov 2026): "can we show assumptions for the
given chapter though? include who knows what." On the **chapter**, all of
it, whatever is highlighted; the book-wide relationship is C.10's.

* **The facts** (``facts_up_to``): the style sheet's facts (the story
  ledger, recorded as the book check reads each chapter with a model) for
  this chapter and every one before it, in reading order, never a later one
  (``character_interview.known_facts``: in a later book of a series the
  earlier books' first). For each, **who was there** (``annotate``): the
  characters named in the scene that holds its quote. This is the one place
  "the facts up to this chapter, and who was there" is worked out: C.2's
  interview narrows what a character knows with ``known_to``, and C.14
  (Check against the facts) is to call ``facts_up_to``.
* **The writer's notes** (``notes_naming``): story-memory entries that name
  a character ("Mara was told about the letter by Jonah"); an entry naming a
  later chapter is left out, so nothing gives the ending away. A note that
  says someone was told a fact (``told``) counts as their knowing it.
* **Without a model** (``plain_knows``), per character in the chapter:
  **May know** (earlier facts whose scene they were in), **Wasn't there**
  (facts about themselves, someone they have shared a scene with, or a
  thing, whose scene they weren't in), **Your notes** (read when the card is
  drawn), and **Speaks of it** (``speaks``, a scan: one of their lines here
  states a fact they weren't there for and weren't told, "Was Mara told?"),
  shown only at two in five on the benchmark (T6); its notes are counted
  under "scan". With no facts recorded: "the facts come from the book check
  with a model; your notes are below". Nothing is stored (T9).
* **With a model** (``model_knows``, prompt 13): per character Knows ·
  Doesn't know · Assumes with every quote checked, TOO SOON as a model's
  note, IRONY. Kept as C.1's readings (kind ``"knows"``), with the facts'
  and notes' fingerprint (``facts_fp``), so a reading goes stale when they
  change (``is_stale``).
* **＋ Note who knows…** (``note_who_knows``): the writer's own line into
  story memory, through ``story_memory.add`` (rule 5; nothing else is
  written).

Nothing here changes the text; a character's secret is never sent (the
cards are ``character_prompts.card_text``). No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import prompts_knows as pk13

KNOWS = "knows"
NO_FACTS = ("The facts come from the book check with a model; your notes are below.")
SCAN_CANNOT = ("What each one assumes, and who acts on something too soon: a model reads "
               "this.")
NOT_SHOWN = "Lines that speak of a fact too soon: the scan is not shown ({figure})."
SHOWN = 6                        # facts listed per character in each list; the rest counted
_NEGATIVE = re.compile(r"\b(?:doesn'?t|does not|didn'?t|did not|don'?t|do not|hasn'?t|has not|"
                       r"haven'?t|have not|never|not yet|unaware|no idea)\b", re.I)


@dataclass
class WholeChapter(cp.Passage):
    """The words Who knows what reads: the whole chapter (the card says so,
    whatever is highlighted)."""
    word: str = "chapter"

    def what(self) -> str:
        return f"the whole {self.word}"


def chapter_word(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "chapter")
    except Exception:
        return "chapter"


def whole_line(project: Any) -> str:
    return f"Reads the whole {chapter_word(project)}, whatever is highlighted."


def chapter_passage(project: Any, text: str, title: str = "") -> Optional[WholeChapter]:
    if not (text or "").strip():
        return None
    return WholeChapter(text, 0, False, title, word=chapter_word(project))


# ── Scenes and names ───────────────────────────────────────────────────

def scenes(project: Any, chapter: Any, text: str) -> List[Tuple[int, int]]:
    """The chapter's scenes as the scene outline has them (the breaks, and
    the scene markers of 7.4)."""
    from src.ai import reverse_outline as ro
    marks: List[int] = []
    cid = getattr(chapter, "id", "") or ""
    if cid and project is not None:
        try:
            from src.data import scene_marks
            marks = scene_marks.offsets(project, cid, text)
        except Exception:
            marks = []
    return ro.split_scenes(text or "", marks) or [(0, len(text or ""))]


def scene_at(spans: Sequence[Tuple[int, int]], at: int) -> int:
    """The scene (1-based) holding offset ``at``; 0 when none does."""
    return next((n for n, (a, b) in enumerate(spans, 1) if a <= at < b), 0)


def _names_regex(names: Sequence[str]):
    index = cp.name_index(names)
    if not index:
        return None, {}
    alts = "|".join(sorted((re.escape(v) for v in index), key=len, reverse=True))
    return re.compile(rf"\b({alts})\b"), index


def _named(text: str, rx, index) -> Set[str]:
    return {index[m.group(1)] for m in rx.finditer(text or "")} if rx is not None else set()


# ── The facts up to this chapter, and who was there ────────────────────

def _chapter_label(project: Any, scope: Any, ch: Any, here_scope: Any) -> Tuple[str, int]:
    """("chapter 2", 2), or ("chapter 3 of “The Pier”", 3) for an earlier book."""
    try:
        ms = project.get_manuscript_for(scope)
        n = next((i for i, c in enumerate(ms.chapters, 1) if c.id == ch.id), 0)
        from src.models import project_kind as pk
        with pk.as_manuscript(project, scope):
            word = pk.word(project, "chapter")
        label = f"{word} {n}" if n else (getattr(ch, "title", "") or word)
        if scope != here_scope:
            title = (getattr(ms, "title", "") or "").strip()
            label += f" of “{title}”" if title else ""
        return label, n
    except Exception:
        return getattr(ch, "title", "") or "", 0


def annotate(project: Any, raw: Sequence[Dict[str, Any]], chapter: Any = None,
             text: Optional[str] = None) -> List[Dict[str, Any]]:
    """The facts as this test uses them, in the order given (reading order):
    ``subject``, ``fact``, ``quote``, ``chapter_id``, ``text`` (the fact in a
    sentence), ``label`` ("chapter 2"), ``there`` (the characters named in
    the scene that holds its quote), ``here`` (in ``chapter``), ``scene``,
    ``start`` (in its chapter), ``timeline``. ``text``: ``chapter``'s words as
    the editor has them now (other chapters as stored)."""
    from src.ai import spoiler_guard, story_ledger
    from src.ai.story_read import locate
    people = ct.characters(project)
    here_id = getattr(chapter, "id", "") or ""
    try:
        here_scope = project.find_chapter_with_scope(here_id)[0] if here_id else None
    except Exception:
        here_scope = None
    seen: Dict[str, Any] = {}
    out: List[Dict[str, Any]] = []
    for f in raw:
        cid = f.get("chapter_id", "") or ""
        if cid not in seen:
            try:
                scope, ch = project.find_chapter_with_scope(cid)
            except Exception:
                scope, ch = None, None
            if ch is None:
                seen[cid] = None
            else:
                body = text if (cid == here_id and text is not None) else (ch.content or "")
                label, n = _chapter_label(project, scope, ch, here_scope)
                seen[cid] = (ch, body, scenes(project, ch, body), label, n)
        got = seen[cid]
        item = {"subject": str(f.get("subject", "")).strip(), "fact": str(f.get("fact", "")).strip(),
                "quote": str(f.get("quote", "")), "chapter_id": cid,
                "text": spoiler_guard.fact_text(f), "label": f.get("chapter", "") or "",
                "there": [], "here": bool(here_id) and cid == here_id, "scene": 0, "start": -1,
                "timeline": story_ledger.is_timeline(f)}
        if got is not None:
            ch, body, spans, label, _n = got
            item["label"] = label
            where = locate(body, item["quote"])
            if where is not None:
                n = scene_at(spans, where[0]) or 1
                a, b = spans[n - 1] if spans else (0, len(body))
                item.update(scene=n, start=where[0],
                            there=[c.name for c in cp.named_in(body[a:b], people)])
        out.append(item)
    return out


def facts_up_to(project: Any, chapter: Any, text: Optional[str] = None) -> List[Dict[str, Any]]:
    """The style sheet's facts for ``chapter`` and every chapter before it,
    in reading order (the earlier books' first), never a later one; each with
    who was there (``annotate``). [] when none is recorded."""
    if project is None or chapter is None:
        return []
    try:
        from src.ai import character_interview as ci
        scope, _ch = project.find_chapter_with_scope(chapter.id)
        raw = ci.known_facts(project, scope, chapter.id)
    except Exception as e:
        print(f"[knows] facts not read: {e}")
        return []
    return annotate(project, raw, chapter, text)


# ── The writer's notes ─────────────────────────────────────────────────

def _later_words(project: Any, chapter: Any) -> Tuple[int, List[str]]:
    """(this chapter's number, the later chapters' titles)."""
    try:
        scope, _ch = project.find_chapter_with_scope(chapter.id)
        chs = list(project.get_manuscript_for(scope).chapters)
        n = next(i for i, c in enumerate(chs, 1) if c.id == chapter.id)
        return n, [t for t in ((c.title or "").strip() for c in chs[n:]) if len(t) >= 4]
    except Exception:
        return 0, []


def _names_later(entry: str, n: int, titles: Sequence[str], word: str) -> bool:
    """An entry that names a later chapter ("the pier burns in chapter 9")."""
    low = entry.lower()
    for m in re.finditer(rf"\b(?:chapter|ch\.|{re.escape(word.lower())})\s+(\d+)\b", low):
        if n and int(m.group(1)) > n:
            return True
    return any(re.search(rf"(?<!\w){re.escape(t.lower())}(?!\w)", low) for t in titles)


def notes_naming(project: Any, names: Sequence[str], chapter: Any = None) -> List[str]:
    """The writer's story-memory entries (active ones) that name one of
    ``names``, in the order kept; an entry naming a later chapter is left
    out (only what is known by then)."""
    if project is None or not names:
        return []
    from src.ai import story_memory
    rx, index = _names_regex(names)
    if rx is None:
        return []
    n, titles = _later_words(project, chapter) if chapter is not None else (0, [])
    word = chapter_word(project)
    out = []
    for e in story_memory.entries(project):
        text = (getattr(e, "text", "") or "").strip()
        if text and rx.search(text) and not _names_later(text, n, titles, word):
            out.append(text)
    return out


def notes_for(project: Any, name: str, chapter: Any = None) -> List[str]:
    return notes_naming(project, [name], chapter)


def _content(text: str) -> Set[str]:
    from src.ai import spoiler_guard
    return set(spoiler_guard._content(text))


def told(notes: Sequence[str], name: str, fact: Dict[str, Any]) -> bool:
    """A note of the writer's says ``name`` was told ``fact``: it names them,
    does not say they don't know ("Tobin doesn't know about the schedule"),
    and states the fact or names its subject (and, for a fact about a
    person, one of its words)."""
    from src.ai import spoiler_guard
    rx, index = _names_regex([name])
    if rx is None:
        return False
    subject, said, _quote = spoiler_guard.fact_words(fact)
    said = said - subject
    person = bool(fact.get("about"))
    for note in notes:
        if not rx.search(note) or _NEGATIVE.search(note):
            continue
        words = _content(note)
        if spoiler_guard.states(fact, words):
            return True
        if subject and subject <= words and (not person or said & words):
            return True
        if len(said & words) >= 2:
            return True
    return False


def _mark_people(project: Any, facts: Sequence[Dict[str, Any]]) -> None:
    """Facts whose subject is a character are about a person (``told``)."""
    names = [c.name for c in ct.characters(project)]
    index = cp.name_index(names)
    for f in facts:
        subject = f.get("subject", "")
        f["about"] = index.get(subject) or next((index[w] for w in subject.split()
                                                 if w in index), "")


def known_to(project: Any, name: str, facts: Sequence[Dict[str, Any]],
             notes: Optional[Sequence[str]] = None) -> List[Dict[str, Any]]:
    """The facts ``name`` was there for, or that the writer's notes say they
    were told (C.2's interview: "what you know by now"). ``facts`` are
    ``known_facts``' (as stored), annotated here when they are not yet."""
    if not facts:
        return []
    got = list(facts) if all("there" in f for f in facts) else annotate(project, facts)
    _mark_people(project, got)
    if notes is None:
        notes = notes_for(project, name)
    keep = []
    for raw, f in zip(facts, got):
        if name in (f.get("there") or []) or told(notes, name, f):
            keep.append(raw)
    return keep


# ── Who has met whom ───────────────────────────────────────────────────

def met(project: Any, chapter: Any, text: str, names: Sequence[str]) -> Set[frozenset]:
    """Pairs of characters named in the same scene, in this chapter or any
    before it in its manuscript (the names only, no speaker reading)."""
    rx, index = _names_regex(names)
    if rx is None or project is None:
        return set()
    pairs: Set[frozenset] = set()
    try:
        scope, _ch = project.find_chapter_with_scope(getattr(chapter, "id", ""))
        chs = list(project.get_manuscript_for(scope).chapters)
    except Exception:
        chs = []
    for ch in chs:
        body = text if ch.id == getattr(chapter, "id", None) else (ch.content or "")
        for a, b in scenes(project, ch, body):
            here = sorted(_named(body[a:b], rx, index))
            for i, x in enumerate(here):
                for y in here[i + 1:]:
                    pairs.add(frozenset((x, y)))
        if ch.id == getattr(chapter, "id", None):
            break
    return pairs


# ── Speaks of it (the scan) ────────────────────────────────────────────

def _their_lines(project: Any, text: str, names: Sequence[str]) -> List[Tuple[str, str, int]]:
    """(speaker, line, start in the chapter) for the carded speakers."""
    from src.ai.dialogue_speakers import attribute_lines
    out = []
    for line in attribute_lines(text or "", list(names)):
        if not line.speaker or line.certainty not in ("tag", "beat", "likely") or not line.quote:
            continue
        at = line.start + 1
        if text[at:at + len(line.quote)] != line.quote:
            found = text.find(line.quote, max(0, line.start))
            at = found if found >= 0 else -1
        if at >= 0:
            out.append((line.speaker, line.quote, at))
    return out


def _learned_on_page(project: Any, chapter: Any, text: str, spans, name: str,
                     fact: Dict[str, Any], before: int) -> bool:
    """Was the fact stated in a scene ``name`` is in, after it was first
    told and before ``before`` (in this chapter)? Someone told them on the
    page."""
    from src.ai import spoiler_guard
    rx, index = _names_regex([name])
    if rx is None:
        return False
    for a, b in spans:
        if a >= before:
            break
        part = text[a:min(b, before)]
        if rx.search(text[a:b]) and spoiler_guard.stating(fact, part) is not None:
            return True
    if fact.get("here"):
        return False
    try:
        scope, _ch = project.find_chapter_with_scope(getattr(chapter, "id", ""))
        chs = list(project.get_manuscript_for(scope).chapters)
    except Exception:
        return False
    started = False
    for ch in chs:
        if ch.id == getattr(chapter, "id", None):
            break
        if ch.id == fact.get("chapter_id"):
            started = True
        if not started:
            continue
        body = ch.content or ""
        for a, b in scenes(project, ch, body):
            if rx.search(body[a:b]) and spoiler_guard.stating(fact, body[a:b]) is not None:
                return True
    return False


def speaks(project: Any, chapter: Any, text: str, facts: Sequence[Dict[str, Any]],
           names: Sequence[str], spans=None) -> List[Dict[str, Any]]:
    """The scan: a line in this chapter that states a fact its speaker
    wasn't there for, wasn't told in the writer's notes and wasn't told on
    the page before it (``spoiler_guard.states`` on the line's words). One
    note per speaker and fact: {name, fi, quote, start, end}."""
    from src.ai import spoiler_guard
    spans = spans if spans is not None else scenes(project, chapter, text)
    notes = {n: notes_for(project, n, chapter) for n in names}
    _mark_people(project, facts)
    out: List[Dict[str, Any]] = []
    flagged: Set[Tuple[str, int]] = set()
    for name, line, at in _their_lines(project, text, names):
        if name not in notes:
            continue
        words = _content(line)
        if not words:
            continue
        k = scene_at(spans, at)
        for fi, f in enumerate(facts):
            if f.get("timeline") or (name, fi) in flagged or name in (f.get("there") or []):
                continue
            if f.get("here") and (f.get("start", -1) < 0 or f["start"] >= at
                                  or f.get("scene", 0) >= k):
                continue                     # only what came out before this scene
            if not spoiler_guard.states(f, words):
                continue
            if told(notes[name], name, f) or _learned_on_page(project, chapter, text, spans,
                                                               name, f, at):
                continue
            flagged.add((name, fi))
            out.append({"name": name, "fi": fi, "quote": line, "start": at,
                        "end": at + len(line)})
    return out


def speaks_line(name: str, fact: Dict[str, Any]) -> str:
    """"Mara speaks of “the letter was in the drawer” but wasn't in the scene
    where it came out (chapter 2). Was Mara told?"."""
    where = fact.get("label") or "earlier"
    return (f"{name} speaks of “{fact.get('text', '')}” but wasn't in the scene where it came "
            f"out ({where}). Was {name} told?")


# ── Without a model (T1) ───────────────────────────────────────────────

def _slim(f: Dict[str, Any]) -> Dict[str, Any]:
    return {k: f.get(k) for k in ("subject", "text", "label", "there", "here", "chapter_id",
                                  "timeline", "about")}


def fingerprint(facts: Sequence[Dict[str, Any]], notes: Sequence[str]) -> str:
    """The facts (with who was there) and the notes a reading was made from."""
    lines = [pk13.fact_line(f) for f in facts] + [f"note: {n}" for n in notes]
    return cp.fingerprint("\n".join(lines)) if lines else ""


def people_lists(project: Any, chapter: Any, text: str, facts: Sequence[Dict[str, Any]],
                 names: Sequence[str]) -> List[Dict[str, Any]]:
    """Per character: May know (they were there), told (the writer's notes
    say so), Wasn't there (about them, someone they have met, or a thing)."""
    _mark_people(project, facts)
    pairs = met(project, chapter, text, [c.name for c in ct.characters(project)])
    out = []
    for name in names:
        notes = notes_for(project, name, chapter)
        may, said, wasnt = [], [], []
        for fi, f in enumerate(facts):
            if f.get("timeline"):
                continue
            if name in (f.get("there") or []):
                may.append(fi)
            elif told(notes, name, f):
                said.append(fi)
            else:
                about = f.get("about") or ""
                if not about or about == name or frozenset((about, name)) in pairs:
                    wasnt.append(fi)
        out.append({"name": name, "may": may, "told": said, "wasnt": wasnt, "speaks": []})
    return out


def plain_knows(project: Any, passage: cp.Passage, chapter: Any = None, notice: str = "",
                text: str = "") -> Dict[str, Any]:
    """The writer's material laid out per character and, when it has earned
    its place (T6), the scan's Speaks of it; never empty."""
    text = text or passage.text
    here = [c.name for c in cp.named_in(text, ct.characters(project))]
    facts = facts_up_to(project, chapter, text)
    people = people_lists(project, chapter, text, facts, here)
    items: List[Dict[str, Any]] = []
    scan = pk13.knows_scan_meets() and bool(facts) and bool(here)
    if scan:
        by_name = {p["name"]: p for p in people}
        for s in speaks(project, chapter, text, facts, here):
            by_name[s["name"]]["speaks"].append(len(items))
            items.append(dict(s, field="speaks"))
    more: Dict[str, Any] = {}
    if not facts:
        more["none_facts"] = True
    if not here:
        more["empty"] = ct.NO_CHARACTERS
    return ct.result(KNOWS, ct.SCAN if scan else ct.NOTES_BY, passage, chapter, notice=notice,
                     items=items, people=people, facts=[_slim(f) for f in facts],
                     scan="on" if pk13.knows_scan_meets() else "off",
                     figure=pk13.knows_scan_figure(), **more)


# ── With a model ───────────────────────────────────────────────────────

def chosen_facts(facts: Sequence[Dict[str, Any]], names: Sequence[str],
                 compact: bool) -> List[int]:
    """The facts sent (30, or 12 compact): those whose subject or words touch
    the carded characters first (the latest when there are more), then the
    latest others; in reading order."""
    limit = pk13.FACTS_COMPACT if compact else pk13.FACTS_FULL
    rx, index = _names_regex(names)
    touch, rest = [], []
    for i, f in enumerate(facts):
        words = f"{f.get('subject', '')} {f.get('fact', '')} {f.get('text', '')}"
        (touch if rx is not None and rx.search(words) else rest).append(i)
    keep = touch[-limit:]
    if len(keep) < limit:
        keep += rest[-(limit - len(keep)):]
    return sorted(keep)


def sent(project: Any, chapter: Any, text: str, characters: Sequence[Any],
         facts: Sequence[Dict[str, Any]], compact: bool, spans=None) -> Dict[str, Any]:
    """What prompt 13 is given (the app's and the scorer's): the cards (the
    point of view first; never the secret), the chosen facts with who was
    there, the notes, the chapter by scene."""
    pov = ""
    plan = getattr(chapter, "planning", None)
    if plan is not None:
        pov = (getattr(plan, "pov_character", "") or "").strip()
    carded = cp.arc_characters(characters, pov, compact)
    carded = carded[:pk13.CARDS_COMPACT if compact else pk13.CARDS_FULL]
    names = [c.name for c in carded]
    keep = chosen_facts(facts, names, compact)
    notes = notes_naming(project, names, chapter)[:pk13.NOTES_COMPACT if compact
                                                   else pk13.NOTES_FULL]
    spans = spans if spans is not None else scenes(project, chapter, text)
    earlier = cp.earlier_reading(project, chapter, text, KNOWS) if compact else ""   # L.5
    system, user = pk13.knows_prompt(cp.cards(carded, compact), [facts[i] for i in keep], notes,
                                     [text[a:b] for a, b in spans], compact, earlier=earlier)
    return {"system": system, "user": user, "names": names, "keep": keep, "notes": notes,
            "spans": spans}


def read(llm: Any, project: Any, chapter: Any, text: str, characters: Sequence[Any],
         facts: Sequence[Dict[str, Any]], compact: bool) -> Dict[str, Any]:
    """Prompt 13 on a chapter: the parsed answer, its fact indexes mapped
    back to ``facts``. Raises ``cp.Unreadable``."""
    m = sent(project, chapter, text, characters, facts, compact)
    chosen = [facts[i] for i in m["keep"]]
    got = pk13.parse_knows(ct._ask(llm, KNOWS, m["system"], m["user"]), text, m["spans"],
                           m["names"], chosen, compact)
    for person in got["characters"]:
        for key in ("knows", "doesnt", "assumes"):
            for it in person[key]:
                if it.get("fi", -1) >= 0:
                    it["fi"] = m["keep"][it["fi"]]
    got["notes"], got["names"] = m["notes"], m["names"]
    return got


def model_knows(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                text: str = "") -> Dict[str, Any]:
    """Prompt 13 on the whole chapter. Raises ``cp.Unreadable`` (and
    whatever the model raises)."""
    text = text or passage.text
    chars = cp.named_in(text, ct.characters(project))
    if not chars:
        return plain_knows(project, passage, chapter, text=text)
    compact = ct.is_compact(llm)
    facts = facts_up_to(project, chapter, text)
    got = read(llm, project, chapter, text, chars, facts, compact)
    items: List[Dict[str, Any]] = []
    people = []

    def quote(field: str, it: Dict[str, Any], name: str) -> int:
        if not it.get("quote"):
            return -1
        items.append({"field": field, "name": name, "quote": it["quote"], "start": it["start"],
                      "end": it["end"], "scene": it.get("scene", 0)})
        return len(items) - 1

    for c in got["characters"]:
        name = c["name"]
        people.append({
            "name": name,
            "knows": [{"fact": k["fact"], "fi": k["fi"], "before": k["before"],
                       "item": quote("knows", k, name)} for k in c["knows"]],
            "doesnt": [dict(d) for d in c["doesnt"]],
            "assumes": [{"belief": a["belief"], "truth": a["truth"], "about": a["about"],
                         "fi": a["fi"], "item": quote("assumes", a, name)} for a in c["assumes"]],
            "too_soon": [dict(item=quote("too_soon", t, name), what=t["what"])
                         for t in c["too_soon"]],
            "too_soon_none": c["too_soon_none"]})
    return ct.result(KNOWS, ct.MODEL, passage, chapter, model=ct.model_name(llm), items=items,
                     people=people, irony=got["irony"], facts=[_slim(f) for f in facts],
                     facts_fp=fingerprint(facts, got["notes"]), names=got["names"],
                     compact=compact,
                     dropped=got["dropped"], unmatched=got["unmatched"],
                     not_read=got["not_read"],
                     **({} if facts else {"none_facts": True}))


def is_stale(project: Any, res: Dict[str, Any], chapter: Any, text: str) -> bool:
    """A model's reading made from other facts or notes than there are now."""
    if res.get("by") != ct.MODEL or "facts_fp" not in res or chapter is None:
        return False
    facts = facts_up_to(project, chapter, text)
    notes = notes_naming(project, res.get("names") or [], chapter)
    notes = notes[:pk13.NOTES_COMPACT if res.get("compact") else pk13.NOTES_FULL]
    return fingerprint(facts, notes) != res.get("facts_fp")


# ── ＋ Note who knows… ────────────────────────────────────────────────

def note_who_knows(project: Any, line: str) -> Any:
    """The writer's line ("Mara was told about the letter by Jonah") as a
    story-memory entry, pinned to nothing, through the store's own ``add``.
    Returns the entry, or None (too short, or one like it is there already).
    Nothing else is written."""
    from src.ai import story_memory
    return story_memory.add(project, line, source="manual")

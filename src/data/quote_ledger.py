"""The quote ledger and the fact-check sheet of a true story (piece G.9).

**The quote ledger** is the Claims report's second view, **Quotes**
(Revise ▸ Critique, the Claims tab: View: Claims · Quotes). It lists every
quotation in the open manuscript (``quote_finder``), each with:

* **who said it**: the text's attribution, matched to People (F.9) by name
  ("Ruiz" is Ana Ruiz); a speaker not in People is shown as written;
* **its source**: a source link (F.7) on words of the quotation's sentence,
  else the source on the speaker's People page (F.9's Source);
* **when it was said**: that source's date; **on the record or not**: the
  source's tick;
* **its state**, set by the writer: Unchecked, Checked against the
  recording or notes, Approved by the speaker.

A quotation with no source, or one that names a person whose source is off
the record, is listed first (as issues while the finder scores four in five,
``quote_finder.meets``). The same quotation given twice in other words is
noted ("also in Part 3, worded differently"). **The app never says a quote
is accurate.** No model is used for any of it, and nothing here reaches a
model: no ``src/ai`` code reads this module's sources or People.

**The fact-check sheet** (``sheet_rows``; written by
``src/export/fact_check_export.py``): every claim (F.8's) and quotation in
reading order with its part, the sentence, its source's public details or
"none", and its state, for an editor or a fact checker. It is handed only
F.7's public fields (``article_sources.public_sources``) and the text's own
words: never how to reach a source, its notes, an off-the-record name, or
anything from People.

**Stored** only when the writer sets a state: ``<project>.kind.json`` under
``"quote_states"``, ``{<quote key>: "checked" | "approved"}``, through
``runtime._update`` (a safe write; never over a newer app's file).
Unchecked removes the entry, and the key goes with its last entry. The key
is the quotation's words (``key_for``), so the state follows the quotation
when the text around it changes, and the same words quoted twice share it.

Only for a true story (``source_links.applies``): for a Novel, or a Video
series or Podcast not ticked "A true story", nothing here runs and nothing
is listed. No Qt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.data import runtime
from src.utils import quote_finder as qf

KEY = "quote_states"
UNCHECKED, CHECKED, APPROVED = "unchecked", "checked", "approved"
STATES = (UNCHECKED, CHECKED, APPROVED)
STATE_WORDS = {UNCHECKED: "Unchecked", CHECKED: "Checked against the recording or notes",
               APPROVED: "Approved by the speaker"}
SHORT_WORDS = {UNCHECKED: "Unchecked", CHECKED: "Checked", APPROVED: "Approved"}
NO_SOURCE, OFF_RECORD = "no source", "off the record"
NOT_ACCURATE = ("The app never says whether a quote is accurate. It lists each quotation, "
                "who the text says said it and its source; you say whether you have checked it.")


def applies(project: Any) -> bool:
    try:
        from src.data import source_links
        return source_links.applies(project)
    except Exception:
        return False


# ── The state ──────────────────────────────────────────────────────────

def key_for(words: str) -> str:
    return "q:" + qf.normal(words)[:80]


def states(project: Any) -> Dict[str, str]:
    if project is None:
        return {}
    try:
        d = runtime.load(project).get(KEY)
    except Exception:
        return {}
    if not isinstance(d, dict):
        return {}
    return {k: v for k, v in d.items() if isinstance(k, str) and v in (CHECKED, APPROVED)}


def state_of(project: Any, key: str) -> str:
    return states(project).get(key, UNCHECKED)


def set_state(project: Any, key: str, state: str) -> bool:
    """Store the writer's state for the quotation (Unchecked removes it)."""
    if project is None or not key or state not in STATES:
        return False

    def change(data):
        part = data.get(KEY)
        part = dict(part) if isinstance(part, dict) else {}
        if state == UNCHECKED:
            part.pop(key, None)
        else:
            part[key] = state
        if part:
            data[KEY] = part
        else:
            data.pop(KEY, None)
    return runtime._update(project, change)


# ── The chapters and their text ────────────────────────────────────────

def chapters(project: Any) -> List[Tuple[Optional[str], Any]]:
    """(scope, chapter) of the open manuscript, in order."""
    ms = getattr(project, "manuscript", None)
    scope = getattr(project, "active_subproject_id", None) or None
    return [(scope, ch) for ch in (getattr(ms, "chapters", None) or [])]


def text_of(project: Any, ch: Any, texts: Optional[Dict[str, str]] = None) -> str:
    if texts and getattr(ch, "id", None) in texts:
        return texts[ch.id] or ""
    if not getattr(ch, "content", "") and getattr(project, "project_path", ""):
        try:
            from pathlib import Path
            if getattr(ch, "folder_path", None) or getattr(ch, "file_path", None):
                ch.load_content_from_file(Path(project.project_path).parent)
        except Exception:
            pass
    return getattr(ch, "content", "") or ""


def part_label(project: Any, ch: Any) -> str:
    """"Part 3" (the kind's word and the number)."""
    try:
        from src.models import project_kind as pk
        word = pk.word(project, "chapter", capital=True)
    except Exception:
        word = "Chapter"
    return f"{word} {getattr(ch, 'number', '') or ''}".strip()


def part_title(project: Any, ch: Any) -> str:
    """"Part 3: Cold Case"."""
    title = " ".join(str(getattr(ch, "title", "") or "").split())
    label = part_label(project, ch)
    return f"{label}: {title}" if title and title != label else label


def _mask(project: Any):
    from src.data import script_marks
    return lambda t: script_marks.mask(project, t)


def _link_spans(ch: Any, text: str) -> List[Tuple[int, int, Any]]:
    """(start, end, link) of each source link found in ``text``."""
    from src.data import source_links as sl
    out = []
    for a in sl.links_in(ch):
        words = (a.content or "").strip()
        if not words:
            continue
        at = sl.find(text, words, getattr(a, "line_number", 1) or 1)
        if at is not None:
            out.append((at[0], at[1], a))
    return out


def _sentence_span(text: str, start: int, end: int) -> Tuple[int, int]:
    """The sentences ``start``–``end`` is in (for a link's cover)."""
    from src.utils import claim_checks as cc
    p0 = text.rfind("\n", 0, start) + 1
    p1 = text.find("\n", p0)
    p1 = len(text) if p1 < 0 else p1
    para = text[p0:p1]
    s, _e = cc.sentence_of(para, max(0, start - p0))
    e_end = min(end, p1) - p0
    _s2, e = cc.sentence_of(para, max(0, e_end - 1))
    return p0 + s, max(p0 + e, end)


# ── People and sources (the writer's own screen only) ──────────────────

def _people(project: Any) -> List[Any]:
    return [c for c in (getattr(project, "characters", None) or [])
            if (getattr(c, "name", "") or "").strip()]


def person_for(project: Any, speaker: str) -> Optional[Any]:
    """The person on People the speaker is ("Ruiz", "Mayor Ana Ruiz" → Ana
    Ruiz): one person whose name holds every word of it, or whose surname
    it is; None when there is none, or more than one."""
    words = qf._name_words(speaker)
    if not words or speaker[:1].islower():
        return None
    full, last = [], []
    for c in _people(project):
        names = qf._name_words(c.name)
        if not names:
            continue
        if set(words) <= set(names):
            full.append(c)
        elif words[-1] == names[-1]:
            last.append(c)
    pick = full or last
    return pick[0] if len(pick) == 1 else None


def _source(project: Any, sid: str) -> Optional[Dict[str, Any]]:
    if not sid:
        return None
    try:
        from src.data import sources_store
        return sources_store.get(project, sid)
    except Exception:
        return None


# ── The ledger ─────────────────────────────────────────────────────────

@dataclass
class Entry:
    chapter_id: str
    chapter: str                    # "Part 3: Cold Case"
    label: str                      # "Part 3"
    index: int                      # the chapter's place in the manuscript
    start: int
    end: int
    words: str                      # the quotation
    speaker: str = ""               # as the text gives it
    person: str = ""                # the person on People ("" when none)
    person_id: str = ""
    source_id: str = ""
    source: str = ""                # the source's name on the writer's screen
    source_kind: str = ""
    date: str = ""                  # the source's date: when it was said
    on_record: Optional[bool] = None
    state: str = UNCHECKED
    key: str = ""
    problem: str = ""               # NO_SOURCE, OFF_RECORD or ""
    block: bool = False
    also: List[str] = field(default_factory=list)      # "also in Part 3, worded differently"
    passage: str = ""               # the words to go to in the text

    @property
    def said_by(self) -> str:
        return self.person or self.speaker


def quotes_in(project: Any, text: str) -> List[qf.Quote]:
    """The quotations of one chapter's text (none unless a true story)."""
    if not applies(project) or not text:
        return []
    return qf.find(text, _mask(project))


def entries(project: Any, texts: Optional[Dict[str, str]] = None,
            scope_chapters: Optional[Sequence[Tuple[Optional[str], Any]]] = None) -> List[Entry]:
    """Every quotation in the open manuscript, in reading order. ``texts``:
    {chapter id: text} for a chapter open in the editor."""
    if not applies(project):
        return []
    from src.data import people_timeline as pt
    from src.data import sources_store
    found = states(project)
    out: List[Entry] = []
    for index, (_scope, ch) in enumerate(scope_chapters or chapters(project)):
        text = text_of(project, ch, texts)
        quotes = quotes_in(project, text)
        if not quotes:
            continue
        links = _link_spans(ch, text)
        for q in quotes:
            s0, e0 = _sentence_span(text, q.start, q.end)
            if q.block:
                prev = text.rfind("\n", 0, max(0, q.start - 1)) + 1
                s0 = prev if text[prev:q.start].rstrip().endswith(":") else q.start
            linked = [a for ls, le, a in links if ls < e0 and le > s0]
            person = person_for(project, q.speaker) if q.speaker else None
            e = Entry(chapter_id=str(getattr(ch, "id", "")), chapter=part_title(project, ch),
                      label=part_label(project, ch), index=index, start=q.start, end=q.end,
                      words=q.words, speaker=q.speaker, block=q.block,
                      key=key_for(q.words))
            e.passage = text[q.pieces[0][0]:q.pieces[0][1]] if q.pieces else q.words
            e.state = found.get(e.key, UNCHECKED)
            sid = ""
            if linked:
                sid = linked[0].referenced_id or ""
            if person is not None:
                e.person, e.person_id = person.name, str(getattr(person, "id", ""))
            person_sid = pt.person(project, e.person_id).get("source", "") if e.person_id else ""
            sid = sid or person_sid
            src = _source(project, sid)
            if src is not None:
                e.source_id = sid
                e.source = sources_store.shown_name(src)
                e.source_kind = sources_store.type_word(src)
                e.date = (src.get("date") or "").strip()
                e.on_record = src.get("on_record") is not False
            elif sid:
                e.source_id, e.source = sid, pt.DELETED_SOURCE
            # A quotation that names someone whose source is off the record.
            person_src = _source(project, person_sid) if person_sid else None
            named_off = (q.named and ((person_src is not None
                                       and person_src.get("on_record") is False)
                                      or (person_src is None and e.on_record is False)))
            if src is None:
                e.problem = NO_SOURCE
            elif named_off:
                e.problem = OFF_RECORD
            out.append(e)
    _note_rewordings(out)
    return out


def _note_rewordings(items: List[Entry]) -> None:
    for i, a in enumerate(items):
        for j, b in enumerate(items):
            if i == j or not qf.worded_differently(a.words, b.words):
                continue
            if a.speaker and b.speaker and not qf.same_speaker(a.said_by, b.said_by):
                continue
            where = (f"also in {b.label}, worded differently" if b.chapter_id != a.chapter_id
                     else "also elsewhere in this " + b.label.split()[0].lower()
                     + ", worded differently")
            if where not in a.also:
                a.also.append(where)


def ordered(items: Sequence[Entry]) -> Tuple[List[Entry], List[Entry]]:
    """(the ones to look at first: no source, or named but off the record;
    the rest), each in reading order."""
    first = [e for e in items if e.problem]
    return first, [e for e in items if not e.problem]


def problem_words(e: Entry) -> str:
    if e.problem == NO_SOURCE:
        return "No source linked"
    if e.problem == OFF_RECORD:
        return "Names someone whose source is off the record"
    return ""


# ── The fact-check sheet ───────────────────────────────────────────────

COLUMNS = ("Part", "Type", "Sentence", "Said by", "What", "Source", "State")
CLAIM_STATES = {"open": "Still open", "sourced": "Sourced"}


def sheet_rows(project: Any, texts: Optional[Dict[str, str]] = None) -> List[Dict[str, str]]:
    """Every claim and quotation of the open manuscript in reading order, as
    the sheet's rows ({column: value}). Only the public details of a source
    (F.7's ``public``) and the text's own words; nothing from People."""
    if not applies(project):
        return []
    from src.ai import claims_report as cr
    from src.data import article_sources
    public = article_sources.public_sources(project)
    quotes = entries(project, texts)
    rows: List[Tuple[int, int, Dict[str, str]]] = []

    def source_line(ids: Sequence[str], names: Sequence[str]) -> str:
        lines = []
        for sid, name in zip(ids, names):
            line = (public.get(sid) or {}).get("line") or name
            if line and line not in lines:
                lines.append(line)
        return "; ".join(lines) or "none"

    for index, (_scope, ch) in enumerate(chapters(project)):
        text = text_of(project, ch, texts)
        if not text.strip():
            continue
        title = part_title(project, ch)
        links = _link_spans(ch, text)
        mine = [q for q in quotes if q.chapter_id == str(getattr(ch, "id", ""))]
        found = cr.claims(project, ch, text)
        for group, items in found.items():
            for c in items:
                if c["what"] == ["quote"] and any(q.start <= c["start"] < q.end for q in mine):
                    continue                          # the quotation's own row says it
                s0, e0 = _sentence_span(text, c["start"], c["end"])
                linked = [a for ls, le, a in links if ls < e0 and le > s0]
                state = CLAIM_STATES.get(group) or cr.ANSWER_WORDS.get(c.get("answer", ""),
                                                                       "Answered")
                rows.append((index, c["start"], {
                    "Part": title, "Type": "Claim",
                    "Sentence": " ".join(c["sentence"].split()), "Said by": "",
                    "What": cr._what(c).capitalize(),
                    "Source": source_line([a.referenced_id or "" for a in linked],
                                          [a.referenced_name or "" for a in linked]),
                    "State": state}))
        for q in mine:
            s0, e0 = _sentence_span(text, q.start, q.end)
            linked = [a for ls, le, a in links if ls < e0 and le > s0]
            if linked:
                src = source_line([a.referenced_id or "" for a in linked],
                                  [a.referenced_name or "" for a in linked])
            elif q.source_id and q.source_id in public:
                src = public[q.source_id]["line"]
            else:
                src = "none"
            sentence = (f"> {q.words}" if q.block
                        else " ".join(text[s0:e0].split()) or f"“{q.words}”")
            rows.append((index, q.start, {
                "Part": title, "Type": "Quote", "Sentence": sentence,
                "Said by": q.speaker or "not said in the text",
                "What": "Quotation" + (f" ({'; '.join(q.also)})" if q.also else ""),
                "Source": src, "State": STATE_WORDS[q.state]}))
    rows.sort(key=lambda r: (r[0], r[1]))
    return [r[2] for r in rows]

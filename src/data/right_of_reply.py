"""Right of reply in a true story (piece G.10).

**Asked for comment** is a short list on a person's page (Story ▸ People,
F.9): each time the writer asked them to answer what the story says about
them, *when* (as typed), *how* (email, phone, at the meeting), *about what*,
and the *answer*: none yet, declined, or replied (with the date of the
reply). A tick, **Say so in the article**, offers a sentence for the text
("Dana Shaw did not reply to a request for comment."), never inserted by the
app: the writer inserts it from the Claims report's **Right of reply** view,
through the editor's own path.

**The Right of reply view** (Revise ▸ Critique ▸ Claims, View: … · Right
of reply) lists each allegation against a named person that F.8's scan
finds in the open manuscript, with "asked 12 Nov, no reply" or "not asked"
beside it, the "not asked" ones first. A note, never a flag: nothing here
is counted as an issue.

**Stored** in ``<project>.kind.json`` with the person's other fields (F.9),
under ``"people"`` → ``<character id>`` → ``"asked"``, only once the writer
adds a request::

    "people": {"ds": {"role": "…",
                      "asked": [{"on": "12 Nov 2026", "how": "email",
                                 "about": "the audit", "answer": "declined",
                                 "replied_on": "14 Nov 2026", "say_so": true}]}}

Only filled fields are written; ``"answer"`` is absent while there is none,
``"say_so"`` only when ticked; the list goes with its last request, and the
person's entry with its last field. Through ``runtime._update`` (a safe
write; a newer app's file is read, never written).

**Private** (F.7's rule): how a person was reached, and the rest of the
list, never reach a model or an export. No ``src/ai`` or ``src/export``
module reads this one (a test greps them); the article says only what the
writer inserts. No model is used. No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.data import runtime

PEOPLE, ASKED = "people", "asked"
FIELDS = ("on", "how", "about", "answer", "replied_on")
NONE_YET, DECLINED, REPLIED = "", "declined", "replied"
ANSWERS = (NONE_YET, DECLINED, REPLIED)
ANSWER_WORDS = {NONE_YET: "No reply yet", DECLINED: "Declined to comment",
                REPLIED: "Replied"}
NOTE = ("A note, not a flag: the app does not say whether the story is fair. It lists each "
        "allegation against a named person and whether you asked them for comment.")


def applies(project: Any) -> bool:
    """Only for a true story (as People, F.9)."""
    try:
        from src.data import people_timeline as pt
        return pt.applies(project)
    except Exception:
        return False


def today() -> str:
    """"28 November 2026" (a new request's date; tests set the clock here)."""
    from src.data import series_status as ss
    return ss.long_date(date.today())


# ── Reading and writing a person's list ────────────────────────────────

def _clean(r: Any) -> Optional[Dict[str, Any]]:
    """One request as stored: only filled fields, an unknown answer read as
    none yet; None when nothing is in it."""
    if not isinstance(r, dict):
        return None
    out: Dict[str, Any] = {}
    for k in FIELDS:
        v = r.get(k)
        v = " ".join(v.split()) if isinstance(v, str) else ""
        if k == "answer" and v not in ANSWERS:
            v = ""
        if v:
            out[k] = v
    if out.get("answer") != REPLIED:
        out.pop("replied_on", None)
    if r.get("say_so") is True and out:
        out["say_so"] = True
    return out or None


def requests(project: Any, cid: str) -> List[Dict[str, Any]]:
    """The person's requests for comment, in the order added ({} fields
    filled with "" and ``say_so`` False where none)."""
    if project is None or not cid:
        return []
    try:
        entry = (runtime.load(project).get(PEOPLE) or {}).get(str(cid)) or {}
    except Exception:
        return []
    rows = entry.get(ASKED) if isinstance(entry, dict) else None
    out = []
    for r in rows if isinstance(rows, list) else []:
        c = _clean(r)
        if c is not None:
            out.append({**{k: c.get(k, "") for k in FIELDS}, "say_so": bool(c.get("say_so"))})
    return out


def set_requests(project: Any, cid: str, rows: Sequence[Dict[str, Any]]) -> bool:
    """Store the person's list as given (empty requests left out; an empty
    list removes the key). The person's other fields are kept. Written only
    if something changed."""
    if project is None or not cid:
        return False
    clean = [c for c in (_clean(r) for r in rows or ()) if c is not None]
    cid = str(cid)
    try:
        stored = ((runtime.load(project).get(PEOPLE) or {}).get(cid) or {}).get(ASKED)
    except Exception:
        stored = None
    if (stored or []) == clean or (not stored and not clean):
        return False

    def change(data):
        part = data.get(PEOPLE)
        part = dict(part) if isinstance(part, dict) else {}
        entry = dict(part.get(cid)) if isinstance(part.get(cid), dict) else {}
        if clean:
            entry[ASKED] = clean
        else:
            entry.pop(ASKED, None)
        if entry:
            part[cid] = entry
        else:
            part.pop(cid, None)
        if part:
            data[PEOPLE] = part
        else:
            data.pop(PEOPLE, None)
    return runtime._update(project, change)


def add_request(project: Any, cid: str, **fields: Any) -> bool:
    """One more request at the end (dated today unless ``on`` is given)."""
    rows = requests(project, cid)
    row = {"on": today(), **fields}
    rows.append(row)
    return set_requests(project, cid, rows)


# ── Words ──────────────────────────────────────────────────────────────

def _short(text: str) -> str:
    """"12 Nov" for a date this year, "12 Nov 2025" otherwise; as typed when
    it is not a date the app can read."""
    from src.data import series_status as ss
    d = ss.parse_date(text)
    if d is None:
        return " ".join((text or "").split())
    month = ss._MONTHS[d.month - 1][:3]
    return f"{d.day} {month}" + ("" if d.year == date.today().year else f" {d.year}")


def _order_key(i: int, r: Dict[str, Any]) -> Tuple[int, Any, int]:
    from src.data import series_status as ss
    d = ss.parse_date(r.get("on", ""))
    return (1, d, i) if d is not None else (0, date.min, i)


def latest(rows: Sequence[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The most recent request (by its date; one with no date that can be
    read counts as earlier than any dated one, then the order added)."""
    if not rows:
        return None
    return max(enumerate(rows), key=lambda t: _order_key(*t))[1]


def state_words(rows: Sequence[Dict[str, Any]]) -> str:
    """"asked 12 Nov, no reply", "asked 12 Nov, declined", "asked 12 Nov,
    replied 14 Nov", or "not asked"."""
    r = latest(rows)
    if r is None:
        return "not asked"
    when = _short(r.get("on", ""))
    head = f"asked {when}" if when else "asked"
    if r.get("answer") == DECLINED:
        return f"{head}, declined"
    if r.get("answer") == REPLIED:
        on = _short(r.get("replied_on", ""))
        return f"{head}, replied" + (f" {on}" if on else "")
    return f"{head}, no reply"


def offered_sentence(name: str, rows: Sequence[Dict[str, Any]]) -> str:
    """The sentence offered for the article when the latest request is
    ticked "Say so in the article": "Dana Shaw did not reply to a request
    for comment." or "Dana Shaw declined to comment."; "" otherwise (a reply
    is quoted by the writer). Names only the person: never how they were
    reached, when, or about what."""
    r = latest(rows)
    name = " ".join((name or "").split())
    if r is None or not r.get("say_so") or not name:
        return ""
    if r.get("answer") == DECLINED:
        return f"{name} declined to comment."
    if r.get("answer") == REPLIED:
        return ""
    return f"{name} did not reply to a request for comment."


def _norm(text: str) -> str:
    return re.sub(r"[^\w]+", " ", (text or "").lower()).strip()


def in_text(sentence: str, text: str) -> bool:
    """Whether the offered sentence is already in the text (ignoring case,
    punctuation and spacing)."""
    return bool(sentence) and f" {_norm(sentence)} " in f" {_norm(text)} "


# ── The Right of reply view ────────────────────────────────────────────

@dataclass
class Allegation:
    chapter_id: str
    chapter: str                    # "Article 2: Cold Case"
    index: int                      # the chapter's place in the manuscript
    start: int                      # the sentence, in the chapter's text
    end: int
    sentence: str
    named: str                      # the name as the text gives it
    person: str = ""                # the person on People ("" when none)
    person_id: str = ""
    state: str = "not asked"
    asked: bool = False
    offer: str = ""                 # the sentence offered for the article
    offered_in: bool = False        # already in the text
    passage: str = ""               # the words to go to in the text


def _answered(project: Any) -> Dict[str, str]:
    try:
        from src.ai import claims_answers
        return claims_answers.answers(project)
    except Exception:
        return {}


def allegations(project: Any, texts: Optional[Dict[str, str]] = None) -> List[Allegation]:
    """Every allegation against a named person in the open manuscript, in
    reading order (F.8's scan; one answered "Not a claim" or "Common
    knowledge" left out). ``texts``: {chapter id: text} for a chapter open
    in the editor."""
    if not applies(project):
        return []
    from src.data import quote_ledger as ql
    from src.data import script_marks
    from src.utils import claim_checks as cc
    from src.utils import claim_flags as cf
    names = cf.people(project)
    answered = _answered(project)
    from src.ai import claims_answers
    out: List[Allegation] = []
    for index, (_scope, ch) in enumerate(ql.chapters(project)):
        text = ql.text_of(project, ch, texts)
        pos = 0
        for para in text.split("\n"):
            spoken = script_marks.mask(project, para)
            for c in cc.find(spoken, names):
                if cc.ALLEGATION not in c.what:
                    continue
                if answered.get(claims_answers.key_for(para[c.start:c.end])):
                    continue
                s0, e0 = c.sentence
                sentence = spoken[s0:e0]
                span = cc._named_person(sentence, names)
                named = sentence[span[0]:span[1]] if span else ""
                person = ql.person_for(project, named) if named else None
                a = Allegation(chapter_id=str(getattr(ch, "id", "")),
                               chapter=ql.part_title(project, ch), index=index,
                               start=pos + s0, end=pos + e0,
                               sentence=" ".join(para[s0:e0].split()), named=named,
                               passage=para[c.start:c.end])
                if person is not None:
                    a.person, a.person_id = person.name, str(getattr(person, "id", ""))
                    rows = requests(project, a.person_id)
                    a.state, a.asked = state_words(rows), bool(rows)
                    a.offer = offered_sentence(person.name, rows)
                    a.offered_in = in_text(a.offer, text)
                out.append(a)
            pos += len(para) + 1
    return out


def ordered(items: Sequence[Allegation]) -> Tuple[List[Allegation], List[Allegation]]:
    """(not asked, asked), each in reading order."""
    return [a for a in items if not a.asked], [a for a in items if a.asked]


def sentence_at(text: str, a: Allegation) -> Optional[Tuple[int, int]]:
    """Where the allegation's sentence is in ``text`` now: its place when
    it is still there, else the first place its words are; None when it is
    gone (the text changed)."""
    if " ".join(text[a.start:a.end].split()) == a.sentence:
        return a.start, a.end
    at = text.find(a.sentence)
    return (at, at + len(a.sentence)) if at >= 0 else None


def counts(project: Any) -> Tuple[int, int]:
    """(people with requests, requests) for the safety check."""
    try:
        part = runtime.load(project).get(PEOPLE) or {}
    except Exception:
        return 0, 0
    people = n = 0
    for e in part.values() if isinstance(part, dict) else []:
        rows = e.get(ASKED) if isinstance(e, dict) else None
        if isinstance(rows, list) and rows:
            people += 1
            n += len(rows)
    return people, n

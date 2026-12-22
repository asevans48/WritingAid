"""World check: the story and characters against the worldbuilding (W.1).

The writer, 1 Dec: "have a chosen model analyze the story and characters
for issues with worldbuilding from the AI chat via the chat. The
conversation should help rectify discrepancies." No Qt here.

* ``detect(text)`` → ``{"kind": "world_check", "scope": "chapter" |
  "manuscript"}`` for a clear request, else None.
* ``scan(project, chapters)`` → ``[Finding]`` with **no model** (rule 2):
  a name the text uses often that has no record; a record the text never
  names (whole-manuscript scope only); a character described as dead who
  appears in a later chapter; a faction whose capital or leader names
  nothing in the records.
* ``model_items(project, chapters)`` → what a model is asked about, one
  small request each (a record beside the passages that name it);
  ``prompt(item)`` and ``read_reply(text)`` → ``Finding`` or None. The
  model's verdicts are notes, shown as the model's (decision 3).
* X.3 (finding B2): ``ask(llm, item)`` sends one item with the reply its
  JSON needs (``request_budget``; it was 400 tokens, and a cut reply was
  read as "no conflict") and says whether the reply could be read
  (``readable``); the chat counts the ones that could not.
* ``intended`` marks: ``load_marks`` / ``mark_intended`` keep "It's
  intended" in ``<project>.world_check.json`` (written only when used).

Never sent to a model: a character's private notes or anything the
project marks off the record; only the story fields the Critique's
character and world reports already send (``format_character_profile``,
an element's summary) and the passages.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field as _dc_field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_ASK = re.compile(
    r"\b(?:check|compare|test|audit|review|analy[sz]e|look\s+for)\b[^.?!]{0,60}?\b(?:story|"
    r"characters?|chapters?|book|manuscript|text)\b[^.?!]{0,40}?\b(?:against|with|for|"
    r"agrees?\s+with|matches?)\b[^.?!]{0,30}?\b(?:the\s+|my\s+|our\s+)?(?:world(?:building)?|"
    r"lore|setting|canon)\b", re.I)
_ASK2 = re.compile(
    r"\b(?:world(?:building)?|lore|canon)\s+(?:check|consistency|discrepanc\w+|issues?|"
    r"problems?|conflicts?)\b|\bcheck\s+(?:the\s+|my\s+)?(?:world(?:building)?|lore|canon)\b|"
    r"\bare\s+(?:my|the)\s+characters\s+consistent\s+with\s+(?:the\s+|my\s+)?"
    r"(?:world(?:building)?|lore|setting)\b|\b(?:issues?|problems?|discrepanc\w+|conflicts?|"
    r"inconsistenc\w+)\s+with\s+(?:the\s+|my\s+)?world(?:building)?\b", re.I)
_WHOLE = re.compile(r"\b(?:whole|entire|full|all)\s+(?:book|manuscript|story|novel|season|series)\b|"
                    r"\bevery\s+chapter\b|\bthe\s+(?:book|manuscript)\b", re.I)


def detect(text: str) -> Optional[Dict[str, str]]:
    t = (text or "").strip()
    if not t or len(t) > 400:
        return None
    if _ASK.search(t) or _ASK2.search(t):
        return {"kind": "world_check", "scope": "manuscript" if _WHOLE.search(t) else "chapter"}
    return None


@dataclass
class Finding:
    key: str                     # stable, for "It's intended"
    what: str                    # one line, the discrepancy
    record: str = ""             # what the record says ("" when there is none)
    text: str = ""               # what the text says (a quoted sentence)
    chapter_id: str = ""
    chapter_title: str = ""
    element_type: str = ""       # for Fix the record (chat_actions.update_element)
    name: str = ""
    field: str = ""              # the record's field a fix would set
    record_fix: str = ""         # the model's proposed value for that field
    text_fix: str = ""           # the model's proposed rewrite of the sentence
    by_model: str = ""           # the model's name, when a model said it
    weight: int = 1              # 3 problem, 2 likely, 1 note
    extra: Dict[str, Any] = _dc_field(default_factory=dict)


# ── Records ─────────────────────────────────────────────────────────────

def _times(n: int) -> str:
    return "once" if n == 1 else f"{n} times"


def _of(name: str) -> str:
    """"Ash Wardens’" and "Voss’s": the possessive."""
    return f"{name}’" if name.endswith("s") else f"{name}’s"


def _chapters_text(chapters: List[Any]) -> str:
    return "\n\n".join((getattr(c, "content", "") or "") for c in chapters)


def _world_entities(project: Any) -> List[Any]:
    from src.ai.canon_index import collect_world_entities
    try:
        return collect_world_entities(getattr(project, "worldbuilding", None))
    except Exception:
        return []


def _first_sentence(text: str, rx: "re.Pattern") -> str:
    for s in re.split(r"(?<=[.!?])\s+", text or ""):
        if rx.search(s):
            return s.strip()[:240]
    return ""


_DEATH = re.compile(r"\b(?:died|dies|is dead|was dead|killed|slain|murdered|drowned|executed|"
                    r"was buried|funeral|passed away|never woke)\b", re.I)


def scan(project: Any, chapters: List[Any], whole: bool = False) -> List[Finding]:
    from src.ai.canon_index import (
        character_name_variants, find_mentions, find_unknown_proper_nouns, world_name_variants,
    )
    out: List[Finding] = []
    text = _chapters_text(chapters)
    if not text.strip():
        return out
    characters = list(getattr(project, "characters", None) or [])
    entities = _world_entities(project)
    char_vars = character_name_variants(characters)
    world_vars = world_name_variants(entities)
    known = [v for vs in list(char_vars.values()) + list(world_vars.values()) for v in vs]
    # A name used often with no record.
    for phrase, count, example in find_unknown_proper_nouns(text, known, min_count=3, limit=8):
        out.append(Finding(key=f"unknown:{phrase.lower()}",
                           what=f"“{phrase}” is named {_times(count)} but has no record.",
                           text=example, weight=1))
    # A record the whole manuscript never names.
    if whole:
        seen = find_mentions(text, world_vars)
        for e in entities:
            if e.name not in seen and getattr(e, "category", "") in ("Faction", "Place", "Myth",
                                                                     "Technology", "Culture"):
                out.append(Finding(key=f"unused:{e.name.lower()}",
                                   what=f"{e.label} is in your records but the text never names it.",
                                   record=e.summary, element_type=e.category.lower(), name=e.name,
                                   weight=1))
    # Dead, then seen again (chapter order).
    for c in characters:
        vars_ = char_vars.get(c.name) or [c.name]
        rx = re.compile(r"\b(?:" + "|".join(re.escape(v) for v in vars_ if v) + r")\b")
        died_at = None
        for i, ch in enumerate(chapters):
            body = getattr(ch, "content", "") or ""
            if died_at is None:
                for s in re.split(r"(?<=[.!?])\s+", body):
                    if rx.search(s) and _DEATH.search(s):
                        died_at = (i, ch, s.strip()[:240])
                        break
            elif rx.search(body):
                sent = _first_sentence(body, rx)
                out.append(Finding(
                    key=f"dead:{c.name.lower()}:{getattr(ch, 'id', i)}",
                    what=(f"{c.name} is described as dead in "
                          f"“{getattr(died_at[1], 'title', '')}” but appears in "
                          f"“{getattr(ch, 'title', '')}”."),
                    record=died_at[2], text=sent, chapter_id=getattr(ch, "id", ""),
                    chapter_title=getattr(ch, "title", ""), element_type="character",
                    name=c.name, weight=3))
                break
    # Records that name nothing.
    wb = getattr(project, "worldbuilding", None)
    place_names = {e.name.lower() for e in entities if getattr(e, "category", "") == "Place"}
    char_names = {c.name.lower() for c in characters}
    for f in (getattr(wb, "factions", None) or []):
        cap = (getattr(f, "capital", "") or "").strip()
        if cap and place_names and cap.lower() not in place_names:
            out.append(Finding(key=f"capital:{f.name.lower()}",
                               what=f"Faction {_of(f.name)} capital, “{cap}”, is not a place in your records.",
                               record=f"Capital: {cap}", element_type="faction", name=f.name,
                               field="capital", weight=2))
        leader = (getattr(f, "leader", "") or "").strip()
        if leader and char_names and leader.lower() not in char_names \
                and not any(leader.lower() in n or n in leader.lower() for n in char_names):
            out.append(Finding(key=f"leader:{f.name.lower()}",
                               what=f"Faction {_of(f.name)} leader, “{leader}”, is not one of your characters.",
                               record=f"Leader: {leader}", element_type="faction", name=f.name,
                               field="leader", weight=1))
    return out


# ── The model's part ────────────────────────────────────────────────────

def model_items(project: Any, chapters: List[Any], limit: int = 12) -> List[Dict[str, Any]]:
    """What to ask about: each world element and main character the text
    names, its record beside the passages that name it (most named first)."""
    from src.ai.canon_index import (
        character_name_variants, find_mentions, format_character_profile, passages_mentioning,
        world_name_variants,
    )
    text = _chapters_text(chapters)
    if not text.strip():
        return []
    items = []
    characters = list(getattr(project, "characters", None) or [])
    cv = character_name_variants(characters)
    seen_c = find_mentions(text, cv)
    for c in characters:
        if c.name not in seen_c:
            continue
        items.append({"kind": "character", "name": c.name, "element_type": "character",
                      "record": format_character_profile(c, project=project),
                      "passages": passages_mentioning(text, cv.get(c.name) or [c.name], 420),
                      "count": seen_c[c.name]["count"]})
    entities = _world_entities(project)
    wv = world_name_variants(entities)
    seen_w = find_mentions(text, wv)
    from src.ai import world_check_as_of as wca             # S.20: as of the part (PC.13 (a))
    asof = wca.lines(project, chapters)
    for e in entities:
        if e.name not in seen_w:
            continue
        item = {"kind": e.category, "name": e.name,
                "element_type": e.category.lower().replace(" ", "_"),
                "record": f"{e.label}\n{e.summary}",
                "passages": passages_mentioning(text, wv.get(e.name) or [e.name], 420),
                "count": seen_w[e.name]["count"]}
        if asof:
            wca.give(project, item, e, asof)
        items.append(item)
    items.sort(key=lambda i: -i["count"])
    return items[:limit]


SYSTEM = ("You check a novel's text against the writer's own records of its characters and "
          "world. Say only what the records and the passages show. Be brief.")
CHECK_JOB = "world.check"
from src.ai import prompt_standard as _ps                     # noqa: E402  (S.20)
_ps.register(CHECK_JOB, SYSTEM)


def system_for(llm: Any = None, project: Any = None) -> str:
    """The system prompt each verdict is asked with: :data:`SYSTEM` in the
    kind's words (X.13), as before while S.20's switches are off; else from
    the bank, with the house rules ("lines": the app reads the JSON) once."""
    from src.ai import world_kind
    from src.ai.chat_short import say as _kind      # X.13: the kind's words
    return world_kind.system(CHECK_JOB, SYSTEM, llm, project, world_kind.LINES,
                             say=lambda text: _kind(project, text))


def prompt(item: Dict[str, Any]) -> str:
    record = item.get("sent_record") or item["record"]     # S.20: as of the part, when told
    return (f"RECORD ({item['kind']}: {item['name']}):\n{record}\n\n"
            f"PASSAGES THAT NAME IT:\n{item['passages']}\n\n"
            "Does the text agree with the record? Reply in JSON only:\n"
            '{"verdict": "consistent" | "conflict" | "explained", '
            '"reason": "one sentence", "quote": "the sentence from the passages that conflicts, '
            'exactly", "field": "the record field that disagrees, or \\"\\"", '
            '"record_fix": "a new value for that field if the record is wrong, else \\"\\"", '
            '"text_fix": "the sentence rewritten to agree with the record, else \\"\\""}')


def read_reply(item: Dict[str, Any], reply: str, model_name: str = "") -> Optional[Finding]:
    """A conflict as a Finding; None for consistent, explained or a reply
    that cannot be read."""
    m = re.search(r"\{.*\}", reply or "", re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except ValueError:
        return None
    if str(data.get("verdict", "")).strip().lower() != "conflict":
        return None
    reason = str(data.get("reason", "")).strip()[:300]
    if not reason:
        return None
    return Finding(key=f"model:{item['element_type']}:{item['name'].lower()}:{reason[:40].lower()}",
                   what=f"{item['name']}: {reason}", record=item["record"][:400],
                   text=str(data.get("quote", "")).strip()[:300],
                   element_type=item["element_type"], name=item["name"],
                   field=str(data.get("field", "")).strip(),
                   record_fix=str(data.get("record_fix", "")).strip()[:400],
                   text_fix=str(data.get("text_fix", "")).strip()[:600],
                   by_model=model_name, weight=2)


#: What one verdict must hold (X.3): a sentence of reason, the sentence
#: quoted, a new value for the record and the sentence rewritten (about 250
#: words at the most), and the JSON's own keys and marks.
REPLY_WORDS = 250
REPLY_FORMAT = 60


def reply_tokens(llm: Any) -> int:
    """The reply to ask for: what a verdict needs in this model's tokens,
    held to its longest reply and half its context."""
    from src.ai import request_budget as rb
    return rb.plan(llm, "world check", rb.Reply(words=REPLY_WORDS,
                                                format=REPLY_FORMAT)).reply_tokens


def readable(reply: str) -> bool:
    """True when ``reply`` holds a JSON verdict that can be read (a cut
    reply cannot, and is never taken for "no conflict")."""
    m = re.search(r"\{.*\}", reply or "", re.S)
    if not m:
        return False
    try:
        data = json.loads(m.group(0))
    except ValueError:
        return False
    return isinstance(data, dict) and str(data.get("verdict", "")).strip().lower() in (
        "consistent", "conflict", "explained")


def ask(llm: Any, item: Dict[str, Any], model_name: str = "",
        project: Any = None) -> Tuple[Optional[Finding], bool]:
    """(the conflict, or None; whether the reply could be read) for one
    item. A failed request raises, as the model client's error text."""
    reply = llm.generate_text(prompt(item), system_for(llm, project),
                              max_tokens=reply_tokens(llm), temperature=0.2) or ""
    if reply.startswith("Error generating text:"):
        raise RuntimeError(reply[len("Error generating text:"):].strip())
    return read_reply(item, reply, model_name), readable(reply)


# ── "It's intended" ─────────────────────────────────────────────────────

def marks_path(project: Any) -> Optional[Path]:
    path = getattr(project, "project_path", "") or ""
    if not path:
        return None
    p = Path(path)
    return p.with_name(p.stem + ".world_check.json")


def load_marks(project: Any) -> List[str]:
    p = marks_path(project)
    if p is None or not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return [str(x) for x in data.get("intended", [])] if isinstance(data, dict) else []
    except (OSError, ValueError):
        return []                                # unreadable: read as none, never overwritten


def mark_intended(project: Any, key: str) -> bool:
    p = marks_path(project)
    if p is None:
        return False
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return False
        except (OSError, ValueError):
            return False                         # rule 15: an unreadable file is left alone
    else:
        data = {}
    marks = [str(x) for x in data.get("intended", [])]
    if key not in marks:
        marks.append(key)
    data["intended"] = marks
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)
    return True

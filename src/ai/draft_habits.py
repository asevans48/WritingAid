"""What the writer changes in a drafted beat (piece A.23, 4 Dec; no model).

Each accepted beat is compared with the version it started from
(:func:`changes`): what was cut, what was added, which measures moved. A
change seen in the same direction in at least :data:`AT_LEAST` beats is
a noticed habit (:func:`noticed`): "you cut the last sentence of a
paragraph in 7 of 9 beats", "you replaced “began to” 6 times".

The chat says so once, after a chapter: "I have noticed three things you
change. **Keep as rules · Show me · Not rules**". Nothing becomes a rule
unasked: :func:`keep` stores the habits the writer kept, :func:`kept`
lists them for the voice brief, :func:`drop` removes one, and
:func:`said_no` records "Not rules" so the same habits are not offered
again.

Kept beside the project with the record of drafted text
(``<project>.drafted.json``, keys ``changes`` and ``habits``; written only
when there is a change to keep, rule 11).
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence

AT_LEAST = 5
#: Phrases whose removal is counted (a replaced phrase is a removal of it).
WATCHED = ("began to", "started to", "seemed to", "suddenly", "a wave of", "couldn't help but",
           "in that moment", "for a moment", "let out a breath", "somehow", "just", "really",
           "very", "almost", "quietly", "slowly", "the weight of", "a sense of")
LINKS = ("Keep as rules", "Show me", "Not rules")
_ADVERB = re.compile(r"\b[a-z]{3,}ly\b", re.I)
_NOT_ADVERBS = {"only", "early", "family", "holy", "likely", "lonely", "ugly", "fly", "reply",
                "supply", "july", "italy", "belly", "rally", "jelly", "bully", "ally", "daily",
                "lovely", "friendly", "silly", "elderly", "kindly", "lily", "billy", "molly"}


def _paras(text: str) -> List[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]


def _sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?:(?<=[.!?…])|(?<=[.!?…][\"”’']))\s+", text or "") if s.strip()]


def _words(text: str) -> int:
    return len(re.findall(r"\b[\w’']+\b", text or ""))


def _adverbs(text: str) -> int:
    return sum(1 for m in _ADVERB.finditer(text or "") if m.group(0).lower() not in _NOT_ADVERBS)


def _count(phrase: str, text: str) -> int:
    return len(re.findall(rf"(?i)\b{re.escape(phrase)}\b", text or ""))


def changes(original: str, accepted: str) -> Dict[str, Any]:
    """What moved between the version and the accepted beat, by kind.
    Each value is the count in this beat (0 when that change was not made)."""
    out: Dict[str, Any] = {}
    if not original or not accepted or original.strip() == accepted.strip():
        return out
    # The last sentence of a paragraph cut.
    acc = accepted.replace("\n", " ")
    cut_last = 0
    for p in _paras(original):
        ss = _sentences(p)
        if len(ss) >= 2 and ss[-1] not in acc and ss[-2] in acc:
            cut_last += 1
    if cut_last:
        out["cut_last_sentence"] = cut_last
    # Watched phrases removed.
    for ph in WATCHED:
        a, b = _count(ph, original), _count(ph, accepted)
        if a > b:
            out[f"replaced:{ph}"] = a - b
    # Sentences shortened.
    so, sa = _sentences(original), _sentences(accepted)
    if so and sa:
        lo = _words(original) / len(so)
        la = _words(accepted) / len(sa)
        if la < lo * 0.9:
            out["shorter_sentences"] = 1
        elif la > lo * 1.1:
            out["longer_sentences"] = 1
    # Adverbs cut.
    if _adverbs(original) - _adverbs(accepted) >= 2:
        out["cut_adverbs"] = _adverbs(original) - _adverbs(accepted)
    # The beat cut by more than a tenth.
    if _words(accepted) < _words(original) * 0.9:
        out["cut_length"] = 1
    return out


@dataclass
class Habit:
    key: str
    words: str
    beats: int                         # beats it was seen in
    of: int                            # beats compared
    times: int = 0                     # occurrences, for a phrase

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _say(key: str, beats: int, of: int, times: int) -> str:
    if key == "cut_last_sentence":
        return f"you cut the last sentence of a paragraph in {beats} of {of} beats"
    if key.startswith("replaced:"):
        return f"you replaced “{key.split(':', 1)[1]}” {times} times"
    return {"shorter_sentences": f"you shortened the sentences in {beats} of {of} beats",
            "longer_sentences": f"you lengthened the sentences in {beats} of {of} beats",
            "cut_adverbs": f"you cut adverbs ending in -ly in {beats} of {of} beats",
            "cut_length": f"you cut the beat by more than a tenth in {beats} of {of} beats",
            }.get(key, f"{key} in {beats} of {of} beats")


def noticed(per_beat: Sequence[Dict[str, Any]], *, skip: Sequence[str] = ()) -> List[Habit]:
    """Changes seen in at least :data:`AT_LEAST` beats, the most seen first."""
    of = len([c for c in per_beat if c is not None])
    seen: Dict[str, List[int]] = {}
    for c in per_beat:
        for k, v in (c or {}).items():
            seen.setdefault(k, []).append(int(v or 0))
    out = []
    for k, vals in seen.items():
        if k in skip:
            continue
        beats = sum(1 for v in vals if v)
        if beats >= AT_LEAST:
            out.append(Habit(k, _say(k, beats, of, sum(vals)), beats, of, sum(vals)))
    out.sort(key=lambda h: (-h.beats, h.key))
    return out


# ── Kept beside the project ────────────────────────────────────────────

def _data(project: Any) -> Optional[Dict[str, Any]]:
    from src.data import drafted_text
    r = drafted_text.read(project)
    return None if r.unreadable else r.data


def record(project: Any, chapter_id: str, beat: str, original: str, accepted: str) -> bool:
    """Keep one beat's changes (nothing when nothing changed)."""
    c = changes(original, accepted)
    if not c:
        return False
    from src.data import drafted_text
    data = _data(project)
    if data is None:
        return False
    data.setdefault("changes", []).append({"chapter_id": chapter_id, "beat": beat, "changes": c})
    return drafted_text._save(project, data)


def to_offer(project: Any) -> List[Habit]:
    """Habits noticed and not yet kept or refused."""
    data = _data(project) or {}
    h = data.get("habits") or {}
    skip = [x["key"] for x in h.get("kept", [])] + list(h.get("refused", []))
    rows = [r.get("changes") for r in data.get("changes", []) or []]
    return noticed(rows, skip=skip)


def offer_words(habits: Sequence[Habit]) -> str:
    if not habits:
        return ""
    n = len(habits)
    head = (f"I have noticed {'one thing' if n == 1 else f'{n} things'} you change in my "
            "drafts:")
    return "\n".join([head] + [f"- {h.words}" for h in habits] + ["", " · ".join(LINKS)])


def keep(project: Any, habits: Sequence[Habit]) -> bool:
    from src.data import drafted_text
    data = _data(project)
    if data is None:
        return False
    h = data.setdefault("habits", {})
    kept = h.setdefault("kept", [])
    have = {x["key"] for x in kept}
    for x in habits:
        if x.key not in have:
            kept.append(x.as_dict())
    return drafted_text._save(project, data)


def said_no(project: Any, habits: Sequence[Habit]) -> bool:
    from src.data import drafted_text
    data = _data(project)
    if data is None:
        return False
    refused = data.setdefault("habits", {}).setdefault("refused", [])
    refused += [x.key for x in habits if x.key not in refused]
    return drafted_text._save(project, data)


def kept(project: Any) -> List[Habit]:
    data = _data(project) or {}
    return [Habit(**{k: v for k, v in x.items() if k in Habit.__dataclass_fields__})
            for x in (data.get("habits") or {}).get("kept", [])]


def drop(project: Any, key_or_words: str) -> bool:
    from src.data import drafted_text
    data = _data(project)
    if data is None:
        return False
    kept_ = (data.get("habits") or {}).get("kept", [])
    low = key_or_words.lower()
    left = [x for x in kept_ if x["key"].lower() != low and low not in x["words"].lower()]
    if len(left) == len(kept_):
        return False
    data["habits"]["kept"] = left
    return drafted_text._save(project, data)


def as_rules(project: Any) -> List[str]:
    """The kept habits as lines for the voice brief."""
    out = []
    for h in kept(project):
        if h.key == "cut_last_sentence":
            out.append("End a paragraph on its strongest sentence; do not add a closing line.")
        elif h.key.startswith("replaced:"):
            out.append(f"Do not write “{h.key.split(':', 1)[1]}”.")
        elif h.key == "shorter_sentences":
            out.append("Keep sentences shorter than you would.")
        elif h.key == "cut_adverbs":
            out.append("Use few adverbs ending in -ly.")
        elif h.key == "cut_length":
            out.append("Write leaner: say it once.")
    return out

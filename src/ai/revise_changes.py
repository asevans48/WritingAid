"""What a revision changed, change by change (A.29, 4 Dec).

A :class:`Change` holds the writer's words (``old``), the revision's
(``new``), the notes it answers, its state and enough of the text round
it to be found again after the writer has typed elsewhere, typed inside
it, or put another change back. Changes are whole sentences: a change
never starts or ends mid-sentence, so what is highlighted reads as a
unit, and two edits in one sentence are one change.

* :func:`between` lists the changes from the writer's text to the
  revision's (a diff over sentences; a line break inside a paragraph is
  not a sentence's end, and re-wrapping is not a change).
* :func:`find` says where a change is now, or None when its words are
  gone (said, never guessed); :func:`track` keeps its anchor current.
* :func:`accept`, :func:`rewritten`, :func:`put_back` (the span and the
  writer's words), :func:`put_back_text`, :func:`accept_all`,
  :func:`put_all_back`, :func:`share`, :func:`pending`.

No Qt; the editor's side is A.30's.
"""

from __future__ import annotations

import difflib
import re
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

STATES = ("pending", "accepted", "put_back", "rewritten")
KINDS = ("replace", "insert", "cut")
CONTEXT = 40          # characters kept each side to find a change again


@dataclass
class Change:
    old: str
    new: str
    kind: str = "replace"
    notes: List[str] = field(default_factory=list)
    state: str = "pending"
    anchor: str = ""            # the words now in the text (``new`` until rewritten)
    before: str = ""            # text just before it
    after: str = ""             # text just after it
    at: int = 0                 # where it was last found
    versions: List[str] = field(default_factory=list)
    flag: str = ""              # A.31: a join still reading badly, said in the review
    id: str = field(default_factory=lambda: "c" + uuid.uuid4().hex[:8])

    def __post_init__(self):
        if not self.anchor:
            self.anchor = self.new

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Change":
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})

    @property
    def open(self) -> bool:
        return self.state in ("pending", "rewritten")


# ── Listing the changes ───────────────────────────────────────────────

def _spans(text: str) -> List[Tuple[int, int]]:
    from src.ai.revise_notes import sentence_spans
    return sentence_spans(text)


def _key(s: str) -> str:
    return " ".join((s or "").split())


def between(before: str, after: str,
            notes_by_span: Sequence[Tuple[int, int, str]] = ()) -> List[Change]:
    """The changes from ``before`` (the writer's) to ``after`` (the
    revision): one per run of changed sentences. ``notes_by_span`` gives
    note ids by their (start, end) in ``before``."""
    a_sp, b_sp = _spans(before), _spans(after)
    a_keys = [_key(before[s:e]) for s, e in a_sp]
    b_keys = [_key(after[s:e]) for s, e in b_sp]
    out: List[Change] = []
    sm = difflib.SequenceMatcher(None, a_keys, b_keys, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        a0 = a_sp[i1][0] if i1 < i2 else (a_sp[i1 - 1][1] if i1 else 0)
        a1 = a_sp[i2 - 1][1] if i1 < i2 else a0
        if j1 < j2:
            b0, b1 = b_sp[j1][0], b_sp[j2 - 1][1]
        else:                                        # a cut: the join where it was
            b0 = b1 = b_sp[j1 - 1][1] if j1 else 0
        kind = "insert" if i1 == i2 else "cut" if j1 == j2 else "replace"
        if kind == "cut" and i1:                     # the space before it goes with it
            a0 = a_sp[i1 - 1][1]
        elif kind == "insert" and j1:                # and comes with an added sentence
            b0 = b_sp[j1 - 1][1]
        ids = [nid for s, e, nid in notes_by_span if s < a1 and e > a0 or (s == e == a0)]
        out.append(Change(old=before[a0:a1], new=after[b0:b1], kind=kind,
                          notes=list(dict.fromkeys(ids)), anchor=after[b0:b1],
                          before=after[max(0, b0 - CONTEXT):b0], after=after[b1:b1 + CONTEXT],
                          at=b0))
    return out


# ── Finding a change again ────────────────────────────────────────────

def _near(hits: List[int], at: int) -> Optional[int]:
    return min(hits, key=lambda i: abs(i - at)) if hits else None


def find(change: Change, text: str) -> Optional[Tuple[int, int]]:
    """Where ``change``'s words are in ``text`` now; None when they are gone."""
    text = text or ""
    words = change.anchor
    if words:
        if text[change.at:change.at + len(words)] == words:
            return change.at, change.at + len(words)
        hits = [m.start() for m in re.finditer(re.escape(words), text)]
        if len(hits) > 1:
            fits = [h for h in hits if (change.before and text[:h].endswith(change.before[-12:]))
                    or (change.after and text[h + len(words):].startswith(change.after[:12]))]
            hits = fits or hits
        h = _near(hits, change.at)
        if h is not None:
            return h, h + len(words)
    # typed inside: the text round it is still there, the middle is not
    lead, tail = change.before[-24:], change.after[:24]
    if not lead.strip() and not tail.strip():
        return None
    starts = [m.end() for m in re.finditer(re.escape(lead), text)] if lead.strip() else []
    ends = [m.start() for m in re.finditer(re.escape(tail), text)] if tail.strip() else []
    s = _near(starts, change.at)
    if s is None:
        return None
    if not words:                                    # a cut: the join itself
        if not tail.strip() or text[s:].startswith(tail):
            return s, s
        return None
    e = min((x for x in ends if x >= s), default=None)
    if e is None:
        return None
    if e - s > 3 * max(len(words), 40) + 200:        # too far apart to be this change
        return None
    if not _overlaps(words, text[s:e]):                 # its words were deleted
        return None
    return s, e


def _overlaps(a: str, b: str) -> bool:
    wa, wb = set(re.findall(r"\w+", a.lower())), set(re.findall(r"\w+", b.lower()))
    return bool(wa) and len(wa & wb) >= max(1, len(wa) // 3)


def track(change: Change, text: str) -> bool:
    """Find ``change`` and keep its anchor and place current. False when
    it is lost."""
    hit = find(change, text)
    if hit is None:
        return False
    s, e = hit
    change.at, change.anchor = s, text[s:e]
    change.before, change.after = text[max(0, s - CONTEXT):s], text[e:e + CONTEXT]
    return True


def lost(changes: Sequence[Change], text: str) -> List[Change]:
    """The open changes whose words cannot be found: said, never guessed."""
    return [c for c in changes if c.open and find(c, text) is None]


# ── What the writer does with them ────────────────────────────────────

def accept(change: Change) -> None:
    change.state = "accepted"


def rewritten(change: Change, new_text: str) -> None:
    change.state = "rewritten"
    change.anchor = new_text


def put_back(change: Change, text: str) -> Optional[Tuple[int, int, str]]:
    """(start, end, the writer's words) to put in place of the change's
    span; None when the change is lost."""
    hit = find(change, text)
    if hit is None:
        return None
    return hit[0], hit[1], change.old


def put_back_text(change: Change, text: str) -> Optional[str]:
    """``text`` with the change put back; the change marked. None when lost."""
    pb = put_back(change, text)
    if pb is None:
        return None
    s, e, old = pb
    change.state = "put_back"
    return text[:s] + old + text[e:]


def accept_all(changes: Sequence[Change]) -> int:
    n = 0
    for c in changes:
        if c.open:
            accept(c)
            n += 1
    return n


def put_all_back(changes: Sequence[Change], text: str) -> Tuple[str, List[Change]]:
    """Every open change put back, from the end of the text backwards (so
    one does not move another): (the text, the changes that were lost)."""
    placed = []
    missing = []
    for c in changes:
        if not c.open:
            continue
        hit = find(c, text)
        (placed.append((hit, c)) if hit else missing.append(c))
    for (s, e), c in sorted(placed, key=lambda p: p[0][0], reverse=True):
        text = text[:s] + c.old + text[e:]
        c.state = "put_back"
    return text, missing


def pending(changes: Sequence[Change]) -> List[Change]:
    return [c for c in changes if c.open]


def share(changes: Sequence[Change], text: str) -> float:
    """The share of the chapter's words in changes not put back."""
    total = len((text or "").split())
    if not total:
        return 0.0
    changed = sum(len(c.anchor.split()) or len(c.old.split()) for c in changes
                  if c.state != "put_back")
    return min(1.0, changed / total)

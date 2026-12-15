"""What one search found (piece X.4).

* :class:`Item`: one thing found: its id (``kind:source id``, as the
  index has it), kind, name, the text that is sent (trimmed and with
  private values taken out), its rank and score, the parts of its score
  (X.6 fills them; today the one part is the word match), and why it is
  there ("match", or "neighbour of …" for one reached through the
  knowledge graph);
* :class:`Found`: the items in the order they are sent, how many were
  left out and why, and

  - :meth:`Found.text`: the labelled text to send. Each item says what it
    is ("FROM YOUR WORLD", "FROM EARLIER CHAPTERS", "REFERENCE, not your
    story"), never under another block's heading;
  - :meth:`Found.record`: the same without any text and without any name:
    the task, and each item's kind, rank, score and parts, and a short
    key made from its id by a hash (for X.5, which ties the writer's
    marks to it).

No Qt here.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

from src.ai import search_kinds as sk


@dataclass
class Item:
    id: str
    kind: str
    name: str
    text: str
    rank: int = 0
    score: float = 0.0
    parts: Dict[str, float] = field(default_factory=dict)
    why: str = "match"
    via: str = ""                  #: how a neighbour was reached ("via ally_of from …")
    related: str = ""              #: its knowledge-graph line, when the task shows one
    group: str = ""                #: the task's group it came from (the chat's keys)
    trimmed: bool = False
    source: str = ""               #: a library article's source ("wikipedia")
    built: int = 0                 #: X.8: its place in its list as built (before any correction)
    tune: float = 0.0              #: X.8: its learned correction (applied, or "would have")
    pinned: bool = False           #: X.8: put first at the writer's word (Something missing)

    @property
    def key(self) -> str:
        return hashlib.sha1(self.id.encode("utf-8")).hexdigest()[:12]


def label(kind: str, project: Any = None, later: bool = True) -> str:
    """What an item of ``kind`` is, said for the model."""
    if kind in sk.REFERENCE or kind == "library":
        return "REFERENCE, not your story"
    if kind in sk.CHARACTER:
        return "FROM YOUR CHARACTERS"
    if kind in sk.CHAPTER:
        many = "chapters"
        try:
            from src.models import project_kind
            many = project_kind.word(project, "chapter", plural=True) or many
        except Exception:
            pass
        return f"FROM {'YOUR' if later else 'EARLIER'} {many.upper()}"
    if kind in sk.WORLD:
        return "FROM YOUR WORLD"
    if kind in sk.PLOT:
        return "FROM YOUR PLOT"
    return "FROM YOUR PROJECT"


@dataclass
class Found:
    task: str
    items: List[Item] = field(default_factory=list)
    left_out: Dict[str, int] = field(default_factory=dict)   #: why → how many
    style: str = "blocks"
    room: int = 0
    used: int = 0
    project: Any = None
    later: bool = True
    query_names: List[str] = field(default_factory=list)   #: X.5: kept for the writer's marks, never logged
    query_terms: int = 0                                     #: X.5: how many distinctive words were asked for
    at_your_word: List[Dict[str, str]] = field(default_factory=list)   #: X.8: left out or put first ({item, kind, name, what})
    tuning: Dict[str, Any] = field(default_factory=dict)     #: X.8: what levels 2 and 3 did (or would have), for the log

    def __bool__(self) -> bool:
        return bool(self.items)

    def __repr__(self) -> str:                 # short: no text, no project
        return f"Found({self.task}: {len(self.items)} items, {self.used} of {self.room} tokens)"

    @property
    def ids(self) -> List[str]:
        return [i.id for i in self.items]

    def _block(self, it: Item, headings: bool) -> str:
        if self.style == "lines":
            what = f"{label(it.kind, self.project, self.later)} · {it.kind}" if headings else it.kind
            head = f"  - [{what}] {it.name or '(unnamed)'}"
            if it.via:
                head += f"  ({it.via})"
            rel = f"  (related: {it.related})" if it.related else ""
            return f"{head}: {it.text}{rel}"
        what = (it.source or "wikipedia").upper() if it.kind == "library" else it.kind.upper()
        head = f"[{what}: {it.name}"
        if headings:
            head = f"[{label(it.kind, self.project, self.later)} · {what}: {it.name}"
        if it.via:
            head += f"  ({it.via})"
        rel = f"Relationships: {it.related}\n" if it.related else ""
        return f"{head}]\n{it.text}\n{rel}"

    def blocks(self, group: Optional[str] = None, headings: bool = True) -> List[str]:
        return [self._block(i, headings) for i in self.items
                if group is None or i.group == group]

    def text(self, headings: bool = True, group: Optional[str] = None) -> str:
        """The labelled text to send ("" when nothing was found)."""
        blocks = self.blocks(group, headings)
        if not blocks:
            return ""
        if self.style == "lines":
            return "\n".join(blocks)
        return "RELEVANT CONTEXT:\n\n" + "\n---\n".join(blocks)     # gather.HEAD

    def record(self) -> Dict[str, Any]:
        """What was found, with no text and no names."""
        return {
            "task": self.task,
            "room": int(self.room),
            "used": int(self.used),
            "left_out": dict(self.left_out),
            "items": [{"key": i.key, "kind": i.kind, "rank": i.rank,
                       "score": round(float(i.score), 6),
                       "parts": {k: round(float(v), 6) for k, v in i.parts.items()
                                 if isinstance(v, (int, float))},
                       "why": "neighbour" if i.why != "match" else "match",
                       "trimmed": bool(i.trimmed)}
                      for i in self.items],
        }


def merge(task: str, founds: Sequence[Found]) -> Found:
    out = Found(task=task)
    for f in founds:
        out.items.extend(f.items)
        for k, v in f.left_out.items():
            out.left_out[k] = out.left_out.get(k, 0) + v
        out.room += f.room
        out.used += f.used
    return out

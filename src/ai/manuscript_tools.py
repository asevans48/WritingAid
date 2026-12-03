"""Tools a model calls to work through a long manuscript (piece A.2, 2 Dec).

The writer: "create tools for the models to grab chapters and instructions
for iteration through large manuscripts … help the ai models be as
powerful as possible with task chunking, compacting, and rules".

Three tags, used as the chat's other lookups are (``project_lookup``: the
model writes the tag with JSON inside, the app runs it and feeds the
result back as the next turn):

* ``<manuscript_map>{}</manuscript_map>``: every chapter in order with its
  number, title, words, point of view and one line on it, and how many
  words the model can read at once. The way to plan the reading.
* ``<read_chapter>{"ref": "3", "part": 1}</read_chapter>``: a chapter's
  whole text, in parts sized to the model's room (:func:`set_part_chars`),
  each ending with the tag for the next part.
* ``<find_in_manuscript>{"query": "the brass key"}</find_in_manuscript>``:
  every place the words appear, chapter by chapter, with the sentence
  around them. For continuity questions without reading everything.

Handlers take ``(params, project, rag_search)`` and never raise.
"""

from __future__ import annotations

import re
import threading
from typing import Any, Callable, Dict, List, Optional

TAGS = ("manuscript_map", "read_chapter", "find_in_manuscript")
DEFAULT_PART_CHARS = 24_000           # about 6,000 tokens: a small model's part
MAX_HITS = 24

_local = threading.local()            # per chat run: the parts' size


def set_part_chars(n: int) -> None:
    """The size of one part of a chapter for this run (the model's room)."""
    _local.part_chars = max(4_000, int(n or DEFAULT_PART_CHARS))


def part_chars() -> int:
    return int(getattr(_local, "part_chars", DEFAULT_PART_CHARS) or DEFAULT_PART_CHARS)


def _chapters(project: Any) -> List[Any]:
    try:
        return list(project.manuscript.chapters or [])
    except Exception:
        return []


def _words(text: str) -> int:
    return len((text or "").split())


def _find(chapters: List[Any], ref: Any) -> Optional[Any]:
    ref = str(ref or "").strip()
    if not ref:
        return None
    m = re.search(r"\d+", ref)
    if m:
        n = int(m.group(0))
        hit = next((c for c in chapters if getattr(c, "number", None) == n), None)
        if hit is not None:
            return hit
        if 1 <= n <= len(chapters):              # numbered by position only
            return chapters[n - 1]
    low = ref.lower()
    return next((c for c in chapters if (c.title or "").lower() == low), None) or \
        next((c for c in chapters if low in (c.title or "").lower()), None)


def _parts(text: str, size: int) -> List[str]:
    """``text`` in parts of about ``size`` characters, cut at paragraphs
    (else sentences) so no part ends mid-sentence."""
    text = (text or "").strip()
    if len(text) <= size:
        return [text]
    out: List[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + size)
        if end < len(text):
            cut = text.rfind("\n\n", start + size // 2, end)
            if cut < 0:
                cut = max(text.rfind(". ", start + size // 2, end),
                          text.rfind("? ", start + size // 2, end),
                          text.rfind("! ", start + size // 2, end))
                cut = cut + 1 if cut >= 0 else end
            end = cut
        out.append(text[start:end].strip())
        start = end
    return [p for p in out if p]


def _one_line(ch: Any) -> str:
    plan = getattr(ch, "planning", None)
    for field in ("description", "outline"):
        got = (getattr(plan, field, "") or "").strip() if plan is not None else ""
        if got:
            return " ".join(got.split())[:180]
    text = (getattr(ch, "content", "") or "").strip()
    first = re.split(r"(?<=[.!?])\s", text, maxsplit=1)[0] if text else ""
    return ("Opens: " + " ".join(first.split())[:160]) if first else "(no text yet)"


def handle_manuscript_map(params: Dict[str, Any], project: Any,
                          rag_search: Optional[Callable] = None) -> str:
    chapters = _chapters(project)
    if not chapters:
        return "(no chapters in this project)"
    total = 0
    lines = []
    for i, ch in enumerate(chapters, 1):
        words = _words(getattr(ch, "content", ""))
        total += words
        plan = getattr(ch, "planning", None)
        pov = (getattr(plan, "pov_character", "") or "").strip() if plan is not None else ""
        parts = len(_parts(getattr(ch, "content", "") or "", part_chars()))
        lines.append(f"Ch{getattr(ch, 'number', i)}: {ch.title or '(untitled)'} · {words:,} words"
                     + (f" · {parts} parts" if parts > 1 else "")
                     + (f" · POV {pov}" if pov else "") + f"\n    {_one_line(ch)}")
    per_part = part_chars() // 6
    head = (f"MANUSCRIPT MAP: {len(chapters)} chapters, {total:,} words. One read gives about "
            f"{per_part:,} words; read with <read_chapter>{{\"ref\": \"N\"}}</read_chapter>.")
    return head + "\n" + "\n".join(lines)


def handle_read_chapter(params: Dict[str, Any], project: Any,
                        rag_search: Optional[Callable] = None) -> str:
    chapters = _chapters(project)
    if not chapters:
        return "(no chapters in this project)"
    ref = params.get("ref") or params.get("chapter") or params.get("number") or \
        params.get("title") or ""
    ch = _find(chapters, ref)
    if ch is None:
        known = ", ".join(f"Ch{getattr(c, 'number', i)}" for i, c in enumerate(chapters, 1))
        return f"(read_chapter: no chapter matched '{ref}'. Chapters: {known})"
    parts = _parts(getattr(ch, "content", "") or "", part_chars())
    try:
        part = int(params.get("part") or 1)
    except (TypeError, ValueError):
        part = 1
    part = min(max(1, part), len(parts))
    num = getattr(ch, "number", "?")
    head = (f"CHAPTER {num}: {ch.title or '(untitled)'} · part {part} of {len(parts)} · "
            f"{_words(getattr(ch, 'content', '')):,} words in all")
    body = parts[part - 1] if parts and parts[0] else "(this chapter has no text yet)"
    tail = (f"\n(Next: <read_chapter>{{\"ref\": \"{num}\", \"part\": {part + 1}}}</read_chapter>)"
            if part < len(parts) else "\n(End of the chapter.)")
    return f"{head}\n{body}{tail}"


def handle_find_in_manuscript(params: Dict[str, Any], project: Any,
                              rag_search: Optional[Callable] = None) -> str:
    query = str(params.get("query") or params.get("q") or params.get("text") or "").strip()
    if not query:
        return "(find_in_manuscript: missing 'query')"
    rx = re.compile(re.escape(query), re.IGNORECASE)
    hits: List[str] = []
    count = 0
    for i, ch in enumerate(_chapters(project), 1):
        text = getattr(ch, "content", "") or ""
        for m in rx.finditer(text):
            count += 1
            if len(hits) < MAX_HITS:
                a, b = max(0, m.start() - 150), min(len(text), m.end() + 150)
                hits.append(f"Ch{getattr(ch, 'number', i)}: …{' '.join(text[a:b].split())}…")
    if not count:
        return f"(find_in_manuscript: '{query}' is not in the manuscript)"
    more = f"\n({count - len(hits)} more not shown)" if count > len(hits) else ""
    return f"'{query}' appears {count} time{'s' if count != 1 else ''}:\n" + \
        "\n".join(hits) + more


HANDLERS = {"manuscript_map": handle_manuscript_map, "read_chapter": handle_read_chapter,
            "find_in_manuscript": handle_find_in_manuscript}

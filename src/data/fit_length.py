"""Fit to length (piece G.11): where a part is over its target (F.3), the
sections in order with their words or minutes, and which are longest
against the others, so the writer can choose where to cut.

Nothing is cut for the writer: the screen opens the existing Improve
window on the section the writer picks (``title_variants_ui``), and any
change goes through the editor as every Improve change does.

* **Over:** the part's length in the project's unit (spoken minutes, with
  G.6's timed breaks, for a Video series or a Podcast; words for an
  article) above the high end of "Each <part>" (``runtime.target``). No
  target, or only a lower end: never over.
* **Sections:** the ``#`` heading lines; with fewer than two, the scene
  breaks; with fewer than two of those, the paragraphs. A section's span is
  its text after its heading line.
* **Longest:** a section at least half as long again as the average of the
  others (at most three); when none is, the single longest.

No Qt. Nothing here writes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, List, Optional, Tuple

from src.data import runtime

LONG = 1.5          # half as long again as the others' average
MOST = 3


@dataclass
class Section:
    number: int
    title: str
    start: int            # the span Improve opens on (Python indices)
    end: int
    words: int
    minutes: float
    longest: bool = False
    times: float = 0.0    # against the others' average

    def size(self, project: Any) -> str:
        """"640 words, about 4 min" or "640 words"."""
        w = f"{self.words:,} word" + ("" if self.words == 1 else "s")
        return f"{w}, {runtime.fmt_minutes(self.minutes)}" if runtime.timed(project) else w


def over(project: Any, text: str) -> Optional[str]:
    """"about 27 min + 1 min of breaks, 3 min over your target of 18–25 min"
    when the part is over its target; None otherwise (and for a Novel)."""
    if not runtime.applies(project):
        return None
    t = runtime.target(project, runtime.CHAPTER)
    if not t or t[1] is None:
        return None
    words = len((text or "").split())
    timed = runtime.timed_words(project, text or "")
    pause = runtime.break_seconds(project, text or "")
    m = runtime.measure(project, words, timed) + pause / 60.0
    shown = round(m) if runtime.timed(project) else int(m)
    if shown <= t[1]:
        return None
    head = runtime.time_part(project, words, timed) + runtime.break_part(project, text)
    if not runtime.timed(project):
        head = f"{words:,} words ({head})"
    return (f"{head}, {runtime.beside(project, m, t)} of "
            f"{runtime.fmt_target(project, t)}")


def _spans(text: str) -> List[Tuple[str, int, int]]:
    """(title, start, end) for each section of ``text``."""
    from src.data import script_marks as sm
    heads = list(sm.HEADING_RE.finditer(text))
    if heads:
        out = []
        if text[:heads[0].start()].strip():
            out.append(("", 0, heads[0].start()))
        for i, h in enumerate(heads):
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            body = h.end() + 1 if h.end() < len(text) else h.end()
            out.append((h.group(0).lstrip(" \t#").strip(), body, end))
        if len(out) >= 2:
            return out
    try:
        from src.utils.markdown_editor import SCENE_BREAKS
    except Exception:
        SCENE_BREAKS = {"***", "---", "* * *"}
    out, at = [], 0
    for m in re.finditer(r"^.*$", text, re.M):
        if m.group(0).strip() in SCENE_BREAKS:
            out.append(("", at, m.start()))
            at = m.end() + 1
    if out:
        out.append(("", at, len(text)))
        out = [s for s in out if text[s[1]:s[2]].strip()]
        if len(out) >= 2:
            return out
    out = []
    for m in re.finditer(r"[^\n]+(?:\n(?!\s*\n)[^\n]+)*", text):
        if m.group(0).strip():
            out.append(("", m.start(), m.end()))
    return out


def _first_words(text: str, n: int = 6) -> str:
    words = text.split()
    return " ".join(words[:n]) + (" …" if len(words) > n else "")


def sections(project: Any, text: str) -> List[Section]:
    """The part's sections in order, the longest marked."""
    text = (text or "").replace("\r\n", "\n")
    out: List[Section] = []
    for i, (title, start, end) in enumerate(_spans(text), 1):
        while start < end and text[start].isspace():
            start += 1
        while end > start and text[end - 1].isspace():
            end -= 1
        body = text[start:end]
        if not body.strip():
            continue
        words = len(body.split())
        mins = runtime.minutes(project, runtime.timed_words(project, body)) \
            + runtime.break_seconds(project, body) / 60.0
        out.append(Section(len(out) + 1, title or f"“{_first_words(body)}”", start, end,
                           words, mins))
    if len(out) < 2:
        return out
    timed = runtime.timed(project)
    size = [s.minutes if timed else float(s.words) for s in out]
    total = sum(size)
    for s, v in zip(out, size):
        rest = (total - v) / (len(out) - 1)
        s.times = v / rest if rest > 0 else 0.0
    ranked = sorted((s for s in out if s.times >= LONG), key=lambda s: -s.times)[:MOST]
    if not ranked:
        ranked = [max(out, key=lambda s: s.times)]
    for s in ranked:
        s.longest = True
    return out


def find(project: Any, text: str, number: int, title: str) -> Optional[Section]:
    """The section shown as ``number`` with ``title``, in the text as it is
    now (None when it has changed so it can't be found)."""
    found = [s for s in sections(project, text) if s.title == title]
    return next((s for s in found if s.number == number), found[0] if found else None)

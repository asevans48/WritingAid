"""The two-column script and the shot list (piece G.3).

A video script is read as **what is said beside what is shown**. This
module reads a script the way F.4's one parser (``script_marks``) does and
lays it out in rows:

* each spoken line is a row: its speaker, the words said (cues and the
  label left out, exactly as ``script_marks.spoken_text`` leaves them out),
  and beside them every cue inside the line, and every cue on its own
  line just before it ("the cue sits in or before the words");
* a heading (``## Cold open``) is a row of its own, across both columns;
* cues with no words after them in their section (the end of a script, or
  just before a heading) are a row with nothing said;
* each row has its time: the spoken words before it at the project's pace
  (F.3; the same figure as the cue list's).

**The shot list** is the cue list grouped by kind of cue, as a checklist
with times: for a Video series B-roll, visual, on-screen text, graphic,
music, sound and ad breaks; for a Podcast, the **sound sheet**: music,
sound and ad breaks (and G.6's breaks, each with its length when it has
one). Notes (to yourself or the crew) are left out of both.

Only Video series and Podcast scripts (``script_marks.applies``); for any
other kind every function returns nothing. Nothing here writes a file or
changes a script. No Qt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Optional, Sequence, Tuple

from src.data import script_marks as sm

VIDEO, PODCAST = "video_series", "podcast"
SHOT_GROUPS = {
    VIDEO: ("B-ROLL", "VISUAL", "TEXT", "GFX", "MUSIC", "SOUND", "AD BREAK", "BREAK"),
    PODCAST: ("MUSIC", "SOUND", "AD BREAK", "BREAK"),
}
SHOT_NAMES = {VIDEO: "Shot list", PODCAST: "Sound sheet"}
BOX = "☐"


@dataclass
class Row:
    """One row of the two columns."""
    start: int                      # offset of the row's first character in the script
    end: int                        # offset after its last
    seconds: int                    # the spoken time before it (F.3)
    said: str = ""                  # the words said, cues and the label left out
    speaker: str = ""               # the label as written ("HOST"), or ""
    shown: List[sm.Cue] = field(default_factory=list)
    heading: str = ""               # a section's heading: a row across both columns

    @property
    def time(self) -> str:
        return sm.fmt_time(self.seconds)

    @property
    def is_heading(self) -> bool:
        return bool(self.heading)


def applies(project: Any) -> bool:
    return sm.applies(project)


def kind(project: Any) -> str:
    from src.models import project_kind as pk
    return pk.kind_of(project) if applies(project) else ""


def rows(project: Any, text: str) -> List[Row]:
    """The script as rows, in order. Empty for a Novel (or no text)."""
    if not text or not applies(project):
        return []
    from src.data import runtime
    from src.utils.markdown_editor import SCENE_BREAKS
    text = text.replace("\r\n", "\n")
    cues = {c.start: c for c in sm.cue_list(project, text)}
    timed_breaks = [c for c in cues.values() if c.length]

    pace = runtime.pace(project)               # read once: a long script has a thousand rows (E.11)

    def at(start: int) -> int:                 # G.6: later times move on by a break's length
        return runtime.seconds(project, words, pace) + sum(c.length for c in timed_breaks
                                                     if c.start < start)
    out: List[Row] = []
    pending: List[sm.Cue] = []
    pending_at = -1
    words = 0
    pos = 0

    def flush() -> None:
        nonlocal pending, pending_at
        if pending:
            last = pending[-1]
            close = text.find("]", last.start)
            out.append(Row(pending_at, close + 1 if close >= 0 else last.start,
                           at(pending_at), shown=list(pending)))
        pending, pending_at = [], -1

    for line in text.split("\n"):
        start, end = pos, pos + len(line)
        pos = end + 1
        bare = line.strip()
        if not bare or bare in SCENE_BREAKS:
            continue
        if sm.HEADING_RE.fullmatch(line):
            flush()
            out.append(Row(start, end, at(start), heading=bare.lstrip("#").strip()))
            continue
        inline = [cues[m.start() + start] for m in sm.CUE_RE.finditer(line)
                  if m.start() + start in cues]
        said = " ".join(sm.spoken_text(project, line).split())
        if not said:
            if inline:
                if not pending:
                    pending_at = start
                pending.extend(inline)
            continue
        label = sm.speaker_of(project, line)
        row_start = pending_at if pending else start
        out.append(Row(row_start, end, at(row_start), said,
                       label.name if label is not None else "", pending + inline))
        pending, pending_at = [], -1
        words += len(said.split())
    flush()
    return out


def has_cues(found: Sequence[Row]) -> bool:
    return any(r.shown for r in found)


def cue_words(c: sm.Cue) -> str:
    """"B-roll: the pier at night", "Ad break"."""
    return f"{c.label}: {c.body}" if c.body else c.label


def said_words(r: Row) -> str:
    return f"{r.speaker}: {r.said}" if r.speaker else r.said


def summary(project: Any, found: Sequence[Row]) -> str:
    """"14 lines said, 6 cues, about 2:10." (or the no-cue line)."""
    from src.data import runtime
    lines = sum(1 for r in found if r.said)
    cues = sum(len(r.shown) for r in found)
    words = sum(len(r.said.split()) for r in found)
    length = sm.fmt_time(runtime.seconds(project, words))
    bits = f"{lines} line{'s' if lines != 1 else ''} said"
    if cues:
        bits += f", {cues} cue{'s' if cues != 1 else ''}"
    return f"{bits}, about {length}."


def no_cues_line(project: Any) -> str:
    from src.models import project_kind as pk
    return pk.say(project, "No cues in this chapter yet, so there is nothing to show beside "
                           "the words. Add one with 🎬 Cue or speaker (Ctrl+Shift+K).")


def as_text(project: Any, found: Sequence[Row], title: str = "") -> str:
    """The two columns as tab-separated lines (time, said, shown), to paste
    into a spreadsheet or a document."""
    head = [f"{title}: two columns" if title else "Two columns", "Time\tSaid\tShown"]
    out = []
    for r in found:
        if r.is_heading:
            out.append(f"{r.time}\t## {r.heading}\t")
        else:
            out.append(f"{r.time}\t{said_words(r)}\t" + "; ".join(cue_words(c) for c in r.shown))
    return "\n".join(head + out)


# ── The shot list ──────────────────────────────────────────────────────

def shot_name(project: Any) -> str:
    return SHOT_NAMES.get(kind(project), "Shot list")


def shot_groups(project: Any, text: str) -> List[Tuple[str, List[sm.Cue]]]:
    """(the kind's words, its cues in order) for each kind of cue the
    script has, in the shot list's order. Empty for a Novel."""
    k = kind(project)
    if not k or not text:
        return []
    cues = sm.cue_list(project, text)
    out = []
    for cue_kind in SHOT_GROUPS.get(k, ()):
        these = [c for c in cues if c.kind == cue_kind]
        if these:
            out.append((sm.CUE_WORDS[cue_kind], these))
    return out


def shot_list_text(project: Any, text: str, title: str = "") -> str:
    """The shot list (or sound sheet) as a checklist::

        Cold Case: shot list
        B-roll (2)
        ☐ 0:00  the pier at night, rain  (Cold open)
        ☐ 1:12  the call log  (The call)
    """
    name = shot_name(project)
    head = f"{title}: {name.lower()}" if title else name
    groups = shot_groups(project, text)
    if not groups:
        what = "music, sound or ad breaks" if kind(project) == PODCAST else \
            "B-roll, on-screen text, graphics, music or sound"
        return f"{head}\n(no {what} in the script yet)"
    blocks = [head]
    for words, cues in groups:
        lines = [f"{words} ({len(cues)})"]
        for c in cues:
            body = c.body
            if c.length:                       # G.6: a break's length
                body = f"{c.what} ({sm.fmt_length(c.length)})" if c.what else \
                    sm.fmt_length(c.length)
            row = f"{BOX} {c.time}" + (f"  {body}" if body else "")
            if c.section:
                row += f"  ({c.section})"
            lines.append(row)
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


__all__ = ("Row", "rows", "has_cues", "cue_words", "said_words", "summary", "no_cues_line",
           "as_text", "shot_name", "shot_groups", "shot_list_text", "SHOT_GROUPS",
           "SHOT_NAMES", "applies")

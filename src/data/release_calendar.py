"""One release calendar: every part of every manuscript, by date (piece G.15).

A hybrid project (G.1) holds a novel, its podcast and its video series;
each manuscript has its own series page (F.13). This module puts every
part of every manuscript in one list, ordered by publish date, the undated
ones after in their own order (the manuscripts in the project's order,
then each one's parts in order). Each row has its manuscript, its kind's
word ("Chapter", "Episode", "Video"), status, length and link, and the
part it is adapted from or adapted as (G.2).

Nothing new is stored: every date, status and link is F.13's
(``series_status``; an article's date is its package's Date), so a date
changed in either view is the same date. The calendar exports as CSV and
as an ``.ics`` file of the publish dates (titles only: no text, notes or
links). No model; nothing fetched from any site. No Qt.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.data import series_status as ss
from src.models import project_kind as pk


@dataclass
class Row:
    scope: Optional[str]                 # None: the main manuscript
    chapter: Any
    manuscript: str                      # its manuscript's name
    kind: str                            # its manuscript's kind
    word: str                            # "Chapter", "Episode", "Video" (its kind's)
    when: Optional[date]                 # the publish date, when it reads as one
    date_text: str                       # as stored ("" for none)
    status: str                          # ss.STATUSES
    status_label: str                    # "Recorded", or "Filed" for an article
    link: str
    order: int                           # its place in the project's own order
    adapted_from: List[str] = field(default_factory=list)   # source chapter ids
    adapted_as: List[str] = field(default_factory=list)     # adaptation chapter ids

    @property
    def chapter_id(self) -> str:
        return str(getattr(self.chapter, "id", "") or "")

    @property
    def title(self) -> str:
        return getattr(self.chapter, "title", "") or ""

    @property
    def number(self) -> int:
        return int(getattr(self.chapter, "number", 0) or 0)

    @property
    def part(self) -> str:
        """"Episode 1" (its kind's word and its number)."""
        return self.word + (f" {self.number}" if self.number else "")

    @property
    def name(self) -> str:
        """"Episode 1 “Low Tide”"."""
        return self.part + (f" “{self.title}”" if self.title else "")


def manuscripts_with_parts(project: Any) -> List[Tuple[Optional[str], Any]]:
    try:
        return [(s or None, ms) for s, ms in project.iter_manuscripts()
                if getattr(ms, "chapters", None)]
    except Exception:
        return []


def offered(project: Any) -> bool:
    """The choice is shown: two or more manuscripts have parts."""
    return project is not None and len(manuscripts_with_parts(project)) > 1


def rows(project: Any) -> List[Row]:
    """Every part of every manuscript: dated ones by date (a tie in the
    project's order), then the undated ones in the project's order."""
    if project is None:
        return []
    links = _links(project)
    out: List[Row] = []
    n = 0
    for scope, ms in manuscripts_with_parts(project):
        try:
            name = project.scope_label(scope) or ""
        except Exception:
            name = ""
        with pk.as_manuscript(project, scope):
            kind = pk.kind_of(project)
            word = pk.word(project, "chapter", capital=True)
            for ch in ms.chapters:
                cid = str(getattr(ch, "id", "") or "")
                text = ss.publish_date(project, cid)
                st = ss.status(project, scope, ch)
                out.append(Row(scope=scope, chapter=ch, manuscript=name, kind=kind, word=word,
                               when=ss.parse_date(text) if text else None, date_text=text,
                               status=st, status_label=ss.label(project, st),
                               link=ss.link(project, cid), order=n,
                               adapted_from=links[0].get(cid, []),
                               adapted_as=links[1].get(cid, [])))
                n += 1
    out.sort(key=lambda r: (r.when is None, r.when or date.min, r.order))
    return out


def _links(project: Any) -> Tuple[Dict[str, List[str]], Dict[str, List[str]]]:
    """({adaptation: [sources]}, {source: [adaptations]}) for G.2's links."""
    froms: Dict[str, List[str]] = {}
    ases: Dict[str, List[str]] = {}
    try:
        from src.data import adapted_from as af
        for l in af.all_links(project):
            froms.setdefault(l.adaptation, []).append(l.source)
            ases.setdefault(l.source, []).append(l.adaptation)
    except Exception as e:
        print(f"[release calendar] links: {e}")
    return froms, ases


def find(all_rows: Sequence[Row], chapter_id: str) -> Optional[Row]:
    return next((r for r in all_rows if r.chapter_id == chapter_id), None)


def pair_text(all_rows: Sequence[Row], row: Row) -> str:
    """"from “The Pier” (Night Shift)" / "as “Low Tide” (The Fall)": the
    other part by its title, so no other kind's word is shown ("" for
    none)."""
    def named(cid: str) -> str:
        other = find(all_rows, cid)
        if other is None:
            return ""
        what = f"“{other.title}”" if other.title else other.part
        return f"{what} ({other.manuscript})"
    bits = []
    froms = [t for t in (named(c) for c in row.adapted_from) if t]
    ases = [t for t in (named(c) for c in row.adapted_as) if t]
    if froms:
        bits.append("from " + ", ".join(froms))
    if ases:
        bits.append("as " + ", ".join(ases))
    return "; ".join(bits)


# ── What is next, across every manuscript ──────────────────────────────

def next_row(all_rows: Sequence[Row]) -> Optional[Tuple[Row, str, str]]:
    """(the row, where it stands, the status it goes to next): the first
    row in the calendar's order not yet at the next status (the lowest one
    any part is at, plus one). None when every part is published."""
    if not all_rows:
        return None
    low = min(ss.level(r.status) for r in all_rows)
    if low >= ss.level(ss.PUBLISHED):
        return None
    for r in all_rows:
        if ss.level(r.status) == low:
            return r, r.status, ss.STATUSES[low + 1]
    return None


def published(all_rows: Sequence[Row]) -> int:
    return sum(1 for r in all_rows if r.status == ss.PUBLISHED)


def next_label(project: Any, row: Row, status: str) -> str:
    """A status in the row's own manuscript's words ("filed" for an article)."""
    with pk.as_manuscript(project, row.scope):
        return ss.label(project, status).lower()


# ── Exports ────────────────────────────────────────────────────────────

CSV_HEADERS = ("Publish date", "Part", "Title", "In", "Kind", "Status", "Length", "Link",
               "Adapted")


def length_of(project: Any, row: Row, live: Optional[Dict[str, str]] = None) -> Tuple[str, str]:
    """The length cell and its hover, in the row's manuscript's units."""
    with pk.as_manuscript(project, row.scope):
        return ss.length(project, [row.chapter], live)


def to_csv(project: Any, all_rows: Optional[Sequence[Row]] = None) -> str:
    """The calendar as CSV: one row per part, in the calendar's order."""
    all_rows = rows(project) if all_rows is None else list(all_rows)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(CSV_HEADERS)
    for r in all_rows:
        length = length_of(project, r)[0]
        w.writerow([r.when.isoformat() if r.when else r.date_text, r.part, r.title,
                    r.manuscript, pk.label(r.kind), r.status_label,
                    "" if length == "—" else length, r.link, pair_text(all_rows, r)])
    return buf.getvalue()


def _ics_text(text: str) -> str:
    """RFC 5545 TEXT: backslash, semicolon, comma and line breaks escaped."""
    t = (text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return t.replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n")


def _fold(line: str) -> List[str]:
    """A content line folded at 75 octets (RFC 5545 §3.1), never inside a
    character."""
    out: List[str] = []
    cur, size, limit = "", 0, 75
    for ch in line:
        n = len(ch.encode("utf-8"))
        if size + n > limit:
            out.append(cur)
            cur, size, limit = " ", 1, 75
        cur += ch
        size += n
    out.append(cur)
    return out


def summary(row: Row) -> str:
    """An event's title: the part's title and its manuscript's ("Low Tide
    (The Fall)"); its kind's word and number when it has no title."""
    return f"{row.title or row.part} ({row.manuscript})" if row.manuscript else \
        (row.title or row.part)


def to_ics(project: Any, all_rows: Optional[Sequence[Row]] = None,
           stamp: Optional[datetime] = None) -> str:
    """The publish dates as an iCalendar file: one all-day event per dated
    part, its title only (no text, notes or links). CRLF line endings."""
    all_rows = rows(project) if all_rows is None else list(all_rows)
    now = (stamp or datetime.now(timezone.utc)).astimezone(timezone.utc)
    dtstamp = now.strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//WritingAid//Release calendar//EN",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
    pid = str(getattr(project, "id", "") or getattr(project, "name", "") or "project")
    pid = "".join(c for c in pid if c.isalnum() or c in "-_") or "project"
    for r in all_rows:
        if r.when is None:
            continue
        lines += ["BEGIN:VEVENT",
                  f"UID:{r.chapter_id or r.order}-{r.when:%Y%m%d}@{pid}.writingaid",
                  f"DTSTAMP:{dtstamp}",
                  f"DTSTART;VALUE=DATE:{r.when:%Y%m%d}",
                  f"DTEND;VALUE=DATE:{(r.when + timedelta(days=1)):%Y%m%d}",
                  f"SUMMARY:{_ics_text(summary(r))}",
                  "TRANSP:TRANSPARENT",
                  "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "".join(part + "\r\n" for line in lines for part in _fold(line))

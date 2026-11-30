"""Where each part of a series stands (piece F.13).

A series is made over months: the Critique's scorecard gains a few
columns, one row per part (a chapter: a video, an episode, a part, an
article), saying where it stands, how long it is, its video or link and
its publish date, and a line saying what is next. Nothing is fetched from
any site; the writer types the link and the date.

**The statuses** (F.0 §9 question 7, answered 26 November 2026):
planned, drafted, revised, recorded (for Editorial series and Journalism
it reads **filed**), published. Only **planned**, **recorded** and
**published** are stored. **Drafted** and **revised** come from what
exists (one source of truth): a part with no text is planned; one at the
Copyedit or Proof stage (3.1: the story's revisions, structure, scene and
line, are behind it) is revised; any other part with text is drafted.

**Stored** in ``<project>.kind.json`` (F.0 §4) under ``"series"``,
through ``runtime._update`` (every other key kept; never written for a
file from a newer app; the file is never created to hold nothing)::

    {"series": {"shown": true,
                "chapters": {"<chapter id>": {"status": "recorded",
                                              "link": "https://…",
                                              "date": "2026-12-01"}}}}

* Keyed by chapter id alone, so a part keeps its status when it moves
  (D.10). On an id clash ``chapter_move`` copies the entry to the new id
  (``copy_chapters``, never over an entry already there).
* ``"shown"`` is written only when it differs from the kind's start: off
  for a Novel (offered), on for every other kind.
* An Editorial series' or Journalism part's date **is** its Article
  package's Date (F.12: ``article_package.DATE`` in
  ``<project>.submission.json``), not a second field: set here, it is set
  there (the earlier text kept in Earlier versions).

No Qt.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from src.data import runtime
from src.models import project_kind as pk

KEY = "series"
PLANNED, DRAFTED, REVISED, RECORDED, PUBLISHED = (
    "planned", "drafted", "revised", "recorded", "published")
STATUSES = (PLANNED, DRAFTED, REVISED, RECORDED, PUBLISHED)
STORED = (PLANNED, RECORDED, PUBLISHED)          # drafted and revised follow the stage
REVISED_STAGES = ("copyedit", "proof")
LABELS = {PLANNED: "Planned", DRAFTED: "Drafted", REVISED: "Revised",
          RECORDED: "Recorded", PUBLISHED: "Published"}
FILED_KINDS = ("editorial_series", "journalism")
TEXT_FIELDS = ("link", "date")
_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December")


# ── Words ──────────────────────────────────────────────────────────────

def label(project: Any, status: str) -> str:
    """"Recorded", or "Filed" for an article."""
    if status == RECORDED and pk.kind_of(project) in FILED_KINDS:
        return "Filed"
    return LABELS.get(status, status.capitalize())


def is_article(project: Any) -> bool:
    return pk.kind_of(project) in FILED_KINDS


# ── Reading ────────────────────────────────────────────────────────────

def _part(project: Any) -> Dict[str, Any]:
    data = runtime.load(project) if project is not None else {}
    part = data.get(KEY)
    return part if isinstance(part, dict) else {}


def _chapters(project: Any) -> Dict[str, Dict[str, Any]]:
    ch = _part(project).get("chapters")
    return ch if isinstance(ch, dict) else {}


def default_shown(project: Any) -> bool:
    return pk.kind_of(project) != pk.NOVEL


def shown(project: Any) -> bool:
    """The columns are on: the writer's choice, else on for every kind but
    a Novel (where they are offered and off)."""
    if project is None:
        return False
    v = _part(project).get("shown")
    return v if isinstance(v, bool) else default_shown(project)


def entry(project: Any, chapter_id: str) -> Dict[str, str]:
    """{"status", "link", "date"} as stored ("" where none)."""
    e = _chapters(project).get(str(chapter_id)) or {}
    if not isinstance(e, dict):
        e = {}
    out = {k: str(e.get(k) or "") for k in TEXT_FIELDS}
    s = e.get("status")
    out["status"] = s if s in STORED else ""
    return out


def from_stage(project: Any, scope: Optional[str], chapter: Any) -> str:
    """What the part's text and stage say: planned (no text), revised
    (Copyedit or Proof), else drafted."""
    words = int(getattr(chapter, "word_count", 0) or 0)
    text = getattr(chapter, "content", "") or ""
    if not text.strip() and words <= 0:
        return PLANNED
    from src.ai import chapter_stages as cst
    try:
        stage = cst.stage_of(project, scope, getattr(chapter, "id", ""))
    except Exception:
        stage = ""
    return REVISED if stage in REVISED_STAGES else DRAFTED


def status(project: Any, scope: Optional[str], chapter: Any) -> str:
    """Where the part stands: the stored status, else its stage's."""
    stored = entry(project, getattr(chapter, "id", "")).get("status")
    return stored or from_stage(project, scope, chapter)


def level(s: str) -> int:
    return STATUSES.index(s) if s in STATUSES else 0


def link(project: Any, chapter_id: str) -> str:
    return entry(project, chapter_id)["link"]


def publish_date(project: Any, chapter_id: str) -> str:
    """The date as typed (ISO for a stored one); an article's is its
    package's Date once the writer set one, else ""."""
    if is_article(project):
        from src.ai import article_package as ap
        from src.data import submission_store as store
        e = store.document(project, store.chapter_scope(chapter_id), ap.DATE)
        return (e.get("text") or "").strip() if store.is_edited(e) else ""
    return entry(project, chapter_id)["date"]


def parse_date(text: str) -> Optional[date]:
    """"2026-12-01", "1 December 2026", "1 Dec 2026", "December 1, 2026",
    "1/12/2026" (day first). None when it isn't a date."""
    t = " ".join((text or "").replace(",", " ").split())
    if not t:
        return None
    for fmt in ("%Y-%m-%d", "%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y", "%d/%m/%Y",
                "%d.%m.%Y"):
        try:
            return datetime.strptime(t, fmt).date()
        except ValueError:
            continue
    return None


def long_date(d: date) -> str:
    """"1 December 2026" (as the Article package writes its Date)."""
    return f"{d.day} {_MONTHS[d.month - 1]} {d.year}"


def short_date(text: str) -> str:
    """"1 Dec 2026" for a cell; text that isn't a date as typed."""
    d = parse_date(text)
    return f"{d.day} {_MONTHS[d.month - 1][:3]} {d.year}" if d else (text or "")


# ── Lengths ────────────────────────────────────────────────────────────

def length(project: Any, chapters: Iterable[Any], live: Optional[Dict[str, str]] = None
           ) -> Tuple[str, str]:
    """(the cell's text, its hover): minutes for a Video series or a
    Podcast ("12 min"), words otherwise ("1,840"), and in the hover the
    words, the time and the target beside it (F.3)."""
    chapters = list(chapters)
    words, timed = runtime.chapter_timed_words(project, chapters, live)
    shown_words = runtime.shown_words(project, words, timed)
    head = f"{shown_words:,} word" + ("" if shown_words == 1 else "s")
    if words <= 0:
        return "—", "No text yet"
    if runtime.timed(project):
        m = runtime.minutes(project, timed)
        whole = round(m)
        cell = "under 1 min" if 0 < m < 1 else (f"{whole} min" if whole < 60 else
                                                 runtime.fmt_minutes(m).replace("about ", ""))
        tip = f"{head}, {runtime.fmt_minutes(m)} at {runtime.pace(project)} words a minute"
    else:
        cell = f"{words:,}"
        tip = head
        if runtime.read(project):
            tip += f", {runtime.time_part(project, words)}"
    return cell, tip


def length_target(project: Any, chapters: Iterable[Any], what: str,
                  live: Optional[Dict[str, str]] = None) -> str:
    """"within your target of 18–25 min", or "" with no target (a Novel)."""
    t = runtime.target(project, what)
    if not t:
        return ""
    words, timed = runtime.chapter_timed_words(project, list(chapters), live)
    m = runtime.measure(project, words, timed)
    return f"{runtime.beside(project, m, t)} of {runtime.fmt_target(project, t)}"


# ── What is next ───────────────────────────────────────────────────────

def next_part(project: Any, scope: Optional[str], chapters: Sequence[Any]
              ) -> Optional[Tuple[Any, str, str]]:
    """(the part, where it stands, the status it goes to next): the first
    part, in order, not yet at the next status (the lowest one any part is
    at, plus one). None when there are no parts or every one is published."""
    chapters = list(chapters)
    if not chapters:
        return None
    now = [status(project, scope, ch) for ch in chapters]
    low = min(level(s) for s in now)
    if low >= level(PUBLISHED):
        return None
    for ch, s in zip(chapters, now):
        if level(s) == low:
            return ch, s, STATUSES[low + 1]
    return None


def counts(project: Any, scope: Optional[str], chapters: Sequence[Any]) -> Dict[str, int]:
    out = {s: 0 for s in STATUSES}
    for ch in chapters:
        out[status(project, scope, ch)] += 1
    return out


# ── Writing ────────────────────────────────────────────────────────────

def _change_entry(project: Any, chapter_id: str, fields: Dict[str, str]) -> bool:
    if project is None or not chapter_id:
        return False
    cid = str(chapter_id)

    def change(data):
        part = data.get(KEY) if isinstance(data.get(KEY), dict) else {}
        chapters = part.get("chapters") if isinstance(part.get("chapters"), dict) else {}
        e = dict(chapters.get(cid) or {}) if isinstance(chapters.get(cid), dict) else {}
        for k, v in fields.items():
            v = (v or "").strip() if isinstance(v, str) else ""
            if v:
                e[k] = v
            else:
                e.pop(k, None)
        if e:
            chapters[cid] = e
        else:
            chapters.pop(cid, None)
        if chapters:
            part["chapters"] = chapters
        else:
            part.pop("chapters", None)
        if part:
            data[KEY] = part
        else:
            data.pop(KEY, None)
    return runtime._update(project, change)


def set_status(project: Any, chapter_id: str, value: str) -> bool:
    """Store planned, recorded or published; "" (or drafted, revised)
    lets the part follow its text and stage again."""
    return _change_entry(project, chapter_id, {"status": value if value in STORED else ""})


def set_link(project: Any, chapter_id: str, value: str) -> bool:
    """The part's link as typed ("" removes it)."""
    return _change_entry(project, chapter_id, {"link": (value or "").strip()})


def set_date(project: Any, chapter_id: str, value: str) -> bool:
    """The publish date ("" removes it). A date is stored as 2026-12-01;
    an article's goes into its package's Date as "1 December 2026", the
    text it replaces kept in Earlier versions. Text that isn't a date is
    refused (False)."""
    value = (value or "").strip()
    d = parse_date(value) if value else None
    if value and d is None:
        return False
    if is_article(project):
        return _set_article_date(project, chapter_id, long_date(d) if d else "")
    return _change_entry(project, chapter_id, {"date": d.isoformat() if d else ""})


def _set_article_date(project: Any, chapter_id: str, text: str) -> bool:
    from src.ai import article_package as ap
    from src.data import submission_store as store
    scope = store.chapter_scope(chapter_id)
    cur = store.document(project, scope, ap.DATE)
    if not text and not (cur.get("text") or "").strip():
        return True                                  # nothing there: nothing to write

    def change(data):
        d = store._doc(data, scope, ap.DATE)
        store._keep(d, text)
        d["text"] = text
        d.setdefault("generated", "")
        d.setdefault("source", "writer")
    return store.update(project, change)


def set_shown(project: Any, on: bool) -> bool:
    """Show or hide the columns; stored only when it differs from the kind's start."""
    def change(data):
        part = data.get(KEY) if isinstance(data.get(KEY), dict) else {}
        if bool(on) == default_shown(project):
            part.pop("shown", None)
        else:
            part["shown"] = bool(on)
        if part:
            data[KEY] = part
        else:
            data.pop(KEY, None)
    return runtime._update(project, change)


def copy_chapters(project: Any, renamed: Sequence[Tuple[str, str]]) -> Optional[bool]:
    """After a chapter move gave a chapter a new id: its entry is copied to
    the new id (never over an entry already there). None when nothing
    needed changing; else whether the file was saved."""
    stored = _chapters(project)
    todo = [(old, new) for old, new in (renamed or [])
            if old in stored and new not in stored]
    if not todo:
        return None

    def change(data):
        chapters = data[KEY]["chapters"]
        for old, new in todo:
            if new not in chapters and isinstance(chapters.get(old), dict):
                chapters[new] = dict(chapters[old])
    return runtime._update(project, change)


_URL = re.compile(r"^(https?://|www\.)\S+$", re.I)


def openable(text: str) -> Optional[str]:
    """The address to open for a typed link (web addresses only), or None."""
    t = (text or "").strip()
    if not _URL.match(t):
        return None
    return t if t.lower().startswith("http") else "https://" + t


# ── The package beside the status (F.15, as F.13 (c) recommended) ─────

def package_ready(project: Any, chapter_id: str) -> Tuple[List[str], List[str]]:
    """(ready, not yet): the part's own package documents (F.11's video or
    podcast package, F.12's article package) that have words of the
    writer's or the model's, and those still empty or only the template's
    prompts. The facts read from the script (timestamps, cues, speakers,
    transcript) and the byline and date (they follow the project) are left
    out. ([], []) for a Novel."""
    try:
        from src.ai import media_package as mp
        from src.data import submission_store as store
        docs = [d for d in mp.DOCS.get(pk.kind_of(project), ())
                if d not in mp.FACTS and d not in ("article_byline", "article_date")
                and d not in mp.NOT_PUBLISHED]                     # G.7: the guest sheet
        if not docs:
            return [], []
        scope = store.chapter_scope(chapter_id)
        prompt = re.compile(r"\[[^\[\]]*\](?!\()")
        ready, missing = [], []
        for d in docs:
            words = prompt.sub("", store.text(project, scope, d)).strip()
            (ready if words else missing).append(mp.LABELS.get(d, d))
        return ready, missing
    except Exception:
        return [], []

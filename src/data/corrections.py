"""Corrections to a published article (piece G.10).

For a part of an Editorial series or Journalism project whose status is
**Published** (F.13's series page), the Article package (F.12) gains one
more document, **Corrections**: one correction per paragraph, its date on
the first line, then what was wrong and what the article says now::

    28 November 2026
    What was wrong: The article said the dam failed in 1963.
    What it says now: The dam failed on 4 March 1962.

Export ▸ Export Article prints them at the end of the part, under
**Corrections**, newest first, when there are any; the series page marks
the part (✎ and how many). **The app never changes the article's text**:
the writer corrects it in Write; this is the record of what was corrected.

Stored as the part's document in ``<project>.submission.json`` (9.3's
store, ``submission_store``), under ``"article_corrections"``, like the
package's other documents (Earlier versions kept). Nothing is stored until
the document is opened. A correction counts only when both what was wrong
and what it says now are filled in (what is still a [bracketed] prompt is
left out), so the template alone, or an article with none, exports exactly
as before.

Corrections are meant for the reader: they go into the export, and nothing
private is in them. No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any, List, Optional

DOC = "article_corrections"
LABEL = "Corrections"
WRONG, NOW = "What was wrong:", "What it says now:"
_WRONG = re.compile(r"^\s*(?:what\s+was\s+wrong|wrong|was)\s*:\s*", re.I)
_NOW = re.compile(r"^\s*(?:what\s+it\s+says\s+now|now\s+it\s+says|it\s+says\s+now|now)\s*:\s*",
                  re.I)
_DATE = re.compile(r"^\s*(?:date|on)\s*:\s*", re.I)
_PROMPT = re.compile(r"\[[^\[\]]*\](?!\()")
PROMPTS = ("[what the article said]", "[what it says now]")


@dataclass
class Correction:
    date: str                       # as typed
    wrong: str
    now: str

    @property
    def when(self) -> Optional[date]:
        from src.data import series_status as ss
        return ss.parse_date(self.date)


def template(today: str) -> str:
    """The document when first opened: one correction to fill in."""
    return f"{today}\n{WRONG} {PROMPTS[0]}\n{NOW} {PROMPTS[1]}"


def new_block(today: str) -> str:
    """One more correction to fill in (``＋ Add a correction``)."""
    return template(today)


def _clean(text: str) -> str:
    return " ".join(_PROMPT.sub("", text or "").split())


def parse(text: str) -> List[Correction]:
    """The corrections in the document, in the order written. A paragraph
    with no "What was wrong:" or no "What it says now:" (or one still a
    prompt) is not a correction."""
    out: List[Correction] = []
    for block in re.split(r"\n\s*\n", (text or "").replace("\r\n", "\n")):
        when, wrong, now, field = [], [], [], None
        for line in block.split("\n"):
            if not line.strip():
                continue
            if _WRONG.match(line):
                field = wrong
                line = _WRONG.sub("", line, count=1)
            elif _NOW.match(line):
                field = now
                line = _NOW.sub("", line, count=1)
            elif field is None:
                field = when
                line = _DATE.sub("", line, count=1)
            field.append(line)
        c = Correction(_clean(" ".join(when)), _clean(" ".join(wrong)), _clean(" ".join(now)))
        if c.wrong and c.now:
            out.append(c)
    return out


def newest_first(items: List[Correction]) -> List[Correction]:
    """Dated ones newest first; one whose date can't be read after them, in
    the order written."""
    dated = [(c.when, -i, c) for i, c in enumerate(items) if c.when is not None]
    dated.sort(key=lambda t: (t[0], t[1]), reverse=True)
    return [c for _w, _i, c in dated] + [c for c in items if c.when is None]


def _end(text: str) -> str:
    text = text.strip()
    return text if not text or text[-1] in ".!?”’\")" else text + "."


def line(c: Correction) -> str:
    """One correction as the article prints it (Markdown bold for the date):
    "**28 November 2026.** What was wrong: … What it says now: …"."""
    head = f"**{_end(c.date)}** " if c.date else ""
    return f"{head}{WRONG} {_end(c.wrong)} {NOW} {_end(c.now)}"


# ── Per part ───────────────────────────────────────────────────────────

def is_article(project: Any) -> bool:
    try:
        from src.ai import article_package as ap
        return ap.applies(project)
    except Exception:
        return False


def stored_text(project: Any, chapter_id: str) -> str:
    from src.data import submission_store as store
    try:
        return store.text(project, store.chapter_scope(chapter_id), DOC)
    except Exception:
        return ""


def for_part(project: Any, chapter_id: str) -> List[Correction]:
    """The part's corrections, newest first (none for another kind)."""
    if project is None or not chapter_id or not is_article(project):
        return []
    return newest_first(parse(stored_text(project, chapter_id)))


def published(project: Any, chapter_id: str) -> bool:
    from src.data import series_status as ss
    return ss.entry(project, chapter_id)["status"] == ss.PUBLISHED


def offered(project: Any, scope: Optional[str]) -> bool:
    """Whether the Article package shows Corrections for ``scope``: one part
    of an article kind whose status is Published, or one that already has
    corrections written (they never disappear with a status change)."""
    from src.data import submission_store as store
    cid = store.chapter_of(scope)
    if project is None or cid is None or not is_article(project):
        return False
    return published(project, cid) or bool(stored_text(project, cid).strip())

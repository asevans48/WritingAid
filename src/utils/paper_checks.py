"""Checks for a paper (piece Z.16; articles_and_papers.md, *The sixth kind*).

What can be checked in an academic paper with no model, for the Critique's
report offered for this kind under the name **Form** (``hook_report``,
where Lede & Kicker is for an article) and for the References list:

* :func:`measures`: the rows of the Form report for one paper, in four
  groups: citations with no reference (``citations.loose``, with the
  section each is in); references never cited in this paper (by
  ``references.short``); the abstract's words against its length line, and
  how many things in it the paper does not hold (Z.14's check, counted);
  for each section its length against its form's and its outline's empty
  cards (Z.6's first two measures). Each row carries a link to its place.
* :func:`not_cited`: the references no link anywhere in the project cites,
  for the References list's "Not cited" (:func:`list_details`).

Rows are measures, sentences in a report: never flags, never in the
scorecard. Reading writes nothing. No Qt, no model.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

LABEL = "Form"                         # the report's name for a paper (``hook_report_ui``)
NOT_CITED = "Not cited"
LOOSE = "Citations with no reference"
UNCITED = "References not cited in this paper"
ABSTRACT = "The abstract"
SECTIONS = "Each section"
GROUPS = (LOOSE, UNCITED, ABSTRACT, SECTIONS)

#: ``analysis:`` link actions (``analysis_menu.on_link`` hands them to
#: ``paper_checks_ui.on_link``).
REF_LINK = "paper-ref"
ABSTRACT_LINK = "paper-abstract"


@dataclass
class Row:
    group: str
    text: str
    link: str = ""                     # wa-goto:… or analysis:paper-…:…
    note: str = ""


def for_paper(project: Any) -> bool:
    """Academic writing."""
    try:
        from src.models import project_kind as pk
        return project is not None and pk.kind_of(project) == "academic"
    except Exception:                                       # noqa: BLE001
        return False


def paper_of(project: Any, chapter: Any) -> Tuple[Optional[str], Any]:
    """(the scope, the manuscript) of the paper ``chapter`` is a section of;
    (None, the main manuscript) when it is in none."""
    from src.data import publishing_goal as pg
    cid = getattr(chapter, "id", None)
    try:
        for scope, _name, ms in pg.manuscripts(project):
            if any(getattr(c, "id", None) == cid for c in getattr(ms, "chapters", None) or []):
                return scope, ms
    except Exception as e:                                  # noqa: BLE001
        print(f"[paper checks] {e}")
    return None, getattr(project, "manuscript", None)


def _sections(project: Any, manuscript: Any) -> List[Tuple[int, Any, str]]:
    """(number, chapter, title) for each section, part pages left out."""
    from src.ai import media_package as mp
    from src.export.compilation import is_part
    out = []
    for i, ch in enumerate(getattr(manuscript, "chapters", None) or [], 1):
        if is_part(ch):
            continue
        out.append((i, ch, mp.chapter_title(project, ch, i)))
    return out


def _goto(chapter: Any, passage: str = "") -> str:
    from src.ai.text_links import SCHEME
    from urllib.parse import quote
    return f"{SCHEME}:{quote(str(getattr(chapter, 'id', '') or ''), safe='')}?q=" \
           f"{quote((passage or '')[:300], safe='')}"


def opening(text: str, words: int = 6) -> str:
    """The section's first words, exactly as typed (where its link goes)."""
    import re
    for line in (text or "").splitlines():
        if line.strip():
            ends = [m.end() for m in re.finditer(r"\S+", line)][:words]
            return line[len(line) - len(line.lstrip()):ends[-1]] if ends else ""
    return ""


# ── Citations ──────────────────────────────────────────────────────────

def citer_over(project: Any, manuscript: Any):
    """A ``citations.Citer`` run over the paper's sections (on copies): its
    ``cited`` ids and its ``loose`` (chapter id, words)."""
    from src.data import citations
    citer = citations.Citer(project)
    for _n, ch, _title in _sections(project, manuscript):
        citer.text(ch, str(getattr(ch, "content", "") or ""))
    return citer


def not_cited(project: Any) -> Set[str]:
    """The ids of references that no link anywhere in the project cites (a
    link whose words read as a mark for it); empty for any kind but
    Academic writing."""
    if not for_paper(project):
        return set()
    from src.data import citations
    from src.data import source_links as sl
    try:
        refs = citations.references(project)
    except Exception as e:                                  # noqa: BLE001
        print(f"[paper checks] {e}")
        return set()
    out = set()
    for r in refs:
        uses = sl.uses(project, r["id"])
        if not any(citations.is_citation(link, refs) for _scope, _ch, link in uses):
            out.add(r["id"])
    return out


def list_details(details: str, sid: str, uncited: Set[str]) -> str:
    """The References list's line: "Not cited" where "n places" or "not
    used yet" would be, for a reference no link cites."""
    if sid not in uncited:
        return details
    rest = [d for d in details.split(" · ")[1:] if d]
    return " · ".join([NOT_CITED] + rest)


# ── The rows ───────────────────────────────────────────────────────────

def measures(project: Any, scope: Optional[str], manuscript: Any = None) -> List[Row]:
    """The Form report's rows for the paper ``scope`` (``manuscript``, found
    from the scope when not given), group by group."""
    from src.data import citations, references
    from src.data import sources_store as store
    if manuscript is None:
        manuscript = _manuscript(project, scope)
    sections = _sections(project, manuscript)
    by_id = {str(getattr(ch, "id", "")): (ch, title) for _n, ch, title in sections}
    rows: List[Row] = []
    citer = citer_over(project, manuscript)

    for cid, words in citer.loose:
        ch, title = by_id.get(cid, (None, ""))
        rows.append(Row(LOOSE, f"“{words}” in {title}" if title else f"“{words}”",
                        _goto(ch, words) if ch is not None else ""))

    refs = citations.references(project)
    shorts = references.short_all([s for s in store.sources(project)
                                   if references.is_reference(s)])
    for r in refs:
        if r["id"] not in citer.cited:
            rows.append(Row(UNCITED, shorts.get(r["id"]) or r.get("name", "") or r["id"],
                            f"analysis:{REF_LINK}:{r['id']}"))

    rows += _abstract_rows(project, scope, sections)

    from src.utils import form_measures as fm
    for _n, ch, title in sections:
        text = str(getattr(ch, "content", "") or "")
        for m in fm.measures(project, ch, text)[:2]:      # the length, the empty cards
            rows.append(Row(SECTIONS, f"{title}: {m.label.lower()}, {m.value}",
                            _goto(ch, opening(text)), m.note))
    return rows


def _manuscript(project: Any, scope: Optional[str]) -> Any:
    from src.data import publishing_goal as pg
    from src.data import submission_store as sstore
    for s, _name, ms in pg.manuscripts(project):
        if sstore.scope_key(s) == sstore.scope_key(scope):
            return ms
    return getattr(project, "manuscript", None)


def _abstract_rows(project: Any, scope: Optional[str],
                   sections: List[Tuple[int, Any, str]]) -> List[Row]:
    from src.ai import paper_package as pp
    from src.data import submission_store as sstore
    at = sstore.scope_key(scope)
    link = f"analysis:{ABSTRACT_LINK}:{at}"
    text = pp.abstract(project, at)
    low, high = pp.limits(sstore.text(project, at, pp.ABSTRACT))
    n = len(text.split())
    if not n:
        return [Row(ABSTRACT, f"Not written yet ({low} to {high} words)", link)]
    note = ""
    if n > high:
        note = f"{n - high} over the limit."
    elif n < low:
        note = f"{low - n} under the length."
    out = [Row(ABSTRACT, f"{n} words, against {low} to {high}", link, note)]
    paper = "\n\n".join(str(getattr(ch, "content", "") or "") for _n, ch, _t in sections)
    missing = pp.not_in_paper(text, paper)
    if missing:
        from src.ai import reporting_check as rc
        said: List[str] = []
        for w, _what, _t in (rc.row(m) for m in missing):
            if f"“{w}”" not in said:
                said.append(f"“{w}”")
        out.append(Row(ABSTRACT, f"{len(said)} thing{'s' if len(said) != 1 else ''} in it "
                       "the paper does not hold", link, ", ".join(said[:8]) + "."))
    else:
        out.append(Row(ABSTRACT, "Nothing in it that the paper does not hold", link))
    return out


# ── The report ─────────────────────────────────────────────────────────

def lines(rows: List[Row]) -> List[str]:
    """The report's lines (markdown): a heading for each group with rows,
    one line a row with its link."""
    out: List[str] = ["_Measured without a model, for the whole paper. Each line is a "
                      "measure to look at, not an issue; ↗ goes to its place._"]
    for g in GROUPS:
        mine = [r for r in rows if r.group == g]
        out += ["", f"### {g}"]
        if not mine:
            out.append("- None." if g in (LOOSE, UNCITED) else "- Nothing to measure yet.")
            continue
        for r in mine:
            go = f" [↗ go to]({r.link})" if r.link else ""
            note = r.note.strip()
            if note and note[-1] not in ".!?”":
                note += "."
            out.append(f"- {r.text}." + (f" {note}" if note else "") + go)
    return out


def summary(rows: List[Row]) -> str:
    loose = sum(1 for r in rows if r.group == LOOSE)
    unc = sum(1 for r in rows if r.group == UNCITED)
    bits = [f"{loose} citation{'s' if loose != 1 else ''} with no reference",
            f"{unc} reference{'s' if unc != 1 else ''} not cited"]
    return "The paper's form: " + "; ".join(bits) + "."


def fill(section: Any, project: Any, chapter: Any, manuscript: Any = None) -> None:
    """The Form report for the paper ``chapter`` is in (``HookAnalyzer.run``'s
    call line for this kind): sentences only, never findings, metrics or the
    scorecard."""
    scope, ms = paper_of(project, chapter)
    rows = measures(project, scope, ms if ms is not None else manuscript)
    section.narrative = "\n".join(lines(rows)).strip()
    section.summary = summary(rows)

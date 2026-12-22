"""A source's details as a reference (piece Z.12).

A reference is a source with details: who wrote it, the year, the title,
where it appeared, its pages, a DOI. The details are **optional keys on
the source itself**, in ``<project>.sources.json`` (F.7's file), each
absent until the writer fills it in or a file brought in holds it::

    {"id": "s3f9a…", "name": "Shaw, 2025", "type": "article", …,
     "authors": [{"family": "Shaw", "given": "Rosa"},
                 {"literal": "Ashford Water Board"}],
     "year": "2025", "title": "Reservoir levels and council votes",
     "container": "Journal of Invented Hydrology", "volume": "12",
     "issue": "3", "pages": "44–61", "doi": "10.5555/invented.1",
     "bib_key": "shaw2025", "extra": {"month": "mar"}}

The file keeps a key it does not know, and a kind of source it does not
know "as it is" (``sources_store._clean``), so an older copy of the app
that opens the file and saves a source keeps every detail (Z.12 step 8).

``format_version`` stays 1: nothing is moved or renamed. A source with no
details is written exactly as before.

**Private stays private.** ``reach`` and ``notes`` stay private (F.7).
``extra`` (what a ``.bib`` or ``.ris`` file held that the app has no field
for: a Zotero note, a file's place on this computer) is never public and
never sent: it goes back only into a ``.bib`` file the writer writes out.
The details themselves are public (``sources_store.public``); a ``doi`` or
``url`` only for a source on the record.

``short`` ("Shaw, 2025") and ``short_all`` (with a, b where two are alike)
are worked out each time and never stored.

No Qt.
"""

from __future__ import annotations

import re
import uuid
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.data import sources_store as store

# The details, in the order they are shown and written out.
DETAILS: Tuple[str, ...] = (
    "authors", "year", "title", "container", "volume", "issue", "pages", "publisher",
    "place", "edition", "editors", "doi", "url", "accessed", "bib_key", "extra")
PEOPLE = ("authors", "editors")            # lists of {"family", "given"} or {"literal"}
TEXT_DETAILS = tuple(d for d in DETAILS if d not in PEOPLE and d != "extra")
LINKS = ("doi", "url")                     # public only for a source on the record
NOT_PUBLIC = ("bib_key", "extra")          # the file's own; never in an export or a prompt

# The details on screen (``reference_details``), in order: (key, label, hint).
SHOWN: Tuple[Tuple[str, str, str], ...] = (
    ("authors", "Authors", "One a line: Family, Given. A body (a council) as it is."),
    ("year", "Year", "2025"),
    ("title", "Title", "Reservoir levels and council votes"),
    ("container", "Journal or book", "Journal of Invented Hydrology"),
    ("volume", "Volume", "12"),
    ("issue", "Issue", "3"),
    ("pages", "Pages", "44–61"),
    ("publisher", "Publisher", "Ashford University Press"),
    ("place", "Place", "Ashford"),
    ("edition", "Edition", "2nd"),
    ("editors", "Editors", "One a line: Family, Given."),
    ("doi", "DOI", "10.5555/invented.1"),
    ("url", "Web address", "https://example.org/report"),
    ("accessed", "Accessed", "12 Nov 2026"),
)


# ── People ─────────────────────────────────────────────────────────────

def person(text: str) -> Optional[Dict[str, str]]:
    """"Shaw, Rosa" → family and given; "Rosa Shaw" → the last word is the
    family name; a body ("Ashford Water Board", or anything typed in
    double braces) is kept whole."""
    t = " ".join((text or "").split()).strip(" ;")
    if not t:
        return None
    if t.startswith("{") and t.endswith("}"):
        return {"literal": t.strip("{} ")}
    if "," in t:
        family, given = t.split(",", 1)
        family, given = family.strip(), given.strip()
        out = {"family": family}
        if given:
            out["given"] = given
        return out
    return {"literal": t}


def people(text: str) -> List[Dict[str, str]]:
    """One person a line (the page's box)."""
    out = []
    for line in (text or "").splitlines():
        p = person(line)
        if p:
            out.append(p)
    return out


def person_text(p: Dict[str, Any]) -> str:
    if not isinstance(p, dict):
        return str(p or "")
    if p.get("literal"):
        return str(p["literal"])
    fam, giv = str(p.get("family") or ""), str(p.get("given") or "")
    return f"{fam}, {giv}" if giv else fam


def people_text(ps: Any) -> str:
    return "\n".join(person_text(p) for p in (ps or []) if p)


def family(p: Dict[str, Any]) -> str:
    if not isinstance(p, dict):
        return str(p or "")
    return str(p.get("literal") or p.get("family") or "").strip()


# ── Reading ────────────────────────────────────────────────────────────

def details(source: Dict[str, Any]) -> Dict[str, Any]:
    """The details a source holds (copies), in ``DETAILS`` order."""
    out: Dict[str, Any] = {}
    for k in DETAILS:
        v = (source or {}).get(k)
        if k in PEOPLE:
            if isinstance(v, list) and v:
                out[k] = [dict(p) for p in v if isinstance(p, dict)]
        elif k == "extra":
            if isinstance(v, dict) and v:
                out[k] = dict(v)
        elif isinstance(v, (str, int)) and str(v).strip():
            out[k] = str(v).strip()
    return out


def is_reference(source: Dict[str, Any]) -> bool:
    """A source of a reference's kind, or any source with a detail."""
    if not isinstance(source, dict):
        return False
    return source.get("type") in store.REFERENCE_TYPES or bool(details(source))


def _first_words(title: str, n: int = 3) -> str:
    words = re.findall(r"[\w’'-]+", title or "")
    return " ".join(words[:n])


def _names(source: Dict[str, Any]) -> str:
    authors = details(source).get("authors") or []
    fams = [family(a) for a in authors if family(a)]
    if not fams:
        t = details(source).get("title") or store.shown_name(source)
        return _first_words(t) or "No author"
    if len(fams) == 1:
        return fams[0]
    if len(fams) == 2:
        return f"{fams[0]} & {fams[1]}"
    return f"{fams[0]} et al."


def year_of(source: Dict[str, Any]) -> str:
    y = str(details(source).get("year") or "")
    m = re.search(r"\d{4}", y)
    return m.group(0) if m else "n.d."


def short(source: Dict[str, Any]) -> str:
    """"Shaw, 2025"; "Shaw & Okafor, 2025"; "Shaw et al., 2025"; no author:
    the title's first words; no year: "n.d."."""
    return f"{_names(source)}, {year_of(source)}"


def short_all(sources: Iterable[Dict[str, Any]]) -> Dict[str, str]:
    """{id: short}, with a, b, c after the year where two shorts are the
    same (in the order of their titles). Worked out each time, never
    stored."""
    rows = [s for s in sources if isinstance(s, dict) and s.get("id")]
    plain = {s["id"]: short(s) for s in rows}
    seen: Dict[str, List[str]] = {}
    for s in rows:
        seen.setdefault(plain[s["id"]], []).append(s["id"])
    out = dict(plain)
    titles = {s["id"]: str(details(s).get("title") or s.get("name") or "").lower() for s in rows}
    for key, ids in seen.items():
        if len(ids) < 2:
            continue
        # by title, as APA orders them (the list's order where two titles are alike)
        for n, sid in enumerate(sorted(ids, key=lambda i: (titles[i], ids.index(i)))):
            out[sid] = key + "abcdefghijklmnopqrstuvwxyz"[n % 26]
    return out


def offered_name(fields: Dict[str, Any]) -> str:
    """A reference's name offered from its authors, year and title, while
    the writer's name is empty: "Shaw 2025, Reservoir levels"."""
    s = dict(fields or {})
    authors = s.get("authors") or []
    fams = [family(a) for a in authors if family(a)]
    head = fams[0] + (" et al." if len(fams) > 2 else (f" & {fams[1]}" if len(fams) == 2 else "")) \
        if fams else ""
    year = re.search(r"\d{4}", str(s.get("year") or ""))
    bits = " ".join(x for x in (head, year.group(0) if year else "") if x)
    title = _first_words(str(s.get("title") or ""), 6)
    return ", ".join(x for x in (bits, title) if x)


# ── Writing ────────────────────────────────────────────────────────────

def _clean_value(key: str, value: Any) -> Any:
    """The value to keep, or None to remove the key (emptied)."""
    if key in PEOPLE:
        if isinstance(value, str):
            value = people(value)
        if not isinstance(value, list):
            return None
        kept = []
        for p in value:
            if isinstance(p, dict):
                q = {k: " ".join(str(v).split()) for k, v in p.items()
                     if k in ("family", "given", "literal") and str(v or "").strip()}
                if q:
                    kept.append(q)
        return kept or None
    if key == "extra":
        if not isinstance(value, dict):
            return None
        kept = {str(k): str(v) for k, v in value.items() if str(v or "").strip()}
        return kept or None
    if value is None:
        return None
    text = " ".join(str(value).split())
    return text or None


def apply(source: Dict[str, Any], fields: Dict[str, Any]) -> bool:
    """Set ``fields`` (details only) on ``source`` in place; an emptied one
    is removed. True when something changed."""
    changed = False
    for k, v in fields.items():
        if k not in DETAILS:
            continue
        new = _clean_value(k, v)
        if new is None:
            if k in source:
                source.pop(k)
                changed = True
        elif source.get(k) != new:
            source[k] = new
            changed = True
    return changed


def set_details(project: Any, sid: str, **fields: Any) -> bool:
    """Change some of a source's details through the store's own
    ``_update`` (its lock, its newer-version rule). True when saved."""
    def change(data):
        for s in data[store.SOURCES]:
            if s.get("id") != sid:
                continue
            if not apply(s, fields):
                return False
            s["changed"] = store.now()
            return True
        return False
    return store._update(project, change)


def add_many(project: Any, entries: List[Dict[str, Any]]) -> List[str]:
    """Add several references with one write: each entry is
    ``{"name", "type", "details"}``. Returns the new ids ([] when nothing
    was saved)."""
    made: List[Dict[str, Any]] = []
    for e in entries or []:
        kind = e.get("type") if e.get("type") in store.TYPES else "document"
        d = dict(e.get("details") or {})
        name = (e.get("name") or "").strip() or offered_name(d) or "Reference"
        s: Dict[str, Any] = {"id": "s" + uuid.uuid4().hex[:12], "name": name, "type": kind,
                             "about": "", "date": "", "reach": "", "on_record": True,
                             "notes": "", "added": store.now(), "changed": store.now()}
        apply(s, d)
        made.append(s)
    if not made:
        return []

    def change(data):
        data[store.SOURCES].extend(made)
    return [s["id"] for s in made] if store._update(project, change) else []


# ── What is public ─────────────────────────────────────────────────────

def public_details(source: Dict[str, Any]) -> Dict[str, Any]:
    """The details that may leave the computer: all but ``bib_key`` and
    ``extra``; ``doi`` and ``url`` only on the record."""
    d = details(source)
    for k in NOT_PUBLIC:
        d.pop(k, None)
    if source.get("on_record") is False:
        for k in LINKS:
            d.pop(k, None)
    return d


# What a reference manager keeps of the writer's own: notes, a file's place.
PRIVATE_EXTRA = ("annote", "annotation", "file", "files", "note", "n1", "n2", "l1", "l4")


def private_values(project: Any) -> List[str]:
    """A reference's own notes and file places brought in from a ``.bib`` or
    ``.ris`` file (in ``extra``): private values, taken out of whatever is
    sent to a model (``private_terms``), as a source's notes are."""
    out: List[str] = []
    try:
        for s in store.sources(project):
            extra = s.get("extra")
            if isinstance(extra, dict):
                out += [str(v) for k, v in extra.items()
                        if str(k).lower() in PRIVATE_EXTRA and str(v or "").strip()]
    except Exception:
        pass
    return out


# ── Alike (bringing a file in twice adds nothing) ─────────────────────

def _norm(text: str) -> str:
    return re.sub(r"[\W_]+", "", (text or "").lower())


def doi_of(d: Dict[str, Any]) -> str:
    doi = str(d.get("doi") or "").strip().lower()
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", doi)
    return doi


def same(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    """The same reference: the same DOI, or the same first author, year
    and title with case and punctuation ignored. ``a`` and ``b`` are
    detail dicts."""
    da, db = doi_of(a), doi_of(b)
    if da and db:
        return da == db
    ta, tb = _norm(a.get("title", "")), _norm(b.get("title", ""))
    if not ta or ta != tb:
        return False
    fa = _norm(family((a.get("authors") or [{}])[0])) if a.get("authors") else ""
    fb = _norm(family((b.get("authors") or [{}])[0])) if b.get("authors") else ""
    ya = (re.search(r"\d{4}", str(a.get("year") or "")) or [""])[0]
    yb = (re.search(r"\d{4}", str(b.get("year") or "")) or [""])[0]
    return fa == fb and ya == yb


def already_here(project: Any, d: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The source already in the list that is the same reference, or None."""
    for s in store.sources(project):
        if same(details(s), d):
            return s
    return None


__all__ = ["DETAILS", "SHOWN", "details", "set_details", "is_reference", "short", "short_all",
           "offered_name", "people", "people_text", "person", "public_details", "add_many",
           "same", "already_here", "year_of", "family"]

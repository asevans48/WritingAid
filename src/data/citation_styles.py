"""Four citation styles, in the app's own code (piece Z.13).

APA 7, MLA 9, Chicago author-date (17th edition) and IEEE, as pure
functions of a reference's details (``references.DETAILS``, with its
``type`` and ``id``). No library, no network.

For each style:

* ``in_text(refs, locator="", year_only=False, number=None)``: the mark
  in a paper's text, for one reference or several cited together;
* ``entry(ref, number=None)``: its line in the list;
* ``listing(refs)`` → ``(heading, entries)``: the list, in the style's
  order (by author for APA, MLA and Chicago; by first appearance for IEEE,
  which is the order given) under the style's heading.

Italics are marked as Markdown (``*Journal*``) so every export draws them.

**Titles are kept as the writer typed them.** APA wants sentence case for
an article's or a book's title and MLA and Chicago title case; the app
cannot tell a proper noun, so it changes no letter's case (``NOT_COVERED``).

What each style covers: a journal article, a book, a chapter in an edited
book ("Book section"), a report, a thesis, a web page (a "document" is
written as a report); one author, two, three to twenty, a body as author,
no author; no date; a DOI or a web address; a locator ("p. 14").

No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

STYLES: Tuple[str, ...] = ("apa7", "mla9", "chicago_ad", "ieee")
NAMES: Dict[str, str] = {"apa7": "APA 7", "mla9": "MLA 9", "chicago_ad": "Chicago author-date",
                         "ieee": "IEEE"}
DEFAULT = "apa7"
HEADINGS: Dict[str, str] = {"apa7": "References", "mla9": "Works Cited",
                            "chicago_ad": "References", "ieee": "References"}
NUMBERED = ("ieee",)

# What none of the four does here, said on screen (the chooser's tooltip).
NOT_COVERED: Tuple[str, ...] = (
    "footnotes and endnotes (so no Chicago notes and bibliography)",
    "translators, and editors of a whole book cited as its authors",
    "more than twenty authors (APA's ellipsis; Chicago's first seven of eleven)",
    "a reprint, or an original date beside the edition's",
    "a legal case, a statute, a patent, a standard",
    "a film, a song, a podcast episode, a social media post",
    "two works by authors with the same family name and different initials (APA adds the initials)",
    "a title's capitals: kept as you typed them (APA wants sentence case, MLA and Chicago title case)",
    "a retrieval date for a page that changes (APA)",
    "a conference paper's own form: written as a book section",
)
MONTHS_SHORT = ("Jan.", "Feb.", "Mar.", "Apr.", "May", "June", "July", "Aug.", "Sept.", "Oct.",
                "Nov.", "Dec.")


# ── The parts ─────────────────────────────────────────────────────────

def _d(ref: Dict[str, Any], key: str) -> str:
    v = ref.get(key)
    return " ".join(str(v).split()) if v not in (None, "") and not isinstance(v, (list, dict)) \
        else ""


def _people(ref: Dict[str, Any], key: str = "authors") -> List[Dict[str, str]]:
    ps = ref.get(key)
    return [p for p in ps if isinstance(p, dict) and (p.get("literal") or p.get("family"))] \
        if isinstance(ps, list) else []


def _kind(ref: Dict[str, Any]) -> str:
    t = ref.get("type") or "report"
    return t if t in ("article", "book", "chapter", "report", "thesis", "web") else "report"


def year(ref: Dict[str, Any]) -> str:
    m = re.search(r"\d{4}", _d(ref, "year"))
    return m.group(0) if m else ""


def _initials(given: str, spaced: bool = True) -> str:
    """"Rosa" → "R."; "Jean-Paul" → "J.-P."; "R. A." stays."""
    out = []
    for part in given.split():
        bits = part.split("-")
        out.append("-".join(b[0] + "." for b in bits if b and b[0].isalpha()))
    return (" " if spaced else "").join(x for x in out if x)


def _family(p: Dict[str, str]) -> str:
    return p.get("literal") or p.get("family") or ""


def _is_body(p: Dict[str, str]) -> bool:
    return bool(p.get("literal"))


def _join(names: Sequence[str], last: str = "and", serial: bool = True) -> str:
    names = [n for n in names if n]
    if len(names) <= 1:
        return "".join(names)
    if len(names) == 2:
        return f"{names[0]} {last} {names[1]}"
    return ", ".join(names[:-1]) + ("," if serial else "") + f" {last} {names[-1]}"


def _end(text: str) -> str:
    """A full stop, unless the text already ends with one (or ? or !)."""
    t = text.rstrip()
    return t if t[-1:] in ".?!" else t + "."


def _pages(ref: Dict[str, Any]) -> str:
    return _d(ref, "pages").replace("--", "–").replace("-", "–")


def _many_pages(ref: Dict[str, Any]) -> bool:
    return "–" in _pages(ref) or "," in _pages(ref)


def _doi_url(ref: Dict[str, Any]) -> str:
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", _d(ref, "doi"), flags=re.I)
    if doi:
        return "https://doi.org/" + doi
    return _d(ref, "url")


def _short_title(ref: Dict[str, Any], quote: bool) -> str:
    t = _d(ref, "title") or _d(ref, "name") or "Untitled"
    words = t.split()
    short = " ".join(words[:4]) + ("" if len(words) <= 4 else "")
    short = short.rstrip(",.:;")
    return f"“{short}”" if quote else f"*{short}*"


def _titled_quoted(ref: Dict[str, Any]) -> bool:
    """A part of something larger (an article, a book section, a web page)
    is put in quotation marks; a whole work in italics."""
    return _kind(ref) in ("article", "chapter", "web")


def _loc(locator: str) -> str:
    return " ".join((locator or "").split())


def _bare_loc(locator: str) -> str:
    """"p. 14" → "14" (MLA, Chicago)."""
    return re.sub(r"^(pp?\.|page|pages)\s*", "", _loc(locator), flags=re.I)


def _accessed(ref: Dict[str, Any], style: str) -> str:
    a = _d(ref, "accessed")
    m = re.match(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", a)
    if not m:
        return a
    y, mo, dd = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not 1 <= mo <= 12:
        return a
    if style == "mla9":
        return f"{dd} {MONTHS_SHORT[mo - 1]} {y}"
    full = ("January", "February", "March", "April", "May", "June", "July", "August",
            "September", "October", "November", "December")[mo - 1]
    if style == "ieee":
        return f"{MONTHS_SHORT[mo - 1]} {dd}, {y}"
    return f"{full} {dd}, {y}"


def _ed(ref: Dict[str, Any], style: str) -> str:
    e = _d(ref, "edition")
    if not e:
        return ""
    if re.fullmatch(r"\d+", e):
        n = int(e)
        suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
        e = f"{n}{suf}"
    e = re.sub(r"\s*(ed\.?|edition)$", "", e, flags=re.I)
    return f"{e} ed."


def sort_key(ref: Dict[str, Any]) -> Tuple[str, str, str]:
    ps = _people(ref)
    first = _family(ps[0]) if ps else (_d(ref, "title") or _d(ref, "name"))
    first = re.sub(r"^(the|a|an)\s+", "", first, flags=re.I)
    return (first.lower(), year(ref) or "9999", (_d(ref, "title") or "").lower())


# ── APA 7 ─────────────────────────────────────────────────────────────

def _apa_person(p: Dict[str, str]) -> str:
    if _is_body(p):
        return p["literal"]
    ini = _initials(p.get("given", ""))
    return f"{p['family']}, {ini}" if ini else p["family"]


def _apa_authors(ps: List[Dict[str, str]]) -> str:
    names = [_apa_person(p) for p in ps]
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]}, & {names[1]}"
    return ", ".join(names[:-1]) + f", & {names[-1]}"


def _apa_editors(ps: List[Dict[str, str]]) -> str:
    names = []
    for p in ps:
        if _is_body(p):
            names.append(p["literal"])
        else:
            ini = _initials(p.get("given", ""))
            names.append(f"{ini} {p['family']}".strip())
    joined = names[0] if len(names) == 1 else (
        f"{names[0]} & {names[1]}" if len(names) == 2 else ", ".join(names[:-1]) + f", & {names[-1]}")
    return f"{joined} ({'Ed.' if len(names) == 1 else 'Eds.'})"


def _apa_cite_names(ref: Dict[str, Any]) -> str:
    ps = _people(ref)
    if not ps:
        return _short_title(ref, _titled_quoted(ref))
    if len(ps) == 1:
        return _family(ps[0])
    if len(ps) == 2:
        return f"{_family(ps[0])} & {_family(ps[1])}"
    return f"{_family(ps[0])} et al."


def apa7_in_text(refs: Sequence[Dict[str, Any]], locator: str = "", year_only: bool = False,
                 number: Optional[int] = None, suffix: Sequence[str] = ()) -> str:
    parts = []
    for i, r in enumerate(refs):
        y = (year(r) or "n.d.") + (suffix[i] if i < len(suffix) else "")
        if year_only:
            parts.append(y)
        else:
            names = _apa_cite_names(r)
            if names.startswith("“") and names.endswith("”"):          # ("Title," 2025)
                parts.append(f"{names[:-1]},” {y}")
            else:
                parts.append(f"{names}, {y}")
    text = "; ".join(parts)
    if locator:
        text += f", {_loc(locator)}"
    return f"({text})"


def apa7_entry(ref: Dict[str, Any], number: Optional[int] = None, suffix: str = "") -> str:
    k = _kind(ref)
    ps = _people(ref)
    y = (year(ref) or "n.d.") + suffix
    title = _d(ref, "title") or _d(ref, "name")
    link = _doi_url(ref)
    ed = _ed(ref, "apa7")
    if ps:
        head = f"{_end(_apa_authors(ps))} ({y})."
    else:                                        # no author: the title moves to the front
        head = ""
    if k == "article":
        t = _end(title)
        bits = f"*{_d(ref, 'container')}*" if _d(ref, "container") else ""
        if _d(ref, "volume"):
            bits += f", *{_d(ref, 'volume')}*"
        if _d(ref, "issue"):
            bits += f"({_d(ref, 'issue')})"
        if _pages(ref):
            bits += f", {_pages(ref)}"
        body = t + (f" {_end(bits)}" if bits else "")
    elif k == "chapter":
        eds = _people(ref, "editors")
        inside = "In " + (f"{_apa_editors(eds)}, " if eds else "") + f"*{_d(ref, 'container')}*"
        extra = ", ".join(x for x in (ed, f"pp. {_pages(ref)}" if _pages(ref) else "") if x)
        if extra:
            inside += f" ({extra})"
        body = _end(title) + " " + _end(inside)
        if _d(ref, "publisher"):
            body += " " + _end(_d(ref, "publisher"))
    else:                                        # book, report, thesis, web: the title in italics
        t = f"*{title}*"
        if ed:
            t += f" ({ed})"
        if k == "thesis":
            what = "Master’s thesis" if "master" in _d(ref, "edition").lower() or \
                str((ref.get("extra") or {}).get("bibtype", "")).startswith("masters") \
                else "Doctoral dissertation"
            t += f" [{what}" + (f", {_d(ref, 'publisher')}" if _d(ref, "publisher") else "") + "]"
            body = _end(t)
        else:
            body = _end(t)
            pub = _d(ref, "publisher")
            if pub and not (ps and _is_body(ps[0]) and ps[0]["literal"] == pub):
                body += " " + _end(pub)
    if head:
        out = f"{head} {body}"
    else:
        out = f"{body.split('.', 1)[0]}. ({y}).{body.split('.', 1)[1] if '.' in body else ''}"
        out = re.sub(r"\s+", " ", out)
    if link:
        out += f" {link}"
    return out.strip()


# ── MLA 9 ─────────────────────────────────────────────────────────────

def _mla_authors(ps: List[Dict[str, str]]) -> str:
    def first(p):
        return p["literal"] if _is_body(p) else (
            f"{p['family']}, {p['given']}" if p.get("given") else p["family"])

    def later(p):
        return p["literal"] if _is_body(p) else f"{p.get('given', '')} {p['family']}".strip()
    if len(ps) == 1:
        return first(ps[0])
    if len(ps) == 2:
        return f"{first(ps[0])}, and {later(ps[1])}"
    return f"{first(ps[0])}, et al"


def _mla_cite_names(ref: Dict[str, Any]) -> str:
    ps = _people(ref)
    if not ps:
        return _short_title(ref, _titled_quoted(ref))
    if len(ps) == 1:
        return _family(ps[0])
    if len(ps) == 2:
        return f"{_family(ps[0])} and {_family(ps[1])}"
    return f"{_family(ps[0])} et al."


def mla9_in_text(refs: Sequence[Dict[str, Any]], locator: str = "", year_only: bool = False,
                 number: Optional[int] = None, suffix: Sequence[str] = ()) -> str:
    """MLA cites the author and the page, never the year: "(Shaw 14)". A
    mark that names its author in the sentence ("year only") keeps only the
    page, or nothing."""
    loc = _bare_loc(locator)
    if year_only:
        return f"({loc})" if loc else ""
    parts = []
    for r in refs:
        parts.append(_mla_cite_names(r))
    text = "; ".join(parts)
    if loc:
        text += f" {loc}"
    return f"({text})"


def mla9_entry(ref: Dict[str, Any], number: Optional[int] = None, suffix: str = "") -> str:
    k = _kind(ref)
    ps = _people(ref)
    if len(ps) == 1 and _is_body(ps[0]) and ps[0]["literal"] == _d(ref, "publisher") \
            and k in ("book", "report"):
        ps = []                                  # a body that is also the publisher: by title
    title = _d(ref, "title") or _d(ref, "name")
    head = _end(_mla_authors(ps)) if ps else ""
    y = year(ref)
    link = _doi_url(ref)
    if link.startswith("https://doi.org/"):
        where = link
    else:
        where = re.sub(r"^https?://", "", link)
    if _titled_quoted(ref):
        t = f"“{_end(title)}”"
    else:
        t = _end(f"*{title}*")
    elems: List[str] = []
    cont = _d(ref, "container")
    if k == "article":
        first = f"*{cont}*" if cont else ""
        if _d(ref, "volume"):
            elems.append(f"vol. {_d(ref, 'volume')}")
        if _d(ref, "issue"):
            elems.append(f"no. {_d(ref, 'issue')}")
        if y:
            elems.append(y)
        if _pages(ref):
            elems.append(("pp. " if _many_pages(ref) else "p. ") + _pages(ref))
        container = ", ".join(x for x in [first] + elems if x)
    elif k == "chapter":
        eds = _people(ref, "editors")
        bits = [f"*{cont}*" if cont else ""]
        if eds:
            bits.append("edited by " + _join([f"{p.get('given', '')} {p['family']}".strip()
                                               if not _is_body(p) else p["literal"]
                                               for p in eds], serial=True))
        if _ed(ref, "mla9"):
            bits.append(_ed(ref, "mla9"))
        bits += [_d(ref, "publisher"), y,
                 (("pp. " if _many_pages(ref) else "p. ") + _pages(ref)) if _pages(ref) else ""]
        container = ", ".join(x for x in bits if x)
    elif k == "web":
        pub = _d(ref, "publisher") or cont
        container = ", ".join(x for x in (f"*{pub}*" if pub else "", y) if x)
    else:
        ed = _ed(ref, "mla9")
        pub = _d(ref, "publisher")
        if k == "thesis":
            container = ", ".join(x for x in (y,) if x)
            what = ", ".join(x for x in (_d(ref, "publisher"), "PhD dissertation") if x)
            out = " ".join(x for x in (head, t, _end(container) if container else "",
                                       _end(what)) if x)
            return out + (f" {_end(where)}" if where else "")
        container = ", ".join(x for x in (ed, pub, y) if x)
    out = " ".join(x for x in (head, t, _end(container) if container else "") if x)
    if where:
        out = out[:-1] + f", {where}." if out.endswith(".") and container else out + f" {where}."
    if k == "web" and _d(ref, "accessed"):
        out += f" Accessed {_accessed(ref, 'mla9')}."
    return re.sub(r"\.\.", ".", out).strip()


# ── Chicago author-date (17th) ────────────────────────────────────────

def _cmos_authors(ps: List[Dict[str, str]]) -> str:
    def first(p):
        return p["literal"] if _is_body(p) else (
            f"{p['family']}, {p['given']}" if p.get("given") else p["family"])

    def later(p):
        return p["literal"] if _is_body(p) else f"{p.get('given', '')} {p['family']}".strip()
    names = [first(ps[0])] + [later(p) for p in ps[1:]]
    if len(names) == 2:
        return f"{names[0]}, and {names[1]}"
    return _join(names)


def _cmos_cite_names(ref: Dict[str, Any]) -> str:
    ps = _people(ref)
    if not ps:
        return _short_title(ref, _titled_quoted(ref))
    fams = [_family(p) for p in ps]
    if len(fams) == 1:
        return fams[0]
    if len(fams) == 2:
        return f"{fams[0]} and {fams[1]}"
    if len(fams) == 3:
        return f"{fams[0]}, {fams[1]}, and {fams[2]}"
    return f"{fams[0]} et al."


def chicago_ad_in_text(refs: Sequence[Dict[str, Any]], locator: str = "",
                       year_only: bool = False, number: Optional[int] = None,
                       suffix: Sequence[str] = ()) -> str:
    parts = []
    for i, r in enumerate(refs):
        y = year(r) + (suffix[i] if i < len(suffix) else "")
        if year_only:
            parts.append(y or "n.d.")
        else:
            names = _cmos_cite_names(r)
            parts.append(f"{names} {y}" if y else f"{names}, n.d.")
    text = "; ".join(parts)
    loc = _bare_loc(locator)
    if loc:
        text += f", {loc}"
    return f"({text})"


def chicago_ad_entry(ref: Dict[str, Any], number: Optional[int] = None, suffix: str = "") -> str:
    k = _kind(ref)
    ps = _people(ref)
    title = _d(ref, "title") or _d(ref, "name")
    y = (year(ref) or "n.d.") + suffix
    link = _doi_url(ref)
    head = (f"{_end(_cmos_authors(ps))} {_end(y)}" if ps else "")
    place_pub = ": ".join(x for x in (_d(ref, "place"), _d(ref, "publisher")) if x)
    if k == "article":
        t = f"“{_end(title)}”"
        tail = f"*{_d(ref, 'container')}*" if _d(ref, "container") else ""
        if _d(ref, "volume"):
            tail += f" {_d(ref, 'volume')}"
        if _d(ref, "issue"):
            tail += f" ({_d(ref, 'issue')})"
        if _pages(ref):
            tail += f": {_pages(ref)}"
        body = t + (f" {_end(tail)}" if tail else "")
    elif k == "chapter":
        eds = _people(ref, "editors")
        inside = f"In *{_d(ref, 'container')}*"
        if eds:
            inside += ", edited by " + _join([f"{p.get('given', '')} {p['family']}".strip()
                                              if not _is_body(p) else p["literal"] for p in eds])
        if _pages(ref):
            inside += f", {_pages(ref)}"
        body = f"“{_end(title)}” " + _end(inside) + (f" {_end(place_pub)}" if place_pub else "")
    elif k == "thesis":
        body = f"“{_end(title)}” " + _end(", ".join(
            x for x in ("PhD diss.", _d(ref, "publisher")) if x))
    elif k == "web":
        body = f"“{_end(title)}”"
        if _d(ref, "publisher") or _d(ref, "container"):
            body += " " + _end(_d(ref, "publisher") or _d(ref, "container"))
        if _d(ref, "accessed"):
            body += f" Accessed {_accessed(ref, 'chicago_ad')}."
    else:
        body = _end(f"*{title}*")
        if _ed(ref, "chicago_ad"):
            body += " " + _ed(ref, "chicago_ad")
        if place_pub:
            body += " " + _end(place_pub)
    if head:
        out = f"{head} {body}"
    else:
        lead, _, rest = body.partition(" ")
        out = f"{body.split('”', 1)[0]}” {_end(y)}{body.split('”', 1)[1]}" if body.startswith("“") \
            else f"{body.split('*.', 1)[0]}*. {_end(y)}{body.split('*.', 1)[1] if '*.' in body else ''}"
    if link:
        out += f" {_end(link)}"
    return re.sub(r"\s+", " ", out).strip()


# ── IEEE ──────────────────────────────────────────────────────────────

def _ieee_person(p: Dict[str, str]) -> str:
    if _is_body(p):
        return p["literal"]
    ini = _initials(p.get("given", ""))
    return f"{ini} {p['family']}".strip()


def _ieee_authors(ps: List[Dict[str, str]]) -> str:
    if len(ps) > 6:
        return f"{_ieee_person(ps[0])} *et al.*"
    return _join([_ieee_person(p) for p in ps], serial=True) if len(ps) > 2 else \
        " and ".join(_ieee_person(p) for p in ps)


def ieee_in_text(refs: Sequence[Dict[str, Any]], locator: str = "", year_only: bool = False,
                 number: Optional[int] = None, suffix: Sequence[str] = (),
                 numbers: Sequence[int] = ()) -> str:
    nums = list(numbers) or ([number] if number else [])
    if not nums:
        nums = [0] * len(refs)
    if locator and len(nums) == 1:
        return f"[{nums[0]}, {_loc(locator)}]"
    return ", ".join(f"[{n}]" for n in nums)


def ieee_entry(ref: Dict[str, Any], number: Optional[int] = None, suffix: str = "") -> str:
    k = _kind(ref)
    ps = _people(ref)
    title = _d(ref, "title") or _d(ref, "name")
    y = year(ref)
    who = _ieee_authors(ps) if ps else ""
    lead = f"[{number}] " if number else ""
    place_pub = ": ".join(x for x in (_d(ref, "place"), _d(ref, "publisher")) if x)
    if k == "article":
        bits = [f"“{title},”", f"*{_d(ref, 'container')}*" if _d(ref, "container") else ""]
        rest = [f"vol. {_d(ref, 'volume')}" if _d(ref, "volume") else "",
                f"no. {_d(ref, 'issue')}" if _d(ref, "issue") else "",
                (("pp. " if _many_pages(ref) else "p. ") + _pages(ref)) if _pages(ref) else "",
                y]
        body = " ".join(x for x in bits if x)
        tail = ", ".join(x for x in rest if x)
        body = body + (", " + tail if tail else "")
        doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", _d(ref, "doi"), flags=re.I)
        body = _end(body) + (f" doi: {doi}." if doi else "")
    elif k == "chapter":
        eds = _people(ref, "editors")
        inside = f"in *{_d(ref, 'container')}*"
        if eds:
            inside += ", " + " and ".join(_ieee_person(p) for p in eds) + \
                (", Ed." if len(eds) == 1 else ", Eds.")
        body = f"“{title},” {inside}"
        if place_pub:
            body += f" {place_pub}"
        body += ", " + ", ".join(x for x in (y, f"pp. {_pages(ref)}" if _pages(ref) else "") if x)
        body = _end(body)
    elif k == "thesis":
        body = f"“{title},” " + _end(", ".join(x for x in ("Ph.D. dissertation",
                                                          _d(ref, "publisher"), _d(ref, "place"),
                                                          y) if x))
    elif k == "web":
        body = f"“{title}.”"
        if _d(ref, "publisher") or _d(ref, "container"):
            body = f"{_d(ref, 'publisher') or _d(ref, 'container')}. " + body
        if _d(ref, "url"):
            body += f" {_d(ref, 'url')}"
        if _d(ref, "accessed"):
            body += f" (accessed {_accessed(ref, 'ieee')})."
    elif k == "book":
        ed = _ed(ref, "ieee")
        body = f"*{title}*" + (f", {ed}" if ed else ".")
        rest = ", ".join(x for x in (place_pub, y) if x)
        body += (" " + _end(rest)) if rest else ""
    else:                                        # report
        rest = ", ".join(x for x in (_d(ref, "publisher"), _d(ref, "place"), y) if x)
        body = (f"“{title},” " + _end(rest)) if rest else f"“{_end(title)}”"
    out = (f"{who}, {body}" if who and not body.startswith(who) else body)
    return re.sub(r"\s+", " ", lead + out).strip()


# ── One way in ────────────────────────────────────────────────────────

def in_text(style: str, refs: Sequence[Dict[str, Any]], locator: str = "",
            year_only: bool = False, number: Optional[int] = None, **kw) -> str:
    fn = {"apa7": apa7_in_text, "mla9": mla9_in_text, "chicago_ad": chicago_ad_in_text,
          "ieee": ieee_in_text}.get(style, apa7_in_text)
    return fn(refs, locator=locator, year_only=year_only, number=number, **kw)


def entry(style: str, ref: Dict[str, Any], number: Optional[int] = None, suffix: str = "") -> str:
    fn = {"apa7": apa7_entry, "mla9": mla9_entry, "chicago_ad": chicago_ad_entry,
          "ieee": ieee_entry}.get(style, apa7_entry)
    return fn(ref, number=number, suffix=suffix)


def suffixes(style: str, refs: Sequence[Dict[str, Any]]) -> Dict[str, str]:
    """{id: "a"/"b"} where two references share the first author's name and
    the year (APA and Chicago), never stored."""
    if style not in ("apa7", "chicago_ad"):
        return {}
    groups: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for r in refs:
        ps = _people(r)
        names = tuple(_family(p) for p in ps) if ps else (_d(r, "title"),)
        key = (" ".join(names[:1] if len(names) > 2 else names).lower(), year(r) or "n.d.")
        groups.setdefault(key, []).append(r)
    out = {}
    for rs in groups.values():
        if len(rs) > 1:
            for n, r in enumerate(sorted(rs, key=lambda x: (_d(x, "title") or "").lower())):
                out[r.get("id", "")] = "abcdefghijklmnopqrstuvwxyz"[n % 26]
    return out


def listing(style: str, refs: Sequence[Dict[str, Any]],
            suffix: Optional[Dict[str, str]] = None) -> Tuple[str, List[str]]:
    """(heading, entries): by author for APA, MLA and Chicago; in the order
    given (first appearance) for IEEE, numbered. ``suffix`` gives the a, b
    the page's marks use (``citations``); else they are worked out here."""
    heading = HEADINGS.get(style, "References")
    if style in NUMBERED:
        return heading, [entry(style, r, number=i) for i, r in enumerate(refs, 1)]
    suf = suffix if suffix is not None else suffixes(style, refs)
    if style not in ("apa7", "chicago_ad"):
        suf = {}
    rows = sorted(refs, key=lambda r: (sort_key(r), suf.get(r.get("id", ""), "")))
    return heading, [entry(style, r, suffix=suf.get(r.get("id", ""), "")) for r in rows]


__all__ = ["STYLES", "NAMES", "DEFAULT", "HEADINGS", "NOT_COVERED", "in_text", "entry",
           "listing", "suffixes", "year"]

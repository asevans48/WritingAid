"""``.bib`` and ``.ris`` files, read and written (piece Z.12).

Zotero, EndNote and Mendeley write both. The app's own reader, no new
library:

* **BibTeX:** ``@type{key, field = {value}, …}``; nested braces; quoted
  values; numbers; ``@string`` and ``#`` joins; ``@comment`` and
  ``@preamble`` passed over; "and" between people; a body in double
  braces (``{{Ashford Water Board}}``) kept whole; the month names; the
  common accent commands (``{\\'e}``, ``\\"o``, ``\\c{c}``, ``\\ss``…).
* **RIS:** ``TY  - JOUR`` … ``ER  -``, one tag a line.

Each reader returns what it read and what it could not, with the line, so
an entry it cannot read is listed, never skipped silently (danger 11b).
What a file holds that the app has no field for is kept in ``extra`` and
written back out, so writing a file loses nothing the app was given.

``plan`` sorts what was read into: to be added; already here (the same
DOI, or the same first author, year and title, ``references.same``); and
could not be read. Brought in twice, the second adds nothing.

No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.data import references as refs

# ── What each kind is called in a file ────────────────────────────────

BIB_TYPES = {"article": "article", "book": "book", "booklet": "book", "inbook": "chapter",
             "incollection": "chapter", "inproceedings": "chapter", "conference": "chapter",
             "techreport": "report", "report": "report", "manual": "report",
             "phdthesis": "thesis", "mastersthesis": "thesis", "thesis": "thesis",
             "online": "web", "electronic": "web", "www": "web", "misc": "report",
             "unpublished": "report"}
BIB_OUT = {"article": "article", "book": "book", "chapter": "incollection",
           "report": "techreport", "thesis": "phdthesis", "web": "online",
           "document": "misc", "link": "online", "recording": "misc", "person": "misc"}
# A field the app has → the detail it fills.
BIB_FIELDS = {"author": "authors", "editor": "editors", "year": "year", "title": "title",
              "journal": "container", "journaltitle": "container", "booktitle": "container",
              "volume": "volume", "number": "issue", "issue": "issue", "pages": "pages",
              "publisher": "publisher", "institution": "publisher", "school": "publisher",
              "organization": "publisher", "address": "place", "location": "place",
              "edition": "edition", "doi": "doi", "url": "url", "urldate": "accessed"}
MONTHS = {"jan": "January", "feb": "February", "mar": "March", "apr": "April", "may": "May",
          "jun": "June", "jul": "July", "aug": "August", "sep": "September",
          "oct": "October", "nov": "November", "dec": "December"}
RIS_TYPES = {"JOUR": "article", "JFULL": "article", "MGZN": "article", "NEWS": "article",
             "EJOUR": "article", "BOOK": "book", "EBOOK": "book", "EDBOOK": "book",
             "CHAP": "chapter", "ECHAP": "chapter", "CONF": "chapter", "CPAPER": "chapter",
             "RPRT": "report", "GOVDOC": "report", "STAND": "report", "THES": "thesis",
             "ELEC": "web", "WEB": "web", "BLOG": "web"}
RIS_FIELDS = {"AU": "authors", "A1": "authors", "ED": "editors", "A2": "editors",
              "PY": "year", "Y1": "year", "DA": "year", "TI": "title", "T1": "title",
              "JO": "container", "JF": "container", "T2": "container", "BT": "container",
              "JA": "container", "VL": "volume", "IS": "issue", "PB": "publisher",
              "CY": "place", "ET": "edition", "DO": "doi", "UR": "url", "Y2": "accessed"}

_ACCENTS = {"'": "\u0301", "`": "\u0300", "^": "\u0302", '"': "\u0308", "~": "\u0303",
            "=": "\u0304", ".": "\u0307", "u": "\u0306", "v": "\u030c", "H": "\u030b",
            "c": "\u0327", "k": "\u0328"}
_LETTERS = {"ss": "ß", "o": "ø", "O": "Ø", "ae": "æ", "AE": "Æ", "oe": "œ", "OE": "Œ",
            "aa": "å", "AA": "Å", "l": "ł", "L": "Ł", "i": "ı"}


@dataclass
class Read:
    """One file's entries (each ``{"name", "type", "details", "line"}``) and
    what could not be read (``(line, why)``)."""
    entries: List[Dict[str, Any]] = field(default_factory=list)
    problems: List[Tuple[int, str]] = field(default_factory=list)


@dataclass
class Plan:
    to_add: List[Dict[str, Any]] = field(default_factory=list)
    already: List[Tuple[Dict[str, Any], str]] = field(default_factory=list)  # (entry, its name here)
    unreadable: List[Tuple[int, str]] = field(default_factory=list)


# ── TeX in values ─────────────────────────────────────────────────────

def _detex(value: str) -> str:
    import unicodedata
    v = value.replace("\\{", "\x01").replace("\\}", "\x02")

    def accent(m: re.Match) -> str:
        mark, letter = m.group(1), m.group(2) or m.group(3) or ""
        if not letter:
            return ""
        return unicodedata.normalize("NFC", letter[0] + _ACCENTS[mark] + letter[1:])
    v = re.sub(r"\{?\\([`'^\"~=.])\s*(?:\{(\w)\}|(\w))\}?", accent, v)
    v = re.sub(r"\{?\\([uvHck])\s*(?:\{(\w)\}|\s(\w))\}?", accent, v)
    v = re.sub(r"\{\\(ss|ae|AE|oe|OE|aa|AA|o|O|l|L|i)\}|\\(ss|ae|AE|oe|OE|aa|AA|o|O|l|L|i)"
               r"(?![A-Za-z]) ?", lambda m: _LETTERS[m.group(1) or m.group(2)], v)
    v = v.replace("\\&", "&").replace("\\%", "%").replace("\\$", "$").replace("\\_", "_")
    v = v.replace("\\#", "#").replace("---", "—").replace("--", "–").replace("~", " ")
    v = re.sub(r"\\(?:textit|textbf|emph|textsc|mkbibemph)\s*", "", v)
    v = v.replace("{", "").replace("}", "").replace("\x01", "{").replace("\x02", "}")
    return " ".join(v.split())


def _people(value: str) -> List[Dict[str, str]]:
    """"Shaw, Rosa and {Ashford Water Board} and Okafor, J." (raw, braces
    kept so a body in double braces is one name)."""
    out = []
    depth, cur, parts = 0, "", []
    tokens = re.split(r"(\s+and\s+|[{}])", value)
    for t in tokens:
        if t == "{":
            depth += 1
            cur += t
        elif t == "}":
            depth -= 1
            cur += t
        elif t and re.fullmatch(r"\s+and\s+", t) and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += t or ""
    parts.append(cur)
    for raw in parts:
        r = raw.strip()
        if not r:
            continue
        if r.startswith("{") and r.endswith("}") and _balanced(r[1:-1]):
            out.append({"literal": _detex(r[1:-1])})
            continue
        text = _detex(r)
        if "," in text:
            p = refs.person(text)
        else:
            bits = text.split()
            if len(bits) == 1:
                p = {"family": bits[0]}
            else:                                # "Rosa Shaw": the last word is the family's
                p = {"family": bits[-1], "given": " ".join(bits[:-1])}
        if p:
            out.append(p)
    return out


def _balanced(s: str) -> bool:
    d = 0
    for ch in s:
        d += ch == "{"
        d -= ch == "}"
        if d < 0:
            return False
    return d == 0


# ── BibTeX ────────────────────────────────────────────────────────────

class _Bad(Exception):
    pass


def _value(text: str, i: int, strings: Dict[str, str]) -> Tuple[str, int]:
    """One value at ``i`` (braces, quotes, a number or a @string name, joined
    with #). Returns the raw value, braces inside kept, and where it ends."""
    parts = []
    n = len(text)
    while True:
        while i < n and text[i].isspace():
            i += 1
        if i >= n:
            raise _Bad("the entry ends inside a value")
        c = text[i]
        if c == "{":
            depth, j = 1, i + 1
            while j < n and depth:
                if text[j] == "\\":
                    j += 2
                    continue
                depth += text[j] == "{"
                depth -= text[j] == "}"
                j += 1
            if depth:
                raise _Bad("a brace is not closed")
            parts.append(text[i + 1:j - 1])
            i = j
        elif c == '"':
            depth, j = 0, i + 1
            while j < n and not (text[j] == '"' and depth == 0):
                if text[j] == "\\":
                    j += 2
                    continue
                depth += text[j] == "{"
                depth -= text[j] == "}"
                j += 1
            if j >= n:
                raise _Bad("a quotation mark is not closed")
            parts.append(text[i + 1:j])
            i = j + 1
        else:
            m = re.match(r"[\w:.-]+", text[i:])
            if not m:
                raise _Bad(f"a value cannot start with “{c}”")
            word = m.group(0)
            low = word.lower()
            if word.isdigit():
                parts.append(word)
            elif low in strings:
                parts.append(strings[low])
            elif low in MONTHS:
                parts.append(MONTHS[low])
            else:
                raise _Bad(f"“{word}” is not defined")
            i += len(word)
        while i < n and text[i].isspace():
            i += 1
        if i < n and text[i] == "#":
            i += 1
            continue
        return "".join(parts), i


def _fields(body: str, strings: Dict[str, str]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    i, n = 0, len(body)
    while i < n:
        while i < n and (body[i].isspace() or body[i] == ","):
            i += 1
        if i >= n:
            break
        m = re.match(r"([\w:.-]+)\s*=", body[i:])
        if not m:
            raise _Bad(f"expected a field name at “{body[i:i + 20].strip()}”")
        name = m.group(1).lower()
        i += m.end()
        val, i = _value(body, i, strings)
        out[name] = val
    return out


def _entries(text: str):
    """(line, type, body) for each @entry; the body without its outer
    braces, or None when the entry is not closed."""
    i, n = 0, len(text)
    while True:
        at = text.find("@", i)
        if at < 0:
            return
        m = re.match(r"@\s*(\w+)\s*([{(])", text[at:])
        if not m:
            i = at + 1
            continue
        kind, opener = m.group(1).lower(), m.group(2)
        closer = "}" if opener == "{" else ")"
        j = start = at + m.end()
        depth = 1
        while j < n and depth:
            ch = text[j]
            if ch == "\\":
                j += 2
                continue
            if ch == opener:
                depth += 1
            elif ch == closer:
                depth -= 1
            elif opener == "{" and ch == "@" and text[j - 1] == "\n":
                break                             # the next entry starts: this one is not closed
            j += 1
        line = text.count("\n", 0, at) + 1
        if depth:
            yield line, kind, None
            i = j if j > at + 1 else at + 1
            continue
        yield line, kind, text[start:j - 1]
        i = j


def _one(fields: Dict[str, str], kind: str, key: str) -> Dict[str, Any]:
    d: Dict[str, Any] = {}
    extra: Dict[str, str] = {}
    for name, raw in fields.items():
        target = BIB_FIELDS.get(name)
        if target in refs.PEOPLE:
            d[target] = _people(raw)
        elif target:
            val = " ".join(raw.replace("{", "").replace("}", "").split()) \
                if target in ("url", "doi") else _detex(raw)   # an address is kept as written
            if target == "pages":
                val = val.replace("-", "–").replace("––", "–")
            if target in d and d[target]:          # journal and journaltitle both: keep the first
                extra[name] = val
                continue
            d[target] = val
        elif name == "date" and "year" not in fields:
            d["year"] = _detex(raw)[:4]
        else:
            extra[name] = _detex(raw)
    if extra:
        d["extra"] = extra
    if key:
        d["bib_key"] = key
    return d


def read_bib(text: str) -> Read:
    """Every entry a ``.bib`` file holds, and what could not be read."""
    out = Read()
    strings: Dict[str, str] = {}
    for line, kind, body in _entries(text or ""):
        if body is None:
            out.problems.append((line, f"@{kind}: a brace is not closed; it was not read"))
            continue
        if kind in ("comment", "preamble"):
            continue
        try:
            if kind == "string":
                for k, v in _fields(body, strings).items():
                    strings[k] = v
                continue
            m = re.match(r"\s*([^,\s]*)\s*,", body)
            if not m:
                raise _Bad("no key before the first comma")
            key = m.group(1)
            fields = _fields(body[m.end():], strings)
        except _Bad as e:
            out.problems.append((line, f"@{kind}: {e}"))
            continue
        d = _one(fields, kind, key)
        ref_kind = BIB_TYPES.get(kind)
        if ref_kind is None:
            ref_kind = "report"
            d.setdefault("extra", {})["bibtype"] = kind
        if kind == "misc" and d.get("url") and not d.get("container"):
            ref_kind = "web"
        if not (d.get("title") or d.get("authors")):
            out.problems.append((line, f"@{kind}{{{key}}}: no title and no author"))
            continue
        out.entries.append({"name": refs.offered_name(d), "type": ref_kind, "details": d,
                            "line": line})
    return out


# ── RIS ────────────────────────────────────────────────────────────────

_RIS = re.compile(r"^([A-Z][A-Z0-9])  -(?: (.*))?$")


def read_ris(text: str) -> Read:
    out = Read()
    cur: Optional[Dict[str, Any]] = None
    start = 0
    sp = ep = ""
    for n, raw in enumerate((text or "").splitlines(), 1):
        line = raw.rstrip("\r").lstrip("\ufeff")
        if not line.strip():
            continue
        m = _RIS.match(line)
        if not m:
            if cur is not None and cur.get("_last"):      # a value that runs on
                k = cur["_last"]
                if isinstance(cur["d"].get(k), str):
                    cur["d"][k] += " " + line.strip()
                continue
            out.problems.append((n, f"not a line of a .ris file: “{line[:40]}”"))
            continue
        tag, val = m.group(1), (m.group(2) or "").strip()
        if tag == "TY":
            if cur is not None:
                out.problems.append((start, "an entry with no ER line; it was not read"))
            cur, start, sp, ep = {"type": RIS_TYPES.get(val.upper(), "report"), "d": {},
                                  "ris": val.upper(), "_last": ""}, n, "", ""
            continue
        if cur is None:
            out.problems.append((n, f"{tag} outside an entry"))
            continue
        if tag == "ER":
            d = cur["d"]
            if sp or ep:
                d["pages"] = sp + ("–" + ep if ep and ep != sp else "")
            if cur["ris"] not in RIS_TYPES:
                d.setdefault("extra", {})["TY"] = cur["ris"]
            if not (d.get("title") or d.get("authors")):
                out.problems.append((start, "an entry with no title and no author"))
            else:
                if "year" in d:
                    y = re.search(r"\d{4}", d["year"])
                    d["year"] = y.group(0) if y else d["year"]
                out.entries.append({"name": refs.offered_name(d), "type": cur["type"],
                                    "details": d, "line": start})
            cur = None
            continue
        d = cur["d"]
        target = RIS_FIELDS.get(tag)
        cur["_last"] = ""
        if tag == "SP":
            sp = val
        elif tag == "EP":
            ep = val
        elif tag == "ID":
            d["bib_key"] = val
        elif target in refs.PEOPLE:
            p = refs.person(val)
            if p:
                d.setdefault(target, []).append(p)
        elif target:
            if target in d:
                d.setdefault("extra", {})[tag] = val
            else:
                d[target] = val
                cur["_last"] = target
        else:
            ex = d.setdefault("extra", {})
            ex[tag] = (ex[tag] + "; " + val) if tag in ex else val
    if cur is not None:
        out.problems.append((start, "an entry with no ER line; it was not read"))
    return out


def read_file(path: str) -> Read:
    p = Path(path)
    try:
        text = p.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        text = p.read_text(encoding="latin-1")
    if p.suffix.lower() == ".ris" or re.match(r"\s*TY  -", text):
        return read_ris(text)
    return read_bib(text)


# ── What would be added ───────────────────────────────────────────────

def plan(project: Any, read: Read) -> Plan:
    """To be added; already here; could not be read. An entry the same as
    one earlier in the same file is "already here" too."""
    from src.data import sources_store as store
    out = Plan(unreadable=list(read.problems))
    taken = [refs.details(s) for s in store.sources(project)] if project is not None else []
    names = [store.shown_name(s) for s in store.sources(project)] if project is not None else []
    for e in read.entries:
        d = e["details"]
        hit = next((i for i, t in enumerate(taken) if refs.same(t, d)), None)
        if hit is not None:
            out.already.append((e, names[hit] if hit < len(names) else ""))
            continue
        out.to_add.append(e)
        taken.append(d)
        names.append(e["name"])
    return out


def plan_file(project: Any, path: str) -> Plan:
    try:
        return plan(project, read_file(path))
    except OSError as e:
        return Plan(unreadable=[(0, f"the file could not be read: {e}")])


def plan_text(p: Plan) -> str:
    """The box's words: the three lists, plainly."""
    lines = []
    lines.append(f"To be added ({len(p.to_add)}):" if p.to_add else "Nothing new to add.")
    for e in p.to_add:
        lines.append(f"  • {e['name']}")
    if p.already:
        lines.append("")
        lines.append(f"Already here ({len(p.already)}), not added again:")
        for e, here in p.already:
            lines.append(f"  • {e['name']}" + (f" (as “{here}”)" if here and here != e["name"]
                                                 else ""))
    if p.unreadable:
        lines.append("")
        lines.append(f"Could not be read ({len(p.unreadable)}):")
        for line, why in p.unreadable:
            lines.append(f"  • line {line}: {why}" if line else f"  • {why}")
    return "\n".join(lines)


# ── Writing a .bib file ───────────────────────────────────────────────

def _bib_escape(v: str) -> str:
    v = str(v).replace("{", "\\{").replace("}", "\\}")
    return v.replace("&", "\\&").replace("%", "\\%").replace("#", "\\#")


def _bib_people(ps: List[Dict[str, str]]) -> str:
    out = []
    for p in ps or []:
        if p.get("literal"):
            out.append("{" + _bib_escape(p["literal"]) + "}")
        elif p.get("given"):
            out.append(f"{_bib_escape(p.get('family', ''))}, {_bib_escape(p['given'])}")
        else:
            out.append(_bib_escape(p.get("family", "")))
    return " and ".join(out)


def _key(source: Dict[str, Any], used: set) -> str:
    d = refs.details(source)
    key = d.get("bib_key") or ""
    if not key:
        authors = d.get("authors") or []
        fam = refs.family(authors[0]) if authors else (d.get("title") or source.get("name") or "ref")
        base = re.sub(r"[^a-z0-9]", "", fam.lower().split()[0] if fam.split() else "ref") or "ref"
        y = refs.year_of(source)
        key = base + ("" if y == "n.d." else y)
    k, n = key, 0
    while k in used:
        n += 1
        k = key + "abcdefghijklmnopqrstuvwxyz"[(n - 1) % 26]
    used.add(k)
    return k


_OUT_FIELDS = (("authors", "author"), ("editors", "editor"), ("title", "title"),
               ("container", None), ("year", "year"), ("volume", "volume"),
               ("issue", "number"), ("pages", "pages"), ("publisher", None),
               ("place", "address"), ("edition", "edition"), ("doi", "doi"), ("url", "url"),
               ("accessed", "urldate"))


# What a reference manager keeps for its owner alone: a reading note, a
# comment, where the PDF sits on their computer. Kept when read in, never
# written out (round 283: "your notes are not in it").
PRIVATE_EXTRA = frozenset({"annote", "annotation", "comment", "comments", "file", "files",
                           "pdf", "review", "n1"})


def _private(name: str) -> bool:
    name = name.lower()
    return name in PRIVATE_EXTRA or name.startswith("x-") and name[2:] in PRIVATE_EXTRA


def written_out(sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The sources a ``.bib`` file may name: none marked off the record."""
    return [s for s in sources if s.get("on_record") is not False]


def write_bib(sources: List[Dict[str, Any]]) -> str:
    """Every reference as a ``.bib`` entry: its details, its ``extra`` put
    back, its key the one it came with or one made from its first author
    and year. Never how to reach it, the notes, a private field a file came
    with (``PRIVATE_EXTRA``) or a source off the record."""
    used: set = set()
    out = []
    for s in written_out(sources):
        d = refs.details(s)
        if not d and s.get("type") not in ("article", "book", "chapter", "report", "thesis", "web"):
            continue
        extra = dict(d.get("extra") or {})
        kind = extra.pop("bibtype", None) or BIB_OUT.get(s.get("type") or "", "misc")
        rows = []
        for detail, name in _OUT_FIELDS:
            v = d.get(detail)
            if not v:
                continue
            if detail == "container":
                name = "journal" if kind in ("article", "online") else "booktitle"
            elif detail == "publisher":
                name = {"techreport": "institution", "phdthesis": "school"}.get(kind, "publisher")
            val = _bib_people(v) if detail in refs.PEOPLE else _bib_escape(v)
            if detail == "pages":
                val = val.replace("–", "--")
            rows.append((name, val))
        if not d.get("title") and not d.get("authors"):
            rows.insert(0, ("title", _bib_escape(s.get("name") or "")))
        have = {r[0] for r in rows}
        for k, v in extra.items():                # what the file held, put back
            if _private(k):
                continue
            name = k.lower()
            if name in have:
                name = "x-" + name
            have.add(name)
            rows.append((name, _bib_escape(v)))
        key = _key(s, used)
        body = ",\n".join(f"  {name} = {{{val}}}" for name, val in rows)
        out.append(f"@{kind}{{{key},\n{body}\n}}")
    return "\n\n".join(out) + ("\n" if out else "")


__all__ = ["read_bib", "read_ris", "read_file", "plan", "plan_file", "plan_text", "write_bib",
           "written_out", "PRIVATE_EXTRA",
           "Read", "Plan"]

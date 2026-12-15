"""A critique as notes the app can act on (A.28, 4 Dec).

A chapter Critique is prose and plain sentences; readiness and the
promise check are lists; the Improve window keeps its own points. Each
becomes a :class:`Note`: what is wrong, the passage it is about (quoted
and found in the chapter), how serious, the fix proposed, and whose
reading it is (the app's measure or a model's).

* :func:`from_report` reads a ``CritiqueReport``: the "[MAJOR] •
  Passage: "…" • How to strengthen: …" items in each section's
  ``narrative`` (the format the report prompts ask for; nothing read them
  back before), then ``major_issues``, ``minor_issues`` and
  ``suggestions`` (a quoted string in one becomes its quote).
* :func:`from_readiness`, :func:`from_promise`, :func:`from_improve`,
  :func:`from_writer` for the other sources.
* :func:`locate` finds a note's passage: exactly, else the nearest
  sentence (``near``), else ``lost``. A lost note is said and never acted
  on. :func:`relocate` does it again after the chapter changed.
* :func:`merge` makes two notes on one passage about one thing one note;
  the major one wins.
* :func:`by_model` asks the Critique model once, only when the plain
  reading of a model's report found fewer than three located notes.
* :func:`covers` says how much of the chapter the reports read.
* :func:`keep` / :func:`newest`: each finished critique run's notes are
  kept for the chapter (in memory until A.29's session file), so the
  writer need not click Save Critique first.

No Qt. No model unless :func:`by_model` is called.
"""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from src.ai import revise_prompts  # noqa: F401  (registers revise.notes)

WEIGHTS = ("major", "minor")
FOUND = ("exact", "near", "lost", "whole")
STATES = ("open", "taken", "changed", "refused", "left")
NEAR = 0.6               # sentence similarity that counts as the same passage
FEW = 3                  # fewer located notes than this: the model is asked
QUOTE_WORDS = 25

_TAG = re.compile(r"\*{0,2}\[(MAJOR|MINOR)\]\*{0,2}", re.I)
_PASSAGE = re.compile(r"Passage\s*:\s*[\"“”']?(.+?)[\"“”']?\s*(?:[•\-\*]\s*)?(?=How to strengthen|$)",
                      re.I | re.S)
_HOW = re.compile(r"How to strengthen\s*:\s*(.+)", re.I | re.S)
_QUOTED = re.compile(r"[\"“]([^\"“”]{12,}?)[\"”]")
_FIGURE = re.compile(r"\d[\d,.]*\s*%?")


@dataclass
class Note:
    problem: str
    fix: str = ""
    quote: str = ""
    weight: str = "minor"
    source: str = "writer"           # critique:<report> | readiness | promise | improve | writer
    by: str = "app"                  # app (measured) | model (a model's reading) | writer
    start: int = -1
    end: int = -1
    found: str = ""                  # exact | near | lost | whole
    state: str = "open"
    words: str = ""                  # what the writer said of it
    figure: str = ""                 # the measured figure, for the app's own findings
    id: str = field(default_factory=lambda: "n" + uuid.uuid4().hex[:8])

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Note":
        known = {k: d[k] for k in cls.__dataclass_fields__ if k in d}
        return cls(**known)

    @property
    def located(self) -> bool:
        return self.found in ("exact", "near")


# ── Reading the sources ───────────────────────────────────────────────

def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("**", "")).strip(" \t•-*")


def _split_how(how: str) -> Tuple[str, str]:
    """A "How to strengthen" line holds the problem and the fix together:
    the first sentence is the problem, the rest the fix (or the whole
    line both, when it is one sentence)."""
    how = _clean(how)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", how, maxsplit=1)
    if len(parts) == 2 and len(parts[1].split()) >= 3:
        return parts[0], parts[1]
    return how, how


def _items(narrative: str) -> List[Tuple[str, str]]:
    """(weight, the item's text) for each [MAJOR]/[MINOR] item."""
    out = []
    hits = list(_TAG.finditer(narrative or ""))
    for i, m in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(narrative)
        chunk = narrative[m.end():end]
        chunk = re.split(r"\n\s*\n|\n\s*\d+\.\s+[A-Z][A-Z ]{3,}", chunk)[0]
        out.append((m.group(1).lower(), chunk))
    return out


def _note_of(weight: str, chunk: str, source: str, by: str) -> Optional[Note]:
    p = _PASSAGE.search(chunk)
    h = _HOW.search(chunk)
    quote = _clean(p.group(1)).strip("\"“”' ") if p else ""
    if h:
        problem, fix = _split_how(h.group(1))
    else:
        text = _clean(_PASSAGE.sub("", chunk))
        if not text:
            return None
        problem, fix = _split_how(text)
    if not problem:
        return None
    return Note(problem=problem, fix=fix, quote=" ".join(quote.split()[:QUOTE_WORDS + 5]),
                weight=weight, source=source, by=by)


def _plain(item: str, weight: str, source: str, by: str) -> Note:
    item = _clean(item)
    q = _QUOTED.search(item)
    quote = q.group(1).strip() if q else ""
    problem = _clean(_QUOTED.sub("", item).replace("()", "")).rstrip(" (") if quote else item
    fig = _FIGURE.search(item) if by == "app" else None
    return Note(problem=problem or item, fix="", quote=quote, weight=weight, source=source,
                by=by, figure=fig.group(0).strip() if fig else "")


def from_report(report: Any, chapter_title: str, text: str = "") -> List[Note]:
    """The notes in one chapter's sections of ``report``, located in
    ``text`` when given, merged."""
    notes: List[Note] = []
    for ch in getattr(report, "chapters", None) or []:
        if chapter_title and getattr(ch, "chapter_title", "") != chapter_title:
            continue
        for s in getattr(ch, "sections", None) or []:
            kind = getattr(getattr(s, "report_type", None), "value", "") or "report"
            source = f"critique:{kind}"
            from_model = set((getattr(s, "item_sources", None) or {}))
            for weight, chunk in _items(getattr(s, "narrative", "") or ""):
                n = _note_of(weight, chunk, source, "model")
                if n is not None:
                    notes.append(n)
            for weight, items in (("major", s.major_issues or []), ("minor", s.minor_issues or [])):
                for it in items:
                    if isinstance(it, str) and it.strip():
                        notes.append(_plain(it, weight, source,
                                            "model" if it in from_model else "app"))
            for it in s.suggestions or []:
                if isinstance(it, str) and it.strip():
                    n = _plain(it, "minor", source, "model" if it in from_model else "app")
                    n.fix = n.problem
                    notes.append(n)
    if any("genre" in (n.problem + n.fix).lower() for n in notes):
        from src.ai import genre_prompt                    # A.50: a convention's note
        cards = None
        for n in notes:
            if "genre" in (n.problem + n.fix).lower():
                if cards is None:
                    from src.data import genre_cards
                    cards = genre_cards.all_cards()
                genre_prompt.mark_note(n, cards)
    if text:
        for n in notes:
            locate(n, text)
    return merge(notes)


def from_readiness(items: Iterable[Any], text: str = "") -> List[Note]:
    out = []
    for it in items or []:
        if getattr(it, "dismissed", False):
            continue
        sug = list(getattr(it, "suggestions", None) or [])
        n = Note(problem=_clean(getattr(it, "reason", "") or getattr(it, "note", "")),
                 fix=_clean(sug[0]) if sug else "", quote=_clean(getattr(it, "text", "")),
                 weight="major" if getattr(it, "verdict", "") == "problem" else "minor",
                 source="readiness", by="model" if getattr(it, "note", "") else "app",
                 start=int(getattr(it, "start", -1)), end=int(getattr(it, "end", -1)))
        if text and 0 <= n.start < n.end <= len(text) and \
                _norm(text[n.start:n.end]) == _norm(n.quote):
            n.found = "exact"
        elif text:
            locate(n, text)
        else:
            n.found = "exact" if n.start >= 0 else ""
        out.append(n)
    return out


def from_promise(result: Any, text: str = "") -> List[Note]:
    out = []
    for v in getattr(result, "promise_violations", None) or []:
        out.append(Note(problem=_clean(v.violation_description), fix=_clean(v.suggestion),
                        quote=_clean(v.quote), source="promise", by="model",
                        weight="major" if v.severity == "high" else "minor"))
    for c in getattr(result, "character_inconsistencies", None) or []:
        out.append(Note(problem=_clean(f"{c.character_name}: {c.description}"),
                        fix=_clean(c.suggestion), quote=_clean(c.quote), source="promise",
                        by="model", weight="minor"))
    for n in out:
        if text:
            locate(n, text)
    return out


def from_improve(records: Iterable[Dict[str, Any]], text: str = "") -> List[Note]:
    """The Improve window's critique points (``improve_notes`` records)."""
    out = []
    for rec in records or []:
        passage = _clean(rec.get("passage") or "")
        crit = rec.get("critique") or {}
        for i, it in enumerate(crit.get("issues") or []):
            if f"c:issues:{i}" in (rec.get("dismissed") or []):
                continue
            words = it if isinstance(it, str) else (it.get("text") or it.get("issue") or "")
            fix = "" if isinstance(it, str) else (it.get("fix") or it.get("suggestion") or "")
            if words:
                out.append(Note(problem=_clean(words), fix=_clean(fix), quote=passage[:400],
                                source="improve", by="model"))
    for n in out:
        if text:
            locate(n, text)
    return out


def from_writer(words: str, text: str = "") -> Note:
    """A note the writer types ("cut the dream in the middle"): theirs,
    taken from the start. A quoted passage in it is located."""
    q = _QUOTED.search(words or "")
    n = Note(problem=_clean(words), fix=_clean(words), quote=q.group(1) if q else "",
             weight="major", source="writer", by="writer", state="taken", words=words or "")
    if text:
        locate(n, text)
    return n


# ── Finding the passage ───────────────────────────────────────────────

def _norm(s: str) -> str:
    s = (s or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("_", "")
    return re.sub(r"\s+", " ", s).strip(" .,;:!?\"'").lower()


def sentence_spans(text: str) -> List[Tuple[int, int]]:
    """(start, end) of each sentence; a line break inside a paragraph is
    not a sentence's end."""
    out = []
    for m in re.finditer(r"[^.!?\n]*(?:\n(?!\s*\n)[^.!?\n]*)*(?:[.!?]+[”’\"')\]]*|$)", text or ""):
        a, b = m.start(), m.end()
        while a < b and text[a].isspace():
            a += 1
        if b - a > 1:
            # “Stay, brother!” he cried. is one sentence: a speech's ! or ?
            # followed by a lower-case word does not end it
            if out and text[a].islower() and re.search(r"[!?…][”’\"']\s*$", text[out[-1][0]:a]):
                out[-1] = (out[-1][0], b)
            else:
                out.append((a, b))
    return out


def locate(note: Note, text: str) -> Note:
    """Sets ``found``, ``start`` and ``end``. A note with no quote is about
    the whole chapter."""
    if not (note.quote or "").strip():
        note.found, note.start, note.end = "whole", -1, -1
        return note
    from src.ai import text_links
    hit = text_links.locate(text or "", note.quote)
    if hit and _norm(text[hit[0]:hit[1]]) == _norm(note.quote):
        note.found, note.start, note.end = "exact", hit[0], hit[1]
        return note
    from src.ai.rewrite_quality import similarity
    best, score = None, 0.0
    for a, b in sentence_spans(text or ""):
        s = similarity(note.quote, text[a:b])
        if s > score:
            best, score = (a, b), s
    if best and score >= NEAR:
        note.found, note.start, note.end = "near", best[0], best[1]
    else:
        note.found, note.start, note.end = "lost", -1, -1
    return note


def relocate(notes: Sequence[Note], text: str) -> Dict[str, int]:
    """Each note found again in the changed chapter: how many moved, how
    many are now lost."""
    moved = lost = 0
    for n in notes:
        if n.found == "whole":
            continue
        was = (n.start, n.end, n.found)
        locate(n, text)
        if n.found == "lost" and was[2] != "lost":
            lost += 1
        elif (n.start, n.end) != was[:2] and n.located:
            moved += 1
    return {"moved": moved, "lost": lost}


# ── One note for one thing ─────────────────────────────────────────────

def _same(a: Note, b: Note) -> bool:
    from src.ai.rewrite_quality import similarity
    if a.located and b.located:
        overlap = min(a.end, b.end) - max(a.start, b.start)
        if overlap <= 0:
            return False
        return similarity(a.problem, b.problem) >= 0.25 or _norm(a.quote) == _norm(b.quote)
    if a.quote and b.quote and _norm(a.quote) == _norm(b.quote):
        return True
    if not a.quote and not b.quote:
        return similarity(a.problem, b.problem) >= NEAR or \
            bool(a.fix and b.fix and similarity(a.fix, b.fix) >= NEAR)
    # a suggestion with no passage that repeats a placed note's fix
    placed, loose = (a, b) if a.quote else (b, a)
    return bool(placed.fix and similarity(loose.fix or loose.problem, placed.fix) >= NEAR)


def merge(notes: Sequence[Note]) -> List[Note]:
    out: List[Note] = []
    for n in notes:
        twin = next((o for o in out if _same(o, n)), None)
        if twin is None:
            out.append(n)
            continue
        if n.weight == "major":
            twin.weight = "major"
        if len(n.fix) > len(twin.fix) and n.fix != n.problem:
            twin.fix = n.fix
        if not twin.figure and n.figure:
            twin.figure = n.figure
        if twin.by == "app" and n.by == "model":
            pass                                  # a measured finding stays the app's
    return out


# ── How much the critique read ─────────────────────────────────────────

READ = {"small": 1200, "mid": 2500}


def covers(report: Any, tier: str, words: int) -> Tuple[int, int]:
    """(words the reports read, words in the chapter). A large or frontier
    model reads the whole chapter up to 12,000 words (A.7)."""
    from src.ai.model_profile import WHOLE_CHAPTER
    read = READ.get(tier, WHOLE_CHAPTER)
    return min(read, words), words


def covers_words(report: Any, tier: str, words: int) -> str:
    read, total = covers(report, tier, words)
    if read >= total:
        return ""
    return f"The critique read the first {read:,} words of {total:,}."


# ── The model, once ───────────────────────────────────────────────────

def by_model(llm: Any, report_text: str, text: str, tier: str = "mid", *,
             private: Sequence[str] = (), project: Any = None) -> List[Note]:
    """The Critique model's reading of the notes in a report the plain
    reading could not use. Its notes are the model's; a quote not in the
    chapter is lost, never guessed.

    X.9 (finding B13): the reply is sized by the notes the report holds; the
    report is the words asked about and the chapter what the app knows
    (its start kept), fitted to the model. A report too long for the model,
    or holding more notes than one reply can carry, is read in pieces and
    the notes joined. A request that fits is the same text as before."""
    if llm is None or not (report_text or "").strip():
        return []
    from src.ai import context_budget as cb, privacy, request_budget as rb, request_fit
    from src.ai import revise_prompts, tool_registry
    read = READ.get(tier, 12000)
    chapter = " ".join((text or "").split()[:read])
    report = report_text.strip()
    if private:
        report, chapter = privacy.redact(report, private), privacy.redact(chapter, private)
    system = revise_prompts.system("revise.notes", tier, project)
    task = "revise: notes from a report"
    budget = rb.plan(llm, task, notes_reply(report))
    queue = [report]
    if not budget.enough and budget.rounds > 1:          # more notes than one reply holds
        queue = cb.pieces(report, max(cb.SPLIT_LEAST, cb.count(llm, report) // budget.rounds
                                      + 1), llm) or [report]
    out: List[Note] = []
    asked = 0
    while queue and asked < MOST_PIECES:
        piece = queue.pop(0)
        head = "THE CRITIQUE\n"
        parts = [cb.Part("critique", head + piece, cb.WORDS, "the critique", head=head),
                 cb.Part("chapter", "THE CHAPTER\n" + chapter, cb.KNOWN, "the chapter",
                         head="THE CHAPTER\n", keep="start"),
                 cb.Part("ask", "List the critique's notes as JSON.")]
        shaped = request_fit.shape(llm, task, notes_reply(piece), parts, system=system,
                                   want=1600, split=True)
        if len(shaped.pieces) > 1:                      # the rest of this piece, next
            rest = [x[len(head):] if x.startswith(head) else x for x in shaped.pieces[1:]]
            queue = rest + queue
        asked += 1
        try:
            raw = llm.generate_text(shaped.prompt, system_prompt=system, temperature=0.2,
                                    max_tokens=shaped.max_tokens) or ""
        except Exception as e:                              # noqa: BLE001
            print(f"[revise notes] model: {e}")
            continue
        out += _read_notes(raw, text)
    return merge(out) if asked > 1 else out


MOST_PIECES = 12          #: X.9: a report is read in at most this many pieces
PER_NOTE = 110            #: tokens: one note's JSON (problem, fix, quote, weight)
_NOTE_LINE = re.compile(r"(?m)^\s*(?:[-*•]|\d+[.)]|\*\*\[|\[(?:MAJOR|MINOR))")


def notes_reply(report: str) -> Any:
    """X.9: the reply a report's notes need: one note a bullet, numbered
    line or severity mark it holds (at least three)."""
    from src.ai import request_budget as rb
    n = max(3, len(_NOTE_LINE.findall(report or "")))
    return rb.Reply(per_item=PER_NOTE, items=n, format=20)


def _read_notes(raw: str, text: str) -> List[Note]:
    from src.ai import tool_registry
    data = tool_registry.loads(raw) or {}
    items = data.get("notes") if isinstance(data, dict) else data
    out = []
    for it in items or []:
        if not isinstance(it, dict) or not _clean(str(it.get("problem") or "")):
            continue
        w = str(it.get("weight") or "minor").lower()
        n = Note(problem=_clean(str(it["problem"])), fix=_clean(str(it.get("fix") or "")),
                 quote=_clean(str(it.get("quote") or "")),
                 weight=w if w in WEIGHTS else "minor", source="critique:model", by="model")
        locate(n, text or "")
        out.append(n)
    return out


def report_text(report: Any, chapter_title: str = "") -> str:
    parts = []
    for ch in getattr(report, "chapters", None) or []:
        if chapter_title and ch.chapter_title != chapter_title:
            continue
        for s in ch.sections or []:
            parts += [s.narrative or "", *(s.major_issues or []), *(s.minor_issues or [])]
    return "\n".join(p for p in parts if p)


def read_report(report: Any, chapter_title: str, text: str, *, llm: Any = None,
                tier: str = "mid", private: Sequence[str] = (), project: Any = None) -> List[Note]:
    """The plain reading; the model asked only when it found fewer than
    three located notes in a model's report."""
    notes = from_report(report, chapter_title, text)
    if llm is not None and getattr(report, "has_llm", False) and \
            sum(1 for n in notes if n.located) < FEW:
        notes = merge(notes + by_model(llm, report_text(report, chapter_title), text, tier,
                                       private=private, project=project))
    return notes


# ── The list the chat shows ───────────────────────────────────────────

def order(notes: Sequence[Note]) -> List[Note]:
    """Major first, then by place in the chapter (the whole-chapter notes
    after the placed ones)."""
    return sorted(notes, key=lambda n: (n.weight != "major", n.start < 0, n.start))


def words(notes: Sequence[Note], word: str = "chapter") -> str:
    """The numbered list: weight, quote, problem, proposal, and whose
    reading it is."""
    lines = []
    for i, n in enumerate(order(notes), 1):
        head = f"{i}. **{'Major' if n.weight == 'major' else 'Minor'}**"
        if n.found == "lost":
            where = f" “{n.quote}”: I could not find this passage; it may have changed."
        elif n.found == "whole":
            where = f" (the whole {word})"
        elif n.quote:
            where = f" “{n.quote}”"
        else:
            where = ""
        who = (f" (measured: {n.figure})" if n.by == "app" and n.figure else
               " (the model's reading)" if n.by == "model" else
               " (your note)" if n.by == "writer" else "")
        body = n.problem
        if n.fix and n.fix != n.problem:
            body += f" Proposed: {n.fix}"
        lines.append(f"{head}{where} {body}{who}".strip())
    return "\n".join(lines)


# ── Kept per chapter (in memory until A.29's session file) ─────────────

_KEPT: Dict[str, Dict[str, Dict[str, Any]]] = {}


def text_hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def _key(project: Any) -> str:
    return str(getattr(project, "project_path", "") or "") or f"id:{id(project)}"


def chapter_for(project: Any, title: str, scope_id: Optional[str] = None) -> Any:
    ms = None
    if scope_id and hasattr(project, "get_manuscript_for"):
        try:
            ms = project.get_manuscript_for(scope_id)
        except Exception:                                   # noqa: BLE001
            ms = None
    ms = ms or getattr(project, "manuscript", None)
    for ch in getattr(ms, "chapters", None) or []:
        if getattr(ch, "title", "") == title:
            return ch
    return None


def keep(project: Any, report: Any) -> int:
    """Each chapter of a finished critique run: its notes kept under the
    chapter's id with the text's hash. Returns how many chapters."""
    if project is None or report is None or getattr(report, "stopped", False):
        return 0
    scope = getattr(report, "scope_id", None)
    n = 0
    for ch_rep in getattr(report, "chapters", None) or []:
        ch = chapter_for(project, ch_rep.chapter_title, scope)
        if ch is None:
            continue
        text = getattr(ch, "content", "") or ""
        notes = from_report(report, ch_rep.chapter_title, text)
        _KEPT.setdefault(_key(project), {})[ch.id] = {
            "hash": text_hash(text), "notes": [x.to_dict() for x in notes],
            "title": ch_rep.chapter_title, "scope": scope or "",
            "words_read": None}
        n += 1
    return n


def newest(project: Any, chapter: Any) -> Tuple[List[Note], Dict[str, int]]:
    """The newest kept notes for ``chapter``, found again in its text when
    it changed since: (notes, {"moved", "lost"})."""
    entry = _KEPT.get(_key(project), {}).get(getattr(chapter, "id", ""))
    if not entry:
        return [], {"moved": 0, "lost": 0}
    notes = [Note.from_dict(d) for d in entry["notes"]]
    text = getattr(chapter, "content", "") or ""
    if text_hash(text) == entry["hash"]:
        return notes, {"moved": 0, "lost": 0}
    return notes, relocate(notes, text)


def forget(project: Any) -> None:
    _KEPT.pop(_key(project), None)

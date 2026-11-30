"""Reader engagement, on a passage (piece C.17; tests_tab.md T1 to T11; prompt
19 in ``prompts_engage``).

Asked for by the writer (28 Nov 2026), one of the eight. The book check gives
each chapter one figure for how strongly it pulls a reader on (the Reader's
pull check, ``readiness_checks.editor.reader_pull``, from the chapter digest's
``reader`` entry); this asks, paragraph by paragraph, of the highlight or the
scene at the cursor: where is a reader held, where do they drift, where would
they skim? It is the book check's own tools asked about a passage
(tests_tab.md, *The four the book check already does*): no second copy of a
scan or a scale, nothing counted toward readiness.

* **The scan** (``scan``, no model): where a reader **may** drift, each named
  from its own module: a paragraph over 150 words with no dialogue and no
  action (the Opening pages' ``first_happening``), a run of two or more
  sentences that look back (its ``looking_back``), a paragraph where the
  Overly descriptive scan nominates two sentences or more
  (``overdescription.scan``). Each part is shown only at two in five on the
  marked passages (T6); below that the card gives what the text shows (the
  paragraphs' lengths and the share of dialogue, ``measures``).
* **With a model** (``model_engage``, prompt 19): each paragraph held,
  drifted or skimmed; the best line; each LOST ME (a model's note, Right ·
  Not right); the pull, on the Reader's pull scale.
* **The book check's pull** for the chapter (``book_pull``), when the
  chapter digest was made from the chapter as it is now, is shown beside, in
  every tier; it is read, never made or written.
* **Stored**: a model's reading as C.1's (kind ``"engage"``); a scan nothing.
  The book check's pull rides in the result under ``_book``, which
  ``character_tests.store`` leaves out (the card reads it again).

Nothing here changes the text (rule 5) or counts toward readiness. No Qt.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import prompts_engage as pe

ENGAGE = "engage"
TITLE = "Reader engagement"
LONG_WORDS = 150                 # a paragraph longer than this, with nothing happening
RUN = 2                          # sentences that look back, one after another
DESCRIBED = 2                    # sentences the Overly descriptive scan nominates, in a paragraph
SCAN_CANNOT = ("Where {reader} is held, drifts or would skim, paragraph by paragraph, the best "
               "line and the pull: a model reads this.")
REASONS = {"long": "over {n} words with no dialogue and no action",
           "back": "{n} sentences in a row that look back",
           "described": "{n} sentences the Overly descriptive scan would trim"}
# Copy for a reader (T8): three questions under the words.
QUESTIONS = ("Where were you held?",
             "Where did your attention drift, or would you skim?",
             "Would you read on after the last line?")
COPY_HEAD = "Reading this for pleasure, as you would any story:"


# ── The kind's words ───────────────────────────────────────────────────

def chapter_word(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "chapter")
    except Exception:
        return "chapter"


def audience(project: Any) -> str:
    """"reader" ("listener", "viewer"): the kind's word for its audience."""
    from src.ai import cold_read
    return (cold_read.first_reader(project) or "a first reader").split()[-1]


def one_view(project: Any) -> str:
    """The Reader's pull check's words, in the kind's: "One reader's view,
    never a prediction of where real readers stop." """
    who = audience(project)
    return f"One {who}'s view, never a prediction of where real {who}s stop."


def spoken(project: Any) -> bool:
    try:
        from src.data import script_marks
        return script_marks.applies(project)
    except Exception:
        return False


def _masked(project: Any, text: str) -> str:
    """What is read, at the same offsets: a script's cues, labels and
    headings blanked (``script_marks.mask``); a Novel's text as it is."""
    try:
        from src.data import script_marks
        return script_marks.mask(project, text or "")
    except Exception:
        return text or ""


# ── The scan ───────────────────────────────────────────────────────────

def _trim(text: str, a: int, b: int) -> Tuple[int, int]:
    seg = text[a:b]
    return a + len(seg) - len(seg.lstrip()), a + len(seg.rstrip())


def _first_words(text: str, n: int = 10) -> str:
    """The first words, as heard (a script's label left out), without the
    quotation marks a line opens with (the card puts its own round them)."""
    return " ".join(text.split()[:n]).strip('"“”')


def scan(project: Any, passage: cp.Passage) -> List[Dict[str, Any]]:
    """Where a reader may drift: [{reason: "long" | "back" | "described",
    para, start, end (in the passage), quote, n}], in the passage's order. Each
    part is the book check's own scan (no second copy)."""
    from src.ai import overdescription
    from src.ai.readiness_checks import opening as op
    masked = _masked(project, passage.text)
    out: List[Dict[str, Any]] = []
    for n, (off, words) in enumerate(passage.paragraphs, 1):
        heard = masked[off:off + len(words)]
        count = len(heard.split())
        if count > LONG_WORDS and op.first_happening(heard)[0] is None:
            out.append({"reason": "long", "para": n, "start": off, "end": off + len(words),
                        "quote": _first_words(heard), "n": LONG_WORDS, "words": count})
    # A run of sentences that look back: one straight after another.
    back = [_trim(masked, a, b) for a, b, _t in op.looking_back(masked)]
    run: List[Tuple[int, int]] = []

    def close():
        if len(run) >= RUN:
            a, b = run[0][0], run[-1][1]
            out.append({"reason": "back", "para": passage.paragraph_at(a), "start": a, "end": b,
                        "quote": _first_words(masked[a:b], 12), "n": len(run)})
    for a, b in back:
        if run and masked[run[-1][1]:a].strip():
            close()
            run = []
        run.append((a, b))
    close()
    # Description the Overly descriptive scan nominates: two or more in a paragraph.
    flags = overdescription.scan(masked)
    for n, (off, words) in enumerate(passage.paragraphs, 1):
        mine = [f for f in flags if off <= f.start < off + len(words)]
        if len(mine) >= DESCRIBED:
            a, b = _trim(masked, mine[0].start, mine[-1].end)
            out.append({"reason": "described", "para": n, "start": a, "end": b,
                        "quote": _first_words(masked[a:b], 12), "n": len(mine)})
    out.sort(key=lambda d: (d["start"], d["reason"]))
    return out


def reason_words(item: Dict[str, Any]) -> str:
    return REASONS.get(item.get("reason", ""), "").format(n=item.get("n", ""))


# ── What the text shows (every tier; never stored) ─────────────────────

def measures(project: Any, passage: cp.Passage) -> Dict[str, Any]:
    """{paragraphs: [words per paragraph], longest: {para, words, start, end,
    quote} (offsets in the chapter) or None, dialogue: 0 to 1 (None for a
    script, which is all spoken), spoken}."""
    from src.ai import dialogue_craft
    masked = _masked(project, passage.text)
    rows = []
    for n, (off, words) in enumerate(passage.paragraphs, 1):
        rows.append((n, len(masked[off:off + len(words)].split()), off, off + len(words)))
    rows = [r for r in rows if r[1]]
    longest = None
    if rows:
        n, w, a, b = max(rows, key=lambda r: r[1])
        longest = {"para": n, "words": w, "start": passage.start + a, "end": passage.start + b,
                   "quote": _first_words(masked[a:b])}
    is_spoken = spoken(project)
    return {"paragraphs": [r[1] for r in rows], "longest": longest, "spoken": is_spoken,
            "dialogue": None if is_spoken else float(dialogue_craft.dialogue_share(masked))}


# ── The book check's pull for the chapter (read, never made) ──────────

def book_pull(project: Any, chapter: Any, text: str) -> Optional[Dict[str, Any]]:
    """The Reader's pull of the chapter from its digest, when the digest was
    made from the chapter as it is now: {pull, why, quote, start, end, model,
    short} (offsets in the chapter). None otherwise (no digest, or stale)."""
    cid = getattr(chapter, "id", "") or ""
    if project is None or not cid or not text:
        return None
    try:
        from src.ai import chapter_digest
        try:
            scope, _ch = project.find_chapter_with_scope(cid)
        except Exception:
            scope = None
        entry = chapter_digest.for_project(project, scope, texts={cid: text}).get(chapter, text)
    except Exception as e:
        print(f"[engage] the book check's pull not read: {e}")
        return None
    r = (entry or {}).get("reader") if isinstance(entry, dict) else None
    if not isinstance(r, dict) or not isinstance(r.get("pull"), int):
        return None
    s, e = r.get("start", -1), r.get("end", -1)
    quote = str(r.get("quote", "") or "")
    if not (isinstance(s, int) and isinstance(e, int) and 0 <= s < e <= len(text)
            and quote and cp.find_quote(text[s:e], quote) is not None):
        s, e, quote = -1, -1, ""
    model = str(entry.get("model", "") or "")
    return {"pull": int(r["pull"]), "why": str(r.get("why", "") or "")[:200], "quote": quote,
            "start": s, "end": e, "model": model, "short": ct.short_name(model)}


# ── Without a model (T1) ───────────────────────────────────────────────

def _scan_items(project: Any, passage: cp.Passage) -> List[Dict[str, Any]]:
    items = []
    for d in scan(project, passage):
        if not pe.part_meets(d["reason"]):
            continue
        items.append(dict(d, field="drift", start=passage.start + d["start"],
                          end=passage.start + d["end"]))
    return items


def plain_engage(project: Any, passage: cp.Passage, chapter: Any = None, notice: str = "",
                 text: str = "") -> Dict[str, Any]:
    """The scan's drifts (each part shown when it has earned its place, T6),
    else what the text shows; the book check's pull beside. Never empty."""
    text = text or passage.text
    on = pe.scan_meets()
    items = _scan_items(project, passage) if on else []
    return ct.result(ENGAGE, ct.SCAN if on else ct.NOTES_BY, passage, chapter, notice=notice,
                     items=items, scan_on=on, figure=pe.scan_figure(), spoken=spoken(project),
                     _book=book_pull(project, chapter, text) if chapter is not None else None)


# ── With a model ───────────────────────────────────────────────────────

def read(llm: Any, passage: cp.Passage, compact: bool) -> Dict[str, Any]:
    """Prompt 19 on a passage (the app's and the scorer's): the parsed
    answer, offsets in the passage. Raises ``cp.Unreadable``."""
    system, user = pe.engage_prompt(passage.numbered(), len(passage.paragraphs), compact)
    return pe.parse_engage(ct._ask(llm, ENGAGE, system, user), passage, compact)


def model_engage(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                 text: str = "") -> Dict[str, Any]:
    """Prompt 19 on the highlight or the scene at the cursor. Raises
    ``cp.Unreadable`` (and whatever the model raises)."""
    text = text or passage.text
    compact = ct.is_compact(llm)
    got = read(llm, passage, compact)
    items = []
    if got["best"]:
        b = got["best"]
        items.append(dict(b, field="best", start=passage.start + b["start"],
                          end=passage.start + b["end"]))
    for lost in got["lost"]:
        items.append(dict(lost, field="lost", start=passage.start + lost["start"],
                          end=passage.start + lost["end"]))
    return ct.result(ENGAGE, ct.MODEL, passage, chapter, model=ct.model_name(llm), items=items,
                     marks=got["marks"], pull=got["pull"], lost_none=got["lost_none"],
                     grouped=got["grouped"], compact=compact, dropped=got["dropped"],
                     spoken=spoken(project),
                     _book=book_pull(project, chapter, text) if chapter is not None else None)


def reader_copy(text: str) -> str:
    """Copy for a reader: the words as they are and the three questions
    (C.6's ``cold_read.reader_copy``, with this test's questions)."""
    from src.ai import cold_read
    return cold_read.reader_copy(text, QUESTIONS, COPY_HEAD)

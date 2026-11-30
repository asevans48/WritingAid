"""Say it aloud (piece C.13): the checks for the ear on the words a test
reads, gathered in one card on Write ▸ Tests (🗣 Voice ▾ ▸ Say it aloud).

**No model, and no rule of its own** (rule 14): every finding is
``ear_checks``' (F.5), found the way the page finds it
(``style_checks.analyze_paragraph`` on the paragraph with a script's marks
blanked, ``script_marks.mask``), with all five checks run whether or not
they are ticked in ✓ Checks ▾ (the test is asked for). The words are timed
as Read Aloud says them (``script_marks.aloud``: cues and labels left out,
a real person's name as "Say it as" spells it) at the project's speaking
pace. It is the same in every tier, so its card is headed **Scan**.

What it reads, by the manuscript's kind (G.1's ``kind_of``):

* **a Novel**: the spoken lines only (``dialogue_speakers.attribute_lines``,
  each line on its own, grouped by speaker); with the session's tick **Read
  the narration too (for an audiobook)**, every paragraph as the page reads
  it, a finding inside a quoted line still given to its speaker;
* **a spoken kind** (Video series, Podcast): the passage as it is heard,
  each line by its speaker label, which is what the page's marks list;
* **an article** (Editorial series, Journalism): every paragraph.

Nothing is stored (T9) and nothing changes: no tick, no mark on the page,
no word of the text. **Right · Not right** on a finding counts under the
ear check's own name (``check_outcomes.check_for_kind``, M.2), the same
count the page's marks use, so a trial can still become a full check.

No Qt.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from src.utils import ear_checks

KIND = "aloud"                     # character_tests.ALOUD
SPOKEN, HEARD, ALL = "spoken", "heard", "all"      # what it reads (see above)
NARRATION_TICK = "Read the narration too (for an audiobook)"
NO_SPEAKER = "no speaker label"
UNCLEAR = "not sure who"
NARRATION = "Narration"

_SESSION: Dict[str, bool] = {"narration": False}   # the tick, for this session only

# The checks in the card's words (the brief: "out of breath, hard to say,
# could be misheard, a long wait for the point, a lost thread").
WORDS = {"breath": "Out of breath", "front": "A long wait for the point",
         "hard_to_say": "Hard to say", "say_aloud": "Reads badly aloud",
         "misheard": "Could be misheard", "lost_thread": "A lost thread"}


# ── The session's tick ─────────────────────────────────────────────────

def narration() -> bool:
    return bool(_SESSION["narration"])


def set_narration(on: bool) -> None:
    _SESSION["narration"] = bool(on)


# ── Which checks, which words, what pace ───────────────────────────────

def shown_checks() -> Tuple[str, ...]:
    """The ear checks whose figure on the marked scripts is two in five or
    better (T6): all five today."""
    out = []
    for kind in ear_checks.EAR_KINDS:
        right, of = ear_checks.SCORES.get(kind, (0, 0))
        if of and right * 5 >= of * 2:
            out.append(kind)
    return tuple(out)


def figure() -> str:
    """"flagged right: Too long for one breath 4 of 5, …" (F.5's marked
    scripts; ``ear_checks.SCORES``)."""
    bits = []
    for kind in shown_checks():
        right, of = ear_checks.SCORES[kind]
        bits.append(f"{_label(kind)} {right} of {of}")
    return "flagged right: " + ", ".join(bits)


def _label(kind: str) -> str:
    from src.utils.style_checks import KINDS
    return KINDS.get(kind, (kind,))[0]


def reads(project: Any) -> str:
    """SPOKEN for a Novel, HEARD for a kind with speakers and cues, ALL for
    an article."""
    from src.data import script_marks
    from src.models import project_kind as pk
    if script_marks.applies(project):
        return HEARD
    return SPOKEN if pk.kind_of(project) == pk.NOVEL else ALL


def pace(project: Any) -> int:
    """Words a minute aloud: the project's speaking pace for a timed kind
    (F.3), the spoken default (150) for the others; a Novel's own pace is a
    reading pace, not a speaking one."""
    from src.data import runtime
    try:
        if runtime.timed(project):
            return runtime.pace(project)
    except Exception:
        pass
    return runtime.DEFAULT_PACE


def seconds(words: int, wpm: int) -> int:
    return int(round(max(0, words) * 60 / float(wpm or 150)))


def fmt(secs: int) -> str:
    from src.data import script_marks
    return script_marks.fmt_length(secs)


def _spoken_words(project: Any, text: str) -> int:
    """Words as Read Aloud says them (``script_marks.aloud``)."""
    from src.data import script_marks
    from src.utils.style_checks import _WORD_RX
    return len(_WORD_RX.findall(script_marks.aloud(project, text or "")))


# ── The lines ──────────────────────────────────────────────────────────

class Line:
    """One unit read: a spoken line, a narration paragraph, a script line.
    ``start``/``end`` in the passage; ``read`` the words the checks read
    (same length: a script's marks blanked)."""

    def __init__(self, text: str, start: int, read: str, speaker: str, spoken: bool):
        self.text, self.start, self.read = text, start, read
        self.speaker, self.spoken = speaker, spoken

    @property
    def end(self) -> int:
        return self.start + len(self.text)


def _paragraphs(text: str):
    offset = 0
    for raw in (text or "").split("\n"):
        if raw.strip():
            yield offset, raw
        offset += len(raw) + 1


def _quotes(project: Any, text: str):
    """Each quoted line: (start of its words, end, speaker or "")."""
    from src.ai.dialogue_speakers import attribute_lines
    names = [c.name for c in (getattr(project, "characters", None) or [])
             if getattr(c, "name", "")]
    out = []
    for line in attribute_lines(text, names):
        a = line.start + 1                         # after the opening quote mark
        who = line.speaker if line.certainty in ("tag", "beat", "likely") else ""
        out.append((a, a + len(line.quote), who))
    return out


def lines_of(project: Any, text: str, mode: str, with_narration: bool) -> List[Line]:
    from src.data import script_marks
    if mode == SPOKEN and not with_narration:
        return [Line(text[a:b], a, text[a:b], who, True) for a, b, who in _quotes(project, text)]
    out = []
    for off, raw in _paragraphs(text):
        if mode == HEARD:                          # the line as it is said: no label
            m = script_marks.speaker_of(project, raw)
            who = m.name.strip() if m is not None else ""
            k = m.end if m is not None else 0
            k += len(raw[k:]) - len(raw[k:].lstrip())
            out.append(Line(raw[k:], off + k, script_marks.mask(project, raw)[k:], who, True))
        else:
            out.append(Line(raw, off, raw, "", mode != SPOKEN))
    return out


# ── The scan ───────────────────────────────────────────────────────────

def _issues(line: Line) -> List[Any]:
    from src.utils.style_checks import analyze_paragraph
    found = analyze_paragraph(line.read, set(shown_checks()))
    for i in found:
        i.text = line.text[i.start:i.end]          # what is on the page
    return sorted(found, key=lambda i: (i.start, i.end))


def _check_word(issue: Any) -> str:
    if issue.kind == "breath" and not (issue.message or "").startswith("Too long"):
        return WORDS["front"]
    return WORDS.get(issue.kind, _label(issue.kind))


def _longest(line: Line) -> Optional[Tuple[int, int, int]]:
    """The line's longest sentence in spoken words: (start, end, words)."""
    from src.utils.style_checks import _WORD_RX, sentences_with_offsets
    best = None
    for s, e, sent in sentences_with_offsets(line.read):
        n = len(_WORD_RX.findall(sent))
        if best is None or n > best[2]:
            best = (s, e, n)
    return best


def scan(project: Any, text: str, offset: int = 0,
         with_narration: Optional[bool] = None) -> Dict[str, Any]:
    """The card's figures for ``text`` (offsets in the result are ``offset``
    plus the place in ``text``, so a chapter's when ``offset`` is the
    passage's start)."""
    mode = reads(project)
    narr = narration() if with_narration is None else bool(with_narration)
    narr = narr and mode == SPOKEN
    wpm = pace(project)
    lines = lines_of(project, text, mode, narr)
    quotes = _quotes(project, text) if mode == SPOKEN and narr else []
    items, tally, words_all = [], {}, 0
    longest: Optional[Dict[str, Any]] = None
    for line in lines:
        n_words = _spoken_words(project, line.text)
        if n_words == 0:
            continue
        words_all += n_words
        issues = _issues(line)
        if quotes:                                 # narration on: a line keeps its speaker
            units = [(qa, qb, _who(mode, who, True)) for qa, qb, who in quotes
                     if line.start <= qa < line.end]
            units.append((line.start, line.end, NARRATION))
        else:
            units = [(line.start, line.end, _who(mode, line.speaker, line.spoken))]
        found: Dict[int, List[Any]] = {}
        for issue in issues:
            a, b = line.start + issue.start, line.start + issue.end
            n = next((k for k, (ua, ub, _w) in enumerate(units[:-1]) if a < ub and ua < b),
                     len(units) - 1)
            found.setdefault(n, []).append(issue)
        for k, (a, b, name) in enumerate(units):
            t = tally.setdefault(name, [0, 0])
            t[0] += 1
            if k not in found:
                continue
            t[1] += 1
            said = text[a:b]
            w = _spoken_words(project, said)
            items.append({
                "line": said, "quote": said, "start": offset + a, "end": offset + b,
                "speaker": name, "words": w, "seconds": seconds(w, wpm),
                "trips": [{"check": i.kind, "words": _check_word(i), "message": i.message,
                           "quote": i.text, "start": offset + line.start + i.start,
                           "end": offset + line.start + i.end,
                           "say": (getattr(i, "suggestions", None) or [""])[0]}
                          for i in found[k]]})
        best = _longest(line)
        if best is not None and (longest is None or best[2] > longest["words"]):
            s, e, n = best
            longest = {"quote": line.text[s:e], "start": offset + line.start + s,
                       "end": offset + line.start + e, "words": n, "seconds": seconds(n, wpm),
                       "speaker": _line_speaker(mode, line, quotes, s, e)}
    items.sort(key=lambda it: (it["start"], it["end"]))
    speakers = [{"name": k, "lines": v[0], "trip": v[1]} for k, v in tally.items() if k]
    # Those whose lines trip most first, then in the order they speak.
    speakers.sort(key=lambda s: (s["name"] in (NARRATION, UNCLEAR, NO_SPEAKER), -s["trip"]))
    return {"reads": mode, "narration": narr, "pace": wpm,
            "lines": sum(v[0] for v in tally.values()),
            "words": words_all, "seconds": seconds(words_all, wpm), "items": items,
            "longest": longest, "speakers": speakers}


def _who(mode: str, who: Optional[str], spoken: bool) -> str:
    if not spoken:
        return NARRATION if mode == SPOKEN else ""
    if who:
        return who
    return NO_SPEAKER if mode == HEARD else UNCLEAR if mode == SPOKEN else ""


def _line_speaker(mode: str, line: Line, quotes, s: int, e: int) -> str:
    if quotes:
        a, b = line.start + s, line.start + e
        q = next(((qa, qb, who) for qa, qb, who in quotes if a < qb and qa < b), None)
        return _who(mode, q[2], True) if q is not None else NARRATION
    return _who(mode, line.speaker if line.spoken else None, line.spoken)


# ── The plain result (the only one: no model) ──────────────────────────

def plain_aloud(project: Any, passage: Any, chapter: Any = None, notice: str = "",
                text: str = "") -> Dict[str, Any]:
    """Say it aloud's card (``character_tests.result``'s shape, by "scan")."""
    from src.ai import character_tests as ct
    got = scan(project, passage.text, passage.start)
    empty = ""
    if not got["lines"]:
        empty = ("No spoken lines here. Tick “" + NARRATION_TICK + "” to read the rest."
                 if got["reads"] == SPOKEN and not got["narration"] else "No words to say here.")
    return ct.result(KIND, ct.SCAN, passage, chapter, items=got.pop("items"), notice=notice,
                     empty=empty, figure=figure(), **got)


# ── Right · Not right: the ear check's own count (M.2) ─────────────────

def check_for(res: Dict[str, Any], note: str) -> str:
    """The check a finding is counted under: the ear check's own
    (``style:breath`` …), the count the page's marks use. ``note`` is
    "<line>.<finding>"."""
    from src.data import check_outcomes as co
    try:
        i, j = (int(x) for x in str(note).split("."))
        kind = res["items"][i]["trips"][j]["check"]
    except (ValueError, KeyError, IndexError, TypeError):
        return ""
    return co.check_for_kind(kind) if kind in ear_checks.EAR_KIND_SET else ""

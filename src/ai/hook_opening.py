"""Hook and opening, on a passage (piece C.15; tests_tab.md T1 to T11; prompt
17 in ``prompts_hook``).

Asked for by the writer (28 Nov 2026), one of the eight. The Opening pages
row reads the first chapter's opening and the Hook report a script's or an
article's; this asks the same of **any** chapter's opening, or of any
highlighted lines. It is the book check's own tools asked about a passage
(tests_tab.md, *The four the book check already does*): no second copy of a
scan or a scale, nothing counted toward readiness.

* **What it reads** (``opening_of``): the highlight; with nothing
  highlighted, the open chapter's first 300 words, finished at the end of
  the sentence (a spoken kind: its first 30 seconds at the project's pace,
  ``hook_retention.pace``). When the words run to the chapter's end, its
  ending is read too (``asks_ending``).
* **Without a model** (``plain_hook``, T1): the first sentence, shown; the
  Opening pages scans on these lines (``readiness_checks.opening``'s
  ``first_happening``: how many words before the first dialogue or action;
  ``looking_back``: the sentences that look back before it), named as scans,
  each shown only at two in five on the marked openings (T6); for a spoken
  kind, where the first question, turn or reveal falls, in seconds
  (``hook_retention.beat_of``, F.6's rule; its no-hook flag's figure).
* **From the book check** (``book_check``): when the passage lies in the
  manuscript's opening pages and the Opening pages *Hook and inciting
  incident* reading was made by a model from the manuscript as it is now
  (``readiness.stored_opening``), it is shown "from the book check", with
  no new call (``from_book_check``).
* **With a model** (``model_hook``, prompt 17): the hook and its kind, what
  the lines promise, the pull (the Reader's pull scale, 1 to 5), where a
  reader waits, and the ending's last pull where asked. HOOK: NONE and a
  pull of 2 or less are the model's notes, with Right · Not right.
* **Stored**: a model's reading as C.1's (kind ``"hook"``); a scan nothing.

Nothing here changes the text (rule 5) or counts toward readiness. No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import prompts_hook as ph

HOOK = "hook"
OPENING_WORDS = 300              # a written kind's opening, with nothing highlighted
SCAN_CANNOT = ("What catches {reader}, what these lines promise, how strongly they pull and "
               "where {reader} waits: a model reads this.")
NOT_SHOWN = "{what}: the scan is not shown ({figure})."


# ── The kind's words ───────────────────────────────────────────────────

def chapter_word(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "chapter")
    except Exception:
        return "chapter"


def reader(project: Any) -> str:
    """"a first reader" ("a first listener", "a first viewer")."""
    from src.ai import cold_read
    return cold_read.first_reader(project)


def spoken(project: Any) -> bool:
    """A Video series or a Podcast: the opening is timed (F.6)."""
    try:
        from src.data import script_marks
        return script_marks.applies(project)
    except Exception:
        return False


def opening_seconds() -> int:
    from src.ai import hook_retention as hr
    return hr.OPENING_SECONDS


def opening_limit(project: Any) -> int:
    """How many words the opening is: 300, or a spoken kind's 30 seconds at
    the project's pace (``pace / 2`` spoken words, F.6)."""
    if spoken(project):
        from src.ai import hook_retention as hr
        return max(1, hr.pace(project) * hr.OPENING_SECONDS // 60)
    return OPENING_WORDS


# ── What it reads ──────────────────────────────────────────────────────

@dataclass
class Opening(cp.Passage):
    """The open chapter's opening, read when nothing is highlighted (the
    card says so)."""
    seconds: int = 0             # a spoken kind: its first 30 seconds
    words: int = 0               # a written kind: its first 300 words
    whole: str = ""              # the kind's word, when the chapter is no longer

    def what(self) -> str:
        if self.whole:
            return f"the whole {self.whole}"
        if self.seconds:
            return f"the opening (the first {self.seconds} seconds)"
        return f"the opening (the first {self.words} words)"


def _masked(project: Any, text: str) -> str:
    """The text with cues, speaker labels and headings blanked, the same
    length (``script_marks.mask``): what is heard, at the same offsets. A
    Novel's text as it is."""
    try:
        from src.data import script_marks
        return script_marks.mask(project, text or "")
    except Exception:
        return text or ""


_SENTENCE_END = re.compile(r"[.!?…][\"”’)]*(?=\s|$)|\n")


def opening_of(project: Any, text: str, title: str = "") -> Optional[Opening]:
    """The first 300 words of ``text`` (a spoken kind: its first 30 seconds),
    finished at the end of the sentence; None when it has no words."""
    text = text or ""
    masked = _masked(project, text)
    limit = opening_limit(project)
    end = None
    for n, m in enumerate(re.finditer(r"\S+", masked), 1):
        if n >= limit:
            end = m.end()
            break
    if end is not None:
        cut = _SENTENCE_END.search(masked, end)
        end = cut.end() if cut else len(text)
    else:
        end = len(text)
    seg = text[:end]
    lead = len(seg) - len(seg.lstrip())
    seg = seg.strip()
    if not seg or not masked[lead:lead + len(seg)].split():
        return None
    whole = chapter_word(project) if lead + len(seg) >= len(text.rstrip()) else ""
    if spoken(project):
        return Opening(seg, lead, True, title, seconds=opening_seconds(), whole=whole)
    return Opening(seg, lead, True, title, words=OPENING_WORDS, whole=whole)


def asks_ending(passage: cp.Passage, text: str) -> bool:
    """The words run to the chapter's end, so its ending is read too."""
    text = text or passage.text
    return passage.end >= len(text.rstrip())


# ── The scan ───────────────────────────────────────────────────────────

def _sentences(masked: str):
    from src.ai import hook_retention as hr
    return hr.sentences(masked)


def _trim(text: str, a: int, b: int) -> Tuple[int, int]:
    """A sentence's span without the spaces and line breaks around it."""
    seg = text[a:b]
    return a + len(seg) - len(seg.lstrip()), a + len(seg.rstrip())


def scan(project: Any, passage: cp.Passage) -> Dict[str, Any]:
    """The plain tier's findings on the passage: {first: (start, end) of the
    first sentence, happens: {start, end, words, why, seconds} or None,
    back: [(start, end)] (the sentences that look back before it), spoken:
    bool}. Offsets are in the
    passage."""
    from src.ai import hook_retention as hr
    from src.ai.readiness_checks import opening as op
    masked = _masked(project, passage.text)
    sents = _sentences(masked)
    out: Dict[str, Any] = {"first": None, "happens": None, "back": [],
                           "spoken": spoken(project)}
    if not sents:
        return out
    out["first"] = (sents[0].start, sents[0].end)
    stop = len(masked)
    if out["spoken"]:
        for s in sents:                           # F.6's hook: a question, turn or reveal
            what = hr.beat_of(s.text)
            if what:
                out["happens"] = {"start": s.start, "end": s.end, "words": s.words_before,
                                  "why": what, "seconds": hr.secs(project, s.words_before)}
                stop = s.start
                break
    else:
        pos, span, why = op.first_happening(masked)
        if pos is not None:
            words = len(masked[:pos].split())
            a, b = _trim(masked, *span)
            out["happens"] = {"start": a, "end": b, "words": words, "why": why, "seconds": 0}
            stop = pos
    out["back"] = [_trim(masked, a, b) for a, b, _t in op.looking_back(masked[:stop])]
    return out


# ── From the book check (no call) ──────────────────────────────────────

def book_check(project: Any, passage: cp.Passage, chapter: Any,
               text: str) -> Optional[Dict[str, Any]]:
    """The Opening pages *Hook and inciting incident* reading (1.8) when a
    model made it from the manuscript as it is now and the passage starts in
    the opening pages: {model, short, message, items: [{quote, start, end,
    reason}] in this chapter}. None otherwise."""
    cid = getattr(chapter, "id", "") or ""
    if project is None or not cid or not text:
        return None
    a, b = passage.start, passage.end
    if not (0 <= a <= b <= len(text)) or text[a:b] != passage.text:
        return None
    try:
        from src.ai import readiness as rd
        from src.ai.readiness import Status
        scope, _ch = project.find_chapter_with_scope(cid)
        got = rd.stored_opening(project, scope, "hook", texts={cid: text})
        if got is None:
            return None
        result, spans = got
        if not str(result.get("tier", "")).startswith("model"):
            return None
        if result.get("status") in (Status.COULD_NOT_CHECK, Status.NEEDS_MODEL):
            return None
        span = next(((s, e) for s, e, c in spans if c == cid), None)
        if span is None or a >= span[1] - span[0]:
            return None                            # not in the opening pages
    except Exception as e:
        print(f"[hook] the book check not read: {e}")
        return None
    items = []
    for it in result.get("items") or []:
        if not isinstance(it, dict) or it.get("kind") != "turn":
            continue
        if (it.get("chapter_id") or cid) != cid:
            continue
        s, e = it.get("start", -1), it.get("end", -1)
        quote = str(it.get("text", ""))
        if not (isinstance(s, int) and isinstance(e, int) and 0 <= s < e <= len(text)):
            continue
        if cp.find_quote(text[s:e], quote) is None:
            continue
        items.append({"field": "book", "quote": quote, "start": s, "end": e,
                      "reason": str(it.get("reason", ""))})
    model = str(result.get("tier", ""))[len("model:"):].strip() or "the book check"
    return {"model": model, "short": ct.short_name(model),
            "message": str(result.get("message", "")), "items": items}


def from_book_check(project: Any, passage: cp.Passage, chapter: Any,
                    text: str) -> Optional[Dict[str, Any]]:
    """With a model chosen: the book check's current reading as the card,
    with no new call (not stored again). None when there is none to use."""
    book = book_check(project, passage, chapter, text)
    if book is None:
        return None
    items = _first_items(project, passage) + book["items"]
    return ct.result(HOOK, ct.MODEL, passage, chapter, model=book["model"], items=items,
                     from_book_check=True, book_message=book["message"],
                     spoken=spoken(project))


# ── Without a model (T1) ───────────────────────────────────────────────

def _first_items(project: Any, passage: cp.Passage) -> List[Dict[str, Any]]:
    masked = _masked(project, passage.text)
    sents = _sentences(masked)
    if not sents:
        return []
    s = sents[0]
    return [{"field": "first", "quote": passage.text[s.start:s.end],
             "start": passage.start + s.start, "end": passage.start + s.end}]


def plain_hook(project: Any, passage: cp.Passage, chapter: Any = None, notice: str = "",
               text: str = "") -> Dict[str, Any]:
    """The first sentence, the scans (each when it has earned its place,
    T6) and the book check's current reading; never empty."""
    text = text or passage.text
    found = scan(project, passage)
    items = _first_items(project, passage)
    first_on, back_on = ph.first_meets(), ph.back_meets()
    is_spoken = found["spoken"]
    if is_spoken:                                  # F.6's own figure for the 30 seconds
        first_on = spoken_meets()
    happens = found["happens"]
    if first_on and happens is not None:
        items.append({"field": "happens", "quote": passage.text[happens["start"]:happens["end"]],
                      "start": passage.start + happens["start"],
                      "end": passage.start + happens["end"], "words": happens["words"],
                      "why": happens["why"], "seconds": happens["seconds"]})
    if back_on:
        for a, b in found["back"]:
            items.append({"field": "back", "quote": passage.text[a:b],
                          "start": passage.start + a, "end": passage.start + b})
    more: Dict[str, Any] = {}
    book = book_check(project, passage, chapter, text) if chapter is not None else None
    if book is not None:
        items += book["items"]                     # last: Go to reaches them
        more["book"] = {k: book[k] for k in ("model", "short", "message")}
    scan_on = first_on or back_on
    return ct.result(HOOK, ct.SCAN if scan_on else ct.NOTES_BY, passage, chapter,
                     notice=notice, items=items, spoken=is_spoken,
                     first_on=first_on, back_on=back_on,
                     nothing_happens=first_on and happens is None,
                     ending_asked=asks_ending(passage, text), figure=figure(project),
                     **more)


def spoken_meets() -> bool:
    """F.6's no-hook flag clears two in five on its marked scripts (T6)."""
    from src.ai import hook_retention as hr
    right, made = hr.SCORES.get("no_hook", (0, 0, 0, 0))[:2]
    return made > 0 and right >= cp.SHOW_AT * made


def figure(project: Any) -> str:
    """The scan's figure, for a spoken kind F.6's no-hook flag's."""
    if spoken(project):
        from src.ai import hook_retention as hr
        right, made, _f, _m = hr.SCORES.get("no_hook", (0, 0, 0, 0))
        back = ph.HOOK_SCAN_SCORE
        return (f"the opening's hook (a question, turn or reveal): {right} of {made} flags right "
                f"on the marked scripts; sentences that look back: {back['back']} of "
                f"{back['marked']} found on the marked openings")
    return ph.scan_figure()


# ── With a model ───────────────────────────────────────────────────────

def read(llm: Any, passage: cp.Passage, ending: bool, compact: bool) -> Dict[str, Any]:
    """Prompt 17 on a passage (the app's and the scorer's): the parsed
    answer, offsets in the passage. Raises ``cp.Unreadable``."""
    system, user = ph.hook_prompt(passage.numbered(), ending, compact)
    return ph.parse_hook(ct._ask(llm, HOOK, system, user), passage, ending, compact)


def model_hook(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
               text: str = "") -> Dict[str, Any]:
    """Prompt 17 on the highlight or the opening. Raises ``cp.Unreadable``
    (and whatever the model raises)."""
    text = text or passage.text
    compact = ct.is_compact(llm)
    ending = asks_ending(passage, text)
    got = read(llm, passage, ending, compact)
    items = _first_items(project, passage)
    for field in ("hook", "waiting", "ending"):
        it = got.get(field)
        if it:
            items.append(dict(it, field=field, start=passage.start + it["start"],
                              end=passage.start + it["end"]))
    return ct.result(HOOK, ct.MODEL, passage, chapter, model=ct.model_name(llm), items=items,
                     pull=got["pull"], promises=got["promises"], hook_none=got["hook_none"],
                     waiting_none=got["waiting_none"], ending_asked=ending,
                     ending_none=got["ending_none"], compact=compact, dropped=got["dropped"],
                     spoken=spoken(project))


def low_pull(res: Dict[str, Any]) -> bool:
    pull = res.get("pull")
    return isinstance(pull, int) and pull <= ph.LOW_PULL

"""Hook and retention, measured without a model (piece F.6).

What a viewer or listener meets in one video or episode, read as it is
heard (``script_marks.for_speech``: cues, speaker labels and headings left
out, F.4) and timed at the project's speaking pace (``runtime``, F.3):

* **The opening:** the first 30 seconds (``pace / 2`` spoken words). Where
  the first question or turn falls (the hook), and whether they say what
  the viewer will get (the promise).
* **The promise kept:** whether the last 30 seconds come back to the
  opening's promise (its own words).
* **Pacing:** stretches longer than a minute with no question, turn or
  reveal, in minutes; each scene's start and length (the reverse outline's
  scenes, ``reverse_outline.split_scenes`` with the scene markers, 7.4) and,
  where the chapter has stored tension ratings (7.2), the low ones in a row.
* **Between parts:** whether the last lines point forward (a reason to
  watch the next one) and, after the first, whether the first 30 seconds
  give a new viewer a way in (a recap).
* **The ending:** a close (a sign-off or a line pointing on) and, as
  information only, whether there is a call to action.

Each finding that could be a problem is a **flag** (``FLAGS``). Each flag
was measured on hand-marked scripts (``benchmark/spoken/hooks.json``,
``scripts/score_hook_checks.py``): one that met four in five (decision 3)
is shown as a problem (``FLAGS_ON``); the others are shown as a measure
only, saying why. These are scans, and the report says so (rule 4).

Nothing here writes anything. No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

OPENING_SECONDS = 30
ENDING_SECONDS = 30
FLAT_SECONDS = 60                 # a stretch this long with nothing new is flat
LOW_TENSION = 2                   # 7.2's ratings: 1 calm, 2 low

# ── What the scan looks for ────────────────────────────────────────────

_A = r"['’]"                       # either apostrophe
QUESTION = re.compile(r"\?")
TURN = re.compile(
    r"\b(?:but|until|except|instead|yet|suddenly|"
    rf"turn(?:s|ed)\s+out|it\s+wasn{_A}t|wasn{_A}t\s+(?:there|true|an?\s|the\s)|"
    r"nobody|no\s+one|never|missing|vanished|disappeared|dead|died|killed|murder\w*|"
    r"secret\w*|myster\w*|lie[ds]?|lying|wrong|strange|impossible|unexplained)\b", re.I)
REVEAL = re.compile(
    r"\b(?:found|discovered|reveal\w*|realis\w*|realiz\w*|admitted|confessed|"
    rf"the\s+answer|that{_A}s\s+when|which\s+is\s+when|here{_A}s\s+the\s+thing|"
    r"it\s+was\s+(?:him|her|them|the)\b|for\s+the\s+first\s+time|the\s+truth)\b", re.I)
# A promise of a payoff ("by the end you'll know …") is a hook as well; a
# bare "today" or "this week" says when, which is a promise only.
PAYOFF = re.compile(
    rf"\b(?:by\s+the\s+end|you{_A}ll\s+(?:learn|find\s+out|see|know|hear|meet)|"
    rf"I{_A}ll\s+(?:show|tell|explain|walk|take)|I{_A}m\s+going\s+to\s+(?:show|tell|explain|take)|"
    rf"we{_A}ll\s+(?:find\s+out|look|see|hear|dig|meet|follow|go|ask|answer|learn)|"
    rf"we{_A}re\s+going\s+to|here{_A}s\s+(?:how|why|what)|"
    r"stay\s+(?:with\s+(?:me|us)|tuned)|coming\s+up)\b", re.I)
PROMISE = re.compile(
    r"\b(?:today|tonight|this\s+(?:week|episode|video|time)|in\s+this\s+(?:episode|video|part)|"
    r"(?:the\s+)?(?:story|question)\s+(?:of|is))\b|" + PAYOFF.pattern, re.I)
FORWARD = re.compile(
    rf"\?|\b(?:next\s+(?:time|week|episode|video|part|season)|coming\s+up|tomorrow|"
    r"to\s+be\s+continued|in\s+part\s+\w+|stay\s+tuned|find\s+out|"
    rf"we{_A}ll\s+(?:find|see|hear|meet|learn|go|follow|pick|be\s+back)|join\s+(?:us|me)|"
    rf"(?:and\s+)?(?:then|that{_A}s\s+when)\s+(?:the\s+)?(?:phone|door|call|line)|"
    r"not\s+(?:yet|over)|wasn.t\s+over|only\s+the\s+beginning|one\s+more\s+thing)\b", re.I)
WAY_IN = re.compile(
    rf"\b(?:last\s+(?:time|week|episode|video|part)|previously|so\s+far|"
    rf"if\s+you{_A}re\s+(?:just\s+)?(?:joining|new)|new\s+here|"
    r"in\s+(?:the|our)\s+(?:last|previous|first)\s+(?:episode|video|part)|catch\s+up|"
    rf"recap|where\s+we\s+left|we\s+left\s+(?:off|\w+\s+(?:on|at|in))|a\s+quick\s+reminder|"
    r"to\s+remind\s+you|in\s+case\s+you\s+missed)\b", re.I)
CLOSE = re.compile(
    rf"\b(?:that{_A}s\s+(?:it|all|the\s+story|where\s+we|our\s+show)|"
    r"thanks?\s+(?:you\s+)?for\s+(?:watching|listening|joining)|see\s+you|"
    r"until\s+next\s+time|goodbye|good\s+night|bye|this\s+has\s+been|"
    r"signing\s+off|take\s+care|the\s+end)\b", re.I)
CTA = re.compile(
    r"\b(?:subscribe|follow\s+(?:us|me|the\s+show|along)|hit\s+(?:like|the\s+bell)|"
    r"leave\s+(?:a|us\s+a)\s+(?:review|rating|comment)|rate\s+(?:and\s+review|us|the\s+show)|"
    r"share\s+(?:this|it|the\s+show)|comment\s+below|in\s+the\s+comments|"
    r"links?\s+(?:is\s+|are\s+)?in\s+the\s+(?:description|show\s+notes)|patreon|"
    r"support\s+(?:us|the\s+show)|sign\s+up|newsletter|tell\s+a\s+friend)\b", re.I)

_SENT = re.compile(r"[^.!?…\n]+(?:[.!?…]+[\"”’)]*)?")
_WORD = re.compile(r"[A-Za-z0-9’']+")
_STOP = set("""a an the and or but so to of in on at by for with from into onto over under
about after before when what which while who whom whose why how where there here this that
these those it its it's i i'm i'll i've me my we we're we'll our you you're you'll your he
she they them their his her him is are was were be been being have has had do does did
will would could should can may might must not no yes just only also very really then than
now today tonight week episode video part story question going show tell find out back
one two three first last next time get got make made thing things way well look see hear
said says say like know""".split())

# The flags: name → (part, what it says, with {audience} etc.)
FLAGS = {
    "no_hook": "opening",
    "no_promise": "opening",
    "not_kept": "kept",
    "flat": "pacing",
    "no_forward": "between",
    "no_way_in": "between",
    "no_close": "ending",
}
FLAG_LABELS = {
    "no_hook": "No hook in the first 30 seconds",
    "no_promise": "No promise in the first 30 seconds",
    "not_kept": "The ending does not come back to the promise",
    "flat": "A flat stretch (over a minute with no question, turn or reveal)",
    "no_forward": "Nothing at the end points to the next one",
    "no_way_in": "No way in for someone new",
    "no_close": "No clear close",
    # G.5: the pacing map's finding (not one of the scan's ``FLAGS``: the map
    # makes it, ``src/data/pacing_map.py``), scored the same way.
    "still": "A stretch over the limit with nothing new (the pacing map)",
}
# Measured with ``scripts/score_hook_checks.py`` on ``benchmark/spoken/hooks.json``
# (27 Nov 2026, 15 scripts): (flags right, flags made, marked problems found,
# marked problems).
SCORES = {
    "no_hook": (4, 5, 4, 4),
    "no_promise": (3, 3, 3, 4),
    "not_kept": (1, 6, 1, 2),
    "flat": (4, 5, 4, 5),
    "no_forward": (2, 3, 2, 2),
    "no_way_in": (2, 2, 2, 2),
    "no_close": (2, 4, 2, 2),
    # G.5: the pacing map, scored by ``score_hook_checks.score_pacing`` on
    # ``benchmark/spoken/pacing.json`` (28 Nov 2026, 10 scripts: videos 4 of 5,
    # podcast episodes 2 of 3).
    "still": (6, 8, 6, 6),
}


def meets(name: str) -> bool:
    right, made, _found, _marked = SCORES.get(name, (0, 0, 0, 0))
    return made > 0 and right / made >= 0.8


def flags_on() -> frozenset:
    """The flags shown as problems: those that met four in five."""
    return frozenset(n for n in FLAGS if meets(n))


def why(name: str) -> str:
    """How a flag scored, for the report ("4 of 5 right on the marked
    scripts: meets four in five")."""
    right, made, _f, _m = SCORES.get(name, (0, 0, 0, 0))
    if not made:
        return "not measured yet, so it is shown as a measure only"
    verdict = ("meets four in five, so it is shown as a problem" if meets(name) else
               "below four in five, so it is shown as a measure only")
    return f"{right} of {made} right on the marked scripts: {verdict}"


# ── Reading the script ─────────────────────────────────────────────────

@dataclass
class Sentence:
    start: int            # offset in the spoken text
    end: int
    text: str
    words_before: int     # spoken words before it
    words: int


@dataclass
class Hit:
    seconds: int
    quote: str
    what: str = ""


@dataclass
class Stretch:
    start: int            # seconds
    end: int
    quote: str            # its first sentence, to find it
    tension: bool = False  # from the stored tension ratings (7.2), not the scan
    first_word: int = 0   # spoken words before it, and before its end (the scan's)
    last_word: int = 0


@dataclass
class SceneTime:
    number: int
    start: int            # seconds
    end: int
    tension: Optional[int] = None


@dataclass
class Result:
    seconds: int = 0                   # the whole script
    opening_words: int = 0
    hook: Optional[Hit] = None
    promise: Optional[Hit] = None
    promise_words: List[str] = field(default_factory=list)
    returned: List[str] = field(default_factory=list)
    flat: List[Stretch] = field(default_factory=list)
    scenes: List[SceneTime] = field(default_factory=list)
    forward: Optional[Hit] = None
    has_next: bool = False
    way_in: Optional[Hit] = None
    has_previous: bool = False
    close: Optional[Hit] = None
    cta: Optional[Hit] = None
    ending: str = ""                   # the last line, to show
    flags: List[str] = field(default_factory=list)


def heard(project: Any, text: str) -> str:
    """What is heard: the spoken text of a script (F.4); any other kind's
    text as it is."""
    from src.data import script_marks
    return script_marks.for_speech(project, text or "") or ""


def pace(project: Any) -> int:
    try:
        from src.data import runtime
        return int(runtime.pace(project) or runtime.DEFAULT_PACE)
    except Exception:
        return 150


def secs(project: Any, words: int) -> int:
    return int(round(max(0, words) * 60.0 / (pace(project) or 150)))


def timed_breaks(project: Any, raw: str) -> List[tuple]:
    """Each timed break in a script: (spoken words before it, its length in
    seconds), counted as the pacing map counts them (G.5), so F.6's times
    and the map's agree on a script with timed breaks (G.19). [] for a
    kind that draws no cues, and for breaks with no length."""
    try:
        from src.data import script_marks as sm
        if not raw or not sm.applies(project):
            return []
        text = raw.replace("\r\n", "\n")
        out, words, last = [], 0, 0
        for m in sm.marks(project, text):
            if m.what == sm.HEADING:
                continue
            words += sm.spoken_words(project, text[last:m.start])
            last = m.start
            if m.kind in sm.BREAK_KINDS and m.length:
                out.append((words, int(m.length)))
        return out
    except Exception:
        return []


def clock(project: Any, breaks: Sequence[tuple], words: int, before: bool = False) -> int:
    """The time at a place ``words`` spoken words in: the words at the pace
    and the timed breaks before it (``before``: only those strictly before,
    for the end of a stretch)."""
    return secs(project, words) + sum(n for w, n in breaks
                                      if (w < words if before else w <= words))


def sentences(spoken: str) -> List[Sentence]:
    out: List[Sentence] = []
    words = 0
    for m in _SENT.finditer(spoken or ""):
        body = m.group(0)
        n = len(body.split())
        if not n:
            continue
        lead = len(body) - len(body.lstrip())
        out.append(Sentence(m.start() + lead, m.end(), body.strip(), words, n))
        words += n
    return out


def _quote(s: Sentence) -> str:
    q = " ".join(s.text.split())
    return q if len(q) <= 160 else q[:159].rstrip() + "…"


def _first(sents: Sequence[Sentence], pattern, project, what: str = "",
           breaks: Sequence[tuple] = ()) -> Optional[Hit]:
    for s in sents:
        if pattern.search(s.text):
            return Hit(clock(project, breaks, s.words_before), _quote(s), what)
    return None


def _beat(s: Sentence) -> str:
    """"question", "turn", "reveal" or "" for one sentence."""
    if QUESTION.search(s.text):
        return "question"
    if REVEAL.search(s.text):
        return "reveal"
    if TURN.search(s.text):
        return "turn"
    return ""


def beat_of(text: str) -> str:
    """What one sentence is as an opening's hook: "question", "reveal",
    "turn", "promise" (a payoff promised) or "": the rule the opening's 30
    seconds are read with, for any passage (C.15's Hook and opening)."""
    s = Sentence(0, len(text or ""), text or "", 0, len((text or "").split()))
    return _beat(s) or ("promise" if PAYOFF.search(s.text) else "")


def _content_words(text: str) -> List[str]:
    seen: List[str] = []
    for w in _WORD.findall(text or ""):
        low = w.lower().replace("’", "'").strip("'")
        if len(low) >= 4 and low not in _STOP and not low.isdigit() and low not in seen:
            seen.append(low)
    return seen


def _stem(w: str) -> str:
    for end in ("ing", "ed", "es", "s"):
        if w.endswith(end) and len(w) - len(end) >= 4:
            return w[: -len(end)]
    return w


def _window(sents: Sequence[Sentence], words: int, from_end: bool = False) -> List[Sentence]:
    """The sentences in the first (or last) ``words`` spoken words; at
    least one sentence when there is any."""
    if not sents:
        return []
    total = sents[-1].words_before + sents[-1].words
    if from_end:                     # never reaching back into the first half
        start = max(total - words, total // 2)
        keep = [s for s in sents if s.words_before >= start]
        return keep or [sents[-1]]
    keep = [s for s in sents if s.words_before < words]
    return keep or [sents[0]]


def scene_times(project: Any, raw: str, chapter_id: str = "",
                breaks: Optional[Sequence[tuple]] = None) -> List[SceneTime]:
    """Each scene's start and end in seconds (7.1's scenes, with the scene
    markers), and its stored tension rating where there is one (7.2)."""
    from src.ai.reverse_outline import split_scenes
    from src.data import scene_marks, script_marks
    raw = raw or ""
    marks = scene_marks.offsets(project, chapter_id, raw) if chapter_id else []
    spans = split_scenes(raw, marks)
    values: List[Optional[int]] = []
    if chapter_id:
        try:
            from src.ai import scene_tension
            entry = scene_tension.stored(project, chapter_id, raw)
            values = list((entry or {}).get("values") or [])
        except Exception:
            values = []
    spoken_words = (script_marks.spoken_words if script_marks.applies(project)
                    else (lambda _p, t: len((t or "").split())))
    breaks = timed_breaks(project, raw) if breaks is None else breaks
    out = []
    for n, (s, e) in enumerate(spans, 1):
        start = clock(project, breaks, spoken_words(project, raw[:s]))
        end = clock(project, breaks, spoken_words(project, raw[:e]), before=True)
        out.append(SceneTime(n, start, end, values[n - 1] if n - 1 < len(values) else None))
    return out


def analyze(project: Any, raw: str, *, chapter_id: str = "", has_previous: bool = False,
            has_next: bool = False) -> Result:
    """The scan of one video or episode (``raw``: the chapter's text)."""
    spoken = heard(project, raw)
    sents = sentences(spoken)
    res = Result(has_previous=has_previous, has_next=has_next)
    if not sents:
        return res
    total = sents[-1].words_before + sents[-1].words
    breaks = timed_breaks(project, raw)          # G.19: the map's times (G.5)
    res.seconds = secs(project, total) + sum(n for _w, n in breaks)
    opening_words = max(1, pace(project) * OPENING_SECONDS // 60)
    res.opening_words = opening_words
    opening = _window(sents, opening_words)
    ending = _window(sents, max(1, pace(project) * ENDING_SECONDS // 60), from_end=True)
    res.ending = _quote(sents[-1])

    # The opening: the first question, turn or reveal; the promise.
    for s in opening:
        beat = _beat(s) or ("promise" if PAYOFF.search(s.text) else "")
        if beat:
            res.hook = Hit(clock(project, breaks, s.words_before), _quote(s), beat)
            break
    res.promise = _first(opening, PROMISE, project, "promise", breaks)
    if res.hook is None:
        res.flags.append("no_hook")
    if res.promise is None:
        res.flags.append("no_promise")

    # The promise kept: the ending comes back to the promise's own words
    # (the promise, else the opening's question).
    source = res.promise or (res.hook if res.hook and res.hook.what == "question" else None)
    if source is not None and len(sents) > len(opening):
        res.promise_words = _content_words(source.quote)[:8]
        tail = {_stem(w) for s in ending for w in _content_words(s.text)}
        res.returned = [w for w in res.promise_words if _stem(w) in tail]
        if res.promise_words and not res.returned:
            res.flags.append("not_kept")

    # Pacing: the gaps between questions, turns and reveals.
    beats = [i for i, s in enumerate(sents) if _beat(s)]
    starts = [0] + [i + 1 for i in beats]               # each stretch's first sentence
    stops = beats + [len(sents)]                        # the beat that ends it (or the end)
    for a, b in zip(starts, stops):
        if a >= len(sents) or a >= b:
            continue
        w0 = sents[a].words_before
        w1 = sents[b].words_before if b < len(sents) else total
        if secs(project, w1 - w0) > FLAT_SECONDS:       # the spoken stretch decides
            res.flat.append(Stretch(clock(project, breaks, w0),
                                    clock(project, breaks, w1, before=True), _quote(sents[a]),
                                    first_word=w0, last_word=w1))
    try:
        res.scenes = scene_times(project, raw, chapter_id, breaks)
    except Exception as e:                       # pragma: no cover — defensive
        print(f"[hook] scenes: {e}")
        res.scenes = []
    run: List[SceneTime] = []
    for sc in res.scenes + [SceneTime(0, 0, 0, None)]:
        if sc.tension is not None and sc.tension <= LOW_TENSION and sc.number:
            run.append(sc)
            continue
        if run and run[-1].end - run[0].start > FLAT_SECONDS:
            res.flat.append(Stretch(run[0].start, run[-1].end,
                                    f"scenes {run[0].number}–{run[-1].number}" if len(run) > 1
                                    else f"scene {run[0].number}", tension=True))
        run = []
    if any(not st.tension for st in res.flat):
        res.flags.append("flat")

    # Between parts.
    res.forward = _first(ending, FORWARD, project, "forward", breaks)
    if res.forward is None:
        last = ending[-1]
        if QUESTION.search(last.text):
            res.forward = Hit(clock(project, breaks, last.words_before), _quote(last),
                              "question")
    if has_next and res.forward is None:
        res.flags.append("no_forward")
    if has_previous:
        res.way_in = _first(opening, WAY_IN, project, "recap", breaks)
        if res.way_in is None:
            res.flags.append("no_way_in")

    # The ending.
    res.close = _first(ending, CLOSE, project, "close", breaks)
    res.cta = (_first(ending, CTA, project, "cta", breaks)
               or _first(sents[-6:], CTA, project, "cta", breaks))
    if res.close is None and res.forward is None:
        res.flags.append("no_close")
    return res


def fmt(seconds: int) -> str:
    """"0:42", "12:05"."""
    from src.data.script_marks import fmt_time
    return fmt_time(seconds)


def fmt_span(seconds: int) -> str:
    """"1 min 20 s", "45 s"."""
    m, s = divmod(max(0, int(seconds)), 60)
    if not m:
        return f"{s} s"
    return f"{m} min" + (f" {s} s" if s else "")

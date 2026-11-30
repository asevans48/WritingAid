"""The pacing map (piece G.5).

A video holds attention when what is shown changes; a podcast when the
voice or the sound does. For one video or episode this module reads the
script through F.4's one parser (``script_marks``) and lays out, along its
minutes:

* **the marks:** each visual cue in a Video series (``[VISUAL: …]``,
  ``[B-ROLL: …]``, G.3's ``[TEXT: …]`` and ``[GFX: …]``); each change of
  speaker and each music or sound cue in a Podcast; and in both, each
  break (G.6: a timed break takes its length, and nothing is said in it);
* **the still stretches:** from the start, between marks and to the end,
  each one longer than the limit with nothing new ("2 min 40 s with
  nothing new on screen, from 4:10"). A script with no mark at all gets
  one finding saying so, not one per stretch.

Times are the script's own (``script_marks.seconds_at``'s: the spoken
words before a place at the project's pace, moved on by the timed breaks
before it), so a mark sits where the cue list and the two columns put it.

**The limit** is the kind's to start (``LIMITS``: a video 45 seconds, a
podcast 3 minutes) and the writer's to change in Prose Profile ▸ Length.
It is stored only when changed, per kind (a hybrid project may hold both),
at the top of ``<project>.kind.json``::

    {"pacing_limit": {"video_series": 60}}

Set back to the kind's own figure, the kind's entry goes (and the key with
the last one). An older app ignores the key.

**Scored like F.6's flags** (decision 3): ``scripts/score_hook_checks.py``
scores the findings on ``benchmark/spoken/pacing.json``; the figure is
``hook_retention.SCORES["still"]``, and the writer's own answers decide
once there are 20 (M.2, ``hook:still``). Below four in five a finding is a
measure, never an issue.

Only Video series and Podcast scripts (``script_marks.applies``): a Novel,
an Editorial series and Journalism get nothing, and nothing is read or
stored for them. No Qt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from src.data import script_marks as sm

VIDEO, PODCAST = "video_series", "podcast"
KEY = "pacing_limit"
FLAG = "still"
LIMITS = {VIDEO: 45, PODCAST: 180}             # seconds: the kind's to start
LIMIT_RANGE = (15, 1200)
LIMIT_STEP = 15
SHOWN = ("VISUAL", "B-ROLL", "TEXT", "GFX")    # a video: something new on screen
HEARD = ("MUSIC", "SOUND")                     # a podcast: as well as a change of voice
SHOT, VOICE, SOUND, BREAK = "shot", "voice", "sound", "break"


@dataclass
class Point:
    """One mark on the strip."""
    seconds: int
    what: str             # SHOT, VOICE, SOUND or BREAK
    label: str            # "B-roll: the pier at night", "WALT speaks"
    start: int            # offset in the script
    end: int
    length: int = 0       # a timed break's length (nothing is said in it)


@dataclass
class Still:
    """A stretch longer than the limit with nothing new."""
    start: int            # seconds
    end: int
    offset: int           # where it starts in the script
    quote: str = ""       # its first words, to find it
    first_word: int = 0   # spoken words before it, and before its end
    last_word: int = 0
    whole: bool = False   # the whole part: nothing is marked in it at all

    @property
    def seconds(self) -> int:
        return max(0, self.end - self.start)


@dataclass
class Map:
    kind: str = ""
    seconds: int = 0                  # the whole part, breaks included
    limit: int = 0
    points: List[Point] = field(default_factory=list)
    still: List[Still] = field(default_factory=list)
    quiet: List[Tuple[int, int]] = field(default_factory=list)  # F.6's flat stretches

    @property
    def no_marks(self) -> bool:
        return not any(p.what != BREAK for p in self.points)


# ── Which projects, and the limit ──────────────────────────────────────

def kind(project: Any) -> str:
    """"video_series" or "podcast"; "" for every other kind."""
    if project is None or not sm.applies(project):
        return ""
    from src.models import project_kind as pk
    k = pk.kind_of(project)
    return k if k in LIMITS else ""


def applies(project: Any) -> bool:
    return bool(kind(project))


def _stored(project: Any) -> Dict[str, Any]:
    try:
        from src.data import runtime
        v = runtime.load(project).get(KEY)
    except Exception:
        return {}
    return v if isinstance(v, dict) else {}


def _clean(v: Any) -> Optional[int]:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    v = int(v)
    return v if LIMIT_RANGE[0] <= v <= LIMIT_RANGE[1] else None


def limit(project: Any, of_kind: str = "") -> int:
    """The limit in seconds for the kind (the open manuscript's by
    default): the writer's when set, else the kind's own; 0 for a kind
    with no map."""
    k = of_kind or kind(project)
    if k not in LIMITS:
        return 0
    return _clean(_stored(project).get(k)) or LIMITS[k]


def is_own(project: Any, of_kind: str = "") -> bool:
    """The writer has changed the limit for this kind."""
    k = of_kind or kind(project)
    return k in LIMITS and _clean(_stored(project).get(k)) is not None


def set_limit(project: Any, seconds: Optional[int], of_kind: str = "") -> bool:
    """Store the limit for the kind; the kind's own figure (or None)
    removes it. Writes only when something changes (``runtime._update``:
    a safe write, never over a newer app's file)."""
    k = of_kind or kind(project)
    if k not in LIMITS:
        return False
    value = None if seconds is None else max(LIMIT_RANGE[0], min(LIMIT_RANGE[1], int(seconds)))
    from src.data import runtime

    def change(data):
        entry = data.get(KEY)
        entry = dict(entry) if isinstance(entry, dict) else {}
        if value is None or value == LIMITS[k]:
            entry.pop(k, None)
        else:
            entry[k] = value
        if entry:
            data[KEY] = entry
        else:
            data.pop(KEY, None)
    return runtime._update(project, change)


def what_counts(project: Any, of_kind: str = "") -> str:
    """"nothing new on screen" (a video) or "the same voice and no music
    or sound" (a podcast): what a still stretch has."""
    k = of_kind or kind(project)
    return ("nothing new on screen" if k == VIDEO else
            "the same voice and no music or sound" if k == PODCAST else "")


def marks_word(project: Any, of_kind: str = "") -> str:
    k = of_kind or kind(project)
    return ("visual cues (Visual, B-roll, On-screen text, Graphic) and breaks" if k == VIDEO
            else "changes of speaker, music and sound cues, and breaks" if k == PODCAST
            else "")


# ── The map ────────────────────────────────────────────────────────────

def _voice(name: str) -> str:
    return " ".join((name or "").upper().split())


def _quote(project: Any, text: str, at: int) -> str:
    """The first spoken words at ``at``: the rest of that line said (or the
    next line with words), to find the place by."""
    rest = text[at:]
    for line in rest.split("\n"):
        said = " ".join(sm.spoken_text(project, line).split())
        if said:
            words = said.split()
            q = " ".join(words[:14])
            return q + ("…" if len(words) > 14 else "")
    return ""


def build(project: Any, text: str, flat: Optional[List[Any]] = None) -> Map:
    """The map of one video or episode. ``flat``: F.6's flat stretches
    (``hook_retention.Stretch``, timed by the spoken words alone), shaded
    on the strip at the script's own times. An empty ``Map`` for every
    kind but Video series and Podcast."""
    k = kind(project)
    out = Map(kind=k)
    if not k or not text:
        return out
    from src.data import runtime
    text = text.replace("\r\n", "\n")
    out.limit = limit(project, k)
    words = 0
    last = 0
    paused = 0
    voice = ""
    breaks: List[Tuple[int, int]] = []          # (spoken words before it, its length)
    for m in sm.marks(project, text):
        if m.what == sm.HEADING:
            continue
        words += sm.spoken_words(project, text[last:m.start])
        last = m.start
        at = runtime.seconds(project, words) + paused
        if m.what == sm.SPEAKER:
            if k != PODCAST:
                continue
            name = _voice(m.name)
            if name and name != voice:
                out.points.append(Point(at, VOICE, f"{name} speaks", m.start, m.end))
            voice = name or voice
            continue
        if m.kind in sm.BREAK_KINDS:
            body = sm.break_words(m.body) if m.length else m.body
            label = sm.CUE_WORDS.get(m.kind, m.kind.title()) + (f": {body}" if body else "")
            if m.length:
                label += f" ({sm.fmt_length(m.length)})"
            out.points.append(Point(at, BREAK, label, m.start, m.end, m.length))
            breaks.append((words, m.length))
            paused += m.length
            continue
        if (k == VIDEO and m.kind in SHOWN) or (k == PODCAST and m.kind in HEARD):
            label = sm.CUE_WORDS.get(m.kind, m.kind.title()) + (f": {m.body}" if m.body else "")
            out.points.append(Point(at, SHOT if k == VIDEO else SOUND, label, m.start, m.end))
    total_words = words + sm.spoken_words(project, text[last:])
    out.seconds = runtime.seconds(project, total_words) + paused

    # The stretches: from the start, between the marks, to the end.
    def still(start_s: int, end_s: int, start_off: int, end_off: int, whole=False) -> None:
        if end_s - start_s <= out.limit:
            return
        w0 = sm.spoken_words(project, text[:start_off])
        w1 = sm.spoken_words(project, text[:end_off])
        if w1 <= w0:
            return
        out.still.append(Still(start_s, end_s, start_off, _quote(project, text, start_off),
                               w0, w1, whole))

    if out.no_marks:
        # Nothing new marked anywhere: one finding for the whole part, not
        # one for each stretch between the breaks.
        still(0, out.seconds, 0, len(text), whole=True)
    else:
        cur_s, cur_off = 0, 0
        for p in out.points:
            still(cur_s, p.seconds, cur_off, p.start)
            cur_s = p.seconds + p.length
            cur_off = p.end if p.what != VOICE else p.start
        still(cur_s, out.seconds, cur_off, len(text))

    # F.6's flat stretches, at the script's own times (its are the spoken
    # words alone; a timed break before a place moves it on).
    for st in flat or []:
        if getattr(st, "tension", False):
            continue
        a = runtime.seconds(project, st.first_word) + sum(n for w, n in breaks if w <= st.first_word)
        b = runtime.seconds(project, st.last_word) + sum(n for w, n in breaks if w < st.last_word)
        if b > a:
            out.quiet.append((a, b))
    return out


# ── In words ───────────────────────────────────────────────────────────

def finding(project: Any, m: Map, st: Still) -> str:
    """"2 min 40 s with nothing new on screen, from 4:10: “…”"."""
    from src.models import project_kind as pk
    q = f": “{st.quote}”" if st.quote else ""
    if st.whole:
        chapter = pk.word(project, "chapter")
        if m.kind == VIDEO:
            return (f"No visual cues in this {chapter}: {sm.fmt_length(st.seconds)} with nothing "
                    "new marked on screen. Add a [VISUAL: …] or [B-ROLL: …] where the picture "
                    "changes.")
        return (f"No change of speaker, music or sound in this {chapter}: "
                f"{sm.fmt_length(st.seconds)} of one voice. Label who speaks, or add a "
                "[MUSIC: …] or [SOUND: …] where the sound changes.")
    return (f"{sm.fmt_length(st.seconds)} with {what_counts(project, m.kind)}, from "
            f"{sm.fmt_time(st.start)}{q}")


def is_finding(text: str) -> bool:
    """A line of the report is one of the map's findings (for M.2's Right ·
    Not right, ``hook:still``); read from the words ``finding`` writes."""
    t = (text or "").strip()
    if t.startswith("Measure: "):
        t = t[9:]
    return (" with nothing new on screen, from " in t
            or " with the same voice and no music or sound, from " in t
            or (t.startswith("No visual cues in this ") and "nothing new marked" in t)
            or t.startswith("No change of speaker, music or sound in this "))


def point_line(p: Point) -> str:
    """"0:42 B-roll: the pier at night" (a timed break: its span)."""
    if p.length:
        return f"{sm.fmt_time(p.seconds)}–{sm.fmt_time(p.seconds + p.length)} {p.label}"
    return f"{sm.fmt_time(p.seconds)} {p.label}"


def token(m: Map) -> str:
    """The strip's figures, as an HTML comment the Critique draws in place
    (``pacing_map_ui.draw``); nothing shows where it is not drawn. Times
    in seconds: ``points`` a time, its kind's letter and a length after
    ``+``; ``still`` and ``quiet`` spans."""
    pts = ",".join(f"{p.seconds}{p.what[0]}" + (f"+{p.length}" if p.length else "")
                   for p in m.points)
    still = ",".join(f"{s.start}-{s.end}" for s in m.still)
    quiet = ",".join(f"{a}-{b}" for a, b in m.quiet)
    return (f"<!-- pacing-map total={m.seconds} limit={m.limit} kind={m.kind} "
            f"points={pts} still={still} quiet={quiet} -->")


__all__ = ["Point", "Still", "Map", "LIMITS", "KEY", "FLAG", "kind", "applies", "limit",
           "is_own", "set_limit", "what_counts", "marks_word", "build", "finding",
           "is_finding", "point_line", "token"]

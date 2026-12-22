"""Teleprompter text and captions (piece G.4), read from a script.

A Video series or Podcast script read the way F.4's one parser reads it
(``script_marks``): only what is said, in order, each word with its time
at the project's speaking pace (F.3), and every later time moved on by the
length of a timed break before it (G.6; the same figures as the cue list,
Two columns and the timestamps, ``script_marks.seconds_at``).

* **Teleprompter text** (``prompter_lines``): one short line at a time,
  broken at sentence and clause ends and at ``PROMPTER_WIDTH``
  characters, a blank line after each paragraph, the speaker's name in
  capitals on a line of its own when the script has more than one, each
  real person's name as written under "Say it as" (F.9), and cues left
  out (``pauses`` keeps a break, music or a sound as "[pause]").
* **Captions** (``captions``): the spoken text in captions of at most two
  lines of ``CAPTION_WIDTH`` characters, each timed from the pace:
  estimated times, for a draft or a rehearsal. A caption never runs over
  a paragraph, a change of speaker or a break.

The script is never changed and nothing is stored. No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, List, Optional, Sequence, Tuple

from src.data import script_marks as sm

PROMPTER_WIDTH = 32       # characters a teleprompter line holds
CAPTION_WIDTH = 42        # characters a caption line holds (two lines a caption)
CAPTION_MIN = 1.0         # seconds a caption stays up at least (never over the next)
PAUSE = "[pause]"
# The cues the speaker waits through: a break, music, a sound.
PAUSE_KINDS = sm.BREAK_KINDS + ("MUSIC", "SOUND")

_CLAUSE_END = re.compile(r"[,;:.!?…—–]['\"’”)\]]*$")
_SENTENCE_END = re.compile(r"[.!?…]['\"’”)\]]*$")


@dataclass
class Word:
    text: str
    start: float          # seconds from the start of the part
    end: float


@dataclass
class Para:
    """One paragraph of the script as said: its speaker (the label in
    capitals, "" for none) and its words and pauses in order (a pause is
    ``None`` among the words)."""
    speaker: str = ""
    items: List[Optional[Word]] = field(default_factory=list)
    line: int = 0         # the script's line it is, from 0 (E.8)

    @property
    def words(self) -> List[Word]:
        return [w for w in self.items if w is not None]


def applies(project: Any) -> bool:
    """Teleprompter and captions are offered: a Video series or a Podcast."""
    return sm.applies(project)


def _spm(project: Any) -> float:
    from src.data import runtime
    return 60.0 / float(runtime.pace(project) or runtime.DEFAULT_PACE)


def paragraphs(project: Any, text: str, *, say: bool = False) -> Tuple[List[Para], float]:
    """The script's paragraphs as said, and the part's length in seconds
    (spoken words at the pace and the breaks' lengths). With ``say``, each
    real person's name is as written under "Say it as" (the teleprompter;
    captions show the name as spelled)."""
    pairs = sm.say_as(project) if say else []

    def spoken(part: str) -> List[str]:
        out = sm.spoken_text(project, part)
        return (sm.said_as(project, out, pairs) if pairs else out).split()

    spm = _spm(project)
    sre = sm.speaker_re(project)
    paras: List[Para] = []
    words = 0
    paused = 0.0
    for number, ln in enumerate((text or "").replace("\r\n", "\n").split("\n")):
        # A heading or a scene break says nothing (``spoken_text`` leaves
        # them out); a break on its line still takes its time.
        bare = sm.CUE_RE.sub(" ", ln)
        cues = list(sm.CUE_RE.finditer(ln))
        said = spoken(ln)
        if not said and not cues:
            continue
        m = sre.match(bare)
        para = Para(" ".join(m.group(2).upper().split()) if m else "", line=number)
        events = []                               # (words before it, is a pause, length)
        for c in cues:
            kind = sm.cue_kind(c)
            n = sm.break_length(kind, c.group("body") or "", c.group("len") or "")
            events.append((len(spoken(ln[:c.start()])) if said else 0, kind in PAUSE_KINDS, n))
        ev = 0
        for i, w in enumerate(said + [None]):
            while ev < len(events) and (events[ev][0] <= i or w is None):
                _, pause, length = events[ev]
                if pause:
                    para.items.append(None)
                paused += length
                ev += 1
            if w is None:
                break
            start = (words + i) * spm + paused
            para.items.append(Word(w, start, start + spm))
        words += len(said)
        if para.items:
            paras.append(para)
    return paras, words * spm + paused


def speakers(paras: Sequence[Para]) -> List[str]:
    out: List[str] = []
    for p in paras:
        if p.speaker and p.speaker not in out:
            out.append(p.speaker)
    return out


# ── The teleprompter ───────────────────────────────────────────────────

def wrap(words: Sequence[str], width: int) -> List[str]:
    """``words`` in lines of at most ``width`` characters (a longer word on
    a line of its own)."""
    lines: List[str] = []
    cur = ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}" if cur else w
    if cur:
        lines.append(cur)
    return lines


def _clauses(words: Sequence[str]) -> List[List[str]]:
    out: List[List[str]] = [[]]
    for w in words:
        out[-1].append(w)
        if _CLAUSE_END.search(w):
            out.append([])
    return [c for c in out if c]


NAME, LINE, GAP, PAUSE_ROW = "name", "line", "gap", "pause"


def prompter_rows(project: Any, text: str, *, pauses: bool = False,
                  names: Optional[bool] = None) -> List[Tuple[str, str]]:
    """The teleprompter for one script as (what, text) rows: ``NAME`` (a
    speaker in capitals, on its own line when it changes, if the script has
    more than one speaker; ``names`` forces it either way), ``LINE``,
    ``GAP`` (the blank line after a paragraph) and ``PAUSE_ROW``."""
    paras, _ = paragraphs(project, text, say=True)
    if names is None:
        names = len(speakers(paras)) > 1
    out: List[Tuple[str, str]] = []
    shown = ""
    for p in paras:
        if not p.words and not pauses:            # a line that held only cues
            continue
        if names and p.speaker and p.speaker != shown and p.words:
            out.append((NAME, p.speaker))
            shown = p.speaker
        run: List[str] = []

        def flush():
            for clause in _clauses(run):
                out.extend((LINE, x) for x in wrap(clause, PROMPTER_WIDTH))
            run.clear()
        for item in p.items:
            if item is None:
                flush()
                if pauses:
                    out.append((PAUSE_ROW, PAUSE))
                continue
            run.append(item.text)
        flush()
        out.append((GAP, ""))
    while out and out[-1][0] == GAP:
        out.pop()
    return out


def prompter_lines(project: Any, text: str, *, pauses: bool = False,
                   names: Optional[bool] = None) -> List[str]:
    """The teleprompter's lines for one script ("" a blank line)."""
    return [t for _w, t in prompter_rows(project, text, pauses=pauses, names=names)]


# ── Captions ───────────────────────────────────────────────────────────

@dataclass
class Caption:
    start: float
    end: float
    lines: List[str]

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


def two_lines(words: Sequence[str], width: int = CAPTION_WIDTH) -> Optional[List[str]]:
    """``words`` as one line, or two of about the same length, each at most
    ``width``; None when they do not fit in two (one word longer than a
    line is a line of its own)."""
    one = " ".join(words)
    if len(one) <= width or len(words) == 1:
        return [one]
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        if len(a) > width or len(b) > width:
            continue
        # Shorter longest line first; then a break after a clause's end.
        score = (max(len(a), len(b)), 0 if _CLAUSE_END.search(words[i - 1]) else 1)
        if best is None or score < best[0]:
            best = (score, [a, b])
    return best[1] if best else None


def captions(project: Any, texts: Sequence[str]) -> List[Caption]:
    """Captions for one script, or several played one after another (a
    whole season), timed from the pace: rising, never overlapping."""
    out: List[Caption] = []
    offset = 0.0
    paras_all = []
    for text in texts:
        paras, length = paragraphs(project, text)
        paras_all.append((paras, offset))
        offset += length
    names = len(speakers([p for ps, _ in paras_all for p in ps])) > 1
    for paras, base in paras_all:
        shown = ""
        for p in paras:
            prefix = ""
            if names and p.speaker and p.speaker != shown:
                prefix, shown = p.speaker + ":", p.speaker
            run: List[Word] = []

            def flush(upto: Optional[int] = None):
                nonlocal prefix
                upto = len(run) if upto is None else upto
                if upto:
                    said = ([prefix] if prefix else []) + [w.text for w in run[:upto]]
                    lines = two_lines(said) or [" ".join(said)]
                    out.append(Caption(base + run[0].start, base + run[upto - 1].end, lines))
                    prefix = ""
                del run[:upto]
            for item in p.items:
                if item is None:                          # a pause or a break
                    flush()
                    continue
                said = ([prefix] if prefix else []) + [w.text for w in run + [item]]
                if run and two_lines(said) is None:
                    # Full: end at the last clause in its second half, if any.
                    cut = next((j + 1 for j in range(len(run) - 1, len(run) // 2 - 1, -1)
                                if _CLAUSE_END.search(run[j].text)), None)
                    flush(cut)
                    if run and two_lines([w.text for w in run + [item]]) is None:
                        flush()
                run.append(item)
                if _SENTENCE_END.search(item.text):
                    flush()
            flush()
    for a, b in zip(out, out[1:]):                       # up long enough, never over the next
        a.end = min(max(a.end, a.start + CAPTION_MIN), b.start)
    if out:
        out[-1].end = max(out[-1].end, out[-1].start + CAPTION_MIN)
    return out


def _stamp(seconds: float, sep: str) -> str:
    ms = int(round(max(0.0, seconds) * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def _safe(line: str) -> str:
    return line.replace("-->", "->")


def to_srt(caps: Sequence[Caption]) -> str:
    blocks = []
    for i, c in enumerate(caps, 1):
        blocks.append(f"{i}\n{_stamp(c.start, ',')} --> {_stamp(c.end, ',')}\n"
                      + "\n".join(_safe(x) for x in c.lines))
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def to_vtt(caps: Sequence[Caption], note: str = "") -> str:
    out = ["WEBVTT", ""]
    if note:
        out += ["NOTE " + _safe(note).replace("\n", " "), ""]
    for c in caps:
        body = [_safe(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                for x in c.lines]
        out += [f"{_stamp(c.start, '.')} --> {_stamp(c.end, '.')}"] + body + [""]
    return "\n".join(out)


def estimate_note(project: Any) -> str:
    """What the dialog and the file say about the times."""
    from src.data import runtime
    from src.models import project_kind as pk
    finished = "recording" if pk.kind_of(project) == "podcast" else "video"
    return (f"Estimated times, worked out from the script at {runtime.pace(project)} words "
            f"a minute: for a draft or a rehearsal, not the finished {finished}.")


__all__ = ("PROMPTER_WIDTH", "CAPTION_WIDTH", "PAUSE", "PAUSE_KINDS", "Word", "Para",
           "applies", "paragraphs", "speakers", "wrap", "prompter_rows", "prompter_lines",
           "NAME", "LINE", "GAP", "PAUSE_ROW", "Caption",
           "two_lines", "captions", "to_srt", "to_vtt", "estimate_note")

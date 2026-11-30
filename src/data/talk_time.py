"""Talk time: who speaks, and for how long (piece G.6).

For a **Podcast** (and a **Video series** whose scripts have more than one
speaker) each speaker's minutes and share of what is said, in one part
(an episode, a video) and across its manuscript (the season, the series).

**How it is counted.** A speaker's words are those of each line that
starts with their label and of the unlabelled lines after it (the same
speaker going on), exactly as G.13's ``format_voice.speaker_lines`` reads
a speaker's voice, so the two agree. Words before the first label are
**Not labelled**. Every word is counted by F.4's one parser
(``script_marks.spoken_words``: cues, labels and headings left out), so the
speakers' words add up to the part's spoken words, and their minutes (at
the project's pace, F.3) to its spoken minutes. Breaks (``[AD BREAK 60s]``)
are time no one speaks: they are shown beside the minutes, never in a
speaker's share.

**The share note.** The writer may set a share ("Note when one voice has
over 70%"); a voice over it is a quiet note, never a flag. Off to start.
Stored only when set, as ``"talk_share": 70`` at the top of
``<project>.kind.json`` (through ``runtime._update``: a safe write, never
over a newer app's file); Off removes the key.

For any other kind (a Novel above all) nothing is offered, read or
written. No Qt.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence

from src.data import runtime
from src.data import script_marks as sm

NOT_LABELLED = "Not labelled"
SHARE_KEY = "talk_share"
SHARES = (50, 60, 70, 80, 90)          # the choices for the note (percent)


@dataclass(frozen=True)
class Talk:
    """One speaker's part of what is said."""
    label: str                          # "HOST", "WALT"; "" for the lines before any label
    words: int
    seconds: int                        # at the project's pace (F.3)
    share: float                        # 0..1 of the spoken words
    full: str = ""                      # G.19: the name the package uses ("Walt Ober", "Host")

    @property
    def name(self) -> str:
        return self.full or self.label or NOT_LABELLED

    @property
    def time(self) -> str:
        return sm.fmt_time(self.seconds)

    @property
    def percent(self) -> int:
        return int(round(self.share * 100))


# ── Which projects ─────────────────────────────────────────────────────

def labels(project: Any, texts: Iterable[str]) -> List[str]:
    """The speakers' labels (in capitals), in order of their first line."""
    seen: Dict[str, None] = {}
    rx = sm.speaker_re(project)
    for t in texts:
        for m in rx.finditer(t or ""):
            seen.setdefault(m.group(2).upper(), None)
    return list(seen)


def offered(project: Any, texts: Iterable[str] = ()) -> bool:
    """Talk time is offered: a Podcast, or a Video series whose ``texts``
    (the open part and its manuscript) have two or more speakers."""
    if not sm.applies(project):
        return False
    from src.models import project_kind as pk
    if pk.kind_of(project) == "podcast":
        return True
    return len(labels(project, texts)) >= 2


# ── Counting ───────────────────────────────────────────────────────────

def words_by_speaker(project: Any, text: str) -> Dict[str, int]:
    """{label: spoken words} for one script, in order of first line, with
    "" (Not labelled) for the words before any label (left out when none).
    The values add up to ``script_marks.spoken_words(project, text)``."""
    if not text or not sm.applies(project):
        return {}
    from src.ai import format_voice as fv
    text = text.replace("\r\n", "\n")
    out: Dict[str, int] = {}
    for label in labels(project, [text]):
        out[label] = sm.spoken_words(project, fv.speaker_lines(project, text, label))
    rest = sm.spoken_words(project, text) - sum(out.values())
    if rest > 0:
        out = {"": rest, **out}
    return out


def talk(project: Any, texts: Iterable[str]) -> List[Talk]:
    """Each speaker's talk time over ``texts`` (one part, or each part of a
    season), most first; Not labelled last. [] for a Novel or no words."""
    words: Dict[str, int] = {}
    for t in texts:
        for label, n in words_by_speaker(project, t).items():
            words[label] = words.get(label, 0) + n
    total = sum(words.values())
    if total <= 0:
        return []
    order = sorted((k for k in words if k), key=lambda k: -words[k])
    if words.get(""):
        order.append("")
    return [Talk(k, words[k], runtime.seconds(project, words[k]), words[k] / total,
                 full_name(project, k))
            for k in order if words[k] > 0]


def full_name(project: Any, label: str) -> str:
    """The name the package's Speakers document uses for a label (G.19):
    the character's whole name when the label is theirs ("WALT" → "Walt
    Ober"), else the label in ordinary capitals ("HOST" → "Host"); "" for
    no label."""
    key = (label or "").strip().lower()
    if not key:
        return ""
    for c in getattr(project, "characters", None) or []:
        name = " ".join(str(getattr(c, "name", "") or "").split())
        if name and (name.lower() == key or name.split()[0].lower() == key):
            return name
    return label.strip().title()


def spoken_seconds(project: Any, texts: Iterable[str]) -> int:
    return runtime.seconds(project, sum(sm.spoken_words(project, t or "") for t in texts))


# ── The share note ─────────────────────────────────────────────────────

def share(project: Any) -> Optional[int]:
    """The share (percent) over which one voice gets a note; None: off."""
    if not sm.applies(project):
        return None
    v = runtime.load(project).get(SHARE_KEY)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 1 <= v <= 99:
        return None
    return int(v)


def set_share(project: Any, percent: Optional[int]) -> bool:
    """Store the share (None or 0: off, which removes the key)."""
    pct = int(percent) if percent else 0
    pct = max(0, min(99, pct))

    def change(data):
        if pct:
            data[SHARE_KEY] = pct
        else:
            data.pop(SHARE_KEY, None)
    return runtime._update(project, change)


def share_note(project: Any, talks: Sequence[Talk], where: str = "") -> str:
    """"Note: HOST has 78% of the talk in this episode, over the 70% you
    set." for the voice over the writer's share; "" when off or none is."""
    limit = share(project)
    if not limit:
        return ""
    over = [t for t in talks if t.label and t.percent > limit]
    if not over:
        return ""
    t = over[0]
    place = f" {where}" if where else ""
    return (f"A note: {t.name} has {t.percent}% of the talk{place}, over the {limit}% you "
            "set. Information only.")


def share_notes(project: Any, places: Sequence[tuple]) -> str:
    """One note for several places [(talks, "in this episode"), (talks,
    "across the season")]: "A note: HOST has 54% of the talk in this
    episode and 61% across the season, over the 50% you set. …"; ""
    when none is over."""
    limit = share(project)
    if not limit:
        return ""
    found: Dict[str, List[str]] = {}
    for talks, where in places:
        over = [t for t in talks if t.label and t.percent > limit]
        if over:
            found.setdefault(over[0].name, []).append(f"{over[0].percent}% of the talk"
                                                      + (f" {where}" if where else ""))
    if not found:
        return ""
    bits = [f"{name} has " + " and ".join(parts) for name, parts in found.items()]
    return (f"A note: {'; '.join(bits)}, over the {limit}% you set. Information only.")


# ── Lines ──────────────────────────────────────────────────────────────

def row(t: Talk) -> str:
    """"HOST  4:12  38%"."""
    return f"{t.name}  {t.time}  {t.percent}%"


def length_line(project: Any, texts: Sequence[str]) -> str:
    """"about 24 min said + 2 min of breaks"."""
    said = runtime.fmt_minutes(spoken_seconds(project, texts) / 60.0)
    pause = sum(sm.break_seconds(project, t or "") for t in texts)
    return f"{said} said" + (f" + {sm.fmt_length(pause)} of breaks" if pause else "")


def breaks_line(project: Any, text: str) -> str:
    """"Breaks: 6:12 Ad break (1 min), 14:40 Break: interval (30 s)." or ""."""
    found = sm.breaks(project, text)
    if not found:
        return ""
    bits = []
    for c in found:
        b = f"{c.time} {c.label}" + (f": {c.what}" if c.what else "")
        if c.length:
            b += f" ({sm.fmt_length(c.length)})"
        bits.append(b)
    return "Breaks: " + ", ".join(bits) + "."


def as_text(project: Any, sections: Sequence[tuple]) -> str:
    """The talk time as plain lines, one block per (heading, talks)."""
    blocks = []
    for head, talks in sections:
        lines = [head] + ([row(t) for t in talks] or ["(nothing said yet)"])
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


__all__ = ("NOT_LABELLED", "SHARE_KEY", "SHARES", "Talk", "labels", "offered",
           "words_by_speaker", "talk", "spoken_seconds", "share", "set_share", "share_note",
           "share_notes",
           "row", "length_line", "breaks_line", "as_text")

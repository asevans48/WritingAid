"""Speakers and cues in a script (piece F.4): the one parser.

A Video series or a Podcast script holds lines that are not spoken and,
for a podcast, more than one voice. Both are plain text in the chapter
(F.0 §2, answered 26 November 2026), so they survive save, export and
import, and an older app shows them as ordinary lines:

* **A cue** (not spoken): ``[KIND: text]`` on its own line or inside one,
  KIND one of VISUAL, B-ROLL, MUSIC, SOUND, AD BREAK, NOTE (any case):
  ``[B-ROLL: the pier at night, rain]``, ``[AD BREAK]``. A bracket followed
  by ``(`` is a Markdown link, not a cue; a bracket whose first word is not
  a KIND word is left alone.
* **A speaker:** a paragraph that starts with a speaker's name and a colon:
  ``HOST: Welcome back.``, ``Walt: I told them twice.`` A name counts only
  if it is a character's name or first name, or Host, Co-host, Guest or
  Narrator, so "Note: the bridge was closed" is prose.
* **A heading** (``## Cold open``) is a section, shown but not spoken
  (F.0 §2).

Everything that decides what is spoken uses this module, so the minutes
(``runtime.spoken_text`` calls ``spoken_text`` here), Read Aloud, Listen
and mark, the audio export and the prose checks agree.

**Only Video series and Podcast** (the kinds timed in minutes) treat the
marks specially. For every other kind, and above all a **Novel**, each
function returns its input unchanged (the same object), reads nothing and
writes nothing: a bracket is a bracket.

Nothing here writes a file. No Qt.
"""

from __future__ import annotations

import functools
import hashlib
import re
from dataclasses import dataclass
from typing import Any, Iterable, List, Optional, Sequence, Tuple

from src.models import project_kind as pk

CUE_KINDS = ("VISUAL", "B-ROLL", "MUSIC", "SOUND", "AD BREAK", "NOTE")
# The words the writer sees for each kind of cue (the marking stays as above).
CUE_WORDS = {"VISUAL": "Visual", "B-ROLL": "B-roll", "MUSIC": "Music", "SOUND": "Sound",
             "AD BREAK": "Ad break", "NOTE": "Note"}
CUE_HINTS = {"VISUAL": "what is on screen (a graphic, a caption, a shot)",
             "B-ROLL": "footage shown over the voice",
             "MUSIC": "music in, out or under",
             "SOUND": "a sound effect",
             "AD BREAK": "where an ad or a sponsor message goes",
             "NOTE": "a note to yourself or the crew"}
SPEAKER_WORDS = ("Host", "Co-host", "Guest", "Narrator")

_KIND_ALT = "|".join(re.escape(k).replace(r"\ ", r"\s+") for k in CUE_KINDS)
CUE_RE = re.compile(r"\[\s*(?P<kind>" + _KIND_ALT + r")\s*(?::(?P<body>[^\]\n]*))?\](?!\()",
                    re.IGNORECASE)
HEADING_RE = re.compile(r"^[ \t]{0,3}#{1,6}[ \t]+\S.*$", re.MULTILINE)

CUE, SPEAKER, HEADING = "cue", "speaker", "heading"


@dataclass(frozen=True)
class Mark:
    """One span that is not spoken prose: a cue, a speaker label (the name
    and its colon) or a heading line. ``start``/``end`` are offsets in the
    text (Python indices)."""
    what: str
    start: int
    end: int
    kind: str = ""        # a cue's KIND, as in CUE_KINDS ("B-ROLL", "AD BREAK")
    body: str = ""        # a cue's text, or a heading's words
    name: str = ""        # a speaker's name as written


@dataclass(frozen=True)
class Cue:
    """One row of a chapter's cue list: what is needed, and when."""
    kind: str             # "B-ROLL"
    body: str             # "the pier at night, rain"
    start: int            # offset in the chapter's text
    line: int             # 1-based line (paragraph) number
    seconds: int          # spoken time before it, at the project's pace
    section: str = ""     # the heading it falls under ("" before the first)

    @property
    def label(self) -> str:
        return CUE_WORDS.get(self.kind, self.kind.title())

    @property
    def time(self) -> str:
        return fmt_time(self.seconds)


# ── Which projects ─────────────────────────────────────────────────────

def draws(kind: str) -> bool:
    """A kind whose scripts hold speakers and cues: the kinds timed in
    minutes (Video series, Podcast)."""
    return kind != pk.NOVEL and kind in pk.KINDS and pk.default_words(kind, "length")[0] == "minutes"


def applies(project: Any) -> bool:
    """Speakers and cues are drawn, skipped and listed for this project.
    False for a Novel (and with no project)."""
    return project is not None and draws(pk.kind_of(project))


# ── Speakers ───────────────────────────────────────────────────────────

def speaker_names(project: Any) -> List[str]:
    """Every name that counts as a speaker, longest first: Host, Co-host,
    Guest, Narrator, and each character's name and first name."""
    names = set(SPEAKER_WORDS)
    for c in getattr(project, "characters", None) or []:
        name = (getattr(c, "name", "") or "").strip()
        if name:
            names.add(name)
            first = name.split()[0]
            if len(first) > 1:
                names.add(first)
    return sorted(names, key=lambda n: (-len(n), n))


@functools.lru_cache(maxsize=32)
def _speaker_re_for(names: Tuple[str, ...]):
    alt = "|".join(re.escape(n) for n in names)
    return re.compile(r"^([ \t]*)(" + alt + r")[ \t]*:", re.IGNORECASE | re.MULTILINE)


def speaker_re(project: Any):
    """A speaker label at the start of a line: group 1 the indent, group 2
    the name; the match ends after the colon."""
    return _speaker_re_for(tuple(speaker_names(project)))


def choices(project: Any) -> List[Tuple[str, str]]:
    """(shown name, label written) for the speaker menu: Narrator, Host,
    Co-host, Guest, then each character (first name in capitals, or the
    whole name when two characters share it)."""
    out = [(w, w.upper()) for w in ("Narrator", "Host", "Co-host", "Guest")]
    chars = [(getattr(c, "name", "") or "").strip()
             for c in getattr(project, "characters", None) or []]
    chars = [n for n in chars if n]
    firsts = [n.split()[0] for n in chars]
    seen = set()
    for n, first in zip(chars, firsts):
        label = (first if firsts.count(first) == 1 and len(first) > 1 else n).upper()
        if label in seen or label in {w.upper() for w in SPEAKER_WORDS}:
            continue
        seen.add(label)
        out.append((n, label))
    return out


def speaker_of(project: Any, line: str) -> Optional[Mark]:
    """The speaker label that starts ``line`` (one paragraph), or None."""
    m = speaker_re(project).match(line or "")
    if m is None:
        return None
    return Mark(SPEAKER, m.start(2), m.end(), name=m.group(2))


def with_speaker(project: Any, line: str, label: Optional[str]) -> str:
    """``line`` with its speaker set to ``label`` ("HOST"), or taken off
    (``label`` None). The rest of the line is kept as written."""
    line = line or ""
    mark = speaker_of(project, line)
    if mark is not None:
        rest = line[mark.end:].lstrip(" \t")
        indent = line[:mark.start]
    else:
        rest = line.lstrip(" \t")
        indent = line[:len(line) - len(rest)]
    if not label:
        return indent + rest
    return f"{indent}{label}: {rest}" if rest else f"{indent}{label}: "


# ── Cues ───────────────────────────────────────────────────────────────

def canonical_kind(raw: str) -> str:
    """"b-roll", "Ad  Break" → "B-ROLL", "AD BREAK"."""
    return " ".join((raw or "").upper().split())


def cue_text(kind: str, body: str = "") -> str:
    """What a cue is written as: "[B-ROLL: the pier]", "[AD BREAK]"."""
    kind = canonical_kind(kind)
    body = " ".join((body or "").replace("[", "(").replace("]", ")").split())
    return f"[{kind}: {body}]" if body else f"[{kind}]"


# ── The marks in a text ────────────────────────────────────────────────

def marks(project: Any, text: str) -> List[Mark]:
    """Every cue, speaker label and heading line in ``text``, in order
    (whatever the project's kind: callers check ``applies`` first)."""
    text = text or ""
    out: List[Mark] = []
    for m in CUE_RE.finditer(text):
        out.append(Mark(CUE, m.start(), m.end(), canonical_kind(m.group("kind")),
                        (m.group("body") or "").strip()))
    for m in speaker_re(project).finditer(text):
        if not any(c.start <= m.start(2) < c.end for c in out):
            out.append(Mark(SPEAKER, m.start(2), m.end(), name=m.group(2)))
    for m in HEADING_RE.finditer(text):
        out.append(Mark(HEADING, m.start(), m.end(), body=m.group(0).strip().lstrip("#").strip()))
    out.sort(key=lambda k: (k.start, k.end))
    return out


def mask(project: Any, text: str) -> str:
    """``text`` with every cue, speaker label and heading line turned into
    spaces (the same length, so every offset still points at the same
    word): what the prose checks read. A Novel's text comes back as it is."""
    if not text or not applies(project):
        return text
    chars = list(text)
    for k in marks(project, text):
        for i in range(k.start, k.end):
            if chars[i] != "\n":
                chars[i] = " "
    return "".join(chars)


def spoken_text(project: Any, text: str) -> str:
    """``text`` with what is not spoken left out: headings, scene breaks,
    cues and speaker labels (F.0 §2). Used for the minutes (F.3) whatever
    the kind; ``for_speech`` is the kind-aware form."""
    from src.utils.markdown_editor import SCENE_BREAKS
    text = (text or "").replace("\r\n", "\n")
    text = CUE_RE.sub(" ", text)
    text = HEADING_RE.sub("", text)
    text = "\n".join("" if ln.strip() in SCENE_BREAKS else ln for ln in text.split("\n"))
    return speaker_re(project).sub(r"\1", text)


def spoken_words(project: Any, text: str) -> int:
    return len(spoken_text(project, text).split())


def for_speech(project: Any, text: str) -> str:
    """What Read Aloud, Listen and mark and the audio export say: the
    spoken text for a script, the text unchanged for any other kind."""
    if not text or not applies(project):
        return text
    return spoken_text(project, text)


def say_as(project: Any) -> List[Tuple[str, str]]:
    """(name, how to say it) for each real person given a "Say it as" (F.9),
    longest name first: a true-story Video series or Podcast only (where
    the field is shown); [] for every other project."""
    if not applies(project):
        return []
    try:
        from src.data import people_timeline as pt
        if not pt.applies(project):
            return []
        out = []
        for c in getattr(project, "characters", None) or []:
            how = pt.person(project, getattr(c, "id", "")).get("say_as", "").strip()
            name = (getattr(c, "name", "") or "").strip()
            if how and name:
                out.append((name, how))
                first = name.split()[0]
                if first != name and len(first) > 2:
                    out.append((first, how.split()[0] if len(how.split()) > 1 else how))
        return sorted(out, key=lambda t: len(t[0]), reverse=True)
    except Exception:
        return []


def aloud(project: Any, text: str) -> str:
    """What Read Aloud, Listen and mark and the audio export speak (F.15):
    ``for_speech``, with each real person's name said the way the writer
    wrote under "Say it as" (F.9). The script itself is never changed."""
    out = for_speech(project, text)
    pairs = say_as(project)
    if not out or not pairs:
        return out
    pattern = re.compile(r"\b(" + "|".join(re.escape(n) for n, _ in pairs) + r")\b")
    said = dict(pairs)
    return pattern.sub(lambda m: said.get(m.group(1), m.group(1)), out)


def transcript_text(project: Any, text: str) -> str:
    """The script as a transcript (F.11): every word that is said, with its
    speaker labels and the section headings kept and the cues left out. A
    line that held only a cue (or only a speaker label and a cue) goes;
    a cue inside a line is taken out of it. The script itself is never
    changed: this returns a new text."""
    text = (text or "").replace("\r\n", "\n")
    sre = speaker_re(project)
    out: List[str] = []
    for ln in text.split("\n"):
        if CUE_RE.search(ln):
            cut = CUE_RE.sub("", ln)
            lead = cut[:len(cut) - len(cut.lstrip(" \t"))]
            cut = lead + re.sub(r"[ \t]{2,}", " ", cut.strip(" \t"))
            cut = re.sub(r"[ \t]+([,.;:!?…])", r"\1", cut).rstrip()
            m = sre.match(cut)
            if not cut.strip() or (m is not None and not cut[m.end():].strip()):
                continue
            ln = cut
        out.append(ln)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip("\n")


def drop_inside(project: Any, text: str, errors: list) -> list:
    """The editor's flags on one paragraph less those that lie wholly on a
    cue, a speaker label or a heading (every letter of the flagged span is
    inside one). A Novel's list comes back as it is."""
    if not errors or not applies(project):
        return errors
    found = marks(project, text)
    if not found:
        return errors
    covered, cues = set(), set()
    for k in found:
        covered.update(range(k.start, k.end))
        if k.what != HEADING:
            cues.update(range(k.start, k.end))
    kept = []
    for e in errors:
        start, end = int(getattr(e, "start", 0)), int(getattr(e, "end", 0))
        # F.15 (F.4 (d)): a heading is still spelled right (it becomes a
        # timestamp's title in the package), so its spelling flags stay.
        spelling = getattr(getattr(e, "error_type", None), "value", "") == "spelling"
        skip = cues if spelling else covered
        if any(text[i].isalnum() for i in range(max(0, start), min(end, len(text)))
               if i not in skip):
            kept.append(e)
    return kept


# ── The cue list ───────────────────────────────────────────────────────

def fmt_time(seconds: int) -> str:
    """"0:42", "12:05", "1:02:09"."""
    seconds = max(0, int(seconds))
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def cue_list(project: Any, text: str) -> List[Cue]:
    """The chapter's cues in order, each with its time (the spoken words
    before it at the project's pace, rounded to the second) and the section
    it falls under. Empty for a Novel. For the Studio and the video package
    (F.11)."""
    if not text or not applies(project):
        return []
    from src.data import runtime
    text = text.replace("\r\n", "\n")
    out: List[Cue] = []
    section = ""
    words = 0
    last = 0
    for k in marks(project, text):
        if k.what == HEADING:
            section = k.body
            continue
        if k.what != CUE:
            continue
        words += spoken_words(project, text[last:k.start])
        last = k.start
        out.append(Cue(k.kind, k.body, k.start, text.count("\n", 0, k.start) + 1,
                       runtime.seconds(project, words), section))
    return out


def cue_list_text(project: Any, text: str, title: str = "") -> str:
    """The cue list as plain lines, to paste anywhere::

        Cold Case: cues
        0:00  B-roll    the pier at night, rain     (Cold open)
        0:42  Music     low drone fades in          (The call)
    """
    cues = cue_list(project, text)
    head = f"{title}: cues" if title else "Cues"
    if not cues:
        return head + "\n(none)"
    width = max(len(c.label) for c in cues)
    rows = []
    for c in cues:
        row = f"{c.time:>7}  {c.label:<{width}}  {c.body}".rstrip()
        if c.section:
            row += f"  ({c.section})"
        rows.append(row)
    return head + "\n" + "\n".join(rows)


def fingerprint(project: Any) -> str:
    """What the masked text depends on beyond the text (the speaker names),
    for cache keys: "" for every kind that does not draw marks, so a
    Novel's keys are as before."""
    if not applies(project):
        return ""
    names = "|".join(speaker_names(project)).lower()
    return "|speakers=" + hashlib.sha1(names.encode("utf-8")).hexdigest()[:12]


def has_marks(project: Any, texts: Iterable[str]) -> bool:
    """Any cue or speaker label in ``texts`` (for the kind-change note)."""
    for t in texts:
        if not t:
            continue
        if CUE_RE.search(t) or speaker_re(project).search(t):
            return True
    return False


def change_note(project: Any, old_kind: str, new_kind: str) -> str:
    """One sentence for the kind-change line when the new kind does not
    draw cues and the text holds some (F.0 §5): "" otherwise."""
    if not draws(old_kind) or draws(new_kind) or project is None:
        return ""
    texts: List[str] = []
    try:
        for _scope, ms in project.iter_manuscripts():
            texts.extend(getattr(ch, "content", "") or "" for ch in ms.chapters)
    except Exception:
        return ""
    if not has_marks(project, texts):
        return ""
    return "Cues and speaker lines stay in the text, as ordinary text."


__all__: Sequence[str] = (
    "CUE_KINDS", "CUE_WORDS", "SPEAKER_WORDS", "CUE_RE", "HEADING_RE", "Mark", "Cue",
    "draws", "applies", "speaker_names", "speaker_re", "choices", "speaker_of",
    "with_speaker", "cue_text", "marks", "mask", "spoken_text", "spoken_words",
    "for_speech", "drop_inside", "fmt_time", "cue_list", "cue_list_text", "fingerprint",
    "has_marks", "change_note")

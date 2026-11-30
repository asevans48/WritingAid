"""Bring in a transcript (piece G.8): the reader, the text it makes, and
the one thing kept about it.

Many episodes are recorded first and written up after. A transcript (a
caption file, ``.srt`` or ``.vtt``; plain text; or a Word document)
becomes a **new** part of a Podcast or Video series manuscript, never
over an existing one:

* **speaker labels** in F.4's form (``HOST: …``, ``WALT: …``), each
  speaker found in the file matched to a known person, a new person, or
  left as written;
* **times** kept as section headings every few minutes (``## 5:02``), or
  none (the writer's choice);
* **the spoken text** as paragraphs, one a line, as a script is written.

**What is read as a speaker label**, at the start of a line (or a
caption): ``Speaker 1:``, any label in capitals (``HOST:``, ``WALT
HENSLEY:``, ``Q:``), a name the project already knows (a character's,
Host, Guest …), and a name in Title Case (``Maria Lopez:``) that labels
two lines or more (so "Note: the bridge was closed" stays prose). A
caption's WebVTT voice (``<v Host>``) is a label too, as is a header line
holding only a name and a time ("Speaker 1  0:03", the form several
recording services write). **Times** are read in the forms ``[00:12:03]``,
``(12:03)``, ``00:12:03`` at the start of a line, and after a label
(``HOST [12:03]:``); a caption's own times are used for a caption file. A
bracketed time inside a line is taken out (it is not said). Bracketed
words that are not cues (``[laughter]``) are left as they are; F.4's cue
words (``[MUSIC]``) stay cues. A ``.vtt`` the app wrote (G.4) reads back:
its ``NOTE`` block is skipped and each "HOST:" is a label.

A file that is not what it says it is (a caption file with no caption
times, a time line that cannot be read, a Word file that will not open,
nothing to say) is **refused** with a plain sentence, ``TranscriptError``,
and nothing is made.

**Kept** (only once a transcript is brought in): in ``<project>.kind.json``
under ``"transcripts"``, by chapter id, the format it came from and
whether the checks for the ear were turned on for it (they start off: it
was said, not written to be said)::

    "transcripts": {"c7": {"format": "srt"}}            # ear checks off
    "transcripts": {"c7": {"format": "srt", "ear": true}}

The part's status on the series page is set to recorded (F.13's store).

No Qt, no model. Nothing here writes the chapter: the text goes in through
the editor (``transcript_ui``).
"""

from __future__ import annotations

import html
import re
from collections import Counter, OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.data import runtime
from src.data import script_marks as sm

KEY = "transcripts"
FORMATS = {"srt": "captions (.srt)", "vtt": "captions (.vtt)", "txt": "plain text",
           "docx": "a Word document"}
OPEN_FILTER = ("Transcripts (*.srt *.vtt *.txt *.text *.md *.docx);;"
               "Captions (*.srt *.vtt);;Text (*.txt *.text *.md);;Word (*.docx);;All files (*)")
EVERY_CHOICES = (60, 120, 300, 600)          # seconds between headings
DEFAULT_EVERY = 300
MAX_BYTES = 20 * 1024 * 1024
# A paragraph of one speaker's talk is started again after a pause this
# long between captions, or once it holds this many words and a sentence
# ends.
PAUSE_GAP = 4.0
PARA_WORDS = 150


class TranscriptError(ValueError):
    """A file that cannot be brought in; the message is for the writer."""


@dataclass
class Para:
    """One paragraph of the transcript: a speaker's turn (or the next
    paragraph of it, ``label`` ""), or a heading line kept as it is."""
    text: str
    label: str = ""                 # the speaker label as written in the file
    start: Optional[float] = None   # seconds from the start, when the file says
    heading: bool = False


@dataclass
class Transcript:
    format: str                     # "srt", "vtt", "txt", "docx"
    name: str                       # the file's name without its extension
    paras: List[Para] = field(default_factory=list)
    end: Optional[float] = None     # the last time in the file

    @property
    def has_times(self) -> bool:
        return any(p.start is not None for p in self.paras)

    def speakers(self) -> List[Tuple[str, str, int, int]]:
        """(key, label as first written, turns, words) in order of first
        appearance; ``key`` is the label in capitals with single spaces."""
        out: "OrderedDict[str, List]" = OrderedDict()
        current = ""
        for p in self.paras:
            if p.heading:
                continue
            if p.label:
                k = label_key(p.label)
                if k not in out:
                    out[k] = [p.label, 0, 0]
                out[k][1] += 1
                current = k
            if current:
                out[current][2] += len(_said(p.text).split())
        return [(k, v[0], v[1], v[2]) for k, v in out.items()]

    def words(self) -> int:
        return sum(len(_said(p.text).split()) for p in self.paras if not p.heading)


def label_key(label: str) -> str:
    return " ".join((label or "").upper().split())


def _said(text: str) -> str:
    return sm.CUE_RE.sub(" ", text or "")


# ── Times ──────────────────────────────────────────────────────────────

STAMP = r"(?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?"
_HMS = r"\d{1,2}:\d{2}:\d{2}(?:[.,]\d{1,3})?"
_STAMP_RE = re.compile(r"^" + STAMP + r"$")


def stamp_seconds(text: str) -> Optional[float]:
    """"00:12:03" → 723.0, "12:03.5" → 723.5; None when not a time."""
    t = (text or "").strip().replace(",", ".")
    if not _STAMP_RE.match(t):
        return None
    parts = t.split(":")
    try:
        secs = float(parts[-1])
        mins = int(parts[-2])
        hours = int(parts[-3]) if len(parts) == 3 else 0
    except ValueError:
        return None
    if secs >= 60 or (len(parts) == 3 and mins >= 60):
        return None
    return hours * 3600 + mins * 60 + secs


# A time at the start of a line: bracketed in any form, or bare with hours.
_LEAD_STAMP = re.compile(r"^\s*(?:[\[(]\s*(?P<b>" + STAMP + r")\s*[\])]|(?P<h>" + _HMS
                         + r"))(?:\s*[-–—]\s*|\s+|$)")
_INLINE_STAMP = re.compile(r"\s*[\[(]\s*" + STAMP + r"\s*[\])]\s*")
_ONLY_STAMP = re.compile(r"^\s*[\[(]?\s*(?P<t>" + STAMP + r")\s*[\])]?\s*$")


# ── Speaker labels ─────────────────────────────────────────────────────

_LABEL_RE = re.compile(
    r"^\s*(?P<label>[A-Za-z][A-Za-z0-9.'’\-]*(?:[ \t]+[A-Za-z0-9][A-Za-z0-9.'’\-]*){0,3})"
    r"[ \t]*(?:[\[(]\s*(?P<t>" + STAMP + r")\s*[\])])?[ \t]*:(?:[ \t]+|$)(?P<rest>.*)$")
_HEADER_RE = re.compile(
    r"^\s*(?P<label>[A-Za-z][A-Za-z0-9.'’\-]*(?:[ \t]+[A-Za-z0-9][A-Za-z0-9.'’\-]*){0,3})"
    r"[ \t]+[\[(]?(?P<t>" + STAMP + r")[\])]?\s*$")
_NUMBERED = re.compile(r"^[A-Za-z]+[ \t]*\d{1,3}$")
# Words that end in a colon at the start of a line and are not a speaker.
NOT_LABELS = frozenset({"NOTE", "NOTES", "NB", "PS", "P.S", "WARNING", "UPDATE", "EDIT",
                        "TODO", "EDITOR'S NOTE", "SOURCE", "SOURCES", "LINK", "LINKS",
                        "TRANSCRIPT", "TITLE", "DATE", "EPISODE", "RE", "CC", "TO", "FROM",
                        "SUBJECT", "HTTP", "HTTPS"})


# A label in bold or italics, as Word transcripts often have it
# ("**HOST:** Welcome", "*Walt*: I told them"): the markers go.
_MD_LABEL_RE = re.compile(r"^(\s*)(\*{1,3}|_{1,2})([^*_\n:]{1,60}?)(:?)\2(:?)(?=\s|$)")


def _md_label(line: str) -> str:
    m = _MD_LABEL_RE.match(line)
    if m and (m.group(4) or m.group(5)):
        return m.group(1) + m.group(3) + ":" + line[m.end():]
    return line


def _known(project: Any) -> set:
    return {label_key(n) for n in sm.speaker_names(project)} if project is not None else set()


def _caps(label: str) -> bool:
    letters = [c for c in label if c.isalpha()]
    return bool(letters) and all(c.isupper() for c in letters) and (
        len(letters) >= 2 or label.strip() in ("Q", "A"))


def _title(label: str) -> bool:
    words = label.split()
    return 1 <= len(words) <= 3 and all(w[0].isupper() for w in words)


def acceptable(label: str, count: int, known: set) -> bool:
    """Whether ``label`` (seen ``count`` times as a label in the file) is a
    speaker: see the module note."""
    key = label_key(label)
    if not key or key in NOT_LABELS or key in sm.CUE_KINDS:
        return False
    if _NUMBERED.match(label.strip()) or key in known or _caps(label):
        return True
    return _title(label) and count >= 2


# ── Reading a file ─────────────────────────────────────────────────────

def sniff(path: str, text: str = "") -> str:
    """The format, from the file's name, else from what it holds."""
    ext = Path(path).suffix.lower().lstrip(".")
    if ext in ("srt", "vtt", "docx"):
        return ext
    head = (text or "").lstrip("﻿ \t\r\n")[:2000]
    if head.startswith("WEBVTT"):
        return "vtt"
    if re.search(r"^\s*\d+\s*\n\s*" + _HMS + r"\s*-->", head, re.M):
        return "srt"
    return "txt"


def _decode(raw: bytes) -> str:
    if b"\x00" in raw[:4096] and not raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise TranscriptError("This does not look like a text file, so it was not brought "
                              "in. A transcript is a caption file (.srt, .vtt), plain text "
                              "or a Word document.")
    for enc in ("utf-8-sig", "utf-16"):
        try:
            if enc == "utf-16" and not raw.startswith((b"\xff\xfe", b"\xfe\xff")):
                continue
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("cp1252", errors="replace")


def read_file(path: str, project: Any = None) -> Transcript:
    """The transcript in ``path``, or ``TranscriptError`` (nothing is made)."""
    p = Path(path)
    name = p.stem
    try:
        size = p.stat().st_size
    except OSError as e:
        raise TranscriptError(f"“{p.name}” could not be read ({e.strerror or e}).") from e
    if size > MAX_BYTES:
        raise TranscriptError(f"“{p.name}” is too large to be a transcript "
                              f"({size // (1024 * 1024)} MB), so it was not brought in.")
    if sniff(path) == "docx":
        try:
            from src.export.docx_import import docx_to_markdown
            text = docx_to_markdown(str(p))
        except Exception as e:
            raise TranscriptError(f"“{p.name}” could not be opened as a Word document, so "
                                  "nothing was brought in.") from e
        return read_text(text, "docx", name, project)
    try:
        raw = p.read_bytes()
    except OSError as e:
        raise TranscriptError(f"“{p.name}” could not be read ({e.strerror or e}).") from e
    text = _decode(raw)
    return read_text(text, sniff(path, text), name, project)


def read_text(text: str, fmt: str, name: str = "", project: Any = None) -> Transcript:
    """The transcript in ``text`` of format ``fmt`` ("srt", "vtt", "txt",
    "docx": the Word document as Markdown lines)."""
    text = (text or "").replace("﻿", "").replace("\r\n", "\n").replace("\r", "\n")
    if fmt == "srt":
        t = Transcript("srt", name, *_captions(_srt_cues(text), project))
    elif fmt == "vtt":
        t = Transcript("vtt", name, *_captions(_vtt_cues(text), project))
    else:
        paras = _plain(text, project)
        t = Transcript(fmt if fmt == "docx" else "txt", name, paras,
                       max((p.start for p in paras if p.start is not None), default=None))
    if not t.words():
        raise TranscriptError(f"There are no spoken words in “{name or 'this file'}” to "
                              "bring in.")
    return t


# ── Caption files ──────────────────────────────────────────────────────

_TIME_LINE = re.compile(r"^\s*(?P<a>" + STAMP + r")\s*-->\s*(?P<b>" + STAMP + r")(?:\s+.*)?$")


def _time_line(line: str, n: int, what: str) -> Tuple[float, float]:
    m = _TIME_LINE.match(line)
    a = stamp_seconds(m.group("a")) if m else None
    b = stamp_seconds(m.group("b")) if m else None
    if a is None or b is None:
        raise TranscriptError(
            f"Line {n} of this {what} should be a caption's times (like "
            f"00:00:01,000 --> 00:00:04,000) but reads “{line.strip()[:60]}”, so nothing "
            "was brought in.")
    return a, b


def _blocks(text: str) -> List[Tuple[int, List[str]]]:
    """(first line number, lines) of each block between blank lines."""
    out, cur, first = [], [], 0
    for i, line in enumerate(text.split("\n"), 1):
        if line.strip():
            if not cur:
                first = i
            cur.append(line)
        elif cur:
            out.append((first, cur))
            cur = []
    if cur:
        out.append((first, cur))
    return out


def _srt_cues(text: str) -> List[Tuple[float, float, List[str]]]:
    cues = []
    blocks = _blocks(text)
    if not any("-->" in ln for _n, b in blocks for ln in b):
        raise TranscriptError("This does not look like an .srt caption file: it has no "
                              "caption times (a line like 00:00:01,000 --> 00:00:04,000), "
                              "so nothing was brought in.")
    for n, lines in blocks:
        at = 0
        if lines[0].strip().isdigit():
            at = 1
        if at >= len(lines):
            raise TranscriptError(f"Caption {lines[0].strip()} (line {n}) has no times, so "
                                  "nothing was brought in.")
        a, b = _time_line(lines[at], n + at, ".srt file")
        cues.append((a, b, lines[at + 1:]))
    return cues


def _vtt_cues(text: str) -> List[Tuple[float, float, List[str]]]:
    if not text.lstrip(" \t\n").startswith("WEBVTT"):
        raise TranscriptError("This does not look like a .vtt caption file: it does not "
                              "start with WEBVTT, so nothing was brought in.")
    cues = []
    for n, lines in _blocks(text)[1:]:
        first = lines[0].strip()
        if first.startswith(("NOTE", "STYLE", "REGION")) and "-->" not in first:
            continue
        at = 0 if "-->" in lines[0] else 1
        if at >= len(lines) or "-->" not in lines[at]:
            raise TranscriptError(f"Line {n} of this .vtt file should start a caption (its "
                                  f"times) but reads “{first[:60]}”, so nothing was brought "
                                  "in.")
        a, b = _time_line(lines[at], n + at, ".vtt file")
        cues.append((a, b, lines[at + 1:]))
    return cues


_VOICE = re.compile(r"<v(?:\.[^ >]*)?\s+([^>]+)>", re.I)
_TAG = re.compile(r"</?[^>\n]*>")


def _caption_lines(lines: Sequence[str]) -> List[Tuple[str, bool, str]]:
    """Each caption line as (voice label or "", a dash starts a new turn,
    words)."""
    out = []
    for raw in lines:
        voice = ""
        m = _VOICE.search(raw)
        if m:
            voice = m.group(1).strip()
        line = html.unescape(_TAG.sub("", raw)).replace("\u00a0", " ").strip()
        new = False
        if line.startswith((">>", "- ", "– ", "— ")):
            new = True
            line = re.sub(r"^(?:>>+|[-–—])\s*", "", line)
        out.append((voice, new, _md_label(line)))
    return out


def _captions(cues: List[Tuple[float, float, List[str]]], project: Any
              ) -> Tuple[List[Para], Optional[float]]:
    rows = []                         # (start, end, voice, new turn, words)
    for a, b, lines in cues:
        for voice, new, line in _caption_lines(lines):
            if line or voice:
                rows.append((a, b, voice, new, line))
    counts = Counter()
    for _a, _b, _v, _n, line in rows:
        m = _LABEL_RE.match(line)
        if m:
            counts[label_key(m.group("label"))] += 1
    known = _known(project)
    paras: List[Para] = []
    last_end = None
    current = ""                      # the speaker talking now
    for a, b, voice, new, line in rows:
        label = voice
        m = _LABEL_RE.match(line)
        if m and acceptable(m.group("label"), counts[label_key(m.group("label"))], known):
            label = m.group("label").strip()
            line = m.group("rest")
        if label and label_key(label) == current and not new:
            label = ""                # the same voice going on (a voice tag each caption)
        line = _INLINE_STAMP.sub(" ", line).strip()
        cue_only = bool(line) and not _said(line).strip()
        cur = paras[-1] if paras else None
        if (cur is None or bool(label) or new or cue_only or cur_is_cue(cur)
                or (last_end is not None and a - last_end > PAUSE_GAP)
                or (len(cur.text.split()) >= PARA_WORDS
                    and cur.text.rstrip().endswith((".", "?", "!", "…", '"', "”")))):
            paras.append(Para(line, label, a))
        else:
            cur.text = (cur.text + " " + line).strip()
        if label:
            current = label_key(label)
        last_end = b
    paras = [p for p in paras if p.text.strip() or p.label]
    return paras, (cues[-1][1] if cues else None)


def cur_is_cue(p: Para) -> bool:
    return bool(p.text.strip()) and not _said(p.text).strip()


# ── Plain text and Word ────────────────────────────────────────────────

def _plain(text: str, project: Any) -> List[Para]:
    lines = text.split("\n")
    counts = Counter()
    lines = [_md_label(ln) for ln in lines]
    for ln in lines:
        body = _LEAD_STAMP.sub("", ln, count=1) if _LEAD_STAMP.match(ln) else ln
        m = _LABEL_RE.match(body) or _HEADER_RE.match(ln)
        if m:
            counts[label_key(m.group("label"))] += 1
    known = _known(project)
    # Blank lines part the paragraphs (and the lines between are one
    # paragraph, wrapped) when there are enough of them; else each line is
    # a paragraph, as a script is written.
    filled = sum(1 for ln in lines if ln.strip())
    inner = "\n".join(lines).strip("\n").split("\n")
    blanks = sum(1 for a, b in zip(inner, inner[1:]) if a.strip() and not b.strip())
    joined = blanks >= max(2, filled / 6)
    paras: List[Para] = []
    pending: Optional[float] = None        # a time on a line of its own
    open_para = False                      # the last paragraph takes the next line
    for ln in lines:
        if not ln.strip():
            open_para = False
            continue
        if sm.HEADING_RE.match(ln):
            paras.append(Para(ln.strip(), heading=True))
            open_para = False
            continue
        only = _ONLY_STAMP.match(ln)
        if only and stamp_seconds(only.group("t")) is not None:
            pending = stamp_seconds(only.group("t"))
            open_para = False
            continue
        h = _HEADER_RE.match(ln)
        if h and acceptable(h.group("label"), counts[label_key(h.group("label"))], known):
            paras.append(Para("", h.group("label").strip(), stamp_seconds(h.group("t"))))
            open_para = True
            continue
        start, body = None, ln
        lead = _LEAD_STAMP.match(ln)
        if lead:
            start = stamp_seconds(lead.group("b") or lead.group("h"))
            body = ln[lead.end():]
        label = ""
        m = _LABEL_RE.match(body)
        if m and acceptable(m.group("label"), counts[label_key(m.group("label"))], known):
            label = m.group("label").strip()
            if m.group("t") and start is None:
                start = stamp_seconds(m.group("t"))
            body = m.group("rest")
        body = _INLINE_STAMP.sub(" ", body)
        body = re.sub(r"[ \t]+", " ", body).strip()
        if start is None and pending is not None:
            start, pending = pending, None
        cur = paras[-1] if paras else None
        if (cur is not None and open_para and not label and start is None
                and not cur.heading and (joined or not cur.text)):
            cur.text = (cur.text + " " + body).strip()
            continue
        if cur is not None and not cur.heading and not cur.text and not label \
                and cur.label and start is None:
            cur.text = body
            open_para = True
            continue
        paras.append(Para(body, label, start))
        open_para = True
    return [p for p in paras if p.heading or p.text.strip() or p.label]


# ── The new part's text ────────────────────────────────────────────────

def default_label(project: Any, label: str) -> Optional[str]:
    """The label written for a speaker found as ``label`` when the writer
    changes nothing: a known person's (``WALT`` for "Walt Hensley" or
    "WALT"; ``HOST`` for "Host"), else None (left as written)."""
    key = label_key(label)
    for shown, written in sm.choices(project):
        names = {label_key(shown), label_key(written)}
        first = shown.split()[0] if shown.split() else ""
        if len(first) > 1:
            names.add(label_key(first))
        if key in names:
            return written
    return None


def build(project: Any, transcript: Transcript, labels: Dict[str, Optional[str]],
          every: int = DEFAULT_EVERY) -> str:
    """The new part's text: a heading with the time every ``every`` seconds
    (0: none) where the file has times, each speaker's label as chosen
    (``labels``: the speaker's key → the label to write, None or missing:
    the label as written in the file), one paragraph a line."""
    out: List[str] = []
    mark = 0.0
    for p in transcript.paras:
        if p.heading:
            out.append(p.text)
            continue
        if every and p.start is not None and p.start >= mark:
            out.append(f"## {sm.fmt_time(int(p.start))}")
            mark = (int(p.start) // every + 1) * every
        text = p.text
        if p.label:
            written = labels.get(label_key(p.label)) or p.label
            text = f"{written}: {text}" if text else f"{written}:"
        out.append(text)
    return "\n".join(out)


def length_seconds(project: Any, transcript: Transcript, text: str) -> Tuple[int, bool]:
    """(seconds, from the file's own times) for the preview: the file's
    last time, else the spoken words at the project's pace."""
    if transcript.end:
        return int(round(transcript.end)), True
    return runtime.seconds(project, sm.spoken_words(project, text)), False


def title_for(transcript: Transcript) -> str:
    """The new part's title to start with: the file's name, tidied."""
    t = re.sub(r"[_]+", " ", transcript.name or "").strip()
    t = re.sub(r"\s{2,}", " ", t)
    return t[:120] or "Transcript"


def new_person_name(label: str) -> str:
    """The name offered for a new person ("MARIA LOPEZ" → "Maria Lopez";
    "Speaker 1" → "")."""
    if _NUMBERED.match(label.strip()):
        return ""
    words = label.split()
    return " ".join(w.capitalize() if w.isupper() else w for w in words)


# ── What is kept ───────────────────────────────────────────────────────

def stored(project: Any) -> Dict[str, Dict[str, Any]]:
    v = runtime.load(project).get(KEY) if project is not None else None
    return v if isinstance(v, dict) else {}


def entry(project: Any, chapter_id: str) -> Optional[Dict[str, Any]]:
    """The part's entry ({"format", "ear"?}) when it was brought in from a
    transcript, else None."""
    if project is None or not chapter_id or not getattr(project, "project_path", None):
        return None
    e = stored(project).get(str(chapter_id))
    return e if isinstance(e, dict) else None


def is_transcript(project: Any, chapter_id: str) -> bool:
    return entry(project, chapter_id) is not None


def ear_off(project: Any, chapter_id: str) -> bool:
    """The checks for the ear are off for this part: brought in from a
    transcript, and not turned on for it since."""
    e = entry(project, chapter_id)
    return e is not None and e.get("ear") is not True


def mark(project: Any, chapter_id: str, fmt: str) -> bool:
    """Keep that the part was brought in from a ``fmt`` transcript (the ear
    checks off for it)."""
    def change(data):
        part = data.get(KEY) if isinstance(data.get(KEY), dict) else {}
        part[str(chapter_id)] = {"format": fmt}
        data[KEY] = part
    return runtime._update(project, change)


def set_ear(project: Any, chapter_id: str, on: bool) -> bool:
    """Turn the checks for the ear on (or off again) for a transcript."""
    if entry(project, chapter_id) is None:
        return False

    def change(data):
        e = dict(data[KEY][str(chapter_id)])
        if on:
            e["ear"] = True
        else:
            e.pop("ear", None)
        data[KEY][str(chapter_id)] = e
    return runtime._update(project, change)


def copy_chapters(project: Any, renamed: Sequence[Tuple[str, str]]) -> Optional[bool]:
    """After a chapter move gave a part a new id (D.10): its entry is copied
    to the new id (never over one already there). None when nothing needed
    changing; else whether the file was saved."""
    have = stored(project)
    todo = [(old, new) for old, new in (renamed or []) if old in have and new not in have]
    if not todo:
        return None

    def change(data):
        part = data[KEY]
        for old, new in todo:
            if new not in part and isinstance(part.get(old), dict):
                part[new] = dict(part[old])
    return runtime._update(project, change)


__all__ = ("KEY", "FORMATS", "OPEN_FILTER", "EVERY_CHOICES", "DEFAULT_EVERY",
           "TranscriptError", "Para", "Transcript", "label_key", "stamp_seconds",
           "acceptable", "sniff", "read_file", "read_text", "default_label", "build",
           "length_seconds", "title_for", "new_person_name", "stored", "entry",
           "is_transcript", "ear_off", "mark", "set_ear", "copy_chapters")

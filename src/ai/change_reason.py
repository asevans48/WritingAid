"""The model's reason for a revision (9 Dec).

The writer asked that the revision chat say why each change was made, so
a version is weighed, not taken blindly. The model is asked to end each
version with a line "WHY: …" (what it changed and why, against the
writer's words or the note); ``split`` takes that line off the version
before anything checks it or puts it in the text, and the chat shows it
as the model's reason. A version with no such line still comes; the chat
says the model gave no reason. No Qt.
"""
from __future__ import annotations

import re
from typing import List, Tuple

ASK = ("After the passage, add one last line that starts \"WHY:\" and says, in one or two "
       "plain sentences to the writer, what you changed and why: which of their words or "
       "which note each change answers, or what in the passage it mends. Name the change "
       "itself (\"cut 'very' twice\", \"moved the cold to his face\"); do not praise it. That "
       "line is not part of the passage.")

ASK_EACH = ("Under each version, add one last line that starts \"WHY:\" and says, in one or "
            "two plain sentences to the writer, what that version changed and why: which of "
            "their words each change answers, or what in the passage it mends. Name the change "
            "itself; do not praise it. That line is not part of the version.")

MOST = 400                       # the reason's length on screen, in characters

_MARK = re.compile(r"^[ \t]*[*_#>\-]*[ \t]*(?:why|reasons?|what i changed(?: and why)?|"
                   r"why i changed (?:it|this)|explanation|rationale)[ \t]*[*_]*[ \t]*:[ \t]*"
                   r"[*_]*[ \t]*(.*)$", re.I)


# A broken heading or a rule: "=== VERSI�N 2 ===", "---", "## Version two".
_JUNK = re.compile(r"^\s*(?:[=#]{2,}.*|[-*_=]{3,}|[*_#]*\s*version\b.*)\s*$", re.I)


def _clean(reason: str) -> str:
    reason = re.sub(r"[*_]{1,3}", "", " ".join(reason.split())).strip(" \"'")
    if len(reason) <= MOST:
        return reason
    cut = reason[:MOST]
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    return cut[:end + 1] if end > MOST // 3 else cut.rstrip() + "…"


def _strip_tail(text: str) -> str:
    """The version, without a rule ("---") or blank lines left at its end."""
    lines = text.rstrip().split("\n")
    while lines and re.fullmatch(r"\s*(?:[-*_=]{3,})?\s*", lines[-1]):
        lines.pop()
    return "\n".join(lines).rstrip()


def split(text: str) -> Tuple[str, str]:
    """(the version, the model's reason). The reason is the "WHY:" line
    and what follows it at the end, or a "WHY:" paragraph put first; ""
    when there is none. A {"cannot": …} reply is left whole."""
    raw = text or ""
    if raw.lstrip().startswith("{"):
        return raw, ""
    lines = raw.split("\n")
    marks = [i for i, line in enumerate(lines) if _MARK.match(line)]
    if not marks:
        return raw, ""
    first_prose = next((i for i, line in enumerate(lines) if line.strip()), 0)
    after = [i for i in marks if i > first_prose]
    if after:
        i = after[-1]
        reason = " ".join([_MARK.match(lines[i]).group(1)] + lines[i + 1:])
        return _strip_tail("\n".join(lines[:i])), _clean(reason)
    # Put first: the reason runs to the first blank line.
    i = marks[0]
    end = next((j for j in range(i + 1, len(lines)) if not lines[j].strip()), len(lines))
    reason = " ".join([_MARK.match(lines[i]).group(1)] + lines[i + 1:end])
    return "\n".join(lines[end:]).strip(), _clean(reason)


def split_all(text: str) -> List[Tuple[str, str]]:
    """Every (version, reason) in a stretch the model meant as one or more
    versions. A "WHY:" line with more prose after it ends a version: a
    model that garbles a "=== VERSION n ===" line (Gemma 4 wrote
    "VERSION \ufffd2" once in 30, 9 Dec) would otherwise hand two versions
    over as one. The reason runs to the first blank line."""
    raw = text or ""
    if raw.lstrip().startswith("{"):
        return [(raw, "")]
    lines = raw.split("\n")
    out: List[Tuple[str, str]] = []
    start, i = 0, 0
    while i < len(lines):
        m = _MARK.match(lines[i])
        if not m or not "\n".join(lines[start:i]).strip():
            i += 1
            continue
        end = next((j for j in range(i + 1, len(lines)) if not lines[j].strip()), len(lines))
        reason = " ".join([m.group(1)] + lines[i + 1:end])
        chunk, first = split(_strip_tail("\n".join(lines[start:i])))
        if first:
            # The model puts its WHY first: this one is the next version's.
            out.append((chunk, first))
            start, i = i, i + 1
            continue
        out.append((chunk, _clean(reason)))
        start = i = end
        while start < len(lines) and (not lines[start].strip() or _JUNK.match(lines[start])):
            start += 1
        i = start
    rest = "\n".join(lines[start:]).strip()
    if rest or not out:
        text_, reason = split(rest)
        out.append((text_, reason))
    return [(t, r) for t, r in out if t.strip()] or [(raw, "")]

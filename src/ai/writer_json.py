"""Write mode's JSON replies, read forgivingly (piece A.11, 4 Dec).

Write mode asks the model for one JSON object with a ``phase`` (Full
Text: ``audit``, ``questions``, ``prose``; Outline: ``start_suggestion``,
``audit``, ``questions``, ``beat``). Before A.11 the two readers used
strict ``json.loads``: a reply with a line break inside the prose, or a
trailing comma, was not read, fell through to the old markdown path, and
when the chapter was marked ready **its raw JSON was typed into the
chapter**.

* :func:`parse` reads it the way ``tool_registry.loads`` reads a tag
  (fences, trailing commas, Python's True/False/None, curly quotes),
  and also allows line breaks inside strings.
* :func:`looks_like_reply` says whether text is such a reply even when
  it cannot be read, so the caller shows it in the chat and never puts
  it in the chapter.
* :func:`clean_prose` takes leaked model tokens out of a prose field.

No Qt.
"""

from __future__ import annotations

import json
import re
from typing import Iterable, List, Optional

WRITER_PHASES = ("audit", "questions", "prose")
OUTLINE_PHASES = ("start_suggestion", "audit", "questions", "beat")

_FENCE = re.compile(r"```(?:json)?\s*\n?(.*?)```", re.I | re.S)
_PHASE_KEY = re.compile(r'["\']phase["\']\s*:', re.I)
_JSON_KEYS = re.compile(r'["\'](phase|prose|writing_summary|beat_number|questions|'
                        r'writing_complete|outline_complete|beat)["\']\s*:', re.I)


def _candidates(text: str) -> List[str]:
    out = [m.group(1).strip() for m in _FENCE.finditer(text)]
    out.append(text.strip())
    first, last = text.find("{"), text.rfind("}")
    if 0 <= first < last:
        out.append(text[first:last + 1])
    return [c for c in out if c.startswith("{")]


def _read(cand: str) -> Optional[dict]:
    from src.ai.tool_registry import loads
    data = loads(cand)
    if isinstance(data, dict) and data:
        return data
    # Line breaks inside strings (strict=False), with a trailing comma mended.
    for s in (cand, re.sub(r",\s*([}\]])", r"\1", cand)):
        try:
            data = json.loads(s, strict=False)
            if isinstance(data, dict):
                return data
        except (json.JSONDecodeError, TypeError, ValueError):
            continue
    return None


def parse(text: str, phases: Iterable[str] = WRITER_PHASES) -> Optional[dict]:
    """The reply's JSON object when its ``phase`` is one of ``phases``."""
    if not text or not text.strip():
        return None
    allowed = set(phases)
    for cand in _candidates(text):
        obj = _read(cand)
        if isinstance(obj, dict) and obj.get("phase") in allowed:
            return obj
    return None


def looks_like_reply(text: str) -> bool:
    """True when the text is (or holds) a Write mode JSON object, read or
    not: a ``"phase":`` key, or an object that opens with ``{`` and names
    two of Write mode's keys."""
    s = (text or "").strip()
    if not s:
        return False
    if _PHASE_KEY.search(s):
        return True
    body = s
    m = _FENCE.search(s)
    if m:
        body = m.group(1).strip()
    return body.startswith("{") and len(set(k.lower() for k in _JSON_KEYS.findall(body))) >= 2


def clean_prose(text: str) -> str:
    from src.ai.output_sanitizer import strip_meta_tokens
    return strip_meta_tokens(text or "").strip()

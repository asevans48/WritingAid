"""What never leaves: private values kept out of what is sent (piece A.5).

CLAUDE.md: "Private details (how to reach a source, notes, anything off
the record, readers' names) never reach a model or an export." Before
A.5 that was asked of the model in some prompts and done in code only in
some features. Here it is done in code for the chat's tools:

* :func:`terms`: the project's private values, as the data layer lists
  them (``src/data/private_terms.py``; this module never reads the
  private stores itself);
* :func:`redact` takes them out of a lookup's result;
* :func:`carries` tells the web search to refuse a query that holds one.

No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, Iterable, List

MARK = "[private]"


def terms(project: Any) -> List[str]:
    try:
        from src.data import private_terms
        return private_terms.terms(project)
    except Exception:
        return []


def carries(text: str, private: Iterable[str]) -> bool:
    low = (text or "").lower()
    return any(p.lower() in low for p in private)


def redact(text: str, private: Iterable[str]) -> str:
    """``text`` with every private value replaced by :data:`MARK`."""
    out = text or ""
    for p in private:
        out = re.sub(re.escape(p), MARK, out, flags=re.IGNORECASE)
    return out

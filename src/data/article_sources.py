"""What an article may say about its sources (piece F.12).

The article export (``src/export/article_export.py``) is handed only this:
for each source, what may leave the writer's computer (F.7's ``public``:
the name, withheld off the record; the kind; who or what it is; the date;
a web link's address) and the line the sources list prints for it
(``public_line``, the same line as Revise ▸ Attributions ▸ Export the
list…). How to reach a source, the notes, and anything else in the sources
file never reach the export, which does not read that file itself.

No Qt.
"""

from __future__ import annotations

from typing import Any, Dict

from src.data import sources_store


def public_sources(project: Any) -> Dict[str, Dict[str, str]]:
    """{source id: its public fields and "line"}; empty for a project with
    no sources list."""
    if project is None:
        return {}
    try:
        if not sources_store.has_any(project):
            return {}
        out = {}
        for s in sources_store.sources(project):
            entry = dict(sources_store.public(s))
            entry["line"] = sources_store.public_line(s)
            out[s["id"]] = entry
        return out
    except Exception as e:                     # an unreadable list: no sources, never a crash
        print(f"[article] sources: {e}")
        return {}

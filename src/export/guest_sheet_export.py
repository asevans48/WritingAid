"""The guest sheet as a Markdown file (piece G.7), for the recording.

Word, RTF, OpenDocument and text go through the package's exporter
(``media_package.export``) as every package document does; Markdown is the
sheet's own text under a heading with the part's title. No Qt.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional


def markdown(project: Any, scope: Optional[str], text: str, path: str) -> bool:
    """Write the sheet to ``path``; False (and nothing written) on failure."""
    from src.ai import media_package as mp
    try:
        p = mp.part(project, scope)
        title = p.title if p.whole or not p.show else f"{p.show}: {p.title}"
        body = f"# Guest sheet: {title}\n\n{(text or '').strip()}\n"
        Path(path).write_text(body, encoding="utf-8")
        return True
    except Exception as e:
        print(f"[guest sheet] export: {e}")
        return False

"""Previously in the package's list (piece G.16).

The package (Publish ▸ Publishing ▸ 📦 Submission package, or a season's
or series' own package for the whole manuscript) gains **Previously** at
the end of its document list, only for a manuscript that has earlier
books in the series' reading order (``series_recap.offered``). It is an
ordinary document of the package: filled in from the story without a
model, drafted in the writer's voice with one, edited, kept with its
earlier versions and exported like the others. Nothing changes in a
project with no book order.
"""

from __future__ import annotations

from typing import Any, Tuple

from src.ai import series_recap


def _offered(view: Any) -> bool:
    try:
        return series_recap.offered(getattr(view, "project", None), getattr(view, "scope", None))
    except Exception as e:
        print(f"[previously] {e}")
        return False


def docs(view: Any, base: Tuple[str, ...]) -> Tuple[str, ...]:
    """The package's documents, with Previously last for a later book."""
    return tuple(base) + (series_recap.DOC,) if _offered(view) else tuple(base)


def sync_picker(view: Any) -> None:
    """The document list follows the manuscript shown: Previously added or
    taken away (no signal reaches the store while it changes)."""
    pick = getattr(view, "doc_pick", None)
    if pick is None:
        return
    want = _offered(view)
    at = pick.findData(series_recap.DOC)
    if want == (at >= 0):
        return
    was = view._loading
    view._loading = True
    try:
        if want:
            from PyQt6.QtCore import Qt
            from src.data import book_order
            scope = series_recap.manuscript_scope(view.scope)
            pick.addItem(series_recap.LABEL, series_recap.DOC)
            pick.setItemData(pick.count() - 1,
                             f"Previously: a recap of the earlier "
                             f"{book_order.word(view.project, scope, True)}, for the start of "
                             f"this {book_order.word(view.project, scope)}",
                             Qt.ItemDataRole.ToolTipRole)
        else:
            pick.removeItem(at)
    finally:
        view._loading = was


def made_from(view: Any) -> str:
    """The status line's "filled in from …" for Previously."""
    from src.data import book_order
    scope = series_recap.manuscript_scope(getattr(view, "scope", None))
    from src.models import project_kind as pk
    with pk.as_manuscript(view.project, scope):
        part = pk.word(view.project, "chapter").lower()
    return (f"filled in from the earlier {book_order.word(view.project, scope, True)}' "
            f"{part} summaries")

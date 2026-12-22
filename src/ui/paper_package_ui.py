"""The Paper package on screen (piece Z.14): call lines for the package
view (Publish ▸ Publishing ▸ 📦 Paper package).

The view shows the paper's documents as it shows an article's
(``paper_package`` registers them in ``media_package``). One thing is the
paper's own: **an abstract the writer typed is never replaced without
asking.** Draft (with or without a model) asks first when the abstract
holds the writer's own words; the words replaced are kept under More ▾ ›
Earlier versions either way.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from src.ai import paper_package as pp

QUESTION = ("Replace your abstract with a new draft? Your words are kept under More ▾ › "
            "Earlier versions.")


def _ask(view: Any, question: str) -> bool:
    from PyQt6 import sip
    from PyQt6.QtWidgets import QApplication, QMessageBox
    if QApplication.instance() is None or sip.isdeleted(view):
        return False
    return QMessageBox.question(
        view, "Abstract", question,
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        QMessageBox.StandardButton.Cancel) == QMessageBox.StandardButton.Yes


def typed(view: Any) -> bool:
    """The abstract shown holds the writer's own words (not the template's
    prompts, not a draft they have left as it came)."""
    from src.data import submission_store as store
    if getattr(view, "project", None) is None or getattr(view, "kind", "") != pp.ABSTRACT:
        return False
    entry = store.document(view.project, view.scope, pp.ABSTRACT)
    if not pp.strip_prompts(entry.get("text") or "").strip():
        return False
    return entry.get("source") == "writer" or store.is_edited(entry)


def may_replace(view: Any, ask: Optional[Callable[[Any, str], bool]] = None) -> bool:
    """Whether Draft may go on: always, but for a typed abstract, which is
    asked about first."""
    try:
        if not typed(view):
            return True
        return bool((ask or _ask)(view, QUESTION))
    except Exception as e:                                  # noqa: BLE001
        print(f"[paper package] {e}")
        return False

"""The chat's request, built by the main window's own code (piece X.1).

The chat assembles its request in two places: ``MainWindow._build_chat_context``
(what the project gives) and ``ChatWorker.run`` (the system prompt by mode
and tier, the house rules, the search, the earlier turns). A full main
window is too heavy to build for every case, so :class:`Stand` borrows the
window's own methods for the first, and the worker is run in this thread
(``run()``, never ``start()``) with the task's model set to the sweep's
recording model. Nothing is drawn.
"""

from __future__ import annotations

from types import SimpleNamespace as NS
from typing import Any, Dict

BORROWED = ("_build_chat_context", "_get_rag_context", "_get_reference_rag_context",
            "_rag_top_chunks_per_type", "_ensure_rag_fresh", "_apply_rag_scope",
            "_init_rag_system", "_collect_project_data", "_get_chapter_synopsis",
            "_detect_section_reference", "_get_existing_element_names",
            "_graph_edges_inline", "_find_referenced_element", "_append_graph_connections",
            "_compute_chapter_coverage", "_build_plot_ai_context", "PROJECT_SOURCE_TYPES",
            "REFERENCE_SOURCE_TYPES",
            "_FOCUSED_CATEGORY_TO_GRAPH_TYPE")


def stand(big: Any, chapter: Any) -> Any:
    from src.ui.main_window import MainWindow
    attrs: Dict[str, Any] = {}
    for name in BORROWED:
        if hasattr(MainWindow, name):
            attrs[name] = getattr(MainWindow, name)

    def __getattr__(self, name):          # anything else the window has: absent
        raise AttributeError(name)

    Stand = type("Stand", (), dict(attrs))
    s = Stand()
    s.current_project = big.project
    s.settings = {"default_llm": "claude", "max_tokens": 2000}
    s._rag_system = getattr(big, "_rag_system", None)
    s._rag_initialized = s._rag_system is not None
    s._rag_dirty = False
    s._rag_all_manuscripts = False
    s._chat_history = list(big.chat)
    ed = NS(chapter=chapter, get_plain_text=lambda: chapter.content,
            editor=NS(toPlainText=lambda: chapter.content),
            toPlainText=lambda: chapter.content)
    s.manuscript_editor = NS(current_chapter_editor=ed,
                             get_current_chapter_info=lambda: (chapter.content, chapter.title))
    return s


def context(big: Any, chapter: Any, mode: str, message: str) -> Dict[str, Any]:
    s = stand(big, chapter)
    ctx = s._build_chat_context(mode, message)
    if s._rag_system is not None:
        big._rag_system = s._rag_system           # built once per project, as the window does
    ctx["conversation_history"] = list(big.chat)
    ctx.setdefault("_project", big.project)
    return ctx


def ask(llm: Any, big: Any, mode: str, message: str, chapter: Any = None) -> Any:
    """The chat's reply to ``message`` in ``mode``: the worker's own run."""
    from src.ai import task_model
    from src.ui.main_window import ChatWorker
    from tests.fits.tasks import patched
    ch = chapter or big.chapter(12)
    ctx = context(big, ch, mode, message)
    got: Dict[str, Any] = {}
    with patched((task_model, "chosen", lambda *a, **k: llm)):
        w = ChatWorker(message, ctx, mode)
        w.finished.connect(lambda r, *_a: got.setdefault("reply", r))
        w.error.connect(lambda e: got.setdefault("error", e))
        w.run()
    if got.get("reply"):
        # the lines the window shows after the answer (MainWindow._on_chat_response:
        # chat_fit.show_lines("assistant", …)): what the writer is told
        from src.ai import chat_fit
        return "\n".join([got["reply"]] + chat_fit.take_lines("assistant"))
    return got.get("error") or ""

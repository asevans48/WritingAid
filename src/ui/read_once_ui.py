"""The Tests tab's side of "read once, used by all" (piece L.5).

Three call lines in ``tests_tab``:

* :func:`with_plain`: a test pressed with no model (or whose model did not
  answer) shows the stored reading of those words first, headed "From an
  earlier reading · Qwen 3.8, 30 Nov", above the plain result; one whose
  words have changed says "From before your changes" with Read again.
* :func:`beside`: a model's new reading of words another model has read
  is shown on one card with it (L.4's order: the larger first). Both stay
  stored.
* :func:`request_for`: Read again on a stored reading that has no request
  of its own (one made by the book's read, or kept from another day):
  the same test on the same place, as it reads now.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from src.ai import character_tests as ct


def _words_now(ce: Any) -> str:
    try:
        return ce.editor.toPlainText()
    except Exception:
        return ""


def with_plain(ce: Any, request: Dict[str, Any]) -> None:
    """After the plain result is on the panel: the stored reading of the same
    words, if there is one, above it."""
    try:
        passage = request.get("passage")
        project, chapter = getattr(ce, "project", None), getattr(ce, "chapter", None)
        if passage is None or project is None or chapter is None:
            return
        from src.ai import read_for_tests
        got = read_for_tests.earlier(project, getattr(chapter, "id", ""), request.get("kind"),
                                     passage.start, passage.end, _words_now(ce))
        if got is None:
            return
        got["_request"] = dict(request)
        from src.ui import tests_cards
        tests_cards.add(ce, got)
    except Exception as e:
        print(f"[tests] earlier reading not shown: {e}")


def beside(ce: Any, res: Dict[str, Any]) -> None:
    """Before a model's reading goes on the panel: another model's current
    reading of the same test and words (one the panel does not show yet)."""
    try:
        project, chapter = getattr(ce, "project", None), getattr(ce, "chapter", None)
        if project is None or chapter is None or res.get("by") != ct.MODEL:
            return
        from src.ai import read_for_tests
        other = read_for_tests.beside(project, getattr(chapter, "id", ""), res, _words_now(ce))
        if other is None:
            return
        from src.ui import tests_cards
        panel = tests_cards._panel(ce)
        shown = getattr(panel, "_tests", []) if panel is not None else []
        same = ("kind", "model", "start", "end", "date")
        if any(all(r.get(k) == other.get(k) for k in same) for r in shown):
            return
        tests_cards.add(ce, other, show=False)
    except Exception as e:
        print(f"[tests] earlier reading not shown beside: {e}")


def request_for(ce: Any, res: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """A request for the same test at the same place, as the text is now, or
    None when there is nothing there any more."""
    kind = res.get("kind")
    if not kind or kind == ct.TEST:
        return None
    from src.ui import tests_tab
    text = _words_now(ce)
    if kind == ct.KNOWS:
        passage = tests_tab.knows_of(ce)
    elif kind == ct.HOOK and int(res.get("start") or 0) <= 0:
        passage = tests_tab.hook_of(ce)
    else:
        passage = _scene_at(ce, text, int(res.get("start") or 0), int(res.get("end") or 0))
    if passage is None:
        return None
    return {"kind": kind, "character": None, "emotion": "", "situation": "",
            "passage": passage, "text": text}


def _scene_at(ce: Any, text: str, start: int, end: int):
    """The scene holding ``start`` (or the stored span itself when it was not
    a whole scene), as it reads now."""
    from src.ai import character_prompts as cp
    from src.ai import emotion_report
    if not text.strip():
        return None
    start = max(0, min(start, len(text) - 1))
    spans = emotion_report.scenes_of(getattr(ce, "project", None), getattr(ce, "chapter", None),
                                     text) or [(0, len(text))]
    n, (a, b) = next(((i, s) for i, s in enumerate(spans, 1) if s[0] <= start < s[1]),
                     (len(spans), spans[-1]))
    seg = text[a:b]
    lead = len(seg) - len(seg.lstrip())
    seg = seg.strip()
    if not seg:
        return None
    title = getattr(getattr(ce, "chapter", None), "title", "") or ""
    return cp.Passage(seg, a + lead, True, title, scene=n, scenes=len(spans))

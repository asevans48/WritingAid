"""Write mode's own state, kept honest (piece A.11, 4 Dec).

The main window holds Write mode's progress in memory: the beat state,
the question log, the chapters marked ready, the outline sessions. The
survey found:

* none of it was cleared when another project opened, so a chapter id
  from the last project could carry a beat queue into this one;
* the beat queue was never checked again after the Planner's beats
  changed;
* "looks good" in answer to the audit also counted as "go ahead", so
  the first beat got no questions;
* the writer's first Full Text message was used up by the audit and
  never sent;
* the question log was not reset after a beat written through the JSON
  path, so the last beat's questions were shown as this beat's;
* a written beat never ticked its event in the Planner;
* the round cap was written three times.

Each is mended here; the main window calls these with one line each.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

STATE_ATTRS = ("_writer_beat_state", "_writer_qa_log", "_outline_beat_state",
               "_outline_session_state", "_focused_beat_ai", "_writer_insertions")


def reset(mw: Any) -> None:
    """Forget every chapter's Write mode progress (another project opened)."""
    for name in STATE_ATTRS:
        d = getattr(mw, name, None)
        if isinstance(d, dict):
            d.clear()
    ready = getattr(mw, "_writer_ready_chapters", None)
    if isinstance(ready, set):
        ready.clear()
    cache = getattr(mw, "_writer_research_cache", None)
    if isinstance(cache, dict):
        cache.clear()


def beats_signature(chapter: Any) -> Tuple:
    """What the Planner's beats are now; a change sends the queue back."""
    events = list(getattr(getattr(chapter, "planning", None), "events", []) or [])
    return tuple((getattr(e, "id", ""), getattr(e, "text", ""), getattr(e, "description", ""),
                  bool(getattr(e, "completed", False))) for e in events)


def still_current(state: Dict[str, Any], chapter: Any) -> bool:
    sig = state.get("_beats_sig")
    return sig is None or sig == beats_signature(chapter)


def audit_waiting(mw: Any, chapter_id: str) -> bool:
    st = (getattr(mw, "_writer_beat_state", {}) or {}).get(chapter_id) or {}
    return st.get("audit_status") == "pending_user"


def hold_request(mw: Any, chapter_id: str, message: str) -> None:
    """Keep the writer's first message while the audit is shown."""
    from src.ai import go_ahead
    st = (getattr(mw, "_writer_beat_state", {}) or {}).get(chapter_id)
    if st is None or not (message or "").strip():
        return
    if go_ahead.is_go_ahead(message) or go_ahead.is_approval(message):
        return
    st["held_request"] = message.strip()


def with_held_request(mw: Any, chapter_id: str, message: str) -> str:
    """The message to send once the audit is answered: the held request
    first, then the writer's answer to the audit."""
    st = (getattr(mw, "_writer_beat_state", {}) or {}).get(chapter_id) or {}
    held = st.pop("held_request", "")
    if not held:
        return message
    return f"{held}\n\n(My answer to where to start: {message.strip()})"


def bump_round(beat_state: Dict[str, Any], default_cap: int) -> Tuple[int, int, bool]:
    """One more round of questions for the current beat: (rounds, cap,
    whether the cap is reached). The count starts again for a new beat."""
    beat_state.setdefault("rounds_for_beat", 0)
    beat_state.setdefault("max_rounds", default_cap)
    beat_no = beat_state.get("current_beat_number") or (beat_state.get("current_idx", 0) + 1)
    if beat_state.get("_round_counter_beat_no") != beat_no:
        beat_state["rounds_for_beat"] = 0
        beat_state["_round_counter_beat_no"] = beat_no
    beat_state["rounds_for_beat"] += 1
    rounds, cap = beat_state["rounds_for_beat"], beat_state["max_rounds"]
    return rounds, cap, rounds >= cap


def beat_written(mw: Any, chapter: Any, beat: Optional[Dict[str, Any]]) -> Optional[Any]:
    """After a beat's prose lands: the question log starts again, and the
    beat's event in the Planner is ticked. Returns the event ticked."""
    log = getattr(mw, "_writer_qa_log", None)
    if isinstance(log, dict):
        log.pop(getattr(chapter, "id", ""), None)
    if not beat or chapter is None:
        return None
    events: List[Any] = list(getattr(getattr(chapter, "planning", None), "events", []) or [])
    want_id = beat.get("id") or ""
    title = (beat.get("text") or "").strip().lower()
    for ev in events:
        if (want_id and getattr(ev, "id", "") == want_id) or (
                not want_id and title and (getattr(ev, "text", "") or "").strip().lower() == title):
            if not getattr(ev, "completed", False):
                ev.completed = True
                _redraw_planner(mw, chapter)
                _offer_undo(mw, chapter, ev)
            return ev
    return None


def _offer_undo(mw: Any, chapter: Any, ev: Any) -> None:
    def undo() -> str:
        ev.completed = False
        _redraw_planner(mw, chapter)
        return f"“{getattr(ev, 'text', '')}” is not ticked any more."
    try:
        from src.ai.chat_reach import Change
        from src.ui import chat_reach_ui
        chat_reach_ui._offer_undo(mw, Change(note=f"Beat ticked: {getattr(ev, 'text', '')}",
                                             undo=undo, changed="plan"))
    except Exception as e:
        print(f"[writer state] no Undo for the tick: {e}")


def _redraw_planner(mw: Any, chapter: Any) -> None:
    try:
        ce = getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)
        if ce is not None and getattr(ce, "chapter", None) is chapter:
            from src.ui import chat_reach_ui
            ce.planner_widget.set_planning_data(chat_reach_ui.planner_dict(chapter))
    except Exception as e:
        print(f"[writer state] planner not redrawn: {e}")
    try:
        mw._on_content_changed()
    except Exception:
        pass

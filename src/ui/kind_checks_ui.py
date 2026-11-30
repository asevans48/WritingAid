"""Checks by kind, on screen (piece F.2): call lines for the main window,
the Critique (``grader_widget``, ``scorecard_widget``) and the editor.

* **The Critique's report tick boxes** start as the kind starts them
  (Journalism: Pacing, Tension, Plot, Dialog, Canon and Worldbuilding
  unticked). When the project or its kind changes, a box still at the old
  kind's starting tick takes the new kind's; a box the writer changed stays
  (F.0 §5). A Novel's boxes start ticked, as before.
* **The editor's style kinds** (✓ Checks ▾ › Style checks) follow a kind
  change at once (the stored ticks were moved by ``kind_checks.kind_moved``).
* **The scorecard's note** says how many readiness checks are off for the
  project, and where to turn them back on. Nothing is said when none is.

The rules themselves are in ``src/data/kind_checks.py`` and the table in
``src/models/project_kind.py``.
"""

from __future__ import annotations

from typing import Any, Set

from src.models import project_kind as pk

TICKS_FOR = "_kind_ticks_for"          # the kind the report ticks were last set for


def _report_starts_off(kind: str) -> Set[str]:
    return set(pk.starts_off(kind, "reports"))


def follow_reports(grader: Any) -> None:
    """Set the Critique's report ticks for the project's kind (§5 rule)."""
    from src.ui import hook_report_ui
    hook_report_ui.follow(grader)                  # F.6: Hook & Retention, these kinds only
    from src.ui import claims_report_ui
    claims_report_ui.follow(grader)                # F.8: Claims, a true story only
    from src.ui import emotion_report_ui
    emotion_report_ui.follow(grader)               # C.3: Emotion, unticked to start
    try:
        boxes = getattr(grader, "report_checkboxes", None) or {}
        old = getattr(grader, TICKS_FOR, pk.NOVEL)
        new = pk.kind_of(getattr(grader, "project", None)) \
            if getattr(grader, "project", None) is not None else pk.NOVEL
        setattr(grader, TICKS_FOR, new)
        if old == new:
            return
        old_off, new_off = _report_starts_off(old), _report_starts_off(new)
        for rt, cb in boxes.items():
            value = getattr(rt, "value", str(rt))
            if cb.isChecked() == (value not in old_off):       # still at the old start
                cb.setChecked(value not in new_off)
    except Exception as e:
        print(f"[kind checks] report ticks not set: {e}")


def chat_reports(grader: Any) -> Set[Any]:
    """The reports a critique asked for in the chat runs: every report, less
    those the kind starts with off and the writer has not ticked."""
    boxes = getattr(grader, "report_checkboxes", None) or {}
    off = _report_starts_off(pk.kind_of(getattr(grader, "project", None))) \
        if getattr(grader, "project", None) is not None else set()
    return {rt for rt, cb in boxes.items()
            if getattr(rt, "value", str(rt)) not in off or cb.isChecked()}


def off_note(project: Any) -> str:
    """The scorecard's line about checks switched off ("" when none is)."""
    if project is None:
        return ""
    try:
        from src.ai import readiness as rd
        from src.data import kind_checks
        off = kind_checks.readiness_off(project) & {s.name for s in rd.checks_for()}
    except Exception:
        return ""
    if not off:
        return ""
    n = len(off)
    return (f"{n} check{'s are' if n != 1 else ' is'} off for this project "
            "(Revise ▸ Prose Profile ▸ Checks).")


def reapply_style(main_window: Any) -> None:
    """The open chapter's style kinds, after a kind change."""
    try:
        ce = getattr(getattr(main_window, "manuscript_editor", None),
                     "current_chapter_editor", None)
        if ce is not None:
            from src.ui import style_checks_menu
            style_checks_menu.reapply(ce)
    except Exception as e:
        print(f"[kind checks] style checks not reapplied: {e}")


def changed(main_window: Any) -> None:
    """The kind (or a check switch) changed in the Prose Profile."""
    grader = getattr(main_window, "grader_widget", None)
    if grader is not None:
        follow_reports(grader)
    reapply_style(main_window)
    from src.ui import claims_ui
    claims_ui.redraw(main_window)                  # F.8: a true story's claims, or none


def install(main_window: Any) -> None:
    """One call line in ``MainWindow.__init__``."""
    try:
        ppw = getattr(main_window, "prose_profile_widget", None)
        if ppw is not None and hasattr(ppw, "kind_changed"):
            ppw.kind_changed.connect(lambda: changed(main_window))
    except Exception as e:
        print(f"[kind checks] not installed: {e}")

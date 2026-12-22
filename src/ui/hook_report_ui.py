"""Hook & retention on screen (piece F.6): call lines for the Critique and
the scene outline.

* **The Critique's Reports to run** gain a **Hook & Retention** tick box
  for Video series and Podcast, in the same grid as the others (a tick box,
  not a button). It joins ``report_checkboxes`` only while the project is
  one of those kinds, so All, None, the chat's critique and every run take
  it like any report; for every other kind, and above all a Novel, it is
  hidden and out of the list, so a Novel's reports and runs are as before.
  S.1: Editorial series and Journalism see it too, as **Lede & Kicker**
  (the opening and ending parts, measures only), unticked to start.
  It starts ticked for those two kinds (``project_kind.CHECKS[kind]
  ["reports_on"]``) and follows a kind change by F.2's rule: a box still at
  the old kind's start takes the new kind's; one the writer set stays.
* **Pacing's** tick box says, for these kinds, that the genre comparison is
  off and where the pacing in minutes is.
* **The scene outline** (7.1) gives each scene its start and length in
  minutes for these kinds (``scene_time``); "" for every other kind.

The report itself is ``src/ai/hook_report.py``.
"""

from __future__ import annotations

from typing import Any

from src.models import project_kind as pk

KEY = "hook_retention"
TICKS_FOR = "_hook_ticks_for"
TIP = ("For a script: the first 30 seconds (is there a hook, and a promise of what the "
       "{who} will get?), whether the ending keeps that promise, stretches with no turn, "
       "question or reveal (in minutes), the ends between {chapters}, and the close. "
       "Measured without a model; a model adds its judgement of the hook and the promise.")
ARTICLE_LABEL = "Lede && Kicker"            # S.1: Editorial series and Journalism
PAPER_LABEL = "Form"                        # Z.16: Academic writing
ARTICLE_TIP = ("For an article: the opening (the lede: a question, a turn or a reveal, and "
               "what the {who} will get) and the ending (the kicker: does it come back to "
               "the lede?). Measures to look at, not issues: they were measured on scripts, "
               "and your own answers will score them. Measured without a model.")
PAPER_TIP = ("For a paper, measured without a model: citations with no reference, references "
             "not cited, the abstract against its length and what in it the paper does not "
             "hold, and each section's length and empty outline cards. Each line goes to its "
             "place.")
PACING_TIP = ("Sentence rhythm, without the comparison with published novels (a script is "
              "not a novel). Pacing in minutes is in Hook & Retention.")


def _starts_on(kind: str) -> bool:
    return KEY in pk.starts_on(kind, "reports")


def add_box(grader: Any, grid: Any) -> None:
    """One call line in ``GraderWidget``: the box, hidden, after the others."""
    try:
        from PyQt6.QtWidgets import QCheckBox
        box = QCheckBox("Hook && Retention")
        box.setChecked(False)
        box.setVisible(False)
        n = len(getattr(grader, "report_checkboxes", {}) or {})
        grid.addWidget(box, n // 3, n % 3)
        grader.hook_box = box
    except Exception as e:
        print(f"[hook] box not added: {e}")


def follow(grader: Any) -> None:
    """Show, tick and list the box for the project's kind (F.2's §5 rule)."""
    try:
        box = getattr(grader, "hook_box", None)
        boxes = getattr(grader, "report_checkboxes", None)
        if box is None or boxes is None:
            return
        project = getattr(grader, "project", None)
        from src.ai import hook_report
        kind = pk.kind_of(project) if project is not None else pk.NOVEL
        old = getattr(grader, TICKS_FOR, pk.NOVEL)
        setattr(grader, TICKS_FOR, kind)
        if old != kind and box.isChecked() == _starts_on(old):
            box.setChecked(_starts_on(kind))
        on = project is not None and hook_report.applies(project)
        article = on and hook_report.for_article(project)      # S.1: the lede and kicker
        paper = on and hook_report.for_paper(project)          # Z.16: the paper's Form
        box.setVisible(on)
        box.setText(PAPER_LABEL if paper else ARTICLE_LABEL if article else "Hook && Retention")
        if on:
            box.setToolTip((PAPER_TIP if paper else ARTICLE_TIP if article else TIP).format(
                who=pk.word(project, "audience"), chapters=pk.word(project, "chapter", True)))
            boxes[hook_report.KIND] = box
        else:
            boxes.pop(hook_report.KIND, None)
        _pacing_tip(grader, on and not article and not paper)
    except Exception as e:
        print(f"[hook] box not set: {e}")


def _pacing_tip(grader: Any, on: bool) -> None:
    from src.ai.chapter_analysis_agent import ReportType
    cb = (getattr(grader, "report_checkboxes", None) or {}).get(ReportType.PACING)
    if cb is None:
        return
    if not hasattr(cb, "_hook_old_tip"):
        cb._hook_old_tip = cb.toolTip()
    cb.setToolTip(PACING_TIP if on else cb._hook_old_tip)


def scene_time(project: Any, text: str, scene: Any) -> str:
    """" · 1:10–3:05, about 2 min" for the outline's scene line, for a Video
    series or a Podcast; "" for every other kind (a Novel's line is as before)."""
    try:
        from src.data import script_marks
        if not script_marks.applies(project):
            return ""
        from src.ai import hook_retention as hr
        start = hr.secs(project, script_marks.spoken_words(project, text[:scene.start]))
        end = hr.secs(project, script_marks.spoken_words(project, text[:scene.end]))
        return f" · {hr.fmt(start)}–{hr.fmt(end)}, {hr.fmt_span(end - start)}"
    except Exception:
        return ""

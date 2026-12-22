"""Feedback holds the Companion (piece E.4).

docs/publishing/simple_layout.md, *One panel*. Asked for by the writer on 27
November ("incorporate our feedback updates from other sections in the
Feedback tab"). The side panel had a Feedback tab and a Companion tab; now
Feedback is the one tab, top to bottom:

* its title and ＋ Feedback, with the writer's own entries;
* **Companion**: the Companion itself, its three views and its sections;
* **From the Critique** and **From the Improve window**
  (``feedback_sources``), and what readers sent back, with Import Readers'
  Comments…. "From the Companion", their first heading, is
  not shown: the Companion's own sections are above it;
* Analysis.

The Companion is **moved**, never built again: ``ce.companion.panel`` is the
same object, with its signals, its background work and everything stored
under the same names. What it had in a scroll of its own goes straight into
the tab's one scroll, and ``panel.scroll`` is now that one, so everything
that scrolled the Companion still does.

Nothing is stored and no words of a section change. If it cannot be done,
the Companion goes back to a tab of its own for that run.
"""

from __future__ import annotations

from typing import Any


def build(ce: Any) -> bool:
    """The call line in ``ChapterEditor._init_ui``, once the panel has its
    tabs and Feedback its other sources. True when Feedback is whole."""
    panel = getattr(getattr(ce, "companion", None), "panel", None)
    fw, tabs = getattr(ce, "feedback_widget", None), ce.right_panel
    if panel is None or fw is None:
        return False
    own = panel.scroll
    try:
        _build(ce, panel, fw, tabs)
        return True
    except Exception as e:
        print(f"[feedback] the Companion keeps its own tab: {e}")
        _put_back(ce, panel, own, tabs)
        return False


def _build(ce: Any, panel: Any, fw: Any, tabs: Any) -> None:
    from src.ui import feedback_sources as fs
    from src.ui.layout_words import COMPANION_HEADING
    from src.ui.ui_kit import section_header
    layout = fw.sources_layout
    heading = section_header(COMPANION_HEADING)
    heading.setObjectName("feedbackCompanion")
    tabs.removeTab(tabs.indexOf(panel))          # the tab goes, not the widget
    layout.insertWidget(1, panel)                # after the writer's own entries
    # Its sections, out of its own scroll and into the tab's.
    own = panel.scroll
    body, outer = panel.body, panel.layout()
    own.takeWidget()
    body.setAutoFillBackground(False)
    outer.insertWidget(outer.indexOf(own), body)
    outer.insertWidget(0, heading)
    own.hide()
    panel.own_scroll, panel.scroll = own, fw.scroll
    body.show()
    panel.show()
    layout.addWidget(fw.analysis_frame)          # last, and it scrolls with the rest
    fw.views = panel.views                       # the harness counts across them
    ce.feedback_left_out = (fs.COMPANION,)
    view = getattr(ce, "feedback_sources", None)
    if view is not None:
        view.leave_out(ce.feedback_left_out)
        panel.notes_changed.disconnect(view.refresh_later)    # nothing of it is listed now


def _put_back(ce: Any, panel: Any, own: Any, tabs: Any) -> None:
    """As it was: the Companion in its own scroll, in its own tab."""
    try:
        if panel.body.parentWidget() is None or own.widget() is None:
            own.setWidget(panel.body)
        panel.scroll = own
        own.show()
        if tabs.indexOf(panel) < 0:
            tabs.insertTab(tabs.count() - 1, panel, "Companion")
        ce.feedback_left_out = ()
        view = getattr(ce, "feedback_sources", None)
        if view is not None and view.left_out:
            view.leave_out(())
            panel.notes_changed.connect(view.refresh_later)
    except Exception as e:
        print(f"[feedback] {e}")

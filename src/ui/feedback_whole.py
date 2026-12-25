"""Feedback holds the Companion (piece E.4).

docs/publishing/simple_layout.md, *One panel*. Asked for by the writer on 27
November ("incorporate our feedback updates from other sections in the
Feedback tab"). The side panel had a Feedback tab and a Companion tab; now
Feedback is the one tab, top to bottom:

* the Companion itself, its three views and its sections;
* **From the Critique** and **Saved from Improve**
  (``feedback_sources``). "From the Companion", their first heading, is
  not shown: the Companion's own sections are above it;
* **From readers**: the writer's own entries and what readers sent back.

LF.5 (``feedback_one_way``) puts the one coloured button and More reports ▾ at
the top and From readers at the foot; without it the tab is as E.4 left it.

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
    except Exception as e:
        print(f"[feedback] the Companion keeps its own tab: {e}")
        _put_back(ce, panel, own, tabs)
        return False
    from src.ui import feedback_one_way; feedback_one_way.install(ce)   # LF.5: one way in
    return True


def _build(ce: Any, panel: Any, fw: Any, tabs: Any) -> None:
    from src.ui import feedback_sources as fs
    layout = fw.sources_layout
    tabs.removeTab(tabs.indexOf(panel))          # the tab goes, not the widget
    layout.insertWidget(1, panel)                # after the writer's own entries
    # Its sections, out of its own scroll and into the tab's.
    own = panel.scroll
    body, outer = panel.body, panel.layout()
    own.takeWidget()
    body.setAutoFillBackground(False)
    outer.insertWidget(outer.indexOf(own), body)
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

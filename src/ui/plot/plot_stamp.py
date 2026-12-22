"""What the Timeline's cards were last drawn from (piece SP.7).

Story ▸ Plot ▸ Timeline built every card again at each showing. Now the
list keeps the cards on screen while ``of`` gives the value they were built
from, and builds them all again when it gives another. Everything
``PlotTimelineWidget._render`` and ``_EventCard`` read is in it, and by
value, because the screens change an event in place:

* each event's id, title, description, act, stage, order within its stage
  and intensity, in the order of the list (two events may share an order);
* how many acts there are, and their names;
* how many cards stand side by side (``story_look.columns``);
* the kind of what is open, the theme, and the app's own font.

**A true story's Timeline is never kept** (``of`` is None): its cards also
show dates, the chapters and sources behind an event, and where a chapter
tells it differently, which is read from every chapter's text.

Linked plots' cards (J.7) are not the Timeline's: ``plot_links_ui.draw``
builds them each time it is asked, as before.
"""

from __future__ import annotations

from typing import Any, Optional, Tuple


def of(widget: Any) -> Optional[Tuple]:
    """``widget``'s stamp now, or None: build the cards whatever they were."""
    from PyQt6.QtWidgets import QApplication
    from src.models import project_kind as pk
    from src.ui import story_look, theme
    from src.ui.plot import timeline_by_date
    try:
        if timeline_by_date.applies():
            return None
        return (
            tuple((e.id, e.title, e.description, e.act, e.stage, e.sort_order, e.intensity)
                  for e in widget._events),
            widget._num_acts, tuple(widget._act_names),
            story_look.columns(widget.width()),
            pk.kind_of(pk.current()), theme.active_name(), QApplication.font().toString())
    except Exception as e:                       # not sure: build them
        print(f"[timeline] stamp: {e}")
        return None

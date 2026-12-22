"""What the Feedback tab's list was last drawn from (piece SP.9).

The list of what the Companion, the Critique and the Improve window said of
the open chapter (``feedback_sources``) was built again at each showing, and
once more a moment after. Now ``SourcesView.show_items`` keeps the cards on
screen while ``of`` gives the value they were built from, and builds them all
again when it gives another. Everything a card, an empty heading or the line
"… and 130 more" is made of is in it, by value:

* each heading's items, in order, as far as they are shown: its source, its
  kind, its words, its passage (the tooltip, and whether there is a **Go
  to**), its time **as the card says it** ("today 14:05" is another time
  tomorrow) and whether it can be dismissed;
* how many there are in all under each heading;
* the words under an empty heading, in the kind's own words;
* the theme, and the app's own font.

**What is not in it.** Where a passage was (``offset``), what "Open in …"
opens (``ref``) and how an item is dismissed (``dismiss``) are not shown. A
click reads them from ``SourcesView.items``, which is the new list every
time, whether or not the cards were kept.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple


def of(found: Dict[str, List[Any]]) -> Optional[Tuple]:
    """The stamp of what ``found`` shows now, or None: build the cards
    whatever they were."""
    from PyQt6.QtWidgets import QApplication
    from src.models.project_kind import say
    from src.ui import feedback_sources as fs, theme
    try:
        lists = []
        for source in fs.SOURCES:
            items = found.get(source) or []
            lists.append((len(items), "" if items else say(None, fs.EMPTY[source]), tuple(
                (i.source, i.kind, i.text, i.passage, fs.when_words(i.when), bool(i.dismiss))
                for i in items[:fs.MAX_SHOWN])))
        return tuple(lists), theme.active_name(), QApplication.font().toString()
    except Exception as e:                       # not sure: build them
        print(f"[feedback] stamp: {e}")
        return None

"""What the Critique's grid was last drawn from (piece SP.7).

The scorecard was drawn again two or three times at each visit to Revise,
and again after each check, though nothing in it had changed: most of half a
second in a large project. ``ScorecardWidget._fill_grid`` now draws the grid
only when ``of`` gives another value than the one it was drawn from. In it,
by value (a report is changed in place when the writer answers a query):

* every column: its check or folded stage, and its heading's words, tooltip
  (how often its fixes are accepted here, whether it counts) and colour;
* every row: its name with its stage, its tooltip (words, opening chapter),
  and whether it is the whole manuscript's;
* every cell: its status, count, items found, measure and message, the P.7
  marks, and an information cell's tooltip in the kind's words;
* the checks toned down, the theme and the app's font.

**The grid is always drawn** (``of`` is None) while the status, length,
video and date columns are shown (F.13: on for every kind but a Novel).
They are put into the same table and come from many places: the stages, the
Studio's videos, the corrections, the packages, the dates.

The verdict, the trend, the note, the stages' ribbon, the share bar, the
column widths and the chosen chapter's details are not in the stamp: they are
worked out at each visit, as before.
"""

from __future__ import annotations

from typing import Any, Callable, List, Optional, Tuple


def sayer(say: Callable[[str], str]) -> Callable[[str], str]:
    """``say`` for the open kind; for a Novel with no renamed words, which
    has every text as it is, one that does not look the kind up each time."""
    from src.models import project_kind as pk
    return (lambda text: text) if pk.unchanged() else say


def _cell(spec: Any, result: Any, say: Callable[[str], str]) -> Optional[Tuple]:
    if result is None:
        return None
    from src.ai.readiness import Status
    info = ()
    if result.status == Status.INFO:
        from src.ui.scorecard_widget import _info_tip
        info = (say(_info_tip(spec, result)),)
        if getattr(spec, "display", "") == "marks":
            from src.ai import reader_eye
            info += (reader_eye.marks(*reader_eye.counts(result)),)
    return (result.status, result.count, result.found, result.measure, result.message, info)


def of(sc: Any, g: Any, columns: List[tuple], heads: List[tuple], sides: List[tuple],
       toned: set, say: Callable[[str], str]) -> Optional[Tuple]:
    """The grid's stamp now, or None: draw it whatever it was."""
    from PyQt6.QtWidgets import QApplication
    from src.ui import series_columns, theme
    try:
        if series_columns.active(sc):
            return None
        specs = tuple((s.name, s.label, s.stage, getattr(s, "display", "")) for s in g.columns)
        shown = tuple((col[0], col[1].name if col[0] == "check" else
                       (col[1], tuple(s.name for s in col[2]))) for col in columns)
        cells = tuple(tuple(_cell(s, res, say) for s, res in zip(g.columns, row))
                      for _ch, row in g.rows)
        return (specs, shown, tuple(heads), tuple(sides), cells, frozenset(toned),
                theme.active_name(), QApplication.font().toString())
    except Exception as e:                       # not sure: draw it
        print(f"[scorecard] stamp: {e}")
        return None

"""L.6: the harness's screens for a whole-book run on an online model.

No model is built and nothing is sent: the boxes are drawn with sample
figures. Drawn, not counted (the boxes are not counted screens; rule 13):

* ``book_check_online``: "Check the book with the model" with the line an
  online model adds ("This sends all 31 chapters (about 92,000 words) to
  Claude, in about 217 requests.");
* ``letter_online``: the box before the editorial letter on an online model.

The tick "Keep this project on my own machines" is on the counted
``prose_profile`` screen (and each kind's ``kind_profile_*``): a tick box is
not a counted control.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREENS: Dict[str, Tuple[str, str]] = {
    "book_check_online": ("dialog", "Check the book with the model, on an online model: what "
                                    "it sends, said first (L.6)"),
    "letter_online": ("dialog", "The editorial letter on an online model: what it sends, asked "
                                "once (L.6)"),
}


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from src.ai import own_machines as om
    from src.ui import scorecard_model_run as smr
    if name == "letter_online":
        box, _send = smr.make_letter_box(None, smr.letter_line(None, "Claude", 31))
    else:
        line = om.book_line("Claude", 31, 31, 91734, smr.requests_for(31, "standard"))
        box, _keep, _start = smr.make_box(None, 31, 31, ("standard", "online"), line)
    box.show()
    return box, box

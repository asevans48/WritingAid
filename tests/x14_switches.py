"""A pytest plugin for X.14's item 3: run tests with the search's old way
switched in, to see that the app still works that way.

    X14_SWITCH=old_way  HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen \
        venv/bin/python -m pytest -q -p no:cacheprovider -p tests.x14_switches FILES…

``old_way`` sets ``retrieval.OLD_WAY`` True before every test (every moved
call site gathers as before X.4); ``rank_off`` sets ``retrieval.rank.ON``
False (X.4's TF-IDF order, X.6's parts still recorded). Anything else, or
unset, changes nothing. Both are put back after each test. Not a test
file: it is loaded only with ``-p``.
"""

from __future__ import annotations

import os

import pytest


@pytest.fixture(autouse=True)
def _x14_switch():
    which = os.environ.get("X14_SWITCH", "")
    from src.ai import retrieval
    from src.ai.retrieval import rank
    was = (retrieval.OLD_WAY, rank.ON)
    if which == "old_way":
        retrieval.OLD_WAY = True
    elif which == "rank_off":
        rank.ON = False
    yield
    retrieval.OLD_WAY, rank.ON = was

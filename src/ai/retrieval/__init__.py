"""One way in to the search (phase X; piece X.4).

* :mod:`.index`: one index per open project (``for_project``, ``touch``,
  ``adopt``, ``forget``);
* :mod:`.query`: a query made for the task (``build``);
* :mod:`.tasks`: what each task may find and how much (``ROWS``, ``room``);
* :mod:`.gather`: ``find`` and ``provider``;
* :mod:`.found`: what was found (``Item``, ``Found``);
* :mod:`.rank`: the scoring with no model (X.6; ``rank.ON``, its gate);
* :mod:`.meaning`: finding by meaning, the writer's choice (X.7; Off
  until a model is chosen in Settings).

:data:`OLD_WAY` puts every moved call site back on its old way of
gathering (its own index, its own query and size), for X.14's
comparison; False in the app.

No Qt here.
"""

from __future__ import annotations

#: True: every moved call site gathers the way it did before X.4.
#: For comparison only (X.14): it stays False in the app. Kept so the old
#: way can be measured (``scripts/measure_retrieval.py --old-way``) and
#: run (``tests/x14_switches.py``), never as a setting.
OLD_WAY = False

from src.ai.retrieval.found import Found, Item  # noqa: E402
from src.ai.retrieval.gather import Have, chapter_of, find, last, provider  # noqa: E402
from src.ai.retrieval.query import Query, build  # noqa: E402
from src.ai.retrieval import index, tasks  # noqa: E402

__all__ = ["OLD_WAY", "Found", "Item", "Have", "Query", "build", "chapter_of", "find",
           "index", "last", "provider", "tasks"]

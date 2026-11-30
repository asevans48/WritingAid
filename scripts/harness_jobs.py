"""8.1b: the harness's screens for the book check as a job.

No model is built, no thread runs and nothing is written: the Critique tab
is drawn with a stand-in runner holding a sample job's state, inside a
window whose status bar shows the job's line. Drawn, not counted (the
Critique is counted as "critique"; the button only reads Pause or Resume,
Cancel is a link, the status-bar line is not a counted control; rule 13):

* ``book_check_job``: a job running, "Chapter 3 of 12 · about 20 minutes
  left", the button reading Pause, and "📖 Book check · 3 of 12" in the
  status bar;
* ``book_check_waiting``: the model server stopped answering: the reason in
  plain words, Resume, Cancel, and "⚠ Book check waiting for the model
  server".
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREENS: Dict[str, Tuple[str, str]] = {
    "book_check_job": ("page", "The book check running as a job: Pause, the progress row "
                               "and the status-bar line (8.1b)"),
    "book_check_waiting": ("page", "The book check waiting for the model server: the "
                                   "reason, Resume, Cancel and the status-bar line (8.1b)"),
}

_JOBS = {
    "book_check_job": {"id": "j1", "kind": "book_check", "scope": None, "state": "running",
                       "why": "", "done": 2, "total": 12, "current": "The Cellar",
                       "model": "critic"},
    "book_check_waiting": {"id": "j1", "kind": "book_check", "scope": None,
                           "state": "waiting", "done": 6, "total": 12,
                           "why": "The model server stopped answering at chapter 7 of 12",
                           "error": "Couldn't reach the server at http://10.0.0.50:4000/v1",
                           "model": "critic"},
}


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtCore import QObject, pyqtSignal
    from PyQt6.QtWidgets import QMainWindow
    from src.ui import job_queue as jq
    job = dict(_JOBS[name])

    class Stub(QObject):                         # the runner's answers, fixed
        changed = pyqtSignal()

        def job_for(self, scope):
            return job

        def jobs(self):
            return [job]

        def figures(self, j):
            return int(j.get("done") or 0), int(j.get("total") or 0)

        def running_id(self):
            return job["id"] if job["state"] == "running" else None

        def soon(self):
            return False

        def model_note(self, _jid):
            return ""

        def is_running(self, scope):
            return job["state"] == "running"

        def has_open(self):
            return True

        def line(self):
            what = "Book check"
            if job["state"] == "running":
                return f"📖 {what} · 3 of 12", "Sample: click to see the scorecard."
            return (f"⚠ {what} waiting for the model server",
                    f"Sample: {job['why']} (“{job['error']}”). Click to see the scorecard.")

    project = h._sample_project()
    page = h._page("critique", project)
    win = QMainWindow()
    win.setCentralWidget(page)
    runner = Stub(win)
    sc = page.scorecard
    sc.jobs = runner
    sc.show_job()
    if job["state"] == "running":
        sc._run_todo = 12
        sc._show_progress(2, 12, "The Cellar", 2, 600.0)
    line = jq._Line(runner, win)
    win.statusBar().addPermanentWidget(line)
    line.refresh()
    h._show_full(win)
    return win, page

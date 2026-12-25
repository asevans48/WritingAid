"""Dataset Curation's readiness panel (was the Training Studio's widgets).

* :func:`readiness_html` — the dataset's size, quality and readiness for
  each task.
* :class:`ReadinessWorker` — runs :func:`analyze_dataset` off the UI thread.

The loss chart and the training report went with model training, which
moved to a tool of its own (decision 38). All logic lives in
:mod:`src.ai.training_insights`; this module only renders it.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import Sequence

from PyQt6.QtCore import QThread, pyqtSignal

from src.ai.training_insights import DatasetReport, analyze_dataset, tasks_label
from src.ui.ui_kit import PALETTE  # one look (D.8)
from src.ui.seen import word_ink

_STATUS_STYLE = {
    "insufficient": (word_ink('error_ink'), "🛑 Not enough"),
    "workable": (word_ink('warning_ink'), "⚠️ Workable"),
    "good": (word_ink('success_ink'), "✅ Good"),
    "strong": (word_ink('success_ink'), "✅ Strong"),
}


# ── Readiness panel ────────────────────────────────────────


def readiness_html(report: DatasetReport) -> str:
    """Rich-text summary of dataset size, quality and task coverage."""
    color, verdict = _STATUS_STYLE.get(report.readiness, (PALETTE['ink'], ""))
    q = report.quality_score
    q_color = word_ink('success_ink') if q >= 0.8 else word_ink('warning_ink') if q >= 0.6 else word_ink('error_ink')
    rows = []
    for c in report.coverage:
        c_color, c_label = _STATUS_STYLE.get(c.status, (PALETTE['ink'], c.status))
        est = " (est.)" if c.estimated else ""
        need = (f"needs ~{c.shortfall:,} more effective"
                if c.shortfall else "meets recommendation")
        rows.append(
            f"<tr><td><b>{html.escape(c.label)}</b></td>"
            f"<td align='right'>{c.rows:,}{est}</td>"
            f"<td align='right'>{c.effective:,.0f}</td>"
            f"<td align='right'>{c.minimum:,} / {c.recommended:,} / {c.strong:,}</td>"
            f"<td style='color:{c_color}'>{c_label}</td>"
            f"<td style='color:{PALETTE['ink_soft']}'>{need}</td></tr>")
    combo = ""
    if len(report.coverage) > 1:
        combo = (f"<br>Combined target for {html.escape(tasks_label(report.tasks))}: "
                 f"~{report.total_recommended:,} effective examples "
                 f"(each task needs its own coverage).")
    notes = "".join(f"<li>{html.escape(n)}</li>" for n in report.quality_notes)
    notes = f"<ul style='margin:4px 0 0 -20px'>{notes}</ul>" if notes else ""
    copyedit_note = ""
    if "copyedit" in report.tasks:
        copyedit_note = (f"<p style='color:{PALETTE['ink_soft']};font-size:11px'>Copyediting "
                         "examples are rewrite pairs (rephrase / agent / "
                         "writing-chat) whose output keeps ≥75% of the input's "
                         "wording.</p>")
    return (
        f"<p style='margin:0'><b style='color:{color}'>{verdict}</b> for "
        f"<b>{html.escape(tasks_label(report.tasks))}</b> — "
        f"{report.n_rows:,} rows exported, <b>{report.n_unique:,} unique</b>"
        f" ({report.duplicate_rate:.0%} copies), quality score "
        f"<b style='color:{q_color}'>{q:.2f}</b>, ~{report.eval_rows:,} held out "
        f"for validation.{combo}</p>"
        "<table cellspacing='0' cellpadding='3' style='margin-top:6px'>"
        f"<tr style='color:{PALETTE['ink_soft']}'><td>Task</td><td align='right'>Rows</td>"
        "<td align='right'>Effective</td>"
        "<td align='right'>Min / Rec / Strong</td><td>Status</td><td></td></tr>"
        + "".join(rows) + "</table>"
        + copyedit_note + notes
        + f"<p style='color:{word_ink('ink_disabled')};font-size:10px;margin-top:4px'>Effective = "
          "unique rows × quality (ratings, empty/identical/too-short/truncated "
          "outputs). Targets are rules of thumb for LoRA fine-tunes of 1-8B "
          "instruction models.</p>")


class ReadinessWorker(QThread):
    """Runs :func:`analyze_dataset` without blocking the UI."""

    finished_ok = pyqtSignal(object)  # DatasetReport
    failed = pyqtSignal(str)

    def __init__(self, jsonl_path: Path, tasks: Sequence[str], *,
                 max_length_tokens: int = 512, eval_fraction: float = 0.15,
                 parent=None):
        super().__init__(parent)
        self.jsonl_path = jsonl_path
        self.tasks = list(tasks)
        self.max_length_tokens = max_length_tokens
        self.eval_fraction = eval_fraction

    def run(self):  # noqa: D401 — Qt slot
        try:
            self.finished_ok.emit(analyze_dataset(
                self.jsonl_path, self.tasks,
                max_length_tokens=self.max_length_tokens,
                eval_fraction=self.eval_fraction))
        except Exception as e:
            self.failed.emit(str(e))

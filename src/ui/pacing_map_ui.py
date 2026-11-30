"""The pacing map on screen (piece G.5).

* **The strip,** in the Critique's Hook & retention report: the report's
  narrative carries the map's figures as an HTML comment
  (``pacing_map.token``); ``draw`` turns each one into a strip, drawn by
  the app in rich text (one row of cells along the part's minutes, a thin
  row under it shading F.6's flat stretches, the times, a short key), with the app's colours as they are now.
  A saved report is drawn the same way when it is loaded. The cells carry
  no words, so a screen reader reads the list of marks and findings the
  report gives under the strip. One call line in ``GraderWidget``.
* **The limit,** in Prose Profile ▸ Length ▸ Change… (``LimitRow``): a
  number box beside the speaking pace, for a Video series or a Podcast.

Nothing here is stored except the limit, through ``pacing_map.set_limit``.
"""

from __future__ import annotations

import re
from typing import Any, List, Optional, Tuple

from src.data import pacing_map as pm
from src.data import script_marks as sm

SLOTS = 60
_TOKEN = re.compile(r"<!-- pacing-map ([^>]*?) -->")


def _spans(value: str) -> List[Tuple[int, int]]:
    out = []
    for bit in (value or "").split(","):
        a, _, b = bit.partition("-")
        if a.isdigit() and b.isdigit():
            out.append((int(a), int(b)))
    return out


def parse(token_body: str) -> Optional[dict]:
    """The figures of one token ("total=372 limit=45 …") or None."""
    fields = dict(f.split("=", 1) for f in token_body.split() if "=" in f)
    try:
        total = int(fields.get("total", "0"))
    except ValueError:
        return None
    if total <= 0:
        return None
    points = []
    for bit in (fields.get("points") or "").split(","):
        m = re.fullmatch(r"(\d+)([a-z])(?:\+(\d+))?", bit)
        if m:
            points.append((int(m.group(1)), m.group(2), int(m.group(3) or 0)))
    return {"total": total, "limit": int(fields.get("limit", "0") or 0),
            "kind": fields.get("kind", ""), "points": points,
            "still": _spans(fields.get("still", "")), "quiet": _spans(fields.get("quiet", ""))}


def _colours() -> dict:
    from src.ui.ui_kit import PALETTE
    return {"base": PALETTE["surface_hover"], "quiet": PALETTE["border_strong"],
            "still": PALETTE["warning"], "break": PALETTE["ink_faint"],
            "mark": PALETTE["primary"], "ink": PALETTE["ink_soft"]}


def strip_html(fig: dict) -> str:
    """One strip: the cells, the times under it and the key."""
    c = _colours()
    total = fig["total"]
    n = max(10, min(SLOTS, total))              # about a second a cell, at most 60
    step = total / float(n)
    cells, shade = [], []
    for i in range(n):
        a, b = i * step, (i + 1) * step
        colour = c["base"]
        quiet = any(x < b and y > a for x, y in fig["quiet"])
        shade.append(f"<td width='{100.0 / n:.2f}%' bgcolor='{c['quiet'] if quiet else c['base']}' "
                     "style='font-size:4px'>&nbsp;</td>")
        if any(x < b and y > a for x, y in fig["still"]):
            colour = c["still"]
        if any(t < b and t + n_ > a for t, w, n_ in fig["points"] if w == "b" and n_):
            colour = c["break"]
        if any(a <= t < b or (i == n - 1 and t >= b) for t, _w, _n in fig["points"]):
            colour = c["mark"]
        cells.append(f"<td width='{100.0 / n:.2f}%' bgcolor='{colour}' "
                     "style='font-size:11px'>&nbsp;</td>")
    mid = total // 2
    times = (f"<table width='100%' cellspacing='0' cellpadding='0' style='font-size:11px;"
             f"color:{c['ink']}'><tr><td align='left'>{sm.fmt_time(0)}</td>"
             f"<td align='center'>{sm.fmt_time(mid)}</td>"
             f"<td align='right'>{sm.fmt_time(total)}</td></tr></table>")
    what = ("a visual cue" if fig["kind"] == pm.VIDEO else
            "a change of voice, music or sound" if fig["kind"] == pm.PODCAST else "a mark")

    def key(colour: str, words: str) -> str:
        return (f"<span style='background-color:{colour}'>&nbsp;&nbsp;&nbsp;</span>"
                f"&nbsp;{words}")
    keys = [key(c["mark"], what)]
    if any(w == "b" for _t, w, _n in fig["points"]):
        keys.append(key(c["break"], "a break"))
    if fig["still"]:
        keys.append(key(c["still"], f"over {sm.fmt_length(fig['limit'])} with nothing new"))
    if fig["quiet"]:
        keys.append(key(c["quiet"], "under the strip: no question, turn or reveal"))
    return ("<a name='pacing-map'></a>"
            "<table width='100%' cellspacing='0' cellpadding='0' "
            f"style='margin-top:4px'><tr>{''.join(cells)}</tr>"
            + (f"<tr>{''.join(shade)}</tr>" if fig["quiet"] else "") + "</table>"
            + times
            + f"<p style='font-size:11px;color:{c['ink']};margin-top:2px'>"
            + " &nbsp;·&nbsp; ".join(keys) + "</p>")


def draw(html: str) -> str:
    """The report's rendered HTML with each map token drawn as a strip
    (``html`` unchanged when it has none: every other report)."""
    if not html or "<!-- pacing-map " not in html:
        return html
    try:
        def repl(m: "re.Match") -> str:
            fig = parse(m.group(1))
            return strip_html(fig) if fig else ""
        return _TOKEN.sub(repl, html)
    except Exception as e:                              # never break the report
        print(f"[pacing map] not drawn: {e}")
        return html


# ── The limit, in Prose Profile ▸ Length ──────────────────────────────

LIMIT_TIP = ("In the Critique's Hook & Retention report, a stretch longer than this with "
             "{what} is listed on the pacing map. To start: 45 seconds for a video, "
             "3 minutes for a podcast.")


class LimitRow:
    """The pacing map's limit: a number box in the Length row's grid
    (shown with the speaking pace, for a Video series or a Podcast)."""

    def __init__(self, grid: Any, row: int, plain):
        from PyQt6.QtWidgets import QSpinBox
        self.project: Any = None
        self._filling = False
        self.label = plain("Pacing map")
        self.box = QSpinBox()
        self.box.setRange(*pm.LIMIT_RANGE)
        self.box.setSingleStep(pm.LIMIT_STEP)
        self.box.setKeyboardTracking(False)
        self.box.setSuffix(" s")
        self.box.valueChanged.connect(self._changed)
        self.what = plain(soft=True)
        grid.addWidget(self.label, row, 0)
        grid.addWidget(self.box, row, 1)
        grid.addWidget(self.what, row, 2, 1, 3)

    def fill(self, project: Any) -> None:
        self.project = project
        show = pm.applies(project)
        for w in (self.label, self.box, self.what):
            w.setVisible(show)
        if not show:
            return
        self._filling = True
        try:
            self.box.setValue(pm.limit(project))
            what = pm.what_counts(project)
            self.what.setText(f"a finding after this long with {what}")
            self.box.setToolTip(LIMIT_TIP.format(what=what))
        finally:
            self._filling = False

    def _changed(self, value: int) -> None:
        if self._filling or self.project is None:
            return
        try:
            pm.set_limit(self.project, value)
        except Exception as e:                          # never escape a slot
            print(f"[pacing map] could not save the limit: {e}")

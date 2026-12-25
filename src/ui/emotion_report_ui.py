"""The Emotion report on screen (piece C.3): call lines for the Critique.

* **Reports to run** gain an **Emotion** tick box, in the same grid as the
  others (a tick box, not a button), shown for every kind except a true
  story and **unticked to start**. It joins ``report_checkboxes`` only while
  it is ticked, so All, the chat's critique and every run of a project
  that never ticked it are exactly as before; None unticks it like any
  other. The writer's tick is remembered per project
  (``emotion_report.remember_tick``) and comes back when the project opens.
* **The strip** (``draw``): each character's arc in the report is an HTML
  comment in the narrative (``emotion_report.token``), drawn here as one
  row of the chapter's scenes, each cell the beat's emotion and strength.
  The list under it says the same for a screen reader.
* **The Whole manuscript row** (``book_row_html``): once the report is
  ticked, each character's arc across the chapters, the model's kept
  reading where it is current, else the scan (named as one).

The report itself is ``src/ai/emotion_report.py``.
"""

from __future__ import annotations

import html as _html
import re
from typing import Any, List, Optional
from urllib.parse import unquote

from src.ai import emotion_report as er

TIP = ("What each character feels, scene by scene in each {chapter}: the arc, and where a "
       "feeling jumps with nothing to cause it, goes unanswered, is named instead of shown, "
       "stays flat or goes against your notes. Read by the Character model (Settings ▸ "
       "Character); without one, a scan. Off to start: tick it to add it to the Critique. "
       "Your tick is remembered for this project.")
_TOKEN = re.compile(r"<!-- " + er.TOKEN + r" ([^>]*?) -->")


def _alive(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is not None and not sip.isdeleted(obj)
    except Exception:
        return obj is not None


def add_box(grader: Any, grid: Any) -> None:
    """One call line in ``GraderWidget``: the box, hidden and unticked."""
    try:
        from PyQt6.QtWidgets import QCheckBox
        box = QCheckBox("Emotion")
        box.setChecked(False)
        box.setVisible(False)
        grid.addWidget(box, 4, 0)
        grader.emotion_box = box
        grader._emotion_grid = grid
        box.toggled.connect(lambda on, g=grader: _toggled(g, on))
    except Exception as e:
        print(f"[emotion] box not added: {e}")


def _place(grader: Any) -> None:
    """After the visible boxes, so it never sits on top of another."""
    grid, box = getattr(grader, "_emotion_grid", None), getattr(grader, "emotion_box", None)
    if grid is None or box is None:
        return
    n = 10 + sum(1 for name in ("hook_box", "claims_box")
                 if getattr(grader, name, None) is not None
                 and not getattr(grader, name).isHidden())
    grid.removeWidget(box)
    grid.addWidget(box, n // 3, n % 3)


def _sync(grader: Any) -> None:
    """In ``report_checkboxes`` only while ticked."""
    if not _alive(grader):
        return
    box = getattr(grader, "emotion_box", None)
    boxes = getattr(grader, "report_checkboxes", None)
    if box is None or boxes is None or not _alive(box):
        return
    if box.isChecked() and not box.isHidden():
        boxes[er.KIND] = box
    else:
        boxes.pop(er.KIND, None)


def _toggled(grader: Any, on: bool) -> None:
    try:
        if getattr(grader, "_emotion_following", False) or not _alive(grader):
            return
        if on:
            _sync(grader)
        else:
            # None unticks every box while it walks the list: take this one
            # out after that walk, never during it.
            from src.ui.soon import soon
            soon(lambda: _sync(grader), grader)
        er.remember_tick(getattr(grader, "project", None), on)
    except Exception as e:                     # never let it escape a Qt slot
        print(f"[emotion] tick not kept: {e}")


def follow(grader: Any) -> None:
    """Show the box for the project (not a true story) with its remembered
    tick; list it only while ticked."""
    try:
        box = getattr(grader, "emotion_box", None)
        if box is None or getattr(grader, "report_checkboxes", None) is None:
            return
        project = getattr(grader, "project", None)
        on = er.offered(project)
        grader._emotion_following = True
        try:
            box.setVisible(on)
            box.setChecked(on and er.ticked(project))
        finally:
            grader._emotion_following = False
        if on:
            from src.models import project_kind as pk
            box.setToolTip(TIP.format(chapter=pk.word(project, "chapter")))
        _place(grader)
        _sync(grader)
    except Exception as e:
        print(f"[emotion] box not set: {e}")


# ── The strip ──────────────────────────────────────────────────────────

def _e(text: Any) -> str:
    return _html.escape(str(text or ""), quote=False)


def parse(body: str) -> Optional[dict]:
    fields = dict(f.split("=", 1) for f in (body or "").split() if "=" in f)
    try:
        n = int(fields.get("n", "0"))
    except ValueError:
        return None
    if n <= 0:
        return None
    cells = {}
    for bit in (fields.get("cells") or "").split(","):
        scene, _, rest = bit.partition(":")
        emotion, _, strength = rest.partition(":")
        if scene.isdigit():
            cells[int(scene)] = (unquote(emotion), int(strength) if strength.isdigit() else None)
    return {"n": n, "cells": cells}


def strip_html(fig: dict) -> str:
    """One row of the chapter's scenes: the beat's emotion and strength in
    its cell, deeper for a stronger feeling; an empty cell where the
    character is not read."""
    from src.ui import seen, theme
    from src.ui.ui_kit import PALETTE
    n = min(fig["n"], 30)
    out = []
    for i in range(1, n + 1):
        got = fig["cells"].get(i)
        if got is None:
            out.append(f"<td width='{100.0 / n:.1f}%' bgcolor='{PALETTE['surface_hover']}' "
                       f"style='font-size:11px;color:{seen.read('ink_soft', 'surface_hover')}'>{i}</td>")
            continue
        emotion, strength = got
        strong = strength is not None and strength >= 3
        colour = PALETTE["primary_border"] if strong else PALETTE["primary_tint"]
        ink = PALETTE["primary_ink"]
        if strong and theme.is_nocturne():               # white on the violet of a button (LF.20)
            colour, ink = theme.color("primary-fill"), theme.color("on-primary")
        words = _e(emotion) + (f" {strength}" if strength is not None else "")
        weight = "bold" if strength is not None and strength >= 4 else "normal"
        out.append(f"<td width='{100.0 / n:.1f}%' bgcolor='{colour}' style='font-size:11px;"
                   f"color:{ink};font-weight:{weight}'>{i}<br>{words}</td>")
    return ("<table width='100%' cellspacing='1' cellpadding='3' style='margin:2px 0 4px'>"
            f"<tr>{''.join(out)}</tr></table>")


def draw(html: str) -> str:
    """The report's rendered HTML with each arc token drawn as a strip
    (``html`` unchanged when it has none: every other report)."""
    if not html or f"<!-- {er.TOKEN} " not in html:
        return html
    try:
        def repl(m: "re.Match") -> str:
            fig = parse(m.group(1))
            return strip_html(fig) if fig else ""
        return _TOKEN.sub(repl, html)
    except Exception as e:                        # never let a report fail to show
        print(f"[emotion] strip not drawn: {e}")
        return html


# ── The Whole manuscript row ───────────────────────────────────────────

def book_row_html(issues: Any) -> str:
    """Each character's arc across the chapters ("" until the report is
    ticked for the project, so a Critique is as before)."""
    try:
        project, scope = getattr(issues, "sweep_where", (None, None))
        if project is None or not er.offered(project) or not er.ticked(project):
            return ""
        arcs = er.book_arcs(project, scope)
        from src.models import project_kind as pk
        from src.ui.ui_kit import PALETTE
        chapters = pk.word(project, "chapter", True)
        book = pk.word(project, "book")
        if not arcs:
            return (f"<p style='color:{PALETTE['ink_soft']}'><b>Emotion across the "
                    f"{_e(book)}:</b> no feelings read yet. Run the Critique with Emotion "
                    "ticked.</p>")
        scanned = any(e["by"] == "scan" for rows in arcs.values() for e in rows)
        out: List[str] = [
            f"<div style='margin-top:10px; font-weight:bold; color:{PALETTE['ink']}'>"
            f"Emotion across the {_e(book)}</div>",
            f"<div style='color:{PALETTE['ink_faint']}'>Each character's feelings, "
            f"{_e(chapters)} in order, scene by scene; from the Emotion report"
            + (" (marked “scan” where no model has read it: a scan, a model reads this "
               "better)" if scanned else "") + ".</div><ul style='margin-top:2px'>"]
        from src.ai import character_prompts as cp
        for name, rows in arcs.items():
            bits = []
            for row in rows:
                link = issues._link("chapter", row["chapter_id"])
                tag = " <i>scan</i>" if row["by"] == "scan" else ""
                bits.append(f"<a href='{link}'>{_e(row['number'])}</a>: "
                            f"{_e(cp.arc_line(row['beats']))}{tag}")
            out.append(f"<li><b>{_e(name)}</b>: " + " · ".join(bits) + "</li>")
        out.append("</ul>")
        return "".join(out)
    except Exception as e:
        print(f"[emotion] the book's arcs not shown: {e}")
        return ""

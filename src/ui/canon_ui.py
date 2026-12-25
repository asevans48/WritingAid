"""One canon across formats and the spoiler guard, on screen (piece G.12).

Where a part's findings already show (Revise ▸ Critique, the scorecard's
row for the part, under Continuity), a hybrid project's part gains one
block, **Across formats**: notes, never counted.

* **The model's notes** (``canon_across``): a contradiction with a fact of
  another manuscript, "In “The Pier” (Night Shift): “…”. …", with **Show in
  chapter** (here), **Open “The Pier” (Night Shift)** (there) and **Right** ·
  **Not right** (M.2, per model: ``model:contradiction|<model>``).
* **What differs from its source** (no model, ``canon_across.pair_notes``):
  a number, date, season, time of day or name, with both places and Right ·
  Not right (``across:pair``).
* **The spoiler guard** (``spoiler_guard``): "Gives away …", with **Meant** ·
  **Fix** · **Not a spoiler**; or, with no dates, what it needs.

Not right, Meant and Not a spoiler are remembered (the store Not a problem
uses), listed under the notes with "take that back". A project of one
manuscript, or of one kind with no Adapted from links, sees nothing.
"""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional

from src.ui.kind_html import mine
from src.ui.ui_kit import PALETTE, STAGE_COLOURS
from src.ui.seen import word_ink

STORY_CHECKS = ("continuity", "character_disconnects")
MAX_SHOWN = 12


def _e(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _project(issues: Any) -> Any:
    from src.ui import plan_section
    return plan_section._project(issues)


def _state(issues: Any) -> Dict[str, Any]:
    return issues.__dict__.setdefault("_g12", {"said": {}})


def _check_of(note: Dict[str, Any]) -> str:
    return note.get("check", "")


# ── What there is to show ──────────────────────────────────────────────

def notes(project: Any, ch: Any, text: Optional[str] = None) -> List[Dict[str, Any]]:
    """Every note for the part ``ch`` (a ``ChapterReport``), as dicts:
    {"key", "check", "kind" (model | pair | spoiler), "quote", "start",
    "reason", "other": (scope, chapter id, words) or None, "scope"}."""
    from src.ai import canon_across, spoiler_guard
    from src.data import answer_scores as sc
    out: List[Dict[str, Any]] = []
    cid = getattr(ch, "chapter_id", "")
    scope = getattr(ch, "scope", None)
    for name in STORY_CHECKS:
        r = (getattr(ch, "results", None) or {}).get(name)
        for item in (getattr(r, "notes", None) or []):
            other = item.other or {}
            model = str(other.get("model", "") or "")
            out.append({"key": item.key, "kind": "model",
                        "check": sc.model_check(canon_across.NOTE, model) if model else "",
                        "model": model, "quote": item.text, "start": item.start,
                        "reason": item.reason, "scope": scope,
                        "other": (other.get("scope"), other.get("chapter", ""),
                                  other.get("quote", ""))})
    for n in canon_across.pair_notes(project, cid, text):
        try:
            s_scope, _c = project.find_chapter_with_scope(n.source_id)
        except Exception:
            s_scope = None
        out.append({"key": n.key, "kind": "pair", "check": canon_across.PAIR_CHECK,
                    "quote": n.quote, "start": n.start, "reason": n.message, "scope": scope,
                    "other": (s_scope, n.source_id, n.other)})
    for s in spoiler_guard.notes_for(project, cid, text):
        out.append({"key": s.key, "kind": "spoiler", "check": spoiler_guard.CHECK,
                    "quote": s.quote, "start": s.start, "reason": s.message, "scope": scope,
                    "other": (s.fact.get("scope"), s.told_in, s.fact.get("quote", ""))})
    return out


# ── The block ──────────────────────────────────────────────────────────

def notes_html(issues: Any, ch: Any, text: Optional[str] = None) -> str:
    """The Across formats block for a part's row ("" when there is nothing,
    or in a project where one canon doesn't apply)."""
    try:
        from src.ai import readiness as rd
        if getattr(ch, "chapter_id", None) in (rd.BOOK_ROW, rd.OPENING_ROW, None, ""):
            return ""
        project = _project(issues)
        from src.ai import canon_across, spoiler_guard
        if not canon_across.applies(project):
            return ""
        found = notes(project, ch, text)
        need = spoiler_guard.needs(project)
        return _html(issues, project, ch, found, need)
    except Exception as e:                          # never break the list for this
        print(f"[canon] could not show the notes: {e}")
        return ""


def _html(issues: Any, project: Any, ch: Any, found: List[Dict[str, Any]], need: str) -> str:
    from src.data import readiness_state as rs
    dismissed = rs.dismissed_keys(project)
    live = [n for n in found if n["key"] not in dismissed]
    answered = [n for n in found if n["key"] in dismissed]
    if not live and not answered and not need:
        return ""
    colour = word_ink(STAGE_COLOURS.get("scene", PALETTE["ink"]), "card")
    summary = (f"{len(live)} note{'s' if len(live) != 1 else ''}, not counted" if live
               else "nothing told differently")
    from src.ai import canon_across
    scope = getattr(ch, "scope", None)
    if canon_across.earlier_only(project, scope):      # G.16: a later book of a series
        from src.data import book_order
        books = book_order.word(project, scope, plural=True)
        head = f"Across the {books}"
        about = (f"This part read against the earlier {books}' facts: the model's "
                 f"contradictions with what an earlier {book_order.word(project, scope)} "
                 "told. Notes until your answers show four in five are right.")
    else:
        head = "Across formats"
        about = ("This part read against the project's other formats: what differs from a "
                 "part it is adapted from, the model's contradictions with what another "
                 "format tells, and what it gives away before its time. Notes until your "
                 "answers show four in five are right.")
    out = [f"<div style='margin-top:10px'><span style='color:{colour}; font-weight:bold'>"
           f"Scene › {_e(head)}</span> <span style='color:{PALETTE['ink_soft']}'>— "
           f"{_e(summary)}</span></div>",
           f"<div style='color:{PALETTE['ink_faint']}'>{_e(about)}</div>"]
    if live:
        out.append("<ol style='margin-top:4px'>")
        for n in live[:MAX_SHOWN]:
            out.append("<li style='margin-bottom:6px'>" + _note_html(issues, project, n)
                       + "</li>")
        out.append("</ol>")
        if len(live) > MAX_SHOWN:
            out.append(f"<div style='color:{PALETTE['ink_faint']}'>…and "
                       f"{len(live) - MAX_SHOWN} more.</div>")
        models = sorted({n.get("model", "") for n in live if n["kind"] == "model"} - {""})
        if models:
            from src.ai import canon_across
            from src.data import answer_scores as sc
            for m in models:
                line = sc.model_line(project, canon_across.NOTE, m)
                if line:
                    out.append(f"<div style='color:{PALETTE['ink_faint']}'>{_e(line)}</div>")
    if need:
        out.append(f"<div style='color:{PALETTE['ink_faint']}'>{_e(need)}</div>")
    if answered:
        rows = "".join(
            f"<div style='margin-left:12px'>“{mine(_e(n['quote'][:100]))}” · "
            f"<a href='{issues._link('canon-answer', ('unsay', n))}'>take that back</a></div>"
            for n in answered[:MAX_SHOWN])
        out.append(f"<div style='color:{PALETTE['ink_faint']}; margin-top:4px'>You answered "
                   f"these (not a spoiler, not right, or meant); they are not shown:{rows}</div>")
    return "".join(out)


def _note_html(issues: Any, project: Any, n: Dict[str, Any]) -> str:
    cid = issues._chapter.chapter_id if getattr(issues, "_chapter", None) else ""
    bits = [f"<a href='{issues._link('canon-show', (cid, n['quote'], n['start']))}'>"
            f"<b>{mine(_e(n['quote'][:200]))}</b></a>"]
    who = {"model": "the model", "pair": "no model", "spoiler": "the spoiler guard"}[n["kind"]]
    bits.append(f" <span style='color:{PALETTE['ink_faint']}'>{_e(who)}</span>")
    bits.append(f"<br><span style='color:{PALETTE['ink_soft']}'>{mine(_e(n['reason']))}</span>")
    links = [f"<a href='{issues._link('canon-show', (cid, n['quote'], n['start']))}'>"
             "Show in chapter</a>"]
    other = n.get("other")
    if other and other[1]:
        from src.ai import canon_across
        name = canon_across.part_name(project, other[1])
        links.append(f"<a href='{issues._link('canon-open', other)}'>Open "
                     f"{mine(_e(name))}</a>")
    said = _state(issues)["said"].get(n["key"])
    if said:
        links.append(f"<span style='color:{PALETTE['ink_faint']}'>you said "
                     f"{_e(said)}</span>")
    elif n["kind"] == "spoiler":
        links += [f"<a href='{issues._link('canon-answer', (w, n))}' title='{_e(tip)}'>{_e(label)}"
                  "</a>" for w, label, tip in (
                      ("meant", "Meant", "Meant: you mean to tell it here; counted as right"),
                      ("fix", "Fix", "Fix: show it in the chapter to change it; counted as "
                                     "right"),
                      ("notspoiler", "Not a spoiler", "Not a spoiler: it gives nothing away; "
                                                      "counted as not right"))]
    elif _check_of(n):
        links += [f"<a href='{issues._link('canon-answer', ('right', n))}' title='Right: count "
                  "it as right for this check'>Right</a>",
                  f"<a href='{issues._link('canon-answer', ('wrong', n))}' title='Not right: "
                  "count it as wrong for this check, and leave it'>Not right</a>"]
    bits.append("<br>" + " · ".join(links))
    return "".join(bits)


# ── Links ──────────────────────────────────────────────────────────────

def _scorecard(issues: Any) -> Any:
    w = issues
    while w is not None:
        if getattr(w, "issues", None) is issues:
            return w
        try:
            w = w.parent()
        except Exception:
            return None
    return None


def open_other(issues: Any, scope: Any, chapter_id: str, quote: str) -> None:
    """Open the other part in Write (switching manuscripts), at the words."""
    sc = _scorecard(issues)
    if sc is not None:
        from src.ui import release_calendar_ui
        if not release_calendar_ui.open_part(sc, scope, chapter_id):
            return
    issues.show_requested.emit(chapter_id, quote or "", 0)


def answer(issues: Any, what: str, n: Dict[str, Any]) -> bool:
    """Count and (for Not right, Meant, Not a spoiler) remember an answer."""
    import time
    from src.ai import intentional
    from src.data import check_outcomes as co
    project = _project(issues)
    if project is None:
        return False
    key, check = n["key"], _check_of(n)
    from src.models import project_kind as pk
    kind = co.family(pk.kind_of(project, n.get("scope")))     # the note's manuscript (None: main)
    if what == "unsay":
        ok, _rule = intentional.unmark(project, key)
        return ok
    remember = {"wrong": intentional.NOT_A_PROBLEM, "notspoiler": intentional.NOT_A_PROBLEM,
                "meant": intentional.INTENDED}.get(what)
    if remember:
        entry = {"text": n["quote"][:200], "reason": n["reason"][:300],
                 "label": "Across formats", "chapter": "", "at": time.strftime("%Y-%m-%d"),
                 "as": remember}
        if not intentional.store(project, key, entry, check, count=False):
            return False
    right = what in ("right", "fix", "meant")
    if check:
        co.record(project, check, co.ACCEPTED if right else co.NOT_A_PROBLEM, kind=kind)
    if what in ("right", "fix"):
        _state(issues)["said"][key] = "right" if what == "right" else "fix"
    return True


def on_link(issues: Any, kind: str, item: Any) -> None:
    try:
        if kind == "canon-show":
            cid, quote, start = item
            issues.show_requested.emit(cid, quote, int(start or 0))
        elif kind == "canon-open":
            scope, cid, quote = item
            open_other(issues, scope, cid, quote)
        elif kind == "canon-answer":
            what, n = item
            if answer(issues, what, n) and what == "fix":
                cid = issues._chapter.chapter_id if getattr(issues, "_chapter", None) else ""
                issues.show_requested.emit(cid, n["quote"], int(n.get("start") or 0))
            shown = getattr(issues, "_shown", None)
            if shown:
                issues.show_chapter(*shown)
    except Exception as e:                          # never let it escape a Qt slot
        print(f"[canon] {kind}: {e}")


# ── The style sheet: the other formats' facts ──────────────────────────

def sheet_html(issues: Any) -> str:
    """Under the style sheet (from the Whole manuscript row): the facts the
    project's other manuscripts recorded, by manuscript, each with where it
    came from (they are reworded or removed from their own manuscript)."""
    try:
        project = _project(issues)
        from src.ai import canon_across
        if not canon_across.applies(project):
            return ""
        report = getattr(_scorecard(issues), "report", None)
        if report is not None:
            scope = getattr(report, "scope", None)
        else:                                       # the sheet's own manuscript
            first = next(iter(getattr(issues, "style_sheet", None) or []), {})
            scope = project.find_chapter_with_scope(first.get("chapter_id", ""))[0] \
                if first else None
        facts = canon_across.other_facts(project, scope)
        if not facts:
            return ""
        words = canon_across.against_words(project, scope)        # G.16: "the earlier books"
        out = [f"<div style='margin-top:14px; font-weight:bold; color:{PALETTE['ink']}'>"
               f"From {_e(words)}</div>",
               f"<div style='color:{PALETTE['ink_faint']}'>Each part here is also read "
               "against these. Reword or remove one in its own manuscript's style "
               "sheet.</div>"]
        by: Dict[str, List[Dict[str, Any]]] = {}
        for f in facts:
            by.setdefault(f.get("manuscript", ""), []).append(f)
        for manuscript, group in by.items():
            out.append(f"<div style='margin-top:8px; font-weight:bold; "
                       f"color:{PALETTE['ink_soft']}'>{mine(_e(manuscript))}</div>")
            for f in group[:60]:
                out.append(f"<div style='margin-left:12px'>{mine(_e(f.get('subject', '')))}: "
                           f"{mine(_e(f.get('fact', '')))} <span style='color:"
                           f"{PALETTE['ink_faint']}'>· {mine(_e(f.get('chapter', '')))} · "
                           f"“{mine(_e(f.get('quote', '')))}”</span></div>")
        return "".join(out)
    except Exception as e:
        print(f"[canon] could not show the other formats' facts: {e}")
        return ""

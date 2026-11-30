"""Check against the facts' card in Details (piece C.14), drawn inside C.1's
card (``tests_cards.card_html``): the same heading, notice, Try again and Go
to as every other test (T4).

* What it read against: "Against 4 facts from the chapters before this one
  and the page of Mara." (the kind's word).
* **From the book check** (a current Continuity reading of this chapter):
  its findings in these words with Go to, "from the book check", no call.
* **With a model** (prompt 16): each AGAINST with the passage's words (Go
  to), what differs, and the fact with its own words (**Go to** opens the
  chapter it is in); Right · Not right · **Meant** (the story changed it),
  as the model's note. NEW lines under "This passage establishes", not
  written to the style sheet.
* **Without a model**: **Differs from their page** (the scan's note, Right ·
  Not right · Meant, counted under "scan") and **Touches a fact: check it**
  (each sentence beside the fact and its words), each only at two in five
  (T6); what a model adds (T5); the scans' figures.
* With no facts recorded, the line saying where they come from.
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.ai import character_tests as ct
from src.ai import facts_check as fc
from src.ai import prompts_facts as pf

LINKS = frozenset({"factgo"})
NOT_WRITTEN = ("not written to the style sheet: the book check does that when it reads the "
               "{chapter}")


def _tc():
    from src.ui import tests_cards
    return tests_cards


def _ce(panel: Any) -> Any:
    return _tc()._ce(panel)


def _project(panel: Any) -> Any:
    ce = _ce(panel)
    return getattr(ce, "project", None) if ce is not None else None


def _fact(res: Dict[str, Any], fi: Any) -> Dict[str, Any]:
    facts = res.get("facts") or []
    return facts[fi] if isinstance(fi, int) and 0 <= fi < len(facts) else {}


def _fact_html(res: Dict[str, Any], fi: Any) -> str:
    """The fact, where it was established, and its own words with Go to."""
    tc = _tc()
    e, faint = tc._e, tc._faint
    f = _fact(res, fi)
    if not f:
        return ""
    out = e(f.get("text", "")) + faint(e(f" ({f.get('label') or ''})")) if f.get("label") \
        else e(f.get("text", ""))
    quote = f.get("quote") or ""
    if quote and not f.get("page"):
        out += (f" “{e(cp_clip(quote))}” "
                + tc._small_link(f"factgo:{res['_id']}:{fi}", "Go to",
                                 "Open where this was established and select its words"))
    return out


def cp_clip(text: str, n: int = 90) -> str:
    from src.ai import character_prompts as cp
    return cp._clip(text, n)


def _meant(panel: Any, res: Dict[str, Any], note: str) -> str:
    """Right · Not right · Meant (the story changed it)."""
    tc = _tc()
    links = tc._scored(panel, res, note)
    if panel._tests_said.get((res["_id"], note)) in ("right", "wrong", "meant"):
        return links
    return links.replace("</span>", " · " + tc._small_link(
        f"score:{res['_id']}:{note}:meant", "Meant",
        "Meant: the story changed it on purpose") + "</span>", 1)


def _against_line(panel: Any, res: Dict[str, Any]) -> str:
    """"Against 4 facts from the chapters before this one and the page of
    Mara."."""
    facts = res.get("facts") or []
    n = sum(1 for f in facts if not f.get("page"))
    pages = list(dict.fromkeys(f.get("subject", "") for f in facts if f.get("page")))
    word = fc.chapter_word(_project(panel))
    bits = []
    if n:
        bits.append(f"{n} fact{'s' if n != 1 else ''} from the {word}s before this one")
    if pages:
        bits.append(f"the page{'s' if len(pages) != 1 else ''} of " + ", ".join(pages))
    if not bits:
        return f"Nothing to read it against yet: no facts from earlier {word}s, no page."
    return "Against " + " and ".join(bits) + "."


def _book_lines(panel: Any, res: Dict[str, Any], book: Dict[str, Any], items: List[Dict[str, Any]],
                offset: int) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    who = book.get("short") or book.get("model") or "the book check"
    out = [faint(e(f"From the book check ({who}), with no new reading:"))]
    if not items:
        out.append(e("The book check found nothing here that goes against the facts."))
    for i, it in enumerate(items):
        out.append(tc._go(res, f"{offset + i}:q", it.get("quote", ""))
                   + (f" — {e(it['reason'])}" if it.get("reason") else ""))
    if items:
        out.append(faint("Answer these in the Critique (Continuity)."))
    return out


def lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    project = _project(panel)
    word = fc.chapter_word(project)
    items = res.get("items") or []
    by = res.get("by")
    out = [faint(e(_against_line(panel, res)))]
    if res.get("none_facts"):
        out.append(e(fc.NO_FACTS.format(chapter=word)))
    if by == ct.MODEL and not res.get("from_book_check"):
        ce = _ce(panel)
        chapter = getattr(ce, "chapter", None) if ce is not None else None
        if chapter is not None and getattr(chapter, "id", "") == res.get("chapter_id"):
            try:
                if fc.is_stale(project, res, chapter, ce.editor.toPlainText()):
                    out.append(faint("The facts or the pages have changed since this was "
                                     "read."))
            except Exception as ex:
                print(f"[facts] {ex}")
    if res.get("from_book_check"):
        book = {"model": res.get("model"), "short": res.get("short")}
        out += _book_lines(panel, res, book, [it for it in items if it.get("field") == "book"],
                           0)
        return out
    if by == ct.MODEL:
        against = [(i, it) for i, it in enumerate(items) if it.get("field") == "against"]
        if not against:
            out.append(e("Nothing here goes against the facts given."))
        for i, it in against:
            out.append("<b>Goes against</b>: " + tc._go(res, f"{i}:q", it.get("quote", ""))
                       + (f" — {e(it['what'])}" if it.get("what") else "")
                       + faint(" (the model's note)") + _meant(panel, res, f"a{i}"))
            out.append("&nbsp;&nbsp;" + faint("the fact: ") + _fact_html(res, it.get("fi")))
        new = [(i, it) for i, it in enumerate(items) if it.get("field") == "new"]
        if new:
            out.append(faint("This passage establishes (" + e(NOT_WRITTEN.format(chapter=word))
                             + "):"))
            for i, it in new:
                line = f"&nbsp;&nbsp;{e(it.get('subject', ''))}: {e(it.get('fact', ''))}"
                if it.get("quote"):
                    line += " " + tc._go(res, f"{i}:q", it["quote"])
                out.append(line)
        if res.get("unmatched"):
            k = res["unmatched"]
            out.append(faint(f"{k} dropped: not one of the facts listed"))
        return out
    # Without a model: the scans, and the book check's findings when current.
    pages = [(i, it) for i, it in enumerate(items) if it.get("field") == "page"]
    touches = [(i, it) for i, it in enumerate(items) if it.get("field") == "touch"]
    if res.get("page") == "on":
        if pages:
            out.append(faint("Differs from their page:"))
        for i, it in pages:
            out.append(tc._go(res, f"{i}:q", it.get("quote", "")) + " — "
                       + e(fc.differs_line(it)) + _meant(panel, res, f"p{i}"))
        if not pages and res.get("pages"):
            out.append(faint("No colour or number here differs from "
                             + ", ".join(e(n) for n in res["pages"]) + "'s page."))
    if res.get("touch") == "on" and not res.get("none_facts"):
        if touches:
            out.append(faint("Touches a fact: check it (it finds where to look; it does not "
                             "say the two differ):"))
        for i, it in touches:
            out.append(tc._go(res, f"{i}:q", it.get("quote", "")))
            out.append("&nbsp;&nbsp;" + faint("beside: ") + _fact_html(res, it.get("fi")))
        if res.get("more_touches"):
            k = res["more_touches"]
            out.append(faint(f"{k} more sentence{'s' if k != 1 else ''} touch a fact."))
        if not touches:
            out.append(faint("No sentence here touches a recorded fact."))
    book = res.get("book")
    if book:
        first = next((i for i, it in enumerate(items) if it.get("field") == "book"), len(items))
        out += _book_lines(panel, res, book, [it for it in items if it.get("field") == "book"],
                           first)
    out.append(faint(e(fc.SCAN_CANNOT)))
    if by == ct.SCAN:
        out.append(faint(e(ct.SCAN_LINE + f" (on the marked passages, {res.get('figure', '')})")))
    for on, what, figure in ((res.get("touch"), "Touches a fact", pf.touch_scan_figure()),
                             (res.get("page"), "Differs from their page", pf.page_scan_figure())):
        if on == "off":
            out.append(faint(e(fc.NOT_SHOWN.format(what=what, figure=figure))))
    return out


# ── Go to a fact's own words ───────────────────────────────────────────

def on_link(panel: Any, what: str, parts: List[str], res: Dict[str, Any]) -> None:
    """``factgo:<card>:<fact>``: open where the fact was established."""
    if what != "factgo":
        return
    try:
        fi = int(parts[2]) if len(parts) > 2 else -1
    except ValueError:
        fi = -1
    open_fact(panel, res, fi)


def _select(ce: Any, quote: str, start: int = -1) -> bool:
    from src.ai import character_prompts as cp
    from PyQt6.QtGui import QTextCursor
    from src.ai.passage_critique import py_to_qt_index
    text = ce.editor.toPlainText()
    where = None
    if 0 <= start < len(text):
        got = cp.find_quote(text[start:start + len(quote) + 20], quote)
        if got is not None:
            where = (start + got[0], start + got[1])
    if where is None:
        where = cp.find_quote(text, quote)
    if where is None:
        return False
    cursor = QTextCursor(ce.editor.document())
    cursor.setPosition(py_to_qt_index(text, where[0]))
    cursor.setPosition(py_to_qt_index(text, where[1]), QTextCursor.MoveMode.KeepAnchor)
    ce.editor.setTextCursor(cursor)
    ce.editor.ensureCursorVisible()
    ce.editor.setFocus()
    return True


def open_fact(panel: Any, res: Dict[str, Any], fi: int) -> bool:
    """Show the fact's own words: in the open chapter, selected; in another,
    that chapter opened in Write (switching manuscripts) and the words
    selected. Nothing in the text changes."""
    tc = _tc()
    f = _fact(res, fi)
    ce = _ce(panel)
    if not f or ce is None or f.get("page") or not f.get("quote"):
        return False
    cid = f.get("chapter_id") or ""
    if cid and cid == getattr(getattr(ce, "chapter", None), "id", None):
        if _select(ce, f["quote"], f.get("start", -1)):
            return True
    opened = _open_chapter(ce, cid)
    if opened is not None and _select(opened, f["quote"], f.get("start", -1)):
        return True
    if opened is None:
        panel._tests_said[(res["_id"], "status")] = (
            f"Open {f.get('label') or 'that chapter'} to see it: “{cp_clip(f['quote'], 60)}”.")
    else:
        panel._tests_said[(res["_id"], "status")] = "Those words are no longer in the text."
    if tc._alive(panel):
        tc.draw(panel)
    return False


def _open_chapter(ce: Any, chapter_id: str) -> Any:
    """Open ``chapter_id`` in Write (the window's own manuscript tree) and
    return its chapter editor; None when it could not be opened here."""
    if not chapter_id:
        return None
    try:
        project = ce.project
        scope, ch = project.find_chapter_with_scope(chapter_id)
        if ch is None:
            return None
        win = ce.window()
        me = getattr(win, "manuscript_editor", None)
        tree = getattr(me, "manuscript_tree", None)
        if tree is None or not tree.open_chapter(scope, chapter_id):
            return None
        try:
            from src.ui import screen_groups
            screen_groups.show(win, me)
        except Exception:
            pass
        now = getattr(me, "current_chapter_editor", None)
        if now is not None and getattr(getattr(now, "chapter", None), "id", None) == chapter_id:
            return now
    except Exception as e:
        print(f"[facts] {e}")
    return None


# C.18 (Setups and payoffs) opens another chapter the same way: no second copy.
open_chapter = _open_chapter
select_words = _select

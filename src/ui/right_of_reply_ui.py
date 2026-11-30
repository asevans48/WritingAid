"""Right of reply on screen: the Claims report's third view (piece G.10).

Revise ▸ Critique, the **Claims** tab: **View: Claims · Quotes · Right of
reply** (links; G.9's line gains one). Right of reply lists, in the same
place, each allegation against a named person in the open manuscript
(``right_of_reply.allegations``), with "asked 12 Nov, no reply" or "not
asked" beside it from the person's page (People ▸ Asked for comment); the
"not asked" ones first. A note, not a flag.

Where the person's request is ticked **Say so in the article**, the
sentence for the text is offered under the allegation, with **Insert after
this sentence**: it goes in through the editor's own path (one edit,
Ctrl+Z takes it out), opening the part in Write first; only if the
sentence is still there as it was. Once in the text it says so and is no
longer offered. The app inserts nothing by itself.

Built from the text when shown (the open chapter as it is in the editor);
nothing is kept in the critique history. Only a true story has a Claims
tab, so a Novel never sees it.
"""

from __future__ import annotations

import html
from typing import Any, List
from urllib.parse import quote as _q

from src.ui.ui_kit import PALETTE

VIEW = "_claims_view"
ITEMS = "_reply_items"
TOOL = "Right of reply"


def _w(project: Any, key: str, capital: bool = False) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, key, capital=capital)
    except Exception:
        return key


def _goto(a: Any) -> str:
    return (f"<a href='wa-goto:{_q(a.chapter_id, safe='')}?q={_q(a.passage[:300], safe='')}' "
            f"title='Go to it in Write'>↗</a>")


def _shown(words: str) -> str:
    w = " ".join(words.split())
    return w if len(w) <= 260 else w[:257].rsplit(" ", 1)[0] + " …"


def _entry_html(project: Any, a: Any, i: int) -> str:
    esc = html.escape
    faint = PALETTE["ink_faint"]
    people = _w(project, "characters", capital=True)
    bits: List[str] = [f"“{esc(_shown(a.sentence))}” {_goto(a)}"]
    if a.person:
        who = f"{esc(a.person)} ({esc(people)})"
    elif a.named:
        who = (f"{esc(a.named)}, not on {esc(people)} (add them on Story ▸ {esc(people)} to "
               "note a request for comment)")
    else:
        who = "a named person"
    colour = PALETTE["ink_soft"] if not a.asked else faint
    bits.append(f"<br><span style='color:{faint}; font-size:12px;'>{esc(a.chapter)} · "
                f"Against: {who} · </span><span style='color:{colour}; font-size:12px; "
                f"font-weight:{600 if not a.asked else 400};'>{esc(a.state.capitalize())}"
                "</span>")
    if a.offer:
        if a.offered_in:
            bits.append(f"<br><span style='color:{faint}; font-size:12px;'>In the "
                        f"{esc(_w(project, 'chapter'))}: “{esc(a.offer)}”</span>")
        else:
            bits.append(f"<br><span style='color:{PALETTE['info_ink']}; font-size:12px;'>"
                        f"For the {esc(_w(project, 'chapter'))}: “{esc(a.offer)}” · </span>"
                        f"<a href='analysis:claims-rinsert:{i}' style='font-size:12px;'>"
                        "Insert after this sentence</a>")
    return f"<li style='margin:6px 0;'>{''.join(bits)}</li>"


def html_for(grader: Any) -> str:
    """The Right of reply view's page."""
    from src.data import right_of_reply as rr
    from src.ui import quote_ledger_ui as ql_ui
    project = getattr(grader, "project", None)
    items = rr.allegations(project, ql_ui.live_texts(grader)) if project is not None else []
    setattr(grader, ITEMS, items)
    esc = html.escape
    people = _w(project, "characters", capital=True)
    style = getattr(grader, "REPORT_STYLE_BLOCK", "")
    out = [style, f"<h2>Right of reply — {esc(getattr(project, 'name', '') or '')}</h2>",
           ql_ui.view_links("reply"),
           f"<p style='color:{PALETTE['ink_soft']}'><i>{esc(rr.NOTE)}</i></p>",
           f"<p style='font-size:12px; color:{PALETTE['ink_faint']};'>Each allegation against a "
           f"named person the claims scan finds in this {esc(_w(project, 'manuscript'))}, and "
           f"whether you asked them for comment (Story ▸ {esc(people)} ▸ their page ▸ Asked "
           f"for comment). Tick “Say so in the {esc(_w(project, 'chapter'))}” there to have a "
           "sentence offered here.</p>"]
    if not items:
        out.append(f"<p class='empty'>No allegations against named people found in this "
                   f"{esc(_w(project, 'manuscript'))}.</p>")
        return "\n".join(out)
    index = {id(a): i for i, a in enumerate(items)}
    first, rest = rr.ordered(items)
    if first:
        out.append(f"<h3>Not asked ({len(first)})</h3><ul>")
        out += [_entry_html(project, a, index[id(a)]) for a in first]
        out.append("</ul>")
    if rest:
        out.append(f"<h3>Asked ({len(rest)})</h3><ul>")
        out += [_entry_html(project, a, index[id(a)]) for a in rest]
        out.append("</ul>")
    out.append(f"<p style='font-size:12px; color:{PALETTE['ink_faint']};'>"
               f"{len(items)} allegation{'s' if len(items) != 1 else ''}: {len(first)} not "
               f"asked, {len(rest)} asked.</p>")
    return "\n".join(out)


def _browser(grader: Any):
    from src.ai import claims_report
    entry = (getattr(grader, "_report_tabs", None) or {}).get(claims_report.KIND)
    return entry[0] if entry else None


def show(grader: Any) -> bool:
    """Show the Right of reply view in the Claims tab (the scroll kept when
    it was already shown)."""
    browser = _browser(grader)
    if browser is None:
        return False
    keep = getattr(grader, VIEW, "") == "reply"
    pos = browser.verticalScrollBar().value() if keep else 0
    browser.setHtml(html_for(grader))
    browser.verticalScrollBar().setValue(pos)
    setattr(grader, VIEW, "reply")
    return True


def _say(grader: Any, title: str, text: str) -> None:
    from src.ui import notify
    notify.notice(grader, title, text)


def insert(grader: Any, key: str, main_window: Any = None) -> bool:
    """``analysis:claims-rinsert:<n>``: the n-th allegation's offered
    sentence, after its sentence, through the editor's own path."""
    try:
        return _insert(grader, key, main_window)
    except Exception as e:
        print(f"[right of reply] insert: {e}")
        _say(grader, TOOL, f"The sentence was not put in ({e}); the text is unchanged.")
        return False


def _insert(grader: Any, key: str, main_window: Any) -> bool:
    from PyQt6.QtWidgets import QApplication
    from src.data import right_of_reply as rr
    items = getattr(grader, ITEMS, None) or []
    try:
        a = items[int(key)]
    except (ValueError, IndexError):
        return False
    if not a.offer:
        return False
    project = getattr(grader, "project", None)
    what = _w(project, "chapter")
    if main_window is None:
        from src.ui.analysis_menu import main_window_of
        main_window = main_window_of(grader)
    me = getattr(main_window, "manuscript_editor", None)
    ce = getattr(me, "current_chapter_editor", None)
    if ce is None or getattr(getattr(ce, "chapter", None), "id", None) != a.chapter_id:
        if me is None:
            _say(grader, TOOL, f"Open the {what} in Write first: the sentence goes in there.")
            return False
        me.open_chapter(a.chapter_id)
        QApplication.processEvents()
        ce = getattr(me, "current_chapter_editor", None)
    if ce is None or getattr(getattr(ce, "chapter", None), "id", None) != a.chapter_id:
        _say(grader, TOOL, f"The {what} could not be opened in Write, so nothing was put in.")
        return False
    doc = ce.editor.toPlainText()
    if rr.in_text(a.offer, doc):
        show(grader)
        return False
    at = rr.sentence_at(doc, a)
    if at is None:
        _say(grader, TOOL, "The sentence has changed in Write since this was shown, so "
                           "nothing was put in. Have a look and run it again.")
        show(grader)
        return False
    start, end = at
    end = start + len(doc[start:end].rstrip())          # the sentence's last character …
    if end <= start:
        return False
    last = doc[end - 1]                                 # … becomes it and the new sentence
    if not ce._replace_span(doc, end - 1, end, f"{last} {a.offer}", TOOL):
        return False
    try:
        ce.content_changed.emit()
    except Exception:
        pass
    show(grader)
    return True

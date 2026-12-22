"""The quote ledger on screen: the Claims report's Quotes view (piece G.9).

Revise ▸ Critique, the **Claims** tab, gains one line at its top:
**View: Claims · Quotes** (links, no new button). Quotes shows, in the same
place, every quotation in the open manuscript (``quote_ledger.entries``):
the quotation with ↗ to go to it in Write, who said it (from People, or as
the text says), its source with its date and whether it is on the record,
and its state as three links (Unchecked · Checked against the recording or
notes · Approved by the speaker; the one set in bold). The ones with no
source, or that name someone whose source is off the record, come first.
"Also in Part 3, worded differently" under a quotation given twice in other
words. **Export the fact-check sheet…** opens the claims export's save box
with the sheet's Word type chosen.

Z.9: a quotation that is a quote picked from a source's interview, word for
word, shows "Matches the interview with …" and one click to set it to
Checked against the recording; nothing is set by itself.

Built from the text when shown (the open chapter's text as it is in the
editor), so it is never out of date and nothing is kept in the critique
history. Only a true story has a Claims tab, so a Novel never sees it.
"""

from __future__ import annotations

import html
from typing import Any, Dict, List
from urllib.parse import quote as _q

from src.ui.ui_kit import PALETTE

VIEW = "_claims_view"
ENTRIES = "_quote_entries"


def view_links(current: str = "claims") -> str:
    """The line at the top of the Claims tab: View: Claims · Quotes · Right
    of reply (G.10's view, ``right_of_reply_ui``)."""
    claims = "<b>Claims</b>" if current == "claims" else \
        "<a href='analysis:claims-claims:x'>Claims</a>"
    quotes = "<b>Quotes</b>" if current == "quotes" else \
        "<a href='analysis:claims-quotes:x'>Quotes</a>"
    reply = "<b>Right of reply</b>" if current == "reply" else \
        "<a href='analysis:claims-reply:x'>Right of reply</a>"
    return (f"<p style='font-size:12px; color:{PALETTE['ink_faint']};'>View: "
            f"{claims} · {quotes} · {reply}</p>")


def live_texts(grader: Any) -> Dict[str, str]:
    """{chapter id: text} for the chapter open in Write (its unsaved words)."""
    try:
        from src.ui.analysis_menu import _chapter_editor
        ce = _chapter_editor(grader)
        ch = getattr(ce, "chapter", None)
        mine, theirs = getattr(grader, "project", None), getattr(ce, "project", None)
        if mine is not None and theirs is not None and theirs is not mine:
            return {}                     # another project's window: its words are not these
        if ce is not None and ch is not None and getattr(ch, "id", None):
            return {ch.id: ce.editor.toPlainText()}
    except Exception as e:
        print(f"[quotes] the open text: {e}")
    return {}


def _w(project: Any, key: str) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, key)
    except Exception:
        return key


def _goto(e: Any) -> str:
    return (f"<a href='wa-goto:{_q(e.chapter_id, safe='')}?q={_q(e.passage[:300], safe='')}' "
            f"title='Go to it in Write'>↗</a>")


def _shown(words: str) -> str:
    w = " ".join(words.split())
    return w if len(w) <= 240 else w[:237].rsplit(" ", 1)[0] + " …"


def _entry_html(e: Any, i: int, as_issue: bool, project: Any = None) -> str:
    from src.data import quote_ledger as ql
    esc = html.escape
    faint = PALETTE["ink_faint"]
    bits: List[str] = []
    if e.problem:
        colour = PALETTE["error_ink"] if as_issue else PALETTE["ink_soft"]
        bits.append(f"<span style='color:{colour}; font-weight:600;'>"
                    f"{esc(ql.problem_words(e))}.</span> ")
    mark = "" if e.block else "“"
    end = "" if e.block else "”"
    bits.append(f"{mark}{esc(_shown(e.words))}{end} {_goto(e)}")
    said = (f"{esc(e.person)} (People)" if e.person else esc(e.speaker) if e.speaker
            else "not said in the text")
    if e.source:
        record = ("" if e.on_record is None else
                  ", on the record" if e.on_record else ", off the record")
        src = (f"{esc(e.source)}" + (f" ({esc(e.source_kind)})" if e.source_kind else "")
               + record + (f", {esc(e.date)}" if e.date else ""))
    else:
        src = "none linked (Write: highlight its words, right-click ▸ 🔗 Source)"
    bits.append(f"<br><span style='color:{faint}; font-size:12px;'>{esc(e.chapter)} · "
                f"Said by: {said} · Source: {src}</span>")
    links = []
    for st in ql.STATES:
        word = esc(ql.STATE_WORDS[st])
        links.append(f"<b>{word}</b>" if st == e.state else
                     f"<a href='analysis:claims-qstate:{st}:{i}'>{word}</a>")
    bits.append(f"<br><span style='font-size:12px;'>{' · '.join(links)}</span>")
    for note in e.also:
        bits.append(f"<br><span style='color:{PALETTE['info_ink']}; font-size:12px;'>"
                    f"{esc(note[:1].upper() + note[1:])}.</span>")
    bits.append(interview_note(e, i, project))                       # Z.9
    return f"<li style='margin:6px 0;'>{''.join(bits)}</li>"


def interview_note(e: Any, i: int, project: Any) -> str:
    """Z.9: "Matches the interview with Ana Shaw" under a quotation that is a
    quote picked from an interview word for word, with one click to set it
    to Checked against the recording. Nothing is set by itself; nothing when
    it is already checked or approved, or matches none. HTML."""
    if project is None:
        return ""
    try:
        from src.data import interviews
        from src.data import quote_ledger as ql
        from src.data import sources_store as store
        sids = interviews.matching(project, e.words)
        if not sids:
            return ""
        names = ", ".join(store.shown_name(s) for s in (store.get(project, sid)
                                                          for sid in sids) if s)
        said = f"Matches the interview with {html.escape(names)}" if names else \
            "Matches an interview"
        click = "" if e.state != ql.UNCHECKED else (
            f" · <a href='analysis:claims-qstate:{ql.CHECKED}:{i}'>Set it to Checked against "
            "the recording</a>")
        return (f"<br><span style='color:{PALETTE['info_ink']}; font-size:12px;'>{said}"
                f"{click}</span>")
    except Exception as ex:                                  # noqa: BLE001
        print(f"[quotes] the interview: {ex}")
        return ""


def html_for(grader: Any) -> str:
    """The Quotes view's page."""
    from src.data import quote_ledger as ql
    from src.utils import quote_finder as qf
    project = getattr(grader, "project", None)
    items = ql.entries(project, live_texts(grader)) if project is not None else []
    setattr(grader, ENTRIES, items)
    esc = html.escape
    style = getattr(grader, "REPORT_STYLE_BLOCK", "")
    out = [style, f"<h2>Quotes — {esc(getattr(project, 'name', '') or '')}</h2>",
           view_links("quotes"),
           f"<p style='color:{PALETTE['ink_soft']}'><i>{esc(ql.NOT_ACCURATE)}</i></p>",
           f"<p style='font-size:12px; color:{PALETTE['ink_faint']};'>Found by a scan of "
           f"this {esc(_w(project, 'manuscript'))} for quotation marks and block quotations, "
           f"and who the text says said them ({esc(qf.score_words())}). A source linked in "
           "the quotation's sentence is its source; else the one on the speaker's People "
           "page. · <a href='analysis:claims-sheet:x'>Export the fact-check sheet…</a></p>"]
    if not items:
        out.append(f"<p class='empty'>No quotations found in this "
                   f"{esc(_w(project, 'manuscript'))}.</p>")
        return "\n".join(out)
    index = {id(e): i for i, e in enumerate(items)}
    if qf.meets():
        first, rest = ql.ordered(items)
        if first:
            out.append(f"<h3>Look at these first ({len(first)})</h3><ul>")
            out += [_entry_html(e, index[id(e)], True, project) for e in first]
            out.append("</ul>")
        out.append(f"<h3>{'The rest' if first else 'Every quotation'}, in order "
                   f"({len(rest)})</h3><ul>")
        out += [_entry_html(e, index[id(e)], True, project) for e in rest]
        out.append("</ul>")
    else:
        out.append(f"<h3>Every quotation, in order ({len(items)})</h3><ul>")
        out += [_entry_html(e, index[id(e)], False, project) for e in items]
        out.append("</ul>")
    counts = {st: sum(1 for e in items if e.state == st) for st in ql.STATES}
    out.append(f"<p style='font-size:12px; color:{PALETTE['ink_faint']};'>"
               f"{len(items)} quotation{'s' if len(items) != 1 else ''}: "
               + ", ".join(f"{n} {ql.SHORT_WORDS[st].lower()}" for st, n in counts.items())
               + ".</p>")
    return "\n".join(out)


def _browser(grader: Any):
    from src.ai import claims_report
    entry = (getattr(grader, "_report_tabs", None) or {}).get(claims_report.KIND)
    return entry[0] if entry else None


def show(grader: Any) -> bool:
    """Show the Quotes view in the Claims tab (the scroll kept when it was
    already shown)."""
    browser = _browser(grader)
    if browser is None:
        return False
    keep = getattr(grader, VIEW, "") == "quotes"
    pos = browser.verticalScrollBar().value() if keep else 0
    browser.setHtml(html_for(grader))
    browser.verticalScrollBar().setValue(pos)
    setattr(grader, VIEW, "quotes")
    return True


def show_claims(grader: Any) -> bool:
    from src.ai import claims_report
    entry = (getattr(grader, "_report_tabs", None) or {}).get(claims_report.KIND)
    if not entry or entry[0] is None:
        return False
    browser, sections, report = entry[0], entry[1], entry[2]
    browser.setHtml(grader._format_report_tab_html(claims_report.KIND, sections, report))
    setattr(grader, VIEW, "claims")
    return True


def set_state(grader: Any, key: str) -> bool:
    """``analysis:claims-qstate:<state>:<n>``: the writer's state for the n-th
    quotation shown."""
    from src.data import quote_ledger as ql
    state, _, n = (key or "").partition(":")
    items = getattr(grader, ENTRIES, None) or []
    try:
        e = items[int(n)]
    except (ValueError, IndexError):
        return False
    project = getattr(grader, "project", None)
    if state not in ql.STATES or project is None:
        return False
    ql.set_state(project, e.key, state)
    show(grader)
    return True

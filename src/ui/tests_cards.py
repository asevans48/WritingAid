"""The Tests tab's results, in the Companion side panel (piece C.1; D.15 draws each as
a card, ``test_result_card``, under the Companion's Tests view).

Results show under a heading **Tests** above the Companion's other
sections (Details opens it, D.13c), newest first, each saying what it read
("Emotion · 3 paragraphs from “The Pier” · Cydonia 24B"). **One card,
whoever made it** (tests_tab.md, T4): its heading names Scan, You or the
model's short name, and a line a scan cannot fill says "a model reads this"
(T5).

* Quotes have **Go to** (selects the words in the text; nothing in the text
  changes, rule 5 and T10).
* A model's notes have **Right · Not right** (M.2, counted per model: the
  check ``model:<note>|<model>``; a scan's under ``model:<note>|scan``, T6).
* A test of an emotion: the three lines marked as the model's, **Sounds
  like them · Doesn't** (its Right · Not right), **Copy** and **Keep** (into
  the character's notes, marked as the model's; nothing else changes).
* A model that failed: the plain result under one sentence why, with **Try
  again · Change…** (T3).
* A result whose words have since changed says so.

Links, not buttons, so the panel stays light and wraps when narrow. The
heading is hidden while there is nothing to show, so the Companion is as
before until a test is run (rule 13). A chapter's kept readings (a model's
only; ``character_tests.stored``) come back when it opens.
"""

from __future__ import annotations

import html
import weakref
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QLabel

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ui.ui_kit import PALETTE, CollapsibleSection, text_style

HEADING = "Tests"
SHOWN = 10                       # cards shown; the rest are counted
_IDS = {"next": 1}


def _e(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _faint(text: str) -> str:
    return f"<span style='color:{PALETTE['ink_faint']}'>{text}</span>"


def _small_link(href: str, words: str, tip: str = "") -> str:
    t = f" title='{_e(tip)}'" if tip else ""
    return f"<a href='{_e(href)}'{t}>{_e(words)}</a>"


def _alive(obj: Any) -> bool:
    if obj is None:
        return False
    try:
        from PyQt6 import sip
        return not sip.isdeleted(obj)
    except Exception:
        return True


from src.ui.ui_kit import FitLabel as _FitLabel     # noqa: E402 (shared in G.19)


# ── The heading in the Companion (the call line in ``CompanionPanel``) ──

def install(panel: Any, layout: Any) -> Optional[CollapsibleSection]:
    """**Tests** at the top of the Companion's body, hidden until a result."""
    try:
        section = CollapsibleSection(HEADING, "tests")
        section.setObjectName("testsSection")
        label = _FitLabel("")
        label.setObjectName("testsCards")
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                      | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        label.setStyleSheet(text_style("ink", 11))
        label.linkActivated.connect(lambda href, p=panel: on_link(p, href))
        section.body_layout.addWidget(label)
        section.hide()
        layout.insertWidget(0, section)
        panel.tests_section = section
        panel.tests_label = label
        panel._tests = []                        # results, newest first
        panel._tests_running = None              # the run under way: its card
        panel._tests_said = {}                   # (card id, note) → "right" / "wrong" / "kept"…
        panel._tests_status = ""
        panel._tests_ce = None
        from src.ui import test_result_card; test_result_card.install(panel, section)   # D.15
        return section
    except Exception as e:
        print(f"[tests] no heading in the Companion: {e}")
        return None


def _panel(ce: Any) -> Any:
    companion = getattr(ce, "companion", None)
    return getattr(companion, "panel", None)


def _ce(panel: Any) -> Any:
    ref = getattr(panel, "_tests_ce", None)
    ce = ref() if ref is not None else None
    return ce if _alive(ce) else None


def _bind(panel: Any, ce: Any) -> None:
    panel._tests_ce = weakref.ref(ce)


def _with_id(res: Dict[str, Any]) -> Dict[str, Any]:
    if "_id" not in res:
        res["_id"] = _IDS["next"]
        _IDS["next"] += 1
    return res


def chapter_loaded(ce: Any) -> None:
    """The call line in ``CompanionController.chapter_loaded``: this
    chapter's kept readings (nothing for a chapter never tested)."""
    panel = _panel(ce)
    if panel is None or not hasattr(panel, "tests_section"):
        return
    try:
        _bind(panel, ce)
        chapter = getattr(ce, "chapter", None)
        kept = ct.stored(getattr(ce, "project", None), getattr(chapter, "id", ""))
        panel._tests = [_with_id(dict(r)) for r in kept
                        if r.get("kind") not in ct.NOT_CARDS      # C.3: the Critique's arcs
                        and not r.get("book")]     # L.5: shown when its test is pressed
        panel._tests_status = ""
        from src.ui import test_result_card; test_result_card._SHOWN["also"].clear()  # L.4: folded
        draw(panel)
    except Exception as e:
        print(f"[tests] {e}")


def top(panel: Any) -> List[Dict[str, Any]]:
    """The results drawn as cards: readings of the same words by two models
    share one (L.4, ``second_reading.group``)."""
    try:
        from src.ai import second_reading
        return second_reading.group(panel._tests)
    except Exception as e:
        print(f"[tests] {e}")
        return list(panel._tests)


def add(ce: Any, res: Dict[str, Any], show: bool = True) -> Dict[str, Any]:
    """A new result at the top of Tests; the side panel opens on it."""
    panel = _panel(ce)
    if panel is None or not hasattr(panel, "tests_section"):
        return res
    _bind(panel, ce)
    res = _with_id(res)
    def same(r):                                 # the same test of the same words again
        return all(r.get(k) == res.get(k) for k in ("kind", "by", "model", "start", "end",
                                                     "about"))
    panel._tests = [res] + [r for r in panel._tests if not same(r)]
    panel._tests_status = ""
    draw(panel)
    if show:
        reveal(ce)
    return res


def running(ce: Any, card: Optional[Dict[str, Any]], show: bool = True) -> None:
    """The run under way (None when it has ended)."""
    panel = _panel(ce)
    if panel is None or not hasattr(panel, "tests_section"):
        return
    _bind(panel, ce)
    panel._tests_running = card
    draw(panel)
    if card is not None and show:
        reveal(ce)


def say(ce: Any, status: str) -> None:
    panel = _panel(ce)
    if panel is None or not hasattr(panel, "tests_section"):
        return
    panel._tests_status = status
    draw(panel)
    reveal(ce)


def reveal(ce: Any) -> None:
    """Details: the side panel on the Companion, Tests open, at the top."""
    panel = _panel(ce)
    if panel is None:
        return
    try:
        ce._show_right_panel(panel)
        from src.ui import companion_views; companion_views.show_tests(panel)   # D.15
        section = panel.tests_section
        if not section.is_open():
            section.set_open(True)
        panel.to_top(True)                       # E.4
    except Exception as e:
        print(f"[tests] {e}")


# ── Drawing ────────────────────────────────────────────────────────────

def draw(panel: Any) -> None:
    section = getattr(panel, "tests_section", None)
    label = getattr(panel, "tests_label", None)
    if section is None or label is None or not _alive(label):
        return
    cards = top(panel)                           # L.4: a second reading shares its card
    run = panel._tests_running
    status = panel._tests_status
    if not cards and run is None and not status:
        label.setText("")
        section.hide()
        from src.ui import test_result_card; test_result_card.draw(panel, "")   # D.15
        return
    ce = _ce(panel)
    text = ce.editor.toPlainText() if ce is not None else ""
    parts = []
    if status:
        parts.append(f"<p style='margin:0 0 6px 0'>{_e(status)}</p>")
    if run is not None:
        parts.append(_running_html(run))
    for res in cards[:SHOWN]:
        parts.append(card_html(panel, res, text))
    if len(cards) > SHOWN:
        parts.append(_faint(f"{len(cards) - SHOWN} older result"
                            f"{'s' if len(cards) - SHOWN != 1 else ''} not shown."))
    label.setText("".join(parts))          # D.15: every card's words, kept (hidden) for what reads them
    section.set_count(len(cards) or None)
    section.show()
    from src.ui import test_result_card; test_result_card.draw(panel, text)    # D.15: the cards
    try:
        from src.ui.ui_kit import relayout
        relayout(label)
    except Exception:
        pass


def _running_html(run: Dict[str, Any]) -> str:
    what = run.get("what") or ""
    title = run.get("title") or ""
    read = f"{what} from “{title}”" if what and title else what or run.get("about", "")
    wait = ""
    if run.get("waiting"):
        wait = "<br>" + _faint("Waiting for the on-device model: another program is using it "
                               "(one model at a time). This starts when it ends.")
    return (f"<p style='margin:0 0 8px 0'><b>{_e(run.get('test_title') or ct.TITLES.get(run.get('kind'), ''))}</b> · "
            f"reading {_e(read)} with {_e(run.get('short') or run.get('model') or 'the model')}"
            f"… {_small_link('cancel', 'Cancel')}{wait}"
            + ("<br>" + _faint(_e(f"A second reading, to show beside {run['beside']}'s."))
               if run.get("beside") else "") + "</p>")


QUOTE_MARKS = '"“”„«»'


def bare_quote(quote: str) -> str:
    """The words without their own outer quotation marks: the card puts its
    own round them, so a line of dialogue would show doubled marks (G.19,
    for every card; C.15 and C.16 had done it for theirs)."""
    return (quote or "").strip().strip(QUOTE_MARKS).strip()


def _go(res: Dict[str, Any], key: str, quote: str) -> str:
    quote = bare_quote(quote)
    if not quote:
        return ""
    return (f"“{_e(cp._clip(quote, 90))}” "
            + _small_link(f"go:{res['_id']}:{key}", "Go to", "Select these words in the text"))


def _scored(panel: Any, res: Dict[str, Any], note: str, right: str = "Right",
            wrong: str = "Not right") -> str:
    said = panel._tests_said.get((res["_id"], note))
    if said in ("right", "wrong", "meant"):
        words = {"right": right, "wrong": wrong, "meant": "Meant"}[said]
        return " " + _faint(f"· you said {words.lower()}")
    who = "the scan's" if res.get("by") == ct.SCAN else "this model's"
    return (" <span style='font-size:10px'>"
            + _small_link(f"score:{res['_id']}:{note}:right", right,
                          f"{right}: count it as right for {who} notes")
            + " · "
            + _small_link(f"score:{res['_id']}:{note}:wrong", wrong,
                          f"{wrong}: count it as not right for {who} notes")
            + "</span>")


def card_html(panel: Any, res: Dict[str, Any], text: str = "") -> str:
    """One result as a card (T4: the same layout in every tier)."""
    head = ct.heading(res).split(" · ")
    top = " · ".join([f"<b>{_e(head[0])}</b>"] + [_e(h) for h in head[1:-1]]
                     + [f"<b>{_e(head[-1])}</b>"] if len(head) > 1 else [f"<b>{_e(head[0])}</b>"])
    pre, body, post = card_lines(panel, res, text)
    out = [f"<div style='margin:0 0 10px 0'>{top} {_faint(_e(res.get('date', '')))}"]
    out += ["<br>" + line for line in pre + body + post]
    for other in res.get("_also") or []:          # L.4: the other readings, each headed
        from src.ui import second_reading_ui as sru
        p2, b2, a2 = card_lines(panel, other, text)
        detail = sru.also_detail(other)
        out.append(f"<br><i>{_e(sru.also_words(other))}</i>"
                   + (" " + _faint(_e(detail)) if detail else ""))
        out += ["<br>" + line for line in p2 + b2 + a2]
    out.append("</div>")
    return "".join(out)


def card_lines(panel: Any, res: Dict[str, Any], text: str = ""):
    """(before, body, after): a card's lines under its heading. The body is
    the result module's own lines; D.15's frame (``test_result_card``)
    draws each as a row."""
    pre: List[str] = []
    if res.get("notice"):
        pre.append(f"<i>{_e(res['notice'])}</i> "
                   + _small_link(f"retry:{res['_id']}", "Try again") + " · "
                   + _small_link(f"change:{res['_id']}", "Change…"))
    if res.get("book") or res.get("_earlier"):     # L.5: "From an earlier reading · …"
        from src.ai import read_for_tests
        pre.append(_faint(_e(read_for_tests.headed(res))))
    if text and not ct.is_current(res, text):      # L.5: never shown as current
        pre.append(_faint("From before your changes. The text has changed since this was "
                          "read.") + " " + _small_link(f"retry:{res['_id']}", "Read again"))
    if res.get("empty"):
        pre.append(_e(res['empty']))
    body = _body_lines(panel, res, text)
    if res.get("_marks"):                         # L.4: differs · two models say
        from src.ui import second_reading_ui
        body = second_reading_ui.mark_lines(res, body)
    post: List[str] = []
    if res.get("dropped"):
        n = res["dropped"]
        post.append(_faint(f"{n} dropped: quote not in the text"))
    said = panel._tests_said.get((res["_id"], "status"))
    if said:
        post.append(_faint(_e(said)))
    if res.get("by") == ct.MODEL and not res.get("_under"):
        from src.ui import second_reading_ui      # L.4: Ask another model ▾
        another = second_reading_ui.link(res)
        if another:
            post.append(another)
    return pre, body, post


def _body_lines(panel: Any, res: Dict[str, Any], text: str = "") -> List[str]:
    kind, by = res.get("kind"), res.get("by")
    body: List[str] = []
    if by == ct.NEEDS:
        body += _needs_lines(res)
    elif kind == ct.EMOTION and by == ct.SCAN:
        body += _scan_emotion_lines(panel, res)
    elif kind in (ct.EMOTION, ct.PERSONALITY) and by == ct.NOTES_BY:
        body += _notes_lines(res)
    elif kind == ct.EMOTION:
        body += _emotion_lines(panel, res)
    elif kind == ct.PERSONALITY:
        body += _personality_lines(panel, res)
    elif kind == ct.VOICE:
        body += _voice_lines(panel, res)
    elif kind == ct.TEST:
        body += _test_lines(panel, res)
    elif kind == ct.WHO:                         # C.4
        from src.ui import who_card
        body += who_card.lines(panel, res)
    elif kind == ct.POV:                         # C.5
        from src.ui import pov_card
        body += pov_card.lines(panel, res)
    elif kind == ct.COLD:                        # C.6
        from src.ui import cold_card
        body += cold_card.lines(panel, res)
    elif kind == ct.WANTS:                       # C.7
        from src.ui import wants_card
        body += wants_card.lines(panel, res)
    elif kind == ct.TONE:                        # C.8
        from src.ui import tone_card
        body += tone_card.lines(panel, res)
    elif kind == ct.KNOWS:                       # C.9
        from src.ui import knows_card
        body += knows_card.lines(panel, res)
    elif kind == ct.ALOUD:                       # C.13
        from src.ui import aloud_card
        body += aloud_card.lines(panel, res)
    elif kind == ct.SENSES:                      # C.11
        from src.ui import senses_card
        body += senses_card.lines(panel, res)
    elif kind == ct.FACTS:                       # C.14
        from src.ui import facts_card
        body += facts_card.lines(panel, res)
    elif kind == ct.NARRATION:                   # C.12
        from src.ui import narration_card
        body += narration_card.lines(panel, res)
    elif kind == ct.HOOK:                        # C.15
        from src.ui import hook_card
        body += hook_card.lines(panel, res)
    elif kind == ct.PACE:                        # C.16
        from src.ui import pace_card
        body += pace_card.lines(panel, res, text)
    elif kind == ct.ENGAGE:                      # C.17
        from src.ui import engage_card
        body += engage_card.lines(panel, res, text)
    elif kind == ct.SETUPS:                      # C.18
        from src.ui import setups_card
        body += setups_card.lines(panel, res, text)
    elif kind == ct.OBJECTIONS:                  # Z.7: A reader who disagrees
        from src.ui import objections_ui
        body += objections_ui.lines(panel, res)
    return body


def _needs_lines(res: Dict[str, Any]) -> List[str]:
    what = ct.TITLES.get(res.get("kind"), "This test")
    lines = [f"{_e(what)} {ct.NEEDS_MODEL}: it writes in a character's voice. "
             + _small_link(f"change:{res['_id']}", "Change…")]
    for item in res.get("items") or []:
        lines.append(f"<b>{_e(item.get('name'))}</b>: your notes: {_e(item.get('notes'))}")
        said = item.get("lines") or []
        if said:
            lines.append(_faint("How they speak: ") + " · ".join(f"“{_e(cp._clip(l, 80))}”"
                                                                 for l in said))
        else:
            lines.append(_faint("No lines of dialogue found for them yet."))
    return lines


def _scan_emotion_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    out = []
    for i, item in enumerate(res.get("items") or []):
        name = f"<b>{_e(item.get('name'))}</b>"
        if not item.get("emotion"):
            marks = item.get("marks")
            out.append(f"{name}: no feeling word near their name"
                       + (f" ({_e(marks)})" if marks else ""))
            continue
        words = item.get("words") or []
        line = f"{name}: {_e(item['emotion'])}, from " + (
            _go(res, f"{i}:q", item.get("quote")) if item.get("quote") else "")
        more = [w for w in words if w.lower() != (item.get("quote") or "").lower()]
        if more:
            line += _faint(" also: " + _e(", ".join(more[:4])))
        if item.get("told"):
            line += " · told"
        if item.get("marks"):
            line += _faint(f" · {_e(item['marks'])}")
        line += _scored(panel, res, str(i))
        out.append(line)
    if res.get("items"):
        out.append(_faint("Strength, what changes and what is held back: a model reads this."))
        out.append(_faint(_e(ct.SCAN_LINE + (f" ({res['figure']})" if res.get("figure") else ""))))
    return out


def _notes_lines(res: Dict[str, Any]) -> List[str]:
    out = []
    for item in res.get("items") or []:
        out.append(f"<b>{_e(item.get('name'))}</b>: your notes: {_e(item.get('notes'))}")
        out.append(_faint("Their lines: ") + _e(item.get("measures")))
    if res.get("items"):
        what = ("What each one feels here" if res.get("kind") == ct.EMOTION
                else "What this passage shows of each one")
        out.append(_faint(f"{what}: a model reads this."))
    return out


def _emotion_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    out = []
    for i, item in enumerate(res.get("items") or []):
        strength = item.get("strength")
        line = f"<b>{_e(item.get('name'))}</b>: {_e(item.get('emotion'))}"
        if strength is not None:
            line += f" {int(strength)}/5"
        if item.get("also"):
            line += _faint(f" (and {_e(item['also'])})")
        if item.get("quote"):
            line += " · " + _go(res, f"{i}:q", item["quote"])
        if item.get("told_word") == "told" or (item.get("told") and not item.get("told_word")):
            line += " · told"
        elif item.get("told_word") == "both":
            line += " · told and shown"
        if item.get("shift"):
            line += f" · shifts: {_e(item['shift'])}"
        if item.get("held_back"):
            line += f" · holds back {_e(item['held_back'])}"
            if item.get("held_quote"):
                line += " " + _go(res, f"{i}:h", item["held_quote"])
        line += _scored(panel, res, str(i))
        out.append(line)
    for name in res.get("not_read") or []:
        out.append(f"<b>{_e(name)}</b>: " + _faint("not read"))
    return out


def _personality_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    out = []
    for i, item in enumerate(res.get("items") or []):
        line = f"<b>{_e(item.get('name'))}</b>: "
        traits = item.get("traits") or []
        line += "; ".join(f"{_e(t.get('trait'))} " + _go(res, f"{i}:t{j}", t.get("quote"))
                          for j, t in enumerate(traits)) or _faint("no trait quoted")
        fits = {"YES": "fits your notes", "PARTLY": "partly fits your notes",
                "NO": "does not fit your notes"}.get(item.get("fits", ""), "")
        if fits:
            line += f" · {fits}" + (f": {_e(item.get('fits_why'))}" if item.get("fits_why") else "")
        out.append(line)
        o = item.get("out")
        if o:
            out.append("&nbsp;&nbsp;Out of character: " + _go(res, f"{i}:o", o.get("quote"))
                       + (f" — {_e(o.get('why'))}" if o.get("why") else "")
                       + _scored(panel, res, str(i)))
    for name in res.get("not_read") or []:
        out.append(f"<b>{_e(name)}</b>: " + _faint("not read"))
    return out


def _voice_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    out = []
    for i, item in enumerate(res.get("items") or []):
        outs = item.get("out") or []
        if not outs:
            out.append(f"<b>{_e(item.get('name'))}</b>: " + _faint(_e(item.get("note") or "")))
            continue
        out.append(f"<b>{_e(item.get('name'))}</b>:")
        for j, o in enumerate(outs):
            line = "&nbsp;&nbsp;" + _go(res, f"{i}:l{j}", o.get("line"))
            if o.get("why"):
                line += f" — {_e(o['why'])}"
            if o.get("like"):
                line += _faint(f" (like “{_e(cp._clip(o['like'], 70))}”)")
            line += _scored(panel, res, f"{i}.{j}")
            out.append(line)
    if res.get("by") == ct.SCAN and res.get("items"):
        out.append(_faint("What is different about a line: a model reads this. "
                          + _e(ct.SCAN_LINE)))
    return out


def _test_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    items = res.get("items") or []
    if not items:
        return []
    item = items[0]
    who = res.get("short") or res.get("model") or "the model"
    out = [_faint(f"{_e(who)}'s lines, not yours. The situation: "
                  f"{_e(item.get('situation'))}")]
    for l in item.get("lines") or []:
        out.append(f"&nbsp;&nbsp;<i>“{_e(l)}”</i>")
    if item.get("why"):
        out.append(_faint("Why: " + _e(item["why"])))
    links = _scored(panel, res, "lines", "Sounds like them", "Doesn't")
    links += " · " + _small_link(f"copy:{res['_id']}", "Copy", "Copy the three lines")
    kept = panel._tests_said.get((res["_id"], "kept"))
    if kept:
        links += " · " + _faint(f"kept in {_e(item.get('name'))}'s notes")
    else:
        links += " · " + _small_link(f"keep:{res['_id']}", "Keep",
                                     f"Add the lines to {item.get('name')}'s notes, marked as "
                                     "the model's")
    out.append(links.lstrip())
    return out


# ── Links ──────────────────────────────────────────────────────────────

def _find(panel: Any, rid: str) -> Optional[Dict[str, Any]]:
    try:
        n = int(rid)
    except ValueError:
        return None
    return next((r for r in panel._tests if r.get("_id") == n), None)


def on_link(panel: Any, href: str) -> None:
    try:
        _on_link(panel, href)
    except Exception as e:                        # never escape a slot
        print(f"[tests] {e}")


def _on_link(panel: Any, href: str) -> None:
    parts = href.split(":")
    what = parts[0]
    ce = _ce(panel)
    if what == "cancel":
        from src.ui import tests_tab
        if ce is not None:
            tests_tab.cancel(ce)
        return
    res = _find(panel, parts[1]) if len(parts) > 1 else None
    if res is None:
        return
    if what == "go":
        go_to(panel, res, ":".join(parts[2:]))
    elif what == "score":
        score(panel, res, parts[2], parts[3] == "right", intended=parts[3] == "meant")
    elif what == "retry" and ce is not None:
        from src.ui import tests_tab
        tests_tab.retry(ce, res)
    elif what == "another":                      # L.4: Ask another model ▾
        from src.ui import second_reading_ui
        second_reading_ui.offer(panel, res)
    elif what == "change" and ce is not None:
        from src.ui import tests_tab
        tests_tab.open_change(ce)
    elif what == "copy":
        lines = (res.get("items") or [{}])[0].get("lines") or []
        if QApplication.instance() is not None:
            QApplication.clipboard().setText("\n".join(lines))
        panel._tests_said[(res["_id"], "status")] = "Copied the three lines."
        draw(panel)
    elif what == "keep":
        keep(panel, res)
    else:
        from src.ui import aloud_card, cold_card, engage_card, facts_card, hook_card, \
            knows_card, narration_card, pace_card, senses_card, setups_card, tone_card, \
            who_card   # C.4
        if what in who_card.LINKS:
            who_card.on_link(panel, what, parts, res)
        elif what in cold_card.LINKS:             # C.6: Copy for a reader
            cold_card.on_link(panel, what, parts, res)
        elif what in tone_card.LINKS:             # C.8: open the plan
            tone_card.on_link(panel, what, parts, res)
        elif what in knows_card.LINKS:            # C.9: ＋ Note who knows…
            knows_card.on_link(panel, what, parts, res)
        elif what in aloud_card.LINKS:            # C.13: the tick, Go to a finding
            aloud_card.on_link(panel, what, parts, res)
        elif what in senses_card.LINKS:           # C.11: across the manuscript
            senses_card.on_link(panel, what, parts, res)
        elif what in facts_card.LINKS:            # C.14: Go to a fact's own words
            facts_card.on_link(panel, what, parts, res)
        elif what in narration_card.LINKS:        # C.12: Go to a passage in its chapter
            narration_card.on_link(panel, what, parts, res)
        elif what in hook_card.LINKS:             # C.15: the full report, ask the model
            hook_card.on_link(panel, what, parts, res)
        elif what in pace_card.LINKS:             # C.16: the tension curve, the pacing map
            pace_card.on_link(panel, what, parts, res)
        elif what in engage_card.LINKS:           # C.17: Copy for a reader, Reader's pull
            engage_card.on_link(panel, what, parts, res)
        elif what in setups_card.LINKS:           # C.18: Go to another chapter, the report
            setups_card.on_link(panel, what, parts, res)


def _span(res: Dict[str, Any], key: str):
    """(start, end, quote) for a Go to link's key ("0:q", "1:h", "0:t2", "0:l1")."""
    i_s, _, f = key.partition(":")
    try:
        item = (res.get("items") or [])[int(i_s)]
    except (ValueError, IndexError):
        return None
    if f == "q":
        return item.get("start", -1), item.get("end", -1), item.get("quote", "")
    if f == "w":                                  # C.4: a line of Who said it?
        return item.get("start", -1), item.get("end", -1), item.get("line", "")
    if f == "h":
        return item.get("held_start", -1), item.get("held_end", -1), item.get("held_quote", "")
    if f == "o":
        o = item.get("out") or {}
        return o.get("start", -1), o.get("end", -1), o.get("quote", "")
    if f.startswith("t") or f.startswith("l"):
        try:
            j = int(f[1:])
            src = (item.get("traits") if f[0] == "t" else item.get("out")) or []
            o = src[j]
        except (ValueError, IndexError, TypeError):
            return None
        return o.get("start", -1), o.get("end", -1), o.get("quote") or o.get("line", "")
    return None


def go_to(panel: Any, res: Dict[str, Any], key: str) -> bool:
    """Select the quoted words in the text (at their place, else wherever
    they now are); the text is not changed."""
    ce = _ce(panel)
    span = _span(res, key)
    if ce is None or span is None:
        return False
    start, end, quote = span
    text = ce.editor.toPlainText()
    if not (0 <= start < end <= len(text) and cp.find_quote(text[start:end], quote) is not None):
        where = cp.find_quote(text, quote)
        if where is None:
            panel._tests_said[(res["_id"], "status")] = "Those words are no longer in the text."
            draw(panel)
            return False
        start, end = where
    from PyQt6.QtGui import QTextCursor
    from src.ai.passage_critique import py_to_qt_index
    cursor = QTextCursor(ce.editor.document())
    cursor.setPosition(py_to_qt_index(text, start))
    cursor.setPosition(py_to_qt_index(text, end), QTextCursor.MoveMode.KeepAnchor)
    ce.editor.setTextCursor(cursor)
    ce.editor.ensureCursorVisible()
    ce.editor.setFocus()
    return True


def score(panel: Any, res: Dict[str, Any], note: str, right: bool,
          intended: bool = False) -> bool:
    """Right · Not right (or Sounds like them · Doesn't; C.5's Meant):
    counted once per note, for this model (or the scan)."""
    key = (res["_id"], note)
    if panel._tests_said.get(key) in ("right", "wrong", "meant"):
        return False
    ce = _ce(panel)
    project = getattr(ce, "project", None) if ce is not None else None
    if not ct.answer(project, res, right, intended=intended, note=note):
        return False
    panel._tests_said[key] = "meant" if intended else ("right" if right else "wrong")
    # L.4: a note two models made counts once for each, under each name
    for other, other_note in (res.get("_twins") or {}).get(note, []):
        okey = (other.get("_id"), other_note)
        if panel._tests_said.get(okey) in ("right", "wrong", "meant"):
            continue
        if ct.answer(project, other, right, intended=intended, note=other_note):
            panel._tests_said[okey] = panel._tests_said[key]
    draw(panel)
    return True


def keep(panel: Any, res: Dict[str, Any]) -> bool:
    """Keep: the test's lines into the character's notes (only there)."""
    ce = _ce(panel)
    project = getattr(ce, "project", None) if ce is not None else None
    items = res.get("items") or []
    if project is None or not items or panel._tests_said.get((res["_id"], "kept")):
        return False
    name = items[0].get("name")
    character = next((c for c in ct.characters(project) if c.name == name), None)
    if character is None or not ct.keep_lines(character, res):
        panel._tests_said[(res["_id"], "status")] = f"{name} has no page to keep the lines in."
        draw(panel)
        return False
    _sync_character_page(ce, character)
    panel._tests_said[(res["_id"], "kept")] = "kept"
    draw(panel)
    try:
        ce.content_changed.emit()                # the project has unsaved changes
    except Exception:
        pass
    return True


def _sync_character_page(ce: Any, character: Any) -> None:
    """The Characters screen, if it shows this character, shows the new
    notes too (it writes its boxes back when the project is saved)."""
    try:
        win = ce.window()
        cw = getattr(win, "characters_widget", None)
        page = getattr(cw, "current_character_widget", None)
        if page is not None and _alive(page) and getattr(page, "character", None) is character:
            page.notes_edit.blockSignals(True)
            page.notes_edit.setPlainText(character.notes)
            page.notes_edit.blockSignals(False)
    except Exception as e:
        print(f"[tests] {e}")

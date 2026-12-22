"""Each Tests result as a card of its own (piece D.15).

Asked for by the writer (29 Nov 2026): "Tests and details run together and
are not well delineated". C.1 drew every result into one label, with only a
blank line between them. Here each result is a framed card, 8 px apart:

* **Head:** the test's name with its sign (🎭 Emotion), at the right a chip
  saying who made it (**Scan**, **You**, **Your notes**, the model's short
  name, or **Needs a model**; T4), then ✕ (dismiss this result: a kept
  reading stays kept and comes back with the chapter). Under it, faint,
  what was read and when ("3 paragraphs from “The Pier” · 20:31"; an
  older one gives its date).
* **Body:** the result module's own lines (``tests_cards.card_lines``),
  word for word, one row each; a row's actions (Go to · Right · Not right,
  Meant, Try again · Change…) sit at its right end at the normal size, and
  go under the row when the panel is narrow.
* **Foot:** "A scan; a model reads this better · why ▸", which opens the
  card's own sentence and figure (never dropped, only folded).
* **Needs a model**: one line and Change…; the writer's notes under
  **Your notes ▸**. **A run under way**: the same head and a progress line.

**Older results fold:** the newest is open, the next two show their head
and one line of summary, the rest sit behind **Earlier (N) ▸**. Which are
open is remembered while the app runs (``_SHOWN``), never stored.

Nothing here stores anything or changes the text; every link goes to
``tests_cards.on_link`` as before. The words of every card are still put in
``panel.tests_label`` (hidden), so whatever read them there still does.
"""

from __future__ import annotations

import html
import re
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QBoxLayout, QFrame, QHBoxLayout, QLabel, QVBoxLayout, \
    QWidget

from src.ai import character_tests as ct
from src.ui.ui_kit import PALETTE, ElidedLabel, FitLabel, relayout, status_chip, text_style
from src.ui.kind_words import kids

OPEN_NEWEST = 1                  # the newest result is open
FOLDED = 2                       # the next two show their head and a summary
GAP = 8                          # between cards

# This run only (never stored): the writer's own open or closed choice per
# result, the feet and notes opened, and Earlier ▸.
_SHOWN: Dict[str, Any] = {"open": {}, "why": set(), "notes": set(), "earlier": False,
                          "also": set()}      # L.4: second readings shown open

SIGNS = {ct.EMOTION: "🎭", ct.PERSONALITY: "🧠", ct.VOICE: "🗣", ct.TEST: "🗣",
         ct.WHO: "🗣", ct.NARRATION: "🗣", ct.ALOUD: "🗣", ct.INTERVIEW: "🎤",
         ct.POV: "🎬", ct.WANTS: "🎬", ct.TONE: "🎬", ct.KNOWS: "🎬", ct.SENSES: "🎬",
         ct.FACTS: "🎬", ct.COLD: "👁", ct.HOOK: "👁", ct.PACE: "👁", ct.ENGAGE: "👁",
         ct.SETUPS: "👁"}

FOOT = "A scan; a model reads this better"
DISMISS_TIP = ("Dismiss this result: it leaves this list. A kept reading stays kept and comes "
               "back when the {chapter} is opened again.")


def _e(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _alive(obj: Any) -> bool:
    if obj is None:
        return False
    try:
        from PyQt6 import sip
        return not sip.isdeleted(obj)
    except Exception:
        return True


def key(res: Dict[str, Any]) -> Tuple:
    """A result's name for this run (its id changes when the chapter is
    opened again; this does not)."""
    return tuple(str(res.get(k, "")) for k in ("kind", "by", "model", "start", "end", "date",
                                               "about"))


# ── Splitting a line into its words and its actions ─────────────────────

_ACTS_SPAN = re.compile(r"\s*<span style='font-size:10px'>(.*?)</span>\s*$", re.S)
_SAID = re.compile(r"\s*(<span style='color:[^']*'>· you said [^<]*</span>)\s*$")
_GO = re.compile(r"\s*<a href='go:[^']*'[^>]*>Go to</a>")
_END_LINKS = re.compile(r"\s*((?:<a href='(?:retry|change|cancel)[^']*'[^>]*>[^<]*</a>"
                        r"(?:\s*·\s*)?)+)\s*$")
_TAGS = re.compile(r"<[^>]+>")


def split_actions(line: str) -> Tuple[str, str]:
    """(words, actions) of one line of a card: Right · Not right (and Meant),
    a line's one Go to, Try again · Change… move to the row's end."""
    acts: List[str] = []
    m = _ACTS_SPAN.search(line)
    if m and ("score:" in m.group(1) or "href=" in m.group(1)):
        acts.append(m.group(1).strip())
        line = line[:m.start()]
    else:
        m = _SAID.search(line)
        if m:
            acts.append(m.group(1))
            line = line[:m.start()]
    gos = _GO.findall(line)
    if len(gos) == 1:                            # two quotes keep their own Go to
        acts.insert(0, gos[0].strip())
        line = _GO.sub("", line, count=1)
    m = _END_LINKS.search(line)
    if m:
        acts.append(m.group(1).strip().rstrip("·").strip())
        line = line[:m.start()]
    return line.rstrip(), " · ".join(a for a in acts if a)


def plain(line: str) -> str:
    line = re.sub(r"<br\s*/?>", " ", line or "")
    return " ".join(html.unescape(_TAGS.sub("", line)).split())


def is_foot(line: str) -> bool:
    """The card's own explanation (T5's "A scan: a model reads this
    better." and its figure)."""
    return _e(ct.SCAN_LINE) in line or ct.SCAN_LINE in line


def summary(res: Dict[str, Any], body: List[str]) -> str:
    """One line for a folded card: "Mara: fear · Jonah: calm"."""
    bits = []
    for item in (res.get("items") or [])[:4]:
        if not isinstance(item, dict):
            continue
        name = item.get("name") or item.get("who")
        feel = item.get("emotion") or item.get("tone")
        if name and feel:
            bits.append(f"{name}: {feel}")
    if bits:
        return " · ".join(bits)
    for line in body:
        words = plain(split_actions(line)[0])
        if words and not is_foot(line):
            return words
    return plain(res.get("empty") or res.get("notice") or "")


def when(res: Dict[str, Any], now: Optional[datetime] = None) -> str:
    """"20:31" today; "28 Nov" (with the year when not this one) before."""
    date = str(res.get("date") or "")
    try:
        at = datetime.strptime(date, "%Y-%m-%d %H:%M")
    except ValueError:
        return date
    now = now or datetime.now()
    if at.date() == now.date():
        return at.strftime("%H:%M")
    day = f"{at.day} {at.strftime('%b')}"
    return day if at.year == now.year else f"{day} {at.year}"


def _parts(res: Dict[str, Any]) -> Tuple[List[str], str]:
    """The heading's parts without L.7's "read the first … of …" (which
    ends it when the words were not all read), and that note."""
    parts = ct.heading(res).split(" · ")
    read = res.get("read") or ""
    if read and len(parts) > 2 and parts[-1] == read:
        return parts[:-1], read
    return parts, ""


def chip_text(res: Dict[str, Any]) -> str:
    """Who made it (L.4: the model, not L.7's note of what it read)."""
    return _parts(res)[0][-1]


def read_text(res: Dict[str, Any]) -> str:
    """What was read: the heading's middle ("3 paragraphs from “The Pier”"),
    and L.7's "read the first … of …" when the words were not all read."""
    parts, read = _parts(res)
    return " · ".join(parts[1:-1] + ([read] if read else []))


# ── Widgets ────────────────────────────────────────────────────────────

def _label(text: str, on_link: Callable[[str], None], tone: str = "ink", size: int = 11,
           wrap: bool = True) -> QLabel:
    lab = FitLabel(text) if wrap else QLabel(text)
    lab.setWordWrap(wrap)
    lab.setTextFormat(Qt.TextFormat.RichText)
    lab.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
    lab.setStyleSheet(text_style(tone, size))
    lab.linkActivated.connect(on_link)
    return lab


class _Head(ElidedLabel):
    """The card's name: a click opens or folds the card."""

    def __init__(self, text: str, clicked: Optional[Callable[[], None]]):
        super().__init__(text, least_chars=8, text_in_tip=True)
        self._clicked = clicked
        if clicked is not None:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event) -> None:                 # noqa: N802 (Qt)
        if self._clicked is not None and event.button() == Qt.MouseButton.LeftButton:
            self._clicked()
            return
        super().mousePressEvent(event)


class Row(QWidget):
    """One finding: its words, and its actions at the right end (under the
    words when the room is short: details wrap, actions never cut)."""

    LEAST_WORDS = 180            # px the words keep beside the actions

    def __init__(self, line: str, on_link: Callable[[str], None]):
        super().__init__()
        self.words_html, self.acts_html = split_actions(line)
        self.lay = QBoxLayout(QBoxLayout.Direction.LeftToRight, self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(8)
        self.words = _label(self.words_html, on_link)
        self.lay.addWidget(self.words, 1)
        self.acts = None
        self._narrow = False
        if self.acts_html:
            self.acts = _label(self.acts_html, on_link, wrap=False)
            self.acts.setObjectName("testRowActions")
            self.acts.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
            self.acts.ensurePolished()
            self._acts_w = self.acts.sizeHint().width()
            self.lay.addWidget(self.acts, 0, Qt.AlignmentFlag.AlignTop)

    def resizeEvent(self, event) -> None:                     # noqa: N802 (Qt)
        super().resizeEvent(event)
        self.fit()

    def fit(self) -> None:
        if self.acts is None:
            return
        narrow = 0 < self.width() < self._acts_w + self.LEAST_WORDS
        if narrow != self._narrow:
            self._narrow = narrow
            self.lay.setDirection(QBoxLayout.Direction.TopToBottom if narrow
                                  else QBoxLayout.Direction.LeftToRight)
            self.acts.setAlignment(Qt.AlignmentFlag.AlignLeft if narrow
                                   else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
            relayout(self)


CARD_QSS = (f"QFrame#testResultCard {{ background: {PALETTE['surface']};"
            f" border: 1px solid {PALETTE['border_strong']}; border-radius: 6px; }}")


class Card(QFrame):
    """The frame any result can use (D.19 will give Review's results it):
    a head (name, chip, ✕), a faint line under it, rows with their actions
    at the right end, and a foot that folds its longer words. ``on_link``
    gets every link but the card's own (``fold``, ``dismiss``, ``why``)."""

    def __init__(self, on_link: Callable[[str], None]):
        super().__init__()
        self.setObjectName("testResultCard")
        self.setStyleSheet(CARD_QSS)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 6, 8, 6)
        lay.setSpacing(3)
        self._on_link = on_link
        self.head = self.sub = self.summary = self.foot = self.why = None
        self.body: Optional[QWidget] = None
        self.rows: List[Row] = []

    def link(self, href: str) -> None:
        try:
            self._on_link(href)
        except Exception as e:                    # never escape a slot
            print(f"[card] {e}")

    def set_head(self, title: str, chip: str = "", on_click: Optional[Callable[[], None]] = None,
                 dismiss_tip: str = "") -> _Head:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        head = _Head(title, on_click)
        head.setTextFormat(Qt.TextFormat.PlainText)
        head.setObjectName("testCardHead")
        head.setStyleSheet(text_style("ink", 12, bold=True))
        row.addWidget(head, 1)
        if chip:
            c = status_chip(chip, "primary")
            c.setObjectName("testCardChip")
            row.addWidget(c, 0, Qt.AlignmentFlag.AlignVCenter)
        if dismiss_tip:
            x = QLabel(f"<a href='dismiss' style='color:{PALETTE['ink_soft']};"
                       "text-decoration:none'>✕</a>")
            x.setObjectName("testCardDismiss")
            x.setToolTip(dismiss_tip)
            x.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                      | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
            x.linkActivated.connect(self.link)
            row.addWidget(x, 0, Qt.AlignmentFlag.AlignVCenter)
        self.layout().addLayout(row)
        self.head = head
        return head

    def add_sub(self, words: str) -> QLabel:
        """The faint line under the head (plain words)."""
        self.sub = _label(_e(words), self.link, "ink_faint", 10)
        self.sub.setObjectName("testCardRead")
        self.layout().addWidget(self.sub)
        return self.sub

    def add_summary(self, words: str) -> QLabel:
        """A folded card's one line (plain words, shortened with "…")."""
        self.summary = ElidedLabel(words, least_chars=8, text_in_tip=True)
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        self.summary.setObjectName("testCardSummary")
        self.summary.setStyleSheet(text_style("ink_soft", 11))
        self.layout().addWidget(self.summary)
        return self.summary

    def _body(self) -> QVBoxLayout:
        if self.body is None:
            self.body = QWidget()
            b = QVBoxLayout(self.body)
            b.setContentsMargins(0, 2, 0, 0)
            b.setSpacing(4)
            self.layout().addWidget(self.body)
        return self.body.layout()

    def add_row(self, line: str) -> Row:
        """One finding (rich text); its actions go to the row's end."""
        row = Row(line, self.link)
        self.rows.append(row)
        self._body().addWidget(row)
        return row

    def add_fold(self, words: str, href: str, is_open: bool) -> QLabel:
        """A link that opens more ("Your notes ▸")."""
        lab = _label(f"<a href='{_e(href)}'>{_e(words)} {'▾' if is_open else '▸'}</a>",
                     self.link, "ink_soft", 11)
        self._body().addWidget(lab)
        return lab

    def add_foot(self, short: str, longer: str, is_open: bool) -> QLabel:
        """One faint line, with **why ▸** opening ``longer`` (rich text)."""
        self.foot = _label(f"{_e(short)} · <a href='why'>why {'▾' if is_open else '▸'}</a>",
                           self.link, "ink_faint", 10)
        self.foot.setObjectName("testCardFoot")
        self._body().addWidget(self.foot)
        self.why = None
        if is_open:
            self.why = _label(longer, self.link, "ink_faint", 10)
            self.why.setObjectName("testCardWhy")
            self._body().addWidget(self.why)
        return self.foot


class ResultCard(Card):
    """One Tests result (T4: the same card whoever made it)."""

    def __init__(self, panel: Any, res: Dict[str, Any], text: str, is_open: bool):
        super().__init__(self._link)
        from src.ui import tests_cards
        self.panel, self.res, self.is_open = panel, res, is_open
        title = res.get("test_title") or ct.TITLES.get(res.get("kind", ""),
                                                        str(res.get("kind", "")).capitalize())
        sign = SIGNS.get(res.get("kind"), "")
        arrow = "▾" if is_open else "▸"
        self.set_head(" ".join(b for b in (arrow, sign, title) if b), chip_text(res),
                      self._toggle, DISMISS_TIP.format(chapter=_chapter_word()))
        self.head.setToolTip(("Fold this result" if is_open else "Open this result")
                             + f": {title}")
        self.add_sub(" · ".join(b for b in (read_text(res), when(res)) if b))
        pre, body, post = tests_cards.card_lines(panel, res, text)
        if not is_open:
            words = summary(res, body)
            if words:
                self.add_summary(words)
            return
        foot = [line for line in body if is_foot(line)]
        rows = [line for line in body if not is_foot(line)]
        notes: List[str] = []
        if res.get("by") == ct.NEEDS and len(rows) > 1:  # one line and Change…
            rows, notes = rows[:1], rows[1:]
        last = [line for line in post if "href='another:" in line]   # L.4: at the card's end
        post = [line for line in post if line not in last]
        for line in pre + rows + post:
            self.add_row(line)
        k = key(res)
        if notes:
            self.add_fold("Your notes", "notes", k in _SHOWN["notes"])
            if k in _SHOWN["notes"]:
                for line in notes:
                    self.add_row(line)
        if foot:
            self.add_foot(FOOT, "<br>".join(foot), k in _SHOWN["why"])
        self._add_also(panel, res, text)
        for line in last:
            self.add_row(line)

    def _add_also(self, panel: Any, res: Dict[str, Any], text: str) -> None:
        """L.4: the other readings of the same words, each under its own
        model's name, open the first time, folded when opened again."""
        others = res.get("_also") or []
        if not others:
            return
        from src.ai import second_reading
        from src.ui import second_reading_ui, tests_cards
        is_open = second_reading.group_key(res) in _SHOWN["also"]
        for other in others:
            detail = second_reading_ui.also_detail(other)
            lab = _label(f"<a href='also'>{_e(second_reading_ui.also_words(other))} "
                         f"{'▾' if is_open else '▸'}</a>"
                         + (f" <span style='color:{PALETTE['ink_faint']}'>· {_e(detail)}"
                            "</span>" if detail else ""), self.link, "ink_soft", 11)
            lab.setObjectName("testCardAlso")
            lab.setToolTip(("Fold" if is_open else "Open") + " the reading by "
                           + second_reading.short(other))
            self._body().addWidget(lab)
            if is_open:
                pre, body, post = tests_cards.card_lines(panel, other, text)
                for line in pre + [b for b in body if not is_foot(b)] + post:
                    self.add_row(line)

    def _toggle(self) -> None:
        _SHOWN["open"][key(self.res)] = not self.is_open
        _redraw(self.panel)

    def _link(self, href: str) -> None:
        k = key(self.res)
        if href == "dismiss":
            dismiss(self.panel, self.res)
        elif href in ("why", "notes"):
            _SHOWN[href].symmetric_difference_update({k})
            _redraw(self.panel)
        elif href == "also":                       # L.4
            from src.ai import second_reading
            _SHOWN["also"].symmetric_difference_update({second_reading.group_key(self.res)})
            _redraw(self.panel)
        else:
            from src.ui import tests_cards
            tests_cards.on_link(self.panel, href)


class RunningCard(Card):
    """A test under way: the same head, a progress line, Cancel."""

    def __init__(self, panel: Any, run: Dict[str, Any]):
        def link(href: str) -> None:
            from src.ui import tests_cards
            tests_cards.on_link(panel, href)
        super().__init__(link)
        title = run.get("test_title") or ct.TITLES.get(run.get("kind"), "")   # Z.16
        who = run.get("short") or run.get("model") or "the model"
        self.set_head(" ".join(b for b in (SIGNS.get(run.get("kind"), ""), title) if b), who)
        what, chapter = run.get("what") or "", run.get("title") or ""
        read = f"{what} from “{chapter}”" if what and chapter else what or run.get("about", "")
        self.progress = self.add_row(f"Reading {_e(read)} with {_e(who)}… "
                                     "<a href='cancel'>Cancel</a>")
        if run.get("beside"):                     # L.4: a second reading
            self.layout().addWidget(_label(_e(
                f"A second reading, to show beside {run['beside']}'s."
                + (" On this computer: it is loaded once the model before it is let go (one "
                   "at a time)." if run.get("on_device") else "")),
                self.link, "ink_faint", 10))
        if run.get("waiting"):
            self.layout().addWidget(_label(
                "Waiting for the on-device model: another program is using it (one model at "
                "a time). This starts when it ends.", self.link, "ink_faint", 10))


def _chapter_word() -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(None, "chapter")
    except Exception:
        return "chapter"


# ── In the Companion ───────────────────────────────────────────────────

def install(panel: Any, section: Any) -> None:
    """The call line in ``tests_cards.install``: the cards' box, under the
    Tests heading; C.1's one label is kept, hidden, with the same words."""
    box = QWidget()
    box.setObjectName("testCards")
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(GAP)
    section.body_layout.addWidget(box)
    panel.tests_cards_box = box
    label = getattr(panel, "tests_label", None)
    if label is not None:
        label.hide()


def _redraw(panel: Any) -> None:
    from src.ui import tests_cards
    tests_cards.draw(panel)


def dismiss(panel: Any, res: Dict[str, Any]) -> bool:
    """✕: off the list for now. Nothing stored is touched: a kept reading
    comes back when the chapter is opened again."""
    before = len(panel._tests)
    gone = [res] + list(res.get("_also") or [])      # L.4: the card's every reading
    panel._tests = [r for r in panel._tests if not any(r is g for g in gone)]
    _SHOWN["open"].pop(key(res), None)
    _redraw(panel)
    return len(panel._tests) < before


def _is_open(res: Dict[str, Any], i: int) -> bool:
    chosen = _SHOWN["open"].get(key(res))
    return chosen if chosen is not None else i < OPEN_NEWEST


def toggle_earlier(panel: Any) -> None:
    _SHOWN["earlier"] = not _SHOWN["earlier"]
    _redraw(panel)


def draw(panel: Any, text: str) -> None:
    """The call line in ``tests_cards.draw``: the cards, newest first."""
    box = getattr(panel, "tests_cards_box", None)
    if box is None or not _alive(box):
        return
    try:
        _draw(panel, box, text)
    except Exception as e:                        # the hidden label still has every word
        print(f"[tests] cards not drawn: {e}")


def _draw(panel: Any, box: QWidget, text: str) -> None:
    from src.ui import companion_views, tests_cards
    lay = box.layout()
    while lay.count():
        item = lay.takeAt(0)
        w = item.widget()
        if w is not None:
            w.hide()
            w.setObjectName("")                   # never found again while it waits to go
            for child in kids(w, QWidget):
                child.setObjectName("")
            w.deleteLater()                       # a link may be calling from inside it
    cards = tests_cards.top(panel)                # L.4: a second reading shares its card
    companion_views.sync_tests(panel, len(cards))
    run, status = panel._tests_running, panel._tests_status
    if status:
        s = _label(_e(status), lambda h: None)
        s.setObjectName("testsStatus")
        lay.addWidget(s)
    if run is not None:
        lay.addWidget(RunningCard(panel, run))
    shown = cards[:tests_cards.SHOWN]
    first = OPEN_NEWEST + FOLDED
    for i, res in enumerate(shown[:first]):
        lay.addWidget(ResultCard(panel, res, text, _is_open(res, i)))
    earlier = shown[first:]
    if earlier:
        arrow = "▾" if _SHOWN["earlier"] else "▸"
        e = _label(f"<a href='earlier'>Earlier ({len(earlier)}) {arrow}</a>",
                   lambda h, p=panel: toggle_earlier(p), "ink_soft", 11)
        e.setObjectName("testsEarlier")
        e.setToolTip("Earlier results: open or fold them")
        lay.addWidget(e)
        if _SHOWN["earlier"]:
            for j, res in enumerate(earlier):
                lay.addWidget(ResultCard(panel, res, text, _is_open(res, first + j)))
    if len(cards) > len(shown):
        n = len(cards) - len(shown)
        lay.addWidget(_label(_e(f"{n} older result{'s' if n != 1 else ''} not shown."),
                             lambda h: None, "ink_faint", 10))
    relayout(box)


def cards_of(panel: Any) -> List[QFrame]:
    """The cards drawn now (tests and the harness)."""
    box = getattr(panel, "tests_cards_box", None)
    if box is None or not _alive(box):
        return []
    lay = box.layout()
    return [lay.itemAt(i).widget() for i in range(lay.count())
            if lay.itemAt(i).widget() is not None
            and lay.itemAt(i).widget().objectName() == "testResultCard"]


def forget() -> None:
    """Back to nothing opened (tests; a new run of the app starts so)."""
    _SHOWN["open"].clear()
    _SHOWN["why"].clear()
    _SHOWN["notes"].clear()
    _SHOWN["earlier"] = False
    _SHOWN["also"].clear()

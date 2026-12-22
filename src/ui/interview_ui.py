"""An interview brought in, on screen (piece Z.9): Revise ▸ Attributions ▸
Sources, a true story only.

* **More ▾ ▸ Bring in the interview…** (under the list, for the chosen
  source, a person or a recording): the same files and the same reading as
  a podcast's transcript (``transcript_import``); a box shows the speakers,
  the length and the first lines before anything is kept; a second one
  asks before taking the first's place and lists the picked quotes that
  are not in the new one.
* **The source's page** gains one line when it has an interview,
  "Interview: 3,100 words, 42 minutes · Read…", and under it the quotes
  picked from it, each with Remove.
* **Read…** opens a window of the turns, read only. Select words ▸ **Pick
  as a quote** keeps them with who said them and when.

The interview is private: nothing here sends it anywhere, and nothing
outside the writer's own screens shows it. No model.
"""

from __future__ import annotations

import html
from typing import Any, Callable, Dict, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QApplication, QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout,
                             QLabel, QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout)

from src.data import interviews as iv

ENTRY = "Bring in the interview…"
ENTRY_TIP = ("Attach an interview's transcript to this source (captions, plain text or a "
             "Word document): read it and pick quotes from it. It stays on this computer: "
             "never sent to a model, never exported.")
TITLE = "Bring in the interview"
READ = "Read…"
PICK = "Pick as a quote"
PRIVATE = "🔒 The interview stays on this computer: never sent to a model, never exported."
KINDS = ("person", "recording")


def _tell(parent: Any, text: str) -> None:
    if QApplication.instance() is None:
        return
    QMessageBox.warning(parent, TITLE, text)


def _clock(at: Any) -> str:
    if not isinstance(at, (int, float)):
        return ""
    s = int(at)
    h, m, sec = s // 3600, (s // 60) % 60, s % 60
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


# ── More ▾ ▸ Bring in the interview… ──────────────────────────────────

def add_entry(menu: Any, tab: Any) -> Any:
    """The entry in the Sources list's More ▾ (``sources_view.SourcesPart``),
    enabled for a chosen person or recording."""
    act = menu.addAction(ENTRY)
    act.setToolTip(ENTRY_TIP)
    act.triggered.connect(lambda _c=False: bring_in(tab))
    menu.aboutToShow.connect(lambda: act.setEnabled(offered(tab)))
    return act


def offered(tab: Any) -> bool:
    try:
        from src.data import sources_store as store
        sid = tab.selected_source()
        s = store.get(tab._project(), sid) if sid else None
        return s is not None and s.get("type", "person") in KINDS
    except Exception as e:                                  # noqa: BLE001
        print(f"[interview] {e}")
        return False


def pick_file(parent: Any) -> str:
    from src.data import transcript_import as ti
    path, _ = QFileDialog.getOpenFileName(parent, TITLE, "", ti.OPEN_FILTER)
    return path or ""


def preview_text(entry: Dict[str, Any], gone: List[Dict[str, Any]], replacing: bool) -> str:
    """What the box says before anything is kept (HTML)."""
    esc = html.escape
    out = [f"<b>{esc(entry.get('name') or 'The interview')}</b>: {esc(iv.describe(entry))}."]
    people = iv.speakers(entry)
    if people:
        out.append("Speakers: " + "; ".join(
            f"{esc(who)} ({turns} turn{'s' if turns != 1 else ''}, {n:,} words)"
            for who, turns, n in people[:8]) + ("; …" if len(people) > 8 else "") + ".")
    first = iv.paras(entry)[:3]
    if first:
        out.append("It starts:<br>" + "<br>".join(
            f"<i>{esc(p.get('who') or '')}</i> {esc(_cut(str(p.get('text') or ''), 160))}"
            for p in first))
    if replacing:
        out.append("It takes the place of the interview this source has. The quotes you "
                   "picked that are still in the new one are kept.")
        if gone:
            out.append(f"<b>Not in the new one, so they go ({len(gone)}):</b><br>" + "<br>".join(
                f"“{esc(_cut(str(p.get('text') or ''), 120))}”" for p in gone[:10])
                + ("<br>…" if len(gone) > 10 else ""))
    out.append(esc(PRIVATE))
    return "<br><br>".join(out)


def _cut(text: str, n: int) -> str:
    t = " ".join(text.split())
    return t if len(t) <= n else t[:n - 1].rsplit(" ", 1)[0] + " …"


def _ask(parent: Any, text: str, replacing: bool) -> bool:
    if QApplication.instance() is None:
        return False
    box = QDialog(parent)
    box.setWindowTitle(TITLE)
    lay = QVBoxLayout(box)
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.RichText)
    label.setWordWrap(True)
    lay.addWidget(label)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
    ok = buttons.addButton("Replace the interview" if replacing else "Bring it in",
                           QDialogButtonBox.ButtonRole.AcceptRole)
    ok.setDefault(not replacing)
    buttons.accepted.connect(box.accept)
    buttons.rejected.connect(box.reject)
    lay.addWidget(buttons)
    box.setMaximumWidth(640)
    return box.exec() == QDialog.DialogCode.Accepted


def bring_in(tab: Any, path: str = "",
             ask: Optional[Callable[[str, bool], bool]] = None) -> bool:
    """Read a file and keep it as the chosen source's interview, after the
    box. True when it was kept."""
    from src.data import sources_store as store
    from src.data import transcript_import as ti
    try:
        project, sid = tab._project(), tab.selected_source()
        if project is None or not sid or store.get(project, sid) is None:
            return False
        st = iv.state(project)
        if st == iv.NEWER:
            _tell(tab, "The interviews were saved by a newer version of the app: shown, "
                       "not changed.")
            return False
        if st == iv.UNREADABLE:
            _tell(tab, f"“{iv.path(project).name}” could not be read, so it was set aside "
                       "and nothing was written over it.")
            return False
        path = path or pick_file(tab)
        if not path:
            return False
        try:
            entry = iv.from_transcript(ti.read_file(path, project))
        except (ti.TranscriptError, iv.TooLong) as e:
            _tell(tab, str(e))
            return False
        old = iv.get(project, sid)
        _kept, gone = iv.kept_picks(old, entry)
        replacing = old is not None
        if not (ask or (lambda t, r: _ask(tab, t, r)))(preview_text(entry, gone, replacing),
                                                       replacing):
            return False
        if not iv.bring_in(project, sid, entry):
            _tell(tab, "The interview could not be kept; nothing was changed.")
            return False
        part = getattr(tab, "sources_part", None)
        if part is not None:
            load(part.page)
        return True
    except Exception as e:                                  # never escape a slot
        print(f"[interview] {e}")
        return False


# ── The source's page ─────────────────────────────────────────────────

def attach(page: Any) -> None:
    """The page's interview line and its picked quotes, above Used in
    (hidden until the source has an interview)."""
    from src.ui.ui_kit import text_style
    page.interview_line = QLabel()
    page.interview_line.setWordWrap(True)
    page.interview_line.setTextFormat(Qt.TextFormat.RichText)
    page.interview_line.setOpenExternalLinks(False)
    page.interview_line.linkActivated.connect(lambda href, p=page: _clicked(p, href))
    page.interview_line.setVisible(False)
    page.interview_picks = QLabel()
    page.interview_picks.setWordWrap(True)
    page.interview_picks.setTextFormat(Qt.TextFormat.RichText)
    page.interview_picks.setOpenExternalLinks(False)
    page.interview_picks.setStyleSheet(text_style("ink_soft", 12))
    page.interview_picks.linkActivated.connect(lambda href, p=page: _clicked(p, href))
    page.interview_picks.setVisible(False)
    lay = page.layout()
    at = lay.indexOf(page.used_head)
    lay.insertWidget(at, page.interview_picks)
    lay.insertWidget(at, page.interview_line)


def line(entry: Optional[Dict[str, Any]]) -> str:
    """"Interview: 3,100 words, 42 minutes · Read…" ("" with none)."""
    if entry is None:
        return ""
    return f"Interview: {html.escape(iv.describe(entry))} · <a href='read'>{READ}</a>"


def picks_html(entry: Optional[Dict[str, Any]]) -> str:
    rows = []
    for p in iv.picks(entry):
        when = _clock(p.get("at"))
        who = " ".join(x for x in (str(p.get("who") or ""), when) if x)
        rows.append(f"“{html.escape(_cut(str(p.get('text') or ''), 200))}”"
                    + (f" ({html.escape(who)})" if who else "")
                    + f" · <a href='remove:{html.escape(str(p.get('id') or ''))}'>Remove</a>")
    return ("Picked from it:<br>" + "<br>".join(rows)) if rows else ""


def load(page: Any) -> None:
    """Show the page's source's interview (nothing when it has none)."""
    if getattr(page, "interview_line", None) is None:
        return
    entry = iv.get(page.project, page.sid) if page.project is not None and page.sid else None
    text = line(entry)
    page.interview_line.setText(text)
    page.interview_line.setVisible(bool(text))
    picked = picks_html(entry)
    page.interview_picks.setText(picked)
    page.interview_picks.setVisible(bool(picked))


def _clicked(page: Any, href: str) -> None:
    try:
        if href == "read":
            open_reader(page)
        elif href.startswith("remove:"):
            if iv.unpick(page.project, page.sid, href.split(":", 1)[1]):
                load(page)
    except Exception as e:                                  # never escape a slot
        print(f"[interview] {e}")


# ── Read… and Pick as a quote ─────────────────────────────────────────

def turns_text(entry: Optional[Dict[str, Any]]) -> Tuple[str, List[Tuple[int, int, int]]]:
    """The interview as the window shows it, and each turn's words' span in
    that text: (start, end, the turn's index)."""
    parts: List[str] = []
    spans: List[Tuple[int, int, int]] = []
    at = 0
    for i, p in enumerate(iv.paras(entry)):
        head = " ".join(x for x in (str(p.get("who") or ""), _clock(p.get("at"))) if x)
        block = (head + "\n" if head else "")
        start = at + len(block)
        words = str(p.get("text") or "")
        parts.append(block + words)
        spans.append((start, start + len(words), i))
        at = start + len(words) + 2                          # the blank line between turns
    return "\n\n".join(parts), spans


def selection_pick(entry: Optional[Dict[str, Any]], spans: List[Tuple[int, int, int]],
                   start: int, end: int) -> Optional[Tuple[str, str, Any]]:
    """(the words, who, when) for a selection, kept inside the turn it starts
    in (a speaker's name or the next turn is never part of a quote)."""
    if end <= start:
        return None
    ps = iv.paras(entry)
    for s, e, i in spans:
        if s <= start < e or (start < s < end):
            a, b = max(start, s), min(end, e)
            words = str(ps[i].get("text") or "")[a - s:b - s].strip()
            if not words:
                return None
            return words, str(ps[i].get("who") or ""), ps[i].get("at")
    return None


class ReadWindow(QDialog):
    """The interview, read only; select words and Pick as a quote."""

    def __init__(self, page: Any):
        super().__init__(page)
        from src.data import sources_store as store
        self.page = page
        self.project, self.sid = page.project, page.sid
        s = store.get(self.project, self.sid) or {}
        self.setWindowTitle(f"Interview: {store.shown_name(s) if s else ''}")
        self.entry = iv.get(self.project, self.sid)
        lay = QVBoxLayout(self)
        self.about = QLabel(f"{iv.describe(self.entry)}. {PRIVATE}")
        self.about.setWordWrap(True)
        lay.addWidget(self.about)
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse
                                          | Qt.TextInteractionFlag.TextSelectableByKeyboard)
        text, self.spans = turns_text(self.entry)
        self.view.setPlainText(text)
        self.view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.view.customContextMenuRequested.connect(self._menu)
        lay.addWidget(self.view, 1)
        row = QHBoxLayout()
        self.status = QLabel("Select words a speaker said, then Pick as a quote.")
        self.status.setWordWrap(True)
        row.addWidget(self.status, 1)
        self.pick_btn = QPushButton(PICK)
        self.pick_btn.setToolTip(f"{PICK}: keeps the selected words with who said them and "
                                 "when, under this source.")
        self.pick_btn.clicked.connect(self.pick_selected)
        row.addWidget(self.pick_btn)
        close = QPushButton("Close")
        close.clicked.connect(self.close)
        row.addWidget(close)
        lay.addLayout(row)
        self._fit()

    def _fit(self) -> None:
        screen = self.screen()
        room = screen.availableGeometry() if screen is not None else None
        w = min(760, room.width() - 40) if room is not None else 760
        h = min(560, room.height() - 60) if room is not None else 560
        self.resize(max(320, w), max(240, h))

    def _menu(self, pos) -> None:
        try:
            menu = self.view.createStandardContextMenu()
            menu.addSeparator()
            act = menu.addAction(PICK)
            act.setEnabled(self.view.textCursor().hasSelection())
            act.triggered.connect(lambda _c=False: self.pick_selected())
            menu.exec(self.view.mapToGlobal(pos))
        except Exception as e:                              # never escape a slot
            print(f"[interview] {e}")

    def pick_selected(self) -> Optional[Dict[str, Any]]:
        c = self.view.textCursor()
        got = selection_pick(self.entry, self.spans, c.selectionStart(), c.selectionEnd())
        if got is None:
            self.status.setText("Select words a speaker said first.")
            return None
        words, who, at = got
        made = iv.pick(self.project, self.sid, words, who, at)
        if made is None:
            self.status.setText("Not kept: the words could not be found in the interview, or "
                                "the file could not be written.")
            return None
        self.status.setText(f"Picked: “{_cut(words, 80)}”.")
        try:
            load(self.page)
        except Exception:                                   # noqa: BLE001
            pass
        return made


def open_reader(page: Any) -> Optional[ReadWindow]:
    if iv.get(page.project, page.sid) is None:
        return None
    w = ReadWindow(page)
    w.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    w.show()
    return w


# ── Deleting a source ─────────────────────────────────────────────────

def delete_detail(project: Any, sid: str) -> str:
    """The sentence the delete box adds for a source with an interview."""
    entry = iv.get(project, sid)
    if entry is None:
        return ""
    n = len(iv.picks(entry))
    return (f" It has an interview ({iv.describe(entry)}"
            + (f", {n} quote{'s' if n != 1 else ''} picked" if n else "")
            + "): it goes with the source.")

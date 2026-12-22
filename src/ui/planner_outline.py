"""The chapter outline lives in the Planner (piece D.17).

The AI sidebar's 📋 Chapter Outline tab and Write ▸ Planner ▸ Events
showed the same chapter's beats twice. Now the Planner's Events tab shows
them once, as the outline's beat cards (``OutlinePanel``): tick, edit the
title and the text in place, ↑ ↓ or drag to move, × to remove (asked
first), ✨ to ask Chat about one beat, click to select it, and 📝 Source
for the outline's markdown. Each card also has the event's arc stage and
place on the arc, as the Planner's own rows had. Generate, From Text,
Auto-Order and Clear Plot Arc are where they were.

**What is stored is unchanged.** A chapter keeps ``planning.outline``
(the beats as markdown, ``## [x] Beat 1: title``) and ``planning.events``
(each beat's stage, place on the arc and short text). An event and a
beat are one row when their titles match, as the main window has always
matched them: without "Beat N:" and the "— stage" a generated outline
adds, ignoring case (``norm_title``). Nothing is written when a chapter
opens; an edit writes the same fields as before.

* **One card per beat.** The cards are the outline's beats. An event the
  outline does not have yet (one added in the Planner before this piece)
  is shown after them as a beat, from its own text: shown, not saved,
  until the plan is edited (``outline_for``).
* **The Planner's rows stay as its record of the events** (hidden): its
  arc drawing, Generate, From Text, Auto-Order, Clear Plot Arc, the
  consistency check and the save read them, as before. They follow the
  cards (``_rows_follow``); a renamed beat keeps its event (id, stage,
  arc, text). What the Planner changes itself (an event the chat or the
  Planner's assistant adds, Auto-Order, a beat marked done in the
  Companion) is put into the cards (``push``).
* **The chat keeps working with it.** The main window's
  ``outline_panel`` (and ``chat_widget.outline_panel``) is a
  ``SharedOutline``: the open chapter's cards, behind the same calls the
  outline and writer modes made of the old tab.
* **The old ways in** (the outline tab the chat switched to) open Write's
  side panel at Planner ▸ Events (``show_events``).
"""

from __future__ import annotations

import re
import uuid
from functools import partial
from typing import Any, List, Optional

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QSlider

from src.ui.outline_panel import OutlinePanel, _Beat, _BeatCard, _parse_beats, _serialize_beats
from src.ui.styles import T  # the theme's tokens (N.4)

STAGES = ("exposition", "rising", "climax", "falling", "resolution")
STAGE_SHORT = {"exposition": "Expo", "rising": "Rise", "climax": "Climax",
               "falling": "Fall", "resolution": "Resol"}   # as the Planner's rows say
NO_CHAPTER = "Open a chapter to see its outline"

_PREFIX = re.compile(r"^\s*beat\s+\d+\s*[:\-—]?\s*", re.IGNORECASE)
_STAGE_SUFFIX = re.compile(r"^(.*?)\s+[—\-]\s+(\w+)\s*$")


# ── Titles: when a beat and an event are the same row ──────────────────

def bare_title(title: str) -> str:
    """A beat's title as its event's text: no "Beat N:", no "— stage".
    Repeated ones go too (5 Dec): a beat the chat added as "Beat 4: The
    storm — climax" was shown as "Beat 4: The storm — climax — rising",
    matched no event, and its card had no stage or slider."""
    t = (title or "").strip()
    while True:
        before = t
        t = _PREFIX.sub("", t, count=1).strip()
        m = _STAGE_SUFFIX.match(t)
        if m and m.group(2).lower() in STAGES + ("rising_action", "falling_action"):
            t = m.group(1).rstrip()
        if t == before:
            return t.strip()


def norm_title(title: str) -> str:
    """The key that makes a beat and an event one row (the main window's
    matching since the outline tab was made)."""
    return bare_title(title).lower()


def events_markdown(events: List[Any], start: int = 1) -> str:
    """Events as outline markdown, one beat each (the main window's
    ``_events_to_outline_markdown``, which now calls this). Written in
    ``plan_changes`` since 6 Dec, so a told plan's replace writes the same."""
    from src.ai.plan_changes import outline_markdown
    return outline_markdown(events, start)


def outline_for(chapter: Any) -> str:
    """What the cards show for ``chapter``: its saved outline, and after
    it any event the outline does not have (or, with no outline, every
    event). Shown only; written when the plan is next edited."""
    planning = getattr(chapter, "planning", None)
    if planning is None:
        return ""
    outline = getattr(planning, "outline", "") or ""
    events = list(getattr(planning, "events", None) or [])
    if not outline.strip():
        return events_markdown(events) if events else outline
    _, beats = _parse_beats(outline)
    have = {norm_title(b.title) for b in beats}
    missing = [ev for ev in events if norm_title(getattr(ev, "text", "")) not in have]
    if not missing:
        return outline
    return outline.rstrip("\n") + "\n\n" + events_markdown(missing, start=len(beats) + 1)


# ── The Planner's Events tab ───────────────────────────────────────────

def install(planner: Any, header: QHBoxLayout, list_layout: Any, old_list: Any) -> None:
    """The call line in ``ChapterPlannerWidget._init_ui``: the beat cards
    take the place of the event rows (kept, hidden, as the record)."""
    try:
        panel = OutlinePanel()
        panel.setObjectName("plannerOutline")
        panel.show_add_button = False             # the Planner's + Add adds a beat
        panel.card_extras = partial(_card_extras, planner)
        panel.confirm_remove = partial(_confirm_remove, planner)
        panel.header_frame.hide()                 # the Planner names the chapter
        from src.ui.ui_kit import plain_qss
        panel.mode_btn.setStyleSheet(plain_qss(pad="2px 6px"))
        header.insertWidget(max(0, header.count() - 1), panel.mode_btn)   # before + Add
        panel.setMinimumHeight(150)
        old_list.hide()
        list_layout.addWidget(panel, 1)
        panel.outline_changed.connect(lambda _text, p=planner: _rows_follow(p))
        planner.outline_panel = panel
    except Exception as e:                        # never break the Planner
        print(f"[planner] outline not placed: {e}")


def _panel(planner: Any) -> Optional[OutlinePanel]:
    from PyQt6 import sip
    panel = getattr(planner, "outline_panel", None)
    if panel is None or sip.isdeleted(panel):
        return None
    return panel


def load(chapter_editor: Any) -> None:
    """The call line where a chapter editor loads its chapter: the cards
    show its outline. Nothing is written."""
    planner = getattr(chapter_editor, "planner_widget", None)
    chapter = getattr(chapter_editor, "chapter", None)
    panel = _panel(planner) if planner is not None else None
    if panel is None or chapter is None:
        return
    planner._outline_chapter = chapter
    planner._outline_project = getattr(chapter_editor, "project", None)   # Z.2
    try:
        from src.ui import part_form_ui; part_form_ui.planner_loaded(chapter_editor, panel)   # Z.2
    except Exception as e:                        # never break the Planner
        print(f"[planner] form link: {e}")
    panel.load_chapter(getattr(chapter, "id", None), getattr(chapter, "title", "") or "",
                       outline_for(chapter))


def add_clicked(planner: Any) -> None:
    """The Planner's + Add: a new beat card (its title is typed in it)."""
    panel = _panel(planner)
    if panel is None or not panel.isEnabled():
        planner._add_event_item()                 # no chapter: as before
        return
    panel.add_beat()
    cards = panel.cards()
    if cards:
        panel.select_beat(len(cards) - 1)
        cards[-1].title_input.setReadOnly(False)
        cards[-1].title_input.setFocus(Qt.FocusReason.OtherFocusReason)


def flush(planner: Any) -> None:
    """Write a beat edit still waiting for its pause (before a save, and
    before the chapter's editor goes)."""
    panel = _panel(planner)
    if panel is None:
        return
    timer = getattr(panel, "_autosave_timer", None)
    if timer is not None and timer.isActive():
        timer.stop()
        panel._emit_outline_changed()


def flush_layout(layout: Any) -> None:
    """``flush`` for every chapter editor in ``layout`` (the call line in
    ``ManuscriptEditor._clear_editor``)."""
    try:
        for i in range(layout.count()):
            w = layout.itemAt(i).widget()
            planner = getattr(w, "planner_widget", None) if w is not None else None
            if planner is not None:
                flush(planner)
    except Exception as e:
        print(f"[planner] outline flush: {e}")


def arc_clicked(planner: Any, event_id: str) -> bool:
    """The arc drawing's dot for an event: select its card."""
    panel = _panel(planner)
    if panel is None:
        return False
    row = next((w for w in planner._event_widgets if w.event_id == event_id), None)
    if row is None:
        return False
    key = norm_title(row.text_edit.text())
    for i, beat in enumerate(panel.all_beats()):
        if norm_title(beat.title) == key:
            panel.select_beat(i)
            return True
    return False


def fold_clear(planner: Any) -> None:
    """🗑 Clear (the Planner's conversation's) shows with the conversation
    it clears: folded with it, so the Events tab's new 📝 Source adds no
    button (rule 13)."""
    btn = getattr(planner, "clear_chat_btn", None)
    if btn is not None:
        btn.setVisible(bool(getattr(planner, "_ai_expanded", False)))


# ── A card: the event's stage and place on the arc; renames keep it ────

def _row_for(planner: Any, title: str) -> Any:
    key = norm_title(title)
    if not key:
        return None
    return next((w for w in planner._event_widgets
                 if norm_title(w.text_edit.text()) == key), None)


def _card_extras(planner: Any, card: _BeatCard, index: int, beat: _Beat) -> None:
    state = {"title": beat.title}
    card.title_edited.connect(partial(_title_edited, planner, state))
    card.body_edited.connect(partial(_body_edited, planner, state))
    from src.ui import part_form_ui   # Z.2: a form's card shows what goes in it, in grey
    part_form_ui.card_hint(getattr(planner, "_outline_project", None),
                           getattr(planner, "_outline_chapter", None), card, beat)
    from src.ui import card_sources   # Z.4: Add from a source ▸, a true story only
    card_sources.attach(getattr(planner, "_outline_project", None), card)
    row = _row_for(planner, beat.title)
    if row is None:
        return
    from src.ui.ui_kit import ARC_COLOURS
    stage = row.stage_combo.currentData() or "rising"
    card.number_label.setStyleSheet(
        f"color: {ARC_COLOURS.get(stage, f'{T["accent-ink"]}')}; font-size: 11px; font-weight: 600;")
    line = QHBoxLayout()
    line.setSpacing(4)
    combo = QComboBox(card)
    for s in STAGES:
        combo.addItem(STAGE_SHORT[s], s)
    combo.setCurrentIndex(STAGES.index(stage) if stage in STAGES else 1)
    combo.setToolTip("Arc stage")
    combo.setStyleSheet("font-size: 10px;")
    combo.setMaximumWidth(70)                     # as the Planner's rows had it
    slider = QSlider(Qt.Orientation.Horizontal, card)
    slider.setRange(0, 100)
    slider.setValue(row.arc_slider.value())
    slider.setToolTip("Position on arc")
    slider.setMinimumWidth(50)
    slider.setMaximumWidth(140)
    line.addWidget(combo)
    line.addWidget(slider, 1)
    line.addStretch()
    card.layout().insertLayout(1, line)
    card.stage_combo, card.arc_slider = combo, slider
    combo.currentIndexChanged.connect(partial(_stage_changed, planner, state, card))
    slider.valueChanged.connect(partial(_arc_changed, planner, state))


def _stage_changed(planner: Any, state: dict, card: _BeatCard, _i: int) -> None:
    row = _row_for(planner, state["title"])
    combo = card.stage_combo
    if row is None:
        return
    row.stage_combo.setCurrentIndex(STAGES.index(combo.currentData()))
    card.arc_slider.blockSignals(True)
    card.arc_slider.setValue(row.arc_slider.value())   # the row moves it to the stage's place
    card.arc_slider.blockSignals(False)
    from src.ui.ui_kit import ARC_COLOURS
    card.number_label.setStyleSheet(
        f"color: {ARC_COLOURS.get(combo.currentData(), f'{T["accent-ink"]}')}; "
        "font-size: 11px; font-weight: 600;")
    _rows_to_chapter(planner)


def _arc_changed(planner: Any, state: dict, value: int) -> None:
    row = _row_for(planner, state["title"])
    if row is not None:
        row.arc_slider.setValue(value)
        _rows_to_chapter(planner)


def _title_edited(planner: Any, state: dict, index: int, text: str) -> None:
    """A beat renamed in place keeps its event: the row is renamed as the
    title is typed, so the beat and the event stay one row."""
    bare = (text or "").strip()
    if not bare:
        return
    row = _row_for(planner, state["title"])
    state["title"] = bare
    if row is not None and row.text_edit.text() != bare:
        row.text_edit.setText(bare)
        _rows_to_chapter(planner)


def _body_edited(planner: Any, state: dict, _index: int, markdown: str) -> None:
    """A beat's text edited in place is its event's text too."""
    row = _row_for(planner, state["title"])
    text = (markdown or "").strip()
    if row is not None and row.description_edit.toPlainText() != text:
        row.description_edit.setPlainText(text)
        _rows_to_chapter(planner)


def _confirm_remove(planner: Any, _index: int, beat: _Beat) -> bool:
    """× on a card asks first, as the Planner's 🗑 did (D.14)."""
    from src.ui.ui_kit import confirm_delete
    title = bare_title(beat.title)
    body = "\n".join(beat.body_lines).strip()
    ok = confirm_delete(planner, "beat", title, empty=not (title or body))
    if ok:
        planner._outline_removing = True          # the last one may go too
    return ok


# ── Keeping the Planner's rows (its record of the events) in step ──────

def _event_data(row: Any) -> dict:
    return row.get_data()


def _rows_to_chapter(planner: Any) -> None:
    """The rows into ``planning.events``, as the next save would write
    them (``ChapterEditor.save_to_model``), so the main window's matching
    of beats to events finds the rename, the tick, the stage."""
    chapter = getattr(planner, "_outline_chapter", None)
    planning = getattr(chapter, "planning", None)
    if planning is None:
        return
    from src.models.project import StoryEvent
    planning.events = [
        StoryEvent(id=d.get('id', str(uuid.uuid4())), text=d.get('text', ''),
                   description=d.get('description', ''), completed=d.get('completed', False),
                   stage=d.get('stage', 'rising'), arc_position=d.get('arc_position', 50),
                   order=d.get('order', i))
        for i, d in enumerate(_event_data(w) for w in planner._event_widgets)]


def _rows_follow(planner: Any) -> None:
    """After the cards change: the rows hold the same beats, in the same
    order, ticked the same; a beat's event keeps its id, stage, arc and
    text. A beat with no event gets one; an event whose beat was removed
    goes. An outline with no beats (a slip in 📝 Source) removes nothing,
    unless the last beat was removed with ×."""
    panel = _panel(planner)
    if panel is None:
        return
    removing = getattr(planner, "_outline_removing", False)
    planner._outline_removing = False
    _, beats = _parse_beats(panel.get_outline_text())
    titled = [(b, bare_title(b.title)) for b in beats if bare_title(b.title)]
    rows = list(planner._event_widgets)
    if not titled and not removing:
        return
    free = list(rows)
    match: List[Any] = [None] * len(titled)
    for i, (_b, bare) in enumerate(titled):          # by title
        key = bare.lower()
        row = next((r for r in free if norm_title(r.text_edit.text()) == key), None)
        if row is not None:
            match[i] = row
            free.remove(row)
    unmatched = [i for i, r in enumerate(match) if r is None]
    if unmatched and len(unmatched) == len(free):     # renamed (by the chat or in Source)
        for i, row in zip(unmatched, free):
            match[i] = row
        free = []
    wanted = []
    for (beat, bare), row in zip(titled, match):
        if row is None:
            wanted.append({"id": str(uuid.uuid4()), "text": bare,
                           "description": "\n".join(beat.body_lines).strip(),
                           "completed": beat.checked, "stage": "rising", "arc_position": -1})
        else:
            d = _event_data(row)
            d["text"], d["completed"] = bare, beat.checked
            wanted.append(d)
    current = [_event_data(r) for r in rows]
    same_rows = [d.get("id") for d in wanted] == [d.get("id") for d in current]
    if same_rows:
        changed = False
        for row, d in zip(rows, wanted):
            if row.checkbox.isChecked() != d["completed"]:
                row.checkbox.blockSignals(True)
                row.checkbox.setChecked(d["completed"])
                row.checkbox.blockSignals(False)
                row._update_style()
                changed = True
            if row.text_edit.text() != d["text"]:
                row.text_edit.blockSignals(True)
                row.text_edit.setText(d["text"])
                row.text_edit.blockSignals(False)
                changed = True
        if not changed:
            return
        planner._on_plan_changed()
    else:
        planner.update_events(wanted)
    _rows_to_chapter(planner)


def beat_text_to_event(main_window: Any, chapter_id: str, index: int, title: str,
                       text: str) -> bool:
    """The chat's focused-beat reply as its event's short text (D.18's fix).

    Before, the main window set ``planning.events[index].description``
    and the Planner's rows were not told, so the next save put the old
    text back. Now the open chapter's row for the beat (by its title, as
    a beat and an event are matched) takes the text, and the rows go into
    ``planning.events`` as the save writes them. A chapter not open in
    Write has no rows: its event is set directly, by title, or by position
    as before."""
    try:
        editor = getattr(getattr(main_window, "manuscript_editor", None),
                         "current_chapter_editor", None)
        chapter = getattr(editor, "chapter", None) if editor is not None else None
        planner = getattr(editor, "planner_widget", None) if editor is not None else None
        if chapter is not None and getattr(chapter, "id", None) == chapter_id \
                and _panel(planner) is not None:
            panel = _panel(planner)
            beats = panel.all_beats()
            if 0 <= index < len(beats) and _row_for(planner, beats[index].title) is not None:
                title = beats[index].title       # the card's own title, after the reply
            row = _row_for(planner, title)
            if row is not None:
                if row.description_edit.toPlainText() != text:
                    row.description_edit.setPlainText(text)
                _rows_to_chapter(planner)
                return True
        find = getattr(main_window, "_find_chapter_by_id", None)
        chapter = find(chapter_id) if callable(find) else None
        events = list(getattr(getattr(chapter, "planning", None), "events", None) or [])
        key = norm_title(title)
        event = next((e for e in events if key and norm_title(getattr(e, "text", "")) == key), None)
        if event is None and 0 <= index < len(events):
            event = events[index]
        if event is not None:
            event.description = text
            return True
    except Exception as e:                        # the beat's own text is kept regardless
        print(f"[planner] beat text not set on its event: {e}")
    return False


def push(planner: Any) -> None:
    """What the Planner changed itself (an event added, Auto-Order, a beat
    marked done elsewhere) into the cards: the beats in the events' order,
    ticked as they are, an added event as a new beat. A beat's own text
    and any beat with no event are kept."""
    panel = _panel(planner)
    if panel is None or panel.current_chapter_id() is None:
        return
    try:
        preamble, beats = _parse_beats(panel.get_outline_text())
        before = [(b.checked, b.title, list(b.body_lines)) for b in beats]
        left = list(beats)
        out: List[_Beat] = []
        for row in planner._event_widgets:
            d = _event_data(row)
            text = (d.get("text") or "").strip()
            if not text:
                continue
            key = text.lower()
            beat = next((b for b in left if norm_title(b.title) == key), None)
            if beat is None:
                desc = (d.get("description") or "").strip()
                beat = _Beat(checked=bool(d.get("completed")), title=text,
                             body_lines=desc.splitlines() if desc else [])
            else:
                left.remove(beat)
                beat.checked = bool(d.get("completed"))
            out.append(beat)
        out += left                               # nothing of the outline is lost
        for i, beat in enumerate(out, 1):
            bare = _PREFIX.sub("", beat.title or "", count=1).strip()
            beat.title = f"Beat {i}: {bare}" if bare else f"Beat {i}"
        if [(b.checked, b.title, list(b.body_lines)) for b in out] == before:
            return
        _rows_to_chapter(planner)
        panel.set_outline_text(_serialize_beats(preamble, out))
    except Exception as e:
        print(f"[planner] outline not updated: {e}")


# ── The main window's outline_panel ────────────────────────────────────

class SharedOutline(QObject):
    """``MainWindow.outline_panel`` (and ``chat_widget.outline_panel``):
    the open chapter's beat cards in the Planner, behind the calls the
    chat's outline and writer modes make (``load_chapter``,
    ``get_outline_text``, ``set_outline_text``, ``append_outline_text``,
    ``selected_beat_index``, ``all_beats``, ``update_beat_body``, …) and
    the same two signals. With no chapter open, a spare panel that is
    never shown answers. A signal is answered by the panel that sent it
    (a chapter's last edit, written as its editor goes)."""

    outline_changed = pyqtSignal(str)
    beat_ai_help_requested = pyqtSignal(str, str, str)

    def __init__(self, main_window: Any) -> None:
        super().__init__(main_window)
        self._host = main_window
        self._spare: Optional[OutlinePanel] = None
        self._sender: Optional[OutlinePanel] = None

    def _live(self) -> Optional[OutlinePanel]:
        editor = getattr(getattr(self._host, "manuscript_editor", None),
                         "current_chapter_editor", None)
        planner = getattr(editor, "planner_widget", None) if editor is not None else None
        panel = _panel(planner) if planner is not None else None
        if panel is not None:
            self._wire(panel)
        return panel

    def target(self) -> OutlinePanel:
        from PyQt6 import sip
        if self._sender is not None and not sip.isdeleted(self._sender):
            return self._sender
        panel = self._live()
        if panel is not None:
            return panel
        if self._spare is None:
            self._spare = OutlinePanel()
            self._wire(self._spare)
        return self._spare

    def _wire(self, panel: OutlinePanel) -> None:
        if getattr(panel, "_shared_outline", None) is self:
            return
        panel._shared_outline = self
        panel.outline_changed.connect(
            lambda text, p=panel: self._relay(p, self.outline_changed, text))
        panel.beat_ai_help_requested.connect(
            lambda a, b, c, p=panel: self._relay(p, self.beat_ai_help_requested, a, b, c))

    def _relay(self, panel: OutlinePanel, signal: Any, *args: Any) -> None:
        outer = self._sender
        self._sender = panel
        try:
            signal.emit(*args)
        finally:
            self._sender = outer

    def __getattr__(self, name: str) -> Any:
        if name.startswith("__") or name in ("_host", "_spare", "_sender"):
            raise AttributeError(name)
        return getattr(self.target(), name)


def show_events(main_window: Any) -> bool:
    """Every older way to the outline: Write's side panel at Planner ▸
    Events on the open chapter. With none open, a line in the status bar."""
    try:
        editor = getattr(getattr(main_window, "manuscript_editor", None),
                         "current_chapter_editor", None)
        if editor is None or getattr(editor, "chapter", None) is None:
            from src.models import project_kind as pk
            main_window.statusBar().showMessage(pk.say(None, NO_CHAPTER), 5000)
            return False
        from src.ui import screen_groups
        screen_groups.show(main_window, main_window.manuscript_editor)
        planner = editor.planner_widget
        editor._show_right_panel(planner)
        planner.tab_widget.setCurrentIndex(0)     # Events
        return True
    except Exception as e:
        print(f"[planner] outline not shown: {e}")
        return False

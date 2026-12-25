"""The character interview on screen (piece C.2): the AI Assistant's
**Interview** mode.

The interview is the app's chat (``ChatWidget``) in a new mode, not a new
chat or window. Ways in: Write ▸ Tests ▸ **🎤 Interview ▾** ▸ a character,
**🎤 Interview…** on a character's page in Story ▸ Characters, or Interview
in the chat's Mode list. At the top of the chat, one small panel::

    🎤 Mara ▾   As they are at the end of [the book ▾]
    Model: Cydonia 24B  ⇄ Change…  🗂 Kept ▾

and the mode's line "Answers are the model's guess at how they would speak.
They are not the story." The conversation shows the starting prompts as
links, each answer marked as the model's, the fact check's notes ("this
goes against: …"), **Save to their page** (the character's notes only) and
**Copy**. A question that starts "OOC:" asks the model, out of character,
why it answered as it did.

* **The tier is found when a question is sent** (T2): with no model, the
  plain line with the character's notes and lines (T1), and nothing is
  stored. A model that fails or takes longer than a minute (a wait for the
  on-device model not counted, M.1) gives the same with one sentence why,
  **Try again** and **Change…** (T3).
* **Kept**: each interview, after its first answer, in the project's
  readiness file (``character_interview``); 🗂 Kept ▾ reopens or deletes one
  (deleting asks first). Keeping a 21st asks once before the oldest goes.
* **Late answers are checked** (rule 15): an answer for an interview or a
  project no longer open is dropped.
* Hidden for a real person: no interview in a true story (F.9).

``chat_widget`` has only call lines into this module.
"""

from __future__ import annotations

import weakref
from html import escape
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QComboBox, QLabel, QMenu, QToolButton, QWidget

from src.ai import character_interview as ci
from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ui import seen  # LF.8b
from src.ui.styles import T  # the theme's tokens (N.11)
from src.ui.ui_kit import PALETTE, ElidedLabel, FlowLayout, plain, short_label, text_style
from src.ui.theme import color as _tc, qcolor as _tq

MODE = "interview"
WHO_NONE = "🎤 Choose a character ▾"
AT_END = "As they are at the end of"
KEPT = "🗂 Kept ▾"
REOPEN = "Reopen"
DELETE = "Delete…"
SAVE = "Save to their page"
SAVED = "Saved to their page"
COPY = "Copy"
PAGE_BUTTON = "🎤 Interview…"
LINK = "iv:"

PAGE_TIP = ("Interview: talk with this character in Chat, as they are at a point "
            "you choose. The answers are the model's guess, not the story; Save to their page "
            "puts one in their notes.")


# ── Finding the chat and the project ───────────────────────────────────

def _alive(w: Any) -> bool:
    if w is None:
        return False
    try:
        from PyQt6 import sip
        return not sip.isdeleted(w)
    except Exception:
        return True


def _host(chat: Any) -> Any:
    try:
        return chat.window()
    except Exception:
        return None


def _state(chat: Any) -> Dict[str, Any]:
    st = getattr(chat, "_interview", None)
    if st is None:
        st = {"project": None, "character_id": "", "scope": None, "interview": None,
              "task": None, "timer": None, "pending": None, "said": "", "plain": None,
              "allow_drop": None, "kept": False}
        chat._interview = st
    return st


def _project(chat: Any) -> Any:
    """The interview's project; a project the main window no longer has
    open ends the interview (rule 15)."""
    st = _state(chat)
    host = _host(chat)
    current = getattr(host, "current_project", None) if host is not None else None
    if st["project"] is not None and current is not None and current is not st["project"]:
        _reset(chat, current)
    if st["project"] is None and current is not None:
        st["project"] = current
    return st["project"]


def _reset(chat: Any, project: Any = None) -> None:
    st = _state(chat)
    _stop(chat)
    st.update(project=project, character_id="", interview=None, said="", plain=None,
              allow_drop=None, kept=False, pending=None)


def _character(chat: Any) -> Any:
    st = _state(chat)
    project = _project(chat)
    if project is None or not st["character_id"]:
        return None
    return next((c for c in ct.characters(project) if getattr(c, "id", "") == st["character_id"]),
                None)


def is_on(chat: Any) -> bool:
    try:
        return chat.get_current_mode() == MODE
    except Exception:
        return False


# ── The panel at the top of the chat ───────────────────────────────────

class _Panel:
    """The interview's controls in one chat; ``sync`` keeps the Model line
    current (Change… on the Tests tab or here refreshes both)."""

    def __init__(self, chat: Any):
        self.chat = weakref.ref(chat)
        self.widget = QWidget()
        self.widget.setObjectName("interviewPanel")
        row = FlowLayout(self.widget)
        row.setContentsMargins(0, 2, 0, 2)
        self.who = QToolButton()
        self.who.setText(WHO_NONE)
        self.who.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.who.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        plain(self.who, 12, "3px 9px", bold=True)
        self.who.setToolTip("Who: the character you are talking with. Choosing another starts "
                            "a new interview.")
        self.who_menu = QMenu(self.who)
        self.who_menu.aboutToShow.connect(lambda: self._fill_who())
        self.who.setMenu(self.who_menu)
        self.at = QLabel(AT_END)
        self.at.setStyleSheet(text_style("ink_soft", 11))
        short_label(self.at, "At the end of")
        self.point = QComboBox()
        self.point.setToolTip("As they are at the end of: what they know comes only from here "
                              "and before. Changing it starts a new interview.")
        self.point.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.point.setMinimumContentsLength(8)
        self.point.currentIndexChanged.connect(lambda _i: self._point_changed())
        self.model = ElidedLabel("", least_chars=8)
        self.model.setStyleSheet(text_style("ink_soft", 11))
        self.change = QToolButton()
        self.change.setText("⇄ Change…")
        self.change.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.change.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        plain(self.change, 11, "2px 8px")
        self.change.setToolTip("Change: choose the model for the interview and the tests in "
                               "Feedback, for this session.")
        self.change_menu = QMenu(self.change)
        self.change_menu.aboutToShow.connect(lambda: self._fill_change())
        self.change.setMenu(self.change_menu)
        self.kept = QToolButton()
        self.kept.setText(KEPT)
        self.kept.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.kept.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        plain(self.kept, 11, "2px 8px")
        self.kept.setToolTip("Kept: this character's interviews (the newest 20), to reopen or "
                             "delete.")
        self.kept_menu = QMenu(self.kept)
        self.kept_menu.aboutToShow.connect(lambda: self._fill_kept())
        self.kept.setMenu(self.kept_menu)
        for w in (self.who, self.at, self.point):
            row.addWidget(w)
        row.addWidget(self.model, 1)
        for w in (self.change, self.kept):
            row.addWidget(w)
        self._filling = False
        from src.ui import tests_tab
        tests_tab._ROWS.add(self)                  # Change… refreshes the Model line here too

    def sync(self) -> None:
        try:
            chat = self.chat()
            if chat is None or not _alive(chat):
                return
            st = _state(chat)
            ch = _character(chat)
            self.who.setText(f"🎤 {ch.name} ▾" if ch is not None else WHO_NONE)
            project = st["project"]
            on = ch is not None and ct.offered(project)
            for w in (self.at, self.point, self.kept):
                w.setVisible(on)
            if on:
                self._fill_points(project, st)
                self.kept.setVisible(bool(ci.stored(project, st["character_id"])))
            chosen = ct.choice()
            self.model.setText(f"Model: {chosen.short or chosen.name}" if chosen else
                               "Model: none")
            self.model.short_text = "" if chosen else "No model"   # G.19: shorter before "…"
            self.model.setToolTip(f"Model: {chosen.name}" if chosen else
                                  "Model: none is set up, so the interview can only show your "
                                  "notes. Change… to choose one.")
        except Exception as e:
            print(f"[interview] {e}")

    def _fill_points(self, project: Any, st: Dict[str, Any]) -> None:
        self._filling = True
        try:
            want = (st["interview"] or {}).get("point", ci.END)
            pts = ci.points(project, st["scope"])
            if [self.point.itemData(i) for i in range(self.point.count())] != [k for k, _ in pts] \
                    or [self.point.itemText(i) for i in range(self.point.count())] != \
                    [l for _, l in pts]:
                self.point.clear()
                for key, label in pts:
                    self.point.addItem(label, key)
            i = self.point.findData(want)
            self.point.setCurrentIndex(i if i >= 0 else 0)
        finally:
            self._filling = False

    def _point_changed(self) -> None:
        if self._filling:
            return
        chat = self.chat()
        if chat is None:
            return
        key = self.point.currentData() or ci.END
        set_point(chat, key)

    def _fill_who(self) -> None:
        try:
            self.who_menu.clear()
            chat = self.chat()
            project = _project(chat) if chat is not None else None
            people = _people(chat, project)
            if not ct.offered(project):
                a = self.who_menu.addAction("Hidden in a true story")
                a.setEnabled(False)
                return
            if not people:
                a = self.who_menu.addAction("No characters yet")
                a.setEnabled(False)
                return
            for c in people:
                act = self.who_menu.addAction(c.name)
                act.triggered.connect(lambda _=False, ch=c: start(self.chat(), project, ch))
        except Exception as e:
            print(f"[interview] {e}")

    def _fill_change(self) -> None:
        from src.ui import tests_tab
        tests_tab.fill_change_menu(self.change_menu, lambda: _open_settings(self.chat()))

    def _fill_kept(self) -> None:
        try:
            self.kept_menu.clear()
            chat = self.chat()
            st = _state(chat)
            kept = ci.stored(st["project"], st["character_id"])
            if not kept:
                a = self.kept_menu.addAction("None kept yet")
                a.setEnabled(False)
                return
            for iv in kept:
                sub = self.kept_menu.addMenu(ci.describe(iv))
                a = sub.addAction(REOPEN)
                a.triggered.connect(lambda _=False, i=iv: reopen(self.chat(), i))
                d = sub.addAction(DELETE)
                d.triggered.connect(lambda _=False, i=iv: delete(self.chat(), i))
        except Exception as e:
            print(f"[interview] {e}")


def _people(chat: Any, project: Any) -> List[Any]:
    """The characters, those in the open chapter's highlight first."""
    try:
        from src.ui import tests_tab
        host = _host(chat)
        ce = getattr(getattr(host, "manuscript_editor", None), "current_chapter_editor", None)
        if ce is not None and getattr(ce, "project", None) is project:
            return tests_tab._people_first(ce, project)
    except Exception:
        pass
    return ct.characters(project)


def panel(chat: Any) -> _Panel:
    """The panel, built the first time the mode is used."""
    p = getattr(chat, "_interview_panel", None)
    if p is None:
        p = _Panel(chat)
        chat._interview_panel = p
        layout = chat.content_widget.layout()
        layout.insertWidget(layout.indexOf(chat.mode_description) + 1, p.widget)
        p.widget.hide()
    return p


def mode_changed(chat: Any, on: bool) -> None:
    """The call line in ``ChatWidget._on_mode_changed``."""
    try:
        p = getattr(chat, "_interview_panel", None)
        if on:
            p = panel(chat)
            p.widget.show()
            # Nothing from an interview reaches story memory or a plot arc
            # unless the writer types it there (rule 5).
            chat.remember_btn.setVisible(False)
            chat.add_event_btn.setVisible(False)
            render(chat)
        else:
            if p is not None:
                p.widget.hide()
            chat.remember_btn.setVisible(True)
            chat.add_event_btn.setVisible(bool(chat.last_assistant_message()))
    except Exception as e:
        print(f"[interview] {e}")


# ── Starting, reopening, deleting ──────────────────────────────────────

def open_for(widget: Any, character: Any, scope: Any = "active") -> Optional[Any]:
    """A way in (the Tests tab, a character's page): the AI Assistant shows
    the interview with ``character``. Returns the chat, or None when this
    window has none."""
    try:
        host = widget.window() if widget is not None else None
        chat = getattr(host, "chat_widget", None)
        if chat is None:
            return None
        from src.ui import chat_side; chat_side.show_chat(host)   # D.18: the side panel at Chat
        project = getattr(host, "current_project", None) or getattr(widget, "project", None) \
            or getattr(widget, "_project", None)
        start(chat, project, character, scope)
        return chat
    except Exception as e:
        print(f"[interview] not opened: {e}")
        return None


def _scope_of(project: Any, scope: Any) -> Optional[str]:
    if scope != "active":
        return scope
    try:
        from src.models import project_kind as pk
        return pk.open_manuscript(project)
    except Exception:
        return None


def start(chat: Any, project: Any, character: Any, scope: Any = "active",
          point: str = ci.END) -> None:
    """A new interview with ``character`` in ``chat``."""
    if chat is None:
        return
    try:
        _stop(chat)
        st = _state(chat)
        scope = _scope_of(project, scope)
        st.update(project=project, character_id=getattr(character, "id", "") or "",
                  scope=scope, said="", plain=None, allow_drop=None, kept=False, pending=None)
        label = dict(ci.points(project, scope)).get(point, "") if project is not None else ""
        st["interview"] = ci.new(character, scope, point, label) if character is not None \
            else None
        if not is_on(chat):
            chat.set_mode(MODE)                     # shows the panel and draws
        else:
            render(chat)
        try:
            chat.input_field.setFocus()
        except Exception:
            pass
    except Exception as e:
        print(f"[interview] {e}")


def set_point(chat: Any, point: str) -> None:
    """As they are at the end of …: a new interview from that point (the
    one on screen stays kept)."""
    st = _state(chat)
    iv = st["interview"]
    if iv is None or iv.get("point") == point:
        return
    character = _character(chat)
    if character is None:
        return
    if not iv.get("turns"):
        iv["point"] = point
        iv["point_label"] = dict(ci.points(st["project"], st["scope"])).get(point, "")
        render(chat)
        return
    start(chat, st["project"], character, st["scope"], point)


def reopen(chat: Any, interview: Dict[str, Any]) -> None:
    st = _state(chat)
    _stop(chat)
    st.update(interview=dict(interview, turns=[dict(t) for t in interview.get("turns", [])]),
              scope=interview.get("scope"), said="", kept=True, allow_drop=None, pending=None)
    render(chat)


def _confirm(chat: Any, title: str, text: str) -> bool:
    """A yes/no question (guarded for a test without an application)."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    if QApplication.instance() is None or not _alive(chat):
        return False
    return QMessageBox.question(chat, title, text) == QMessageBox.StandardButton.Yes


def delete(chat: Any, interview: Dict[str, Any]) -> bool:
    """Delete a kept interview, after asking (D.14)."""
    st = _state(chat)
    name = interview.get("name") or "them"
    if not _confirm(chat, "Delete the interview",
                    f"Delete this interview with {name} ({ci.describe(interview)})? "
                    "It can't be brought back."):
        return False
    ok = ci.delete(st["project"], interview.get("character_id", ""), interview.get("id", ""))
    if ok and st["interview"] is not None and st["interview"].get("id") == interview.get("id"):
        character = _character(chat)
        start(chat, st["project"], character, st["scope"])
        st["said"] = "Deleted."
    elif ok:
        st["said"] = "Deleted."
    render(chat)
    return ok


# ── Asking ─────────────────────────────────────────────────────────────

def can_ask(chat: Any) -> bool:
    """A question sent now is asked, not turned down with its words gone (LF.27)."""
    st, project, character = _state(chat), _project(chat), _character(chat)
    return bool(project is not None and ct.offered(project) and character is not None
                and st["interview"] is not None and st["task"] is None)


def send(chat: Any, question: str) -> None:
    """The call line in ``ChatWidget._send_message`` for this mode."""
    try:
        _send(chat, question)
    except Exception as e:                           # never escape a slot
        print(f"[interview] {e}")


def _send(chat: Any, question: str) -> None:
    st = _state(chat)
    question = (question or "").strip()
    project = _project(chat)
    character = _character(chat)
    if not question:
        return
    if project is None or not ct.offered(project):
        st["said"] = ct.TRUE_STORY if project is not None else "Open a project first."
        render(chat)
        return
    if character is None or st["interview"] is None:
        st["said"] = "Choose who to interview first (🎤 at the top)."
        render(chat)
        return
    if st["task"] is not None:
        st["said"] = "One answer at a time: wait for this one, or Cancel it."
        render(chat)
        return
    st["said"] = ""
    from src.ui import interview_voice; interview_voice.at_send(chat)   # T.6: the last answer's line goes
    turn: Dict[str, Any] = {"question": question, "ooc": cp.is_ooc(question)}
    chosen = ct.choice()                             # T2: once, now, by name only
    if chosen is None:
        turn.update(plain=True, notice=ci.NEEDS_MODEL)
        st["interview"]["turns"].append(turn)
        render(chat)
        return
    st["interview"]["turns"].append(turn)
    _start(chat, chosen, turn)


def _start(chat: Any, chosen: ct.Choice, turn: Dict[str, Any]) -> None:
    from src.ui import tests_tab
    from src.ui.background import run_background
    st = _state(chat)
    project, scope, interview = st["project"], st["scope"], st["interview"]
    character = _character(chat)
    point = interview.get("point", ci.END)
    earlier = [t for t in interview["turns"] if t is not turn]
    st["pending"] = {"turn": turn, "model": chosen.name, "short": chosen.short,
                     "waiting": False, "elapsed": 0}

    def work(task):
        llm = ct.build_llm(chosen)
        if llm is None:
            raise tests_tab._Unbuilt()
        if task.stopping:
            return None
        return ci.ask(llm, project, character, scope, point, earlier, turn["question"])

    def done(res, error):
        if st["interview"] is not interview or st["pending"] is None \
                or st["pending"]["turn"] is not turn:
            return                                   # rule 15: not the interview it was for
        _finish(chat)
        if error or res is None:
            unbuilt = error == tests_tab._Unbuilt.MESSAGE
            turn.update(failed=True, notice=ct.why_failed(chosen.name, tests_tab._Error(error),
                                                          unbuilt=unbuilt))
        else:
            gen = res.pop("_generation", "")             # T.6: in memory only, never kept
            turn.update(res)
            _keep(chat)
            from src.ui import interview_voice; interview_voice.after_answer(chat, turn, gen, project, interview)   # T.6: Did that sound like them?
        if _alive(chat):
            render(chat)

    def tick():
        try:
            pend = st["pending"]
            if pend is None or pend["turn"] is not turn:
                return
            from src.ai import device_lock
            waiting = device_lock.waiting()
            if waiting != pend["waiting"]:
                pend["waiting"] = waiting
                render(chat)
            if waiting:
                return                               # M.1's wait is not counted (T3)
            pend["elapsed"] += 1
            if pend["elapsed"] >= ct.LINE_LIMIT_S:
                task = st["task"]
                if task is not None:
                    task.stop()
                _finish(chat)
                turn.update(failed=True, notice=ct.why_failed(chosen.name, timed_out=True))
                render(chat)
        except Exception as e:
            print(f"[interview] {e}")

    timer = QTimer(chat)
    timer.setInterval(1000)
    timer.timeout.connect(tick)
    st["timer"] = timer
    render(chat)
    st["task"] = run_background(work, done, owner=chat, label="interview")
    timer.start()


def _finish(chat: Any) -> None:
    st = _state(chat)
    timer = st.get("timer")
    if timer is not None:
        try:
            timer.stop()
            timer.deleteLater()
        except RuntimeError:
            pass
    st.update(timer=None, task=None, pending=None)


def _stop(chat: Any) -> None:
    """Let a run go (its answer, if it comes, is dropped)."""
    st = _state(chat)
    task = st.get("task")
    if task is not None:
        try:
            task.stop()
            from src.ai import device_lock
            if device_lock.waiting():
                device_lock.cancel_waits()
        except Exception as e:
            print(f"[interview] {e}")
    _finish(chat)


def cancel(chat: Any) -> None:
    st = _state(chat)
    pend = st.get("pending")
    if pend is None:
        return
    _stop(chat)
    turns = (st["interview"] or {}).get("turns", [])
    if pend["turn"] in turns:
        turns.remove(pend["turn"])
    st["said"] = "Cancelled."
    render(chat)


def retry(chat: Any) -> None:
    """Try again: the last question that failed, asked again."""
    st = _state(chat)
    iv = st["interview"]
    if iv is None or st["task"] is not None:
        return
    last = next((t for t in reversed(iv["turns"]) if t.get("failed") or t.get("plain")), None)
    if last is None:
        return
    iv["turns"].remove(last)
    _send(chat, last["question"])


def _ask_to_drop(chat: Any, n: int, name: str) -> bool:
    return _confirm(chat, "Keep the interview",
                    f"You have kept {ci.MAX_KEPT} interviews with {name}. Keep this one and "
                    f"let the oldest {'one' if n == 1 else str(n)} go?")


def _keep(chat: Any) -> None:
    """Keep the interview after an answer: asks once before dropping an
    older one."""
    st = _state(chat)
    project, iv = st["project"], st["interview"]
    if project is None or iv is None:
        return
    drop = ci.would_drop(project, iv)
    if drop and st["allow_drop"] is None:
        st["allow_drop"] = bool(_ask_to_drop(chat, drop, iv.get("name", "them")))
    allow = True if not drop else bool(st["allow_drop"])
    st["kept"] = ci.keep(project, iv, allow_drop=allow)
    if drop and not st["kept"]:
        st["said"] = (f"Not kept: {ci.MAX_KEPT} interviews with {iv.get('name')} are kept "
                      "already. Delete one under 🗂 Kept ▾ to keep this one.")


# ── Links in the conversation ──────────────────────────────────────────

def on_link(chat: Any, href: str) -> bool:
    """The call line in ``ChatWidget._on_chat_link_clicked``: True when the
    link was the interview's."""
    if not (href or "").startswith(LINK):
        return False
    try:
        from src.ui import interview_voice                # T.6: Did that sound like them?
        if interview_voice.on_link(chat, href):
            render(chat)
            return True
        _on_link(chat, href[len(LINK):])
    except Exception as e:
        print(f"[interview] {e}")
    return True


def _on_link(chat: Any, what: str) -> None:
    st = _state(chat)
    kind, _, arg = what.partition(":")
    if kind == "ask":
        starters = _starters(chat)
        i = int(arg) if arg.isdigit() else -1
        if 0 <= i < len(starters):
            _send(chat, starters[i])
    elif kind == "who":
        project = _project(chat)
        c = next((c for c in ct.characters(project) if getattr(c, "id", "") == arg), None)
        if c is not None:
            start(chat, project, c)
    elif kind == "save":
        save(chat, int(arg) if arg.isdigit() else -1)
    elif kind == "copy":
        copy(chat, int(arg) if arg.isdigit() else -1)
    elif kind == "retry":
        retry(chat)
    elif kind == "cancel":
        cancel(chat)
    elif kind == "change":
        p = getattr(chat, "_interview_panel", None)
        if p is not None:
            p.change.showMenu()


def _turn(chat: Any, i: int) -> Optional[Dict[str, Any]]:
    iv = _state(chat)["interview"]
    turns = (iv or {}).get("turns", [])
    return turns[i] if 0 <= i < len(turns) else None


def save(chat: Any, i: int) -> bool:
    """Save to their page: the answer into the character's notes only."""
    st = _state(chat)
    turn = _turn(chat, i)
    character = _character(chat)
    if turn is None or character is None or turn.get("saved") or not turn.get("answer"):
        return False
    if not ci.save_to_page(character, turn):
        return False
    turn["saved"] = True
    if st["kept"]:
        ci.keep(st["project"], st["interview"], allow_drop=True)
    _sync_page(chat, character)
    render(chat)
    return True


def _sync_page(chat: Any, character: Any) -> None:
    """The Characters screen shows the new notes if it shows them, and the
    project is marked changed (saved when the writer saves)."""
    host = _host(chat)
    cw = getattr(host, "characters_widget", None)
    try:
        page = getattr(cw, "current_character_widget", None)
        if page is not None and _alive(page) and getattr(page, "character", None) is character:
            page.notes_edit.blockSignals(True)
            page.notes_edit.setPlainText(character.notes)
            page.notes_edit.blockSignals(False)
        if cw is not None:
            cw.content_changed.emit()
    except Exception as e:
        print(f"[interview] {e}")


def copy(chat: Any, i: int) -> bool:
    turn = _turn(chat, i)
    if turn is None or not turn.get("answer"):
        return False
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        return False
    app.clipboard().setText(turn["answer"])
    turn["copied"] = True
    render(chat)
    return True


def preview(chat: Any, message: str) -> None:
    """👁 Preview in this mode: the interview's own prompt, in the shared
    preview."""
    try:
        st = _state(chat)
        character = _character(chat)
        if character is None or st["interview"] is None:
            return
        m = ci.material(st["project"], character, st["scope"], st["interview"]["point"],
                        about=ci.about_for(st["interview"]["turns"], message))
        ooc = cp.is_ooc(message)
        from src.ui.context_preview_dialog import show_context_preview
        show_context_preview(chat, title="Interview prompt",
                             intro=f"What the model is given to answer as {character.name} "
                                   "(the full prompt; an on-device model is given the shorter "
                                   "one).",
                             system_prompt=ci.system_for(m, ooc),
                             user_block=cp.ooc_question(message) or "<your question here>",
                             conversation_history=ci.history_for(
                                 st["interview"]["turns"], ooc))
    except Exception as e:
        print(f"[interview] {e}")


# ── Drawing ────────────────────────────────────────────────────────────

def _link(href: str, words: str) -> str:
    return (f'<a href="{LINK}{href}" style="color:{seen.read("info", "surface_soft", "card")}; text-decoration:none;">'
            f'{escape(words)}</a>')


def _starters(chat: Any) -> List[str]:
    st = _state(chat)
    character = _character(chat)
    project = st["project"]
    if character is None or project is None:
        return []
    others = [c for c in _people(chat, project) if c is not character]
    point = (st["interview"] or {}).get("point", ci.END)
    return cp.starters(others[0].name if others else "",
                       ci.point_title(project, st["scope"], point))


def _plain_material(chat: Any) -> Dict[str, Any]:
    """Their notes and six of their lines (T1), made once per interview."""
    st = _state(chat)
    if st["plain"] is None:
        character = _character(chat)
        res = ct.needs_model(ct.INTERVIEW, st["project"], character)
        st["plain"] = (res.get("items") or [{}])[0]
    return st["plain"]


def _notes_html(chat: Any) -> str:
    item = _plain_material(chat)
    if not item:
        return ""
    soft = PALETTE["ink_soft"]
    out = [f'<div style="color:{soft}; margin-top:4px;"><b>Your notes on '
           f'{escape(item.get("name", ""))}:</b> {escape(item.get("notes", ""))}</div>']
    lines = item.get("lines") or []
    if lines:
        out.append(f'<div style="color:{soft}; margin-top:2px;"><b>Their lines:</b></div>'
                   + "".join(f'<div style="color:{soft};">“{escape(l)}”</div>' for l in lines))
    return "".join(out)


def _bubble(inner: str, mine: bool = False) -> str:
    if mine:
        style = (f"background-color:{T[seen.FILL]}; color:{_tc('on-primary')}; padding:6px 10px; "
                 "margin:4px 0 4px 40px;")
        return f'<div style="text-align:right;"><span style="{style}">{inner}</span></div>'
    style = (f"background-color:{T['card']}; color:{PALETTE['ink']}; border:1px solid "
             f"{PALETTE['border']}; padding:6px 10px; margin:4px 40px 4px 0;")
    return f'<div style="{style}">{inner}</div>'


def _paras(text: str) -> str:
    return "".join(f'<div style="margin:2px 0;">{escape(p)}</div>'
                   for p in (text or "").split("\n") if p.strip())


def html(chat: Any) -> str:
    """The conversation as it is drawn."""
    st = _state(chat)
    project = _project(chat)
    character = _character(chat)
    soft, warn = PALETTE["ink_soft"], PALETTE["warning_ink"]
    out: List[str] = []
    if project is None:
        out.append(f'<div style="color:{soft};">Open a project to interview a character.</div>')
        return "".join(out)
    if not ct.offered(project):
        out.append(f'<div style="color:{soft};">{escape(ct.TRUE_STORY)}</div>')
        return "".join(out)
    if character is None or st["interview"] is None:
        people = _people(chat, project)
        if not people:
            out.append(f'<div style="color:{soft};">Add a character on the Characters tab to '
                       'interview them.</div>')
        else:
            out.append(f'<div style="color:{soft};">Choose who to interview: '
                       + " · ".join(_link(f"who:{c.id}", c.name) for c in people) + "</div>")
        return "".join(out)
    chosen = ct.choice()
    if chosen is None:
        out.append(f'<div style="color:{warn};">{escape(ci.NEEDS_MODEL)} '
                   f'{_link("change", "Change…")}</div>')
        out.append(_notes_html(chat))
    else:
        links = " · ".join(_link(f"ask:{i}", s) for i, s in enumerate(_starters(chat)))
        out.append(f'<div style="color:{soft};">Start with: {links}<br>'
                   f'Or type any question; start it with OOC: to ask the model why it answered '
                   f'as it did.</div>')
    name = escape(character.name)
    pend = st.get("pending")
    for i, t in enumerate(st["interview"]["turns"]):
        out.append(_bubble(escape(t["question"]), mine=True))
        if pend is not None and pend["turn"] is t:
            what = ("Waiting for the on-device model…" if pend["waiting"] else
                    f"{name} is answering ({escape(pend['short'] or pend['model'])})…")
            out.append(_bubble(f'<span style="color:{soft};">{what}</span> '
                               + _link("cancel", "Cancel")))
            continue
        if t.get("plain"):
            out.append(_bubble(f'<span style="color:{warn};">{escape(t.get("notice", ""))}</span> '
                               + _link("change", "Change…")))
            continue
        if t.get("failed"):
            body = (f'<span style="color:{warn};">{escape(t.get("notice", ""))}</span>'
                    + _notes_html(chat)
                    + f'<div>{_link("retry", "Try again")} · {_link("change", "Change…")}</div>')
            out.append(_bubble(body))
            continue
        who = escape(t.get("short") or t.get("model") or "The model")
        if t.get("ooc"):
            head = f'<b style="color:{seen.read("primary", "surface_soft", "card")};">{who}, out of character:</b>'
        else:
            head = (f'<b style="color:{seen.read("primary", "surface_soft", "card")};">{name}</b> '
                    f'<span style="color:{soft};">({who}\'s guess)</span>')
        body = head + _paras(t.get("answer", ""))
        if t.get("fitted"):                          # L.7: what the model was sent
            body += f'<div style="color:{soft};">{escape(t["fitted"])}</div>'
        for hit in t.get("against") or []:
            body += (f'<div style="color:{warn}; margin-top:2px;">⚠ '
                     f'{escape(cp.against_line(hit))}</div>')
        acts = []
        if not t.get("ooc"):
            acts.append(f'<span style="color:{soft};">{SAVED}</span>' if t.get("saved")
                        else _link(f"save:{i}", SAVE))
        acts.append(_link(f"copy:{i}", "Copied" if t.get("copied") else COPY))
        body += f'<div style="margin-top:3px;">{" · ".join(acts)}</div>'
        from src.ui import interview_voice; body += interview_voice.html_under(chat, t)   # T.6
        out.append(_bubble(body))
    if st.get("said"):
        out.append(f'<div style="color:{soft}; margin-top:4px;">{escape(st["said"])}</div>')
    return "".join(out)


def render(chat: Any) -> None:
    if chat is None or not _alive(chat):
        return
    try:
        p = getattr(chat, "_interview_panel", None)
        if p is not None:
            p.sync()
        if not is_on(chat):
            return
        view = chat.chat_history
        bar = view.verticalScrollBar()
        at_end = bar.value() >= bar.maximum() - 4
        view.setHtml(html(chat))
        if at_end:
            bar.setValue(bar.maximum())
    except Exception as e:
        print(f"[interview] {e}")


def _open_settings(chat: Any) -> None:
    try:
        show = getattr(_host(chat), "_show_settings", None)
        if show is not None:
            show()
    except Exception as e:
        print(f"[interview] {e}")


# ── 🎤 Interview… on a character's page ────────────────────────────────

def attach_page(page: Any, layout: Any) -> Any:
    """The call line on a character's page (Story ▸ Characters), after
    Strengthen: 🎤 Interview…, hidden in a true story."""
    try:
        from PyQt6.QtWidgets import QPushButton
        project = getattr(page, "_project", None)
        btn = QPushButton(PAGE_BUTTON)
        btn.setToolTip(PAGE_TIP)
        btn.setAccessibleName("Interview")
        btn.clicked.connect(lambda _=False: _from_page(page))
        layout.addWidget(btn)
        btn.setVisible(ct.offered(project))
        page.interview_btn = btn
        return btn
    except Exception as e:
        print(f"[interview] {e}")
        return None


def _from_page(page: Any) -> None:
    try:
        page.save_to_model()                         # the notes as typed, into the card
    except Exception:
        pass
    open_for(page, page.character)

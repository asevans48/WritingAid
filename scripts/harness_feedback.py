"""T.1b: the harness's screens for the switch and the chat's question.

No model is built and nothing is written to the writer's settings: the
two ticks are read from a store in memory, the question's state goes
under the harness's scratch HOME. Drawn, not counted (the chat's question
is a line of links in the conversation, not a button; the Data Collection
tab of ``creativeos_settings``, counted, is not its first tab; rule 13):

* ``reply_question``: Write's side panel at Chat, a reply with the line
  "How was this reply? Good · Flat · Rambling · Repeats itself · Off the
  point   Not now" under it;
* ``reply_question_thanks``: the same after Good was clicked ("Thanks:
  noted.");
* ``tuning_settings``: Settings ▸ Data Collection with both ticks on,
  *Delete what was learned…*, and the questions paused ("Paused until … ·
  Ask again"), scrolled to them.

T.1c adds two (drawn, not counted; the link is a text link in the chat's
row of chats, not a button):

* ``look_over``: the Look over replies box with ten invented rows, one
  answered (Rambling), one opened with Show all;
* ``look_over_link``: Write's side panel at Chat with **Look over replies
  (12)** in the row of chats.

T.6 adds two (drawn, not counted; the line is links in the conversation):

* ``interview_question``: Chat in Interview mode beside Write (as C.2's
  ``interview_novel``), an answer with "Did that sound like Mara? Like them · Not like them
  Not now" under it;
* ``look_over_interview``: Look over replies with interview answers among
  the chat's replies, one answered (Like them).

Round 241 draws "Show another way" in ``reply_question`` and adds
``reply_another``; round 243 adds ``interview_side``.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREENS: Dict[str, Tuple[str, str]] = {
    "reply_question": ("panel", "Write side panel: Chat, a reply with How was this reply? "
                                "under it (T.1b)"),
    "reply_question_thanks": ("panel", "Write side panel: Chat, the question answered: "
                                       "Thanks: noted. (T.1b)"),
    "reply_another": ("panel", "Write side panel: Chat, a second reply from Show another way, with "
                               "Keep this one and Keep the first (T (k))"),
    "tuning_settings": ("dialog", "Settings ▸ Data Collection with Tune the model's settings "
                                  "and Ask me about replies, paused (T.1b)"),
    "look_over": ("dialog", "Look over replies: ten invented replies to answer together (T.1c)"),
    "look_over_link": ("panel", "Write side panel: Chat, with Look over replies (12) in the "
                                "row of chats (T.1c)"),
    "interview_question": ("page", "Chat in Interview mode beside Write ▸ Tests, as C.2 draws it: an "
                                   "answer with Did that sound like Mara? under it (T.6)"),
    "interview_side": ("page", "Chat in Interview mode in Write's own side panel, with a "
                       "two-word name (T (s))"),
    "look_over_interview": ("dialog", "Look over replies with interview answers among the "
                                      "chat's replies (T.6)"),
}

IV_ASKS = ["What do you want most?", "What are you most afraid of?", "Who do you trust?"]
IV_ANSWER = ("The tide. Always the tide. I keep it in my head the way other people keep "
             "prayers. Ask me where the sandbar is at four in the morning and I will tell you "
             "without looking. Ask me why I stayed on the pier that night and I will tell you "
             "nothing at all.")

ASKS = ["Where does the Gull go at night?", "What would Wenna say to Tobin at the chapel?",
        "Describe the harbour at low tide.", "Why does the keeper never leave the tower?",
        "Give me the smell of the fish market at dawn.", "How does the storm start?",
        "What is in the drowned bell's crate?", "Who rows out to the marker buoys?",
        "Write the moment Wenna sees the lamps go dark.", "What does Tobin owe the chandler?"]

REPLY = ("Past the breakwater, where Tobin can't see it from the pier. The Gull keeps to the "
         "lee of the island until the tide turns, then slips out between the two marker buoys "
         "with her lamps doused. Wenna has watched it twice from the chapel roof, and both "
         "times it came back before dawn riding lower in the water than when it left.")


def _ticks_on() -> None:
    from src.ai import asking
    from src.ai.sampling import switches
    store = {switches.TUNING: True, switches.QUESTIONS: True}

    class _Store(dict):
        def get(self, key, default=None):
            return dict.get(self, key, default)
    switches._config = lambda: _Store(store)
    home = Path(os.environ["HOME"])
    asking.state_path = lambda: home / "harness_asking.json"


SECOND = ("In the lee of the island, Wenna says, where the pier can't see it. When the tide turns "
          "the Gull comes out past the marker buoys with no lamp lit.")


def _chat(answered: bool, second: bool = False):
    from src.ui import reply_feedback as rf
    from src.ui.chat_widget import ChatWidget
    chat = ChatWidget()
    chat.add_message("You", "Where does the Gull go at night?")
    chat.add_message("Assistant", REPLY)
    chat._feedback_n = 1
    q = {"i": 1, "gen": "sample", "project": None, "reply": None, "done": False, "where": None}
    chat._feedback_q = q
    q["where"] = rf._put(chat, rf.question_html(1, True))
    if answered:
        q["done"] = True
        q["where"] = rf._replace(chat, q["where"], rf.note_html(rf.THANKS))
    if second:                                   # T (k): as another_way.landed draws it
        from src.ui import another_way as aw, chat_confirm
        rf._replace(chat, q["where"], "")
        chat.add_message("Assistant", f"{aw.LEAD}\n\n{SECOND}")
        chat_confirm.choices(chat, "", [(aw.KEEP_THIS, lambda: ""), (aw.KEEP_FIRST, lambda: "")],
                             now=True)
    return chat


def _panel(h: Any, answered: bool, second: bool = False):
    from src.ui.manuscript_editor import ChapterEditor
    project = h._sample_project()
    ed = ChapterEditor(project.manuscript.chapters[0], project=project)
    h._show_full(ed)
    ed.chat_page.take(_chat(answered, second))
    ed._show_right_panel(ed.chat_page)
    return ed, ed.chat_page


def _settings():
    from PyQt6.QtWidgets import QScrollArea, QTabWidget
    from src.ai import asking
    from src.ui.creativeos_settings_dialog import CreativeOSSettingsDialog
    t = time.time()
    for k in range(asking.IGNORED_IN_A_ROW):        # the pause, to show its line
        asking.asked("reply", now=t + k)
        asking.not_now("reply", now=t + k)
    dlg = CreativeOSSettingsDialog()
    tabs = dlg.findChild(QTabWidget)
    for i in range(tabs.count()):
        if tabs.tabText(i) == "Data Collection":
            tabs.setCurrentIndex(i)
    dlg.show()
    for area in dlg.findChildren(QScrollArea):
        if area.isAncestorOf(dlg.tune_sampling_cb):
            area.ensureWidgetVisible(dlg.reply_paused_line)
    return dlg


def _look_over():
    from src.ai import asking
    from src.ui import look_over
    entries = [{"id": f"sample{i}", "kind": "chat", "worth": 1.0, "today": True,
                "task": "general"} for i in range(len(ASKS))]
    texts = {e["id"]: asking.Text(ASKS[i], (REPLY + " ") * (1 + i % 3))
             for i, e in enumerate(entries)}
    pick, read = asking.pick, asking.read
    asking.pick = lambda project, n=10, exclude=(), source=None, now=None: [
        e for e in entries if e["id"] not in set(exclude)][:n]
    asking.read = lambda e, s=None: texts[e["id"]]
    try:
        box = look_over.LookOver(None, project=None, source=object())
    finally:
        asking.pick, asking.read = pick, read
    box.rows[1].choose("rambling")
    box.rows[2]._toggle_all()
    box.show()
    return box


def _link_panel(h: Any):
    from src.ui import look_over
    from src.ui.chat_widget import ChatWidget
    from src.ui.manuscript_editor import ChapterEditor
    project = h._sample_project()
    ed = ChapterEditor(project.manuscript.chapters[0], project=project)
    h._show_full(ed)
    chat = ChatWidget()
    chat.add_message("You", ASKS[0])
    chat.add_message("Assistant", REPLY)
    chat.look_over_link.set_words(look_over.LINK.format(n=12), look_over.LINK_SHORT.format(n=12))
    chat.look_over_link.setVisible(True)
    ed.chat_page.take(chat)
    ed._show_right_panel(ed.chat_page)
    return ed, ed.chat_page


def _look_over_interview():
    from src.ai import asking
    from src.ui import look_over
    entries, texts = [], {}
    for i in range(6):
        iv = i % 2 == 0
        e = {"id": f"sample{i}", "kind": "interview" if iv else "chat", "worth": 1.0,
             "today": True, "task": "spoken" if iv else "general"}
        entries.append(e)
        texts[e["id"]] = (asking.Text(IV_ASKS[(i // 2) % 3], IV_ANSWER, name="Mara Venn")
                          if iv else asking.Text(ASKS[i], REPLY))
    pick, read = asking.pick, asking.read
    asking.pick = lambda project, n=10, exclude=(), source=None, now=None: [
        e for e in entries if e["id"] not in set(exclude)][:n]
    asking.read = lambda e, s=None: texts[e["id"]]
    try:
        box = look_over.LookOver(None, project=None, source=object())
    finally:
        asking.pick, asking.read = pick, read
    box.rows[0].choose("like")
    box.show()
    return box


def _interview_panel(h: Any):
    """T.6: an interview answer with its question line, drawn as C.2 draws
    the interview (Write beside Chat, ``harness_tests_tab._interview``).
    Interview mode inside Write's own side panel needs 635 px high before
    T.6 adds anything, and with a two-word name ("Mara Venn") the row of
    interview controls wraps to three lines at 300 px, 7 px too tall at
    1024 × 600 (both findings for the writer, not this piece's). So it is
    drawn on C.2's own sample (``harness_tests_tab._novel``, "Mara")."""
    from PyQt6.QtWidgets import QSplitter
    from src.ai import character_tests as ct
    from src.ui import interview_chat, interview_voice
    from src.ui.chat_widget import ChatWidget
    from src.ui.manuscript_editor import ChapterEditor
    import harness_tests_tab
    project = harness_tests_tab._novel()
    split = QSplitter()
    ed = ChapterEditor(project.manuscript.chapters[1], project=project)
    chat = ChatWidget()
    split.addWidget(ed)
    split.addWidget(chat)
    split.setStretchFactor(0, 3)
    split.setStretchFactor(1, 1)
    chat.setMinimumWidth(300)
    split.current_project = project
    h._show_full(split)
    choice = ct.choice
    ct.choice = lambda: ct.Choice("Cydonia-24B", "mlx:Cydonia-24B", "session")
    try:
        interview_chat.start(chat, project, project.characters[0])
        st = interview_chat._state(chat)
        turn = {"question": IV_ASKS[0], "answer": IV_ANSWER, "ooc": False,
                "model": "Cydonia-24B", "short": "Cydonia 24B", "against": []}
        st["interview"]["turns"].append(turn)
        interview_voice._state(chat)["q"] = {"i": 1, "turn": turn, "gen": "sample",
                                              "project": None, "done": "",
                                              "name": project.characters[0].name}
        interview_chat.render(chat)
    finally:
        ct.choice = choice
    return split, chat


def _interview_side(h: Any):
    """T (s): the interview in Write's own side panel, "Mara Venn"."""
    from src.ai import character_tests as ct
    from src.ui import interview_chat
    from src.ui.chat_widget import ChatWidget
    from src.ui.manuscript_editor import ChapterEditor
    import harness_tests_tab
    project = harness_tests_tab._novel()
    project.characters[0].name = "Mara Venn"
    ed = ChapterEditor(project.manuscript.chapters[1], project=project)
    h._show_full(ed)
    ed.current_project = project
    chat = ChatWidget()
    ed.chat_page.take(chat)
    ed._show_right_panel(ed.chat_page)
    choice = ct.choice
    ct.choice = lambda: ct.Choice("Cydonia-24B", "mlx:Cydonia-24B", "session")
    try:
        interview_chat.start(chat, project, project.characters[0])
        interview_chat._state(chat)["interview"]["turns"].append(
            {"question": IV_ASKS[0], "answer": IV_ANSWER, "ooc": False, "model": "Cydonia-24B",
             "short": "Cydonia 24B", "against": []})
        interview_chat.render(chat)
    finally:
        ct.choice = choice
    return ed, ed.chat_page


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    _ticks_on()
    if name == "look_over_interview":
        box = _look_over_interview()
        return box, box
    if name == "interview_side":
        return _interview_side(h)
    if name == "interview_question":
        return _interview_panel(h)
    if name == "look_over":
        box = _look_over()
        return box, box
    if name == "look_over_link":
        return _link_panel(h)
    if name == "tuning_settings":
        dlg = _settings()
        return dlg, dlg
    return _panel(h, name == "reply_question_thanks", name == "reply_another")


__all__ = ["SCREENS", "build"]

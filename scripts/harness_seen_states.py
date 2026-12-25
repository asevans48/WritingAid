"""The states of Write that ``tests/test_can_be_seen.py`` looks at (LF.8b).

Run as ``python scripts/harness_seen_states.py`` with ``WRITINGAID_THEME`` set,
it opens an invented chapter in Write, goes through the line, the panel's four
tabs, their menus and what they show once used, and prints one JSON object: for
each state, what ``harness_seen.measure`` finds under its figure. A process of
its own because a theme is chosen once, at start. No model, no project files.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

PROSE = ("The storm broke at dusk. Mara ran to the pier, where Dr. Voss waited. She did not answer. "
         "It was very, very cold. She was almost too tired to think about the letter. "
         "The lanterns burned on the hill. Nobody slept. ") * 6


def main() -> Dict[str, Any]:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["HOME"] = tempfile.mkdtemp()
    import screen_harness as h
    from PyQt6.QtCore import QEvent
    from PyQt6.QtWidgets import QApplication, QDialog, QToolButton
    from src.ui import fonts, icons, styles, theme
    icons.prepare()
    app = QApplication.instance() or QApplication([])
    fonts.apply(app)
    app.setStyleSheet(styles.get_modern_style())
    theme.apply_palette(app)
    QDialog.exec = lambda self, *a, **k: 0
    h._isolate(Path(os.environ["HOME"]))

    import harness_planner
    import harness_seen as seen
    from src.ai.companion import Note
    found: Dict[str, Any] = {}
    h._settle(app)

    def look(name: str, part: Any = None) -> None:
        h._settle(app)
        found[name] = seen.measure(part or ce)

    def menu(name: str, m: Any) -> None:
        m.aboutToShow.emit()
        m.popup(ce.mapToGlobal(ce.rect().center()))
        h._settle(app)
        found["menu " + name] = seen.measure(m)
        subs = [a.menu() for a in m.actions() if a.menu() is not None]
        m.close()
        for i, sub in enumerate(subs[:6]):
            menu(f"{name} {i}", sub)

    from src.models.project import Chapter, WriterProject
    from src.ui.manuscript_editor import ChapterEditor
    project = WriterProject(name="Sample")
    project.manuscript.chapters.append(Chapter(id="c1", number=1, title="Chapter 1", content=PROSE))
    ch = harness_planner.chapter(project)
    ch.content = PROSE
    ch.feedback = [{"id": "a", "title": "The pier", "source": "Notebook", "content": "Too fast here."}]
    ce = ChapterEditor(ch, project=project)
    ce.resize(1440, 1400)                             # tall, so little is scrolled away
    ce.show()
    ce._hide_right_panel()
    look("the line")
    ce.resize(900, 1400)
    look("the line, narrow")
    ce.resize(1440, 1400)
    line = ce.write_ribbon.line
    for name in line.menus:
        line.fill(name)
        menu(name, line.menus[name])

    planner = ce.planner_widget
    ce._show_right_panel(planner)
    h._settle(app)
    look("the line, narrow panel open")
    for name in harness_planner.SCREENS:
        harness_planner.show(planner, name)
        look(name)
        if name == "planner_ask":
            harness_planner.offer(planner)
            look("planner, an event offered")
            for role in ("user", "system", "error"):
                planner._append_to_chat(role, "What is missing?")
            look("planner, a conversation")
    menu("planner more", planner.plan_more_btn.menu())

    panel = ce.companion.panel
    panel.set_notes([Note("pov", "The point of view slips to Voss here.", 0, "He said.")])
    ce._show_right_panel(ce.feedback_widget)
    look("feedback")
    for section in panel.sections.values():
        section.set_open(True)
    look("feedback, sections open")
    panel.views.show(1, remember=False)
    look("feedback, whole book")
    panel.views.show(0, remember=False)
    menu("more reports", ce.feedback_one_way.head.more_btn.menu())
    menu("add", ce.feedback_one_way.readers.add_btn.menu())
    panel.queue.find_btn.click()
    from src.ui import background
    background.wait_all(20000)
    look("feedback, the fixes found")
    ce.feedback_widget.add_feedback_btn.click()
    look("feedback, a new card")
    from src.ui import planner_empty
    real, planner_empty.model_set = planner_empty.model_set, lambda _w: True
    ce.feedback_one_way.readers.look()                    # LF.8c: what is sent, under the question
    look("feedback, a card and a model")
    if os.environ.get("SEEN_PICTURE"):
        ce.feedback_widget.grab().save(os.environ["SEEN_PICTURE"])
    planner_empty.model_set = real

    ce._show_right_panel(ce.preview_tab)
    look("preview")

    from src.ui.chat_widget import ChatWidget
    from src.ui import chat_confirm, reply_feedback
    chat = ChatWidget()
    ce.chat_page.take(chat)
    ce._show_right_panel(ce.chat_page)
    look("chat, empty")
    chat.add_message("You", "Where does the Gull go at night?")
    chat.add_message("Assistant", "Past the **breakwater**, where Tobin can't see `it`.")
    chat.chat_history.append(chat_confirm.question_html(1, "The chat wants to:", ["Add an event"], "Yes", "No"))
    chat.chat_history.append(reply_feedback.question_html(1, True))
    look("chat")
    for i in range(chat.mode_combo.count()):
        chat.mode_combo.setCurrentIndex(i)
        look("chat, " + chat.mode_combo.currentText())
    menu("chat more", ce.findChild(QToolButton, "chatMore").menu())

    # LF.13: Feedback with every section open and something in each, in the panel at its
    # narrowest. Last, since it stands in for what is read from files.
    import harness_feedback_open as full
    import harness_panel_fit
    full.fill(ce, setattr)
    h._settle(app)
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)      # the card added above, let go
    h._settle(app)
    fits: Dict[str, Any] = {"panel": ce.right_panel.width(), "shut": full.shut(ce), "cut": {}}
    for name in full.steps(ce):
        look("feedback, all open, " + name)
        cut = harness_panel_fit.cut_off(ce.right_panel.currentWidget())
        if cut:
            fits["cut"][name] = cut
    found["fits"] = fits
    return found


if __name__ == "__main__":
    got = main()
    print(json.dumps(got))
    sys.stdout.flush()
    os._exit(0)

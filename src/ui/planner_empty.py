"""What Write ▸ Planner ▸ Events says while a chapter has no events (LF.4).

It said "Switch Chat to Writer mode + Output: Outline, and ask for an
outline". Now it says to add one, and a second line says what the Planner's
other button would do (``second_way``): make the list from the chapter's
words once it has enough of them, suggest one until then. The button's name
in it presses that button. When it needs a model and none is set, the line
says so. The buttons themselves are under the list (``planner_plain``, LF.7).

The words follow the manuscript's kind. The line is looked at again when the
Planner is shown, when the window is come back to (from Settings, say) and a
moment after the text changes. Nothing is stored and no model is asked.
"""

from __future__ import annotations

import html
from typing import Any, NamedTuple, Optional

from PyQt6.QtCore import QEvent, QObject, Qt, QTimer
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from src.models import project_kind
from src.ui import kind_words, theme, ui_kit
from src.ui.styles import T

WHAT = "No events yet. Add one, and tick it off when you have written it."
ADD = "+ Add an event"
ENOUGH = 30             # words: with fewer, "Outline from the text" itself says there is not enough
WORDS, SECOND, LINK = "text-body", "text-body-strong", "link-ink"   # read on ``paper`` in both themes
# The coloured button's darker violet: on its usual one Light's white words are 4.47 to 1.
FILL, FILL_OVER = "primary-fill-hover", "primary_ink" if not theme.is_nocturne() else "primary-fill"
PAUSE = 600             # ms after a change to the text before it is looked at again


class Way(NamedTuple):
    button: Any         # the Planner's own: the line presses it
    words: str          # "{button}" is its name
    needs: str          # the same with no model set; "" when it needs none


def has_words(planner: Any) -> bool:
    """The chapter has enough words to make a list from."""
    return len((planner._get_chapter_content() or "").split(None, ENOUGH)) >= ENOUGH


def second_way(planner: Any) -> Way:
    """The other way to fill the list."""
    if has_words(planner):
        return Way(planner.outline_from_text_btn,
                   "Or press {button}: it makes the list from what you have written.", "")
    return Way(planner.generate_events_btn,
               "Or press {button}: a model proposes events, from your plan and your characters.",
               "“{button}” proposes events. It needs a model: choose one in Settings.")


def model_set(planner: Any) -> bool:
    """A model is there for the Planner to ask, by the way its requests go
    (``ChapterEditor._handle_planner_ai_request``). None is built."""
    from src.ai import adapter, task_model
    handler = getattr(planner, "_ai_handler", None)
    if handler is None or adapter.ai_off():
        return False
    if task_model.is_set("plot") or getattr(getattr(handler, "__self__", None), "_llm_client", None):
        return True
    from src.config.ai_config import get_ai_config
    settings = get_ai_config().get_settings()
    return bool(settings.get("enable_local_models")
                and (settings.get("storytelling_model_id") or settings.get("local_model_id")))


class EmptyPlan(QWidget):
    """The words, where the event cards will be."""

    def __init__(self, planner: Any, parent: QWidget):
        super().__init__(parent)
        self.planner = planner
        column = QVBoxLayout(self)
        column.setContentsMargins(4, 4, 4, 4)
        column.setSpacing(ui_kit.GAP)
        self.what = self._line(WORDS)
        column.addWidget(self.what)
        self.other = self._line(SECOND)
        self.other.setTextFormat(Qt.TextFormat.RichText)
        self.other.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                           | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        self.other.linkActivated.connect(self._press)
        column.addWidget(self.other)
        self.look()

    def _line(self, tone: str) -> QLabel:
        label = kind_words.app_text(QLabel(self))
        label.setWordWrap(True)
        label.setStyleSheet(ui_kit.text_style(tone, 12))
        return label

    def look(self) -> None:
        """Say what is true now."""
        project = getattr(self.planner, "_outline_project", None)
        self.what.setText(project_kind.say(project, WHAT))
        try:
            way = second_way(self.planner)
            ready = not way.needs or model_set(self.planner)
        except Exception as e:                    # the first way is always there
            print(f"[planner] the second way: {e}")
            way = None
        self.other.setVisible(way is not None)
        if way is None:
            return
        name = html.escape(ui_kit.full_text(way.button))
        if ready:
            name = f"<a href='press' style='color:{T[LINK]}'>{name}</a>"
        self.other.setText(project_kind.say(project, way.words if ready else way.needs)
                           .replace("{button}", name))
        self.other.setToolTip(project_kind.say(project, way.button.toolTip()))

    def _press(self, _href: str) -> None:
        second_way(self.planner).button.click()

    def event(self, event) -> bool:
        if event.type() in (QEvent.Type.Show, QEvent.Type.WindowActivate):
            self.look()
        return super().event(event)


def shown(planner: Any) -> Optional[EmptyPlan]:
    """The empty state the Planner's list is drawing now, or None."""
    panel = getattr(planner, "outline_panel", None)
    return panel.empty_shown() if panel is not None else None


class _TextWatch(QObject):
    """Looks again when the chapter's text has stopped changing, while the
    Planner is on screen."""

    def __init__(self, planner: Any, editor: Any):
        super().__init__(planner)
        self.planner = planner
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(PAUSE)
        self.timer.timeout.connect(self.look)
        editor.textChanged.connect(self.changed)

    def changed(self) -> None:
        if self.planner.isVisible():
            self.timer.start()

    def look(self) -> None:
        from src.ui import planner_plain
        if self.planner.isVisible():
            planner_plain.look(self.planner)           # and the empty state with it


def watch(chapter_editor: Any) -> None:
    """The call line in ``planner_outline.load``."""
    planner, editor = chapter_editor.planner_widget, getattr(chapter_editor, "editor", None)
    if editor is not None and getattr(planner, "_empty_watch", None) is None:
        planner._empty_watch = _TextWatch(planner, editor)

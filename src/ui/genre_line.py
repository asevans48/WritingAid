"""The Genre line on Prose Profile and the **On purpose** box (piece A.49).

Under the Genre field, one wrapped line says how the genre is read: "Read
as Gothic and Romance." with the link **What these expect…**, which puts
the cards' words in the chat panel (promise, conventions, departures,
sources; a convention the writer breaks on purpose is marked). With no
genre, a genre no card matches, or a kind without genre figures: "No
genre card is read for this." A card file of the writer's that could not
be read is named in the line (rule 15). No model is called.

**On purpose** is the **Do not write** box (``RulesBox``) a second time,
with its own words; it is kept by ``prose_extras.purposes``.
"""

from __future__ import annotations

import html
from typing import Any, Callable, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel

from src.data import genre_cards as gc
from src.ui import theme

NONE_READ = "No genre card is read for this."
LINK = "What these expect…"
PURPOSE_TITLE = "On purpose"
PURPOSE_PLACEHOLDER = "Something you break on purpose (e.g. no happy ending)"
PURPOSE_TIP = ("Add this line. The critique, outline and draft read what your genre usually "
               "expects; what you list here is read as your choice, and the model is asked "
               "whether it lands, not whether it should be there.")
PURPOSE_EMPTY = "Nothing listed."


def purpose_box(box_class: Any, changed: Callable[[], None]) -> Tuple[QLabel, Any]:
    """The heading and the box for **On purpose** (the same class as
    **Do not write**, given its own words)."""
    label = QLabel(PURPOSE_TITLE)
    label.setStyleSheet("font-weight: bold;")
    box = box_class(changed, placeholder=PURPOSE_PLACEHOLDER, tip=PURPOSE_TIP,
                    empty=PURPOSE_EMPTY)
    return label, box


def _cards(project: Any, genre: str) -> List[Any]:
    """The cards for the genre typed now (the field, not the saved
    profile), at most two, none for a kind without genre figures."""
    if project is not None and not gc.reads_genre(project):
        return []
    out = []
    for key in gc.named(genre):
        card = gc.load(key)
        if card is not None:
            out.append(card)
        if len(out) == gc.MOST:
            break
    return out


def line_text(project: Any, genre: str) -> str:
    """The line's words, plain (the tests read these)."""
    cards = _cards(project, genre)
    if not cards:
        return NONE_READ
    return f"Read as {gc.blend(cards).name}."


def chat_text(cards: List[Any], purposes: List[str]) -> str:
    """The cards' words for the chat panel."""
    if not cards:
        return NONE_READ
    stand = gc.standing(cards, purposes)
    parts = [f"**What {gc.blend(cards).name} usually promise the reader** "
             "(the app's genre cards, from criticism and craft writing; questions to "
             "ask, not rules)."]
    for card in cards:
        body = gc.as_text(card, broken=stand.broken.get(card.key, set()))
        md = []
        for i, ln in enumerate(body.split("\n")):
            if i == 0:
                md.append(f"**{ln}**")
            elif ln.startswith("• "):
                md.append("- " + ln[2:])
            elif ln.startswith("   Done otherwise"):
                md.append("  - " + ln.strip())
            else:
                md.append(ln)
        parts.append("\n".join(md))
    tensions = gc.blend(cards).tensions
    if tensions:
        parts.append("**Where the two pull apart**\n" + "\n".join(f"- {t}" for t in tensions))
    if stand.own:
        parts.append("**On purpose, in your words** (matched to no convention; given to the "
                     "model as you wrote them)\n" + "\n".join(f"- {o}" for o in stand.own))
    return "\n\n".join(parts)


def _alive(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return not sip.isdeleted(obj)
    except TypeError:                         # not a Qt object
        return True


class GenreLine(QLabel):
    """The wrapped line under Genre, with its link."""

    def __init__(self, widget: Any, parent=None):
        super().__init__(parent)
        self.w = widget
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setWordWrap(True)
        self.setToolTip("Which genre cards the critique, outline and draft read for this "
                        "genre. The link shows what they expect, in the chat panel.")
        self.linkActivated.connect(lambda _h: self.show_cards())
        self.refresh()

    def _project(self) -> Any:
        """The page's project, else the one in use (as the Kind row reads it)."""
        project = getattr(getattr(self.w, "kind_row", None), "project", None)
        if project is None:
            try:
                from src.models import project_kind as pk
                project = pk.current()
            except Exception:                               # noqa: BLE001
                project = None
        return project

    def _genre(self) -> str:
        edit = getattr(self.w, "genre_edit", None)
        return (edit.text() if edit is not None else "") or ""

    def _purposes(self) -> List[str]:
        box = getattr(self.w, "purpose_box", None)
        return list(getattr(box, "rules", []) or [])

    def cards(self) -> List[Any]:
        return _cards(self._project(), self._genre())

    def refresh(self) -> None:
        self._show_purposes()
        soft = theme.color("text-soft")
        words = html.escape(line_text(self._project(), self._genre()))
        if self.cards():
            words += (f" <a href='cards' style='color:{theme.color('link-ink')}'>"
                      f"{html.escape(LINK)}</a>")
        bad = sorted(gc.problems())
        if bad:
            words += (f"<br>Could not read your card file {html.escape(', '.join(bad))}; "
                      "the app's card is used instead.")
        self.setText(f"<span style='color:{soft}'>{words}</span>")

    def _show_purposes(self) -> None:
        """**On purpose** only for a kind that reads genre cards (a Novel);
        for another kind it is hidden, and any lines it holds are kept."""
        project = self._project()
        shown = project is None or gc.reads_genre(project)
        for name in ("purpose_label", "purpose_box"):
            part = getattr(self.w, name, None)
            if part is not None and part.parentWidget() is not None:
                part.setHidden(not shown)

    def show_cards(self) -> Optional[str]:
        """Put the cards' words in the chat panel; returns them."""
        text = chat_text(self.cards(), self._purposes())
        mw = self.window()
        chat = getattr(mw, "chat_widget", None)
        if chat is None or not _alive(chat):
            return text
        try:
            chat.add_message("Assistant", text)
        except Exception as e:                              # noqa: BLE001
            print(f"[genre line] {e}")
        return text


def attach(widget: Any, insert_after: Callable[..., None]) -> Optional[GenreLine]:
    """Put the line under the Genre field; it follows the field and the kind."""
    edit = getattr(widget, "genre_edit", None)
    if edit is None:
        return None
    line = GenreLine(widget)
    insert_after(edit, line)
    edit.textChanged.connect(lambda *_: line.refresh())
    sig = getattr(widget, "kind_changed", None)
    if sig is not None:
        sig.connect(line.refresh)
    return line


__all__ = ["GenreLine", "attach", "chat_text", "line_text", "purpose_box"]

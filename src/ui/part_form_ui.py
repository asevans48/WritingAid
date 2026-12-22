"""The form a part takes, on screen (piece Z.2; articles_and_papers.md).

The form itself is ``src/data/part_forms.py`` (Z.1). This module puts it
in three places the frame already has:

* **Right-click a part ▸ Form ▸** (the call in
  ``manuscript_tree.add_move_menu``): the part's kind's forms as radio
  entries, **No form**, a line, and **Set this article's length…** (the
  kind's word). Shown only when the part's kind has forms. With several
  parts chosen it sets them all, with one write. The row's tooltip gains
  the form's label (``row_note``); the row itself is not changed.
* **Planner ▸ Events** (the calls in ``planner_outline``): for a part
  with a form and no cards, the empty line is a link, **Start from the
  News story outline**, which adds one empty card for each of the form's
  outline cards through the path ＋ Add takes; with some cards, **Add
  the outline's missing cards** adds only the titles not there. "What
  goes here" is the card's grey placeholder: never the writer's text,
  never saved, never sent. For a part with no form whose kind has forms,
  and no cards, the link is **Choose a form to start from its outline**.
  Once there is a card it is gone. It never changes or removes a card.
* **The count on the status line** (the call in ``runtime_ui.words_text``)
  reads against ``part_forms.target_for``: the writer's own length for the
  part, else the form's, else the kind's, in ``runtime``'s wording. A part
  with no form and no length of its own reads exactly as before.

A Novel, a Video series and a Podcast see none of it. No model.
"""

from __future__ import annotations

from typing import Any, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QMenu, QPushButton, QSpinBox, QVBoxLayout,
)

from src.data import part_forms as pf
from src.data import runtime
from src.models import project_kind as pk

FORM_MENU = "Form"
NO_FORM = "No form"
LENGTH = "Set this {word}'s length…"
LENGTH_TIP = ("This {word}'s own length, in place of the form's usual one (an editor's "
              "limit). Shown on the status line beside the count; never a pass or a fail.")
MENU_TIP = ("The form this {word} takes. Its outline is offered in Planner ▸ Events, and "
            "its usual length is shown beside the count. The text is never changed.")
NO_FORM_TIP = "No form: the {word} is as it was."
START = "Start from the {form} outline"
MISSING = "Add the outline's missing cards"
CHOOSE = "Choose a form to start from its outline"
START_TIP = ("Adds an empty card for each part of the {form} outline. Nothing you have "
             "written is changed.")
UNSAVED = "The form could not be saved (the file beside the project could not be written)."


# ── Which parts ────────────────────────────────────────────────────────

def _word(project: Any, scope: Optional[str]) -> str:
    with pk.as_manuscript(project, scope or None):
        return pk.word(project, "chapter")


def _offered(project: Any, scope: Optional[str]) -> Tuple[pf.Form, ...]:
    if project is None:
        return ()
    return pf.forms_for(pk.kind_of(project, scope or None))


# ── Right-click ▸ Form ▸ ───────────────────────────────────────────────

def add_to_chapter_menu(tree: Any, menu: QMenu) -> Optional[QMenu]:
    """The tree's part right-click (the call in ``manuscript_tree.add_move_menu``):
    Form ▸, only when the part's kind has forms."""
    try:
        project = tree._project()
        target = getattr(tree, "_menu_target", None)
        if project is None or target is None:
            return None
        scope, cid = target[0] or None, target[1]
        forms = _offered(project, scope)
        if not forms:
            return None
        chosen = [c for s, c in (getattr(tree, "_menu_chapters", None) or [(scope, cid)])
                  if (s or None) == scope] or [cid]
        return fill_menu(menu, project, scope, chosen, tree)
    except Exception as e:                        # the menu still opens
        print(f"[part form] no Form menu: {e}")
        return None


def fill_menu(menu: QMenu, project: Any, scope: Optional[str], chapter_ids: List[str],
              tree: Any = None) -> QMenu:
    """Add Form ▸ for ``chapter_ids`` (all in manuscript ``scope``) to ``menu``."""
    word = _word(project, scope)
    sub = menu.addMenu(FORM_MENU)
    sub.menuAction().setData("form")              # its own words: not relabelled
    sub.setToolTipsVisible(True)
    sub.menuAction().setToolTip(MENU_TIP.format(word=word))
    current = {(pf.form_in(project, scope, c) or None) for c in chapter_ids}
    mine = next(iter(current)).key if len(current) == 1 and None not in current else None
    group = QActionGroup(sub)
    group.setExclusive(True)
    for form in _offered(project, scope):
        act = QAction(form.label, sub)
        act.setData(f"form:{form.key}")
        act.setCheckable(True)
        act.setChecked(mine == form.key)
        act.setToolTip(form.about[:1].upper() + form.about[1:] + ".")
        act.triggered.connect(lambda _c=False, k=form.key: choose(tree, project, chapter_ids, k))
        group.addAction(act)
        sub.addAction(act)
    none = QAction(NO_FORM, sub)
    none.setData("form:")
    none.setCheckable(True)
    none.setChecked(current == {None})
    none.setToolTip(NO_FORM_TIP.format(word=word))
    none.triggered.connect(lambda _c=False: choose(tree, project, chapter_ids, None))
    group.addAction(none)
    sub.addAction(none)
    sub.addSeparator()
    length = QAction(LENGTH.format(word=word), sub)
    length.setData("form:length")
    length.setToolTip(LENGTH_TIP.format(word=word))
    length.triggered.connect(lambda _c=False: ask_length(tree, project, scope, chapter_ids))
    sub.addAction(length)
    return sub


def choose(tree: Any, project: Any, chapter_ids: List[str], key: Optional[str]) -> bool:
    """Give the parts the form ``key`` (None: no form), with one write;
    then the list, the Planner and the count are drawn again."""
    try:
        done = pf.set_forms(project, chapter_ids, key)
    except Exception as e:                        # never escape a slot
        print(f"[part form] not set: {e}")
        done = False
    if not done and any(pf.stored_forms(project).get(c) != key for c in chapter_ids):
        _say(tree, UNSAVED)
        return False
    after_change(tree)
    return True


def _say(tree: Any, text: str) -> None:
    try:
        if tree is not None:
            tree.announce(text, undo=False)
    except Exception:
        pass


def after_change(tree: Any) -> None:
    """A form or a length changed: the rows' tooltips, the open part's
    Planner and its count."""
    if tree is None:
        return
    try:
        tree.rebuild()
    except Exception as e:
        print(f"[part form] list: {e}")
    me = getattr(tree, "me", None)
    ce = getattr(me, "current_chapter_editor", None) if me is not None else None
    if ce is None:
        return
    try:
        planner = getattr(ce, "planner_widget", None)
        panel = getattr(planner, "outline_panel", None) if planner is not None else None
        from PyQt6 import sip
        if panel is not None and not sip.isdeleted(panel):
            panel.refresh_cards()
        if hasattr(ce, "_update_word_count"):
            ce._update_word_count()
    except Exception as e:
        print(f"[part form] redraw: {e}")


# ── Set this article's length… ─────────────────────────────────────────

class LengthBox(QDialog):
    """Two whole numbers, from and to, and Use the form's."""

    def __init__(self, parent: Any, project: Any, scope: Optional[str], chapter_id: str):
        super().__init__(parent)
        word = _word(project, scope)
        self.setWindowTitle(LENGTH.format(word=word).rstrip("…"))
        self.use_form = False
        lay = QVBoxLayout(self)
        form = pf.form_in(project, scope, chapter_id)
        about = QLabel(LENGTH_TIP.format(word=word), self)
        about.setWordWrap(True)
        lay.addWidget(about)
        row = QHBoxLayout()
        with pk.as_manuscript(project, scope or None):
            unit = "minutes" if runtime.unit(project) == runtime.MINUTES else "words"
        now = pf.target_for(project, chapter_id) or (None, None)
        self.low, self.high = QSpinBox(self), QSpinBox(self)
        for box, value in ((self.low, now[0]), (self.high, now[1])):
            box.setRange(0, 200000)
            box.setSpecialValueText("—")
            box.setValue(int(value or 0))
        row.addWidget(QLabel("From", self))
        row.addWidget(self.low)
        row.addWidget(QLabel("to", self))
        row.addWidget(self.high)
        row.addWidget(QLabel(unit, self))
        row.addStretch()
        lay.addLayout(row)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel, self)
        back = QPushButton("Use the form's" if form is not None else "Use the usual", self)
        back.setToolTip("Take this length away: the form's usual length (or the kind's) is "
                        "used again.")
        back.setEnabled(pf.own_target(project, chapter_id) is not None)
        back.clicked.connect(self._use_form)
        buttons.addButton(back, QDialogButtonBox.ButtonRole.ResetRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _use_form(self) -> None:
        self.use_form = True
        self.accept()

    def values(self) -> Tuple[Optional[int], Optional[int]]:
        if self.use_form:
            return None, None
        return (self.low.value() or None, self.high.value() or None)


def ask_length(tree: Any, project: Any, scope: Optional[str], chapter_ids: List[str]) -> bool:
    """The box; OK stores the length for each chosen part."""
    if project is None or not chapter_ids:
        return False
    box = LengthBox(tree, project, scope, chapter_ids[0])
    if box.exec() != QDialog.DialogCode.Accepted:
        return False
    low, high = box.values()
    done = False
    for cid in chapter_ids:
        try:
            done = pf.set_part_target(project, cid, low, high) or done
        except Exception as e:                    # never escape a slot
            print(f"[part form] length not set: {e}")
    after_change(tree)
    return done


# ── The row's tooltip ──────────────────────────────────────────────────

def row_note(project: Any, scope: Optional[str], chapter_id: str) -> str:
    """"\\nOp-ed" after a part row's tooltip ("" with no form)."""
    try:
        form = pf.form_in(project, scope, chapter_id)
    except Exception:
        return ""
    return f"\n{form.label}" if form is not None else ""


# ── Planner ▸ Events ───────────────────────────────────────────────────

def planner_loaded(chapter_editor: Any, panel: Any) -> None:
    """The call in ``planner_outline.load``, before the cards are drawn:
    the link for the part's form, for a kind that has forms; None
    otherwise, so a Novel's Planner is as it was."""
    project = getattr(chapter_editor, "project", None)
    chapter = getattr(chapter_editor, "chapter", None)
    cid = getattr(chapter, "id", "") or ""
    if project is None or not cid or not _offered(project, pf._scope(project, cid)):
        panel.form_link = None
        return
    panel.form_link = lambda container, has_beats: _link(panel, project, cid, container,
                                                         has_beats)


def _link(panel: Any, project: Any, cid: str, container: Any, has_beats: bool) -> Optional[QLabel]:
    form = pf.form_of(project, cid)
    if form is None:
        if has_beats:
            return None                           # no standing line in a Planner in use
        return _label(container, CHOOSE, lambda: _choose_menu(panel, project, cid))
    titles = [b.title for b in getattr(panel, "_beats", [])]
    if has_beats and not pf.missing_cards(form, titles):
        return None
    text = MISSING if has_beats else START.format(form=form.label)
    lab = _label(container, text, lambda: add_outline(panel, project, cid))
    lab.setToolTip(START_TIP.format(form=form.label))
    return lab


def _label(container: Any, text: str, work) -> QLabel:
    lab = QLabel(f'<a href="form">{text}</a>', container)
    lab.setObjectName("formLink")
    lab.setTextFormat(Qt.TextFormat.RichText)
    lab.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
    lab.setWordWrap(True)
    lab.setAccessibleName(text)
    lab.setStyleSheet("QLabel { padding: 12px; font-size: 12px; }")
    lab.linkActivated.connect(lambda _href: work())
    return lab


def add_outline(panel: Any, project: Any, cid: str) -> int:
    """Add the form's outline cards that are not there, empty, through the
    path ＋ Add takes. Returns how many were added."""
    form = pf.form_of(project, cid)
    if form is None:
        return 0
    titles = [b.title for b in getattr(panel, "_beats", [])]
    missing = [t for t, _what in pf.missing_cards(form, titles)]
    return panel.add_beats(missing) if missing else 0


def _choose_menu(panel: Any, project: Any, cid: str) -> None:
    """The same choices as Form ▸, as a menu under the link."""
    from PyQt6.QtGui import QCursor
    menu = QMenu(panel)
    scope = pf._scope(project, cid)
    sub = fill_menu(menu, project, scope, [cid], None)
    for act in sub.actions():
        if act.data() in ("form:", "form:length"):
            act.setVisible(False)
    for act in sub.actions():
        if isinstance(act.data(), str) and act.data().startswith("form:") and act.data()[5:]:
            act.triggered.connect(lambda _c=False: panel.refresh_cards())
    sub.exec(QCursor.pos())


def card_hint(project: Any, chapter: Any, card: Any, beat: Any) -> None:
    """The call in ``planner_outline._card_extras``: a card of the form's
    outline with no text shows "what goes here" in grey."""
    if project is None or chapter is None:
        return
    form = pf.form_of(project, chapter)
    if form is None or "".join(getattr(beat, "body_lines", []) or []).strip():
        return
    hint = pf.hint_for(form, getattr(beat, "title", ""))
    body = getattr(card, "body", None)
    if hint and body is not None:
        body.setPlaceholderText(hint)


# ── The count ──────────────────────────────────────────────────────────

def words_label(project: Any, chapter: Any, words: int, text: Optional[str]) -> Optional[str]:
    """The status line's count against the part's own length or its form's
    (``runtime.words_label``'s wording); None when the part has neither,
    so the line is exactly as before."""
    cid = getattr(chapter, "id", "") or ""
    if project is None or not cid:
        return None
    own = pf.own_target(project, cid)
    form = pf.form_of(project, cid)
    if own is None and form is None:
        return None
    t = pf.target_for(project, cid)
    if not t:
        return None
    parts = [f"Words: {words}", runtime.time_part(
        project, words, runtime.timed_words(project, text) if text is not None else None)
        + runtime.break_part(project, text)]
    whose = "your own" if own is not None else form.label
    parts.append(f"target {runtime.fmt_target(project, t)} ({whose})")
    return " · ".join(parts)

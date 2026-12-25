"""The project as the title of the sidebar, its subprojects under it (J.1,
10 Dec).

The writer: "lets organize around projects in the left sidebar … lets have
the main project be a title layer in the sidebar since sub-projects live
underneath. users click the title to get to the main project elements like
the overall timeline, worldbuilding, and characters."
(docs/publishing/subprojects.md, *The sidebar*.)

* :class:`ProjectTitle` is the card at the top of the chapters list, in
  both themes: **PROJECT** in small capitals, the project's name, its size
  (:func:`size_line`) and four links, **Characters · World · Timeline ·
  Encyclopedia**, to screens the app has today (Characters, World, World's
  History & Timeline and Encyclopedia sections: the project's line of tabs
  since decision 37). A click on the card goes to World or Characters,
  whichever was used last
  (World the first time; ``project_title/last``). Its right-click holds
  what is about the whole project. Under 200 px wide the links are one
  **Project ▾** button with the same four entries. In the main window the
  links are rows of the list instead (E.2b, ``screen_rows``); ``LINKS`` and
  ``go`` are what the rows use.
* The card is drawn as chosen while one of the project's screens is
  in front; otherwise the open subproject's row is (:func:`paint_row`).
* A subproject row has a chip with its kind when the project's subprojects
  are of more than one kind (:func:`mark_row`, :func:`paint_row`): the
  name elides first, then the chip is dropped (the kind is in the row's
  tooltip), then the count. A novella's row has its chip always (E.13).
* Since E.13 the project's name is the list's first row (``project_root``),
  so the card does not say it again while that row is there.

Nothing is stored but the last of World and Characters (in the app's
settings); no screen is built and no control moves. The label
``QLabel("Chapters")`` other code holds is kept, hidden, in the card.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QEvent, QObject, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import (QFrame, QLabel, QMenu, QPushButton, QStyle, QStyleOptionViewItem,
                             QVBoxLayout, QWidget)

#: The words for a piece of writing a project holds (J.2's module holds them).
from src.ui import subproject_words as _sw  # noqa: E402
SUBPROJECT = (_sw.ONE, _sw.MANY)
NEW_SUBPROJECT = _sw.NEW
EYEBROW = "Project"
LAST_KEY = "project_title/last"
NARROW = 200                     # under this the links are one "Project ▾" button
COUNT_FROM = 150                 # under this the rows' counts are dropped
LINKS = ("characters", "world", "timeline", "encyclopedia")

CHIP = Qt.ItemDataRole.UserRole + 10       # a subproject row's kind chip ("" for none)
ACTIVE = Qt.ItemDataRole.UserRole + 11     # the open subproject's row


def _deleted(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is None or sip.isdeleted(obj)
    except Exception:
        return obj is None


# ── What the card says ───────────────────────────────────────────────────

def scopes(project: Any) -> List[Optional[str]]:
    """The subprojects: None for the first (the main manuscript), then each
    novella's id."""
    if project is None:
        return []
    return [None] + [getattr(sp, "id", None) for sp in (getattr(project, "subprojects", None)
                                                         or [])]


def kinds(project: Any) -> Dict[Optional[str], str]:
    from src.models import project_kind as pk
    out: Dict[Optional[str], str] = {}
    for scope in scopes(project):
        try:
            out[scope] = pk.kind_of(project, scope)
        except Exception:                                   # noqa: BLE001
            out[scope] = pk.NOVEL
    return out


def shows_chips(project: Any) -> bool:
    """A chip on each row only when the subprojects are of more than one kind."""
    k = kinds(project)
    return len(k) > 1 and len(set(k.values())) > 1


def chip_text(project: Any, scope: Optional[str]) -> str:
    """"Novella" on each of them (E.13); any other kind's name only when the
    subprojects are of more than one."""
    from src.models import project_kind as pk
    said = _sw.kind_label(project, scope, kinds(project).get(scope, pk.NOVEL))
    return said if said == _sw.NOVELLA or shows_chips(project) else ""


def _manuscript(project: Any, scope: Optional[str]) -> Any:
    try:
        return project.get_main_manuscript() if scope is None else \
            project.get_subproject(scope).manuscript
    except Exception:                                       # noqa: BLE001
        return project.manuscript if scope is None else None


def _words(chapters: List[Any]) -> int:
    n = 0
    for ch in chapters:
        w = getattr(ch, "word_count", None)
        if not isinstance(w, int) or w <= 0:
            w = len((getattr(ch, "content", "") or "").split())
        n += w
    return n


def _minutes(project: Any, scope: Optional[str], chapters: List[Any]) -> Optional[float]:
    """The minutes of a subproject of a timed kind (Video series, Podcast),
    else None."""
    from src.data import runtime
    from src.models import project_kind as pk
    try:
        with pk.as_manuscript(project, scope):
            if not runtime.timed(project):
                return None
            return runtime.minutes(project, runtime.chapter_timed_words(project, chapters)[1])
    except Exception:                                       # noqa: BLE001
        return None


def size_line(project: Any) -> str:
    """One subproject: "3 chapters · 9,210 words", or "8 episodes · 96 min"
    for a timed kind. More: "3 subprojects · 84,210 words", with " · 96 min"
    when a timed kind is among them. An empty first manuscript, which has no
    row (E.13), is not counted."""
    if project is None:
        return ""
    from src.models import project_kind as pk
    from src.ui import project_root
    all_scopes = scopes(project) if hasattr(project, "subprojects") else [None]
    stands = project_root.stands_for_first(project)
    if len(all_scopes) <= 1:
        try:
            chapters = list(project.manuscript.chapters)
        except Exception:                                   # noqa: BLE001
            chapters = []
        unit = pk.word(project, "chapter", plural=len(chapters) != 1) or "chapters"
        mins = _minutes(project, None, chapters) if hasattr(project, "subprojects") else None
        if mins is not None:
            return f"{len(chapters)} {unit} · {int(round(mins))} min"
        return f"{len(chapters)} {unit} · {_words(chapters):,} words"
    words, mins, timed = 0, 0.0, False
    for scope in all_scopes:
        ms = _manuscript(project, scope)
        chapters = list(getattr(ms, "chapters", []) or [])
        words += _words(chapters)
        m = _minutes(project, scope, chapters)
        if m is not None:
            timed, mins = True, mins + m
    n = len(all_scopes) - stands
    line = f"{n} {SUBPROJECT[n != 1]} · {words:,} words"
    return line + (f" · {int(round(mins))} min" if timed else "")


def link_words(project: Any) -> Dict[str, str]:
    """The four links, "Characters" in the project's own kind's word ("People"
    for a true story)."""
    chars = "Characters"
    try:
        from src.models import project_kind as pk
        chars = pk.word(project, "characters", plural=True, capital=True) or chars
        if project is not None and pk.kind_of(project, pk.PROJECT) != pk.kind_of(project):
            with pk.as_manuscript(project, None):
                chars = pk.word(project, "characters", plural=True, capital=True) or chars
    except Exception:                                       # noqa: BLE001
        pass
    return {"characters": chars, "world": "World", "timeline": "Timeline",
            "encyclopedia": "Encyclopedia", "changes": "Changes"}   # PC.8: a row under World, not a link


# ── Where the links go ───────────────────────────────────────────────────

def main_window_of(manuscript_editor: Any) -> Any:
    try:
        from PyQt6.QtWidgets import QApplication
        win = manuscript_editor.window()
        if getattr(win, "manuscript_editor", None) is manuscript_editor:
            return win
        for w in QApplication.topLevelWidgets():
            if getattr(w, "manuscript_editor", None) is manuscript_editor:
                return w
    except Exception:                                       # noqa: BLE001
        pass
    return None


def _settings():
    from PyQt6.QtCore import QSettings
    return QSettings("WritingAid", "WritingAid")


def last_used() -> str:
    try:
        v = str(_settings().value(LAST_KEY, "") or "")
    except Exception:                                       # noqa: BLE001
        v = ""
    return v if v in ("world", "characters") else "world"


def remember(which: str) -> None:
    if which in ("world", "characters"):
        try:
            _settings().setValue(LAST_KEY, which)
        except Exception:                                   # noqa: BLE001
            pass


def _section(world: Any, attr: str) -> bool:
    """Choose World's section whose page holds ``world.<attr>``."""
    target = getattr(world, attr, None)
    stack = getattr(world, "stack", None)
    combo = getattr(world, "section_combo", None)
    if target is None or stack is None or combo is None:
        return False
    for i in range(stack.count()):
        page = stack.widget(i)
        if page is target or page.isAncestorOf(target):
            combo.setCurrentIndex(i)
            return True
    return False


def go(mw: Any, where: str) -> bool:
    """Show the project's screen for ``where`` (one of :data:`LINKS`, or
    "card": the last of World and Characters). No screen is built."""
    if mw is None:
        return False
    from src.ui import screen_groups
    if where == "card":
        where = last_used()
    widget = getattr(mw, "characters_widget" if where == "characters" else
                     "worldbuilding_widget", None)
    if widget is None:
        return False
    if where == "timeline":
        _section(widget, "history_widget")
    elif where == "encyclopedia":
        _section(widget, "encyclopedia_widget")
    elif where == "changes":                                # PC.8: World ▸ Changes
        _section(widget, "changes_widget")
    screen_groups.show(mw, widget)
    remember("characters" if where == "characters" else "world")
    return True


def project_screen_in_front(mw: Any) -> bool:
    """One of the project's screens (its line of tabs: Characters, World,
    Prose Profile, Visuals; decision 37) is in front."""
    if mw is None:
        return False
    try:
        from src.ui import screen_groups, screen_lines
        current = screen_groups.current_screen(mw)
        return current is not None and current in screen_lines.project_screens(mw)
    except Exception:                                       # noqa: BLE001
        return False


# ── The card ─────────────────────────────────────────────────────────────

class ProjectTitle(QFrame):
    """The project's title at the top of the chapters list."""

    def __init__(self, label: Optional[QLabel], manuscript_editor: Any, parent=None):
        super().__init__(parent)
        from src.ui import theme
        self.me = manuscript_editor
        self.nocturne = theme.is_nocturne()
        self.chosen = False
        self.rows = None                         # E.2b: the links are rows of the list
        self.setObjectName("projectTitle")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.DefaultContextMenu)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(2)
        self.label = label                       # "Chapters": kept, hidden (other code holds it)
        if label is not None:
            label.setVisible(False)
            lay.addWidget(label)
        from src.ui import fonts
        from src.ui.styles import T
        from src.ui.ui_kit import ElidedLabel
        self.eyebrow = QLabel(EYEBROW)
        self.eyebrow.setProperty("kind_words_skip", True)
        self.name = ElidedLabel()
        self.name.setProperty("kind_words_skip", True)
        self.size = QLabel()                     # a detail: it wraps (narrow rows)
        self.size.setWordWrap(True)
        self.size.setProperty("kind_words_skip", True)
        self.links = QLabel()
        self.links.setWordWrap(True)
        self.links.setTextFormat(Qt.TextFormat.RichText)
        self.links.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                           | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        self.links.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.links.linkActivated.connect(self._link)
        self.menu_button = QPushButton("Project ▾")
        self.menu_button.setToolTip("Project: Characters, World, Timeline, Encyclopedia")
        self.menu_button.setVisible(False)
        self.menu_button.clicked.connect(self._menu_button)
        if self.nocturne:
            fonts.give(self.eyebrow, "eyebrow", f"color: {T['text-soft']}; background: transparent;"
                                                " padding: 0;")
            fonts.give(self.name, "group-title", f"color: {T['text']}; background: transparent;")
            fonts.give(self.size, "metric", f"color: {T['text-soft']}; background: transparent;")
            fonts.give(self.links, "hint", "background: transparent;")
        else:                                    # Light: drawn plainly
            from src.ui.ui_kit import text_style
            self.eyebrow.setStyleSheet(text_style("ink_soft", 10, extra="letter-spacing: 1px;"))
            self.name.setStyleSheet(text_style("ink", 13, extra="font-weight: 600;"))
            self.size.setStyleSheet(text_style("ink_soft", 11))
            self.links.setStyleSheet(text_style("ink", 11))
        f = self.eyebrow.font()
        f.setCapitalization(QFont.Capitalization.AllUppercase)
        self.eyebrow.setFont(f)
        for w in (self.eyebrow, self.name, self.size, self.links, self.menu_button):
            lay.addWidget(w)
        self._style()
        self.refresh()

    # ── drawing ──

    def _style(self) -> None:
        from src.ui.styles import T
        if self.nocturne:
            edge = T["primary"] if self.chosen else T["border"]
            bar = f" border-left: 3px solid {T['primary']};" if self.chosen else ""
            self.setStyleSheet(
                f"QFrame#projectTitle {{ background: {T['card']}; border: 1px solid {edge};"
                f" border-radius: {T['radius-lg']}px;{bar} }}")
        else:
            bar = f" border-left: 3px solid {T['primary']};" if self.chosen else ""
            self.setStyleSheet(f"QFrame#projectTitle {{ background: transparent; border: none;"
                               f"{bar} }}")

    def set_chosen(self, chosen: bool) -> None:
        if chosen != self.chosen:
            self.chosen = chosen
            self._style()

    def _links_html(self) -> str:
        import html
        from src.ui.styles import T
        words = link_words(getattr(self.me, "project", None))
        colour = T["accent-ink"]                 # LF.8b: read on the window
        style = f"color:{colour}; text-decoration:none;"
        return " · ".join(f"<a href='{k}' style='{style}'>{html.escape(words[k])}</a>"
                          for k in LINKS)

    def refresh(self) -> None:
        project = getattr(self.me, "project", None)
        name = getattr(project, "name", "") or ""
        self.name.setText(name)
        from src.ui import project_root
        self.name.setVisible(bool(name) and not project_root.drawn(self.me))   # E.13: it is on its row
        self.size.setText(size_line(project) if project is not None else "")
        self.size.setVisible(project is not None)
        self.links.setText(self._links_html())
        words = link_words(project)
        self.setToolTip(f"{name or 'This project'}: what every {SUBPROJECT[0]} shares. "
                        f"{words['characters']}, World, Timeline, Encyclopedia."
                        "\n\nClick for World or Characters · right-click for more")
        self.setAccessibleName(f"Project {name}")
        self._fit()

    def _fit(self) -> None:
        narrow = self.width() < NARROW
        has = getattr(self.me, "project", None) is not None and self.rows is None
        self.links.setVisible(has and not narrow)
        self.menu_button.setVisible(has and narrow)
        from src.ui import screen_rows; screen_rows.first_line_fits(self)   # E.2b

    def resizeEvent(self, event):                # noqa: N802 (Qt)
        super().resizeEvent(event)
        self._fit()

    def showEvent(self, event):                  # noqa: N802 (Qt): follow the screens
        super().showEvent(event)
        hook = getattr(self.me, "_project_title_hook", None)
        if hook is not None:
            hook()

    # ── doing ──

    def _mw(self) -> Any:
        return main_window_of(self.me)

    def _link(self, where: str) -> None:
        try:
            go(self._mw(), where)
        except Exception as e:                   # noqa: BLE001 never escape a slot
            print(f"[project title] {e}")

    def open_project(self) -> bool:
        try:
            return go(self._mw(), "card")
        except Exception as e:                   # noqa: BLE001
            print(f"[project title] {e}")
            return False

    def link_menu(self) -> QMenu:
        menu = QMenu(self)
        words = link_words(getattr(self.me, "project", None))
        for k in LINKS:
            act = menu.addAction(words[k])
            act.triggered.connect(lambda _c=False, k=k: self._link(k))
        return menu

    def _menu_button(self) -> None:
        menu = self.link_menu()
        menu.exec(self.menu_button.mapToGlobal(self.menu_button.rect().bottomLeft()))

    def mousePressEvent(self, event):            # noqa: N802 (Qt)
        if event.button() == Qt.MouseButton.LeftButton:
            self.open_project()
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event):              # noqa: N802 (Qt)
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.open_project()
            event.accept()
            return
        super().keyPressEvent(event)

    def context_menu(self):
        """What is about the whole project: New subproject…, the project
        critique and the continuity check (also on the first row's menu),
        New group… (J.4) and Add a project as a subproject… (J.12)."""
        me, project = self.me, getattr(self.me, "project", None)
        menu = QMenu(self)
        actions: Dict[Any, Any] = {}
        if project is not None and hasattr(project, "create_subproject"):
            a = menu.addAction(NEW_SUBPROJECT)
            actions[a] = me._create_subproject
        try:
            from src.ai.continuity_analysis import has_cross_manuscript_content
            say = _sw.say                        # J.2: "subprojects", not "novellas"
            if project is not None and has_cross_manuscript_content(project):
                a = menu.addAction(say("🧐 Critique main project + continuity across "
                                       "novellas…", project))
                actions[a] = lambda: me.manuscript_critique_requested.emit("", True)
                a = menu.addAction(say("🔗 Check continuity across novellas…", project))
                actions[a] = lambda: me.manuscript_critique_requested.emit("__continuity__", True)
        except Exception as e:                   # noqa: BLE001
            print(f"[project title] menu: {e}")
        try:                                     # J.4: New group…
            from src.ui import subproject_groups_ui
            subproject_groups_ui.add_to_title_menu(me, menu, actions)
        except Exception as e:                   # noqa: BLE001
            print(f"[project title] groups: {e}")
        try:                                     # J.12: Add a project as a subproject…
            from src.ui import project_add_ui
            project_add_ui.add_to_title_menu(me, menu, actions)
        except Exception as e:                   # noqa: BLE001
            print(f"[project title] add a project: {e}")
        try:                                     # E.13: the empty first manuscript's own entries
            from src.ui import project_root
            project_root.add_first(me, menu, actions)
        except Exception as e:                   # noqa: BLE001
            print(f"[project title] the first manuscript: {e}")
        return menu, actions

    def contextMenuEvent(self, event):           # noqa: N802 (Qt)
        try:
            menu, actions = self.context_menu()
            chosen = menu.exec(event.globalPos())
            if chosen in actions:
                actions[chosen]()
        except Exception as e:                   # noqa: BLE001
            print(f"[project title] {e}")


# ── The rows ─────────────────────────────────────────────────────────────

def mark_row(item: Any, project: Any, scope: Optional[str], active: bool) -> None:
    """The tree's call line as it builds a subproject row: its chip (when
    the project mixes kinds) and whether it is the open one."""
    item.setData(0, CHIP, chip_text(project, scope))
    item.setData(0, ACTIVE, bool(active))


def _chip_font() -> QFont:
    from src.ui import fonts
    f = QFont(fonts.family("chip"))
    f.setPixelSize(max(9, fonts.px("chip")))
    f.setCapitalization(QFont.Capitalization.AllUppercase)
    return f


def row_layout(name_font: QFont, chip: str, room: int):
    """(the chip shown, its width, the room left for the name) in ``room``
    pixels: the name elides first, down to four letters' width; then the
    chip is dropped."""
    least = QFontMetrics(name_font).horizontalAdvance("M") * 4
    chip_w = QFontMetrics(_chip_font()).horizontalAdvance(chip.upper()) + 12 if chip else 0
    show = bool(chip) and room - chip_w - 6 >= least
    return show, chip_w, room - (chip_w + 6 if show else 0)


def paint_row(delegate: Any, painter: QPainter, option: Any, index: Any) -> bool:
    """A subproject row with a chip, or the open one drawn as chosen. False
    when the row is drawn as before. Never raises (a paint is a slot)."""
    try:
        return _paint_row(delegate, painter, option, index)
    except Exception as e:                                  # noqa: BLE001
        print(f"[project title] row: {e}")
        return False


def _is_subproject(index: Any) -> bool:
    from src.ui import manuscript_tree as mt
    return index.data(mt.KIND) == mt.MS


def _paint_row(delegate: Any, painter: QPainter, option: Any, index: Any) -> bool:
    chip = index.data(CHIP) or ""
    tree = delegate.parent()
    active = bool(index.data(ACTIVE)) and not getattr(tree, "_title_chosen", False)
    if not chip and not active and not _is_subproject(index):
        return False
    from src.ui import seen
    from src.ui.styles import T
    opt = QStyleOptionViewItem(option)
    delegate.initStyleOption(opt, index)
    widget = opt.widget
    style = widget.style() if widget is not None else None
    name = opt.text
    opt.text = ""
    painter.save()
    try:
        if style is not None:
            style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)
        selected = bool(opt.state & QStyle.StateFlag.State_Selected)
        if active and not selected:
            painter.fillRect(QRectF(opt.rect.x(), opt.rect.y() + 2, 3, opt.rect.height() - 4),
                             QColor(T["primary"]))
        text_rect = (style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, opt, widget)
                     if style is not None else opt.rect)
        fm = QFontMetrics(opt.font)
        chip_font = _chip_font()
        chip_fm = QFontMetrics(chip_font)
        from src.ui import long_names                       # a long name has two lines
        said, show_chip = long_names.lines(opt.font, name, chip, text_rect.width())
        chip_w = row_layout(opt.font, chip, text_rect.width())[1]
        # Where each line is: the one, or the two together, in the row's middle.
        step = fm.lineSpacing()
        top = text_rect.center().y() + 0.5 - step * len(said) / 2
        painter.setFont(opt.font)
        painter.setPen(QColor(T["on-primary"]) if selected else opt.palette.color(
            opt.palette.ColorRole.Text))
        fg = index.data(Qt.ItemDataRole.ForegroundRole)
        if fg is not None and not selected:
            try:
                painter.setPen(fg.color())
            except Exception:                               # noqa: BLE001
                pass
        rows = ([text_rect] if len(said) == 1 else
                [QRectF(text_rect.x(), top + i * step, text_rect.width(), step) for i in (0, 1)])
        for words, r in zip(said, rows):
            painter.drawText(QRectF(r), int(Qt.AlignmentFlag.AlignVCenter
                                            | Qt.AlignmentFlag.AlignLeft), words)
        if show_chip:
            h = min(text_rect.height() - 4, chip_fm.height() + 4)
            r = QRectF(text_rect.right() - chip_w + 0.5,
                       QRectF(rows[-1]).center().y() - h / 2, chip_w - 1, h)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(QColor(T["on-primary"] if selected else T["primary"]), 1))
            painter.setBrush(QColor(T[seen.FILL] if selected else T["primary-tint"]))
            painter.drawRoundedRect(r, T["radius-sm"], T["radius-sm"])
            painter.setFont(chip_font)
            painter.setPen(QColor(T["on-primary"] if selected else seen.read("primary-text", "primary-tint")))
            painter.drawText(r, int(Qt.AlignmentFlag.AlignCenter), chip)
    finally:
        painter.restore()
    return True


class _TreeWatch(QObject):
    """Drops the rows' counts when the tree is very narrow."""

    def eventFilter(self, obj, event) -> bool:              # noqa: N802
        if event.type() == QEvent.Type.Resize:
            fit_tree(obj)
        return False


def fit_tree(tree: Any) -> None:
    try:
        tree.setColumnHidden(1, tree.width() < COUNT_FROM)
    except Exception:                                       # noqa: BLE001
        pass


# ── Installing ───────────────────────────────────────────────────────────

def install(manuscript_editor: Any, label: Optional[QLabel]) -> Optional[ProjectTitle]:
    """The call line in ``write_frame.dress_chapters``: the title card in
    place of the chapters list's first label, in both themes."""
    me = manuscript_editor
    try:
        lay = me.left_panel.layout()
        at = lay.indexOf(label) if label is not None else 0
        if label is not None:
            lay.removeWidget(label)
        head = ProjectTitle(label, me)
        lay.insertWidget(max(at, 0), head)
        me.chapters_head = head
        tree = getattr(me, "manuscript_tree", None)
        if tree is not None:
            tree._title_watch = _TreeWatch(tree)
            tree.installEventFilter(tree._title_watch)
            _follow_tree(tree, head)
        follow_screens(me)
        return head
    except Exception as e:                                  # noqa: BLE001 never break Write
        print(f"[project title] not installed: {e}")
        return None


def _follow_tree(tree: Any, head: ProjectTitle) -> None:
    """The card says the project as it is whenever the tree is rebuilt (a
    project opened, a subproject made, a chapter added), in both themes."""
    from PyQt6.QtCore import QTimer
    timer = QTimer(head)
    timer.setSingleShot(True)
    timer.setInterval(0)
    timer.timeout.connect(lambda: not _deleted(head) and head.refresh())
    model = tree.model()
    for sig in (model.rowsInserted, model.rowsRemoved, model.modelReset):
        sig.connect(lambda *_: not _deleted(head) and timer.start())
    head.follow_timer = timer


def screen_changed(manuscript_editor: Any) -> None:
    """The card is chosen while one of the project's screens is in front; the
    open subproject's row otherwise. The last of the two is remembered.
    Never raises (it is a slot)."""
    try:
        _screen_changed(manuscript_editor)
    except Exception as e:                                  # noqa: BLE001
        print(f"[project title] screens: {e}")


def _screen_changed(manuscript_editor: Any) -> None:
    me = manuscript_editor
    if _deleted(me):
        return
    head = getattr(me, "chapters_head", None)
    mw = main_window_of(me)
    chosen = project_screen_in_front(mw)
    if chosen:
        try:
            from src.ui import screen_groups
            current = screen_groups.current_screen(mw)
            if current is getattr(mw, "characters_widget", None):
                remember("characters")
            elif current is getattr(mw, "worldbuilding_widget", None):
                remember("world")
        except Exception:                                   # noqa: BLE001
            pass
    if isinstance(head, ProjectTitle) and not _deleted(head):
        head.set_chosen(chosen and head.rows is None)    # E.2b: a row is drawn as chosen instead
    tree = getattr(me, "manuscript_tree", None)
    if tree is not None and not _deleted(tree):
        if getattr(tree, "_title_chosen", False) != chosen:
            tree._title_chosen = chosen
            tree.viewport().update()


def follow_screens(manuscript_editor: Any) -> None:
    """Follow the main window's tabs (and each group's inner tabs), once the
    window is there."""
    from PyQt6.QtCore import QTimer
    me = manuscript_editor

    def hook() -> None:
        if _deleted(me):
            return
        mw = main_window_of(me)
        if mw is None or getattr(mw, "_project_title_hooked", False):
            return
        tabs = getattr(mw, "tab_widget", None)
        if tabs is None:
            return
        mw._project_title_hooked = True
        tabs.currentChanged.connect(lambda *_: screen_changed(me))
        groups = getattr(mw, "screen_groups", None)
        for unit in (getattr(groups, "groups", None) or {}).values():
            inner = getattr(unit, "inner", None)
            if inner is not None:
                inner.currentChanged.connect(lambda *_: screen_changed(me))
        screen_changed(me)
    QTimer.singleShot(0, hook)
    me._project_title_hook = hook

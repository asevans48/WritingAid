"""Everything follows the subproject (piece J.3).

The writer, 10 Dec 2026: "clicking on the subproject changes the UI to
match instead of completely changing everything. the main projects
worldbuilding, characters, and encyclopedia are still relevant to each
subproject."

``MainWindow``'s three handlers (``_on_subproject_about_to_switch``,
``_on_subproject_switched``, ``_on_subprojects_changed``) are call lines to
``about_to_switch``, ``switched`` and ``changed`` here; what they do is
unchanged, only moved, and their names stay so nothing that connects to
them breaks.

* **One list of what follows** (``FOLLOWERS``): a name and a function for
  each screen that is the subproject's. Each runs inside its own ``try``;
  the switch never fails because one did. ``calls`` counts each run.
* **Lazy where it is not in front.** Publish's package and route, and the
  Prose Profile's "This chapter", redraw now when they are showing, and
  otherwise once, the next time they are shown (``_later``).
* **What must not move:** Characters, World (every section,
  History & Timeline and the Encyclopedia among them), the Visuals
  gallery and Settings. None is in the list; no screen, tab or panel is
  built on a switch. Since J.6 the Plot screen follows (``plot``, lazy) and
  Visuals' plot beats too (``picture_plot``): each subproject has a plot.

The kind redraw (``manuscript_kind_ui._switched``) and the chapters list's
own redraw stay where they are, connected to the same signal.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Tuple

from PyQt6.QtCore import QEvent, QObject

calls: Dict[str, int] = {}          # name → runs (the tests count them)


def _project(mw: Any) -> Any:
    return getattr(mw, "current_project", None)


# ── The followers ──────────────────────────────────────────────────────

def _attributions(mw: Any) -> None:
    mw.attributions_tab.set_manuscript(_project(mw).manuscript)


def _video_studio(mw: Any) -> None:
    from src.ui import studio_follow
    studio_follow.switched(mw)                       # B.2: the open subproject's Studio


def _studio_place(mw: Any) -> None:
    from src.ui import studio_own_ui
    studio_own_ui.follow(mw)                         # B.3: Studio second in a series; its line


def _outline(mw: Any) -> None:
    mw._sync_outline_panel_to_chapter()


def _critique(mw: Any) -> None:
    mw.grader_widget.refresh_manuscripts(follow_active=True)     # its scorecard too


def _search_scope(mw: Any) -> None:
    mw._rag_all_manuscripts = False                  # the chat's search follows the open one
    mw._apply_rag_scope()


def _title_card(mw: Any) -> None:
    head = getattr(getattr(mw, "manuscript_editor", None), "chapters_head", None)
    if head is not None and hasattr(head, "refresh"):
        head.refresh()


def _screen_lines(mw: Any) -> None:
    from src.ui import screen_lines
    screen_lines.refresh(mw)                         # its name before the subproject's tabs


def _status_line(mw: Any) -> None:
    from src.ui import subproject_words as sw
    project = _project(mw)
    sp = project.get_active_subproject()
    label = sp.name if sp else (project.get_main_manuscript().title or sw.say(sw.MAIN, project))
    mw.statusBar().showMessage(f"Now editing: {label}", 4000)


def _package_view(mw: Any) -> Any:
    return getattr(getattr(mw, "agent_manager", None), "package_view", None)


def _package(mw: Any) -> None:
    """Publish's package: the open subproject's kind and, for a submission
    package, the open subproject chosen."""
    view = _package_view(mw)
    if view is None or getattr(view, "project", None) is None:
        return                                       # built when first opened, on the open one
    view.flush()
    view._sync_kind(keep_part=False)
    if not view._media and view.scope_pick.count() > 1:
        i = view.scope_pick.findData(getattr(_project(mw), "active_subproject_id", None))
        if i >= 0 and i != view.scope_pick.currentIndex():
            was = view._loading
            view._loading = True
            view.scope_pick.setCurrentIndex(i)
            view._loading = was
        view.scope = view.scope_pick.currentData()
    view.show_document(view.kind)


def _route_form(mw: Any) -> Any:
    return getattr(getattr(mw, "agent_manager", None), "route_form", None)


def _route(mw: Any) -> None:
    form = _route_form(mw)
    if form is not None:
        form.refresh()


def _chapter_panel(mw: Any) -> Any:
    return getattr(getattr(mw, "prose_profile_widget", None), "chapter_panel", None)


def _plot_screen(mw: Any) -> Any:
    return getattr(mw, "story_planning_widget", None)


def _plot(mw: Any) -> None:
    from src.ui import subproject_plot_ui
    subproject_plot_ui.follow(mw)                    # J.6: the open subproject's plot


def _picture_plot(mw: Any) -> None:
    from src.ui import subproject_plot_ui
    subproject_plot_ui.follow_pictures(mw)           # J.6: Visuals' "Lookup plot beat…"


def _prose_chapter(mw: Any) -> None:
    panel = _chapter_panel(mw)
    if panel is not None:
        panel.refresh()


class _Later(QObject):
    """Runs a follower once, the next time its widget is shown."""

    def __init__(self, widget: Any):
        super().__init__(widget)
        self.pending: Dict[str, Callable[[], None]] = {}
        widget.installEventFilter(self)

    def eventFilter(self, obj, event):              # noqa: N802 (Qt's name)
        if event.type() == QEvent.Type.Show and self.pending:
            waiting, self.pending = self.pending, {}
            for name, fn in waiting.items():
                try:
                    fn()
                except Exception as e:               # never escape a Qt event
                    print(f"[subproject switch] {name}: {e}")
        return False


def _later(widget: Any, name: str, fn: Callable[[], None]) -> None:
    watch = getattr(widget, "_subproject_later", None)
    if watch is None:
        watch = widget._subproject_later = _Later(widget)
    watch.pending[name] = fn


def _when_shown(name: str, getter: Callable[[Any], Any],
                fn: Callable[[Any], None]) -> Callable[[Any], None]:
    """``fn`` now if its widget is showing; else once, when it is shown."""
    def run(mw: Any) -> None:
        widget = getter(mw)
        if widget is None:
            return
        if widget.isVisible():
            fn(mw)
        else:
            _later(widget, name, lambda: fn(mw))
    return run


FOLLOWERS: List[Tuple[str, Callable[[Any], None]]] = [
    ("attributions", _attributions),
    ("video_studio", _video_studio),
    ("studio_place", _studio_place),                                    # B.3
    ("outline", _outline),
    ("critique", _critique),
    ("search_scope", _search_scope),
    ("title_card", _title_card),
    ("screen_lines", _screen_lines),
    ("publish_package", _when_shown("publish_package", _package_view, _package)),
    ("publish_route", _when_shown("publish_route", _route_form, _route)),
    ("prose_chapter", _when_shown("prose_chapter", _chapter_panel, _prose_chapter)),
    ("plot", _when_shown("plot", _plot_screen, _plot)),                # J.6
    ("picture_plot", _picture_plot),                                    # J.6
    ("status_line", _status_line),
]


def _run(mw: Any, name: str, fn: Callable[[Any], None]) -> None:
    calls[name] = calls.get(name, 0) + 1
    try:
        fn(mw)
    except Exception as e:                           # the switch never fails because of one
        print(f"[subproject switch] {name}: {e}")


# ── The three handlers (call lines in MainWindow) ──────────────────────

def about_to_switch(mw: Any) -> None:
    """Flush and persist the outgoing subproject before the swap: the
    outline panel lets go of its chapter (writing any pending edit to it
    while it is still the open one), then the whole project is saved."""
    panel = getattr(getattr(mw, "chat_widget", None), "outline_panel", None)
    if panel is not None:
        try:
            panel.load_chapter(None, None, None)
        except Exception as e:
            print(f"[subprojects] outline flush failed: {e}")
    from src.ui import subproject_plot_ui; subproject_plot_ui.before_switch(mw)   # J.6: a changed Plot screen into its own plot
    flush = getattr(mw, "_flush_video_studio_autosave", None)   # B.2: the Studio's waiting save too (danger 3)
    (flush or mw._auto_save_project)()


def switched(mw: Any) -> None:
    """Point every screen that is the subproject's at the newly open one,
    then save which one is open so the project reopens on it."""
    from src.ui import subproject_plot_ui
    try:
        if not _project(mw):
            return
        for name, fn in list(FOLLOWERS):
            _run(mw, name, fn)
        mw._auto_save_project()
    finally:
        subproject_plot_ui.switch_done(mw)           # J.6


def changed(mw: Any) -> None:
    """A subproject was made, renamed or dropped: persist it."""
    mw.grader_widget.refresh_manuscripts()
    from src.ui import screen_lines; screen_lines.refresh(mw)   # a renamed one's name
    from src.ui import subproject_plot_ui; subproject_plot_ui.refresh_line(mw)   # J.6: whose plot
    from src.ui import studio_own_ui; studio_own_ui.follow(mw)   # B.3: whose Studio, the tab's place
    mw._on_content_changed()
    mw._auto_save_project()

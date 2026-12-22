"""People and Timeline on the Story tab (piece F.9): one call line in
``MainWindow.__init__``.

For a true story, Story ▸ Characters reads **People** and Story ▸ Plot's
"📍 Plot Events" reads **📍 Timeline** (F.0 §8); the pages show a real
person's fields and the events by date (``people_ui``,
``plot.timeline_by_date``). When a project opens, or the kind or the
true-story tick changes, the names are set and the open pages drawn again
(the open character is kept first). For a project that is not a true
story the names are the ones the screens gave: put back if they were
changed, otherwise not touched at all.
"""

from __future__ import annotations

from typing import Any

from PyQt6.QtWidgets import QLabel

from src.data import people_timeline as pt
from src.models import project_kind as pk

_ORIGINAL = "people_timeline_original"
_STATE = {"changed": False}


def _swap_word(text: str, old: str, new: str) -> str:
    return text.replace(old, new) if old in text else text


def _characters_label(project: Any, label: str) -> str:
    return _swap_word(label, "Characters", pk.word(project, "characters", capital=True)) \
        if pt.applies(project) else label


def _story_tab(mw: Any, project: Any) -> None:
    try:
        from src.ui import screen_groups
        groups = screen_groups.ensure(mw)
        if groups is None:
            return
        unit = groups.screens.get("characters")
        if unit is None:
            return
        original = getattr(unit, "_f9_label", None) or unit.label
        unit._f9_label = original
        label = _characters_label(project, original)
        unit.label = label
        unit.name = screen_groups._plain_name(label)
        group = groups.group_of(unit)
        if group is not None and group.inner is not None:
            i = group.inner.indexOf(unit.slot)
            if i >= 0 and group.inner.tabText(i) != label:
                group.inner.setTabText(i, label)
            outer = groups.tabs.indexOf(group.slot)
            if outer >= 0:
                members = [u.name for u in groups.screens.values() if groups.group_of(u) is group]
                groups.tabs.setTabToolTip(outer, " · ".join(members))
        else:                                    # a tab of its own (decision 37)
            from PyQt6.QtWidgets import QTabWidget
            i = groups.tabs.indexOf(unit.slot)
            if i >= 0 and QTabWidget.tabText(groups.tabs, i) != label:
                groups.tabs.setTabText(i, label)
            from src.ui import screen_lines
            screen_lines.retitle(mw, "characters", label, unit.name)
        if unit.window is not None:
            unit.window.setWindowTitle(unit.name)
    except Exception as e:
        print(f"[people] story tab: {e}")


def _plot_words(mw: Any, project: Any) -> None:
    pm = getattr(getattr(mw, "story_planning_widget", None), "plot_manager", None)
    if pm is None:
        return
    apply_plot(pm, project)


def apply_plot(pm: Any, project: Any) -> None:
    """The plot's events tab and its heading: "Timeline" for a true story."""
    true = pt.applies(project)
    tabs = getattr(pm, "_ai_tabs_widget", None)
    if tabs is not None and tabs.count():
        text = tabs.tabText(0)
        original = tabs.property(_ORIGINAL) or text
        tabs.setProperty(_ORIGINAL, original)
        want = _swap_word(original, "Plot Events",
                          pk.word(project, "plot events", capital=True)) if true else original
        if text != want:
            tabs.setTabText(0, want)
    page = tabs.widget(0) if tabs is not None and tabs.count() else None
    if page is not None:
        from src.ui.kind_words import kids
        for lab in kids(page, QLabel):
            original = lab.property(_ORIGINAL)
            if original is None:
                if lab.text() not in ("Plot Events",) and not lab.text().startswith("Timeline view"):
                    continue
                original = lab.text()
                lab.setProperty(_ORIGINAL, original)
            if original == "Plot Events":
                want = pk.word(project, "plot events", capital=True) if true else original
            else:
                from src.ui import source_words                # Z.11b: a paper's word
                want = source_words.say(project, pk.say(
                    project, "What happened, in the order it happened. Edit an event "
                    "to give it a date, the chapters that tell it and its "
                    "sources.")) if true else original           # F.15: the kind's word
            if lab.text() != want:
                lab.setText(want)
    timeline = getattr(pm, "event_timeline", None)
    if timeline is not None and (true or getattr(timeline, "_timeline_extra", None) is not None
                                 or timeline.findChild(QLabel, "timelineOrder") is not None):
        timeline._render()


def _characters(mw: Any, project: Any) -> None:
    cw = getattr(mw, "characters_widget", None)
    if cw is None:
        return
    from src.ui import people_ui
    people_ui.apply_list(cw)
    page = getattr(cw, "current_character_widget", None)
    shown = page is not None and getattr(page, "person_part", None) is not None
    if page is None or shown == pt.applies(project):
        return
    try:
        item = cw.character_list.currentItem()
        if item is not None:
            cw._on_character_selected(item, None)       # keeps the page, draws it again
    except RuntimeError:
        pass


def apply(mw: Any) -> None:
    """Set the names and draw the pages for the open project."""
    project = getattr(mw, "current_project", None)
    if project is None:
        return
    true = pt.applies(project)
    if not true and not _STATE["changed"]:
        return                                   # never a true story here: nothing touched
    _STATE["changed"] = True
    _story_tab(mw, project)
    _plot_words(mw, project)
    _characters(mw, project)


def install(main_window: Any) -> None:
    try:
        main_window.project_changed.connect(lambda: apply(main_window))
        ppw = getattr(main_window, "prose_profile_widget", None)
        if ppw is not None and hasattr(ppw, "kind_changed"):
            ppw.kind_changed.connect(lambda: apply(main_window))
    except Exception as e:
        print(f"[people] not installed: {e}")

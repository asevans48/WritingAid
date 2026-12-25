"""LF.3: the harness's screens for the Planner's tabs with a plan in them.

``planner`` draws the Planner empty and at Events; these draw each of its
tabs filled, its conversation open, and the outline as text, all in Write's
side panel at the width it opens at (300 px on most screens). Invented text;
nothing is written and no model is asked. Drawn, not counted: the same
buttons as ``planner``, on other tabs.

A tab is found by a part it holds, not by its name or its place, so a tab
renamed or moved is still found.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

ANSWER = ("**Written:** Arrival at the pier.\n\n**Not there yet:** Slip past the patrol boat, and "
          "the letter.\n\nMara reaches the boat in one line; the plan gives it more room.")
LONG = "Slip past the patrol boat in the harbour fog"

SCREENS: Dict[str, Tuple[str, str]] = {
    "planner_filled": ("panel", "Write side panel: Planner ▸ Events, three events with long titles (LF.3)"),
    "planner_source": ("panel", "Write side panel: Planner ▸ Events, the outline as text (LF.3)"),
    "planner_ask": ("panel", "Write side panel: Planner, its conversation open (LF.3)"),
    "planner_answer": ("panel", "Write side panel: Planner ▸ Events, an answer just written (LF.7)"),
    "planner_no_words": ("panel", "Write side panel: Planner ▸ Events, nothing written or planned (LF.7)"),
    "planner_about": ("panel", "Write side panel: Planner ▸ About, filled in (LF.3)"),
    "planner_todo": ("panel", "Write side panel: Planner ▸ To do, two tasks (LF.3)"),
    "planner_notes": ("panel", "Write side panel: Planner ▸ Notes, a subject with two notes (LF.3)"),
    "planner_subplots": ("panel", "Write side panel: Planner ▸ Subplots, one subplot (LF.3)"),
}
_HOLDS = {"planner_about": "description_editor", "planner_todo": "todo_container",
          "planner_notes": "notes_scroll", "planner_subplots": "subplots_scroll"}


def chapter(project: Any, name: str = "") -> Any:
    """A copy of the project's first chapter, with something in every tab."""
    from src.models.project import ChapterPlanning
    made = project.manuscript.chapters[0].model_copy(deep=True)
    if name == "planner_no_words":
        made.content, made.planning = "", ChapterPlanning()
        return made
    made.planning = ChapterPlanning.model_validate({
        "outline": f"## [x] Beat 1: Arrival at the pier\n\nMara counts the boats; the Gull is gone.\n\n"
                   f"## [ ] Beat 2: {LONG}\n\nThe tide won't wait.\n\n"
                   "## [ ] Beat 3: The letter is not from Voss\n",
        "events": [
            {"id": "b1", "text": "Arrival at the pier", "completed": True, "stage": "exposition",
             "arc_position": 10},
            {"id": "b2", "text": LONG, "stage": "climax", "arc_position": 55},
            {"id": "b3", "text": "The letter is not from Voss", "stage": "resolution",
             "arc_position": 90}],
        "description": "Mara finds the Gull gone and follows it out past the breakwater.",
        "todos": [{"id": "t1", "text": "Check the tide tables for a night in late October",
                   "priority": "high"},
                  {"id": "t2", "text": "Name the patrol boat", "priority": "normal", "completed": True}],
        "notes": [{"id": "s1", "name": "Boats and the people who row them", "entries": [
            {"id": "n1", "title": "What the Gull carries, and for whom", "content": "Lamp oil, by the look."},
            {"id": "n2", "title": "Tides", "content": ""}]}],
        "subplot_notes": [{"id": "p1", "title": "Tobin and his brother's debt", "status": "active",
                           "content": "He knows who paid it."}],
        "characters_featured": ["Mara Venn", "Tobin", "Dr. Voss"], "locations": ["The pier", "The Gull"],
        "themes": ["loyalty has a cost"], "pov_character": "Mara Venn, close third",
        "timeline_position": "Two days after the storm", "tone": "tense, then quietly hopeful",
        "voice": "plain-spoken", "style": "sparse", "pacing": "slow build",
    })
    return made


def show(planner: Any, name: str) -> None:
    """The Planner at the tab, or in the state, ``name`` draws."""
    held = getattr(planner, _HOLDS.get(name, ""), None)
    if held is not None:
        tabs = planner.tab_widget
        tabs.setCurrentIndex(next(i for i in range(tabs.count())
                                  if tabs.widget(i).isAncestorOf(held)))
    if name == "planner_source":
        planner.outline_panel.mode_btn.click()
    if name == "planner_ask":
        planner._toggle_ai_panel()
    if name == "planner_answer":
        planner._append_to_chat("system", "Comparing the events with the chapter…")
        planner._append_to_chat("assistant", ANSWER)


def offer(planner: Any) -> None:
    """An event the conversation offers, with its two buttons (for the test:
    its "Add to chapter" is a second coloured button, as it was before)."""
    planner._add_event_suggestion_card({"raw": "", "data": {
        "text": "The lamp goes out on the breakwater", "stage": "rising", "arc_position": 40,
        "description": "Mara has to steer by the sound of the bell.",
        "why": "It costs her something before the climax."}})


def build(harness: Any, name: str):
    from src.ui.manuscript_editor import ChapterEditor
    project = harness._sample_project()
    ed = ChapterEditor(chapter(project, name), project=project)
    harness._show_full(ed)
    ed._show_right_panel(ed.planner_widget)
    show(ed.planner_widget, name)
    return ed, ed.planner_widget

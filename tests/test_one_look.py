"""D.8 One look: colours and button styles come from ui_kit, nothing moves."""

import os
import re
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat

# Files already cleaned: none may gain a hard-coded colour again. Add each
# file here as a later session cleans it.
CLEANED = [
    "src/ui/manuscript_editor.py", "src/ui/companion_panel.py", "src/ui/next_fixes.py",
    "src/ui/retired_screens.py", "src/ui/chapter_planner_widget.py", "src/ui/feedback_widget.py",
    "src/ui/grader_widget.py", "src/ui/scorecard_widget.py", "src/ui/readiness_issues.py",
    "src/ui/settings_dialog.py", "src/ui/outline_section.py", "src/ui/plan_section.py",
    "src/ui/outline_chart.py", "src/ui/habit_view.py", "src/ui/habit_tracker.py",
    "src/ui/screen_groups.py", "src/ui/critique_window.py",
    # D.2b: the one Improve window.
    "src/ui/improve.py", "src/ui/improve_window.py", "src/ui/improve_tabs.py",
    "src/ui/improve_rephrase.py",                   # D.2c
    "src/ui/scene_marks_ui.py",                     # 7.4
    # Session 2 (25 November 2026): Story, Visuals, Video Studio, Publishing, Drafts, Print.
    "src/ui/plot/plot_manager.py", "src/ui/plot/plot_timeline.py",
    "src/ui/plot/freytag_pyramid_visual.py", "src/ui/plot/plot_event_editor.py",
    "src/ui/characters_widget.py", "src/ui/characters/character_timeline.py",
    "src/ui/comprehensive_worldbuilding_widget.py", "src/ui/image_generator_widget.py",
    "src/ui/agent_manager_widget.py", "src/ui/draft_editor_window.py", "src/ui/print_manuscript.py",
    "src/ui/video_studio/studio_widget.py", "src/ui/video_studio/conversation_panel.py",
    "src/ui/video_studio/slide_agent_panel.py",
    # Session 3 (27 November 2026): the Training Studio, the Model Hub, the assistant,
    # the Video Studio's editors (not card_editor_dialog, group_editor_dialog,
    # slide_canvas or group_timeline_widget: their colours are slide content or the
    # dark timeline's drawing).
    "src/ui/training_tool_window.py", "src/ui/training_insights_widgets.py",
    "src/ui/checkpoint_manifest_dialog.py", "src/ui/model_drift_dialog.py",
    "src/ui/test_history_widgets.py", "src/ui/model_hub_window.py",
    "src/ui/model_picker_widget.py", "src/ui/chat_widget.py", "src/ui/revision_dialog.py",
    "src/ui/fold_log.py",
] + [f"src/ui/video_studio/{n}.py" for n in (
    "audio_editor_dialog", "chapter_deck_editor", "chapter_deck_export_dialog",
    "chapter_prose_window", "chapter_text_picker", "group_preview_window", "hop_manager_dialog",
    "install_dialog", "microphone_picker", "scene_action_dialog", "scene_canvas", "scene_editor",
    "slide_editor_dialog", "slide_preview_window", "social_upload_dialog", "studio_side_panel",
    "video_editor_dialog", "video_record_dialog", "voiceover_editor")] + [f"src/ui/worldbuilding/{n}.py" for n in (
    "_record_dialog", "_system_builder_base", "climate_preset_builder", "culture_builder",
    "economy_builder", "encyclopedia_widget", "enhanced_star_system_builder", "faction_builder",
    "fauna_builder", "filter_sort_widget", "flora_builder", "government_builder",
    "hierarchy_builder", "justice_builder", "magic_system_builder", "map_builder",
    "map_builder_widgets", "military_builder", "mythology_builder", "place_builder",
    "planet_builder", "politics_builder", "services_builder", "strengthen_element",
    "technology_builder", "timeline_builder", "worldbuilding_importer")]
HEX = re.compile(r"#[0-9a-fA-F]{6}\b|['\":\s]#[0-9a-fA-F]{3}\b")


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.mark.parametrize("name", CLEANED)
def test_a_cleaned_file_has_no_hard_coded_colour(name):
    found = [f"{i}: {line.strip()}" for i, line in
             enumerate((ROOT / name).read_text().splitlines(), 1) if HEX.search(line)]
    assert not found, f"use PALETTE from src/ui/ui_kit.py in {name}:\n" + "\n".join(found)


def test_a_plain_button_keeps_the_size_it_had(app):
    from PyQt6.QtWidgets import QPushButton
    from src.ui.ui_kit import plain, plain_qss
    old = QPushButton("Split View")
    old.setStyleSheet("QPushButton { border: none; padding: 3px 8px; font-size: 11px; }")
    new = plain(QPushButton("Split View"))
    assert new.sizeHint() == old.sizeHint()
    assert "border: 1px solid" in plain_qss() and "padding: 2px 7px" in plain_qss()


def test_text_style_reads_the_palette():
    from src.ui.ui_kit import PALETTE, text_style
    assert text_style("ink_soft", 11, bold=True) == \
        f"color: {PALETTE['ink_soft']}; font-size: 11px; font-weight: bold;"
    assert text_style(italic=True, extra="padding: 2px;").endswith("font-style: italic; padding: 2px;")


@pytest.fixture
def old_project():
    from test_project_compat import _v1_project_dir
    return _v1_project_dir()


def test_a_project_from_before_the_piece_shows_and_saves_unchanged(app, old_project,
                                                                   monkeypatch):
    """Display only: open an old project on the restyled Write screen, save,
    reopen; every chapter file is byte-for-byte what it was. LanguageTool is
    not started (9.1: this test started a real server), and the editor is
    closed and deleted before the test ends, not left half-closed."""
    import shutil
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.models.project import WriterProject
    from src.ui.manuscript_editor import ManuscriptEditor
    d, path = old_project
    files = sorted(d.glob("chapters/*/*.md"))
    before = {f: f.read_bytes() for f in files}
    p = WriterProject.load_project(str(path))
    w = ManuscriptEditor()
    w.set_project(p)
    w.load_manuscript(p.manuscript)
    w.open_chapter(p.manuscript.chapters[0].id)
    w.current_chapter_editor.toggle_planner_btn.click()     # the side panel, plain buttons and all
    app.processEvents()
    p.save_project(str(path))
    again = WriterProject.load_project(str(path))
    assert {f: f.read_bytes() for f in files} == before
    assert len(again.manuscript.chapters) == len(p.manuscript.chapters)
    w.close()
    w.deleteLater()
    from PyQt6.QtCore import QEvent
    from src.ui import background
    background.wait_all(10000)
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)   # deleted now, not later
    shutil.rmtree(d)


def test_the_companion_has_one_coloured_button(app):
    """The side panel draws every button plain; the Companion's main action
    (Find the next fixes) keeps its own primary style."""
    from src.ui.companion_panel import CompanionPanel
    from src.ui.ui_kit import PRIMARY_BUTTON
    panel = CompanionPanel()
    coloured = [b.text() for b in panel.findChildren(type(panel.queue.find_btn))
                if b.styleSheet() == PRIMARY_BUTTON]
    assert "🎯 Find the next fixes" in coloured
    assert all(t in ("🎯 Find the next fixes", "✓ Accept") for t in coloured), coloured


def _coloured(widget):
    """Texts of the buttons drawn in the accent colour (the main action)."""
    from PyQt6.QtWidgets import QPushButton
    from src.ui.ui_kit import PRIMARY_BUTTON
    return [b.text() for b in widget.findChildren(QPushButton) if b.styleSheet().startswith(PRIMARY_BUTTON)]


def test_make_main_keeps_the_size_of_the_plain_button(app):
    from PyQt6.QtWidgets import QPushButton
    from src.ui.styles import MODERN_STYLE
    from src.ui.ui_kit import PRIMARY_BUTTON, main_button, make_main
    holder = __import__("PyQt6.QtWidgets", fromlist=["QWidget"]).QWidget()
    holder.setStyleSheet(MODERN_STYLE)
    old, new = QPushButton("➕ Add Faction", holder), main_button("➕ Add Faction", holder)
    assert new.sizeHint() == old.sizeHint()
    assert new.styleSheet().startswith(PRIMARY_BUTTON) and not new.isDefault()
    ask = make_main(QPushButton("Ask"), pad="5px 18px", bold=True)
    assert "font-weight: 500" not in ask.styleSheet()


@pytest.mark.parametrize("screen,main", [
    ("characters", "Add"), ("publishing", "Add"), ("visuals", "Generate Image"),
    ("world", "Add Faction"), ("plot", "➕ Add Event"),
])
def test_each_story_and_studio_screen_has_one_coloured_button(app, screen, main):
    """Session 2: one main button per screen (or per inner tab), the rest plain."""
    if screen == "characters":
        from src.ui.characters_widget import CharactersWidget as W
    elif screen == "publishing":
        from src.ui.agent_manager_widget import AgentManagerWidget as W
    elif screen == "visuals":
        from src.ui.image_generator_widget import ImageGeneratorWidget as W
    elif screen == "world":
        from src.ui.worldbuilding.faction_builder import FactionBuilderWidget as W
    else:
        from src.ui.plot.plot_manager import PlotManagerWidget as W
    w = W()
    coloured = _coloured(w)
    assert main in coloured
    if screen == "plot":        # one per inner tab: events, subplots, promises, tensions, themes, AI
        assert sorted(coloured) == sorted(["➕ Add Event", "➕ Add Subplot", "➕ Add Promise",
                                           "➕ Add Tension", "➕ Add Theme", "💬 Ask  ⏎"]), coloured
    else:
        assert coloured == [main], coloured
    w.deleteLater()

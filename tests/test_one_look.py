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
    # Decision 38 (12 Dec): the Training Studio is Dataset Curation; its
    # drift dialog went with training.
    "src/ui/dataset_curation_window.py", "src/ui/training_insights_widgets.py",
    "src/ui/checkpoint_manifest_dialog.py",
    "src/ui/test_history_widgets.py", "src/ui/model_hub_window.py",
    "src/ui/model_picker_widget.py", "src/ui/chat_widget.py", "src/ui/revision_dialog.py",
    "src/ui/fold_log.py",
    # N.1 (30 November 2026): every colour from the theme's tokens (src/ui/theme.py).
    "src/ui/styles.py", "src/ui/ui_kit.py", "src/ui/main_window.py", "src/ui/theme_menu.py",
    "src/utils/style_checks.py",
    # N.2: the three windows whose fit it fixed.
    "src/ui/export_summary_dialog.py", "src/ui/import_guide_dialog.py",
    "src/ui/video_studio/group_preview_window.py",
    "src/ui/ui_parts.py",                            # N.3
    # N.4, first session: the strip, the tree, the Planner, the launcher, the
    # editor's marks and hover card, and the files whose greys were the last.
    "src/ui/outline_panel.py", "src/ui/manuscript_tree.py", "src/ui/creative_os_launcher.py",
    "src/ui/enhanced_text_editor.py", "src/ui/world_word_dialog.py", "src/ui/export_audio_dialog.py",
    "src/ui/kind_checks_row.py", "src/ui/ai_debug_panel.py", "src/ui/project_kind_row.py",
    "src/ui/story_planning_widget.py", "src/ui/new_project_box.py", "src/ui/attributions_tab.py",
    "src/ui/creativeos_settings_dialog.py", "src/ui/prose_profile_widget.py",
    "src/ui/consistency_dialog.py", "src/ui/rewrite_chat_panel.py", "src/ui/chapter_stage_ui.py",
    "src/ui/json_import_dialog.py", "src/ui/bulk_cut_chapters_dialog.py",
    "src/ui/project_checkpoints_dialog.py", "src/ui/overdescription_panel.py",
    # N.4, second session: every file but the six holding data (test_hand_colours).
    "src/ui/rating_bar.py", "src/ui/rephrase_dialog.py", "src/ui/passage_critique_dialog.py",
    "src/ui/knowledge_settings_widget.py", "src/ui/context_preview_dialog.py",
    "src/ui/planner_outline.py", "src/ui/prose_profile_chapter.py", "src/ui/source_links_ui.py",
    "src/ui/claims_ui.py", "src/ui/script_marks_ui.py", "src/ui/annotation_list_dialog.py",
    # N.7 and N.12
    "src/ui/side_look.py", "src/ui/feedback_sources.py", "src/ui/companion_views.py",
    "src/ui/revise_look.py", "src/ui/prose_profile_widget.py", "src/ui/attributions_tab.py",
    "src/ui/story_look.py", "src/ui/studio_look.py", "src/ui/window_look.py",
    "src/ui/prose_profile_page.py", "src/ui/prose_radar.py",
    "src/ui/icons.py",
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


# N.13: every file in src/ui is under the guard. These keep colour values,
# each for its reason: a stored colour's default, or a colour that is the
# writer's data (it is drawn as it is), or a part drawn the same in both
# themes on purpose.
COLOUR_ALLOWED = {
    "src/ui/theme.py": "the tokens themselves",
    "src/ui/worldbuilding/enhanced_map_canvas.py":
        "a map's terrain, border and pen colours: the writer's data and their defaults",
    "src/ui/worldbuilding/map_settings_dialog.py":
        "the colours offered for a map's terrain and grid: stored with the map",
    "src/ui/video_studio/slide_canvas.py":
        "a slide's own text, box and background colours: stored with the slide",
    "src/ui/video_studio/card_editor_dialog.py":
        "a title card's colours, typed by the writer: stored with the card",
    "src/ui/video_studio/group_editor_dialog.py":
        "a new title card's starting colours: stored with the card",
    "src/ui/video_studio/group_timeline_widget.py":
        "the group timeline is drawn dark in both themes, as it always was, and its "
        "clips' colours are a lane's data (N.13 finding: it could take the tokens later)",
}


def test_every_ui_file_is_under_the_guard():
    found = []
    for path in sorted((ROOT / "src/ui").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        if rel in COLOUR_ALLOWED:
            continue
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if HEX.search(line):
                found.append(f"{rel}:{i}: {line.strip()}")
    assert not found, "use the theme's tokens (src/ui/styles.T):\n" + "\n".join(found[:20])
    for rel in COLOUR_ALLOWED:
        assert (ROOT / rel).exists(), rel

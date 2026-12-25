"""Windows the screen harness opens on sample data (U.3b, second session).

Each entry builds one window the way the app opens it, on a sample made
here: a small project in code, files and databases in a scratch folder,
no model, no network, nothing of the writer's. ``screen_harness.py``
draws them as ``WINDOW_SCREENS``; one factory per window, ``build(name,
project, folder)`` returns the window, shown.

Kept out of ``screen_harness.py`` so that file stays readable; nothing
here is used by the app.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, Tuple

LONG = "The Night the Harbour Lanterns Burned Down to the Waterline"
PROSE = ("The storm broke at dusk. Mara ran to the pier, where Dr. Voss waited. "
         "\"Too late,\" he said. She didn't answer.\n\nIt was very, very cold.")


# ── Samples ────────────────────────────────────────────────────────────

def _chapters(project):
    return project.manuscript.chapters


def _triples(project):
    """(id, title, text) per chapter, as the main window hands them over."""
    return [(c.id, c.title, c.content) for c in project.manuscript.chapters]


def _deck(folder: Path = None):
    from src.video_studio.models import SlideDeckProject, SlideGroup, SlidePage, TitleCard
    pages = [SlidePage(id=f"p{i}", index=i, label=f"Slide {i + 1}", duration_seconds=4.0)
             for i in range(4)]
    pages[0].card = TitleCard()
    group = SlideGroup(id="g1", name=LONG, page_ids=[p.id for p in pages])
    return SlideDeckProject(id="d1", name="Chapter 1: " + LONG, chapter_id="c1",
                            pages=pages, groups=[group],
                            working_dir=str(folder) if folder else "")


def _scene():
    from src.video_studio.models import Scene, SceneAction
    scene = Scene(id="s1", name=LONG, description="Mara runs to the pier in the storm.",
                  prompt="A harbour at dusk, rain, a woman running.", chapter_id="c1",
                  chapter_number=1)
    try:
        scene.actions = [SceneAction(id=f"a{i}", name=n, description=d, order=i)
                         for i, (n, d) in enumerate([
                             ("Runs to the pier", "Mara sprints along the harbour wall."),
                             ("Meets Voss", "Voss waits under a lantern.")])]
    except Exception:
        pass
    return scene


def _studio():
    from src.video_studio.models import SceneHop, VideoStudio
    a, b = _scene(), _scene()
    b.id, b.name = "s2", "Dawn"
    studio = VideoStudio(scenes=[a, b])
    try:
        studio.hops = [SceneHop(from_scene_id="s1", to_scene_id="s2")]
    except Exception:
        pass
    return studio


def _chapter_deck(folder: Path):
    """The chapter-deck editor (F.10's way in) on a chapter with two video
    cards, one of them with a long name and one whose file is missing."""
    from src.ui.video_studio.chapter_deck_editor import ChapterDeckEditorDialog
    from src.video_studio.models import VideoClip
    studio = _studio()
    a, b = studio.scenes
    a.chapter_id = b.chapter_id = "c1"
    clip = folder / "trailer.mp4"
    clip.write_bytes(b"sample")
    a.add_clip(VideoClip(file_path=str(clip), backend="upload", duration_seconds=42.0))
    b.add_clip(VideoClip(file_path=str(folder / "gone.mp4"), backend="upload"))
    dlg = ChapterDeckEditorDialog(studio, "c1", "Chapter 1 — " + LONG, [a, b],
                                  folder / "deck", lambda **k: None)
    dlg._segment_list.setCurrentRow(1)
    return dlg


def _db(folder: Path) -> Path:
    """A rephrase database with a few rated rows, in the scratch folder."""
    from src.data import rephrase_database as rd
    path = folder / "rephrase_history.db"
    if not path.exists():
        db = rd.RephraseDatabase(path)
        for i in range(6):
            db.log(f"The passage {i} as written.", f"A rewrite of passage {i}.",
                   source_type="rephrase", surrounding_before=PROSE,
                   project_path=str(folder / "Sample.writerproj"),
                   rating=("good", "excellent", "poor")[i % 3])
    return path


def _factions():
    from src.models.worldbuilding_objects import Faction, FactionType
    kinds = list(FactionType)
    return [Faction(id="f1", name="The Ash Wardens of Gallow's Reach", faction_type=kinds[0]),
            Faction(id="f2", name="Harbour Guild", faction_type=kinds[-1])]


def _wav(folder: Path) -> Path:
    """One second of silence, for the audio editor."""
    import wave
    path = folder / "take.wav"
    if not path.exists():
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(8000)
            w.writeframes(b"\0\0" * 8000)
    return path


# ── The windows ────────────────────────────────────────────────────────
# name: (where it is in the app, factory(project, folder) -> window)

def _w(module: str, cls: str, *args, **kw) -> Callable:
    def make(project, folder):
        klass = getattr(__import__(module, fromlist=[cls]), cls)
        a = [x(project, folder) if callable(x) else x for x in args]
        k = {n: (v(project, folder) if callable(v) else v) for n, v in kw.items()}
        return klass(*a, **k)
    return make


def _p(project, folder):
    return project


def _ch(project, folder):
    return _chapters(project)


def _names(project, folder):
    return [c.name for c in project.characters]


VS = "src.ui.video_studio."
WB = "src.ui.worldbuilding."
TT = "src.ui.dataset_curation_window"     # the Training Studio until decision 38

WINDOWS: Dict[str, Tuple[str, Callable]] = {
    # Video Studio
    "vs_slide_editor": ("Video Studio ▸ 🎤 Slide editor on a four-slide deck",
                        _w(VS + "slide_editor_dialog", "SlideEditorDialog", lambda p, f: _deck(f))),
    "vs_group_editor": ("Video Studio ▸ Slide editor ▸ a group's editor",
                        lambda p, f: _group_editor(f)),
    "vs_card_editor": ("Video Studio ▸ Slide editor ▸ a title card",
                       _w(VS + "card_editor_dialog", "CardEditorDialog",
                          lambda p, f: __import__("src.video_studio.models",
                                                  fromlist=["TitleCard"]).TitleCard())),
    "vs_card_canvas": ("Video Studio ▸ a group ▸ ➕ New designed slide",
                       _w(VS + "card_editor_dialog", "CardEditorDialog",
                          lambda p, f: __import__("src.video_studio.models",
                                                  fromlist=["TitleCard"]).TitleCard(),
                          canvas_mode=True)),
    "vs_scene_editor": ("Video Studio ▸ a scene's editor",
                        _w(VS + "scene_editor", "SceneEditorDialog", lambda p, f: _scene(),
                           project=_p)),
    "vs_ai_scenes": ("Video Studio ▸ ✨ Generate scenes from chapters",
                     _w(VS + "scene_editor", "AISceneGenerationDialog", _ch, project=_p)),
    "vs_scene_action": ("Video Studio ▸ a scene ▸ an action",
                        lambda p, f: _action_dialog(p)),
    "vs_voiceover": ("Video Studio ▸ a scene ▸ Voiceover",
                     _w(VS + "voiceover_editor", "VoiceoverEditorDialog", lambda p, f: _scene(),
                        lambda p, f: f)),
    "vs_hops": ("Video Studio ▸ a scene's hops",
                _w(VS + "hop_manager_dialog", "HopManagerDialog", lambda p, f: _studio(), "s1")),
    "vs_install": ("Video Studio ▸ Install help for a backend", lambda p, f: _install_dialog()),
    "vs_deck_export": ("Video Studio ▸ 📑 Export deck: choose chapters",
                       _w(VS + "chapter_deck_export_dialog", "ChapterDeckExportDialog",
                          [("c1", "Chapter 1: " + LONG, 6), ("c2", "Chapter 2", 3)])),
    "vs_chapter_prose": ("Video Studio ▸ Slide editor ▸ the chapter's prose",
                         _w(VS + "chapter_prose_window", "ChapterProseWindow", lambda p, f: _triples(p),
                            "c1")),
    "vs_text_picker": ("Video Studio ▸ a scene ▸ pick the chapter text",
                       _w(VS + "chapter_text_picker", "ChapterTextPickerDialog", _ch, "c1",
                          scene=lambda p, f: _scene())),
    "vs_slide_preview": ("Video Studio ▸ Slide editor ▸ ▶ Preview",
                         _w(VS + "slide_preview_window", "SlidePreviewWindow",
                            lambda p, f: _deck(f))),
    "vs_audio_editor": ("Video Studio ▸ Slide editor ▸ Edit audio on a take",
                        _w(VS + "audio_editor_dialog", "AudioEditorDialog",
                           lambda p, f: _wav(f), lambda p, f: (lambda *a: None))),
    "vs_social_upload": ("Video Studio ▸ Video editor ▸ Publish",
                         _w(VS + "social_upload_dialog", "SocialUploadDialog",
                            lambda p, f: f / "chapter1.mp4", "Chapter 1: " + LONG,
                            "Mara runs to the pier.")),
    "vs_video_record": ("Video Studio ▸ a title card ▸ Record video",
                        _w(VS + "video_record_dialog", "VideoRecordDialog",
                           lambda p, f: str(f))),
    "vs_video_editor": ("Video Studio ▸ the stitched video's editor",
                        _w(VS + "video_editor_dialog", "VideoEditorDialog",
                           lambda p, f: f / "chapter1.mp4", lambda p, f: f)),
    "vs_chapter_deck": ("Write ▸ a chapter's right-click ▸ ▶ Video ▸ 🎞 Arrange, transitions and "
                        "voice-over… (the chapter-deck editor, F.10)",
                        lambda p, f: _chapter_deck(f)),
    "vs_group_preview": ("Video Studio ▸ a group's ▶ Preview video",
                         _w(VS + "group_preview_window", "GroupPreviewWindow",
                            lambda p, f: f / "group.mp4", LONG)),
    # Dataset Curation (the Training Studio until decision 38) and Model Hub
    "tt_window": ("Dataset Curation (the whole window)", _w(TT, "TrainingToolWindow")),
    "tt_genre_scope": ("Dataset Curation ▸ Fix data ▸ Apply genre scope",
                       _w(TT, "_GenreScopeApplyDialog", lambda p, f: _db(f),
                          initial_genres=["gothic"])),
    "tt_prompt_fit": ("Dataset Curation ▸ Fix data ▸ Audit prompt fit",
                      _w(TT, "_PromptFitAuditDialog", lambda p, f: _db(f))),
    "tt_variability": ("Dataset Curation ▸ Fix data ▸ Prune near-duplicates",
                       _w(TT, "_VariabilityPruneDialog", lambda p, f: _db(f))),
    "tt_quality": ("Dataset Curation ▸ the corpus quality check before a run",
                   lambda p, f: _quality_dialog(f)),
    "tt_scrubber": ("Dataset Curation ▸ Fix data ▸ Scrub rows",
                    _w(TT, "_RowScrubberDialog", lambda p, f: _db(f))),
    "tt_browser": ("Dataset Curation ▸ Browse rows…",
                   _w(TT, "_CorpusBrowserDialog", lambda p, f: _db(f))),
    "tt_filter": ("Dataset Curation ▸ Choose collections",
                  _w(TT, "_CorpusFilterDialog", lambda p, f: _db(f))),
    "tt_upload": ("Dataset Curation ▸ Add data ▸ Upload local writing",
                  _w(TT, "_UploadCorpusDialog", lambda p, f: _db(f))),
    "tt_pacing": ("Dataset Curation ▸ Pacing pairs",
                  _w(TT, "_PacingPairsDialog", lambda p, f: _db(f))),
    "tt_rephrase_pairs": ("Dataset Curation ▸ Rephrase pairs",
                          _w(TT, "_RephrasePairsDialog", lambda p, f: _db(f))),
    "tt_add_data": ("Dataset Curation ▸ Add data (three choices)",
                    lambda p, f: _tile_dialog()),
    "tt_fix_data": ("Dataset Curation ▸ Fix data (the choices)", lambda p, f: _fix_dialog()),
    "tt_smart_download": ("Dataset Curation ▸ Smart download",
                          _w(TT, "_SmartDownloadDialog", db_path=lambda p, f: _db(f),
                             intent="voice", genres=["gothic"], tones=["dark"])),
    "tt_library": ("Dataset Curation ▸ Add data ▸ Open the corpus library",
                   _w(TT, "_CorpusLibraryDialog", lambda p, f: _db(f), intent="voice",
                      genres=["gothic"], tones=[])),
    "tt_add_corpus": ("Dataset Curation ▸ Library ▸ Add a corpus", _w(TT, "_AddCorpusDialog")),
    "tt_presets": ("Dataset Curation ▸ Manage presets", _w(TT, "_ManagePresetsDialog")),
    "tt_project_import": ("Dataset Curation ▸ Add data ▸ Import from a Writer project",
                          _w(TT, "_ProjectImportDialog", lambda p, f: _db(f))),
    "hub_test_history": ("Model Hub ▸ a model's test history",
                         _w("src.ui.test_history_widgets", "TestHistoryDialog", "sample-model")),
    "hub_row_edit": ("Model Hub ▸ test history ▸ edit a test", lambda p, f: _row_edit()),
    "base_models": ("Model Hub ▸ 👁 Hidden models…",
                    _w("src.ui.model_picker_widget", "BaseModelManagerDialog")),
    "checkpoint_manifest": ("Write ▸ a chapter's checkpoint (paragraph review)",
                            _w("src.ui.checkpoint_manifest_dialog", "CheckpointManifestDialog",
                               PROSE, source_label="Chapter 1", genre="gothic")),
    # Write and its tools
    "w_annotations": ("Write ▸ 📝 ▸ View all annotations", lambda p, f: _annotations(p)),
    "w_annotation": ("Write ▸ 📝 ▸ Add an annotation",
                     _w("src.ui.annotations", "AnnotationDialog", line_number=3,
                        available_characters=lambda p, f: p.characters,
                        available_chapters=_ch)),
    "w_bulk_cut": ("Write ▸ Draft ▸ Cut chapters…",
                   _w("src.ui.bulk_cut_chapters_dialog", "BulkCutChaptersDialog", _ch,
                      project_dir=lambda p, f: f, project_name="Sample")),
    "w_canon_add": ("Write ▸ right-click ▸ Add to canon",
                    _w("src.ui.canon_add_dialog", "CanonAddDialog", _p, "character",
                       "Mara Venn", llm_factory=lambda p, f: (lambda: None))),
    "w_consistency": ("Write ▸ Review ▸ Consistency", lambda p, f: _consistency(p)),
    "w_draft_editor": ("Write ▸ Draft ▸ 📚 Manuscript ▾ ▸ Edit drafts",
                       _w("src.ui.draft_editor_window", "DraftEditorWindow", _p)),
    "w_tts_settings": ("Write ▸ 🔊 Read Aloud ▸ Settings", lambda p, f: _tts_settings()),
    "w_tts_document": ("Write ▸ Read aloud ▾ ▸ Export text for a speech program",
                       _w("src.ui.enhanced_text_editor", "TTSDocumentGeneratorDialog", PROSE,
                          "Chapter 1")),
    "w_speaker": ("Write ▸ Read Aloud script ▸ edit a speaker", lambda p, f: _speaker()),
    "w_context": ("Write ▸ right-click ▸ Look Up Context",
                  _w("src.ui.enhanced_text_editor", "ContextLookupDialog", "Mara Venn",
                     "Protagonist. Guarded, clipped. " * 20)),
    "w_quick_ref": ("Write ▸ right-click ▸ Look Up Context ▸ Characters",
                    _w("src.ui.enhanced_text_editor", "QuickReferenceDialog",
                       lambda p, f: [c.name for c in p.characters], "Character")),
    "w_export_audio": ("Write ▸ Export ▸ Audio", _w("src.ui.export_audio_dialog",
                                                     "ExportAudioDialog", _ch, 0)),
    "w_export_doc": ("Write ▸ Export ▸ Document",
                     _w("src.ui.export_document_dialog", "ExportDocumentDialog", True,
                        project=_p)),
    "w_export_summary": ("Write ▸ Export ▸ Summary",
                         _w("src.ui.export_summary_dialog", "ExportSummaryDialog", _p)),
    "w_find_replace": ("Write ▸ Find and replace",
                       _w("src.ui.find_replace_dialog", "FindReplaceDialog", replace_mode=True)),
    "w_flag_chat": ("Write ▸ hover card ▸ 💬 Ask about a flag",
                    _w("src.ui.flag_chat_dialog", "FlagChatDialog", paragraph=PROSE, start=4,
                       end=9, category="style", word="storm", reason="Weather opening.",
                       project=_p, llm_factory=lambda p, f: (lambda: None))),
    "w_goal": ("Companion ▸ Set a writing goal", _w("src.ui.habit_view", "GoalDialog")),
    "w_chapter_range": ("Write ▸ choose a range of chapters",
                        lambda p, f: _w("src.ui.manuscript_editor", "_ChapterRangeDialog", _ch,
                                        p.manuscript.chapters[0])(p, f)),
    "w_similar": ("Write ▸ right-click ▸ Find similar passages",
                  _w("src.ui.manuscript_editor", "SimilaritySearchDialog", "the pier", _p)),
    "w_search": ("Write ▸ Advanced search",
                 _w("src.ui.manuscript_editor", "AdvancedSearchDialog", _p)),
    "w_long_rating": ("Critique ▸ Rate this chapter's report (long form)",
                      _w("src.ui.rating_bar", "LongFormRatingDialog", "Chapter 1: " + LONG,
                         [{"title": "Runs to the pier"}, {"title": "Meets Voss"}],
                         plan_summary="Mara reaches the pier.")),
    "w_revisions": ("Write ▸ Draft ▸ Revisions of a chapter",
                    lambda p, f: _w("src.ui.revision_dialog", "RevisionDialog",
                                    p.manuscript.chapters[0], f, PROSE)(p, f)),
    "w_world_word": ("Write ▸ right-click ▸ World word", lambda p, f: _world_word(p)),
    "w_checkpoints": ("File ▸ Project checkpoints",
                      _w("src.ui.project_checkpoints_dialog", "ProjectCheckpointsDialog",
                         lambda p, f: f, project_name="Sample")),
    "w_deleted": ("File ▸ Put Back Deleted…", lambda p, f: _deleted(f)),
    "w_llm_package": ("File ▸ Import an AI package",
                      _w("src.ui.llm_package_dialog", "LLMPackageImportDialog",
                         lambda p, f: f, _p)),
    "w_new_voice_group": ("Dataset Curation ▸ Browse rows ▸ by voice ▸ New group",
                          _w("src.ui.voice_groups_view", "NewGroupDialog",
                             {"a": {"label": "Teller County", "character_name": ""},
                              "b": {"label": "Born in Blood", "character_name": ""},
                              "c": {"label": "Mara (Teller County)",
                                    "character_name": "Mara"}}, ["a"])),
    "w_add_event_arc": ("Plot ▸ Add this to the arc",
                        _w("src.ui.add_event_to_arc_dialog", "AddEventToArcDialog", _ch,
                           "Mara reaches the pier", "She runs through the storm.")),
    "w_love_interest": ("Characters ▸ a character ▸ Add a love interest",
                        _w("src.ui.characters_widget", "_LoveInterestDialog",
                           lambda p, f: p.characters)),
    "w_entity_picker": ("Visuals ▸ pick a character",
                        _w("src.ui.image_generator_widget", "EntityPickerDialog", "Characters",
                           lambda p, f: [(c.name, c.personality) for c in p.characters])),
    "connection_test": ("Settings ▸ Cloud models ▸ Test connections (no test is run)",
                        lambda p, f: _connection_test()),
    "creativeos_settings": ("CreativeOS ▸ Settings",
                            _w("src.ui.creativeos_settings_dialog", "CreativeOSSettingsDialog")),
    # Plot
    "plot_event": ("Plot ▸ an event", _w("src.ui.plot.plot_event_editor", "PlotEventEditor",
                                          available_characters=_names)),
    "plot_act_names": ("Plot ▸ Act names", _w("src.ui.plot.plot_manager", "ActNamesDialog", 3,
                                               ["Setup", "Confrontation", "Resolution"])),
    "plot_event_popup": ("Plot ▸ an event's description",
                         lambda p, f: _w("src.ui.plot.plot_manager", "EventDescriptionPopup",
                                         _plot_event())(p, f)),
    "plot_promise": ("Plot ▸ Promises ▸ a promise",
                     _w("src.ui.plot.plot_manager", "PromiseEditor", available_characters=_names)),
    "plot_tension": ("Plot ▸ Tensions ▸ a tension",
                     _w("src.ui.plot.plot_manager", "TensionEditor", available_characters=_names)),
    "plot_theme": ("Plot ▸ Themes ▸ a theme",
                   _w("src.ui.plot.plot_manager", "ThemeEditor", available_characters=_names)),
    "plot_subplot": ("Plot ▸ Subplots ▸ a subplot", _w("src.ui.plot.plot_manager", "SubplotEditor")),
    # World
    "wb_record": ("World ▸ a simple record (Languages, Calendars …)", lambda p, f: _record()),
    "wb_climate": ("World ▸ Climate presets ▸ a preset",
                   _w(WB + "climate_preset_builder", "ClimatePresetEditor")),
    "wb_language": ("World ▸ Cultures ▸ a language", _w(WB + "culture_builder", "LanguageEditor")),
    "wb_ritual": ("World ▸ Cultures ▸ a ritual", _w(WB + "culture_builder", "RitualEditor")),
    "wb_music": ("World ▸ Cultures ▸ a music style", _w(WB + "culture_builder", "MusicStyleEditor")),
    "wb_art": ("World ▸ Cultures ▸ an art form", _w(WB + "culture_builder", "ArtFormEditor")),
    "wb_tradition": ("World ▸ Cultures ▸ a tradition", _w(WB + "culture_builder", "TraditionEditor")),
    "wb_cuisine": ("World ▸ Cultures ▸ a cuisine", _w(WB + "culture_builder", "CuisineEditor")),
    "wb_trade_graph": ("World ▸ Economy ▸ Trade routes graph",
                       _w(WB + "economy_builder", "TradeRouteGraphDialog", [],
                          lambda p, f: _factions())),
    "wb_good": ("World ▸ Economy ▸ a good",
                lambda p, f: _w(WB + "economy_builder", "GoodEditorDialog", _good())(p, f)),
    "wb_trade_route": ("World ▸ Economy ▸ a trade route",
                       lambda p, f: _w(WB + "economy_builder", "TradeRouteEditorDialog",
                                       _route(), _factions(), ["Salt", "Rope"])(p, f)),
    "wb_economy": ("World ▸ Economy ▸ an economy",
                   _w(WB + "economy_builder", "EconomyEditorDialog",
                      available_factions=lambda p, f: _factions())),
    "wb_encyclopedia": ("World ▸ Encyclopedia ▸ an entry",
                        _w(WB + "encyclopedia_widget", "_EntryDialog",
                           categories=["People", "Places"])),
    "wb_planet": ("World ▸ Star Systems ▸ a planet",
                  _w(WB + "enhanced_star_system_builder", "PlanetEditorDialog")),
    "wb_faction_graph": ("World ▸ Factions ▸ Relationships graph",
                         _w(WB + "faction_builder", "FactionRelationshipGraphDialog",
                            lambda p, f: _factions())),
    "wb_faction": ("World ▸ Factions ▸ a faction",
                   _w(WB + "faction_builder", "FactionEditor",
                      available_factions=lambda p, f: _factions(), project=_p)),
    "wb_fauna": ("World ▸ Fauna ▸ a creature", _w(WB + "fauna_builder", "FaunaEditor", project=_p)),
    "wb_flora": ("World ▸ Flora ▸ a plant", _w(WB + "flora_builder", "FloraEditor", project=_p)),
    "wb_map_settings": ("World ▸ Maps ▸ Map settings", lambda p, f: _map_settings()),
    "wb_shape_tool": ("World ▸ Maps ▸ Shape tool", _w(WB + "map_settings_dialog", "ShapeToolDialog")),
    "wb_terrain_tool": ("World ▸ Maps ▸ Terrain tool",
                        _w(WB + "map_settings_dialog", "TerrainToolDialog")),
    "wb_pen_tool": ("World ▸ Maps ▸ Pen tool", _w(WB + "map_settings_dialog", "PenToolDialog")),
    "wb_branch": ("World ▸ Military ▸ a force ▸ a branch", lambda p, f: _branch()),
    "wb_myth": ("World ▸ Mythology ▸ a myth", _w(WB + "mythology_builder", "MythEditor",
                                                  project=_p)),
    "wb_place": ("World ▸ Places ▸ a place", _w(WB + "place_builder", "PlaceEditor", project=_p)),
    "wb_technology": ("World ▸ Technology ▸ a technology",
                      _w(WB + "technology_builder", "TechnologyEditor", project=_p)),
    "wb_history_event": ("World ▸ History & Timeline ▸ an event",
                         _w(WB + "timeline_builder", "HistoricalEventEditorDialog")),
    "wb_import_preview": ("World ▸ Import ▸ preview a file", lambda p, f: _import_preview(f)),
}


# ── Factories that need more than arguments ────────────────────────────

def _group_editor(folder: Path):
    from src.ui.video_studio.group_editor_dialog import GroupEditorDialog
    deck = _deck(folder)
    return GroupEditorDialog(deck, deck.groups[0])


def _action_dialog(project):
    from src.ui.video_studio.scene_action_dialog import SceneActionDialog
    scene = _scene()
    return SceneActionDialog(scene.actions[0], project=project, scene=scene)


def _install_dialog():
    from src.ui.video_studio.install_dialog import InstallDialog
    from src.video_studio.backends.registry import all_backends
    backends = all_backends()
    pick = next((b for b in backends if b.install_steps()), backends[0])
    return InstallDialog(pick)


def _quality_dialog(folder: Path):
    import json
    from src.ui.dataset_curation_window import _CorpusQualityDialog
    path = folder / "dataset.jsonl"
    path.write_text("\n".join(json.dumps({"instruction": "Rewrite.", "input": PROSE,
                                          "output": PROSE.upper()}) for _ in range(20)))
    return _CorpusQualityDialog(jsonl_path=path, intent="voice", selected_genres=["gothic"],
                                selected_tones=["dark"])


_TILES = [("upload", "📚", "Upload local writing",
           "Pick text files (or a zip) of writing you admire. The studio splits, tags, and "
           "ingests each as training rows."),
          ("project", "📖", "Import from a Writer project",
           "Pull chapters from one of your existing Writer projects, tag them with voice and "
           "genre, and ingest as corpus rows."),
          ("library", "🌐", "Open the corpus library",
           "Browse curated public-domain corpora to download — or register your own URLs / "
           "local folders to ingest.")]


def _tile_dialog():
    from src.ui.dataset_curation_window import _ChoiceTileDialog
    return _ChoiceTileDialog(window_title="Add training data",
                             intro="Where should the new training data come from? Pick a "
                                   "source and the matching tool opens.", tiles=_TILES)


def _fix_dialog():
    from src.ui.dataset_curation_window import _FixDataPickerDialog
    tiles = [(k, i, t, d) for k, i, t, d in _TILES] + [
        ("audit_fit", "🎯", "Audit prompt fit (cluster review)",
         "Group rows by source_type × shape, cluster each bucket, and surface outlier "
         "clusters."),
        ("rebuild", "♻", "Rebuild catalog downloads",
         "Drop every row that came through the catalog downloader so you can re-download.")]
    return _FixDataPickerDialog(tiles=tiles, current_genres=["gothic"])


def _row_edit():
    from src.data.model_test_store import TestResult
    from src.ui.test_history_widgets import _RowEditDialog
    return _RowEditDialog(TestResult(id="t1", model_name="sample-model", model_path="",
                                     category="rephrase", prompt=PROSE, response=PROSE,
                                     rating=3, notes="Close, a little flat."))


def _annotations(project):
    from src.models.project import Annotation
    from src.ui.annotation_list_dialog import AnnotationListDialog
    notes = [Annotation(id=f"n{i}", line_number=i + 1, content=f"Note {i + 1}: check the tide "
                                                               "times against chapter 4.")
             for i in range(4)]
    return AnnotationListDialog(notes)


def _consistency(project):
    from src.ui.consistency_dialog import ConsistencyDialog
    return ConsistencyDialog(lambda scope: _triples(project), ["Mara Venn"],
                             lambda *a: None, lambda *a: 0)


def _deleted(folder, empty=False):
    """File ▸ Put Back Deleted… (LF.24), on a project of its own: a chapter with a
    long name, a subproject's, a saved draft's, and one from before the piece; and
    (LF.25) a dropped subproject, a dropped draft, and versions kept from another."""
    import json
    from types import SimpleNamespace
    from src.models import deleted_store as store
    from src.models import draft_versions
    from src.models.project import Chapter, WriterProject
    from src.ui.deleted_things import DeletedWindow
    home = Path(folder) / ("empty" if empty else "deleted")
    home.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name="Sample")
    side = p.create_subproject("The Lighthouse Letters")
    for ms, titles in ((p.manuscript, ("The Pier", LONG, "Low Water", "Dawn")), (side.manuscript, ("First Letter",))):
        for i, title in enumerate(titles, 1):
            ms.chapters.append(Chapter(id=f"{title[:5]}{i}", number=i, title=title, content=PROSE,
                                       folder_root=ms.folder_root))
    draft = p.create_draft_from_current("Second try")
    p.save_project(str(home / "Sample.writerproj"))
    if not empty and not (home / store.DELETED_DIR).exists():
        main = p.manuscript.chapters
        for order, chapter, extra in ((main, main[2], {}), (draft.chapters, draft.chapters[0], {"draft": draft}),
                                      (side.manuscript.chapters, side.manuscript.chapters[0], {"scope": side.id}),
                                      (main, main[1], {})):
            store.keep(p, order, [chapter], home, **extra)
            order.remove(chapter)
        old = home / store.DELETED_DIR / "draft_20261217_110000" / "chapter_001"
        old.mkdir(parents=True)                               # as LF.18 left a dropped draft's versions
        (old / "revision_001.md").write_text(PROSE, encoding="utf-8")
        gone = p.create_subproject("The Keeper's Daughter")
        gone.manuscript.chapters.append(Chapter(id="kd1", number=1, title="Salt", content=PROSE,
                                                folder_root=gone.manuscript.folder_root))
        p.create_draft_from_current("First try", source=gone.manuscript)
        p.save_project(p.project_path)
        draft_versions.drop(p, draft, False)
        p.save_project(p.project_path)
        p.delete_subproject(gone.id, project_file=p.project_path)
        days = {gone.name: 24, draft.name: 23, LONG: 22, "The Pier": 21, "First Letter": 20}
        for record in list(home.glob(f"**/{store.DELETED_DIR}/*/{store.RECORD}")):
            about = json.loads(record.read_text(encoding="utf-8"))   # the same days in every picture
            day = f"2026-12-{days.get(about['title'], 19)}"
            about["deleted_at"] = f"{day}T17:20:00"
            record.write_text(json.dumps(about), encoding="utf-8")
            named = record.parent.name                        # LF.26: the later of the two counts
            record = record.parent.rename(record.parent.with_name(
                f"{named[:named.rindex('_202')]}_{day.replace('-', '')}_172000")) / store.RECORD
            if about["title"] == "Low Water":
                record.unlink()                               # as LF.17 left it
                record.parent.rename(record.parent.with_name("chapter_003_20261218_091500"))
    window = DeletedWindow(SimpleNamespace(project=p))
    window.rows.setCurrentRow(0)
    return window


class _Voices:
    """A voice engine with two voices and nothing behind it."""

    def get_available_engines(self):
        from src.services.tts_service import TTSEngine
        return list(TTSEngine)

    def get_voices(self):
        from types import SimpleNamespace as V
        return [V(id="v1", name="Daniel", language="en-GB"),
                V(id="v2", name="Samantha", language="en-US")]

    def get_paragraph_pause_ms(self):
        return 400

    def __getattr__(self, name):
        return lambda *a, **k: None


def _tts_settings():
    from src.ui.enhanced_text_editor import TTSSettingsDialog
    return TTSSettingsDialog(_Voices())


def _speaker():
    from src.services.tts_document_generator import SpeakerConfig
    from src.ui.enhanced_text_editor import SpeakerEditDialog
    return SpeakerEditDialog(SpeakerConfig(speaker_id=1, name="Narrator", voice_id="en-GB-1",
                                           description="Close third, low and even."))


def _plot_event():
    from src.models.project import PlotEvent
    return PlotEvent(id="e1", title="Mara reaches the pier", description=PROSE)


def _world_word(project):
    from src.ui.world_word_dialog import WorldWordDialog

    class _NoModel(WorldWordDialog):
        def _init_llm(self):
            self.llm_client = None
    return _NoModel("Wardens", project=project, chapter_content=PROSE)


def _connection_test():
    from src.ui.settings_dialog import ConnectionTestDialog

    class _NoTest(ConnectionTestDialog):
        def _start_tests(self):                 # the real one reaches each provider
            pass
    return _NoTest({"claude": ("sk-sample", "claude"), "openai": ("sk-sample", "gpt"),
                    "gemini": ("sample", "gemini"), "huggingface": ("hf_sample", None)})


def _record():
    from src.ui.worldbuilding._record_dialog import RecordDialog
    return RecordDialog("Language", [("name", "Name", "line", None),
                                     ("family", "Family", "choice", ["Coastal", "Inland"]),
                                     ("notes", "Notes", "text", None)],
                        {"name": "Saltmarsh cant", "notes": PROSE})


def _good():
    from src.models.worldbuilding_objects import Good
    return Good(name="Salt", category="food")


def _route():
    from src.models.worldbuilding_objects import TradeRoute
    return TradeRoute(from_faction="f1", to_faction="f2")


def _map_settings():
    from src.models.worldbuilding_objects import WorldMap
    from src.ui.worldbuilding.map_settings_dialog import MapSettingsDialog
    return MapSettingsDialog(WorldMap(id="m1", name="Gallow's Reach"))


def _branch():
    from src.models.worldbuilding_objects import MilitaryBranch
    from src.ui.worldbuilding.military_builder import MilitaryBranchEditor
    return MilitaryBranchEditor(MilitaryBranch(name="Harbour watch", branch_type="navy"))


def _import_preview(folder: Path):
    import json
    from src.ui.worldbuilding.worldbuilding_importer import ImportPreviewDialog
    path = folder / "world.json"
    path.write_text(json.dumps({"factions": [{"name": "Harbour Guild", "description": PROSE}]}))
    return ImportPreviewDialog(str(path))


def guard() -> None:
    """Nothing these windows do may reach the network, start a program
    (ffmpeg, pip, a model server) or open a camera or microphone."""
    import socket
    import subprocess

    def refuse(*a, **k):
        raise OSError("the screen harness allows no network or programs")
    socket.socket.connect = refuse
    socket.create_connection = refuse
    subprocess.Popen.__init__ = refuse
    try:
        from PyQt6.QtCore import QProcess
        QProcess.start = lambda self, *a, **k: None
        QProcess.startDetached = staticmethod(lambda *a, **k: (False, 0))
    except Exception:
        pass
    try:
        from PyQt6.QtMultimedia import QAudioDevice, QCameraDevice, QMediaDevices
        QMediaDevices.audioInputs = staticmethod(lambda: [])
        QMediaDevices.defaultAudioInput = staticmethod(lambda: QAudioDevice())
        QMediaDevices.videoInputs = staticmethod(lambda: [])
        QMediaDevices.defaultVideoInput = staticmethod(lambda: QCameraDevice())
    except Exception:
        pass


def build(name: str, project, folder: Path):
    """The window ``name``, built on the sample (not yet shown)."""
    return WINDOWS[name][1](project, folder)


# Added by A.23b: the beat window, three sample versions of a beat and a
# bar with something to say (sample figures; no model, no project saved).
_BEAT_ONE = ("The hold was black as the inside of a boot, and the noise of the sea came "
             "through the planks so near that I thought it must come in upon me.\n\n"
             "My head ached where the blow had fallen. I put up my hands and found them "
             "bound before me with a cord that bit into the wrists.")
_BEAT_TWO = ("I woke in the dark, and for a long while I could not tell where I was, only "
             "that the floor rose and fell under me.\n\n"
             "Then I heard the sea, and the creak of timbers, and I knew it all at once.")
_BEAT_THREE = ("It was the motion that told me first. The boards heaved and settled, and "
               "somewhere above a block knocked against a spar.")


def _beat_window(project, folder):
    from src.ai import beat_choice, draft_engine
    from src.ai.draft_checks import Finding
    from src.ui.beat_window import BeatWindow
    win = BeatWindow(None)
    versions = [draft_engine.Version(_BEAT_ONE, [], 0.41),
                draft_engine.Version(_BEAT_TWO, [Finding("beat_place", "fix")], 0.63),
                draft_engine.Version(_BEAT_THREE, [], float("nan"))]

    def measure(text):
        return beat_choice.Bar(voice=0.41, voice_word="close", words=len(text.split()),
                               planned=450, plot_have=3, plot_of=3, lines_in=1, lines_of=1,
                               continuity=[Finding("start_state", "fix", "Mr. Riach came in",
                                                   "Mr. Riach left earlier in the chapter.")],
                               flat=[Finding("flat", "note", "It was dark.", "Flat")] * 2)
    win.show_beat(2, 7, "He wakes bound in the hold", versions, measure=measure)
    return win


WINDOWS["beat_window"] = ("The chat's beat window: three versions of a beat, your beat and the "
                          "bar (A.23b)", _beat_window)

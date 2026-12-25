"""Screenshot and clutter-count harness (piece U.2).

One command draws screens at every size the plan supports, checks them, and
counts their clutter against the 0.2 baseline:

    venv/bin/python scripts/screen_harness.py                  # every screen
    venv/bin/python scripts/screen_harness.py improve companion write
    venv/bin/python scripts/screen_harness.py --list
    venv/bin/python scripts/screen_harness.py --compare <earlier run folder>
    venv/bin/python scripts/screen_harness.py --menus write     # menus as counted

Each screen is opened on a small sample project built in code (never a real
project), drawn at 1024×600, 1440×900 and 2560×1440, and once at 150%
scaling at 1440×900. Every size runs in its own process with a simulated
screen of that size, so "opens no larger than the screen" is tested for
real. Images go to a scratch folder (printed at the end) with ``report.json``.

The report lists:

* windows larger than their screen;
* text-holding widgets drawn smaller than a readable height (rule 12);
* parts of Write's side panel cut off at its right, or that need sideways
  scrolling (LF.3);
* tabs, sections, menu items and visible buttons per screen, compared with
  ``docs/publishing/screens_baseline.json`` (rule 13: no count may rise).
  Menu items follow decision 11: a menu of one closely related group
  (``GROUPED_MENUS``) counts as one entry; the every-item count is in the
  report beside it.

``--compare`` checks every image against an earlier run, pixel for pixel:
the proof that a refactor changed nothing visible.

Exit code 0 = no problems, 1 = a problem was found.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.utils.scratch_settings import for_script as _scratch  # noqa: E402
_scratch()   # never the writer's own preferences (12 Dec)
BASELINE = ROOT / "docs" / "publishing" / "screens_baseline.json"

SIZES = [(1024, 600, 1.0), (1440, 900, 1.0), (2560, 1440, 1.0), (1440, 900, 1.5)]
COUNT_AT = (1440, 900, 1.0)          # the baseline was measured at this size

SCREENS = {
    # name: (kind, description)  kind: "dialog" | "page" | "panel"
    "suggestions": ("retired", "The old Suggestions window (retired in D.12)"),
    "companion": ("panel", "Write side panel: the Companion, in Feedback (E.4)"),
    "style": ("retired", "Write side panel: Style (retired in D.6)"),
    "preview": ("panel", "Write side panel: Preview, shown as a Manuscript page (E.7)"),
    "planner": ("panel", "Write side panel: Planner"),
    "feedback": ("panel", "Write side panel: Feedback, the Companion in it (E.4)"),
    "write": ("page", "Write tab (chapter list and editor)"),
    "plot": ("page", "Plot tab"),
    "characters": ("page", "Characters tab"),
    "world": ("page", "World tab"),
    "attributions": ("page", "Attributions tab"),
    "visuals": ("page", "Visuals tab"),
    "prose_profile": ("page", "Prose Profile tab"),
    "critique": ("page", "Critique tab"),
    "video_studio": ("page", "Video Studio tab"),
    "publishing": ("page", "Publishing tab"),
    "assistant": ("page", "Side panel beside every screen but Write, no chapter open, at Chat "
                          "(D.16; the separate sidebar went in D.18; D.20: Planner · Feedback · "
                          "Companion · Chat under the line naming the chapter with Change ▾)"),
    "outline": ("retired", "Sidebar: Chapter Outline (retired in D.17)"),
    "companion_goal": ("panel", "Companion with writing goals set and a sample record (H.1)"),
    "habit": ("dialog", "Your writing record: the 12-week window, with a sample record (H.1)"),
    "main_tabs": ("tabs", "The main window's list with a row for each screen, Characters open; "
                          "no tabs drawn (E.2b, decision 41; D.4 and decision 37 before)"),
    "main_tabs_ten": ("retired", "The same with the old ten tabs (retired in D.11)"),
    "critique_analysis": ("report", "Critique: Analyze ▾ ▸ Prose run as a report, with a sample reply (D.5)"),
    "critique_analysis_nomodel": ("report", "Critique: Analyze ▾ ▸ Writing hints with no model (D.5)"),
    "critique_character_check": ("report", "Critique: Analyze ▾ ▸ Characters with no model, the scan across the book (P.8)"),
    "character_book": ("page", "Characters: a character's Across the book section, open, on a 12-chapter sample (P.8)"),
    "ratings_by_voice": ("dialog", "Training Studio ▸ Browse rows…, Source: rated rewrites, by voice, on sample ratings (V.5)"),
    "improve": ("dialog", "Improve window: 💡 Suggestions tab, with a sample reply (D.2b)"),
    "improve_critique": ("dialog", "Improve window: 📝 Critique tab, with a sample reply (D.2b)"),
    "improve_expand": ("dialog", "Improve window: 🔍 Expand tab, word scan, no model (D.2b)"),
    "improve_rephrase": ("dialog", "Improve window: ✨ Rephrase tab, with sample options, no "
                                   "model (D.2c)"),
    "publishing_package": ("page", "Publishing tab with 📦 Submission package open: the "
                                   "synopsis filled in from a sample plan, no model (9.3)"),
    "write_tree": ("page", "Write: the manuscript tree with long names, eight novellas and "
                           "the “Moved … · Undo” line (D.10, U.3a)"),
    "write_tiled": ("page", "Write at the main window's share when a screen is in its own "
                            "window (58% of the screen; D.4, U.3a)"),
    "critique_window": ("dialog", "The Critique in its own window at 42% of the screen (at "
                                  "least 420 px), with a sample report (2.5, D.4, U.3a)"),
    "fix_all": ("dialog", "Fix all like this: the list with a tick box each (3.4, U.3a)"),
    "hover_card": ("dialog", "The editor's hover card on a repeated misspelling, with its "
                             "“Fix all … like this” tick box (3.4, U.3a)"),
    "chapter_stages": ("dialog", "Set the stage of several chapters, on a novella with a "
                                 "long name and twelve chapters (3.1, U.3a)"),
    "settings": ("dialog", "Settings at the size it opens, on ✨ AI Features (the other "
                           "pages built on a stand-in, as the tests do; U.3a)"),
}
# Added by U.3b: each screen D.4 can open in its own window, at the width it
# is tiled at the first time (42% of the screen, at least 420 px). A screen
# that needs more than that share is a problem.
TILED_SCREENS = {f"{key}_tiled": key for key in (
    "plot", "characters", "world", "visuals", "video_studio", "prose_profile",
    "attributions", "publishing")}
for _tiled, _key in TILED_SCREENS.items():
    SCREENS[_tiled] = ("page", f"{SCREENS[_key][1]} in its own window, at 42% of the "
                               "screen (at least 420 px; D.4, U.3b)")
# Added by U.3a: the sweep's screens that were not drawn before. Drawn, not
# counted (not in the 0.2 baseline; Write is counted as "write").
# Added by U.3b: windows that could not fit 1024 × 600 (taller than the
# screen, or opening larger than it), each opened empty, as a new entry.
DIALOG_SCREENS = {
    "world_event_editor": ("src.ui.worldbuilding.map_builder_widgets", "EventEditorDialog",
                           "World ▸ Maps: an event"),
    "world_place_editor": ("src.ui.worldbuilding.map_builder", "PlaceEditorDialog",
                           "World ▸ Maps: a place"),
    "world_landmark_editor": ("src.ui.worldbuilding.map_builder_widgets",
                              "LandmarkEditorDialog", "World ▸ Maps: a landmark"),
    "star_system_editor": ("src.ui.worldbuilding.enhanced_star_system_builder",
                           "EnhancedStarSystemEditor", "World ▸ Star Systems: a system"),
    "army_editor": ("src.ui.worldbuilding.military_builder", "ArmyEditorDialog",
                    "World ▸ Military: a force"),
    "magic_system_editor": ("src.ui.worldbuilding.magic_system_builder", "MagicSystemEditor",
                            "World ▸ Magic Systems: a system"),
    "import_guide": ("src.ui.import_guide_dialog", "ImportGuideDialog",
                     "Project Import & Setup Guide"),
    "json_import": ("src.ui.json_import_dialog", "JSONImportDialog",
                    "Import AI-Generated Data"),
    "launcher": ("src.ui.creative_os_launcher", "CreativeOSLauncher", "The CreativeOS launcher"),
    "model_hub": ("src.ui.model_hub_window", "ModelHubWindow", "Local Models Hub"),
    "local_corpus": ("src.ui.dataset_curation_window", "_AddLocalCorpusDialog",
                     "Dataset Curation: Add Local Corpus"),
}
for _name, (_m, _c, _what) in DIALOG_SCREENS.items():
    SCREENS[_name] = ("dialog", f"{_what}, opened empty (U.3b)")
# Added by D.13: Write with each of its ribbon's other tabs shown (Home is
# "write"). Drawn here; what each tab holds is counted with "write" and
# reported beside it (``write_ribbon``), not against the baseline.
RIBBON_SCREENS = {"write_review": "Review", "write_insert": "Insert", "write_draft": "Draft",
                  "write_tests": "Tests"}                                   # C.1: the fifth tab
#: Where a page's tools are since LF.6: Review's Checks is a button of the line,
#: the Tests page is Feedback's More reports ▾.
RIBBON_HOMES = {"Review": "Checks ▾", "Tests": "Feedback ▸ More reports ▾"}
for _name, _tab in RIBBON_SCREENS.items():
    SCREENS[_name] = ("page", f"Write with {RIBBON_HOMES.get(_tab, _tab + ' ▾')} open "
                              "(D.13's tab, E.3's menu, LF.6's place)")
# Added by D.13c: Write with "Where you left off" on the ribbon's row (a
# sample line), on each tab, and the Feedback tab with a sample item from
# each source (the Companion, the Critique, the Improve window). Drawn, not
# counted ("write" and "feedback" are counted).
LEFT_OFF_SCREENS = {"write_left_off": "Home", "write_left_off_review": "Review",
                    "write_left_off_insert": "Insert", "write_left_off_draft": "Draft"}
for _name, _tab in LEFT_OFF_SCREENS.items():
    SCREENS[_name] = ("page", f"Write with “Where you left off” on the ribbon, "
                              f"{RIBBON_HOMES.get(_tab, _tab)} open (D.13c)")
SCREENS["planner_beats"] = ("panel", "Write side panel: Planner ▸ Events with a sample outline "
                                     "of four beats, one done and one selected (D.17)")
SCREENS["chat_panel"] = ("panel", "Write side panel: Chat, its fourth tab (Planner · Feedback · "
                                 "Companion · Chat), with a sample conversation (D.18). Drawn, "
                                 "not counted: Chat's buttons are counted as assistant")
SCREENS["feedback_sources"] = ("panel", "Write side panel: Feedback with sample items from the "
                                        "Companion, the Critique and the Improve window (D.13c)")
# Added by U.3b's second session: windows that open on something (a deck,
# a scene, a training database, a chapter …), each built on a sample in a
# scratch folder (``harness_windows.py``): no model, no network, nothing
# of the writer's. Drawn and counted; their counts joined the baseline as
# found (27 Nov 2026).
sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness_windows  # noqa: E402
import harness_theme  # noqa: E402  (N.1: the two themes, contrast)
import harness_seen  # noqa: E402  (LF.8b, LF.14: everything drawn can be seen)
import harness_main_buttons  # noqa: E402  (D.8: one coloured button a screen)

WINDOW_SCREENS = harness_windows.WINDOWS
for _name, (_where, _make) in WINDOW_SCREENS.items():
    SCREENS[_name] = ("dialog", f"{_where} (sample; U.3b, second session)")
# Decision 38 (12 Dec): model training left for its own tool; the Training
# Studio is Dataset Curation. These went with training (see RETIRED).
for _name, _what in {
        "modal_cost": "Training Studio: Modal cost and pricing",
        "tt_trained_models": "Training Studio ▸ Trained models",
        "tt_modal_confirm": "Training Studio ▸ Train on Modal: confirm",
        "tt_modal_credentials": "Training Studio ▸ Modal sign-in",
        "tt_report": "Training Studio ▸ Training report",
        "tt_drift": "Training Studio ▸ Check a model for drift"}.items():
    SCREENS[_name] = ("retired", f"{_what} (retired by decision 38)")
# Added by 9.1: the final sweep under way (Write with the Companion's card at
# copyedit, on a three-chapter sample, no model) and the Critique's record
# of what a sweep changed (a sample record). Drawn, not counted ("write",
# "companion" and "critique" are counted).
FINAL_SWEEP_SCREENS = {
    "final_sweep": "Write during the final sweep: the Companion's card at copyedit, "
                   "“chapter 1 of 3, … left in the book” (9.1)",
    "final_sweep_end": "Write at the end of the final sweep: what is still left, and "
                       "what changed (9.1)",
    "final_sweep_record": "Critique ▸ Whole manuscript ▸ What the last sweep changed, on a "
                          "sample record (9.1)"}
for _name, _what in FINAL_SWEEP_SCREENS.items():
    SCREENS[_name] = ("page", _what)
# Added by F.1: each kind other than Novel on the screens whose words it
# changes (Write with the tree and the Companion's card, and the Prose
# Profile's Kind row), the Kind row with its words open, and the New Project
# box. Drawn, not counted: a Novel's are "write", "write_tree" and
# "prose_profile"; each kind's counts are reported beside them ("kinds"),
# not against the baseline.
KINDS_DRAWN = ("video_series", "podcast", "editorial_series", "journalism",
               "academic")                          # Z.11: the sixth kind
KIND_SCREENS = {f"kind_write_{k}": k for k in KINDS_DRAWN}
KIND_SCREENS.update({f"kind_profile_{k}": k for k in KINDS_DRAWN})
KIND_SCREENS.update({"kind_profile_words": "podcast", "new_project": "novel"})
for _name, _k in KIND_SCREENS.items():
    SCREENS[_name] = ("page", "File ▸ New Project: the name and the kind (F.1)"
                      if _name == "new_project" else
                      f"Prose Profile with the Kind row's words open, a {_k} (F.1)"
                      if _name == "kind_profile_words" else
                      f"{'Write with the tree' if 'write' in _name else 'Prose Profile'}, "
                      f"a {_k.replace('_', ' ')} project: its words (F.1)")
# Added by F.14: what to export and what to call it, on a project with
# novellas (the Export menu's box with the open manuscript, one novella and
# a compilation chosen; File ▸ Export Chapter / Book with the same choice; a
# Podcast's box in its words) and the Publishing tab's routes with the word
# each title page says. Drawn, not counted ("publishing" is counted).
EXPORT_SCREENS = {
    "export_choice": "Export ▸ Publisher Ready in a project with novellas: the open "
                     "manuscript chosen (F.14)",
    "export_choice_one": "Export ▸ Publisher Ready: one novella on its own (F.14)",
    "export_choice_all": "Export ▸ Publisher Ready: the whole project as a compilation, "
                         "its order and title (F.14)",
    "export_document_novellas": "File ▸ Export Chapter / Book in a project with novellas, "
                                "the compilation chosen (F.14)",
    "export_choice_podcast": "Export ▸ Publisher Ready in a Podcast with seasons: its words "
                             "(F.14)",
    "publishing_called": "Publishing tab with novellas: each manuscript's route and what "
                         "its title page calls it (F.14)",
    # Added by F.12: Export ▸ Export Article's box (the open part first).
    "export_article": "Export ▸ Export Article, Journalism with one series: the open article "
                      "or the whole series (F.12)",
    "export_article_series": "Export ▸ Export Article, an Editorial series with two series: "
                             "the open part, the open series, another, or all (F.12)"}
for _name, _what in EXPORT_SCREENS.items():
    SCREENS[_name] = ("page", _what)
# Added by F.2: the Prose Profile with its Checks list open, for a Novel and
# each other kind (which checks the kind starts with), and the Critique for
# each other kind (its report tick boxes as the kind starts them). Drawn,
# not counted: a Novel's are "prose_profile" and "critique".
CHECK_SCREENS = {f"checks_profile_{k}": k for k in ("novel", *KINDS_DRAWN)}
CHECK_SCREENS.update({f"checks_critique_{k}": k for k in KINDS_DRAWN})
for _name, _k in CHECK_SCREENS.items():
    SCREENS[_name] = ("page", f"{'Prose Profile with the Checks list open' if 'profile' in _name else 'Critique'}"
                              f", a {_k.replace('_', ' ')} project: the checks it starts with (F.2)")
# Added by F.3: the Prose Profile with its Length row open for each kind but
# Novel (a Novel has no Length row), and a Podcast with a pace and targets on
# Write (the minutes beside the words) and on the Publishing tab (the length
# beside the target). Drawn, not counted: a Novel's are "prose_profile",
# "write" and "publishing".
RUNTIME_SCREENS = {f"runtime_profile_{k}": k for k in KINDS_DRAWN}
RUNTIME_SCREENS.update({"runtime_write_podcast": "podcast",
                        "runtime_publishing_podcast": "podcast"})
for _name, _k in RUNTIME_SCREENS.items():
    SCREENS[_name] = ("page", f"{'Prose Profile with the Length row open' if 'profile' in _name else 'Write with the tree' if 'write' in _name else 'Publishing tab'}"
                              f", a {_k.replace('_', ' ')} project: minutes and targets (F.3)")
# Added by F.4: a script's cues and speakers on Write, drawn quietly (a Video
# series and a Podcast), the same text in a Novel (plain, as before), and the
# 🎬 Cue or speaker menu as Ctrl+Shift+K opens it. Drawn, not counted: a
# Novel's Write is "write"; each kind's right-click is reported in F.4's
# Outcome.
SCRIPT_TEXT = ("## Cold open\n"
               "NARRATOR: Nobody saw the truck leave the pier that night.\n"
               "[B-ROLL: the pier at night, rain on the boards]\n"
               "WALT: I told them twice. [MUSIC: low drone fades in] Nobody wrote it down.\n"
               "## The call\n"
               "HOST: Welcome back. The call log tells a different story.\n"
               "[AD BREAK]\n"
               "[VISUAL: the call log, 2:14 a.m. circled in red]\n")
CUE_SCREENS = {"cues_write_video_series": "video_series", "cues_write_podcast": "podcast",
               "cues_write_novel": "novel", "cues_menu_podcast": "podcast"}
for _name, _k in CUE_SCREENS.items():
    SCREENS[_name] = ("page", "The 🎬 Cue or speaker menu at the text cursor (Ctrl+Shift+K), "
                              "a podcast (F.4)" if "menu" in _name else
                      f"Write with a script's cues and speakers, a {_k.replace('_', ' ')} "
                      "project: " + ("plain text, as before (F.4)" if _k == "novel"
                                     else "drawn quietly (F.4)"))
# Added by F.5: checks for the ear. A script on Write with Style highlighting
# on and the ear checks a Podcast starts with ticked (and the same text in a
# Novel, where none is ticked); the Companion's next-fix card offering
# listening first; and ✓ Checks ▾ ▸ Style checks open, with the five ear
# checks at its foot. Drawn, not counted.
EAR_TEXT = ("## Cold open\n"
            "NARRATOR: Nobody saw it except Walt, who had been fishing off the end of the "
            "pier since the cannery closed, and who watched the lights go out one by one "
            "before the truck rolled past him.\n"
            "[B-ROLL: the pier at night, rain on the boards]\n"
            "HOST: The contract was worth $40m, up 15% on the year before.\n"
            "HOST: The report (which nobody on the council had actually read) was filed "
            "on time.\n"
            "WALT: I told them twice. Nobody wrote it down.\n")
EAR_SCREENS = {"ear_write_podcast": "podcast", "ear_write_novel": "novel",
               "ear_card_podcast": "podcast", "ear_card_novel": "novel",
               "ear_menu_podcast": "podcast", "ear_menu_novel": "novel"}
for _name, _k in EAR_SCREENS.items():
    SCREENS[_name] = ("page", (
        "✓ Checks ▾ ▸ Style checks open, the checks for the ear at its foot"
        if "menu" in _name else
        "Write with the Companion's next-fix card" + (", listening offered first"
                                                     if _k != "novel" else ", as before")
        if "card" in _name else
        "Write with a script, Style highlighting on" + (", the ear checks a Podcast starts "
                                                       "with ticked" if _k != "novel" else
                                                       ", no ear check ticked"))
        + f", a {_k.replace('_', ' ')} project (F.5)")
# Added by F.6: the Critique's Hook and retention report on a Podcast's and
# a Video series' first episode (a no-model run: the scan, in minutes), and
# the scene outline in the Critique with each scene's start and length in
# minutes (a Podcast; a Novel's outline is unchanged). The Reports to run
# box is on F.2's checks_critique_<kind> screens. Drawn, not counted.
HOOK_SCREENS = {"hook_report_podcast": "podcast", "hook_report_video_series": "video_series",
                "hook_outline_podcast": "podcast", "hook_outline_novel": "novel"}
for _name, _k in HOOK_SCREENS.items():
    SCREENS[_name] = ("page", ("Critique with the scene outline open" + (
        ", each scene in minutes" if _k != "novel" else ", as before")
        if "outline" in _name else "Critique showing the Hook and retention report")
        + f", a {_k.replace('_', ' ')} project (F.6)")
# Added by F.10: a chapter's video. Write with the tree marking the chapters
# that have a video (▶), for a Novel and a Video series; the chapter's
# right-click with ▶ Video ▸; and the Studio opened on a chapter's video
# card whose file is missing (⚠ on the card). The chapter-deck editor is a
# window (vs_chapter_deck). Drawn, not counted: "write" and "video_studio"
# are counted, and nothing is added to them.
VIDEO_SCREENS = {"video_tree_novel": "novel", "video_tree_video_series": "video_series",
                 "video_menu_video_series": "video_series",
                 "video_studio_card": "video_series"}
for _name, _k in VIDEO_SCREENS.items():
    SCREENS[_name] = ("page", (
        "Write ▸ a chapter's right-click with ▶ Video ▸, a video series (F.10)"
        if "menu" in _name else
        "Video Studio opened on a chapter's video card, its file missing, a video series (F.10)"
        if "studio" in _name else
        f"Write with the tree: ▶ beside the chapters with a video, a {_k.replace('_', ' ')} "
        "project (F.10)"))
# Added by F.7: the sources list of a true story. Revise ▸ Attributions with
# the sources list and a source's page (Journalism, Editorial series, and a
# Podcast and a Video series ticked "A true story"; a Novel's is
# "attributions", unchanged), Write with words pointed at a source drawn
# quietly (and the same text in a Novel, plain), the right-click's 🔗 Source
# ▸ on linked words, and the ＋ New source… box. Drawn, not counted:
# "attributions" and "write" are counted and nothing is added to them for a
# Novel; each kind's Attributions counts are reported ("kind … attributions").
SOURCE_TEXT = ("The council voted 5–2 on Tuesday to sell the reservoir to a private "
               "operator, the third sale of public water in the county this year.\n"
               "Nobody on the council had read the 2025 audit before the vote, the clerk "
               "said.\n"
               "“We were told it was routine,” said Councillor Ana Shaw.\n")
SOURCE_SCREENS = {f"sources_attributions_{k}": k for k in
                  ("journalism", "editorial_series", "podcast", "video_series")}
SOURCE_SCREENS.update({"sources_write_journalism": "journalism",
                       "sources_write_novel": "novel",
                       "sources_menu_journalism": "journalism",
                       "sources_new_box": "journalism"})
for _name, _k in SOURCE_SCREENS.items():
    SCREENS[_name] = ("page", (
        "Write ▸ right-click on linked words: 🔗 Source ▸ Open, Unlink, a journalism project (F.7)"
        if "menu" in _name else
        "Write ▸ 🔗 Source ▸ ＋ New source…: its name and kind (F.7)" if "box" in _name else
        f"Write with words pointed at a source, a {_k.replace('_', ' ')} project: "
        + ("plain, as before (F.7)" if _k == "novel" else "drawn quietly (F.7)")
        if "write" in _name else
        f"Revise ▸ Attributions with the sources list and a source's page, a "
        f"{_k.replace('_', ' ')} project" + (" ticked “A true story”" if _k in
                                             ("podcast", "video_series") else "") + " (F.7)"))
# Added by F.8: unsourced claims of a true story. Write with each unsourced
# claim's dotted line (Style highlighting off; the quote's sentence linked to
# its source, so not marked), the same text in a Novel (plain), the hover
# card on a claim (Link a source…, Not a claim, Common knowledge, More ▾),
# ✓ Checks ▾ ▸ Style checks with "For a true story:", the Critique's Claims
# report after a no-model run, and a true-story Podcast's Reports to run with
# Claims offered unticked. Drawn, not counted: nothing is added to a Novel's
# counted screens, and the card and menu are not counted screens.
CLAIM_TEXT = ("The city council voted 5–2 on Tuesday to sell the reservoir to a private "
              "operator, ending ninety years of public ownership.\n"
              "“We had no choice,” said Mayor Ana Ruiz.\n"
              "The sale is worth $40 million, the largest in the county's history.\n"
              "## What the contract says\n"
              "The contract runs for forty years. Councillor Dana Shaw accused the mayor's "
              "office of hiding the audit from the public.\n"
              "It was a grey morning, and the water was still.\n")
CLAIM_SCREENS = {"claims_write_journalism": "journalism", "claims_write_novel": "novel",
                 "claims_card_journalism": "journalism", "claims_menu_journalism": "journalism",
                 "claims_report_journalism": "journalism",
                 "claims_critique_podcast": "podcast"}
for _name, _k in CLAIM_SCREENS.items():
    SCREENS[_name] = ("page", (
        "The hover card on an unsourced claim: Link a source…, Not a claim, Common knowledge"
        if "card" in _name else
        "✓ Checks ▾ ▸ Style checks open, Unsourced claims under “For a true story:”"
        if "menu" in _name else
        "Critique showing the Claims report (no model), a journalism project"
        if "report" in _name else
        "Critique ▸ Reports to run with Claims offered unticked, a podcast ticked "
        "“A true story”" if "critique" in _name else
        "Write with unsourced claims marked by a dotted line, Style off, a journalism project"
        if _k != "novel" else "Write with the same text in a Novel: no claims marked")
        + " (F.8)")
# Added by F.9: People and the Timeline of a true story. Story ▸ Characters
# as People (a real person's fields, the arc and backstory hidden), Story ▸
# Plot with its events as the Timeline by date (dates, the chapters that
# tell each event, its sources, one event told differently in a chapter),
# the same by act, and the event editor's date, chapters and sources; each
# beside the same project as a Novel (today's screens). Drawn, not counted:
# nothing is added to a Novel's counted "characters" and "plot"; each kind's
# own counts are reported ("kind … characters", "kind … plot").
PEOPLE_KINDS = ("journalism", "editorial_series", "podcast", "video_series", "novel",
                "academic")                         # Z.11: a true story, as Journalism
PEOPLE_SCREENS = {f"people_characters_{k}": k for k in PEOPLE_KINDS}
PEOPLE_SCREENS.update({f"timeline_plot_{k}": k for k in PEOPLE_KINDS})
PEOPLE_SCREENS.update({"timeline_plot_by_act_journalism": "journalism",
                       "timeline_event_editor": "journalism"})
for _name, _k in PEOPLE_SCREENS.items():
    _true = " ticked “A true story”" if _k in ("podcast", "video_series") else ""
    SCREENS[_name] = ("page", (
        "Story ▸ Plot ▸ Timeline ▸ Edit: the event's date, the chapters that tell it and its "
        "sources, a journalism project" if "editor" in _name else
        "Story ▸ Plot ▸ Timeline by act (today's view, with the dates), a journalism project"
        if "by_act" in _name else
        (f"Story ▸ Characters of a {_k.replace('_', ' ')} project: today's page"
         if _k == "novel" else
         f"Story ▸ People: a real person's page, a {_k.replace('_', ' ')} project{_true}")
        if "characters" in _name else
        (f"Story ▸ Plot of the same project as a Novel: plot events by act, as before"
         if _k == "novel" else
         f"Story ▸ Plot ▸ Timeline by date, a {_k.replace('_', ' ')} project{_true}"))
        + " (F.9)")
# Added by F.13: the series page, the Critique's scorecard with its
# Progress columns first (Status, Length, Video or link, Publish date) and
# the "What's next" line, for each kind (on from the start) and a Novel
# with the columns turned on; and a Novel's scorecard as before, with
# "Show status, length, video and date" offered under the table. Drawn, not
# counted: the Novel's counted "critique" gains a link only (not counted).
SERIES_SCREENS = {f"series_{k}": k for k in KINDS_DRAWN}
SERIES_SCREENS.update({"series_novel_on": "novel", "series_novel_off": "novel"})
for _name, _k in SERIES_SCREENS.items():
    SCREENS[_name] = ("page", (
        "Critique's scorecard of a Novel as before, the status columns offered under the "
        "table" if _name == "series_novel_off" else
        f"Critique's scorecard with the status columns first and What's next, a "
        f"{_k.replace('_', ' ')} project" + (" with them turned on" if _k == "novel" else ""))
        + " (F.13)")
SWEEP_SCREENS = ("write_tree", "write_tiled", "critique_window", "fix_all", "hover_card",
                 "chapter_stages", "settings", *TILED_SCREENS, *DIALOG_SCREENS,
                 *RIBBON_SCREENS, *LEFT_OFF_SCREENS, "feedback_sources", "planner_beats", "chat_panel",
                 *FINAL_SWEEP_SCREENS, *KIND_SCREENS, *EXPORT_SCREENS, *CHECK_SCREENS,
                 *RUNTIME_SCREENS, *CUE_SCREENS, *VIDEO_SCREENS, *EAR_SCREENS,
                 *SOURCE_SCREENS, *CLAIM_SCREENS, *PEOPLE_SCREENS, *SERIES_SCREENS)
# The Publishing tab with the submission package open (9.3): drawn and
# counted on its own ("publishing" is the tab with nothing chosen in its
# list); its figures joined the baseline on 26 Nov 2026.
PACKAGE_SCREENS = ("publishing_package",)
# Added by F.11: the Publishing tab with a Video series' and a Podcast's own
# package open in the same place (no model: filled in from the script), for
# one video or episode and for a whole season. Drawn and counted beside
# publishing_package (not in the baseline; the figures are put to the writer).
MEDIA_PACKAGE_SCREENS = {"package_video_series": ("video_series", "chapter:c1",
                                                  "video_description"),
                         "package_podcast": ("podcast", "chapter:c1", "podcast_notes"),
                         "package_podcast_season": ("podcast", "main", "podcast_transcript"),
                         # F.12: the Article package, one article and a whole series
                         "package_journalism": ("journalism", "chapter:c1", "article_standfirst"),
                         "package_editorial_series": ("editorial_series", "main",
                                                      "article_pull_quotes")}
for _name, (_k, _part, _doc) in MEDIA_PACKAGE_SCREENS.items():
    _art = _k in ("journalism", "editorial_series")
    SCREENS[_name] = ("page", f"Publishing tab with the {_k.replace('_', ' ')}'s own package "
                              f"open ({_doc.split('_', 1)[1].replace('_', ' ')}, "
                              + (('one article' if _part != 'main' else 'the whole series')
                                 + '; F.12)' if _art else
                                 ('one episode' if _part != 'main' else 'the whole season')
                                 + '; F.11)'))
PACKAGE_SCREENS = PACKAGE_SCREENS + tuple(MEDIA_PACKAGE_SCREENS)
# The Improve window, one picture per tab (D.2b, D.2c): drawn and counted;
# its figures joined the baseline on 26 Nov 2026.
IMPROVE_SCREENS = {"improve": "suggestions", "improve_critique": "critique",
                   "improve_expand": "expand", "improve_rephrase": "rephrase"}
# The main window's ten screens, with the labels it gives them (D.4 groups
# them; every screen is also drawn on its own above, as before). The old
# ten-tab arrangement (main_tabs_ten) was retired in D.11: not drawn, not counted.
TAB_SCREENS = ("main_tabs", "main_tabs_ten")
# Drawn with a sample writing record and goals, which are put back after;
# not counted (not in the 0.2 baseline; the Companion is counted as "companion").
HABIT_SCREENS = ("companion_goal", "habit")
# Analyze ▾ entries run as Critique reports (D.5): drawn, not counted (the
# Critique itself is counted as "critique").
ANALYSIS_SCREENS = ("critique_analysis", "critique_analysis_nomodel", "critique_character_check")
# A character's page with the Across the book section open, on a book of its
# own (P.8): drawn, not counted (the Characters tab is counted as "characters").
CHARACTER_SCREENS = ("character_book",)
# Rated rewrites grouped by voice, in the Training Studio's Browse rows
# dialog, on sample ratings in a database of its own (V.5): drawn, not
# counted (the Training Studio is not in the 0.2 baseline).
VOICE_SCREENS = ("ratings_by_voice",)
# Added by V.6: V.5's screen with model-made voice profiles (sample ones,
# no model), Settings on Per-Task Models with Voice profiling on its own
# server, and the "A server…" box after Test (a sample answer, no
# network). Drawn, not counted.
V6_SCREENS = {"voice_profiles": ("dialog", "Training Studio ▸ Browse rows…, rated rewrites by "
                                           "voice, with voice profiles (sample ones; V.6)"),
              "settings_task_models": ("dialog", "Settings on Per-Task Models, Voice profiling "
                                                 "on its own server (V.6)"),
              "task_server_box": ("dialog", "A task's “A server…” box after Test, a sample "
                                            "answer, no network (V.6)")}
# Added by K.1: Settings on API Keys with a keychain (one in memory, never
# the system's), before the keys have moved. Drawn, not counted.
V6_SCREENS["settings_keys"] = ("dialog", "Settings on API Keys: where the keys are kept, "
                                         "with “Keep them in the file as well” (K.1)")
# Added by L.2: the box asked for a key ("The server at … wants a key", the
# cursor in Key). Drawn, not counted; task_server_box now shows Models on
# this server with a model's setup (a sample answer, no network).
V6_SCREENS["task_server_key"] = ("dialog", "The “A server…” box opened because the server "
                                           "wants a key (L.2)")
# Added by L.3: the box scrolled to a model's Prompt size, a role name
# ("critic") on Automatic: "Automatic: standard" and the line saying to
# choose Large. Drawn, not counted (the box is not a counted screen).
V6_SCREENS["task_server_size"] = ("dialog", "The “A server…” box at a model's Prompt size: "
                                            "Automatic says what it found (L.3)")
# Added by round 131, made one page by N.18: Settings ▸ Models (readiness,
# one list of every model with Download or Use as main model, Add a
# model…, the Hugging Face key). Drawn, not counted.
V6_SCREENS["settings_models"] = ("dialog", "Settings on Models: one list, local, server and "
                                           "online (N.18)")
# Added by X.3: Settings on Per-Task Models with Critique & analysis on a
# server model of 4,096 tokens (in memory): the line under its row saying
# it is too small. Drawn, not counted.
V6_SCREENS["settings_task_room"] = ("dialog", "Settings on Per-Task Models, Critique & "
                                              "analysis on a 4,096-token model: the line "
                                              "under its row (X.3)")
SCREENS.update(V6_SCREENS)
VOICE_SCREENS = VOICE_SCREENS + tuple(V6_SCREENS)
# Added by F.15: every main screen for a sample of each new kind, with the
# words left on screen checked (``harness_kind_sweep``). Drawn, not counted.
import harness_kind_sweep as kind_sweep  # noqa: E402

for _name in kind_sweep.SCREENS:
    SCREENS[_name] = ("page", kind_sweep.describe(_name))
# Added by G.1: a hybrid project (a podcast season and a video series in a
# Novel project; ``harness_hybrid``). Drawn, not counted.
import harness_hybrid as hybrid  # noqa: E402

SCREENS.update(hybrid.SCREENS)
# Added by M.2: checks scored from your answers (``harness_scored``). Drawn,
# not counted.
import harness_scored as scored  # noqa: E402

SCREENS.update(scored.SCREENS)
# Added by G.2: Adapted from in the hybrid sample (``harness_adapted``).
# Drawn, not counted.
import harness_adapted as adapted  # noqa: E402

SCREENS.update(adapted.SCREENS)
# Added by G.15: the release calendar on the hybrid sample's series page
# (``harness_calendar``). Drawn, not counted.
import harness_calendar as release_cal  # noqa: E402

SCREENS.update(release_cal.SCREENS)
# Added by G.12: one canon across formats and the spoiler guard, in the
# Critique's list for the hybrid sample (``harness_canon``). Drawn, not counted.
import harness_canon as canon  # noqa: E402

SCREENS.update(canon.SCREENS)
# Added by G.14: Start an adaptation on the hybrid sample (``harness_adaptation``).
# Drawn, not counted.
import harness_adaptation as adaptation  # noqa: E402

SCREENS.update(adaptation.SCREENS)
# Added by G.3: the two-column script and the shot list (``harness_script_columns``).
# Drawn, not counted.
import harness_script_columns as script_columns  # noqa: E402

SCREENS.update(script_columns.SCREENS)
# Added by G.6: talk time and breaks (``harness_talk_time``). Drawn, not counted.
import harness_talk_time as talk_time  # noqa: E402

SCREENS.update(talk_time.SCREENS)
# Added by G.5: the pacing map in the Hook and retention report
# (``harness_pacing_map``). Drawn, not counted.
import harness_pacing_map as pacing_map  # noqa: E402

SCREENS.update(pacing_map.SCREENS)
# Added by G.7: the guest sheet in the Podcast and Video packages
# (``harness_guest_sheet``). Drawn, not counted.
import harness_guest_sheet as guest_sheet  # noqa: E402

SCREENS.update(guest_sheet.SCREENS)
# Added by G.8: bring in a transcript (``harness_transcript``). Drawn, not counted.
import harness_transcript as transcript  # noqa: E402

SCREENS.update(transcript.SCREENS)
# Added by G.9: the quote ledger, the Claims report's Quotes view
# (``harness_quotes``). Drawn, not counted.
import harness_quotes as quotes  # noqa: E402

SCREENS.update(quotes.SCREENS)
# Added by G.10: right of reply and corrections (``harness_reply``). Drawn,
# not counted.
import harness_reply as reply  # noqa: E402

SCREENS.update(reply.SCREENS)
# Added by G.11: title variants and fit to length (``harness_variants``).
# Drawn, not counted.
import harness_variants as variants  # noqa: E402

SCREENS.update(variants.SCREENS)
# Added by G.16: the series tools (``harness_series``). Drawn, not counted.
import harness_series as series_tools  # noqa: E402

SCREENS.update(series_tools.SCREENS)
# Added by G.17: readers' comments (``harness_readers``). Drawn, not counted.
import harness_readers as readers  # noqa: E402

SCREENS.update(readers.SCREENS)
# Added by G.18: callbacks, Said before (``harness_callbacks``). Drawn, not
# counted.
import harness_callbacks as callbacks_screens  # noqa: E402

SCREENS.update(callbacks_screens.SCREENS)
# Added by C.1: the Tests tab's results in Details (``harness_tests_tab``).
# Drawn, not counted (C.2 to C.13's screens there too; C.9: who_knows_novel,
# who_knows_no_facts; C.13: say_aloud_novel, say_aloud_podcast,
# say_aloud_journalism; C.11: senses_novel, senses_journalism; C.14: facts_novel,
# facts_book_check; C.12: whose_narration_novel, whose_narration_try; C.15:
# hook_opening_novel, hook_opening_podcast, hook_opening_journalism; C.16:
# pacing_tension_novel, pacing_tension_podcast, pacing_tension_journalism; C.17:
# reader_engagement_novel, reader_engagement_podcast, reader_engagement_journalism;
# C.18: setups_payoffs_novel, setups_payoffs_podcast, setups_payoffs_journalism;
# D.19: companion_results, the Companion's Results with Review's cards; L.4:
# second_reading_novel, one test read by two models on one card; L.5:
# read_once_novel, the box's stored readings shown with no model).
import harness_tests_tab as tests_tab_screens  # noqa: E402

SCREENS.update(tests_tab_screens.SCREENS)
# Added by C.3: emotion in the Critique and in Suggestions
# (``harness_emotion``). Drawn, not counted.
import harness_emotion as emotion_screens  # noqa: E402

SCREENS.update(emotion_screens.SCREENS)
# Added by D.20: the whole side panel beside every screen, as away from Write
# (``harness_panel_away``: panel_away_planner, panel_away_companion,
# panel_away_chat, and each for every other kind). Drawn, not counted.
import harness_panel_away as panel_away_screens  # noqa: E402

SCREENS.update(panel_away_screens.SCREENS)
import harness_chapters_away as chapters_away_screens  # noqa: E402  (N.5)

SCREENS.update(chapters_away_screens.SCREENS)
# Added by L.6: the book check's box and the editorial letter's box on an
# online model, saying what they send (``harness_online``: book_check_online,
# letter_online). Drawn, not counted.
import harness_online as online_screens  # noqa: E402

SCREENS.update(online_screens.SCREENS)
# Added by 8.1b: the book check as a job, running and waiting for the model
# server, with the status-bar line (``harness_jobs``: book_check_job,
# book_check_waiting). Drawn, not counted.
import harness_jobs as job_screens  # noqa: E402

SCREENS.update(job_screens.SCREENS)
# Added by P.7: the reader's eye across the book, from kept readings
# (``harness_reader_eye``: reader_eye_scorecard, reader_eye_letter,
# reader_eye_companion). Drawn, not counted.
import harness_reader_eye as reader_eye_screens  # noqa: E402

SCREENS.update(reader_eye_screens.SCREENS)
# Added by C.10: how two characters see each other, on a character's page
# (``harness_relations``: relation_card, relation_plain). Drawn, not counted.
import harness_relations as relation_screens  # noqa: E402

SCREENS.update(relation_screens.SCREENS)
# Added by X.5: the chat's Preview with what the last reply was given, as rows
# to mark, and Settings' Data Collection tab (``harness_found``). Drawn, not
# counted.
import harness_found as found_screens  # noqa: E402

SCREENS.update(found_screens.SCREENS)
import harness_feedback as feedback_screens  # noqa: E402  (T.1b: the chat's question, the two ticks; drawn, not counted)

SCREENS.update(feedback_screens.SCREENS)
import harness_planner as planner_screens  # noqa: E402  (LF.3: the Planner's tabs with a plan in them; drawn, not counted)

SCREENS.update(planner_screens.SCREENS)
import harness_panel_fit  # noqa: E402  (LF.3: a part of the side panel cut off at its right is a problem)
import harness_tuned as tuned_screens  # noqa: E402  (T.5: Settings while it writes, in two setup boxes; drawn, not counted)

SCREENS.update(tuned_screens.SCREENS)
import harness_preview as preview_screens  # noqa: E402  (E.7: the other looks; drawn, not counted)

SCREENS.update(preview_screens.SCREENS)
import harness_find_anything as find_screens  # noqa: E402  (E.10: drawn, not counted)
SCREENS.update(find_screens.SCREENS)
# The side panel's tabs, by the widget each is (D.6 retired the Style tab,
# so numbers would shift; the widgets do not).
PANELS = {"preview": lambda ed: ed.preview_tab,
          "planner": lambda ed: ed.planner_widget,
          "feedback": lambda ed: ed.feedback_widget,
          "companion": lambda ed: ed.companion.panel}
# Screens retired by a piece: not drawn, counted as empty, and where they went.
RETIRED = {"style": "D.6: its list is the Companion's next-fix card (✓ Checks ▾ → Style "
                    "issues panel…), its switches are ✓ Checks ▾ → Style checks",
           "main_tabs_ten": "D.11: the ten tabs and Settings ▸ Main tabs went; every screen is "
                            "in the five groups (main_tabs)",
           "suggestions": "D.12: the old Suggestions window was deleted (no way in since D.11); "
                          "the Improve window's 💡 Suggestions tab is drawn as improve",
           "outline": "D.17: the sidebar's Chapter Outline tab went; its beats are Write ▸ "
                      "Planner ▸ Events (drawn as planner, and planner_beats with a sample "
                      "outline)"}
_TRAINING_GONE = ("decision 38: model training moved to its own tool; the Training Studio "
                  "is Dataset Curation")
RETIRED.update({
    "modal_cost": _TRAINING_GONE + " (Train on Modal went with training)",
    "tt_trained_models": _TRAINING_GONE + "; 🗑 Manage trained models… opens the Local "
                         "Models Hub (drawn as model_hub)",
    "tt_modal_confirm": _TRAINING_GONE + " (Train on Modal went with training)",
    "tt_modal_credentials": _TRAINING_GONE + " (Train on Modal went with training)",
    "tt_report": _TRAINING_GONE + " (the report described a training run)",
    "tt_drift": _TRAINING_GONE + " (drift is checked before retraining)",
})

# How menu items are counted (decision 11, 24 Nov 2026). A menu whose items
# are one closely related group counts as ONE entry: a list of words, one
# setting's choices, one subject's handful of actions. Every other item
# counts on its own, even inside a submenu. ✨ Improve this ▸ was three
# (Rephrase, Suggestions, Overly descriptive?) until decision 16 (25 Nov
# 2026): they open one Improve window, so it counts as one. A submenu or menu button
# is grouped when its title starts with one of these. Change the list, not
# the code, if the writer regroups. Documented in docs/publishing/screens.md.
GROUPED_MENUS = (
    "Style checks",             # ✓ Checks ▾ → one switch per style check
    "Mode",                     # ✓ Checks ▾ → drafting / revising / switch as I write
    "📖 Synonyms for",          # right-click: a list of words (its Antonyms too)
    "Antonyms",
    "Look Up Context",          # right-click: the reference look-ups
    "Heading Style",            # right-click → More: Normal, Heading 1 to 3
    "🔊 Text to Speech",        # right-click → More: read and generate aloud
    "🔊 Read Aloud",            # Write toolbar: the same, as a split button (🗣 before D.13b's answers)
    "🗣 Read Aloud",            # the old name, still grouped
    "Read aloud",               # the same button, on the line itself (LF.6)
    "Novellas",                 # Write header: Novellas ▾
    "Drafts",                   # Write header: Drafts ▾ (manuscript drafts)
    "📚 Manuscript",            # the same menu, renamed by D.13b (Draft tab: 📚 Manuscript ▾)
    "📝",                       # Write toolbar: annotations (add, view all)
    "✨ Improve this",          # right-click: Rephrase, Suggestions, Overly descriptive? (decision 16)
    "+",                        # Video Studio: the board's Arrange, Clear, Fit (the writer, 26 Nov)
    "🎬 Cue or speaker",        # right-click → More, a script: the cues, the speaker, the list (S.1)
    "🔗 Source",                # right-click, a true story: link, open, the sources (S.1)
    "🔗 Cite",                  # the same menu in a paper's words (Z.11b; found by Z.18)
)

SAMPLE_TEXT = (
    "The storm broke at dusk. Mara ran to the pier, where Dr. Voss waited. "
    "\"Too late,\" he said. She didn't answer.\n"
    "It was very, very cold. She was almost too tired to think about the letter, "
    "and the letter was the only thing she could think about.\n"
    "The Ash Wardens' lanterns burned on the hill. Nobody slept. The door was opened "
    "by someone she did not know.")

SAMPLE_REPLY = """WHAT WORKS:
- The storm-to-pier movement is quick.

WHAT DOESN'T WORK:
- Mara's fear is told, not shown.

SUGGESTION 1:
Mara sprinted for the pier.
WHY: Faster verb.

SUGGESTION 2:
The pier. Mara ran for it, and Voss was already there.
WHY: Fragment adds urgency.

SUGGESTION 3:
She reached the pier with salt in her mouth; Voss had waited.
WHY: Sensory anchor.
"""


# ── Parent: run one child per size, then report ───────────────────────

def _screen_config(folder: Path, width: int, height: int) -> Path:
    path = folder / f"screen_{width}x{height}.json"
    path.write_text(json.dumps({"screens": [{
        "name": f"Harness {width}x{height}", "x": 0, "y": 0, "width": width, "height": height,
        "logicalDpi": 96, "dpr": 1}]}))
    return path


def _tag(width: int, height: int, scale: float) -> str:
    return f"{width}x{height}" + ("" if scale == 1.0 else f"@{int(scale * 100)}")


def run(names: List[str], out: Path, sizes=SIZES) -> Dict[str, Any]:
    out.mkdir(parents=True, exist_ok=True)
    home = Path(tempfile.mkdtemp(prefix="harness_home_"))
    results: Dict[str, Any] = {}
    for width, height, scale in sizes:
        tag = _tag(width, height, scale)
        env = dict(os.environ)
        env["QT_QPA_PLATFORM"] = f"offscreen:configfile={_screen_config(out, width, height)}"
        env["HOME"] = str(home)                       # never the writer's real settings
        env["WRITINGAID_KEPT_WORK"] = "off"           # SP.13: no picture depends on an earlier run
        env["WRITINGAID_SPARE_EDITOR"] = "off"        # SP.17: none depends on a moment
        env.pop("QT_SCALE_FACTOR", None)
        env["WRITINGAID_SCALE"] = harness_theme.size_set(width, height, scale)   # N.2
        if scale != 1.0:
            env["QT_SCALE_FACTOR"] = str(scale)
        child_out = out / f"_{tag}.json"
        cmd = [sys.executable, str(Path(__file__).resolve()), "--child", tag,
               "--out", str(out), "--child-report", str(child_out),
               "--count" if (width, height, scale) == COUNT_AT else "--no-count", *names]
        proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True,
                              timeout=900)
        if child_out.exists():
            results[tag] = json.loads(child_out.read_text())
            child_out.unlink()
        else:
            results[tag] = {"_error": (proc.stderr or proc.stdout)[-2000:]}
    return results


def compare_counts(counts: Dict[str, Any], baseline: Dict[str, Any]) -> List[str]:
    """Rule 13: every count that rose above the baseline."""
    rises = []
    for name, now in counts.get("screens", {}).items():
        base = baseline.get("screens", {}).get(name)
        if not base:
            continue
        for key in ("buttons", "menu_items", "sections", "inner_tabs"):
            if now.get(key, 0) > base.get(key, 0):
                rises.append(f"{name}: {key} {base[key]} → {now[key]}")
    for key, value in counts.get("right_click", {}).items():
        base = baseline.get("right_click", {}).get(key)
        if base is not None and value > base:
            rises.append(f"right-click {key}: {base} → {value}")
    for key, value in counts.get("main_window", {}).items():
        base = baseline.get("main_window", {}).get(key)
        if base is not None and value > base:
            rises.append(f"main window {key}: {base} → {value}")
    rises += kind_sweep.compare(counts.get("kinds", {}), baseline)        # F.15: each kind
    return rises


def compare_images(old: Path, new: Path) -> Tuple[List[str], List[str]]:
    """(identical, different) image names present in both runs."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtGui import QImage
    same, different = [], []
    for img in sorted(new.glob("*.png")):
        before = old / img.name
        if not before.exists():
            continue
        a, b = QImage(str(before)), QImage(str(img))
        (same if a.size() == b.size() and a == b else different).append(img.name)
    return same, different


def summarise(results: Dict[str, Any], baseline: Dict[str, Any]) -> Tuple[List[str], bool]:
    lines, ok = [], True
    for tag, res in results.items():
        if "_error" in res:
            ok = False
            lines.append(f"{tag}: the run failed:\n{res['_error']}")
            continue
        for name, info in res.get("screens", {}).items():
            if "error" in info:
                ok = False
                lines.append(f"{tag} {name}: could not open: {info['error']}")
                continue
            for problem in info.get("problems", []):
                ok = False
                lines.append(f"{tag} {name}: {problem}")
    counts = next((r.get("counts") for r in results.values() if r.get("counts")), None)
    if counts:
        for name, error in (counts.get("count_errors") or {}).items():   # G.19
            ok = False
            lines.append(f"{name}: could not be counted: {error}")
        asked = set(counts.get("asked") or [])
        for name in baseline.get("screens", {}):                          # G.19
            if name in asked and name not in counts.get("screens", {}) \
                    and name not in (counts.get("count_errors") or {}):
                ok = False
                lines.append(f"{name}: in the baseline but not counted")
        rises = compare_counts(counts, baseline)
        if rises:
            ok = False
            lines.append("Counts above the 0.2 baseline (rule 13):")
            lines.extend(f"  {r}" for r in rises)
    return lines, ok


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("screens", nargs="*", help="screen names (default: all)")
    ap.add_argument("--list", action="store_true", help="list the screens and stop")
    ap.add_argument("--out", help="folder for the images (default: a new scratch folder)")
    ap.add_argument("--compare", help="an earlier run's folder to compare images with")
    ap.add_argument("--menus", action="store_true",
                    help="also print the Write menus and right-click menus as counted")
    ap.add_argument("--theme", choices=("light", "nocturne", "both"),
                    help="draw in this theme, each into its own folder (default: Light, as before)")
    ap.add_argument("--theme-one", help=argparse.SUPPRESS)
    ap.add_argument("--child", help=argparse.SUPPRESS)
    ap.add_argument("--child-report", help=argparse.SUPPRESS)
    ap.add_argument("--count", dest="count", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--no-count", dest="count", action="store_false", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)

    if args.list:
        for name, (_kind, about) in SCREENS.items():
            print(f"  {name:14} {about}")
        return 0
    names = args.screens or list(SCREENS)
    unknown = [n for n in names if n not in SCREENS]
    if unknown:
        print(f"Unknown screen(s): {', '.join(unknown)}. Use --list.")
        return 1
    if args.child:
        return child(args.child, names, Path(args.out), Path(args.child_report), args.count)

    out = Path(args.out) if args.out else Path(tempfile.gettempdir()) / "writingaid-screens" / time.strftime("%Y%m%d_%H%M%S")
    if args.theme:                                    # N.1: one folder per theme
        return harness_theme.run_per_theme(main, args, out)
    harness_theme.choose(args.theme_one)              # never the writer's own choice
    started = time.time()
    results = run(names, out)
    baseline = json.loads(BASELINE.read_text()) if BASELINE.exists() else {}
    (out / "report.json").write_text(json.dumps(results, indent=1))
    lines, ok = summarise(results, baseline)
    lines += harness_theme.summary(results)           # information (N.1)
    lines += harness_main_buttons.summary(results)    # D.8: one coloured button a screen
    two_main = harness_main_buttons.problems(results)
    ok = ok and not two_main
    lines += ["More than one coloured button:"] * bool(two_main) + [f"  {x}" for x in two_main]
    hard_to_read = harness_theme.problems(results)    # N.4: a problem in Nocturne
    if hard_to_read:
        ok = False
        lines += ["Text under 4.5:1 in Nocturne:"] + [f"  {x}" for x in hard_to_read]
    unseen = harness_seen.problems(results)           # LF.8b: on Write in both themes; LF.14: every screen in Light
    ok = ok and not unseen
    lines += ["Hard to see:"] * bool(unseen) + [f"  {x}" for x in unseen]

    images = sorted(p.name for p in out.glob("*.png"))
    print(f"{len(images)} image(s) of {len(names)} screen(s) in {time.time() - started:.0f} s:")
    print(f"  {out}")
    counts = next((r.get("counts") for r in results.values() if r.get("counts")), None)
    if counts:
        print("Counts at 1440x900 (baseline in brackets; menu items grouped as decision 11 "
              "says, every item in braces):")
        for name, c in counts["screens"].items():
            b = baseline.get("screens", {}).get(name, {})
            print("  " + f"{name:14}" + "  ".join(
                f"{k} {c[k]}" + (f" ({b[k]})" if k in b else "")
                + (f" {{{c['menu_items_itemised']}}}" if k == "menu_items"
                   and "menu_items_itemised" in c else "") for k in
                ("buttons", "menu_items", "sections", "inner_tabs"))
                + ("  — retired" if SCREENS.get(name, ("",))[0] == "retired" else ""))
        for tab, c in counts.get("write_ribbon", {}).items():
            print(f"  write ribbon {tab:7} buttons {c['buttons']}  menu items {c['menu_items']}"
                  f" {{{c['menu_items_itemised']}}}  " + " · ".join(c.get("shown", [])))
        for key, c in counts.get("kinds", {}).items():
            print(f"  kind {key:26} " + "  ".join(f"{k} {v}" for k, v in c.items()))
        for key, value in counts.get("main_window", {}).items():
            print(f"  main window {key}: {value} ({baseline.get('main_window', {}).get(key, '?')})")
        every = counts.get("right_click_itemised", {})
        for key, value in counts.get("right_click", {}).items():
            print(f"  right-click {key}: {value} ({baseline.get('right_click', {}).get(key, '?')})"
                  + (f" {{{every[key]}}}" if key in every else ""))
        if args.menus:
            for head, tree in counts.get("menus", {}).items():
                print(f"  {head}")
                for line in tree:
                    print(f"      {line}")
    for name in names:
        if name in RETIRED:
            print(f"  {name}: retired ({RETIRED[name]})")
    if args.compare:
        same, different = compare_images(Path(args.compare), out)
        print(f"Compared with {args.compare}: {len(same)} identical, {len(different)} different")
        for name in different:
            print(f"  DIFFERENT {name}")
        if different:
            ok = False
    for line in lines:
        print(line)
    print("RESULT: " + ("no problems" if ok else "problems found"))
    return 0 if ok else 1


# ── Child: one size, every screen ──────────────────────────────────────

def child(tag: str, names: List[str], out: Path, report_path: Path, count: bool) -> int:
    sys.path.insert(0, str(ROOT))
    from PyQt6.QtWidgets import QApplication, QDialog, QMenu, QMessageBox

    from src.ui import icons as _icons
    _icons.prepare()                          # N.12: emoji as line icons
    app = QApplication(sys.argv[:1])
    try:                                      # draw with the app's own style sheet
        from src.ui.styles import get_modern_style
        from src.ui import fonts as _fonts
        _fonts.apply(app)                             # N.2: Nocturne's families
        app.setStyleSheet(get_modern_style())
        from src.ui import theme as _theme
        _theme.apply_palette(app)                     # Nocturne: unstyled widgets too
    except Exception as e:
        print(f"[harness] app style sheet not applied: {e}")
    # Nothing may block, reach a model, or touch real stores.
    QDialog.exec = lambda self, *a, **k: 0
    for n in ("information", "warning", "critical", "question"):
        setattr(QMessageBox, n, staticmethod(lambda *a, **k: QMessageBox.StandardButton.No))
    _isolate(Path(os.environ["HOME"]))

    report: Dict[str, Any] = {"screen": _screen_info(app), "screens": {}}
    project = _sample_project()
    for name in names:
        if SCREENS[name][0] == "retired":
            report["screens"][name] = {"retired": RETIRED.get(name, "")}
            continue
        try:
            top, focus = _build(name, project)
            _settle(app)
            img = out / f"{name}_{tag}.png"
            top.grab()                                 # its rows ask for their pictures ...
            from src.ui import quiet_pictures; quiet_pictures.finish()      # ... read now (SP.12)
            unseen = harness_seen.look(name, top)      # LF.8b: before its open menu is put away
            shot = _with_open_menu(top, top.grab())
            shot.save(str(img))
            least = top.minimumSizeHint().expandedTo(top.minimumSize())
            info = {"image": img.name, "window": [top.width(), top.height()],
                    "needs": [least.width(), least.height()],   # its smallest (U.3a)
                    "problems": _check(top, focus, app)
                    + kind_sweep.problems(top, focus)      # F.15: words left, any kind
                    + harness_panel_fit.problems(top, focus),      # LF.3: Write's panel, cut off
                    "seen": unseen}
            if count:                                         # N.1: once, at 1440x900
                info["contrast"] = harness_theme.measure(top, shot)
                info["main_buttons"] = harness_main_buttons.measure(top)
            report["screens"][name] = info
            top.close()
            top.deleteLater()
            _settle(app)
        except Exception as e:                    # report it and carry on with the rest
            import traceback
            report["screens"][name] = {"error": f"{type(e).__name__}: {e}",
                                       "trace": traceback.format_exc()[-1500:]}
    if count:
        report["counts"] = _counts(names, _count_project(), app)
    report_path.write_text(json.dumps(report, indent=1))
    sys.stdout.flush()
    os._exit(0)


def _with_open_menu(top, shot):
    """E.3: a menu of Write's line, drawn over the picture where it opened
    (a menu is a window of its own, so ``grab`` leaves it out)."""
    menu = getattr(top, "harness_menu", None)
    if menu is None or not menu.isVisible():
        return shot
    from PyQt6.QtGui import QPainter
    over = menu.grab()
    paint = QPainter(shot)
    paint.drawPixmap(top.mapFromGlobal(menu.pos()), over)
    paint.end()
    menu.close()
    return shot


def _open_line_menu(w, tab: str) -> None:
    """Write with one of the line's menus open (E.3; a ribbon tab before), or
    the menu that holds that page's tools now (LF.6)."""
    from PyQt6.QtWidgets import QApplication
    from src.ui import write_ribbon
    for _ in range(4):
        QApplication.processEvents()
    line = w.current_chapter_editor.write_ribbon.line
    if line is None:
        write_ribbon.show_tab(w, tab)
        w.harness_menu = None
    else:
        w.harness_menu = line.open(tab)


def _isolate(home: Path) -> None:
    import src.utils.proofing as pf
    pf.LanguageToolEngine.ensure_started = lambda self: False
    import src.ai.word_suggest as ws
    ws.get_llm = lambda: None
    import src.data.companion_state as cs
    cs.state_path = lambda project: home / "companion_state.json"
    import src.data.critique_history as ch
    ch.history_path = lambda project: home / "critique_history.json"
    import src.data.writing_habit as wh
    wh.habit_path = lambda: home / "writing_habit.json"
    try:
        from PyQt6.QtCore import QSettings
        import src.ui.ui_kit as kit
        kit._settings = lambda: QSettings(str(home / "window_geometry.ini"),
                                          QSettings.Format.IniFormat)
    except Exception:
        pass


def _screen_info(app) -> Dict[str, Any]:
    s = app.primaryScreen()
    g = s.availableGeometry()
    return {"available": [g.width(), g.height()], "scale": float(os.environ.get("QT_SCALE_FACTOR", 1))}


def _settle(app, rounds: int = 8) -> None:
    from src.ui import background
    for _ in range(rounds):
        background.wait_all(10000)          # results arrive before the picture
        app.processEvents()


COUNT_TEXT = ("It was very cold. She walked slowly to the door and very quietly "
              "opened it. The wind was blowing. It was very, very cold outside.\n\n"
              "He said that he was going to go. She said nothing at all.")


def _count_project():
    """The project the 0.2 baseline was counted on: two chapters, no
    characters. Counts depend on content, so they must match it."""
    from src.models.project import Chapter, WriterProject
    p = WriterProject(name="count")
    for i in (1, 2):
        p.manuscript.chapters.append(Chapter(id=f"c{i}", number=i, title=f"Ch {i}",
                                             content=COUNT_TEXT))
    return p


def _sample_project():
    from src.models.project import Chapter, Character, WriterProject
    p = WriterProject(name="Sample")
    p.characters = [Character(id="m", name="Mara Venn", character_type="protagonist",
                              personality="guarded", speaking_style="clipped"),
                    Character(id="v", name="Voss", character_type="minor", personality="pedantic")]
    for i in (1, 2):
        p.manuscript.chapters.append(Chapter(id=f"c{i}", number=i, title=f"Chapter {i}",
                                             content=SAMPLE_TEXT))
    return p


def _chapter_editor(project, size=None):
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(project.manuscript.chapters[0], project=project)
    _show_full(ed)
    return ed


def _show_full(widget) -> None:
    """Show ``widget`` as a window filling the simulated screen."""
    from PyQt6.QtWidgets import QApplication
    avail = QApplication.primaryScreen().availableGeometry()
    widget.resize(avail.width(), avail.height())
    widget.move(avail.topLeft())
    widget.show()


def _build(name: str, project):
    """(window to draw, widget to count in) for a screen."""
    _kind_off()                              # every other screen is drawn as a Novel (F.1)
    if name in KIND_SCREENS:
        return _kind_screen(name)
    if name in EXPORT_SCREENS:
        return _export_screen(name)
    if name in CHECK_SCREENS:
        return _checks_screen(name)
    if name in RUNTIME_SCREENS:
        return _runtime_screen(name)
    if name in CUE_SCREENS:
        return _cue_screen(name)
    if name in VIDEO_SCREENS:
        return _video_screen(name)
    if name in EAR_SCREENS:
        return _ear_screen(name)
    if name in SOURCE_SCREENS:
        return _source_screen(name)
    if name in HOOK_SCREENS:
        return _hook_screen(name)
    if name in CLAIM_SCREENS:
        return _claim_screen(name)
    if name in PEOPLE_SCREENS:
        return _people_screen(name)
    if name in SERIES_SCREENS:
        return _series_screen(name)
    if name in kind_sweep.SCREENS:
        return kind_sweep.build(sys.modules[__name__], name)
    if name in hybrid.SCREENS:                   # G.1
        return hybrid.build(sys.modules[__name__], name)
    if name in scored.SCREENS:                   # M.2
        return scored.build(sys.modules[__name__], name)
    if name in adapted.SCREENS:                  # G.2
        return adapted.build(sys.modules[__name__], name)
    if name in release_cal.SCREENS:              # G.15
        return release_cal.build(sys.modules[__name__], name)
    if name in canon.SCREENS:                    # G.12
        return canon.build(sys.modules[__name__], name)
    if name in adaptation.SCREENS:               # G.14
        return adaptation.build(sys.modules[__name__], name)
    if name in script_columns.SCREENS:           # G.3
        return script_columns.build(sys.modules[__name__], name)
    if name in talk_time.SCREENS:                # G.6
        return talk_time.build(sys.modules[__name__], name)
    if name in pacing_map.SCREENS:               # G.5
        return pacing_map.build(sys.modules[__name__], name)
    if name in guest_sheet.SCREENS:              # G.7
        return guest_sheet.build(sys.modules[__name__], name)
    if name in transcript.SCREENS:               # G.8
        return transcript.build(sys.modules[__name__], name)
    if name in quotes.SCREENS:                   # G.9
        return quotes.build(sys.modules[__name__], name)
    if name in reply.SCREENS:                    # G.10
        return reply.build(sys.modules[__name__], name)
    if name in variants.SCREENS:                 # G.11
        return variants.build(sys.modules[__name__], name)
    if name in series_tools.SCREENS:             # G.16
        return series_tools.build(sys.modules[__name__], name)
    if name in readers.SCREENS:                  # G.17
        return readers.build(sys.modules[__name__], name)
    if name in callbacks_screens.SCREENS:        # G.18
        return callbacks_screens.build(sys.modules[__name__], name)
    if name in tests_tab_screens.SCREENS:        # C.1
        return tests_tab_screens.build(sys.modules[__name__], name)
    if name in emotion_screens.SCREENS:          # C.3
        return emotion_screens.build(sys.modules[__name__], name)
    if name in panel_away_screens.SCREENS:       # D.20
        return panel_away_screens.build(sys.modules[__name__], name)
    if name in chapters_away_screens.SCREENS:    # N.5
        return chapters_away_screens.build(sys.modules[__name__], name)
    if name in online_screens.SCREENS:           # L.6
        return online_screens.build(sys.modules[__name__], name)
    if name in job_screens.SCREENS:              # 8.1b
        return job_screens.build(sys.modules[__name__], name)
    if name in reader_eye_screens.SCREENS:       # P.7
        return reader_eye_screens.build(sys.modules[__name__], name)
    if name in relation_screens.SCREENS:         # C.10
        return relation_screens.build(sys.modules[__name__], name)
    if name in found_screens.SCREENS:            # X.5
        return found_screens.build(sys.modules[__name__], name)
    if name in feedback_screens.SCREENS:         # T.1b
        return feedback_screens.build(sys.modules[__name__], name)
    if name in planner_screens.SCREENS:          # LF.3
        return planner_screens.build(sys.modules[__name__], name)
    if name in tuned_screens.SCREENS:            # T.5
        return tuned_screens.build(sys.modules[__name__], name)
    kind = SCREENS[name][0]
    if name in IMPROVE_SCREENS:
        return _improve(project, IMPROVE_SCREENS[name])
    if name in HABIT_SCREENS:
        return _habit_screen(name, project)
    if name in ANALYSIS_SCREENS:
        return _analysis_screen(name, project)
    if name in CHARACTER_SCREENS:
        return _character_screen(name, project)
    if name in VOICE_SCREENS:
        return _voice_screen(name, project)
    if name in MEDIA_PACKAGE_SCREENS:
        return _media_package_screen(name)
    if name in PACKAGE_SCREENS:
        return _package_screen(project)
    if name in SWEEP_SCREENS:
        return _sweep_screen(name, project)
    if name in WINDOW_SCREENS:
        return _window_screen(name, project)
    if name in TAB_SCREENS:
        win = _main_tabs(project)
        _show_full(win)
        return win, win.main_splitter                   # E.2b: the list and the screen
    if name in preview_screens.SCREENS:
        return preview_screens.build(sys.modules[__name__], name, project)
    if name in find_screens.SCREENS:
        return find_screens.build(sys.modules[__name__], name, project)
    if kind == "panel":
        ed = _chapter_editor(project)
        panel = PANELS[name](ed)
        ed._show_right_panel(panel)
        return ed, panel
    widget = _page(name, project)
    _show_full(widget)
    return widget, widget


def _habit_screen(name: str, project):
    """The Companion with goals set, or the 12-week window, drawn on a
    sample record in a file of its own; the goals and the file are put
    back afterwards so the other screens draw as before."""
    import json as _json
    from datetime import date, timedelta
    import src.data.writing_habit as wh
    today = date.today()
    days = {}
    for back in range(0, 80):
        d = today - timedelta(days=back)
        if back in (5, 6, 12, 19, 20, 33, 47, 48, 61) or d.weekday() == 6 and back > 7:
            continue
        added = 640 if back == 0 else (back * 137) % 1900
        cut = (back * 53) % 400
        days[d.isoformat()] = {"sample": {
            "name": "Sample", "path": "", "added": added, "cut": cut, "moved": 0,
            "minutes": 20 + back % 50,
            "chapters": {"c1": {"title": "Chapter 1", "added": added, "cut": cut, "moved": 0}}}}
    home = Path(os.environ["HOME"])
    sample = home / "writing_habit_sample.json"
    sample.write_text(_json.dumps({"format_version": 1, "days": days, "folded": {}, "last": {}}))
    old_path, old_goals = wh.habit_path, wh.goals
    wh.habit_path, wh.goals = (lambda: sample), (lambda: (1000, 5000))
    try:
        if name == "habit":
            from src.ui.habit_view import HabitWindow
            win = HabitWindow(None, today=today)
            win.show()
            return win, win
        ed = _chapter_editor(project)
        ed._show_right_panel(ed.companion.panel)
        return ed, ed.companion.panel
    finally:
        wh.habit_path, wh.goals = old_path, old_goals


SAMPLE_PROSE_REPLY = """## Tone
Tense and foreboding. “The storm broke at dusk” opens on threat, and “Nobody slept” closes the scene on dread.

## Style
Short, plain sentences with little ornament; the rhythm loosens in “She was almost too tired to think about the letter”.

## Voice
Close third person, restrained and watchful.

## Alignment with Project Targets
- **Tone:** Strong Match. The dread the profile asks for is on every line.
- **Voice:** Partial Match. “It was very, very cold” drifts toward telling.

## Strengths
- The closing image, “The Ash Wardens' lanterns burned on the hill”, carries the mood.

## Areas to Watch
- Repeated intensifiers (“very, very”) could flatten the voice at book length."""


def _analysis_screen(name: str, project):
    """The Critique showing an Analyze ▾ entry's report (D.5): the prose
    analysis with a fixed sample reply (no model is run), or Writing hints
    with no model."""
    from src.ai import analysis_reports as ar
    from src.ai.chapter_analysis_agent import CritiqueOrchestrator
    from src.ai.critique_parts import run_in_parts
    from src.ui import analysis_menu
    from src.ui.grader_widget import GraderWidget

    class SampleReply:                     # a fixed answer: no model is reached
        model = "sample"

        def generate_text(self, prompt, system_prompt="", **kw):
            return SAMPLE_PROSE_REPLY

    key = {"critique_analysis": "prose", "critique_character_check": "characters"}.get(name,
                                                                                       "hints")
    llm = SampleReply() if key == "prose" else None
    if key == "characters":
        project = _character_project()
    g = GraderWidget()
    g.set_project(project)
    at = 8 if key == "characters" else 0      # Tobin back after five chapters; Mara formal
    chapter = project.manuscript.chapters[at]
    chapters = [{"title": chapter.title, "text": chapter.content, "index": at, "id": chapter.id}]
    kinds = ar.ITEMS[key][1]
    report = run_in_parts(CritiqueOrchestrator(primary_llm=llm, project=project), chapters,
                          kinds, "default", "", extra={"run_kind": "analysis:" + key})
    report.run_kind = "analysis:" + key
    g._on_critique_finished(report)
    _show_full(g)
    analysis_menu._show_result(g, kinds[0])
    return g, g


def _character_project():
    """Twelve chapters: Tobin away for five of them, Mara formal in one (P.8)."""
    from src.models.project import Chapter, Character, WriterProject
    p = WriterProject(name="Sample book")
    p.characters = [Character(id="m", name="Mara Venn", character_type="protagonist",
                              personality="guarded", speaking_style="clipped, casual"),
                    Character(id="t", name="Tobin", character_type="supporting")]
    usual = ('Mara looked at the harbour. "I don\'t know where it\'s gone," Mara said.\n'
             '"We\'ll look again when it\'s light, won\'t we?" Mara said.\n'
             '"It isn\'t far. I\'m sure it\'s past the rocks," Mara said.\n'
             '"Don\'t wait for me," Mara said.\n"I\'ll get the lamp," Mara said.')
    formal = ('Mara looked at the harbour. "I shall not go," Mara said.\n'
              '"Indeed, I do not know where it is," Mara said.\n"It is not possible," Mara said.\n'
              '"We shall see what the morning brings," Mara said.\n"I do not wait," Mara said.')
    for i in range(12):
        text = formal if i == 8 else usual
        if not 3 <= i <= 7:
            text += '\n\nTobin came in from the rain. "Go," Tobin said. "Now."'
        p.manuscript.chapters.append(Chapter(id=f"b{i + 1}", number=i + 1,
                                             title=f"Chapter {i + 1}", content=text))
    return p


def _package_screen(project):
    """Publish ▸ Publishing with 📦 Submission package chosen, on a sample
    plan (9.3). No model: the synopsis is the filled-in template. Its
    drafts file goes under the scratch HOME (the sample is never saved)."""
    from src.models.project import Character, PlotEvent
    from src.ui.agent_manager_widget import AgentManagerWidget
    project = project.model_copy(deep=True)
    project.manuscript.title = "The Pier"
    project.prose_profile.genre = "gothic"
    if not project.characters:                  # the count project has none
        project.characters.append(Character(id="m", name="Mara Venn",
                                            character_type="protagonist"))
    hero = project.characters[0]
    hero.want, hero.need = "to keep her brother out of the fire", "Letting go is not betrayal."
    project.characters.append(Character(id="a", name="Tobin", character_type="antagonist"))
    project.story_planning.main_plot = ("A harbour pilot learns the pier is rigged to burn, "
                                        "and that her brother lit the fuse.")
    project.story_planning.freytag_pyramid.events = [
        PlotEvent(id=str(i), title=t, description=d, stage=s) for i, (t, d, s) in enumerate([
            ("Letter", "Mara finds her brother's letter in the tide box.", "exposition"),
            ("Debt", "Tobin calls in the debt and names the night.", "rising_action"),
            ("Fire", "The pier burns with Mara on it.", "climax"),
            ("Dawn", "Mara rows her brother out past the breakwater.", "resolution")])]
    w = AgentManagerWidget()
    w.set_project(project)
    w.load_data(project.agent_contacts)
    w.agent_list.setCurrentRow(0)
    _show_full(w)
    return w, w


def _media_package_screen(name: str):
    """F.11: Publish ▸ Publishing with a Video series' or Podcast's package
    open, on the marked set's Cold Case scripts (no model). Its drafts file
    goes under the scratch HOME (the sample is never saved)."""
    from src.models import project_kind as pk
    from src.models.project import Character
    from src.ui import kind_words
    from src.ui.agent_manager_widget import AgentManagerWidget
    kind, part, doc = MEDIA_PACKAGE_SCREENS[name]
    p = _kind_project(kind)
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major",
                              personality="A night watchman on the pier for thirty years.")]
    if kind in ("journalism", "editorial_series"):     # F.12: the sample's prose, a summary
        p.get_main_manuscript().author = "Ann Writer"
        p.manuscript.chapters[0].planning.description = (
            "How the harbour's night watch missed the truck that left the pier, and who "
            "asked them to look away")
    else:
        data = json.loads((ROOT / "benchmark" / "spoken" / "hooks.json").read_text(
            encoding="utf-8"))
        for ch, sc in zip(p.manuscript.chapters, data["scripts"]):
            ch.content = sc["text"]
            ch.word_count = len(ch.content.split())
    pk.set_current(p)
    kind_words.install_filter()
    w = AgentManagerWidget()
    w.set_project(p)
    w.load_data(p.agent_contacts)
    w.agent_list.setCurrentRow(0)
    view = w.package_view
    view.part_pick.setCurrentIndex(view.part_pick.findData(part))
    view.doc_pick.setCurrentIndex(view.doc_pick.findData(doc))
    _show_full(w)
    kind_words.relabel(w)
    return w, w


def _character_screen(name: str, project):
    """Story ▸ Characters with Tobin open and Across the book open (P.8)."""
    from src.ui import character_book_section
    from src.ui.characters_widget import CharactersWidget
    project = _character_project()
    w = CharactersWidget()
    w.set_project(project)
    w.load_data(project.characters)
    w.character_list.setCurrentRow(1)
    page = w.current_character_widget
    section = page.across_book
    section.set_open(True)
    character_book_section.refresh(section, sync=True)
    _show_full(w)
    scroll = page.findChild(__import__("PyQt6.QtWidgets", fromlist=["QScrollArea"]).QScrollArea)
    if scroll is not None:
        scroll.ensureWidgetVisible(section, 0, 0)
        scroll.verticalScrollBar().setValue(section.y() - 8)
    return w, w


def _voice_screen(name: str, project):
    """Browse rows… showing rated rewrites by voice: three projects in two
    voices, a narrator, one project kept to itself, one still unsorted, and
    a suggestion waiting (V.5). Ratings and groups in a folder of their own.
    V.6's screens: the same with voice profiles, Settings' task models and
    the server box (``_v6_screen``)."""
    if name in ("settings_task_models", "task_server_box", "settings_keys", "task_server_key",
                "task_server_size", "settings_models", "settings_task_room"):
        return _v6_screen(name)
    import random
    from src.data import rephrase_database as rd
    from src.data import ratings_privacy, voice_groups_store as vgs
    from src.ai import voice_groups as vg
    from src.data import voice_ratings as vr
    from src.ui.dataset_curation_window import _CorpusBrowserDialog
    folder = Path(tempfile.mkdtemp(prefix="voice_ratings_"))
    rd.DEFAULT_DB_PATH = folder / "rephrase_history.db"
    vgs.groups_path = lambda: folder / "voice_groups.json"
    db = rd.RephraseDatabase(rd.DEFAULT_DB_PATH)
    rng = random.Random(3)
    things = ["door", "rain", "street", "window", "lamp", "dog", "coat", "wall"]

    def first(r):
        return " ".join(f"I see the {r.choice(things)}{r.choice(['', ' again', ' and stop'])}. "
                        + ("It is cold. " if r.random() < 0.5 else "") for _ in range(r.randint(14, 20)))

    def third(r):
        return " ".join(f"He had wandered {r.choice(['slowly', 'idly', 'warily'])} past the "
                        f"{r.choice(things)} towards the old harbour, where the boats had lain for "
                        "years" + r.choice(["", ", and thought of the coat his father had left"]) + "."
                        for _ in range(r.randint(5, 8)))
    paths = {n: str(folder / f"{n}.writerproj") for n in ("Teller County", "Born in Blood", "Saltmarsh", "Tempest")}
    plan = [("Teller County", "", first, 40), ("Teller County", "Mara", first, 34),
            ("Born in Blood", "", third, 38), ("Saltmarsh", "", third, 48), ("Tempest", "", third, 6)]
    for proj, narrator, make, n in plan:
        for i in range(n):
            db.log(f"The passage {i} as written.", f"A rewrite of passage {i} in {proj}'s voice.",
                   source_type="rephrase", surrounding_before=make(rng), character_name=narrator,
                   project_path=paths[proj], rating=rng.choice(["good", "excellent", "poor"]))
    vgs.run_check(db)
    vr.new_group(db, "Harbour books", [vg.source_key(paths["Born in Blood"])])
    ratings_privacy.set_private(paths["Born in Blood"], True)
    if name == "voice_profiles":                    # V.6: sample profiles, no model
        from src.ai import voice_profiles as vp
        state = vgs.load_state()
        sample = {"text": "Diction: plain, concrete words; nothing ornate.\nRhythm: short "
                          "sentences that stop and look.\nImagery: weather and streets, seen "
                          "not felt.\nAvoid: long clauses and abstractions.",
                  "model": "qwen3.5-122b", "made_at": "2026-11-28T10:00:00", "edited": False}
        profiles = {gid: dict(sample, signature=vp.signature(state, gid))
                    for gid in state["groups"]}
        first = sorted(profiles)[0] if profiles else None
        if first:
            profiles[first].update(text="Diction: my own words for this voice, plain and "
                                        "close to the street.", edited=True)
        profiles[vp.YOU] = dict(sample, signature=vp.signature(state, vp.YOU))
        vp._save(profiles)
    dlg = _CorpusBrowserDialog(rd.DEFAULT_DB_PATH)
    from PyQt6.QtWidgets import QApplication
    avail = QApplication.primaryScreen().availableGeometry()
    dlg.resize(min(1100, avail.width() - 40), min(760, avail.height() - 60))
    dlg.show()
    dlg.source_combo.setCurrentIndex(dlg.source_combo.findData("__by_voice__"))
    view = dlg.voice_groups_view
    src = view._find_item(("source", vg.source_key(paths["Tempest"])))
    if src is not None:
        src.parent().setExpanded(True)
        src.setExpanded(True)
        if src.childCount():
            src.child(1).setSelected(True)
    return dlg, dlg


def _v6_screen(name: str):
    """Settings on Per-Task Models with Voice profiling on its own server;
    the server box after Test (V.6). No network: the box shows a sample
    answer."""
    from src.config.creativeos_config import get_creativeos_config
    spec = "server:http://192.168.1.50:8080/v1|qwen3.5-122b"
    get_creativeos_config().settings["model_for_voice"] = spec     # in memory, never saved
    if name == "settings_task_room":              # X.3: a 4,096-token model on Critique
        small = "server:http://192.168.1.50:8080/v1|tiny-4k"
        cfg = get_creativeos_config()
        cfg.settings["model_for_critique"] = small                  # in memory, never saved
        from src.ai import model_limits
        every = dict(cfg.settings.get(model_limits.SETTING) or {})
        every[model_limits.server_key("http://192.168.1.50:8080/v1", "tiny-4k")] = {
            "context": 4096}
        cfg.settings[model_limits.SETTING] = every                  # in memory, never saved
    if name == "task_server_box":
        from src.ui.task_server_dialog import TaskServerDialog
        dlg = TaskServerDialog("Voice profiling", spec)
        setup = {"thinking_off": True, "thinks": True, "write_tps": 30.0, "read_tps": 420.0}
        dlg.show_result({"ok": True, "message": (
            "Connected to 192.168.1.50:8080. Models: qwen3.5-122b, gemma-4-26b. "
            "“qwen3.5-122b” answered (“Blue.”) in 1.4 s. It writes about 22 words a second "
            "and reads about 315. Context size: not reported. It thinks before answering; "
            "thinking can be turned off for short questions."),
            "models": ["qwen3.5-122b", "gemma-4-26b"],
            "profile": {"route": "completions", "listed": ["qwen3.5-122b", "gemma-4-26b"],
                        "one_at_a_time": True, "models": {"qwen3.5-122b": setup}}})
        dlg.show()
        return dlg, dlg
    if name == "task_server_size":                # L.3: Automatic says what it found
        from PyQt6.QtWidgets import QScrollArea
        from src.ui.task_server_dialog import TaskServerDialog
        dlg = TaskServerDialog("Book check & long reads",
                               "server:http://10.0.0.50:4000/v1|critic")
        dlg.show_result({"ok": True, "message": (
            "Connected to 10.0.0.50:4000. Models: critic, coder, fast. “critic” answered "
            "(“Blue”) in 1.8 s. Context size: not reported."),
            "models": ["critic", "coder", "fast"],
            "profile": {"route": "completions", "listed": ["critic", "coder", "fast"],
                        "one_at_a_time": True, "models": {"critic": {"thinking_off": True}}}})
        dlg.show()
        area = dlg.findChild(QScrollArea)
        if area is not None:
            area.ensureWidgetVisible(dlg.size_hint, 0, 120)
        return dlg, dlg
    if name == "task_server_key":                 # L.2: opened because the server wants a key
        from src.ui.task_server_dialog import TaskServerDialog
        dlg = TaskServerDialog("Voice profiling", spec, wants_key="http://192.168.1.50:8080/v1")
        dlg.show()
        return dlg, dlg
    page = {"settings_models": "Models"}.get(name, "Per-Task Models")
    if name == "settings_keys":                  # K.1: a keychain in memory only
        from src.config import credential_manager
        credential_manager.use_keychain(credential_manager.MemoryKeychain())
        page = "API Keys"
    dlg = _settings_dialog()
    from src.ui import settings_look                 # a page by its old name too (2 Dec)
    row = settings_look.find_row(dlg, page)
    if row >= 0:
        dlg._category_list.setCurrentRow(row)
    if name == "settings_keys":
        from src.config import credential_manager
        credential_manager.use_keychain(None)
    return dlg, dlg


LONG_NAME = "The Saltmarsh Wardens and the Drowned Bell Tower of Gallow's Reach"
LONG_CHAPTER = "The Night the Harbour Lanterns Burned Down to the Waterline"
FIX_ALL_TEXT = ("Teh rain fell on teh harbor.\n"
                "She watched teh boats from the window, and the gulls cried.\n"
                "By noon teh tide had turned, and the boats came in.")


def _tree_project():
    """Long manuscript, novella and chapter names, and eight novellas (D.10)."""
    from src.models.project import Chapter, Manuscript, WriterProject
    p = WriterProject(name="Sample", manuscript=Manuscript(title="Book One: " + LONG_NAME))
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, content=SAMPLE_TEXT,
                                     title=LONG_CHAPTER if i == 2 else f"Chapter {i}")
                             for i in (1, 2, 3)]
    for n in range(8):
        sp = p.create_subproject(f"Novella {n + 1}: {LONG_NAME}" if n % 2 == 0 else f"Tide {n + 1}")
        sp.manuscript.chapters = [Chapter(id=f"n{n}c{i}", number=i, content="Text.",
                                          title=LONG_CHAPTER if i == 1 else f"Chapter {i}")
                                  for i in (1, 2)]
    p._normalize_manuscript_roots()
    return p


LEFT_OFF_LINE = ("Where you left off — last time added 412 words · next: Slip past the "
                 "patrol boat in the harbour fog · 2 to-dos")


def _planner_beats_screen(project):
    """Planner ▸ Events with four beats (D.17): the outline's beat cards
    with their stage and place on the arc, one done, one selected. Drawn on
    a copy of the first chapter; nothing is written."""
    from src.models.project import StoryEvent
    from src.ui.manuscript_editor import ChapterEditor
    chapter = project.manuscript.chapters[0].model_copy(deep=True)
    chapter.planning.outline = (
        "## [x] Beat 1: Arrival at the pier\n\nMara counts the boats; the Gull is gone.\n\n"
        "## [ ] Beat 2: Tobin's warning\n\nThe tide won't wait.\n\n"
        "## [ ] Beat 3: Into the black water\n\n"
        "## [ ] Beat 4: The letter\n")
    chapter.planning.events = [
        StoryEvent(id="b1", text="Arrival at the pier", completed=True, stage="exposition",
                   arc_position=10),
        StoryEvent(id="b2", text="Tobin's warning", stage="rising", arc_position=35),
        StoryEvent(id="b3", text="Into the black water", stage="climax", arc_position=55),
        StoryEvent(id="b4", text="The letter", stage="resolution", arc_position=90)]
    ed = ChapterEditor(chapter, project=project)
    _show_full(ed)
    planner = ed.planner_widget
    ed._show_right_panel(planner)
    planner.outline_panel.select_beat(1)
    return ed, planner


def _sample_chat():
    from src.ui.chat_widget import ChatWidget
    chat = ChatWidget()
    chat.add_message("You", "Where does the Gull go at night?")
    chat.add_message("Assistant", "Past the breakwater, where Tobin can't see it from the pier.")
    return chat


def _chat_panel_screen(project):
    """Write's side panel at its fourth tab, Chat (D.18), on a sample
    conversation. Nothing is written."""
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(project.manuscript.chapters[0], project=project)
    _show_full(ed)
    ed.chat_page.take(_sample_chat())
    ed._show_right_panel(ed.chat_page)
    return ed, ed.chat_page


def _feedback_sources_screen(project):
    """The Feedback tab with a sample item from each source (D.13c): the
    Companion's notes and Reader's eye, the Critique's findings and a
    report (sample files, read as the app reads them), and what an Improve
    window said this session. Nothing is written."""
    from src.ai.companion import Note, ReaderReport
    from src.ui import feedback_sources as fs
    ed = _chapter_editor(project)
    chapter = ed.chapter
    panel = ed.companion.panel
    panel.set_notes([Note("pov", "The point of view slips to Voss here.", 0, "\"Too late,\" he said."),
                     Note("voice", "Voss sounds more formal than usual.", 0, "She didn't answer.")])
    panel.set_reader_report(ReaderReport(
        dips=[("It was very, very cold.", "The weather repeats what we already feel.")],
        questions=["What is in the letter?"], overall="Tense and quick; the ending lands."))
    item = {"start": SAMPLE_TEXT.index("very, very"), "end": SAMPLE_TEXT.index("very, very") + 10,
            "text": "very, very", "reason": "Two intensifiers in a row.", "key": "k1"}
    fs._readiness_data = lambda p: {"manuscripts": {"main": {"chapters": {chapter.id: {
        "made_at": "2026-11-26T18:20:00", "text_hash": "", "results": {
            "repetition": {"check": "repetition", "stage": "line", "status": "needs_work",
                           "count": 1, "items": [item]}}}}}}}
    fs._history_data = lambda p: {"x": [{"timestamp": "2026-11-25T09:00:00", "chapters": {
        chapter.title: {"reports": {"pacing": {
            "major": ["The middle stalls between the pier and the letter."],
            "minor": []}}}}}]}
    fs._SESSION[fs._key(project, chapter)] = [{
        "when": "2026-11-27T10:15:00", "passage": "Nobody slept.", "accepted": "",
        "critique": {"issues": ["“Nobody slept” tells; show one sleepless face."],
                     "dialogue": [], "order": [], "works": ["The lanterns set the scene."]},
        "versions": [{"text": "Not one window on the hill went dark.", "source": "suggestions",
                      "why": "Shows the sleeplessness.", "rating": "good"}]}]
    ed._show_right_panel(ed.feedback_widget)
    return ed, ed.feedback_widget


def _final_sweep_project():
    """Three chapters, the first and last with misspellings (9.1)."""
    from src.models.project import Chapter, WriterProject
    p = WriterProject(name="Sample")
    for i, text in ((1, FIX_ALL_TEXT), (2, SAMPLE_TEXT), (3, FIX_ALL_TEXT)):
        p.manuscript.chapters.append(Chapter(id=f"c{i}", number=i, title=f"Chapter {i}",
                                             content=text))
    return p


def _final_sweep_screen(name: str):
    """The sweep started on its sample (counts given, so nothing else is
    checked), or its end, or a sample record in the Critique."""
    from src.ui import final_sweep
    p = _final_sweep_project()
    if name == "final_sweep_record":
        from src.data import sweep_record
        from src.ui.readiness_issues import ChapterIssues
        sid = sweep_record.start(p, None)
        text = FIX_ALL_TEXT.replace("teh", "the").replace("Teh", "The")
        for c in final_sweep.changes_between(FIX_ALL_TEXT, text):
            sweep_record.add_change(p, None, sid, dict(
                c, chapter_id="c1", chapter="1. Chapter 1", check="spelling_grammar",
                label="Spelling and grammar left", how="accept", put_back=""))
        from PyQt6.QtWidgets import QApplication
        avail = QApplication.primaryScreen().availableGeometry()
        issues = ChapterIssues()
        final_sweep.show_record(issues, p, None)
        issues.resize(min(900, avail.width()), avail.height())
        issues.move(avail.topLeft())
        issues.show()
        return issues, issues
    w = _page("write", p)
    _show_full(w)
    end = name == "final_sweep_end"
    if end:                                # the last chapter's queue comes back empty
        from src.ui import next_fixes
        real = next_fixes.Queue.set_report

        def empty(queue, report, stage):
            real(queue, report, stage)
            queue.entries = []
            queue.show()
        next_fixes.Queue.set_report = empty
    try:
        s = final_sweep.begin(w, p, None, p.manuscript.chapters,
                              {"c1": 0, "c2": 0, "c3": 4} if end else {"c1": 4, "c2": 0, "c3": 4})
        from PyQt6.QtCore import QEvent
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()                        # its focus call lands first
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)   # the chapter left
        if end:
            s.passed, s.left["c1"] = ["c1"], 2
            s.changes = [{"chapter_id": "c1"}, {"chapter_id": "c1"}, {"chapter_id": "c3"}]
            _settle(QApplication.instance())
    finally:
        if end:
            next_fixes.Queue.set_report = real
    return w, w



_GUARDED = []


def _window_screen(name: str, project):
    """One of ``harness_windows``' windows, built on its sample in a
    scratch folder under the harness's HOME, and shown as the app opens
    it (at the size it gives itself). The first one built shuts off the
    network, other programs and the camera and microphone for the rest
    of the run (they come after every other screen)."""
    if not _GUARDED:
        harness_windows.guard()
        _GUARDED.append(True)
    folder = Path(tempfile.mkdtemp(prefix="window_", dir=os.environ["HOME"]))
    win = harness_windows.build(name, project, folder)
    win.show()
    return win, win


def _sweep_screen(name: str, project):
    """The screens U.3a added to the sweep."""
    from PyQt6.QtWidgets import QApplication
    avail = QApplication.primaryScreen().availableGeometry()
    if name in DIALOG_SCREENS:
        module, cls, _what = DIALOG_SCREENS[name]
        dlg = getattr(__import__(module, fromlist=[cls]), cls)()
        dlg.show()
        return dlg, dlg
    if name in TILED_SCREENS:              # its own window, tiled at its first-open share
        from src.ui import screen_groups
        w = _page(TILED_SCREENS[name], project)
        share = max(420, int(avail.width() * screen_groups.SHARE))
        w.resize(share, avail.height())
        w.move(avail.right() - share + 1, avail.top())
        w.show()
        w.setProperty("harness_share", share)
        return w, w
    if name in LEFT_OFF_SCREENS:
        w = _page("write", project)
        _show_full(w)
        _open_line_menu(w, LEFT_OFF_SCREENS[name])
        w.current_chapter_editor.companion_banner.show_text(
            LEFT_OFF_LINE, "Last time (yesterday) you added 412 words and stopped at "
            "“She didn't answer.”\nNext beat: Slip past the patrol boat in the harbour fog")
        return w, w
    if name == "feedback_sources":
        return _feedback_sources_screen(project)
    if name == "planner_beats":
        return _planner_beats_screen(project)
    if name == "chat_panel":
        return _chat_panel_screen(project)
    if name in FINAL_SWEEP_SCREENS:
        return _final_sweep_screen(name)
    if name in RIBBON_SCREENS:
        w = _page("write", project)
        _show_full(w)
        _open_line_menu(w, RIBBON_SCREENS[name])
        return w, w
    if name in ("write_tree", "write_tiled"):
        from src.ui import screen_groups
        w = _page("write", _tree_project() if name == "write_tree" else project)
        _show_full(w)
        if name == "write_tiled":          # what screen_groups leaves the main window
            right = max(420, int(avail.width() * screen_groups.SHARE))
            w.resize(avail.width() - right, avail.height())
            w.setProperty("harness_share", avail.width() - right)
        else:
            tree = getattr(w, "manuscript_tree", None)
            if tree is not None:
                tree.rebuild()
                tree.announce(f"Moved “{LONG_CHAPTER}” to Novella 1: {LONG_NAME}")
        return w, w
    if name == "critique_window":
        from src.ui import screen_groups
        g, _ = _analysis_screen("critique_analysis", project)
        g.resize(max(420, int(avail.width() * screen_groups.SHARE)), avail.height())
        g.setProperty("harness_share", g.width())
        g.move(avail.right() - g.width() + 1, avail.top())
        return g, g
    if name in ("fix_all", "hover_card"):
        from src.ui.enhanced_text_editor import EnhancedTextEditor
        from src.ui import fix_all
        ed = EnhancedTextEditor()
        _show_full(ed)
        ed.setPlainText(FIX_ALL_TEXT)
        ed.set_project_vocabulary(project)
        ed.do_initial_check()
        QApplication.processEvents()
        at = FIX_ALL_TEXT.index("teh")
        block = ed.document().findBlock(at)
        err = ed.writing_highlighter.get_error_at(block.blockNumber(), at - block.position())
        if name == "fix_all":
            dlg = fix_all.FixAllDialog(ed, err, fix_all._fixes(err)[0])
            dlg.show()
            return dlg, dlg
        rect = ed.cursorRect(ed._cursor_at(at + 1))
        ed._show_error_tooltip(ed.viewport().mapToGlobal(rect.center()), rect.center())
        QApplication.processEvents()
        return ed.error_card, ed.error_card
    if name == "chapter_stages":
        from src.models.project import Chapter
        from src.ui.chapter_stage_ui import ChaptersDialog
        p = _tree_project()
        sp = p.subprojects[0]
        sp.manuscript.chapters = [Chapter(id=f"s{i}", number=i, content="Text.",
                                          title=LONG_CHAPTER if i % 4 == 1 else f"Chapter {i}")
                                  for i in range(1, 13)]
        dlg = ChaptersDialog(p, sp.id, chosen=["s1", "s2"])
        dlg.show()
        return dlg, dlg
    if name == "settings":
        dlg = _settings_dialog()
        return dlg, dlg
    raise KeyError(name)


def _kind_off() -> None:
    from src.models import project_kind as pk
    from src.ui import kind_words
    pk.set_current(None)
    kind_words._STATE["active"] = False


def _kind_project(kind: str):
    """Two manuscripts (the main one and a novella), three chapters, of a kind."""
    from src.models import project_kind as pk
    from src.models.project import Chapter, Manuscript, WriterProject
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, content=SAMPLE_TEXT, title=t)
                             for i, t in ((1, "Cold Case"), (2, "The Pier"), (3, "Ash Road"))]
    sp = p.create_subproject("The Fall")
    sp.manuscript.chapters = [Chapter(id="f1", number=1, content="Text.", title="Low Tide")]
    p._normalize_manuscript_roots()
    pk.set_kind(p, kind)
    return p


def _kind_screen(name: str):
    """A screen F.1 changes, on a project of one kind, with its words shown
    as the app shows them (``kind_words``)."""
    from src.models import project_kind as pk
    from src.ui import kind_words
    kind = KIND_SCREENS[name]
    p = _kind_project(kind)
    pk.set_current(p)
    kind_words.install_filter()
    if name == "new_project":
        from src.ui.new_project_box import NewProjectBox
        box = NewProjectBox()
        box.name_edit.setText("Night Shift")
        box.kind_combo.setCurrentIndex(box.kind_combo.findData("podcast"))
        box.show()
        return box, box
    if name.startswith("kind_write_"):
        w = _page("write", p)
        _show_full(w)
        w.manuscript_tree.rebuild()
        kind_words.relabel(w)
        return w, w
    w = _page("prose_profile", p)
    if name == "kind_profile_words":
        pk.set_word(p, "chapter", "Show", "Shows")
        w.kind_row.set_project(p)
        w.kind_row.toggle_words()
    _show_full(w)
    kind_words.relabel(w)
    return w, w


def _checks_screen(name: str):
    """F.2: the checks a project of one kind starts with."""
    from src.models import project_kind as pk
    from src.ui import kind_words
    kind = CHECK_SCREENS[name]
    p = _kind_project(kind)
    if kind != "novel":
        pk.set_current(p)
        kind_words.install_filter()
    if "profile" in name:
        w = _page("prose_profile", p)
        w.checks_row.toggle()
    else:
        w = _page("critique", p)
        setup = getattr(w, "critique_setup", None)
        if setup is not None:
            setup.set_open(True)                 # the report tick boxes in view
    _show_full(w)
    if kind != "novel":
        kind_words.relabel(w)
    return w, w


def _runtime_screen(name: str):
    """F.3: minutes and targets, on a project of one kind (a Podcast with a
    pace of 160 and targets set; the others with an article's targets)."""
    from src.data import runtime
    from src.models import project_kind as pk
    from src.ui import kind_words
    kind = RUNTIME_SCREENS[name]
    p = _kind_project(kind)
    p.project_path = str(Path(os.environ["HOME"]) / "runtime" / f"{kind}.writerproj")
    Path(p.project_path).parent.mkdir(parents=True, exist_ok=True)
    pk.kind_path(p).unlink(missing_ok=True)
    if runtime.timed(p):
        runtime.set_pace(p, 160)
        runtime.set_target(p, runtime.CHAPTER, 18, 25)
        runtime.set_target(p, runtime.MANUSCRIPT, 90, 120)
    else:
        runtime.set_target(p, runtime.CHAPTER, 800, 1200)
    pk.set_current(p)
    kind_words.install_filter()
    if "write" in name:
        w = _page("write", p)
        _show_full(w)
        w.manuscript_tree.rebuild()
    elif "publishing" in name:
        w = _page("publishing", p)
        _show_full(w)
    else:
        from PyQt6.QtWidgets import QScrollArea
        w = _page("prose_profile", p)
        w.length_row.toggle()
        _show_full(w)
        for area in w.findChildren(QScrollArea):
            area.ensureWidgetVisible(w.length_row.panel)
    kind_words.relabel(w)
    return w, w


def _cue_screen(name: str):
    """F.4: a script on Write (cues and speakers drawn quietly), the same
    text in a Novel, and the Cue or speaker menu at the cursor."""
    from src.models import project_kind as pk
    from src.models.project import Character
    from src.ui import kind_words
    kind = CUE_SCREENS[name]
    p = _kind_project(kind)
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    for ch in p.manuscript.chapters:
        ch.content = SCRIPT_TEXT
        ch.word_count = len(SCRIPT_TEXT.split())
    if kind != "novel":
        pk.set_current(p)
        kind_words.install_filter()
    w = _page("write", p)
    _show_full(w)
    w.manuscript_tree.rebuild()
    if kind != "novel":
        kind_words.relabel(w)
    ce = w.current_chapter_editor
    hl = getattr(ce.editor, "writing_highlighter", None)
    if hl is not None:
        hl.rehighlight()
    if "menu" in name:
        from PyQt6.QtGui import QTextCursor
        from src.ui import script_marks_ui
        cur = ce.editor.textCursor()
        cur.setPosition(SCRIPT_TEXT.index("Welcome"))
        ce.editor.setTextCursor(cur)
        menu = script_marks_ui.popup(ce)
        if menu is not None:
            menu.adjustSize()
            w._harness_menu = menu
            menu.aboutToHide.connect(w.close)    # the screen goes with its menu
            return menu, menu
    return w, w


def _ear_screen(name: str):
    """F.5: the checks for the ear on a script (Write, Style highlighting on),
    the next-fix card offering listening first, and the Style checks menu."""
    from src.models import project_kind as pk
    from src.models.project import Character
    from src.ui import kind_words
    kind = EAR_SCREENS[name]
    p = _kind_project(kind)
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    for ch in p.manuscript.chapters:
        ch.content = EAR_TEXT
        ch.word_count = len(EAR_TEXT.split())
    if kind != "novel":
        pk.set_current(p)
        kind_words.install_filter()
    w = _page("write", p)
    _show_full(w)
    w.manuscript_tree.rebuild()
    if kind != "novel":
        kind_words.relabel(w)
    ce = w.current_chapter_editor
    if "write" in name:
        style = getattr(ce, "_check_actions", {}).get("style")
        if style is not None:                    # shown, not remembered for the project
            style.blockSignals(True)
            style.setChecked(True)
            style.blockSignals(False)
            ce._apply_check_modes()
        hl = getattr(ce.editor, "writing_highlighter", None)
        if hl is not None:
            hl.rehighlight()
    elif "card" in name:
        ce._show_right_panel(ce.companion.panel)
        ce.companion.panel.open_section("fixes")
        from PyQt6.QtCore import QTimer
        panel = ce.companion.panel                # the card in view once laid out
        QTimer.singleShot(0, lambda: panel.scroll.ensureWidgetVisible(panel.queue, 0, 160))
    else:
        sub = next((a.menu() for a in ce.checks_menu.actions()
                    if a.menu() is not None and a.text() == "Style checks"), None)
        if sub is not None:
            sub.aboutToShow.emit()
            sub.adjustSize()
            w._harness_menu = sub
            sub.aboutToHide.connect(w.close)
            return sub, sub
    return w, w


def _hook_screen(name: str):
    """F.6: the Hook and retention report (no model) on the marked set's
    Cold Case scripts, and the scene outline in minutes."""
    from src.models import project_kind as pk
    from src.models.project import Character
    from src.ui import kind_words
    kind = HOOK_SCREENS[name]
    p = _kind_project(kind)
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    data = json.loads((ROOT / "benchmark" / "spoken" / "hooks.json").read_text(encoding="utf-8"))
    for ch, sc in zip(p.manuscript.chapters, data["scripts"]):
        ch.content = sc["text"].replace("## The pier", "***\n## The pier")
        ch.word_count = len(ch.content.split())
    if kind != "novel":
        pk.set_current(p)
        kind_words.install_filter()
    from src.ui.grader_widget import GraderWidget
    g = GraderWidget()
    g.set_project(p)
    if "outline" in name:
        from src.ai import readiness as rd
        sc = g.scorecard
        sc._render(rd.book_report(p))
        sc.issues.outline_open = True
        sc._select_row(sc._row_of("c1"), None)
    else:
        from src.ai.analysis_reports import AnalysisKind
        from src.ai.chapter_analysis_agent import CritiqueOrchestrator
        from src.ai.critique_parts import run_in_parts
        from src.ui import analysis_menu
        ch = p.manuscript.chapters[0]
        report = run_in_parts(CritiqueOrchestrator(primary_llm=None, project=p),
                              [{"title": ch.title, "text": ch.content, "index": 0,
                                "id": ch.id}], [AnalysisKind.HOOK], "default", "")
        g._on_critique_finished(report)
    _show_full(g)
    if "outline" not in name:
        analysis_menu._show_result(g, AnalysisKind.HOOK)
    if kind != "novel":
        kind_words.relabel(g)
    return g, g


def _video_screen(name: str):
    """F.10: chapters with a video (two on "The Pier", one on "Cold Case",
    the last one's file gone), on a saved sample under the harness's HOME.
    No ffprobe runs (the length is not looked up)."""
    from PyQt6.QtWidgets import QMenu
    from src.models import project_kind as pk
    from src.ui import kind_words
    from src.video_studio import chapter_video as cv
    kind = VIDEO_SCREENS[name]
    p = _kind_project(kind)
    folder = Path(tempfile.mkdtemp(prefix="video_", dir=os.environ["HOME"]))
    p.project_path = str(folder / "Night Shift.writerproj")
    p.save_project(p.project_path)
    cv._probe = lambda path: 0.0
    clip = folder / "my videos" / "Night Shift trailer, the long cut.mp4"
    clip.parent.mkdir()
    clip.write_bytes(b"sample")
    chapters = p.manuscript.chapters
    cv.add_video(p, clip, chapters[1], in_main=True, description="The video for “The Pier”.")
    cv.add_video(p, clip, chapters[1], in_main=True, name="Reading")
    gone, _ = cv.add_video(p, clip, chapters[0], in_main=True, name=LONG_CHAPTER)
    Path(gone.favorite_clip().file_path).unlink()
    if kind != "novel":
        pk.set_current(p)
        kind_words.install_filter()
    if "studio" in name:
        from src.ui.video_studio import chapter_video_ui
        w = _page("video_studio", p)
        _show_full(w)
        chapter_video_ui.open_card(None, w, gone.id)
        kind_words.relabel(w)
        return w, w
    w = _page("write", p)
    _show_full(w)
    w.manuscript_tree.rebuild()
    if kind != "novel":
        kind_words.relabel(w)
    if "menu" in name:
        tree = w.manuscript_tree
        item = tree.chapter_item(None, chapters[1].id)
        captured = []
        original = QMenu.exec
        QMenu.exec = lambda self, *a, **k: captured.append(self)
        try:
            tree.chapter_menu(None, chapters[1].id,
                              tree.viewport().mapToGlobal(tree.visualItemRect(item).center()))
        finally:
            QMenu.exec = original
        if captured:
            menu = captured[-1]
            w._harness_menu = menu
            menu.popup(tree.viewport().mapToGlobal(tree.visualItemRect(item).center()))
            menu.adjustSize()
            menu.aboutToHide.connect(w.close)
            return menu, menu
    return w, w


def _export_screen(name: str):
    """F.14's choice, on a sample with a long novella name (titles elide)."""
    from src.models import project_kind as pk
    from src.models.project import Chapter
    kind = {"export_choice_podcast": "podcast", "export_article": "journalism",
            "export_article_series": "editorial_series"}.get(name, "novel")
    p = _kind_project(kind)
    p.get_main_manuscript().author = "Ann Writer"
    p.create_subproject(f"Novella 2: {LONG_NAME}").manuscript.chapters = [
        Chapter(id="g1", number=1, content=SAMPLE_TEXT, title="Harbour")]
    if name == "export_article":                 # F.12: one series, no novellas
        p.subprojects.clear()
    p._normalize_manuscript_roots()
    if kind != "novel":
        from src.ui import kind_words
        pk.set_current(p)
        kind_words.install_filter()
    if name == "publishing_called":
        w = _page("publishing", p)
        _show_full(w)
        return w, w
    if name == "export_document_novellas":
        from src.ui.export_document_dialog import ExportDocumentDialog
        dlg = ExportDocumentDialog(True, project=p)
        dlg._book_radio.setChecked(True)
        dlg.choice_widget.all_radio.setChecked(True)
        dlg.show()
        return dlg, dlg
    from src.ui.export_choice import ExportChoiceBox
    if name in ("export_article", "export_article_series"):       # F.12
        p.manuscript.chapters[0].title = LONG_NAME
        box = ExportChoiceBox(p, "Article", show_call=False, part=p.manuscript.chapters[0])
        box.show()
        from src.ui import kind_words
        kind_words.relabel(box)
        return box, box
    box = ExportChoiceBox(p, "Publisher Ready", show_call=True)
    w = box.choice_widget
    if name == "export_choice_one":
        w.one_radio.setChecked(True)
    elif name in ("export_choice_all", "export_choice_podcast"):
        w.all_radio.setChecked(True)
        w.list.setCurrentRow(0)
    box.show()
    if kind != "novel":
        from src.ui import kind_words
        kind_words.relabel(box)
    return box, box


def _source_screen(name: str):
    """F.7: a true story's sources (three, one off the record, two linked),
    on a saved sample under the harness's HOME."""
    from src.data import source_links as sl
    from src.data import sources_store as store
    from src.models import project_kind as pk
    from src.ui import kind_words
    kind = SOURCE_SCREENS[name]
    p = _kind_project(kind)
    if kind in ("podcast", "video_series"):
        pk.set_true_story(p, True)
    folder = Path(tempfile.mkdtemp(prefix="sources_", dir=os.environ["HOME"]))
    p.project_path = str(folder / "Water Rights.writerproj")
    for ch in p.manuscript.chapters:
        ch.content = SOURCE_TEXT
        ch.word_count = len(SOURCE_TEXT.split())
    if kind != "novel":
        clerk = store.add(p, "Maria Ortiz", "person", about="Clerk to the council, Ashford "
                          "County, who kept the minutes of every meeting this year",
                          date="12 Nov 2026", reach="555 0134 (after six)",
                          notes="Asked not to be quoted on the operator's name.")
        store.add(p, "2025 water audit", "document", about="Ashford County audit, section 4",
                  date="March 2025", reach="https://example.org/ashford-audit-2025.pdf")
        tip = store.add(p, "A council employee", "person", about="Works in the water office",
                        on_record=False)
        for ch in p.manuscript.chapters[:2]:
            sl.make(ch, clerk, "Nobody on the council had read the 2025 audit before the vote",
                    2)
        sl.make(p.manuscript.chapters[0], tip, "the third sale of public water in the county "
                                               "this year", 1)
        pk.set_current(p)
        kind_words.install_filter()
    if name.startswith("sources_attributions_"):
        w = _page("attributions", p)
        _show_full(w)
        w.set_manuscript(p.manuscript)
        w.refresh_sources(keep=clerk["id"])
        kind_words.relabel(w)
        return w, w
    w = _page("write", p)
    _show_full(w)
    w.manuscript_tree.rebuild()
    if kind != "novel":
        kind_words.relabel(w)
    ce = w.current_chapter_editor
    hl = getattr(ce.editor, "writing_highlighter", None)
    if hl is not None:
        hl.rehighlight()
    if "menu" in name or "box" in name:
        from PyQt6.QtGui import QTextCursor
        from PyQt6.QtWidgets import QMenu
        from src.ui import source_links_ui
        cur = ce.editor.textCursor()
        if "box" in name:                         # the quote highlighted, the box over it
            cur.setPosition(SOURCE_TEXT.index("“We were"))
            cur.setPosition(SOURCE_TEXT.index("said Councillor") - 2,
                            QTextCursor.MoveMode.KeepAnchor)
            ce.editor.setTextCursor(cur)
            box = source_links_ui.NewSourceBox(w, "“We were told it was routine,”")
            box.name_edit.setText("Councillor Ana Shaw")
            box.show()
            w._harness_box = box
            box.finished.connect(w.close)
            return box, box
        cur.setPosition(SOURCE_TEXT.index("2025 audit"))   # on linked words
        ce.editor.setTextCursor(cur)
        menu = QMenu(ce.editor)
        source_links_ui.fill(ce, menu, None)
        menu.adjustSize()
        rect = ce.editor.cursorRect()
        menu.popup(ce.editor.viewport().mapToGlobal(rect.bottomLeft()))
        w._harness_menu = menu
        menu.aboutToHide.connect(w.close)
        return menu, menu
    return w, w


PEOPLE_TEXT = ("When the dam failed in 1963, the water reached the church steps within the "
               "hour.\n"
               "Dana Shaw had kept the minutes of every meeting since the spring.\n"
               "Two days later the mill closed its doors.\n")


def _people_screen(name: str):
    """F.9: a true story's People and Timeline (and the same project as a
    Novel), on a saved sample under the harness's HOME."""
    from src.data import people_timeline as pt
    from src.data import sources_store as store
    from src.models import project_kind as pk
    from src.models.project import Character, PlotEvent
    from src.ui import kind_words
    from src.ui.plot import timeline_by_date
    kind = PEOPLE_SCREENS[name]
    p = _kind_project(kind)
    if kind in ("podcast", "video_series"):
        pk.set_true_story(p, True)
    folder = Path(tempfile.mkdtemp(prefix="people_", dir=os.environ["HOME"]))
    p.project_path = str(folder / "Valley Water.writerproj")
    for ch in p.manuscript.chapters:
        ch.content = PEOPLE_TEXT
        ch.word_count = len(PEOPLE_TEXT.split())
    p.characters = [
        Character(id="dana", name="Dana Shaw", character_type="major",
                  physical_description="Tall, grey coat, reading glasses on a cord.",
                  backstory="Grew up by the river.", want="To be believed",
                  character_arc="Positive change"),
        Character(id="walt", name="Walt Hensley", character_type="minor")]
    pyr = p.story_planning.freytag_pyramid
    pyr.events = [PlotEvent(id="e1", title="The dam fails", act=2, stage="climax",
                            intensity=90, description="Three days of rain; the spillway gives."),
                  PlotEvent(id="e2", title="The mill closes", act=3, stage="falling_action",
                            intensity=40),
                  PlotEvent(id="e3", title="Engineers warn of cracks", act=1,
                            stage="exposition", intensity=30),
                  PlotEvent(id="e4", title="The town meeting", act=1, stage="rising_action")]
    if kind != "novel":
        clerk = store.add(p, "Dana Shaw", "person", about="Clerk to the council",
                          reach="555 0134", notes="Prefers mornings.")
        archive = store.add(p, "County flood report, 1962", "document")
        pt.set_person(p, "dana", role="Council clerk who kept the minutes",
                      on_record="Read the engineers' letter aloud at the 1961 meeting.",
                      source=clerk["id"], say_as="DAY-nuh SHAW")
        pt.set_event(p, "e1", date="1962-03-04", chapters=["c1", "c2"],
                     sources=[archive["id"]])
        pt.set_event(p, "e2", date="March 1962", chapters=["c2"])
        pt.set_event(p, "e3", date="1961", chapters=["c1"], sources=[clerk["id"]])
    pk.set_current(p)
    if kind != "novel":
        kind_words.install_filter()
    timeline_by_date.set_order("act" if "by_act" in name else "date")
    if "editor" in name:
        from src.ui.plot.plot_event_editor import PlotEventEditor
        ed = PlotEventEditor(event=pyr.events[0], num_acts=pyr.num_acts,
                             act_names=pyr.act_names)
        ed.show()
        return ed, ed
    if "characters" in name:
        w = _page("characters", p)
        _show_full(w)
        w.character_list.setCurrentRow(0)
        if kind != "novel":
            kind_words.relabel(w)
        return w, w
    w = _page("plot", p)
    _show_full(w)
    from src.ui import people_timeline_ui
    people_timeline_ui.apply_plot(w.plot_manager, p)
    if kind != "novel":
        kind_words.relabel(w)
    return w, w


def _claim_screen(name: str):
    """F.8: a true story's unsourced claims (the quote's attribution linked to
    a source), on a saved sample under the harness's HOME."""
    from src.data import source_links as sl
    from src.data import sources_store as store
    from src.models import project_kind as pk
    from src.ui import kind_words
    kind = CLAIM_SCREENS[name]
    p = _kind_project(kind)
    if kind == "podcast":
        pk.set_true_story(p, True)
    folder = Path(tempfile.mkdtemp(prefix="claims_", dir=os.environ["HOME"]))
    p.project_path = str(folder / "Water Rights.writerproj")
    for ch in p.manuscript.chapters:
        ch.content = CLAIM_TEXT
        ch.word_count = len(CLAIM_TEXT.split())
    if kind != "novel":
        ruiz = store.add(p, "Mayor Ana Ruiz", "person", about="Interviewed 12 Nov 2026")
        sl.make(p.manuscript.chapters[0], ruiz, "said Mayor Ana Ruiz", 2)
        pk.set_current(p)
        kind_words.install_filter()
    if "report" in name or "critique" in name:
        from src.ui.grader_widget import GraderWidget
        g = GraderWidget()
        g.set_project(p)
        if "critique" in name:
            setup = getattr(g, "critique_setup", None)
            if setup is not None:
                setup.set_open(True)
            _show_full(g)
        else:
            from src.ai import claims_report
            from src.ai.chapter_analysis_agent import CritiqueOrchestrator
            from src.ai.critique_parts import run_in_parts
            from src.ui import analysis_menu
            ch = p.manuscript.chapters[0]
            report = run_in_parts(CritiqueOrchestrator(primary_llm=None, project=p),
                                  [{"title": ch.title, "text": ch.content, "index": 0,
                                    "id": ch.id}], [claims_report.KIND], "default", "")
            g._on_critique_finished(report)
            _show_full(g)
            analysis_menu._show_result(g, claims_report.KIND)
        kind_words.relabel(g)
        return g, g
    w = _page("write", p)
    _show_full(w)
    w.manuscript_tree.rebuild()
    if kind != "novel":
        kind_words.relabel(w)
    ce = w.current_chapter_editor
    hl = getattr(ce.editor, "writing_highlighter", None)
    if hl is not None:
        hl.rehighlight()
    if "card" in name:
        from PyQt6.QtWidgets import QApplication
        ed = ce.editor
        at = CLAIM_TEXT.index("$40")
        block = ed.document().findBlock(at)
        err = hl.get_error_at(block.blockNumber(), at - block.position())
        if err is not None:
            ed.error_card.show_for(err, block, ed.viewport().mapToGlobal(
                ed.cursorRect(ed._cursor_at(at + 1)).center()))
            QApplication.processEvents()
            card = ed.error_card
            card.destroyed.connect(w.close)
            w._harness_card = card
            return card, card
    if "menu" in name:
        sub = next((a.menu() for a in ce.checks_menu.actions()
                    if a.menu() is not None and a.text() == "Style checks"), None)
        if sub is not None:
            sub.aboutToShow.emit()
            sub.adjustSize()
            w._harness_menu = sub
            sub.aboutToHide.connect(w.close)
            return sub, sub
    return w, w


def _series_screen(name: str):
    """F.13: the scorecard with the status columns, on a project of one
    kind: the first part published (a link and a date), the second
    recorded (filed), the third at Copyedit (revised), the novella's part
    drafted."""
    from src.ai import chapter_stages as cst
    from src.ai import readiness as rd
    from src.data import series_status as ss
    from src.models import project_kind as pk
    from src.ui import kind_words
    kind = SERIES_SCREENS[name]
    p = _kind_project(kind)
    p.project_path = str(Path(os.environ["HOME"]) / "series" / f"{name}.writerproj")
    Path(p.project_path).parent.mkdir(parents=True, exist_ok=True)
    pk.kind_path(p).unlink(missing_ok=True)
    if name != "series_novel_off":
        ss.set_status(p, "c1", ss.PUBLISHED)
        ss.set_link(p, "c1", "https://example.com/night-shift/cold-case")
        ss.set_date(p, "c1", "2026-11-20")
        ss.set_status(p, "c2", ss.RECORDED)
        ss.set_date(p, "c2", "2026-12-04")
        cst.set_stage(p, None, ["c3"], "copyedit")
    if name == "series_novel_on":
        ss.set_shown(p, True)
    if kind != "novel":
        pk.set_current(p)
        kind_words.install_filter()
    from src.ui.grader_widget import GraderWidget
    g = GraderWidget()
    g.set_project(p)
    g.scorecard._render(rd.book_report(p))
    _show_full(g)
    if kind != "novel":
        kind_words.relabel(g)
    return g, g


def _kind_counts(app) -> Dict[str, Any]:
    """Each kind's counts on the screens F.1 changes, on the count project
    (reported beside the baseline, not against it)."""
    from src.models import project_kind as pk
    from src.ui import kind_words
    out: Dict[str, Any] = {}
    for kind in KINDS_DRAWN:
        p = _count_project()
        pk.set_kind(p, kind)
        pk.set_current(p)
        kind_words.install_filter()
        for screen in ("write", "prose_profile", "critique",     # critique: F.2
                       "attributions",                         # F.7: the sources list
                       "characters", "plot",                   # F.9: People, Timeline
                       *kind_sweep.MORE_COUNTED):              # F.15: every main screen
            try:
                w = _page(screen, p)
                _show_full(w)
                kind_words.relabel(w)
                _settle(app)
                c = count_widget(w)
                out[f"{kind} {screen}"] = {k: c[k] for k in
                                           ("buttons", "menu_items", "sections", "inner_tabs")}
                w.close()
            except Exception as e:
                out[f"{kind} {screen}"] = {"error": str(e)[:200]}
        out.update(kind_sweep.counts(sys.modules[__name__], app, kind, p))   # F.15
    _kind_off()
    out.update(_hybrid_counts(app))                                     # G.19
    out.update(hybrid.offer_counts(sys.modules[__name__], app))          # B.6: the offer's Studio
    _kind_off()
    return out


HYBRID_COUNTED = ("write", "prose_profile", "critique", "attributions", "characters", "plot")


def _hybrid_counts(app) -> Dict[str, Any]:
    """G.19: the hybrid sample's counts (a Novel with a podcast season and a
    video series), with each manuscript open in turn: "hybrid_novel write",
    "hybrid_podcast write", "hybrid_video_series write" and so on, the side
    panels and the chapter text's right-click too. Compared with what is
    recorded under ``"kinds"``, else with a Novel's."""
    from src.models import project_kind as pk
    from src.ui import kind_words
    out: Dict[str, Any] = {}
    try:
        p = hybrid._sample()
    except Exception as e:
        return {"hybrid_novel write": {"error": f"no hybrid sample: {e}"[:200]}}
    # Counted as the Novel's were (the 0.2 count project has no characters or
    # plot events, whose own pages would add their editors' buttons).
    p.characters = []
    p.story_planning.freytag_pyramid.events = []
    scopes = [None] + [sp.id for sp in p.subprojects]
    for scope in scopes:
        tag = "hybrid_" + pk.kind_of(p, scope)
        try:
            p.activate_subproject(scope)
        except Exception as e:
            out[f"{tag} write"] = {"error": str(e)[:200]}
            continue
        pk.set_current(p)
        kind_words.install_filter()
        for screen in HYBRID_COUNTED + tuple(kind_sweep.MORE_COUNTED):
            try:
                w = _page(screen, p)
                if screen == "plot":                # J.7: Bring in ▸, as the app shows it
                    from src.ui import plot_links_ui
                    plot_links_ui.draw(w, p)
                _show_full(w)
                kind_words.relabel(w)
                _settle(app)
                c = count_widget(w)
                out[f"{tag} {screen}"] = {k: c[k] for k in
                                          ("buttons", "menu_items", "sections", "inner_tabs")}
                w.close()
            except Exception as e:
                out[f"{tag} {screen}"] = {"error": str(e)[:200]}
        out.update(kind_sweep.counts(sys.modules[__name__], app, tag, p))
    try:
        p.activate_subproject(None)
    except Exception:
        pass
    return out


def _settings_dialog():
    """The Settings window as it opens, on ✨ AI Features. A whole
    SettingsDialog starts background work of its own, so every page is
    built on a stand-in for the dialog (as tests/test_lt_ngrams.py does)
    and the frame around them is the real one."""
    from src.ui.settings_dialog import SettingsDialog

    class Host:
        settings: Dict[str, Any] = {}
        # the model list filled as the dialog fills it (the Models and Local
        # Setup pages, 2 Dec): read-only, from the stand-in HOME's cache
        _populate_model_list = SettingsDialog._populate_model_list
        _on_model_selected = SettingsDialog._on_model_selected
        _get_selected_model_id = SettingsDialog._get_selected_model_id
        _create_model_server_group = SettingsDialog._create_model_server_group

        def __getattr__(self, name):
            if name.startswith("_"):
                return lambda *a, **k: None
            raise AttributeError(name)

    pages = [n for n in vars(SettingsDialog) if n.startswith("_create_") and n.endswith("_tab")]
    host = Host()

    def from_host(self, name):                       # the pages' controls, for the frame
        if name.startswith("_"):
            raise AttributeError(name)
        return getattr(host, name)

    methods = {n: (lambda self, _n=n: getattr(SettingsDialog, _n)(host)) for n in pages}
    methods["__getattr__"] = from_host
    light = type("HarnessSettings", (SettingsDialog,), methods)
    dlg = light({})
    from src.ui import settings_look                 # AI Features is in Writing Tools (2 Dec)
    row = settings_look.find_row(dlg, "AI Features")
    if row >= 0:
        dlg._category_list.setCurrentRow(row)
    dlg.show()
    return dlg


def _main_tabs(project, placeholders: bool = False):
    """The main window's screens as the main window builds them: the ten
    added in their old order with their labels, grouped by ``screen_groups``,
    and the list beside them with a row for each (E.2b: the tabs themselves
    are not drawn). ``placeholders`` uses empty pages but for Write, whose
    list it is (for counting, which does not depend on what a page holds)."""
    from PyQt6.QtWidgets import QMainWindow, QSplitter, QTabWidget, QWidget
    from src.ui import screen_groups as sg
    from src.ui.styles import get_icon
    labels = {"write": f"{get_icon('manuscript')} Write", "plot": f"{get_icon('story')} Plot",
              "characters": f"{get_icon('characters')} Characters",
              "world": f"{get_icon('worldbuilding')} World", "attributions": "📚 Attributions",
              "visuals": f"{get_icon('images')} Visuals", "prose_profile": "🎯 Prose Profile",
              "critique": f"{get_icon('grader')} Critique", "video_studio": "🎬 Video Studio",
              "publishing": f"{get_icon('agents')} Publishing"}
    win = QMainWindow()
    win.tab_widget = QTabWidget()
    win.tab_widget.setDocumentMode(True)
    win.tab_widget.setMovable(True)
    win.current_project = project
    for key, attr in sg.OLD_TABS:
        page = QWidget() if placeholders and key != "write" else _page(key, project)
        setattr(win, attr, page)
        win.tab_widget.addTab(page, labels[key])
    sg.install(win)
    from src.ui import screen_lines                  # decision 37: two lines
    win.main_splitter = QSplitter()
    win.main_splitter.addWidget(screen_lines.install(win) or win.tab_widget)
    win.setCentralWidget(win.main_splitter)
    from src.ui import chapters_away, screen_rows     # E.2, E.2b: the list, and its rows
    from types import SimpleNamespace
    win.chat_side = SimpleNamespace(write_out=lambda: False)
    chapters_away.install(win)
    screen_rows.install(win)
    win.manuscript_editor.manuscript_tree.rebuild()  # its parts, now and not at the next event
    sg.show(win, win.characters_widget)              # a project's screen: its row chosen
    return win


def _improve(project, tab: str):
    """The Improve window (D.2b) on a tab: Suggestions and Critique with the
    sample reply; Expand on its own, as the word scan with no model."""
    from src.ai import passage_critique as pc
    from src.ui.improve_window import ImproveWindow
    from src.ui.overdescription_panel import ReviewWorker
    from src.ui.passage_critique_dialog import SuggestionWorker
    chapter = project.manuscript.chapters[0]
    anchor = "ran to the pier" if tab != "expand" else "very, very cold"
    sel = (SAMPLE_TEXT.index(anchor), SAMPLE_TEXT.index(anchor) + len(anchor))
    s, e = pc.expand_to_sentences(SAMPLE_TEXT, *sel)
    if tab == "expand":
        e = SAMPLE_TEXT.index("\n", e)                # the whole cold paragraph

    class _Reply:
        def generate_text(self, *a, **k):
            return SAMPLE_REPLY

    class _Now(SuggestionWorker):
        def __init__(self, *a):
            super().__init__(*a, llm_factory=lambda: (_Reply(), ""),
                             search_factory=lambda p: None)

        def start(self):
            self.run()

    class _Scan(ReviewWorker):
        def __init__(self, *a):
            super().__init__(*a, llm_factory=lambda: (None, "AI is off"))

        def start(self):
            self.run()

    from src.ui import ui_kit                         # drawn at its first-open size
    ui_kit._settings().remove("improve_window")       # on each screen size
    win = ImproveWindow(SAMPLE_TEXT, s, e, project, chapter, tab=tab,
                        selection=None if tab == "expand" else sel,
                        suggestion_worker=_Now, review_worker=_Scan,
                        rephrase_dialog=_sample_rephrase())
    if tab == "rephrase":
        from src.ai.rephrasing_agent import RephraseOption, RephraseResult
        win.tab_objects["rephrase"].dlg._on_generation_complete(RephraseResult(
            original="ran to the pier", model_used="sample", cost_estimate=0.0, options=[
                RephraseOption(t, st, "neutral", "sample") for t, st in (
                    ("raced for the pier", "concise"), ("ran down to the pier", "clearer"),
                    ("ran, lungs burning, to the pier", "elaborate"),
                    ("proceeded to the pier", "formal"))]))
    win.show()
    return win, win


def _sample_rephrase():
    """RephraseDialog with no model: no agent from settings, no scene
    summary (Rephrase uses the on-device model; the harness never runs one)."""
    from src.ai.rephrasing_agent import RephrasingAgent
    from src.ui.rephrase_dialog import RephraseDialog

    class _NoModel(RephraseDialog):
        def _init_agent(self):
            self.agent = RephrasingAgent(project=self.project)

        def _moment_llm(self):
            return None
    return _NoModel


def _page(name: str, project):
    if name == "write":
        from src.ui.manuscript_editor import ManuscriptEditor
        w = ManuscriptEditor()
        w.set_project(project)
        w.load_manuscript(project.manuscript)
        w.open_chapter("c1")
        return w
    simple = {
        "plot": ("src.ui.story_planning_widget", "StoryPlanningWidget", "story_planning"),
        "characters": ("src.ui.characters_widget", "CharactersWidget", "characters"),
        "world": ("src.ui.comprehensive_worldbuilding_widget", "ComprehensiveWorldBuildingWidget",
                  "worldbuilding"),
        "attributions": ("src.ui.attributions_tab", "AttributionsTab", None),
        "visuals": ("src.ui.image_generator_widget", "ImageGeneratorWidget", "generated_images"),
        "prose_profile": ("src.ui.prose_profile_widget", "ProseProfileWidget", "prose_profile"),
        "critique": ("src.ui.grader_widget", "GraderWidget", None),
        "video_studio": ("src.ui.video_studio.studio_widget", "VideoStudioWidget", None),
        "publishing": ("src.ui.agent_manager_widget", "AgentManagerWidget", "agent_contacts"),
    }
    if name == "assistant":                       # D.18: the side panel with Chat alone
        from src.ui import chat_side, panel_away
        holder = chat_side.Holder()               # D.20: its four tabs, at Chat
        box = panel_away.Box(holder)              # under the line naming the chapter
        box.name.setText(panel_away._say(panel_away.NONE_OPEN, project))
        from src.ui.chat_widget import ChatWidget
        chat = ChatWidget()                       # empty, as the screen always was
        holder.page.take(chat)
        box.counted = chat                        # its buttons, as the sidebar's were counted
        return box
    module, cls, data = simple[name]
    w = getattr(__import__(module, fromlist=[cls]), cls)()
    if hasattr(w, "set_project"):
        try:
            w.set_project(project)
        except Exception:
            pass
    if data and hasattr(w, "load_data"):
        w.load_data(getattr(project, data))
    if name == "attributions" and hasattr(w, "set_manuscript"):
        w.set_manuscript(project.manuscript)
    if name == "video_studio":                    # B.3: its line, where it has one
        from src.ui import studio_own_ui
        studio_own_ui.show_on(w, project)
    return w


# ── Checks ─────────────────────────────────────────────────────────────

def _check(top, focus, app) -> List[str]:
    """Rule 12 problems in one drawn screen."""
    from PyQt6.QtWidgets import (
        QAbstractItemView, QComboBox, QLabel, QLineEdit, QPlainTextEdit, QPushButton,
        QTextEdit, QToolButton,
    )
    from PyQt6.QtWidgets import QHeaderView
    problems = []
    avail = app.primaryScreen().availableGeometry()
    # A window opens no larger than its screen; a page (tab or panel) must
    # fit in it at its smallest.
    need = top.size().expandedTo(top.minimumSizeHint()).expandedTo(top.minimumSize())
    if need.width() > avail.width() or need.height() > avail.height():
        problems.append(f"needs at least {need.width()}×{need.height()}, more than the "
                        f"screen ({avail.width()}×{avail.height()})")
    share = top.property("harness_share")        # drawn at a share of the screen (U.3b)
    if share and need.width() > share:
        problems.append(f"needs at least {need.width()} px wide, more than its share of "
                        f"the screen ({share} px)")
    one_line = (QLabel, QPushButton, QToolButton, QLineEdit, QComboBox, QHeaderView)
    areas = (QTextEdit, QPlainTextEdit, QAbstractItemView)
    squeezed = []
    for w in focus.findChildren((*one_line, *areas)):
        if not w.isVisibleTo(top) or w.width() <= 0:
            continue
        if isinstance(w, one_line):
            text = w.text() if hasattr(w, "text") and callable(w.text) else "x"
            if isinstance(w, QLabel) and (not text or w.pixmap() is not None and not w.pixmap().isNull()):
                continue
            # Its own smallest readable height (rich text and small print
            # included), never more than one line of its font.
            hint = w.minimumSizeHint().height()
            need = min(w.fontMetrics().height(), hint) if hint > 0 else w.fontMetrics().height()
        else:
            need = 2 * w.fontMetrics().lineSpacing()
        if w.height() < need:
            label = (getattr(w, "text", lambda: "")() if isinstance(w, one_line) else "") or w.objectName()
            squeezed.append(f"{type(w).__name__} “{str(label)[:30]}” {w.height()}px < {need}px")
    # A button narrower than its label needs shows it cut off, or blank.
    narrow = []
    for b in focus.findChildren((QPushButton, QToolButton)):
        if not b.isVisibleTo(top) or b.width() <= 0 or not (b.text() or "").strip():
            continue
        need = b.minimumSizeHint().width()
        if need > 0 and b.width() + 2 < need:
            narrow.append(f"“{b.text()[:20]}” {b.width()}px < {need}px")
    # Content wider than a scroll area that cannot scroll sideways is cut
    # off at the side (U.3a: the Critique in its own window).
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QScrollArea
    cut = []
    for area in focus.findChildren(QScrollArea):
        page = area.widget()
        if page is None or not area.isVisibleTo(top) or area.viewport().width() <= 0 \
                or area.horizontalScrollBarPolicy() != Qt.ScrollBarPolicy.ScrollBarAlwaysOff:
            continue
        need = page.minimumSizeHint().expandedTo(page.minimumSize()).width()
        if need > area.viewport().width() + 2:
            cut.append(f"{need}px in {area.viewport().width()}px")
    if cut:
        problems.append(f"{len(cut)} scroll area(s) cut off at the side (no sideways "
                        "scrolling): " + "; ".join(cut[:6]))
    if narrow:
        problems.append(f"{len(narrow)} button(s) too narrow for their label: "
                        + "; ".join(narrow[:6]) + (" …" if len(narrow) > 6 else ""))
    if squeezed:
        problems.append(f"{len(squeezed)} widget(s) below a readable height: "
                        + "; ".join(squeezed[:6]) + (" …" if len(squeezed) > 6 else ""))
    return problems


# ── Counts (rule 13) ───────────────────────────────────────────────────

def grouped(title: str) -> bool:
    """Is a menu with this title (or a menu button with this text) one
    closely related group, counted as one entry (decision 11)?"""
    title = (title or "").replace("&&", "&").strip()
    if any(title.startswith(p) for p in GROUPED_MENUS):
        return True
    from src.models import project_kind as pk      # F.15: the same menu in a kind's words
    return not pk.unchanged() and any(title.startswith(pk.say(None, p)) for p in GROUPED_MENUS)


def _menu_items(menu, itemised: bool = False) -> int:
    """Entries in ``menu``. A grouped submenu counts as one, unless
    ``itemised`` (the count before decision 11: every item)."""
    n = 0
    for a in menu.actions():
        if a.isSeparator() or not a.isVisible():
            continue
        sub = a.menu()
        if sub is None:
            n += 1
        elif not itemised and grouped(sub.title()):
            n += 1
        else:
            n += _menu_items(sub, itemised)
    return n


def _button_menu_items(button, itemised: bool = False) -> int:
    if not itemised and grouped(button.text()):
        return 1
    return _menu_items(button.menu(), itemised)


def _tree(menu, indent: str = "") -> List[str]:
    """The menu as lines, each grouped menu marked "= 1" (``--menus``)."""
    lines = []
    for a in menu.actions():
        if a.isSeparator() or not a.isVisible():
            continue
        sub = a.menu()
        text = a.text().replace("&&", "&")
        if sub is None:
            lines.append(f"{indent}{text}")
        elif grouped(sub.title()):
            lines.append(f"{indent}{text} ▸  = 1 ({_menu_items(sub, True)} items)")
        else:
            lines.append(f"{indent}{text} ▸")
            lines.extend(_tree(sub, indent + "    "))
    return lines


def _shown_parts(top) -> Dict[str, Dict[int, Any]]:
    """What ``top`` shows now, by kind, each widget once (by its address)."""
    from PyQt6 import sip
    from PyQt6.QtWidgets import QGroupBox, QPushButton, QTabBar, QTabWidget, QToolBox, QToolButton
    from src.ui.ui_kit import CollapsibleSection

    def vis(w):
        return w.isVisibleTo(top)

    def by_address(ws):
        return {sip.unwrapinstance(w): w for w in ws}
    return {
        "buttons": by_address(b for b in top.findChildren((QPushButton, QToolButton))
                              if vis(b) and (b.text().strip() or not b.icon().isNull())),
        "sections": by_address([s for s in top.findChildren(CollapsibleSection) if vis(s)]
                               + [g for g in top.findChildren(QGroupBox) if vis(g)]),
        "toolboxes": by_address(t for t in top.findChildren(QToolBox) if vis(t)),
        "tab_widgets": by_address(t for t in top.findChildren(QTabWidget) if vis(t)),
        "tab_bars": by_address(b for b in top.findChildren(QTabBar)
                               if vis(b) and not isinstance(b.parent(), QTabWidget)),
    }


# Menu buttons whose menu is filled as it opens: the chat's More ▾ (E.5) and, counted since
# LF.10 so that they cannot grow unseen, Feedback's two and the Planner's (LF.5, LF.7).
FILLED_AS_THEY_OPEN = ("chatMore", "feedbackMore", "feedbackAdd", "plannerMore")


def _read_the_lines_menus(top) -> None:
    """E.3: the menus of Write's line are read from the ribbon's pages when
    they open; read them, so that what they hold is counted."""
    ribbon = getattr(getattr(top, "current_chapter_editor", None), "write_ribbon", None)
    line = getattr(ribbon, "line", None)
    for name in getattr(line, "menus", ()):
        line.fill(name)
        for act in line.menus[name].actions():               # LF.6: Manuscript ▸ is read when it opens
            if act.menu() is not None:
                act.menu().aboutToShow.emit()
    from PyQt6.QtWidgets import QToolButton
    for name in FILLED_AS_THEY_OPEN:
        for more in top.findChildren(QToolButton, name):
            more.menu().aboutToShow.emit()


def count_widget(top) -> Dict[str, int]:
    """Visible buttons, items behind menu buttons, sections and inner tabs.

    D.15: a screen that shows one of several views at a time (the
    Companion's This chapter · Whole book · Tests, ``top.views``) is counted
    across its views: everything any view shows, each once, as when it was
    one scroll. Its row of views counts as its inner tabs."""
    from PyQt6.QtWidgets import QToolButton
    _read_the_lines_menus(top)
    counted = getattr(top, "counted", None)       # D.18: the Chat-alone panel counts its chat
    if counted is not None:
        top = counted
    views = getattr(top, "views", None)
    each = getattr(views, "each_shown", None)
    parts: Dict[str, Dict[int, Any]] = {}
    for _view in (each() if callable(each) else [None]):
        for kind, found in _shown_parts(top).items():
            parts.setdefault(kind, {}).update(found)
    buttons = list(parts.get("buttons", {}).values())
    with_menu = [b for b in buttons if isinstance(b, QToolButton) and b.menu() is not None]
    menu_items = sum(_button_menu_items(b) for b in with_menu)
    itemised = sum(_button_menu_items(b, itemised=True) for b in with_menu)
    toolbox = sum(t.count() for t in parts.get("toolboxes", {}).values())
    tabs = sum(t.count() for t in parts.get("tab_widgets", {}).values())
    tabs += sum(b.count() for b in parts.get("tab_bars", {}).values())
    return {"buttons": len(buttons), "menu_items": menu_items,
            "sections": len(parts.get("sections", {})) + toolbox, "inner_tabs": tabs,
            "menu_items_itemised": itemised}


def _write_menus(top, out: Dict[str, Any]) -> None:
    """The Write screen's menu buttons as trees, for ``--menus``."""
    from PyQt6.QtWidgets import QToolButton
    for b in top.findChildren(QToolButton):
        if b.isVisibleTo(top) and b.menu() is not None:
            head = f"write: {b.text().replace('&&', '&')}"
            out.setdefault("menus", {})[head] = (
                [f"= 1 ({_menu_items(b.menu(), True)} items)"] if grouped(b.text())
                else _tree(b.menu()))


def _write_ribbon(top, out: Dict[str, Any], app) -> None:
    """What each of the ribbon's pages holds (D.13), Home on the line and the
    menus read from the others (E.3), then the line's own buttons (LF.6), each
    beside the whole "write" counts."""
    try:
        from PyQt6.QtWidgets import QPushButton, QToolButton
        from src.ui import write_line, write_ribbon
    except Exception:
        return
    ce = getattr(top, "current_chapter_editor", None)
    ribbon = getattr(ce, "write_ribbon", None)
    if ribbon is None or ribbon.line is None:
        return
    tabs = {}
    for i, tab in enumerate(write_ribbon.TABS):
        if tab in ribbon.line.menus:
            ribbon.line.fill(tab)
        page = ribbon.stack.widget(i)
        btns = [b for b in page.findChildren((QToolButton, QPushButton))
                if not write_line._put_away(b) and (b.text().strip() or not b.icon().isNull())]
        menus = [b for b in btns if isinstance(b, QToolButton) and b.menu() is not None]
        tabs[tab] = {"buttons": len(btns), "menu_items": sum(_button_menu_items(b) for b in menus),
                     "menu_items_itemised": sum(_button_menu_items(b, True) for b in menus),
                     "shown": [b.text().replace("&&", "&") for b in btns]}
    for name, b in ribbon.line.buttons.items():
        if name not in tabs:
            tabs[name] = {"buttons": 1,
                          "menu_items": _button_menu_items(b) if b.menu() is not None else 0,
                          "menu_items_itemised": _button_menu_items(b, True) if b.menu() is not None else 0,
                          "shown": [b.text().replace("&&", "&")]}
    out["write_ribbon"] = tabs


def shown_tabs(win) -> int:
    """The tabs in view on the main window's two lines (E.1). The tab
    widget's own ``count()`` stays 9 when a line is hidden."""
    bars = [win.tab_widget.tabBar(), getattr(getattr(win, "screen_lines", None), "bar", None)]
    return sum(1 for bar in bars if bar is not None and bar.isVisibleTo(win)
               for i in range(bar.count()) if bar.isTabVisible(i))


def list_rows(win) -> int:
    """The screens' rows in the list at the left (E.1; ten since E.2b): the
    rows whose kind (the tree's ``KIND`` role) is "screen"."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QTreeWidget, QTreeWidgetItemIterator
    n = 0
    for tree in win.findChildren(QTreeWidget):
        rows = QTreeWidgetItemIterator(tree)
        while rows.value() is not None:
            item = rows.value()
            n += item.data(0, Qt.ItemDataRole.UserRole) == "screen" and not item.isHidden()
            rows += 1
    return n


def _counts(names: List[str], project, app) -> Dict[str, Any]:
    from PyQt6.QtWidgets import QMenu
    _kind_off()                              # counted as a Novel, whatever was drawn last
    out: Dict[str, Any] = {"screens": {}, "right_click": {}}
    for name in names:
        if name in IMPROVE_SCREENS or name in PACKAGE_SCREENS \
                or name in WINDOW_SCREENS or name in hybrid.COUNTED:   # windows of their own (J.9: Beside)
            try:
                top, focus = _build(name, project)
                _settle(app)
                out["screens"][name] = count_widget(focus)
                top.close()
                _kind_off()                  # a kind's package leaves no kind behind (F.12)
            except Exception as e:
                out["screens"][name] = {"error": str(e)[:200]}
            continue
        if name == "suggestions" or name in HABIT_SCREENS or name in ANALYSIS_SCREENS \
                or name in CHARACTER_SCREENS or name in VOICE_SCREENS or name in SWEEP_SCREENS \
                or name in kind_sweep.SCREENS or name in hybrid.SCREENS \
                or name in scored.SCREENS or name in adapted.SCREENS \
                or name in release_cal.SCREENS or name in canon.SCREENS \
                or name in adaptation.SCREENS or name in script_columns.SCREENS \
                or name in talk_time.SCREENS or name in transcript.SCREENS \
                or name in pacing_map.SCREENS or name in guest_sheet.SCREENS \
                or name in quotes.SCREENS or name in reply.SCREENS \
                or name in variants.SCREENS or name in series_tools.SCREENS \
                or name in readers.SCREENS or name in callbacks_screens.SCREENS \
                or name in tests_tab_screens.SCREENS or name in emotion_screens.SCREENS \
                or name in panel_away_screens.SCREENS or name in online_screens.SCREENS \
                or name in chapters_away_screens.SCREENS \
                or name in job_screens.SCREENS or name in reader_eye_screens.SCREENS \
                or name in relation_screens.SCREENS \
                or name in found_screens.SCREENS \
                or name in feedback_screens.SCREENS \
                or name in planner_screens.SCREENS \
                or name in tuned_screens.SCREENS or name in preview_screens.SCREENS \
                or name in find_screens.SCREENS \
                or name in HOOK_SCREENS:                # G.19: F.6's, drawn, not counted
            continue                                    # not in the 0.2 baseline
        if name in TAB_SCREENS:
            if name == "main_tabs":                     # the baseline's top_level_tabs
                win = _main_tabs(project, placeholders=True)
                out["main_window"] = {"top_level_tabs": shown_tabs(win), "list_rows": list_rows(win)}
                win.close()
            continue
        try:
            if SCREENS[name][0] == "retired":
                out["screens"][name] = {"buttons": 0, "menu_items": 0, "sections": 0,
                                        "inner_tabs": 0, "menu_items_itemised": 0}
                continue
            if SCREENS[name][0] == "panel":
                from src.ui.manuscript_editor import ChapterEditor
                ed = ChapterEditor(project.manuscript.chapters[0], project=project)
                _show_full(ed)
                panel = PANELS[name](ed)
                ed._show_right_panel(panel)
                _settle(app)
                panel.resize(panel.size())
                out["screens"][name] = count_widget(panel)
                ed.close()
            else:
                w = _page(name, project)
                _show_full(w)
                _settle(app)
                out["screens"][name] = count_widget(w)
                if name == "write":
                    _write_menus(w, out)
                    _write_ribbon(w, out, app)
                w.close()
        except Exception as e:
            out["screens"][name] = {"error": str(e)[:200]}
        _settle(app, 2)
    # G.19: a screen that could not be counted is reported, never dropped
    # in silence (it used to leave the counts with nothing said).
    out["count_errors"] = {k: v["error"] for k, v in out["screens"].items() if "error" in v}
    out["asked"] = list(names)
    out["screens"] = {k: v for k, v in out["screens"].items() if "error" not in v}
    if "write" in names:                                # F.1: each kind, beside the baseline
        out["kinds"] = _kind_counts(app)

    # Right-click in the chapter text, without and with a selection.
    try:
        from src.ui.manuscript_editor import ChapterEditor
        ed = ChapterEditor(project.manuscript.chapters[0], project=project)
        _show_full(ed)
        _settle(app)
        captured = []
        original_exec = QMenu.exec
        QMenu.exec = lambda self, *a, **k: captured.append(self)
        try:
            cur = ed.editor.textCursor()
            cur.setPosition(9)
            ed.editor.setTextCursor(cur)
            ed._show_context_menu(ed.editor.cursorRect().center())
            cur.setPosition(0)
            cur.setPosition(40, cur.MoveMode.KeepAnchor)
            ed.editor.setTextCursor(cur)
            ed._show_context_menu(ed.editor.cursorRect().center())
        finally:
            QMenu.exec = original_exec
        if len(captured) == 2:
            out["right_click"] = {"text_no_selection": _menu_items(captured[0]),
                                  "text_selection": _menu_items(captured[1])}
            out["right_click_itemised"] = {
                "text_no_selection": _menu_items(captured[0], itemised=True),
                "text_selection": _menu_items(captured[1], itemised=True)}
            out.setdefault("menus", {}).update({
                "right-click, no selection": _tree(captured[0]),
                "right-click, with a selection": _tree(captured[1])})
        ed.close()
    except Exception as e:
        out["right_click_error"] = str(e)[:200]
    return out


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""S.1 Small changes from the answers of 28 November 2026.

One test (or a few) per item of the brief
(docs/publishing/pieces/109-S.1-small-changes-from-the-answers.md).
"""

import importlib.util
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance()
    from src.ui.styles import get_modern_style
    before = app.styleSheet()
    app.setStyleSheet(get_modern_style())
    yield app
    app.setStyleSheet(before)


@pytest.fixture
def db(tmp_path, monkeypatch):
    import src.ui.training_tool_window as tt
    path = tmp_path / "rephrase_history.db"
    monkeypatch.setattr(tt, "DEFAULT_DB_PATH", path)
    return path


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ── 1. One 🎯 Smart Pick in the corpus library ─────────────────────────

def test_1_one_smart_pick_beside_the_check_buttons(app, db):
    from PyQt6.QtWidgets import QPushButton
    from src.ui.training_tool_window import _CorpusLibraryDialog
    dlg = _CorpusLibraryDialog(db)
    picks = [b for b in dlg.findChildren(QPushButton) if "Smart Pick" in b.text()]
    assert len(picks) == 1 and picks[0] is dlg.smart_pick_btn
    checks = next(b for b in dlg.findChildren(QPushButton) if b.text() == "Uncheck all")
    assert checks.parentWidget() is picks[0].parentWidget()
    dlg.deleteLater()


def test_1_the_library_handler_opens_the_wizards_smart_pick(app, db):
    from PyQt6.QtWidgets import QWidget
    from src.ui.training_tool_window import _CorpusLibraryDialog

    class Wizard(QWidget):
        opened = 0

        def _open_smart_pick(self):
            Wizard.opened += 1

    parent = Wizard()
    dlg = _CorpusLibraryDialog(db, parent=parent)
    dlg.smart_pick_btn.click()
    assert Wizard.opened == 1
    dlg.deleteLater()
    parent.deleteLater()


def test_1_the_baseline_has_one_button_fewer():
    import json
    base = json.loads((ROOT / "docs/publishing/screens_baseline.json").read_text())
    assert base["screens"]["tt_library"]["buttons"] == 10


# ── 2. The download log opens for a download ───────────────────────────

def test_2_a_folded_log_opens_when_a_download_starts_and_stays_folded_if_folded(
        app, monkeypatch):
    from PyQt6.QtWidgets import QPlainTextEdit, QVBoxLayout, QWidget
    from src.ui import fold_log, ui_kit
    monkeypatch.setattr(fold_log, "_screen_is_short", lambda w: True)
    ui_kit._settings().remove("corpus_library/log_open")
    host = QWidget()
    lay = QVBoxLayout(host)
    box = QPlainTextEdit()
    lay.addWidget(box)
    heading = fold_log.fold_log(box)
    assert not box.isVisibleTo(host)                     # folded on a short screen
    heading.download_started()
    assert box.isVisibleTo(host) and heading.text().startswith("▾")
    assert ui_kit._settings().value("corpus_library/log_open") is None   # not remembered
    heading.clicked.emit()                               # the writer folds it during the download
    assert not box.isVisibleTo(host)
    # The progress bars are separate widgets: folding the log leaves them alone.
    host.deleteLater()


def test_2_the_library_opens_its_log_on_download(app, db, monkeypatch):
    from src.ui import fold_log
    from src.ui.training_tool_window import _CorpusLibraryDialog
    monkeypatch.setattr(fold_log, "_screen_is_short", lambda w: True)
    from src.ui import ui_kit
    ui_kit._settings().remove("corpus_library/log_open")
    dlg = _CorpusLibraryDialog(db)
    assert not dlg.log_box.isVisibleTo(dlg)
    monkeypatch.setattr(dlg, "_checked_entries", lambda: [])
    dlg._download_checked()                              # nothing checked: nothing starts
    assert not dlg.log_box.isVisibleTo(dlg)
    dlg.log_heading.download_started()
    assert dlg.log_box.isVisibleTo(dlg)
    src = (ROOT / "src/ui/dataset_curation_window.py").read_text()
    start = src.index("    def _download_checked(self):")
    body = src[start:src.index("\n    def ", start + 10)]
    assert "self.log_heading.download_started()" in body
    dlg.deleteLater()


# ── 3. The Drafts window's Close button ────────────────────────────────

def test_3_the_drafts_close_is_the_ordinary_plain_close(app, tmp_path):
    from PyQt6.QtWidgets import QPushButton
    from src.models.project import Chapter
    from src.ui.revision_dialog import RevisionDialog
    from src.ui.ui_kit import PALETTE
    ch = Chapter(id="c1", number=1, title="One", content="Some words here.")
    dlg = RevisionDialog(ch, tmp_path, "Some words here.")
    close = next(b for b in dlg.findChildren(QPushButton) if b.text() == "Close")
    assert "color: white" not in close.styleSheet()
    assert f"color: {PALETTE['ink']}" in close.styleSheet()
    dlg.deleteLater()


# ── 4. Enter's button drawn plain where a dialog has no main action ────

PLAIN_ENTER = {
    "vs_slide_editor": "↑", "vs_group_editor": "🎤 Record", "vs_slide_preview": "⏮ Prev",
    "vs_group_preview": "⏸ Pause", "vs_voiceover": "📥 Import…", "vs_hops": "+ Add",
    "tt_add_data": "Cancel",
}


@pytest.mark.parametrize("name", sorted(PLAIN_ENTER))
def test_4_enters_button_is_drawn_plain_and_enter_still_presses_it(app, tmp_path, monkeypatch,
                                                                   name):
    monkeypatch.setenv("HOME", str(tmp_path))
    from PyQt6.QtWidgets import QPushButton
    from src.ui.ui_kit import PRIMARY_BUTTON
    hw = _load("harness_windows", "scripts/harness_windows.py")
    w = hw.build(name, None, tmp_path)
    w.resize(1440, 900)
    w.show()
    for _ in range(5):
        app.processEvents()
    default = [b for b in w.findChildren(QPushButton) if b.isDefault()]
    assert [b.text() for b in default] == [PLAIN_ENTER[name]]      # Enter still presses it
    sheet = default[0].styleSheet()
    assert "border: 1px solid" in sheet and not sheet.startswith(PRIMARY_BUTTON)
    w.close()
    w.deleteLater()


# ── 7. "Switch it off" on the next-fix card for every check ────────────

class _Status:
    def __init__(self):
        self._t = ""

    def text(self):
        return self._t

    def setText(self, t):            # noqa: N802 (Qt name)
        self._t = t


def _fake_queue(project, entries):
    from types import SimpleNamespace as NS
    q = NS(cc=NS(project=project, ce=NS(_style_check_actions={})),
           card=NS(status=_Status(), fix=None), entries=list(entries), extra=[],
           report=None, stage="", shown=0)
    q.show = lambda: setattr(q, "shown", q.shown + 1)
    return q


def _row_only_check():
    """A readiness check with no ✓ Checks ▾ switch (its switch is the Checks row)."""
    from src.ai import readiness as rd
    from src.data import check_outcomes as co
    rd._load_checks()
    return next(n for n in sorted(rd.REGISTRY) if not co.kinds_of(n) and n not in co.STAYS_ON)


def test_7_switch_it_off_is_offered_for_a_check_with_only_a_checks_row_switch(tmp_path):
    from types import SimpleNamespace as NS
    from src.data import check_outcomes as co
    from src.data import kind_checks
    from src.ui import check_outcomes_ui as ui
    from tests.test_intentional import _project
    p = _project(tmp_path)
    check = _row_only_check()
    entry = NS(check=check, item=NS(kind=""))
    other = NS(check="spelling_grammar", item=NS(kind=""))
    co.record(p, check, co.NOT_A_PROBLEM, 20)
    co._cache.clear()
    q = _fake_queue(p, [entry, other])
    line = ui.dismissed(q, entry, was_toned=False, stored=True)
    assert f"switch-off:{check}" in line and "bring-back:" in line
    assert kind_checks.is_on(p, check)                    # nothing switched on its own
    ui.on_link(q, f"switch-off:{check}")                  # the writer clicks it
    assert not kind_checks.is_on(p, check)                # the Checks row's box, unticked
    assert [e.check for e in q.entries] == ["spelling_grammar"] and q.shown == 1
    assert "Prose Profile" in q.card.status.text()
    # Switched off already: not offered again.
    assert "switch-off:" not in ui.dismissed(q, entry, was_toned=False, stored=True)


def test_7_spelling_and_overused_words_are_never_offered(tmp_path):
    from types import SimpleNamespace as NS
    from src.data import check_outcomes as co
    from src.ui import check_outcomes_ui as ui
    from tests.test_intentional import _project
    p = _project(tmp_path)
    for check in ("spelling_grammar", "repetition"):
        co.record(p, check, co.NOT_A_PROBLEM, 20)
        co._cache.clear()
        entry = NS(check=check, item=NS(kind=""))
        line = ui.dismissed(_fake_queue(p, [entry]), entry, was_toned=False, stored=True)
        assert "switch-off:" not in line


# ── 8. "Add a video…" on a manuscript's row ────────────────────────────

def _labels(menu):
    return [a.text() for a in menu.actions() if not a.isSeparator()]


def test_8_a_manuscript_row_adds_its_own_video(app, tmp_path, monkeypatch):
    import json
    from tests import test_chapter_video as tcv
    from src.video_studio import chapter_video as cv
    from src.models import project_kind as pk
    monkeypatch.setattr(cv, "_probe", lambda path: 12.5)
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    p = tcv._project(tmp_path)
    w = tcv._editor(app, p)
    fall = p.subprojects[0].id
    kind_file = pk.kind_path(p)
    menu, actions = w.manuscript_tree.manuscript_menu(fall)
    labels = _labels(menu)
    assert labels[labels.index("Kind") + 1] == "▶ Add a video…"
    assert not Path(kind_file).exists()                      # opening the menu writes nothing
    from src.ui.video_studio import chapter_video_ui as ui
    card = ui.pick_and_add(w, p, None, fall, me=w, manuscript=True, title="The Fall",
                           path=str(tcv._video(tmp_path)))
    assert card is not None and not card.chapter_id
    data = json.loads(Path(kind_file).read_text())
    assert data["manuscript_videos"] == {fall: [card.id]}
    assert "project_videos" not in data and "chapter_videos" not in data
    assert "The Fall" in card.description
    menu2, _ = w.manuscript_tree.manuscript_menu(fall)
    sub = next(a.menu() for a in menu2.actions() if a.text() == "▶ Video")
    assert _labels(sub) == ["Open “trailer” in the Studio", "Add another video…"]
    # The main manuscript has none of its own.
    menu3, _ = w.manuscript_tree.manuscript_menu(None)
    assert "▶ Add a video…" in _labels(menu3)
    assert cv.manuscript_cards(p, None) == [] and cv.is_video_card(p, card.id)
    # Saved and reopened, an older app's keys are kept; the Studio card is the main record.
    p.save_project(p.project_path)
    pk.forget(p)
    assert cv.manuscript_cards(p, fall)[0].id == card.id
    w.close()
    w.deleteLater()


def test_8_a_newer_apps_shape_is_never_written_over(tmp_path):
    import json
    from tests import test_chapter_video as tcv
    from src.video_studio import chapter_video as cv
    from src.video_studio.models import Scene, VideoStudio
    from src.models import project_kind as pk
    p = tcv._project(tmp_path)
    Path(pk.kind_path(p)).write_text(json.dumps({"manuscript_videos": ["x"], "other": 1}))
    p.video_studio = VideoStudio()
    s = Scene(name="t")
    p.video_studio.add_scene(s)
    assert cv.record_manuscript(p, s.id, None) is False
    assert json.loads(Path(pk.kind_path(p)).read_text()) == {"manuscript_videos": ["x"],
                                                             "other": 1}


def test_8_the_safety_check_lists_manuscript_videos(tmp_path):
    import json
    from tests import test_chapter_video as tcv
    from src.models import project_kind as pk
    safety = _load("check_project_safety", "scripts/check_project_safety.py")
    p = tcv._project(tmp_path)
    Path(pk.kind_path(p)).write_text(json.dumps({"manuscript_videos": {"main": ["a", "b"]}}))
    line = safety._side_summary("kind", json.loads(Path(pk.kind_path(p)).read_text()))
    assert line == "manuscript_videos (1)"


# ── 5. LanguageTool's comma suggestions are the writer's choice ────────

def test_5_a_comma_only_suggestion_is_not_flagged():
    from src.utils.proofing import comma_choice
    text = "At last he said it was suggested hopefully. word , next. Yes,, no."
    s = text.index("last")
    assert comma_choice(text, s, s + 4, ["last,"])                       # add a comma
    h = text.index(" hopefully")
    assert comma_choice(text, h, h + 10, [", hopefully"])
    sp = text.index(" ,")
    assert not comma_choice(text, sp, sp + 2, [","])                     # a space before a comma
    d = text.index(",,")
    assert not comma_choice(text, d, d + 2, [","])                       # a doubled comma
    assert not comma_choice(text, s, s + 4, [])
    assert not comma_choice(text, s, s + 4, ["lost"])


def test_5_languagetool_drops_its_comma_suggestions(monkeypatch):
    from types import SimpleNamespace as NS
    from src.utils.proofing import LanguageToolEngine
    text = "At last he said so. She dont care."
    matches = [NS(rule_id="COMMA_AFTER", offset=3, error_length=4, message="A comma?",
                  replacements=["last,"]),
               NS(rule_id="DONT", offset=24, error_length=4, message="Apostrophe",
                  replacements=["don't"])]
    eng = LanguageToolEngine()
    eng._tool = NS(check=lambda t: matches)
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: True)
    found = eng.check(text)
    assert [i.rule_id for i in found] == ["DONT"]


def _report(name):
    import json
    return json.loads((ROOT / "docs" / "publishing" / name).read_text())


def test_5_6_the_reports_hold_the_new_figures():
    """The measurements after S.1 (rules and LanguageTool, no model): the
    catches did not fall and the false alarms on clean prose did (before:
    grammar 41 right / 7 wrong, 7 on clean prose; spelling 15 / 7, 8 on
    clean prose; 305 of 409 seeded mistakes caught, 3.56 flags per 1,000
    words on the untouched passages)."""
    scores = _report("check_scores.json")
    assert scores["languagetool"] is True
    seeded = scores["seeded"]
    assert seeded["flags_right"]["grammar"] >= 41 and seeded["flags_wrong"]["grammar"] < 7
    assert seeded["flags_right"]["spelling"] >= 15 and seeded["flags_wrong"]["spelling"] < 7
    assert scores["clean"]["counts"]["grammar"] < 7 and scores["clean"]["counts"]["spelling"] < 8
    found = sum(v["found"] for v in seeded["by_mistake"].values())
    assert found >= 55
    misses = _report("miss_rates.json")
    assert misses["languagetool"] is True and "model" not in misses
    assert misses["rules"]["caught"] >= 305
    assert misses["rules"]["clean_per_1000"] < 3.56


# ── 6. A foreign phrase ────────────────────────────────────────────────

def _spelling_flags(text):
    from src.utils.editor_flags import ErrorType, FlagState, new_checkers
    from src.ui.enhanced_text_editor import CheckMode
    spell, grammar, overuse = new_checkers()
    st = FlagState(spell, None, overuse, None)
    st._spell_mode = CheckMode.ON_DEMAND
    return [e.word for _o, e in st.flags_for_text(text) if e.error_type == ErrorType.SPELLING]


def test_6_three_unknown_words_in_a_row_are_one_foreign_phrase():
    assert _spelling_flags("She was un peu sauvage that night.") == []
    assert _spelling_flags("She said zorp blim quax frub to him.") == []     # longer runs too


def test_6_fewer_in_a_row_or_apart_are_still_flagged():
    assert _spelling_flags("She was un peu wild.") == ["un", "peu"]
    assert _spelling_flags("The wrod, the speling, the tyop.") == ["wrod", "speling", "tyop"]


# ── 9. Each video's own sound in the deck editor's MP4 ─────────────────

class _Done:
    def __init__(self, success, output_path, error=""):
        self.success, self.output_path, self.error = success, output_path, error


def _deck_and_fakes(tmp_path, monkeypatch, voice=True):
    from tests import test_chapter_video as tcv
    from src.video_studio import chapter_video as cv
    from src.video_studio.models import ChapterDeck, VoiceoverSegment
    monkeypatch.setattr(cv, "_probe", lambda path: 12.5)
    p = tcv._project(tmp_path)
    a, _ = cv.add_video(p, tcv._video(tmp_path, "a.mp4"), p.manuscript.chapters[0])
    b, _ = cv.add_video(p, tcv._video(tmp_path, "b.mp4"), p.manuscript.chapters[0])
    deck = ChapterDeck(chapter_id="m1")
    cv.add_missing_segments(deck, [a, b])
    deck.segments[1].transition_in, deck.segments[1].transition_seconds = "fade", 0.5
    if voice:
        take = tmp_path / "take.wav"
        take.write_bytes(b"RIFF")
        deck.voiceovers = [VoiceoverSegment(audio_path=str(take))]
    calls = []

    def stitch(paths, output, durations, transitions, **k):
        calls.append(("stitch", [Path(x).name for x in paths], durations, transitions, k))
        output.write_bytes(b"pictures")
        return _Done(True, output)

    def mix(segments, total, output_path=None, **k):
        calls.append(("mix", total))
        Path(output_path).write_bytes(b"voice")
        return _Done(True, output_path)

    def mux(video, audio, output, **k):
        calls.append(("mux", Path(audio).read_bytes(), k))
        output.write_bytes(Path(video).read_bytes() + Path(audio).read_bytes())
        return _Done(True, output)
    out = tmp_path / "out" / "deck.mp4"
    return p, deck, [a, b], out, calls, dict(stitch=stitch, mix=mix, mux=mux)


def test_9_unticked_makes_the_file_with_the_same_calls_as_before(tmp_path, monkeypatch):
    from src.video_studio import chapter_video as cv
    p, deck, scenes, out, calls, fakes = _deck_and_fakes(tmp_path, monkeypatch)

    def sound(*a, **k):
        raise AssertionError("the own sound is not asked for when unticked")
    ok, msg, _ = cv.render_deck(deck, scenes, out, cv.studio_root(p), **fakes)
    before = list(calls)
    calls.clear()
    ok2, msg2, _ = cv.render_deck(deck, scenes, out, cv.studio_root(p), keep_sound=False,
                                  sound=sound, **fakes)
    assert ok and ok2 and calls == before and msg2 == msg
    assert [c[0] for c in before] == ["stitch", "mix", "mux"]
    assert out.read_bytes() == b"picturesvoice" and "not in it" in msg


def test_9_ticked_keeps_the_sound_under_the_voice_over(tmp_path, monkeypatch):
    from src.video_studio import chapter_video as cv, stitcher
    p, deck, scenes, out, calls, fakes = _deck_and_fakes(tmp_path, monkeypatch)
    asked = {}

    def sound(paths, durations, transitions, output, level=1.0, voice_path=None, has_audio=None):
        asked.update(paths=[Path(x).name for x in paths], durations=durations,
                     transitions=transitions, level=level, voice=Path(voice_path).read_bytes())
        Path(output).write_bytes(b"voice+sound")
        return _Done(True, output)
    ok, msg, _ = cv.render_deck(deck, scenes, out, cv.studio_root(p), keep_sound=True,
                                sound=sound, **fakes)
    assert ok and out.read_bytes() == b"picturesvoice+sound"
    assert asked["level"] == stitcher.UNDER_VOICE and asked["voice"] == b"voice"
    assert asked["durations"] == [12.5, 12.5] and asked["transitions"][1] == ("fade", 0.5)
    assert "own sound is in it, under the voice-over" in msg
    assert sorted(x.name for x in out.parent.iterdir()) == ["deck.mp4"]     # nothing left behind


def test_9_ticked_without_a_voice_over_or_without_sound(tmp_path, monkeypatch):
    from src.video_studio import chapter_video as cv
    p, deck, scenes, out, calls, fakes = _deck_and_fakes(tmp_path, monkeypatch, voice=False)
    levels = []

    def sound(paths, durations, transitions, output, level=1.0, voice_path=None, has_audio=None):
        levels.append((level, voice_path))
        Path(output).write_bytes(b"sound")
        return _Done(True, output)
    ok, msg, _ = cv.render_deck(deck, scenes, out, cv.studio_root(p), keep_sound=True,
                                sound=sound, **fakes)
    assert ok and out.read_bytes() == b"picturessound" and levels == [(1.0, None)]

    def silent(paths, durations, transitions, output, **k):
        return _Done(False, output, "")                  # no video has sound
    calls.clear()
    ok, msg, _ = cv.render_deck(deck, scenes, out, cv.studio_root(p), keep_sound=True,
                                sound=silent, **fakes)
    assert ok and out.read_bytes() == b"pictures" and [c[0] for c in calls] == ["stitch"]


def test_9_the_sound_graph_follows_the_pictures():
    from src.video_studio import stitcher
    graph, out = stitcher.own_sound_filter([True, False, True], [4.0, 3.0, 5.0],
                                           [("cut", 0.0), ("cut", 0.0), ("fade", 0.5)],
                                           level=0.3, voice_input=2)
    assert "[0:a]aformat" in graph and "[1:a]aformat" in graph   # the silent clip is no input
    assert graph.count("[2:a]") == 1 and "[2:a]aformat=sample_rates=44100:channel_layouts=stereo[vo]" in graph
    assert "aevalsrc=0:s=44100:c=stereo:d=3.000[a1]" in graph
    assert "[a0][a1]concat=n=2:v=0:a=1[s1]" in graph and "[s1][a2]acrossfade=d=0.500[s2]" in graph
    assert "volume=0.300[own]" in graph and "[2:a]aformat" in graph and out == "mix"
    no_sound = stitcher.own_sound_track([Path("a.mp4")], [4.0], [("cut", 0.0)],
                                        Path("x.wav"), has_audio=lambda p: False)
    assert not no_sound.success and no_sound.error == ""


def test_9_the_deck_editor_has_the_tick_on_to_start(app, tmp_path):
    from src.ui.video_studio.chapter_deck_editor import ChapterDeckEditorDialog
    from src.video_studio.models import VideoStudio
    dlg = ChapterDeckEditorDialog(VideoStudio(), "c1", "Ch. 1", [], tmp_path, lambda **k: None)
    assert dlg.keep_sound_box.isChecked()
    assert dlg.keep_sound_box.text() == "Keep each video's own sound"
    dlg.close()
    dlg.deleteLater()


# ── 10. A real person's page: no AI Generate picture ───────────────────

@pytest.mark.parametrize("kind,true,hidden", [("journalism", False, True),
                                              ("podcast", True, True),
                                              ("novel", False, False),
                                              ("podcast", False, False)])
def test_10_generate_is_hidden_for_a_real_person_and_upload_stays(app, tmp_path, monkeypatch,
                                                                  kind, true, hidden):
    from PyQt6.QtWidgets import QPushButton
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from tests import test_people_timeline as tpt
    p = tpt._project(tmp_path, kind, true)
    w = tpt._chars(app, p)
    try:
        page = w.current_character_widget
        assert page.generate_btn.isHidden() == hidden
        assert page.image_type_combo.isHidden() == hidden
        upload = next(b for b in page.findChildren(QPushButton) if b.text() == "Upload")
        assert not upload.isHidden()
        if hidden:
            assert "generated picture" in page.person_part.note.text()
    finally:
        w.close()


# ── 12. The lede and the kicker for articles ───────────────────────────

ARTICLE = ("The council voted on Tuesday to close the harbour library. Nobody on the "
           "committee had read the survey. " + "The building has stood since 1904. " * 30
           + "The doors close in March, and the survey is still unread.")


@pytest.mark.parametrize("kind", ["journalism", "editorial_series"])
def test_12_an_article_gets_the_lede_and_kicker_as_measures_only(tmp_path, kind):
    from tests import test_hook_retention as th
    from src.ai import hook_report, hook_retention as hr
    from src.ai.chapter_analysis_agent import ReportSection
    p = th._project(tmp_path, kind, texts=(ARTICLE,))
    assert hook_report.applies(p) and hook_report.for_article(p)
    res = hr.analyze(p, ARTICLE)
    section = ReportSection(report_type=hook_report.KIND, chapter_title="Part 1",
                            chapter_index=0)
    hook_report.fill(section, p, res)
    assert section.major_issues == [] and section.minor_issues == []     # never issues
    assert "### The lede" in section.narrative and "### The kicker" in section.narrative
    assert "Pacing" not in section.narrative and "Between" not in section.narrative
    assert all(f.startswith("Measure: ") for f in section.findings)


def test_12_no_flag_is_an_issue_even_where_the_scan_flags(tmp_path):
    from tests import test_hook_retention as th
    from src.ai import hook_report, hook_retention as hr
    from src.ai.chapter_analysis_agent import ReportSection
    flat = "The building has stood since 1904. " * 40
    p = th._project(tmp_path, "journalism", texts=(flat,))
    res = hr.analyze(p, flat)
    assert "no_hook" in res.flags
    section = ReportSection(report_type=hook_report.KIND, chapter_title="Part 1",
                            chapter_index=0)
    hook_report.fill(section, p, res)
    assert section.major_issues == [] and any("No question" in f for f in section.findings)


def test_12_an_article_asks_no_model_and_a_novel_is_never_offered(tmp_path):
    from tests import test_hook_retention as th
    from src.ai import hook_report
    p = th._project(tmp_path, "journalism", texts=(ARTICLE,))

    class Model:
        def generate_text(self, *a, **k):
            raise AssertionError("no model is asked for an article")
    an = hook_report.HookAnalyzer.__new__(hook_report.HookAnalyzer)
    an.project, an.manuscript = p, p.manuscript
    an._find_chapter = lambda title: p.manuscript.chapters[0]
    section = an.run(ARTICLE, "Part 1", 0, "", "", "", "", Model())
    assert section.major_issues == []
    assert not hook_report.applies(th._project(tmp_path, "novel", texts=(ARTICLE,)))
    from src.models import project_kind as pk
    assert "hook_retention" not in pk.starts_on("journalism", "reports")    # unticked to start


# ── 11. Two right-click submenus count as one group each ───────────────

def test_11_cue_or_speaker_and_source_are_grouped():
    import json
    harness = _load("screen_harness", "scripts/screen_harness.py")
    from src.ui import script_marks_ui, source_links_ui
    assert harness.grouped(script_marks_ui.MENU) and harness.grouped(source_links_ui.MENU)
    kinds = json.loads((ROOT / "docs/publishing/screens_baseline.json").read_text())["kinds"]
    # One fewer with nothing chosen since LF.6: reading the whole part is in Read aloud ▾ alone.
    for kind, (a, b) in {"video_series": (7, 12), "podcast": (7, 12),
                         "editorial_series": (6, 12), "journalism": (6, 12)}.items():
        assert kinds[f"{kind} right-click text_no_selection"]["menu_items"] == a
        assert kinds[f"{kind} right-click text_selection"]["menu_items"] == b


# ── Rule 11: a project from before opens, shows and saves unchanged ────

@pytest.mark.parametrize("kind", ["novel", "video_series", "podcast", "editorial_series",
                                  "journalism"])
def test_a_project_from_before_saves_byte_for_byte(app, tmp_path, monkeypatch, kind):
    from tests import test_chapter_video as tcv
    from src.utils.proofing import LanguageToolEngine
    from src.models import project_kind as pk
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    p = tcv._project(tmp_path, kind)
    folder = Path(p.project_path).parent

    def files():
        return {str(f.relative_to(folder)): f.read_bytes() for f in folder.rglob("*")
                if f.is_file()}
    first = tcv._editor(app, p)        # opened and saved once as before S.1 (word counts set)
    first.close()
    p.save_project(p.project_path)
    before = files()
    w = tcv._editor(app, p)
    for scope in (None, p.subprojects[0].id):
        w.manuscript_tree.manuscript_menu(scope)          # ▶ Add a video… drawn, nothing written
    from src.ui.grader_widget import GraderWidget
    g = GraderWidget()
    g.set_project(p)                                       # Lede & Kicker follows the kind
    g.close()
    w.close()
    p.save_project(p.project_path)
    after = files()
    import re
    stamp = re.compile(rb'"updated_at": "[^"]*"')         # saving stamps the time, as always
    name = Path(p.project_path).name
    assert stamp.sub(b"", after[name]) == stamp.sub(b"", before[name])
    kind_file = Path(pk.kind_path(p)).name
    assert after.get(kind_file) == before.get(kind_file)  # nothing new stored (kind.json)
    assert not any("_video_studio" in f for f in after)


def test_12_the_chats_critique_leaves_lede_and_kicker_out_until_ticked(app, tmp_path):
    from tests import test_hook_retention as th
    from src.ai.analysis_reports import AnalysisKind
    from src.ui import kind_checks_ui
    from src.ui.grader_widget import GraderWidget
    g = GraderWidget()
    try:
        g.set_project(th._project(tmp_path, "journalism", texts=(ARTICLE,)))
        assert AnalysisKind.HOOK not in kind_checks_ui.chat_reports(g)
        g.hook_box.setChecked(True)
        assert AnalysisKind.HOOK in kind_checks_ui.chat_reports(g)
    finally:
        g.close()

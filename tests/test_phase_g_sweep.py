"""G.19, the sweep for phase G and the character tests: each fix, and a
project from before phase G of every kind opening, looking and saving
unchanged. No model is run (fake models only)."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Character, Manuscript, WriterProject  # noqa: E402


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    from src.ai import character_tests as ct
    monkeypatch.setattr(ct, "downloaded_models", lambda: [])
    ct.set_session(None)
    pk.set_current(None)
    yield
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _people_project(tmp_path, kind="novel", true=False):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    pk.set_kind(p, kind)
    if true:
        pk.set_true_story(p, True)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide",
                                     content='"Not now," Mara said. "Later," said Jonah.')]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              want="the boat back", secret="she sank the boat herself"),
                    Character(id="j", name="Jonah", character_type="major",
                              want="the truth", secret="he saw her do it")]
    return p


# ── A secret never reaches a model when the people are real ────────────

def test_a_fictional_secret_goes_to_the_dialogue_help_and_a_real_persons_never(tmp_path):
    from src.ai import dialogue_craft as dc
    novel = _people_project(tmp_path)
    assert not pk.real_people(novel)
    assert "hides: she sank the boat herself" in dc.exchange_context(novel, None, ["Mara", "Jonah"])
    for kind, true in (("journalism", False), ("editorial_series", False), ("podcast", True)):
        real = _people_project(tmp_path, kind, true)
        assert pk.real_people(real)
        said = dc.exchange_context(real, None, ["Mara", "Jonah"])
        assert "wants: the boat back" in said and "sank" not in said and "hides" not in said


def test_a_hybrid_with_a_true_story_manuscript_keeps_every_secret_back(tmp_path):
    from src.ai import dialogue_craft as dc
    p = _people_project(tmp_path)
    p.save_project(p.project_path)
    sp = p.create_subproject("The Inquiry")
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_manuscript_kind(p, sp.id, "journalism")
    assert pk.kind_of(p) == "novel" and not pk.true_story(p)       # the novel is open
    assert pk.real_people(p)                                        # the characters are shared
    assert "sank" not in dc.exchange_context(p, None, ["Mara", "Jonah"])


def test_the_profiles_and_the_lookup_and_the_export_leave_a_real_secret_out(tmp_path):
    from src.ai import canon_index, project_lookup
    from src.export.llm_context_exporter import LLMContextExporter
    novel = _people_project(tmp_path)
    real = _people_project(tmp_path, "journalism")
    mara = real.characters[0]
    assert "sank" in canon_index.format_character_profile(novel.characters[0], project=novel)
    assert "sank" not in canon_index.format_character_profile(mara, project=real)
    pk.set_current(real)
    assert "sank" not in canon_index.format_character_profile(mara)
    assert "sank" not in project_lookup._format_character(mara)
    pk.set_current(novel)
    assert "Secret: she sank" in project_lookup._format_character(novel.characters[0])
    real_md = "\n".join(LLMContextExporter._export_characters(real.characters, real=True))
    novel_md = "\n".join(LLMContextExporter._export_characters(novel.characters))
    assert "sank" not in real_md and "**Secret**: she sank" in novel_md
    assert LLMContextExporter._real_people(real) and not LLMContextExporter._real_people(novel)


# ── The tokenizer fix for Mistral-family models ────────────────────────

def test_a_mistral_model_from_before_transformers_5_loads_with_the_regex_fix(tmp_path, monkeypatch):
    from src.ai import mlx_utils as mu
    folder = tmp_path / "cydonia"
    folder.mkdir()
    (folder / "config.json").write_text(json.dumps({"model_type": "mistral",
                                                    "transformers_version": "4.52.4"}))
    assert mu.mistral_tokenizer_fix(str(folder)) == {"fix_mistral_regex": True}
    (folder / "config.json").write_text(json.dumps({"model_type": "mistral",
                                                    "transformers_version": "5.1.0"}))
    assert mu.mistral_tokenizer_fix(str(folder)) == {}
    (folder / "config.json").write_text(json.dumps({"model_type": "gemma3",
                                                    "transformers_version": "4.50.0"}))
    assert mu.mistral_tokenizer_fix(str(folder)) == {}
    assert mu.mistral_tokenizer_fix(str(tmp_path / "nowhere")) == {}
    (folder / "config.json").write_text(json.dumps({"model_type": "mistral",
                                                    "transformers_version": "4.52.4"}))
    import types
    calls = []
    lm = types.ModuleType("mlx_lm")
    lm.load = lambda model_id, **kw: calls.append(kw) or ("model", "tok")
    monkeypatch.setitem(sys.modules, "mlx_lm", lm)
    monkeypatch.setattr(mu, "guard_torchvision_if_mismatched", lambda: None)
    monkeypatch.setattr(mu, "ensure_torchvision_usable", lambda: None)
    assert mu._load_with_fallback(str(folder)) == ("model", "tok")
    assert calls == [{"tokenizer_config": {"fix_mistral_regex": True}}]


# ── Answers to lists sent to the card are not checks ───────────────────

def test_answers_to_the_scorecards_list_and_the_models_three_are_not_counted(tmp_path):
    from src.data import check_outcomes as co
    from src.data import readiness_state as rs
    p = _people_project(tmp_path)
    p.save_project(p.project_path)
    for key in ("scorecard", "given:0", "given:2", "reader", ""):
        assert not co.is_check(key)
        assert co.record(p, key, co.ACCEPTED) is False
    assert co.is_check("style:passive") and co.is_check("model:contradiction|Cydonia")
    assert co.counts(p) == {}
    assert co.record(p, "style:passive", co.ACCEPTED)
    # What was counted under them before stays stored, unread.
    rs.update(p, lambda data: data.setdefault(co.KEY, {}).update(
        {"scorecard": {"accepted": 3}, "given:1": {"accepted": 1}}))
    assert set(co.counts(p)) == {"style:passive"}
    assert "scorecard" in rs.load(p)[co.KEY]


# ── The Claims report reads a one-word People name ─────────────────────

def test_the_claims_report_finds_an_allegation_by_a_one_word_people_name(tmp_path):
    from src.ai import claims_report
    p = WriterProject(name="Valley", manuscript=Manuscript(title="Valley"))
    p.project_path = str(tmp_path / "valley.writerproj")
    pk.set_kind(p, "journalism")
    p.characters = [Character(id="d", name="Dana Shaw", character_type="major")]
    text = "Shaw accused the clerk of shredding the minutes."
    found = claims_report.claims(p, None, text)
    assert any("allegation" in c["what"] for c in found["open"])


# ── Write ▸ Tests: Interview folds into Character at the narrow widths ─

def test_the_folded_character_menu_holds_the_interview_with_each_character(app, tmp_path,
                                                                         monkeypatch):
    from PyQt6.QtGui import QFont
    from src.ui import interview_chat, tests_tab, write_ribbon
    from src.ui.manuscript_editor import ChapterEditor
    p = _people_project(tmp_path)
    ed = ChapterEditor(p.manuscript.chapters[0], project=p)
    ed.resize(1440, 900)
    ed.show()
    app.processEvents()
    try:
        from src.ui import write_line
        write_line.fall_back(ed.write_ribbon)     # E.3: the row as drawn when the line cannot be
        write_ribbon.show_tab(ed, "Tests", remember=False)
        row = ed.tests_row
        assert not row.folded and row.interview.isVisible()
        font = QFont(app.font())
        font.setPointSizeF(app.font().pointSizeF() * 1.5)
        ed.setFont(font)
        ed.resize(680, 600)
        for _ in range(4):
            app.processEvents()
        assert row.folded and not row.interview.isVisible() and row.character.isVisible()
        entry = row.character.menu().actions()[-1]
        assert entry.text() == tests_tab.INTERVIEW_ENTRY and entry.menu() is row.fold_interview
        opened = []
        monkeypatch.setattr(interview_chat, "open_for", lambda ce, ch: opened.append(ch.name))
        row._fill_interview_menu(row.fold_interview)
        names = [a.text() for a in row.fold_interview.actions()]
        assert sorted(names) == ["Jonah", "Mara"]
        row.fold_interview.actions()[names.index("Mara")].trigger()
        assert opened == ["Mara"]
        assert "Interview" in row.character.toolTip()
    finally:
        ed.close()


def test_a_cards_quote_never_shows_doubled_marks():
    from src.ui import tests_cards
    assert tests_cards.bare_quote('"Not now," she said.') == 'Not now," she said.'
    assert tests_cards.bare_quote("“Later.”") == "Later."
    assert tests_cards.bare_quote("The tide was out.") == "The tide was out."
    html = tests_cards._go({"_id": 1}, "k", "“Later.”")
    assert html.startswith("“Later.” ") and "““" not in html


# ── Words and numbers ──────────────────────────────────────────────────

def test_the_breath_message_says_seconds_at_the_projects_pace(tmp_path):
    from src.data import runtime
    from src.utils import ear_checks
    long = " ".join(["word"] * 30) + "."
    p = _people_project(tmp_path, "podcast")
    p.save_project(p.project_path)
    runtime.set_pace(p, 120)
    found = []
    pk.set_current(None)
    ear_checks._breath(long, [(0, len(long), long)], found.append)
    assert "about 12 seconds" in found[0].message              # 30 words at 150
    pk.set_current(p)
    found = []
    ear_checks._breath(long, [(0, len(long), long)], found.append)
    assert "about 15 seconds" in found[0].message              # at the podcast's 120
    from src.ai import say_aloud
    assert say_aloud.pace(p) == ear_checks.speaking_pace() == 120
    novel = _people_project(tmp_path)
    pk.set_current(novel)
    assert ear_checks.speaking_pace() == 150                   # a Novel: the spoken default


def test_the_hook_reports_times_count_timed_breaks_as_the_map_does(tmp_path):
    from src.ai import hook_retention as hr
    from src.data import script_marks as sm
    p = _people_project(tmp_path, "podcast")
    p.save_project(p.project_path)
    words = " ".join(["talk"] * 150)
    script = (f"HOST: Welcome back.\n[AD BREAK 60s]\nHOST: Who moved the truck? {words}.\n")
    res = hr.analyze(p, script)
    assert res.seconds == sm.seconds_at(p, script)               # the whole, with the break
    at = script.index("Who moved")
    assert res.hook is not None and res.hook.what == "question"
    assert res.hook.seconds == sm.seconds_at(p, script, at)     # after the minute's break
    plain = hr.analyze(p, script.replace("[AD BREAK 60s]\n", ""))
    assert res.seconds - plain.seconds == 60
    novel = _people_project(tmp_path)
    assert hr.timed_breaks(novel, script) == []                  # a Novel: as before


def test_the_length_checks_count_the_breaks_lengths(tmp_path):
    from src.data import runtime
    p = _people_project(tmp_path, "podcast")
    p.save_project(p.project_path)
    m0, note0 = runtime.chapter_note(p, 300, 300)
    m1, note1 = runtime.chapter_note(p, 300, 300, 120)
    assert round(m1 - m0, 2) == 2.0 and "+ 2 min of breaks" in note1
    assert "of breaks" not in note0
    from src.ai.prose_snapshot import _kind_length
    row = _kind_length(p, "HOST: " + " ".join(["talk"] * 150), 151, 90)
    assert "+ 1 min 30 s of breaks" in row.value
    article = _people_project(tmp_path, "journalism")
    assert runtime.chapter_note(article, 300, 300, 120)[0] == 300.0   # words: no breaks


def test_who_speaks_names_each_voice_as_the_package_does(tmp_path):
    from src.data import talk_time as tt
    p = _people_project(tmp_path, "podcast")
    p.characters.append(Character(id="w", name="Walt Ober", character_type="supporting"))
    talks = tt.talk(p, ["HOST: Welcome back.\nWALT: I was there.\nMARA: So was I.\n"])
    assert {t.label for t in talks} == {"HOST", "WALT", "MARA"}
    assert {t.name for t in talks} == {"Host", "Walt Ober", "Mara"}
    assert tt.full_name(p, "") == ""


def test_a_videos_drafting_prompt_names_the_on_screen_cues(tmp_path):
    from src.ai import adaptation
    video = _people_project(tmp_path, "video_series")
    podcast = _people_project(tmp_path, "podcast")
    line = adaptation.form_line(video, None, True)
    assert "[TEXT: …]" in line and "[GFX: …]" in line and "[B-ROLL: …]" in line
    assert "[TEXT" not in adaptation.form_line(podcast, None, True)
    assert adaptation.form_line(podcast, None, True) == adaptation.FORMS["spoken"]


def test_the_proofreader_is_no_longer_asked_for_tense_slips_or_colons():
    from src.ai import proofread as pr
    prompt = pr.build_prompt("She walks. He said: the end.", [])
    assert "tense slip" not in prompt and "a colon where a full stop could go" in prompt
    para = "He said: the boat was gone."
    s = para.index("said:")
    assert pr.colon_to_stop(para, s, s + len("said: the"), "said. The")
    assert not pr.keep(para, s, s + len("said: the"), "said. The", lambda w: True, set())
    assert not pr.colon_to_stop(para, s, s + len("said: the"), "says: the")
    reply = ('"She walks" -> "She walked" | tense slip\n'
             '"teh boat" -> "the boat" | misspelling\n')
    found = pr.parse(reply, ["She walks to teh boat."], lambda w: w != "teh", set())
    assert [c["r"] for c in found[0]] == ["the"] or [c["t"] for c in found[0]] == ["teh"]


def test_a_name_that_opens_a_sentence_is_read_as_a_name():
    from src.ai import callbacks
    names = callbacks.names_in("Calder took the stand. Then she left. The tide was low. "
                               "Mara watched the Harbour Light.")
    assert "Calder" in names and "Harbour Light" in names and "Mara" in names
    assert "Then" not in names and "The" not in names
    # A word the text also has in small letters is not a name.
    assert "Rain" not in callbacks.names_in("Rain fell. The rain kept on.")


def test_the_placeholder_follows_the_manuscripts_word(app, tmp_path):
    from src.ui import kind_words
    from src.ui.manuscript_editor import ChapterEditor
    p = _people_project(tmp_path, "podcast")
    pk.set_current(p)
    kind_words.install_filter()
    ed = ChapterEditor(p.manuscript.chapters[0], project=p)
    try:
        kind_words.relabel(ed)
        assert ed.editor.placeholderText() == "Start writing your episode..."
    finally:
        ed.close()
    novel = _people_project(tmp_path)
    pk.set_current(novel)
    ed = ChapterEditor(novel.manuscript.chapters[0], project=novel)
    try:
        kind_words.relabel(ed)
        assert ed.editor.placeholderText() == "Start writing your chapter..."
    finally:
        ed.close()


# ── Fits (rule 12) ─────────────────────────────────────────────────────

def test_the_packages_manuscript_picker_elides_a_long_novella_name(app, tmp_path):
    from PyQt6.QtWidgets import QComboBox
    from src.ui.submission_package_view import PackageView
    p = _people_project(tmp_path)
    p.save_project(p.project_path)
    p.create_subproject("The Very Long Name of a Novella That Goes On and On and On")
    p._normalize_manuscript_roots()
    view = PackageView()
    view.set_project(p)
    pick = view.scope_pick
    assert pick.sizeAdjustPolicy() == \
        QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
    width = pick.fontMetrics().horizontalAdvance("The Very Long Name of a Novella That Goes")
    assert pick.sizeHint().width() < width
    assert any(pick.itemData(i, 3) and "Goes On and On" in pick.itemData(i, 3)
               for i in range(pick.count()))
    view.deleteLater()


def test_from_the_earlier_books_reports_its_height_at_its_width(app):
    from PyQt6.QtWidgets import QVBoxLayout, QWidget
    from src.ui import callbacks_ui, series_carry_ui, tests_cards
    from src.ui.ui_kit import FitLabel
    host = QWidget()
    lay = QVBoxLayout(host)
    panel = type("P", (), {})()
    label = series_carry_ui.install(panel, lay)
    assert isinstance(label, FitLabel) and not label.hasHeightForWidth()
    assert callbacks_ui._FitLabel is FitLabel and tests_cards._FitLabel is FitLabel
    label.setText(" ".join(["A long line of what each person carried over."] * 12))
    label.show()
    label.resize(200, 20)
    assert label.sizeHint().height() == label.heightForWidth(200) > 40
    host.deleteLater()


# ── Adapted from links when several parts go ──────────────────────────

def test_bulk_cut_and_drop_novella_say_so_and_drop_the_links(app, tmp_path):
    import kind_samples
    from src.data import adapted_from as af
    from src.ui import adapted_from_ui
    from src.ui.bulk_cut_chapters_dialog import BulkCutChaptersDialog
    p = kind_samples.build_hybrid(tmp_path / "hybrid")
    season = p.subprojects[0]
    af.link(p, season.manuscript.chapters[0].id, "c1")
    ids = [season.manuscript.chapters[0].id, season.manuscript.chapters[1].id]
    assert adapted_from_ui.several_note(p, ids).startswith("1 of them is linked by Adapted from")
    assert adapted_from_ui.several_note(p, ids[1:]) == ""
    assert "Adapted from" in adapted_from_ui.html_note(p, ids)
    dlg = BulkCutChaptersDialog(season.manuscript.chapters, project=p)
    dlg._select_all()
    assert "linked by Adapted from" in dlg._summary_label.text()
    dlg.deleteLater()
    plain = BulkCutChaptersDialog(season.manuscript.chapters)          # as before
    plain._select_all()
    assert "Adapted from" not in plain._summary_label.text()
    plain.deleteLater()
    adapted_from_ui.forget_deleted(p, ids[0])
    assert af.all_links(p) == [] or all(ids[0] not in (l.adaptation, l.source)
                                        for l in af.all_links(p))


# ── The harness never drops a screen in silence ────────────────────────

def test_the_harness_reports_a_screen_it_could_not_count():
    import screen_harness as h
    import harness_kind_sweep as ks
    counts = {"screens": {"write": {"buttons": 1, "menu_items": 0, "sections": 0,
                                    "inner_tabs": 0}},
              "count_errors": {"critique": "boom"}, "asked": ["write", "critique", "plot"]}
    baseline = {"screens": {"write": {"buttons": 5, "menu_items": 5, "sections": 5,
                                      "inner_tabs": 5},
                            "critique": {"buttons": 1}, "plot": {"buttons": 1}}}
    lines, ok = h.summarise({"1440x900": {"screens": {}, "counts": counts}}, baseline)
    assert not ok
    assert any("critique: could not be counted: boom" in l for l in lines)
    assert any("plot: in the baseline but not counted" in l for l in lines)
    assert ks.compare({"podcast write": {"error": "no"}}, {}) == [
        "kind podcast write: could not be counted: no"]


def test_the_hybrid_samples_novel_chapter_is_titled_in_a_novels_words(tmp_path):
    import kind_samples
    p = kind_samples.build_hybrid(tmp_path / "h")
    assert p.manuscript.chapters[1].title == kind_samples.HYBRID_NOVEL_TITLE
    assert not p.manuscript.chapters[1].title.startswith("Episode")


# ── A project from before phase G, of every kind ───────────────────────

class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 29, 9, 0, 0)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()
            and "backup_" not in f.name and "companion_state" not in f.name}


G_KEYS = ("manuscript_kinds", "adapted_from", "voice_speaker", "talk_share", "pacing_limit",
          "transcripts", "book_order", "quote_states")


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_from_before_phase_g_opens_looks_and_saves_unchanged(app, tmp_path, kind,
                                                                      monkeypatch):
    """The F.15 sample of each kind (phase F's data only) through every
    read phase G and the sweep added, Write drawn, then saved: every file
    byte for byte, and no phase G key written."""
    import kind_samples
    import src.models.project as model
    from src.ai import claims_report, hook_retention, say_aloud
    from src.data import adapted_from, book_order, release_calendar, talk_time
    from src.data import pacing_map
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = kind_samples.build(kind, folder).project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        text = q.manuscript.chapters[0].content
        release_calendar.rows(q)
        adapted_from.all_links(q)
        book_order.order(q)
        talk_time.talk(q, [text])
        hook_retention.analyze(q, text)
        pacing_map.build(q, text)
        claims_report.claims(q, q.manuscript.chapters[0], text)
        say_aloud.scan(q, text)
        pk.real_people(q)
        ed = ChapterEditor(q.manuscript.chapters[0], project=q)
        ed.show()
        app.processEvents()
        q.save_project(path)
        ed.close()
        pk.set_current(None)
    round_trip()
    before = _files(folder)
    round_trip()
    assert _files(folder) == before
    kind_file = pk.kind_path(WriterProject.load_project(path))
    stored = json.loads(kind_file.read_text()) if kind_file.exists() else {}
    assert not [k for k in G_KEYS if k in stored]

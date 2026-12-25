"""F.15: the sweep for the new kinds.

* The harness draws every main screen for a sample of each kind and finds
  nothing cut off and no novel word left; each kind's counts stay at their
  recorded figures.
* Every path through the app (create, write, check, critique, improve,
  listen, Studio, publish, export) works for each kind, end to end.
* What F.1 to F.14 left for the sweep: long texts in the kind's words
  (the writer's own text kept), the route hidden for the new kinds, the
  voice read from what is said, Link a source… on the next-fix card,
  "Say it as" read aloud and in the package, the package beside a part's
  status, the model's scores in the reports, no fiction figures for an
  article, a script's headings spell-checked, book-wide scans without cues.
* A Novel is unchanged throughout.
"""

import json
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import readiness as rd
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import kind_samples as ks  # noqa: E402

NEW = ks.NEW_KINDS


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    from PyQt6.QtWidgets import QMessageBox                  # every box answers itself
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Cancel))


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


def _harness():
    import screen_harness
    return screen_harness


def _close(app, w):
    from PyQt6.QtCore import QEvent
    from src.ui import background
    w.close()
    w.deleteLater()
    background.wait_all(10000)
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    pk.set_current(p)
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter(p.manuscript.chapters[0].id)
    me.show()
    app.processEvents()
    return me


# ── The harness ────────────────────────────────────────────────────────

def test_every_main_screen_of_each_kind_fits_1024_by_600_with_no_novel_word_left(tmp_path):
    h = _harness()
    import harness_kind_sweep as sweep
    names = list(sweep.SCREENS)
    assert len(names) == 5 * 21 + 3                  # 21 screens per kind (E.8: Preview), 3 tall windows
    #                                                  (five kinds since Z.11: Academic writing)
    report = h.run(names, tmp_path, sizes=[(1024, 600, 1.0)])["1024x600"]
    assert "_error" not in report, report.get("_error")
    for name in names:
        info = report["screens"][name]
        assert "error" not in info, (name, info.get("error"), info.get("trace"))
        assert info["problems"] == [], (name, info["problems"])
        assert (tmp_path / info["image"]).exists()


def test_each_kinds_counts_stay_at_their_recorded_figures_and_a_novel_is_unchanged(tmp_path):
    h = _harness()
    baseline = json.loads(h.BASELINE.read_text())
    # G.19: the hybrid sample is recorded too, each manuscript open in turn.
    hybrid = {"hybrid_novel", "hybrid_podcast", "hybrid_video_series"}
    offer = {"novel_offer"}                             # B.6: a Novel whose Studio offers a series
    assert set(k.split(" ", 1)[0] for k in baseline["kinds"]) == set(NEW) | hybrid | offer
    report = h.run(["write"], tmp_path, sizes=[h.COUNT_AT])[h._tag(*h.COUNT_AT)]
    counts = report["counts"]
    # LF.10: 16 buttons and 25 menu entries on Write, as the writer agreed (LF.6 (a)), are in
    # the baseline, and the menus filled as they open are counted. Nothing may rise.
    assert h.compare_counts(counts, baseline) == []
    assert counts["screens"]["write"] == {**baseline["screens"]["write"],
                                          "menu_items_itemised":
                                              counts["screens"]["write"]["menu_items_itemised"]}
    # A Novel: 6 with nothing chosen (7 until LF.6: reading the whole chapter is in Read
    # aloud ▾ alone), 11 with words chosen.
    assert counts["right_click"] == baseline["right_click"] \
        == {"text_no_selection": 6, "text_selection": 11}
    for kind in NEW:                                    # every main screen of every kind
        for screen in ("write", "plot", "characters", "world", "visuals", "prose_profile",
                       "critique", "video_studio", "publishing", "companion", "planner",
                       "feedback"):
            assert f"{kind} {screen}" in counts["kinds"], (kind, screen)
        # LF.10: the menus filled as they open (More reports ▾, Add ▾, the Planner's More ▾)
        # are counted, each at its recorded figure, so that none can grow unseen.
        for screen in ("companion", "feedback", "planner"):
            now, base = (d["kinds"][f"{kind} {screen}"]["menu_items"] for d in (counts, baseline))
            assert now == base > 0, (kind, screen)
    for kind in hybrid:
        assert f"{kind} write" in counts["kinds"] and f"{kind} companion" in counts["kinds"]
    assert "error" not in counts["kinds"]["novel_offer video_studio"]


def test_a_count_above_a_kinds_figure_is_reported():
    import harness_kind_sweep as sweep
    baseline = {"screens": {"write": {"buttons": 12, "menu_items": 0}},
                "right_click": {"text_selection": 11},
                "kinds": {"journalism attributions": {"buttons": 3, "menu_items": 3}}}
    assert sweep.compare({"podcast write": {"buttons": 12, "menu_items": 0},
                          "journalism attributions": {"buttons": 3, "menu_items": 3}},
                         baseline) == []
    rises = sweep.compare({"podcast write": {"buttons": 13},
                           "journalism attributions": {"buttons": 4},
                           "podcast right-click text_selection": {"menu_items": 12}}, baseline)
    assert len(rises) == 3 and "above the Novel's" in rises[0]


def test_the_word_check_finds_a_novel_word_and_leaves_the_writers_own(app, tmp_path):
    import harness_kind_sweep as sweep
    from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget
    p = ks.build("podcast", tmp_path / "pod")
    top = QWidget()
    lay = QVBoxLayout(top)
    for text in ("Pick a chapter to start", "“The chapter house”", "Low Tide"):
        lay.addWidget(QLabel(text))
    top.setProperty("kinds_project", p)
    top.show()
    found = sweep.left_over(top, top)
    assert len(found) == 1 and "Pick a chapter" in found[0]
    top.close()


# ── Every path, for each kind (9.1's list, again) ──────────────────────

@pytest.mark.parametrize("kind", ks.KINDS)
def test_every_path_works_end_to_end(kind, app, tmp_path):
    from src.data import script_marks
    p = ks.build(kind, tmp_path / kind)                              # create
    assert pk.kind_of(p) == kind
    # write: type into the open chapter, save, reopen
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        cur = ce.editor.textCursor()
        cur.movePosition(cur.MoveOperation.End)
        cur.insertText("\nHOST: One more line, typed today.")
        ce.save_to_model()
    finally:
        _close(app, me)
    p.save_project(p.project_path)
    again = WriterProject.load_project(p.project_path)
    assert "typed today" in again.manuscript.chapters[0].content
    assert pk.kind_of(again) == kind
    # check: the readiness scan, without a model
    report = rd.book_report(again, None, use_cache=False)
    assert report.chapters and rd.verdict(report).title
    # critique: the kind's own reports, without a model
    text = again.manuscript.chapters[0].content
    if kind in ("video_series", "podcast"):
        from src.ai import hook_retention
        assert hook_retention.analyze(again, text, chapter_id="c1").seconds > 0
    if pk.true_story(again):
        from src.ai import claims_report
        found = claims_report.claims(again, again.manuscript.chapters[0], text)
        assert set(found) >= {"open", "sourced", "answered"}
    # listen: what Read Aloud says
    said = script_marks.aloud(again, text)
    if kind in ("video_series", "podcast"):
        assert "[B-ROLL" not in said and "NARRATOR:" not in said and "## " not in said
    else:
        assert said == text                                 # nothing taken out
    # Studio: the chapter's video is a card
    if kind in ("video_series", "podcast"):
        from src.video_studio import chapter_video
        assert chapter_video.cards(again, "c2")
    # publish: the kind's package documents fill in without a model
    from src.ai import media_package as mp
    for doc in mp.DOCS.get(kind, ()):
        assert mp.template(doc, again, None).strip(), doc
    # export: the kind's own export (Publisher Ready's place), and Word
    from src.export import article_export, script_export
    what = script_export.entry(again)
    out = tmp_path / f"{kind}.out"
    if what in (script_export.SCRIPT, script_export.TRANSCRIPT):
        assert script_export.export(again, again.manuscript, str(out) + ".txt", "txt", what)
        body = Path(str(out) + ".txt").read_text(encoding="utf-8")
        assert "Cold open" in body and ("[B-ROLL" in body) == (what == script_export.SCRIPT)
    elif what == script_export.ARTICLE:
        assert article_export.export(again, again.manuscript, str(out) + ".md", "md")
        body = Path(str(out) + ".md").read_text(encoding="utf-8")
        assert "reservoir" in body and ks.PRIVATE[0] not in body and ks.PRIVATE[1] not in body
    elif what == script_export.PAPER:                        # Z.14: Academic writing
        from src.export import paper_export
        assert paper_export.export(again, again.manuscript, str(out) + ".md", "md")
        body = Path(str(out) + ".md").read_text(encoding="utf-8")
        assert "reservoir" in body and not any(x in body for x in ks.PRIVATE)
    else:
        assert what is None                                  # a Novel: Publisher Ready
    from src.export.manuscript_exporter import ManuscriptExporter
    assert ManuscriptExporter(again.manuscript).export_document(str(out) + ".docx", "docx")


# ── Long texts in the kind's words, the writer's kept (F.1's list) ─────

def test_kind_html_swaps_the_apps_words_and_keeps_the_writers(tmp_path):
    from src.ui import kind_html
    novel = WriterProject(name="N", manuscript=Manuscript(title="N"))
    built = ("<p>For this chapter's full reports</p><b>" + kind_html.mine("the chapter house")
             + "</b> Show in chapter")
    assert kind_html.words(built, novel) == kind_html.plain(built)        # a Novel: as built
    assert kind_html.plain(built) == ("<p>For this chapter's full reports</p><b>the chapter "
                                      "house</b> Show in chapter")
    pod = ks.build("podcast", tmp_path / "pod")
    shown = kind_html.words(built, pod)
    assert "this episode's full reports" in shown and "Show in episode" in shown
    assert "the chapter house" in shown and kind_html.OPEN not in shown
    long = "<div>chapter</div>" * 2000                                   # over say's limit
    assert "chapter" not in kind_html.words(long, pod)
    odd = kind_html.mine("a ⟧ b")
    assert kind_html.words(odd, novel) == "a &#10215; b"


def test_a_long_label_marked_as_the_apps_follows_the_kind_and_goes_back(app, tmp_path):
    from PyQt6.QtWidgets import QComboBox, QLabel, QLineEdit, QTabWidget, QVBoxLayout, QWidget
    from src.ui import kind_words
    w = QWidget()
    lay = QVBoxLayout(w)
    text = ("Pick a scope (one chapter, several, or the whole manuscript), choose which "
            "reports to run, and the critique engine does the rest.")
    long_label = kind_words.app_text(QLabel(text))
    plain_long = QLabel(text)                                  # not marked: left alone
    box = kind_words.app_text(QLineEdit())
    box.setPlaceholderText("Byline for this book")
    combo = kind_words.app_text(QComboBox())
    combo.addItems(["This Chapter", "Entire Project"])
    tabs = QTabWidget()
    tabs.addTab(QWidget(), "Manuscript Analysis")
    for x in (long_label, plain_long, box, combo, tabs):
        lay.addWidget(x)
    kind_words.relabel(w)                       # a Novel: nothing happens
    assert long_label.text() == text and tabs.tabText(0) == "Manuscript Analysis"
    p = ks.build("podcast", tmp_path / "pod")
    pk.set_current(p)
    kind_words.relabel(w)
    assert "one episode" in long_label.text() and "whole season" in long_label.text()
    assert plain_long.text() == text
    assert box.placeholderText() == "Byline for this show"
    assert combo.itemText(0) == "This Episode" and tabs.tabText(0) == "Season Analysis"
    pk.set_current(WriterProject(name="N", manuscript=Manuscript(title="N")))
    kind_words.relabel(w)                       # back to a Novel: every original
    assert long_label.text() == text and box.placeholderText() == "Byline for this book"
    assert combo.itemText(0) == "This Chapter" and tabs.tabText(0) == "Manuscript Analysis"
    w.deleteLater()


def test_the_scorecards_words_and_length_columns(tmp_path):
    from src.data import runtime
    pod = ks.build("podcast", tmp_path / "pod")
    art = ks.build("journalism", tmp_path / "news")
    novel = ks.build("novel", tmp_path / "novel")
    assert runtime.header_unit(pod, "chapter_length") == " (min)"
    assert runtime.header_unit(art, "chapter_length") == ""
    assert runtime.header_unit(novel, "manuscript_length") == ""
    assert runtime.header_unit(pod, "pacing") == ""
    total = runtime.total_label(art, 1200, art.manuscript.chapters)
    assert total.startswith("Total: ") and "to read" not in total and "min" in total
    assert runtime.total_label(novel, 1200, novel.manuscript.chapters) == "Total: 1,200"


# ── What the F pieces left for the sweep ───────────────────────────────

@pytest.mark.parametrize("kind", ks.KINDS)
def test_the_route_shows_for_a_novel_only_and_is_kept(kind, app, tmp_path):
    from PyQt6.QtWidgets import QComboBox
    from src.data import publishing_goal as pg
    from src.ui.publishing_route import INTRO, RouteForm
    p = ks.build(kind, tmp_path / kind)
    pg.set_route(p, None, "self")
    form = RouteForm()
    form.set_project(p)
    form.show()
    app.processEvents()
    combos = [c for c in form.findChildren(QComboBox) if c.isVisibleTo(form)]
    if kind == "novel":
        assert len(combos) == 2 and form._intro.text() == INTRO
    else:
        assert combos == [] and "manuscript" not in form._intro.text()
        assert "title page calls it" in form._intro.text()
    assert pg.publishing_goal(p, None).route == "self"                    # kept
    form.deleteLater()


def test_the_voice_is_read_from_what_is_said_in_a_script(tmp_path, monkeypatch):
    from src.ai import writer_voice as wv
    seen = []
    real = wv.analyze_writer_voice
    monkeypatch.setattr(wv, "analyze_writer_voice",
                        lambda text, **k: (seen.append(text), real(text, **k))[1])
    pod = ks.build("podcast", tmp_path / "pod")
    wv.project_voice(pod, pod.manuscript.chapters[0], pod.manuscript.chapters[0].content)
    assert "[B-ROLL" not in seen[-1] and "NARRATOR:" not in seen[-1] and "pier" in seen[-1]
    novel = ks.build("novel", tmp_path / "novel")
    wv.project_voice(novel, novel.manuscript.chapters[0], novel.manuscript.chapters[0].content)
    assert seen[-1] == wv.manuscript_sample(novel, novel.manuscript.chapters[0],
                                            novel.manuscript.chapters[0].content)


def test_say_it_as_is_read_aloud_and_listed_for_a_host(tmp_path):
    from src.ai import media_package as mp
    from src.data import script_marks
    vs = ks.build("video_series", tmp_path / "vs")                    # a true story
    text = "NARRATOR: Walt Ober saw it. Walt told them twice.\n[B-ROLL: the pier]"
    said = script_marks.aloud(vs, text)
    assert "WALT OH-ber saw it" in said and "WALT told" in said and "B-ROLL" not in said
    assert script_marks.for_speech(vs, text).count("Walt") == 2       # the checks: as written
    pod = ks.build("podcast", tmp_path / "pod")                       # not a true story
    assert "Walt Ober" in script_marks.aloud(pod, "NARRATOR: Walt Ober saw it.")
    novel = ks.build("novel", tmp_path / "novel")
    assert script_marks.aloud(novel, text) == text
    pk.set_kind(vs, "podcast")                                       # a true-story podcast
    pk.set_true_story(vs, True)
    vs.manuscript.chapters[0].content = "WALT: I told them twice.\n"
    doc = mp.speakers_doc(mp.part(vs, None))
    assert "How to say the names:\n- Walt Ober: WALT OH-ber" in doc
    assert "OH-ber" not in mp.template("podcast_notes", vs, None)    # not in the show notes


def test_the_status_hover_says_which_package_documents_are_ready(tmp_path):
    from src.data import series_status as ss
    from src.ui import series_columns as sc
    pod = ks.build("podcast", tmp_path / "pod")
    ready, missing = ss.package_ready(pod, "c1")
    assert ready == ["Episode title"] and "Summary" in missing and "Transcript" not in missing
    assert "Podcast package: Episode title ready; not yet: Summary" in sc._package_tip(pod, "c1")
    assert "not started" in sc._package_tip(pod, "c3")
    art = ks.build("journalism", tmp_path / "news")
    assert ss.package_ready(art, "c1") == (["Standfirst", "Pull quotes"], [])
    novel = ks.build("novel", tmp_path / "novel")
    assert ss.package_ready(novel, "c1") == ([], []) and sc._package_tip(novel, "c1") == ""


def test_link_a_source_on_the_next_fix_card_for_a_claim_only(app, tmp_path):
    from types import SimpleNamespace
    from src.ui import claims_ui
    claim = SimpleNamespace(item=SimpleNamespace(kind="claim", text="The sale is worth $40 million",
                                                 start=0, end=0))
    other = SimpleNamespace(item=SimpleNamespace(kind="passive", text="was sold", start=0, end=0))
    assert claims_ui.card_link(None, claim) == " · <a href='claim-link'>Link a source…</a>"
    assert claims_ui.card_link(None, other) == "" and claims_ui.card_link(None, None) == ""
    p = ks.build("journalism", tmp_path / "news")
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        text = ce.editor.toPlainText()
        at = text.index("The sale is worth")
        claim.item.start, claim.item.end = at, at + len(claim.item.text)
        queue = SimpleNamespace(entries=[claim], index=0, cc=SimpleNamespace(ce=ce))
        menu = claims_ui.on_card_link(queue, "claim-link")
        assert menu is not None and ce.editor.textCursor().selectedText() == claim.item.text
        assert any("New source" in a.text() for a in menu.actions())
        menu.close()
        assert claims_ui.on_card_link(queue, "ear-read") is None
    finally:
        _close(app, me)


def test_the_reports_state_how_often_the_model_was_right():
    from src.ai import claims_report, hook_report
    assert "7 of its 27 picks" in claims_report.MODEL_SCORE_LINE and "26%" in \
        claims_report.MODEL_SCORE_LINE
    assert not hook_report.model_meets("hook") and hook_report.model_meets("kept")
    line = hook_report.model_score_line()
    assert "11 times in 15" in line and "73%" in line and "9 in 11" in line and "82%" in line


def test_an_article_shows_no_fiction_figures_and_a_novel_is_unchanged(tmp_path):
    from src.ai import prose_snapshot
    text = ("“We were told it was routine,” said Councillor Ana Shaw. " * 3
            + "The council voted on Tuesday to sell the reservoir to a private operator. " * 20)
    art = ks.build("journalism", tmp_path / "news")
    snap = prose_snapshot.measure(art, text, "Cold Case")
    rows = {r.label: r for r in snap.rows}
    assert "Dialogue" not in rows and rows["In quotation marks"].target == ""
    assert rows["Sentence length"].verdict == "" and rows["Sentence length"].source == \
        prose_snapshot.ARTICLE_NOTE
    assert "Adverbs" in rows and snap.genre_label == "an article (no fiction guide)"
    novel = ks.build("novel", tmp_path / "novel")
    snap = prose_snapshot.measure(novel, text, "Cold Case")
    rows = {r.label: r for r in snap.rows}
    assert rows["Dialogue"].target and rows["Sentence length"].target
    assert "In quotation marks" not in rows


def test_a_scripts_headings_are_spell_checked_and_its_cues_still_are_not(tmp_path):
    from src.data import script_marks as sm
    from src.utils.editor_flags import ErrorType, WritingError
    pod = ks.build("podcast", tmp_path / "pod")
    text = "## Cold opne\n[B-ROLL: the peir at night]\nHOST: Welcom back."
    def err(word, kind=ErrorType.SPELLING):
        at = text.index(word)
        return WritingError(error_type=kind, start=at, end=at + len(word), word=word,
                            reason="", suggestions=[])
    errors = [err("opne"), err("peir"), err("Welcom"), err("Cold opne", ErrorType.STYLE)]
    kept = sm.drop_inside(pod, text, errors)
    assert [e.word for e in kept] == ["opne", "Welcom"]
    novel = ks.build("novel", tmp_path / "novel")
    assert sm.drop_inside(novel, text, errors) is errors


def test_book_wide_scans_read_a_script_without_its_cues(tmp_path):
    pod = ks.build("podcast", tmp_path / "pod")
    book = rd.Book(pod, None)
    raw = book.texts["c1"]
    prose = book.prose("c1")
    assert len(prose) == len(raw) and "B-ROLL" in raw and "B-ROLL" not in prose
    assert "NARRATOR" not in prose and "pier" in prose
    novel = ks.build("novel", tmp_path / "novel")
    nb = rd.Book(novel, None)
    assert nb.prose("c1") == nb.texts["c1"]


# ── A Novel stays exactly as it was (rule 11) ──────────────────────────

def test_a_novel_saved_before_the_sweep_opens_and_saves_byte_for_byte(tmp_path, monkeypatch):
    import shutil
    from datetime import datetime
    from src.models import project as model

    class _Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 20, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", _Frozen)
    folder = tmp_path / "book"
    shutil.copytree(ROOT / "test_project", folder)
    path = folder / "project.json"
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    first = path.read_bytes()
    chapters = {f: f.read_bytes() for f in folder.rglob("revision_*.md")}
    again = WriterProject.load_project(str(path))
    pk.set_current(again)
    from src.ui import kind_html, publishing_route
    assert kind_html.words("<p>this chapter</p>") == "<p>this chapter</p>"
    assert publishing_route.shows_route(again)
    again.save_project(str(path))
    assert path.read_bytes() == first
    assert {f: f.read_bytes() for f in folder.rglob("revision_*.md")} == chapters
    assert not list(folder.glob("*.kind.json")) and not list(folder.glob("*.sources.json"))


def test_a_narrow_rows_short_words_follow_the_kind_too(app, tmp_path):
    from PyQt6.QtWidgets import QPushButton, QVBoxLayout, QWidget
    from src.ui import kind_words
    from src.ui.ui_kit import full_text, short_label
    w = QWidget()
    QVBoxLayout(w)
    b = short_label(QPushButton("📄 New chapter"), "📄 Chapter")
    w.layout().addWidget(b)
    p = ks.build("podcast", tmp_path / "pod")
    pk.set_current(p)
    kind_words.relabel(w)
    assert b.text() == "📄 New episode" and full_text(b) == "📄 New episode"
    from src.ui.ui_kit import _FULL, _SHORT
    assert b.property(_SHORT) == "📄 Episode" and b.property(_FULL) == "📄 New episode"
    pk.set_current(WriterProject(name="N", manuscript=Manuscript(title="N")))
    kind_words.relabel(w)
    assert b.text() == "📄 New chapter" and b.property(_SHORT) == "📄 Chapter"
    w.deleteLater()

"""F.3: minutes beside the words for a script, targets by length, a Novel unchanged."""

import json
import os
import shutil
from datetime import datetime

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import runtime as rt
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

SCRIPT = ("## Cold open\n"
          "NARRATOR: Nobody saw the truck leave the pier that night.\n"
          "[B-ROLL: the pier at night, rain on the boards]\n"
          "WALT: I told them twice. [MUSIC: low drone fades in] Nobody wrote it down.\n"
          "***\n"
          "Note: the bridge was closed, see [the map](http://example.com).\n")
SPOKEN = ("Nobody saw the truck leave the pier that night. I told them twice. Nobody "
          "wrote it down. Note: the bridge was closed, see [the map](http://example.com).")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="novel", text=SCRIPT * 20):
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(tmp_path / "night.writerproj")
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    for n in (1, 2):
        ch = Chapter(id=f"c{n}", number=n, title=f"Cold Case {n}",
                     folder_root=p.manuscript.folder_root)
        ch.content = text
        ch.word_count = len(text.split())
        p.manuscript.chapters.append(ch)
    pk.set_kind(p, kind)
    return p


def _kind_file(p):
    return pk.kind_path(p)


# ── Minutes follow the words and the pace; cues are left out ──────────

def test_cues_headings_speakers_and_breaks_are_not_counted(tmp_path):
    p = _project(tmp_path, "podcast")
    assert rt.spoken_text(p, SCRIPT).split() == SPOKEN.split()
    assert rt.spoken_words(p, SCRIPT) == len(SPOKEN.split())
    # "Note:" is not a known speaker, and a link is not a cue.
    assert "Note:" in rt.spoken_text(p, SCRIPT) and "[the map]" in rt.spoken_text(p, SCRIPT)
    # Host, Co-host, Guest, Narrator and a character's first name are speakers.
    assert rt.spoken_text(p, "Co-host: Hi.\nguest: Hello.\nWalt Hensley: Yes.").split() == \
        ["Hi.", "Hello.", "Yes."]
    assert rt.spoken_words(p, "[AD BREAK]\n[sound: a door]\n[visual]") == 0


def test_minutes_follow_the_words_and_the_pace(tmp_path):
    p = _project(tmp_path, "video_series")
    assert rt.timed(p) and rt.unit(p) == "minutes" and rt.pace(p) == 150
    assert rt.minutes(p, 1500) == 10
    assert rt.fmt_minutes(rt.minutes(p, 1800)) == "about 12 min"
    assert rt.fmt_minutes(rt.minutes(p, 100)) == "under 1 min"
    assert rt.fmt_minutes(rt.minutes(p, 150 * 65)) == "about 1 h 5 min"
    assert rt.seconds(p, 375) == 150
    rt.set_pace(p, 125)
    assert rt.pace(p) == 125 and rt.minutes(p, 1500) == 12
    # The bar's line: the ordinary word count, the spoken minutes.
    words = len(SCRIPT.split())
    line = rt.words_label(p, words, SCRIPT * 100)
    assert line.startswith(f"Words: {words} · ")
    assert line == f"Words: {words} · " + rt.fmt_minutes(len(SPOKEN.split()) * 100 / 125)
    # Back to 150 removes the stored pace.
    rt.set_pace(p, 150)
    assert "pace" not in json.loads(_kind_file(p).read_text())


def test_editorial_and_journalism_keep_words_with_reading_time(tmp_path):
    for kind in ("editorial_series", "journalism"):
        p = _project(tmp_path, kind)
        assert rt.read(p) and not rt.timed(p) and rt.unit(p) == "words"
        assert rt.words_label(p, 920, "w " * 920) == "Words: 920 · about 4 min to read"
        assert rt.timed_words(p, SCRIPT) == len(SCRIPT.split())     # every word is read


# ── A target saves, reopens and shows progress ────────────────────────

def test_a_target_in_minutes_saves_reopens_and_shows_progress(tmp_path):
    from src.ai import readiness as rd
    p = _project(tmp_path, "podcast", text="word " * 1500)
    p.save_project(p.project_path)
    assert not _kind_file(p).exists()                 # nothing stored until the writer sets it
    rt.set_target(p, rt.CHAPTER, 18, 25)
    rt.set_target(p, rt.MANUSCRIPT, None, 30)
    q = WriterProject.load_project(p.project_path)
    assert rt.target(q, rt.CHAPTER) == (18, 25) and rt.target(q, rt.MANUSCRIPT) == (None, 30)
    assert rt.fmt_target(q, (None, 30)) == "up to 30 min"
    assert rt.words_label(q, 1500, "word " * 1500) == "Words: 1500 · about 10 min · target 18–25 min"
    stored = json.loads(_kind_file(q).read_text())
    assert stored["format_version"] == 1 and stored["targets"]["minutes"]["chapter"] == [18, 25]
    # The readiness (Critique) and goal (Publishing) screens show it beside the length.
    book = rd.book_report(q)
    ch = book.chapters[0].results["chapter_length"]
    assert ch.status == rd.Status.INFO and ch.measure == 10
    assert "8 min short of your target of 18–25 min for each episode" in ch.message
    assert "chapters commonly run" not in ch.message               # no novel figure
    ms = book.book_results["manuscript_length"]
    assert ms.status == rd.Status.INFO and "within your target of up to 30 min" in ms.message
    assert "chapter_length" not in book.counted and "manuscript_length" not in book.counted
    assert "for each season" in rt.length_note(q, None)
    # A changed target reaches the check (its key follows the target).
    rt.set_target(q, rt.CHAPTER, 8, 9)
    ch = rd.book_report(q).chapters[0].results["chapter_length"]
    assert "1 min over your target of 8–9 min" in ch.message


def test_a_word_target_for_journalism_and_both_units_kept_across_a_kind_change(tmp_path):
    p = _project(tmp_path, "podcast")
    rt.set_target(p, rt.CHAPTER, 18, 25)
    pk.set_kind(p, "journalism")
    assert rt.target(p, rt.CHAPTER) is None           # minutes mean nothing in words
    rt.set_target(p, rt.CHAPTER, 800, 1200)
    m, msg = rt.chapter_note(p, 1300, 1300)
    assert m == 1300 and "100 words over your target of 800–1,200 words for each article" in msg
    pk.set_kind(p, "podcast")
    assert rt.target(p, rt.CHAPTER) == (18, 25)       # nothing lost
    pk.set_kind(p, pk.NOVEL)
    assert rt.target(p, rt.CHAPTER) is None and rt.words_label(p, 5, "a b c d e") == "Words: 5"
    pk.set_kind(p, "journalism")
    assert rt.target(p, rt.CHAPTER) == (800, 1200)


def test_the_length_row_sets_pace_and_targets(app, tmp_path):
    from src.ui.prose_profile_widget import ProseProfileWidget
    p = _project(tmp_path, "podcast")
    w = ProseProfileWidget()
    w.resize(1000, 700)
    w.set_project(p)
    w.show()
    app.processEvents()
    row = w.length_row
    assert row.isVisible() and not row.panel.isVisible()
    assert row.summary_label.text() == ("Pace 150 words a minute · Each episode no target · "
                                        "Each season no target")
    assert row.project_label.text().startswith("This show: 2 episodes, ")
    seen = []
    w.length_changed.connect(lambda: seen.append(1))
    row.toggle()
    assert row.panel.isVisible() and row.pace_box.isVisible()
    row.pace_box.setValue(160)
    name, low, high, unit = row.rows[rt.CHAPTER]
    assert name.text() == "Each episode" and unit.text() == "min"
    low.setValue(18)
    high.setValue(25)
    assert rt.pace(p) == 160 and rt.target(p, rt.CHAPTER) == (18, 25) and seen
    assert "Each episode 18–25 min" in row.summary_label.text()
    row.reset()
    assert rt.pace(p) == 150 and rt.target(p, rt.CHAPTER) is None
    # Journalism: words, no pace.
    pk.set_kind(p, "journalism")
    row.set_project(p)
    assert not row.pace_box.isVisible() and row.rows[rt.CHAPTER][3].text() == "words"
    assert row.summary_label.text().startswith("Reading time at 230 words a minute")
    w.close()


def test_the_write_screen_shows_minutes_where_the_word_count_is(app, tmp_path):
    from src.ui.manuscript_editor import ManuscriptEditor
    from src.ui import runtime_ui
    p = _project(tmp_path, "podcast", text="word " * 1500)
    rt.set_target(p, rt.CHAPTER, 18, 25)
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter("c1")
    me.show()
    app.processEvents()
    try:
        ce = me.current_chapter_editor
        ce._update_word_count()
        assert ce.word_count_label.text() == "Words: 1500 · about 10 min · target 18–25 min"
        me._update_total_word_count()
        assert me.total_word_count_label.text() == "Total: 3,000 · about 20 min"
        # The tree's hover on the manuscript and on a chapter.
        tree = me.manuscript_tree
        tree.rebuild()
        top = tree.topLevelItem(0)
        assert "3,000 words, about 20 min" in top.toolTip(0)
        assert "1,500 words, about 10 min" in top.child(0).toolTip(0)
        # Back to a Novel: exactly the old lines.
        pk.set_kind(p, pk.NOVEL)
        runtime_ui.refresh(type("W", (), {"manuscript_editor": me})())
        assert ce.word_count_label.text() == "Words: 1500"
        assert me.total_word_count_label.text() == "Total: 3,000"
        assert "min" not in tree.topLevelItem(0).toolTip(0)
    finally:
        me.close()
        me.deleteLater()
        from src.ui import background
        background.wait_all(10000)
        app.processEvents()


def test_the_prose_profile_this_chapter_length_is_beside_the_target(tmp_path):
    from src.ai import prose_snapshot
    p = _project(tmp_path, "video_series", text="Word after word, the pier. " * 300)
    snap = prose_snapshot.measure(p, p.manuscript.chapters[0].content)
    row = [r for r in snap.rows if r.label == "Length"][0]
    assert row.value == "1,500 words, about 10 min" and row.target == ""
    rt.set_target(p, rt.CHAPTER, 12, 15)
    snap = prose_snapshot.measure(p, p.manuscript.chapters[0].content)
    row = [r for r in snap.rows if r.label == "Length"][0]
    assert row.target == "12–15 min" and row.verdict == "below"


# ── A Novel shows no minutes and its goals are unchanged ──────────────

def test_a_novel_shows_no_minutes_and_keeps_its_length_and_keys(app, tmp_path):
    from src.ai import readiness as rd
    from src.data import publishing_goal as pg
    p = _project(tmp_path, text="Nobody saw the truck leave the pier that night. " * 60)
    assert not rt.applies(p) and rt.fingerprint(p) == ""
    assert rt.words_label(p, 540, "x") == "Words: 540"
    assert rt.total_label(p, 1080, p.manuscript.chapters) == "Total: 1,080"
    assert rt.tree_part(p, p.manuscript.chapters) == ""
    assert rt.chapter_part(p, p.manuscript.chapters, "c1") == ""
    assert rt.length_note(p, None) == pg.publishing_goal(p, None).length_note
    assert rt.target(p, rt.CHAPTER) is None
    book = rd.book_report(p)
    ch = book.chapters[0].results["chapter_length"]
    assert ch.measure == 540 and "chapters commonly run" in ch.message
    assert "Typical for" in book.book_results["manuscript_length"].message
    # The book key is the one written before F.3 (no depends for a Novel).
    from src.ai.readiness_checks.structure import _book_depends, _length_depends
    from src.ai import genre_baseline
    ctx = rd.CheckContext(p, None, p.manuscript.chapters[0], "x", is_opening=True,
                          route="agent", genre="")
    assert _length_depends(ctx) == genre_baseline.depends(ctx) and _book_depends(ctx) == ""
    # The Prose Profile has no Length row for a Novel.
    from src.ui.prose_profile_widget import ProseProfileWidget
    w = ProseProfileWidget()
    w.set_project(p)
    w.show()
    app.processEvents()
    assert not w.length_row.isVisible()
    w.close()
    assert not _kind_file(p).exists()


def test_a_novel_from_before_opens_shows_and_saves_unchanged(app, tmp_path, monkeypatch):
    """Rule 11: the format-1 project, opened, shown on every F.3 screen, saved."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from test_project_compat import _v1_project_dir
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 27, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        p = WriterProject.load_project(str(path))
        p.save_project(str(path))                      # the format upgrade, as before
        first = path.read_bytes()
        chapters = {f: f.read_bytes() for f in d.rglob("*.md")}
        p = WriterProject.load_project(str(path))
        from src.ui.prose_profile_widget import ProseProfileWidget
        w = ProseProfileWidget()
        w.set_project(p)
        w.length_row.toggle()
        assert not w.length_row.isVisible()
        w.close()
        from src.ui import publishing_route
        form = publishing_route.RouteForm()
        form.set_project(p)
        form.close()
        assert rt.words_label(p, 4, "Old prose of chapter") == "Words: 4"
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in d.rglob("*.md")} == chapters
        assert not pk.kind_path(p).exists()            # opening and showing wrote nothing
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_the_file_keeps_other_keys_and_a_newer_one_is_never_written(tmp_path):
    p = _project(tmp_path, "podcast")
    path = _kind_file(p)
    path.write_text(json.dumps({"format_version": 1, "series": {"c1": "planned"}}))
    rt.set_target(p, rt.CHAPTER, 10, 14)
    data = json.loads(path.read_text())
    assert data["series"] == {"c1": "planned"} and data["targets"]["minutes"]["chapter"] == [10, 14]
    path.write_text(json.dumps({"format_version": 2, "pace": 170}))
    assert rt.pace(p) == 170                           # read
    assert not rt.set_pace(p, 140)                     # never written
    assert json.loads(path.read_text()) == {"format_version": 2, "pace": 170}
    # Reset with nothing stored writes nothing.
    q = _project(tmp_path / "q" if (tmp_path / "q").mkdir() is None else tmp_path, "podcast")
    assert not rt.reset(q) and not _kind_file(q).exists()

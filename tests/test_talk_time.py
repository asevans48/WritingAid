"""G.6: talk time and breaks.

Each speaker's minutes and share in a Podcast (or a Video series with two
or more speakers), in the part and across its manuscript
(``src/data/talk_time.py``, the window in ``src/ui/talk_time_ui.py``), and
breaks that take a length (``[AD BREAK 60s]``, ``[AD BREAK: sponsor,
1:30]``, ``[BREAK: …]``) through F.4's one parser. No model anywhere.
"""

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat

from src.ai import format_voice as fv
from src.ai import media_package as mp
from src.data import runtime
from src.data import safe_store
from src.data import script_columns as sc
from src.data import script_marks as sm
from src.data import submission_store as store
from src.data import talk_time as tt
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

SCRIPT = ("Cold open words before anyone is named here.\n"
          "## Cold open\n"
          "HOST: Welcome back to the show. Tonight we go to the pier.\n"
          "It was a cold night and nobody saw the truck.\n"
          "[MUSIC: low drone]\n"
          "WALT: I told them twice. [SOUND: a door] Nobody wrote it down.\n"
          "[AD BREAK]\n"
          "## The call\n"
          "Host: The call log tells a different story.\n"
          "GUEST: It does. I read it myself.\n")
TIMED = ("## Cold open\n"
         "HOST: Welcome back to the show. Tonight we go to the pier.\n"
         "[AD BREAK 60s]\n"
         "WALT: I told them twice. Nobody wrote it down.\n"
         "[AD BREAK: sponsor, 1:30]\n"
         "## The call\n"
         "HOST: The call log tells a different story.\n"
         "[BREAK: interval, 30 s]\n"
         "[BREAK]\n"
         "WALT: It does.\n")
SECOND = ("HOST: Episode two starts here with a long opening from the host alone.\n"
          "WALT: Short.\n")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    safe_store._reset_for_tests()
    pk.set_current(None)
    yield
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="podcast", text=SCRIPT, second=SECOND):
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(tmp_path / "Night Shift.writerproj")
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    for n, t, body in ((1, "Cold Case", text), (2, "The Pier", second)):
        ch = Chapter(id=f"c{n}", number=n, title=t, folder_root=p.manuscript.folder_root)
        ch.content = body
        ch.word_count = len(body.split())
        p.manuscript.chapters.append(ch)
    pk.set_kind(p, kind)
    return p


def _editor(app, p, cid="c1"):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter(cid)
    me.show()
    app.processEvents()
    return me


def _close(app, me):
    from PyQt6.QtCore import QEvent
    from src.ui import background
    ce = getattr(me, "current_chapter_editor", None)
    for name in ("_who_speaks", "_two_columns"):
        dlg = getattr(ce, name, None)
        try:
            if dlg is not None:
                dlg.close()
        except RuntimeError:
            pass
    me.close()
    me.deleteLater()
    background.wait_all(10000)
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


_MENUS: list = []


def _cue_menu(ce):
    from PyQt6.QtWidgets import QMenu
    from src.ui import script_marks_ui as smu
    menu = QMenu()
    _MENUS[:] = [menu]                            # kept while the test reads it
    return smu.fill(ce, menu, None)


def _old_seconds(p, text, end):
    """F.3's formula, before G.6: the spoken words before ``end`` at the pace."""
    return runtime.seconds(p, runtime.spoken_words(p, text[:end]))


# ── Talk time ──────────────────────────────────────────────────────────

def test_the_speakers_minutes_add_up_to_the_parts_spoken_minutes(tmp_path):
    p = _project(tmp_path)
    talks = tt.talk(p, [SCRIPT])
    assert [t.name for t in talks][-1] == tt.NOT_LABELLED == "Not labelled"
    assert {t.label for t in talks} == {"HOST", "WALT", "GUEST", ""}
    spoken = runtime.spoken_words(p, SCRIPT)
    assert sum(t.words for t in talks) == spoken
    assert sum(runtime.minutes(p, t.words) for t in talks) == pytest.approx(
        runtime.minutes(p, spoken))
    assert abs(sum(t.seconds for t in talks) - runtime.seconds(p, spoken)) <= len(talks)
    assert sum(t.share for t in talks) == pytest.approx(1.0)
    # "Host:" and "HOST:" are one speaker; the line after a label is theirs.
    host = next(t for t in talks if t.label == "HOST")
    assert host.words == len("Welcome back to the show. Tonight we go to the pier. It was a cold "
                             "night and nobody saw the truck. The call log tells a different "
                             "story.".split())
    assert next(t for t in talks if not t.label).words == 8
    # The same split G.13 reads a speaker's voice from.
    for t in talks:
        if t.label:
            assert t.words == sm.spoken_words(p, fv.speaker_lines(p, SCRIPT, t.label))
    # Across the season: both episodes added up; most first.
    both = tt.talk(p, [SCRIPT, SECOND])
    assert sum(t.words for t in both) == spoken + runtime.spoken_words(p, SECOND)
    assert both[0].label == "HOST"


def test_unlabelled_text_is_not_labelled_and_a_novel_has_none(tmp_path):
    p = _project(tmp_path, text="Just some words, nobody named.\n")
    assert [(t.name, t.percent) for t in tt.talk(p, ["Just some words, nobody named.\n"])] == \
        [("Not labelled", 100)]
    novel = _project(tmp_path, "novel")
    assert tt.talk(novel, [SCRIPT]) == [] and not tt.offered(novel, [SCRIPT])
    for kind in ("journalism", "editorial_series"):
        assert not tt.offered(_project(tmp_path, kind), [SCRIPT])


def test_offered_for_a_podcast_and_a_video_with_two_speakers(tmp_path):
    assert tt.offered(_project(tmp_path), [])
    video = _project(tmp_path, "video_series")
    assert tt.offered(video, [SCRIPT])
    assert not tt.offered(video, ["NARRATOR: Only one voice here.\nAnd more of it.\n"])


def test_the_share_note_is_off_to_start_and_stored_only_when_set(tmp_path):
    p = _project(tmp_path)
    p.save_project(p.project_path)
    talks = tt.talk(p, [SECOND])
    assert tt.share(p) is None and tt.share_note(p, talks) == ""
    assert not tt.set_share(p, None)                           # off: nothing written
    assert not pk.kind_path(p).exists()
    assert tt.set_share(p, 60)
    assert json.loads(pk.kind_path(p).read_text())["talk_share"] == 60
    note = tt.share_note(p, talks, "in this episode")
    assert note.startswith("A note: Host has ") and "over the 60% you set" in note   # G.19: the package's name
    both = tt.share_notes(p, [(talks, "in this episode"), (talks, "across the season")])
    assert both.count("Host has") == 1 and " in this episode and " in both
    assert tt.set_share(p, None)
    assert "talk_share" not in json.loads(pk.kind_path(p).read_text())
    assert tt.share_note(p, talks) == ""


# ── Breaks ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("written, seconds", [
    ("60s", 60), ("90 seconds", 90), ("1:30", 90), ("2 min", 120), ("1 min 30 s", 90),
    ("1m30s", 90), ("45 sec", 45), ("sponsor", 0), ("10", 0), ("", 0)])
def test_a_breaks_length_is_read_as_written(written, seconds):
    assert sm.parse_length(written) == seconds


def test_a_break_takes_a_length_and_counts_beside_the_minutes(tmp_path):
    p = _project(tmp_path, text=TIMED)
    brk = sm.breaks(p, TIMED)
    assert [(c.kind, c.what, c.length) for c in brk] == [
        ("AD BREAK", "", 60), ("AD BREAK", "sponsor", 90), ("BREAK", "interval", 30),
        ("BREAK", "", 0)]
    assert sm.break_seconds(p, TIMED) == 180
    # The spoken minutes are the same; the breaks are beside them.
    spoken = runtime.spoken_words(p, TIMED)
    assert spoken == len(sm.spoken_text(p, TIMED).split())
    assert "60s" not in sm.spoken_text(p, TIMED) and "sponsor" not in sm.spoken_text(p, TIMED)
    words = len(TIMED.split())
    assert runtime.words_label(p, words, TIMED) == \
        f"Words: {words} · under 1 min + 3 min of breaks"
    assert runtime.chapter_part(p, p.manuscript.chapters, "c1").endswith(
        "under 1 min + 3 min of breaks")
    # Every later time moves on by the breaks before it.
    cues = sm.cue_list(p, TIMED)
    second = cues[1]
    assert second.seconds == _old_seconds(p, TIMED, second.start) + 60
    assert cues[2].seconds == _old_seconds(p, TIMED, cues[2].start) + 150
    heads = mp.sections(p, TIMED)
    assert heads[-1][0] == _old_seconds(p, TIMED, TIMED.index("## The call")) + 150
    rows = sc.rows(p, TIMED)
    last = rows[-1]                     # starts at the two breaks: after the first two
    assert last.seconds == _old_seconds(p, TIMED, last.start) + 150
    # The package: the length line, the sound sheet, the show notes' timestamps.
    part = mp.part(p, store.chapter_scope("c1"))
    assert "+ 3 min of breaks" in mp.runtime_line(part)
    sheet = mp.template("podcast_sounds", p, store.chapter_scope("c1"))
    assert "Ad break (2)" in sheet and "Break (2)" in sheet
    assert f"☐ {second.time}  sponsor (1 min 30 s)" in sheet
    assert f"☐ {cues[0].time}  1 min" in sheet
    notes = mp.template("podcast_notes", p, store.chapter_scope("c1"))
    assert f"{cues[1].time} Ad break: sponsor (1 min 30 s)" in notes
    assert f"{cues[2].time} Break: interval (30 s)" in notes
    assert "% of the talk" not in notes                          # published: no talk time
    # A whole season: each episode starts after the one before, breaks and all.
    season = mp.computed_timestamps(mp.part(p, store.scope_key(None)))
    assert season[1][0] == runtime.seconds(p, spoken) + 180


def test_a_script_from_before_has_the_same_minutes(tmp_path):
    p = _project(tmp_path)
    words = len(SCRIPT.split())
    tw = runtime.timed_words(p, SCRIPT)
    assert sm.break_seconds(p, SCRIPT) == 0
    assert runtime.words_label(p, words, SCRIPT) == \
        f"Words: {words} · {runtime.time_part(p, words, tw)}"
    assert " of breaks" not in runtime.chapter_part(p, p.manuscript.chapters, "c1")
    for c in sm.cue_list(p, SCRIPT):
        assert c.seconds == _old_seconds(p, SCRIPT, c.start) and c.length == 0
    assert [s for s, _h in mp.sections(p, SCRIPT)][1:] == [
        _old_seconds(p, SCRIPT, m.start()) for m in sm.HEADING_RE.finditer(SCRIPT)]
    assert mp.seconds_of(p, SCRIPT) == runtime.seconds(p, runtime.spoken_words(p, SCRIPT))
    for r in sc.rows(p, SCRIPT):
        if r.said:
            assert r.seconds == runtime.seconds(p, runtime.spoken_words(
                p, SCRIPT[:SCRIPT.index(r.said.split()[0], r.start)]))
    assert "of breaks" not in mp.runtime_line(mp.part(p, store.chapter_scope("c1")))
    assert "[AD BREAK]" in SCRIPT and sm.cue_list_text(p, SCRIPT).count("Ad break") == 1
    # A bracket that is not a cue stays prose, as before.
    odd = "HOST: see [AD BREAK sponsor] and [MUSIC 30s] here.\n"
    assert sm.spoken_text(p, odd).split() == "see [AD BREAK sponsor] and [MUSIC 30s] here.".split()


def test_the_speakers_document_has_each_voices_talk_time(tmp_path):
    p = _project(tmp_path)
    doc = mp.template("podcast_speakers", p, store.chapter_scope("c1"))
    host = next(t for t in tt.talk(p, [SCRIPT]) if t.label == "HOST")
    line = next(x for x in doc.splitlines() if x.startswith("- Host: 2 lines, first heard at"))
    assert line.split(". ")[0].endswith(f", speaks for {host.time} ({host.percent}% of the talk)")
    assert "- Not labelled: " in doc
    assert "A note:" not in doc
    tt.set_share(p, 40)
    assert "A note: Host has" in mp.template("podcast_speakers", p, store.chapter_scope("c1"))   # G.19
    whole = mp.template("podcast_speakers", p, store.scope_key(None))
    both = next(t for t in tt.talk(p, [SCRIPT, SECOND]) if t.label == "HOST")
    assert f"{both.time} ({both.percent}% of the talk)" in whole
    assert "podcast_speakers" in mp.FACTS                        # never drafted by a model


# ── On screen ──────────────────────────────────────────────────────────

def test_the_menu_offers_who_speaks_and_the_break_cue(app, tmp_path):
    from src.ui import script_marks_ui as smu
    from src.ui import talk_time_ui as ui
    p = _project(tmp_path)
    pk.set_current(p)
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        texts = [a.text().strip() for a in _cue_menu(ce).actions() if not a.isSeparator()]
        assert texts[1:8] == ["Visual", "B-roll", "Music", "Sound", "Ad break", "Note", "Break"]
        assert texts.index("Speaker") < texts.index(ui.ENTRY) < len(texts) - 1
        assert texts[-1].startswith("Cue list (")
        from PyQt6.QtGui import QTextCursor
        cur = ce.editor.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.End)
        ce.editor.setTextCursor(cur)
        assert smu.insert_cue(ce, "BREAK")
        ce.editor.insertPlainText("interval, 30s")
        assert ce.editor.toPlainText().rstrip().endswith("[BREAK: interval, 30s]")
        assert sm.break_seconds(p, ce.editor.toPlainText()) == 30
    finally:
        _close(app, me)
    # A video with two speakers or more has it beside Two columns; one with one voice not.
    pk.set_kind(p, "video_series")
    me = _editor(app, p)
    try:
        texts = [a.text().strip() for a in _cue_menu(me.current_chapter_editor).actions()]
        assert ui.ENTRY in texts and texts[-1] == "Two columns…"
    finally:
        _close(app, me)
    solo = _project(tmp_path, "video_series", "NARRATOR: Only one voice.\n", "More words.\n")
    me = _editor(app, solo)
    try:
        texts = [a.text().strip() for a in _cue_menu(me.current_chapter_editor).actions()]
        assert ui.ENTRY not in texts
    finally:
        _close(app, me)


def test_the_window_shows_each_voice_follows_the_script_and_copies(app, tmp_path):
    from PyQt6.QtWidgets import QApplication
    from src.ui import talk_time_ui as ui
    p = _project(tmp_path)
    p.save_project(p.project_path)
    pk.set_current(p)
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        act = next(a for a in _cue_menu(ce).actions() if a.text() == ui.ENTRY)
        act.trigger()
        dlg = ce._who_speaks
        assert dlg.isVisible() and dlg.windowTitle() == "Who speaks: Cold Case"
        talks = tt.talk(p, [SCRIPT])
        assert dlg.part_table.rowCount() == len(talks)
        assert [dlg.part_table.item(i, 0).text() for i in range(len(talks))] == \
            [t.name for t in talks]
        assert dlg.part_table.item(0, 2).text() == f"{talks[0].percent}%"
        assert dlg.whole_table.rowCount() == len(tt.talk(p, [SCRIPT, SECOND]))
        assert "This episode" in dlg.part_head.text()
        assert "The whole season" in dlg.whole_head.text() and "2 episodes" in dlg.whole_head.text()
        assert "chapter" not in dlg.status.text().lower()
        assert dlg.share_pick.currentText() == "Off" and dlg.note.isHidden()
        assert not pk.kind_path(p).exists()                         # nothing until chosen
        dlg.share_pick.setCurrentIndex(dlg.share_pick.findData(50))
        assert tt.share(p) == 50 and "A note:" in dlg.note.text()
        dlg.share_pick.setCurrentIndex(0)
        assert tt.share(p) is None
        copied = dlg.copy()
        assert QApplication.clipboard().text() == copied
        assert copied.splitlines()[0] == "Cold Case: who speaks"
        # Typed since: the window follows the script.
        ce.editor.setPlainText(TIMED)
        dlg.refresh()
        assert "+ 3 min of breaks" in dlg.status.text() and "Breaks: " in dlg.status.text()
        assert "GUEST" not in [dlg.part_table.item(i, 0).text()
                               for i in range(dlg.part_table.rowCount())]
        assert ui.show(ce) is dlg                                    # one window per script
    finally:
        _close(app, me)


def test_a_novel_has_no_who_speaks(app, tmp_path):
    from PyQt6.QtWidgets import QMenu
    from src.ui import talk_time_ui as ui
    p = _project(tmp_path, "novel")
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        assert not ui.offered(ce) and ui.add_to_menu(ce, QMenu()) is None
        assert sm.break_seconds(p, TIMED) == 0 and runtime.break_part(p, TIMED) == ""
        assert runtime.words_label(p, 10, TIMED) == "Words: 10"
    finally:
        _close(app, me)


def test_the_safety_check_names_the_share(tmp_path):
    sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
    import check_project_safety as cps
    p = _project(tmp_path)
    p.save_project(p.project_path)
    tt.set_share(p, 70)
    lines, _problems = cps.check_side_files(p, {}, {}, Path(p.project_path).parent)
    assert "talk time: a note when one voice has over 70%" in lines


# ── Rule 11: nothing changes until it is used ──────────────────────────

def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_is_unchanged_byte_for_byte(app, tmp_path, kind, monkeypatch):
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    p = _project(tmp_path, kind)
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    path = p.project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        me = _editor(app, q)
        ce = me.current_chapter_editor
        _cue_menu(ce)
        from src.ui import talk_time_ui as ui
        if ui.offered(ce):
            ui.show(ce).copy()
        text = ce.editor.toPlainText()
        tt.talk(q, [text])
        runtime.words_label(q, len(text.split()), text)
        _close(app, me)
        q.save_project(path)
        pk.set_current(None)

    def files():                                         # each opening stamps "opened_at"
        return {k: v for k, v in _files(tmp_path).items()
                if "backup_" not in k and "companion_state" not in k}
    round_trip()
    before = files()
    round_trip()
    assert files() == before
    kind_file = next((v for k, v in before.items() if k.endswith(".kind.json")), b"{}")
    assert b"talk_share" not in kind_file


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            pk.set_current(q)
            me = _editor(app, q, q.manuscript.chapters[0].id)
            ce = me.current_chapter_editor
            from src.ui import talk_time_ui as ui
            from PyQt6.QtWidgets import QMenu
            assert ui.add_to_menu(ce, QMenu()) is None
            text = ce.editor.toPlainText()
            assert tt.talk(q, [text]) == [] and sm.break_seconds(q, text) == 0
            _close(app, me)
            q.save_project(str(path))
            return q
        round_trip()
        first = path.read_bytes()
        chapters = {f: f.read_bytes() for f in d.rglob("*.md")}
        q = round_trip()
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in d.rglob("*.md")} == chapters
        assert not pk.kind_path(q).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)

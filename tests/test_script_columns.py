"""G.3: the two-column script and the shot list.

A Video series script read as what is said beside what is shown
(``src/data/script_columns.py``, the window in ``src/ui/script_columns_ui.py``),
its shot list (and a Podcast's sound sheet) in the package and in Export
Script, and the two new cue words ``[TEXT: …]`` and ``[GFX: …]`` through
F.4's one parser. No model anywhere.
"""

import json
import os
import shutil
import sys
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat

from src.ai import media_package as mp
from src.data import runtime
from src.data import safe_store
from src.data import script_columns as sc
from src.data import script_marks as sm
from src.export import script_export as se
from src.export import two_column_export as tce
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

SCRIPT = ("## Cold open\n"
          "NARRATOR: Nobody saw the truck leave the pier that night.\n"
          "[B-ROLL: the pier at night, rain]\n"
          "[TEXT: Pier 9, 2:14 a.m.]\n"
          "WALT: I told them twice. [MUSIC: low drone fades in] Nobody wrote it down.\n"
          "\n"
          "* * *\n"
          "## The call\n"
          "HOST: Welcome back. The call log tells a different story. [GFX: map of the coast]\n"
          "[SOUND: a phone rings]\n"
          "[NOTE: check the date with Walt]\n"
          "HOST: Here is what it says.\n"
          "[AD BREAK]\n")
PLAIN = ("## Cold open\nNARRATOR: Nobody saw the truck leave the pier that night.\n"
         "WALT: I told them twice. Nobody wrote it down.\n")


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


def _project(tmp_path, kind="video_series", text=SCRIPT, second=PLAIN):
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
    dlg = getattr(ce, "_two_columns", None)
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


# ── The two columns ────────────────────────────────────────────────────

def test_every_spoken_word_once_and_every_cue_once_in_order(tmp_path):
    p = _project(tmp_path)
    rows = sc.rows(p, SCRIPT)
    said = " ".join(r.said for r in rows).split()
    assert said == sm.spoken_text(p, SCRIPT).split()           # every word said, once
    shown = [c for r in rows for c in r.shown]
    assert [(c.kind, c.body, c.start) for c in shown] == \
        [(c.kind, c.body, c.start) for c in sm.cue_list(p, SCRIPT)]   # every cue, once, in order
    assert [r.heading for r in rows if r.is_heading] == ["Cold open", "The call"]
    walt = next(r for r in rows if r.speaker == "WALT")
    # The cues on their own lines before Walt's words sit beside them, with the one inside.
    assert [sc.cue_words(c) for c in walt.shown] == [
        "B-roll: the pier at night, rain", "On-screen text: Pier 9, 2:14 a.m.",
        "Music: low drone fades in"]
    assert walt.said == "I told them twice. Nobody wrote it down." and "[" not in walt.said
    assert SCRIPT[walt.start:].startswith("[B-ROLL:")          # a click selects the cues too
    assert SCRIPT[walt.start:walt.end].endswith("Nobody wrote it down.")
    last = rows[-1]                                             # a cue with nothing after it
    assert last.said == "" and [c.kind for c in last.shown] == ["AD BREAK"]
    # The times are F.3's: the spoken words before the row at the project's pace.
    for r in rows:
        assert r.seconds == runtime.seconds(p, runtime.spoken_words(p, SCRIPT[:r.start]))
    runtime.set_pace(p, 60)
    slow = sc.rows(p, SCRIPT)
    assert [r.seconds for r in slow] == [runtime.seconds(p, runtime.spoken_words(p, SCRIPT[:r.start]))
                                         for r in slow]
    assert slow[-1].seconds > rows[-1].seconds
    assert p.manuscript.chapters[0].content == SCRIPT           # the script is never changed


def test_an_adapted_draft_reads_like_any_script(tmp_path):
    """G.14's drafts are in F.4's one-column marking."""
    draft = ("## The pier at dusk\nHOST: Nobody saw the truck leave the pier that night.\n"
             "[B-ROLL: the pier at night, rain]\nMARA: I ran. The storm broke at dusk.\n")
    p = _project(tmp_path)
    p.characters.append(Character(id="m", name="Mara Quell", character_type="major"))
    rows = sc.rows(p, draft)
    assert [r.speaker for r in rows] == ["", "HOST", "MARA"]
    assert [c.kind for c in rows[2].shown] == ["B-ROLL"]


def test_a_script_with_no_cues_is_one_columns_worth_and_says_so(tmp_path):
    p = _project(tmp_path, text=PLAIN)
    rows = sc.rows(p, PLAIN)
    assert rows and not sc.has_cues(rows)
    line = sc.no_cues_line(p)
    assert "No cues" in line and "chapter" not in line.lower()  # in the kind's own words
    assert "video" in line
    page = tce.to_html(p, "The Pier", rows)
    assert "<th>Shown</th>" not in page and "No cues in this video yet" in page


def test_the_new_cue_words_are_left_out_like_the_others(tmp_path):
    text = "HOST: Hello there. [TEXT: Pier 9] Look. [GFX: map]\n[text: lower case too]\n"
    p = _project(tmp_path, text=text)
    assert runtime.spoken_words(p, text) == 3                    # the minutes
    assert "Pier 9" not in sm.for_speech(p, text) and "map" not in sm.aloud(p, text)  # Read Aloud
    masked = sm.mask(p, text)                                    # the prose checks
    assert "Pier 9" not in masked and "map" not in masked and len(masked) == len(text)
    assert [c.kind for c in sm.cue_list(p, text)] == ["TEXT", "GFX", "TEXT"]
    assert "Pier 9" not in sm.transcript_text(p, text)

    class Flag:
        def __init__(self, start, end):
            self.start, self.end = start, end
    inside = Flag(text.index("Pier"), text.index("Pier") + 4)
    assert sm.drop_inside(p, text, [inside]) == []
    # A Novel's brackets stay plain text: nothing masked, nothing listed, read aloud.
    for kind in ("novel", "journalism", "editorial_series"):
        pk.set_kind(p, kind)
        assert sm.mask(p, text) is text and sm.for_speech(p, text) is text
        assert sm.cue_list(p, text) == [] and sc.rows(p, text) == []
        assert sc.shot_groups(p, text) == []
        assert sm.drop_inside(p, text, [inside]) == [inside]


def test_the_exports_open_word_and_html(tmp_path):
    from docx import Document
    p = _project(tmp_path)
    rows = sc.rows(p, SCRIPT)
    word = tmp_path / "cols.docx"
    assert tce.export(p, "Cold Case", rows, str(word), "docx")
    table = Document(str(word)).tables[0]
    cells = [[c.text for c in r.cells] for r in table.rows]
    assert cells[0] == ["Time", "Said", "Shown"] and len(cells) == len(rows) + 1
    walt = next(r for r in cells if r[1].startswith("WALT:"))
    assert "On-screen text: Pier 9, 2:14 a.m." in walt[2] and walt[0] == rows[2].time
    assert cells[1][1] == cells[1][2] == "Cold open"             # a heading spans both

    class Cells(HTMLParser):
        def __init__(self):
            super().__init__()
            self.rows, self._in = [], False

        def handle_starttag(self, tag, attrs):
            if tag == "tr":
                self.rows.append([])
            if tag in ("td", "th"):
                self.rows[-1].append("")
                self._in = True

        def handle_endtag(self, tag):
            if tag in ("td", "th"):
                self._in = False

        def handle_data(self, data):
            if self._in:
                self.rows[-1][-1] += data
    page = tmp_path / "cols.html"
    assert tce.export(p, "Cold Case", rows, str(page), "html")
    parsed = Cells()
    parsed.feed(page.read_text(encoding="utf-8"))
    assert parsed.rows[0] == ["Time", "Said", "Shown"] and len(parsed.rows) == len(rows) + 1
    assert any(r[1].startswith("WALT:") and "Music: low drone" in r[2] for r in parsed.rows)
    assert not tce.export(p, "x", rows, str(tmp_path / "x.pdf"), "pdf")


# ── The shot list and the sound sheet ──────────────────────────────────

def test_the_shot_list_groups_the_cues_by_kind_with_times(tmp_path):
    p = _project(tmp_path)
    groups = sc.shot_groups(p, SCRIPT)
    assert [g for g, _ in groups] == ["B-roll", "On-screen text", "Graphic", "Music", "Sound",
                                      "Ad break"]                # notes are not shots
    text = sc.shot_list_text(p, SCRIPT, "Cold Case")
    assert text.startswith("Cold Case: shot list")
    cue = next(c for c in sm.cue_list(p, SCRIPT) if c.kind == "GFX")
    assert f"☐ {cue.time}  map of the coast  (The call)" in text
    assert "check the date" not in text
    pk.set_kind(p, "podcast")
    sheet = sc.shot_list_text(p, SCRIPT, "Cold Case")
    assert sheet.startswith("Cold Case: sound sheet")
    assert [g for g, _ in sc.shot_groups(p, SCRIPT)] == ["Music", "Sound", "Ad break"]
    assert "Pier 9" not in sheet and "the pier at night" not in sheet
    assert "(no music, sound or ad breaks" in sc.shot_list_text(p, PLAIN)


def test_the_package_has_the_shot_list_and_the_sound_sheet(tmp_path):
    p = _project(tmp_path)
    assert mp.docs(p)[-1] == "video_shots" and mp.label("video_shots") == "Shot list"
    assert not mp.drafts_with_model("video_shots") and mp.follows("video_shots")
    one = mp.template("video_shots", p, "chapter:c1")
    assert one.startswith("Cold Case: shot list") and "B-roll (1)" in one
    whole = mp.template("video_shots", p, "main")
    assert "1. Cold Case: shot list" in whole and "2. The Pier: shot list" in whole
    assert "(no B-roll" in whole
    pk.set_kind(p, "podcast")
    assert mp.docs(p)[-1] == "podcast_sounds" and mp.label("podcast_sounds") == "Sound sheet"
    assert not mp.drafts_with_model("podcast_sounds")
    assert "Music (1)" in mp.template("podcast_sounds", p, "chapter:c1")
    with pytest.raises(Exception):
        mp.build_prompt("podcast_sounds", mp.part(p, "chapter:c1"), "x")
    empty = WriterProject(name="Blank", manuscript=Manuscript(title=""))
    pk.set_kind(empty, "video_series")
    assert "[" in mp.template("video_shots", empty, "main")


def test_export_script_can_also_write_the_shot_list(tmp_path, app, monkeypatch):
    from docx import Document
    from src.ui import notify
    from src.ui import script_export_ui as seu
    monkeypatch.setattr(notify, "_notify", lambda *a, **k: None)

    class Main:
        def __init__(self, project):
            self.current_project = project

        def _collect_project_data(self):
            pass
    p = _project(tmp_path)
    labels = [t[0] for t in se.save_types(se.SCRIPT)]
    assert labels[0] == "Word (*.docx)" and labels[1] == se.WITH_SHOTS
    assert se.WITH_SHOTS not in [t[0] for t in se.save_types(se.TRANSCRIPT)]
    plain = tmp_path / "script.docx"
    assert seu.export(Main(p), path=str(plain), fmt="docx")
    text = "\n".join(par.text for par in Document(str(plain)).paragraphs)
    assert "[TEXT: Pier 9, 2:14 a.m.]" in text and "Shot list" not in text   # as before
    both = tmp_path / "both.docx"
    assert seu.export(Main(p), path=str(both), fmt="docx", shots=True)
    paras = [par.text for par in Document(str(both)).paragraphs]
    at = paras.index("Shot list")
    assert "[TEXT: Pier 9, 2:14 a.m.]" in "\n".join(paras[:at])
    tail = "\n".join(paras[at:])
    assert "Cold Case: shot list" in tail and "On-screen text (1)" in tail
    assert any(line.startswith("☐ ") and "Pier 9" in line for line in paras[at:])
    assert [c.id for c in p.manuscript.chapters] == ["c1", "c2"]          # nothing added
    assert p.manuscript.chapters[0].content == SCRIPT
    pk.set_kind(p, "podcast")                                              # a transcript: no list
    tr = tmp_path / "tr.txt"
    assert seu.export(Main(p), path=str(tr), fmt="txt", shots=True)
    assert "sound sheet" not in tr.read_text(encoding="utf-8").lower()


# ── On screen ──────────────────────────────────────────────────────────

_MENUS = []


def _cue_menu(ce):
    from PyQt6.QtWidgets import QMenu
    from src.ui import script_marks_ui as smu
    menu = QMenu()
    _MENUS[:] = [menu]                            # kept while the test reads it
    return smu.fill(ce, menu)


def test_the_menu_offers_two_columns_and_the_new_cues_for_a_video(app, tmp_path):
    p = _project(tmp_path)
    pk.set_current(p)
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        texts = [a.text().strip() for a in _cue_menu(ce).actions() if not a.isSeparator()]
        assert texts[1:9] == ["Visual", "B-roll", "On-screen text", "Graphic", "Music", "Sound",
                              "Ad break", "Note"]
        assert texts[-2].startswith("Cue list (") and texts[-1] == "Two columns…"
        # The Insert tab's 📝 arrow holds the same menu (filled as it opens).
        ann = ce.write_ribbon.findChildren(type(ce.scene_break_btn))
        arrow = next(b for b in ann if b.menu() is not None and b.text().startswith("📝"))
        from src.ui import script_marks_ui as smu
        entry = next(a for a in arrow.menu().actions() if a.text() == smu.MENU)
        entry.menu().aboutToShow.emit()
        assert "Two columns…" in [a.text() for a in entry.menu().actions()]
        # A new cue word typed from the menu.
        from PyQt6.QtGui import QTextCursor
        cur = ce.editor.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.End)
        ce.editor.setTextCursor(cur)
        assert smu.insert_cue(ce, "GFX")
        ce.editor.insertPlainText("the call log")
        assert ce.editor.toPlainText().rstrip().endswith("[GFX: the call log]")
    finally:
        _close(app, me)
    pk.set_kind(p, "podcast")
    me = _editor(app, p)
    try:
        texts = [a.text().strip() for a in _cue_menu(me.current_chapter_editor).actions()
                 if not a.isSeparator()]
        assert texts[1:7] == ["Visual", "B-roll", "Music", "Sound", "Ad break", "Note"]
        assert "Two columns…" not in texts and texts[-1].startswith("Cue list (")
    finally:
        _close(app, me)


def test_the_window_shows_the_columns_goes_to_a_row_copies_and_exports(app, tmp_path):
    from PyQt6.QtWidgets import QApplication
    from src.ui import script_columns_ui as ui
    p = _project(tmp_path)
    pk.set_current(p)
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        act = next(a for a in _cue_menu(ce).actions() if a.text() == ui.ENTRY)
        act.trigger()
        dlg = ce._two_columns
        assert dlg.isVisible() and dlg.windowTitle() == "Two columns: Cold Case"
        rows = sc.rows(p, SCRIPT)
        assert dlg.table.rowCount() == len(rows) and not dlg.table.isColumnHidden(2)
        walt = next(i for i, r in enumerate(rows) if r.speaker == "WALT")
        assert dlg.table.item(walt, 1).text().startswith("WALT: I told them twice.")
        assert "On-screen text: Pier 9" in dlg.table.item(walt, 2).text()
        assert dlg.table.item(walt, 0).text() == rows[walt].time
        assert dlg.table.columnSpan(0, 1) == 2                       # the heading row
        dlg.table.cellClicked.emit(walt, 1)                          # go to that place
        sel = ce.editor.textCursor().selectedText().replace(" ", "\n")
        assert sel.startswith("[B-ROLL: the pier") and sel.endswith("Nobody wrote it down.")
        copied = dlg.copy()
        assert QApplication.clipboard().text() == copied
        assert copied.splitlines()[1] == "Time\tSaid\tShown"
        out = tmp_path / "cols.html"
        assert dlg.export(str(out), "html") and "<table>" in out.read_text(encoding="utf-8")
        # Typed since: the view follows the script.
        ce.editor.setPlainText(PLAIN)
        dlg.go_to(0)
        assert dlg.table.rowCount() == len(sc.rows(p, PLAIN)) and dlg.table.isColumnHidden(2)
        assert "has changed" in dlg.status.text()                    # nothing selected blind
        dlg.refresh()
        assert "No cues in this video yet" in dlg.status.text()
        assert ui.show(ce) is dlg                                    # one window per script
        assert p.manuscript.chapters[0].content in (SCRIPT, PLAIN)
    finally:
        _close(app, me)


def test_a_novel_has_no_two_columns(app, tmp_path):
    from src.ui import script_columns_ui as ui
    from src.ui import write_menu
    p = _project(tmp_path, "novel")
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        assert not ui.offered(p)
        menu = write_menu.build(ce, ce.editor.cursorRect().center())
        more = next(a.menu() for a in menu.actions() if a.menu() and a.text() == "More")
        assert all("Two columns" not in a.text() for a in more.actions())
        from PyQt6.QtWidgets import QMenu
        assert ui.add_to_menu(ce, QMenu()) is None
        assert sm.menu_kinds(p) == ()
    finally:
        _close(app, me)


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
        from src.ui import script_columns_ui as ui
        if ui.offered(q):
            ui.show(ce).copy()
        text = ce.editor.toPlainText()
        sc.rows(q, text)
        sc.shot_list_text(q, text)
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
    assert not any("submission" in k for k in before)   # nothing stored for the package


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
            from src.ui import script_columns_ui as ui
            from PyQt6.QtWidgets import QMenu
            assert ui.add_to_menu(ce, QMenu()) is None
            text = ce.editor.toPlainText()
            assert sc.rows(q, text) == [] and sm.mask(q, text) is text
            _close(app, me)
            q.save_project(str(path))
            return q
        round_trip()
        first = path.read_bytes()
        chapters = {f: f.read_bytes() for f in d.rglob("*.md")}
        names = sorted(f.name for f in d.iterdir())
        q = round_trip()
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in d.rglob("*.md")} == chapters
        assert not pk.kind_path(q).exists()
        assert [n for n in sorted(f.name for f in d.iterdir()) if n not in names
                and "readiness" not in n and "companion" not in n] == []
    finally:
        shutil.rmtree(d, ignore_errors=True)

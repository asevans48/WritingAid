"""F.4: speakers and cues in a script; a Novel untouched."""

import os
import shutil
from datetime import datetime

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import runtime as rt
from src.data import script_marks as sm
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

SCRIPT = ("## Cold open\n"
          "NARRATOR: Nobody saw the truck leave the pier that night.\n"
          "[B-ROLL: the pier at night, rain on the boards]\n"
          "Walt: I told them twice. [MUSIC: low drone fades in] Nobody wrote it down.\n"
          "## The call\n"
          "HOST: Welcome back. [AD BREAK]\n"
          "Note: the bridge was closed, see [the map](http://example.com).\n")
SPOKEN = ("Nobody saw the truck leave the pier that night. I told them twice. Nobody "
          "wrote it down. Welcome back. Note: the bridge was closed, see "
          "[the map](http://example.com).")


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


def _project(tmp_path, kind="novel", text=SCRIPT):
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


def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter("c1")
    me.show()
    app.processEvents()
    return me


def _close(app, me):
    from PyQt6.QtCore import QEvent
    from src.ui import background
    me.close()
    me.deleteLater()
    background.wait_all(10000)
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


# ── The one parser ─────────────────────────────────────────────────────

def test_the_marks_and_the_spoken_text(tmp_path):
    p = _project(tmp_path, "podcast")
    assert sm.applies(p) and sm.applies(_project(tmp_path, "video_series"))
    for kind in ("novel", "editorial_series", "journalism"):
        assert not sm.applies(_project(tmp_path, kind))
    found = sm.marks(p, SCRIPT)
    cues = [k for k in found if k.what == sm.CUE]
    assert [(k.kind, k.body) for k in cues] == [
        ("B-ROLL", "the pier at night, rain on the boards"), ("MUSIC", "low drone fades in"),
        ("AD BREAK", "")]
    assert [k.name for k in found if k.what == sm.SPEAKER] == ["NARRATOR", "Walt", "HOST"]
    assert [k.body for k in found if k.what == sm.HEADING] == ["Cold open", "The call"]
    # "Note:" is not a speaker and a link is not a cue; the minutes use this parser.
    assert sm.spoken_text(p, SCRIPT).split() == SPOKEN.split()
    assert rt.spoken_text(p, SCRIPT) == sm.spoken_text(p, SCRIPT)
    assert sm.for_speech(p, SCRIPT).split() == SPOKEN.split()
    masked = sm.mask(p, SCRIPT)
    assert len(masked) == len(SCRIPT) and masked.count("\n") == SCRIPT.count("\n")
    assert "B-ROLL" not in masked and "HOST" not in masked and "Cold open" not in masked
    assert "Nobody saw the truck" in masked and "Note: the bridge" in masked
    assert masked.index("Nobody saw") == SCRIPT.index("Nobody saw")      # offsets kept
    # Any case, extra spaces; a bracket of another word is left alone.
    assert [k.kind for k in sm.marks(p, "[b-roll: x] [Ad  Break] [visual] [VISUALS: y]")
            if k.what == sm.CUE] == ["B-ROLL", "AD BREAK", "VISUAL"]
    assert sm.cue_text("b-roll", "the [old] pier") == "[B-ROLL: the (old) pier]"
    assert sm.cue_text("ad break") == "[AD BREAK]"


def test_a_novel_is_untouched_by_every_function(tmp_path):
    p = _project(tmp_path, "novel")
    errors = [object()]
    assert sm.mask(p, SCRIPT) is SCRIPT and sm.for_speech(p, SCRIPT) is SCRIPT
    assert sm.drop_inside(p, SCRIPT, errors) is errors
    assert sm.cue_list(p, SCRIPT) == [] and sm.fingerprint(p) == ""
    assert sm.mask(None, SCRIPT) is SCRIPT and not sm.applies(None)


def test_speakers_come_from_the_characters_and_are_set_per_paragraph(tmp_path):
    p = _project(tmp_path, "podcast")
    assert sm.choices(p) == [("Narrator", "NARRATOR"), ("Host", "HOST"), ("Co-host", "CO-HOST"),
                             ("Guest", "GUEST"), ("Walt Hensley", "WALT")]
    p.characters.append(Character(id="w2", name="Walt Moss", character_type="minor"))
    assert ("Walt Moss", "WALT MOSS") in sm.choices(p)        # a shared first name: in full
    assert sm.with_speaker(p, "Welcome back.", "HOST") == "HOST: Welcome back."
    assert sm.with_speaker(p, "HOST: Welcome back.", "GUEST") == "GUEST: Welcome back."
    assert sm.with_speaker(p, "  co-host:  Hi.", None) == "  Hi."
    assert sm.with_speaker(p, "Note: closed.", "HOST") == "HOST: Note: closed."


# ── Skipped by Read Aloud, Listen and mark, the audio export ──────────

class _Service:
    is_speaking = is_paused = False

    def __init__(self):
        self.said = []

    def speak(self, text):
        self.said.append(text)

    def stop(self):
        pass


@pytest.mark.parametrize("kind", ["podcast", "novel"])
def test_read_aloud_skips_cues_and_labels_in_a_script_only(app, tmp_path, kind, monkeypatch):
    p = _project(tmp_path, kind)
    me = _editor(app, p)
    try:
        ed = me.current_chapter_editor.editor
        svc = _Service()
        ed._tts_service = svc
        monkeypatch.setattr(type(ed), "is_tts_available", lambda self: True)
        monkeypatch.setattr(type(ed), "_apply_tts_settings", lambda self: None, raising=False)
        ed.speak_text(SCRIPT)
        said = svc.said[-1]
        if kind == "podcast":
            assert said.split() == SPOKEN.split()
        else:                                   # a Novel: every line, as before
            from src.utils.markdown_editor import strip_markdown
            assert said == strip_markdown(SCRIPT) and "[B-ROLL:" in said and "HOST:" in said
    finally:
        _close(app, me)


def test_listen_and_mark_and_the_audio_export_skip_cues(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QTextEdit
    from src.ui import export_audio_dialog as ead
    from src.ui import listen_mark

    class Speaker(listen_mark.Speaker):
        def __init__(self):
            self.said = []

        def speak(self, text):
            self.said.append(text)

    for kind in ("podcast", "novel"):
        p = _project(tmp_path, kind)
        edit = QTextEdit()
        edit.setPlainText(SCRIPT)
        spk = Speaker()
        s = listen_mark.ListenSession(edit, spk, p)
        assert s.start()
        while s.running:                         # sentence after sentence, to the end
            s.index += 1
            s._say()
        joined = " ".join(spk.said)
        if kind == "podcast":
            assert "B-ROLL" not in joined and "HOST:" not in joined and "Cold open" not in joined
            assert "Nobody saw the truck" in joined and "Welcome back." in joined
        else:
            assert "[B-ROLL:" in joined and "HOST:" in joined
        edit.deleteLater()

    # The chapters-to-audio export: the text it chunks.
    seen = []
    monkeypatch.setattr(ead, "_chunk_text", lambda text, max_chars=0: seen.append(text) or [])
    for kind in ("podcast", "novel"):
        p = _project(tmp_path, kind)
        w = ead._ExportWorker(p.manuscript.chapters[:1], "system", "", str(tmp_path / "a"),
                              True, False, project=p)
        try:
            w.run()
        except Exception:
            pass
    pytest.importorskip("soundfile")
    assert len(seen) == 2
    assert "B-ROLL" not in seen[0] and "HOST" not in seen[0] and "Nobody saw" in seen[0]
    assert "[B-ROLL:" in seen[1] and "HOST:" in seen[1]           # a Novel: every line
    # Older callers (no project) read every line, as before.
    assert ead._ExportWorker([], "system", "", "", True, False).project is None


# ── Skipped by the counts and the prose checks ────────────────────────

def test_the_counts_leave_cues_and_labels_out(app, tmp_path):
    from src.ai import prose_snapshot
    p = _project(tmp_path, "podcast", text=SCRIPT * 20)
    n = len(SPOKEN.split()) * 20
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        ce._update_word_count()
        assert ce.word_count_label.text().startswith(f"Words: {n} · ")
        assert ce.chapter.word_count == len((SCRIPT * 20).split())        # stored as before
        me._update_total_word_count()
        assert me.total_word_count_label.text().startswith(f"Total: {2 * n:,} · ")
        tree = me.manuscript_tree
        tree.rebuild()
        assert f"{2 * n:,} words" in tree.topLevelItem(0).toolTip(0)
        assert f"{n:,} words, about" in tree.topLevelItem(0).child(0).toolTip(0)
    finally:
        _close(app, me)
    row = [r for r in prose_snapshot.measure(p, SCRIPT * 20).rows if r.label == "Length"][0]
    assert row.value.startswith(f"{n:,} words")
    m, msg = rt.chapter_note(p, len((SCRIPT * 20).split()), n)
    assert msg.startswith(f"{n:,} words")
    # Journalism and a Novel: every word, as before.
    q = _project(tmp_path, "journalism", text=SCRIPT * 20)
    assert rt.shown_words(q, 900, 700) == 900
    assert rt.total_label(_project(tmp_path), 120, []) == "Total: 120"


def test_the_prose_checks_skip_cues_and_labels(app, tmp_path):
    from src.ai import readiness as rd
    from src.utils.editor_flags import CheckMode, ErrorType, FlagState
    from src.utils.overuse import OveruseDetector
    from src.utils.spell_checker import SpellChecker
    text = ("[B-ROLL: teh piér at nite, smoeky]\nHOST: Welcom back.\n"
            "## Teh call\nNarrator: The storm brokke at dusk.\n")
    for kind in ("podcast", "novel"):
        p = _project(tmp_path, kind, text=text)
        st = FlagState(SpellChecker(), overuse_detector=OveruseDetector(), project=p)
        st._style_mode = CheckMode.REALTIME
        words = {e.word for _pos, e in st.flags_for_text(text) if e.error_type == ErrorType.SPELLING}
        assert {"Welcom", "brokke"} <= words                          # the spoken lines
        if kind == "podcast":
            assert not words & {"teh", "smoeky", "Teh"}
        else:                                                         # a bracket is a bracket
            assert {"teh", "smoeky"} <= words
        # The readiness engine reads the same masked text (offsets kept).
        ctx = rd.CheckContext(p, None, p.manuscript.chapters[0], text, is_opening=True,
                              route="agent", genre="")
        assert (ctx.text == text) == (kind == "novel")
        assert len(ctx.text) == len(text)
        report = rd.chapter_report(p, p.manuscript.chapters[0], save=False)
        sg = report.results.get("spelling_grammar")
        quotes = " ".join(getattr(i, "text", "") or "" for i in (sg.items if sg else []))
        if kind == "podcast":
            assert "smoeky" not in quotes
    # A Novel's readiness keys are unchanged (no speakers in them).
    assert rd._marks_key(_project(tmp_path)) == ""


def test_the_editor_draws_cues_quietly_and_never_underlines_them(app, tmp_path):
    from PyQt6.QtGui import QTextCursor
    for kind in ("podcast", "novel"):
        p = _project(tmp_path, kind, text="[B-ROLL: teh pier]\nHOST: Welcom back.\n")
        me = _editor(app, p)
        try:
            ed = me.current_chapter_editor.editor
            hl = ed.writing_highlighter
            hl.rehighlight()
            app.processEvents()
            block = ed.document().firstBlock()
            fmts = {r.start: r.format for r in block.layout().formats()}
            italic = any(f.fontItalic() for f in fmts.values())
            assert italic == (kind == "podcast")
            errs = [e.word for e in hl._errors.get(0, [])]
            assert ("teh" in errs) == (kind == "novel")
        finally:
            _close(app, me)


# ── The cue list ───────────────────────────────────────────────────────

def test_the_cue_list_matches_the_chapter(tmp_path):
    p = _project(tmp_path, "video_series")
    rt.set_pace(p, 60)                                # one word a second
    cues = sm.cue_list(p, SCRIPT)
    assert [(c.kind, c.section, c.line) for c in cues] == [
        ("B-ROLL", "Cold open", 3), ("MUSIC", "Cold open", 4), ("AD BREAK", "The call", 6)]
    # Times: the spoken words before each cue at the pace.
    assert [c.seconds for c in cues] == [9, 13, 19]
    assert [c.time for c in cues] == ["0:09", "0:13", "0:19"]
    for c in cues:
        assert SCRIPT[c.start:].upper().startswith("[" + c.kind)
    text = sm.cue_list_text(p, SCRIPT, "Cold Case")
    assert text.splitlines()[0] == "Cold Case: cues"
    assert "B-roll" in text and "the pier at night, rain on the boards" in text and "(Cold open)" in text
    assert sm.fmt_time(3725) == "1:02:05"
    assert sm.cue_list_text(p, "No cues.") == "Cues\n(none)"


# ── Adding one: the right-click, the Insert tab, the key ──────────────

def test_the_menus_and_the_key_add_cues_and_speakers(app, tmp_path):
    from PyQt6.QtGui import QTextCursor
    from src.ui import script_marks_ui as smu
    from src.ui import write_menu
    p = _project(tmp_path, "podcast", text="Welcome back.\nThe pier at night\n")
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        ed = ce.editor
        # Right-click ▸ More ▸ 🎬 Cue or speaker ▸.
        menu = write_menu.build(ce, ed.cursorRect().center())
        more = next(a.menu() for a in menu.actions() if a.menu() and a.text() == "More")
        sub = next(a.menu() for a in more.actions() if a.menu() and a.text() == smu.MENU)
        texts = [a.text().strip() for a in sub.actions() if not a.isSeparator()]
        assert texts[1:7] == ["Visual", "B-roll", "Music", "Sound", "Ad break", "Note"]
        assert "Speaker" in texts and texts[-1].startswith("Cue list (0)")
        # The speaker for the first paragraph, then another, then none (only the label changes).
        c = ed.textCursor()
        c.setPosition(3)
        ed.setTextCursor(c)
        assert smu.set_speaker(ce, "HOST")
        assert ed.toPlainText().startswith("HOST: Welcome back.")
        assert smu.set_speaker(ce, "WALT")
        assert ed.toPlainText().startswith("WALT: Welcome back.")
        assert smu.set_speaker(ce, None)
        assert ed.toPlainText().startswith("Welcome back.")
        # A highlight on one line becomes a cue's text; the cursor elsewhere gets an empty one.
        doc = ed.toPlainText()
        c = ed.textCursor()
        c.setPosition(doc.index("The pier"))
        c.setPosition(doc.index("night") + 5, QTextCursor.MoveMode.KeepAnchor)
        ed.setTextCursor(c)
        assert smu.insert_cue(ce, "B-ROLL")
        assert "[B-ROLL: The pier at night]" in ed.toPlainText()
        c = ed.textCursor()
        c.movePosition(QTextCursor.MoveOperation.End)
        ed.setTextCursor(c)
        smu.insert_cue(ce, "MUSIC")
        ed.insertPlainText("drone in")
        assert ed.toPlainText().rstrip().endswith("[MUSIC: drone in]")
        # Every change is an ordinary edit: undone with Ctrl+Z.
        ed.undo()
        ed.undo()
        assert "[MUSIC:" not in ed.toPlainText()
        # The cue list in the menu, and Copy.
        sub = smu.fill(ce, sub)
        listed = next(a.menu() for a in sub.actions() if a.menu() and a.text().startswith("Cue list"))
        assert listed.title() == "Cue list (1)"
        assert smu.copy_list(ce).splitlines()[1].split()[:2] == ["0:01", "B-roll"]
        go = next(a for a in listed.actions() if a.text().startswith("0:01"))
        go.trigger()
        assert ed.textCursor().selectedText() == "[B-ROLL: The pier at night]"
        # The Insert tab's 📝 arrow has the same menu, shown for a script.
        ann = ce.write_ribbon.findChildren(type(ce.scene_break_btn))
        arrow = next(b for b in ann if b.menu() is not None and b.text().startswith("📝"))
        entry = next(a for a in arrow.menu().actions() if a.text() == smu.MENU)
        arrow.menu().aboutToShow.emit()
        assert entry.isVisible()
        # Ctrl+Shift+K: the menu at the text cursor.
        assert ce.script_marks_action.shortcut().toString() == "Ctrl+Shift+K"
        shown = smu.popup(ce)
        assert shown is not None and shown.actions()
        shown.close()
    finally:
        _close(app, me)


def test_a_novel_has_no_new_entry_and_the_key_does_nothing(app, tmp_path):
    from src.ui import script_marks_ui as smu
    from src.ui import write_menu
    p = _project(tmp_path, "novel")
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        before = ce.editor.toPlainText()
        menu = write_menu.build(ce, ce.editor.cursorRect().center())
        more = next(a.menu() for a in menu.actions() if a.menu() and a.text() == "More")
        assert [a.text() for a in more.actions()] == \
            [a for a in [a.text() for a in more.actions()] if a != smu.MENU]
        assert smu.MENU not in [a.text() for a in more.actions()]
        ann = ce.write_ribbon.findChildren(type(ce.scene_break_btn))
        arrow = next(b for b in ann if b.menu() is not None and b.text().startswith("📝"))
        arrow.menu().aboutToShow.emit()
        entry = next(a for a in arrow.menu().actions() if a.text() == smu.MENU)
        assert not entry.isVisible()
        assert smu.popup(ce) is None
        ce.script_marks_action.trigger()
        assert ce.editor.toPlainText() == before
    finally:
        _close(app, me)


# ── Kept by save, export and import; a kind change keeps them ─────────

def test_cues_are_kept_by_save_export_and_import(app, tmp_path):
    from src.export.docx_import import docx_to_markdown
    from src.export.manuscript_exporter import ManuscriptExporter
    p = _project(tmp_path, "podcast")
    p.save_project(p.project_path)
    q = WriterProject.load_project(p.project_path)
    ch = q.manuscript.chapters[0]
    if not ch.content:
        ch.load_content_from_file(os.path.dirname(p.project_path))
    assert ch.content.strip() == SCRIPT.strip()
    for fmt in ("txt", "docx"):
        out = tmp_path / f"out.{fmt}"
        assert ManuscriptExporter(q.manuscript).export_document(str(out), fmt, title_page=False)
        got = out.read_text() if fmt == "txt" else docx_to_markdown(str(out))
        for piece in ("[B-ROLL: the pier at night, rain on the boards]", "HOST: Welcome back.",
                      "[AD BREAK]", "NARRATOR: Nobody saw", "[MUSIC: low drone fades in]"):
            assert piece in got, (fmt, piece)


def test_a_chapter_with_cues_opens_in_a_novel_as_plain_text(app, tmp_path):
    from src.ui.project_kind_row import KindRow
    p = _project(tmp_path, "podcast")
    row = KindRow()
    row.set_project(p)
    row.set_kind(pk.NOVEL, undo_to="podcast")
    assert "Cues and speaker lines stay in the text, as ordinary text." in row.notice.text()
    assert p.manuscript.chapters[0].content == SCRIPT
    assert sm.mask(p, SCRIPT) is SCRIPT and sm.cue_list(p, SCRIPT) == []
    row.set_kind("podcast", undo_to=pk.NOVEL)
    assert "Cues and speaker" not in row.notice.text()
    row.close()


def test_a_novel_from_before_opens_shows_and_saves_unchanged(app, tmp_path, monkeypatch):
    """Rule 11: the format-1 project, opened on Write (right-click, the
    Insert tab's arrow, the key, Read Aloud's text), saved byte for byte."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui import script_marks_ui as smu
    from src.ui import write_menu

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 27, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()

    def open_on_write(p, f4: bool):
        from src.ui.manuscript_editor import ManuscriptEditor
        me = ManuscriptEditor()
        me.set_project(p)
        me.load_manuscript(p.manuscript)
        me.open_chapter(p.manuscript.chapters[0].id)
        me.show()
        app.processEvents()
        if f4:
            ce = me.current_chapter_editor
            write_menu.build(ce, ce.editor.cursorRect().center())
            assert smu.popup(ce) is None
            ce.script_marks_action.trigger()
            smu.redraw(me)
            text = ce.editor.toPlainText()
            assert sm.for_speech(p, text) is text and sm.mask(p, text) is text
        _close(app, me)
    try:
        p = WriterProject.load_project(str(path))
        open_on_write(p, False)              # the format upgrade and today's own counts
        p.save_project(str(path))
        first = path.read_bytes()
        chapters = {f: f.read_bytes() for f in d.rglob("*.md")}
        p = WriterProject.load_project(str(path))
        open_on_write(p, True)
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in d.rglob("*.md")} == chapters
        assert not pk.kind_path(p).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)

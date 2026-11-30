"""G.8: bring in a transcript (.srt, .vtt, plain text, Word) as a new part.

The reader is ``src/data/transcript_import.py`` (no Qt); the menus, the
preview and the making are ``src/ui/transcript_ui.py``. No model; no audio.
"""

import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat

from src.data import runtime
from src.data import safe_store
from src.data import script_marks as sm
from src.data import series_status
from src.data import transcript_import as ti
from src.export import prompter_export as pe
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

SCRIPT = ("## Cold open\n"
          "NARRATOR: Nobody saw the truck leave the pier that night, not one person on "
          "the whole long waterfront, and nobody asked why.\n"
          "[B-ROLL: the pier at night, rain]\n"
          "WALT: I told them twice. [MUSIC: low drone fades in] Nobody wrote it down.\n"
          "## The call\n"
          "HOST: Welcome back. The call log tells a different story.\n"
          "[SOUND: a phone rings]\n"
          "HOST: Here is what it says.\n")
SECOND = "HOST: The pier was quiet. Walt Hensley was not.\n"

SRT = ("1\n00:00:01,000 --> 00:00:04,000\nSpeaker 1: Welcome back to Night Shift.\n\n"
       "2\n00:00:04,500 --> 00:00:07,000\nTonight we go to the pier.\n\n"
       "3\n00:00:07,200 --> 00:00:09,000\nWALT HENSLEY: I told them twice.\n[MUSIC]\n\n"
       "4\n00:05:10,000 --> 00:05:12,500\nNobody wrote it down. [laughter]\n\n"
       "5\n00:05:13,000 --> 00:05:15,000\nSpeaker 1: Why not?\n")
SRT_WORDS = ("Welcome back to Night Shift. Tonight we go to the pier. I told them twice. "
             "Nobody wrote it down. [laughter] Why not?").split()

TEXT = ("[00:00:03] HOST: Welcome back.\n"
        "Maria Lopez: I kept the log. It was cold.\n"
        "Note: the bridge was closed that night.\n"
        "Maria Lopez [00:05:12]: Nobody wrote it down.\n"
        "\n"
        "Speaker 2  12:03\n"
        "Hello there, and goodbye.\n")
TEXT_WORDS = ("Welcome back. I kept the log. It was cold. Note: the bridge was closed that "
              "night. Nobody wrote it down. Hello there, and goodbye.").split()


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


def _project(tmp_path, kind="podcast", text=SCRIPT, second=SECOND, save=False):
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(tmp_path / "Night Shift.writerproj")
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    for n, t, body in ((1, "Cold Case", text), (2, "The Pier", second)):
        ch = Chapter(id=f"c{n}", number=n, title=t, folder_root=p.manuscript.folder_root)
        ch.content = body
        ch.word_count = len(body.split())
        p.manuscript.chapters.append(ch)
    pk.set_kind(p, kind)
    if save:
        p._normalize_manuscript_roots()
        p.save_project(p.project_path)
    return p


def _said(p, text):
    return sm.spoken_text(p, text).split()


def _labels(p, text):
    return [m.name.upper() for m in sm.marks(p, text) if m.what == sm.SPEAKER]


def _write(tmp_path, name, body):
    path = tmp_path / name
    path.write_text(body, encoding="utf-8")
    return str(path)


# ── Each format round-trips ────────────────────────────────────────────

@pytest.mark.parametrize("fmt", ["srt", "vtt"])
def test_the_apps_own_captions_come_back_word_for_word(tmp_path, fmt):
    p = _project(tmp_path)
    body = pe.caption_text(p, p.manuscript.chapters[:1], fmt)
    if fmt == "vtt":
        assert "NOTE Estimated times" in body
    t = ti.read_file(_write(tmp_path, f"ep.{fmt}", body), p)
    labels = {k: ti.default_label(p, lab) for k, lab, _n, _w in t.speakers()}
    out = ti.build(p, t, labels, 0)
    assert _said(p, out) == _said(p, SCRIPT)                     # every word, in order
    assert [k for k, *_r in t.speakers()] == ["NARRATOR", "WALT", "HOST"]
    assert _labels(p, out) == ["NARRATOR", "WALT", "HOST"]       # speakers kept
    assert "NOTE" not in out and "-->" not in out


def test_an_srt_keeps_speakers_cues_and_brackets_and_times_become_headings(tmp_path):
    p = _project(tmp_path)
    t = ti.read_file(_write(tmp_path, "Cold Case ep3.srt", SRT), p)
    assert t.format == "srt" and t.end == 315.0 and t.has_times
    speakers = t.speakers()
    assert [(k, lab) for k, lab, _n, _w in speakers] == [("SPEAKER 1", "Speaker 1"),
                                                         ("WALT HENSLEY", "WALT HENSLEY")]
    labels = {"SPEAKER 1": "HOST", "WALT HENSLEY": ti.default_label(p, "WALT HENSLEY")}
    assert labels["WALT HENSLEY"] == "WALT"
    out = ti.build(p, t, labels, 300)
    assert _said(p, out) == SRT_WORDS
    assert _labels(p, out) == ["HOST", "WALT", "HOST"]
    lines = out.split("\n")
    assert lines[0] == "## 0:01" and "## 5:10" in lines
    assert "[MUSIC]" in lines                       # a cue stays a cue (not spoken)
    assert "[laughter]" in out                      # other brackets left as they are
    assert lines[1].startswith("HOST: Welcome back to Night Shift. Tonight we go")
    # None: no headings; every minute: more of them.
    assert "## " not in ti.build(p, t, labels, 0)
    assert ti.build(p, t, labels, 60).count("## ") == 2


def test_a_vtt_with_voices_tags_and_entities(tmp_path):
    p = _project(tmp_path)
    vtt = ("WEBVTT - made elsewhere\n\nSTYLE\n::cue { color: yellow }\n\n"
           "intro\n00:00.000 --> 00:02.000 align:start\n<v Host>Hi <i>there</i></v>\n\n"
           "00:02.000 --> 00:04.000\n<v Host>and welcome &amp; more</v>\n\n"
           "00:04.000 --> 00:06.000\n<v.loud Walt>Me too</v>\n")
    t = ti.read_file(_write(tmp_path, "ep.vtt", vtt), p)
    out = ti.build(p, t, {k: ti.default_label(p, lab) for k, lab, *_r in t.speakers()}, 0)
    assert out == "HOST: Hi there and welcome & more\nWALT: Me too"


def test_plain_text_reads_labels_times_and_header_lines(tmp_path):
    p = _project(tmp_path)
    t = ti.read_file(_write(tmp_path, "ep.txt", TEXT), p)
    assert [k for k, *_r in t.speakers()] == ["HOST", "MARIA LOPEZ", "SPEAKER 2"]
    out = ti.build(p, t, {"HOST": "HOST"}, 300)
    words = sm.spoken_text(p, out).replace("Maria Lopez:", " ").replace("Speaker 2:", " ")
    assert words.split() == TEXT_WORDS                           # left as written: kept
    lines = out.split("\n")
    assert lines[:2] == ["## 0:03", "HOST: Welcome back."]
    assert "Maria Lopez: I kept the log. It was cold." in lines
    assert "Note: the bridge was closed that night." in lines    # "Note:" is prose
    assert "## 5:12" in lines and "## 12:03" in lines
    assert "Speaker 2: Hello there, and goodbye." in lines


def test_the_apps_own_transcript_export_comes_back(tmp_path):
    p = _project(tmp_path)
    exported = sm.transcript_text(p, SCRIPT)
    t = ti.read_text(exported, "txt", "ep", p)
    out = ti.build(p, t, {k: ti.default_label(p, lab) for k, lab, *_r in t.speakers()}, 0)
    assert _said(p, out) == _said(p, exported)
    assert out == exported


def test_a_word_document_with_bold_labels(tmp_path):
    from docx import Document
    p = _project(tmp_path)
    d = Document()
    d.add_heading("Part one", level=1)
    para = d.add_paragraph()
    para.add_run("HOST:").bold = True
    para.add_run(" Welcome back to the show.")
    para = d.add_paragraph()
    para.add_run("Walt").bold = True
    para.add_run(": I told them twice.")
    d.add_paragraph("[00:02:00] HOST: And then?")
    path = tmp_path / "Episode 4.docx"
    d.save(str(path))
    t = ti.read_file(str(path), p)
    assert t.format == "docx"
    out = ti.build(p, t, {k: ti.default_label(p, lab) for k, lab, *_r in t.speakers()}, 300)
    assert out.split("\n") == ["## Part one", "HOST: Welcome back to the show.",
                               "WALT: I told them twice.", "## 2:00", "HOST: And then?"]
    assert ti.title_for(t) == "Episode 4"


def test_what_counts_as_a_speaker_label():
    known = {"WALT", "HOST"}
    assert ti.acceptable("Speaker 1", 1, known)
    assert ti.acceptable("WALT HENSLEY", 1, set())          # capitals
    assert ti.acceptable("Q", 1, set()) and not ti.acceptable("X", 1, set())
    assert ti.acceptable("Walt", 1, known)                  # a known name, once
    assert not ti.acceptable("Maria", 1, set())             # Title Case once: prose
    assert ti.acceptable("Maria", 2, set())                 # twice: a speaker
    for word in ("Note", "NOTE", "MUSIC", "Source"):
        assert not ti.acceptable(word, 5, set())
    assert ti.stamp_seconds("[00:12:03]".strip("[]")) == 723
    assert ti.stamp_seconds("12:03.5") == 723.5 and ti.stamp_seconds("12:73") is None


# ── A malformed file is refused, and nothing is made ───────────────────

@pytest.mark.parametrize("name, body, said", [
    ("bad.srt", "Hello, this has no times at all.\n", "no caption times"),
    ("bad2.srt", "1\n00:00:xx,000 --> 00:00:02,000\nHi\n", "Line 2"),
    ("bad3.srt", "1\n00:00:01,000 --> 00:00:02,000\nHi\n\n2\nthe times went missing\n",
     "Line 6"),
    ("bad.vtt", "00:00.000 --> 00:01.000\nHi\n", "WEBVTT"),
    ("empty.txt", "\n\n   \n", "no spoken words"),
    ("cues.txt", "[MUSIC]\n[AD BREAK]\n", "no spoken words"),
])
def test_a_malformed_file_is_refused_with_a_plain_message(tmp_path, name, body, said):
    with pytest.raises(ti.TranscriptError) as e:
        ti.read_file(_write(tmp_path, name, body))
    assert said in str(e.value)


def test_a_word_file_that_is_not_one_and_a_binary_file_are_refused(tmp_path):
    (tmp_path / "x.docx").write_bytes(b"not a zip at all")
    with pytest.raises(ti.TranscriptError) as e:
        ti.read_file(str(tmp_path / "x.docx"))
    assert "could not be opened as a Word document" in str(e.value)
    (tmp_path / "x.txt").write_bytes(b"\x00\x01\x02binary\x00")
    with pytest.raises(ti.TranscriptError) as e:
        ti.read_file(str(tmp_path / "x.txt"))
    assert "does not look like a text file" in str(e.value)
    with pytest.raises(ti.TranscriptError):
        ti.read_file(str(tmp_path / "missing.srt"))


# ── On screen ──────────────────────────────────────────────────────────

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
    me.close()
    me.deleteLater()
    background.wait_all(10000)
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()
            and "backup_" not in str(f) and "companion_state" not in str(f)}


def _accept(monkeypatch, ui, pick=None):
    seen = []

    def run(dlg):
        seen.append(dlg)
        if pick:
            pick(dlg)
        dlg.refresh()
        return True
    monkeypatch.setattr(ui, "run_dialog", run)
    return seen


def test_bring_it_in_makes_a_new_recorded_part_through_the_editor(app, tmp_path, monkeypatch):
    from src.ui import transcript_ui as ui
    p = _project(tmp_path, save=True)
    path = _write(tmp_path, "Cold Case ep3.srt", SRT)
    me = _editor(app, p)
    try:
        before = {c.id: c.content for c in p.manuscript.chapters}

        def pick(dlg):
            box = dlg.combos["SPEAKER 1"]
            box.setCurrentIndex(box.findData("HOST"))
            assert dlg.combos["WALT HENSLEY"].currentData() == "WALT"   # matched
            assert "3. “Cold Case ep3”" in dlg.made.text() and "Recorded" in dlg.made.text()
            assert "5 min 15 s by its own times" in dlg.about.text()
            assert dlg.preview.toPlainText().startswith("## 0:01\nHOST: Welcome")
        seen = _accept(monkeypatch, ui, pick)
        ch = ui.start(me.manuscript_tree, None, path)
        assert seen and ch is not None
        assert [c.id for c in p.manuscript.chapters][:2] == ["c1", "c2"]
        assert p.manuscript.chapters[-1] is ch and ch.number == 3 and ch.title == "Cold Case ep3"
        assert {c.id: c.content for c in p.manuscript.chapters[:2]} == before   # nothing over
        ce = me.current_chapter_editor
        assert ce.chapter.id == ch.id
        text = ce.editor.toPlainText()
        assert _said(p, text) == SRT_WORDS and _labels(p, text) == ["HOST", "WALT", "HOST"]
        assert series_status.status(p, None, ch) == "recorded"
        assert ti.stored(p)[ch.id] == {"format": "srt"} and ti.ear_off(p, ch.id)
        # Ctrl+Z empties it again: one edit through the editor.
        ce.editor.undo()
        assert ce.editor.toPlainText() == ""
        ce.editor.redo()
        assert _said(p, ce.editor.toPlainText()) == SRT_WORDS
        # The package and talk time read it as any script.
        from src.ai import media_package as mp
        from src.data import talk_time as tt
        assert [h for _s, h in mp.sections(p, text)] == ["0:01", "5:10"]
        assert {x.label for x in tt.talk(p, [text])} == {"HOST", "WALT"}
    finally:
        _close(app, me)


def test_the_ear_checks_are_off_for_a_transcript_until_turned_on(app, tmp_path, monkeypatch):
    from src.ui import transcript_ui as ui
    from src.ui import style_checks_menu
    p = _project(tmp_path, save=True)
    long_line = ("HOST: When the vote came in and the council, after a long night of "
                 "arguing about the pier and the money and the trucks and the gate, finally "
                 "agreed, the contract passed by one vote and nobody was happy about it.")
    path = _write(tmp_path, "ep.txt", long_line + "\n")
    me = _editor(app, p)
    try:
        _accept(monkeypatch, ui)
        ch = ui.start(me.manuscript_tree, None, path)
        ce = me.current_chapter_editor
        hl = ce.editor.writing_highlighter
        hl.set_style_kinds(set(hl._style_kinds) | {"breath"})
        para = ce.editor.toPlainText()
        assert hl._ear_off is True
        assert not [i for i in hl.style_issues_for(para) if i.kind == "breath"]
        sub = next(a.menu() for a in ce.checks_menu.actions()
                   if a.menu() is not None and a.text() == "Style checks")
        sub.aboutToShow.emit()
        act = ce._transcript_ear_action
        assert act.isVisible() and not act.isChecked()
        act.setChecked(True)                                  # the writer turns them on
        assert ti.stored(p)[ch.id] == {"format": "txt", "ear": True}
        assert hl._ear_off is False
        assert [i for i in hl.style_issues_for(para) if i.kind == "breath"]
        # Another part: the entry is hidden and its ear checks run as before.
        me.open_chapter("c1")
        app.processEvents()
        ce = me.current_chapter_editor
        assert ce.editor.writing_highlighter._ear_off is False
        sub = next(a.menu() for a in ce.checks_menu.actions()
                   if a.menu() is not None and a.text() == "Style checks")
        sub.aboutToShow.emit()
        assert not ce._transcript_ear_action.isVisible()
        assert style_checks_menu is not None
    finally:
        _close(app, me)


def test_cancel_changes_nothing_byte_for_byte(app, tmp_path, monkeypatch):
    from src.ui import transcript_ui as ui
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    p = _project(tmp_path, save=True)
    path = _write(tmp_path, "ep.srt", SRT)
    me = _editor(app, p)
    try:
        p.save_project(p.project_path)                        # one open-and-save first
        before = _files(tmp_path)
        names = [c.name for c in p.characters]

        def cancel(dlg):
            box = dlg.combos["SPEAKER 1"]
            monkeypatch.setattr(ui, "ask_name", lambda parent, s: "Maria Lopez")
            box.setCurrentIndex(box.findData(ui.NEW))           # a new person, then Cancel
            assert "Maria Lopez" in dlg.made.text()
            return False
        monkeypatch.setattr(ui, "run_dialog", cancel)
        assert ui.start(me.manuscript_tree, None, path) is None
        assert len(p.manuscript.chapters) == 2 and [c.name for c in p.characters] == names
        p.save_project(p.project_path)
        assert _files(tmp_path) == before
        assert not ti.stored(p)
    finally:
        _close(app, me)


def test_a_malformed_file_on_screen_makes_nothing(app, tmp_path, monkeypatch):
    from src.ui import transcript_ui as ui
    p = _project(tmp_path, save=True)
    me = _editor(app, p)
    try:
        said = []
        monkeypatch.setattr(ui, "tell", lambda parent, text: said.append(text))
        monkeypatch.setattr(ui, "run_dialog", lambda dlg: pytest.fail("no preview"))
        before = _files(tmp_path)
        assert ui.start(me.manuscript_tree, None,
                        _write(tmp_path, "bad.srt", "no times here\n")) is None
        assert said and "no caption times" in said[0]
        assert len(p.manuscript.chapters) == 2
        assert {k: v for k, v in _files(tmp_path).items() if k != "bad.srt"} == \
            {k: v for k, v in before.items()}
    finally:
        _close(app, me)


def test_a_new_person_is_added_and_labelled(app, tmp_path, monkeypatch):
    from src.ui import transcript_ui as ui
    p = _project(tmp_path, save=True)
    path = _write(tmp_path, "ep.txt", TEXT)
    me = _editor(app, p)
    try:
        monkeypatch.setattr(ui, "ask_name", lambda parent, suggested: suggested)

        def pick(dlg):
            box = dlg.combos["MARIA LOPEZ"]
            assert box.currentData() == ui.LEAVE                # not known: as written
            box.setCurrentIndex(box.findData(ui.NEW))
            assert dlg.new_names["MARIA LOPEZ"] == "Maria Lopez"
        _accept(monkeypatch, ui, pick)
        ch = ui.start(me.manuscript_tree, None, path)
        assert [c.name for c in p.characters] == ["Walt Hensley", "Maria Lopez"]
        text = me.current_chapter_editor.editor.toPlainText()
        assert "MARIA: I kept the log. It was cold." in text
        assert "Speaker 2: Hello there" in text                 # left as written
        assert _labels(p, text) == ["HOST", "MARIA", "MARIA"]
        assert ch.title == "ep"
    finally:
        _close(app, me)


def test_the_entry_is_on_spoken_manuscripts_only(app, tmp_path):
    from PyQt6.QtWidgets import QMenu
    from src.ui import transcript_ui as ui
    for kind, word in (("podcast", "episode"), ("video_series", "video")):
        p = _project(tmp_path / kind, kind)
        (tmp_path / kind).mkdir(exist_ok=True)
        me = _editor(app, p)
        try:
            menu, _actions = me.manuscript_tree.manuscript_menu(None)
            texts = [a.text() for a in menu.actions()]
            entry = f"＋ New {word} from a transcript…"
            assert entry in texts
            assert texts.index(entry) == len(texts) - 2           # just above ＋ New …
            tree = me.manuscript_tree
            tree._menu_target = (None, "c1")
            chmenu = QMenu()
            assert ui.add_to_chapter_menu(tree, chmenu).text() == entry
            tree._menu_target = None
        finally:
            _close(app, me)
    for kind in ("novel", "journalism", "editorial_series"):
        p = _project(tmp_path / kind, kind)
        me = _editor(app, p)
        try:
            menu, _actions = me.manuscript_tree.manuscript_menu(None)
            assert not any("transcript" in a.text() for a in menu.actions())
        finally:
            _close(app, me)


def test_a_hybrid_novel_offers_it_for_its_podcast_season_only(app, tmp_path):
    p = _project(tmp_path, "novel")
    sp = p.create_subproject("Night Shift: the podcast")
    pk.set_manuscript_kind(p, sp.id, "podcast")
    p.save_project(p.project_path)
    me = _editor(app, p)
    try:
        main, _a = me.manuscript_tree.manuscript_menu(None)
        season, _a = me.manuscript_tree.manuscript_menu(sp.id)
        assert not any("transcript" in a.text() for a in main.actions())
        assert "＋ New episode from a transcript…" in [a.text() for a in season.actions()]
    finally:
        _close(app, me)


def test_kept_by_chapter_id_and_copied_on_a_move_clash(tmp_path):
    p = _project(tmp_path, save=True)
    assert ti.mark(p, "c2", "vtt")
    assert ti.is_transcript(p, "c2") and ti.ear_off(p, "c2") and not ti.is_transcript(p, "c1")
    assert ti.copy_chapters(p, [("c2", "c9")]) is True
    assert ti.stored(p)["c9"] == {"format": "vtt"}
    assert ti.copy_chapters(p, [("c2", "c9")]) is None        # never over one there
    assert ti.set_ear(p, "c2", True) and ti.stored(p)["c2"]["ear"] is True
    assert ti.set_ear(p, "c2", False) and ti.stored(p)["c2"] == {"format": "vtt"}
    assert not ti.set_ear(p, "c1", True)                      # not a transcript
    # The kind file's other keys are kept.
    series_status.set_status(p, "c1", "published")
    ti.mark(p, "c1", "srt")
    assert series_status.status(p, None, p.manuscript.chapters[0]) == "published"


def test_the_safety_check_names_the_transcripts(tmp_path):
    sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
    import check_project_safety as cps
    p = _project(tmp_path, save=True)
    ti.mark(p, "c1", "srt")
    ti.mark(p, "c2", "txt")
    ti.set_ear(p, "c2", True)
    lines, _problems = cps.check_side_files(p, {}, {}, Path(p.project_path).parent)
    assert "transcripts: 2 part(s) brought in (1 with the ear checks on)" in lines


# ── Rule 11: nothing changes until it is used ──────────────────────────

@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_is_unchanged_byte_for_byte(app, tmp_path, kind, monkeypatch):
    import src.models.project as model
    from PyQt6.QtWidgets import QMenu
    from src.ui import transcript_ui as ui

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    p = _project(tmp_path, kind, save=True)
    path = p.project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        me = _editor(app, q)
        tree = me.manuscript_tree
        tree.manuscript_menu(None)
        tree._menu_target = (None, "c1")
        ui.add_to_chapter_menu(tree, QMenu())
        tree._menu_target = None
        ce = me.current_chapter_editor
        sub = next(a.menu() for a in ce.checks_menu.actions()
                   if a.menu() is not None and a.text() == "Style checks")
        sub.aboutToShow.emit()
        assert ce.editor.writing_highlighter._ear_off is False
        _close(app, me)
        q.save_project(path)
        pk.set_current(None)

    def files():
        return _files(tmp_path)
    round_trip()
    before = files()
    round_trip()
    assert files() == before
    kind_file = next((v for k, v in before.items() if k.endswith(".kind.json")), b"{}")
    assert b"transcripts" not in kind_file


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
            menu, _a = me.manuscript_tree.manuscript_menu(None)
            assert not any("transcript" in a.text() for a in menu.actions())
            ce = me.current_chapter_editor
            assert ce.editor.writing_highlighter._ear_off is False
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

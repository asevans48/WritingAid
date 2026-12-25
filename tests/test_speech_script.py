"""LF.8c: "Export text for a speech program…" says what it makes (a text
file, not sound), wherever it is named, and opens the window it opened before."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PyQt6.QtWidgets import QFileDialog, QLabel, QMenu, QMessageBox, QPushButton  # noqa: E402

from src.models import project_kind as pk  # noqa: E402
from src.ui import enhanced_text_editor as ete, layout_words as words, speech_file, write_menu  # noqa: E402
from src.ui.kind_words import kids  # noqa: E402
from test_write_menu import TEXT, _select, app, ce  # noqa: E402,F401


@pytest.fixture
def shown(monkeypatch):
    """Each window as it would open: (its text, itself)."""
    out = []
    monkeypatch.setattr(ete.EnhancedTextEditor, "is_tts_available", lambda self: True)
    monkeypatch.setattr(ete.TTSDocumentGeneratorDialog, "exec",
                        lambda self: out.append((self.text, self)))
    return out


def _find(menu, label):
    for a in menu.actions():
        if a.text() == label:
            return a
        if a.menu() is not None:
            found = _find(a.menu(), label)
            if found is not None:
                return found


def test_both_entries_open_the_same_window(ce, shown):  # noqa: F811
    entry = next(a for a in ce.tts_speak_btn.menu().actions() if words.SPEECH_SCRIPT in a.text())
    entry.trigger()
    _select(ce, 0, 12)
    menu = write_menu.build(ce, ce.editor.cursorRect().center())
    _find(menu, words.SPEECH_SELECTION).trigger()
    assert [t for t, _w in shown] == [TEXT, TEXT[:12]]


def test_the_window_says_it_is_a_text_file_and_not_sound(ce, shown):  # noqa: F811
    ce._tts_generate_document()
    dlg = shown[0][1]
    assert dlg.windowTitle() == "Export text for a speech program"
    said = " ".join(l.text() for l in kids(dlg, QLabel))
    assert "makes a text file" in said and "does not make sound" in said
    assert "Export Audio Book in the File menu" in said
    assert "Make the text file" in [b.text() for b in kids(dlg, QPushButton)]


def test_it_names_the_file_menus_entry_as_the_kind_does(ce, shown, monkeypatch):  # noqa: F811
    ce.project.project_kind = "podcast"
    pk.set_current(ce.project)
    try:
        ce._tts_generate_document()
        said = " ".join(l.text() for l in kids(shown[0][1], QLabel))
        assert "Export Audio Show in the File menu" in said
        assert pk.say(ce.project, "Export &Audio Book...") == "Export &Audio Show..."
    finally:
        pk.set_current(None)


def test_what_it_makes_is_as_before(ce, shown, tmp_path, monkeypatch):  # noqa: F811
    told, out = [], tmp_path / "scripts"
    monkeypatch.setattr(speech_file, "folder", lambda: out)
    monkeypatch.setattr(QMessageBox, "information", staticmethod(lambda *a: told.append(a[1:])))
    monkeypatch.setattr(QFileDialog, "getSaveFileName",     # LF.13: saved as it was offered
                        staticmethod(lambda _p, _t, offered, *_f: (offered, "")))
    ce._tts_generate_document()
    shown[0][1]._generate_document()
    made = list(out.iterdir())
    assert len(made) == 1 and made[0].name.endswith("_tts.txt")
    assert "Speaker 1:" in made[0].read_text(encoding="utf-8")
    assert told[0][0] == "Text file made" and str(made[0]) in told[0][1]


# ── LF.13: named for what it holds, and never written over unasked ──────

@pytest.mark.parametrize("title, name", [
    ("The Pier", "The Pier_tts.txt"),
    ("Élodie’s café", "Élodie’s café_tts.txt"),
    ('3/4: "Who\\Why?" <a|b*>', "3 4 Who Why a b_tts.txt"),
    ("  ..Adrift..  ", "Adrift_tts.txt"),
    ("Two\nlines\tand\x00more", "Two lines and more_tts.txt"),
    ("../../elsewhere", "elsewhere_tts.txt"),
    ("???", "Chapter 4_tts.txt"),
    ("", "Chapter 4_tts.txt"),
])
def test_a_title_makes_a_name_every_disk_takes(title, name):
    assert speech_file.file_name(title, "Chapter 4") == name


def test_a_long_title_makes_a_name_that_is_not_too_long():
    assert len(speech_file.file_name("a word " * 60)) <= 80
    assert "  " not in speech_file.file_name("a word " * 60) and " _" not in speech_file.file_name("a word " * 60)
    assert len(speech_file.file_name("🌊" * 200).encode("utf-8")) <= 255


@pytest.mark.parametrize("kind, title, offered", [
    ("novel", "The Pier", "The Pier_tts.txt"),
    ("novel", "", "Chapter 7_tts.txt"),
    ("podcast", "", "Episode 7_tts.txt"),
])
def test_the_name_offered_is_the_open_parts(ce, shown, tmp_path, monkeypatch, kind, title, offered):  # noqa: F811
    asked = []
    monkeypatch.setattr(speech_file, "folder", lambda: tmp_path)
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda _p, _t, path, *_f: asked.append(Path(path)) or ("", "")))
    ce.project.project_kind = kind
    pk.set_current(ce.project)
    ce.chapter.title, ce.chapter.number = title, 7
    try:
        ce._tts_generate_document()
        ce._tts_generate_from_selection(TEXT[:12])
        for _text, dlg in shown:
            assert offered in " ".join(l.text() for l in kids(dlg, QLabel))
            dlg._generate_document()
        assert asked == [tmp_path / offered] * 2
    finally:
        pk.set_current(None)


def test_nothing_is_written_until_the_save_window_has_answered(ce, shown, tmp_path, monkeypatch):  # noqa: F811
    """Rule 15: a file already there is the save window's to ask about. Cancelled, it
    is as it was; answered, only the file named is written, under any name typed."""
    tmp_path = tmp_path / "texts"
    tmp_path.mkdir()
    answers = ["", str(tmp_path / "my own name.md")]
    told, name = [], "The Pier_tts.txt"
    ce.chapter.title = "The Pier"
    (tmp_path / name).write_text("the writer's own", encoding="utf-8")
    monkeypatch.setattr(speech_file, "folder", lambda: tmp_path)
    monkeypatch.setattr(QMessageBox, "information", staticmethod(lambda *a: told.append(a[1:])))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (
        k == {} and len(a) == 4 and answers.pop(0), "")))        # no option that stops it asking
    ce._tts_generate_document()
    dlg = shown[0][1]
    dlg._generate_document()
    assert [p.name for p in tmp_path.iterdir()] == [name] and told == [] and dlg.result() == 0
    dlg._generate_document()
    assert (tmp_path / name).read_text(encoding="utf-8") == "the writer's own"
    assert "Speaker 1:" in (tmp_path / "my own name.md").read_text(encoding="utf-8")
    assert sorted(p.name for p in tmp_path.iterdir()) == [name, "my own name.md"] and answers == []


@pytest.fixture
def places(tmp_path, monkeypatch):
    """Documents, two folders to save in, and nothing remembered."""
    made = [tmp_path / n for n in ("Documents", "Stick", "Other")]
    for f in made:
        f.mkdir()
    monkeypatch.setattr(speech_file, "_documents", lambda: made[0])
    monkeypatch.setattr(QMessageBox, "information", staticmethod(lambda *a: None))
    speech_file._settings().remove(speech_file.KEY)
    yield made
    speech_file._settings().remove(speech_file.KEY)


def test_the_window_opens_where_the_last_text_was_saved(ce, shown, places, monkeypatch):  # noqa: F811
    documents, stick, other = places
    offered, answers = [], [None, stick, None, other]
    def window(_p, _t, path, *_f):
        offered.append(Path(path).parent)
        into = answers.pop(0)
        return (str(into / "a name.txt") if into else "", "")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(window))
    kept = []
    for _ in range(4):
        ce._tts_generate_document()
        shown[-1][1]._generate_document()
        kept.append(speech_file._settings().value(speech_file.KEY))
    assert offered == [documents, documents, stick, stick]
    assert kept == [None, str(stick), str(stick), str(other)]            # Cancel writes nothing
    assert str(stick) in shown[-1][1].output_label.text()                # and the window says where


def test_a_text_that_could_not_be_saved_is_not_remembered(ce, shown, places, monkeypatch):  # noqa: F811
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *a: (str(places[1]), "")))       # a folder: refused
    monkeypatch.setattr(QMessageBox, "critical", staticmethod(lambda *a: None))
    ce._tts_generate_document()
    shown[0][1]._generate_document()
    assert speech_file._settings().value(speech_file.KEY) is None


def test_a_folder_that_has_gone_is_not_offered_and_none_is_made(places, monkeypatch):
    documents, stick, _other = places
    speech_file.saved(stick / "a name.txt")
    assert speech_file.folder() == stick
    stick.rmdir()
    assert speech_file.folder() == documents and not stick.exists()
    documents.rmdir()
    assert speech_file.folder() == Path.home() and not documents.exists()


@pytest.mark.parametrize("nonsense", ["", "somewhere", "bad\x00name", 7, ["a", "b"], "a file"])
def test_a_folder_that_makes_no_sense_is_ignored(places, nonsense):
    if nonsense == "a file":
        (places[1] / "a file").write_text("x", encoding="utf-8")
        nonsense = str(places[1] / "a file")
    speech_file._settings().setValue(speech_file.KEY, nonsense)
    assert speech_file.folder() == places[0]


def test_the_entry_fits_a_panels_width(app):  # noqa: F811
    from src.ui.styles import get_modern_style
    menu = QMenu()
    menu.setStyleSheet(get_modern_style())                  # sized as the app draws it
    menu.addAction(f"🎙 {words.SPEECH_SCRIPT}")
    menu.ensurePolished()
    assert menu.sizeHint().width() <= 300


def test_the_chats_help_says_where_it_is():
    from src.ai.agent_suite import AgentSuite
    said = AgentSuite._get_tts_generation_help(None)
    assert words.SPEECH_SCRIPT in said and words.SPEECH_SELECTION in said
    assert "does not make sound" in said and "Read aloud ▾" in said

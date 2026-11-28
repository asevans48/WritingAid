"""D.8 One look, third session (27 Nov 2026): the Training Studio, the Model
Hub, the AI assistant sidebar and the Video Studio's editors.

One coloured button a screen (the Enter / OK / Save one), the rest plain;
buttons that remove stay red; colours from PALETTE. Also two look fixes
from U.3b: the Revisions window's Close no longer looks disabled, and the
corpus library's download log folds behind a heading on a short screen.
"""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from src.ui.styles import get_modern_style
    before = app.styleSheet()
    app.setStyleSheet(get_modern_style())
    yield app
    app.setStyleSheet(before)


@pytest.fixture
def db(tmp_path, monkeypatch):
    """The Training Studio's database, in a scratch folder."""
    import src.ui.training_tool_window as tt
    path = tmp_path / "rephrase_history.db"
    monkeypatch.setattr(tt, "DEFAULT_DB_PATH", path)
    return path


def _coloured(widget):
    from PyQt6.QtWidgets import QPushButton
    from src.ui.ui_kit import PRIMARY_BUTTON, full_text
    return [full_text(b) for b in widget.findChildren(QPushButton)
            if b.styleSheet().startswith(PRIMARY_BUTTON) and b.isVisibleTo(widget)]


def _red(widget):
    from PyQt6.QtWidgets import QPushButton
    from src.ui.ui_kit import REMOVE_BUTTON, full_text
    return [full_text(b) for b in widget.findChildren(QPushButton)
            if b.styleSheet().startswith(REMOVE_BUTTON)]


def test_each_training_studio_step_has_one_coloured_button(app, db):
    from src.ui.training_tool_window import TrainingToolWindow
    w = TrainingToolWindow()
    pages = [w.stack.widget(i) for i in range(w.stack.count())]
    assert _coloured(pages[0]) == ["➕ Add Data…"]          # Build Recipe and Fix Data are plain
    assert _coloured(pages[1]) == []
    assert _coloured(pages[2]) == ["▶ Start Training"]      # Train on Modal is plain
    assert _red(pages[2]) == ["⏹ Cancel Modal run"]         # stops a paid run: stays red
    # The rating panel above it (💾 Save test, also in the Model Hub) is plain.
    assert _coloured(pages[3]) == ["✓ Done — Save & Close"]
    w.deleteLater()


def test_the_corpus_library_colours_only_download(app, db):
    from src.ui.training_tool_window import _CorpusLibraryDialog
    from src.ui.ui_kit import PALETTE
    dlg = _CorpusLibraryDialog(db)
    assert _coloured(dlg) == ["⬇ Download checked"]
    # Both 🎯 Smart Pick buttons stay (an open question) but lose their violet.
    from PyQt6.QtWidgets import QPushButton
    picks = [b for b in dlg.findChildren(QPushButton) if "Smart Pick" in b.text()]
    assert len(picks) == 2
    assert all(PALETTE["violet_tint"] not in b.styleSheet() for b in picks)
    dlg.deleteLater()


def test_the_library_log_folds_on_a_short_screen_and_remembers(app, monkeypatch):
    from PyQt6.QtWidgets import QPlainTextEdit, QPushButton, QVBoxLayout, QWidget
    from src.ui import fold_log

    def build():
        host = QWidget()
        lay = QVBoxLayout(host)
        box = QPlainTextEdit()
        lay.addWidget(box)
        return host, box, fold_log.fold_log(box)

    monkeypatch.setattr(fold_log, "_screen_is_short", lambda w: True)
    host, box, heading = build()
    assert host.layout().indexOf(heading) == 0                 # the heading sits above the log
    assert not box.isVisibleTo(host) and heading.text() == "▸  Download log"
    assert not host.findChildren(QPushButton)                  # a heading, not another button
    heading.clicked.emit()                                     # the writer opens it
    assert box.isVisibleTo(host) and heading.text() == "▾  Download log"
    host2, box2, _ = build()                                   # remembered, though the screen is short
    assert box2.isVisibleTo(host2)

    monkeypatch.setattr(fold_log, "_screen_is_short", lambda w: False)
    from src.ui import ui_kit
    ui_kit._settings().remove("corpus_library/log_open")
    host3, box3, _ = build()                                   # a tall screen starts open
    assert box3.isVisibleTo(host3)


def test_the_revisions_window_close_is_plain(app, tmp_path):
    from PyQt6.QtWidgets import QPushButton
    from src.models.project import Chapter
    from src.ui.revision_dialog import RevisionDialog
    from src.ui.ui_kit import PALETTE
    ch = Chapter(id="c1", number=1, title="One", content="Some words here.")
    dlg = RevisionDialog(ch, tmp_path, "Some words here.")
    close = next(b for b in dlg.findChildren(QPushButton) if b.text() == "Close")
    assert f"background: {PALETTE['surface']}" in close.styleSheet()
    assert PALETTE["surface_hover"] in close.styleSheet() and "color: white" not in close.styleSheet()
    assert _coloured(dlg) == ["Snapshot Current Draft"]
    assert _red(dlg) == ["Delete Selected"]
    dlg.deleteLater()


def test_the_assistant_colours_only_send(app):
    from src.ui.chat_widget import ChatWidget
    from src.ui.ui_kit import PALETTE
    w = ChatWidget()
    assert _coloured(w) == ["Send"]
    assert PALETTE["primary"] not in w.header_frame.styleSheet()   # the header bar is quiet
    w.deleteLater()


def test_the_studio_editors_chat_send_is_plain(app):
    """The scene editor's and an action's coloured button is Save; the chat
    panel's Send is plain (same size rules as before)."""
    from src.ui.video_studio.conversation_panel import CreativeConversationPanel
    from src.ui.ui_kit import PRIMARY_BUTTON
    panel = CreativeConversationPanel()
    assert not panel._send_btn.styleSheet().startswith(PRIMARY_BUTTON)
    panel.deleteLater()


def test_stay_plain_keeps_enter_and_drops_the_colour(app):
    from PyQt6.QtWidgets import QDialog, QHBoxLayout, QPushButton
    from src.ui.ui_kit import make_main, stay_plain
    dlg = QDialog()
    row = QHBoxLayout(dlg)
    close = stay_plain(QPushButton("Close"))
    save = make_main(QPushButton("Save"))
    row.addWidget(close)
    row.addWidget(save)
    assert close.autoDefault() and "border: 1px solid" in close.styleSheet()


def test_make_remove_is_the_size_of_make_main(app):
    from PyQt6.QtWidgets import QPushButton
    from src.ui.ui_kit import make_main, make_remove
    assert (make_remove(QPushButton("🗑 Drop"), bold=True).sizeHint()
            == make_main(QPushButton("🗑 Drop"), pad="6px 14px", bold=True).sizeHint())

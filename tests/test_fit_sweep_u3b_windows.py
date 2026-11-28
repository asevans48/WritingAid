"""U.3b, second session: the windows that open on something now fit too.

The harness opens 111 more windows on samples (``scripts/harness_windows.py``:
the Video Studio's editors, the Training Studio's dialogs, Write's, Plot's
and World's editors …). Each opens within a 1024 × 600 screen and at
150 %, keeps its Save / Close / OK visible, scrolls what does not fit, and
its rows follow the writer's rule: details wrap, titles elide, buttons
take shorter words and then wrap. Two shared parts were added to
``ui_kit``: ``wrap_details`` and ``flow_row``.
"""

import importlib.util
import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from src.ui.styles import get_modern_style
    before = app.styleSheet()
    app.setStyleSheet(get_modern_style())          # sizes as the app draws them
    yield app
    app.setStyleSheet(before)


@pytest.fixture(autouse=True)
def own_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))


def _settle(app, rounds=6):
    for _ in range(rounds):
        app.processEvents()


def _harness():
    spec = importlib.util.spec_from_file_location("screen_harness",
                                                  ROOT / "scripts" / "screen_harness.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _button_row(*words, close=True):
    """A dialog with a row of buttons, a stretch, then Close."""
    from PyQt6.QtWidgets import QDialog, QHBoxLayout, QPushButton, QTextEdit, QVBoxLayout
    dlg = QDialog()
    outer = QVBoxLayout(dlg)
    outer.addWidget(QTextEdit())
    row = QHBoxLayout()
    buttons = [QPushButton(w) for w in words]
    for b in buttons:
        row.addWidget(b)
    row.addStretch()
    end = QPushButton("Close")
    if close:
        row.addWidget(end)
    outer.addLayout(row)
    return dlg, row, buttons, end


# ── The shared parts ────────────────────────────────────────────────────

def test_details_wrap_and_titles_do_not(app):
    from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget
    from src.ui.ui_kit import ElidedLabel, FlowLayout, wrap_details
    host = QWidget()
    lay = QVBoxLayout(host)
    hint = QLabel("Break the scene into discrete actions. Each action becomes one shot "
                  "inside the video, or one image in the slide deck.")
    rich = QLabel("<i>Drag on the audio bar to select a range. Right-click the audio to "
                  "trim, reduce noise, or apply other transforms.</i>")
    short = QLabel("Chapter:")
    title = ElidedLabel("The Night the Harbour Lanterns Burned Down to the Waterline, again")
    in_row = QLabel("A label in a wrapping row keeps to one line, as its row arranges it.")
    row = FlowLayout()
    row.addWidget(in_row)
    for w in (hint, rich, short, title):
        lay.addWidget(w)
    lay.addLayout(row)
    wide = hint.minimumSizeHint().width()
    assert wrap_details(host) == 2
    assert hint.wordWrap() and rich.wordWrap()
    assert not short.wordWrap() and not title.wordWrap() and not in_row.wordWrap()
    assert hint.minimumSizeHint().width() < wide // 2     # no longer sets the window's width
    host.deleteLater()


def test_a_wrapped_row_keeps_close_on_the_right_and_wraps_the_rest(app):
    from src.ui.ui_kit import FlowLayout, flow_row
    dlg, row, buttons, close = _button_row("⬇ Download checked", "🎯 Use checked for training",
                                           "➕ Add Custom URL…", "📁 Add Local Folder / Zip…",
                                           "🗑 Remove highlighted")
    before = dlg.minimumSizeHint().width()
    flow = flow_row(row)
    assert isinstance(flow, FlowLayout)
    assert row.indexOf(close) >= 0 and flow.indexOf(close) < 0      # Close stays in the row
    assert dlg.minimumSizeHint().width() < before / 2
    dlg.resize(1400, 300)
    dlg.show()
    _settle(app)
    assert len({b.geometry().top() for b in buttons}) == 1          # room: one line, as before
    assert close.geometry().left() > max(b.geometry().right() for b in buttons)
    dlg.resize(420, 300)
    _settle(app)
    assert len({b.geometry().top() for b in buttons}) > 1           # narrow: it wraps
    assert all(b.width() + 2 >= b.minimumSizeHint().width() for b in buttons)
    assert close.isVisible() and close.geometry().right() <= dlg.width()
    dlg.close()


def test_short_words_come_before_wrapping_and_go_when_there_is_room(app):
    from src.ui.ui_kit import flow_row, full_text, short_label
    dlg, row, buttons, close = _button_row("↑ Move up", "↓ Move down", "🗑 Remove group")
    for b, s in zip(buttons, ("↑ Up", "↓ Down", "🗑 Remove")):
        short_label(b, s)
    flow_row(row)
    dlg.resize(1000, 300)
    dlg.show()
    _settle(app)
    assert [b.text() for b in buttons] == ["↑ Move up", "↓ Move down", "🗑 Remove group"]
    full = sum(b.sizeHint().width() for b in buttons)
    dlg.resize(full + close.sizeHint().width() - 20, 300)
    _settle(app)
    assert [b.text() for b in buttons] == ["↑ Up", "↓ Down", "🗑 Remove"]
    assert len({b.geometry().top() for b in buttons}) == 1          # short words, still one line
    assert buttons[2].toolTip().startswith("🗑 Remove group")       # the full name heads the tip
    assert [full_text(b) for b in buttons] == ["↑ Move up", "↓ Move down", "🗑 Remove group"]
    dlg.resize(1000, 300)
    _settle(app)
    assert buttons[1].text() == "↓ Move down"
    dlg.close()


def test_a_row_whose_stretch_follows_its_title_wraps_whole(app):
    from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget
    from src.ui.ui_kit import FlowLayout, flow_row
    host = QWidget()
    row = QHBoxLayout(host)
    row.addWidget(QLabel("Audio tracks: 1"))
    row.addStretch()
    buttons = [QPushButton(t) for t in ("🎬 Preview", "➕ Add audio track", "⟲ Reset timeline",
                                        "🗑 Remove all images from timeline")]
    for b in buttons:
        row.addWidget(b)
    flow = flow_row(row, keep_right=False)
    assert all(flow.indexOf(b) >= 0 for b in buttons)
    assert host.minimumSizeHint().width() < 400
    host.deleteLater()


def test_scroll_dialog_keeps_a_wrapping_row_and_a_lone_close_below(app):
    from PyQt6.QtWidgets import QPushButton
    from src.ui.ui_kit import flow_row, scroll_dialog
    dlg, row, buttons, close = _button_row("Test Voice", "Stop")
    flow_row(row)
    area = scroll_dialog(dlg, 600, 900)
    assert not area.widget().isAncestorOf(close)
    assert not any(area.widget().isAncestorOf(b) for b in buttons)
    dlg2, _row, _b, _c = _button_row("Rate", close=False)
    lone = QPushButton("Close")
    dlg2.layout().addStretch()
    dlg2.layout().addWidget(lone)                          # a Close button on its own line
    area2 = scroll_dialog(dlg2, 400, 900)
    assert not area2.widget().isAncestorOf(lone)
    for d in (dlg, dlg2):
        d.deleteLater()


# ── Windows fixed in place ─────────────────────────────────────────────

def test_the_hop_managers_scene_name_elides_and_its_help_wraps(app):
    from src.ui.ui_kit import ElidedLabel
    from src.ui.video_studio.hop_manager_dialog import HopManagerDialog
    from src.video_studio.models import Scene, VideoStudio
    name = "The Night the Harbour Lanterns Burned Down to the Waterline"
    studio = VideoStudio(scenes=[Scene(id="s1", name=name), Scene(id="s2", name="Dawn")])
    dlg = HopManagerDialog(studio, "s1")
    titles = [w for w in dlg.findChildren(ElidedLabel) if name in w.text()]
    assert titles, "the scene's name is a title"
    assert dlg.minimumSizeHint().width() < 600                # was 1,031
    dlg.deleteLater()


def test_the_package_modes_read_under_their_buttons_and_still_pick_them(app, tmp_path):
    from PyQt6.QtWidgets import QLabel
    from src.models.project import WriterProject
    from src.ui.llm_package_dialog import LLMPackageImportDialog
    dlg = LLMPackageImportDialog(tmp_path, WriterProject(name="Sample"))
    assert dlg._update_radio.isChecked()
    words = [w for w in dlg.findChildren(QLabel) if w.text().startswith("New entities are still")]
    assert words and words[0].wordWrap()
    words[0].mousePressEvent(None)                             # clicking the words picks it
    assert dlg._overwrite_radio.isChecked()
    assert dlg.minimumSizeHint().width() < 700                 # was 1,306
    dlg.deleteLater()


def test_the_studio_chat_buttons_are_as_wide_as_their_words(app):
    from PyQt6.QtWidgets import QPushButton
    from src.ui.video_studio.conversation_panel import CreativeConversationPanel
    panel = CreativeConversationPanel()
    panel.resize(500, 400)
    panel.show()
    _settle(app)
    for b in panel.findChildren(QPushButton):
        if b.isVisible() and b.text():
            assert b.width() + 2 >= b.minimumSizeHint().width(), b.text()
    panel.close()


# ── The harness ─────────────────────────────────────────────────────────

def test_the_windows_are_in_the_harness_with_samples():
    h = _harness()
    assert len(h.WINDOW_SCREENS) >= 100
    for name in ("vs_slide_editor", "vs_group_editor", "vs_scene_editor", "tt_library",
                 "tt_project_import", "w_search", "w_revisions", "wb_map_settings"):
        assert h.SCREENS[name][0] == "dialog"
    baseline = json.loads((ROOT / "docs" / "publishing" / "screens_baseline.json").read_text())
    assert set(h.WINDOW_SCREENS) <= set(baseline["screens"])


@pytest.mark.parametrize("size", [(1024, 600, 1.0), (1440, 900, 1.5)])
def test_every_window_fits_the_small_screens(tmp_path, size):
    h = _harness()
    names = list(h.WINDOW_SCREENS)
    tag = h._tag(*size)
    report = h.run(names, tmp_path, sizes=[size])[tag]
    assert "_error" not in report, report
    width = int(size[0] / size[2])
    for name in names:
        info = report["screens"][name]
        assert "error" not in info, (name, info)
        assert info["problems"] == [], (name, info["problems"])
        w, ht = info["window"]
        assert w <= width - 40 and ht <= 540, (name, info["window"])   # within the screen


def test_the_windows_counts_hold(tmp_path):
    h = _harness()
    baseline = json.loads((ROOT / "docs" / "publishing" / "screens_baseline.json").read_text())
    names = list(h.WINDOW_SCREENS)
    report = h.run(names, tmp_path, sizes=[h.COUNT_AT])[h._tag(*h.COUNT_AT)]
    assert h.compare_counts(report["counts"], baseline) == []
    for name in names:
        assert report["counts"]["screens"][name]["buttons"] == baseline["screens"][name]["buttons"]

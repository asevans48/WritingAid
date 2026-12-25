"""U.1: the shared interface parts."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

QWIDGETSIZE_MAX = (1 << 24) - 1


@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


@pytest.fixture
def kit(app):
    import src.ui.ui_kit as kit
    return kit


def _avail():
    from PyQt6.QtGui import QGuiApplication
    return QGuiApplication.primaryScreen().availableGeometry()


# ── Fitting the screen ──────────────────────────────────────────────────

def test_fit_to_screen_never_exceeds_the_screen(kit):
    from PyQt6.QtWidgets import QWidget
    w = QWidget()
    size = kit.fit_to_screen(w, 10_000, 10_000)
    assert size.width() <= _avail().width() - 40 and size.height() <= _avail().height() - 60
    assert (w.width(), w.height()) == (size.width(), size.height())


def test_fit_to_screen_keeps_a_minimum(kit):
    from PyQt6.QtWidgets import QWidget
    w = QWidget()
    assert (kit.fit_to_screen(w, 100, 100).width(), w.height()) == (480, 360)


def test_size_class(kit):
    from PyQt6.QtWidgets import QWidget
    w = QWidget()
    for width, expected in ((1024, "narrow"), (1440, "normal"), (2560, "wide")):
        w.resize(width, 600)
        assert kit.size_class(w) == expected


def test_window_comes_back_where_it_was(kit):
    from PyQt6.QtWidgets import QWidget
    a = QWidget()
    assert kit.remember_geometry(a, "test/win") is False      # nothing saved yet
    a.resize(500, 400)
    a.move(30, 40)
    a.show()
    a.close()                                                  # saves on close
    b = QWidget()
    assert kit.remember_geometry(b, "test/win") is True
    assert (b.width(), b.height(), b.x(), b.y()) == (500, 400, 30, 40)


_THROWN_AWAY_IN_A_RING = """
import gc
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QMainWindow, QWidget
app = QApplication([])
from src.ui import {module}
class Ring:
    pass
for _ in range(200):
    r = Ring(); m = QMainWindow(); m.r = r; r.m = m      # a ring, as a window makes
    {make}
    del r, m, b
gc.collect()
print("whole")
"""

_MAKE = {        # what is imported, and the window made; each ended the process before the mend
    "window beside": ("beside_window", "b = beside_window.window_of(m, make=True); b.show()"),
    "stack when narrow": ("ui_kit", "b = QWidget(); m.setCentralWidget(b); "
                                    "ui_kit.stack_when_narrow(QHBoxLayout(b), b, 500); m.show()"),
}


@pytest.mark.parametrize("what", sorted(_MAKE))
def test_a_window_thrown_away_in_a_ring_does_not_end_the_app(what):
    """S.24b: Python emptied the keeper (``_GeometryKeeper``, and
    ``_StackWhenNarrow``) while Qt still sent it the window's Hide event; the
    keeper read ``self.window`` and PyQt ended the process. Both ended it
    before the mend. Run apart, since the fault ends the process; window
    positions go to the scratch folder."""
    import subprocess
    import sys
    import tempfile
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as home:
        env = dict(os.environ, HOME=home, QT_QPA_PLATFORM="offscreen", PYTHONPATH=str(root),
                   WRITINGAID_SCRATCH_SETTINGS=str(Path(home) / "settings"),
                   WRITINGAID_THEME="nocturne")     # the app's own: in Light it came through
        out = subprocess.run([sys.executable, "-c", _THROWN_AWAY_IN_A_RING.format(module=_MAKE[what][0], make=_MAKE[what][1])],
                             env=env, cwd=str(root), capture_output=True, text=True, timeout=120)
    assert out.returncode == 0 and out.stdout.strip().endswith("whole"), out.stderr[-1500:]


def test_an_emptied_keeper_does_nothing_and_lets_go(kit):
    """A keeper whose attributes Python has emptied saves nothing, raises
    nothing and stops watching; a whole one still saves on hide."""
    from PyQt6.QtCore import QEvent
    from PyQt6.QtWidgets import QWidget
    w = QWidget()
    kit.remember_geometry(w, "test/emptied")
    keeper = next(k for k in w.children() if k.inherits("QObject") and hasattr(k, "key"))
    w.resize(510, 410)
    w.move(31, 41)
    w.show()
    w.hide()                                                    # a whole keeper saves
    assert kit._settings().value("test/emptied/rect") is not None
    kit._settings().remove("test/emptied")
    keeper.__dict__.clear()                                     # as Python's collector leaves it
    hide = QEvent(QEvent.Type.Hide)
    assert keeper.eventFilter(w, hide) is False                 # no AttributeError
    assert kit._settings().value("test/emptied/rect") is None   # nothing saved
    keeper.window, keeper.key = w, "test/emptied"                # whole again, but let go:
    w.show()
    w.hide()                                                    # Qt no longer calls it
    assert kit._settings().value("test/emptied/rect") is None


def _the_four(what, monkeypatch):
    """One of the four filters of question S.24b (a), whole, on a part of its
    own; with the call that counts what it does when whole, and the event."""
    from types import SimpleNamespace
    from PyQt6.QtCore import QEvent, QObject, QSize
    from PyQt6.QtCore import QChildEvent
    from PyQt6.QtGui import QResizeEvent
    from PyQt6.QtWidgets import QTextEdit, QWidget
    done = []
    if what == "grow with text":
        from src.ui.ui_kit import _GrowWithText
        part = QTextEdit()
        f = _GrowWithText(part, 3)
        f.fit = lambda: done.append(1)
        return part, f, QEvent(QEvent.Type.FontChange), done, {"edit": part, "max_lines": 3, "_busy": False}
    if what == "the list's room":
        from src.ui import chapters_away
        part = QWidget()
        f = chapters_away._Watch(part)
        monkeypatch.setattr(chapters_away, "place", lambda mw: done.append(1))
        return part, f, QResizeEvent(QSize(300, 200), QSize(200, 200)), done, {"mw": part}
    if what == "the list's strip":
        from src.ui import list_strip
        part = QWidget()
        me = SimpleNamespace(left_panel=part)
        f = list_strip._Follow(me)
        monkeypatch.setattr(list_strip, "sync", lambda m: done.append(1))
        return part, f, QEvent(QEvent.Type.ShowToParent), done, {"me": me, "panel": part}
    from src.ui import screen_rows                     # the list of screens, without its window
    part, head = QWidget(), QWidget()
    f = screen_rows.ScreenRows.__new__(screen_rows.ScreenRows)
    QObject.__init__(f, part)
    f.mw, f.head, f._stack = part, head, None
    monkeypatch.setattr(screen_rows, "soon", lambda *a, **k: done.append(1))
    return part, f, QChildEvent(QEvent.Type.ChildRemoved, head), done, {"mw": part, "head": head, "_stack": None}


@pytest.mark.parametrize("what", ["grow with text", "the list's room", "the list's strip", "the list of screens"])
def test_the_other_four_filters_look_first_too(app, what, monkeypatch):
    """Question S.24b (a), taken by the writer: an emptied filter does
    nothing, raises nothing and lets go; a whole one works as before."""
    from PyQt6.QtWidgets import QApplication
    part, f, event, done, whole = _the_four(what, monkeypatch)
    part.installEventFilter(f)
    QApplication.sendEvent(part, event)                         # whole: it does its work
    assert done, "a whole filter did nothing"
    done.clear()
    f.__dict__.clear()                                          # as Python's collector leaves it
    assert f.eventFilter(part, event) is False                  # no AttributeError
    assert not done
    f.__dict__.update(whole)                                    # whole again, but let go:
    if what == "grow with text":
        f.fit = lambda: done.append(1)
    QApplication.sendEvent(part, event)
    assert not done                                             # Qt no longer calls it


def test_window_whose_monitor_is_gone_opens_on_a_visible_screen(kit):
    from PyQt6.QtWidgets import QWidget
    s = kit._settings()
    s.setValue("test/gone/rect", [9000, 9000, 600, 400])       # far off any screen
    s.setValue("test/gone/screen", "Monitor that was unplugged")
    s.sync()
    w = QWidget()
    assert kit.remember_geometry(w, "test/gone") is False
    assert _avail().intersects(w.geometry())


def test_damaged_saved_position_is_ignored(kit):
    from PyQt6.QtWidgets import QWidget
    s = kit._settings()
    s.setValue("test/bad/rect", ["not", "numbers"])
    s.sync()
    w = QWidget()
    assert kit.remember_geometry(w, "test/bad") is False      # no error, just fitted


# ── Scrolling and parts ────────────────────────────────────────────────

def test_scrollable(kit):
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QScrollArea, QWidget
    content = QWidget()
    area = kit.scrollable(content)
    assert isinstance(area, QScrollArea) and area.widget() is content
    assert area.widgetResizable()
    assert area.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded


def test_collapsible_section_still_importable_from_the_companion(kit):
    from src.ui.companion_panel import CollapsibleSection
    assert CollapsibleSection is kit.CollapsibleSection


def test_collapsible_section_opens_closes_and_reports(kit):
    sec = kit.CollapsibleSection("Notes", "notes")
    seen = []
    sec.toggled.connect(lambda key, collapsed: seen.append((key, collapsed)))
    sec.header.click()
    assert not sec.is_open() and seen == [("notes", True)]
    sec.set_open(True)                      # quiet: no signal
    assert sec.is_open() and seen == [("notes", True)]
    sec.set_count(3)
    assert "(3)" in sec.header.text()


def test_parts_build_and_hold_no_fixed_heights(kit):
    parts = [kit.card(), kit.status_chip("Line", "line"), kit.section_header("THIS CHAPTER"),
             kit.primary_button("Run"), kit.empty_state("Nothing yet — run a check."),
             kit.CollapsibleSection("A", "a")]
    for part in parts:
        assert part.maximumHeight() == QWIDGETSIZE_MAX, type(part).__name__
        assert part.minimumHeight() == 0, type(part).__name__


def test_primary_button_is_the_default_action(kit):
    btn = kit.primary_button("Run")
    assert btn.isDefault() and "}}" not in btn.styleSheet()


# ── Colours ─────────────────────────────────────────────────────────────

def test_every_style_check_has_its_own_colour(kit):
    from src.utils.style_checks import KINDS
    for kind, (_label, colour, _sentence) in KINDS.items():
        assert kit.PROBLEM_COLOURS[kind] == colour


def test_editor_flag_colours_come_from_the_kit(kit):
    from src.ui.enhanced_text_editor import ErrorCard
    assert ErrorCard.COLORS is kit.FLAG_COLOURS


def test_stage_colours_come_from_the_palette(kit):
    from src.ui.styles import COLORS
    assert set(kit.STAGE_COLOURS) == {"structure", "scene", "line", "copyedit", "proof"}
    assert set(kit.STAGE_COLOURS.values()) <= set(COLORS.values())


def test_colour_for_falls_back_quietly(kit):
    assert kit.colour_for("spelling") == kit.FLAG_COLOURS["spelling"]
    assert kit.colour_for("proof") == kit.STAGE_COLOURS["proof"]
    assert kit.colour_for("success") == kit.PALETTE["success"]
    assert kit.colour_for("no such kind").startswith("#")


def test_an_open_section_is_as_tall_as_its_words_are_where_it_is_narrow(app):
    """LF.10: a section's ceiling was its height at the width its words would like. In the
    panel at 300 px they wrap onto more lines, and what was over came off the heading: 10 px
    of "Where you left off" in Nocturne, with empty room under it."""
    from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget
    from src.ui.ui_kit import CollapsibleSection
    page = QWidget()
    column = QVBoxLayout(page)
    section = CollapsibleSection("Where you left off", "left_off")
    labels = [QLabel("The boats knocked together in the slow grey rain. " * n) for n in (1, 3, 2)]
    for label in labels:
        label.setWordWrap(True)
        section.body_layout.addWidget(label)
    column.addWidget(section)
    column.addStretch()
    for width in (900, 200, 300, 900):
        page.resize(width, 1200)
        page.show()
        for _ in range(3):
            app.processEvents()
        assert section.header.height() == section.header.sizeHint().height(), width
        for label in labels:
            assert label.height() >= label.heightForWidth(label.width()), width
    section.set_open(False)
    for _ in range(3):
        app.processEvents()
    assert section.height() < section.header.sizeHint().height() + 10        # shut: its heading alone
    page.close()

"""N.5 The window: Write's frame and the chapters list beside every screen.

Nocturne only; Light is today's app (every function returns at once).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _run(code: str, theme: str = "nocturne"):
    env = dict(os.environ, WRITINGAID_THEME=theme, WRITINGAID_SCALE="compact",
               QT_QPA_PLATFORM="offscreen")
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n" + code],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


# A stand-in main window: the main splitter, Write with its splitter and
# chapters list, another screen, and the side panel's answers.
STAND_IN = """
import json
from types import SimpleNamespace
from PyQt6.QtWidgets import QApplication, QLabel, QSplitter, QVBoxLayout, QWidget, QMainWindow
app = QApplication([])
from src.models.project import Chapter, WriterProject
project = WriterProject(name="Night Shift")
for i in (1, 2):
    project.manuscript.chapters.append(Chapter(id=f"c{i}", number=i, title=f"Ch {i}", content="word " * 30))

class Write(QWidget):
    pass
me = Write()
me.project = project
v = QVBoxLayout(me)
me._write_splitter = QSplitter()
v.addWidget(me._write_splitter)
panel = QWidget(); lay = QVBoxLayout(panel)
lay.addWidget(QLabel("Chapters")); lay.addWidget(QLabel("the tree"))
panel.setMaximumWidth(250)
me.left_panel = panel
from PyQt6.QtWidgets import QToolButton
me.sidebar_toggle_btn = QToolButton()
me._write_splitter.addWidget(panel); me._write_splitter.addWidget(QWidget())
other = QWidget()

mw = QMainWindow()
mw.manuscript_editor = me
mw.main_splitter = QSplitter()
tabs = QWidget(); tl = QVBoxLayout(tabs); tl.addWidget(me); tl.addWidget(other)
mw.main_splitter.addWidget(tabs); mw.main_splitter.addWidget(QWidget())
mw.setCentralWidget(mw.main_splitter)
state = {"screen": me, "out": False}
mw.screen_groups = SimpleNamespace(current_screen=lambda: state["screen"])
mw.chat_side = SimpleNamespace(write_out=lambda: state["out"])
from src.ui import chapters_away, list_strip, write_frame
"""


@pytest.mark.parametrize("theme", ["nocturne", "light"])
def test_the_list_is_beside_every_screen_at_every_width(theme):
    """N.5 had it beside the others in Nocturne from 1280 px; E.2 has it in
    the main window's box always, beside Write too, in both themes."""
    got = _run(STAND_IN + """
list_strip.install(me)
box = chapters_away.install(mw)
mw.resize(1440, 900); mw.show(); app.processEvents()
look = lambda: [panel.parentWidget() is box, box.isVisible(), me.list_strip.isVisible()]
seen = [look()]
state["screen"] = other; chapters_away.place(mw); seen.append(look())
mw.resize(1000, 700); app.processEvents(); chapters_away.place(mw); seen.append(look())
state["out"] = True; chapters_away.place(mw); seen.append(look())               # Write in its own window
state["out"] = False; panel.setVisible(False); chapters_away.place(mw); seen.append(look())   # closed
state["screen"] = me; chapters_away.place(mw); seen.append(look())
panel.setVisible(True); seen.append(look())
print(json.dumps(seen))
""", theme=theme)
    shown, shut = [True, True, False], [True, False, True]
    assert got == [shown, shown, shown, shown, shut, shut, shown]


def test_light_is_not_dressed_by_the_frame():
    got = _run(STAND_IN + """
before = panel.styleSheet()
write_frame.dress_chapters(me)
print(json.dumps([panel.styleSheet() == before, hasattr(me, "chapters_head"), hasattr(me, "goal_foot")]))
""", theme="light")
    # the daily target in Light too (2 Dec); J.1 (10 Dec): the project's title card too
    assert got == [True, True, True]


def test_the_head_card_shows_the_project_and_its_size_and_keeps_the_words():
    got = _run(STAND_IN + """
write_frame.dress_chapters(me)
head = me.chapters_head
print(json.dumps([head.label.text(), head.name.text(), head.size.text(),
                  panel.layout().itemAt(0).widget() is head, me.goal_foot.isHidden(),
                  me.goal_foot.figure.text()]))
""")
    label, name, size, first, goal_hidden, says = got
    assert label == "Chapters" and name == "Night Shift"            # the words it always had
    assert size == "2 chapters · 60 words" and first
    assert not goal_hidden and "Settings ▸ Writing Tools" in says   # no target: where to set one


def test_the_goal_bar_shows_today_against_the_daily_goal(monkeypatch):
    from src.ui import write_frame
    import src.data.writing_habit as wh
    monkeypatch.setattr(wh, "goals", lambda: (1000, 0))
    monkeypatch.setattr(wh, "load", lambda: {"days": {}})
    monkeypatch.setattr(wh, "words_on", lambda days, d: 640)
    assert write_frame.goal_figures() == (640, 1000, "Today")
    monkeypatch.setattr(wh, "goals", lambda: (0, 5000))
    monkeypatch.setattr(wh, "week_words", lambda days, d: 777)
    assert write_frame.goal_figures() == (777, 5000, "This week")
    monkeypatch.setattr(wh, "goals", lambda: (0, 0))
    assert write_frame.goal_figures() is None


def test_the_size_line_follows_the_kind(app, tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    from kind_samples import build
    from src.models.project import WriterProject
    from src.ui import write_frame
    path = build("podcast", tmp_path / "p").project_path
    project = WriterProject.load_project(str(path))
    line = write_frame.size_line(project)
    assert "chapter" not in line.lower() and "words" in line

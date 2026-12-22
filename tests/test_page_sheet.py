"""N.6 Write: the page as a white sheet, the line above it, the ribbon in one row.

The writer, 1 Dec 2026: "for write. i am liking a white page with black text
now. can we round the pages borders?" and "lights pages should be rounded
as well". In Light only the corners change; in Nocturne the page is a white
sheet with its margin inside, and everything drawn on it keeps its paper
colours.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent


def _run(code: str, theme: str = "nocturne"):
    env = dict(os.environ, WRITINGAID_THEME=theme, WRITINGAID_SCALE="large",
               QT_QPA_PLATFORM="offscreen")
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n"
                          "sys.path.insert(0, 'scripts')\n" + code],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=180)
    assert out.returncode == 0, out.stderr[-2500:]
    return json.loads(out.stdout.strip().splitlines()[-1])


EDITOR = """
import json
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import fonts, theme
fonts.apply(app)
from src.ui.styles import get_modern_style
app.setStyleSheet(get_modern_style())
import screen_harness as h
p = h._sample_project()
from src.ui.manuscript_editor import ChapterEditor
ce = ChapterEditor(p.manuscript.chapters[0], project=p)
text_before = ce.editor.toPlainText()
modified_before = ce.editor.document().isModified()
revision_before = ce.editor.document().revision()
"""


def test_nocturne_wraps_the_margin_and_text_in_one_white_sheet():
    got = _run(EDITOR + """
ce.resize(1400, 900); ce.show(); app.processEvents()
sheet = ce.page_sheet
m = ce.editor.viewportMargins()
hl = ce.editor.writing_highlighter
kinds = hl._build_style_formats()
print(json.dumps({
  "sheet": sheet.styleSheet(), "margin_in": ce.annotation_margin.parentWidget() is sheet,
  "editor_in": ce.editor.parentWidget() is sheet, "frame": ce.editor.frameShape().name,
  "head": [ce.page_head.part.text(), ce.page_head.chapter.text(), ce.page_head.isVisible()],
  "column": [m.left(), m.right(), ce.editor.viewport().width()],
  "marks": [hl.spelling_format.background().color().name(), hl.spelling_format.underlineColor().name()],
  "long": kinds["long_sentence"].background().color().name(),
  "same_text": ce.editor.toPlainText() == text_before,
  "untouched": [ce.editor.document().isModified() == modified_before,
                ce.editor.document().revision() == revision_before]}))
""")
    assert "QFrame#pageSheet { background: white; border: 1px solid #e5e7eb; border-radius: 12px; }" == got["sheet"]
    assert got["margin_in"] and got["editor_in"] and got["frame"] == "NoFrame"
    assert got["head"][0] == "Untitled Manuscript" and got["head"][1].endswith("Chapter 1") and got["head"][2]
    left, right, width = got["column"]
    assert left == right and left > 0 and abs(width - 720) <= 2          # 720 px, centred
    assert got["marks"] == ["#fca5a5", "#ff0000"]                         # paper colours on the page
    assert got["long"] == "#dbeafe"
    assert got["same_text"] and got["untouched"] == [True, True]       # the chapter is not touched


def test_the_line_above_the_page_hides_on_a_short_window():
    got = _run(EDITOR + """
from PyQt6.QtWidgets import QMainWindow
win = QMainWindow(); win.setCentralWidget(ce)
win.resize(1400, 900); win.show(); app.processEvents()
tall = ce.page_head.isVisible()
win.resize(1024, 600); app.processEvents()
print(json.dumps([tall, ce.page_head.isVisible()]))
""")
    assert got == [True, False]


def test_the_ribbon_is_one_line_in_nocturne():
    """E.3: Home's tools and the four menus, the tab names not drawn; should
    the line fail, the tools join the tab names' row as they did."""
    got = _run(EDITOR + """
from PyQt6.QtTest import QTest
ce.resize(1400, 900); ce.show(); QTest.qWait(50); app.processEvents()
r = ce.write_ribbon
one = [r.stack.parentWidget() is r.line, r.strip.isVisible(), r.current()]
from src.ui import write_line; write_line.fall_back(r)
QTest.qWait(50); app.processEvents()
print(json.dumps([one, r.stack.parentWidget() is r.strip, r.bar.isVisible()]))
""")
    assert got == [[True, False, "Home"], True, True]


def test_light_keeps_its_page_but_rounds_it():
    got = _run(EDITOR + """
from PyQt6.QtTest import QTest
ce.resize(1400, 900); ce.show(); QTest.qWait(50); app.processEvents()
from src.ui import styles
r = ce.write_ribbon
print(json.dumps([hasattr(ce, "page_sheet"), hasattr(ce, "page_head"),
                  r.stack.parentWidget() is r.line,           # E.3: one line in Light too
                  ce.annotation_margin.parentWidget() is ce.editor.parentWidget(),
                  styles.get_modern_style().endswith(styles.PAGE_CORNERS),
                  ce.editor.writing_highlighter.spelling_format.background().color().name()]))
""", theme="light")
    assert got == [False, False, True, True, True, "#fca5a5"]


def test_paper_is_lights_value_whatever_the_theme():
    from src.ui import theme
    for token in ("page", "page-text", "mark-spelling", "kind-long-sentence", "find-highlight",
                  "annotation-margin", "note-wash-other"):
        assert theme.paper(token) == str(theme.LIGHT[token])

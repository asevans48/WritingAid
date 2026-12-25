"""N.7 The side panel's four tabs and the Improve window, in Nocturne.

Light is today's app: every function in ``side_look`` does nothing there,
and every swapped token holds Light's old value.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent


def _run(code: str, theme: str = "nocturne"):
    env = dict(os.environ, WRITINGAID_THEME=theme, WRITINGAID_SCALE="compact",
               QT_QPA_PLATFORM="offscreen")
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n" + code],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=180)
    assert out.returncode == 0, out.stderr[-2500:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_light_keeps_every_old_value():
    from src.ui import theme
    L = theme.LIGHT
    assert L["outline-edge"] == L["warning_border"] and L["outline-edge-focus"] == L["warning"]
    assert L["arc-line"] == L["border"] and L["arc-fill"] == L["surface_muted"]
    assert L["field"] == "white" and L["card"] == "white" and L["on-primary"] == "white"
    for key in ("outline-edge", "outline-edge-focus", "arc-line", "arc-fill"):
        assert key in theme.NOCTURNE


def test_light_side_look_does_nothing():
    from PyQt6.QtWidgets import QApplication, QLabel, QTabBar
    app = QApplication.instance()
    assert app is not None
    from src.ui import side_look
    bar, label = QTabBar(), QLabel("x")
    side_look.segment_bar(bar)
    side_look.note_card(label)
    assert bar.styleSheet() == "" and label.styleSheet() == ""
    assert side_look.chat_block(True, "hi") is None
    assert side_look.diff_styles() == (None, None)


def test_the_diffs_are_as_they_were_without_styles():
    from src.ai.rewrite_quality import diff_html
    from src.ui.next_fixes import before_after
    assert diff_html("a cold night", "a warm night") == (
        "a <span style='color:#b91c1c;text-decoration:line-through'>cold</span>"
        "<span style='color:#15803d;font-weight:600'>warm</span> night")
    from src.ui import seen, theme
    out, new = (seen.read(n, "card", "surface_muted") for n in ("error-words", "success"))   # LF.8b
    assert min(theme.contrast(c, s) for c in (out, new) for s in ("#ffffff", "#f3f4f6")) >= 4.5
    assert before_after("a cold night", "a warm night") == (
        f"a <span style='color:{out}; text-decoration:line-through'>cold</span> "
        f"<span style='color:{new}; font-weight:bold'>warm</span> night")


def test_nocturne_diffs_sit_on_the_washes():
    got = _run("""
import json
from src.ui import side_look, theme
from src.ai.rewrite_quality import diff_html
from src.ui.next_fixes import before_after
print(json.dumps([diff_html("a cold night", "a warm night", *side_look.diff_styles()),
                  before_after("a cold night", "a warm night"),
                  theme.color("diff-removed"), theme.color("diff-added")]))
""")
    improve, fix, removed, added = got
    for html in (improve, fix):
        assert f"background-color:{removed};text-decoration:line-through'>cold" in html
        assert f"background-color:{added};font-weight:600'>warm" in html


def test_nocturne_companion_row_is_segmented_and_keeps_its_three_views():
    got = _run("""
import json
from PyQt6.QtWidgets import QApplication, QTabBar
app = QApplication([])
from src.ui import fonts, side_look
from src.ui.companion_views import NAMES
bar = QTabBar()
for n in NAMES:
    bar.addTab(n)
side_look.segment_bar(bar)
print(json.dumps([bar.count(), [bar.tabText(i) for i in range(bar.count())], bar.expanding(),
                  "QTabBar::tab:selected" in bar.styleSheet(),
                  bar.styleSheet().count(f"font-size: {fonts.px('inner-tab')}px")]))
""")
    count, names, expanding, styled, sizes = got
    assert sizes == 2                     # LF.13: the bar measures a name at the size it is drawn
    assert count == 3 and names == ["This chapter", "Whole book", "Reports"]
    assert expanding and styled


def test_nocturne_chat_messages_are_blocks_and_the_fields_are_dark():
    got = _run("""
import json
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import theme
from src.ui.chat_widget import ChatWidget
chat = ChatWidget()
chat.add_message("You", "Where does the Gull go?")
chat.add_message("AI", "Past the breakwater.")
html = chat.chat_history.toHtml()
print(json.dumps([html.count("<table"), theme.color("primary-tint") in html,
                  theme.color("card") in html, "Where does the Gull go?" in html,
                  "white" in chat.mode_combo.styleSheet(),
                  "white" in chat.input_field.styleSheet(),
                  chat.chat_history.toPlainText()]))
""")
    tables, user_fill, ai_fill, words, combo_white, input_white, plain = got
    assert tables == 2 and user_fill and ai_fill and words
    assert not combo_white and not input_white
    assert "AI:" in plain and "Past the breakwater." in plain        # the words as they were


def test_light_chat_keeps_its_bubbles():
    got = _run("""
import json
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui.chat_widget import ChatWidget
chat = ChatWidget()
chat.add_message("You", "Hello")
print(json.dumps(["<table" in chat.chat_history.toHtml(),
                  "background-color: white;" in chat.mode_combo.styleSheet()]))
""", theme="light")
    assert got == [False, True]


def test_nocturne_feedback_note_is_a_card():
    got = _run("""
import json
from PyQt6.QtWidgets import QApplication, QLabel
app = QApplication([])
from src.ui import side_look, theme
label = QLabel("x")
side_look.note_card(label)
print(json.dumps([label.styleSheet(), theme.color("card")]))
""")
    sheet, card = got
    assert f"background: {card}" in sheet and "border-radius" in sheet

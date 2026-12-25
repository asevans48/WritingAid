"""N.3 The shared parts in Nocturne.

Light draws every part as before (the strings are compared with the old
text); Nocturne draws DESIGN.md's parts at the same sizes; four new parts
work in both themes.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).parent))


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


def _run(code: str, theme: str = "nocturne", scale: str = "compact"):
    env = dict(os.environ, WRITINGAID_THEME=theme, WRITINGAID_SCALE=scale,
               QT_QPA_PLATFORM="offscreen")
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n"
                          "sys.path.insert(0, 'scripts')\n" + code],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


STYLED_APP = """
import json
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout
app = QApplication([])
from src.ui import fonts
fonts.apply(app)
from src.ui.styles import get_modern_style
app.setStyleSheet(get_modern_style())
"""


# ── Light: every part as it was ──────────────────────────────────────────

def test_light_parts_are_the_old_strings(app):
    from src.ui import seen, ui_kit
    from src.ui.styles import COLORS
    frame = ui_kit.card()
    assert frame.styleSheet() == (
        f"QFrame#uiCard {{ background: {COLORS['surface']}; border: 1px solid {COLORS['border']};"
        " border-radius: 6px; }")
    m = frame.layout().contentsMargins()
    assert (m.left(), m.top(), m.right(), m.bottom()) == (10, 8, 10, 8)
    sec = ui_kit.CollapsibleSection("Next fixes", "next")
    assert sec.header.styleSheet() == (
        "QPushButton { text-align: left; border: none; border-radius: 4px;"
        f" background: {COLORS['surface_muted']}; color: {COLORS['ink']};"
        " font-weight: bold; font-size: 11px;"
        " padding: 5px 8px; min-height: 0; }"
        f"QPushButton:hover, QPushButton:checked:hover {{ background: {COLORS['surface_hover']}; }}"
        f"QPushButton:checked {{ background: {COLORS['primary_tint']};"
        f" color: {COLORS['primary_ink']}; }}")
    assert ui_kit.empty_state("Nothing yet").styleSheet() == (
        f"color: {COLORS['ink_soft']}; font-style: italic; padding: 12px;")     # LF.14: read on the window's grey
    from PyQt6.QtWidgets import QPushButton
    removed = ui_kit.make_remove(QPushButton("Delete"))
    assert removed.styleSheet() == ui_kit.REMOVE_BUTTON + seen.REMOVE + (       # LF.14: not usable yet, readable
        "QPushButton { padding: 6px 14px; font-weight: 500; }")
    assert "NOCTURNE_PARTS" not in ui_kit.__dict__
    from src.ui import styles
    assert styles.NOCTURNE_PARTS not in styles.get_modern_style()


# ── Nocturne: DESIGN.md's parts ──────────────────────────────────────────

def test_nocturne_buttons_tabs_and_menus():
    got = _run("""
import json, re
from src.ui import styles, ui_kit
s = styles.get_modern_style()
print(json.dumps({"primary": ui_kit.PRIMARY_BUTTON, "remove": ui_kit.REMOVE_BUTTON,
  "plain": ui_kit.plain_qss(), "parts": styles.NOCTURNE_PARTS in s,
  "plain_rule": re.search(r"QPushButton \\{\\{?\\s*background-color: ([^;]+);", styles.NOCTURNE_PARTS).group(1),
  "tab_selected": re.search(r"QTabBar::tab:selected \\{\\s*color: ([^;]+);", styles.NOCTURNE_PARTS).group(1),
  "menu_selected": re.search(r"QMenu::item:selected \\{\\s*background-color: ([^;]+);", styles.NOCTURNE_PARTS).group(1),
  "focus": re.search(r"QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus \\{\\s*border: ([^;]+);", styles.NOCTURNE_PARTS).group(1)}))
""")
    assert got["parts"]
    assert "background: #7c3aed; color: #ffffff" in got["primary"]          # primary-fill, white words
    assert "color: #fb7185" in got["remove"] and "1px solid #f43f5e" in got["remove"]
    assert "padding: 5px 13px" in got["remove"]                            # the edge takes 1 px
    assert got["plain"].startswith("QPushButton { background: transparent;")
    assert got["plain_rule"] == "transparent"
    assert got["tab_selected"] == "#f8fafc"
    assert got["menu_selected"] == "#334155"                               # elevated
    assert got["focus"] == "1px solid #8b5cf6"


def test_nocturne_buttons_keep_their_sizes():
    """A plain, a main and a remove button with the same words are the same
    size, as in Light (the tests of D.8 hold this for Light)."""
    got = _run(STYLED_APP + """
from PyQt6.QtWidgets import QPushButton
from src.ui import ui_kit
holder = QWidget(); lay = QVBoxLayout(holder)
plain = QPushButton("Add Faction", holder)
main = ui_kit.main_button("Add Faction", holder)
remove = ui_kit.make_remove(QPushButton("Add Faction", holder), pad="8px 16px")
small = QPushButton("Add", holder); ui_kit.plain(small)
small_main = ui_kit.make_main(QPushButton("Add", holder), pad="3px 8px", size=11)
for b in (plain, main, remove, small, small_main): lay.addWidget(b)
holder.show(); app.processEvents()
hint = lambda b: [b.sizeHint().width(), b.sizeHint().height()]
print(json.dumps([hint(plain), hint(main), hint(remove)]))
""")
    assert got[0] == got[1] == got[2]


def test_nocturne_chip_card_section_and_empty_state():
    got = _run(STYLED_APP + """
from src.ui import ui_kit
from PyQt6.QtGui import QFontInfo
holder = QWidget(); lay = QVBoxLayout(holder)
chip = ui_kit.status_chip("2 problems", "error")
frame = ui_kit.card()
sec = ui_kit.CollapsibleSection("Next fixes", "next")
sec.set_count(3)
empty = ui_kit.empty_state("Nothing yet")
for w in (chip, frame, sec, empty): lay.addWidget(w)
holder.show(); app.processEvents()
m = frame.layout().contentsMargins()
opened = sec.is_open(); sec.header.click(); app.processEvents(); shut = sec.is_open()
print(json.dumps({"chip": chip.styleSheet(), "card": frame.styleSheet(), "margins": [m.left(), m.top()],
  "header": sec.header.styleSheet(), "text": sec.header.text(), "caps": sec.header.font().capitalization().name,
  "family": QFontInfo(sec.header.font()).family(), "open": [opened, shut, sec.body.isVisible()],
  "empty": empty.styleSheet()}))
""")
    import re
    words = re.search(r"color: (#[0-9a-f]{6})", got["chip"]).group(1)
    fill = re.search(r"background: (#[0-9a-f]{6})", got["chip"]).group(1)
    from test_theme_tokens import ratio
    assert ratio(words, fill) >= 4.5 and "border: 1px solid #f43f5e" in got["chip"]   # N.4: readable words
    assert "background: #" in got["chip"] and "border-radius: 4px" in got["chip"]
    assert "background: #1e293b" in got["card"] and "border-radius: 8px" in got["card"]
    assert got["margins"] == [12, 12]
    assert "background: #1e293b" in got["header"] and "QPushButton:checked { background: #1e293b" in got["header"]
    assert got["text"].endswith("Next fixes  (3)")                     # the words, as before
    assert got["caps"] == "AllUppercase" and got["family"] == "JetBrains Mono"
    assert got["open"] == [True, False, False]
    assert "italic" not in got["empty"] and "#94a3b8" in got["empty"]


def test_the_collapsible_section_still_reports_its_state(app):
    from src.ui import ui_kit
    sec = ui_kit.CollapsibleSection("Notes", "notes")
    seen = []
    sec.toggled.connect(lambda key, collapsed: seen.append((key, collapsed)))
    sec.header.click()
    sec.set_count(2)
    assert seen == [("notes", True)] and not sec.is_open() and "(2)" in sec.header.text()


# ── The four new parts ───────────────────────────────────────────────────

def _segmented_checks(theme):
    return _run(STYLED_APP + """
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from src.ui import ui_parts
seg = ui_parts.segmented(["This chapter", "Whole book", "Results"])
picked = []
seg.changed.connect(picked.append)
seg.show(); app.processEvents()
first = seg.currentIndex()
seg.setFocus(); app.processEvents()
QTest.keyClick(seg if seg._bar is None else seg._bar, Qt.Key.Key_Right)
after_key = seg.currentIndex()
seg.setCurrentIndex(2)
print(json.dumps([first, after_key, seg.currentIndex(), seg.currentText(), picked,
                  seg._bar is not None]))
""", theme=theme)


@pytest.mark.parametrize("theme,is_tab_row", [("light", True), ("nocturne", False)])
def test_segmented_reports_the_choice_and_follows_the_keys(theme, is_tab_row):
    first, after_key, last, text, picked, tab_row = _segmented_checks(theme)
    assert (first, after_key, last, text) == (0, 1, 2, "Results")
    assert picked == [1, 2]
    assert tab_row is is_tab_row                # Light: today's small tab row


@pytest.mark.parametrize("theme", ["light", "nocturne"])
def test_screen_heading_shows_its_line_only_when_tall_enough(theme):
    got = _run(STYLED_APP + """
from PyQt6.QtWidgets import QPushButton
from src.ui import ui_parts
win = QWidget(); lay = QVBoxLayout(win)
main = QPushButton("Run Critique")
head = ui_parts.screen_heading("Writing Critique & Reports", "Pick a scope and run.", [main])
lay.addWidget(head)
win.resize(1200, 1000); win.show(); app.processEvents()
tall = [head.description.isVisible(), head.title.toolTip()]
win.resize(1200, 700); app.processEvents()
short = [head.description.isVisible(), head.title.toolTip()]
print(json.dumps([tall, short, head.title.text(), head.actions[-1].text()]))
""", theme=theme)
    assert got[0] == [True, ""]
    assert got[1] == [False, "Pick a scope and run."]
    assert got[2:] == ["Writing Critique & Reports", "Run Critique"]


@pytest.mark.parametrize("theme", ["light", "nocturne"])
def test_stat_tile_and_progress_line(theme):
    got = _run(STYLED_APP + """
from src.ui import ui_parts
tile = ui_parts.stat_tile("Words", "48,219", "across 14 chapters")
bare = ui_parts.stat_tile("Words", "48,219")
line = ui_parts.progress_line(1420, 2000)
print(json.dumps([tile.label.text(), tile.figure.text(), tile.note.text(), bare.note.isHidden(),
                  line.figure.text(), line.bar.value(), line.bar.maximum()]))
""", theme=theme)
    assert got == ["Words", "48,219", "across 14 chapters", True, "1,420 / 2,000", 1420, 2000]


def test_nothing_on_a_screen_of_shared_parts_is_hard_to_read():
    got = _run(STYLED_APP + """
from PyQt6.QtWidgets import QCheckBox, QComboBox, QLabel, QLineEdit, QPushButton, QTabWidget, QRadioButton
from src.ui import theme, ui_kit, ui_parts
import harness_theme
theme.apply_palette(app)
win = QWidget(); lay = QVBoxLayout(win)
win.setAttribute(__import__("PyQt6.QtCore", fromlist=["Qt"]).Qt.WidgetAttribute.WA_StyledBackground, True)
lay.addWidget(ui_parts.screen_heading("Characters", "Your cast.", [ui_kit.main_button("Add")]))
lay.addWidget(ui_parts.segmented(["This chapter", "Whole book", "Results"]))
lay.addWidget(ui_kit.section_header("Details"))
row = ui_kit.card(); row.layout().addWidget(QLabel("A plain label")); lay.addWidget(row)
f = QLineEdit(); f.setPlaceholderText("Search…"); lay.addWidget(f)
c = QComboBox(); c.addItems(["Protagonist", "Antagonist"]); lay.addWidget(c)
lay.addWidget(QCheckBox("Include plot")); lay.addWidget(QRadioButton("Whole book"))
plain = QPushButton("Remove"); lay.addWidget(plain)
lay.addWidget(ui_kit.make_remove(QPushButton("Delete")))
lay.addWidget(ui_kit.status_chip("Ready", "success"))
lay.addWidget(ui_kit.empty_state("Nothing yet: add a character."))
sec = ui_kit.CollapsibleSection("Next fixes", "n"); sec.set_count(2); lay.addWidget(sec)
lay.addWidget(ui_parts.stat_tile("Words", "48,219", "across 14 chapters"))
lay.addWidget(ui_parts.progress_line(1420, 2000))
tabs = QTabWidget(); tabs.addTab(QWidget(), "Plot"); tabs.addTab(QWidget(), "Characters"); lay.addWidget(tabs)
win.resize(700, 900); win.show(); app.processEvents()
print(json.dumps(harness_theme.measure(win, win.grab())))
""")
    assert got == [], got


def test_tooltips_are_floating_cards_in_nocturne():
    """The writer, 1 Dec: "lets use the floating cards"."""
    got = _run("""
import json, re
from src.ui import styles
rule = re.search(r"QToolTip \\{\\{?([^}]*)\\}", styles.NOCTURNE_PARTS).group(1)
print(json.dumps(" ".join(rule.split())))
""")
    assert "background-color: #1e293b" in got and "border: 1px solid #475569" in got
    assert "border-radius: 8px" in got and "padding: 6px 10px" in got

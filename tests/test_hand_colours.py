"""N.4 Colours that bypass the tokens.

Colours screens wrote by hand become tokens whose Light value is the text
they wrote, so Light is unchanged and Nocturne reaches them. The files
cleaned of painted colours as well stay clean.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))

# Files cleaned of painted colours too (a QColor written with numbers, or a
# Qt.GlobalColor). Add each file as a session cleans it.
PAINT_CLEANED = [
    "src/ui/manuscript_editor.py", "src/ui/manuscript_tree.py", "src/ui/outline_panel.py",
    "src/ui/creative_os_launcher.py", "src/ui/enhanced_text_editor.py",
    # Session 2.
    "src/ui/annotation_list_dialog.py", "src/ui/plot/freytag_pyramid_visual.py",
    "src/ui/knowledge_settings_widget.py", "src/ui/scorecard_widget.py",
]

# Files that keep colours written by hand, and why. Every other file under
# src/ui holds none (the test below), so a new one cannot creep in.
DATA_COLOURS = {
    "src/ui/theme.py": "the token tables themselves",
    "src/ui/worldbuilding/map_settings_dialog.py": "a map's drawing colours (terrain, grid), the writer's",
    "src/ui/worldbuilding/enhanced_map_canvas.py": "a map's drawing colours and their defaults",
    "src/ui/video_studio/slide_canvas.py": "a slide's own colours and the editor's dark backdrop",
    "src/ui/video_studio/card_editor_dialog.py": "a card's colours as the writer types them",
    "src/ui/video_studio/group_editor_dialog.py": "a new slide's default colours",
}
HEX = re.compile(r"#[0-9a-fA-F]{6}\b|['\":\s]#[0-9a-fA-F]{3}\b")


def test_only_the_data_files_hold_colours_written_by_hand():
    left = sorted(str(f.relative_to(ROOT)) for f in (ROOT / "src" / "ui").rglob("*.py")
                  if any(HEX.search(line) and not line.lstrip().startswith("#")
                         for line in f.read_text().splitlines()))
    assert left == sorted(DATA_COLOURS), set(left) ^ set(DATA_COLOURS)


def test_hard_to_read_text_is_a_problem_in_nocturne_only(monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    import harness_theme
    results = {"1440x900": {"screens": {"a": {"contrast": [
        {"words": "Faint words", "ratio": 3.1, "text": "#666666", "behind": "#090d16"},
        {"words": "Choose Color", "ratio": 3.9, "text": "#1e293b", "behind": "#f43f5e"}]}}}}
    monkeypatch.setenv("WRITINGAID_THEME", "nocturne")
    found = harness_theme.problems(results)
    assert len(found) == 1 and "Faint words" in found[0]          # the swatch is allowed
    monkeypatch.setenv("WRITINGAID_THEME", "light")
    assert harness_theme.problems(results) == []
# A QColor written with numbers, or a Qt.GlobalColor, unless fully transparent
# (that is no colour).
PAINT = re.compile(r"QColor\(\s*\d+\s*,\s*\d+\s*,\s*\d+\s*(,\s*(?!0\s*\))\d+\s*)?\)|Qt\.GlobalColor\.(?!transparent)")

# D.8, last session: a colour written by name ("white", "red") or as rgb(),
# in a QColor or after a style's colour, background or border.
_NAMES = ("white|black|red|green|blue|gray|grey|orange|yellow|purple|pink|navy|"
          "darkgray|lightgray|darkred|darkgreen|silver|maroon|teal|cyan|magenta")
NAMED = re.compile(r"QColor\(\s*['\"](?:" + _NAMES + r")['\"]"
                   r"|(?<![\w-])(?:color|background(?:-color)?|border(?:-[a-z]+)?)\s*:"
                   r"[^;'\"{}\n]*?(?:\b(?:" + _NAMES + r")\b|rgba?\()", re.I)


def test_no_screen_writes_a_colour_by_name_or_number():
    """The blind spot N.13 left: every file but the data files takes its
    colours from the theme, however the colour would be written."""
    found = []
    for f in sorted((ROOT / "src" / "ui").rglob("*.py")):
        name = str(f.relative_to(ROOT))
        if name in DATA_COLOURS:
            continue
        for i, line in enumerate(f.read_text().splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            if NAMED.search(line) or PAINT.search(line):
                found.append(f"{name}:{i}: {line.strip()}")
    assert not found, "use a theme token:\n" + "\n".join(found)


def test_the_clip_timeline_keeps_its_colours_in_both_themes():
    from src.ui import theme
    from src.ui.video_studio import group_timeline_widget as gt
    text = Path(gt.__file__).read_text()
    used = set(re.findall(r'_fixed\("([a-z-]+)"\)', text))
    assert used and used <= set(theme.FIXED)
    assert theme.fixed_qcolor("timeline-shade").alpha() == 170
    assert theme.fixed_qcolor("timeline-ground").name() == "#0f172a"


@pytest.mark.parametrize("name", PAINT_CLEANED)
def test_a_paint_cleaned_file_has_no_painted_colour(name):
    found = [f"{i}: {line.strip()}" for i, line in
             enumerate((ROOT / name).read_text().splitlines(), 1)
             if PAINT.search(line) and not line.lstrip().startswith("#")]
    assert not found, f"use theme.qcolor(token) in {name}:\n" + "\n".join(found)


def _run(code: str, theme: str = "nocturne"):
    env = dict(os.environ, WRITINGAID_THEME=theme, WRITINGAID_SCALE="compact",
               QT_QPA_PLATFORM="offscreen")
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n" + code],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_every_hand_written_token_is_readable_by_qt():
    """Each token added for a hand-written colour holds a colour Qt reads
    (or an rgba() a style sheet reads) in both themes."""
    from PyQt6.QtGui import QColor
    from src.ui import theme
    text = (ROOT / "src" / "ui" / "theme.py").read_text()
    block = text.split("# N.4: colours screens wrote by hand")[1].split("# Font, corners")[0]
    keys = re.findall(r'"([a-z0-9-]+)":', block)
    assert len(keys) >= 40
    for key in keys:
        for table in (theme.LIGHT, theme.NOCTURNE):
            value = str(table[key])
            assert value.startswith("rgba(") or QColor(value).isValid(), (key, value)


def test_the_chapters_tree_the_margin_and_the_hover_card_are_dark_in_nocturne():
    got = _run("""
import json
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import theme
from src.ui.manuscript_tree import ManuscriptTree
from src.ui.enhanced_text_editor import EnhancedTextEditor, ErrorCard
from types import SimpleNamespace
from PyQt6.QtWidgets import QWidget
holder = QWidget(); tree = ManuscriptTree(SimpleNamespace(chapter_list=QWidget(holder)))
editor = EnhancedTextEditor()
card = ErrorCard(editor)
print(json.dumps([tree.styleSheet(), theme.qcolor("annotation-margin").name(),
                  theme.qcolor("annotation-mark").name(), card.styleSheet(),
                  editor.writing_highlighter.spelling_format.background().color().name()]))
""")
    tree, margin, mark, card, spelling = got
    assert "background: #0f172a" in tree and "white" not in tree
    assert margin == "#0f172a" and mark == "#a78bfa"
    assert "ErrorCard { background: #1e293b; border: 1px solid #475569" in card
    assert spelling == "#fca5a5"          # N.6: the page is white, its marks keep paper colours


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_the_same_parts_are_as_they_were_in_light(app):
    from src.ui import theme
    from src.ui.manuscript_tree import ManuscriptTree
    from src.ui.enhanced_text_editor import EnhancedTextEditor, ErrorCard
    from src.ui.ui_kit import PALETTE
    from types import SimpleNamespace
    from PyQt6.QtWidgets import QWidget
    holder = QWidget()
    tree = ManuscriptTree(SimpleNamespace(chapter_list=QWidget(holder)))
    assert tree.styleSheet().startswith(
        "QTreeWidget#manuscriptTree { background: white; border: 1px solid "
        f"{PALETTE['border']}; border-radius: 8px;")
    assert tree.styleSheet().endswith("background: rgba(99, 102, 241, 0.1); }")
    assert theme.qcolor("annotation-margin").getRgb() == (250, 250, 250, 255)
    assert theme.qcolor("annotation-mark").getRgb() == (100, 100, 255, 255)
    assert theme.qcolor("note-wash-attribution").getRgb() == (230, 244, 255, 100)
    editor = EnhancedTextEditor()
    assert editor.writing_highlighter.spelling_format.background().color().name() == "#fca5a5"
    assert editor.writing_highlighter.spelling_format.underlineColor().getRgb() == (255, 0, 0, 255)
    card = ErrorCard(editor)
    assert card.styleSheet().startswith(
        "ErrorCard { background: #ffffff; border: 1px solid #d1d5db; border-radius: 6px; }")


def test_chips_and_words_read_in_nocturne():
    got = _run("""
import json
from src.ui import theme, ui_kit
from src.ui.styles import COLORS, T
from PyQt6.QtWidgets import QApplication
app = QApplication([])
chips = {}
for kind in list(ui_kit.PROBLEM_COLOURS) + list(ui_kit.STAGE_COLOURS) + ["success", "warning", "error", "info", "primary"]:
    colour = ui_kit.colour_for(kind)
    if colour.startswith("#") and theme.contrast(colour, T["page"]) >= 3.0:   # a line colour, not a wash
        fill = theme.tint(colour)
        chips[kind] = round(theme.contrast(theme.readable(colour, fill), fill), 2)
words = {}
for tone in COLORS:
    style = ui_kit.text_style(tone)
    colour = style.split("color: ")[1].split(";")[0]
    words[tone] = round(theme.contrast(colour, T["card"]), 2)
print(json.dumps([chips, words]))
""")
    chips, words = got
    assert chips and min(chips.values()) >= 4.5, chips
    assert min(words.values()) >= 4.5, {k: v for k, v in words.items() if v < 4.5}


def test_text_style_and_chips_are_unchanged_in_light():
    from src.ui import ui_kit
    from src.ui.styles import COLORS
    assert ui_kit.text_style("primary_dark", 11) == f"color: {COLORS['primary_dark']}; font-size: 11px;"
    assert ui_kit.text_style() == f"color: {COLORS['ink_faint']};"


def test_the_launcher_follows_the_theme_only_in_nocturne():
    source = (ROOT / "main.py").read_text()
    block = source.split("# N.4: in Nocturne the first window")[1].split("# Startup modules")[0]
    assert "if ui_theme.is_nocturne():" in block
    assert block.index("is_nocturne") < block.index("app.setStyleSheet")

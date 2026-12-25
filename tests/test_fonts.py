"""N.2 Fonts and the type scale.

Nocturne uses three bundled families at two sets of sizes; Light keeps the
system font at today's sizes, unchanged.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


def _run(theme: str, scale: str, code: str):
    """``code`` (printing one JSON value) in a fresh process: the theme and
    the size set are chosen once, at start."""
    env = dict(os.environ, WRITINGAID_THEME=theme, WRITINGAID_SCALE=scale,
               QT_QPA_PLATFORM="offscreen")
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n" + code],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


ROLES_DUMP = """
import json
from PyQt6.QtGui import QFontInfo
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import fonts
fonts.apply(app)
out = {}
for role in fonts.ROLES:
    f = fonts.font(role)
    out[role] = [QFontInfo(f).family(), f.pixelSize(), f.weight()]
print(json.dumps(out))
"""

# role: (family, compact px, large px, weight) — DESIGN.md, Typography.
EXPECTED = {
    "screen-title": ("Plus Jakarta Sans", 22, 30, 700),
    "subheading": ("Plus Jakarta Sans", 16, 20, 600),
    "group-title": ("Plus Jakarta Sans", 14, 16, 600),
    "tab": ("Inter", 14, 15, 500),
    "inner-tab": ("Inter", 13, 14, 500),
    "body": ("Inter", 13, 14, 400),
    "button": ("Inter", 13, 14, 500),
    "hint": ("Inter", 12, 12, 400),
    "button-small": ("Inter", 11, 12, 500),
    "eyebrow": ("JetBrains Mono", 10, 11, 500),
    "metric": ("JetBrains Mono", 11, 11, 500),
    "chip": ("JetBrains Mono", 10, 11, 500),
}


# ── The roles ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("scale,column", [("compact", 1), ("large", 2)])
def test_each_role_in_nocturne_is_its_family_size_and_weight(scale, column):
    got = _run("nocturne", scale, ROLES_DUMP)
    for role, want in EXPECTED.items():
        assert got[role] == [want[0], want[column], want[3]], role


def test_each_role_in_light_is_the_system_font_at_todays_size(app):
    from src.ui import fonts, theme
    for role, (size, weight) in fonts.LIGHT_ROLES.items():
        f = fonts.font(role)
        assert f.family() == theme.SYSTEM_FONT, role
        assert (f.pixelSize(), f.weight()) == (size, weight), role
        assert f.capitalization().name == "MixedCase" and f.letterSpacing() == 0, role


def test_light_ignores_the_size_set():
    got = _run("light", "large", """
import json
from src.ui import fonts, styles, ui_kit
print(json.dumps([fonts.px('body'), fonts.px('screen-title'), fonts.scaled(13), styles.SYSTEM_FONT,
                  ui_kit.GAP, ui_kit.PANEL_MARGIN, ui_kit.DIALOG_MARGIN]))
""")
    from src.ui import theme
    assert got == [13, 24, 13, theme.SYSTEM_FONT, 6, 8, 12]


@pytest.mark.parametrize("scale,spacing,sizes", [
    ("compact", [6, 8, 12], {"body": 13, "title": 22, "13": 13, "11": 11, "24": 22}),
    ("large", [8, 12, 16], {"body": 14, "title": 30, "13": 14, "11": 12, "24": 30}),
])
def test_nocturne_spacing_and_hand_written_sizes_follow_the_set(scale, spacing, sizes):
    got = _run("nocturne", scale, """
import json, re
from src.ui import fonts, styles, ui_kit
style = styles.get_modern_style()
print(json.dumps({"spacing": [ui_kit.GAP, ui_kit.PANEL_MARGIN, ui_kit.DIALOG_MARGIN],
  "body": int(re.search(r"QWidget \\{[^}]*font-size: (\\d+)px", style).group(1)),
  "title": int(re.search(r'heading="true"\\] \\{[^}]*font-size: (\\d+)px', style).group(1)),
  "13": fonts.scaled(13), "11": fonts.scaled(11), "24": fonts.scaled(24),
  "families": sorted(set(re.findall(r"font-family: '([^']+)'", style))),
  "system": styles.SYSTEM_FONT, "plain": ui_kit.plain_qss()}))
""")
    assert got["spacing"] == spacing
    for key, value in sizes.items():
        assert got[key] == value, key
    from src.ui import theme
    # Inter and Plus Jakarta Sans for the interface; the system font for the
    # page alone (question d: the writer's text looks as it did).
    assert got["families"] == sorted(["Inter", "Plus Jakarta Sans", theme.SYSTEM_FONT])
    assert got["system"] == "Inter"                       # QFont(SYSTEM_FONT, …) follows
    assert f"font-size: {sizes['11']}px" in got["plain"]


# ── Choosing the size set ────────────────────────────────────────────────

@pytest.fixture
def nocturne_choice(monkeypatch):
    """choose_scale() as Nocturne would run it, with no override."""
    from src.ui import fonts, theme
    monkeypatch.setattr(theme, "is_nocturne", lambda: True)
    monkeypatch.delenv(fonts.SCALE_ENV, raising=False)
    monkeypatch.delenv("QT_SCALE_FACTOR", raising=False)
    return fonts


@pytest.mark.parametrize("screen,want", [
    ((1440.0, 900.0, 1.0), "large"), ((1512.0, 982.0, 1.0), "large"),
    ((2560.0, 1440.0, 1.0), "large"), ((1366.0, 768.0, 1.0), "compact"),
    ((1440.0, 899.0, 1.0), "compact"), ((1920.0, 1080.0, 1.25), "compact"),
    (None, "compact"),
])
def test_the_size_set_follows_the_main_screen(nocturne_choice, monkeypatch, screen, want):
    monkeypatch.setattr(nocturne_choice, "_main_screen", lambda: screen)
    assert nocturne_choice.choose_scale() == want


def test_scaling_above_100_percent_is_compact(nocturne_choice, monkeypatch):
    monkeypatch.setattr(nocturne_choice, "_main_screen", lambda: (2560.0, 1440.0, 1.0))
    monkeypatch.setenv("QT_SCALE_FACTOR", "1.5")
    assert nocturne_choice.choose_scale() == "compact"


def test_the_variable_wins_and_light_is_always_compact(monkeypatch):
    from src.ui import fonts, theme
    monkeypatch.setattr(fonts, "_main_screen", lambda: (2560.0, 1440.0, 1.0))
    monkeypatch.setenv(fonts.SCALE_ENV, "compact")
    monkeypatch.setattr(theme, "is_nocturne", lambda: True)
    assert fonts.choose_scale() == "compact"
    monkeypatch.delenv(fonts.SCALE_ENV)
    monkeypatch.setattr(theme, "is_nocturne", lambda: False)
    assert fonts.choose_scale() == "compact"


def test_the_harness_gives_each_size_its_set():
    sys.path.insert(0, str(ROOT / "scripts"))
    import harness_theme
    assert harness_theme.size_set(1440, 900, 1.0) == "large"
    assert harness_theme.size_set(2560, 1440, 1.0) == "large"
    assert harness_theme.size_set(1024, 600, 1.0) == "compact"
    assert harness_theme.size_set(1440, 900, 1.5) == "compact"


# ── Loading ──────────────────────────────────────────────────────────────

def test_the_bundled_files_and_their_licences_are_in_the_app():
    from src.ui import fonts
    for files in fonts.FILES.values():
        for name in files:
            assert (FONTS / name).is_file(), name
    for licence in ("Inter-LICENSE.txt", "JetBrainsMono-OFL.txt", "PlusJakartaSans-OFL.txt"):
        assert "SIL Open Font License" in (FONTS / licence).read_text(), licence
    source = (ROOT / "src" / "ui" / "fonts.py").read_text()
    assert "http" not in source and "urllib" not in source and "requests" not in source


def test_a_missing_file_falls_back_without_raising(app, tmp_path, monkeypatch):
    from src.ui import fonts
    lines = []
    monkeypatch.setattr(fonts, "_log", lines.append)
    folder = tmp_path / "fonts"
    shutil.copytree(FONTS, folder)
    (folder / "Inter-Medium.ttf").unlink()
    saved = set(fonts._failed)
    try:
        got = fonts.load(folder)
        assert got == {"Plus Jakarta Sans": True, "Inter": False, "JetBrains Mono": True}
        assert "Inter" in fonts.failed()
        assert len(lines) == 1 and "Inter" in lines[0]
    finally:
        fonts._failed.clear()
        fonts._failed.update(saved)


def test_a_family_that_failed_gives_way_to_the_system_font():
    got = _run("nocturne", "compact", """
import json
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import fonts, styles, theme
fonts._failed.add("Inter")
print(json.dumps([fonts.family("body"), fonts.family("screen-title"),
                  "'Inter'" in styles.get_modern_style(), theme.SYSTEM_FONT]))
""")
    system = got[3]
    assert got[:3] == [system, "Plus Jakarta Sans", False]


def test_load_before_the_app_exists_reports_nothing_loaded():
    got = _run("nocturne", "compact", """
import json
from src.ui import fonts
print(json.dumps(fonts.load()))
""")
    assert set(got.values()) == {False}


# ── Small capitals and the kit ───────────────────────────────────────────

def test_the_eyebrow_draws_capitals_without_changing_the_words():
    got = _run("nocturne", "compact", """
import json
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import fonts, ui_kit
fonts.apply(app)
from src.ui.styles import get_modern_style
app.setStyleSheet(get_modern_style())          # the app's sheet sets every widget's font
from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtGui import QFontInfo
holder = QWidget(); lay = QVBoxLayout(holder)
label = ui_kit.section_header("This chapter")
chip = ui_kit.status_chip("3 active", "success")
lay.addWidget(label); lay.addWidget(chip); holder.show(); app.processEvents()
print(json.dumps([label.text(), label.font().capitalization().name, QFontInfo(label.font()).family(),
                  label.font().pixelSize(), chip.text(), chip.styleSheet()]))
""")
    assert got[:4] == ["This chapter", "AllUppercase", "JetBrains Mono", 10]
    assert got[4] == "3 active" and "'JetBrains Mono'" in got[5] and "font-size: 10px" in got[5]


def test_the_kit_in_light_is_as_it_was(app):
    from src.ui import seen, theme, ui_kit
    from src.ui.styles import COLORS
    header = ui_kit.section_header("This chapter")
    assert header.styleSheet() == (f"color: {COLORS['ink_soft']}; font-size: 10px; font-weight: bold; "
                                   "letter-spacing: 1px; padding: 8px 2px 2px 2px;")
    chip = ui_kit.status_chip("3 active", "success")
    colour = ui_kit.colour_for("success")
    words = seen.read(colour, "card")                   # LF.8b: the green's own darker step, 4.5 to 1
    assert words != colour and theme.contrast(words, "#ffffff") >= 4.5
    assert chip.styleSheet() == (
        f"QLabel {{ color: {words}; border: 1px solid {colour}; border-radius: 8px;"
        " padding: 1px 7px; font-size: 10px; font-weight: bold; }")
    section = ui_kit.CollapsibleSection("Next fixes", "next_fixes")
    assert " font-weight: bold; font-size: 11px;" in section.header.styleSheet()
    assert theme.active_name() == "light"


def test_the_manuscript_font_is_not_the_interface_font():
    """Question d: the writer's font for the text is untouched. The editor's
    default comes from the project, not from the theme."""
    source = (ROOT / "src" / "ui" / "fonts.py").read_text()
    assert "manuscript" not in source.split('"""', 2)[2].lower()


@pytest.mark.parametrize("scale", ["compact", "large"])
def test_the_page_keeps_the_writers_font_in_nocturne(scale):
    """Question d: the text on the page looks as it does in Light (the
    platform font at 13 px where the text sets none of its own); only the
    interface around it changes."""
    got = _run("nocturne", scale, """
import json
from PyQt6.QtGui import QFontInfo
from PyQt6.QtWidgets import QApplication, QTextEdit
app = QApplication([])
from src.ui import fonts, theme
fonts.apply(app)
from src.ui.styles import get_modern_style
app.setStyleSheet(get_modern_style())
from src.ui.enhanced_text_editor import EnhancedTextEditor
page, other = EnhancedTextEditor(), QTextEdit()
page.show(); other.show(); app.processEvents()
print(json.dumps([QFontInfo(page.font()).family(), page.font().pixelSize(), theme.SYSTEM_FONT,
                  QFontInfo(other.font()).family()]))
""")
    assert got[:2] == [got[2], 13]
    assert got[3] == "Inter"

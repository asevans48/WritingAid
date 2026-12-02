"""N.12 Icons in place of emoji, in both themes.

The writer, 1 Dec 2026: "the icons should carry across both styles" and
"icons should be sooner". Emoji in the interface's words are drawn from
the bundled icon font (Material Symbols glyphs); no text changes, and the
writer's own emoji on the page keep their colour.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent


def _run(code: str, theme: str = "light"):
    env = dict(os.environ, WRITINGAID_THEME=theme, WRITINGAID_SCALE="compact",
               QT_QPA_PLATFORM="offscreen")
    env.pop("QT_DISABLE_EMOJI_SEGMENTER", None)          # icons.prepare() sets it
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n" + code],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_the_font_draws_every_mapped_emoji_and_the_selectors():
    from fontTools.ttLib import TTFont
    from src.ui import icons
    font = TTFont(str(icons.FILE))
    cmap = font.getBestCmap()
    assert set(icons.MAP) | set(icons.QUIET) == set(cmap)
    assert all(font["hmtx"][cmap[cp]][0] == 0 for cp in icons.QUIET)        # zero width
    assert all(font["hmtx"][cmap[cp]][0] > 0 for cp in icons.MAP)
    assert font["name"].getDebugName(1) == icons.FAMILY
    assert (ROOT / "assets" / "icons" / "LICENSE-MaterialSymbols.txt").is_file()


def test_typographic_signs_and_status_colours_stay_text():
    from src.ui import icons
    for sign in "→▸▾▶✓✕✗●○■★☆☐☑⌘⇧↑↓🔴🟡🟢⚪":
        assert ord(sign) not in icons.MAP, sign


def test_the_family_follows_every_text_family_in_both_themes():
    for theme in ("light", "nocturne"):
        got = _run("""
import json
from src.ui import fonts, styles, icons
print(json.dumps([styles.MODERN_STYLE.count(icons.FAMILY), fonts.css("body"), fonts.css_family("eyebrow")]))
""", theme)
        count, css, fam = got
        # Light: once, in the rule for every widget; Nocturne: there and in
        # each rule that names a role's own family
        assert count == 1 if theme == "light" else count > 1, theme
        assert "'WritingAid Icons'" in css
        assert fam == "" if theme == "light" else "'WritingAid Icons'" in fam


DRAW = """
import json
from src.ui import icons
icons.prepare()
from PyQt6.QtWidgets import QApplication, QLabel, QTextEdit
app = QApplication([])
loaded = icons.load()

def colourful(widget):
    widget.resize(260, 40); widget.show(); app.processEvents()
    img = widget.grab().toImage()
    n = 0
    for y in range(img.height()):
        for x in range(img.width()):
            c = img.pixelColor(x, y)
            if max(c.red(), c.green(), c.blue()) - min(c.red(), c.green(), c.blue()) > 60:
                n += 1
    return n

label = QLabel("✨ 🗑️ 🤖 💡")
label.setStyleSheet("QLabel { background: white; color: black; font-size: 18px; font-family: "
                    + icons.family_list("Helvetica Neue") + "; }")
page = QTextEdit()
page.setPlainText("✨ 🗑️ 🤖 💡")
page.setStyleSheet("QTextEdit { background: white; color: black; font-size: 18px; font-family: 'Helvetica Neue'; }")
print(json.dumps([loaded, label.text(), colourful(label), colourful(page)]))
"""


def test_buttons_draw_line_icons_and_the_page_keeps_colour_emoji():
    loaded, text, label_colour, page_colour = _run(DRAW)
    assert loaded
    assert text == "✨ 🗑️ 🤖 💡"                   # the words are untouched
    assert label_colour == 0                         # one colour: line icons
    if sys.platform == "darwin":                     # the system's colour emoji font
        assert page_colour > 50


def test_prepare_keeps_a_value_already_set(monkeypatch):
    from src.ui import icons
    monkeypatch.setenv(icons.SEGMENTER_ENV, "0")
    icons.prepare()
    assert os.environ[icons.SEGMENTER_ENV] == "0"
    monkeypatch.delenv(icons.SEGMENTER_ENV)
    icons.prepare()
    assert os.environ[icons.SEGMENTER_ENV] == "1"


def test_main_and_the_harness_prepare_before_the_application_exists():
    for path, create in (("main.py", "app = QApplication(sys.argv)"),
                         ("scripts/screen_harness.py", "app = QApplication(sys.argv[:1])")):
        text = (ROOT / path).read_text(encoding="utf-8")
        assert text.index("icons.prepare()") < text.index(create), path

"""N.1 The theme's tokens, with Light kept.

Light is today's app, value for value and character for character (the old
values are kept in ``tests/data/theme_light_before_n1.json``, taken before
the piece). Nocturne is DESIGN.md's, readable, and chosen only at start.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))                          # test_project_compat
sys.path.insert(0, str(ROOT / "scripts"))                               # kind_samples, harness_theme
BEFORE = json.loads((ROOT / "tests" / "data" / "theme_light_before_n1.json").read_text())


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


def _lum(hex_colour: str) -> float:
    h = hex_colour.lstrip("#")
    def channel(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(h[i:i + 2]) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _in_theme(theme: str, code: str) -> dict:
    """Run ``code`` (which prints one JSON value) in a fresh process drawing
    in ``theme``: the theme is chosen once, at start."""
    env = dict(os.environ, WRITINGAID_THEME=theme, QT_QPA_PLATFORM="offscreen")
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n" + code],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


DUMP = """
import json
from src.ui import styles, ui_kit
from src.utils.style_checks import KINDS
print(json.dumps({
  "COLORS": styles.COLORS, "MODERN_STYLE": styles.get_modern_style(),
  "FLAG_COLOURS": ui_kit.FLAG_COLOURS, "STAGE_COLOURS": ui_kit.STAGE_COLOURS,
  "KINDS": {k: v[1] for k, v in KINDS.items()},
  "PRIMARY_BUTTON": ui_kit.PRIMARY_BUTTON, "REMOVE_BUTTON": ui_kit.REMOVE_BUTTON,
  "TINTS": {k: list(v) for k, v in ui_kit.TINTS.items()},
}))
"""


# ── The two tables ───────────────────────────────────────────────────────

def test_both_tables_have_exactly_the_same_keys():
    from src.ui import theme
    assert set(theme.LIGHT) == set(theme.NOCTURNE)
    assert list(theme.LEGACY_KEYS) == list(BEFORE["COLORS"])     # the 48 old names, in order


def test_light_is_todays_app_character_for_character():
    from src.ui import styles, theme, ui_kit
    from src.utils.style_checks import KINDS
    assert theme.active_name() == "light"
    now = {
        "COLORS": styles.COLORS, "SYSTEM_FONT": styles.SYSTEM_FONT,
        "MODERN_STYLE": styles.get_modern_style(),
        "FLAG_COLOURS": ui_kit.FLAG_COLOURS, "STAGE_COLOURS": ui_kit.STAGE_COLOURS,
        "PROBLEM_COLOURS": ui_kit.PROBLEM_COLOURS, "CHART_COLOURS": ui_kit.CHART_COLOURS,
        "ARC_COLOURS": ui_kit.ARC_COLOURS, "TINTS": {k: list(v) for k, v in ui_kit.TINTS.items()},
        "PRIMARY_BUTTON": ui_kit.PRIMARY_BUTTON, "REMOVE_BUTTON": ui_kit.REMOVE_BUTTON,
        "plain_qss": [ui_kit.plain_qss(), ui_kit.plain_qss("QToolButton", 13, "8px 16px", True)],
        "text_style": [ui_kit.text_style(),
                       ui_kit.text_style("ink", 12, bold=True, italic=True, extra="x: y;")],
        "KINDS": {k: v[1] for k, v in KINDS.items()},
        "GAP": [ui_kit.GAP, ui_kit.PANEL_MARGIN, ui_kit.DIALOG_MARGIN],
    }
    # N.6: the page's rounded corners are the one change to Light the writer
    # asked for ("lights pages should be rounded as well", 1 Dec).
    assert now["MODERN_STYLE"].endswith(styles.PAGE_CORNERS)
    now["MODERN_STYLE"] = now["MODERN_STYLE"][:-len(styles.PAGE_CORNERS)]
    # LF.1: the pickers' chevron comes just before it (23 Dec).
    assert now["MODERN_STYLE"].endswith(styles.PICKER_ARROW)
    now["MODERN_STYLE"] = now["MODERN_STYLE"][:-len(styles.PICKER_ARROW)]
    # LF.8b: what Light's own words need to be read comes before that (24 Dec).
    assert now["MODERN_STYLE"].endswith(styles.LIGHT_SEEN)
    now["MODERN_STYLE"] = now["MODERN_STYLE"][:-len(styles.LIGHT_SEEN)]
    now["MODERN_STYLE"] = _without_icons(now["MODERN_STYLE"])
    for key, value in now.items():
        assert value == BEFORE[key], key


def _without_icons(sheet: str) -> str:
    """N.12: the other change to Light the writer asked for ("the icons
    should carry across both styles", 1 Dec): the icon font listed after the
    text family, once, in the rule for every widget."""
    from src.ui import icons
    added = f", '{icons.FAMILY}'"
    assert sheet.count(added) == 1
    return sheet.replace(added, "")


def test_light_in_its_own_process_is_todays_app_too():
    got = _in_theme("light", DUMP)
    from src.ui import styles
    got["MODERN_STYLE"] = _without_icons(
        got["MODERN_STYLE"].replace(styles.PAGE_CORNERS, "")    # N.6 and N.12, asked for
        .replace(styles.PICKER_ARROW, "")                       # LF.1, the pickers' chevron
        .replace(styles.LIGHT_SEEN, ""))                        # LF.8b, everything can be seen
    for key in ("COLORS", "MODERN_STYLE", "FLAG_COLOURS", "STAGE_COLOURS", "KINDS",
                "PRIMARY_BUTTON", "REMOVE_BUTTON", "TINTS"):
        assert got[key] == BEFORE[key], key


@pytest.mark.parametrize("theme", ["light", "nocturne"])
def test_a_pickers_arrow_is_a_picture_that_exists(theme):
    """LF.1: Light drew the arrow out of borders, which Qt paints as a small
    grey square. The rule that wins gives a picture and no border."""
    sheet = _in_theme(theme, DUMP)["MODERN_STYLE"]
    said = {}
    for rule in re.findall(r"QComboBox::down-arrow\s*\{([^}]*)\}", sheet):
        for line in filter(str.strip, rule.split(";")):
            name, _, value = line.partition(":")
            if name.strip() == "border":            # takes the earlier edges with it
                said = {k: v for k, v in said.items() if not k.startswith("border-")}
            said[name.strip()] = value.strip()
    picture = re.fullmatch(r"url\((.+)\)", said["image"])
    assert picture and Path(picture.group(1)).is_file()
    assert said["border"] == "none"
    assert not [k for k in said if k.startswith("border-")]


def test_nocturne_holds_the_design_and_keeps_every_old_name():
    from src.ui import theme
    got = _in_theme("nocturne", DUMP)
    assert list(got["COLORS"]) == list(BEFORE["COLORS"])           # no name lost or renamed
    assert got["COLORS"]["bg_light"] == "#090d16"                  # the window is the canvas
    assert got["COLORS"]["surface"] == "#1e293b"                   # a card
    assert got["COLORS"]["text_dark"] == "#f8fafc"                 # ordinary text
    assert got["FLAG_COLOURS"] == {"spelling": "#f43f5e", "grammar": "#10b981",
                                   "overuse": "#38bdf8", "overused_phrase": "#c084fc",
                                   "style": "#fbbf24"}
    assert got["STAGE_COLOURS"] == {"structure": "#8b5cf6", "scene": "#06b6d4",
                                    "line": "#f59e0b", "copyedit": "#10b981", "proof": "#f43f5e"}
    assert "#7c3aed" in got["PRIMARY_BUTTON"]                      # primary-fill under white
    style = got["MODERN_STYLE"]
    sheet = style.index("\nEnhancedTextEditor {\n    background-color: transparent")   # N.6: paper
    style = style[:sheet] + style[style.index("EnhancedTextEditor:focus", sheet):]
    assert "white" not in style.replace("white, a thin border", "")  # no light fill left
    for value in set(theme.LIGHT.values()) - set(theme.NOCTURNE.values()):
        if isinstance(value, str) and value.startswith("#") and len(value) == 7:
            assert value not in style, value


# ── Readable ─────────────────────────────────────────────────────────────

READABLE = [
    # (words, behind), every pair DESIGN.md allows, at 4.5 : 1 or better.
    *[(t, s) for t in ("text", "text-body", "text-soft") for s in ("canvas", "panel", "card")],
    ("text", "elevated"), ("text-body", "elevated"),
    ("text-faint", "panel"), ("text-faint", "canvas"),
    ("on-primary", "primary-fill"), ("on-primary", "primary-fill-hover"),
    ("remove-text", "remove-fill"), ("on-primary", "remove-fill-hover"),
    ("tooltip-text", "tooltip"), ("tooltip-palette-text", "tooltip-palette"),
    ("primary-text", "panel"), ("primary-text", "card"),
    *[(t, s) for t in ("success-text", "warning-text", "error-text") for s in ("panel", "card")],
    ("text", "selection"), ("page-text", "page"), ("text", "pane"), ("text", "field"),
    ("tab-selected-text", "panel"), ("hover-text", "tab-hover-wash"),
    # The older names, on what they are drawn on.
    ("text_dark", "bg_light"), ("text_dark", "surface"), ("ink", "surface"),
    ("ink_soft", "surface"), ("ink_faint", "surface"), ("text_secondary", "surface"),
    ("text_muted", "surface_muted"), ("primary_ink", "primary_tint"),
    ("success_ink", "success_tint"), ("warning_ink", "warning_tint"),
    ("error_ink", "error_tint"), ("info_ink", "info_tint"), ("violet_ink", "violet_tint"),
    ("ink", "surface_hover"),
    *[(f"tint-{h}-text", f"tint-{h}-fill") for h in ("blue", "pink", "green", "orange", "violet")],
]


@pytest.mark.parametrize("words,behind", READABLE)
def test_nocturne_text_is_readable(words, behind):
    from src.ui import theme
    t = theme.NOCTURNE
    assert ratio(t[words], t[behind]) >= 4.5, (words, behind, round(ratio(t[words], t[behind]), 2))


def test_nocturne_problem_and_stage_lines_show_on_the_page():
    """An underline or a band needs 3 : 1 against the page."""
    from src.ui import theme
    t = theme.NOCTURNE
    washes = {"kind-long-sentence", "kind-hard-sentence", "kind-sticky-sentence",
              "kind-transition", "kind-sensory", "kind-sentence-structure", "kind-breath"}
    lines = [k for k in t if k.startswith(("flag-", "kind-", "stage-")) and k not in washes]
    for key in lines:
        assert ratio(t[key], t["page"]) >= 3.0, key
    for key in washes:                                     # a wash leaves the words readable
        assert ratio(t["page-text"], t[key]) >= 7.0, key


def test_spelling_flags_stay_apart_from_each_other():
    from src.ui import theme
    t = theme.NOCTURNE
    five = [t[f"flag-{k}"] for k in ("spelling", "grammar", "overuse", "overused-phrase", "style")]
    assert len(set(five)) == 5


# ── Chosen once, at start ────────────────────────────────────────────────

@pytest.fixture
def stored(monkeypatch):
    """The Appearance setting in the tests' scratch QSettings, emptied
    before and after; WRITINGAID_THEME taken away so the setting is read."""
    from PyQt6.QtCore import QSettings
    from src.ui import theme
    monkeypatch.delenv(theme.ENV, raising=False)
    s = QSettings(theme.SETTINGS_ORG, theme.SETTINGS_APP)
    s.remove(theme.SETTINGS_KEY)
    yield s
    s.remove(theme.SETTINGS_KEY)
    s.sync()


@pytest.mark.parametrize("value", [None, "", "purple", 5, ["nocturne"]])
def test_a_missing_empty_or_unreadable_setting_means_nocturne(stored, value):
    """N.13 (2 Dec, the writer's yes): the app opens in Nocturne unless the
    writer chose a theme (it was Light until then)."""
    from src.ui import theme
    if value is not None:
        stored.setValue(theme.SETTINGS_KEY, value)
        stored.sync()
    assert theme.choice() == "nocturne"


def test_a_stored_light_stays_light(stored):
    from src.ui import theme
    stored.setValue(theme.SETTINGS_KEY, "light")
    stored.sync()
    assert theme.choice() == "light" and theme.chose()


def test_the_new_look_is_told_once_and_only_when_no_theme_was_chosen(stored, monkeypatch):
    from src.ui import theme, theme_notice
    monkeypatch.delenv(theme.ENV, raising=False)
    monkeypatch.setattr(theme, "is_nocturne", lambda: True)
    shown = []

    class Bar:
        def showMessage(self, words, ms=0):
            shown.append(words)

    class Window:
        def statusBar(self):
            return Bar()
    stored.remove(theme_notice.TOLD_KEY)
    stored.sync()
    assert theme_notice.tell(Window()) and not theme_notice.tell(Window())
    assert shown == [theme_notice.WORDS]
    stored.remove(theme_notice.TOLD_KEY)
    stored.setValue(theme.SETTINGS_KEY, "nocturne")
    stored.sync()
    assert not theme_notice.tell(Window())                   # chosen: never told
    stored.remove(theme_notice.TOLD_KEY)
    stored.sync()


def test_a_setting_that_cannot_be_read_at_all_means_nocturne(stored, monkeypatch):
    import PyQt6.QtCore as qtcore
    from src.ui import theme

    class Broken:
        def __init__(self, *a, **k):
            raise RuntimeError("no settings")
    monkeypatch.setattr(qtcore, "QSettings", Broken)
    assert theme.choice() == "nocturne"
    assert theme.store_choice("nocturne") is False


def test_the_stored_choice_is_read_and_the_variable_wins(stored, monkeypatch):
    from src.ui import theme
    stored.setValue(theme.SETTINGS_KEY, " Nocturne ")
    stored.sync()
    assert theme.choice() == "nocturne"
    monkeypatch.setenv(theme.ENV, "light")
    assert theme.choice() == "light"


def test_a_running_app_keeps_its_theme_after_a_new_choice(stored):
    from src.ui import theme
    before = theme.active_name()
    assert theme.store_choice("nocturne")
    assert theme.active_name() == before == "light"           # next start, not now
    assert theme.choice() == "nocturne"


# ── View ▸ Theme ─────────────────────────────────────────────────────────

def test_view_theme_offers_nocturne_and_light_and_writes_only_the_setting(app, stored, tmp_path):
    from PyQt6.QtCore import QSettings
    from PyQt6.QtWidgets import QMenu
    from src.ui import theme
    from src.ui.theme_menu import CHANGES_NEXT_TIME, add_theme_menu
    project = tmp_path / "project"
    project.mkdir()
    (project / "book.json").write_text('{"name": "x"}')
    (project / "companion_state.json").write_text("{}")
    before_files = {p.name: p.read_bytes() for p in project.iterdir()}
    others = {k: QSettings(theme.SETTINGS_ORG, theme.SETTINGS_APP).value(k)
              for k in QSettings(theme.SETTINGS_ORG, theme.SETTINGS_APP).allKeys()}

    view = QMenu("View")
    said = []
    menu = add_theme_menu(view, None, notify=said.append)
    assert menu.title() == "&Theme"
    assert [a.text() for a in menu.actions()] == ["&Nocturne", "&Light"]
    acts = menu.theme_actions
    assert acts["nocturne"].isChecked() and not acts["light"].isChecked()   # N.13: the default

    acts["light"].trigger()
    assert stored.value(theme.SETTINGS_KEY) == "light"
    assert said == [CHANGES_NEXT_TIME]
    assert acts["light"].isChecked() and not acts["nocturne"].isChecked()
    acts["light"].trigger()                                        # the same again: nothing said
    assert said == [CHANGES_NEXT_TIME]
    acts["nocturne"].trigger()
    assert stored.value(theme.SETTINGS_KEY) == "nocturne"
    assert said == [CHANGES_NEXT_TIME] * 2

    after = QSettings(theme.SETTINGS_ORG, theme.SETTINGS_APP)
    assert set(after.allKeys()) - set(others) <= {theme.SETTINGS_KEY}
    assert {p.name: p.read_bytes() for p in project.iterdir()} == before_files
    assert theme.active_name() == "light"                         # the running app is unchanged


def test_a_chosen_theme_says_it_is_waiting_until_it_is_dismissed(app, stored):
    """E.13: the writer clicked Nocturne and saw nothing happen."""
    from PyQt6.QtWidgets import QMainWindow
    from src.ui import theme
    from src.ui.theme_menu import CHANGES_NEXT_TIME, add_theme_menu
    win = QMainWindow()
    acts = add_theme_menu(win.menuBar().addMenu("View"), win).theme_actions
    now = theme.active_name()
    other = "nocturne" if now == "light" else "light"
    acts[now].trigger()
    acts[other].trigger()
    line = win._theme_waiting
    assert not line.isHidden() and line.label.text() == f"{other.capitalize()} is chosen. {CHANGES_NEXT_TIME}"
    win.statusBar().showMessage("Saved", 1)                        # another message does not end it
    win.statusBar().clearMessage()
    assert not line.isHidden()
    acts[now].trigger()                                            # the theme in use: nothing waits
    assert line.isHidden()
    acts[other].trigger()
    assert not line.isHidden()
    line.ok.click()
    assert line.isHidden() and theme.choice() == other
    win.deleteLater()


# ── The palette for widgets with no style sheet ──────────────────────────

def test_apply_palette_changes_nothing_in_light(app):
    from src.ui import theme
    before = app.palette()
    theme.apply_palette(app)
    assert app.palette() == before


def test_apply_palette_darkens_the_unstyled_widgets_in_nocturne():
    got = _in_theme("nocturne", """
import json
from PyQt6.QtGui import QPalette
from PyQt6.QtWidgets import QApplication
from src.ui import theme
app = QApplication([])
theme.apply_palette(app)
p = app.palette()
print(json.dumps({"window": p.color(QPalette.ColorRole.Window).name(),
                  "base": p.color(QPalette.ColorRole.Base).name(),
                  "text": p.color(QPalette.ColorRole.Text).name()}))
""")
    assert got == {"window": "#090d16", "base": "#0f172a", "text": "#f8fafc"}


# ── The harness's contrast report ────────────────────────────────────────

def test_the_contrast_report_finds_grey_on_white_and_not_black(app):
    from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget
    import harness_theme
    box = QWidget()
    box.setStyleSheet("background: #ffffff;")
    lay = QVBoxLayout(box)
    faint = QLabel("Faint words here")
    faint.setStyleSheet("color: #c0c0c0; font-size: 16px;")
    clear = QLabel("Clear words here")
    clear.setStyleSheet("color: #111111; font-size: 16px;")
    lay.addWidget(faint)
    lay.addWidget(clear)
    box.resize(300, 120)
    box.show()
    app.processEvents()
    found = harness_theme.measure(box, box.grab())
    box.close()
    words = [f["words"] for f in found]
    assert "Faint words here" in words and "Clear words here" not in words
    assert all(f["ratio"] < 4.5 for f in found)


def test_the_harness_picks_light_unless_told(monkeypatch):
    import harness_theme
    monkeypatch.setenv("WRITINGAID_THEME", "nocturne")
    harness_theme.choose(None)
    assert os.environ["WRITINGAID_THEME"] == "light"
    harness_theme.choose("nocturne")
    assert os.environ["WRITINGAID_THEME"] == "nocturne"


# ── Nothing stored changes (rule 11) ─────────────────────────────────────

class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 30, 9, 0, 0)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


def _round_trip(app, path):
    from PyQt6.QtWidgets import QMenu
    from src.models.project import WriterProject
    from src.ui.theme_menu import add_theme_menu
    q = WriterProject.load_project(str(path))
    view = QMenu("View")                              # kept while the entries are used
    menu = add_theme_menu(view, None, notify=lambda _m: None)
    menu.theme_actions["light"].trigger()
    app.processEvents()
    q.save_project(str(path))
    view.deleteLater()


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, stored, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        _round_trip(app, path)
        first = path.read_bytes()
        state = sorted(Path(path).parent.glob("*"))
        _round_trip(app, path)
        assert path.read_bytes() == first
        assert sorted(Path(path).parent.glob("*")) == state            # no new side file
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_a_novel_saved_in_nocturne_is_the_same_bytes_as_in_light(tmp_path):
    """The theme is never written into a project: the same project saved by
    a Light process and by a Nocturne process is the same, byte for byte."""
    from test_project_compat import _v1_project_dir
    code = """
import json, shutil, sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0, 'tests')
import src.models.project as model
class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 30, 9, 0, 0)
model.datetime = Frozen
from PyQt6.QtWidgets import QApplication
from src.ui.styles import get_modern_style
from src.ui import theme
app = QApplication([])
app.setStyleSheet(get_modern_style())
theme.apply_palette(app)
path = Path(%r)
q = model.WriterProject.load_project(str(path))
q.save_project(str(path))
print(json.dumps({"theme": theme.active_name(), "bytes": path.read_bytes().decode("utf-8", "replace")}))
"""
    results = {}
    d, path = _v1_project_dir()
    pristine = tmp_path / "pristine"
    shutil.copytree(d, pristine)
    try:
        for name in ("light", "nocturne"):              # the same folder, as it was, each time
            shutil.rmtree(d, ignore_errors=True)
            shutil.copytree(pristine, d)
            results[name] = _in_theme(name, code % str(path))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    assert results["light"]["theme"] == "light" and results["nocturne"]["theme"] == "nocturne"
    # Three fields take the clock from defaults the frozen time does not
    # reach (a draft's created_at and updated_at, the story memory's
    # last_updated): two Light processes differ there too, so the clock
    # readings with microseconds are left out here. Within one process the
    # file is compared whole, byte for byte (the tests above).
    import re
    clock = re.compile(r'"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d+"')
    light, nocturne = (clock.sub('"<clock>"', results[n]["bytes"]) for n in ("light", "nocturne"))
    assert light == nocturne


def _kinds():
    from src.models import project_kind as pk
    return list(pk.ORDER)


@pytest.mark.parametrize("kind", _kinds())
def test_a_project_of_each_kind_opens_and_saves_unchanged(app, stored, tmp_path, kind, monkeypatch):
    import src.models.project as model
    from kind_samples import build
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def files():
        return {k: v for k, v in _files(folder).items() if "backup_" not in k}
    _round_trip(app, path)
    before = files()
    _round_trip(app, path)
    assert files() == before

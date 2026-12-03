"""N.10 Publish and Studio in Nocturne: Publishing, Visuals and the Video
Studio (decision 27). Light is today's app, but for one fix in both
themes: Publishing's title-page details go under the route when the two
do not fit side by side (tiled, they ran off the screen)."""

import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent

HEAD = """
import json, sys
sys.path.insert(0, '.')
from PyQt6.QtWidgets import QApplication, QWidget, QLabel, QPushButton, QBoxLayout
app = QApplication([])
from src.ui.styles import get_modern_style
app.setStyleSheet(get_modern_style())
"""


def _run(code: str, theme: str = "nocturne"):
    env = dict(os.environ, WRITINGAID_THEME=theme, WRITINGAID_SCALE="compact",
               QT_QPA_PLATFORM="offscreen")
    out = subprocess.run([sys.executable, "-c", HEAD + code], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=240)
    assert out.returncode == 0, out.stderr[-2500:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_light_studio_look_does_nothing_but_the_fix():
    from PyQt6.QtWidgets import QApplication, QListWidget
    app = QApplication.instance() or QApplication([])          # kept: a dropped app aborts
    assert app is not None
    from src.ui import studio_look
    lst = QListWidget()
    studio_look.list_cards(lst)
    assert lst.styleSheet() == "" and studio_look.grid_pen() is None


PUBLISHING = """
from src.ui.agent_manager_widget import AgentManagerWidget
w = AgentManagerWidget()
out = {}
for width in (1440, 600):
    w.resize(width, 900); w.show(); app.processEvents(); app.processEvents()
    row = w.route_form.parentWidget().layout()
    keeper = getattr(w.route_form.parentWidget(), "_columns_keeper", None)
    out[str(width)] = keeper.row.direction().name if keeper else "none"
out["buttons"] = sorted(b.text() for b in w.findChildren(QPushButton))
out["crumb"] = " ".join(l.text() for l in w.findChildren(QLabel) if l.objectName() == "screenCrumb")
x = w.contact_form.mapTo(w, w.contact_form.rect().topRight()).x()
out["details_fit"] = x <= w.width() + 1
print(json.dumps(out))
"""


def test_publishing_details_stack_when_narrow_in_both_themes():
    for theme in ("light", "nocturne"):
        got = _run(PUBLISHING, theme=theme)
        assert got["1440"] == "LeftToRight" and got["600"] == "TopToBottom", (theme, got)
        assert got["details_fit"], theme


def test_nocturne_publishing_keeps_every_button_and_gets_its_crumb():
    dark, light = _run(PUBLISHING), _run(PUBLISHING, theme="light")
    assert dark["buttons"] == light["buttons"]
    assert "Publish" in dark["crumb"] and not light["crumb"]


VISUALS = """
from src.ui.image_generator_widget import ImageGeneratorWidget
w = ImageGeneratorWidget()
w.resize(1440, 900); w.show(); app.processEvents(); app.processEvents()
from PyQt6.QtWidgets import QGroupBox
groups = {g.title(): g for g in w.findChildren(QGroupBox)}
gen, gal = groups.get("Generate New Image"), groups.get("Generated Images")
side = gen.mapTo(w, gen.rect().topLeft()).y() == gal.mapTo(w, gal.rect().topLeft()).y()
lst = w.image_list
pic = w.preview_label.mapTo(w, w.preview_label.rect().topLeft())
grid = lst.mapTo(w, lst.rect().topLeft())
print(json.dumps({"side": side, "picture_beside": pic.x() > grid.x() + lst.width() // 2,
                  "grid": lst.viewMode().name,
                  "buttons": sorted(b.text() for b in w.findChildren(QPushButton))}))
"""


def test_nocturne_visuals_settings_left_and_picture_right():
    dark, light = _run(VISUALS), _run(VISUALS, theme="light")
    # Question 3 (f), answered 30 Nov, built 2 Dec (round 127): the gallery
    # is a grid of picture cards at the left, the chosen picture beside it.
    assert dark["side"] and dark["picture_beside"] and dark["grid"] == "IconMode"
    assert not light["side"] and light["grid"] == "ListMode"   # Light as it was
    assert dark["buttons"] == light["buttons"]


def test_nocturne_video_studio_tools_on_one_card():
    got = _run("""
from src.ui.video_studio.studio_widget import VideoStudioWidget
w = VideoStudioWidget()
bar = getattr(w, "tool_bar_card", None)
inside = [b.text() for b in w.findChildren(QPushButton) if bar is not None and bar.isAncestorOf(b)]
print(json.dumps([bar is not None, len(inside), sorted(b.text() for b in w.findChildren(QPushButton))]))
""")
    has_bar, inside, _buttons = got
    assert has_bar and inside >= 8

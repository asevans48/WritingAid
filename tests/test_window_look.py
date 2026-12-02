"""N.11 Settings and the remaining windows in Nocturne. Light is today's
app: ``window_look`` does nothing there, and the swapped white (the
interview's reply bubble) is white in Light."""

import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent


def _run(code: str, theme: str = "nocturne"):
    env = dict(os.environ, WRITINGAID_THEME=theme, QT_QPA_PLATFORM="offscreen")
    script = ("import json, sys\nsys.path.insert(0, '.')\n"
              "from PyQt6.QtWidgets import QApplication, QListWidget, QLabel\n"
              "app = QApplication([])\n" + code)
    out = subprocess.run([sys.executable, "-c", script], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


CODE = """
from src.ui import window_look, theme
lst = QListWidget(); title, line = QLabel("CreativeOS"), QLabel("x")
window_look.page_list(lst); window_look.launcher_title(title, line)
from src.ui.interview_chat import _bubble
print(json.dumps([lst.styleSheet(), title.styleSheet(), _bubble("hi"), theme.color("primary"),
                  theme.color("card")]))
"""


def test_light_window_look_does_nothing_and_the_bubble_stays_white():
    sheet, title, bubble, _p, _c = _run(CODE, theme="light")
    assert sheet == "" and title == ""
    assert "background-color:white" in bubble


def test_nocturne_settings_pages_and_launcher_title():
    sheet, title, bubble, primary, card = _run(CODE)
    assert f"border-left: 3px solid {primary}" in sheet and "border: none" in sheet
    assert "font-size" in title
    assert f"background-color:{card}" in bubble and "white;" not in bubble.split("color:")[0]

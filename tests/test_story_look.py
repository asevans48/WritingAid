"""N.9 Story in Nocturne: Plot, Characters and World, built to README
decision 27 (labels allowed). Light is today's app: ``story_look`` does
nothing there. The Nocturne tests start their own process."""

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
from PyQt6.QtWidgets import QApplication, QWidget, QLabel, QPushButton, QTabWidget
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


def test_light_story_look_does_nothing():
    from src.ui import story_look, theme
    assert story_look.act_header("Act I", 0, 0) is None
    assert story_look.card_sheet() is None and story_look.add_sheet() is None
    assert story_look.columns(2000) == 1
    assert theme.LIGHT["field"] == "white"                 # the swapped white stays white


PLOT = """
from src.models.project import PlotEvent
from src.ui.story_planning_widget import StoryPlanningWidget
w = StoryPlanningWidget()
w.resize(1440, 900)
w.show(); app.processEvents()
pm = w.plot_manager
tabs = pm._ai_tabs_widget
events = [PlotEvent(id=f"e{i}", title=f"Beat {i}", act=1, stage="rising_action",
                    sort_order=i) for i in range(3)]
from src.ui.plot.plot_timeline import PlotTimelineWidget
tl = PlotTimelineWidget()
tl.resize(1200, 800); tl.show(); app.processEvents()
tl.set_events(events, 3, ["Act I", "Act II", "Act III"]); app.processEvents()
from src.ui.plot.plot_timeline import _EventCard
cards = [c for c in tl.findChildren(_EventCard) if c.isVisible()]
ys = sorted({c.mapTo(tl, c.rect().topLeft()).y() for c in cards})
crumbs = [l.text() for l in w.findChildren(QLabel) if l.objectName() == "screenCrumb"]
heads = [l.text() for l in tl.findChildren(QLabel) if l.isVisible()]
pic = pm.pyramid_visual.grab().toImage()
print(json.dumps({
    "tabs": [tabs.tabText(i) for i in range(tabs.count())],
    "cards": len(cards), "rows": len(ys),
    "crumb": " ".join(crumbs),
    "story_cards": len([x for x in w.findChildren(QWidget) if x.objectName() == "storyCard"]),
    "heads": heads, "drawn": pic.width() > 0,
}))
"""


def test_nocturne_plot_matches_its_mock_and_keeps_every_tab():
    dark, light = _run(PLOT), _run(PLOT, theme="light")
    assert dark["tabs"] == light["tabs"] and len(dark["tabs"]) == 6
    assert "Subproject" in dark["crumb"] and "Plot" in dark["crumb"] and not light["crumb"]
    assert dark["story_cards"] == 2 and light["story_cards"] == 0
    assert dark["cards"] == light["cards"] == 3
    assert dark["rows"] == 2 and light["rows"] == 3           # two across, as the mock
    assert "ACT I" in dark["heads"] and dark["drawn"]


def test_nocturne_characters_show_their_role_under_the_name():
    got = _run("""
from src.models.project import Character
from src.ui.characters_widget import CharactersWidget
w = CharactersWidget()
w.load_data([Character(id="m", name="Mara Venn", character_type="protagonist"),
             Character(id="t", name="Tobin", character_type="minor")])
lst = w.character_list
d = lst.itemDelegate()
texts = [lst.item(i).text() for i in range(lst.count())]
roles = [(d.character_of(lst.item(i).data(256)).character_type or "").capitalize()
         for i in range(lst.count())]
print(json.dumps([type(d).__name__, texts, roles]))
""")
    kind, texts, roles = got
    assert kind == "RowDelegate"                     # N.16: a picture, the name, the role
    assert texts == ["Mara Venn", "Tobin"] and roles == ["Protagonist", "Minor"]   # names as they were


def test_nocturne_world_has_no_white_left_and_a_heading():
    got = _run("""
from src.ui.comprehensive_worldbuilding_widget import ComprehensiveWorldBuildingWidget
w = ComprehensiveWorldBuildingWidget()
sheets = [x.styleSheet() for x in w.findChildren(QWidget)]
crumbs = [l.text() for l in w.findChildren(QLabel) if l.objectName() == "screenCrumb"]
print(json.dumps([any("background-color: white" in s for s in sheets), " ".join(crumbs)]))
""")
    white, crumb = got
    assert not white and "World" in crumb and "Project" in crumb


def test_the_swapped_files_hold_no_white_background():
    for f in ("src/ui/worldbuilding/faction_builder.py", "src/ui/worldbuilding/timeline_builder.py",
              "src/ui/worldbuilding/politics_builder.py", "src/ui/worldbuilding/economy_builder.py",
              "src/ui/worldbuilding/hierarchy_builder.py", "src/ui/plot/freytag_pyramid_visual.py",
              "src/ui/characters/character_timeline.py", "src/ui/plot/plot_manager.py"):
        text = (ROOT / f).read_text(encoding="utf-8")
        assert "background-color: white" not in text, f

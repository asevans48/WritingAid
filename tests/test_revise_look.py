"""N.8 Revise in Nocturne: the Critique's scorecard, Prose Profile and
Attributions.

Light is today's app: every function in ``revise_look`` does nothing there.
The Nocturne tests start their own process (tests draw in Light).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent

GRADER = """
import json, uuid, tempfile
from PyQt6.QtWidgets import QApplication, QPushButton
app = QApplication([])
import src.ui.scorecard_widget as sw
class _S:
    store = {}
    def value(self, k, d=None): return self.store.get(k, d)
    def setValue(self, k, v): self.store[k] = v
sw._settings = lambda: _S()
from src.models.project import Chapter, Manuscript, WriterProject
from src.ui.grader_widget import GraderWidget
TEXT = ("Its a beutiful day and he dont care. The rain fell on the roofs of the town.\\n"
        "The night was very dark and terribly cold and frightening and so very lonely.\\n") * 6
CLEAN = ("The rain fell on the roofs of the town. She walked to the harbor.\\n"
         "Gulls turned over the water and the boats came in one by one.\\n") * 10
p = WriterProject(name="Book", manuscript=Manuscript(title="Book"))
p.project_path = tempfile.mkdtemp() + "/book.writerproj"
for i, t in enumerate((TEXT, CLEAN)):
    ch = Chapter(id=str(uuid.uuid4()), number=i + 1, title=f"Chapter {i + 1}",
                 folder_root=p.manuscript.folder_root)
    ch.content = t
    p.manuscript.chapters.append(ch)
g = GraderWidget()
g.resize(WIDTH, 900)
g.show()
g.set_project(p)
sc = g.scorecard
sc.refresh()
from src.ui import background
for _ in range(200):
    background.wait_all(5000)
    app.processEvents()
    if sc._task is None:
        break
app.processEvents()
"""


def _run(code: str, theme: str = "nocturne", width: int = 1300):
    env = dict(os.environ, WRITINGAID_THEME=theme, WRITINGAID_SCALE="compact",
               QT_QPA_PLATFORM="offscreen")
    script = "import sys; sys.path.insert(0, '.')\n" + GRADER.replace("WIDTH", str(width)) + code
    out = subprocess.run([sys.executable, "-c", script], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=240)
    assert out.returncode == 0, out.stderr[-2500:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_light_revise_look_does_nothing():
    from PyQt6.QtWidgets import QApplication, QLabel, QTableWidget
    app = QApplication.instance() or QApplication([])          # kept: a dropped app aborts
    assert app is not None
    from src.ui import revise_look
    table = QTableWidget()
    header, delegate = table.horizontalHeader(), table.itemDelegate()
    revise_look.score_header(table)
    revise_look.chip_cells(table)
    assert table.horizontalHeader() is header and table.itemDelegate() is delegate
    title, words = QLabel("t"), QLabel("d")
    title.setStyleSheet("font-size: 18px;")
    revise_look.heading(title, words)
    assert title.styleSheet() == "font-size: 18px;" and words.styleSheet() == ""
    assert revise_look.ribbon_html(["structure"], {}, ["structure"], lambda s: False, {}, "h") is None
    assert revise_look.legend_mark() == "■" and revise_look.link("#123456") == "#123456"


CHECKS = """
from src.ai import readiness as rd
from src.ui import revise_look
t = sc.table
grid = rd.grid(sc.report)
counted = {s: 0 for s in revise_look.COUNTED}
for _ch, cells in grid.rows:
    for res in cells:
        if res is not None and res.status in counted:
            counted[res.status] += 1
marked = unmarked = 0
for r in range(t.rowCount()):
    for c in range(t.columnCount()):
        it = t.item(r, c)
        coloured = it is not None and it.background().style().name != "NoBrush"
        if coloured:
            marked += it.data(revise_look.STATUS_ROLE) is not None
            unmarked += it.data(revise_look.STATUS_ROLE) is None
from PyQt6.QtWidgets import QGroupBox, QWidget
buttons = sorted(b.text() for b in g.findChildren(QPushButton) if not b.isHidden())
sections = len([w for w in g.findChildren(object) if type(w).__name__ == "CollapsibleSection"])
heads = [t.horizontalHeaderItem(c).text() for c in range(t.columnCount())]
picture = t.horizontalHeader().grab().toImage()
sc._on_cell(1, 0)
cell_issues = sc.issues.toPlainText()
sc._select_row(1, None)
row_issues = sc.issues.toPlainText()
print(json.dumps({
    "header": type(t.horizontalHeader()).__name__,
    "delegate": type(t.itemDelegate()).__name__,
    "share": getattr(getattr(sc, "share_bar", None), "counts", None), "counted": counted,
    "marked": marked, "unmarked": unmarked,
    "buttons": buttons, "sections": sections, "heads": heads,
    "drawn": picture.width() > 0,
    "in_head": bool(getattr(sc, "head_card", None)) and sc.head_card.isAncestorOf(sc.figure_label),
    "in_heading": any(w.objectName() == "screenHeading" and w.isAncestorOf(sc.check_btn)
                      and w.isAncestorOf(sc.model_link) for w in g.findChildren(QWidget)),
    "crumb": " ".join(w.text() for w in g.findChildren(type(sc.ribbon))
                      if w.objectName() == "screenCrumb"),
    "empty": g._summary_browser.toHtml(),
    "groups": [b.title() for b in g.findChildren(QGroupBox)],
    "in_table": bool(getattr(sc, "table_card", None)) and sc.table_card.isAncestorOf(sc.table),
    "cards_shown": bool(getattr(sc, "table_card", None)) and sc.table_card.isVisible(),
    "ribbon": sc.ribbon.text(),
    "cell": cell_issues[:400], "row": row_issues[:400],
    "title_heading": bool(g.findChildren(type(sc.ribbon))[0].property("heading")) or any(
        bool(w.property("heading")) for w in g.findChildren(type(sc.ribbon))),
}))
"""


def test_nocturne_scorecard_is_chips_cards_and_a_share_bar():
    got = _run(CHECKS)
    assert got["header"] == "ScoreHeader" and got["delegate"] == "ChipDelegate" and got["drawn"]
    assert got["marked"] > 0 and got["unmarked"] == 0         # every coloured cell is a chip
    assert got["share"] == got["counted"]                       # the counted cells only
    assert got["in_head"] and got["in_table"] and got["cards_shown"]
    assert got["in_heading"]                    # N.8b: the two buttons at the title's right
    assert "Revise" in got["crumb"] and "Critique" in got["crumb"]
    assert "No critique run yet" in got["empty"] and "Run Critique" in got["empty"]
    assert "1. SCOPE" in got["groups"] and "2. REPORTS TO RUN" in got["groups"]
    for stage in ("Structure", "Scene", "Line", "Copyedit", "Proof"):
        assert stage in got["ribbon"]
    assert "click a stage to show or hide its checks" in got["ribbon"]
    assert got["title_heading"]


def test_nocturne_keeps_every_control_word_and_click_of_light():
    dark, light = _run(CHECKS), _run(CHECKS, theme="light")
    assert dark["buttons"] == light["buttons"]                  # the same buttons, same words
    assert dark["sections"] == light["sections"]
    assert "Scope" in light["groups"] and "1. SCOPE" not in light["groups"]   # Light as it was
    assert dark["heads"] == light["heads"]                      # the same column names
    assert dark["cell"] == light["cell"] and dark["row"] == light["row"]   # clicks open the same
    assert light["header"] == "QHeaderView" and light["share"] is None


def test_nocturne_folded_stages_are_chips_with_their_worst_state():
    got = _run("""
from src.ui import revise_look
t = sc.table
heads = [t.horizontalHeaderItem(c).text() for c in range(t.columnCount())]
marks = [t.item(r, c).data(revise_look.STATUS_ROLE) for r in range(t.rowCount())
         for c in range(t.columnCount()) if t.item(r, c) is not None]
print(json.dumps([heads, [m for m in marks if m]]))
""", width=900)
    heads, marks = got
    assert heads and all("check" in h and "\\n" in json.dumps(h) for h in heads)
    assert marks


def test_nocturne_two_columns_from_1200():
    got = _run("""
from PyQt6.QtWidgets import QFrame, QBoxLayout
from src.ui.prose_profile_widget import ProseProfileWidget
from src.ui import revise_look
w = ProseProfileWidget()
panel = QFrame(w)
w.content_layout.insertWidget(w.content_layout.count() - 1, panel)
revise_look.prose_columns(w, panel)
row = next(w.content_layout.itemAt(i).layout() for i in range(w.content_layout.count())
           if w.content_layout.itemAt(i).layout() is not None)
out = []
for width in (1300, 1000):
    w.resize(width, 800)
    w.show()
    app.processEvents()
    out.append(row.direction() == QBoxLayout.Direction.LeftToRight)
out.append([row.stretch(0), row.stretch(1)])
w.resize(1300, 800); app.processEvents()
out.append([row.stretch(0), row.stretch(1)])
print(json.dumps(out))
""")
    wide, narrow, narrow_stretch, wide_stretch = got
    assert wide and not narrow
    assert narrow_stretch == [0, 0] and wide_stretch == [58, 42]


def test_nocturne_attributions_list_and_preview_take_the_height():
    got = _run("""
from src.ui.attributions_tab import AttributionsTab
from PyQt6.QtWidgets import QSplitter
tab = AttributionsTab()
tab.resize(1440, 900)
tab.show()
app.processEvents()
split = tab.findChild(QSplitter)
sizes = split.sizes()
print(json.dumps([split.height(), sizes[0] / max(1, sum(sizes))]))
""")
    height, share = got
    assert height > 700                                  # no gaps above the list
    assert 0.5 < share < 0.66


def test_nocturne_set_up_never_runs_off_the_screen():
    """N.8b found: with a podcast's wider set-up the three groups side by
    side ran past the window at 1440 px. They sit side by side only where
    the view holds them."""
    got = _run("""
from PyQt6.QtWidgets import QScrollArea
setup = next(w for w in g.findChildren(object) if type(w).__name__ == "CollapsibleSection")
setup.set_open(True)
out = []
for width in (1440, 1000):
    g.resize(width, 900)
    app.processEvents(); app.processEvents()
    scroll = g.findChild(QScrollArea)
    out.append([scroll.widget().width() <= scroll.viewport().width() + 1,
                setup._columns_keeper.row.direction().name])
print(json.dumps(out))
""", width=1440)
    for fits, _direction in got:
        assert fits
    assert got[1][1] == "TopToBottom"


def test_nocturne_prose_profile_rows_split_into_two_cards():
    """Since N.14 (both themes): the Kind, Checks, Length and Voice rows in
    "Project and scope", apart from Project Targets' fields."""
    got = _run("""
from PyQt6.QtWidgets import QWidget
from src.ui.prose_profile_widget import ProseProfileWidget
w = ProseProfileWidget()
card = w.kind_row.parentWidget()
print(json.dumps([card is not None and card.isAncestorOf(w.checks_row),
                  card is not None and not card.isAncestorOf(w.tone_edit)]))
""")
    assert got == [True, True]


REPORT = ("<style>old</style><h2>Pacing — Thriller</h2>"
          "<div class='chapter-block'><div class='chapter-title'>Chapter 1</div>"
          "<div class='summary'>Tight.</div><h4>Narrative</h4>"
          "<div class='narrative'><p>The <b>storm</b> breaks.</p><div>inner</div></div>"
          "<h4 class='major-heading'>Major issues (1)</h4><ul class='findings major'>"
          "<li>Slow middle <a href='rate-item:x:0:0:good'>👍</a></li></ul></div>"
          "<p>after</p>")


def test_light_reports_are_as_they_were():
    from src.ui import revise_look
    assert revise_look.report_html(REPORT) == REPORT


def test_nocturne_report_blocks_are_cards_with_the_same_words_and_links():
    got = _run(f"""
import json, re
from src.ui import revise_look
html = revise_look.report_html({REPORT!r})
text = lambda h: re.sub(r"\\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", "", h, flags=re.S))).strip()
print(json.dumps([html.count("<table"), "chapter-block" in html, "class='narrative'" in html,
                  text(html) == text({REPORT!r}), "rate-item:x:0:0:good" in html,
                  html.count("<style>")]))
""")
    tables, block_left, narrative_left, same_words, link, styles = got
    assert tables == 2 and not block_left and not narrative_left
    assert same_words and link and styles == 1

"""LF.8b: everything on Write can be seen; every other screen, LF.14 in Light, LF.20 in Nocturne.

The writer, 23 Dec: "stick to the color scheme but make sure everything is
visible". Words at 4.5 to 1, marks at 3 to 1, a thing that cannot be used yet
at 3 to 1, no words under the type scale's smallest size, and only the theme's
own colours. Measured in pictures with the app's sheet on, as the harness does.
"""

from __future__ import annotations

import functools
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import harness_seen  # noqa: E402
import harness_theme  # noqa: E402

THEMES = ("light", "nocturne")


def _run(theme: str, *args: str) -> dict:
    """The last line printed by a process of its own drawing in ``theme``."""
    out = subprocess.run(
        [sys.executable, *args], cwd=str(ROOT), capture_output=True, text=True, timeout=240,
        env=dict(os.environ, WRITINGAID_THEME=theme, WRITINGAID_SCALE="compact",
                 QT_QPA_PLATFORM="offscreen"))
    assert out.returncode == 0, out.stderr[-2500:]
    return json.loads(out.stdout.strip().splitlines()[-1])


@functools.lru_cache(maxsize=None)
def _states(theme: str) -> dict:
    return _run(theme, "scripts/harness_seen_states.py")


@pytest.mark.parametrize("part", ["the line", "planner", "feedback", "preview", "chat", "menu"])
@pytest.mark.parametrize("theme", THEMES)
def test_everything_drawn_on_write_can_be_seen(theme, part):
    """The line, each of the panel's four tabs in each of its states, and their menus."""
    looked = {name: found for name, found in _states(theme).items() if name.startswith(part)}
    assert len(looked) >= {"the line": 3, "planner": 11, "feedback": 9, "preview": 1, "chat": 8,
                           "menu": 14}[part]
    assert {name: found for name, found in looked.items() if found} == {}


@pytest.mark.parametrize("theme", THEMES)
def test_feedback_with_every_section_open_fits_the_narrowest_panel(theme):
    """LF.13, in each theme's own letters (Light's in ``test_panel_width.py`` too)."""
    assert _states(theme)["fits"] == {"panel": 300, "shut": [], "cut": {}}


PARTS = """
import json, re
from pathlib import Path
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import seen, styles, theme, ui_kit
from src.ui.outline_panel import SURFACES
from src.ui.size_box import sheet
from src.ui.tab_names import colour_rule
from src.ui.styles import T
c = theme.contrast
pictures = set(re.findall(r"url\\(([^)]+arrow[^)]+)\\)", styles.get_modern_style() + sheet()))
arrows = {Path(p).name: c(re.search(r'stroke="(#\\w+)"', Path(p).read_text()).group(1), T["field"]) for p in pictures}
v = lambda n: T[n] if n in T else n
print(json.dumps({
    "arrows": arrows,
    "greys": [seen.GREY_OUT, seen.EDGE],
    "white on violet": [c(T["on-primary"], T[n]) for n in (seen.FILL, seen.FILL_OVER)],
    "chip": c(seen.read("primary-text", "primary-tint"), T["primary-tint"]),
    "stages": {k: min(c(seen.read(hue, s), v(s)) for s in SURFACES) for k, hue in ui_kit.ARC_COLOURS.items()},
    "discs": {k: c(*seen.disc(hue)) for k, hue in ui_kit.ARC_COLOURS.items()},
    "made": [seen.read(n, s) for n in T if str(T[n]).startswith("#") and len(str(T[n])) == 7
             for s in ("card", "primary_tint", "success_tint", seen.WINDOW)],
    "scheme": [str(x) for x in list(T.values()) + list(theme.FIXED.values())],
    "tabs": colour_rule(), "chosen": T["accent-ink"], "other": T["ink_soft"],
}))
"""


@pytest.mark.parametrize("theme", THEMES)
def test_the_marks_and_the_shared_colours_reach_their_figures(theme):
    got = _run(theme, "-c", "import sys; sys.path.insert(0, '.')\n" + PARTS)
    assert len(got["arrows"]) == 2 and min(got["arrows"].values()) >= 3.0, got["arrows"]   # pickers, size box
    assert min(got["white on violet"]) >= 4.5
    assert got["chip"] >= 4.5
    assert min(got["stages"].values()) >= 4.5 and min(got["discs"].values()) >= 4.5
    # Never a colour the theme does not have.
    assert set(got["made"] + got["greys"]) <= set(got["scheme"])
    if theme == "light":                     # Nocturne's chosen tab reads in the app's own colour
        assert f"QTabBar::tab:selected {{ color: {got['chosen']}; }}" in got["tabs"]
        assert got["chosen"] != got["other"]


# ── Every other screen in Light (LF.14) ─────────────────────────────────

# One small part for each cause, drawn on the window's own grey (#ececec on a Mac,
# a shade darker than the harness's) or on a white card, with the app's sheet on.
CAUSES = """
import json, re, sys
from pathlib import Path
sys.path.insert(0, 'scripts')
from types import SimpleNamespace as NS
from PyQt6.QtCore import QPoint, QRect
from PyQt6.QtWidgets import (QApplication, QGroupBox, QLabel, QLineEdit, QListWidget, QPlainTextEdit,
                             QPushButton, QSpinBox, QComboBox, QCheckBox, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)
app = QApplication([])
from src.ui import fonts, icons, styles, theme
icons.prepare(); fonts.apply(app); app.setStyleSheet(styles.get_modern_style()); theme.apply_palette(app)
import harness_seen
from src.ui import (model_pages, prose_profile_page, readiness_issues, scorecard_widget, series_columns,
                    test_history_widgets, ui_kit, bulk_cut_chapters_dialog, characters_page, revise_look)
from src.ui.styles import COLORS, T
from src.ui.worldbuilding import map_builder
from src.ui.plot import plot_timeline, timeline_by_date
from src.ui.kind_words import kids
from src.models.project import PlotEvent
kept = []

def look(*parts, card=False, whole=False):
    top = QWidget(); top.setObjectName("top")
    top.setStyleSheet("QWidget#top { background: %s; }" % (T["card"] if card else GREY))
    lay = QVBoxLayout(top)
    for p in parts:
        lay.addWidget(p)
    top.resize(700, 90 * len(parts) + 80); top.show(); top.activateWindow()
    for p in parts:
        if p.property("chosen"):
            p.setFocus(); p.selectAll()
    for _ in range(3):
        app.processEvents()
    kept.append(top)
    return [c for c in harness_seen.measure(top) if whole or not harness_seen.let_through(c)]

GREY = "#ececec" if not theme.is_nocturne() else T["canvas"]

def styled(w, css):
    w.setStyleSheet(css); return w

def off(b):
    b.setEnabled(False); return b

def tree():
    t = QTreeWidget(); t.addTopLevelItem(QTreeWidgetItem(["Maria Ortiz"])); t.setCurrentItem(t.topLevelItem(0))
    t.setMaximumWidth(160)                       # the row is shaded: a narrow one is mostly its words
    return t

def chosen(w):
    w.setText("Novella 1"); w.setProperty("chosen", True); return w

def issues(stage_check):
    w = readiness_issues.ChapterIssues()
    w.setHtml(w._check_html(stage_check, NS(status="ready", items=[], found=0, count=0, measure=None,
                                            message="", error=""), None, None)
              + w._stage_html(NS(stage="line")))
    return w

def stars():
    row = test_history_widgets._StarRating(); row.set_value(3); return row

def timeline():           # a plot's events by act: a small heading for each stage, in the stage's colour
    w = plot_timeline.PlotTimelineWidget(); w.setMinimumHeight(1100)
    w.set_events([PlotEvent(id=str(n), title=f"Event {n}", act=1, stage=stage)
                  for n, stage in enumerate(plot_timeline._STAGE_COLORS)], 1, ["Act I"])
    assert sum("─" in l.text() for l in kids(w, QLabel)) == 5
    return w

def google():             # LF.33: Settings' box for Google, in each state; nothing is let through
    from PyQt6.QtWidgets import QFormLayout
    from src.ui import computer_dictation
    out = []
    for engine in ("auto", "google"):
        for yes in (False, True):
            page = QWidget(); form = QFormLayout(page); box = QComboBox(); box.addItem(engine, engine); form.addRow("Engine:", box)
            who = NS(settings={}, ai_config=NS(settings={computer_dictation.AGREED: yes}))
            page.switch = computer_dictation.GoogleSwitch(form, box, who)
            assert (page.switch.check.isEnabled(), page.switch.check.isChecked()) == (engine == "auto", yes)
            assert any(p[1].startswith("tick box Auto-detect") for p in harness_seen._parts(page.switch.check))
            out.append(card(page))
    return out

def edges_of(boxes):      # the harness lets an empty box that cannot be used go by: its edge against the card
    from PyQt6.QtWidgets import QStyle, QStyleOptionButton
    out = []
    for w in boxes:
        opt = QStyleOptionButton(); w.initStyleOption(opt)
        box = w.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, opt, w).translated(w.mapTo(w.window(), QPoint(0, 0)))
        shot, z = harness_seen.picture(w.window()), harness_seen.ZOOM
        at = lambda x: shot.pixel(int(x * z), box.center().y() * z) & 0xffffff
        out.append(round(max(harness_seen.ratio(at(box.left() + d / z), at(box.left() - 2)) for d in range(6)), 2))
    return out

def google_seen():
    parts = google()
    found = look(*parts, whole=True)
    boxes = [b for p in parts for b in kids(p, QCheckBox)]
    assert len(boxes) == 4
    return found + [["edge", e] for b, e in zip(boxes, edges_of(boxes)) if e < 3 and not b.isChecked()]

ribbon = scorecard_widget.ScorecardWidget._ribbon_html
from src.ai.readiness import STAGES, checks_for
a_check = {spec.stage: spec.name for spec in checks_for()}
assert len(a_check) >= 4
card = lambda w: (lambda g: (QVBoxLayout(g).addWidget(w), g)[1])(QGroupBox("On a card"))
PARTS = {
    "hints": lambda: look(styled(QLabel("A quiet line"), ui_kit.text_style("ink_soft", 11)),
                          ui_kit.empty_state("Nothing here yet"), ui_kit.section_header("What will be made")),
    "links": lambda: look(QLabel(f"<a style='color:{revise_look.link(COLORS['primary'])}' href='x'>Hide them</a>")),
    "stages": lambda: look(QLabel(ribbon(NS(_collapsed=lambda s: False), list(STAGES)))),
    "issues": lambda: look(*[issues(a_check[s]) for s in STAGES if s in a_check], card=True),
    "states": lambda: look(*[styled(QLabel(t), ui_kit.text_style(t, 11, grey=True))
                             for t in ("success_ink", "warning_ink", "error_ink", "accent_ink")]),
    "chips": lambda: look(card(prose_profile_page.ChipRow(QLineEdit(), ["warm", "wry"]))),
    "headings": lambda: look(model_pages.eyebrow("Models"), model_pages._label("On this computer", "hint", "success-text")),
    "chosen": lambda: look(tree(), chosen(QLineEdit())),
    "edges": lambda: look(card(QLineEdit()), card(QPlainTextEdit()), card(QComboBox())),
    "not yet": lambda: look(off(ui_kit.make_remove(QPushButton("Drop the ticked"))),
                            off(styled(QPushButton("Save"), ui_kit.plain_look()))),
    "stars": lambda: look(stars()),
    "timeline": lambda: look(timeline(), timeline_by_date._small("Not read as a date yet", "warning")),
    "google's box": google_seen,
    "swatches": lambda: look(*[styled(QPushButton("Choose Color"), map_builder.swatch(c))
                               for c in ("#ef4444", "#3b82f6", "#f43f5e", "#111827", "#fde68a")]),
}

# LF.20: what only Nocturne had too faint, each as its own screen makes it.
def tinted(w, tone):
    g = QGroupBox("Tinted"); g.setStyleSheet("QGroupBox { background: %s; }" % T[tone])
    QVBoxLayout(g).addWidget(w); return g

def default(b):
    b.setDefault(True); return b

def strip():
    from src.ui import emotion_report_ui
    return QLabel(emotion_report_ui.strip_html({"n": 4, "cells": {1: ("fear", 4), 2: ("joy", 1)}}))

def verdicts():
    from src.ai.corpus_quality import Verdict
    from src.ui.dataset_curation_window import _CorpusQualityDialog
    out = []
    for severity in ("warn", "fail"):
        out.append(QLabel())
        _CorpusQualityDialog._render_verdict(None, Verdict(severity, "So it goes."), target=out[-1], label="Verdict")
    return out

def versions():
    from src.ui.revision_dialog import RevisionDialog
    from src.models.project import Chapter
    import tempfile
    d = RevisionDialog(Chapter(id="c", number=1, title="One", content="Rain on the pier."),
                       Path(tempfile.mkdtemp()), "Rain on the pier.")
    kept.append(d)
    w = QListWidget(); w.setStyleSheet(d.revision_list.styleSheet())
    w.addItem("Current version"); w.setCurrentRow(0); w.setMaximumWidth(160); return w

def rows():
    d = bulk_cut_chapters_dialog.BulkCutChaptersDialog([NS(id="1", number=1, title="One", content="Rain.")])
    kept.append(d); return d

def turn_on():
    from src.ui.tuned_row import TunedRow
    return QLabel(f"<a href='x' style='{TunedRow._link(None)}'>Turn on</a>")

def pairs(css):           # words on their fill, said by a rule (the picture's dark corners would hide a pale one)
    find = lambda what: re.findall(r"(?<![-\\w])" + what + r": ?(#\\w{6})", css)[-1]
    return round(theme.contrast(find("color"), find("background(?:-color)?")), 2)

def toned():             # Critique's table paints its own cells and headings: one check toned down
    from PyQt6.QtGui import QColor
    from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem
    t = QTableWidget(1, 2); revise_look.score_header(t); revise_look.chip_cells(t)
    t.setStyleSheet("QTableWidget { background: %s; }" % T["card"])
    head = QTableWidgetItem("Line\\nEchoes"); head.setForeground(QColor(COLORS["ink_faint"]))
    t.setHorizontalHeaderItem(0, head)
    cell = QTableWidgetItem("28"); revise_look.mark(cell, "ready"); revise_look.mark_toned(cell); t.setItem(0, 0, cell)
    problem = QTableWidgetItem("28"); revise_look.mark(problem, "problem"); t.setItem(0, 1, problem)
    t.resize(300, 200); t.show(); app.processEvents(); kept.append(t)
    shot = harness_seen._Shot(t)
    bar, room = t.horizontalHeader(), t.viewport()
    name = bar.geometry(); name.setTop(name.center().y() + 2); name.setWidth(bar.sectionSize(0))
    def figure(column):
        cell = t.visualRect(t.model().index(0, column)).translated(room.pos())
        return round(shot.drawn(QRect(cell.center().x() - 8, cell.center().y() - 6, 16, 12))[0], 2)
    return {"a toned-down figure": figure(0), "a problem's figure": figure(1), "a toned-down check": round(shot.drawn(name)[0], 2)}

def fills():
    from src.ui import checkpoint_manifest_dialog as manifest, plot_links_ui
    from src.ui.seen import word_ink
    from src.models.project import WriterProject
    event = PlotEvent(id="1", title="The pier", act=1, stage="climax")
    keep = lambda hue: manifest._ParagraphRow._mk_action_btn(
        NS(_set_status=None), "Keep", word_ink(hue, "on-primary"), "keep", "").styleSheet()
    badge = plot_timeline._EventCard(event, 1, False, False)
    kept.append(badge)
    return {**toned(), "an event's number": pairs(badge.badge.styleSheet()),
            "a linked event's number": pairs("background: %s; color: %s;" % (word_ink("text-faint", "on-primary"), T["on-primary"])),
            "Keep, chosen": pairs(keep("success_ink")), "Reject, chosen": pairs(keep("error_ink")),
            "your words to the plot's model": pairs("background: %s; color: %s;" % (word_ink("primary", "on-primary"), T["on-primary"]))}

# LF.28: the tick box of a row, in each kind of view, and a coloured button that is off.
def ticks():
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtWidgets import QListWidgetItem, QStyle, QStyleOptionViewItem, QTableWidget, QTableWidgetItem
    State, Flag, zoom = Qt.CheckState, QStyle.StateFlag, 4
    lst, tree, table = QListWidget(), QTreeWidget(), QTableWidget(1, 1)
    lst.addItem(QListWidgetItem("Chapter One")); tree.addTopLevelItem(QTreeWidgetItem(["Chapter One"]))
    table.setItem(0, 0, QTableWidgetItem("Chapter One"))
    ROWS = {"plain": Flag.State_None, "every other": Flag.State_None, "chosen": Flag.State_Selected,
            "pointer": Flag.State_MouseOver, "chosen, pointer": Flag.State_Selected | Flag.State_MouseOver,
            "cannot be used": Flag.State_None}
    out = {}
    for kind, view, item in (("list", lst, lst.item(0)), ("tree", tree, tree.topLevelItem(0)),
                             ("table", table, table.item(0, 0))):
        view.resize(400, 200); view.show(); kept.append(view); app.processEvents()
        for state in (State.Unchecked, State.PartiallyChecked, State.Checked):
            item.setCheckState(*((0, state) if kind == "tree" else (state,)))
            for row, flags in ROWS.items():
                opt = QStyleOptionViewItem(); view.initViewItemOption(opt)
                opt.rect = QRect(0, 0, 300, 44); opt.features |= opt.ViewItemFeature.HasCheckIndicator
                usable = Flag.State_Enabled if row != "cannot be used" else Flag.State_None
                opt.state = flags | Flag.State_Active | usable
                if row == "every other":
                    opt.features |= opt.ViewItemFeature.Alternate
                shot = QImage(300 * zoom, 44 * zoom, QImage.Format.Format_RGB32); shot.setDevicePixelRatio(zoom)
                shot.fill(view.palette().color(view.palette().ColorRole.AlternateBase if row == "every other"
                                               else view.palette().ColorRole.Base))
                index = view.model().index(0, 0)
                if row == "cannot be used":        # the delegate asks the view, so the row is off by its own flag
                    keep = item.flags(); item.setFlags(keep & ~Qt.ItemFlag.ItemIsEnabled)
                painter = QPainter(shot); view.itemDelegate().paint(painter, opt, index); painter.end()
                if row == "cannot be used":
                    item.setFlags(keep)
                box = view.style().subElementRect(QStyle.SubElement.SE_ItemViewItemCheckIndicator, opt, view)
                at = lambda x, y: shot.pixel(int(x * zoom), int(y * zoom)) & 0xffffff
                mid = box.center().y() + .5
                beside = at(box.left() - 1, mid)
                edge = max(harness_seen.ratio(at(box.left() + d, mid), beside) for d in (.25, .5, .75, 1.25))
                inside = [at(x / 2, y / 2) for x in range(2 * box.left() + 6, 2 * box.right() - 4)
                          for y in range(2 * box.top() + 6, 2 * box.bottom() - 4)]
                fill = max(set(inside), key=inside.count)
                mark = max(harness_seen.ratio(c, fill) for c in inside)
                out[f"{kind}, {row}, {state.name}"] = [box.width(), round(edge, 2), round(mark, 2)]
    return out

def ink_and_fill(b):
    b.resize(b.sizeHint()); b.show(); app.processEvents(); kept.append(b)
    words, ink, fill = harness_seen._Shot(b).drawn(b.rect())
    return ["#%06x" % fill, "#%06x" % ink, round(words, 2)]

def main_buttons():
    from src.ui import seen
    made = {"Put Back": lambda: ui_kit.main_button("Put Back"), "primary": lambda: ui_kit.primary_button("Create"),
            "a dialog's OK": lambda: default(QPushButton("OK")),
            "Bulk Cut's": lambda: rows()._cp_then_delete_btn}
    out = {}
    for name, make in made.items():
        on, no = make(), make()
        on.setEnabled(True); no.setEnabled(False)
        for b in (on, no):
            b.setParent(None)
        a, b = ink_and_fill(on), ink_and_fill(no)
        usual = seen.word_ink("ok-fill", "on-primary") if name == "Bulk Cut's" else T["primary-fill-hover"]
        out[name] = {"usual": usual, "on": a, "off": b, "apart": round(harness_seen.ratio(int(a[0][1:], 16), int(b[0][1:], 16)), 2),
                     "size": [(b.sizeHint().width(), b.sizeHint().height()) for b in (on, no)]}
    return out

def reset():
    from src.ui.dataset_curation_window import _GenreScopeWidget
    w = _GenreScopeWidget(["horror"]); kept.append(w)
    assert not w._reset_btn.isEnabled()
    return look(w._reset_btn, card=True)

PARTS["reset"] = reset

NOCTURNE = {
    "not yet on a fill": lambda: look(off(ui_kit.main_button("Create")), off(default(QPushButton("Upload")))),
    "not yet on a tint": lambda: look(*[tinted(off(QCheckBox("Drop these rows")), t)
                                        for t in ("warning_tint", "error_tint", "tint-blue-fill", "tint-pink-fill")]),
    "emotion": lambda: look(strip()),
    "verdict": lambda: look(*verdicts()),
    "versions": lambda: look(versions()),
    "ticks in a list": lambda: look(rows()),
    "turn on": lambda: look(tinted(turn_on(), "panel")),
}
"""


@functools.lru_cache(maxsize=None)
def _causes(theme: str) -> dict:
    return _run(theme, "-c", "import sys; sys.path.insert(0, '.')\n" + CAUSES
                + "if theme.is_nocturne(): PARTS.update(NOCTURNE)\n"
                + "got = {name: part() for name, part in PARTS.items()}\n"
                + "got['ticks'], got['main'] = ticks(), main_buttons()\n"
                + "got['fills'] = fills() if theme.is_nocturne() else {}\n"
                + "print(json.dumps(got))")


SHARED = ["hints", "links", "stages", "issues", "states", "chips", "headings",
          "chosen", "edges", "not yet", "stars", "timeline", "swatches", "reset", "google's box"]


@pytest.mark.parametrize("cause", SHARED)
def test_each_cause_of_pale_words_is_mended_in_light(cause):
    assert _causes("light")[cause] == []


@pytest.mark.parametrize("cause", SHARED + ["not yet on a fill", "not yet on a tint", "emotion", "verdict",
                                            "versions", "ticks in a list", "turn on"])
def test_each_cause_of_faint_words_is_mended_in_nocturne(cause):
    assert _causes("nocturne")[cause] == []


def test_words_on_a_fill_and_in_critiques_table_can_be_read_in_nocturne():
    """A bright step under white words (a chosen Keep was 1.9 to 1, an event's number
    1.5), and the figure of a check that is toned down, painted at half strength."""
    got = _causes("nocturne")["fills"]
    assert len(got) == 8 and min(got.values()) >= 4.5, got


ROWS = ["plain", "every other", "pointer", "chosen", "chosen, pointer", "cannot be used"]


@pytest.mark.parametrize("row", ROWS)
@pytest.mark.parametrize("view", ["list", "tree", "table"])
def test_a_rows_tick_box_can_be_seen_in_light(view, row):
    """LF.28: Light left the box to the computer, whose edge was the colour of the row.
    Its edge, and the mark in one that is ticked or partly ticked, at 3 to 1."""
    got = {name: _causes("light")["ticks"][f"{view}, {row}, {name}"]
           for name in ("Unchecked", "PartiallyChecked", "Checked")}
    assert {width for width, _e, _m in got.values()} == {18}              # the size it was: no word moves
    assert min(edge for _w, edge, _m in got.values()) >= 3.0, got
    assert got["Unchecked"][2] < 1.1 and min(got[n][2] for n in ("PartiallyChecked", "Checked")) >= 3.0, got


@pytest.mark.parametrize("row", ROWS)
def test_a_rows_tick_box_is_as_it_was_in_nocturne(row):
    for view in ("list", "tree", "table"):
        for name in ("Unchecked", "Checked"):
            width, edge, mark = _causes("nocturne")["ticks"][f"{view}, {row}, {name}"]
            assert width == 18 and (edge if name == "Unchecked" else mark) >= 3.0, (view, name, edge, mark)


@pytest.mark.parametrize("button", ["Put Back", "primary", "a dialog's OK", "Bulk Cut's"])
def test_a_coloured_button_that_is_off_looks_off_in_light(button):
    """LF.24 (a): it was a little paler, with the same white words. Now the scheme's own
    grey, 3 to 1 from the colour it has when it can be pressed; that one is as it was."""
    from src.ui.styles import T
    got = _causes("light")["main"][button]
    assert got["on"][:2] == [got["usual"], "#ffffff"] and got["size"][0] == got["size"][1]
    assert got["off"][0] == T["border_strong"] and got["off"][2] >= 3.0, got
    assert got["apart"] >= 3.0, got


def test_a_colour_for_words_is_the_schemes_and_can_be_read():
    """``word_ink``: a step of the same hue the theme has, readable on a card and on
    the window: in Light the window's grey, in Nocturne its near black (LF.20)."""
    code = """
import json
from src.ui import seen, theme, ui_kit
from src.ui.styles import T
hues = [n for hue in seen._LIGHT[1:] for n in hue] + list(ui_kit.PROBLEM_COLOURS.values()) \\
    + list(ui_kit.STAGE_COLOURS.values()) + ["ink_faint", "text-faint", "ink_disabled", "error", "primary"]
window = T["canvas"] if theme.is_nocturne() else "#ececec"
washes = {k for k in hues if theme.contrast(seen._value(k), T["card"]) < 2}
got = {k: seen.word_ink(k) for k in hues if k not in washes}
print(json.dumps({"same": all(v == seen._value(k) for k, v in got.items()),
                  "low": {k: v for k, v in got.items() if min(theme.contrast(v, window), theme.contrast(v, T["card"])) < 4.5},
                  "new": [v for v in got.values() if v not in {str(x) for x in list(T.values()) + list(theme.FIXED.values())}]}))
"""
    light, nocturne = (_run(t, "-c", "import sys; sys.path.insert(0, '.')\n" + code) for t in THEMES)
    for got in (light, nocturne):
        assert got["low"] == {} and got["new"] == [] and not got["same"]


# Write, its panel and its list (LF.8b looks at those), and pages of results that are
# drawn on a white sheet, where the paler grey reads (4.8 to 1).
ON_WRITE = ("chat_", "companion_", "feedback_", "next_fixes", "outline_panel", "planner_", "chapter_planner",
            "manuscript_", "reply_", "project_title", "side_look", "tab_names", "write_", "ui_kit", "styles",
            "theme", "seen")
WHITE_PAGES = ("readiness_issues", "canon_ui", "outline_section", "plan_section", "quote_ledger_ui",
               "right_of_reply_ui", "emotion_report_ui", "final_sweep", "analysis_menu", "print_manuscript")
PALE = re.compile(r"(?<![-\w])color:\s?\{(?:(?:PALETTE|COLORS|T)\[|_t?c\().(ink_faint|text-soft|primary|primary_dark|primary-text|success"
                  r"|success_ink|warning|warning_ink|error|error_ink|info|caution-text|ok-words|warn-words"
                  r"|error-words|ink_disabled|badge-text|words-\w+|ok-text).[\])]")


def test_no_other_screen_writes_words_in_a_colour_too_pale_for_the_window():
    """The largest cause: a label's own rule named the scheme's pale grey, or a hue's
    usual step. Screens name ``ink_soft``, or ask ``seen.word_ink``."""
    ui = ROOT / "src" / "ui"
    found = [f"{f.relative_to(ui)}:{i}: {line.strip()[:90]}" for f in sorted(ui.rglob("*.py"))
             if not (f.parent == ui and f.name.startswith(ON_WRITE + WHITE_PAGES))
             for i, line in enumerate(f.read_text().splitlines(), 1) if PALE.search(line)]
    assert not found, "\n".join(found)


def test_the_page_keeps_its_own_edge_in_light():
    """The other fields' darker edge is not the page's (LF.14)."""
    from src.ui import styles
    rule = re.search(r"EnhancedTextEditor \{\s*border-color: (#\w+);", styles.LIGHT_SEEN)
    assert rule and rule.group(1) == styles.T["border-field"]


def test_the_harness_fails_on_any_screen_in_either_theme(app, monkeypatch):
    faint = {"what": "word", "words": "Faint", "ratio": 3.1, "need": 4.5, "text": "#888888",
             "behind": "#ffffff", "widget": "QLabel"}
    small = {"what": "size", "words": "Small", "ratio": 9, "need": 10, "text": "", "behind": "",
             "widget": "QLabel"}
    lines = harness_seen.problems({"1440x900": {"screens": {"planner": {"seen": [faint, small]},
                                                           "plot": {"seen": []}}}})
    assert len(lines) == 2 and "3.1:1" in lines[0] and "9 px" in lines[1]
    # LF.14: a screen outside Write fails too, in Light; what is let through is named, with why.
    from src.ui import theme
    row = [dict(faint, what="row box"), dict(faint, what="row tick")]      # LF.28: a list's is not, in Light either
    box, reload = dict(faint, what="box"), dict(faint, what="mark", words="↻", widget="QToolButton")
    monkeypatch.setattr(harness_seen, "measure", lambda top: [faint, box, reload, *row])
    monkeypatch.setattr(theme, "is_nocturne", lambda: False)
    assert harness_seen.look("plot", None) == [faint, *row]
    assert harness_seen.look("write", None) == [faint, box, reload, *row]          # nothing is let through on Write
    monkeypatch.setattr(theme, "is_nocturne", lambda: True)          # LF.20: and there the app draws the boxes
    assert harness_seen.look("plot", None) == [faint, box, *row]
    assert harness_seen.look("write", None) == [faint, box, reload, *row]
    assert all(len(why) > 20 for why in [*harness_seen.ALLOWED.values(), *harness_seen.SYSTEM_DRAWN.values()])
    assert {"write", "planner", "feedback", "preview", "chat_panel"} <= set(harness_seen.SCREENS)


@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


def test_what_is_faint_small_or_greyed_out_is_found(app):
    """The measure itself: a pale word, a pale mark, a small word and a pale
    colour inside a label that is otherwise dark; and what is allowed is not."""
    from PyQt6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget
    top = QWidget()
    top.setStyleSheet("QWidget { background: #ffffff; font-size: 14px; }")
    lay = QVBoxLayout(top)

    def add(w, css):
        w.setStyleSheet(css)
        lay.addWidget(w)
        return w
    add(QLabel("Pale words"), "color: #a3a3a3;")
    add(QLabel("▾"), "color: #d1d5db; font-size: 24px;")
    add(QLabel("Tiny words"), "color: #1a1a1a; font-size: 8px;")
    add(QLabel("Dark, with <span style='color:#a3a3a3'>a pale part</span>"), "color: #1a1a1a;")
    add(QLabel("Dark words"), "color: #1a1a1a;")
    add(QPushButton("Not yet"), "color: #888888; border: none;").setEnabled(False)   # 3.5: enough
    add(QPushButton("Never seen"), "color: #d1d5db; border: none;").setEnabled(False)
    top.resize(300, 400)
    top.show()
    app.processEvents()
    try:
        found = {(c["what"], c["words"]) for c in harness_seen.measure(top)}
        assert found == {("word", "Pale words"), ("mark", "▾"), ("size", "Tiny words"),
                         ("word", "a pale part"), ("word", "Never seen")}
    finally:
        top.close()
        top.deleteLater()


def test_a_box_in_a_list_is_looked_at_and_a_tab_scrolled_away_is_not(app):
    """LF.20: Bulk Cut's boxes were the colour of their rows, and nothing said so (and
    LF.28: a ticked one's tick too); a tab past the end of its row shows only its margin."""
    from PyQt6.QtCore import QRect, Qt
    from PyQt6.QtWidgets import QListWidget, QListWidgetItem, QTabBar
    rows = QListWidget()
    for name, state in (("Empty", Qt.CheckState.Unchecked), ("Ticked", Qt.CheckState.Checked), ("None", None)):
        item = QListWidgetItem(name)
        if state is not None:
            item.setCheckState(state)
        rows.addItem(item)
    rows.resize(300, 200)
    rows.show()
    bar = QTabBar()
    for name in ("Characters", "Worldbuilding"):
        bar.addTab(name)
    bar.show()
    app.processEvents()
    try:
        parts = harness_seen._parts(rows)
        assert [p[1] for p in parts if p[0] == "word"] == ["Empty", "Ticked", "None"]
        box, tick = [p for p in parts if p[0] != "word"]
        assert box[:2] == ("row box", "tick box Empty") and tick[:2] == ("row tick", "tick box Ticked")
        assert rows.rect().contains(box[2]) and 8 < box[2].width() < 30
        assert [p[1] for p in harness_seen._parts(bar)] == ["Characters", "Worldbuilding"]
        bar.resize(bar.tabRect(1).left() + 12, bar.height())
        app.processEvents()
        assert QRect(bar.rect()).intersects(bar.tabRect(1))
        assert [p[1] for p in harness_seen._parts(bar)] == ["Characters"]
    finally:
        for w in (rows, bar):
            w.close()
            w.deleteLater()


def test_the_check_fails_for_a_lists_box_that_cannot_be_seen_in_light(app):
    """LF.28: an empty box the colour of its row, and a tick the colour of its box, are
    both said, and neither is let through."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QListWidget, QListWidgetItem
    rows = QListWidget()
    rows.setFocusPolicy(Qt.FocusPolicy.NoFocus)          # so that no row is drawn as chosen
    rows.setStyleSheet("QListWidget { background: #ffffff; color: #1a1a1a; }"
                       "QListWidget::indicator { width: 16px; height: 16px; border: 1px solid #ffffff; background: #ffffff; }")
    for name, state in (("Empty", Qt.CheckState.Unchecked), ("Ticked", Qt.CheckState.Checked)):
        item = QListWidgetItem(name)
        item.setCheckState(state)
        rows.addItem(item)
    rows.resize(300, 200)
    rows.show()
    app.processEvents()
    try:
        from src.ui import theme
        assert not theme.is_nocturne()
        assert [(c["what"], c["words"]) for c in harness_seen.look("w_bulk_cut", rows)] == [
            ("row box", "tick box Empty"), ("row tick", "tick box Ticked")]
    finally:
        rows.close()
        rows.deleteLater()


def test_the_smallest_size_is_the_type_scales():
    """10 px, in DESIGN.md's table and in both themes' roles; Preview's too."""
    from src.ui import fonts, preview_sheet
    design = (ROOT / "docs" / "design" / "DESIGN.md").read_text().split("\ncolors", 1)[-1]
    front = design.split("typography:")[1].split("rounded:")[0]
    said = [int(n) for n in re.findall(r"fontSize: (\d+)px", front)]
    assert min(said) == harness_seen.LEAST_PX == preview_sheet.LEAST_PX == 10
    assert min(r[1] for r in fonts.ROLES.values()) == min(r[0] for r in fonts.LIGHT_ROLES.values()) == 10


def test_a_ticked_box_draws_its_tick(app):
    """It was a green square in Light: no picture was named."""
    from src.ui import seen
    from src.ui.outline_panel import _Beat, _BeatCard
    from src.ui.chapter_planner_widget import TodoItemWidget
    rule = seen.tick(14)
    picture = Path(re.search(r"url\((.+?)\)", rule).group(1))
    assert picture.is_file() and "#ffffff" in picture.read_text()
    assert harness_theme.ratio(0xffffff, int(re.search(
        r":checked \{[^}]*background-color: #(\w+)", rule).group(1), 16)) >= 3.0
    card = _BeatCard(0, _Beat(title="Beat 1: The pier", checked=True), 1)
    todo = TodoItemWidget("t", "Name the boat", True, "normal")
    assert picture.as_posix() in card.checkbox.styleSheet() and picture.as_posix() in todo.checkbox.styleSheet()
    card.deleteLater()
    todo.deleteLater()

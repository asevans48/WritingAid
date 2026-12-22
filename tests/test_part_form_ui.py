"""Z.2: the form on screen (Form ▸, Planner ▸ Events, the count).

Written first; run in Z.18 (phase Z: built first, tested after). Copies of
the projects saved before phase Z and phase J, in scratch folders; invented
text only; no model. The smallest part that shows each thing: functions,
then a menu and an outline panel; no main window. That a project from
before opens, saves and reopens byte for byte is proven once, in
test_part_forms.py."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE_Z = ROOT / "tests" / "fixtures" / "before_phase_z"
BEFORE_J = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import part_forms as pf  # noqa: E402
from src.data import runtime  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import WriterProject  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _load(tmp_path, root, name):
    shutil.copytree(root / name, tmp_path / name)
    return WriterProject.load_project(str(next((tmp_path / name).glob("*.writerproj"))))


class _Tree:
    """What Form ▸ asks of the list: the project, the part right-clicked,
    the parts chosen, and a line on the status bar."""

    def __init__(self, project, target, chosen=None):
        self.project = project
        self._menu_target = target
        self._menu_chapters = chosen or [target]
        self.said, self.rebuilt = [], 0
        self.me = SimpleNamespace(current_chapter_editor=None)

    def _project(self):
        return self.project

    def announce(self, text, undo=True, undo_fn=None):
        self.said.append(text)

    def rebuild(self):
        self.rebuilt += 1


def _form_menu(app, project, target, chosen=None):
    from PyQt6.QtWidgets import QMenu
    from src.ui import part_form_ui as ui
    menu = QMenu()
    tree = _Tree(project, target, chosen)
    sub = ui.add_to_chapter_menu(tree, menu)
    return menu, sub, tree


# ── Right-click ▸ Form ▸ ───────────────────────────────────────────────

@pytest.mark.parametrize("name,target", [
    ("novel_plain", (None, "c1")),
    ("podcast", (None, "c1")),
    ("hybrid", ("VIDEO", "v1")),
])
def test_a_novel_a_video_and_an_episode_have_no_form_menu(app, tmp_path, name, target):
    p = _load(tmp_path, BEFORE_J, name)
    if target[0] == "VIDEO":
        target = (p.subprojects[-1].id, "v1")
    menu, sub, _tree = _form_menu(app, p, target)
    assert sub is None and menu.actions() == []


def test_an_articles_menu_offers_its_kinds_forms_and_the_length(app, tmp_path):
    p = _load(tmp_path, BEFORE_Z, "journalism")
    _menu, sub, _tree = _form_menu(app, p, (None, "c1"))
    texts = [a.text() for a in sub.actions() if not a.isSeparator()]
    assert texts == ["News story", "Feature", "Explainer", "Op-ed", "No form",
                     "Set this article's length…"]
    assert all(a.toolTip() for a in sub.actions() if not a.isSeparator())
    assert next(a for a in sub.actions() if a.text() == "No form").isChecked()


def test_choosing_a_form_stores_it_and_no_form_leaves_the_file_as_it_was(app, tmp_path):
    p = _load(tmp_path, BEFORE_Z, "journalism")
    kind_file = pk.kind_path(p)
    before = kind_file.read_bytes()
    _menu, sub, tree = _form_menu(app, p, (None, "c1"))
    next(a for a in sub.actions() if a.text() == "Op-ed").trigger()
    assert pf.form_of(p, "c1") is pf.FORMS["op_ed"] and tree.rebuilt == 1
    _menu, sub, tree = _form_menu(app, p, (None, "c1"))
    assert next(a for a in sub.actions() if a.text() == "Op-ed").isChecked()
    next(a for a in sub.actions() if a.text() == "No form").trigger()
    assert kind_file.read_bytes() == before


def test_several_parts_chosen_are_all_set_with_one_write(app, tmp_path, monkeypatch):
    p = _load(tmp_path, BEFORE_Z, "journalism")
    writes = []
    real = safe_store.save
    monkeypatch.setattr(safe_store, "save", lambda *a, **k: writes.append(a[0]) or real(*a, **k))
    _menu, sub, _tree = _form_menu(app, p, (None, "c2"), [(None, "c1"), (None, "c2"), (None, "c3")])
    next(a for a in sub.actions() if a.text() == "Explainer").trigger()
    assert [pf.form_of(p, c).key for c in ("c1", "c2", "c3")] == ["explainer"] * 3
    assert len(writes) == 1


def test_an_editorial_series_says_part_and_never_chapter(app, tmp_path):
    p = _load(tmp_path, BEFORE_Z, "editorial_series")
    _menu, sub, _tree = _form_menu(app, p, (None, "c1"))
    texts = [a.text() for a in sub.actions()] + [a.toolTip() for a in sub.actions()]
    assert "Set this part's length…" in texts
    assert [a.text() for a in sub.actions()][:3] == ["Op-ed", "Column", "Essay"]
    assert not any("chapter" in t.lower() for t in texts)


def test_the_rows_tooltip_names_the_form(tmp_path):
    from src.ui import part_form_ui as ui
    p = _load(tmp_path, BEFORE_Z, "journalism")
    assert ui.row_note(p, None, "c1") == ""
    pf.set_form(p, "c1", "op_ed")
    assert ui.row_note(p, None, "c1") == "\nOp-ed"
    novel = _load(tmp_path, BEFORE_J, "novel_plain")
    assert ui.row_note(novel, None, "c1") == ""


# ── Planner ▸ Events ───────────────────────────────────────────────────

def _panel(app, project, cid):
    from src.ui import part_form_ui as ui
    from src.ui import planner_outline as po
    from src.ui.outline_panel import OutlinePanel
    ch = project.find_chapter(cid)
    panel = OutlinePanel()
    ce = SimpleNamespace(project=project, chapter=ch)
    ui.planner_loaded(ce, panel)
    panel.card_extras = lambda card, _i, beat: ui.card_hint(project, ch, card, beat)   # as the Planner's
    panel.load_chapter(cid, ch.title, po.outline_for(ch))
    changed = []
    panel.outline_changed.connect(lambda text: changed.append(text))
    return panel, ch, changed


def _links(panel):
    from PyQt6.QtCore import QCoreApplication, QEvent
    from PyQt6.QtWidgets import QLabel
    from src.ui import kind_words
    # A redraw lets the old line go with deleteLater: let those deletions happen first.
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    return [lab for lab in kind_words.kids(panel, QLabel) if lab.objectName() == "formLink"]


def test_a_novels_planner_has_no_link(app, tmp_path):
    p = _load(tmp_path, BEFORE_J, "novel_plain")
    p.manuscript.chapters[0].planning.outline = ""
    p.manuscript.chapters[0].planning.events = []
    panel, _ch, _changed = _panel(app, p, "c1")
    assert panel.form_link is None and _links(panel) == []
    panel.deleteLater()


def test_start_from_the_outline_adds_the_forms_cards_empty_and_in_order(app, tmp_path):
    from src.ui import part_form_ui as ui
    from src.ui import planner_outline as po
    p = _load(tmp_path, BEFORE_Z, "journalism")
    pf.set_form(p, "c1", "news")
    panel, ch, changed = _panel(app, p, "c1")
    links = _links(panel)
    assert [lab.accessibleName() for lab in links] == ["Start from the News story outline"]
    assert ui.add_outline(panel, p, "c1") == 6
    assert [po.bare_title(c.title_input.text()) for c in panel.cards()] == \
        [t for t, _ in pf.FORMS["news"].outline]
    assert all(not c.body.toPlainText().strip() for c in panel.cards())
    assert [c.body.placeholderText() for c in panel.cards()] == \
        [what for _, what in pf.FORMS["news"].outline]
    assert len(changed) == 1
    assert ui.add_outline(panel, p, "c1") == 0            # pressed again: none
    assert _links(panel) == []
    panel.deleteLater()


def test_with_cards_of_the_writers_only_the_missing_titles_are_added(app, tmp_path):
    from src.ui import part_form_ui as ui
    from src.ui import planner_outline as po
    p = _load(tmp_path, BEFORE_Z, "journalism")
    pf.set_form(p, "c1", "news")
    ch = p.find_chapter("c1")
    mine = ("## [ ] Beat 1: Lede\n\nThe council sold the reservoir on Tuesday.\n\n"
            "## [x] Beat 2: My own idea\n\nSomething only I would write.\n")
    ch.planning.outline = mine
    panel, ch, _changed = _panel(app, p, "c1")
    assert [lab.accessibleName() for lab in _links(panel)] == ["Add the outline's missing cards"]
    assert ui.add_outline(panel, p, "c1") == 5
    text = panel.get_outline_text()
    assert text.startswith(mine.rstrip("\n"))                # theirs, word for word
    titles = [po.bare_title(c.title_input.text()) for c in panel.cards()]
    assert titles[:2] == ["Lede", "My own idea"] and titles.count("Lede") == 1
    panel.deleteLater()


def test_a_part_with_no_form_offers_the_choice_until_there_is_a_card(app, tmp_path):
    p = _load(tmp_path, BEFORE_Z, "journalism")
    ch = p.find_chapter("c2")
    ch.planning.outline = ""
    ch.planning.events = []
    panel, _ch, _changed = _panel(app, p, "c2")
    assert [lab.accessibleName() for lab in _links(panel)] == [
        "Choose a form to start from its outline"]
    panel.add_beats(["A card of my own"])
    assert _links(panel) == []
    panel.deleteLater()


def test_a_placeholder_is_never_in_the_outline_or_a_prompt(app, tmp_path):
    from src.ui import part_form_ui as ui
    from src.ui import planner_outline as po
    p = _load(tmp_path, BEFORE_Z, "journalism")
    pf.set_form(p, "c1", "news")
    panel, ch, changed = _panel(app, p, "c1")
    ui.add_outline(panel, p, "c1")
    ch.planning.outline = changed[-1]
    saved = json.dumps(ch.planning.model_dump(mode="json"))
    for _title, what in pf.FORMS["news"].outline:
        assert what not in po.outline_for(ch) and what not in saved
    from src.ai import story_memory
    block = story_memory.prompt_block(p) if hasattr(story_memory, "prompt_block") else ""
    assert not any(what in (block or "") for _t, what in pf.FORMS["news"].outline)
    panel.deleteLater()


# ── The count ──────────────────────────────────────────────────────────

def test_the_count_reads_against_own_then_form_then_kind(tmp_path):
    from src.ui import part_form_ui as ui
    p = _load(tmp_path, BEFORE_Z, "journalism")
    ch = p.find_chapter("c1")
    assert ui.words_label(p, ch, 412, "") is None            # as before
    pf.set_form(p, "c1", "news")
    assert ui.words_label(p, ch, 412, "").endswith("target 400–800 words (News story)")
    pf.set_part_target(p, "c1", 500, 900)
    assert ui.words_label(p, ch, 412, "").endswith("target 500–900 words (your own)")
    pf.set_part_target(p, "c1", None, None)
    pf.set_form(p, "c1", None)
    runtime.set_target(p, "chapter", 700, 1000)
    assert ui.words_label(p, ch, 412, "") is None
    assert "target 700–1,000 words" in runtime.words_label(p, 412, "")


def test_a_novels_count_is_exactly_as_before(tmp_path):
    from src.ui import runtime_ui
    p = _load(tmp_path, BEFORE_J, "novel_plain")
    ce = SimpleNamespace(project=p, chapter=p.find_chapter("c1"),
                         editor=SimpleNamespace(toPlainText=lambda: "a b c"))
    assert runtime_ui.words_text(ce, 3) == "Words: 3"


# ── The length box ─────────────────────────────────────────────────────

def test_the_length_box_gives_two_numbers_or_the_forms(app, tmp_path):
    from src.ui import part_form_ui as ui
    p = _load(tmp_path, BEFORE_Z, "journalism")
    pf.set_form(p, "c1", "op_ed")
    box = ui.LengthBox(None, p, None, "c1")
    assert (box.low.value(), box.high.value()) == (650, 800)
    box.low.setValue(500)
    box.high.setValue(700)
    assert box.values() == (500, 700)
    box._use_form()
    assert box.values() == (None, None)
    box.deleteLater()

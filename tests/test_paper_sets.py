"""Z.11b: a paper's starting set (``src/ui/paper_sets.py``): Start with: in
the new-subproject box for Academic writing only, and right-click a main
paper ▸ Start from a set of sections ▸. Also Z.11 (c): "Paper 1".

Written first; run in the test round (phase Z: built first, tested after).
Invented text; ``tmp_path``; no model."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from src.data import part_forms, safe_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402
from src.ui import paper_sets as ps  # noqa: E402

BEFORE_Z = ROOT / "tests" / "fixtures" / "before_phase_z"
BEFORE_J = ROOT / "tests" / "fixtures" / "before_phase_j"
FROM_BEFORE = [(BEFORE_J, "hybrid"), (BEFORE_J, "novel_novellas"), (BEFORE_J, "novel_plain"),
               (BEFORE_J, "podcast"), (BEFORE_Z, "journalism"), (BEFORE_Z, "editorial_series")]


@pytest.fixture(autouse=True)
def _fresh():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="academic", parts=0):
    p = WriterProject(name="Reservoir Study", manuscript=Manuscript(title="Reservoir Study"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, title=f"Mine {i}", content="Invented.")
                             for i in range(1, parts + 1)]
    p.save_project(p.project_path)
    pk.set_kind(p, kind)
    return p


def _box(p):
    from src.ui import manuscript_kind_ui as mku
    return mku.NameAndKind(None, "New subproject", "Name it.", "Novella 1", p)


# ── The new-subproject box ─────────────────────────────────────────────

@pytest.mark.parametrize("kind", pk.ORDER)
def test_the_chooser_is_in_the_box_only_for_academic_writing(app, tmp_path, kind):
    p = _project(tmp_path, kind)
    box = _box(p)
    try:
        box.show()
        app.processEvents()
        assert box.set_row.isVisible() == (kind == "academic")
        assert ps.chosen(box) is None
        box.kind_combo.setCurrentIndex(box.kind_combo.findData("academic"))
        app.processEvents()
        assert box.set_row.isVisible()
        box.kind_combo.setCurrentIndex(box.kind_combo.findData("novel"))
        app.processEvents()
        assert not box.set_row.isVisible() and ps.chosen(box) is None
    finally:
        box.close()
        box.deleteLater()


def test_the_choices_are_no_sections_then_the_three_sets(tmp_path):
    p = _project(tmp_path)
    assert [c[1] for c in ps.choices(p)] == ["No sections", "Research paper",
                                             "Literature review", "Essay"]
    assert ps.choices(p)[0][0] is None


@pytest.mark.parametrize("key", list(part_forms.SETS))
def test_each_set_makes_its_sections_in_order_with_their_forms(tmp_path, key):
    p = _project(tmp_path)
    sp = p.create_subproject("Paper 1")
    made = ps.make(p, sp.manuscript, key)
    want = [part_forms.FORMS[f] for f in part_forms.SETS[key].forms]
    assert [c.title for c in made] == [f.label for f in want]
    assert [c.number for c in made] == list(range(1, len(want) + 1))
    assert [part_forms.form_of(p, c).key for c in made] == [f.key for f in want]
    assert all(not c.content for c in made)


def test_a_new_subproject_with_research_paper_has_its_four_sections(app, tmp_path):
    from src.ui import manuscript_kind_ui as mku

    class Me:
        project = None
        manuscript_tree = None

        def window(self):
            return None
    p = _project(tmp_path)
    me = Me()
    me.project = p
    me._new_novella_kind, me._new_paper_set = None, "research_paper"
    sp = p.create_subproject("Paper 1")
    mku.after_new(me, "Paper 1")
    assert [c.title for c in sp.manuscript.chapters] == ["Introduction", "Methods", "Results",
                                                         "Discussion"]
    assert me._new_paper_set is None


def test_no_sections_makes_none(app, tmp_path):
    from src.ui import manuscript_kind_ui as mku

    class Me:
        project = None
    p = _project(tmp_path)
    me = Me()
    me.project = p
    me._new_novella_kind, me._new_paper_set = None, None
    sp = p.create_subproject("Paper 1")
    mku.after_new(me, "Paper 1")
    assert sp.manuscript.chapters == []
    assert part_forms.stored_forms(p) == {}


def test_a_set_is_not_made_for_another_kind(tmp_path):
    class Me:
        project = None
    p = _project(tmp_path, "journalism")
    me = Me()
    me.project = p
    sp = p.create_subproject("Series 1")
    assert ps.after_new(me, sp, "research_paper") == [] and sp.manuscript.chapters == []


def test_a_new_paper_is_offered_paper_1(tmp_path):
    from src.ui import subproject_words as sw
    p = _project(tmp_path)
    assert sw.offered_name(p, "academic") == "Paper 1"
    assert sw.offered_name(p, "podcast") == "Podcast 1"
    assert sw.offered_name(p, "novel") == "Novella 1"


# ── A main paper's right-click ─────────────────────────────────────────

class _Me:
    def __init__(self, p):
        self.project = p
        self.manuscript = p.manuscript
        self.manuscript_tree = None

    def window(self):
        return None


def test_the_entry_is_on_a_main_papers_right_click_only(app, tmp_path):
    from PyQt6.QtWidgets import QMenu

    class Tree:
        pass
    for kind in pk.ORDER:
        (tmp_path / kind).mkdir()
        p = _project(tmp_path / kind, kind)
        tree = Tree()
        tree.me = _Me(p)
        menu = QMenu()
        ps.add_to_manuscript_menu(tree, menu, None, {})
        titles = [a.text() for a in menu.actions()]
        assert (ps.menu_label(p) in titles) == (kind == "academic"), kind
        menu.clear()
        sp = p.create_subproject("Other")
        ps.add_to_manuscript_menu(tree, menu, sp.id, {})
        assert menu.actions() == []
        menu.deleteLater()


def test_on_an_empty_main_paper_it_adds_without_asking(tmp_path):
    p = _project(tmp_path)
    asked = []
    made = ps.start_main(_Me(p), "essay", ask=lambda me, n: asked.append(n) or True)
    assert asked == [] and [c.title for c in made] == ["Essay"]


def test_on_a_paper_with_sections_it_asks_first_and_no_leaves_it(tmp_path):
    p = _project(tmp_path, parts=2)
    before = [(c.id, c.title, c.content) for c in p.manuscript.chapters]
    made = ps.start_main(_Me(p), "research_paper", ask=lambda me, n: False)
    assert made == [] and [(c.id, c.title, c.content) for c in p.manuscript.chapters] == before
    assert part_forms.stored_forms(p) == {}


def test_yes_adds_after_the_sections_there(tmp_path):
    p = _project(tmp_path, parts=2)
    made = ps.start_main(_Me(p), "research_paper", ask=lambda me, n: n == 2)
    titles = [c.title for c in p.manuscript.chapters]
    assert titles == ["Mine 1", "Mine 2", "Introduction", "Methods", "Results", "Discussion"]
    assert len(made) == 4 and part_forms.form_of(p, p.manuscript.chapters[0]) is None


def test_a_renamed_word_is_used(tmp_path):
    p = _project(tmp_path)
    pk.set_word(p, "chapter", "Chapter", "Chapters")
    assert ps.choices(p)[0][1] == "No chapters"
    assert ps.menu_label(p) == "Start from a set of chapters"
    made = ps.make(p, p.manuscript, "essay")
    assert made[0].title == "Essay"                    # the set names its section by its form


# ── Fits, and what was there before ────────────────────────────────────

@pytest.mark.parametrize("w, h, scale", [(1024, 600, 1.0), (683, 400, 1.0)])
def test_the_box_fits(app, tmp_path, w, h, scale):
    """1024 × 600 and the same at 150% (683 × 400 logical pixels)."""
    p = _project(tmp_path)
    box = _box(p)
    try:
        box.show()
        app.processEvents()
        hint = box.sizeHint()
        assert hint.width() <= w and hint.height() <= h
    finally:
        box.close()
        box.deleteLater()


@pytest.mark.parametrize("root, name", FROM_BEFORE)
def test_the_six_from_before_open_save_and_reopen_byte_for_byte(tmp_path, root, name):
    shutil.copytree(root / name, tmp_path / name)
    path = next((tmp_path / name).glob("*.writerproj"))
    folder = path.parent

    def files():
        return {f.relative_to(folder): f.read_bytes() for f in folder.rglob("*")
                if f.is_file() and not f.name.endswith(".writerproj")}

    def project_file():
        return re.sub(rb'(?m)^  "updated_at": "[^"]*",?\n', b"", path.read_bytes())
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    settled, side = project_file(), files()
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    assert project_file() == settled and files() == side
    assert "forms" not in json.loads((folder / (path.stem + ".kind.json")).read_text()
                                     if (folder / (path.stem + ".kind.json")).exists() else "{}")

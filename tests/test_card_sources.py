"""Z.4: Add from a source ▸ on an outline card (``src/ui/card_sources.py``).

Written first; run in Z.18 (phase Z: built first, tested after). Copies of
the projects saved before phase Z and phase J; the sources are the sample's
invented ones, with private details planted (``kind_samples.PRIVATE``). No
model. A card's text box and a menu: no main window."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE_Z = ROOT / "tests" / "fixtures" / "before_phase_z"
BEFORE_J = ROOT / "tests" / "fixtures" / "before_phase_j"
sys.path.insert(0, str(ROOT / "scripts"))

import kind_samples as ks  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import sources_store as store  # noqa: E402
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


def _card(app):
    from src.ui.outline_panel import _ClickToEditTextEdit
    return SimpleNamespace(body=_ClickToEditTextEdit())


def _texts(menu):
    out = []
    for a in menu.actions():
        out.append(a.text())
        if a.menu() is not None:
            out += [b.text() for b in a.menu().actions()] + [b.toolTip() for b in a.menu().actions()]
        out.append(a.toolTip())
    return out


def test_only_sources_on_the_record_are_listed_by_outside_name(app, tmp_path):
    from PyQt6.QtWidgets import QMenu
    from src.ui import card_sources as cs
    p = _load(tmp_path, BEFORE_Z, "journalism")
    card = _card(app)
    menu = QMenu()
    sub = cs.add_entry(menu, p, card.body)
    names = [a.text() for a in sub.actions()]
    assert names == ["Ana Shaw", "2025 water audit"]
    assert "A council employee" not in " ".join(_texts(menu))
    assert store.UNNAMED not in names
    card.body.deleteLater()


def test_the_line_holds_the_name_and_about_and_nothing_private(app, tmp_path):
    from src.ui import card_sources as cs
    p = _load(tmp_path, BEFORE_Z, "journalism")
    shaw = next(s for s in store.sources(p) if s["name"] == "Ana Shaw")
    card = _card(app)
    card.body.setPlainText("The vote.")
    cursor = card.body.textCursor()
    cursor.movePosition(cursor.MoveOperation.End)
    card.body.setTextCursor(cursor)
    line = cs.insert(card.body, shaw)
    assert line == "Ana Shaw, Councillor, interviewed 12 Nov: “”"
    assert card.body.toPlainText() == "The vote. " + line
    assert card.body.textCursor().position() == len(card.body.toPlainText()) - 1   # between the marks
    assert not card.body.isReadOnly()
    card.body.deleteLater()


def test_every_entry_used_leaves_no_private_field_in_any_card(app, tmp_path):
    from PyQt6.QtWidgets import QMenu
    from src.ui import card_sources as cs
    p = _load(tmp_path, BEFORE_Z, "journalism")
    card = _card(app)
    menu = QMenu()
    sub = cs.add_entry(menu, p, card.body)
    for act in sub.actions():
        act.trigger()
    text = card.body.toPlainText()
    for private in ks.PRIVATE + ("A council employee",):
        assert private not in text
    for s in store.sources(p):
        for field in store.PRIVATE:
            if s.get(field):
                assert s[field] not in text
    card.body.deleteLater()


def test_with_no_source_on_the_record_the_entry_opens_the_list(app, tmp_path):
    from PyQt6.QtWidgets import QMenu
    from src.ui import card_sources as cs
    p = _load(tmp_path, BEFORE_Z, "journalism")
    for s in store.sources(p):
        store.update(p, s["id"], on_record=False)
    card = _card(app)
    menu = QMenu()
    act = cs.add_entry(menu, p, card.body)
    assert act.menu() is None and act.text() == "Add from a source…"
    assert act.toolTip() == cs.NONE_TIP
    card.body.deleteLater()


@pytest.mark.parametrize("root,name", [(BEFORE_J, "novel_plain"), (BEFORE_J, "podcast")])
def test_a_novels_card_and_a_podcasts_are_as_they_were(app, tmp_path, root, name):
    from PyQt6.QtCore import Qt
    from src.ui import card_sources as cs
    p = _load(tmp_path, root, name)
    card = _card(app)
    assert cs.attach(p, card) is False
    assert card.body.contextMenuPolicy() == Qt.ContextMenuPolicy.DefaultContextMenu
    card.body.deleteLater()


def test_the_cards_own_menu_keeps_its_entries(app, tmp_path):
    from src.ui import card_sources as cs
    p = _load(tmp_path, BEFORE_Z, "journalism")
    card = _card(app)
    standard = [a.text() for a in card.body.createStandardContextMenu().actions()]
    menu = cs.build_menu(p, card.body)
    texts = [a.text() for a in menu.actions()]
    assert texts[:len(standard)] == standard and texts[-1] == cs.ENTRY
    card.body.deleteLater()

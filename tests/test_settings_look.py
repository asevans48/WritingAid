"""Settings simplified as the two Settings mocks (2 Dec): the pages under
two headings with plainer names, two pairs of pages shared, the filter by
any word, the readiness card, the foot; and the daily target's card.

Settings is built on a stand-in (never a full SettingsDialog in a test):
the same frame of a list, a stack, a filter and a foot, and pages under
the dialog's own labels.
"""

import os
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

LABELS = ["🔑  API Keys", "⚙️  Model Settings", "🤗  Local Models", "🎯  Per-Task Models",
          "🎨  Image Generation", "📊  Training Data", "🔊  Text-to-Speech", "✨  AI Features",
          "📚  Language", "📖  Knowledge Bases", "👤  Your Details"]


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _page(name, extra=None):
    from PyQt6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    inner = QWidget()
    lay = QVBoxLayout(inner)
    lay.addWidget(QLabel(f"The {name} page"))
    for w in extra or []:
        lay.addWidget(w)
    scroll.setWidget(inner)
    return scroll


def _dialog(labels=LABELS, foot=True):
    from PyQt6.QtWidgets import (QCheckBox, QDialog, QGroupBox, QHBoxLayout, QLabel,
                                 QLineEdit, QListWidget, QListWidgetItem, QPushButton,
                                 QStackedWidget, QVBoxLayout)
    from PyQt6.QtCore import Qt
    from src.ui import settings_look
    from src.ui.key_store_note import tip
    dlg = QDialog()
    top = QVBoxLayout(dlg)
    top.addWidget(QLabel("🤖 AI Configuration"))
    dlg._category_search = QLineEdit()
    dlg._category_list = QListWidget()
    dlg._category_stack = QStackedWidget()
    top.addWidget(dlg._category_search)
    top.addWidget(dlg._category_list)
    top.addWidget(dlg._category_stack)
    dlg.claude_key_edit = QLineEdit("sk-ant-x")
    dlg.gemini_key_edit = QLineEdit("")
    habit = QGroupBox("Daily target")
    dlg.habit_option = SimpleNamespace(group=habit)
    dlg.ai_features_group = QGroupBox("AI-Powered Features")
    g = QVBoxLayout(dlg.ai_features_group)
    for i, on in enumerate((True, True, False)):
        box = QCheckBox(f"Feature {i}")
        box.setChecked(on)
        g.addWidget(box)
    for label in labels:
        extra = []
        if "AI Features" in label:
            extra = [QGroupBox("AI Mode"), dlg.ai_features_group, habit]
        if "Language" in label:
            extra = [QLabel("LanguageTool's spelling data")]
        item = QListWidgetItem(label)
        item.setData(Qt.ItemDataRole.UserRole, label.lower())
        dlg._category_list.addItem(item)
        dlg._category_stack.addWidget(_page(label, extra))
    dlg._category_list.currentRowChanged.connect(dlg._category_stack.setCurrentIndex)
    dlg._category_list.setCurrentRow(0)
    ok = settings_look.arrange(dlg)
    if foot:
        top.addWidget(QLabel(tip()))
        row = QHBoxLayout()
        row.addStretch()
        for words in ("🧪 Test Connection", "💾 Save", "Cancel"):
            row.addWidget(QPushButton(words))
        top.addLayout(row)
        settings_look.foot(dlg)
    return dlg, ok


def _rows(dlg):
    from src.ui.settings_look import HEADING
    lst = dlg._category_list
    return [("#" if lst.item(i).data(HEADING) else "") + lst.item(i).text()
            for i in range(lst.count())]


def test_eleven_pages_become_nine_rows_under_two_headings(app):
    dlg, ok = _dialog()
    assert ok
    assert _rows(dlg) == ["#AI & privacy", "AI & Privacy", "Connections & Keys", "Local Setup",
                          "Your Data", "Task Routing", "#Writing & studio", "Images & Art",
                          "Voice & Audio", "Writing Tools", "Knowledge Bases"]
    lst, stack = dlg._category_list, dlg._category_stack
    assert stack.count() == lst.count()                     # rows and pages in step
    assert lst.currentRow() == 1 and stack.currentIndex() == 1
    from PyQt6.QtCore import Qt
    assert lst.item(0).flags() == Qt.ItemFlag.NoItemFlags   # a heading is never chosen
    # every page is still there: the shared ones hold both under their old names
    from PyQt6.QtWidgets import QLabel
    every = " ".join(w.text() for i in range(stack.count())
                     for w in stack.widget(i).findChildren(QLabel))
    for label in LABELS:
        name = label.split("  ", 1)[1]
        assert f"The {label} page" in every, name
    data = stack.widget(_rows(dlg).index("Your Data"))
    heads = [w.text() for w in data.findChildren(QLabel) if w.objectName() == "settingsEyebrow"]
    assert heads == ["Training Data", "Your Details"]


def test_a_page_is_found_by_its_old_name_and_by_any_word_on_it(app):
    from src.ui import settings_look
    dlg, _ = _dialog()
    rows = _rows(dlg)
    assert rows[settings_look.find_row(dlg, "AI Features")] == "Writing Tools"
    assert rows[settings_look.find_row(dlg, "Per-Task Models")] == "Task Routing"
    assert rows[settings_look.find_row(dlg, "API Keys")] == "Connections & Keys"
    search = dlg._category_search
    search.setText("languagetool")                          # a word on the Language page
    shown = [r for i, r in enumerate(rows) if not dlg._category_list.item(i).isHidden()]
    assert shown == ["#Writing & studio", "Writing Tools"]
    assert rows[dlg._category_list.currentRow()] == "Writing Tools"
    search.setText("daily target")
    assert [r for i, r in enumerate(rows)
            if not dlg._category_list.item(i).isHidden()] == ["#Writing & studio", "Writing Tools"]
    search.setText("")
    assert not any(dlg._category_list.item(i).isHidden() for i in range(len(rows)))


def test_the_daily_target_is_first_on_writing_tools_and_the_badges_count(app):
    from src.ui.settings_look import BADGE
    dlg, _ = _dialog()
    rows = _rows(dlg)
    page = dlg._category_stack.widget(rows.index("Writing Tools"))
    holder = page.widget()
    first = holder.layout().itemAt(0).widget()
    assert dlg.habit_option.group.parentWidget() is first   # above "AI Features"
    lst = dlg._category_list
    assert lst.item(rows.index("Connections & Keys")).data(BADGE) == "1 active"
    assert lst.item(rows.index("Writing Tools")).data(BADGE) == "2 on"


def test_the_foot_and_the_title(app):
    from PyQt6.QtWidgets import QLabel, QPushButton
    from src.ui.key_store_note import tip
    dlg, _ = _dialog()
    top = dlg.layout()
    assert top.itemAt(0).widget().text() == "Settings"
    assert dlg.settings_subtitle.text()
    row = top.itemAt(top.count() - 1).layout()
    words = [row.itemAt(i).widget().text() if row.itemAt(i).widget() else "|"
             for i in range(row.count())]
    assert words == ["🧪 Test Connection", "|", "Discard Changes", "💾 Save && Apply"]
    keys = dlg._category_stack.widget(_rows(dlg).index("Connections & Keys"))
    assert any(w.text() == tip() for w in keys.findChildren(QLabel))   # moved onto the page
    assert not any(isinstance(top.itemAt(i).widget(), QLabel)
                   and top.itemAt(i).widget().text() == tip() for i in range(top.count()))


def test_local_setup_shows_this_computers_readiness(app, monkeypatch):
    from src.ai import model_limits as ml
    from src.data import model_sources
    from src.ui import settings_look
    monkeypatch.setattr(ml, "ram_bytes", lambda: 32 * 1024 ** 3)
    monkeypatch.setattr(model_sources, "free_bytes", lambda: 12 * 1024 ** 3)
    rows = settings_look.readiness()
    assert rows[0] == ("Memory", "Room for a model of about 26 GB beside the system", "32 GB", True)
    assert rows[1] == ("Storage", "Little room left for more models", "12 GB free", False)
    card = settings_look.readiness_card(rows)
    from PyQt6.QtWidgets import QLabel
    verdict = [w for w in card.findChildren(QLabel) if w.objectName() == "readinessVerdict"][0]
    assert verdict.text() == "1 to look at"
    dlg, _ = _dialog()
    page = dlg._category_stack.widget(_rows(dlg).index("Local Setup"))
    assert page.widget().layout().itemAt(0).widget().objectName() == "readinessCard"


def test_settings_stays_as_it_was_when_a_page_is_missing(app):
    dlg, ok = _dialog(labels=LABELS[:-1], foot=False)
    assert not ok
    assert dlg._category_list.count() == len(LABELS) - 1
    assert dlg._category_list.item(0).text() == "🔑  API Keys"


def test_a_page_added_later_is_kept(app):
    dlg, ok = _dialog(labels=LABELS + ["🧭  Something New"], foot=False)
    assert ok and _rows(dlg)[-1] == "Something New"


# ── The daily target's card ─────────────────────────────────────────────

def test_the_daily_target_card(app, monkeypatch):
    import src.data.writing_habit as wh
    from src.ui import write_frame
    monkeypatch.setattr(wh, "load", lambda: {"days": {}})
    monkeypatch.setattr(wh, "goals", lambda: (2000, 0))
    monkeypatch.setattr(wh, "words_on", lambda days, d: 1420)
    foot = write_frame.GoalFoot()
    assert [foot.what.text(), foot.share.text(), foot.figure.text()] == \
        ["Daily target", "71%", "1,420 / 2,000 words"]
    assert foot.bar.value() == 1420 and foot.bar.maximum() == 2000
    monkeypatch.setattr(wh, "goals", lambda: (0, 10000))
    monkeypatch.setattr(wh, "week_words", lambda days, d: 2500)
    foot.refresh()
    assert [foot.what.text(), foot.share.text()] == ["Weekly target", "25%"]
    monkeypatch.setattr(wh, "goals", lambda: (0, 0))
    foot.refresh()
    assert foot.share.text() == "" and foot.bar.isHidden()
    assert "Settings ▸ Writing Tools" in foot.figure.text()


def test_a_click_on_the_card_opens_the_goals(app, monkeypatch):
    import src.data.writing_habit as wh
    from src.ui import habit_view, write_frame
    monkeypatch.setattr(wh, "goals", lambda: (0, 0))
    opened = []

    class Box:
        def __init__(self, parent):
            opened.append(parent)

        def exec(self):
            from PyQt6.QtWidgets import QDialog
            return QDialog.DialogCode.Rejected

    monkeypatch.setattr(habit_view, "GoalDialog", Box)
    foot = write_frame.GoalFoot()
    from PyQt6.QtCore import QPointF, Qt
    from PyQt6.QtGui import QMouseEvent
    from PyQt6.QtCore import QEvent
    ev = QMouseEvent(QEvent.Type.MouseButtonPress, QPointF(5, 5), QPointF(5, 5),
                     Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
                     Qt.KeyboardModifier.NoModifier)
    foot.mousePressEvent(ev)
    assert opened == [foot]

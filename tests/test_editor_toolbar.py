"""Streamlined chapter-editor toolbar: grouped menus instead of rows of
buttons, with every feature still reachable."""

import os

import pytest
from src.ui import panel_tabs  # noqa: E402

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def editor(monkeypatch):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance()
    import src.utils.proofing as pf
    monkeypatch.setattr(pf.LanguageToolEngine, "ensure_started", lambda self: False)
    from src.models.project import Chapter, WriterProject
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(Chapter(id="c1", number=1, title="One", content="It was very cold."),
                       project=WriterProject(name="t"))
    ed.resize(1100, 600)
    ed.show()
    app.processEvents()
    yield ed
    ed.close()


def _visible_buttons(ed):
    from PyQt6.QtWidgets import QPushButton, QToolButton
    return [b for b in ed.findChildren((QPushButton, QToolButton))
            if b.isVisibleTo(ed) and b.text()]


def test_toolbar_is_compact(editor):
    texts = [b.text() for b in _visible_buttons(editor)]
    for gone in ("ABC", "Gr", "Ov", "Sty", "🔄", "Clean", "Import", "Export", "Hints", "Check",
                 "Prose", "Chars", "World", "Plot", "Save Draft", "Drafts", "⏹ Stop"):
        assert gone not in texts
    # LF.6: "Feedback" is back by the writer's answer, one of the line's five names.
    assert texts.count("Feedback") == 1
    assert len(texts) <= 12


def test_checks_menu_controls_modes(editor):
    from src.ui.enhanced_text_editor import CheckMode
    acts = editor._check_actions
    assert [k for k, a in acts.items() if a.isChecked()] == ["spell", "grammar", "overuse"]
    assert editor.checks_btn.text().startswith("Checks · 3")
    acts["grammar"].setChecked(False)
    assert editor.editor.get_grammar_mode() == CheckMode.OFF
    assert editor.checks_btn.text().startswith("Checks · 2")
    acts["grammar"].setChecked(True)
    editor._realtime_action.setChecked(True)
    assert editor.editor.get_grammar_mode() == CheckMode.REALTIME
    assert editor.editor.get_overuse_mode() == CheckMode.REALTIME
    assert editor.editor.get_spell_mode() == CheckMode.ON_DEMAND
    acts["style"].setChecked(True)
    assert editor.editor.get_style_mode() == CheckMode.ON_DEMAND
    # D.6: switching Style on opens the Style tab's list, now the Companion's card.
    assert panel_tabs.in_front(editor, editor.companion.panel)
    assert editor.companion.queue.given == "Every style issue in this chapter"
    acts["style"].setChecked(False)
    assert editor.editor.get_style_mode() == CheckMode.OFF


def test_every_analysis_and_draft_action_is_in_a_menu(editor):
    analyze = [a.text() for a in editor.analyze_btn.menu().actions() if a.text()]
    draft = [a.text() for a in editor.draft_btn.menu().actions() if a.text()]
    checks = [a.text() for a in editor.checks_btn.menu().actions()]
    for label in ("Critique this chapter…", "Writing hints", "Characters", "Worldbuilding"):
        assert label in analyze
    once = "Check consistency (names, spellings)…"           # LF.6: in Checks ▾ only
    assert checks.count(once) == 1 and once not in analyze
    assert any(t.startswith("Promises") for t in analyze)
    for label in ("Save a version", "Earlier versions…", "Import from Word…", "Export to Word…",
                  "Clean up formatting"):
        assert label in draft
    tts = [a.text() for a in editor.tts_speak_btn.menu().actions()]
    # 6.1 added "👂 Listen and mark" and "Marks in this chapter" (hidden until
    # there are marks) before "Read chapters…"; the original three are unchanged.
    assert tts == ["⏹ Stop reading", "👂 Listen and mark", "Marks in this chapter",
                   "Read chapters…", "🎙 Export text for a speech program…"]


def test_side_panel_toggle_and_tabs(editor):
    assert not editor.right_panel.isVisible()
    editor.toggle_planner_btn.click()
    assert editor.right_panel.isVisible() and editor.toggle_planner_btn.isChecked()
    editor._toggle_feedback()
    assert editor.right_panel.currentWidget() is editor.feedback_widget
    editor.toggle_planner_btn.click()
    assert not editor.right_panel.isVisible()

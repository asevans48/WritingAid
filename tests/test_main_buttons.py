"""D.8, the writer's answers: every unstyled button is plain app-wide; the
Critique's main button is Run Critique; the Planner's is "+ Add an event",
with AI or without (LF.7). Colour only: same buttons, same sizes."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


def test_app_wide_buttons_are_plain_and_keep_their_size():
    from src.ui.styles import COLORS, MODERN_STYLE as css
    first = css[css.index("QPushButton {"):css.index("}", css.index("QPushButton {"))]
    assert COLORS["surface"] in first and COLORS["primary"] not in first
    assert "padding: 7px 15px" in first and "border: 1px solid" in first   # 8px 16px before, borderless
    assert "QPushButton:default" in css                                   # a dialog's OK stays coloured


def test_run_critique_is_the_main_button(app):
    from src.ui.grader_widget import GraderWidget
    from src.ui.ui_kit import PRIMARY_BUTTON, PALETTE
    g = GraderWidget()
    assert g.critique_btn.styleSheet().startswith(PRIMARY_BUTTON)
    check = getattr(g, "scorecard", None) or getattr(g, "readiness", None)
    if check is None:
        from src.ui.scorecard_widget import ScorecardWidget
        check = ScorecardWidget()
    assert PALETTE["primary"] not in check.check_btn.styleSheet().split("hover")[0]
    assert not check.check_btn.isDefault()


@pytest.mark.parametrize("ai", [False, True])
def test_the_planners_one_coloured_button_adds_an_event_with_ai_or_without(app, monkeypatch, ai):
    """LF.7: it was "Ask about the plan" with AI set up."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import harness_main_buttons
    import harness_planner
    from src.ui import planner_empty, scorecard_model_run
    from src.ui.chapter_planner_widget import ChapterPlannerWidget
    monkeypatch.setattr(scorecard_model_run, "ai_available", lambda: ai)
    monkeypatch.setattr(planner_empty, "model_set", lambda _planner: ai)
    p = ChapterPlannerWidget()
    p.resize(400, 900)
    p.show()
    app.processEvents()
    assert harness_main_buttons.measure(p) == [planner_empty.ADD]
    p._toggle_ai_panel()
    harness_planner.offer(p)                                # an event the conversation offers
    p._add_theme_suggestion_card({"raw": "", "data": {"title": "Loyalty has a cost"}})
    app.processEvents()
    assert harness_main_buttons.measure(p) == [planner_empty.ADD]
    p.close()

"""A.8 (3 Dec): every task gives a result with no model and never raises.
No real model; nothing reaches a network."""

import os
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import plain_chat, plain_results as pr

ROOT = Path(__file__).resolve().parent.parent

TEXT = ("Mara Vell climbed the lighthouse stairs. She was brave, and stubborn about it.\n\n"
        "The keeper waited at the top. \"You came,\" he said.\n\n"
        "Mara laughed, though she was afraid. The brass key was cold in her hand.\n\n"
        + " ".join(["The sea rolled on below them, grey and slow."] * 40) + "\n\n"
        "At dawn Tobin found the door open and the lamp out.")


@pytest.fixture(scope="module", autouse=True)
def _one_app():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


def _mara():
    return NS(name="Mara Vell", personality_traits=["brave", "stubborn", "kind"],
              emotional_baseline="wary")


def test_personality_is_counted_from_the_text_and_marked_as_no_model():
    snap = pr.personality(_mara(), TEXT, "c1", 3, "The Light")
    assert snap.is_ai_generated is False
    assert snap.chapter_id == "c1" and snap.chapter_number == 3
    assert snap.traits_active == ["brave", "stubborn"]            # "kind" is not near her
    assert snap.ai_assessment.startswith("Made without a model (none is set up)")
    assert "named in 2 sentences" in snap.ai_assessment
    assert snap.emotional_state == "(from your notes) wary"
    assert snap.behavior_examples.startswith("• Mara Vell climbed")


def test_personality_of_someone_not_in_the_text():
    snap = pr.personality(NS(name="Quill"), TEXT, "c1", 1, "x", "AI is switched off in Settings")
    assert "not named in this text" in snap.ai_assessment
    assert "AI is switched off" in snap.ai_assessment and snap.traits_active == []


def test_the_planners_plain_outline_is_read_by_its_parser():
    out = pr.scene_outline(TEXT)
    lines = out.splitlines()
    assert lines[0] == pr.PLAIN_MARK
    beats = lines[1:]
    assert beats and all(line.split(". ", 1)[0].isdigit() for line in beats)
    assert beats[0] == "1. Mara Vell climbed the lighthouse stairs."
    assert pr.scene_outline("") == pr.PLAIN_MARK


def test_the_long_form_writer_gives_the_plan_and_writes_nothing():
    ch = NS(planning=NS(events=[NS(text="Mara reaches the top", description="the keeper waits"),
                                NS(text="The lamp goes out", description="")], scene_list=[]))
    out = pr.long_form_outline(ch)
    assert out.startswith("No model is set up for writing (none is set up), so nothing was written.")
    assert "1. Mara reaches the top: the keeper waits\n2. The lamp goes out" in out
    assert "no planned beats yet" in pr.long_form_outline(NS(planning=None))
    assert "1. A scene" in pr.long_form_outline(NS(planning=NS(events=[], scene_list=["A scene"])))


@pytest.mark.parametrize("message", ["", "chapter 3", "find \"brass key\"", "Mara?", "outline",
                                     "write me a poem", "where is the lighthouse mentioned"])
def test_the_chat_answers_anything_with_no_project(message):
    got = plain_chat.answer(message, None)
    assert got.startswith("No model is answering") and "No project is open." in got


def test_every_plain_result_registered_returns_text():
    from src.ai import adapter
    for task in ("general", "plot", "worldbuilding"):
        assert isinstance(adapter.PLAIN[task]("anything", None), str)
    assert adapter.PLAIN["character"] is pr.personality
    assert adapter.PLAIN["rephrase_long_form"] is pr.long_form_outline
    assert adapter.PLAIN["chapter_outline"] is pr.scene_outline


def test_the_long_form_worker_with_no_model_says_so_once(monkeypatch):
    from src.ui.main_window import LongFormWriterWorker, WritingMode
    ch = NS(planning=NS(events=[NS(text="Beat one", description="")], scene_list=[]))
    w = LongFormWriterWorker(ch, "write it", WritingMode.FULL_CHAPTER)
    monkeypatch.setattr(w, "_build_llm", lambda: None)
    plain, errors = [], []
    w.plain.connect(plain.append)
    w.error.connect(errors.append)
    w.run()                                        # on this thread; no model is built
    assert errors == [] and len(plain) == 1 and "1. Beat one" in plain[0]


def test_the_no_model_stops_are_gone():
    chars = (ROOT / "src/ui/characters_widget.py").read_text(encoding="utf-8")
    assert '"No AI provider configured."' not in chars
    assert "plain_results.personality(" in chars
    export = (ROOT / "src/ui/export_summary_dialog.py").read_text(encoding="utf-8")
    assert 'QMessageBox.warning(self, "No AI model"' not in export
    mw = (ROOT / "src/ui/main_window.py").read_text(encoding="utf-8")
    assert "Long-form writing requires a configured LLM" not in mw
    assert "self._long_form_worker.plain.connect(" in mw
    planner = (ROOT / "src/ui/chapter_planner_widget.py").read_text(encoding="utf-8")
    assert "plain_results.scene_outline(text)" in planner

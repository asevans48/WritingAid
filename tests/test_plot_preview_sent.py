"""S.8: the Plot tab's Preview context shows the request that is sent
(``src/ai/plot_ask.py``), and sends nothing itself. Invented text only."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import chat_fit, plot_ask, prompt_bank, task_llm
from tests.fits.recorder import Recorder

Q = "Where does the harbour subplot stall, and what should happen in chapter 13?"


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(scope="module")
def big():
    from tests.fits import big_project, env, tasks
    tmp = Path(tempfile.mkdtemp(prefix="plot_preview_"))
    with env.isolated(tmp):
        b = big_project.build(tmp / "big")
        tasks.prepare(b)
        yield b


class Stand:
    """The tab's own method on a stand-in: what it hands the dialog."""

    def __init__(self, big, history, question):
        from types import SimpleNamespace as NS
        from tests.fits import chat_stand
        from src.ui.plot import plot_manager as pm
        self.cls = next(c for c in vars(pm).values()
                        if isinstance(c, type) and "_show_ai_context_preview" in vars(c))
        self._COMPACT_KEEP_RECENT_TURNS = self.cls._COMPACT_KEEP_RECENT_TURNS
        self._COMPACT_TRIGGER_TURNS = self.cls._COMPACT_TRIGGER_TURNS
        self._COMPACT_MAX_CHARS = self.cls._COMPACT_MAX_CHARS
        self._ai_history, self._ai_sent_from, self._ai_history_summary = history, 0, ""
        self._ai_input = NS(toPlainText=lambda: question)
        self.ctx = chat_stand.stand(big, big.chapter(12))._build_plot_ai_context(question)

    def _gather_ai_context(self, _q=""):
        return dict(self.ctx)

    def shown(self, monkeypatch):
        from src.ui import context_preview_dialog as d
        got = {}
        monkeypatch.setattr(d, "show_context_preview", lambda _p, **k: got.update(k))
        self.cls._show_ai_context_preview(self)
        return got

    def sent(self, question):
        """As _on_ai_ask: the question a turn, the earlier ones folded, sent."""
        from src.ui.plot import plot_manager as pm
        hist = self._ai_history + [{"role": "user", "content": question}]
        cut, summary = chat_fit.fold(hist, "", keep_recent=self._COMPACT_KEEP_RECENT_TURNS,
                                     trigger_turns=self._COMPACT_TRIGGER_TURNS,
                                     max_chars=self._COMPACT_MAX_CHARS)
        ctx = dict(self.ctx)
        if summary:
            ctx["history_summary"] = summary
        pm._ask_plot_ai(question, hist[cut:], ctx)


@pytest.mark.parametrize("context, tier", [(8192, "small"), (32768, "mid"),
                                           (1_000_000, "large")])
@pytest.mark.parametrize("turns", [4, 20])
def test_the_preview_is_what_is_sent(app, big, monkeypatch, context, tier, turns):
    monkeypatch.setattr(task_llm, "build_task_llm_override",
                        lambda *_a, **_k: Recorder(context, 2048, tier))
    chat_fit.forget()
    s = Stand(big, [dict(t) for t in big.chat[-turns:]], Q)
    got = s.shown(monkeypatch)
    llm = Recorder(context, 2048, tier)
    monkeypatch.setattr(task_llm, "build_task_llm_override", lambda *_a, **_k: llm)
    s.sent(Q)
    real = llm.asked[-1]                                  # (a summary may be asked first)
    assert got["system_prompt"] == real.system
    if len(llm.asked) == 1:
        assert got["user_block"] == real.prompt
        assert got["conversation_history"] == list(real.history)
    else:
        assert plot_ask.SUMMARY_LATER in got["intro"]


def test_it_sends_nothing_and_changes_nothing(app, big, monkeypatch):
    llm = Recorder(8192, 2048, "small")
    monkeypatch.setattr(task_llm, "build_task_llm_override", lambda *_a, **_k: llm)
    chat_fit.forget()
    chat_fit.store("plot")["text"] = "kept"
    s = Stand(big, [dict(t) for t in big.chat[-20:]], Q)
    before = [dict(t) for t in s._ai_history]
    got = s.shown(monkeypatch)
    assert not llm.asked
    assert s._ai_history == before and s._ai_sent_from == 0 and s._ai_history_summary == ""
    assert chat_fit.store("plot") == {"text": "kept"} and chat_fit.take_lines("plot") == []
    assert got["system_prompt"].startswith(prompt_bank.get("plot.assistant", "small")[:60])
    chat_fit.forget()


def test_with_no_question_a_placeholder_and_with_no_model_it_says_so(app, big, monkeypatch):
    from src.ai import default_models
    monkeypatch.setattr(task_llm, "build_task_llm_override", lambda *_a, **_k: None)
    monkeypatch.setattr(default_models, "cloud_only", lambda: None)
    s = Stand(big, [], "")
    s.ctx.pop("llm_client", None)
    got = s.shown(monkeypatch)
    assert "<your question here>" in got["user_block"]
    assert "No model is set up yet" in got["intro"]

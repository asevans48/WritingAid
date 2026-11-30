"""D.19: Review's results as cards in the Companion.

The six Analyze ▾ reports still run in the Critique (kept and rated there,
D.5) while the writer stays on Write, with a card under way and then the
report's card in the Companion's Results view. Style issues panel… and
Check consistency… show their first findings as a card, the old panel and
box one click away (and Shift on the entry). No model is run: a fake model
answers; nothing new is stored.
"""

import os
import pwd
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))                          # test_project_compat
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from PyQt6.QtWidgets import QMessageBox  # noqa: E402

TEXT = ("The storm broke at dusk. Mara ran to the pier, where Dr. Voss waited under the grey "
        "sky.\n\n\"Too late,\" he said. She didn't answer. It was very, very cold. The door "
        "was opened by Marra.\n\nLater the gray sea calmed, and Marra walked home. Nobody "
        "slept.")
REPLY = """## Tone
Tense. “The storm broke at dusk” sets it, and “Nobody slept” closes on dread.

## Advice
- Cut the second “very” in “It was very, very cold”.
- Name the sky once more near the end.
- The pier needs one more sense.
- Voss could say less.
- The gulls are missing.
- Keep the last line."""
KEYS = ["promises", "prose", "characters", "world", "plot", "hints"]

# Step 1, the table: every entry of the Review tab's three menus, and its
# answer (a switch or an action with no result; already in the Companion; a card).
SWITCH, COMPANION, CARD, DEEP = "switch", "companion", "card", "the Critique"
TABLE = {
    "checks": {"Show highlights": SWITCH, "Spelling": SWITCH, "Grammar": SWITCH,
               "Overused words": SWITCH, "Style": SWITCH,
               "Re-check grammar && overuse as I type": SWITCH, "⟳ Re-check now": SWITCH,
               "Mode": SWITCH, "Style checks": SWITCH, "Focus: top issues per paragraph": SWITCH,
               "Style issues panel…": CARD, "Check consistency (names, spellings)…": CARD,
               "🧹 Final sweep of the book…": COMPANION},
    "read": {"⏹ Stop reading": SWITCH, "👂 Listen and mark": COMPANION,
             "Marks in this chapter": COMPANION, "Read chapters…": SWITCH,
             "🎙 Export audio file…": SWITCH},
    "analyze": {"Critique this chapter (all reports)": DEEP,
                "Promises && character consistency": CARD, "Prose — tone, style && voice": CARD,
                "Characters": CARD, "Worldbuilding": CARD, "Plot && pacing": CARD,
                "Writing hints": CARD, "Check consistency (names, spellings)…": CARD},
}


class FakeLLM:
    model = "mlx-community/Cydonia-24B-v3.1-4bit"

    def __init__(self, reply=REPLY, fail=False):
        self.reply, self.fail, self.prompts = reply, fail, []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        if self.fail:
            raise RuntimeError("the server timed out")
        return self.reply


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _no_boxes(monkeypatch):
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: pytest.fail("a message box was shown")))
    from src.ui import test_result_card
    test_result_card.forget()
    yield
    test_result_card.forget()


@pytest.fixture
def model(monkeypatch):
    """Whatever the settings say, the Critique gets the model the test gives;
    the worker runs when the test says (``box["run"]()``)."""
    import src.ai.task_llm as tl
    import src.ui.grader_widget as gw
    box = {"llm": None, "workers": []}
    monkeypatch.setattr(tl, "build_critique_llm", lambda spec="": box["llm"])
    monkeypatch.setattr(tl, "build_default_llm", lambda: box["llm"])
    monkeypatch.setattr(tl, "build_task_llm_override", lambda task: box["llm"])

    class _Cfg:
        def is_ai_disabled(self):
            return False
    monkeypatch.setattr(gw, "get_ai_config", lambda: _Cfg())
    box["sync"] = True

    def start(worker):
        box["workers"].append(worker)
        if box["sync"]:
            worker.run()
    monkeypatch.setattr(gw.CritiqueWorker, "start", start)
    monkeypatch.setattr(gw.CritiqueWorker, "isRunning", lambda self: False)
    import src.ai.voice_profile as vp
    monkeypatch.setattr(vp, "ensure", lambda voice, *a, **k: voice)
    return box


def _real_home() -> Path:
    return Path(pwd.getpwuid(os.getuid()).pw_dir)


def _settle(app, n=3):
    for _ in range(n):
        app.processEvents()


def _gone(app, win=None):
    """Delete the window now (D.18: a deleteLater left waiting slows every
    later test), and let Python's collector free now what it would free at
    a moment of its own: a window left by an earlier test file and held
    only in a reference cycle is deleted by the collector, and if that
    happens while Qt walks every widget (the next ``setStyleSheet``), Qt
    reads freed memory (the crash met in this piece's runs, in
    ``QApplication::setStyle``)."""
    import gc
    from PyQt6.QtCore import QEvent
    if win is not None:
        win.deleteLater()
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    app.processEvents()
    gc.collect()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    app.processEvents()


@pytest.fixture(scope="module")
def _window(app, tmp_path_factory):
    """One main window for the file: every window built sets the app's style
    sheet again, and Qt has been seen to crash in that call late in a long
    run (``QApplication::setStyle``, 28 Nov and in this piece's runs), so
    the file builds one and starts each test from the same state
    (``window``). It is deleted for real at the end (D.18)."""
    if Path.home() == _real_home():
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    mp = pytest.MonkeyPatch()
    import src.utils.proofing as pf
    mp.setattr(pf.LanguageToolEngine, "ensure_started", lambda self: False)
    from PyQt6.QtWidgets import QToolTip
    from src.models.project import Chapter, Character, Manuscript, WriterProject
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    mp.setattr(MainWindow, "_startup_load_project", lambda self: None)
    mp.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    _gone(app)                                    # what earlier files left, freed now
    folder = tmp_path_factory.mktemp("review")
    p = WriterProject(name="Pier", manuscript=Manuscript(title="Pier"))
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="The Pier", content=TEXT),
                             Chapter(id="c2", number=2, title="Two",
                                     content="Marra slept by the grey wall.")]
    p.characters = [Character(id="mara", name="Mara", character_type="major")]
    p.save_project(str(folder / "Pier.writerproj"))
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    win.current_project = WriterProject.load_project(str(folder / "Pier.writerproj"))
    win._load_project_into_ui()
    win.manuscript_editor.open_chapter("c1")
    sg.show(win, win.manuscript_editor)
    _settle(app)
    yield win
    sg.bring_all_back(win)
    try:
        win._video_studio_autosave_timer.stop()
    except Exception:
        pass
    dlg = getattr(win, "_consistency_dialog", None)
    if dlg is not None:
        dlg.close()
    win.hide()
    _gone(app, win)
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)
    mp.undo()


def _fresh(app, win):
    """Write showing, chapter 1 open with the sample text, no Review cards,
    no kept reports, the consistency box shut."""
    from src.data import critique_history
    from src.ui import review_cards, screen_groups as sg
    dlg = getattr(win, "_consistency_dialog", None)
    if dlg is not None:
        dlg.close()
    win._consistency_ignored = set()
    try:
        critique_history.history_path(win.current_project).unlink()
    except FileNotFoundError:
        pass
    sg.show(win, win.manuscript_editor)
    ce = win.manuscript_editor.current_chapter_editor
    if ce is None or ce.chapter.id != "c1":
        win.manuscript_editor.open_chapter("c1")
        ce = win.manuscript_editor.current_chapter_editor
    if ce.editor.toPlainText() != TEXT:
        ce.editor.setPlainText(TEXT)
    panel = ce.companion.panel
    panel._review, panel._review_running = [], None
    review_cards.draw(panel)
    _settle(app)


@pytest.fixture
def window(app, _window):
    _fresh(app, _window)
    yield _window
    _fresh(app, _window)


def _ce(win):
    return win.manuscript_editor.current_chapter_editor


def _action(menu, text):
    return next(a for a in menu.actions() if a.text() == text)


def _analyze(ce, key):
    labels = {"promises": "Promises && character consistency",
              "prose": "Prose — tone, style && voice", "characters": "Characters",
              "world": "Worldbuilding", "plot": "Plot && pacing", "hints": "Writing hints"}
    _action(ce.analyze_btn.menu(), labels[key]).trigger()


def _cards(panel):
    from src.ui import review_cards
    return review_cards.cards_of(panel)


def _chips(card):
    from PyQt6.QtWidgets import QLabel
    return [c.text() for c in card.findChildren(QLabel) if c.objectName() == "testCardChip"]


def _rows_text(card):
    from src.ui.test_result_card import plain
    return [plain(r.words_html) for r in card.rows]


def _on_write(win):
    return win.tab_widget.currentWidget() is not win.grader_widget and \
        win.manuscript_editor.isVisible()


def _selected(ce):
    return ce.editor.textCursor().selectedText()


# ── Step 1: the table ─────────────────────────────────────────────────

def test_every_review_entry_has_its_answer(window):
    ce = _ce(window)
    from src.ui import write_ribbon
    menus = {"checks": ce.checks_btn.menu(), "read": ce.tts_speak_btn.menu(),
             "analyze": ce.analyze_btn.menu()}
    for name, menu in menus.items():
        found = [a.text() for a in menu.actions() if not a.isSeparator() and a.text()]
        assert found and set(found) <= set(TABLE[name]), (name, set(found) - set(TABLE[name]))
    # The ribbon's Review tab still holds the same three buttons.
    assert write_ribbon.REVIEW


# ── 🔍 Analyze ▾: the report in the Critique, its card here ─────────────

@pytest.mark.parametrize("key", KEYS)
def test_an_analyze_report_leaves_write_showing_with_a_running_then_a_result_card(
        app, window, model, key):
    from src.ai import analysis_reports as ar
    from src.ui import companion_views as cv
    model["llm"], model["sync"] = FakeLLM(), False
    ce = _ce(window)
    panel = ce.companion.panel
    _analyze(ce, key)
    _settle(app)
    assert _on_write(window)
    assert panel.views.current() == cv.TESTS and panel.isVisible()
    running = _cards(panel)
    assert len(running) == 1 and "Running in the Critique" in _rows_text(running[0])[0]
    model["workers"][-1].run()                    # the report comes back
    _settle(app)
    assert _on_write(window)
    cards = _cards(panel)
    assert len(cards) == 1
    card = cards[0]
    label, kinds = ar.ITEMS[key]
    assert label in card.head.toolTip()
    assert card.property("reviewSource") == "analyze"
    assert _chips(card) == ["Cydonia 24B"]                            # the model's, by name
    rows = _rows_text(card)
    assert rows and len(card.rows) <= 5
    # The report is in the Critique, as before (kept, rated).
    main = window.grader_widget.REPORT_TAB_LABELS[kinds[0]]
    tabs = window.grader_widget.results_tabs
    assert main in [tabs.tabText(i) for i in range(tabs.count())]
    assert "rate-section:" in window.grader_widget._report_tabs[kinds[0]][0].toHtml()
    # Go to on a finding selects its words.
    gone = [r for r in card.rows if "go:" in r.acts_html]
    assert gone or key in ("promises", "plot")    # their findings quote nothing here
    if gone:
        n = int(gone[0].acts_html.split("go:")[1].split("'")[0])
        card.link(f"go:{n}")
        assert _selected(ce) and _selected(ce) in TEXT


def test_the_card_foot_opens_the_report_in_the_critique(app, window, model):
    model["llm"] = FakeLLM()
    ce = _ce(window)
    _analyze(ce, "prose")
    _settle(app)
    card = _cards(ce.companion.panel)[0]
    from PyQt6.QtWidgets import QLabel
    texts = [lab.text() for lab in card.findChildren(QLabel)]
    assert any("Open in the Critique ▸" in t for t in texts)
    assert any("and " in t and "more ▸" in t for t in texts)          # REPLY has more than five
    card.link("critique")
    _settle(app)
    tabs = window.grader_widget.results_tabs
    assert window.tab_widget.currentWidget() is window.grader_widget or \
        window.grader_widget.isVisible()
    assert tabs.tabText(tabs.currentIndex()) == "Prose profile fit"


def test_right_on_the_card_and_in_the_critique_are_one_count(app, window, model, monkeypatch):
    from src.data import check_outcomes as co
    from src.ui import answer_scores_ui
    counted = []
    monkeypatch.setattr(answer_scores_ui, "scored_check",
                        lambda section, text: "model:note|fake")
    monkeypatch.setattr(co, "record", lambda project, check, verdict, *a, **k:
                        counted.append((check, verdict)) or True)
    model["llm"] = FakeLLM()
    ce = _ce(window)
    _analyze(ce, "plot")                          # Pacing lists its findings
    _settle(app)
    card = _cards(ce.companion.panel)[0]
    scored = next(r for r in card.rows if "score:" in r.acts_html)
    href = "score:" + scored.acts_html.split("href='score:")[1].split("'")[0]   # score:<i>:right
    card.link(href)
    _settle(app)
    assert counted == [("model:note|fake", co.ACCEPTED)]
    answer_scores_ui.on_critique_link(window.grader_widget, href)    # the same in the Critique
    assert len(counted) == 1
    card = _cards(ce.companion.panel)[0]
    assert any("you said right" in r.acts_html for r in card.rows)
    assert any("you said right" in tab[0].toHtml()
               for tab in window.grader_widget._report_tabs.values())


def test_critique_this_chapter_all_reports_opens_the_critique_as_before(app, window, monkeypatch):
    ran = []
    monkeypatch.setattr(window.grader_widget, "_run_reports", lambda: ran.append(1))
    ce = _ce(window)
    _action(ce.analyze_btn.menu(), "Critique this chapter (all reports)").trigger()
    _settle(app)
    assert window.tab_widget.currentWidget() is window.grader_widget and ran == [1]
    assert not _cards(ce.companion.panel)


def test_shift_on_an_analyze_entry_goes_to_the_critique_as_before(app, window, model,
                                                                  monkeypatch):
    from src.ui import review_cards
    model["llm"] = FakeLLM()
    monkeypatch.setattr(review_cards, "shift_held", lambda: True)
    ce = _ce(window)
    _analyze(ce, "world")
    _settle(app)
    assert window.tab_widget.currentWidget() is window.grader_widget
    assert not _cards(ce.companion.panel)


# ── Without a model, a failure, a cancel ─────────────────────────────

@pytest.mark.parametrize("key", KEYS)
def test_without_a_model_each_card_shows_its_plain_result_or_needs_a_model(
        app, window, model, key):
    model["llm"] = None
    ce = _ce(window)
    _analyze(ce, key)
    _settle(app)
    assert _on_write(window)
    card = _cards(ce.companion.panel)[0]
    chips = _chips(card)
    assert chips and chips[0] in ("Scan", "Needs a model")
    rows = _rows_text(card)
    assert rows and rows[0]                                            # never an empty card
    assert "Change…" in card.rows[0].acts_html
    card.link("change")
    _settle(app)
    assert window.tab_widget.currentWidget() is window.grader_widget


def test_a_failed_model_leaves_one_sentence_and_nothing_half_shown(app, window, model):
    model["llm"] = FakeLLM(fail=True)
    ce = _ce(window)
    _analyze(ce, "prose")
    _settle(app)
    card = _cards(ce.companion.panel)[0]
    assert len(card.rows) == 1
    words = _rows_text(card)[0]
    assert "could not finish" in words and "Try again" in card.rows[0].acts_html
    from src.ui import review_cards
    panel = ce.companion.panel
    run = review_cards._new(review_cards.ANALYZE, ce, key="hints", title="Writing hints",
                            kinds=[])
    panel._review_running = run
    review_cards._landed(panel, ce, run, None, "Connection refused\nmore detail")
    card = _cards(panel)[0]
    assert len(card.rows) == 1 and "Connection refused" in _rows_text(card)[0]
    assert panel._review_running is None


def test_cancel_is_the_critiques_stop_and_leaves_one_sentence(app, window, model):
    model["llm"], model["sync"] = FakeLLM(), False
    ce = _ce(window)
    panel = ce.companion.panel
    _analyze(ce, "plot")
    _settle(app)
    _cards(panel)[0].link("cancel")
    worker = model["workers"][-1]
    assert worker.stop_requested
    worker.run()
    _settle(app)
    card = _cards(panel)[0]
    assert len(card.rows) == 1 and "Stopped before it finished" in _rows_text(card)[0]


def test_a_report_for_another_chapter_lands_in_the_critique_only(app, window, model):
    model["llm"], model["sync"] = FakeLLM(), False
    ce = _ce(window)
    _analyze(ce, "hints")
    _settle(app)
    window.manuscript_editor.open_chapter("c2")
    _settle(app)
    model["workers"][-1].run()
    _settle(app)
    ce2 = _ce(window)
    assert not [r for r in ce2.companion.panel._review if not r.get("stored")]


# ── Style issues and consistency ──────────────────────────────────────

def test_style_issues_card_matches_the_panels_first_rows(app, window):
    ce = _ce(window)
    panel = ce.companion.panel
    _action(ce.checks_btn.menu(), "Style issues panel…").trigger()
    _settle(app)
    assert _on_write(window)
    card = _cards(panel)[0]
    assert card.property("reviewSource") == "style"
    entries = ce.companion.queue._style_flags(every_kind=True)
    assert entries, "the sample has style issues"
    rows = _rows_text(card)
    assert len(rows) == min(5, len(entries))
    for row, entry in zip(rows, entries):
        assert row.startswith(entry.label + ":") and entry.item.reason in row
    card.link("go:0")
    assert _selected(ce) == entries[0].item.text
    card.link("full")                                                   # the old panel
    _settle(app)
    assert ce.companion.queue.given == "Every style issue in this chapter"
    assert [e.key for e in ce.companion.queue.entries][:len(rows)] == \
        [e.key for e in entries][:len(rows)]


def test_shift_on_style_issues_opens_the_panel_as_before(app, window, monkeypatch):
    from src.ui import review_cards
    monkeypatch.setattr(review_cards, "shift_held", lambda: True)
    ce = _ce(window)
    _action(ce.checks_btn.menu(), "Style issues panel…").trigger()
    _settle(app)
    assert ce.companion.queue.given == "Every style issue in this chapter"
    assert not _cards(ce.companion.panel)


def _dialog_rows(win):
    dlg = win._consistency_dialog
    out = []
    for i in range(dlg.tree.topLevelItemCount()):
        head = dlg.tree.topLevelItem(i)
        for j in range(head.childCount()):
            out.append(head.child(j).text(0))
    return out


@pytest.mark.parametrize("menu", ["checks", "analyze"])
def test_consistency_card_matches_the_boxs_first_rows(app, window, menu):
    ce = _ce(window)
    btn = ce.checks_btn if menu == "checks" else ce.analyze_btn
    _action(btn.menu(), "Check consistency (names, spellings)…").trigger()
    _settle(app)
    dlg = getattr(window, "_consistency_dialog", None)
    assert _on_write(window) and (dlg is None or not dlg.isVisible())   # no box
    card = _cards(ce.companion.panel)[0]
    assert card.property("reviewSource") == "consistency"
    rows = _rows_text(card)
    card.link("full")                                                   # the old box
    _settle(app)
    box = _dialog_rows(window)
    assert window._consistency_dialog.isVisible()
    assert rows and box
    for row, line in zip(rows, box):
        assert row.startswith(line)
    go = next(i for i, r in enumerate(card.rows) if "go:" in r.acts_html)
    card.link(f"go:{go}")
    assert _selected(ce) and _selected(ce) in TEXT


def test_shift_on_check_consistency_opens_the_box_as_before(app, window, monkeypatch):
    from src.ui import review_cards
    monkeypatch.setattr(review_cards, "shift_held", lambda: True)
    ce = _ce(window)
    _action(ce.checks_btn.menu(), "Check consistency (names, spellings)…").trigger()
    _settle(app)
    assert window._consistency_dialog.isVisible()
    assert not _cards(ce.companion.panel)


def test_nothing_found_says_so_never_an_empty_card(app, window):
    from src.ui import review_cards
    ce = _ce(window)
    ce.editor.setPlainText("Fine words here.")
    review_cards.style_issues(ce)
    card = _cards(ce.companion.panel)[0]
    assert _rows_text(card) == ["No style issues in this chapter with the checks that are on."]


# ── The Results view ──────────────────────────────────────────────────

def test_the_view_is_called_results_and_counts_reviews_cards(app, window):
    from src.ui import companion_views as cv, review_cards
    assert cv.TESTS_NAME == "Results" and cv.NAMES[2] == "Results"
    ce = _ce(window)
    bar = ce.companion.panel.views.bar
    assert bar.tabText(2) == "Results" and not bar.isTabEnabled(2)
    assert "Review" in bar.tabToolTip(2)
    review_cards.style_issues(ce)
    assert bar.tabText(2) == "Results (1)" and bar.isTabEnabled(2)
    card = _cards(ce.companion.panel)[0]
    card.link("dismiss")
    assert bar.tabText(2) == "Results" and not _cards(ce.companion.panel)


def test_a_kept_report_current_for_the_chapter_comes_back_folded(app, window, model):
    model["llm"] = FakeLLM()
    ce = _ce(window)
    _analyze(ce, "characters")
    _settle(app)
    ce.save_to_model()
    window.manuscript_editor.open_chapter("c2")
    _settle(app)
    window.manuscript_editor.open_chapter("c1")
    _settle(app)
    ce = _ce(window)
    stored = [r for r in ce.companion.panel._review if r.get("stored")]
    assert [r["key"] for r in stored] == ["characters"]
    card = _cards(ce.companion.panel)[0]
    assert card.body is None and card.summary is not None           # folded
    ce.editor.setPlainText(ce.editor.toPlainText() + " One more line.")
    from src.ui import review_cards
    assert review_cards.stored(ce) == []                             # not current any more


# ── Nothing changes for a project ─────────────────────────────────────

class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 29, 9, 0, 0)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file() and "backup_" not in f.name}


def _open_review_and_save(app, path, kind_module=None):
    from src.models.project import WriterProject
    from src.ui import review_cards
    from src.ui.manuscript_editor import ChapterEditor
    q = WriterProject.load_project(str(path))
    if kind_module is not None:
        kind_module.set_current(q)
    for ch in q.manuscript.chapters[:2]:
        ed = ChapterEditor(ch, project=q)
        ed.show()
        app.processEvents()
        review_cards.style_issues(ed)
        review_cards.consistency(ed)              # no main window: the old signal
        ed.save_to_model()
        ed.close()
        _gone(app, ed)
    q.save_project(str(path))
    if kind_module is not None:
        kind_module.set_current(None)


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model_
    monkeypatch.setattr(model_, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        _open_review_and_save(app, path)                               # one open and save first
        first = _files(Path(path).parent)
        _open_review_and_save(app, path)
        assert _files(Path(path).parent) == first
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _kinds():
    from src.models import project_kind as pk
    return list(pk.ORDER)


@pytest.mark.parametrize("kind", _kinds())
def test_a_project_of_each_kind_opens_and_saves_unchanged(app, tmp_path, kind, monkeypatch):
    import src.models.project as model_
    from kind_samples import build
    from src.models import project_kind as pk
    monkeypatch.setattr(model_, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path
    _open_review_and_save(app, path, pk)
    before = _files(folder)
    _open_review_and_save(app, path, pk)
    assert _files(folder) == before


def test_the_harness_has_the_new_screen_drawn_not_counted():
    import harness_tests_tab as ht
    import screen_harness as h
    assert ht.SCREENS["companion_results"][0] == "page"
    assert "companion_results" in h.SCREENS

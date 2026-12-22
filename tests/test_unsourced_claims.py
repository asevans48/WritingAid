"""F.8: the unsourced-claim check and the claims report, for a true story;
the scan without a model, the model's claims with a fake one; a Novel
untouched."""

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from src.ai import claims_answers as ca
from src.ai import claims_report as cr
from src.data import source_links as sl
from src.data import sources_store as store
from src.models import project_kind as pk
from src.models.project import Chapter, Manuscript, WriterProject
from src.utils import claim_checks as cc
from src.utils import claim_flags as cf

TEXT = ("The city council voted 5–2 on Tuesday to sell the reservoir to a private operator.\n"
        "“We had no choice, none at all,” said Mayor Ana Ruiz.\n"
        "The sale is worth $40 million, the largest in the county's history.\n"
        "It was a grey morning on the water.\n")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    from PyQt6.QtWidgets import QFileDialog, QMessageBox          # every box answers itself
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Cancel))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: ("", "")))


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="journalism", text=TEXT, true=False):
    p = WriterProject(name="Water Rights", manuscript=Manuscript(title="Water Rights"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    for n in (1, 2):
        ch = Chapter(id=f"c{n}", number=n, title=f"Reservoir {n}",
                     folder_root=p.manuscript.folder_root)
        ch.content = text
        ch.word_count = len(text.split())
        p.manuscript.chapters.append(ch)
    pk.set_kind(p, kind)
    if true:
        pk.set_true_story(p, True)
    return p


def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    pk.set_current(p)
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter("c1")
    me.show()
    app.processEvents()
    return me


def _close(app, me):
    from PyQt6.QtCore import QEvent
    from src.ui import background
    me.close()
    me.deleteLater()
    background.wait_all(10000)
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def _select(ce, words):
    from PyQt6.QtGui import QTextCursor
    text = ce.editor.toPlainText()
    i = text.index(words)
    cur = ce.editor.textCursor()
    cur.setPosition(i)
    cur.setPosition(i + len(words), QTextCursor.MoveMode.KeepAnchor)
    ce.editor.setTextCursor(cur)
    return cur


def _claims_drawn(ce):
    """The claim flags the editor holds now, as their words."""
    hl = ce.editor.writing_highlighter
    hl.rehighlight()
    return [e.word for errs in hl._errors.values() for e in errs
            if getattr(e, "style_kind", "") == "claim"]


class FakeLLM:
    def __init__(self, reply):
        self.reply = reply
        self.prompts = []

    def generate_text(self, prompt, system="", max_tokens=0, temperature=0.0):
        self.prompts.append((prompt, system))
        return self.reply(prompt) if callable(self.reply) else self.reply


# ── The scan, without a model ──────────────────────────────────────────

@pytest.mark.parametrize("sentence, words, what", [
    ("The sale is worth $40 million, the largest in the county's history.",
     "$40 million, the largest in the county's history", ["figure", "superlative"]),
    ("Unemployment rose to 4.5 percent in the valley.", "4.5 percent", ["figure"]),
    ("Turnout reached a record 61 percent.", "a record 61 percent", ["figure", "superlative"]),
    ("The council voted 5–2 to sell.", "voted 5–2", ["figure"]),
    ("Forty percent of the wells failed.", "Forty percent", ["figure"]),
    ("Tests found 14 milligrams per litre.", "14 milligrams", ["figure"]),
    ("On March 3, 2021, the board met in secret.", "March 3, 2021", ["date"]),
    ("The U.S. Army Corps built the dam in 1962.", "in 1962", ["date"]),
    ("“The operator will set the price,” said Tom Ellery.", "“The operator will set the price,”",
     ["quote"]),
    ("According to neighbours, the house stood empty.", "According to neighbours", ["attributed"]),
    ("Studies show that children who walk do better.", "Studies show", ["attributed"]),
    ("The operator reportedly offered the mayor a seat.", "reportedly", ["attributed"]),
    ("She became the first woman to lead the county board.", "the first woman to lead",
     ["superlative"]),
    ("Councillor Dana Shaw accused the mayor of hiding the audit.", "Councillor Dana Shaw accused",
     ["allegation"]),
    ("Prosecutors say Karen Holt embezzled the money.", "Karen Holt embezzled", ["allegation"]),
])
def test_facts_figures_dates_quotes_and_allegations_are_found(sentence, words, what):
    (claim,) = cc.find(sentence)
    assert claim.text == words and claim.what == what
    assert claim.message.startswith("No source attached to this ")
    assert cc.NOT_TRUE in claim.message                      # never says it is true


@pytest.mark.parametrize("sentence", [
    "It was a grey morning on the water.",
    "This is the worst decision the council has made.",      # a judgement
    "I have written this column for twelve years.",          # the writer's own account
    "I must have driven that road a hundred times.",
    "My father put on a record and turned it up.",
    "Who decided that $40 million was a fair price?",        # a question
    "The so-called “reform” was nothing of the kind.",       # a scare quote
    "The hearing starts at 10 a.m. in Room 204.",            # a time and a room
    "Twenty years ago the valley was quiet.",                # a time, not a figure
    "## The 1962 dam",                                       # a heading
])
def test_what_is_not_a_claim_is_not_flagged(sentence):
    assert cc.find(sentence) == []


def test_one_flag_per_sentence_and_an_allegation_is_said_first():
    found = cc.find("Ruiz said the sale was worth $40 million. Councillor Shaw accused "
                    "Ruiz of lying in 2024.")
    assert len(found) == 2
    assert found[1].what == ["allegation", "date"]
    assert found[1].message.startswith("No source attached to this allegation against a "
                                       "named person and date.")
    assert "above all" in found[1].message


def test_a_source_linked_anywhere_in_the_sentence_covers_its_claims():
    para = "“We had no choice, none at all,” said Mayor Ana Ruiz. The sale is worth $40 million."
    project = _stand_in("journalism")
    assert [c.text for c in cf.claims_in(project, para, [])] == [
        "“We had no choice, none at all,”", "$40 million"]
    assert [c.text for c in cf.claims_in(project, para, ["said Mayor Ana Ruiz"])] == [
        "$40 million"]
    assert cf.claims_in(project, para, ["said Mayor Ana Ruiz", "worth $40"]) == []


def test_a_podcasts_cues_and_labels_are_not_claims():
    project = _stand_in("podcast")
    line = "[NOTE: source? the police log says 14 calls in 2024]"
    assert cf.claims_in(project, line, []) == []
    (c,) = cf.claims_in(project, "HOST: Police logged 14 calls in the first hour.", [])
    assert c.text == "14 calls"


def _stand_in(kind):
    from types import SimpleNamespace
    return SimpleNamespace(project_kind=kind, true_story=True, characters=[])


# ── The score, and how it starts ───────────────────────────────────────

def test_the_scan_meets_four_in_five_and_its_figures_match_the_scorer():
    import score_claims
    res = score_claims.score()
    assert (res["right"], res["right"] + res["wrong"]) == (cc.SCORES["right"], cc.SCORES["flags"])
    assert res["clean_rate"] == cc.SCORES["clean_per_1000"]
    assert res["meets"] == cc.meets() is True
    assert pk.CLAIMS_ON == {"claim"}
    assert cc.score_words() == "right 22 times in 24 on the marked passages"


def test_which_kinds_start_with_it_ticked(tmp_path):
    from src.data import check_switches
    from src.utils import style_checks as sc
    for kind in pk.KINDS:
        for true in (False, True):
            p = _project(tmp_path, kind, true=true)
            on = "claim" in check_switches.default_kinds(p)
            started = ("journalism", "editorial_series", "academic")    # Z.11: a paper's too
            assert on == (kind in started), (kind, true)
            assert cf.applies(p) == (kind in started or true)
    assert "claim" not in sc.DEFAULT_KINDS
    # A Novel's (and an older project's) starting ticks are exactly as before.
    old = _project(tmp_path, "novel")
    old.created_at = datetime(2026, 3, 1)
    assert check_switches.default_kinds(old) == set(sc.DEFAULT_KINDS)
    assert pk.CHECKS["novel"]["style_on"] == frozenset()


# ── The editor ─────────────────────────────────────────────────────────

def test_the_editor_draws_a_dotted_line_with_style_off_and_a_link_removes_it(app, tmp_path):
    from PyQt6.QtGui import QTextCharFormat
    from src.ui import source_links_ui as slu
    from src.utils.editor_flags import CheckMode
    p = _project(tmp_path)
    s = store.add(p, "Maria Ortiz")
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        hl = ce.editor.writing_highlighter
        assert hl._style_mode == CheckMode.OFF and "claim" in hl._style_kinds
        assert _claims_drawn(ce) == ["voted 5–2", "“We had no choice, none at all,”",
                                     "$40 million, the largest in the county's history"]
        assert hl._style_formats["claim"].underlineStyle() == \
            QTextCharFormat.UnderlineStyle.DotLine
        # Linking the quote's sentence (its attribution) sources it.
        _select(ce, "said Mayor Ana Ruiz")
        slu.link(ce, s["id"])
        assert "“We had no choice, none at all,”" not in _claims_drawn(ce)
        # Unticked: gone at once, with Style still off.
        from src.ui import style_checks_menu
        style_checks_menu._set(ce, "claim", False)
        assert _claims_drawn(ce) == []
    finally:
        _close(app, me)


def test_the_hover_card_offers_link_a_source_and_the_two_answers(app, tmp_path):
    from PyQt6.QtWidgets import QLabel, QPushButton
    from src.ui import claims_ui
    p = _project(tmp_path)
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        hl = ce.editor.writing_highlighter
        _claims_drawn(ce)
        block = ce.editor.document().findBlockByNumber(2)
        error = next(e for e in hl._errors[2] if e.style_kind == "claim")
        card = ce.editor.error_card
        card.show_for(error, block, ce.editor.mapToGlobal(ce.editor.rect().center()))
        app.processEvents()
        buttons = {b.text(): b for b in card.findChildren(QPushButton)}
        assert claims_ui.LINK in buttons and buttons[claims_ui.LINK].objectName() == "fix"
        visible = [t for t, b in buttons.items() if not b.isHidden()]
        assert {claims_ui.LINK, "Not a claim", "Common knowledge", "More ▾"} <= set(visible)
        assert not {"Ignore", "💬 Ask", "✨ Rewrite with AI"} & set(visible)   # behind More ▾
        labels = " ".join(l.text() for l in card.findChildren(QLabel))
        assert "Unsourced claim" in labels and "does not say whether it is true" in labels
        # Common knowledge: remembered for these words in this project.
        buttons["Common knowledge"].click()
        assert ca.answers(p) == {ca.key_for(error.word): "common knowledge"}
        assert error.word not in _claims_drawn(ce)
    finally:
        _close(app, me)
    # Remembered after the editor is closed and opened again.
    me = _editor(app, p)
    try:
        assert "$40 million, the largest in the county's history" not in \
            _claims_drawn(me.current_chapter_editor)
    finally:
        _close(app, me)
    # Any other flag's card is as before (the usual links kept in view).
    p2 = _project(tmp_path, "novel", text="He was very tired.\n")
    me = _editor(app, p2)
    try:
        ce = me.current_chapter_editor
        hl = ce.editor.writing_highlighter
        from src.utils.editor_flags import CheckMode
        hl.set_style_mode(CheckMode.REALTIME)
        hl.rehighlight()
        error = next(e for e in hl._errors[0] if getattr(e, "style_kind", "") == "intensifier")
        card = ce.editor.error_card
        card.show_for(error, ce.editor.document().firstBlock(),
                      ce.editor.mapToGlobal(ce.editor.rect().center()))
        texts = {b.text() for b in card.findChildren(QPushButton) if not b.isHidden()}
        assert claims_ui.LINK not in texts and "Not a claim" not in texts
        assert {"✨ Rewrite with AI", "Ignore"} <= texts and card.keep_on_card is None
    finally:
        _close(app, me)


def test_link_a_source_from_the_card_selects_the_claim_and_lists_the_sources(app, tmp_path):
    from src.ui import claims_ui, source_links_ui as slu
    p = _project(tmp_path)
    s = store.add(p, "County budget 2025", "document")
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        hl = ce.editor.writing_highlighter
        _claims_drawn(ce)
        error = next(e for e in hl._errors[2] if e.style_kind == "claim")
        card = ce.editor.error_card
        card.show_for(error, ce.editor.document().findBlockByNumber(2),
                      ce.editor.mapToGlobal(ce.editor.rect().center()))
        menu = claims_ui.link_from_card(card)
        assert ce.editor.textCursor().selectedText() == error.word
        texts = [a.text() for a in menu.actions()]
        assert texts[0] == slu.POINT_AT and "  County budget 2025" in texts and slu.NEW in texts
        next(a for a in menu.actions() if a.text() == "  County budget 2025").trigger()
        menu.close()
        (link,) = sl.links_in(p.manuscript.chapters[0])
        assert link.content == error.word and link.referenced_id == s["id"]
        assert error.word not in _claims_drawn(ce)
        # The linked words show their source by name.
        cur = ce.editor.textCursor()
        cur.setPosition(ce.editor.toPlainText().index("$40"))
        rect = ce.editor.cursorRect(cur)
        assert claims_ui.source_at(ce.editor, rect.center()) == "County budget 2025 (Document)"
        cur.setPosition(0)
        assert claims_ui.source_at(ce.editor, ce.editor.cursorRect(cur).center()) is None
    finally:
        _close(app, me)


@pytest.mark.parametrize("kind, true, shown, ticked", [
    ("journalism", False, True, True), ("editorial_series", False, True, True),
    ("podcast", False, False, False), ("podcast", True, True, False),
    ("video_series", True, True, False), ("novel", False, False, False),
    ("novel", True, True, False)])
def test_the_menu_lists_it_for_a_true_story_only(app, tmp_path, kind, true, shown, ticked):
    from src.ui import claims_ui
    me = _editor(app, _project(tmp_path, kind, true=true))
    try:
        ce = me.current_chapter_editor
        sub = next(a.menu() for a in ce.checks_menu.actions()
                   if a.menu() is not None and a.text() == "Style checks")
        sub.aboutToShow.emit()
        act = ce._style_check_actions["claim"]
        assert act.isVisible() == shown and ce._claims_heading.isVisible() == shown
        assert act.isChecked() == ticked
        if shown:
            assert act.text().startswith("Unsourced claims  (")
            assert "right 22 times in 24" in act.toolTip() and claims_ui.HEADING in \
                [a.text() for a in sub.actions() if a.isVisible()]
    finally:
        _close(app, me)


def test_the_queue_takes_claims_and_the_flag_judge_leaves_them(app, tmp_path):
    from src.ai import fix_queue, flag_judge
    assert "claim" in fix_queue.STYLE_ONLY_KINDS
    p = _project(tmp_path)
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        _claims_drawn(ce)
        found = flag_judge.collect(ce.editor.writing_highlighter, ce.editor.document())
        assert not any("$40" in i["text"] for i in found.get("style", []))
        hl = ce.editor.writing_highlighter
        issues = [(0, i) for i in hl.style_issues_for(ce.editor.document()
                                                      .findBlockByNumber(2).text())]
        (entry,) = fix_queue.style_entries(issues)
        assert entry.label == "Unsourced claims" and entry.stage == "line"
        # Not a problem on the card is remembered as an answer, too.
        assert fix_queue.dismiss(p, entry)
        assert ca.answers(p) == {entry.item.key: "not a claim"}
    finally:
        _close(app, me)


# ── The claims report ──────────────────────────────────────────────────

def _run(p, llm=None, chapter=0):
    analyzer = cr.ClaimsAnalyzer.__new__(cr.ClaimsAnalyzer)
    analyzer.project, analyzer.manuscript = p, p.manuscript
    analyzer.compact = False
    ch = p.manuscript.chapters[chapter]
    return analyzer.run(ch.content, ch.title, chapter, "", "", "", "", llm)


def _linked(p, words, source, chapter=0):
    ch = p.manuscript.chapters[chapter]
    return sl.make(ch, source, words, sl.line_of(ch.content, ch.content.index(words)))


def test_the_report_lists_every_claim_its_source_and_the_open_ones(tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "Maria Ortiz")
    _linked(p, "said Mayor Ana Ruiz", s)
    ca.answer(p, "voted 5–2", ca.NOT_A_CLAIM)
    sec = _run(p)
    n = sec.narrative
    assert n.startswith(f"_{cr.NOT_TRUE}_")
    assert "### Still open (1)" in n and "### Sourced (1)" in n and "### Answered (1)" in n
    assert "— Maria Ortiz" in n and "— Not a claim" in n
    assert "a figure and superlative, no source attached" in n
    assert sec.metrics == {"claims": 3, "sourced": 1, "open": 1, "answered": 1}
    assert sec.summary == "3 claims: 1 sourced, 1 still open, 1 answered."
    assert "[↗](" in n                                         # each quote goes to the text
    assert "analysis:claims-export:" in n and "analysis:claims-copy:" in n
    assert any("scan alone" in f for f in sec.findings)
    # The report matches the text: what is open is what the editor marks.
    from src.utils.editor_flags import state_for_project
    st = state_for_project(p)
    st._style_kinds = {"claim"}
    st._hide_intended = True
    ch = p.manuscript.chapters[0]
    marked = [i.text for para in ch.content.split("\n") for i in st.style_issues_for(para)]
    assert marked == ["$40 million, the largest in the county's history"]


def test_off_the_record_the_report_names_no_one(tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "Deep Throat")
    store.update(p, s["id"], on_record=False)
    _linked(p, "said Mayor Ana Ruiz", store.get(p, s["id"]))
    n = _run(p).narrative
    assert "Deep Throat" not in n and "— Unnamed source" in n


def test_with_a_model_claims_in_plain_sentences_are_added_and_marked_as_the_models(tmp_path):
    text = TEXT + "Nobody on the council had read the contract.\n"
    p = _project(tmp_path, text=text)
    s = store.add(p, "Maria Ortiz")
    store.update(p, s["id"], reach="maria@example.com", notes="met at the diner")
    _linked(p, "said Mayor Ana Ruiz", store.get(p, s["id"]))

    def reply(prompt):
        lines = [l for l in prompt.split("\n") if l[:2].strip().rstrip(".").isdigit()]
        n = next(l.split(".")[0] for l in lines if "Nobody on the council" in l)
        return f"{n}: no councillor read the contract"
    llm = FakeLLM(reply)
    sec = _run(p, llm)
    assert "### Claims in plain sentences: the model's reading (1)" in sec.narrative
    line = next(l for l in sec.narrative.split("\n") if "Nobody on the council" in l)
    assert line.startswith("- “Nobody on the council had read the contract.”")
    assert line.endswith("— no councillor read the contract")
    assert any(f.startswith("The model:") for f in sec.findings)
    prompt, system = llm.prompts[0]
    assert "grey morning" in prompt and "$40 million" not in prompt     # the scan's are not sent
    for private in ("Maria", "Ortiz", "maria@example.com", "diner"):
        assert private not in prompt                                   # never a source
    assert sec.calls and sec.calls[0]["label"] == "Claims in plain sentences"
    assert "does not judge" not in system and "do not judge whether it is true" in system


def test_a_model_that_fails_leaves_the_scan_whole(tmp_path):
    p = _project(tmp_path)
    sec = _run(p, FakeLLM("Error generating text: the server is down"))
    assert "### Still open (3)" in sec.narrative and "model's reading" not in sec.narrative
    assert any("could not read the plain sentences" in f for f in sec.findings)


def test_the_model_scorer_runs_with_a_fake_model():
    import score_claims
    res = score_claims.score_model(FakeLLM("NONE"))
    assert res["right"] == res["wrong"] == 0 and res["plain_marked"] >= 10
    res = score_claims.score_model(FakeLLM("1: a fact"))
    assert res["right"] + res["wrong"] > 0 and res["precision"] is not None


def test_the_claims_list_is_copied_and_exported_without_links(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    from src.ui import claims_report_ui as ui
    p = _project(tmp_path)
    secs = [_run(p, chapter=0), _run(p, chapter=1)]

    class Grader:
        project = p
        _report_tabs = {cr.KIND: (None, secs, None, None)}
    g = Grader()
    from src.ui import notify
    monkeypatch.setattr(notify, "done", lambda *a, **k: None)
    monkeypatch.setattr(notify, "empty", lambda *a, **k: None)
    assert ui.on_link(g, "claims-copy")
    text = QApplication.clipboard().text()
    assert text.startswith("# Claims: Water Rights") and cr.NOT_TRUE in text
    assert "## Reservoir 1" in text and "## Reservoir 2" in text and "Still open (3)" in text
    assert "wa-goto" not in text and "↗" not in text and "analysis:" not in text
    assert ui.export(g) == ""                                   # the save box, cancelled
    out = tmp_path / "out" / "claims.md"
    out.parent.mkdir()
    assert ui.export(g, str(out)) == str(out) and out.read_text(encoding="utf-8") == text
    assert ui.list_text(type("Empty", (), {"project": p, "_report_tabs": {}})()) == ""


def test_the_critique_offers_claims_for_a_true_story_only(app, tmp_path):
    from src.ui.grader_widget import GraderWidget
    g = GraderWidget()
    try:
        for kind, true, shown, ticked in (("journalism", False, True, True),
                                          ("podcast", False, False, False),
                                          ("podcast", True, True, False),
                                          ("novel", False, False, False)):
            g.set_project(_project(tmp_path, kind, true=true))
            assert (not g.claims_box.isHidden()) == shown, (kind, true)
            assert (cr.KIND in g.report_checkboxes) == shown
            if shown:
                assert g.claims_box.isChecked() == ticked
                assert "never says whether a claim is true" in g.claims_box.toolTip()
        # A box the writer set stays through a kind change.
        p = _project(tmp_path, "journalism")
        g.set_project(p)
        g.claims_box.setChecked(False)
        pk.set_kind(p, "editorial_series")
        from src.ui import kind_checks_ui
        kind_checks_ui.follow_reports(g)
        assert not g.claims_box.isChecked()
    finally:
        g.close()


def test_a_saved_report_is_kept_apart(tmp_path):
    from src.ai.analysis_reports import is_kept_apart, kind_for, LABELS
    assert kind_for("claims") is cr.KIND and is_kept_apart(cr.KIND)
    assert LABELS[cr.KIND] == "Claims"


# ── A Novel is unchanged ───────────────────────────────────────────────

def test_a_novel_runs_no_claim_check_and_keeps_its_cache_key(tmp_path):
    from src.utils.editor_flags import CheckMode, ErrorType, FlagState
    from src.utils.overuse import OveruseDetector
    from src.utils.spell_checker import SpellChecker
    p = _project(tmp_path, "novel")
    st = FlagState(SpellChecker(), overuse_detector=OveruseDetector(), project=p)
    st._style_mode = CheckMode.REALTIME
    st._style_kinds = set(st._style_kinds) | {"claim"}           # even ticked by a newer app
    flags = st.flags_for_text(TEXT)
    assert not [e for _p, e in flags if getattr(e, "style_kind", "") == "claim"]
    assert all(key[0] != "claim" for key in st._style_cache)
    assert all("claim" not in key[1] for key in st._style_cache if len(key) == 3)


def test_a_novel_from_before_opens_shows_and_saves_unchanged(app, monkeypatch):
    """The format-1 project on Write (the menu, a hover card) and in the
    Critique: no claims switch, no Claims box, the card as before; saves
    byte for byte and writes nothing beside it."""
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui.grader_widget import GraderWidget

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 27, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        p = WriterProject.load_project(str(path))
        p.save_project(str(path))
        p = WriterProject.load_project(str(path))
        _close(app, _editor_first(app, p))                     # opened once as before
        p.save_project(str(path))
        first = path.read_bytes()
        before = sorted(f.name for f in d.iterdir())
        chapters = sorted(Path(path).parent.glob("chapters/*/*.md"))
        texts = {f: f.read_bytes() for f in chapters}
        p = WriterProject.load_project(str(path))
        me = _editor_first(app, p)
        try:
            ce = me.current_chapter_editor
            sub = next(a.menu() for a in ce.checks_menu.actions()
                       if a.menu() is not None and a.text() == "Style checks")
            sub.aboutToShow.emit()
            assert not ce._style_check_actions["claim"].isVisible()
            assert not ce._claims_heading.isVisible()
            assert "claim" not in ce.editor.writing_highlighter._style_kinds
            assert _claims_drawn(ce) == []
        finally:
            _close(app, me)
        g = GraderWidget()
        g.set_project(p)
        assert cr.KIND not in g.report_checkboxes and g.claims_box.isHidden()
        g.close()
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in chapters} == texts
        assert sorted(f.name for f in d.iterdir()) == before
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _editor_first(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    pk.set_current(p)
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter(p.manuscript.chapters[0].id)
    me.show()
    app.processEvents()
    return me

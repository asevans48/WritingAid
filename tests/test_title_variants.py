"""G.11: title variants and fit to length.

Run:  QT_QPA_PLATFORM=offscreen venv/bin/python -m pytest -q tests/test_title_variants.py

No model is run: the model's view is tried only with a fake.
"""

from __future__ import annotations

import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

from src.ai import article_package as ap
from src.ai import media_package as mp
from src.data import article_sources, fit_length, runtime, safe_store
from src.data import submission_store as store
from src.data import title_variants as tv
from src.export import article_export as ae
from src.models import project_kind as pk
from src.models.project import Chapter, Manuscript, WriterProject

C1 = "chapter:c1"
ARTICLE = ("The council made seven mistakes before the vote on the reservoir.\n\n"
           "## The first\n\nNobody read the audit.\n\n"
           "## The second\n\nThe price was never checked.\n\n"
           "## The third\n\nResidents were not told.\n\n"
           "## The fourth\n\nThe minutes were lost.\n\n"
           "## The fifth\n\nThe vote was held at night.\n\n"
           + "The meeting went on and on. " * 20 + "\n\n"
           "Later, a lighthouse keeper spoke about the harbour.")
SCRIPT = ("## Cold open\n\nHOST: By morning a man was missing from the pier. "
          + "The night was quiet and the water was still. " * 3
          + "\n\n## The search\n\n"
          + "We walked the length of the harbour again and again in the dark. " * 40
          + "\n\n## The end\n\nHOST: That is where we stop tonight.")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import notify
    for name in ("done", "empty", "notice"):
        monkeypatch.setattr(notify, name, lambda *a, **k: None)
    import src.data.writer_contact as wc
    monkeypatch.setattr(wc, "load", lambda config=None: {"name": "Ann Writer", "phone": "",
                                                         "email": "", "address": ""})
    monkeypatch.setattr(ap, "today", lambda: "28 November 2026")
    monkeypatch.setattr("src.ui.submission_package_view.ai_available", lambda: False)
    safe_store._reset_for_tests()
    yield
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="journalism", texts=(ARTICLE, "The buyer had no staff.")):
    p = WriterProject(name="Water Rights", manuscript=Manuscript(title="Water Rights"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    for n, text in enumerate(texts, 1):
        ch = Chapter(id=f"c{n}", number=n, title=f"Reservoir {n}",
                     folder_root=p.manuscript.folder_root)
        ch.content = text
        ch.word_count = len(text.split())
        p.manuscript.chapters.append(ch)
    p.manuscript.chapters[0].planning.description = "How the reservoir was sold"
    if kind != "novel":
        pk.set_kind(p, kind)
    pk.set_current(p)
    return p


def _settle(app):
    from src.ui import background
    for _ in range(6):
        background.wait_all(10000)
        app.processEvents()


def _package(app, p, part=C1, doc=None):
    from src.ui.agent_manager_widget import AgentManagerWidget
    w = AgentManagerWidget()
    w.load_data(p.agent_contacts)
    w.set_project(p)
    w.resize(1024, 600)
    w.show()
    w.agent_list.setCurrentRow(0)
    _settle(app)
    view = w.package_view
    view.part_pick.setCurrentIndex(view.part_pick.findData(part))
    if doc:
        view.doc_pick.setCurrentIndex(view.doc_pick.findData(doc))
    _settle(app)
    return w, view


def _md(tmp_path, p, name="out", **k):
    out = tmp_path / f"{name}.md"
    k.setdefault("chapter", p.manuscript.chapters[0])
    assert ae.export(p, p.manuscript, str(out), "md",
                     sources=article_sources.public_sources(p), **k)
    return out.read_text(encoding="utf-8")


# ── The variants, their lengths, and whether the piece delivers them ────

def test_variants_are_lines_or_paragraphs_and_prompts_are_not_variants():
    text = "1. Seven mistakes\n2) The vote at night\n\n- [Another headline: …]\n• Who sold it"
    assert tv.variants(tv.HEADLINE, text) == ["Seven mistakes", "The vote at night", "Who sold it"]
    two = "How it was sold.\n\nWho bought it, and why."
    # A standfirst from before is one variant: its whole text.
    assert tv.variants(tv.STANDFIRST, two) == [two]
    assert tv.chosen(tv.STANDFIRST, two, {}) == two
    on = {"use": {"n": 1}}
    assert tv.variants(tv.STANDFIRST, two, on) == ["How it was sold.", "Who bought it, and why."]
    assert tv.chosen(tv.STANDFIRST, two, on) == "Who bought it, and why."
    # The words first, then the place, then the first.
    assert tv.chosen_index(tv.HEADLINE, text, {"use": {"text": "Who sold it", "n": 0}}) == 2
    assert tv.chosen_index(tv.HEADLINE, text, {"use": {"text": "gone", "n": 1}}) == 1
    assert tv.chosen_index(tv.HEADLINE, text, {"use": {"text": "gone", "n": 9}}) == 0
    assert tv.use_value(tv.HEADLINE, text, 2) == {"text": "Who sold it", "n": 2}


def test_each_variant_has_its_length_against_the_usual_limit():
    assert tv.length_line("video_titles", "x" * 58) == "58 of about 60 characters"
    assert tv.length_line(tv.HEADLINE, "x" * 72) == "72 of about 60 characters (12 over)"
    assert tv.length_line("video_thumbnail", "ONE TWO THREE") == "3 of about 5 words"
    assert tv.length_line(tv.STANDFIRST, "word " * 30) == "30 of about 45 words"


def test_does_the_piece_deliver_it_without_a_model(tmp_path):
    p = _project(tmp_path)
    d = tv.deliver(p, "Seven mistakes at the reservoir", ARTICLE)
    assert "mistakes" in d.opening and "reservoir" in d.opening
    assert d.count == "“Seven mistakes”: the text lists five"
    d = tv.deliver(p, "The lighthouse secret", ARTICLE)
    assert [w for w, _ in d.later] == ["lighthouse"] and d.later[0][1] == "paragraph 13"
    assert d.missing == ["secret"]
    assert d.line() == "Only later: lighthouse (paragraph 13) · Not in the text: secret"
    assert tv.promised_number("At 7 the council met") is None
    assert tv.promised_number("The 2019 vote") is None
    assert tv.deliver(p, "Five mistakes", ARTICLE).count == ""
    nothing = tv.deliver(p, "Three reasons", "No list here at all.")
    assert "nothing in the text is numbered or headed" in nothing.count


def test_a_script_is_read_as_heard_with_times(tmp_path):
    p = _project(tmp_path, "podcast", texts=(SCRIPT,))
    heard = runtime.spoken_text(p, SCRIPT)
    d = tv.deliver(p, "Missing from the pier", SCRIPT, heard=heard, timed=True,
                   made_from="script")
    assert set(d.opening) >= {"Missing", "pier"}
    d = tv.deliver(p, "Where we stop tonight", SCRIPT, heard=heard, timed=True,
                   made_from="script")
    assert [w for w, _ in d.later] == ["stop", "tonight"]
    assert d.later[0][1].startswith("at 3:")


# ── Headline and standfirst variants in the export ──────────────────────

def test_a_package_from_before_exports_as_before(tmp_path):
    """No Headline document: the part's title; a standfirst with two
    paragraphs and no mark: one variant, its whole text, as before."""
    p = _project(tmp_path)
    store.set_text(p, C1, ap.STANDFIRST, "How it was sold.\n\nWho bought it.")
    md = _md(tmp_path, p)
    assert md.startswith("# Reservoir 1\n\n*How it was sold. Who bought it.*")
    assert ap.headline(p, C1, "Reservoir 1") == "Reservoir 1"


def test_variants_save_reopen_keep_earlier_versions_and_the_export_uses_the_marked_one(tmp_path):
    p = _project(tmp_path)
    store.put_draft(p, C1, ap.HEADLINE, mp.template(ap.HEADLINE, p, C1), "template")
    assert store.text(p, C1, ap.HEADLINE).startswith("1. Reservoir 1\n2. [Another headline")
    # Unedited, it follows the title (and is not the writer's yet).
    assert ap.headline(p, C1, "Reservoir 1") == "Reservoir 1"
    store.set_text(p, C1, ap.HEADLINE, "1. Reservoir 1\n2. Seven mistakes before the vote")
    store.set_use(p, C1, ap.HEADLINE, tv.use_value(ap.HEADLINE, store.text(p, C1, ap.HEADLINE), 1))
    store.set_text(p, C1, ap.STANDFIRST, "How it was sold.")
    store.set_use(p, C1, ap.STANDFIRST, {"n": 0}, text="How it was sold.\n\nWho bought it.")
    store.set_use(p, C1, ap.STANDFIRST, tv.use_value(ap.STANDFIRST,
                                                     store.text(p, C1, ap.STANDFIRST), 1))
    safe_store._reset_for_tests()                      # reopened from the file
    entry = store.document(p, C1, ap.HEADLINE)
    assert entry["use"] == {"text": "Seven mistakes before the vote", "n": 1}
    md = _md(tmp_path, p)
    assert md.startswith("# Seven mistakes before the vote\n\n*Who bought it.*")
    assert "How it was sold" not in md
    assert p.manuscript.chapters[0].title == "Reservoir 1"     # the title is unchanged
    assert "chosen under Headline" in ap.notes(ap.PULL, p, C1)
    # A whole series keeps each part's own headline under the series'.
    series = _md(tmp_path, p, "series", chapter=None)
    assert "## Seven mistakes before the vote" in series and "# Water Rights" in series
    # Fill in again: the variants are kept in Earlier versions, and come back
    # with the mark still on the same words.
    got = store.put_draft(p, C1, ap.HEADLINE, mp.template(ap.HEADLINE, p, C1), "template")
    assert got["kept"] and ap.headline(p, C1, "Reservoir 1") == "Reservoir 1"
    versions = store.document(p, C1, ap.HEADLINE)["versions"]
    assert versions[-1]["text"] == "1. Reservoir 1\n2. Seven mistakes before the vote"
    store.restore(p, C1, ap.HEADLINE, len(versions) - 1)
    assert ap.headline(p, C1, "Reservoir 1") == "Seven mistakes before the vote"


# ── On screen ───────────────────────────────────────────────────────────

class _Tree:
    def __init__(self, p):
        self.p, self.calls = p, []

    def rename_chapter(self, scope, cid, title):
        self.calls.append((scope, cid, title))
        next(c for c in self.p.manuscript.chapters if c.id == cid).title = title
        return True


class _MW:
    def __init__(self, p):
        from types import SimpleNamespace
        self.tree = _Tree(p)
        self.manuscript_editor = SimpleNamespace(manuscript_tree=self.tree)


def test_the_article_package_shows_headline_variants_with_lengths(app, tmp_path):
    p = _project(tmp_path)
    w, view = _package(app, p)
    try:
        assert [view.doc_pick.itemText(i) for i in range(view.doc_pick.count())] == \
            ["Headline", "Standfirst", "Byline", "Date", "Pull quotes", "Pitch"]  # Z.8
        assert view.kind == ap.HEADLINE
        assert view.editor.toPlainText().startswith("1. Reservoir 1\n2. [Another headline")
        part = view.variants_part
        assert part.isVisibleTo(w)
        assert "✓ <b>1.</b> Reservoir 1" in part.variants.text()
        assert "11 of about 60 characters" in part.variants.text()
        view.editor.setPlainText("1. Reservoir 1\n2. Seven mistakes before the vote")
        part.refresh()
        html = part.variants.text()
        assert "<a href='use:1'>Use this</a>" in html
        assert "the text lists five" in html
        assert part.use(1)
        assert store.document(p, C1, ap.HEADLINE)["use"]["n"] == 1
        assert "✓ <b>2.</b> Seven mistakes" in part.variants.text()
        assert "Seven mistakes before the vote” is the one the export prints" in \
            view.status.text()
        assert _md(tmp_path, p).startswith("# Seven mistakes before the vote")
        mw = _MW(p)
        assert part.use_as_title(1, main_window=mw)
        assert mw.tree.calls == [(None, "c1", "Seven mistakes before the vote")]
        assert p.manuscript.chapters[0].title == "Seven mistakes before the vote"
        assert "Use as the title" not in view.variants_part.variants.text().split("2.</b>")[1]
    finally:
        w.close()


def test_another_standfirst_makes_paragraph_variants(app, tmp_path):
    p = _project(tmp_path)
    w, view = _package(app, p, doc=ap.STANDFIRST)
    try:
        assert view.editor.toPlainText() == "How the reservoir was sold."
        part = view.variants_part
        assert "＋ Another standfirst" in part.variants.text()
        assert part.another()
        assert "use" in store.document(p, C1, ap.STANDFIRST)
        view.editor.textCursor().insertText("Who bought the reservoir, and why it matters.")
        view.flush()
        part.refresh()
        assert part.use(1)
        md = _md(tmp_path, p)
        assert "*Who bought the reservoir, and why it matters.*" in md
        assert "How the reservoir was sold" not in md
    finally:
        w.close()


def test_video_titles_and_thumbnail_text_have_lengths_and_use_as_the_title(app, tmp_path):
    p = _project(tmp_path, "video_series", texts=(SCRIPT, "## Two\n\nHOST: Hello."))
    w, view = _package(app, p, doc="video_titles")
    try:
        html = view.variants_part.variants.text()
        assert "of about 60 characters" in html and "Use as the title" in html
        assert "you mean to use" in html
        view.doc_pick.setCurrentIndex(view.doc_pick.findData("video_thumbnail"))
        _settle(app)
        assert "of about 5 words" in view.variants_part.variants.text()
        view.doc_pick.setCurrentIndex(view.doc_pick.findData("video_description"))
        _settle(app)
        assert not view.variants_part.variants.isVisibleTo(w)     # not a variants document
    finally:
        w.close()


class _FakeLLM:
    model = "fake-critic"
    prompts: list = []

    def generate_text(self, prompt, system, **k):
        _FakeLLM.prompts.append(prompt)
        return "1. YES: the text is about the reservoir.\n2. NO: it lists five, not seven."


def test_the_models_view_is_a_note_and_is_scored(app, tmp_path, monkeypatch):
    from src.ai import task_llm
    from src.data import answer_scores
    from src.data import check_outcomes as co
    monkeypatch.setattr("src.ui.submission_package_view.ai_available", lambda: True)
    monkeypatch.setattr(task_llm, "build_critique_llm", lambda *a, **k: _FakeLLM())
    from src.data import sources_store
    sources_store.add(p := _project(tmp_path), "Jo", notes="PRIVATE-NOTE", reach="555 0134")
    w, view = _package(app, p)
    try:
        view.editor.setPlainText("1. Reservoir 1\n2. Seven mistakes before the vote")
        part = view.variants_part
        part.refresh()
        assert "Ask the model whether the article delivers each" in part.variants.text()
        assert part.ask_model()
        _settle(app)
        html = part.variants.text()
        assert "The model (fake-critic), a note: no — it lists five, not seven." in html
        assert "<a href='score:1:right'>Right</a>" in html
        assert "<a href='score:0:right'>" not in html           # a yes is not a flag
        prompt = _FakeLLM.prompts[-1]
        assert "Seven mistakes before the vote" in prompt and "PRIVATE-NOTE" not in prompt
        assert "555 0134" not in prompt
        assert part.score(1, "right")
        check = answer_scores.model_check(tv.NOTE, "fake-critic")
        assert co.outcome(p, check, "article").accepted == 1
        assert "you said right" in part.variants.text()
    finally:
        w.close()


# ── Fit to length ───────────────────────────────────────────────────────

def test_where_to_cut_lists_the_sections_and_marks_the_longest(tmp_path):
    p = _project(tmp_path, "podcast", texts=(SCRIPT,))
    assert fit_length.over(p, SCRIPT) is None                 # no target
    runtime.set_target(p, runtime.CHAPTER, None, 1)
    line = fit_length.over(p, SCRIPT)
    assert line and "over your target of up to 1 min" in line
    secs = fit_length.sections(p, SCRIPT)
    assert [s.title for s in secs] == ["Cold open", "The search", "The end"]
    assert [s.longest for s in secs] == [False, True, False]
    assert SCRIPT[secs[1].start:secs[1].end].startswith("We walked")
    assert "about" in secs[1].size(p) and "words" in secs[1].size(p)
    # Paragraphs when there are no headings; an article in words.
    a = _project(tmp_path, "journalism", texts=("One two.\n\nThree four five six seven.",))
    runtime.set_target(a, runtime.CHAPTER, None, 3)
    assert fit_length.over(a, "One two.\n\nThree four five six seven.").startswith("7 words")
    assert [s.words for s in fit_length.sections(a, "One two.\n\nThree four five six seven.")] \
        == [2, 5]
    # Under the target: nothing to offer; a Novel never.
    runtime.set_target(a, runtime.CHAPTER, None, 100)
    assert fit_length.over(a, "One two.") is None
    assert fit_length.over(_project(tmp_path, "novel", texts=("x",)), "x " * 9000) is None


class _CE:
    def __init__(self, ch, text):
        from PyQt6.QtWidgets import QPlainTextEdit
        self.chapter, self.editor = ch, QPlainTextEdit()
        self.editor.setPlainText(text)


def test_where_to_cut_opens_improve_on_the_chosen_section_and_cuts_nothing(app, tmp_path,
                                                                         monkeypatch):
    from types import SimpleNamespace
    from src.ui import analysis_menu, improve, title_variants_ui
    # No main window here: the fallback would find one an earlier test in the
    # same worker left open (found by N.2's parallel run).
    monkeypatch.setattr(analysis_menu, "main_window_of", lambda _w: None)
    p = _project(tmp_path, "podcast", texts=(SCRIPT,))
    runtime.set_target(p, runtime.CHAPTER, 1, 1)
    w, view = _package(app, p, doc="podcast_summary")
    try:
        part = view.variants_part
        assert part.fit.isVisibleTo(w) and "Where to cut ▾" in part.fit.text()
        part._link("cut")
        assert "<b>longest</b>" in part.fit.text() and "Tighten in Improve ↗" in part.fit.text()
        ch = p.manuscript.chapters[0]
        ce = _CE(ch, SCRIPT)
        me = SimpleNamespace(current_chapter_editor=ce, open_chapter=lambda cid: True)
        mw = SimpleNamespace(manuscript_editor=me)
        seen = {}

        def fake_open(host, tab, text, start, end, **k):
            seen.update(host=host, tab=tab, span=text[start:end], focus=k.get("focus", ""))
            return False                                   # the writer closed it
        monkeypatch.setattr(improve, "open", fake_open)
        assert not title_variants_ui.tighten(part, 1, main_window=mw)
        assert seen["host"] is ce and seen["tab"] == "suggestions"
        assert seen["span"].startswith("We walked") and "## The end" not in seen["span"]
        assert seen["focus"].startswith("Tighten this section")
        assert ce.editor.toPlainText() == SCRIPT and ch.content == SCRIPT
        # The text changed in Write since: refused, nothing opened.
        seen.clear()
        ce.editor.setPlainText("## Something else\n\nHOST: hello.")
        assert not title_variants_ui.tighten(part, 1, main_window=mw) and not seen
    finally:
        w.close()


# ── A Novel and a project from before are unchanged ─────────────────────

def test_a_novels_package_is_unchanged(app, tmp_path):
    from src.ai import submission_package as sp
    p = _project(tmp_path, "novel", texts=("It was a dark night.",))
    w, view = _package(app, p, part=None)
    try:
        assert [view.doc_pick.itemData(i) for i in range(view.doc_pick.count())] == \
            list(sp.DOCS)
        assert not view.variants_part.isVisibleTo(w)
        for k in sp.DOCS:
            assert "use" not in store.document(p, None, k)
    finally:
        w.close()


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()
            and "backup_" not in str(f) and "companion_state" not in str(f)
            and "critique" not in f.name}


class _Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 28, 9, 0, 0)


@pytest.mark.parametrize("kind", ["journalism", "editorial_series", "podcast", "video_series",
                                  "novel"])
def test_a_project_of_each_kind_that_never_used_it_is_unchanged(app, tmp_path, kind,
                                                                 monkeypatch):
    import src.models.project as model
    monkeypatch.setattr(model, "datetime", _Frozen)
    monkeypatch.setattr(store, "now", lambda: "2026-11-28 09:00")
    folder = tmp_path / "proj"
    folder.mkdir()
    p = _project(folder, kind)
    p.save_project(p.project_path)
    path = p.project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        w, view = _package(app, q, part=C1 if kind != "novel" else None)
        w.close()
        if ap.applies(q):
            _md(tmp_path, q, "kind")
        q.save_project(path)
        pk.set_current(None)
    round_trip()
    before = _files(folder)
    round_trip()
    after = _files(folder)
    assert after == before
    for name, data in before.items():
        assert b'"use"' not in data, name


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    monkeypatch.setattr(model, "datetime", _Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            pk.set_current(q)
            from src.ui.agent_manager_widget import AgentManagerWidget
            w = AgentManagerWidget()
            w.load_data(q.agent_contacts)
            w.set_project(q)
            w.close()
            q.save_project(str(path))
            pk.set_current(None)
            return q
        round_trip()
        first = path.read_bytes()
        chapters = {f: f.read_bytes() for f in d.rglob("*.md")}
        q = round_trip()
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in d.rglob("*.md")} == chapters
        assert not store.path_for(q).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_the_safety_check_names_the_marked_variants(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    assert cps._variants_line(p) == ""
    store.set_use(p, C1, ap.HEADLINE, {"n": 0}, text="1. A\n2. B")
    store.set_use(p, C1, ap.STANDFIRST, {"n": 0}, text="One.")
    assert cps._variants_line(p) == ("title variants: one marked to use in 2 documents "
                                     "(Headline, Standfirst)")

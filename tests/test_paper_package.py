"""Z.14: the Paper package (``src/ai/paper_package.py``,
``src/ui/paper_package_ui.py``) in Publish ▸ Publishing.

Written first; run in the test round (phase Z: built first, tested after).
Invented text; ``tmp_path``; fake models only."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
BASELINE = ROOT / "docs" / "publishing" / "fits_baseline.json"

from src.ai import media_package as mp  # noqa: E402
from src.ai import paper_package as pp  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import submission_store as store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402

INTRO = ("Ashford's reservoir fell below a third of its capacity in three of the last five "
         "summers.\n\nThe council met eleven times to discuss it.\n")
METHODS = "Weekly levels for 2019 to 2024 were read from the water board's records.\n"
RESULTS = "No measure was carried before the level recovered.\n"
ABSTRACT = " ".join(["Ashford's reservoir fell below a third of its capacity in three summers, "
                     "and the council met eleven times."] * 4)
MAIN = store.scope_key(None)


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


def _project(tmp_path, kind="academic", forms=True):
    from src.data import part_forms
    p = WriterProject(name="Reservoir Study", manuscript=Manuscript(title="Reservoir Study"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    p.manuscript.chapters = [
        Chapter(id="c1", number=1, title="Introduction", content=INTRO),
        Chapter(id="c2", number=2, title="Methods", content=METHODS),
        Chapter(id="c3", number=3, title="Results", content=RESULTS)]
    p.save_project(p.project_path)
    pk.set_kind(p, kind)
    if forms and kind == "academic":
        for cid, key in (("c1", "introduction"), ("c2", "methods"), ("c3", "results")):
            part_forms.set_form(p, cid, key)
    return p


class Fake:
    model = "fake-model"

    def __init__(self, reply=ABSTRACT):
        self.reply = reply
        self.prompts, self.systems = [], []

    def generate_text(self, prompt, system=None, **_kw):
        self.prompts.append(prompt)
        self.systems.append(system or "")
        return self.reply


# ── Which kinds ─────────────────────────────────────────────────────────

def test_the_package_is_a_papers_and_no_other_kinds(tmp_path):
    p = _project(tmp_path)
    assert mp.package_kind(p) == "academic" and mp.name(p) == "Paper package"
    assert mp.docs(p) == pp.DOCS
    assert [mp.label(d) for d in mp.docs(p)] == ["Title", "Authors", "Abstract", "Keywords",
                                                 "Acknowledgements"]
    assert mp.parts(p) == [(MAIN, "Reservoir Study")]            # the paper, never a section


@pytest.mark.parametrize("kind, docs", [
    ("journalism", ("article_standfirst", "article_byline", "article_date",
                    "article_pull_quotes")),
    ("editorial_series", ("article_standfirst", "article_byline", "article_date",
                          "article_pull_quotes")),
    ("video_series", None), ("podcast", None), ("novel", ())])
def test_the_other_kinds_packages_are_the_same_documents_as_before(tmp_path, kind, docs):
    p = _project(tmp_path, kind)
    got = mp.docs(p)
    if docs is not None:
        assert got == docs
    assert not set(got) & set(pp.DOCS)
    assert mp.name(p) != pp.NAME


# ── The documents, with no model ───────────────────────────────────────

def test_each_document_is_filled_in_and_reading_writes_nothing(tmp_path):
    p = _project(tmp_path)
    before = sorted(x.name for x in tmp_path.iterdir())
    assert mp.template(pp.TITLE, p, MAIN) == "Reservoir Study"
    abstract = mp.template(pp.ABSTRACT, p, MAIN)
    assert "[Length: 150 to 250 words" in abstract
    assert "[What is known: from your Introduction]" in abstract
    assert "[What was done: from your Methods]" in abstract
    assert "[What was found: from your Results]" in abstract
    assert "[What it means]" in abstract                          # no discussion section
    for doc in pp.DOCS:
        pp.value(p, MAIN, doc)
    assert sorted(x.name for x in tmp_path.iterdir()) == before
    assert pp.value(p, MAIN, pp.ABSTRACT) == ""                   # prompts are left out
    assert pp.keywords(p, MAIN) == [] and pp.authors(p, MAIN) == []


def test_the_title_follows_the_papers_name_until_changed(tmp_path):
    p = _project(tmp_path)
    store.put_draft(p, MAIN, pp.TITLE, mp.template(pp.TITLE, p, MAIN), "template")
    p.manuscript.title = "Reservoirs and Councils"
    assert pp.value(p, MAIN, pp.TITLE) == "Reservoirs and Councils"
    store.set_text(p, MAIN, pp.TITLE, "Water, Votes and Waiting")
    p.manuscript.title = "Something else"
    assert pp.value(p, MAIN, pp.TITLE) == "Water, Votes and Waiting"


def test_keywords_and_authors_are_read_as_typed(tmp_path):
    p = _project(tmp_path)
    store.set_text(p, MAIN, pp.KEYWORDS, "reservoirs, drought; local government,\nreservoirs")
    store.set_text(p, MAIN, pp.AUTHORS, "Ann Writer, Ashford University\n\nB. Other, Elsewhere")
    assert pp.keywords(p, MAIN) == ["reservoirs", "drought", "local government"]
    assert pp.authors(p, MAIN) == ["Ann Writer, Ashford University", "B. Other, Elsewhere"]


@pytest.mark.parametrize("line, want", [
    ("[Length: 150 to 250 words. Change the figures]", (150, 250)),
    ("Length: 100 to 200 words", (100, 200)),
    ("[Length: 300–200 words]", (200, 300)),
    ("no line", (150, 250))])
def test_the_length_line_is_the_writers_to_change(line, want):
    assert pp.limits(line + "\n\nText.") == want


# ── Drafted with a (fake) model ────────────────────────────────────────

def test_draft_fills_the_abstract_under_the_length_line(tmp_path):
    p = _project(tmp_path)
    store.set_text(p, MAIN, pp.ABSTRACT, "[Length: 60 to 120 words]\n\n[What is known]")
    fake = Fake()
    got = pp.draft(fake, pp.ABSTRACT, p, MAIN)
    assert got["text"].startswith("[Length: 60 to 120 words]\n\n")
    assert got["text"].endswith(ABSTRACT)
    assert "room" not in got                                    # 64 words, all in the paper
    assert "60 to 120 words" in fake.prompts[0]
    assert fake.prompts[0].rstrip().endswith("no heading, no notes, no citations.")
    assert "SECTION: Introduction" in fake.prompts[0]


def test_a_figure_the_paper_does_not_hold_is_listed(tmp_path):
    p = _project(tmp_path)
    reply = ABSTRACT + " Levels fell 97 percent in Oslo."
    got = pp.draft(Fake(reply), pp.ABSTRACT, p, MAIN)
    assert got["room"].startswith(pp.NOT_IN + ":")
    assert "97 percent" in got["room"] and "Oslo" in got["room"]
    assert got["room"].count("97 percent") == 1


@pytest.mark.parametrize("doc", [pp.TITLE, pp.AUTHORS, pp.KEYWORDS, pp.ACKS])
def test_only_the_abstract_is_ever_drafted(tmp_path, doc):
    p = _project(tmp_path)
    assert not mp.drafts_with_model(doc)
    with pytest.raises(RuntimeError):
        mp.draft(Fake(), doc, p, MAIN)
    assert mp.drafts_with_model(pp.ABSTRACT)


def test_a_short_reply_changes_nothing(tmp_path):
    p = _project(tmp_path)
    with pytest.raises(RuntimeError):
        pp.draft(Fake("Too short."), pp.ABSTRACT, p, MAIN)
    assert store.text(p, MAIN, pp.ABSTRACT) == ""


def test_private_details_never_reach_the_request(tmp_path):
    from src.data import sources_store
    p = _project(tmp_path)
    sources_store.add(p, "Jo Marsh", notes="PRIVATE-NOTE", reach="jo@x.test", on_record=False)
    p.manuscript.chapters[0].content += "\nJo Marsh said the gauge was wrong.\n"
    fake = Fake()
    pp.draft(fake, pp.ABSTRACT, p, MAIN)
    sent = "\n".join(fake.prompts + fake.systems)
    for secret in ("PRIVATE-NOTE", "jo@x.test", "Jo Marsh"):
        assert secret not in sent


def test_the_request_is_in_the_sweep_and_nothing_is_added_to_the_baseline():
    from tests.fits import tasks
    assert "paper package: abstract" in tasks.TASKS
    assert json.loads(BASELINE.read_text(encoding="utf-8")) == {}


def test_the_request_fits_the_smallest_window(tmp_path):
    from src.ai import context_budget
    p = _project(tmp_path)
    p.manuscript.chapters[0].content = ("A long first paragraph. " * 3000) + "\n\nThe end.\n"

    class Small(Fake):
        context_tokens = 4096
    llm = Small()
    asked = pp.request(llm, p, MAIN)
    used = context_budget.count_messages(llm, asked["prompt"], asked["system"], None)
    assert used <= context_budget.room(llm, pp.reply_tokens(asked["high"]))
    assert asked["prompt"].rstrip().endswith("no heading, no notes, no citations.")


# ── Z.19: the house rules on the abstract, its own switch ────────────────

SWITCHES = ("rules_headlines", "rules_pitch", "rules_abstract")


def _switches(monkeypatch, on=()):
    from src.ai import prompt_mends as pm
    monkeypatch.setattr(pm, "OFF", (set(pm.OFF) | set(SWITCHES)) - set(on))


def test_with_its_switch_off_the_abstracts_request_is_letter_for_letter_as_before(
        tmp_path, monkeypatch):
    """The other two switches on: a call line naming the wrong one would
    carry the house rules here."""
    p = _project(tmp_path)
    _switches(monkeypatch)
    before = Fake()
    pp.draft(before, pp.ABSTRACT, p, MAIN)
    _switches(monkeypatch, on=("rules_headlines", "rules_pitch"))
    after = Fake()
    pp.draft(after, pp.ABSTRACT, p, MAIN)
    assert before.systems[0] == after.systems[0] == pp.SYSTEM
    assert before.prompts == after.prompts


def test_with_its_switch_on_the_house_rules_come_once_after_the_instructions(tmp_path,
                                                                            monkeypatch):
    from src.ai import prompt_standard
    p = _project(tmp_path)
    _switches(monkeypatch, on=("rules_abstract",))
    fake = Fake()
    got = pp.draft(fake, pp.ABSTRACT, p, MAIN)
    system, prompt = fake.systems[0], fake.prompts[0]
    assert (system + prompt).count(prompt_standard.HEAD) == 1
    assert system.startswith(pp.SYSTEM)
    assert prompt.rstrip().endswith("no heading, no notes, no citations.")
    _switches(monkeypatch)
    off = pp.draft(Fake(), pp.ABSTRACT, p, MAIN)
    assert got["text"] == off["text"] and got.get("room") == off.get("room")


@pytest.mark.parametrize("on", [False, True])
def test_the_planted_private_values_are_not_in_the_abstracts_request(tmp_path, monkeypatch,
                                                                      on):
    from src.data import sources_store
    p = _project(tmp_path)
    sources_store.add(p, "Jo Marsh", notes="PRIVATE-NOTE", reach="jo@x.test", on_record=False)
    p.manuscript.chapters[0].content += "\nJo Marsh said the gauge was wrong.\n"
    _switches(monkeypatch, on=SWITCHES if on else ())
    fake = Fake()
    pp.draft(fake, pp.ABSTRACT, p, MAIN)
    sent = "\n".join(fake.prompts + fake.systems)
    for secret in ("PRIVATE-NOTE", "jo@x.test", "Jo Marsh"):
        assert secret not in sent


def test_the_house_rules_say_no_novels_words_to_a_paper(tmp_path, monkeypatch):
    from src.ai import prompt_standard
    p = _project(tmp_path)
    _switches(monkeypatch, on=("rules_abstract",))
    fake = Fake()
    pp.draft(fake, pp.ABSTRACT, p, MAIN)
    rules = fake.systems[0].split(prompt_standard.HEAD, 1)[1].lower()
    for word in ("chapter", "novel", "manuscript", "book"):
        assert word not in rules, word


# ── On screen ───────────────────────────────────────────────────────────

def _settle(app):
    from src.ui import background
    for _ in range(6):
        background.wait_all(10000)
        app.processEvents()


def test_the_publishing_tab_shows_the_paper_package(tmp_path, app, monkeypatch):
    from src.ui import submission_package_view as spv
    from src.ui.agent_manager_widget import AgentManagerWidget
    monkeypatch.setattr(spv, "ai_available", lambda: False)
    p = _project(tmp_path)
    w = AgentManagerWidget()
    w.load_data(p.agent_contacts)
    w.set_project(p)
    w.resize(1024, 600)
    w.show()
    try:
        assert w.agent_list.item(0).text() == "📦 Paper package"
        w.agent_list.setCurrentRow(0)
        _settle(app)
        view = w.package_view
        assert view.title_label.text() == "Paper package"
        assert [view.doc_pick.itemText(i) for i in range(view.doc_pick.count())] == \
            ["Title", "Authors", "Abstract", "Keywords", "Acknowledgements"]
        assert view.scope == MAIN
        assert view.editor.toPlainText() == "Reservoir Study"
        view.doc_pick.setCurrentIndex(view.doc_pick.findData(pp.ABSTRACT))
        _settle(app)
        assert "[What is known: from your Introduction]" in view.editor.toPlainText()
        assert view.draft_btn.text() == "✍ Fill in from the text"
        assert "Abstract:" in view.status.text()
        assert view.sizeHint().width() <= 1024
    finally:
        w.close()


def test_a_typed_abstract_is_never_replaced_without_asking(tmp_path, app, monkeypatch):
    from src.ui import paper_package_ui as ppu
    from src.ui import submission_package_view as spv
    monkeypatch.setattr(spv, "ai_available", lambda: False)
    p = _project(tmp_path)
    view = spv.PackageView()
    try:
        view.set_project(p)
        _settle(app)
        view.show_document(pp.ABSTRACT)
        _settle(app)
        view.editor.setPlainText("My own abstract, typed word for word.")
        view.flush()
        asked = []
        monkeypatch.setattr(ppu, "_ask", lambda v, q: asked.append(q) or False)
        view.draft(use_model=False)
        _settle(app)
        assert asked == [ppu.QUESTION]
        assert store.text(p, MAIN, pp.ABSTRACT) == "My own abstract, typed word for word."
        monkeypatch.setattr(ppu, "_ask", lambda v, q: True)
        view.draft(use_model=False)
        _settle(app)
        entry = store.document(p, MAIN, pp.ABSTRACT)
        assert "[What is known" in entry["text"]
        assert any(v.get("text") == "My own abstract, typed word for word."
                   for v in entry["versions"])                    # kept, as every draft keeps
    finally:
        view.close()


def test_drafting_with_a_fake_model_lands_with_not_in_the_paper(tmp_path, app, monkeypatch):
    from src.ai import word_suggest
    from src.ui import submission_package_view as spv
    monkeypatch.setattr(spv, "ai_available", lambda: True)
    monkeypatch.setattr(word_suggest, "get_llm", lambda: Fake(ABSTRACT + " It cost $4m."))
    p = _project(tmp_path)
    view = spv.PackageView()
    try:
        view.set_project(p)
        _settle(app)
        view.show_document(pp.ABSTRACT)
        _settle(app)
        view.draft(use_model=True)
        _settle(app)
        assert view.editor.toPlainText().endswith("It cost $4m.")
        assert pp.NOT_IN in view.status.text() and "$4m" in view.status.text()
    finally:
        view.close()

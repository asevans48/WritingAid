"""Z.11: the sixth kind, Academic writing (``project_kind`` and every list of
kinds; ``scripts/kind_samples.py``'s paper).

Written first; run in the test round (phase Z: built first, tested after).
Invented text; samples and copies of the projects saved before phases J and
Z; ``tmp_path``; no model.

The older code's round trip (step 6, danger 12) is run when the code from
the commit the branch was made at is unpacked into a folder named by
``WRITINGAID_CODE_BEFORE_Z`` (``git archive 863faac | tar -x -C <folder>``,
which reads git and changes nothing); without it the test is skipped and
says why."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import kind_samples as ks  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402

BEFORE_Z = ROOT / "tests" / "fixtures" / "before_phase_z"
BEFORE_J = ROOT / "tests" / "fixtures" / "before_phase_j"
FROM_BEFORE = [(BEFORE_J, "hybrid"), (BEFORE_J, "novel_novellas"), (BEFORE_J, "novel_plain"),
               (BEFORE_J, "podcast"), (BEFORE_Z, "journalism"), (BEFORE_Z, "editorial_series")]
OTHERS = ("novel", "video_series", "podcast", "editorial_series", "journalism")
LINE = ("This project is academic writing. Each 'chapter' below is one section of a paper. "
        "It is nonfiction: it argues from evidence and cites its sources.")
NEVER = re.compile(r"\b(chapters?|novellas?|manuscripts?|books?|articles?)\b", re.I)


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="academic"):
    p = WriterProject(name="Reservoir Study", manuscript=Manuscript(title="Reservoir Study"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, title=f"Part {i}", content=ks.PAPER)
                             for i in (1, 2)]
    pk.set_kind(p, kind)
    return p


# ── The kind's row ─────────────────────────────────────────────────────

def test_the_kinds_row_words_and_place():
    assert pk.ORDER[-1] == "academic" and pk.ORDER[:-1] == OTHERS
    assert "academic" in pk.ALWAYS_TRUE and not pk.offers_true_story("academic")
    assert pk.label("academic") == "Academic writing"
    assert pk.about("academic") == ("Papers, essays and theses in sections, counted in "
                                    "words, with references.")
    want = {"chapter": ("Section", "Sections"), "novella": ("Paper", "Papers"),
            "main manuscript": ("Main paper", "Main papers"),
            "manuscript": ("Paper", "Papers"), "book": ("Collection", "Collections"),
            "section": ("Subsection", "Subsections"), "length": ("words", "words"),
            "source": ("Reference", "References")}
    for key, words in want.items():
        assert pk.default_words("academic", key) == words, key


def test_the_word_source_is_source_for_every_other_kind_as_today():
    for kind in OTHERS:
        assert pk.default_words(kind, "source") == ("Source", "Sources"), kind


def test_say_puts_the_papers_words_in(tmp_path):
    p = _project(tmp_path)
    said = pk.say(p, "Open the next chapter of the manuscript or the book.")
    assert not NEVER.search(said), said
    assert "section" in said and "paper" in said


def test_the_other_kinds_rows_are_as_before():
    """The five kinds' words, checks and lines, as they were before Z.11."""
    assert pk.KINDS["journalism"]["words"]["chapter"] == ("Article", "Articles")
    assert pk.KINDS["editorial_series"]["words"]["chapter"] == ("Part", "Parts")
    assert pk.CHECKS["journalism"] is pk.CHECKS["editorial_series"]
    assert "passive" not in pk.CHECKS["journalism"]["style"]
    assert "passive" not in pk.CHECKS["journalism"]["readiness"]
    assert "novel" not in pk.PROMPT_LINES
    for kind in OTHERS:
        assert "academic" not in pk.PROMPT_LINES.get(kind, "")


# ── Its checks and its line ────────────────────────────────────────────

def test_its_checks_start_as_step_3_says(tmp_path):
    from src.data import check_switches, kind_checks
    p = _project(tmp_path)
    off = kind_checks.readiness_off(p)
    assert off == set(pk.CHECKS["journalism"]["readiness"]) | {"passive"}
    kinds, _on = check_switches.resolve(p)
    assert "claim" in kinds                                  # the claims check starts on
    assert "passive" not in kinds and "sensory" not in kinds
    assert not pk.genre_figures("academic")
    assert kind_checks.stored_off(p) is None                 # nothing written to start


def test_its_line_is_in_a_prompt_for_an_academic_part_and_in_no_other_kinds(tmp_path):
    assert pk.prompt_line(_project(tmp_path)) == LINE
    for kind in OTHERS:
        assert LINE not in pk.prompt_line(_project(tmp_path, kind))


def test_its_lists_of_kinds():
    """Step 4: each list of kinds and what the kind was given there."""
    from src.ai import article_package, format_voice, hook_report, media_package, prose_snapshot
    from src.data import check_outcomes, series_status
    from src.export import script_export
    assert format_voice.family_of("academic") == format_voice.ARTICLE      # Z (l)
    assert check_outcomes.FAMILY["academic"] == check_outcomes.ARTICLE
    assert script_export.FOR_KIND["academic"] == script_export.PAPER      # Z.14: its own
    assert "academic" not in article_package.KINDS                        # not the article's
    assert media_package.NAMES["academic"] == "Paper package"             # Z.14: its own
    assert "academic" not in hook_report.ARTICLE_KINDS                    # no Lede & Kicker
    assert "academic" not in prose_snapshot.ARTICLE_KINDS
    assert "academic" not in series_status.FILED_KINDS                    # "recorded" stays


def test_the_preview_shows_a_paper_as_an_article(tmp_path):
    from src.export import preview_kinds, preview_pages
    looks = [x.key for x in preview_pages.looks(_project(tmp_path), None)]
    assert looks == [preview_kinds.PAPER, preview_kinds.ARTICLE, preview_pages.PRINT]   # Z.17: Paper first


def test_the_forms_a_paper_offers(tmp_path):
    from src.data import part_forms
    keys = [f.key for f in part_forms.forms_for("academic")]
    assert keys == ["essay", "introduction", "literature", "methods", "results",
                    "discussion", "conclusion"]
    assert part_forms.offers(_project(tmp_path))


def test_the_checks_row_reads_as_academic_writing_starts(tmp_path):
    from src.ui import kind_checks_row
    assert kind_checks_row.summary(_project(tmp_path)).endswith(", as Academic writing starts")


# ── Sources, links and claims, as in an article ────────────────────────

def test_sources_links_and_claims_work_in_an_academic_part(tmp_path):
    from src.data import source_links as sl
    from src.data import sources_store as store
    from src.utils import claim_flags
    p = ks.build("academic", tmp_path / "paper")
    assert sl.applies(p) and claim_flags.applies(p) and pk.true_story(p)
    names = [s["name"] for s in store.sources(p)]
    assert names == [name for name, _where in ks.REFERENCES]
    links = [a for a in p.manuscript.chapters[0].annotations if sl.is_link(a)]
    assert len(links) == 1 and links[0].content.startswith("Weekly levels")

    class Rules:
        project = p
    assert claim_flags.split(Rules, {"claim", "passive"}) == ({"passive"}, True)


def test_the_sample_is_a_paper_with_its_forms(tmp_path):
    from src.data import part_forms
    p = ks.build("academic", tmp_path / "paper")
    again = WriterProject.load_project(p.project_path)
    assert pk.kind_of(again) == "academic"
    assert [ch.title for ch in again.manuscript.chapters] == list(ks.TITLES)
    for cid, form in ks.SAMPLE_FORMS["academic"].items():
        ch = next(c for c in again.manuscript.chapters if c.id == cid)
        assert part_forms.form_of(again, ch).key == form
    assert "## Data and approach" in again.manuscript.chapters[0].content
    assert [sp.name for sp in again.subprojects] == ["The Fall"]


# ── Changing kind keeps everything ─────────────────────────────────────

def test_journalism_to_academic_and_back_keeps_sources_links_and_forms(tmp_path):
    from src.data import part_forms
    from src.data import source_links as sl
    from src.data import sources_store as store
    p = ks.build("journalism", tmp_path / "news")
    path = p.project_path
    folder = Path(path).parent
    sources = store.load(p)
    links = [(a.id, a.content) for a in p.manuscript.chapters[0].annotations if sl.is_link(a)]
    forms = part_forms.stored_forms(p)
    assert forms and sources and links
    for kind in ("academic", "journalism"):
        p = WriterProject.load_project(path)
        pk.set_kind(p, kind)
        p.save_project(path)
        pk.forget()
        p = WriterProject.load_project(path)
        assert pk.kind_of(p) == kind
        assert store.load(p) == sources
        assert [(a.id, a.content) for a in p.manuscript.chapters[0].annotations
                if sl.is_link(a)] == links
        assert part_forms.stored_forms(p) == forms
    c1 = p.manuscript.chapters[0]
    assert part_forms.form_of(p, c1).key == "news"
    assert (folder / f"{Path(path).stem}.sources.json").exists()


# ── The choosers ───────────────────────────────────────────────────────

def test_the_new_project_box_and_the_kind_row_list_it_last(app, tmp_path):
    from src.ui.new_project_box import NewProjectBox
    from src.ui.project_kind_row import KindRow
    box = NewProjectBox()
    try:
        c = box.kind_combo
        assert c.itemText(c.count() - 1) == "Academic writing"
        assert c.itemData(c.count() - 1) == "academic"
        c.setCurrentIndex(c.count() - 1)
        assert box.about.text() == pk.about("academic")
    finally:
        box.deleteLater()
    row = KindRow()
    try:
        row.set_project(_project(tmp_path, "journalism"))
        c = row.kind_combo
        assert c.itemText(c.count() - 1) == "Academic writing"
    finally:
        row.deleteLater()


def test_a_new_subprojects_box_lists_it_last(app, tmp_path):
    from src.ui import manuscript_kind_ui as mku
    p = _project(tmp_path, "novel")
    p.save_project(p.project_path)
    box = mku.NameAndKind(None, "New Novella", "Name it.", "Novella 2", p)
    try:
        c = box.kind_combo
        assert c.itemText(c.count() - 1) == "Academic writing" and c.count() == len(pk.ORDER)
    finally:
        box.deleteLater()


# ── What was there before ──────────────────────────────────────────────

@pytest.mark.parametrize("root, name", FROM_BEFORE)
def test_the_six_from_before_keep_their_kind_and_save_byte_for_byte(tmp_path, root, name):
    shutil.copytree(root / name, tmp_path / name)
    path = next((tmp_path / name).glob("*.writerproj"))
    folder = path.parent

    def files():
        return {f.relative_to(folder): f.read_bytes() for f in folder.rglob("*")
                if f.is_file() and not f.name.endswith(".writerproj")}

    def project_file():
        return re.sub(rb'(?m)^  "updated_at": "[^"]*",?\n', b"", path.read_bytes())

    kind = json.loads(path.read_text(encoding="utf-8")).get(pk.KIND_KEY) or "novel"
    p = WriterProject.load_project(str(path))
    assert pk.kind_of(p, pk.PROJECT) == kind != "academic"
    p.save_project(str(path))
    settled, side = project_file(), files()
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    assert project_file() == settled and files() == side


# ── An older copy of the app (step 6, danger 12) ───────────────────────

OLD = os.environ.get("WRITINGAID_CODE_BEFORE_Z", "")
ROUND_TRIP = r'''
import sys, json
sys.path.insert(0, sys.argv[1])
from src.models.project import WriterProject
from src.models import project_kind as pk
p = WriterProject.load_project(sys.argv[2])
print(json.dumps({"read_as": pk.kind_of(p)}))
p.save_project(sys.argv[2])
'''


@pytest.mark.skipif(not (OLD and (Path(OLD) / "src" / "models" / "project_kind.py").exists()),
                    reason="the code from before phase Z is not unpacked "
                           "(set WRITINGAID_CODE_BEFORE_Z to the folder git archive made)")
def test_an_older_copy_of_the_app_opens_saves_and_loses_nothing(tmp_path):
    from src.data import part_forms
    from src.data import sources_store as store
    p = ks.build("academic", tmp_path / "paper")
    path = p.project_path
    sources, forms = store.load(p), part_forms.stored_forms(p)
    env = dict(os.environ, HOME=str(tmp_path / "home"), QT_QPA_PLATFORM="offscreen")
    (tmp_path / "home").mkdir()
    got = subprocess.run([sys.executable, "-c", ROUND_TRIP, OLD, path], cwd=OLD, env=env,
                         capture_output=True, text=True, timeout=300)
    assert got.returncode == 0, got.stderr
    assert '"read_as": "novel"' in got.stdout              # the older code: a Novel
    pk.forget()
    safe_store._reset_for_tests()
    again = WriterProject.load_project(path)
    assert pk.kind_of(again) == "academic"
    assert store.load(again) == sources
    assert part_forms.stored_forms(again) == forms

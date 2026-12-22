"""Z.12: a source's details as a reference (``src/data/references.py``),
what is public, the page's ▸ Details, and an older copy of the app.

Written first; run in the test round (phase Z: built first, tested after).
Invented references only; ``tmp_path``; no model."""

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

from src.data import references as refs  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import sources_store as store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402

BEFORE_Z = ROOT / "tests" / "fixtures" / "before_phase_z"
BEFORE_J = ROOT / "tests" / "fixtures" / "before_phase_j"
FROM_BEFORE = [(BEFORE_J, "hybrid"), (BEFORE_J, "novel_novellas"), (BEFORE_J, "novel_plain"),
               (BEFORE_J, "podcast"), (BEFORE_Z, "journalism"), (BEFORE_Z, "editorial_series")]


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


def _project(tmp_path, kind="academic"):
    p = WriterProject(name="Reservoir Study", manuscript=Manuscript(title="Reservoir Study"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Part 1", content="Invented.")]
    p.save_project(p.project_path)
    pk.set_kind(p, kind)
    return p


def _raw(p):
    return json.loads(store.path_for(p).read_text(encoding="utf-8"))


# ── Stored ─────────────────────────────────────────────────────────────

def test_a_source_with_no_details_is_saved_exactly_as_before(tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "Maria Ortiz", about="Clerk")
    assert set(_raw(p)["sources"][0]) == {"id", "name", "type", "about", "date", "reach",
                                          "on_record", "notes", "added", "changed"}
    assert refs.details(s) == {} and not refs.is_reference(s)


def test_details_are_set_read_back_and_an_emptied_one_is_removed(tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "", kind="article")
    assert refs.set_details(p, s["id"], authors="Shaw, Rosa\n{Ashford Water Board}",
                            year="2025", title="Reservoir levels", pages="44–61")
    got = refs.details(store.get(p, s["id"]))
    assert got["authors"] == [{"family": "Shaw", "given": "Rosa"},
                              {"literal": "Ashford Water Board"}]
    assert got["year"] == "2025" and got["pages"] == "44–61"
    assert refs.set_details(p, s["id"], pages="")
    assert "pages" not in _raw(p)["sources"][0]
    assert not refs.set_details(p, s["id"], year="2025")          # nothing changed: no write


def test_the_six_kinds_of_a_reference_follow_the_four_there_before():
    assert store.TYPES[:4] == ("person", "document", "link", "recording")
    assert store.TYPES[4:] == ("article", "book", "chapter", "report", "thesis", "web")
    assert "chapter" not in store.TYPE_WORDS["chapter"].lower()     # "Book section"


def test_format_version_stays_one(tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "x", kind="book")
    refs.set_details(p, s["id"], title="An invented book")
    assert _raw(p)["format_version"] == 1


# ── short ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("authors, year, title, want", [
    ([{"family": "Shaw", "given": "Rosa"}], "2025", "", "Shaw, 2025"),
    ([{"family": "Shaw"}, {"family": "Okafor"}], "2025", "", "Shaw & Okafor, 2025"),
    ([{"family": "Shaw"}, {"family": "Okafor"}, {"family": "Lund"}], "2024", "",
     "Shaw et al., 2024"),
    ([{"literal": "Ashford Water Board"}], "2024", "", "Ashford Water Board, 2024"),
    ([], "2023", "Councils and drought in invented towns", "Councils and drought, 2023"),
    ([{"family": "Shaw"}], "", "", "Shaw, n.d."),
])
def test_short(authors, year, title, want):
    s = {"id": "s1", "type": "article", "name": "x", "authors": authors, "year": year,
         "title": title}
    assert refs.short(s) == want


def test_two_the_same_get_a_and_b_worked_out_each_time():
    a = {"id": "a", "type": "article", "authors": [{"family": "Shaw"}], "year": "2025"}
    b = {"id": "b", "type": "report", "authors": [{"family": "Shaw"}], "year": "2025"}
    c = {"id": "c", "type": "report", "authors": [{"family": "Lund"}], "year": "2025"}
    assert refs.short_all([a, b, c]) == {"a": "Shaw, 2025a", "b": "Shaw, 2025b",
                                         "c": "Lund, 2025"}
    assert "short" not in a


def test_a_name_is_offered_from_authors_year_and_title():
    assert refs.offered_name({"authors": [{"family": "Shaw"}], "year": "2025",
                              "title": "Reservoir levels and council votes"}) == \
        "Shaw 2025, Reservoir levels and council votes"


# ── Public, private ────────────────────────────────────────────────────

def test_public_gives_the_details_and_never_reach_notes_or_extra(tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "Shaw 2025", kind="article", reach="rosa@invented.example",
                  notes="PLANTED-NOTE")
    refs.set_details(p, s["id"], year="2025", doi="10.5555/invented.1",
                     extra={"annote": "PLANTED-ANNOTE", "file": "/Users/x/shaw.pdf"})
    pub = store.public(store.get(p, s["id"]))
    assert pub["details"]["doi"] == "10.5555/invented.1" and pub["details"]["year"] == "2025"
    text = json.dumps(pub)
    for planted in ("rosa@invented", "PLANTED-NOTE", "PLANTED-ANNOTE", "shaw.pdf", "bib_key"):
        assert planted not in text


def test_an_off_the_record_sources_address_is_not_public(tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "Unpublished memo", kind="report", on_record=False)
    refs.set_details(p, s["id"], url="https://invented.example/memo", doi="10.5555/x",
                     title="Memo")
    d = store.public(store.get(p, s["id"]))["details"]
    assert "url" not in d and "doi" not in d and d["title"] == "Memo"


def test_a_persons_source_is_public_as_before(tmp_path):
    p = _project(tmp_path, "journalism")
    s = store.add(p, "Maria Ortiz", about="Clerk")
    assert set(store.public(s)) <= {"name", "type", "about", "date", "address"}


def test_a_references_notes_from_a_file_are_private_values(tmp_path):
    from src.data import private_terms
    p = _project(tmp_path)
    s = store.add(p, "x", kind="article")
    refs.set_details(p, s["id"], title="T", extra={"annote": "planted annote of mine",
                                                   "month": "March"})
    terms = private_terms.terms(p)
    assert "planted annote of mine" in terms and "March" not in terms


def test_no_model_code_reads_the_references_or_a_file_brought_in():
    """F.7's search, extended: the model code reads neither the details nor a
    ``.bib`` file; the sources file stays out of every prompt."""
    for f in (ROOT / "src" / "ai").rglob("*.py"):
        text = f.read_text(encoding="utf-8")
        assert "sources_store" not in text and "bib_files" not in text, f
        assert not re.search(r"import references\b|references import", text), f   # not references_check


# ── Alike ──────────────────────────────────────────────────────────────

def test_the_same_doi_or_the_same_author_year_and_title_is_the_same():
    a = {"doi": "https://doi.org/10.5555/X", "title": "A"}
    assert refs.same(a, {"doi": "10.5555/x", "title": "B"})
    b = {"authors": [{"family": "Shaw"}], "year": "2025", "title": "Reservoir Levels!"}
    assert refs.same(b, {"authors": [{"family": "shaw", "given": "R."}], "year": "2025",
                         "title": "reservoir levels"})
    assert not refs.same(b, {"authors": [{"family": "Shaw"}], "year": "2024",
                             "title": "Reservoir levels"})


# ── The page ───────────────────────────────────────────────────────────

def _page(app, p, sid):
    from src.ui.sources_view import SourcePage
    pk.set_current(p)
    page = SourcePage()
    page.resize(520, 700)
    page.show()
    page.load(p, sid)
    app.processEvents()
    return page


def test_details_are_shown_only_for_a_references_kind(app, tmp_path):
    p = _project(tmp_path)
    person = store.add(p, "Maria Ortiz")
    article = store.add(p, "", kind="article")
    page = _page(app, p, person["id"])
    try:
        assert not page.details_section.isVisible()
        page.load(p, article["id"])
        app.processEvents()
        assert page.details_section.isVisible() and page.details_section.is_open()
    finally:
        page.close()
        page.deleteLater()


def test_typed_details_are_kept_and_the_name_is_offered(app, tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "", kind="article")
    page = _page(app, p, s["id"])
    try:
        page.detail_edits["year"].setText("2025")
        page.detail_edits["year"].editingFinished.emit()
        page.detail_edits["title"].setText("Reservoir levels")
        page.detail_edits["title"].editingFinished.emit()
        page.detail_edits["authors"].setPlainText("Shaw, Rosa")
        page.flush()
        got = store.get(p, s["id"])
        assert got["authors"] == [{"family": "Shaw", "given": "Rosa"}]
        assert got["name"].startswith("Shaw 2025") or page.name_edit.text().startswith("Shaw")
        page.name_edit.setText("Shaw's levels paper")              # the writer's own name
        page.name_edit.editingFinished.emit()
        page.detail_edits["title"].setText("Reservoir levels, again")
        page.detail_edits["title"].editingFinished.emit()
        assert store.get(p, s["id"])["name"] == "Shaw's levels paper"   # never changed
    finally:
        page.close()
        page.deleteLater()


def test_the_page_fits_at_1024_by_600_and_150(app, tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "", kind="article")
    page = _page(app, p, s["id"])
    try:
        page.details_section.set_open(False)
        assert page.sizeHint().width() <= 683
    finally:
        page.close()
        page.deleteLater()


# ── From before ────────────────────────────────────────────────────────

@pytest.mark.parametrize("root, name", FROM_BEFORE)
def test_the_six_from_before_open_save_and_reopen_byte_for_byte(tmp_path, root, name):
    shutil.copytree(root / name, tmp_path / name)
    path = next((tmp_path / name).glob("*.writerproj"))
    folder = path.parent

    def files():
        return {f.relative_to(folder): f.read_bytes() for f in folder.rglob("*")
                if f.is_file() and not f.name.endswith(".writerproj")}

    def project_file():
        return re.sub(rb'(?m)^  "updated_at": "[^"]*",?\n', b"", path.read_bytes())
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    settled, side = project_file(), files()
    p = WriterProject.load_project(str(path))
    store.sources(p)
    p.save_project(str(path))
    assert project_file() == settled and files() == side


# ── An older copy of the app (step 8, danger 12) ───────────────────────

OLD = os.environ.get("WRITINGAID_CODE_BEFORE_Z", "")
RENAME = r'''
import sys
sys.path.insert(0, sys.argv[1])
from src.models.project import WriterProject
from src.models import project_kind as pk
from src.data import sources_store as store
p = WriterProject.load_project(sys.argv[2])
pk.set_current(p)
s = store.sources(p)
store.update(p, s[0]["id"], name="Renamed by the older app")
p.save_project(sys.argv[2])
'''


@pytest.mark.skipif(not (OLD and (Path(OLD) / "src" / "data" / "sources_store.py").exists()),
                    reason="the code from before phase Z is not unpacked "
                           "(set WRITINGAID_CODE_BEFORE_Z to the folder git archive made)")
def test_an_older_copy_renames_a_reference_and_keeps_every_detail(tmp_path):
    import kind_samples as ks
    p = ks.build("academic", tmp_path / "paper")
    p = p[0] if isinstance(p, tuple) else p
    ss = store.sources(p)
    refs.set_details(p, ss[0]["id"], authors="Shaw, Rosa", year="2025", title="Levels",
                     doi="10.5555/invented.1", extra={"month": "March"})
    store.update(p, ss[1]["id"], type="report")
    before = _raw(p)["sources"]
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", HOME=str(tmp_path))
    subprocess.run([sys.executable, "-I", "-c", RENAME, OLD, p.project_path], check=True,
                   env=env, timeout=120)
    safe_store._reset_for_tests()
    after = _raw(p)["sources"]
    assert after[0]["name"] == "Renamed by the older app"
    for a, b in zip(before, after):
        assert {k: v for k, v in a.items() if k not in ("name", "changed")} == \
            {k: v for k, v in b.items() if k not in ("name", "changed")}

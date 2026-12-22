"""Z.12: ``.bib`` and ``.ris`` files read, planned and written
(``src/data/bib_files.py``), and More ▾ ▸ Bring in references….

Written first; run in the test round (phase Z: built first, tested after).
Invented references only; ``tmp_path``; no model."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from src.data import bib_files as bf  # noqa: E402
from src.data import references as refs  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import sources_store as store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402

# Twenty invented entries: each kind, nested braces, accents, @string, a body
# as author, a missing year, a broken entry in the middle.
BIB = r"""
@string{jih = "Journal of Invented Hydrology"}
@comment{written by hand for the test}
@article{shaw2025, author = {Shaw, Rosa and Okafor, Jide}, title = {Reservoir levels and {Council} votes},
  journal = jih, year = 2025, volume = {12}, number = {3}, pages = {44--61}, doi = {10.5555/inv.1}}
@article{lund2024, author = {Lund, Ingrid and Shaw, Rosa and Bell, Tom}, title = {Dry summers},
  journaltitle = {Invented Water Letters}, date = {2024-05-01}}
@book{mill2019, author = {Mill, Ada}, title = {Towns and their Water}, publisher = {Ashford University Press},
  address = {Ashford}, year = {2019}, edition = {2nd}}
@incollection{ng2020, author = {Ng, Wei}, editor = {Mill, Ada}, title = {A chapter on pipes},
  booktitle = {Towns and their Water}, pages = {100--120}, year = {2020}, publisher = {AUP}}
@techreport{board2024, author = {{Ashford Water Board}}, title = {Annual report on supply},
  institution = {Ashford Council}, year = {2024}}
@phdthesis{ortiz2018, author = {Ortiz, Maria}, title = {Councils and drought}, school = {Ashford University},
  year = {2018}}
@online{site2023, author = {{Ashford Council}}, title = {Reservoir dashboard}, url = {https://invented.example/~dash},
  urldate = {2026-11-12}, year = {2023}}
@misc{noyear, author = {M\"{u}ller, J{\"u}rgen}, title = {An {\'e}tude without a year}}
@article{accent, author = {Fran\c{c}ois, Ren\'e and S{\o}rensen, Ole}, title = {Na\"ive water {\ss}}, year = {2021}}
@book{broken, author = {Nobody, title = {Never closed}, year = 2001
@article{after1, author = {Kim, Ji}, title = {After the broken one}, year = {2022}, journal = {X}}
@article{quoted, author = "Doe, Jane", title = "Quoted {values} work", year = "2017", journal = "Y"}
@inproceedings{conf2016, author = {Park, Sun}, title = {Meeting notes}, booktitle = {Invented Conference},
  year = {2016}}
@report{rep2015, author = {Gray, Al}, title = {Report kind}, institution = {Z}, year = {2015}}
@mastersthesis{ms2014, author = {Ray, Lu}, title = {A masters thesis}, school = {Q}, year = {2014}}
@inbook{inb2013, author = {Fox, Kit}, title = {Inbook}, booktitle = {Some Book}, year = {2013}}
@unpublished{unp2012, author = {Ash, Bo}, title = {Unpublished}, year = {2012}, note = {in press}}
@booklet{bkl2011, author = {Elm, Cy}, title = {Booklet}, year = {2011}}
@manual{man2010, author = {{Water Works}}, title = {Manual}, year = {2010}, month = jun}
@article{annote2009, author = {Oak, Di}, title = {With a note}, year = {2009}, journal = {J},
  annote = {my private reading note}, file = {/Users/someone/papers/oak.pdf}}
@article{nokey}
"""

RIS = """TY  - JOUR
AU  - Shaw, Rosa
AU  - Okafor, Jide
PY  - 2025///
TI  - Reservoir levels and council votes
JO  - Journal of Invented Hydrology
VL  - 12
IS  - 3
SP  - 44
EP  - 61
DO  - 10.5555/inv.1
ER  -
TY  - BOOK
AU  - Mill, Ada
PY  - 2019
TI  - Towns and their water
PB  - Ashford University Press
CY  - Ashford
ER  -
TY  - CHAP
AU  - Ng, Wei
A2  - Mill, Ada
TI  - A chapter on pipes
T2  - Towns and their water
PY  - 2020
ER  -
TY  - RPRT
AU  - Ashford Water Board
TI  - Annual report on supply
PY  - 2024
ER  -
TY  - THES
AU  - Ortiz, Maria
TI  - Councils and drought
PY  - 2018
ER  -
TY  - ELEC
TI  - Reservoir dashboard
UR  - https://invented.example/dash
Y2  - 2026/11/12
ER  -
TY  - JOUR
AU  - Lund, Ingrid
TI  - Dry summers
PY  - 2024
N1  - a private note
ER  -
TY  - GEN
TI  - A generic one
ER  -
TY  - JOUR
TI  - Ten
PY  - 2010
ER  -
TY  - JOUR
AU  - No, End
TI  - Not closed
"""


@pytest.fixture(autouse=True)
def _fresh():
    safe_store._reset_for_tests()
    pk.forget()
    yield
    safe_store._reset_for_tests()
    pk.forget()


def _project(tmp_path):
    p = WriterProject(name="Reservoir Study", manuscript=Manuscript(title="Reservoir Study"))
    p.project_path = str(tmp_path / "paper.writerproj")
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Part 1", content="Invented.")]
    p.save_project(p.project_path)
    pk.set_kind(p, "academic")
    return p


def _by_key(read):
    return {e["details"].get("bib_key"): e for e in read.entries}


# ── Reading .bib ───────────────────────────────────────────────────────

def test_read_bib_reads_twenty_and_reports_the_broken_one_with_its_line():
    r = bf.read_bib(BIB)
    keys = _by_key(r)
    assert len(r.entries) == 19 and "broken" not in keys and "after1" in keys
    lines = [line for line, _why in r.problems]
    assert len(r.problems) == 2
    assert BIB.count("\n", 0, BIB.index("@book{broken")) + 1 in lines


def test_each_kind_is_read_as_its_kind():
    k = _by_key(bf.read_bib(BIB))
    assert [k[x]["type"] for x in ("shaw2025", "mill2019", "ng2020", "board2024", "ortiz2018",
                                   "site2023", "conf2016", "ms2014")] == \
        ["article", "book", "chapter", "report", "thesis", "web", "chapter", "thesis"]


def test_string_nested_braces_and_numbers():
    d = _by_key(bf.read_bib(BIB))["shaw2025"]["details"]
    assert d["container"] == "Journal of Invented Hydrology"
    assert d["title"] == "Reservoir levels and Council votes"
    assert d["year"] == "2025" and d["issue"] == "3" and d["pages"] == "44–61"
    assert d["authors"] == [{"family": "Shaw", "given": "Rosa"},
                            {"family": "Okafor", "given": "Jide"}]


def test_a_body_as_author_accents_and_a_missing_year():
    k = _by_key(bf.read_bib(BIB))
    assert k["board2024"]["details"]["authors"] == [{"literal": "Ashford Water Board"}]
    assert k["accent"]["details"]["authors"][0] == {"family": "François", "given": "René"}
    assert k["accent"]["details"]["authors"][1]["family"] == "Sørensen"
    assert k["accent"]["details"]["title"] == "Naïve water ß"
    assert "year" not in k["noyear"]["details"]
    assert refs.short({"id": "x", **k["noyear"]["details"]}) == "Müller, n.d."


def test_what_the_app_has_no_field_for_is_kept_in_extra():
    k = _by_key(bf.read_bib(BIB))
    assert k["man2010"]["details"]["extra"]["month"] == "June"
    assert k["annote2009"]["details"]["extra"]["annote"] == "my private reading note"
    assert k["lund2024"]["details"]["year"] == "2024"
    assert k["site2023"]["details"]["url"] == "https://invented.example/~dash"


# ── Reading .ris ───────────────────────────────────────────────────────

def test_read_ris_reads_ten_and_reports_the_one_not_closed():
    r = bf.read_ris(RIS)
    assert len(r.entries) == 9 and len(r.problems) == 1
    first = r.entries[0]["details"]
    assert first["pages"] == "44–61" and first["year"] == "2025"
    assert [e["type"] for e in r.entries[:6]] == ["article", "book", "chapter", "report",
                                                  "thesis", "web"]
    assert r.entries[2]["details"]["editors"] == [{"family": "Mill", "given": "Ada"}]
    assert r.entries[6]["details"]["extra"]["N1"] == "a private note"


# ── Brought in ─────────────────────────────────────────────────────────

def test_brought_in_twice_the_second_adds_nothing(tmp_path):
    p = _project(tmp_path)
    f = tmp_path / "mine.bib"
    f.write_text(BIB, encoding="utf-8")
    first = bf.plan_file(p, str(f))
    assert len(first.to_add) == 19 and len(first.unreadable) == 2
    ids = refs.add_many(p, first.to_add)
    assert len(ids) == 19 and len(store.sources(p)) == 19
    second = bf.plan_file(p, str(f))
    assert second.to_add == [] and len(second.already) == 19
    assert "Nothing new to add." in bf.plan_text(second)


def test_an_entry_with_the_doi_of_one_typed_by_hand_is_already_here(tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "Shaw typed by hand", kind="article")
    refs.set_details(p, s["id"], doi="https://doi.org/10.5555/INV.1")
    plan = bf.plan(p, bf.read_bib(BIB))
    assert any(e["details"]["bib_key"] == "shaw2025" and here == "Shaw typed by hand"
               for e, here in plan.already)


def test_the_same_reference_twice_in_one_file_is_added_once(tmp_path):
    p = _project(tmp_path)
    plan = bf.plan(p, bf.read_ris(RIS + "\n" + RIS))
    assert len(plan.to_add) == 9 and len(plan.already) == 9


def test_bring_in_adds_only_the_first_list(tmp_path, monkeypatch):
    from src.ui import reference_details as rd

    class Tab:
        def __init__(self, p):
            self.project = p
            self.kept = None

        def refresh_sources(self, keep=""):
            self.kept = keep
    p = _project(tmp_path)
    f = tmp_path / "mine.ris"
    f.write_text(RIS, encoding="utf-8")
    tab = Tab(p)
    assert rd.bring_in(tab, str(f), ask=lambda plan: True) == 9
    assert rd.bring_in(tab, str(f), ask=lambda plan: True) == 0
    assert rd.bring_in(tab, str(f), ask=lambda plan: False) == 0
    assert len(store.sources(p)) == 9


# ── Written out ────────────────────────────────────────────────────────

def test_written_out_and_read_back_gives_the_same_references(tmp_path):
    p = _project(tmp_path)
    refs.add_many(p, bf.read_bib(BIB).entries)
    rows = store.sources(p)
    text = bf.write_bib(rows)
    back = bf.read_bib(text)
    assert back.problems == []

    def public(d):   # a reading note or a PDF's place is never written out
        d = dict(d)
        extra = {k: v for k, v in (d.pop("extra", None) or {}).items()
                 if k.lower() not in bf.PRIVATE_EXTRA}
        return {**d, "extra": extra} if extra else d
    assert [e["details"] for e in back.entries] == [public(refs.details(s)) for s in rows]


def test_written_out_never_holds_reach_or_notes(tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "Shaw", kind="article", reach="PLANTED-REACH", notes="PLANTED-NOTES")
    refs.set_details(p, s["id"], title="Levels", year="2025")
    text = bf.write_bib(store.sources(p))
    assert "PLANTED" not in text and "@article{" in text


def test_written_out_never_holds_a_note_or_a_pdf_place_the_file_came_with(tmp_path):
    """Failed before round 283: ``annote``, ``file`` and RIS's ``N1`` were put back."""
    p = _project(tmp_path)
    refs.add_many(p, bf.read_bib(BIB).entries)
    refs.add_many(p, bf.read_ris(RIS).entries)
    text = bf.write_bib(store.sources(p))
    assert "my private reading note" not in text and "/Users/someone" not in text
    assert "a private note" not in text
    assert "in press" in text                          # a public note stays


@pytest.mark.parametrize("n, words", [
    (1, "1 reference marked off the record was left out of the file."),
    (3, "3 references marked off the record were left out of the file.")])
def test_the_writer_is_told_how_many_were_left_out(n, words):
    from src.ui import reference_details as rd
    assert rd.left_out_words(n) == words


def test_a_key_is_made_from_the_first_author_and_year():
    s = {"id": "a", "type": "article", "authors": [{"family": "Shaw"}], "year": "2025",
         "title": "T"}
    t = {"id": "b", "type": "article", "authors": [{"family": "Shaw"}], "year": "2025",
         "title": "U"}
    text = bf.write_bib([s, t])
    assert "@article{shaw2025," in text and "@article{shaw2025a," in text

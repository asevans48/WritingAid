"""Z.13: the four citation styles (``src/data/citation_styles.py``) against
examples written out by hand from each style's published guide (APA
Publication Manual 7th ed.; MLA Handbook 9th ed.; Chicago Manual of Style
17th ed., author-date; IEEE Reference Guide).

Written first; run in the test round (phase Z: built first, tested after).
Invented references. Titles are typed in the case each guide shows, as the
app keeps titles as typed. A case the session was not sure of is marked
``UNSURE`` and listed in Z.13's Outcome."""

from __future__ import annotations

import pytest

from src.data import citation_styles as cs

ROSA = {"family": "Shaw", "given": "Rosa"}
JIDE = {"family": "Okafor", "given": "Jide"}
INGRID = {"family": "Lund", "given": "Ingrid"}
TOM = {"family": "Bell", "given": "Tom"}
ADA = {"family": "Mill", "given": "Ada"}
BOARD = {"literal": "Ashford Water Board"}

R = {
    "one": dict(id="one", type="article", authors=[ROSA], year="2025",
                title="Reservoir levels and council votes",
                container="Journal of Invented Hydrology", volume="12", issue="3",
                pages="44–61", doi="10.5555/inv.1"),
    "two": dict(id="two", type="article", authors=[ROSA, JIDE], year="2024",
                title="Dry summers", container="Water Letters", volume="3", pages="7–9"),
    "three": dict(id="three", type="article", authors=[INGRID, ROSA, TOM], year="2023",
                  title="Three towns", container="Water Letters", volume="2", issue="1",
                  pages="1–10"),
    "book": dict(id="book", type="book", authors=[ADA], year="2019",
                 title="Towns and Their Water", publisher="Ashford University Press",
                 place="Ashford", edition="2"),
    "chapter": dict(id="chapter", type="chapter", authors=[{"family": "Ng", "given": "Wei"}],
                    editors=[ADA], year="2020", title="A chapter on pipes",
                    container="Towns and Their Water", pages="100–120", publisher="AUP",
                    place="Ashford"),
    "report": dict(id="report", type="report", authors=[BOARD], year="2024",
                   title="Annual report on supply", publisher="Ashford Council"),
    "thesis": dict(id="thesis", type="thesis", authors=[{"family": "Ortiz", "given": "Maria"}],
                   year="2018", title="Councils and drought", publisher="Ashford University"),
    "web": dict(id="web", type="web", authors=[{"literal": "Ashford Council"}], year="2023",
                title="Reservoir dashboard", url="https://invented.example/dash",
                accessed="2026-11-12"),
    "nodate": dict(id="nodate", type="article", authors=[ROSA], year="", title="No date here",
                   container="Water Letters"),
    "noauthor": dict(id="noauthor", type="report", authors=[], year="2022",
                     title="Water in small towns today"),
}

APA = [
    ("one", "Shaw, R. (2025). Reservoir levels and council votes. *Journal of Invented "
            "Hydrology*, *12*(3), 44–61. https://doi.org/10.5555/inv.1"),
    ("two", "Shaw, R., & Okafor, J. (2024). Dry summers. *Water Letters*, *3*, 7–9."),
    ("three", "Lund, I., Shaw, R., & Bell, T. (2023). Three towns. *Water Letters*, *2*(1), 1–10."),
    ("book", "Mill, A. (2019). *Towns and Their Water* (2nd ed.). Ashford University Press."),
    ("chapter", "Ng, W. (2020). A chapter on pipes. In A. Mill (Ed.), *Towns and Their Water* "
                "(pp. 100–120). AUP."),
    ("report", "Ashford Water Board. (2024). *Annual report on supply*. Ashford Council."),
    ("thesis", "Ortiz, M. (2018). *Councils and drought* [Doctoral dissertation, Ashford "
               "University]."),
    ("web", "Ashford Council. (2023). *Reservoir dashboard*. https://invented.example/dash"),
    ("nodate", "Shaw, R. (n.d.). No date here. *Water Letters*."),
    ("noauthor", "*Water in small towns today*. (2022)."),     # UNSURE: APA puts the date after the title
]
APA_IN = [
    ("one", {}, "(Shaw, 2025)"), ("one", {"locator": "p. 14"}, "(Shaw, 2025, p. 14)"),
    ("one", {"year_only": True}, "(2025)"), ("two", {}, "(Shaw & Okafor, 2024)"),
    ("three", {}, "(Lund et al., 2023)"), ("report", {}, "(Ashford Water Board, 2024)"),
    ("nodate", {}, "(Shaw, n.d.)"),
    ("noauthor", {}, "(*Water in small towns*, 2022)"),   # UNSURE: how short a short title is
]

MLA = [
    ("one", "Shaw, Rosa. “Reservoir levels and council votes.” *Journal of Invented "
            "Hydrology*, vol. 12, no. 3, 2025, pp. 44–61, https://doi.org/10.5555/inv.1."),
    ("two", "Shaw, Rosa, and Jide Okafor. “Dry summers.” *Water Letters*, vol. 3, 2024, "
            "pp. 7–9."),
    ("three", "Lund, Ingrid, et al. “Three towns.” *Water Letters*, vol. 2, no. 1, 2023, "
              "pp. 1–10."),
    ("book", "Mill, Ada. *Towns and Their Water*. 2nd ed., Ashford University Press, 2019."),
    ("chapter", "Ng, Wei. “A chapter on pipes.” *Towns and Their Water*, edited by Ada Mill, "
                "AUP, 2020, pp. 100–120."),
    ("report", "Ashford Water Board. *Annual report on supply*. Ashford Council, 2024."),
    ("thesis", "Ortiz, Maria. *Councils and drought*. 2018. Ashford University, PhD "
               "dissertation."),
    ("web", "Ashford Council. “Reservoir dashboard.” 2023, invented.example/dash. Accessed "
            "12 Nov. 2026."),                                   # UNSURE: no site name given
    ("noauthor", "*Water in small towns today*. 2022."),
]
MLA_IN = [
    ("one", {}, "(Shaw)"), ("one", {"locator": "p. 14"}, "(Shaw 14)"),
    ("one", {"year_only": True, "locator": "p. 14"}, "(14)"), ("one", {"year_only": True}, ""),
    ("two", {}, "(Shaw and Okafor)"), ("three", {}, "(Lund et al.)"),
    ("report", {}, "(Ashford Water Board)"),
]

CHICAGO = [
    ("one", "Shaw, Rosa. 2025. “Reservoir levels and council votes.” *Journal of Invented "
            "Hydrology* 12 (3): 44–61. https://doi.org/10.5555/inv.1."),
    ("two", "Shaw, Rosa, and Jide Okafor. 2024. “Dry summers.” *Water Letters* 3: 7–9."),
    ("three", "Lund, Ingrid, Rosa Shaw, and Tom Bell. 2023. “Three towns.” *Water Letters* 2 "
              "(1): 1–10."),
    ("book", "Mill, Ada. 2019. *Towns and Their Water*. 2nd ed. Ashford: Ashford University "
             "Press."),
    ("chapter", "Ng, Wei. 2020. “A chapter on pipes.” In *Towns and Their Water*, edited by "
                "Ada Mill, 100–120. Ashford: AUP."),
    ("report", "Ashford Water Board. 2024. *Annual report on supply*. Ashford Council."),
    ("thesis", "Ortiz, Maria. 2018. “Councils and drought.” PhD diss., Ashford University."),
    ("web", "Ashford Council. 2023. “Reservoir dashboard.” Accessed November 12, 2026. "
            "https://invented.example/dash."),
    ("nodate", "Shaw, Rosa. n.d. “No date here.” *Water Letters*."),
]
CHICAGO_IN = [
    ("one", {}, "(Shaw 2025)"), ("one", {"locator": "p. 14"}, "(Shaw 2025, 14)"),
    ("two", {}, "(Shaw and Okafor 2024)"), ("three", {}, "(Lund, Shaw, and Bell 2023)"),
    ("nodate", {}, "(Shaw, n.d.)"), ("one", {"year_only": True}, "(2025)"),
]

IEEE = [
    ("one", 1, "[1] R. Shaw, “Reservoir levels and council votes,” *Journal of Invented "
               "Hydrology*, vol. 12, no. 3, pp. 44–61, 2025. doi: 10.5555/inv.1."),
    ("two", 2, "[2] R. Shaw and J. Okafor, “Dry summers,” *Water Letters*, vol. 3, pp. 7–9, "
               "2024."),
    ("three", 3, "[3] I. Lund, R. Shaw, and T. Bell, “Three towns,” *Water Letters*, vol. 2, "
                 "no. 1, pp. 1–10, 2023."),
    ("book", 4, "[4] A. Mill, *Towns and Their Water*, 2nd ed. Ashford: Ashford University "
                "Press, 2019."),
    ("chapter", 5, "[5] W. Ng, “A chapter on pipes,” in *Towns and Their Water*, A. Mill, Ed. "
                   "Ashford: AUP, 2020, pp. 100–120."),
    ("report", 6, "[6] Ashford Water Board, “Annual report on supply,” Ashford Council, 2024."),
    ("thesis", 7, "[7] M. Ortiz, “Councils and drought,” Ph.D. dissertation, Ashford "
                  "University, 2018."),
    ("web", 8, "[8] Ashford Council, “Reservoir dashboard.” https://invented.example/dash "
               "(accessed Nov. 12, 2026)."),                     # UNSURE: IEEE's online form varies
]
IEEE_IN = [({"number": 1}, "[1]"), ({"number": 1, "locator": "p. 14"}, "[1, p. 14]")]


@pytest.mark.parametrize("key, want", APA)
def test_apa7_entries(key, want):
    assert cs.entry("apa7", R[key]) == want


@pytest.mark.parametrize("key, kw, want", APA_IN)
def test_apa7_in_text(key, kw, want):
    assert cs.in_text("apa7", [R[key]], **kw) == want


@pytest.mark.parametrize("key, want", MLA)
def test_mla9_entries(key, want):
    assert cs.entry("mla9", R[key]) == want


@pytest.mark.parametrize("key, kw, want", MLA_IN)
def test_mla9_in_text(key, kw, want):
    assert cs.in_text("mla9", [R[key]], **kw) == want


def test_mla9_a_body_that_is_also_the_publisher_is_listed_by_title():
    r = dict(R["report"], publisher="Ashford Water Board")
    assert cs.entry("mla9", r) == "*Annual report on supply*. Ashford Water Board, 2024."


@pytest.mark.parametrize("key, want", CHICAGO)
def test_chicago_entries(key, want):
    assert cs.entry("chicago_ad", R[key]) == want


@pytest.mark.parametrize("key, kw, want", CHICAGO_IN)
def test_chicago_in_text(key, kw, want):
    assert cs.in_text("chicago_ad", [R[key]], **kw) == want


def test_chicago_four_authors_is_et_al():
    r = dict(R["three"], authors=[INGRID, ROSA, TOM, ADA])
    assert cs.in_text("chicago_ad", [r]) == "(Lund et al. 2023)"


@pytest.mark.parametrize("key, n, want", IEEE)
def test_ieee_entries(key, n, want):
    assert cs.entry("ieee", R[key], number=n) == want


@pytest.mark.parametrize("kw, want", IEEE_IN)
def test_ieee_in_text(kw, want):
    assert cs.in_text("ieee", [R["one"]], **kw) == want


def test_ieee_seven_authors_is_et_al():
    r = dict(R["one"], authors=[{"family": f"N{i}", "given": "Al"} for i in range(7)])
    assert cs.entry("ieee", r, number=1).startswith("[1] A. N0 *et al.*, “")


# ── The lists ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("style, heading", [("apa7", "References"), ("mla9", "Works Cited"),
                                            ("chicago_ad", "References"),
                                            ("ieee", "References")])
def test_the_list_heading_and_order(style, heading):
    refs = [R["two"], R["book"], R["three"], R["report"]]
    got_heading, entries = cs.listing(style, refs)
    assert got_heading == heading
    if style == "ieee":                            # first appearance: the order given
        assert [e.split("]")[0] for e in entries] == ["[1", "[2", "[3", "[4"]
        assert "Shaw and J. Okafor" in entries[0]
    else:                                          # by author: Ashford, Lund, Mill, Shaw
        firsts = [e.split()[0].strip(",.*") for e in entries]
        assert firsts == ["Ashford", "Lund", "Mill", "Shaw"]


def test_two_by_the_same_author_and_year_get_a_and_b_by_title():
    a = dict(R["one"], id="a", title="Zebra mussels")
    b = dict(R["one"], id="b", title="Algae")
    _h, entries = cs.listing("apa7", [a, b])
    assert entries[0].startswith("Shaw, R. (2025a). Algae")
    assert entries[1].startswith("Shaw, R. (2025b). Zebra")


def test_what_is_not_covered_is_listed():
    assert len(cs.NOT_COVERED) >= 5
    assert any("footnotes" in x for x in cs.NOT_COVERED)
    assert any("twenty" in x for x in cs.NOT_COVERED)

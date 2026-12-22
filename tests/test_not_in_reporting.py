"""Z.4: the check that lists what a text states that is not in the
reporting (``src/utils/not_in_reporting.py``).

Written first; run in Z.18 (phase Z: built first, tested after). Invented
text only; no Qt, no model."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from src.utils import not_in_reporting as nr  # noqa: E402

CARDS = """## [ ] Beat 1: Lede
The council voted 5–2 on Tuesday to sell the reservoir for $40 million.
## [ ] Beat 2: The key quote
Ana Shaw, councillor: “We were told it was routine.”
## [ ] Beat 3: Background
The audit found leaks at 12 sites. The vote was on 18 November 2026. Ashford County."""

CLEAN = ("The council voted 5–2 on Tuesday to sell the reservoir for $40m. "
         "“We were told it was routine,” said Councillor Shaw. "
         "The audit found leaks at 12 sites in Ashford County. The vote was on Nov. 18.")


def _kinds(found):
    return [(m.item.kind, m.item.words) for m in found]


def test_a_text_made_of_the_cards_facts_has_nothing_missing():
    assert nr.missing(CLEAN, CARDS) == []


@pytest.mark.parametrize("added,kind", [
    (" The sale is worth 30 percent more than last year's.", nr.FIGURE),
    (" Mayor Tom Bell signed it.", nr.NAME),
    (" Work starts on 3 March 2027.", nr.DATE),
    (" “It is a scandal and a theft,” a resident said.", nr.QUOTE),
])
def test_each_thing_added_is_found_with_its_kind_and_place(added, kind):
    text = CLEAN + added
    found = nr.missing(text, CARDS)
    assert len(found) == 1 and found[0].item.kind == kind
    it = found[0].item
    assert text[it.start:it.end].strip("“”\" ").startswith(it.words.strip("“”\" ")[:5])
    assert it.start >= len(CLEAN)


@pytest.mark.parametrize("card,text,covered", [
    ("40 percent", "40%", True), ("40%", "forty per cent", True),
    ("$40 million", "$40m", True),
    ("40 percent", "41%", False), ("$40 million", "$4 million", False),
    ("$40 million", "$40 billion", False),
])
def test_figures_by_value(card, text, covered):
    found = nr.missing(f"It rose by {text} this year.", f"It rose {card}.")
    assert (found == []) is covered, _kinds(found)


@pytest.mark.parametrize("card,text,covered", [
    ("18 November 2026", "November 18", True), ("18 November 2026", "Nov. 18, 2026", True),
    ("18 November 2026", "November 2026", True),
    ("18 November 2026", "November 19", False), ("18 November 2026", "December 18", False),
    ("18 November 2026", "18 November 2025", False),
])
def test_dates_by_their_parts(card, text, covered):
    found = nr.missing(f"The vote was on {text}.", f"Vote on {card}.")
    assert (found == []) is covered, _kinds(found)


@pytest.mark.parametrize("text,covered", [
    ("said Shaw.", True), ("said Ms Shaw.", True), ("said Ana Shaw.", True),
    ("said Lisa Shaw.", False), ("said Ana Ruiz.", False), ("said Tom Bell.", False),
])
def test_names_by_last_word_and_whole(text, covered):
    found = nr.missing(f"The deal was done, {text}", "Ana Shaw, councillor, said the deal was done.")
    assert (found == []) is covered, _kinds(found)


def test_a_quotation_word_for_word_and_changed():
    changed = nr.missing("“We were told it was normal,” Shaw said.", CARDS)
    assert len(changed) == 1 and changed[0].how == nr.CHANGED
    assert "We were told it was routine" in changed[0].theirs
    for same in ("\"We were told it was routine\" Shaw said.",       # straight marks, no comma
                 "“We were told it was routine.” Shaw said."):
        assert nr.missing(same, CARDS) == [], same
    new = nr.missing("“Nobody asked us anything at all,” Shaw said.", CARDS)
    assert len(new) == 1 and new[0].how == nr.NEW and new[0].theirs == ""


def test_tk_and_brackets_are_never_listed():
    text = CLEAN + " The price per gallon is TK. [Check with Mayor Tom Bell about $9 million.]"
    assert nr.missing(text, CARDS) == []


def test_a_placeholder_is_never_reporting():
    """The grey "what goes here" of an outline card is never saved, so it is
    never in the card text ``reporting`` reads."""
    from src.data import part_forms as pf
    hint = pf.FORMS["news"].outline[0][1]
    ch = SimpleNamespace(planning=SimpleNamespace(outline="## [ ] Beat 1: Lede\n", events=[]),
                         content="")
    assert hint not in nr.reporting(None, ch)
    assert nr.reporting(None, ch, "Words of my own.").endswith("Words of my own.")


def test_reporting_reads_no_source_people_or_timeline(tmp_path):
    src = (ROOT / "src" / "utils" / "not_in_reporting.py").read_text()
    for name in ("sources_store", "people_timeline", "source_links", "private_terms"):
        assert name not in src.split('"""', 2)[2]


def test_the_score_meets_the_target_and_matches_the_module():
    import score_reporting
    s = score_reporting.score()
    assert (s["found"], s["planted"], s["wrong"], s["words"]) == (
        nr.SCORES["found"], nr.SCORES["planted"], nr.SCORES["wrong"], nr.SCORES["words"])
    assert nr.meets()
    data = json.loads(score_reporting.DATA.read_text())
    assert len(data["pieces"]) == 12
    assert sorted({p["form"] for p in data["pieces"]}) == ["explainer", "feature", "news", "op_ed"]


# ── Z.5 (d), 21 Dec: the two wrong-row patterns found reading 22 drafts ──

@pytest.mark.parametrize("text", [
    "I've seen the pipes myself, said Shaw.",
    "I'm told it was routine. I'd say so again. I'll vote no.",
    "It's done, Shaw said. We're not finished.",
])
def test_a_contraction_of_i_or_it_is_never_a_name(text):
    """"I've", "I'm", "I'd" were listed as names (Z.5's reading by hand)."""
    assert nr.missing(text, "Ana Shaw, councillor.") == []


@pytest.mark.parametrize("text,listed", [
    ("Neither Pell nor Shaw came. The council did neither thing.", []),
    ("Neither Pell nor Shaw came.", []),
    ("During Monday's vote, Pell spoke.", []),
    ("Lisa Brandt spoke after the vote.", ["Lisa Brandt"]),       # a real name still listed
    ("Neither Brandt nor Shaw came.", ["Brandt"]),                # the name alone, not "Neither"
])
def test_a_sentences_first_word_is_not_joined_to_a_name(text, listed):
    """"Neither Pell", "During Monday's": the sentence's first word was read
    as a name's first word, so a name in the cards was listed."""
    found = nr.missing(text, "Tom Pell, mayor. Ana Shaw, councillor. The vote was on Monday.")
    assert [m.item.words for m in found if m.item.kind == nr.NAME] == listed, _kinds(found)

"""The search's test project (piece X.2): X.1's invented project, with
facts planted in it that the test set's questions ask about.

EVERYTHING HERE IS INVENTED. X.1's project (``tests/fits/big_project``)
is built from short word lists, so every chapter reads alike: that makes
it a hard, realistic haystack (every chapter names Greywater, the
lanterns, the ledger). On top of it this module plants a few dozen
distinctive facts, each in one place: a faction's description, a place's,
a myth's full text, a paragraph in a chapter. The cases in ``cases.py``
are written from these plants, so each case can say which items hold its
answer and why.

The plants change only this copy, built in a scratch folder; X.1's
project and its sweep are untouched.

No Qt here.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

#: A paragraph planted in a chapter: chapter id -> the paragraph. Each is
#: put after the chapter's sixth paragraph, so it sits inside one indexed
#: piece of the chapter (the index cuts a chapter into pieces of about
#: 2,400 characters at paragraph edges).
SCENES: Dict[str, str] = {
    "n03": ("At the river ford below Carrick Down, Mara and Jonah agreed to burn the salt "
            "ledger before the assessors came, and swore to tell no one in Greywater what "
            "it held."),
    "n20": ("Years later, standing at the same river ford, Jonah confessed that the salt "
            "ledger was never burned. He had sold it to the Ledger Guild for a passage north."),
    "n09": ("Tamsin traded her grandmother's brass compass for a berth on the salt barge, and "
            "the bargeman promised to land her at Tidewell before the equinox."),
    "n14": ("Owen found the drowned bell's clapper tangled in a lobster pot off Harrow Point, "
            "and he hid it under the floorboards of the Weir House."),
    "n25": ("The Quay Watch arrested Corin for running brandy through the smugglers' caves "
            "beneath Harrow Point."),
    "n11": ("Isolde rang the cracked bronze bell three times, and the oarmasters lifted their "
            "oars and waited for her word."),
    "n06": ("The Key Guild's wardens came down from Tidewell with their iron keys, counting "
            "the sluices one by one."),
    "n16": ("On Lantern night the eggshell candles drifted past the Weir House, one for each "
            "of the drowned."),
    "n22": ("Sabine pinned a sprig of broken sea-thrift to her collar, as the brides of Harrow "
            "Point do."),
    "n19": ("Nobody on the quay trusted a chart drawn after the Chart Flood; the old captains "
            "sailed by the errors they remembered."),
    "n27": ("The Harbourmaster's seal was pressed into the green wax, and Bram watched it "
            "cool without a word."),
}

#: Facts planted in the project's cards: (where, id, field) -> text.
CARDS: Dict[tuple, str] = {
    ("factions", "f2", "description"): (
        "The Oar Guild ferries pilgrims across the Saltmarsh and takes a tithe of every "
        "catch landed at Kestle Quay. Its oarmasters swear their oaths on a cracked bronze "
        "bell and answer only to the Harbourmaster."),
    ("factions", "f4", "description"): (
        "The Key Guild keeps the tide-gates of Tidewell. Its wardens hold the only keys to "
        "the sluices, and they open them for whoever pays in silver."),
    ("places", "p2", "description"): (
        "A chalk headland at the mouth of the estuary. The lighthouse keeper rings the "
        "drowned bell at every spring tide, and smugglers signal from the caves beneath "
        "the cliff."),
    ("places", "p8", "description"): (
        "A walled village built around a tidal mill. Its sluice gates are worked by the Key "
        "Guild, and the miller pays them in flour."),
    ("myths", "m0", "full_text"): (
        "The fisherfolk say a bronze bell sank with the first harbour church, and that it "
        "still rings beneath the waves before a drowning. Anyone who hears it must throw a "
        "coin into the water, or the sea takes a child in payment."),
    ("historical_events", "h2", "description"): (
        "In Year 314 the sea broke the harbour wall at Kestle Quay and swept every chart "
        "out of the customs house. Afterwards the captains redrew them from memory, and "
        "their errors are still sailed today."),
    ("technologies", "t3", "description"): (
        "A glass pane packed with ice from the ice-house, used by the apothecaries of the "
        "Glass Market to keep leeches and medicines cool through the summer."),
    ("flora", "fl1", "description"): (
        "A pink cliff flower that blooms only after a storm. Brides at Harrow Point carry "
        "it for luck."),
    ("fauna", "fa2", "description"): (
        "A black-headed gull that steals bait from the Oar Guild's boats. Killing one is "
        "thought to bring a drowning."),
    ("economies", "e0", "description"): (
        "Salt is panned on the Saltmarsh and taxed at Kestle Quay, where the assessors "
        "weigh every sack and write it in the salt ledger."),
}

#: Facts planted elsewhere (done by hand in :func:`plant`).
CHARACTERS = {
    "ch04": ("backstory", "Isolde learned to pilot boats through the Saltmarsh channels from "
                          "her grandmother, who drowned when Isolde was twelve."),
    "ch05": ("backstory", "Bram has been Harbourmaster of Kestle Quay for twenty years, and "
                          "he keeps the Oar Guild loyal with favours."),
}
RITUAL = ("On Lantern night the Saltmarsh folk float candles in eggshells down the channels "
          "for the drowned.")
NETS = ("Nye set fire to the herring nets on Lantern night so that the Rope Guild would be "
        "blamed for it.")
LEDGER_SUBPLOT = "Who owns the salt ledger, and what it proves about the Penhallow debts."
BELL_PROMISE = "The drowned bell heard in the first chapter must ring once more before the end."
PLAN_N05 = ("Isolde smuggles the salt ledger out of the customs house on the anniversary of "
            "the Chart Flood.")


def _put_scene(chapter: Any, text: str) -> None:
    paras = chapter.content.split("\n\n")
    paras.insert(6, text)
    chapter.content = "\n\n".join(paras)


def plant(big: Any) -> None:
    """Put the planted facts into ``big.project`` (in memory)."""
    p = big.project
    for chapter in big.novel:
        if chapter.id in SCENES:
            _put_scene(chapter, SCENES[chapter.id])
    wb = p.worldbuilding
    for (where, item_id, field), text in CARDS.items():
        item = next(x for x in getattr(wb, where) if x.id == item_id)
        setattr(item, field, text)
    for cid, (field, text) in CHARACTERS.items():
        c = next(x for x in p.characters if x.id == cid)
        setattr(c, field, text + "\n\n" + (getattr(c, field) or ""))
    saltmarsh = next(c for c in wb.cultures if c.id == "cu1")
    saltmarsh.rituals[0].description = RITUAL
    saltmarsh.description = RITUAL + " " + saltmarsh.description
    sp = p.story_planning
    nets = next(e for e in sp.freytag_pyramid.events if e.id == "e09")
    nets.description = NETS
    next(s for s in sp.subplots if s.id == "sp1").description = LEDGER_SUBPLOT
    next(s for s in sp.promises if s.id == "pr0").description = BELL_PROMISE
    big.chapter(5).planning.description = PLAN_N05


def build(folder: Path) -> Any:
    """X.1's project, built in ``folder``, with the plants put in."""
    from tests.fits import big_project
    big = big_project.build(Path(folder))
    plant(big)
    return big

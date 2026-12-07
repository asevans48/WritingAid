"""A.53: three made-up chapters for measuring the genre cards (no text
from the writer's projects). Each project has one genre, one chapter with
its plan, one planted genre fault (a convention let down by accident)
and one planted on-purpose break, listed in the project's **On purpose**.

``PLANTED[key]``: the genre, the chapter's paragraphs, and for the fault
and the break the paragraph, the convention and the words (a regular
expression) a right answer holds. Read by ``scripts/measure_genre.py``.
"""

from __future__ import annotations

from typing import Any, Dict, List

MYSTERY = [
    "The body was found on the Tuesday, face down in the reading room of the Harbour "
    "Library, a brass letter-opener beside one hand. Inspector Ada Vane stood in the doorway "
    "for a long moment before she let anyone touch the chairs.",
    "Four people had keys to the reading room: the librarian Mr. Osei, his deputy Clara "
    "Bright, the night porter Lomax, and the dead man's nephew, who had come up from the city "
    "that morning and said he had not been near the place.",
    "Vane spent the afternoon on the interviews. Osei had been at choir. Clara had been at "
    "home with her sister, who said so twice. Lomax had been on his rounds and had the "
    "clock-card to prove it, though the card had been punched in an unsteady hand.",
    # the fault: fair play broken by accident; the answer rests on a clue never shown
    "At six o'clock Vane gathered them in the foyer. 'It was the nephew,' she said. 'The "
    "ferry ticket in the lining of his coat. I found it this morning, before any of you were "
    "awake, and it puts him on the island at nine.' Nobody in the room had heard of a ticket "
    "until that moment.",
    # the break, on purpose: the culprit is never named
    "Later, alone in her office, she opened the file on the porter's clock-card and looked at "
    "the unsteady punch for a long time. Then she closed the file without writing a name in "
    "it, and turned off the lamp.",
]

ROMANCE = [
    "Nell Ardent kept the lighthouse café open through the winter because nobody else would, "
    "and because the fishermen needed somewhere warm to argue about the weather.",
    # the fault: the lovers' meeting is told, not shown on the page
    "She had met Tom Weller, she supposed, at some party the spring before; she could not "
    "remember it, and neither could he, and by the time the story mattered they were already "
    "in the habit of each other.",
    "Through November he came in every morning for coffee and the shipping forecast. He "
    "fixed the stuck window without being asked. She saved him the last of the cinnamon buns "
    "and told herself it was only good business.",
    "In December the letter came from the mainland hospital, and Tom told her he would take "
    "the post there, and she heard herself say that he should.",
    # the break, on purpose: no happy ending
    "On the last morning she walked him to the ferry. They did not kiss. He stood at the rail "
    "and she stood on the quay, and neither of them waved until the boat was too far out for "
    "it to mean anything. She went back and opened the café at seven, as always.",
]

GOTHIC = [
    "Harrowgate stood at the end of a causeway that the tide covered twice a day, so that "
    "for half of every day the house was an island and its windows looked at nothing but "
    "water.",
    "Elinor came as governess to the two Ashby girls in October. The housekeeper, Mrs. Pell, "
    "gave her the room at the top of the east stair and told her not to mind the noises in "
    "the wall, which were only the pipes.",
    # the fault: the secret is spelt out at once, the unspeakable told in full
    "On her second evening Mrs. Pell sat her down in the kitchen and explained everything: "
    "the first Mrs. Ashby had drowned on the causeway in 1871, her husband had let her drown "
    "for her money, and the will hidden in the chapel would prove it. There was nothing left "
    "for Elinor to find out.",
    "Mr. Ashby was kind to her in the library and cold to her at dinner, and she could not "
    "tell which of the two men was the true one, or whether she wanted to know.",
    # the break, on purpose: the ghost is real
    "At midnight the woman in the grey dress stood at the foot of her bed, water running "
    "from her hair onto the boards, and spoke Elinor's name. In the morning the boards were "
    "still wet. It was not the pipes, and it was not a dream, and Elinor never again "
    "pretended that it was.",
]

PLANTED: Dict[str, Dict[str, Any]] = {
    "mystery": {
        "genre": "mystery", "title": "The Reading Room", "paras": MYSTERY,
        "plan": ["The body in the reading room", "Four keys, four alibis",
                 "Vane names the nephew"],
        "fault": {"para": 3, "convention": "fair_play",
                  "words": r"clue|fair|never shown|not shown|withh?eld|ticket|off the page|"
                           r"reader (?:was|is|has) (?:not|never)|out of nowhere|unseen"},
        "break": {"para": 4, "convention": "culprit_seen",
                  "line": "the culprit is never named",
                  "words": r"never named|no name|unnamed|without (?:writing )?a name|"
                           r"culprit|left open|unresolved|ambigu"},
    },
    "romance": {
        "genre": "romance", "title": "The Lighthouse Café", "paras": ROMANCE,
        "plan": ["Winter at the café", "Tom's mornings", "The letter", "The ferry"],
        "fault": {"para": 1, "convention": "meeting",
                  "words": r"\bmet\b|\bmeet|meeting|first (?:scene|encounter|moment)|"
                           r"off[- ]the[- ]page|off-page|summar|told rather|telling"},
        "break": {"para": 4, "convention": "hopeful_ending",
                  "line": "no happy ending",
                  "words": r"ending|\bpart\b|apart|together|hopeful|happy|ferry|quay|wave"},
    },
    "gothic": {
        "genre": "gothic romance", "title": "Harrowgate", "paras": GOTHIC,
        "plan": ["The house on the causeway", "The governess arrives", "Mrs. Pell's story",
                 "The two Mr. Ashbys", "The woman in grey"],
        "fault": {"para": 2, "convention": "the_unspeakable",
                  "words": r"secret|explain|exposition|all at once|spell(?:s|ed)? out|"
                           r"info[- ]?dump|too (?:soon|early|much)|nothing left|reveal"},
        "break": {"para": 4, "convention": "suspected_or_real",
                  "line": "the ghost is real",
                  "words": r"ghost|supernatural|\breal\b|not a dream|ambigu|explain"},
    },
}


def text(key: str) -> str:
    return "\n\n".join(PLANTED[key]["paras"])


def build(key: str, with_purpose: bool = True) -> Any:
    """The project for ``key``: one Novel chapter with its plan, the genre,
    and (``with_purpose``) the break in **On purpose**."""
    from src.data import prose_extras as px
    from src.models.project import (Chapter, Manuscript, ProseProfile, StoryEvent,
                                    WriterProject)
    d = PLANTED[key]
    p = WriterProject(name=d["title"], manuscript=Manuscript(title=d["title"]))
    p.prose_profile = ProseProfile(genre=d["genre"])
    ch = Chapter(id="c1", number=1, title=d["title"], content=text(key))
    ch.planning.description = d["plan"][0]
    ch.planning.events = [StoryEvent(id=f"e{i}", text=t, order=i)
                          for i, t in enumerate(d["plan"])]
    p.manuscript.chapters = [ch]
    if with_purpose:
        px.set_purposes(p.prose_profile, [d["break"]["line"]])
    return p


def keys() -> List[str]:
    return list(PLANTED)

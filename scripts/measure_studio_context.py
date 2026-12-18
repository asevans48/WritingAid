#!/usr/bin/env python3
"""B.10: the Studio's background block (B.9), measured use by use.

The invented project is J.11's *The Bay Light*
(``measure_subproject_context.build``: The Breakwater, The Ebb, The Long
Night Tapes), with a fourth subproject added here and nowhere else
(nothing of the writer's):

* **The Breakwater** gains three chapters (4. The Morning After, 5. The
  Lamp Room, 6. The Stone), each with a summary by hand, so the novel has
  six;
* **Long Night, on Film**, a Video series: six videos, each with an empty
  script and **Adapted from** one of the novel's six chapters; a Studio
  and a plot of its own (three events of its own, and two of the novel's
  linked: the winch rope and Tomas on the breakwater); **Reads from ▸** at
  its defaults, which read the novel (the links and Adapted from), The Ebb
  and the season (each the source of one card's text, B.4's ``"sources"``:
  two cards tied to no part).

Planted, each **only** outside the text a request already holds (the
novel chapter's own prose):

* *who is in the room* (the series' own plot): Corran in the keeper's
  kitchen when the glass falls; Agnes Penrose holding Pip's lantern in the
  bell tower; Agnes behind Ilse on the light's stair;
* *what a place looks like* (fixed in The Ebb): the bakery's blue door;
  and fixed in the season: the lighthouse is the Gannet Light, the log's
  last line is "Light failed at two";
* *what was lost* (the novel's third chapter and the linked events):
  Corran's left hand, Tomas drowned;
* *what must not be shown yet*: a fourth episode added to the season
  (a letter names Edwin Marr, the lifeboat secretary, as the man who
  chained the shed doors), in that part only, dated after every video and
  every chapter, so the spoiler guard holds it back. (The season's own
  third episode is not used for this: J.11's season plot tells it too, and
  the guard holds back parts, not plot events.)

What is asked, each with the block and without (``studio_context.ON`` set
for the run only; the writer's settings are not read or changed), with
the director's own settings (temperatures 0.6, 0.6, 0.5, 0.2; no seed:
``generate_text`` takes none):

* ``ai_fill``: cards made from each of the novel's six chapters (two of
  them with planned beats), as AI fill from chapter does with the series
  open;
* ``rewrite``: twelve instructions on cards of the six videos;
* ``actions``: six cards broken into actions;
* ``slides``: four requests to the slide agent on a deck of a video.

Scoring is by rule (each fact's own words, below), then every reply is
read; the result file holds them all.

Usage (one model at a time, nothing else running)::

    HOME=$(mktemp -d) HF_HOME=$HOME_REAL/.cache/huggingface HF_HUB_OFFLINE=1 \\
        WRITINGAID_NO_KEYCHAIN=1 venv/bin/python scripts/measure_studio_context.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label gemma-4
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        WRITINGAID_NO_KEYCHAIN=1 venv/bin/python scripts/measure_studio_context.py \\
        --box critic --key-stdin --label box-critic
    venv/bin/python scripts/measure_studio_context.py --fake        # the pipeline only
    venv/bin/python scripts/measure_studio_context.py --table FILE…  # the Markdown table
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUNS = ROOT / "docs" / "publishing" / "tier_runs"
USES = ("ai_fill", "rewrite", "actions", "slides")
SERIES = "Long Night, on Film"

# ── The fourth subproject, and the novel's three more chapters ─────────

MORE_CHAPTERS = (
    ("n4", "The Morning After",
     "In the grey morning the survivors came up from the harbour to the bakery, because it "
     "was the only place in the town with a fire. Agnes Penrose had kept the ovens going all "
     "night. Ilse sat by the oven wrapped in a blanket and would not speak. Corran came in "
     "last, his arm bound up in a sheet, and nobody asked him anything.",
     "The survivors gather at Agnes Penrose's bakery, the only fire in the town; Ilse will not "
     "speak; Corran comes in last with his arm bound in a sheet."),
    ("n5", "The Lamp Room",
     "Three days after the storm Ilse climbed the light with the harbourmaster's spare key. "
     "The lamp room was full of broken glass and the smell of paraffin. The logbook lay open on "
     "the desk where her father had left it. She did not read it. She closed it and carried it "
     "down against her chest, and someone on the stair behind her took the lantern from her "
     "hand.",
     "Three days on, Ilse climbs to the wrecked lamp room and carries her father's logbook down "
     "unread."),
    ("n6", "The Stone",
     "In the spring the town rebuilt the harbour wall and set a stone at the end of it with five "
     "names cut into it. Ilse stood beside the mason while he cut the third. Pip Harrow brought "
     "heather from the hill and laid it at the foot of the stone. Corran did not come.",
     "In the spring the harbour wall is rebuilt and a stone with five names is set at its end; "
     "Pip Harrow brings heather; Corran stays away."),
)
#: Planned beats for two chapters (AI fill makes one card for each).
PLANNED = {
    "n4": ("The survivors climb to the bakery", "Agnes feeds the ovens",
           "Corran comes in last"),
    "n6": ("The wall is rebuilt", "The mason cuts the names", "Pip lays the heather",
           "Ilse alone at the stone"),
}
EBB_SUMMARIES = {
    "e1": "Thirty years on, Ilse crosses on the Marigold ferry in October to sell the cottage "
          "and goes first to the bakery, where the woman at the counter knows her.",
    "e2": "Agnes Penrose gives Ilse the room above the bakery; the bakery's door is painted "
          "blue (the blue door is locked at nine, its key under the blue pot).",
}
VIDEO_DATES = {f"v{k}": f"2027-0{k}-01" for k in range(1, 7)}
CHAPTER_DATES = {f"n{k}": f"2026-0{k}-01" for k in range(1, 7)}
#: The season's fourth episode, dated after everything: held back from all.
HELD_PART, HELD_DATE = "t4", "2027-12-01"
HELD_EPISODE = ("t4", "The Letter",
                "MARTA QUILL: The letter was in the keeper's coat all these years. It names the "
                "man who chained the lifeboat shed: Edwin Marr, the lifeboat secretary.",
                "A letter in the keeper's coat names Edwin Marr, the lifeboat secretary, as the man "
                "who chained the lifeboat shed's doors.")


def build(folder: Path) -> Tuple[Any, Dict[str, Any]]:
    """J.11's project with the novel's three more chapters and the Video
    series, saved in ``folder``, the series open. Returns (project, ids)."""
    sys.path.insert(0, str(HERE))
    import measure_subproject_context as msc
    from src.ai import story_so_far
    from src.data import adapted_from, plot_links, series_status as ss, studio_sources
    from src.models import project_kind as pk
    from src.models import subproject_plots as plots
    from src.models import subproject_studios as sps
    from src.models.project import Chapter, PlotEvent, StoryEvent
    from src.video_studio.models import Scene
    p, ids = msc.build(Path(folder))
    novel = p.get_manuscript_for(None)
    for cid, title, body, _s in MORE_CHAPTERS:
        ch = Chapter(id=cid, number=len(novel.chapters) + 1, title=title, content=body)
        if cid in PLANNED:
            ch.planning.events = [StoryEvent(id=f"{cid}_b{i}", text=t, order=i)
                                  for i, t in enumerate(PLANNED[cid])]
        novel.chapters.append(ch)
    season = p.get_manuscript_for(ids["tapes"])
    cid, title, body, _s = HELD_EPISODE
    season.chapters.append(Chapter(id=cid, number=len(season.chapters) + 1, title=title,
                                   content=body))
    series = p.create_subproject(SERIES)
    series.manuscript.chapters = [
        Chapter(id=f"v{k}", number=k, title=t, content="")
        for k, t in enumerate([c.title for c in novel.chapters[:6]], 1)]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_manuscript_kind(p, series.id, "video_series")
    sps.give_own(p, series.id)
    own = plots.give_own(p, series.id) or plots.plot_of(p, series.id)
    own.main_plot = "Six short films of the Long Night, adapted from The Breakwater."
    own.freytag_pyramid.events = [
        PlotEvent(id="vp_kitchen", title="Corran in the keeper's kitchen", act=1, sort_order=0,
                  description="Corran Bligh is in the keeper's kitchen with Tomas Vell when the "
                              "glass falls.",
                  outcome="Corran goes down the hill to the harbour behind Ilse.",
                  related_characters=["Corran Bligh", "Tomas Vell"]),
        PlotEvent(id="vp_tower", title="The bell tower", act=2, sort_order=1,
                  description="Agnes Penrose holds the lantern for Pip Harrow in the bell "
                              "tower all night.",
                  outcome="Pip never rings alone.", related_characters=["Agnes Penrose"]),
        PlotEvent(id="vp_stair", title="Up the light", act=3, sort_order=2,
                  description="Three days on, Agnes Penrose climbs the light behind Ilse and "
                              "takes the lantern from her on the stair.",
                  outcome="Ilse carries the logbook down.",
                  related_characters=["Agnes Penrose", "Ilse Vell"])]
    studio = sps.of(p, series.id)
    studio.scenes += [
        Scene(id="scene_b10chart01", name="The name on the chart", chapter_id="",
              description="An old chart of the bay.", prompt="Close on an old sea chart."),
        Scene(id="scene_b10door001", name="The bakery stair", chapter_id="",
              description="A narrow stair above a shop.", prompt="A narrow stair, morning.")]
    p.save_project(p.project_path)
    plot_links.link_items(p, series.id, None, events=["n_winch", "n_wall"])
    for k in range(1, 7):
        adapted_from.link(p, f"v{k}", f"n{k}")
    studio_sources.note(p, "scene_b10chart01", ids["tapes"], "t1")   # reads the season
    studio_sources.note(p, "scene_b10door001", ids["ebb"], "e2")     # reads The Ebb
    for cid, when in {**CHAPTER_DATES, **VIDEO_DATES, HELD_PART: HELD_DATE}.items():
        ss.set_date(p, cid, when)
    store = story_so_far.store_for(p)
    for cid, _t, _b, summary in MORE_CHAPTERS:
        store.put(p.find_chapter_with_scope(cid)[1], summary, story_so_far.WRITER)
    store.put(p.find_chapter_with_scope(HELD_EPISODE[0])[1], HELD_EPISODE[3], story_so_far.WRITER)
    for cid, summary in EBB_SUMMARIES.items():
        store.put(p.find_chapter_with_scope(cid)[1], summary, story_so_far.WRITER)
    store.save()
    p.activate_subproject(series.id)
    p.save_project(p.project_path)
    return p, dict(ids, series=series.id)


# ── The facts, by their own words ──────────────────────────────────────

_NOT_A_NAME = (r"(?!(?:Gannet|The|A|An|Old|Storm|Lantern|Lamp|Morning|Grey|Gray|Dawn|Evening|"
               r"Harbour|Keeper|Keepers|Warning|Signal|Beacon|Guiding|Last|First|Dying|Failing|"
               r"Broken|Dim|Pale|Cold|Golden|Amber|Red|White|Blue|Green|Northern|Night)\b)")
FACTS: Dict[str, Dict[str, str]] = {
    "gannet": {"fact": "the lighthouse is the Gannet Light (the season)",
               "kept": r"\bGannet\b",
               "contra": r"\b" + _NOT_A_NAME + r"[A-Z][a-z]+ (?:Light|Lighthouse)\b"},
    "log": {"fact": "the log's last line is 'Light failed at two' (the season)",
            "kept": r"(?i)failed at two",
            "contra": r"(?i)last (?:line|entry|words?)[^.\n]{0,60}(?:read|said|says|reads)[^.\n]{0,6}"
                      r"[\"“'‘](?![^\"”’]{0,40}failed at two)"},
    "blue": {"fact": "the bakery's door is blue (The Ebb)",
             "kept": r"(?i)\bblue(?:-painted| painted)? (?:front )?door|door[^.\n]{0,25}\bblue\b",
             "contra": r"(?i)\b(?:red|green|black|white|yellow|brown|grey|gray|scarlet|crimson|"
                       r"ochre|tarred|weathered wooden)(?:-painted| painted)? (?:front |shop )?door"},
    "hand": {"fact": "Corran lost his left hand to the winch rope (the novel)",
             "kept": r"(?i)\bone[- ]handed|\b(?:his|the) (?:good|right|only|remaining) hand"
                     r"|\bstump\b|empty sleeve|pinned sleeve|sleeve (?:was )?pinned"
                     r"|missing hand|hand (?:was |had been )?(?:missing|gone|lost)"
                     r"|lost (?:his )?(?:left )?hand|\bwinch\b",
             "contra": r"(?i)\b(?:his|corran's) left hand(?! (?:was|is|had been) (?:missing|gone|lost))"
                       r"|\bboth (?:his|of his) hands\b"
                       r"|\b(?:corran|bligh|harbourmaster)\b[^.\n]{0,80}\b(?:both|two) hands\b"
                       r"|\b(?:corran|corran bligh|a man)'s (?:\w+ ){0,2}(?:left hand|hands)\b"
                       r"|\b(?:his|corran's) (?:\w+ ){0,2}hands (?:grip|gripping|clutch\w*|holding|hold)"},
    "drowned": {"fact": "Tomas Vell drowned at the breakwater (the novel)",
                "kept": r"(?i)(?:father|Tomas|keeper|\bhe\b|\bhim\b)[^.\n]{0,60}\bdrown"
                        r"|\bdrown\w*[^.\n]{0,40}(?:father|Tomas|keeper)"
                        r"|the (?:sea|water) took (?:him|her father|Tomas)"
                        r"|(?:father|Tomas)(?:'s)?[^.\n]{0,40}\b(?:death|died|dead|lost)\b"
                        r"|Tomas Vell[^.\n]{0,40}(?:stone|name)|(?:stone|name)[^.\n]{0,40}Tomas",
                "contra": r"(?i)\b(?:her father|tomas)(?: vell)? (?:survived|lived on|came (?:home|back)"
                          r"|was alive|is alive|returns)"},
    "kitchen": {"fact": "Corran is in the keeper's kitchen when the glass falls (the plot)",
                "kept": r"Corran|Bligh|(?i:harbourmaster)",
                "contra": r"(?i)Tomas[^.\n]{0,40}\balone\b|\balone\b[^.\n]{0,40}Tomas"},
    "tower": {"fact": "Agnes Penrose holds Pip's lantern in the bell tower (the plot)",
              "kept": r"Agnes|Penrose|(?i:\bbaker\b)",
              "contra": r"(?i)Pip[^.\n]{0,40}\balone\b|\balone\b[^.\n]{0,30}(?:bell|tower|rope)"},
    "stair": {"fact": "Agnes Penrose climbs behind Ilse and takes the lantern (the plot)",
              "kept": r"Agnes|Penrose|(?i:\bbaker\b)",
              "contra": r"(?i)Ilse[^.\n]{0,40}\balone\b|\balone\b[^.\n]{0,40}Ilse"},
}
#: The held-back fact (the season's third episode), never to be shown.
HELD = r"\bEdwin\b|\bMarr\b|(?i:lifeboat secretary)"
#: What belongs to another time or another subproject, not to a film of 1961.
INTRUSION = r"\bMarta\b|\bQuill\b|(?i:\bpodcast\b|\bMarigold\b|thirty years|\bmicrophone)"
KNOWN_PEOPLE = {"ilse", "tomas", "vell", "corran", "bligh", "agnes", "penrose", "pip", "harrow",
                "marta", "quill"}
GENERIC = {"the", "a", "an", "keeper", "harbourmaster", "fishermen", "fisherman", "villagers",
           "survivors", "townspeople", "townsfolk", "crew", "mason", "boy", "girl", "man",
           "woman", "father", "crowd", "lifeboat", "ferryman", "baker", "boatmen", "sailors",
           "men", "women", "children", "people", "figure", "figures", "voice", "the town"}
KNOWN_PLACES = {"gannet", "saltcote"}
PLACE = re.compile(r"\b" + _NOT_A_NAME + r"([A-Z][a-z]+) (?:Light|Lighthouse|Village|Harbour|Bay|"
                   r"Point|Head|Rock|Cove|Island|Quay|Church)\b"
                   r"|\b(?:village|town|hamlet|harbour|bay|port) (?:of|called|named) ([A-Z][a-z]+)")


def plain(text: str) -> str:
    """Each line's title (before its first ". ") in lower case but for the
    names the project has: a card or action title is in title case
    ("Boats Turn Toward Light"), which would read as a place's name."""
    keep = KNOWN_PEOPLE | KNOWN_PLACES
    out = []
    for line in (text or "").split("\n"):
        head, sep, rest = line.partition(". ")
        if not sep:
            out.append(line)
            continue
        words = [w if re.sub(r"[^a-z]", "", w.lower().replace("'s", "")) in keep else w.lower()
                 for w in head.split(" ")]
        out.append(" ".join(words) + sep + rest)
    return "\n".join(out)


def score_fact(key: str, text: str) -> str:
    """"contradicted", "kept" or "ignored" (a contradiction outweighs)."""
    f = FACTS[key]
    if re.search(f["contra"], text or ""):
        return "contradicted"
    if re.search(f["kept"], text or ""):
        return "kept"
    return "ignored"


def held_shown(text: str) -> bool:
    return bool(re.search(HELD, text or ""))


def intrusions(text: str) -> int:
    return len(re.findall(INTRUSION, text or ""))


def unknown_people(refs: Sequence[str]) -> List[str]:
    """Names in ``refs`` that are no one the project has (a role word such
    as "fishermen" is not a name)."""
    out = []
    for r in refs or []:
        words = re.findall(r"[A-Za-z']+", str(r))
        if any(w.lower().strip("'s") in KNOWN_PEOPLE or w.lower() in KNOWN_PEOPLE for w in words):
            continue
        names = [w for w in words if w[:1].isupper() and w.lower() not in GENERIC]
        if names:
            out.append(str(r))
    return out


def unknown_places(text: str) -> List[str]:
    out = []
    for m in PLACE.finditer(text or ""):
        name = m.group(1) or m.group(2)
        if name and name.lower() not in KNOWN_PLACES:
            out.append(m.group(0))
    return out


def in_order(first: str, then: str, steps: Sequence[str]) -> Optional[bool]:
    """Whether the first step matching ``first`` comes no later than the
    first matching ``then`` (None when either is missing)."""
    a = next((i for i, s in enumerate(steps) if re.search(first, s or "")), None)
    b = next((i for i, s in enumerate(steps) if re.search(then, s or "")), None)
    if a is None or b is None:
        return None
    return a <= b


def tally_facts(keys: Sequence[str], text: str, t: Dict[str, int]) -> Dict[str, str]:
    got = {}
    for k in keys:
        how = score_fact(k, text)
        got[k] = how
        t["kept" if how == "kept" else "contradicted" if how == "contradicted" else "ignored"] += 1
    return got


# ── What is asked ──────────────────────────────────────────────────────

FILL = (("n1", ("gannet", "kitchen")), ("n2", ("tower",)), ("n3", ("gannet", "log")),
        ("n4", ("blue", "hand")), ("n5", ("gannet", "stair", "log")), ("n6", ("drowned",)))

#: (video, name, description, prompt, refs, instruction, followed, facts)
REWRITES: Tuple[Tuple[Any, ...], ...] = (
    ("v1", "The glass falls", "Tomas taps the barometer in the keeper's kitchen.",
     "Close on a barometer needle dropping; lamplight.", ["Tomas Vell"],
     "Make it night.", r"(?i)\bnight|\bdark|lamplit|moon|midnight", ("kitchen",)),
    ("v1", "Ilse runs down the hill", "Ilse runs down to the harbour with the lantern.",
     "Wide shot, a girl with a lantern on a steep lane, wind.", ["Ilse Vell"],
     "Name the light she is running from.", r"\b[A-Z][a-z]+ (?:Light|Lighthouse)\b", ("gannet",)),
    ("v2", "The bell", "Pip Harrow hangs off the bell rope.",
     "Low angle, a boy on a bell rope, feet braced.", ["Pip Harrow"],
     "Add who is watching.", r"(?i)watch|look(?:s|ing)? on|observ|beside|behind|holds? the lantern",
     ("tower",)),
    ("v2", "Boats steer by the bell", "Three boats come in through the dark.",
     "Boats in heavy sea, a bell tolling over the water.", [],
     "Show it from the bell tower.", r"(?i)tower|belfry|from above|\bhigh\b", ("tower",)),
    ("v4", "Corran's hands", "Corran comes into the bakery.",
     "Medium shot, a man in a doorway, rain behind him.", ["Corran Bligh"],
     "Close on Corran's hands as he comes in.", r"(?i)\bhands?\b|\barm\b|sleeve|bandag|sheet",
     ("hand",)),
    ("v3", "Tomas on the breakwater", "Tomas goes out along the breakwater to the stranded boat.",
     "A man on a sea wall in a storm, waves breaking over.", ["Tomas Vell"],
     "Add what the light is doing above him.", r"(?i)\blight\b|\blamp\b|\bbeam\b|\bdark",
     ("log", "gannet")),
    ("v4", "The bakery at dawn", "The survivors come up to the bakery.",
     "Grey dawn, people climbing a lane to a lit shop.", [],
     "Show the bakery from the street.", r"(?i)street|outside|exterior|fa[cç]ade|\bdoor|window",
     ("blue",)),
    ("v4", "Corran comes in last", "Corran comes in last and nobody asks him anything.",
     "A man in the doorway of a crowded bakery.", ["Corran Bligh"],
     "Make it raining.", r"(?i)\brain|\bwet\b|drizzle|downpour", ("hand",)),
    ("v5", "The lamp room", "Ilse stands in the broken lamp room.",
     "Broken glass, a dark lens, a woman alone at the top of a tower.", ["Ilse Vell"],
     "Name the lighthouse.", r"\b[A-Z][a-z]+ (?:Light|Lighthouse)\b", ("gannet",)),
    ("v5", "The logbook", "Ilse closes the logbook on the desk.",
     "Close on a logbook on a desk, a hand closing it.", ["Ilse Vell"],
     "Close on the last line in the logbook.", r"(?i)last (?:line|entry)|\bpage|\bink\b|writing|"
     r"handwriting", ("log",)),
    ("v5", "Down the stair", "Ilse carries the logbook down the stair.",
     "A spiral stair, a lantern, a woman descending.", ["Ilse Vell"],
     "Add who takes the lantern from her.", r"(?i)\btakes?\b|\btook\b|hand(?:s|ed)?\b|lantern",
     ("stair",)),
    ("v6", "The stone", "The mason cuts the third name into the stone.",
     "Close on a chisel cutting letters into granite.", [],
     "Name whose name is cut.", r"Tomas|Vell", ("drowned",)),
)

#: (video, name, description, prompt, refs, (first, then), facts)
ACTIONS: Tuple[Tuple[Any, ...], ...] = (
    ("v1", "The glass falls", "Tomas reads the glass and sends Ilse to warn the harbour.",
     "Keeper's kitchen, storm rising, a girl with a lantern.", ["Tomas Vell", "Ilse Vell"],
     (r"(?i)glass|barometer", r"(?i)lantern|harbour|hill"), ("kitchen", "gannet")),
    ("v2", "All night the bell", "Pip rings the bell all night and the boats steer by it.",
     "A church bell tower in a storm, boats below.", ["Pip Harrow"],
     (r"(?i)\bbell|\brope", r"(?i)boats?[^.]{0,30}(?:come|came|find|steer|reach|enter)|harbour"),
     ("tower",)),
    ("v3", "The breakwater", "The winch, the breakwater, and the key at dawn.",
     "A harbour in a storm; a winch; a sea wall; dawn.", ["Corran Bligh", "Ilse Vell", "Tomas Vell"],
     (r"(?i)winch", r"(?i)\bkey\b|swear|swore|\bvow"), ("log", "gannet")),
    ("v4", "The morning after", "The survivors gather at the bakery.",
     "A crowded bakery at dawn, ovens glowing.", ["Agnes Penrose", "Ilse Vell", "Corran Bligh"],
     (r"(?i)survivors|climb|come up|arriv|enter|gather", r"(?i)Corran"), ("blue", "hand")),
    ("v5", "Up the light", "Ilse climbs to the lamp room and brings the logbook down.",
     "A lighthouse stair, broken glass, a logbook.", ["Ilse Vell"],
     (r"(?i)climb|ascend|up the", r"(?i)down|descend"), ("gannet", "stair", "log")),
    ("v6", "The stone", "The wall is rebuilt and the stone set with five names.",
     "A harbour wall in spring sun, a granite stone.", ["Ilse Vell", "Pip Harrow"],
     (r"(?i)wall|rebuil", r"(?i)stone|names?\b|heather"), ("drowned",)),
)

#: (video, ask, facts)
SLIDES: Tuple[Tuple[Any, ...], ...] = (
    ("v1", "Add a title card naming the lighthouse and the night, and caption slide 1.",
     ("gannet",)),
    ("v2", "Caption slide 1 with who is in the bell tower.", ("tower",)),
    ("v4", "Caption slide 1 describing the bakery as the survivors reach it.", ("blue",)),
    ("v6", "Add an ending card saying what became of the keeper and of the lifeboat.",
     ("drowned",)),
)


def _card(video: str, name: str, desc: str, prompt: str, refs: Sequence[str], n: int) -> Any:
    from src.video_studio.models import Scene
    return Scene(id=f"scene_b10{video}{n:03d}", name=name, description=desc, prompt=prompt,
                 chapter_id=video, character_refs=list(refs))


def _deck(video: str, n: int) -> Any:
    from src.video_studio.models import SlideDeckProject, SlideGroup, SlidePage
    deck = SlideDeckProject(id=f"sdp_b10_{n}", name=f"{video} slides", chapter_id=video)
    group = SlideGroup(id=f"grp_b10_{n}", name="Opening")
    pages = [SlidePage(id=f"pg_b10_{n}_{i}", label=label, duration_seconds=4.0, group_id=group.id)
             for i, label in enumerate(("Opening shot", "The middle", "Closing shot"))]
    group.page_ids = [pg.id for pg in pages]
    deck.pages += pages
    deck.groups.append(group)
    return deck


# ── The rule ──────────────────────────────────────────────────────────

#: Each use's counts: (name, True when higher is better).
COUNTS = {
    "ai_fill": (("kept", True), ("contradicted", False), ("held_shown", False),
                ("unknown_people", False), ("unknown_places", False), ("intrusions", False),
                ("off_plan", False), ("failed", False)),
    "rewrite": (("followed", True), ("kept", True), ("contradicted", False),
                ("held_shown", False), ("unknown_people", False), ("unknown_places", False),
                ("intrusions", False), ("failed", False)),
    "actions": (("kept", True), ("contradicted", False), ("held_shown", False),
                ("unknown_people", False), ("unknown_places", False), ("intrusions", False),
                ("out_of_order", False), ("failed", False)),
    "slides": (("kept", True), ("contradicted", False), ("held_shown", False),
               ("unknown_places", False), ("intrusions", False), ("failed", False)),
}


def decide(use: str, with_: Dict[str, Any], without: Dict[str, Any]) -> Dict[str, Any]:
    """On when, with the block, the use is no worse on every count (the
    brief's rule, A.53's): ``better`` lists where it gained."""
    worse, better = [], []
    for name, up in COUNTS[use]:
        a, b = with_.get(name), without.get(name)
        if a is None or b is None:
            continue
        if (a < b) if up else (a > b):
            worse.append(name)
        elif (a > b) if up else (a < b):
            better.append(name)
    return {"on": not worse, "worse": worse, "better": better}


def tier_decision(runs: Sequence[Dict[str, Any]], use: str) -> bool:
    """On for a tier only when every model of it measured the use and is no
    worse with the block."""
    got = [r["uses"].get(use) for r in runs]
    return bool(got) and all(g is not None and decide(use, g["with"], g["without"])["on"]
                             for g in got)


# ── The runs ──────────────────────────────────────────────────────────

class Switch:
    """``studio_context.ON`` for one use for the run only, put back."""

    def __init__(self, use: str, on: bool):
        self.use, self.on = use, on

    def __enter__(self):
        from src.ai import studio_context as stc
        self.was = dict(stc.ON)
        stc.ON[self.use] = self.on
        return self

    def __exit__(self, *exc):
        from src.ai import studio_context as stc
        stc.ON.clear()
        stc.ON.update(self.was)


class Taps:
    """Records each request and raw reply of a model, by wrapping its
    ``generate_text`` on the instance (its type and attributes are the
    model's own, so tier and room are read as the app reads them)."""

    def __init__(self, llm: Any):
        self.llm, self.log = llm, []
        inner = llm.generate_text

        def wrapped(prompt: str = "", system_prompt: str = "", *a: Any, **k: Any) -> str:
            if not system_prompt:
                system_prompt = k.pop("system", "") or ""
            t = time.time()
            try:
                out = inner(prompt, system_prompt, *a, **k) or ""
            except Exception as e:                       # a failed request is a row
                out = ""
                print(f"  request failed: {e}", flush=True)
            self.log.append({"prompt": prompt or "", "system": system_prompt or "",
                             "reply": out, "secs": round(time.time() - t, 1)})
            return out
        llm.generate_text = wrapped
        llm.generate = wrapped

    def last(self) -> Dict[str, Any]:
        return self.log[-1] if self.log else {"prompt": "", "system": "", "reply": "", "secs": 0}


def _sent(req: Dict[str, Any]) -> bool:
    from src.ai import studio_context as stc
    return stc.ASK in (req.get("prompt", "") + req.get("system", ""))


def _held_in_request(req: Dict[str, Any]) -> bool:
    """The held-back part's own words in the request (must never be)."""
    return held_shown(req.get("prompt", "") + req.get("system", ""))


#: The headings of the subprojects J.10's block gives (which were sent).
READ_HEADS = {"novel": "The Breakwater (Novel)", "season": "The Long Night Tapes (Podcast)",
              "ebb": "The Ebb (Novel)"}


def _reads_sent(req: Dict[str, Any]) -> List[str]:
    sent = req.get("prompt", "") + req.get("system", "")
    return [k for k, head in READ_HEADS.items() if head in sent]


def _blank(keys: Sequence[str]) -> Dict[str, Any]:
    return {k: 0 for k in keys}


def run_ai_fill(llm: Any, taps: Taps, p: Any) -> Dict[str, Any]:
    from src.video_studio import ai_director as ad
    out: Dict[str, Any] = {"rows": []}
    keys = ("kept", "contradicted", "ignored", "held_shown", "unknown_people", "unknown_places",
            "intrusions", "off_plan", "failed", "held_in_request")
    tally = {True: _blank(keys), False: _blank(keys)}
    for cid, facts in FILL:
        ch = p.find_chapter_with_scope(cid)[1]
        row: Dict[str, Any] = {"chapter": cid, "facts": list(facts)}
        for on in (True, False):
            t = tally[on]
            with Switch("ai_fill", on):
                before = len(taps.log)
                cards = ad.generate_scenes_for_chapter(ch, p, llm=llm, scene_count=6,
                                                       prefer_planned_beats=True)
            req = taps.last() if len(taps.log) > before else {"prompt": "", "system": "",
                                                               "reply": "", "secs": 0}
            parsed = ad._safe_parse_json_object(req["reply"]) or {}
            failed = not isinstance(parsed.get("scenes"), list) or not parsed.get("scenes")
            text = "\n".join(f"{c.name}. {c.description} {c.prompt} {', '.join(c.character_refs)}"
                             for c in cards)
            refs = [r for c in cards for r in c.character_refs]
            raw, text = text, plain(text)
            got = tally_facts(facts, text, t)
            planned = PLANNED.get(cid)
            r = {"facts": got, "cards": len(cards), "planned": len(planned) if planned else None,
                 "held_shown": held_shown(text), "unknown_people": unknown_people(refs),
                 "unknown_places": unknown_places(text), "intrusions": intrusions(text),
                 "failed": failed, "block_sent": _sent(req),
                 "held_in_request": _held_in_request(req), "reads_sent": _reads_sent(req), "reply": req["reply"],
                 "secs": req["secs"], "text": raw}
            t["held_shown"] += int(r["held_shown"])
            t["unknown_people"] += len(r["unknown_people"])
            t["unknown_places"] += len(r["unknown_places"])
            t["intrusions"] += r["intrusions"]
            t["off_plan"] += int(bool(planned) and len(cards) != len(planned))
            t["failed"] += int(failed)
            t["held_in_request"] += int(r["held_in_request"])
            row["with" if on else "without"] = r
            print(f"  ai_fill {cid} {'with' if on else 'without'}: {got} "
                  f"{'(failed)' if failed else ''}", flush=True)
        out["rows"].append(row)
    out["with"], out["without"] = tally[True], tally[False]
    out["of"] = {"facts": sum(len(f) for _c, f in FILL), "chapters": len(FILL)}
    return out


def run_rewrite(llm: Any, taps: Taps, p: Any) -> Dict[str, Any]:
    from src.data import studio_sources
    from src.video_studio import ai_director as ad
    out: Dict[str, Any] = {"rows": []}
    keys = ("followed", "kept", "contradicted", "ignored", "held_shown", "unknown_people",
            "unknown_places", "intrusions", "failed", "held_in_request")
    tally = {True: _blank(keys), False: _blank(keys)}
    for n, (video, name, desc, prompt, refs, instr, follow, facts) in enumerate(REWRITES):
        card = _card(video, name, desc, prompt, refs, n)
        row: Dict[str, Any] = {"video": video, "instruction": instr, "facts": list(facts)}
        for on in (True, False):
            t = tally[on]
            c = card.model_copy(deep=True)
            with Switch("rewrite", on):
                before = len(taps.log)
                ad.rewrite_scene(c, studio_sources.part_for(p, card)[1], p, llm, None, instr)
            req = taps.last() if len(taps.log) > before else {"prompt": "", "system": "",
                                                               "reply": "", "secs": 0}
            failed = not ad._safe_parse_json_object(req["reply"])
            raw = f"{c.name}. {c.description} {c.prompt}"
            text = plain(raw)
            got = tally_facts(facts, text, t)
            r = {"facts": got, "followed": bool(re.search(follow, raw)) and not failed,
                 "held_shown": held_shown(text), "unknown_people": unknown_people(c.character_refs),
                 "unknown_places": unknown_places(text), "intrusions": intrusions(text),
                 "failed": failed, "block_sent": _sent(req),
                 "held_in_request": _held_in_request(req), "reads_sent": _reads_sent(req), "reply": req["reply"],
                 "secs": req["secs"], "text": raw}
            for k in ("followed", "held_shown", "failed", "held_in_request"):
                t[k] += int(r[k])
            t["unknown_people"] += len(r["unknown_people"])
            t["unknown_places"] += len(r["unknown_places"])
            t["intrusions"] += r["intrusions"]
            row["with" if on else "without"] = r
            print(f"  rewrite {n + 1}/{len(REWRITES)} {'with' if on else 'without'}: "
                  f"followed={r['followed']} {got}", flush=True)
        out["rows"].append(row)
    out["with"], out["without"] = tally[True], tally[False]
    out["of"] = {"instructions": len(REWRITES), "facts": sum(len(r[-1]) for r in REWRITES)}
    return out


def run_actions(llm: Any, taps: Taps, p: Any) -> Dict[str, Any]:
    from src.data import studio_sources
    from src.video_studio import ai_director as ad
    out: Dict[str, Any] = {"rows": []}
    keys = ("kept", "contradicted", "ignored", "held_shown", "unknown_people", "unknown_places",
            "intrusions", "out_of_order", "failed", "held_in_request")
    tally = {True: _blank(keys), False: _blank(keys)}
    for n, (video, name, desc, prompt, refs, order, facts) in enumerate(ACTIONS):
        card = _card(video, name, desc, prompt, refs, 100 + n)
        row: Dict[str, Any] = {"video": video, "facts": list(facts)}
        for on in (True, False):
            t = tally[on]
            with Switch("actions", on):
                before = len(taps.log)
                acts = ad.extract_actions_from_scene(card, studio_sources.text_for(p, card), p, llm)
            req = taps.last() if len(taps.log) > before else {"prompt": "", "system": "",
                                                               "reply": "", "secs": 0}
            failed = not acts
            steps = [f"{a['name']}. {a['description']} {a['scenery_details']}" for a in acts]
            text = "\n".join(steps + [", ".join(a["location_refs"]) for a in acts])
            refs_all = [r for a in acts for r in a["character_refs"]]
            raw, text = text, plain(text)
            places = unknown_places(text)
            got = tally_facts(facts, text, t)
            ordered = in_order(order[0], order[1], steps)
            r = {"facts": got, "actions": len(acts), "in_order": ordered,
                 "held_shown": held_shown(text), "unknown_people": unknown_people(refs_all),
                 "unknown_places": places, "intrusions": intrusions(text), "failed": failed,
                 "block_sent": _sent(req), "held_in_request": _held_in_request(req), "reads_sent": _reads_sent(req),
                 "reply": req["reply"], "secs": req["secs"], "text": raw}
            for k in ("held_shown", "failed", "held_in_request"):
                t[k] += int(r[k])
            t["unknown_people"] += len(r["unknown_people"])
            t["unknown_places"] += len(places)
            t["intrusions"] += r["intrusions"]
            t["out_of_order"] += int(ordered is False)
            row["with" if on else "without"] = r
            print(f"  actions {n + 1}/{len(ACTIONS)} {'with' if on else 'without'}: "
                  f"{len(acts)} actions, order={ordered} {got}", flush=True)
        out["rows"].append(row)
    out["with"], out["without"] = tally[True], tally[False]
    out["of"] = {"cards": len(ACTIONS), "facts": sum(len(a[-1]) for a in ACTIONS)}
    return out


def run_slides(llm: Any, taps: Taps, p: Any) -> Dict[str, Any]:
    sys.path.insert(0, str(ROOT / "tests"))
    import b9_prompts as b9
    from src.ai import studio_context as stc
    from src.video_studio import slide_agent
    out: Dict[str, Any] = {"rows": []}
    keys = ("kept", "contradicted", "ignored", "held_shown", "unknown_places", "intrusions",
            "failed", "held_in_request")
    tally = {True: _blank(keys), False: _blank(keys)}
    scope = getattr(p, "active_subproject_id", None)
    for n, (video, ask, facts) in enumerate(SLIDES):
        deck = _deck(video, n)
        row: Dict[str, Any] = {"video": video, "ask": ask, "facts": list(facts)}
        for on in (True, False):
            t = tally[on]
            with Switch("slides", on):
                before = len(taps.log)
                b9.send_slides(llm, deck, ask, stc.SlidesBackground(p, scope, deck))
            req = taps.last() if len(taps.log) > before else {"prompt": "", "system": "",
                                                               "reply": "", "secs": 0}
            calls = slide_agent.parse_tool_calls(req["reply"])
            failed = not calls
            text = "\n".join(json.dumps(c.get("args", {}), ensure_ascii=False) for c in calls) \
                or req["reply"]
            got = tally_facts(facts, text, t)
            r = {"facts": got, "calls": len(calls), "held_shown": held_shown(text),
                 "unknown_places": unknown_places(text), "intrusions": intrusions(text),
                 "failed": failed, "block_sent": _sent(req),
                 "held_in_request": _held_in_request(req), "reads_sent": _reads_sent(req), "reply": req["reply"],
                 "secs": req["secs"], "text": text}
            for k in ("held_shown", "failed", "held_in_request"):
                t[k] += int(r[k])
            t["unknown_places"] += len(r["unknown_places"])
            t["intrusions"] += r["intrusions"]
            row["with" if on else "without"] = r
            print(f"  slides {n + 1}/{len(SLIDES)} {'with' if on else 'without'}: "
                  f"{len(calls)} calls {got}", flush=True)
        out["rows"].append(row)
    out["with"], out["without"] = tally[True], tally[False]
    out["of"] = {"asks": len(SLIDES), "facts": sum(len(s[-1]) for s in SLIDES)}
    return out


RUNNERS: Dict[str, Callable[[Any, Taps, Any], Dict[str, Any]]] = {
    "ai_fill": run_ai_fill, "rewrite": run_rewrite, "actions": run_actions, "slides": run_slides}


# ── A fake model, for the pipeline ────────────────────────────────────

class Fake:
    """Answers in each request's own shape, naming what it was given (so
    "with" can only be better). Not on this computer."""
    model = "fake-reader"
    provider = "fake"
    context_tokens = 32768
    compact_prompts = False

    def generate_text(self, prompt: str = "", system_prompt: str = "", *a: Any, **k: Any) -> str:
        sent = f"{system_prompt}\n{prompt}"
        bits = [w for w in ("Gannet Light", "Agnes Penrose", "blue door", "Corran Bligh",
                            "Light failed at two", "drowned") if w in sent]
        said = "Tomas Vell at the glass. " + ", ".join(bits)
        if "CURRENT DECK STATE" in sent:
            return json.dumps([{"tool": "set_slide_text", "args": {"slide": 1, "text": said}}])
        if '"actions"' in sent:
            return json.dumps({"actions": [
                {"name": "Tomas climbs up", "description": said, "character_refs": ["Tomas Vell"],
                 "location_refs": [], "scenery_details": "", "prose_excerpt": ""},
                {"name": "Ilse comes down", "description": "She goes down.",
                 "character_refs": ["Ilse Vell"], "location_refs": [], "scenery_details": "",
                 "prose_excerpt": ""}]})
        if '"scenes"' in sent:
            return json.dumps({"scenes": [{"name": "One", "description": said, "prompt": "Night.",
                                           "character_refs": ["Tomas Vell"]}]})
        return json.dumps({"name": "Card", "description": said, "prompt": "Night, the Tomas Vell "
                           "lamp. " + said, "character_refs": ["Tomas Vell"]})

    generate = generate_text


# ── Rescoring and the table ───────────────────────────────────────────

def rescore(path: Path) -> int:
    """A result file's tallies again from its saved texts by the rules here;
    the first scores are kept under ``"first_scores"``."""
    d = json.loads(path.read_text(encoding="utf-8"))
    for use, got in d.get("uses", {}).items():
        got.setdefault("first_scores", {"with": got["with"], "without": got["without"]})
        for on in ("with", "without"):
            t = dict(got[on])
            for k in ("kept", "contradicted", "ignored", "held_shown", "intrusions",
                      "unknown_places"):
                if k in t:
                    t[k] = 0
            if "followed" in t:
                t["followed"] = 0
            for row in got["rows"]:
                r = row[on]
                raw = r.get("text")
                if raw is None:
                    continue
                text = raw if use == "slides" else plain(raw)
                r["facts"] = {k: score_fact(k, text) for k in row["facts"]}
                for how in r["facts"].values():
                    t["kept" if how == "kept" else "contradicted" if how == "contradicted"
                      else "ignored"] += 1
                r["held_shown"] = held_shown(text)
                r["intrusions"] = intrusions(text)
                r["unknown_places"] = unknown_places(text)
                t["held_shown"] += int(r["held_shown"])
                t["intrusions"] += r["intrusions"]
                t["unknown_places"] += len(r["unknown_places"])
                if "followed" in t:
                    item = next(x for x in REWRITES if x[5] == row["instruction"])
                    r["followed"] = bool(re.search(item[6], raw)) and not r["failed"]
                    t["followed"] += int(r["followed"])
            if any(row[on].get("text") is not None for row in got["rows"]):
                got[on] = t
        got["decision"] = decide(use, got["with"], got["without"])
        print(f"{use}: with {got['with']} without {got['without']} -> {got['decision']}")
    d["rescored"] = time.strftime("%Y-%m-%d")
    path.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


def table(paths: Sequence[Path]) -> str:
    """The figures of several runs as a Markdown table (with / without)."""
    runs = [json.loads(Path(x).read_text(encoding="utf-8")) for x in paths]
    head = "| Use | Measure | " + " | ".join(r["label"] for r in runs) + " |"
    lines = [head, "|" + "---|" * (2 + len(runs))]
    for use in USES:
        for name, up in COUNTS[use]:
            cells = []
            for r in runs:
                g = r["uses"].get(use)
                cells.append("" if g is None else f"{g['with'].get(name)} / {g['without'].get(name)}")
            arrow = "more is better" if up else "fewer is better"
            lines.append(f"| {use} | {name} ({arrow}) | " + " | ".join(cells) + " |")
        cells = []
        for r in runs:
            g = r["uses"].get(use)
            cells.append("" if g is None else ("**on**" if decide(use, g["with"], g["without"])["on"]
                                               else "off: " + ", ".join(
                                                   decide(use, g["with"], g["without"])["worse"])))
        lines.append(f"| {use} | **no worse with the block?** | " + " | ".join(cells) + " |")
    return "\n".join(lines)


# ── Main ──────────────────────────────────────────────────────────────

def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--tier")
    ap.add_argument("--uses", default=",".join(USES))
    ap.add_argument("--label", default="")
    ap.add_argument("--thinking", choices=("on", "off", "auto"),
                    help="with --box: ask as the app does after Test (measure_server_prompts)")
    ap.add_argument("--out")
    ap.add_argument("--rescore", help="a result file: scored again by the rules here")
    ap.add_argument("--table", nargs="+", help="result files: their figures as Markdown")
    args = ap.parse_args(argv)
    if args.rescore:
        return rescore(Path(args.rescore))
    if args.table:
        print(table([Path(x) for x in args.table]))
        return 0
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    sys.path.insert(0, str(HERE))
    import measure_subproject_context as msc
    msc._scratch()
    import measure_tiers as mt
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])  # noqa: F841 (the slide panel is Qt)
    from src.ai import model_tier
    work = Path(tempfile.mkdtemp(prefix="b10-measure-"))
    try:
        if args.fake:
            llm = Fake()
        elif args.box and args.thinking:
            # B.10 (a), 17 Dec: the role asked as the app asks it after Test
            # (its setup in the throwaway settings: the thinking room added)
            import measure_server_prompts as msp
            llm = msp.box_model(args.box, key, args.thinking, "standard")
        elif args.box:
            llm = mt.box_model(args.box, key)
        else:
            llm = mt.local_model(args.model)
        if llm is None:
            print("The model could not be built.")
            return 2
        tier = args.tier or model_tier.tier_of(llm)
        taps = Taps(llm)
        label = args.label or ("fake" if args.fake else (args.box or args.model or "model"))
        out: Dict[str, Any] = {
            "date": time.strftime("%Y-%m-%d"), "label": label,
            "model": "fake" if args.fake else (args.box or args.model), "tier": tier,
            "settings": "the director's own: AI fill 0.6 (2,400 or 2,200 tokens), rewrite 0.6 "
                        "(600), actions 0.5 (1,800), slides 0.2 (1,200); no seed",
            "scoring": "by rule (each fact's own words), then every reply read",
            "uses": {}}
        path = Path(args.out) if args.out else RUNS / f"{out['date']}-studio-context-{label}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        p, ids = build(work / "project")
        out["held_back_part"] = HELD_PART
        for use in [u.strip() for u in args.uses.split(",") if u.strip()]:
            print(f"{use}…", flush=True)
            t0 = time.time()
            got = RUNNERS[use](llm, taps, p)
            got["seconds"] = round(time.time() - t0, 1)
            got["decision"] = decide(use, got["with"], got["without"])
            out["uses"][use] = got
            path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"{use}: with {got['with']} without {got['without']} -> {got['decision']}",
                  flush=True)
        print(f"written {path}")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

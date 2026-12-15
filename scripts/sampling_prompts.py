"""Invented requests for the sampling runs (piece T.3).

Six task families, **the chat's prose reply first**: about 120 chat
requests about eight invented stories, then 80 beats from a plan and
75 each of a rephrasing, a revision, a spoken script line and an
article paragraph. **Nothing here comes from the writer's projects:** the
stories, people, places and topics are made up for this file; the
passages to rephrase and revise are ``benchmark/style/marked.json``'s
(written for the benchmark, piece Q.1).

Each request is split, by its source (a request, or the passage it is
made from, so two requests on one passage never fall on both sides),
into three parts, the same every time:

* ``train``: explored, and learned from;
* ``eval``: explored, never learned from (the off-policy estimates are
  made on these);
* ``ab``: **never explored** (the live A/B runs on these only).

:func:`tasks` gives a family's :class:`~src.ai.sampling.env.Task` list
for a part; :func:`context` what its verifier needs (the passage, the
beat's plan, the story's names); :func:`verifier` the check for a run.
:data:`PROMPT_VERSION` is recorded with every run: runs made with other
wordings are never pooled (the brief's *What has changed*, X.12/X.13).

No model call. Imported by the scripts and their tests only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

#: Raised whenever a request's wording changes.
PROMPT_VERSION = "t3-1"
PARTS = ("train", "eval", "ab")
FAMILIES = ("chat", "beat", "rephrase", "revise", "script", "article")

#: For the fake engine only: each family writes on one theme (T.2b's note).
FAKE_THEME = {"chat": "sea", "beat": "forest", "rephrase": "city", "revise": "sea",
              "script": "forest", "article": "city"}

# ── eight invented stories ────────────────────────────────────────────

WORLDS: Tuple[Dict[str, Any], ...] = (
    {"title": "The Salt Ledger",
     "premise": "In a fishing town that pays its debts in salt, a young bookkeeper finds that "
                "the harbour master has been forging the tide tables.",
     "people": (("Odile Marsh", "the bookkeeper, careful and stubborn"),
                ("Brannock Hale", "the harbour master, charming and in debt"),
                ("Wen Ashby", "a net-mender who hears everything")),
     "places": ("the counting house", "the north breakwater")},
    {"title": "Lantern Hill",
     "premise": "A retired cartographer and her grandson try to map a hill that is a "
                "different height every morning.",
     "people": (("Ida Ferrow", "the cartographer, sharp and impatient"),
                ("Teo Ferrow", "her grandson, twelve and fearless"),
                ("Mr Pellam", "the surveyor sent by the council")),
     "places": ("the hill path", "Ida's cluttered workroom")},
    {"title": "The Ninth Bell",
     "premise": "In a city where every hour has its own bell, the ninth bell stops ringing "
                "and a bell-ringer's apprentice must find out who silenced it.",
     "people": (("Cass Varro", "the apprentice, quick and doubtful"),
                ("Master Quill", "the old bell-ringer, going deaf"),
                ("Neve Sallow", "a clockmaker with a grudge")),
     "places": ("the bell tower", "the clockmakers' row")},
    {"title": "Orchard of Glass",
     "premise": "A widowed farmer inherits an orchard whose apples turn to glass when "
                "anyone lies near them.",
     "people": (("Ruth Callan", "the farmer, quiet and practical"),
                ("Jory Callan", "her brother-in-law, who wants the land"),
                ("Ama Osei", "the village doctor and Ruth's friend")),
     "places": ("the orchard", "the farmhouse kitchen")},
    {"title": "The Long Winter Post",
     "premise": "Two rival postal riders are snowed in at a mountain relay station with a "
                "sealed letter neither is allowed to open.",
     "people": (("Hollis Dane", "a veteran rider, proud and tired"),
                ("Mira Kett", "a new rider, ambitious and funny"),
                ("Old Sef", "the station keeper")),
     "places": ("the relay station", "the high pass")},
    {"title": "Underneath the Market",
     "premise": "A street-food cook discovers tunnels under the night market where "
                "lost things are traded for memories.",
     "people": (("Lio Banda", "the cook, generous and reckless"),
                ("Auntie Vell", "who runs the tunnel trade"),
                ("Pip Moreno", "a pickpocket who owes Lio a favour")),
     "places": ("the night market", "the tunnel stalls")},
    {"title": "The Botanist's Daughter",
     "premise": "In a glasshouse city, a botanist's daughter must keep her late father's "
                "rarest plant alive while a collector tries to buy it.",
     "people": (("Esme Rook", "the daughter, prickly and brilliant"),
                ("Dr Anselm Grey", "the collector, polite and ruthless"),
                ("Hal Rook", "Esme's younger brother")),
     "places": ("the great glasshouse", "the seed vault")},
    {"title": "River of Small Boats",
     "premise": "On a river where families live on boats lashed together, a drought "
                "forces the flotilla to choose who must leave.",
     "people": (("Nell Arden", "the flotilla's elected voice"),
                ("Sorrel Finch", "a boat-builder who disagrees with her"),
                ("Kit Arden", "Nell's son")),
     "places": ("the lashed boats", "the dry ford")},
)


def _names(w: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    for full, _ in w["people"]:
        out.append(full)
        out += [p for p in full.split() if p[0].isupper() and p not in ("Mr", "Dr", "Old",
                                                                        "Master", "Auntie")]
    return out + [p for p in w["places"]]


CHAT_SYSTEM = (
    "You are a writing companion helping a novelist with their story. Answer in prose, "
    "plainly and warmly, without headings or lists unless asked. Keep to what the story "
    "holds; where you suggest something new, say it is a suggestion.\n\n"
    "The story: {title}. {premise}\nPeople: {people}.\nPlaces: {places}.")


def _chat_system(w: Dict[str, Any]) -> str:
    return CHAT_SYSTEM.format(title=w["title"], premise=w["premise"],
                              people="; ".join(f"{n}, {d}" for n, d in w["people"]),
                              places="; ".join(w["places"]))


#: The five kinds of chat request (the brief's step 1), three each per story.
CHAT_KINDS: Tuple[Tuple[str, int, Tuple[str, ...]], ...] = (
    ("question", 180, (
        "What do you think {a} wants most, and what is stopping {a2} from getting it?",
        "How would {b} talk about {a} to a stranger? Answer in a paragraph.",
        "What might {c} know about {place} that nobody else does?")),
    ("ideas", 250, (
        "Give me three ideas, in a short paragraph each, for a scene that tests {a}'s loyalty.",
        "Suggest some ways {b} could make things worse for {a} without seeming cruel.",
        "I need a small, strange detail about {place} that could matter later. Offer a few.")),
    ("passage", 300, (
        "Write a short passage, about 200 words, where {a} arrives at {place} at dusk.",
        "Write about 150 words of {b} and {c} arguing quietly so nobody overhears.",
        "Write a short opening paragraph for a chapter told from {c}'s side.")),
    ("explain", 200, (
        "Explain, in a paragraph or two, why a reader might trust {b} at first.",
        "Why does the premise work as a mystery? Explain briefly.",
        "Explain how {place} could reflect what {a} is feeling, in a short reply.")),
    ("advice", 250, (
        "My scene where {a} confronts {b} feels flat. How could I give it more tension?",
        "I am not sure whether to tell the next chapter from {a}'s or {c}'s point of view. "
        "What would each give me?",
        "The middle of the story drags. What could happen at {place} to lift it?")),
)


def _first(full: str) -> str:
    parts = full.split()
    return full if parts[0] in ("Mr", "Dr", "Old", "Master", "Auntie") else parts[0]


def _chat() -> List[Dict[str, Any]]:
    out = []
    for wi, w in enumerate(WORLDS):
        a, b, c = (_first(p[0]) for p in w["people"])
        for kind, length, forms in CHAT_KINDS:
            for fi, form in enumerate(forms):
                place = w["places"][(wi + fi) % 2]
                out.append({"id": f"chat-{kind}-{wi}-{fi}", "source": f"chat-{kind}-{wi}-{fi}",
                            "kind_of_request": kind, "system": _chat_system(w),
                            "prompt": form.format(a=a, a2=a, b=b, c=c, place=place),
                            "length": length, "names": _names(w), "world": wi})
    return out


# ── beats ─────────────────────────────────────────────────────────────

BEAT_SYSTEM = ("You draft a novel's prose one beat at a time. Write only the prose of the "
               "beat, in the past tense and the third person, with no title or notes. "
               "Use only the people and places named.")

BEAT_FORMS: Tuple[Tuple[str, str], ...] = (
    ("{a} finds something out of place at {place}", "{a} knows someone has been there"),
    ("{b} asks {a} for a favour", "{a} agrees, against their better judgement"),
    ("{c} warns {a} about {b}", "{a} does not believe the warning"),
    ("{a} and {b} are caught in bad weather at {place}", "they shelter together, wary"),
    ("{a} lies to {c}", "{c} pretends to believe it"),
    ("{b} makes {a} an offer", "{a} asks for a night to think"),
    ("{a} returns to {place} alone", "{a} decides to tell the truth"),
    ("{c} brings news to {a}", "{a} leaves at once"),
    ("{a} loses something precious at {place}", "{b} is the one who finds it"),
    ("{a} and {c} share a meal and an old memory", "they laugh for the first time in days"),
)


def _beats() -> List[Dict[str, Any]]:
    out = []
    k = 0
    for wi, w in enumerate(WORLDS):
        a, b, c = (_first(p[0]) for p in w["people"])
        for fi, (what, ends) in enumerate(BEAT_FORMS):
            place = w["places"][fi % 2]
            title = what.format(a=a, b=b, c=c, place=place)
            outcome = ends.format(a=a, b=b, c=c)
            people = [x for x in (a, b, c) if x in title or x in outcome]
            words = (140, 180, 220)[k % 3]
            prompt = (f"The story: {w['title']}. {w['premise']}\n"
                      f"The beat: {title}. It must end with this: {outcome}.\n"
                      f"People in it: {', '.join(people)}. Place: {place}.\n"
                      f"Write the beat in about {words} words.")
            out.append({"id": f"beat-{wi}-{fi}", "source": f"beat-{wi}-{fi}",
                        "system": BEAT_SYSTEM, "prompt": prompt,
                        "length": int(words * 1.35), "names": _names(w), "world": wi,
                        "beat": {"title": title, "description": title, "words": words,
                                 "people": people, "place": place, "outcome": outcome}})
            k += 1
    return out


# ── rephrase and revise: benchmark/style/marked.json's passages ───────

def _passages() -> List[Dict[str, str]]:
    data = json.loads((ROOT / "benchmark" / "style" / "marked.json").read_text(encoding="utf-8"))
    return [{"id": p["id"], "text": p["text"]} for p in data["passages"]]


REPHRASE_FORMS = ("Say this again more plainly, keeping its meaning",
                  "Say this again in fewer words, keeping every fact",
                  "Say this again so it reads more smoothly aloud, keeping its meaning")
REVISE_FORMS = ("Revise this passage to tighten it: cut what is not needed",
                "Revise this passage so its verbs are stronger and its adverbs fewer",
                "Revise this passage so its sentences vary more in length and rhythm")
REWRITE_SYSTEM = ("You rewrite a writer's passage as asked. Reply with the rewritten passage "
                  "only, in the same person and tense, with no notes. Add no new facts.")


def _rewrites(family: str) -> List[Dict[str, Any]]:
    ps = _passages()
    mine = ps[0::2][:25] if family == "rephrase" else ps[1::2][:25]
    forms = REPHRASE_FORMS if family == "rephrase" else REVISE_FORMS
    out = []
    for p in mine:
        n = len(p["text"].split())
        for fi, form in enumerate(forms):
            out.append({"id": f"{family}-{p['id']}-{fi}", "source": f"{family}-{p['id']}",
                        "system": REWRITE_SYSTEM, "prompt": f"{form}:\n\n{p['text']}",
                        "length": max(30, int(n * 1.4)), "original": p["text"],
                        "names": []})
    return out


# ── spoken script lines and article paragraphs ────────────────────────

SCRIPT_TOPICS: Tuple[Tuple[str, str], ...] = (
    ("how lighthouses were kept before electricity", "Every night for two hundred years, "
     "someone climbed those stairs."),
    ("why sourdough starters can live for decades", "The jar on my counter is older than "
     "my car."),
    ("the history of the humble paperclip", "It is the smallest machine on your desk."),
    ("how bees decide where to build a new hive", "Ten thousand bees, and not one of them "
     "is in charge."),
    ("what makes a good walking route in a city", "Most of us walk the same ten streets "
     "for years."),
    ("how mapmakers once drew coastlines they had never seen", "Some of the most famous "
     "maps were guesses."),
    ("why some songs get stuck in your head", "You know the feeling: one line, over and "
     "over."),
    ("how a small museum chooses what to show", "Behind every glass case is an argument."),
)
SCRIPT_STEPS = ("Write the narrator's next line, which says why this matters today",
                "Write the next line, which gives one surprising fact",
                "Write the next line, which asks the viewer a question and answers it",
                "Write the next line, which tells a tiny story of one person",
                "Write the next line, which explains how it works in plain words",
                "Write the next line, which sets up what comes after the break",
                "Write the next line, which corrects a common mistake people make",
                "Write the next line, which compares it to something everyday",
                "Write the closing line of this part, which sums it up warmly",
                "Write the next line, which slows down and describes one sound or sight")
SCRIPT_SYSTEM = ("You write lines of a script for a short spoken video, to be read aloud by "
                 "one narrator. Reply with the line only: no stage directions, headings or "
                 "quotation marks. Plain words, natural rhythm.")

ARTICLE_TOPICS: Tuple[Tuple[str, str], ...] = (
    ("a town library that lends tools as well as books", "a local newspaper"),
    ("why community gardens fail in their second year", "a magazine for volunteers"),
    ("the return of the night train in Europe", "a travel section"),
    ("how to repair a wooden chair rather than replace it", "a home magazine"),
    ("what a small bakery learned from opening at dawn", "a business column"),
    ("the case for quieter public spaces", "an opinion page"),
    ("a school that teaches children to read maps outdoors", "an education newsletter"),
    ("how weather forecasters talk about uncertainty", "a science section"),
)
ARTICLE_ANGLES = ("Write the opening paragraph, which draws the reader in with a scene",
                  "Write a paragraph that explains the main idea plainly",
                  "Write a paragraph that gives the strongest argument against it, fairly",
                  "Write a paragraph built around one invented but typical example",
                  "Write a paragraph about what it costs and who pays",
                  "Write a paragraph about what happens next",
                  "Write the closing paragraph, which ends on a concrete image",
                  "Write a paragraph on what most people get wrong about it",
                  "Write a paragraph about how it started",
                  "Write a paragraph that answers a reader's likely question")
ARTICLE_SYSTEM = ("You write paragraphs of articles. Reply with the paragraph only, no "
                  "headline or notes. Do not invent quotations from real people or real "
                  "statistics; keep invented examples clearly typical.")


def _scripts() -> List[Dict[str, Any]]:
    out = []
    for ti, (topic, before) in enumerate(SCRIPT_TOPICS):
        for si, step in enumerate(SCRIPT_STEPS):
            out.append({"id": f"script-{ti}-{si}", "source": f"script-{ti}-{si}",
                        "system": SCRIPT_SYSTEM, "kind": "spoken",
                        "prompt": (f"The video is about {topic}. The line before: “{before}”\n"
                                   f"{step}, in about 50 words."), "length": 70, "names": []})
    return out[:75]


def _articles() -> List[Dict[str, Any]]:
    out = []
    for ti, (topic, venue) in enumerate(ARTICLE_TOPICS):
        for ai, angle in enumerate(ARTICLE_ANGLES):
            out.append({"id": f"article-{ti}-{ai}", "source": f"article-{ti}-{ai}",
                        "system": ARTICLE_SYSTEM, "kind": "article",
                        "prompt": (f"The article is about {topic}, for {venue}.\n"
                                   f"{angle}, in about 120 words."), "length": 165,
                        "names": []})
    return out[:75]


_BUILD: Dict[str, Callable[[], List[Dict[str, Any]]]] = {
    "chat": _chat, "beat": _beats, "rephrase": lambda: _rewrites("rephrase"),
    "revise": lambda: _rewrites("revise"), "script": _scripts, "article": _articles}
_CACHE: Dict[str, List[Dict[str, Any]]] = {}


def items(family: str) -> List[Dict[str, Any]]:
    """Every invented request of ``family``, each with its ``part``."""
    if family not in _BUILD:
        raise KeyError(family)
    if family not in _CACHE:
        rows = _BUILD[family]()
        sources = sorted({r["source"] for r in rows})
        # the same split every time: by source, three of five to train, one each to eval, ab
        part_of = {s: PARTS[min(2, max(0, (i % 5) - 2))] for i, s in enumerate(sources)}
        for r in rows:
            r["part"] = part_of[r["source"]]
            r["family"] = family
        _CACHE[family] = rows
    return [dict(r) for r in _CACHE[family]]


def _task(r: Dict[str, Any], *, fake: bool = False) -> Any:
    from src.ai.sampling.env import Task
    return Task(id=r["id"], task=r["family"], prompt=r["prompt"], length=int(r["length"]),
                max_tokens=int(round(r["length"] * 2.5)), kind=r.get("kind", "written"),
                system=r.get("system", ""), theme=FAKE_THEME[r["family"]] if fake else "")


def tasks(family: str, parts: Sequence[str] = ("train", "eval"), *, fake: bool = False
          ) -> List[Any]:
    """The family's tasks in the given parts (the explored parts by default)."""
    return [_task(r, fake=fake) for r in items(family) if r["part"] in parts]


def by_id(family: str) -> Dict[str, Dict[str, Any]]:
    return {r["id"]: r for r in items(family)}


def part_of(family: str, task_id: str) -> str:
    return by_id(family)[task_id]["part"]


def context(row: Dict[str, Any]) -> Dict[str, Any]:
    """What ``verify.verify`` needs for this request (never the writer's)."""
    fam = row["family"]
    names = list(row.get("names") or [])
    if fam == "beat":
        from src.ai.draft_checks import Beat
        b = row["beat"]
        return {"beat": Beat(title=b["title"], description=b["description"], words=b["words"],
                             people=list(b["people"]), place=b["place"], outcome=b["outcome"]),
                "known_names": names,
                "brief": SimpleNamespace(person="third", tense="past", project=None,
                                         private=())}
    if fam in ("rephrase", "revise"):
        return {"original": row["original"], "known_names": names}
    return {}


def verifier(family: str) -> Callable[[Any, str, str], Any]:
    """``verifier(task, text, finish)`` for :class:`SamplingEnv`: the
    family's checks (``verify.verify``) with what each request needs; no
    project, so nothing private is read."""
    from src.ai.sampling import verify
    rows = by_id(family)

    def check(task: Any, text: str, finish: str) -> Any:
        row = rows.get(getattr(task, "id", ""), {"family": family})
        return verify.verify(family, text, finish=finish, private=(), avoid=(),
                             **context(row))
    return check


def counts() -> Dict[str, Dict[str, int]]:
    out: Dict[str, Dict[str, int]] = {}
    for f in FAMILIES:
        rows = items(f)
        out[f] = {p: sum(1 for r in rows if r["part"] == p) for p in PARTS}
    return out


if __name__ == "__main__":
    for fam, c in counts().items():
        print(fam, c)

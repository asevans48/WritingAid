"""The Studio's four writing requests, for B.9's byte-for-byte test (not a
test file).

``capture(folder)`` builds, with a fake model that records what it is
sent, each request B.9 may add the Studio's background to:

* ``ai_fill_prose`` and ``ai_fill_beats``: AI fill from chapter
  (``ai_director.generate_scenes_for_chapter``, from the prose and from
  the part's planned beats);
* ``rewrite``: a card's rewrite (``rewrite_scene``, given the part
  ``studio_sources.part_for`` finds, as the Studio's callback does);
* ``actions``: a card broken into actions (``extract_actions_from_scene``,
  given ``studio_sources.text_for``, as the scene editor does);
* ``slides``: the slide agent's request (its system prompt from
  ``slide_agent.build_agent_system_prompt`` and the writer's line).

On two projects: B.1's ``novel_studio`` (one subproject) and
:func:`build`, B.1's ``hybrid_studio`` made rich (invented text only):
The Fall with a Studio and a plot of its own, a linked plot event, cards
linked, a card copied and a card's text from another subproject, an
Adapted from source, a journalism subproject read by hand with private
values planted, publish dates. The copies saved before B.9 are in
``tests/data/b9_studio_before.json``.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
SAVED = HERE / "data" / "b9_studio_before.json"

FALL = "c813eea4"          # The Fall: f1, f2 (cards b2, b3)
RETURN = "8f435532"        # The Return: r1, r2 (card b4)
TALK = "de8f27d6"          # Harbour Talk, a podcast: e1, e2
B1, B2, B3, B4 = "scene_b00000001", "scene_b00000002", "scene_b00000003", "scene_b00000004"
TAPE_CARD = "scene_b9tape0001"     # The Fall's card under an empty part, its text Harbour Talk's
#: Planted, and never to reach a model (a source's contact and notes, an
#: off-the-record source's notes, a reader's name, a later part's words).
PRIVATE = ("ledger.source@example.org", "met him at the weir at dawn",
           "the clerk who copied the minutes", "Priya Navarro", "the harbourmaster lived")
INSTRUCTION = "Sharper visual language."
SLIDES_ASK = "Add a title card 'The Tape' and caption slide 1."


class Recorder:
    """A fake model: records each request and answers with nothing the
    director can use (so it falls back as it would)."""
    model = "fake-recorder"
    provider = "fake"
    context_tokens = 32768
    compact_prompts = False

    def __init__(self, reply: str = "{}") -> None:
        self.sent: List[Dict[str, Any]] = []
        self.reply = reply

    def generate_text(self, prompt: str = "", system_prompt: str = "", *a: Any, **k: Any) -> str:
        if not system_prompt:
            system_prompt = k.get("system", "") or ""
        self.sent.append({"system": system_prompt or "", "prompt": prompt or "",
                          "max_tokens": int(k.get("max_tokens", 0) or 0)})
        return self.reply

    generate = generate_text


def _copy(folder: Path, name: str) -> Path:
    shutil.copytree(BEFORE / name, folder / name)
    return next((folder / name).glob("*.writerproj"))


def _cast(p: Any) -> None:
    from src.models.project import Character
    from src.models.worldbuilding_objects import Place, PlaceType
    p.characters = [
        Character(id="ch_walt", name="Walt", character_type="major",
                  physical_description="A fisherman in a yellow oilskin, grey beard.",
                  personality="Patient, says little."),
        Character(id="ch_host", name="Mara", character_type="protagonist",
                  physical_description="Headphones round her neck, ink on her fingers.")]
    p.worldbuilding.places = [Place(id="pl_pier", name="The pier", place_type=PlaceType.TOWN,
                                    description="Rotten boards over black water.",
                                    atmosphere="Gulls and diesel.")]


def build(folder: Path) -> Tuple[Any, Dict[str, str]]:
    """The rich hybrid (saved). Returns the project and the ids made."""
    from src.ai import subproject_context as sc
    from src.data import (adapted_from, plot_links, series_status as ss, sources_store,
                          studio_cards, studio_links, studio_sources)
    from src.models import project_kind as pk
    from src.models import subproject_plots as plots
    from src.models import subproject_studios as sps
    from src.models.project import (Chapter, PlotEvent, StoryEvent, Subplot, WriterProject)
    from src.video_studio.models import Scene

    path = _copy(folder, "hybrid_studio")
    p = WriterProject.load_project(str(path))
    _cast(p)
    fall = p.get_subproject(FALL)
    tape = Chapter(id="f3", number=3, title="The Tape", content="")      # an empty part
    fall.manuscript.chapters.append(tape)
    f1 = fall.manuscript.chapters[0]
    f1.planning.characters_featured = ["Walt"]
    f1.planning.locations = ["The pier"]
    f2 = fall.manuscript.chapters[1]
    f2.planning.events = [StoryEvent(id="se1", text="The phone rings", order=0,
                                     description="Mara picks up on the third ring."),
                          StoryEvent(id="se2", text="Walt's voice", order=1)]
    ledger = p.create_subproject("The Ledger")
    ledger.manuscript.chapters = [
        Chapter(id="j1", number=1, title="Who Sold the Water",
                content="The council voted 5-2 on Tuesday to sell the reservoir.")]
    ledger.manuscript.chapters[0].planning.description = (
        f"Call {PRIVATE[0]}; {PRIVATE[1]}; Priya Navarro said it drags.")
    p._normalize_manuscript_roots()
    p.save_project(str(path))
    pk.set_manuscript_kind(p, ledger.id, "journalism")
    sources_store.add(p, "Tom Reed", "person", about="Water office clerk",
                      reach=PRIVATE[0], notes=PRIVATE[1])
    sources_store.add(p, "A council employee", "person", on_record=False, notes=PRIVATE[2])

    # The Fall: a Studio and a plot of its own; one event of the first's plot linked.
    sps.give_own(p, FALL)
    sps.give_own(p, RETURN)
    p.story_planning.main_plot = "A cold case reopens when the tide gives back a truck."
    p.story_planning.freytag_pyramid.events = [
        PlotEvent(id="m1", title="The truck in the mud", act=1,
                  description="Low water shows the cab.", outcome="The case is open again.",
                  related_characters=["Walt"])]
    own = plots.give_own(p, FALL)
    own.freytag_pyramid.events = [
        PlotEvent(id="fe1", title="The caller who knew the keeper", act=1,
                  description="A listener rings in.", outcome="The keeper's name is out."),
        PlotEvent(id="fe2", title="Walt on the pier", act=1, description="He waits.",
                  outcome="He says nothing.", related_characters=["Walt"])]
    own.subplots = [Subplot(id="fs1", title="The producer's doubts",
                            description="Whether to air the second tape.")]
    st = sps.of(p, FALL)
    st.scenes.append(Scene(id=TAPE_CARD, name="The tape plays", chapter_id="f3",
                           description="The reels turn.", prompt="Close on tape reels."))
    p.save_project(str(path))
    plot_links.link_items(p, FALL, None, events=["m1"])
    studio_links.link(p, FALL, None, cards=[B1])                 # cards linked from the first
    studio_cards.copy_in(p, RETURN, [B4], FALL)                  # a card copied from The Return
    studio_sources.note(p, TAPE_CARD, TALK, "e1")                # a card's text from Harbour Talk
    adapted_from.link(p, "f3", "c2")                             # The Tape is adapted from Ash Road
    sc.set_reads(p, FALL, ledger.id, True)                       # the journalism read by hand
    ss.set_date(p, "f3", "2026-02-01")                           # the part worked on
    ss.set_date(p, "c1", "2026-03-01")                           # later: held back
    ss.set_date(p, "c2", "2026-01-01")                           # earlier: given
    p.activate_subproject(FALL)
    p.save_project(str(path))
    return p, {"ledger": ledger.id}


def _deck(chapter_id: str) -> Any:
    from src.video_studio.models import SlideDeckProject, SlideGroup, SlidePage
    deck = SlideDeckProject(id="sdp_b9", name="The Tape, slides", chapter_id=chapter_id)
    group = SlideGroup(id="grp_b9", name="Opening")
    page = SlidePage(id="pg_b9", label="Reels", duration_seconds=4.0, group_id=group.id)
    group.page_ids = [page.id]
    deck.pages.append(page)
    deck.groups.append(group)
    return deck


def _as_dict(sent: Any) -> Dict[str, Any]:
    """A recorded request as {"system", "prompt", "max_tokens"} (this
    module's recorder, or the sweep's)."""
    if isinstance(sent, dict):
        return dict(sent)
    return {"system": sent.system or "", "prompt": sent.prompt or "",
            "max_tokens": int(sent.max_tokens or 0)}


def send_slides(rec: Any, deck: Any, ask: str, background: Any = None) -> None:
    """The slide agent's request as its panel's worker sends it."""
    from src.ui.video_studio.slide_agent_panel import _AgentWorker
    from src.video_studio import slide_agent
    w = _AgentWorker(lambda: rec, ask, slide_agent.build_agent_system_prompt(deck), background)
    w.run()                                   # in this thread: no event loop needed


def requests(p: Any, card_id: str, fill_prose: Any, fill_beats: Any, *, llm: Any = None,
             slides_send: Any = None) -> Dict[str, Dict[str, Any]]:
    """The five requests (each the first the director sends) on ``p``."""
    from src.data import studio_sources
    from src.models import subproject_studios as sps
    from src.video_studio import ai_director as ad
    from src.video_studio import slide_agent
    out: Dict[str, Dict[str, Any]] = {}

    def one(name, fn):
        rec = llm if llm is not None else Recorder()
        rec.sent.clear()
        fn(rec)
        out[name] = _as_dict(rec.sent[0]) if rec.sent else {}

    one("ai_fill_prose", lambda r: ad.generate_scenes_for_chapter(
        fill_prose, p, llm=r, prefer_planned_beats=False))
    one("ai_fill_beats", lambda r: ad.generate_scenes_for_chapter(
        fill_beats, p, llm=r, prefer_planned_beats=True))
    _scope, card = sps.find_card(p, card_id)

    def rewrite(r):
        ad.rewrite_scene(card.model_copy(deep=True), studio_sources.part_for(p, card)[1], p, r,
                         None, INSTRUCTION)
    one("rewrite", rewrite)
    one("actions", lambda r: ad.extract_actions_from_scene(
        card, studio_sources.text_for(p, card), p, r))
    deck = _deck(getattr(card, "chapter_id", "") or "")
    if slides_send is not None:
        rec = llm if llm is not None else Recorder()
        rec.sent.clear()
        slides_send(rec, deck, SLIDES_ASK)
        out["slides"] = _as_dict(rec.sent[0]) if rec.sent else {}
    else:
        out["slides"] = {"system": slide_agent.build_agent_system_prompt(deck),
                         "prompt": SLIDES_ASK, "max_tokens": 1200}
    return out


def capture(folder: Path) -> Dict[str, Dict[str, Dict[str, Any]]]:
    """Every case's requests, keyed by case then request."""
    from src.models.project import WriterProject
    folder = Path(folder)
    novel_dir = folder / "novel"
    novel_dir.mkdir(parents=True, exist_ok=True)
    novel = WriterProject.load_project(str(_copy(novel_dir, "novel_studio")))
    _cast(novel)
    c2 = novel.manuscript.chapters[1]
    from src.models.project import StoryEvent
    c2.planning.events = [StoryEvent(id="ne1", text="The water goes out", order=0)]
    cases = {"novel": requests(novel, "scene_a00000003", novel.manuscript.chapters[0], c2)}
    hyb_dir = folder / "hybrid"
    hyb_dir.mkdir(parents=True, exist_ok=True)
    p, _ids = build(hyb_dir)
    fall = p.get_subproject(FALL).manuscript.chapters
    cases["hybrid"] = requests(p, TAPE_CARD, fall[0], fall[1])
    return cases


def main() -> None:
    import tempfile
    from src.data import safe_store, studio_links
    runs = []
    for _ in range(2):
        safe_store._reset_for_tests()
        studio_links.forget_cache()
        with tempfile.TemporaryDirectory() as d:
            runs.append(capture(Path(d)))
    if runs[0] != runs[1]:
        raise SystemExit("two captures differ")
    SAVED.parent.mkdir(parents=True, exist_ok=True)
    SAVED.write_text(json.dumps(runs[0], indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"saved {SAVED}")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    main()

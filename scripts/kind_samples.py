"""Sample projects of each kind for F.15's sweep (the harness, the safety
check's tests and the end-to-end paths).

``build(kind, folder)`` saves a made-up project of ``kind`` in ``folder``
(never the writer's) with what phase F added for it, written through the
app's own stores:

* every kind: a main manuscript of three chapters and a novella of one
  ("Episode 12" titles are long enough to test the fit), each kind's words,
  a final sweep's record and an Improve window's notes;
* Video series and Podcast: a script with headings, cues and speakers, a
  pace and length targets, a chapter's video in the Studio (a tiny file),
  and the package's title;
* a true story (Editorial series, Journalism, and the Video series, ticked
  "A true story" as F.0 asked): sources with private details, words linked
  to one and a claim left unlinked, People's fields and dated events;
* Editorial series and Journalism: an article with a standfirst, pull
  quotes and a date (the Article package);
* every kind but a Novel: a published part with a link and a date (the
  series page).

``build_hybrid(folder)`` (G.1) saves a Novel project whose novellas have
kinds of their own: the novel, "The Fall" as a podcast season and "Night
Shift: the series" as a video series, sharing one world and characters.

``LONG_WORD`` (20 letters) is a renamed word, set on the Journalism sample's
novella word, so the screens are swept with a long word too.

No Qt is needed to build a sample (the video is copied in without ffprobe).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

KINDS = ("novel", "video_series", "podcast", "editorial_series", "journalism")
NEW_KINDS = KINDS[1:]
TRUE_STORIES = ("video_series", "editorial_series", "journalism")
LONG_WORD = ("Investigative series", "Investigative series")     # 20 letters, one and many
PRIVATE = ("555 0134 ext", "behind the boathouse", "never name her")   # must never be printed

SCRIPT = ("## Cold open\n"
          "NARRATOR: Nobody saw the truck leave the pier that night.\n"
          "[B-ROLL: the pier at night, rain on the boards]\n"
          "WALT: I told them twice. [MUSIC: low drone fades in] Nobody wrote it down.\n"
          "## The call\n"
          "HOST: Welcome back. The call log tells a different story.\n"
          "The council voted 5–2 on Tuesday to sell the pier to a private operator.\n"
          "[AD BREAK]\n"
          "HOST: The sale is worth $40 million, the largest in the county's history.\n")
ARTICLE = ("The council voted 5–2 on Tuesday to sell the reservoir to a private operator, "
           "the third sale of public water in the county this year.\n"
           "“We were told it was routine,” said Councillor Ana Shaw.\n"
           "## What the contract says\n"
           "The sale is worth $40 million, the largest in the county's history.\n"
           "Nobody on the council had read the 2025 audit before the vote.\n")
NOVEL = ("The rain kept on. Mara Venn walked to the end of the pier and waited for the "
         "lights to go out.\n\n\"You came,\" Walt said.\n")
TITLES = ("Cold Case", "Episode 12: The Night the Harbour Lanterns Burned Down", "Ash Road")
HYBRID_NOVEL_TITLE = "Chapter 12: The Night the Harbour Lanterns Burned Down"


def text_for(kind: str) -> str:
    if kind in ("video_series", "podcast"):
        return SCRIPT
    if kind in ("editorial_series", "journalism"):
        return ARTICLE
    return NOVEL


def build(kind: str, folder: Path, name: str = "Night Shift") -> Any:
    """A saved sample project of ``kind`` in ``folder`` (created)."""
    from src.models import project_kind as pk
    from src.models.project import Chapter, Character, Manuscript, PlotEvent, WriterProject
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name=name, manuscript=Manuscript(title=name))
    p.project_path = str(folder / f"{name}.writerproj")
    body = text_for(kind)
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, title=t, content=body)
                             for i, t in enumerate(TITLES, 1)]
    sp = p.create_subproject("The Fall")
    sp.manuscript.chapters = [Chapter(id="f1", number=1, title="Low Tide", content=body)]
    p._normalize_manuscript_roots()
    p.characters = [Character(id="walt", name="Walt Ober", character_type="supporting"),
                    Character(id="host", name="Host", character_type="minor")]
    p.story_planning.freytag_pyramid.events = [
        PlotEvent(id="e1", title="The pier is sold"),
        PlotEvent(id="e2", title="The audit is found", stage="climax")]
    pk.set_kind(p, kind)
    if kind in ("video_series",):
        pk.set_true_story(p, True)
    if kind == "journalism":
        pk.set_word(p, "novella", *LONG_WORD)
    p.save_project(p.project_path)
    _side_files(p, kind, folder)
    p.save_project(p.project_path)
    return p


HYBRID = (("The Fall", "podcast"), ("Night Shift: the series", "video_series"))


def build_hybrid(folder: Path, name: str = "Night Shift") -> Any:
    """A saved Novel project with a podcast season and a video series (G.1)."""
    from src.models import project_kind as pk
    from src.models.project import Chapter
    p = build("novel", folder, name)
    # G.19: the novel's long title in a novel's words ("Episode 12: …" read as
    # a podcast's part to G.12 and G.15); as long, so the fit is still tried.
    p.manuscript.chapters[1].title = HYBRID_NOVEL_TITLE
    sp = p.subprojects[0]
    sp.manuscript.chapters = [Chapter(id=f"f{i}", number=i, title=t, content=SCRIPT)
                              for i, t in enumerate(("Low Tide", "The Call Log"), 1)]
    video = p.create_subproject(HYBRID[1][0])
    video.manuscript.chapters = [Chapter(id="v1", number=1, title="Trailer", content=SCRIPT)]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_manuscript_kind(p, sp.id, HYBRID[0][1])
    pk.set_manuscript_kind(p, video.id, HYBRID[1][1])
    return p


def _side_files(p: Any, kind: str, folder: Path) -> None:
    from src.data import improve_notes, sweep_record
    sid = sweep_record.start(p, None)
    sweep_record.add_change(p, None, sid, {"chapter_id": "c1", "before": "teh", "after": "the"})
    improve_notes.append(p, None, "c1", {"tab": "suggestions", "notes": ["Tighten the open."]})
    if kind == "novel":
        return
    from src.data import series_status as ss
    ss.set_status(p, "c1", ss.PUBLISHED)
    ss.set_link(p, "c1", "https://example.com/night-shift/cold-case")
    ss.set_date(p, "c1", "2026-11-20")
    if kind in ("video_series", "podcast"):
        from src.data import runtime
        runtime.set_pace(p, 160)
        runtime.set_target(p, "chapter", 18, 25)
        from src.data import submission_store as store
        from src.ai import media_package as mp
        store.set_text(p, store.chapter_scope("c1"), mp.DOCS[kind][0], "Who moved the truck?")
        _video(p, folder)
    if kind in TRUE_STORIES:
        _true_story(p)
    if kind in ("editorial_series", "journalism"):
        from src.ai import article_package as ap
        from src.data import submission_store as store
        scope = store.chapter_scope("c1")
        store.set_text(p, scope, ap.STANDFIRST, "Why a county sold its water, and who knew.")
        store.set_text(p, scope, ap.PULL, "“We were told it was routine,” said Councillor Ana Shaw.")
        store.set_text(p, scope, ap.DATE, "20 November 2026")


def _video(p: Any, folder: Path) -> None:
    from src.video_studio import chapter_video as cv
    probe = cv._probe
    cv._probe = lambda path: 0.0                  # no ffprobe
    try:
        clip = folder / "my videos" / "Night Shift trailer, the long cut.mp4"
        clip.parent.mkdir(exist_ok=True)
        clip.write_bytes(b"sample")
        cv.add_video(p, clip, p.manuscript.chapters[1], in_main=True, name="Trailer")
    finally:
        cv._probe = probe


def _true_story(p: Any) -> None:
    from src.data import people_timeline as pt
    from src.data import source_links as sl
    from src.data import sources_store as store
    shaw = store.add(p, "Ana Shaw", "person", about="Councillor, interviewed 12 Nov",
                     reach=PRIVATE[0], notes=PRIVATE[1])
    store.add(p, "A council employee", "person", about="Works in the water office",
              on_record=False, notes=PRIVATE[2])
    store.add(p, "2025 water audit", "document", about="Ashford County audit, section 4")
    ch = p.manuscript.chapters[0]
    quote = "The council voted 5–2 on Tuesday"
    sl.make(ch, shaw, quote, 1 if quote in ch.content.splitlines()[0] else 7)
    pt.set_person(p, "walt", role="Fisherman who saw the truck", on_record="yes",
                  source=shaw["id"], say_as="WALT OH-ber")
    pt.set_event(p, "e1", date="2026-11-18", chapters=["c1"])
    pt.set_event(p, "e2", date="2026-11-24", chapters=["c3"])


def side_files(p: Any) -> Dict[str, Path]:
    """The sample's side files that exist: name → path."""
    from src.data.state_files import own_path
    out = {}
    for name in ("kind", "sources", "submission", "final_sweep", "improve_notes", "readers",
                 "readiness"):
        path = own_path(p, name, name)
        if path.exists():
            out[name] = path
    return out

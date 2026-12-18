#!/usr/bin/env python3
"""B.1: three projects saved by the code as it was before phase B.

Phase B's proof that "a project from before opens unchanged"
(docs/publishing/subproject_studios.md, rule 13) opens a copy of one of
these. Run once, before any phase B code changes, into
``tests/fixtures/before_phase_b/``:

* ``novel_studio``: a Novel with no subprojects and a full Studio: cards tied
  to chapters and to none, lines, a chapter deck, a slide deck, a video
  editor session, two character references, a style, a part last worked on,
  and one chapter video (F.10);
* ``hybrid_studio``: a Novel with two novellas and a podcast, cards tied to
  parts of each, a line between cards of two subprojects, and an episode's
  own video;
* ``novel_no_studio``: a Novel that never opened the Studio.

The clips and pictures are files a few bytes long; nothing runs ffmpeg.

``expected/`` holds what the code before phase B writes for one edit on a
copy of ``hybrid_studio`` (a card added while a novella is open), so a test
can show this code writes the same bytes. ``made.json`` names the commit the
code was at and whether the working tree held uncommitted work. All made up.

Usage::

    HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen venv/bin/python scripts/make_before_phase_b.py
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
OUT = ROOT / "tests" / "fixtures" / "before_phase_b"
WHEN = datetime(2026, 12, 16, 9, 0, 0)


def _card(root: Path, card_id: str, name: str, chapter_id, col: int, row: int,
          *, clip: bool = True, picture: bool = False):
    from src.video_studio.models import ActionImage, Scene, SceneAction, VideoClip
    s = Scene(id=card_id, name=name, description=f"{name}, in the rain.",
              prompt=f"{name}, wide shot, night", chapter_id=chapter_id,
              grid_col=col, grid_row=row, created_at=WHEN, updated_at=WHEN,
              source_prose="The rain kept on.")
    folder = root / "scenes" / card_id
    if clip:
        folder.mkdir(parents=True, exist_ok=True)
        f = folder / "clip_1.mp4"
        f.write_bytes(b"mp4")
        s.add_clip(VideoClip(id=f"clip_{card_id[-6:]}", file_path=str(f), backend="upload",
                             duration_seconds=4.0, created_at=WHEN))
    if picture:
        folder.mkdir(parents=True, exist_ok=True)
        f = folder / "still_1.png"
        f.write_bytes(b"png")
        s.mode = "slideshow"
        s.actions = [SceneAction(id=f"act_{card_id[-6:]}", name="Mara waits", order=0,
                                 created_at=WHEN, updated_at=WHEN,
                                 images=[ActionImage(id=f"img_{card_id[-6:]}",
                                                     file_path=str(f), created_at=WHEN)])]
    return s


def _chapter_video(p, chapter, folder: Path, name: str):
    from src.video_studio import chapter_video as cv
    probe = cv._probe
    cv._probe = lambda path: 0.0                  # no ffprobe
    try:
        clip = folder / "my videos" / f"{name}.mp4"
        clip.parent.mkdir(exist_ok=True)
        clip.write_bytes(b"sample")
        kw = {"in_main": True} if p.active_subproject_id is None else {}
        return cv.add_video(p, clip, chapter, name=name, **kw)[0]
    finally:
        cv._probe = probe


def novel_studio(folder: Path):
    from src.models.project import Chapter, Manuscript, WriterProject
    from src.video_studio.models import (ChapterDeck, ChapterDeckSegment, CharacterReference,
                                         SlideDeckProject, SlidePage, VideoEditorSession,
                                         VideoStudio)
    import kind_samples as ks
    folder.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name="Harbour Light", manuscript=Manuscript(title="Harbour Light"))
    p.project_path = str(folder / "Harbour Light.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, title=t, content=ks.NOVEL)
                             for i, t in enumerate(("The Pier", "Low Water", "Ash Road"), 1)]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    root = folder / "Harbour Light_video_studio"
    st = VideoStudio(style_preset="noir", style_description="always rim-lit",
                     default_duration_seconds=6.0, grid_cols=5, grid_rows=7,
                     active_chapter_id="c2", backend_preference="upload")
    st.scenes = [_card(root, "scene_a00000001", "The pier at night", "c1", 0, 0),
                 _card(root, "scene_a00000002", "Walt on the steps", "c1", 1, 0, picture=True),
                 _card(root, "scene_a00000003", "Low water", "c2", 2, 0),
                 _card(root, "scene_a00000004", "Title card", None, 0, 1, clip=False),
                 _card(root, "scene_a00000005", "The fire", "c3", 1, 1)]
    st.add_hop("scene_a00000001", "scene_a00000002")
    st.add_hop("scene_a00000002", "scene_a00000003")
    st.add_hop("scene_a00000004", "scene_a00000001")
    for i, h in enumerate(st.hops):
        h.id = f"hop_a0000000{i}"
    st.chapter_decks = [ChapterDeck(id="deck_c1", chapter_id="c1", name="The Pier",
                                    created_at=WHEN, updated_at=WHEN,
                                    segments=[ChapterDeckSegment(id="seg_1",
                                                                 scene_id="scene_a00000001")])]
    st.slide_decks = [SlideDeckProject(id="slides_c2", chapter_id="c2", name="Low Water",
                                       created_at=WHEN, updated_at=WHEN,
                                       pages=[SlidePage(id="page_1", label="Opening",
                                                        created_at=WHEN, updated_at=WHEN)])]
    st.video_editor_sessions = [VideoEditorSession(id="ves_1",
                                                   source_path=str(root / "stitched.mp4"),
                                                   created_at=WHEN, updated_at=WHEN)]
    st.character_references = [CharacterReference(id="chref_mara", name="Mara Venn",
                                                  appearance_prompt="tall, oilskin coat"),
                               CharacterReference(id="chref_walt", name="Walt Ober")]
    p.video_studio = st
    p.save_project(p.project_path)
    _chapter_video(p, p.manuscript.chapters[1], folder, "Low Water, the cut")
    p.save_project(p.project_path)
    return p


def hybrid_studio(folder: Path):
    from src.models import project_kind as pk
    from src.models.project import Chapter, Manuscript, WriterProject
    from src.video_studio.models import ChapterDeck, ChapterDeckSegment, VideoStudio
    import kind_samples as ks
    folder.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(folder / "Night Shift.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, title=t, content=ks.NOVEL)
                             for i, t in enumerate(("Cold Case", "Ash Road"), 1)]
    parts = {}
    for name, cid, kind in (("The Fall", "f", "novella"), ("The Return", "r", "novella"),
                            ("Harbour Talk", "e", "podcast")):
        sp = p.create_subproject(name)
        body = ks.SCRIPT if kind == "podcast" else ks.NOVEL
        sp.manuscript.chapters = [Chapter(id=f"{cid}{i}", number=i, title=t, content=body)
                                  for i, t in enumerate(("Low Tide", "The Call"), 1)]
        parts[cid] = sp
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_manuscript_kind(p, parts["e"].id, "podcast")
    root = folder / "Night Shift_video_studio"
    st = VideoStudio(style_preset="documentary", active_chapter_id="f1")
    st.scenes = [_card(root, "scene_b00000001", "The office", "c1", 0, 0),
                 _card(root, "scene_b00000002", "The tide comes in", "f1", 1, 0),
                 _card(root, "scene_b00000003", "The call", "f2", 2, 0, picture=True),
                 _card(root, "scene_b00000004", "The return", "r1", 3, 0),
                 _card(root, "scene_b00000005", "Studio mics", "e1", 4, 0),
                 _card(root, "scene_b00000006", "Loose idea", None, 0, 1, clip=False)]
    st.add_hop("scene_b00000002", "scene_b00000003")      # inside The Fall
    st.add_hop("scene_b00000003", "scene_b00000004")      # The Fall to The Return
    st.add_hop("scene_b00000001", "scene_b00000002")      # main to The Fall
    for i, h in enumerate(st.hops):
        h.id = f"hop_b0000000{i}"
    st.chapter_decks = [ChapterDeck(id="deck_f1", chapter_id="f1", name="Low Tide",
                                    created_at=WHEN, updated_at=WHEN,
                                    segments=[ChapterDeckSegment(id="seg_f1",
                                                                 scene_id="scene_b00000002")])]
    p.video_studio = st
    p.save_project(p.project_path)
    p.activate_subproject(parts["e"].id)
    _chapter_video(p, parts["e"].manuscript.chapters[0], folder, "Episode one, the cut")
    p.activate_subproject(None)
    p.save_project(p.project_path)
    return p


def novel_no_studio(folder: Path):
    from src.models.project import Chapter, Manuscript, WriterProject
    import kind_samples as ks
    folder.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name="Ash Road", manuscript=Manuscript(title="Ash Road"))
    p.project_path = str(folder / "Ash Road.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, title=t, content=ks.NOVEL)
                             for i, t in enumerate(("The Pier", "Low Water"), 1)]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    return p


def the_edit(path: str) -> None:
    """The edit whose bytes the tests compare: open the first novella, add a
    card tied to its first part, save. Kept here so the code from before and
    this code make the same one."""
    from src.models.project import WriterProject
    from src.video_studio.models import Scene
    p = WriterProject.load_project(path)
    p.activate_subproject(p.subprojects[0].id)
    p.video_studio.add_scene(Scene(id="scene_edit00001", name="Added in a novella",
                                   chapter_id=p.manuscript.chapters[0].id,
                                   created_at=WHEN, updated_at=WHEN))
    p.save_project(path)


def main() -> int:
    makers = {"novel_studio": novel_studio, "hybrid_studio": hybrid_studio,
              "novel_no_studio": novel_no_studio}
    if OUT.exists() and any(OUT.iterdir()):
        print(f"{OUT} already holds projects; nothing written.")
        return 1
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                            text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True,
                                text=True).stdout.strip())
    work = Path(tempfile.mkdtemp(prefix="before-b-"))
    try:
        for name, make in makers.items():
            folder = work / name
            make(folder)
            shutil.copytree(folder, OUT / name)
            print(f"saved {name}: {sorted(x.name for x in (OUT / name).iterdir())}")
        # The edit, by this code, on a copy at a fixed place under the work folder.
        edit = work / "edit"
        shutil.copytree(OUT / "hybrid_studio", edit / "hybrid_studio")
        target = edit / "hybrid_studio" / "Night Shift.writerproj"
        the_edit(str(target))
        (OUT / "expected").mkdir()
        shutil.copy2(target, OUT / "expected" / "hybrid_studio_after_edit.writerproj")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    (OUT / "made.json").write_text(json.dumps(
        {"commit": commit, "uncommitted_work": dirty,
         "note": "Saved by scripts/make_before_phase_b.py before any phase B code changed. "
                 "expected/ is the code from before's file after the_edit()."},
        indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

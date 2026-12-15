#!/usr/bin/env python3
"""J.1: four projects saved by the code as it was before phase J.

Phase J's proof that "a project from before opens unchanged"
(docs/publishing/subprojects.md, rule 11) opens a copy of one of these.
Run once, before any phase J code changes, into
``tests/fixtures/before_phase_j/``:

* ``novel_plain``: a Novel with no subprojects;
* ``novel_novellas``: a Novel with two novellas;
* ``podcast``: a Podcast project (``kind_samples.build``, with its novella);
* ``hybrid``: the hybrid sample (``kind_samples.build_hybrid``: a Novel with a
  podcast season and a video series).

Each has a plot with events, subplots and promises, and chapters with
subplot notes. All made up. ``made.json`` beside them names the commit the
code was at and whether the working tree held uncommitted work.

Usage::

    HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen venv/bin/python scripts/make_before_phase_j.py
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
OUT = ROOT / "tests" / "fixtures" / "before_phase_j"


def _plot(p) -> None:
    from src.models.project import PlotEvent, StoryPromise, Subplot, SubplotNote
    sp = p.story_planning
    sp.main_plot = "A keeper's daughter learns who sold the pier, and what it cost the town."
    sp.freytag_pyramid.events = [
        PlotEvent(id="e1", title="The pier is sold", stage="exposition",
                  description="The council signs at night.", related_subplots=["s1"]),
        PlotEvent(id="e2", title="The audit is found", stage="rising_action",
                  description="Mara finds the 2025 audit in the harbour office."),
        PlotEvent(id="e3", title="The lanterns burn", stage="climax",
                  description="The night the harbour lanterns burn down.",
                  outcome="Walt is blamed.")]
    sp.subplots = [
        Subplot(id="s1", title="Walt's debt", description="Walt owes the buyer money.",
                events=[PlotEvent(id="s1e1", title="Walt is paid off")]),
        Subplot(id="s2", title="The lighthouse letters",
                description="Letters from Mara's mother turn up one by one.")]
    sp.promises = [
        StoryPromise(id="pr1", promise_type="plot", title="Who sold the pier is known by the end"),
        StoryPromise(id="pr2", promise_type="tone", title="Cold, wet and quiet")]
    for i, ch in enumerate(p.manuscript.chapters):
        ch.planning.subplot_notes = [SubplotNote(id=f"n{i}", title="Walt's debt",
                                                 content="Walt avoids the buyer.",
                                                 subplot_id="s1")]


def novel_plain(folder: Path):
    from src.models.project import Chapter, Manuscript, WriterProject
    import kind_samples as ks
    folder.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name="Harbour Light", manuscript=Manuscript(title="Harbour Light"))
    p.project_path = str(folder / "Harbour Light.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, title=t, content=ks.NOVEL)
                             for i, t in enumerate(("The Pier", "Low Water", "Ash Road"), 1)]
    p._normalize_manuscript_roots()
    _plot(p)
    p.save_project(p.project_path)
    return p


def novel_novellas(folder: Path):
    from src.models.project import Chapter
    import kind_samples as ks
    p = novel_plain(folder)
    for name, cid in (("The Fall", "f"), ("The Return", "r")):
        sp = p.create_subproject(name)
        sp.manuscript.chapters = [Chapter(id=f"{cid}{i}", number=i, title=t, content=ks.NOVEL)
                                  for i, t in enumerate(("Low Tide", "The Call"), 1)]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    return p


def from_sample(build):
    def make(folder: Path):
        p = build(folder)
        _plot(p)
        p.save_project(p.project_path)
        return p
    return make


def main() -> int:
    import kind_samples as ks
    makers = {"novel_plain": novel_plain, "novel_novellas": novel_novellas,
              "podcast": from_sample(lambda f: ks.build("podcast", f)),
              "hybrid": from_sample(lambda f: ks.build_hybrid(f))}
    if OUT.exists() and any(OUT.iterdir()):
        print(f"{OUT} already holds projects; nothing written.")
        return 1
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                            text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True,
                                text=True).stdout.strip())
    work = Path(tempfile.mkdtemp(prefix="before-j-"))
    try:
        for name, make in makers.items():
            folder = work / name
            make(folder)
            shutil.copytree(folder, OUT / name)
            print(f"saved {name}: {sorted(x.name for x in (OUT / name).iterdir())}")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    (OUT / "made.json").write_text(json.dumps(
        {"commit": commit, "uncommitted_work": dirty,
         "note": "Saved by scripts/make_before_phase_j.py before any phase J code changed."},
        indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

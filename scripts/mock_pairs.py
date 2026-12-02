"""Each mocked screen beside its Stitch mock (piece N.13).

    venv/bin/python scripts/mock_pairs.py --harness DIR [--out DIR]

``DIR`` is a harness run's output folder (``screen_harness.py --out DIR``);
its ``nocturne/<screen>_1440x900.png`` pictures are set beside the mock's
``screen.png`` from ``docs/design/stitch_modern_dark_ui_redesign/``, one
image per screen, written to ``--out`` (default ``DIR/pairs``). The app's
picture is on the left, the mock on the right, both 900 px high.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOCKS = ROOT / "docs" / "design" / "stitch_modern_dark_ui_redesign"

PAIRS = {                      # mock folder → harness screen
    "write_unified_manuscript_chapter_navigator": "write",
    "revise_critique_scorecard": "critique",
    "revise_prose_profile": "prose_profile",
    "revise_attributions_audit": "attributions",
    "story_plot_freytag_s_pyramid": "timeline_plot_novel",
    "story_characters_codex": "characters",          # N.16: the page itself
    "story_worldbuilding_factions": "world",
    "publish_agent_management_publishing": "publishing_package",
    "studio_visuals_cover_art_generator": "visuals",
    "studio_asset_library": "visuals",
    "studio_video_studio": "video_studio",            # N.15: the Studio view
    "settings_configuration_modal": "settings",
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--harness", required=True)
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QGuiApplication, QImage, QPainter
    app = QGuiApplication(sys.argv[:1])
    harness = Path(args.harness)
    out = Path(args.out) if args.out else harness / "pairs"
    out.mkdir(parents=True, exist_ok=True)
    made = 0
    for mock, screen in PAIRS.items():
        ours = harness / "nocturne" / f"{screen}_1440x900.png"
        theirs = MOCKS / mock / "screen.png"
        if not ours.exists() or not theirs.exists():
            print(f"  missing: {mock} ({'ours' if not ours.exists() else 'mock'})")
            continue
        a = QImage(str(ours)).scaledToHeight(900, Qt.TransformationMode.SmoothTransformation)
        b = QImage(str(theirs)).scaledToHeight(900, Qt.TransformationMode.SmoothTransformation)
        img = QImage(a.width() + b.width() + 12, 900, QImage.Format.Format_RGB32)
        img.fill(0x111111)
        p = QPainter(img)
        p.drawImage(0, 0, a)
        p.drawImage(a.width() + 12, 0, b)
        p.end()
        img.save(str(out / f"{mock}.png"))
        made += 1
    print(f"{made} pair(s) in {out}")
    del app
    return 0


if __name__ == "__main__":
    sys.exit(main())

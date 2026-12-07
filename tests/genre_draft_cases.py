"""A.52: today's beat request and brief, built the same way before and
after the piece (tests/fixtures/genre_draft_before.json was made from
this before A.52 changed any prompt). Made-up text only."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def prompts(tmp_path, genre: str = "") -> dict:
    from test_draft_engine import Writer, _engine, _ready
    p, ch, store, s = _ready(tmp_path)
    p.prose_profile.genre = genre
    out = {}
    for tier in ("small", "mid", "large"):
        eng = _engine(p, ch, store, s, Writer(), tier=tier)
        out[f"request_{tier}"] = eng.request([0]).replace(str(tmp_path), "<tmp>")
    from src.ai.draft_brief import brief_for
    out["brief_9000"] = brief_for(p, ch).as_prompt(9000).replace(str(tmp_path), "<tmp>")
    out["brief_large"] = brief_for(p, ch, large=True).as_prompt(24000).replace(str(tmp_path),
                                                                              "<tmp>")
    return out

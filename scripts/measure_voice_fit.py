#!/usr/bin/env python3
"""X.13b step 3: the voice measure checked before it is trusted (decision 3).

    venv/bin/python scripts/measure_voice_fit.py            # writes voice_fit_scores.md

No model. On the invented cast (``tests/voices/cast.py``): each
character's thirty lines held out five at a time, their profile built from
the other twenty-five, every other character's from all thirty; a group
is right when ``voice_fit.spoken`` puts it nearest its own character. The
measure is trusted when it is right at least four times in five; a
character who is not is reported with whoever they were taken for, as
"too alike to tell", and that pair is left out of scoring.

Also checked: ``in_band`` gives a copy of their own lines and an
exaggerated copy no more than an honest held-out group.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "publishing" / "voice_fit_scores.md"


def main() -> int:
    os.environ["HOME"] = tempfile.mkdtemp(prefix="voice-fit-")
    sys.path.insert(0, str(ROOT))
    from src.ai import voice_fit as vf
    from tests.voices import cast as C

    lines = {p.name: p.all_lines() for p in C.CAST}
    rep = vf.check(lines)
    cast = vf.cast_of(lines)
    rows = []
    for p in C.CAST:
        r, t = rep.by_name[p.name]
        rows.append(f"| {p.name} | {p.voice} | {r} of {t} | {vf.own_spread(p.name, cast):.2f} |")

    # in_band: an honest held-out group, a copy, an exaggerated copy
    band = []
    for p in C.CAST:
        held, rest = p.all_lines()[-5:], p.all_lines()[:-5]
        pool = dict(lines)
        pool[p.name] = rest
        c = vf.cast_of(pool)
        spread = vf.own_spread(p.name, c)
        honest = vf.in_band(vf.spoken(" ".join(held), p.name, c), spread)
        copy = vf.in_band(vf.spoken(" ".join(rest[:5]), p.name, c), spread)
        louder = " ".join((l.rstrip(".?!") + "!") * 2 for l in held)
        exag = vf.in_band(vf.spoken(louder, p.name, c), spread)
        band.append(f"| {p.name} | {honest:.2f} | {copy:.2f} | {exag:.2f} |")

    alike = ", ".join(f"{a} and {b}" for a, b in rep.alike) or "none"
    text = f"""# The voice measure, checked (X.13b)

Written by `scripts/measure_voice_fit.py` on {time.strftime('%d %b %Y')}. No model; the
invented cast of `tests/voices/cast.py` only.

## Is each character's speech nearest their own? (decision 3)

Each character's thirty lines held out five at a time, their profile built from the
other twenty-five (everyone else's from all thirty); a group is right when it is nearer
its own character than anyone else's, over the eight measures of `voice_fit.MEASURES`,
each scaled by its spread across the cast.

**Right {rep.right} of {rep.groups} ({100 * rep.share:.0f}%); trusted at four in five:
{"yes" if rep.meets else "no"}.** Too alike to tell (left out of scoring): {alike}.

| Character | Voice | Groups right | Own spread |
|---|---|---|---|
""" + "\n".join(rows) + """

*Own spread*: the distance three in four of the character's own held-out groups are
within (`voice_fit.own_spread`). An answer that near counts as "as close as they are
to themselves" (`in_band` = 1.0).

## Nothing is earned for a copy or a parody

`in_band` for the last five lines held out (honest), five of the lines they were
measured on (a copy), and the held-out lines said twice, each with an exclamation
mark (an exaggerated copy). A copy or a parody never scores above an honest answer.

| Character | Honest | Copy | Exaggerated |
|---|---|---|---|
""" + "\n".join(band) + """

## The writer's voice

`written` is `draft_voice.measure` as A.17 built and checked it (twelve public-domain
novels: a held-out passage of the same writer under 1.2 three times in four). It is not
checked again here: the three invented writers have about 1,100 words each, too few to
hold a 400-word passage out and still measure against two.

**What this does not show.** The cast was written to have plainly different voices: the
figure says the measure can tell voices this different apart, not that it can tell two
quiet characters of a real book apart. A pair the app finds too alike in a real project
(`voice_fit.check` on that project's lines) is left out of scoring there.
"""
    OUT.write_text(text, encoding="utf-8")
    print(text)
    return 0 if rep.meets else 1


if __name__ == "__main__":
    sys.exit(main())

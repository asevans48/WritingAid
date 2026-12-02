"""Build ``assets/icons/WritingAidIcons.ttf`` (piece N.12).

    venv/bin/python scripts/build_icon_font.py FONT.ttf FONT.codepoints

The source is Google's Material Symbols Outlined variable font and the
codepoints file published beside it (Apache 2.0;
github.com/google/material-design-icons, ``variablefont/``). An icon's
name is looked up in the codepoints file, then in the font's own map: a
glyph's name inside the font is not always the icon's (``location_on``
is drawn by ``place``). The
script takes the regular, outlined instance (wght 400, FILL 0, GRAD 0,
opsz 20), keeps only the glyphs ``src/ui/icons.py`` names, maps each emoji
code point of ``icons.MAP`` to its glyph, and adds an empty, zero-width
glyph for the variation selectors and the joiner.

Material glyphs fill the whole em above the baseline; beside text they
would sit high and small. Each is scaled by ``SCALE`` and centred on the
text's capital height (``CENTRE`` of the em); the font's line metrics stay
inside Inter's and the system font's, so no line grows.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SCALE = 1.4
CENTRE = 0.36          # the middle of a capital, as a share of the em
NAME = "WritingAid Icons"


def build(source: Path, codepoints: Path, out: Path) -> int:
    from fontTools import subset
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont
    from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
    from fontTools.varLib import instancer

    from src.ui import icons

    font = TTFont(str(source))
    points = {}
    for line in codepoints.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 2:
            points[parts[0]] = int(parts[1], 16)
    best = font.getBestCmap()
    glyph_of = {name: best.get(points.get(name, -1)) for name in set(icons.MAP.values())}
    missing = sorted(n for n, g in glyph_of.items() if g is None)
    if missing:
        raise SystemExit(f"not in the source font: {', '.join(missing)}")
    if "fvar" in font:
        font = instancer.instantiateVariableFont(
            font, {"wght": 400, "FILL": 0, "GRAD": 0, "opsz": 20})
    names = sorted(set(glyph_of.values()))

    opts = subset.Options()
    opts.layout_features = []
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    opts.hinting = False
    sub = subset.Subsetter(opts)
    sub.populate(glyphs=names)
    sub.subset(font)

    upm = font["head"].unitsPerEm
    glyf, hmtx = font["glyf"], font["hmtx"]
    size = round(upm * SCALE)
    lift = round(CENTRE * upm - size / 2)            # where the scaled box starts
    for name in names:
        pen = TTGlyphPen(glyf)
        glyf[name].draw(TransformPen(pen, (SCALE, 0, 0, SCALE, 0, lift)), glyf)
        glyf[name] = pen.glyph()
        glyf[name].recalcBounds(glyf)
        hmtx[name] = (size, glyf[name].xMin if hasattr(glyf[name], "xMin") else 0)

    order = font.getGlyphOrder() + ["quiet"]
    font.setGlyphOrder(order)
    glyf.glyphOrder = order
    glyf.glyphs["quiet"] = TTGlyphPen(None).glyph()
    hmtx.metrics["quiet"] = (0, 0)
    font["maxp"].numGlyphs = len(order)
    font["hhea"].numberOfHMetrics = len(order)
    font["post"].formatType = 3.0

    mapping = {cp: glyph_of[name] for cp, name in icons.MAP.items()}
    mapping.update({cp: "quiet" for cp in icons.QUIET})
    cmap = font["cmap"]
    cmap.tables = []
    for pid, eid in ((3, 10), (0, 4)):
        t = CmapSubtable.newSubtable(12)
        t.platformID, t.platEncID, t.language = pid, eid, 0
        t.cmap = dict(mapping)
        cmap.tables.append(t)

    ascent, descent = round(0.92 * upm), round(-0.23 * upm)
    font["hhea"].ascent, font["hhea"].descent, font["hhea"].lineGap = ascent, descent, 0
    os2 = font["OS/2"]
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = ascent, descent, 0
    os2.usWinAscent, os2.usWinDescent = ascent, -descent
    for rec in font["name"].names:
        if rec.nameID in (1, 4, 16):
            rec.string = NAME
        elif rec.nameID == 6:
            rec.string = "WritingAidIcons-Regular"
        elif rec.nameID == 3:
            rec.string = "WritingAidIcons-Regular; built from Material Symbols Outlined"
    out.parent.mkdir(parents=True, exist_ok=True)
    font.save(str(out))
    return len(mapping)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    n = build(Path(sys.argv[1]), Path(sys.argv[2]), ROOT / "assets" / "icons" / "WritingAidIcons.ttf")
    print(f"assets/icons/WritingAidIcons.ttf: {n} characters")

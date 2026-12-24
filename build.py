# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools[woff]>=4.50"]
# ///
"""Build Outline Mono: a font that shows code as an outline of itself.

Each character can be drawn full size, at member size, or as a bar. This file
makes the glyphs; rules.py decides which one each character gets.
"""
import hashlib
import json
import re
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

import rules

ROOT = Path(__file__).parent
FAMILY = "Outline Mono"

MEMBER_SCALE = 0.57
BAR_WIDTH = 150  # advance of a character shrunk to a bar
BAR_HEIGHT = 120
BAR_BOTTOM = 220  # high in the row, leaving room for a full-size line below
INDENT_WIDTH = 300  # one space of indentation, the same on every kind of line


# --- glyphs ---------------------------------------------------------------

def open_source(weight):
    font = TTFont(ROOT / f"sources/IBMPlexMono-{weight}.ttf")
    options = Options()
    options.layout_features = []
    options.hinting = False
    options.notdef_outline = True
    options.glyph_names = True
    options.name_IDs = ["*"]
    options.drop_tables += ["GSUB", "GPOS", "GDEF", "DSIG", "gasp", "meta"]
    subsetter = Subsetter(options)
    subsetter.populate(unicodes=[
        *range(0x20, 0x250), *range(0x370, 0x530), *range(0x2010, 0x2070),
        *range(0x20A0, 0x20C0), *range(0x2100, 0x2300), *range(0x2500, 0x2600),
        *range(0x2700, 0x27C0),
    ])
    subsetter.subset(font)
    return font


def scaled(font, name, scale):
    glyphs = font.getGlyphSet()
    recording = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(recording)
    pen = TTGlyphPen(None)
    recording.replay(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
    return pen.glyph()


def bar():
    pen = TTGlyphPen(None)
    top = BAR_BOTTOM + BAR_HEIGHT
    pen.moveTo((0, BAR_BOTTOM))
    pen.lineTo((0, top))
    pen.lineTo((BAR_WIDTH, top))
    pen.lineTo((BAR_WIDTH, BAR_BOTTOM))
    pen.closePath()
    return pen.glyph()


def shrunk(name):
    pen = TTGlyphPen({name: None})
    pen.addComponent(name, (MEMBER_SCALE, 0, 0, MEMBER_SCALE, 0, 0))
    return pen.glyph()


def empty():
    return TTGlyphPen(None).glyph()


def add_glyphs(font, medium):
    cmap = font.getBestCmap()
    space = cmap[0x20]
    ascii_glyphs = {cmap[ord(c)] for c in rules.ASCII}
    new = {"tab": (empty(), 4 * font["hmtx"][space][0])}
    base = [g for g in font.getGlyphOrder() if g != ".notdef"] + ["tab"]
    for name in base:
        advance = new[name][1] if name in new else font["hmtx"][name][0]
        # ASCII comes from the heavier master, to stay as dark as full-size text.
        glyph = (scaled(medium, name, MEMBER_SCALE) if name in ascii_glyphs
                 else empty() if name == "tab" else shrunk(name))
        new[f"{name}.m"] = (glyph, round(advance * MEMBER_SCALE))
    new["outline.bar"] = (bar(), BAR_WIDTH)
    new["space.t"] = (empty(), BAR_WIDTH)
    new["space.ind"] = (empty(), INDENT_WIDTH)
    new["tab.ind"] = (empty(), 4 * INDENT_WIDTH)
    # These only exist while the rules run, so they need no outline.
    for state in rules.STATES:
        for char in rules.ASCII if state != "y" else rules.MARKABLE:
            new[f"{cmap[ord(char)]}.{state}"] = (empty(), 0)

    font.setGlyphOrder(font.getGlyphOrder() + list(new))
    glyf = font["glyf"]
    glyf.setGlyphOrder(font.getGlyphOrder())
    for name, (glyph, advance) in new.items():
        glyf.glyphs[name] = glyph
        glyph.recalcBounds(glyf)
        font["hmtx"][name] = (advance, getattr(glyph, "xMin", 0))
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap[0x09] = "tab"
            table.cmap[0xA0] = "space"  # VS Code draws spaces and tabs as these
    return base


# --- the font -------------------------------------------------------------

def set_names(font):
    names = font["name"]
    copyright = names.getDebugName(0)
    names.names = []
    for name_id, text in {
        0: copyright,
        1: FAMILY,
        2: "Regular",
        3: "OutlineMono-Regular-1.0",
        4: FAMILY,
        5: "Version 1.000",
        6: "OutlineMono-Regular",
        13: "This Font Software is licensed under the SIL Open Font License, Version 1.1.",
        14: "https://openfontlicense.org",
    }.items():
        names.setName(text, name_id, 3, 1, 0x409)
        names.setName(text, name_id, 1, 0, 0)


def set_metrics(font):
    # A low baseline puts all the spare room of a tight row above the text.
    ascent, descent = 820, 580
    font["hhea"].ascent, font["hhea"].descent, font["hhea"].lineGap = ascent, -descent, 0
    os2 = font["OS/2"]
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = ascent, -descent, 0
    os2.usWinAscent, os2.usWinDescent = 1100, 580
    os2.fsSelection |= 1 << 7
    os2.panose.bProportion = 0
    font["post"].isFixedPitch = 0


def main():
    font, medium = open_source("Regular"), open_source("Medium")
    assert font.getGlyphOrder() == medium.getGlyphOrder()
    base = add_glyphs(font, medium)
    addOpenTypeFeaturesFromString(font, rules.feature_code(font.getBestCmap(), base))
    set_names(font)
    set_metrics(font)
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    font.save(out / "OutlineMono.ttf")
    font.flavor = "woff2"
    font.save(out / "OutlineMono.woff2")
    samples = {p.name: p.read_text() for p in sorted((ROOT / "samples").iterdir())}
    (out / "samples.js").write_text(f"const samples = {json.dumps(samples, indent=1)};\n")
    # Name the build in the page's font URL, so a browser never shows an old one.
    version = hashlib.sha256((out / "OutlineMono.woff2").read_bytes()).hexdigest()[:8]
    page = ROOT / "index.html"
    html, count = re.subn(r"OutlineMono\.woff2[^)]*", f"OutlineMono.woff2?v={version}", page.read_text())
    assert count == 1, "index.html should load the font exactly once"
    page.write_text(html)
    for path in sorted(out.iterdir()):
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()

# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools[woff]>=4.50"]
# ///
"""Build Outline Mono: a font that shows Rust code as an outline of itself.

Every character has several glyphs, and the `calt` feature uses which glyph a
character currently has as the state of a small machine that reads the line:

  N  x      full size          top-level definitions
  F  x.f    member size        the line ends in `,`; no parentheses after here
  V  x.v    member size        the line ends in `,`; parentheses after here
  S  x.s    member size        the line ends in `;`, or is a nested definition
  T  x.t    a bar              everything else

F, V and S look the same; they differ only in what the later rules know.
A shaper sees one line at a time, so indentation stands in for nesting.
"""
import hashlib
import re
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

ROOT = Path(__file__).parent
FAMILY = "Outline Mono"

MEMBER_SCALE = 0.57
BAR_WIDTH = 150  # advance of a character shrunk to a bar
BAR_HEIGHT = 120
BAR_BOTTOM = 220  # high in the row, leaving room for a full-size line below
INDENT_WIDTH = 300  # one space of indentation, the same on every kind of line
MAX_IDENT = 32  # longest field or variant name the font can recognise

STATES = "fvst"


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


def bar(font, name):
    """The same block for every visible character, so a word is one flat bar."""
    glyphs = font.getGlyphSet()
    bounds = BoundsPen(glyphs)
    glyphs[name].draw(bounds)
    pen = TTGlyphPen(None)
    if bounds.bounds and glyphs[name].width:
        top = BAR_BOTTOM + BAR_HEIGHT
        pen.moveTo((0, BAR_BOTTOM))
        pen.lineTo((0, top))
        pen.lineTo((BAR_WIDTH, top))
        pen.lineTo((BAR_WIDTH, BAR_BOTTOM))
        pen.closePath()
    return pen.glyph()


def alias(name):
    pen = TTGlyphPen({name: None})
    pen.addComponent(name, (1, 0, 0, 1, 0, 0))
    return pen.glyph()


def add_glyphs(font, medium):
    base = [g for g in font.getGlyphOrder() if g != ".notdef"]
    new = {}
    for name in base:
        advance = font["hmtx"][name][0]
        # The heavier master keeps shrunken strokes as dark as full-size ones.
        new[f"{name}.f"] = (scaled(medium, name, MEMBER_SCALE), round(advance * MEMBER_SCALE))
        for state in "vs":
            new[f"{name}.{state}"] = (alias(f"{name}.f"), round(advance * MEMBER_SCALE))
        new[f"{name}.t"] = (bar(font, name), BAR_WIDTH if advance else 0)
    new["space.ind"] = (TTGlyphPen(None).glyph(), INDENT_WIDTH)

    font.setGlyphOrder(font.getGlyphOrder() + list(new))
    glyf = font["glyf"]
    glyf.setGlyphOrder(font.getGlyphOrder())
    for name, (glyph, advance) in new.items():
        glyf.glyphs[name] = glyph
        glyph.recalcBounds(glyf)
        font["hmtx"][name] = (advance, getattr(glyph, "xMin", 0))
    return base


# --- rules ----------------------------------------------------------------

LOWER = "abcdefghijklmnopqrstuvwxyz"
UPPER = LOWER.upper()
DIGIT = "0123456789"


class Rules:
    def __init__(self, font, base):
        self.cmap = font.getBestCmap()
        self.base = base

    def one(self, chars, states=" fvs"):
        """A class matching any of `chars`, in any of `states` (' ' is full size)."""
        names = [self.cmap[ord(c)] for c in chars]
        return "[" + " ".join(n if s == " " else f"{n}.{s}" for s in states for n in names) + "]"

    def word(self, text, states=" fvs"):
        return [self.one(c, states) for c in text]

    def every(self, state):
        return "[" + " ".join(n if state == " " else f"{n}.{state}" for n in self.base) + "]"

    def build(self):
        one, word = self.one, self.word
        N, F, V, S, T = (f"@{x}" for x in "NFVST")
        ident = LOWER + UPPER + DIGIT + "_"
        out = [f"@{x} = {self.every(s)};" for x, s in zip("NFVST", " fvst")]
        out.append("@ANY = [@N @F @V @S @T space.ind];")
        out.append("feature calt {")

        # 1. Leading spaces. "Not after anything" is how a rule says "at line start".
        out += ["lookup indent {",
                "  sub space.ind space' by space.ind;",
                "  ignore sub @ANY space';",
                "  sub space' by space.ind;",
                "} indent;"]

        # 2. How the line ends, looking past a trailing comment.
        out.append("lookup line_end {")
        ends = [("comma", "f"), ("semicolon", "s"), ("braceleft", "f")]
        for glyph, state in ends:
            for gap in ("space", "space space"):
                out.append(f"  sub {glyph}' {gap} slash slash by {glyph}.{state};")
        out.append("  ignore sub [comma semicolon braceleft]' @ANY;")
        out += [f"  sub {glyph}' by {glyph}.{state};" for glyph, state in ends]
        out.append("} line_end;")

        # 3. Carry that back towards the start, stopping at characters that
        #    cannot appear in a field or a variant.
        plain = ident + " <>&'[]*+?,;-"
        backwards = [
            (f"{N}", S, S),
            (one(plain, " "), F, one(plain, "f")),
            (one("(){}", " "), F, one("(){}", "v")),
            (one(plain + "(){}", " "), V, one(plain + "(){}", "v")),
            (one(":", " "), one(" ", "f"), one(":", "f")),
            (one(":", " "), one(" ", "v"), one(":", "v")),
            (one("=", " "), one(" ", "f"), one("=", "f")),
            (one("=", " "), one(" ", "v"), one("=", "v")),
        ]
        out.append("lookup carry_back {")
        out += [f"  rsub {glyph}' {after} by {to};" for glyph, after, to in backwards]
        out.append("} carry_back;")

        # 4. Read forwards: decide at the first character, then carry that along.
        out.append("lookup classify {")
        for before, glyph, to in [
            (T, N, T), (T, F, T), (T, V, T), (T, S, T),
            (S, N, S), (S, F, S), (S, V, S),
            (F, N, T), (V, N, T),  # a comment after a field
            (N, F, N), (N, V, N),
        ]:
            out.append(f"  sub {before} {glyph}' by {to};")

        def start(pattern, state, before="", states=" fvs"):
            """At a line start matching `pattern`, put its first character in `state`."""
            first, rest = pattern[0], " ".join(pattern[1:])
            for s in states:
                chars = [n for n in first.strip("[]").split()
                         if (n[-2:] == f".{s}") or (s == " " and n[-2:] not in (".f", ".v", ".s"))]
                if not chars:
                    continue
                if s == state:  # already there; stop later rules from changing it
                    out.append(f"  ignore sub {before} [{' '.join(chars)}]' {rest};")
                    continue
                to = [(n if s == " " else n[:-2]) + f".{state}" for n in chars]
                out.append(f"  sub {before} [{' '.join(chars)}]' {rest} by [{' '.join(to)}];")

        def keep(pattern):
            out.append(f"  ignore sub space.ind {pattern[0]}' {' '.join(pattern[1:])};")

        # Indented definitions. `pub` alone is enough: no statement starts with it.
        words = ["pub ", "pub(", "fn ", "struct ", "enum ", "trait ", "union ", "impl ", "impl<",
                 "mod ", "type ", "const ", "static ", "unsafe fn ", "unsafe impl ", "unsafe trait ",
                 "async fn ", "async unsafe fn ", "extern \"C\" fn ", "unsafe extern \"C\" fn ",
                 "macro_rules!", ") -> ", "where"]
        for text in words:
            start(word(text), "s", "space.ind")

        # Common expressions that would otherwise pass for variants.
        for text in ["Some(", "Ok(", "Err(", "None,", "Self ", "Self,", "Self("]:
            start(word(text), "t", "space.ind")

        # `name: Type,`
        types = [[one(UPPER + "&[*'", "f")], [one("uif", "f"), one(DIGIT, "f")]]
        types += [word(t, "f") for t in ["usize", "isize", "bool", "char", "dyn ", "impl ", "str"]]
        fields = [word(": None", "f")] + [word(": ", "f") + t for t in types]
        for n in range(MAX_IDENT):
            name = [one(LOWER + UPPER + "_", "f")] + [one(ident, "f")] * n
            start(name + fields[0], "t", "space.ind", "f")
            for field in fields[1:]:
                keep(name + field)

        # `Variant,`  `Variant(..),`  `Variant { .. },`  `Variant {`  `Variant = 1,`
        for n in range(MAX_IDENT):
            name = [one(UPPER, "fv")] + [one(ident, "fv")] * n
            # Deeper than one level, `Name {` is a struct being built, not a variant.
            start(name + word(" {", "fv"), "t", " ".join(["space.ind"] * 5), "fv")
            for after in [",", "(", " {", " = "]:
                keep(name + word(after, "fv"))

        for state, cls in zip(" fvs", (N, F, V, S)):
            out.append(f"  sub space.ind {cls}' by {T};")

        # Everything from here on is about lines that are not indented.
        out.append(f"  ignore sub @ANY [{N} {F} {V} {S}]';")
        for text in ["use ", "pub use ", "pub(crate) use ", "extern crate ",
                     "#", "//", "/*", "*", "}", "]"]:
            start(word(text), "t")
        for text in [")", "where"]:
            start(word(text), "s")
        out += [f"  sub {F}' by {N};", f"  sub {V}' by {N};"]
        out.append("} classify;")
        out.append("} calt;")
        return "\n".join(out)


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
    addOpenTypeFeaturesFromString(font, Rules(font, base).build())
    set_names(font)
    set_metrics(font)
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    font.save(out / "OutlineMono.ttf")
    font.flavor = "woff2"
    font.save(out / "OutlineMono.woff2")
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

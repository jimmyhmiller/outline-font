# /// script
# requires-python = ">=3.11"
# dependencies = ["uharfbuzz"]
# ///
"""Print each line of the given files with the size the font draws it at:
# full size, + member, . bar. Two marks mean the size changes along the line."""
import sys
from itertools import groupby
from pathlib import Path

import uharfbuzz as hb

FONT = hb.Font(hb.Face(hb.Blob.from_file_path(str(Path(__file__).parent / "dist/OutlineMono.ttf"))))
PROVISIONAL = {f".{s}" for s in "abcdevpqy"}


def sizes(line):
    buf = hb.Buffer()
    buf.add_str(line)
    buf.guess_segment_properties()
    hb.shape(FONT, buf)
    marks = []
    for info in buf.glyph_infos:
        name = FONT.glyph_to_string(info.codepoint)
        if name.endswith(".ind"):
            continue
        assert name[-2:] not in PROVISIONAL, f"{name} was never given a size: {line!r}"
        marks.append("." if name in ("outline.bar", "space.t") else "+" if name.endswith(".m") else "#")
    return "".join(k for k, _ in groupby(marks))


def outline(text):
    return "".join(f"{sizes(line):<2} {line}".rstrip() + "\n" for line in text.splitlines())


if __name__ == "__main__":
    for path in sys.argv[1:]:
        print(f"=== {path}\n{outline(Path(path).read_text())}")

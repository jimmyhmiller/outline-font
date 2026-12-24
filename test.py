# /// script
# requires-python = ">=3.11"
# dependencies = ["uharfbuzz"]
# ///
"""Compare how every sample is drawn with expected.txt.

After changing the rules on purpose, run with --bless and read the diff."""
import difflib
import sys
from pathlib import Path

from shape import outline

ROOT = Path(__file__).parent
EXPECTED = ROOT / "expected.txt"

got = "".join(f"=== {p.name}\n{outline(p.read_text())}\n" for p in sorted((ROOT / "samples").iterdir()))
if "--bless" in sys.argv:
    EXPECTED.write_text(got)
diff = list(difflib.unified_diff(EXPECTED.read_text().splitlines(), got.splitlines(),
                                 "expected", "got", lineterm="", n=1))
print("\n".join(diff) or f"{got.count(chr(10))} lines as expected")
sys.exit(bool(diff))

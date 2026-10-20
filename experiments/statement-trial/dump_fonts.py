import sys
from collections import Counter
from pathlib import Path
import pdfplumber
for p in sys.argv[1:]:
    with pdfplumber.open(p) as d:
        pg = d.pages[0]
        c = Counter((ch["fontname"].split("+")[-1], round(ch["size"], 1)) for ch in pg.chars)
        cols = Counter(str(ch.get("non_stroking_color")) for ch in pg.chars)
        rects = Counter(str(r.get("non_stroking_color")) for r in pg.rects if r.get("fill"))
    print(Path(p).name, len(pg.chars), "chars")
    for (f, s), n in c.most_common(14):
        print(f"   {n:5d} {s:5} {f}")
    print("   text colours:", cols.most_common(5))
    print("   fill colours:", rects.most_common(5))

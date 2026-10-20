"""Rasterize page 1 of reference PDFs to PNG and dump page geometry (public samples only)."""
import json, sys
from pathlib import Path
import pypdfium2 as pdfium

def main(out_dir: Path, pdfs: list[Path]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for p in pdfs:
        doc = pdfium.PdfDocument(str(p))
        pages = len(doc)
        for i in range(min(pages, 2)):
            page = doc[i]
            w, h = page.get_size()
            img = page.render(scale=100 / 72).to_pil()
            img.save(out_dir / f"{p.stem}-p{i+1}.png")
        print(json.dumps({"file": p.name, "pages": pages, "size_pt": [round(w), round(h)]}))

if __name__ == "__main__":
    main(Path(sys.argv[1]), [Path(a) for a in sys.argv[2:]])

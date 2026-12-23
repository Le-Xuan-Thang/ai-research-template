import argparse
import re
from collections import Counter

import pymupdf

LABEL = re.compile(r"(Figure|Fig\.|Table)\s+([A-Z]?\.?\d+)(?=[:.]|$|\s*[|])")


def must_be_at_top(name):
    return name.split()[1].isdigit()


def read_pages(pdf):
    raw, sizes = [], Counter()
    with pymupdf.open(pdf) as doc:
        for page in doc:
            lines = []
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    text = "".join(s["text"] for s in line["spans"]).strip()
                    if not text:
                        continue
                    spans = {(s["font"], round(s["size"], 1)) for s in line["spans"]}
                    for s in line["spans"]:
                        sizes[(s["font"], round(s["size"], 1))] += len(s["text"])
                    lines.append((line["bbox"][1], line["bbox"][3], text, spans))
            raw.append(sorted(lines, key=lambda x: x[0]))
    body = sizes.most_common(1)[0][0]
    full = [(l[0], l[1]) for lines in raw for l in lines if body in l[3]]
    top, bottom = min(a for a, _ in full), max(b for _, b in full)
    pages = []
    for number, lines in enumerate(raw, 1):
        area = [l for l in lines if top - 12 <= l[0] and l[1] <= bottom + 12]
        text = [l for l in area if body in l[3]]
        captions = []
        for l in area:
            m = LABEL.match(l[2])
            if m and body not in l[3]:
                kind = "Table" if m[1] == "Table" else "Figure"
                captions.append((l[0], f"{kind} {m[2]}"))
        first = min((l[0] for l in text), default=float("inf"))
        end = max((l[1] for l in area), default=top)
        pages.append({
            "page": number,
            "lines": len(text),
            "floats": [c for _, c in captions],
            "not_top": [c for y, c in captions if y > first and must_be_at_top(c)],
            "blank": max(0.0, (bottom - end) / (bottom - top)),
            "text": " ".join(l[2] for l in text),
            "all": [l[2] for l in area],
        })
    return pages


def first_citations(pages):
    found = {}
    for p in pages:
        for kind, number in re.findall(r"\b(Fig(?:ure|s)?|Tables?)\.?\s*((?:[A-Z]\.?)?\d+)", p["text"]):
            found.setdefault(f"{'Table' if kind.startswith('T') else 'Figure'} {number}", p["page"])
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    pages = read_pages(ap.parse_args().pdf)
    cited = first_citations(pages)
    for p in pages:
        floats = ", ".join(f"{f} (cited p{cited.get(f, '?')})" for f in p["floats"])
        warn = f"  NOT AT TOP: {', '.join(p['not_top'])}" if p["not_top"] else ""
        print(f"p{p['page']:>3}  body lines {p['lines']:>3}  blank at end {100 * p['blank']:3.0f} %  {floats}{warn}")


if __name__ == "__main__":
    main()

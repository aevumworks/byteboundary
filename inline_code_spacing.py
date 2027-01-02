"""Relative glyph-spacing probe for a controlled monospace Markdown fixture."""
import argparse
import json
import math
from pathlib import Path

CONTEXTS = ("bare", "emph", "link", "plain-emph")
SPACES = (1, 2, 4, 8)


def fixture():
    paragraphs = []
    for context in CONTEXTS:
        for n in SPACES:
            code = "`A" + " "*n + "B`"
            highlighted = code + "{.python}"
            paragraphs.append({"bare": highlighted, "emph": "*"+highlighted+"*",
                               "link": "["+highlighted+"](https://example.invalid)",
                               "plain-emph": "*"+code+"*"}[context])
    return "\n\n".join(paragraphs)+"\n"


def review(widths):
    """Calibrate within each context using the one-space control."""
    if len(widths) != len(CONTEXTS)*len(SPACES):
        raise ValueError("exact fixture row roster required")
    if any(not math.isfinite(w) or w <= 0 for w in widths):
        raise ValueError("positive finite glyph distances required")
    rows = []
    for pos, context in enumerate(CONTEXTS):
        start=pos*len(SPACES)
        unit=widths[start]/2
        for n,width in zip(SPACES,widths[start:start+len(SPACES)]):
            relative=width/unit
            rows.append({"context":context,"spaces":n,"observed_units":round(relative,3),
                         "matched":abs(relative-(n+1))<=0.03})
    return {"matched":all(r["matched"] for r in rows),"rows":rows}


def read_pdf(path):
    import fitz
    widths=[]
    with fitz.open(path) as doc:
        for page in doc:
            # A text extractor can put widely spaced letters on different
            # logical lines. Use the actual glyph origins on each baseline.
            baselines={}
            for block in page.get_text("rawdict")["blocks"]:
                for line in block.get("lines",[]):
                    for span in line["spans"]:
                        for char in span["chars"]:
                            if char["c"] in ("A","B"):
                                x,y=char["origin"]
                                baselines.setdefault(round(y,2),[]).append(
                                    (char["c"],x,span["font"],span["size"]))
            for _,row in sorted(baselines.items()):
                row.sort(key=lambda r:r[1])
                if [r[0] for r in row] != ["A","B"] or row[0][2:]!=row[1][2:]:
                    raise ValueError("fixture pair or font mismatch")
                widths.append(row[1][1]-row[0][1])
    return review(widths)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf",nargs="?")
    p.add_argument("--fixture",action="store_true")
    args=p.parse_args()
    if args.fixture and args.pdf is None:
        print(fixture(),end="")
        return 0
    if args.fixture or args.pdf is None: p.error("specify --fixture or the resulting PDF")
    try: r=read_pdf(Path(args.pdf))
    except (ValueError,OSError,ImportError):p.exit(2,"Invalid or unavailable fixture PDF\n")
    print(json.dumps(r,sort_keys=True))
    return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())

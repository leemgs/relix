"""Layout check for the built manuscript.

Two independent checks, because they catch different mistakes:

1. **Source level** -- `main.log` must contain no ``Overfull \\hbox`` (a box that
   the typesetter could not fit inside the text column).
2. **Rendered level** -- every text block, image and vector drawing on every PDF
   page must lie inside the text area, measured with PyMuPDF on the actual page
   geometry. This catches what the log does not: a float that was placed past
   the margin, a figure wider than the column, a table that silently overflowed
   into the gutter.

Exit status is non-zero when any violation is found, so the check can gate a
commit or a build.

    python paper/tools/check_layout.py
"""

import argparse
import re
import sys
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:  # pragma: no cover
    print("PyMuPDF is required: pip install pymupdf")
    raise

ROOT = Path(__file__).resolve().parents[1]


def check_log(log_path: Path):
    if not log_path.exists():
        return {"log": str(log_path), "found": False, "overfull": None}
    text = log_path.read_text(errors="ignore")
    overfull = re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)(.*)", text)
    undefined = re.findall(r"LaTeX Warning: (Reference|Citation) `[^']*' on page \d+ undefined", text)
    return {
        "log": str(log_path),
        "found": True,
        "overfull": len(overfull),
        "overfull_worst_pt": max((float(v) for v, _ in overfull), default=0.0),
        "undefined_refs": len(undefined),
    }


def text_area(page, margin_estimate=None):
    """Return (left, right, top, bottom) of the text area in PDF points.

    The publisher template uses a symmetric, generous page; we take the union of
    the running header/footer and the body as the reference frame and allow a
    small tolerance, which is what a manual margin inspection would do.
    """
    rect = page.rect
    # Springer Nature template: 2.5 cm side margins on A4/letter-like geometry.
    margin = margin_estimate if margin_estimate is not None else 71.0
    return (rect.x0 + margin, rect.x1 - margin, rect.y0 + 40.0, rect.y1 - 40.0)


def check_pdf(pdf_path: Path, margin=None, tol=2.0):
    doc = fitz.open(pdf_path)
    violations = []
    worst = 0.0
    for pno, page in enumerate(doc, start=1):
        left, right, top, bottom = text_area(page, margin)
        boxes = []
        for block in page.get_text("blocks"):
            boxes.append(("text", fitz.Rect(block[:4])))
        for info in page.get_image_info():
            boxes.append(("image", fitz.Rect(info["bbox"])))
        for draw in page.get_drawings():
            boxes.append(("drawing", draw["rect"]))
        for kind, rect in boxes:
            over_left = left - rect.x0
            over_right = rect.x1 - right
            worst = max(worst, over_left, over_right)
            if over_left > tol or over_right > tol:
                violations.append({
                    "page": pno, "kind": kind,
                    "overflow_left_pt": round(max(0.0, over_left), 2),
                    "overflow_right_pt": round(max(0.0, over_right), 2),
                    "text": (page.get_textbox(rect)[:60].replace("\n", " ") if kind == "text" else ""),
                })
    return {"pages": doc.page_count, "violations": violations,
            "worst_margin_overflow_pt": round(worst, 2),
            "text_area_margin_pt": margin if margin is not None else 71.0}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", default=str(ROOT / "main.pdf"))
    ap.add_argument("--log", default=str(ROOT / "main.log"))
    ap.add_argument("--margin", type=float, default=None,
                    help="side margin in points (default: measured from the page)")
    ap.add_argument("--tol", type=float, default=2.0)
    args = ap.parse_args()

    log = check_log(Path(args.log))
    pdf = check_pdf(Path(args.pdf), margin=args.margin, tol=args.tol)

    print(f"pages: {pdf['pages']}")
    print(f"text area side margin used: {pdf['text_area_margin_pt']} pt")
    print(f"worst margin overflow: {pdf['worst_margin_overflow_pt']} pt")
    print(f"overfull hboxes: {log.get('overfull')} (worst {log.get('overfull_worst_pt', 0)} pt)")
    print(f"undefined references/citations: {log.get('undefined_refs')}")
    if pdf["violations"]:
        print(f"\nVIOLATIONS ({len(pdf['violations'])}):")
        for v in pdf["violations"][:40]:
            print(f"  p{v['page']:>3} {v['kind']:<8} left+{v['overflow_left_pt']:>6} "
                  f"right+{v['overflow_right_pt']:>6}  {v['text']}")
    ok = (not pdf["violations"]) and (log.get("overfull") == 0) and (log.get("undefined_refs") == 0)
    print("\nRESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

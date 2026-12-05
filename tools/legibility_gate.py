#!/usr/bin/env python3
"""Legibility gate: shrink the page to a thumbnail and read it by machine.

The page is reduced to 300 px across (and 512 px, half size), enlarged
again four times with no information added, and read with tesseract. The
words the layout says it printed (layout.json, written by tools/draw.py)
are then looked for in what was read.

    python3 tools/legibility_gate.py entry.png layout.json [report.json]

Bars at 300 px: every word of the date line, at least 90% of the story
keywords, at least 50% of the brief lines (a line counts when half of its
words are read). Exit code 1 when a bar is missed or tesseract is absent.
Needs Pillow and a tesseract binary (TESSERACT env var or on PATH).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageOps

BARS = {"date": 1.0, "keywords": 0.9, "briefs": 0.5}


def tesseract_bin():
    named = os.environ.get("TESSERACT")
    if named and os.path.exists(named):
        return named
    return shutil.which("tesseract")


def read_words(image, width, binary):
    """OCR the image after shrinking it to `width` px and enlarging it x4."""
    small = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
    big = small.resize((small.width * 4, small.height * 4), Image.LANCZOS)
    # Tesseract reads coloured type poorly, so the thumbnail is also read in grey at full
    # contrast. The shrink to `width` happens first either way: nothing is recovered from
    # the full-size page.
    grey = ImageOps.autocontrast(big.convert("L"))
    found = set()
    with tempfile.TemporaryDirectory() as tmp:
        for name, picture in (("thumb.png", big), ("thumb-grey.png", grey)):
            path = os.path.join(tmp, name)
            picture.save(path)
            for mode in ("11", "3"):  # sparse text, then automatic page layout
                out = subprocess.run([binary, path, "-", "--psm", mode], capture_output=True, text=True).stdout
                found.update(norm(w) for w in out.split())
    found.discard("")
    return found


def norm(word):
    return re.sub(r"[^a-z0-9]", "", word.lower())


def share_read(text, found):
    words = [norm(w) for w in text.split()]
    words = [w for w in words if len(w) > 1]
    if not words:
        return 1.0
    return sum(1 for w in words if w in found) / len(words)


def score(layout, found):
    date = share_read(layout["date"], found)
    keys = [share_read(k, found) == 1.0 for k in layout["keywords"]]
    heads = [share_read(h, found) >= 0.5 for h in layout["headlines"]]
    briefs = [share_read(b, found) >= 0.5 for b in layout["briefs"]]
    mean = lambda flags: sum(flags) / len(flags) if flags else 1.0
    return {"date": date, "keywords": mean(keys), "headlines": mean(heads), "briefs": mean(briefs)}


def main(argv):
    binary = tesseract_bin()
    if not binary:
        print("FAIL: tesseract not found; the gate fails closed")
        return 1
    image = Image.open(argv[1]).convert("RGB")
    layout = json.load(open(argv[2], encoding="utf-8"))
    report = {}
    for width in (512, 300, 200):
        report[str(width)] = score(layout, read_words(image, width, binary))
        r = report[str(width)]
        print("%4d px  date %3.0f%%  keywords %3.0f%%  headlines %3.0f%%  briefs %3.0f%%"
              % (width, r["date"] * 100, r["keywords"] * 100, r["headlines"] * 100, r["briefs"] * 100))
    at300 = report["300"]
    missed = [name for name, bar in BARS.items() if at300[name] < bar]
    report["verdict"] = "fail" if missed else "pass"
    report["missed"] = missed
    print("LEGIBILITY", report["verdict"].upper(), ("missed: " + ", ".join(missed)) if missed else "")
    if len(argv) > 3:
        json.dump(report, open(argv[3], "w", encoding="utf-8"), indent=1)
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

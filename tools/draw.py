#!/usr/bin/env python3
"""Draws the front page of Saturday 5 December 2026 from stories.json.

    python3 tools/draw.py [A|B|C] [out.png]

Everything on the page is drawn here with Pillow: the type is set from the
system fonts DejaVu Serif and Liberation Sans, and every picture is built
from rectangles, polygons and ellipses in tools/scenes.py. No photograph,
no generated picture and no other artwork is used. The script refuses to
write a page on which a line of type does not fit its box.

Besides the PNG it writes layout.json (the words it printed), which the
legibility gate reads the thumbnail against.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenes  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE = 1024
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

THEMES = {
    "light": dict(paper="#FBF6EA", card="#FFFFFF", ink="#14213D", soft="#4A5265", rule="#CFC5AE",
                  red="#B3261E", band="#14213D", band_ink="#FFFFFF", gold="#F2B632", tint="#F1E9D6"),
    "dark": dict(paper="#0F1B33", card="#FFFFFF", ink="#14213D", soft="#4A5265", rule="#31446B",
                 red="#B3261E", band="#B3261E", band_ink="#FFFFFF", gold="#F2B632", tint="#E9EEF7"),
}
STATUS = {
    "CONFIRMED": ("#1E6B3A", "two newsrooms report it"),
    "OFFICIAL": ("#1F4E8C", "an authority's own statement"),
    "CLAIM": ("#B3261E", "one side's word, unverified"),
    "SCHEDULED": ("#9A6A00", "set for later in the day"),
}

_fonts = {}


def font(path, size):
    key = (path, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(path, size)
    return _fonts[key]


class Page:
    """The canvas plus a record of every line of type set on it."""

    def __init__(self, theme):
        self.t = THEMES[theme]
        self.im = Image.new("RGB", (SIZE, SIZE), self.t["paper"])
        self.d = ImageDraw.Draw(self.im)
        self.words = {"date": "", "keywords": [], "headlines": [], "briefs": []}
        self.boxes = []

    def width(self, text, f):
        return self.d.textlength(text, font=f)

    def text(self, xy, text, f, fill, box=None, anchor="la"):
        """Set one line; with `box` (x0, y0, x1, y1) it must lie inside it."""
        self.d.text(xy, text, font=f, fill=fill, anchor=anchor)
        x0, y0, x1, y1 = self.d.textbbox(xy, text, font=f, anchor=anchor)
        if box and (x0 < box[0] - 1 or x1 > box[2] + 1 or y0 < box[1] - 1 or y1 > box[3] + 1):
            raise SystemExit("type does not fit its box: %r (%d,%d,%d,%d) in %s" % (text, x0, y0, x1, y1, box))
        if x0 < 0 or y0 < 0 or x1 > SIZE or y1 > SIZE:
            raise SystemExit("type runs off the page: %r" % text)
        self.boxes.append((x0, y0, x1, y1, text))
        return x1

    def wrap(self, text, f, max_width):
        lines, line = [], ""
        for word in text.split():
            trial = (line + " " + word).strip()
            if self.width(trial, f) <= max_width:
                line = trial
            else:
                if not line:
                    raise SystemExit("word wider than its column: %r" % word)
                lines.append(line)
                line = word
        if line:
            lines.append(line)
        return lines

    def fit(self, text, path, sizes, max_width, max_lines):
        """Largest size in `sizes` at which the text wraps into max_lines."""
        for size in sizes:
            f = font(path, size)
            lines = self.wrap(text, f, max_width)
            if len(lines) <= max_lines:
                return f, lines, size
        raise SystemExit("too long for its box at %d px: %r" % (sizes[-1], text))

    def para(self, x, y, text, path, sizes, max_width, max_lines, fill, lead=1.18, box=None):
        f, lines, size = self.fit(text, path, sizes, max_width, max_lines)
        step = round(size * lead)
        for i, line in enumerate(lines):
            self.text((x, y + i * step), line, f, fill, box)
        return y + len(lines) * step

    def badge(self, x_right, y, status, size=11):
        colour = STATUS[status][0]
        f = font(SANS_B, size)
        w = round(self.width(status, f)) + 12
        h = size + 7
        self.d.rounded_rectangle((x_right - w, y, x_right, y + h), 3, fill=colour)
        self.text((x_right - w + 6, y + 3), status, f, "#FFFFFF")
        return x_right - w

    def picture(self, box, name, number=None, tag=None):
        """Paste a scene from tools/scenes.py, drawn at twice the size and reduced."""
        x0, y0, x1, y1 = box
        w, h = x1 - x0, y1 - y0
        self.im.paste(scenes.render(name, w, h), (x0, y0))
        if number is not None:
            self.d.ellipse((x0 + 6, y0 + 6, x0 + 32, y0 + 32), fill=self.t["red"], outline="#FFFFFF", width=2)
            self.text((x0 + 19, y0 + 19), str(number), font(SANS_B, 15), "#FFFFFF", anchor="mm")
        if tag:
            f = font(SANS_B, 13)
            tw = round(self.width(tag, f)) + 14
            self.d.rectangle((x1 - tw, y0, x1, y0 + 22), fill=self.t["ink"])
            self.text((x1 - tw + 7, y0 + 4), tag, f, "#FFFFFF", box=(x0, y0, x1, y1))

    def check_no_overlap(self):
        for i, a in enumerate(self.boxes):
            for b in self.boxes[i + 1:]:
                if a[0] < b[2] - 1 and b[0] < a[2] - 1 and a[1] < b[3] - 2 and b[1] < a[3] - 2:
                    raise SystemExit("type overlaps: %r and %r" % (a[4], b[4]))


def sources_line(story):
    return " · ".join(s["outlet"] for s in story["sources"][:2])


def masthead(p, data, y0, date_px, strap, scenes_drawn=None):
    """Top band, the date as the largest thing on the page, and the strap line."""
    t = p.t
    stories = [s for s in data["stories"] if s.get("slot") in ("lead", "card", "brief")]
    drawn = sum(1 for s in stories if s["slot"] in ("lead", "card"))
    if scenes_drawn is not None:
        drawn = scenes_drawn  # a layout that sets some cards as briefs draws fewer scenes
    p.d.rectangle((0, 0, SIZE, 26), fill=t["band"])
    f = font(SANS_B, 13)
    p.text((14, 6), "THE WORLD IN ONE DAY", f, t["gold"])
    right = "%d STORIES · %d DRAWN SCENES · TWO SOURCES EACH · DATES UTC" % (len(stories), drawn)
    p.text((SIZE - 14, 6), right, f, t["band_ink"], anchor="ra")
    date = "%s %s" % (data["weekday"], data["date_long"])
    for size in range(date_px, 40, -2):
        f = font(SERIF_B, size)
        if p.width(date, f) <= SIZE - 28:
            break
    ink = t["ink"] if t["paper"] != THEMES["dark"]["paper"] else "#FFFFFF"
    p.text((SIZE // 2, y0), date, f, ink, anchor="ma")
    p.words["date"] = date
    y = y0 + round(size * 1.22)
    if strap:
        fs = font(SANS_B, 17)
        line = strap
        while p.width(line, fs) > SIZE - 28:
            raise SystemExit("strap too long: %r" % line)
        p.d.rectangle((0, y, SIZE, y + 28), fill=t["red"])
        p.text((SIZE // 2, y + 5), line, fs, "#FFFFFF", anchor="ma")
        y += 28
    return y


def lead_block(p, story, box, pic_w, head_sizes=(34, 32, 30, 28, 26)):
    """The lead: a wide picture and the biggest headline after the date."""
    t = p.t
    x0, y0, x1, y1 = box
    p.d.rectangle(box, fill=t["card"], outline=t["ink"], width=2)
    p.picture((x0 + 2, y0 + 2, x0 + pic_w, y1 - 1), story["art"], number=1, tag=story.get("tag"))
    tx, tw = x0 + pic_w + 16, x1 - (x0 + pic_w) - 30
    inner = (tx - 2, y0 + 2, x1 - 4, y1 - 2)
    lead_text(p, story, tx, tw, y0, y1, x1, inner, head_sizes)


def lead_text(p, story, tx, tw, y0, y1, x1, inner, head_sizes):
    """Kicker, status, headline, deck, key facts and sources of the lead, fitted to y0..y1."""
    t = p.t
    p.text((tx, y0 + 8), story["kicker"].upper(), font(SANS_B, 20), t["red"], inner)
    p.badge(x1 - 12, y0 + 9, story["status"], 12)
    # Choose the largest headline and deck sizes whose lines all fit above the source line.
    room = (y1 - 30) - (y0 + 36)
    chosen = None
    for hs in head_sizes:
        for ds in (21, 20, 19, 18, 17, 16):
            hl = p.wrap(story["headline"], font(SERIF_B, hs), tw)
            dl = p.wrap(story["deck"], font(SANS, ds), tw)
            need = len(hl) * round(hs * 1.16) + 8 + len(dl) * round(ds * 1.25)
            if len(hl) <= 3 and need <= room and chosen is None:
                chosen = (hs, ds, need)
    if chosen is None:
        raise SystemExit("lead text does not fit its box: shorten the headline or the deck")
    hs, ds, need = chosen
    y = p.para(tx, y0 + 36, story["headline"], SERIF_B, (hs,), tw, 3, t["ink"], 1.16, inner)
    p.words["headlines"].append(story["headline"])
    p.words["keywords"].append(story["keyword"])
    y = p.para(tx, y + 8, story["deck"], SANS, (ds,), tw, 6, t["ink"], 1.25, inner)
    for fact in story.get("facts", []):
        # A key fact is set only while there is room left for it.
        if y + 8 + 20 > y1 - 30:
            break
        p.d.rectangle((tx, y + 13, tx + 7, y + 20), fill=t["red"])
        y = p.para(tx + 14, y + 8, fact, SANS_B, (16, 15, 14), tw - 14, 1, t["ink"], 1.2, inner)
    p.text((tx, y1 - 24), sources_line(story), font(SANS_B, 13), t["soft"], inner)


def card(p, story, box, number, pic_h, key_px, head_sizes, deck_sizes=None):
    """One illustrated story card: picture, red keyword, headline, sources, status."""
    t = p.t
    x0, y0, x1, y1 = box
    p.d.rectangle(box, fill=t["card"], outline=t["rule"], width=1)
    p.picture((x0 + 1, y0 + 1, x1, y0 + pic_h), story["art"], number=number, tag=story.get("tag"))
    inner = (x0 + 2, y0 + pic_h, x1 - 2, y1 - 2)
    tx, tw = x0 + 9, x1 - x0 - 18
    y = y0 + pic_h + 7
    fk = font(SANS_B, key_px)
    if p.width(story["keyword"], fk) > tw:
        raise SystemExit("keyword too wide: %r" % story["keyword"])
    p.text((tx, y), story["keyword"], fk, t["red"], inner)
    p.words["keywords"].append(story["keyword"])
    y += round(key_px * 1.22)
    y = p.para(tx, y, story["headline"], SERIF_B, head_sizes, tw, 3, t["ink"], 1.17, inner)
    p.words["headlines"].append(story["headline"])
    if deck_sizes and story.get("deck"):
        f, lines, size = p.fit(story["deck"], SANS, deck_sizes, tw, 3)
        if y + 4 + len(lines) * round(size * 1.2) <= y1 - 24:
            p.para(tx, y + 4, story["deck"], SANS, (size,), tw, 3, t["ink"], 1.2, inner)
    left = p.badge(x1 - 7, y1 - 22, story["status"], 10)
    src = sources_line(story)
    fs = font(SANS_B, 11)
    while p.width(src, fs) > left - tx - 6:
        src = src.rsplit(" · ", 1)[0] if " · " in src else src[:-2]
    p.text((tx, y1 - 19), src, fs, t["soft"], inner)


def briefs_block(p, stories, box, cols, size, title, first_number):
    """Short one-line briefs: number, red place name, what happened, source."""
    t = p.t
    x0, y0, x1, y1 = box
    p.d.rectangle(box, fill=t["card"], outline=t["ink"], width=2)
    p.d.rectangle((x0, y0, x1, y0 + 26), fill=t["ink"])
    p.text((x0 + 12, y0 + 5), title, font(SANS_B, 15), "#FFFFFF")
    note = "%d MORE STORIES · EACH ON TWO NEWSROOMS' OWN PAGES" % len(stories)
    if x1 - x0 < 600:
        note = "%d MORE" % len(stories)
    p.text((x1 - 12, y0 + 6), note, font(SANS_B, 12), t["gold"], anchor="ra")
    rows = -(-len(stories) // cols)
    col_w = (x1 - x0) / cols
    step = (y1 - y0 - 26 - 8) / rows
    if step < size * 1.25:
        raise SystemExit("briefs do not fit: %d rows of %d px in %d px" % (rows, size, y1 - y0 - 34))
    fb, fr, fsrc = font(SANS_B, size), font(SANS, size), font(SANS, max(10, size - 6))
    for i, story in enumerate(stories):
        cx = round(x0 + (i // rows) * col_w) + 12
        right = round(x0 + (i // rows + 1) * col_w) - 10
        cy = round(y0 + 26 + 6 + (i % rows) * step + (step - size * 1.15) / 2)
        cell = (cx - 2, cy - 2, right + 2, cy + size + 6)
        x = p.text((cx, cy), story["keyword"], fb, t["red"], cell) + 7
        mark = {"CLAIM": "CLAIM", "SCHEDULED": "DUE"}.get(story["status"])
        if mark:
            fm = font(SANS_B, size - 5)
            mw = round(p.width(mark, fm)) + 8
            p.d.rectangle((x, cy + 1, x + mw, cy + size + 1), outline=STATUS[story["status"]][0], width=2)
            p.text((x + 4, cy + 4), mark, fm, STATUS[story["status"]][0])
            x += mw + 6
        src = story["sources"][0]["outlet"].upper()
        if size >= 20:
            src = ""  # large briefs carry no source name; every source is in SOURCES.md
        sw = p.width(src, fsrc)
        line = story.get("brief") or story["headline"]
        if x + p.width(line, fr) > right - sw - 8:
            # Large briefs come first: the small source name gives way (it is in SOURCES.md).
            src, sw = "", -8
        if x + p.width(line, fr) > right:
            raise SystemExit("brief too long by %d px: %s %s" % (
                x + p.width(line, fr) - right, story["keyword"], line))
        p.text((x, cy), line, fr, t["ink"], cell)
        if src:
            p.text((right, cy + 5), src, fsrc, t["soft"], cell, anchor="ra")
        p.words["briefs"].append(story["keyword"] + " " + line)
        if i % rows:
            p.d.line((cx, cy - (step - size * 1.15) / 2 - 1, right, cy - (step - size * 1.15) / 2 - 1), fill=t["tint"])


def date_check(p, data, box, size=14):
    """The small note saying which nearby days' stories were left out."""
    t = p.t
    x0, y0, x1, y1 = box
    p.d.rectangle(box, fill="#FBE9E7", outline=t["red"], width=1)
    f = font(SANS_B, size)
    label = "DATE CHECK"
    lw = round(p.width(label, f)) + 16
    p.d.rectangle((x0, y0, x0 + lw, y1), fill=t["red"])
    p.text((x0 + 8, (y0 + y1) // 2), label, f, "#FFFFFF", anchor="lm")
    note = "Left out, not Saturday's news: " + "; ".join(data["left_out"]) + "."
    lines = p.wrap(note, font(SANS, size), x1 - x0 - lw - 16)
    if len(lines) * (size + 3) > y1 - y0 - 4:
        raise SystemExit("date check note too long: %d lines" % len(lines))
    top = (y0 + y1) // 2 - len(lines) * (size + 3) // 2
    for i, line in enumerate(lines):
        p.text((x0 + lw + 8, top + i * (size + 3) + 1), line, font(SANS, size), "#14213D", box)


def legend(p, y, size=12):
    """What the four status labels mean, plus the drawing credit."""
    t = p.t
    light = t["paper"] != THEMES["dark"]["paper"]
    ink = t["ink"] if light else "#FFFFFF"
    x = 14
    f = font(SANS, size)
    for name in ("CONFIRMED", "OFFICIAL", "CLAIM", "SCHEDULED"):
        fb = font(SANS_B, size - 1)
        w = round(p.width(name, fb)) + 10
        p.d.rounded_rectangle((x, y, x + w, y + size + 6), 3, fill=STATUS[name][0])
        p.text((x + 5, y + 3), name, fb, "#FFFFFF")
        x = p.text((x + w + 5, y + 2), STATUS[name][1], f, ink) + 14
    p.text((SIZE - 14, y + 2), "art drawn in code", font(SANS_B, size), ink, anchor="ra")


def pick(data, slot):
    return [s for s in data["stories"] if s.get("slot") == slot]


def layout_a(data):
    """Broadsheet: lead across the top, eight cards in two rows, briefs in two columns."""
    p = Page("light")
    y = masthead(p, data, 30, 74, data["strap"])
    lead_block(p, pick(data, "lead")[0], (12, y + 8, 1012, y + 8 + 226), 430)
    y += 8 + 226 + 8
    cards = pick(data, "card")[:8]
    cw, ch, gap = 244, 186, 8
    for i, story in enumerate(cards):
        cx = 12 + (i % 4) * (cw + gap)
        cy = y + (i // 4) * (ch + gap)
        card(p, story, (cx, cy, cx + cw, cy + ch), i + 2, 78, 19, (17, 16, 15))
    y += 2 * (ch + gap)
    briefs = pick(data, "brief")
    briefs_block(p, briefs, (12, y, 1012, 948), 2, 17, "ALSO ON SATURDAY 5 DECEMBER", len(cards) + 2)
    date_check(p, data, (12, 954, 1012, 998))
    legend(p, 1003)
    return p


def layout_b(data):
    """Poster: dark ground, a tall lead, six large cards, briefs in two columns."""
    p = Page("dark")
    y = masthead(p, data, 30, 74, data["strap"], scenes_drawn=min(7, len(pick(data, "lead") + pick(data, "card"))))
    lead_block(p, pick(data, "lead")[0], (12, y + 8, 1012, y + 8 + 250), 500, (36, 34, 32, 30, 28))
    y += 8 + 250 + 8
    cards = pick(data, "card")[:6]
    cw, ch, gap = 328, 172, 8
    for i, story in enumerate(cards):
        cx = 12 + (i % 3) * (cw + gap)
        cy = y + (i // 3) * (ch + gap)
        card(p, story, (cx, cy, cx + cw, cy + ch), i + 2, 62, 27, (19, 18, 17, 16))
    y += 2 * (ch + gap)
    briefs = pick(data, "card")[6:] + pick(data, "brief")
    briefs_block(p, briefs, (12, y, 1012, 948), 2, 23, "ALSO ON SATURDAY 5 DECEMBER", len(cards) + 2)
    date_check(p, data, (12, 954, 1012, 998))
    legend(p, 1003)
    return p


def layout_c(data):
    """Column page: the lead and briefs down the left, eight cards in a 2 x 4 grid on the right."""
    p = Page("light")
    y = masthead(p, data, 30, 74, data["strap"])
    top = y + 8
    lead = pick(data, "lead")[0]
    t = p.t
    lx0, lx1 = 12, 500
    p.d.rectangle((lx0, top, lx1, top + 388), fill=t["card"], outline=t["ink"], width=2)
    p.picture((lx0 + 2, top + 2, lx1 - 1, top + 170), lead["art"], number=1, tag=lead.get("tag"))
    inner = (lx0 + 2, top + 170, lx1 - 2, top + 386)
    lead_text(p, lead, lx0 + 14, lx1 - lx0 - 28, top + 168, top + 388, lx1, inner, (32, 30, 28, 26))
    cards = pick(data, "card")[:8]
    cw, ch, gap = 248, 190, 8
    for i, story in enumerate(cards):
        cx = 508 + (i % 2) * (cw + gap)
        cy = top + (i // 2) * (ch + gap)
        card(p, story, (cx, cy, cx + cw, cy + ch), i + 2, 80, 19, (17, 16, 15))
    briefs = pick(data, "brief")
    briefs_block(p, briefs, (12, top + 396, 500, top + 4 * (ch + gap) - gap), 1, 17,
                 "ALSO ON SATURDAY", len(cards) + 2)
    yb = top + 4 * (ch + gap)
    date_check(p, data, (12, yb, 1012, 998))
    legend(p, 1003)
    return p


LAYOUTS = {"A": layout_a, "B": layout_b, "C": layout_c}


def main(argv):
    which = argv[1] if len(argv) > 1 else "A"
    out = argv[2] if len(argv) > 2 else os.path.join(ROOT, "entry.png")
    data = json.load(open(os.path.join(ROOT, "stories.json"), encoding="utf-8"))
    page = LAYOUTS[which](data)
    page.check_no_overlap()
    page.im.save(out, "PNG", optimize=True)
    side = os.path.splitext(out)[0] + ".layout.json" if len(argv) > 2 else os.path.join(ROOT, "layout.json")
    json.dump(page.words, open(side, "w", encoding="utf-8"), indent=1)
    print("layout %s -> %s, %d bytes, %d lines of type" % (which, out, os.path.getsize(out), len(page.boxes)))


if __name__ == "__main__":
    main(sys.argv)

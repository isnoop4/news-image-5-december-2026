"""Code-drawn pictures for the front page: every scene is built from flat shapes.

render(name, w, h) returns a Pillow image of the scene `name`, drawn at
twice the size and reduced, so edges come out smooth. Nothing here is
traced, photographed or generated: each picture is a few dozen rectangles,
polygons and ellipses placed by hand in a 100 x 100 unit frame that is
stretched to the card it sits in.
"""
import math

from PIL import Image, ImageDraw

SS = 2  # supersampling factor

SKY_DAY = ("#8EC5E8", "#DCEEF8")
SKY_DUSK = ("#2B3A67", "#F2A65A")
SKY_NIGHT = ("#0B1430", "#27406E")
SKY_GREY = ("#8D99A6", "#D5DBE0")
SKY_DAWN = ("#F6C177", "#FCE9C8")


class Art:
    """A drawing surface addressed in a 100 x 100 unit frame."""

    def __init__(self, w, h):
        self.w, self.h = w * SS, h * SS
        self.im = Image.new("RGB", (self.w, self.h), "#FFFFFF")
        self.d = ImageDraw.Draw(self.im)

    def X(self, x):
        return x * self.w / 100.0

    def Y(self, y):
        return y * self.h / 100.0

    def U(self, v):
        """A length in units of the shorter side, so circles stay round."""
        return v * min(self.w, self.h) / 100.0

    def sky(self, pair, bottom=100):
        top, low = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in pair]
        end = int(self.Y(bottom))
        for y in range(end):
            k = y / max(1, end - 1)
            self.d.line((0, y, self.w, y), fill=tuple(round(top[i] + (low[i] - top[i]) * k) for i in range(3)))

    def rect(self, x0, y0, x1, y1, fill, outline=None, width=1):
        self.d.rectangle((self.X(x0), self.Y(y0), self.X(x1), self.Y(y1)), fill=fill, outline=outline, width=width * SS)

    def poly(self, pts, fill):
        self.d.polygon([(self.X(x), self.Y(y)) for x, y in pts], fill=fill)

    def circle(self, x, y, r, fill, outline=None, width=1):
        cx, cy, rr = self.X(x), self.Y(y), self.U(r)
        self.d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=fill, outline=outline, width=width * SS)

    def oval(self, x0, y0, x1, y1, fill):
        self.d.ellipse((self.X(x0), self.Y(y0), self.X(x1), self.Y(y1)), fill=fill)

    def line(self, pts, fill, width=1.0):
        self.d.line([(self.X(x), self.Y(y)) for x, y in pts], fill=fill, width=max(1, round(self.U(width))), joint="curve")

    def arc(self, x, y, r, a0, a1, fill, width=1.0):
        cx, cy, rr = self.X(x), self.Y(y), self.U(r)
        self.d.arc((cx - rr, cy - rr, cx + rr, cy + rr), a0, a1, fill=fill, width=max(1, round(self.U(width))))

    def done(self):
        return self.im.resize((self.w // SS, self.h // SS), Image.LANCZOS)

    # ---- shared props ----

    def person(self, x, y, s, fill, arm_up=False):
        """A standing figure whose feet are at (x, y); s is its height in units."""
        u = s / 10.0
        ux = u * self.h / self.w  # keep proportions on wide cards
        self.circle(x, y - s + 1.6 * u, 1.6 * u * 100 / 100, fill)
        self.poly([(x - 2 * ux, y - s + 3.4 * u), (x + 2 * ux, y - s + 3.4 * u), (x + 1.6 * ux, y), (x - 1.6 * ux, y)], fill)
        if arm_up:
            self.line([(x + 1.5 * ux, y - s + 4 * u), (x + 4 * ux, y - s + 0.5 * u)], fill, 1.6 * u)

    def crowd(self, x0, x1, y, s, colours, step=4.2, arms=3):
        i, x = 0, x0
        while x <= x1:
            self.person(x, y + (i % 3) * 1.2, s + (i * 7 % 3), colours[i % len(colours)], arm_up=(i % arms == 0))
            x += step
            i += 1

    def building(self, x0, y0, x1, y1, fill, win="#F6D776", cols=3, rows=4):
        self.rect(x0, y0, x1, y1, fill)
        gw, gh = (x1 - x0) / (cols * 2 + 1), (y1 - y0) / (rows * 2 + 1)
        for c in range(cols):
            for r in range(rows):
                self.rect(x0 + gw * (2 * c + 1), y0 + gh * (2 * r + 1), x0 + gw * (2 * c + 2), y0 + gh * (2 * r + 2), win)

    def skyline(self, base, fill, heights=(22, 34, 18, 40, 26, 30, 16, 36, 24, 28)):
        x = 0
        for i, hgt in enumerate(heights):
            w = 100 / len(heights)
            self.rect(x, base - hgt, x + w - 0.6, base, fill)
            x += w

    def flame(self, x, y, s):
        self.poly([(x - s * 0.5, y), (x - s * 0.35, y - s * 0.6), (x - s * 0.1, y - s * 0.4), (x, y - s * 1.1),
                   (x + s * 0.2, y - s * 0.5), (x + s * 0.4, y - s * 0.7), (x + s * 0.5, y)], "#E4572E")
        self.poly([(x - s * 0.25, y), (x - s * 0.1, y - s * 0.35), (x, y - s * 0.65), (x + s * 0.2, y - s * 0.3),
                   (x + s * 0.25, y)], "#F9C74F")

    def smoke(self, x, y, s, fill="#4B5563"):
        for i, (dx, dy, r) in enumerate([(0, 0, 5), (3, -7, 6.5), (-2, -15, 8), (5, -24, 9.5), (0, -34, 11)]):
            self.circle(x + dx * s / 10, y + dy * s / 10 * (100 / 100), r * s / 10, fill)

    def sun(self, x, y, r, fill="#F9C74F"):
        self.circle(x, y, r, fill)

    def columns(self, x0, x1, top, base, fill="#EDE6D6", shade="#C9BFA8", n=6):
        """A classical front: pediment, columns and steps (court, parliament)."""
        self.poly([(x0 - 3, top + 14), ((x0 + x1) / 2, top), (x1 + 3, top + 14)], fill)
        self.rect(x0 - 3, top + 14, x1 + 3, top + 19, shade)
        gap = (x1 - x0) / (n * 2 - 1)
        for i in range(n):
            self.rect(x0 + gap * 2 * i, top + 19, x0 + gap * (2 * i + 1), base - 6, fill)
        self.rect(x0 - 5, base - 6, x1 + 5, base - 3, shade)
        self.rect(x0 - 8, base - 3, x1 + 8, base, fill)

    def waves(self, y, fill="#1F5F8B", crest="#6FB1D6"):
        self.rect(0, y, 100, 100, fill)
        for row in range(3):
            for i in range(-1, 9):
                x = i * 13 + (row % 2) * 6
                self.arc(x + 4, y + 6 + row * 11, 3.5, 200, 340, crest, 0.9)

    def ship(self, x, y, s, hull="#1F2937", deck="#B3261E", house="#F4F1EA"):
        """A cargo ship or tanker whose waterline starts at (x, y); s is its length."""
        self.poly([(x, y - s * 0.12), (x + s, y - s * 0.12), (x + s * 0.93, y), (x + s * 0.06, y)], hull)
        self.rect(x + s * 0.04, y - s * 0.15, x + s * 0.97, y - s * 0.12, deck)
        self.rect(x + s * 0.74, y - s * 0.3, x + s * 0.9, y - s * 0.15, house)
        self.rect(x + s * 0.8, y - s * 0.38, x + s * 0.85, y - s * 0.3, hull)

    def chart_bars(self, x0, base, values, w, fill, gap=1.5):
        for i, v in enumerate(values):
            colour = fill[i % len(fill)] if isinstance(fill, (list, tuple)) else fill
            self.rect(x0 + i * (w + gap), base - v, x0 + i * (w + gap) + w, base, colour)

    def hills(self, y, fill, bumps=((10, 16), (38, 24), (70, 18), (95, 22))):
        for cx, hgt in bumps:
            self.poly([(cx - 30, y), (cx, y - hgt), (cx + 30, y)], fill)
        self.rect(0, y, 100, 100, fill)


# ---- the scenes ----

def protest(a):
    a.sky(SKY_DUSK, 70)
    a.skyline(70, "#1B2440")
    a.rect(0, 70, 100, 100, "#3A3F4B")
    for x, c in ((14, "#F4F1EA"), (40, "#F9C74F"), (66, "#F4F1EA"), (88, "#E4572E")):
        a.line([(x, 78), (x, 38)], "#2B2B2B", 1.2)
        a.rect(x - 8, 30, x + 8, 46, c)
        a.line([(x - 5, 36), (x + 5, 36)], "#2B2B2B", 1.0)
        a.line([(x - 5, 41), (x + 3, 41)], "#2B2B2B", 1.0)
    a.crowd(2, 99, 96, 30, ["#111827", "#1F2937", "#374151", "#0B1220"], 4.4)


def court(a):
    a.sky(SKY_DAY, 100)
    a.rect(0, 86, 100, 100, "#9CA3AF")
    a.columns(22, 78, 14, 88)
    a.line([(50, 40), (50, 74)], "#8A6D1D", 1.6)
    a.line([(38, 46), (62, 46)], "#8A6D1D", 1.6)
    for x in (38, 62):
        a.line([(x, 46), (x - 5, 60)], "#8A6D1D", 0.8)
        a.line([(x, 46), (x + 5, 60)], "#8A6D1D", 0.8)
        a.poly([(x - 6, 60), (x + 6, 60), (x + 4, 65), (x - 4, 65)], "#D4A017")
    a.rect(45, 74, 55, 78, "#8A6D1D")


def parliament(a):
    a.sky(SKY_DAWN, 100)
    a.rect(0, 84, 100, 100, "#7C8A6A")
    a.rect(14, 46, 86, 84, "#EDE6D6")
    a.oval(34, 14, 66, 62, "#C9BFA8")
    a.rect(34, 40, 66, 84, "#EDE6D6")
    a.rect(49, 4, 51, 16, "#6B7280")
    a.columns(36, 64, 38, 84, "#FFFFFF", "#C9BFA8", 5)
    for i in range(5):
        a.rect(17 + i * 3.4, 54, 19 + i * 3.4, 78, "#8AA1B8")
        a.rect(69 + i * 3.4, 54, 71 + i * 3.4, 78, "#8AA1B8")


def vote(a):
    a.sky(("#EAF2FB", "#FFFFFF"), 100)
    a.rect(0, 80, 100, 100, "#C9D6E8")
    a.rect(30, 44, 70, 86, "#1F4E8C")
    a.rect(26, 38, 74, 46, "#163A69")
    a.rect(40, 40.5, 60, 43.5, "#0B1430")
    a.poly([(42, 12), (60, 8), (63, 36), (45, 40)], "#FFFFFF")
    a.line([(47, 20), (57, 18)], "#9CA3AF", 1.2)
    a.line([(48, 26), (58, 24)], "#9CA3AF", 1.2)
    a.line([(42, 62), (48, 70), (60, 54)], "#FFFFFF", 3.0)
    a.crowd(4, 22, 98, 34, ["#374151", "#6B7280", "#1F2937"], 6, 99)
    a.crowd(80, 98, 98, 34, ["#6B7280", "#374151", "#1F2937"], 6, 99)


def strike(a):
    """A city hit from the air: smoke over damaged blocks at night."""
    a.sky(SKY_NIGHT, 100)
    a.building(4, 40, 22, 90, "#1F2A44", "#F6D776", 2, 5)
    a.building(26, 28, 46, 90, "#25324F", "#F6D776", 3, 6)
    a.building(74, 36, 96, 90, "#1F2A44", "#F6D776", 3, 5)
    a.poly([(48, 90), (48, 52), (53, 46), (58, 56), (63, 44), (68, 54), (72, 50), (72, 90)], "#3B4252")
    a.smoke(60, 46, 11, "#6B7280")
    a.flame(60, 62, 16)
    a.rect(0, 90, 100, 100, "#111827")
    a.rect(8, 84, 24, 91, "#B3261E")
    a.rect(20, 86, 26, 91, "#F4F1EA")
    a.circle(12, 92, 2.4, "#0B0F19")
    a.circle(22, 92, 2.4, "#0B0F19")


def tanker(a):
    """A tanker on fire in a strait."""
    a.sky(SKY_DUSK, 58)
    a.hills(58, "#5B4636", ((8, 12), (34, 7), (92, 14)))
    a.waves(58)
    a.ship(18, 76, 62)
    a.smoke(52, 52, 12, "#374151")
    a.flame(50, 64, 15)
    a.ship(84, 62, 16, "#374151", "#6B7280")


def warplane(a):
    a.sky(SKY_DAY, 100)
    for cx, cy in ((16, 74), (30, 80), (76, 22), (88, 28)):
        a.oval(cx - 12, cy - 6, cx + 12, cy + 6, "#FFFFFF")
    a.poly([(18, 52), (70, 42), (90, 44), (72, 52), (30, 58)], "#4B5563")
    a.poly([(44, 48), (30, 22), (40, 22), (62, 46)], "#374151")
    a.poly([(46, 54), (36, 76), (45, 76), (64, 50)], "#374151")
    a.poly([(20, 52), (12, 36), (19, 36), (30, 50)], "#374151")
    a.poly([(70, 43), (80, 41), (84, 44), (72, 46)], "#9AD1F0")
    a.line([(2, 56), (18, 54)], "#FFFFFF", 2.2)


def summit(a):
    """Leaders at a long table under a row of plain pennants."""
    a.sky(("#27406E", "#3E5C94"), 100)
    for i, c in enumerate(["#B3261E", "#F9C74F", "#1E6B3A", "#F4F1EA", "#1F4E8C", "#E4572E", "#6FB1D6"]):
        x = 9 + i * 13.5
        a.line([(x, 8), (x, 44)], "#D1D5DB", 0.8)
        a.rect(x, 9, x + 9, 24, c)
    a.crowd(12, 90, 74, 26, ["#0B1220", "#111827", "#1F2937"], 11, 99)
    a.poly([(4, 70), (96, 70), (100, 100), (0, 100)], "#8A5A2B")
    a.rect(4, 68, 96, 72, "#A8743A")
    for x in (20, 42, 64, 86):
        a.rect(x - 4, 64, x + 4, 68, "#FFFFFF")


def handshake(a):
    a.sky(("#EAF2FB", "#FFFFFF"), 100)
    a.rect(0, 78, 100, 100, "#C9D6E8")
    a.poly([(0, 40), (30, 44), (46, 56), (40, 68), (0, 66)], "#1F2937")
    a.poly([(100, 40), (70, 44), (54, 56), (60, 68), (100, 66)], "#14213D")
    a.poly([(28, 44), (36, 46), (36, 66), (28, 66)], "#FFFFFF")
    a.poly([(72, 44), (64, 46), (64, 66), (72, 66)], "#FFFFFF")
    a.oval(38, 44, 62, 70, "#E8B98F")
    a.line([(44, 50), (56, 50)], "#B98A62", 1.2)
    a.line([(44, 56), (56, 56)], "#B98A62", 1.2)
    a.line([(44, 62), (56, 62)], "#B98A62", 1.2)


def flood(a):
    a.sky(SKY_GREY, 60)
    for cx in (20, 52, 82):
        a.oval(cx - 16, 6, cx + 16, 26, "#6B7280")
        for k in range(5):
            a.line([(cx - 10 + k * 5, 28), (cx - 13 + k * 5, 40)], "#4A7FB0", 1.0)
    a.waves(62, "#7A6A4F", "#B9A57E")
    for x, w, c in ((10, 22, "#C96F4A"), (42, 20, "#D9A441"), (70, 22, "#8AA1B8")):
        a.rect(x, 50, x + w, 70, "#F4F1EA")
        a.poly([(x - 3, 50), (x + w / 2, 34), (x + w + 3, 50)], c)
        a.rect(x + w * 0.4, 56, x + w * 0.6, 64, "#374151")
    a.poly([(30, 80), (56, 80), (52, 86), (34, 86)], "#B3261E")
    a.person(40, 80, 12, "#111827")
    a.person(47, 80, 12, "#111827")


def quake(a):
    a.sky(SKY_GREY, 100)
    a.rect(0, 80, 100, 100, "#8B7355")
    a.poly([(8, 80), (10, 34), (30, 30), (32, 80)], "#B8B0A0")
    a.poly([(38, 80), (36, 44), (60, 50), (58, 80)], "#A39A88")
    a.building(68, 30, 92, 80, "#C9C2B2", "#5B6270", 3, 5)
    a.line([(20, 32), (17, 48), (23, 58), (18, 80)], "#3B3B3B", 1.3)
    a.poly([(30, 80), (44, 66), (52, 74), (62, 68), (70, 80)], "#6B6457")
    a.line([(0, 90), (20, 90), (26, 82), (32, 98), (38, 84), (44, 94), (50, 90), (100, 90)], "#B3261E", 1.6)


def wildfire(a):
    a.sky(("#5A1E0E", "#F2A65A"), 100)
    a.hills(78, "#2B1A12", ((12, 26), (48, 34), (86, 24)))
    for x, s in ((12, 22), (30, 30), (50, 36), (70, 28), (88, 22)):
        a.flame(x, 82, s)
    for x in (20, 40, 62, 80):
        a.rect(x - 0.8, 62, x + 0.8, 86, "#120A06")
        a.poly([(x - 5, 70), (x, 50), (x + 5, 70)], "#120A06")


def rocket(a):
    a.sky(SKY_NIGHT, 100)
    for i in range(22):
        a.circle((i * 37) % 100, (i * 53) % 70, 0.7, "#FFFFFF")
    a.rect(0, 88, 100, 100, "#1F2937")
    a.rect(24, 30, 27, 88, "#6B7280")
    for y in (40, 54, 68):
        a.rect(27, y, 44, y + 1.5, "#6B7280")
    a.poly([(46, 20), (50, 6), (54, 20)], "#B3261E")
    a.rect(46, 20, 54, 70, "#F4F1EA")
    a.rect(46, 40, 54, 44, "#14213D")
    a.poly([(46, 60), (40, 72), (46, 70)], "#B3261E")
    a.poly([(54, 60), (60, 72), (54, 70)], "#B3261E")
    a.flame(50, 92, -22)
    a.smoke(34, 92, 9, "#D1D5DB")
    a.smoke(66, 92, 9, "#D1D5DB")


def satellite(a):
    a.sky(("#050A1C", "#14254A"), 100)
    for i in range(26):
        a.circle((i * 41) % 100, (i * 29) % 100, 0.6, "#FFFFFF")
    a.circle(18, 118, 60, "#2F6FB0")
    a.oval(4, 78, 34, 98, "#3F8F5A")
    a.rect(44, 38, 60, 56, "#D4A017")
    for x0 in (16, 62):
        a.rect(x0, 40, x0 + 26, 54, "#1F4E8C")
        for k in range(1, 4):
            a.line([(x0 + k * 6.5, 40), (x0 + k * 6.5, 54)], "#9AD1F0", 0.6)
    a.circle(52, 30, 5, "#E5E7EB")
    a.line([(52, 38), (52, 34)], "#E5E7EB", 1.2)


def racecar(a):
    a.sky(SKY_DUSK, 56)
    a.rect(0, 56, 100, 100, "#3A3F4B")
    for i in range(7):
        a.rect(i * 15 + 2, 76, i * 15 + 10, 79, "#FFFFFF")
    for i in range(14):
        a.rect(i * 7.2, 50, i * 7.2 + 3.6, 56, "#B3261E" if i % 2 else "#FFFFFF")
    a.poly([(16, 70), (30, 62), (52, 58), (60, 50), (68, 50), (70, 60), (86, 64), (90, 70)], "#B3261E")
    a.rect(8, 54, 12, 68, "#14213D")
    a.rect(6, 52, 20, 56, "#14213D")
    a.rect(84, 68, 96, 72, "#14213D")
    a.circle(28, 72, 9, "#0B0F19")
    a.circle(28, 72, 3.5, "#9CA3AF")
    a.circle(76, 72, 9, "#0B0F19")
    a.circle(76, 72, 3.5, "#9CA3AF")
    a.circle(58, 54, 3.6, "#F9C74F")


def football(a):
    a.sky(("#1E6B3A", "#2F8F52"), 100)
    for i in range(5):
        a.rect(i * 20, 0, i * 20 + 10, 100, "#27804A")
    a.line([(0, 78), (100, 78)], "#FFFFFF", 1.0)
    a.rect(60, 18, 98, 78, None, "#FFFFFF", 2)
    for k in range(1, 6):
        a.line([(60 + k * 6.3, 18), (60 + k * 6.3, 78)], "#CFE8D6", 0.5)
        a.line([(60, 18 + k * 10), (98, 18 + k * 10)], "#CFE8D6", 0.5)
    a.circle(40, 64, 11, "#FFFFFF", "#111827", 1)
    a.poly([(40, 58), (45, 62), (43, 68), (37, 68), (35, 62)], "#111827")
    a.line([(4, 86), (26, 70)], "#FFFFFF", 1.4)
    a.line([(8, 92), (24, 80)], "#FFFFFF", 1.4)


def cricket(a):
    a.sky(SKY_DAY, 58)
    a.rect(0, 58, 100, 100, "#3E9B57")
    a.poly([(40, 58), (60, 58), (70, 100), (30, 100)], "#D9C58C")
    for x in (46, 50, 54):
        a.rect(x - 0.9, 38, x + 0.9, 64, "#F4E3B2")
    a.rect(45, 37, 55, 39, "#B3261E")
    a.poly([(70, 30), (76, 28), (86, 72), (78, 74)], "#C99A4B")
    a.rect(69, 18, 74, 30, "#6B4A1F")
    a.circle(26, 40, 5, "#B3261E")
    a.line([(22, 38), (30, 42)], "#FFFFFF", 0.8)


def chess(a):
    a.sky(("#3B2A20", "#5A4030"), 100)
    for r in range(4):
        for c in range(8):
            a.rect(c * 12.5, 60 + r * 10, c * 12.5 + 12.5, 70 + r * 10, "#EAD9B5" if (r + c) % 2 else "#7A5230")
    for x, col in ((30, "#F4F1EA"), (68, "#111827")):
        a.poly([(x - 9, 62), (x + 9, 62), (x + 5, 54), (x - 5, 54)], col)
        a.rect(x - 4, 30, x + 4, 54, col)
        a.circle(x, 24, 8, col)
        a.rect(x - 1, 8, x + 1, 18, col)
        a.rect(x - 4, 11, x + 4, 13.5, col)
    a.rect(44, 34, 56, 52, "#D4A017")
    a.circle(50, 43, 4.4, "#FFFFFF")
    a.line([(50, 43), (50, 39)], "#111827", 0.8)


def podium(a):
    a.sky(("#14213D", "#27406E"), 100)
    a.rect(36, 50, 64, 100, "#F2B632")
    a.rect(8, 64, 36, 100, "#C0C6CF")
    a.rect(64, 72, 92, 100, "#C7854A")
    a.person(50, 50, 30, "#F4F1EA", True)
    a.person(22, 64, 28, "#D1D5DB")
    a.person(78, 72, 28, "#D1D5DB")
    for i in range(12):
        a.rect((i * 29) % 96, (i * 17) % 36, (i * 29) % 96 + 2, (i * 17) % 36 + 5, ["#B3261E", "#F9C74F", "#6FB1D6"][i % 3])


def swimmer(a):
    a.sky(("#BFE6F5", "#EAF7FC"), 30)
    a.waves(30, "#1E88C8", "#BFE6F5")
    for y in (30, 52, 74, 96):
        for i in range(17):
            a.rect(i * 6, y - 1.5, i * 6 + 3, y + 1.5, "#B3261E" if i % 2 else "#FFFFFF")
    a.circle(62, 60, 8, "#E8B98F")
    a.arc(62, 60, 8, 180, 360, "#14213D", 3.4)
    a.poly([(20, 62), (54, 58), (54, 66), (22, 68)], "#E8B98F")
    a.line([(60, 62), (78, 44), (90, 50)], "#E8B98F", 3.2)
    for cx in (14, 24, 86):
        a.circle(cx, 62, 2.6, "#FFFFFF")


def market_down(a):
    a.sky(("#101A33", "#1B2A4E"), 100)
    for y in (22, 44, 66, 88):
        a.line([(4, y), (96, y)], "#2B3C66", 0.6)
    a.chart_bars(8, 88, [58, 62, 52, 56, 44, 40, 30, 24, 16], 7.5, ["#3FA36B", "#3FA36B", "#D64545", "#3FA36B", "#D64545", "#D64545", "#D64545", "#D64545", "#D64545"], 2.2)
    a.line([(8, 24), (30, 30), (52, 44), (72, 60), (88, 76)], "#F9C74F", 2.0)
    a.poly([(94, 84), (82, 80), (90, 70)], "#F9C74F")


def market_up(a):
    a.sky(("#0F2A22", "#1B4A3A"), 100)
    for y in (22, 44, 66, 88):
        a.line([(4, y), (96, y)], "#2C6652", 0.6)
    a.chart_bars(8, 88, [16, 22, 20, 30, 36, 34, 46, 54, 64], 7.5, "#3FA36B", 2.2)
    a.line([(8, 76), (30, 66), (52, 52), (72, 38), (88, 22)], "#F9C74F", 2.0)
    a.poly([(94, 14), (82, 18), (90, 28)], "#F9C74F")


def coin(a):
    a.sky(("#1B1F3B", "#3A2B5C"), 100)
    a.chart_bars(4, 96, [60, 54, 58, 44, 40, 28, 22], 6, "#D64545", 2)
    a.circle(66, 48, 34, "#B8860B")
    a.circle(66, 46, 34, "#F2B632")
    a.circle(66, 46, 27, "#F9D56E", "#B8860B", 1)
    a.line([(58, 30), (58, 62)], "#8A6D1D", 4.5)
    a.line([(58, 31), (70, 31), (74, 36), (70, 46), (58, 46)], "#8A6D1D", 4.5)
    a.line([(58, 46), (72, 46), (77, 53), (72, 61), (58, 61)], "#8A6D1D", 4.5)


def bank(a):
    a.sky(SKY_DAY, 100)
    a.rect(0, 86, 100, 100, "#9CA3AF")
    a.columns(16, 62, 20, 88, "#F4F1EA", "#C9BFA8", 5)
    a.circle(80, 46, 17, "#F2B632", "#B8860B", 1)
    a.line([(73, 54), (87, 38)], "#8A6D1D", 2.4)
    a.circle(75, 40, 3.2, "#8A6D1D")
    a.circle(85, 52, 3.2, "#8A6D1D")
    a.poly([(72, 80), (88, 80), (80, 68)], "#1E6B3A")


def hospital(a):
    a.sky(SKY_DAY, 100)
    a.rect(0, 84, 100, 100, "#A7B4A0")
    a.building(18, 30, 82, 84, "#F4F1EA", "#9AD1F0", 5, 4)
    a.rect(40, 12, 60, 32, "#FFFFFF")
    a.rect(47.5, 15, 52.5, 29, "#B3261E")
    a.rect(43, 19.5, 57, 24.5, "#B3261E")
    a.rect(44, 66, 56, 84, "#5B6270")
    a.rect(4, 72, 24, 86, "#FFFFFF")
    a.rect(4, 78, 24, 80.5, "#B3261E")
    a.circle(9, 88, 2.8, "#111827")
    a.circle(19, 88, 2.8, "#111827")


def lab(a):
    a.sky(("#EAF2FB", "#FFFFFF"), 100)
    a.rect(0, 82, 100, 100, "#B8C4D6")
    a.poly([(24, 16), (36, 16), (36, 42), (50, 80), (10, 80), (24, 42)], "#D8ECF7")
    a.poly([(20, 56), (40, 56), (50, 80), (10, 80)], "#3FA36B")
    a.rect(22, 12, 38, 17, "#5B6270")
    a.circle(28, 68, 2.2, "#D8F3E3")
    a.circle(36, 62, 1.6, "#D8F3E3")
    for i, (x, c) in enumerate(((62, "#B3261E"), (72, "#1F4E8C"), (82, "#F2B632"))):
        a.rect(x, 26, x + 6, 78, "#D8ECF7")
        a.rect(x, 50 - i * 6, x + 6, 78, c)
    a.rect(58, 76, 92, 82, "#5B6270")


def storm(a):
    a.sky(("#39465A", "#8D99A6"), 100)
    a.arc(50, 50, 34, 20, 300, "#FFFFFF", 6)
    a.arc(50, 50, 22, 200, 120, "#E5E7EB", 5)
    a.arc(50, 50, 11, 30, 310, "#FFFFFF", 4)
    a.circle(50, 50, 4, "#39465A")
    a.rect(0, 88, 100, 100, "#1F5F8B")
    for x in (10, 86):
        a.line([(x, 88), (x + 4, 64)], "#3B2A20", 1.6)
        for k in (-10, -4, 3):
            a.line([(x + 4, 64), (x + 16, 62 + k)], "#2F6B3E", 1.8)


def snow(a):
    a.sky(("#7D8FA6", "#D9E2EC"), 100)
    a.hills(82, "#FFFFFF", ((14, 12), (52, 18), (88, 10)))
    for x, hgt in ((18, 30), (36, 22), (70, 34), (86, 24)):
        a.rect(x - 1, 82 - hgt * 0.3, x + 1, 84, "#5A4030")
        a.poly([(x - 8, 82 - hgt * 0.3), (x, 82 - hgt), (x + 8, 82 - hgt * 0.3)], "#2F5D50")
        a.poly([(x - 5, 82 - hgt * 0.62), (x, 82 - hgt), (x + 5, 82 - hgt * 0.62)], "#FFFFFF")
    for i in range(34):
        a.circle((i * 31 + 7) % 100, (i * 47 + 11) % 86, 1.1, "#FFFFFF")


def train(a):
    a.sky(SKY_DAWN, 66)
    a.hills(66, "#8AA17A", ((12, 14), (50, 10), (90, 16)))
    a.rect(0, 78, 100, 100, "#6B6457")
    a.rect(0, 80, 100, 82, "#3B3B3B")
    for i in range(13):
        a.rect(i * 8, 82, i * 8 + 2, 88, "#4A3B2A")
    a.poly([(6, 78), (6, 52), (70, 52), (88, 64), (92, 78)], "#1E6B3A")
    a.rect(6, 62, 90, 65, "#F2B632")
    for x in (12, 26, 40, 54):
        a.rect(x, 55, x + 9, 61, "#D8ECF7")
    a.poly([(70, 55), (78, 55), (85, 61), (70, 61)], "#D8ECF7")
    for x in (16, 34, 62, 80):
        a.circle(x, 79, 3, "#111827")


def airport(a):
    a.sky(SKY_DAY, 70)
    a.rect(0, 70, 100, 100, "#5B6270")
    for i in range(6):
        a.rect(i * 18 + 3, 84, i * 18 + 12, 86.5, "#FFFFFF")
    a.rect(78, 30, 84, 70, "#C9C2B2")
    a.poly([(74, 30), (88, 30), (86, 20), (76, 20)], "#8AA1B8")
    a.poly([(8, 62), (60, 56), (70, 58), (60, 66), (12, 68)], "#F4F1EA")
    a.poly([(10, 62), (4, 40), (11, 40), (22, 60)], "#B3261E")
    a.poly([(30, 62), (22, 80), (30, 80), (46, 62)], "#D1D5DB")
    for x in (24, 32, 40, 48):
        a.rect(x, 59.5, x + 4, 62, "#27406E")


def mine(a):
    a.sky(("#C98B4A", "#F1D3A1"), 100)
    for i, c in enumerate(("#8A5A2B", "#7A4E24", "#6A421D", "#5A3716")):
        a.poly([(i * 10, 40 + i * 13), (100 - i * 10, 40 + i * 13), (100 - i * 10 - 10, 53 + i * 13), (i * 10 + 10, 53 + i * 13)], c)
    a.rect(40, 92, 60, 100, "#3B2410")
    a.rect(14, 28, 34, 38, "#F2B632")
    a.rect(30, 22, 38, 38, "#F2B632")
    a.circle(18, 40, 3.6, "#111827")
    a.circle(32, 40, 3.6, "#111827")
    a.poly([(62, 36), (74, 20), (86, 36)], "#D8ECF7")


def oil(a):
    a.sky(SKY_DUSK, 72)
    a.rect(0, 72, 100, 100, "#3B2A20")
    a.poly([(24, 72), (30, 22), (36, 72)], "#1F2937")
    for y in (34, 46, 58):
        a.line([(27, y), (33, y)], "#F4F1EA", 0.8)
    a.line([(12, 30), (48, 22)], "#1F2937", 3.0)
    a.poly([(8, 28), (14, 26), (16, 40), (10, 40)], "#B3261E")
    for x in (58, 72, 86):
        a.rect(x, 48, x + 11, 72, "#9CA3AF")
        a.oval(x, 44, x + 11, 52, "#D1D5DB")
    a.rect(92, 20, 94, 48, "#6B7280")
    a.flame(93, 20, 9)


def phone(a):
    a.sky(("#1B2A4E", "#27406E"), 100)
    a.rect(34, 8, 66, 92, "#0B0F19")
    a.rect(37, 14, 63, 84, "#EAF2FB")
    for i, c in enumerate(("#1F4E8C", "#B3261E", "#1E6B3A", "#F2B632")):
        a.rect(40, 20 + i * 15, 60, 30 + i * 15, c)
    for x, y in ((14, 30), (82, 26), (18, 68), (84, 66)):
        a.circle(x, y, 8, "#3E5C94")
        a.circle(x, y, 3, "#9AD1F0")
        a.line([(x, y), (50, 50)], "#3E5C94", 0.7)


def chip(a):
    a.sky(("#0F2A22", "#14473A"), 100)
    for i in range(6):
        a.line([(0, 14 + i * 14), (30, 14 + i * 14)], "#3FA36B", 0.9)
        a.line([(70, 14 + i * 14), (100, 14 + i * 14)], "#3FA36B", 0.9)
        a.line([(26 + i * 9.5, 0), (26 + i * 9.5, 20)], "#3FA36B", 0.9)
        a.line([(26 + i * 9.5, 80), (26 + i * 9.5, 100)], "#3FA36B", 0.9)
    a.rect(26, 18, 74, 82, "#1F2937")
    a.rect(34, 28, 66, 72, "#4B5563")
    a.rect(42, 38, 58, 62, "#F2B632")


def funeral(a):
    """A flag at half mast and wreaths: mourning, a death, a memorial."""
    a.sky(SKY_GREY, 100)
    a.rect(0, 84, 100, 100, "#6B7280")
    a.rect(48, 8, 50, 84, "#374151")
    a.rect(50, 40, 76, 58, "#14213D")
    a.rect(50, 46, 76, 52, "#F4F1EA")
    for x in (22, 78):
        a.circle(x, 74, 11, "#1E6B3A")
        a.circle(x, 74, 5.5, "#8D99A6")
        a.poly([(x - 3, 84), (x + 3, 84), (x + 5, 96), (x - 5, 96)], "#B3261E")
    for x in (36, 44, 56, 64):
        a.rect(x - 1, 78, x + 1, 90, "#F4F1EA")
        a.flame(x, 78, 5)


def soldiers(a):
    a.sky(("#6B7A5A", "#C9CFA8"), 62)
    a.hills(62, "#59663F", ((16, 12), (60, 16), (94, 10)))
    a.rect(0, 80, 100, 100, "#4A5233")
    a.poly([(54, 78), (60, 58), (86, 58), (94, 78)], "#3B4428")
    a.rect(66, 48, 82, 58, "#3B4428")
    a.line([(82, 52), (100, 44)], "#2B3220", 2.2)
    for x in (58, 68, 78, 88):
        a.circle(x, 80, 4, "#1F2416")
    for i, x in enumerate((10, 22, 34)):
        a.person(x, 94, 34, "#1F2416")
        a.line([(x + 2, 72), (x + 8, 54)], "#111111", 1.4)


def boat_migrants(a):
    a.sky(SKY_GREY, 52)
    a.waves(52, "#27506E", "#7FA6BF")
    a.poly([(16, 62), (84, 62), (76, 76), (24, 76)], "#C96F4A")
    a.rect(16, 60, 84, 63, "#8A4A2E")
    a.crowd(24, 76, 64, 16, ["#111827", "#374151", "#1F2937"], 5.2, 99)
    a.poly([(84, 30), (98, 34), (98, 40), (84, 40)], "#F4F1EA")
    a.rect(88, 26, 92, 30, "#B3261E")


def aid(a):
    a.sky(SKY_DAWN, 66)
    a.rect(0, 66, 100, 100, "#C2A878")
    for x, c in ((6, "#F4F1EA"), (34, "#E5E0D0"), (64, "#F4F1EA")):
        a.poly([(x, 80), (x + 15, 46), (x + 30, 80)], c)
        a.poly([(x + 11, 80), (x + 15, 60), (x + 19, 80)], "#5B4636")
    a.rect(70, 82, 86, 96, "#B98A4E")
    a.rect(77, 84, 79, 94, "#B3261E")
    a.rect(73, 88, 83, 90, "#B3261E")
    a.person(52, 96, 20, "#374151")
    a.person(60, 96, 15, "#6B7280")


def police(a):
    a.sky(SKY_NIGHT, 100)
    a.skyline(72, "#16213D")
    a.rect(0, 72, 100, 100, "#2B303B")
    a.poly([(18, 86), (22, 68), (34, 60), (62, 60), (74, 68), (86, 72), (86, 86)], "#F4F1EA")
    a.rect(18, 76, 86, 80, "#1F4E8C")
    a.poly([(36, 62), (60, 62), (68, 69), (32, 69)], "#9AD1F0")
    a.rect(42, 54, 48, 60, "#B3261E")
    a.rect(50, 54, 56, 60, "#3B82F6")
    a.circle(32, 88, 7, "#0B0F19")
    a.circle(72, 88, 7, "#0B0F19")
    for k in range(5):
        a.line([(45, 54), (20 + k * 6, 30 + k * 3)], "#B3261E", 0.5)
        a.line([(53, 54), (90 - k * 6, 30 + k * 3)], "#3B82F6", 0.5)


def volcano(a):
    a.sky(("#3B2A3A", "#E08A4A"), 100)
    a.poly([(10, 86), (40, 30), (60, 30), (90, 86)], "#3B2A20")
    a.poly([(40, 30), (46, 44), (50, 34), (55, 46), (60, 30)], "#E4572E")
    a.line([(50, 34), (48, 60), (54, 78)], "#F9C74F", 2.4)
    a.smoke(50, 26, 10, "#5B5560")
    a.rect(0, 86, 100, 100, "#2F5D50")


def nuclear(a):
    a.sky(SKY_GREY, 100)
    a.rect(0, 82, 100, 100, "#7C8A6A")
    for x in (18, 52):
        a.poly([(x, 82), (x + 5, 50), (x + 3, 30), (x + 25, 30), (x + 23, 50), (x + 28, 82)], "#D1D5DB")
        a.smoke(x + 14, 26, 8, "#FFFFFF")
    a.building(82, 52, 98, 82, "#9CA3AF", "#F6D776", 2, 3)


def trophy(a):
    a.sky(("#14213D", "#3E5C94"), 100)
    a.poly([(34, 16), (66, 16), (60, 50), (40, 50)], "#F2B632")
    a.arc(34, 28, 11, 90, 270, "#F2B632", 3)
    a.arc(66, 28, 11, 270, 90, "#F2B632", 3)
    a.rect(46, 50, 54, 68, "#D4A017")
    a.rect(34, 68, 66, 76, "#D4A017")
    a.rect(28, 76, 72, 88, "#5A4030")
    for i in range(14):
        a.rect((i * 23 + 5) % 96, (i * 31) % 90, (i * 23 + 5) % 96 + 2, (i * 31) % 90 + 5, ["#B3261E", "#F9C74F", "#6FB1D6", "#FFFFFF"][i % 4])


def tennis(a):
    a.sky(("#1F4E8C", "#2F6FB0"), 100)
    a.line([(0, 70), (100, 70)], "#FFFFFF", 1.2)
    a.line([(50, 70), (50, 100)], "#FFFFFF", 1.2)
    a.rect(0, 40, 100, 42, "#FFFFFF")
    for i in range(20):
        a.line([(i * 5, 42), (i * 5, 56)], "#D1D5DB", 0.4)
    a.circle(30, 26, 15, None, "#F4F1EA", 3)
    a.line([(40, 38), (56, 60)], "#B3261E", 3.2)
    a.circle(74, 28, 7, "#D7F04A")


def rugby(a):
    a.sky(SKY_DAY, 62)
    a.rect(0, 62, 100, 100, "#3E9B57")
    a.rect(28, 10, 30, 80, "#FFFFFF")
    a.rect(70, 10, 72, 80, "#FFFFFF")
    a.rect(28, 44, 72, 46, "#FFFFFF")
    a.oval(40, 22, 62, 38, "#8A5A2B")
    a.line([(46, 30), (56, 30)], "#FFFFFF", 1.0)


def cyclone_map(a):
    storm(a)


def tunnel_fire(a):
    """A road tunnel mouth in a hillside at night, a lorry inside it on fire, smoke pouring out."""
    a.sky(SKY_NIGHT, 100)
    a.hills(46, "#24364F", ((20, 26), (62, 34), (96, 20)))
    a.rect(0, 46, 100, 100, "#2E4460")
    # the portal: a concrete arch with a dark mouth
    a.oval(24, 20, 76, 110, "#B8BFC7")
    a.rect(24, 64, 76, 100, "#B8BFC7")
    a.oval(30, 28, 70, 108, "#15100E")
    a.rect(30, 66, 70, 100, "#15100E")
    # glow of the fire inside the mouth
    a.oval(36, 44, 64, 96, "#7A2E12")
    a.oval(41, 54, 59, 94, "#C6501C")
    # the road running into the tunnel
    a.poly([(30, 100), (70, 100), (62, 80), (38, 80)], "#3A3F47")
    a.poly([(49, 100), (51, 100), (50.6, 82), (49.4, 82)], "#F4F1EA")
    # the lorry, seen from behind
    a.rect(41, 62, 59, 84, "#59626E")
    a.rect(43, 64, 57, 80, "#3C444E")
    a.rect(42, 84, 46, 88, "#0B0B0B")
    a.rect(54, 84, 58, 88, "#0B0B0B")
    a.flame(45, 64, 12)
    a.flame(55, 66, 14)
    a.flame(50, 62, 18)
    # smoke leaving the mouth and rising up the hillside
    a.smoke(50, 40, 9, "#59606B")
    a.smoke(40, 34, 6, "#6B7280")
    a.smoke(62, 30, 7, "#4B5563")
    # warning lights on the road outside
    a.rect(10, 78, 22, 86, "#B3261E")
    a.rect(12, 74, 15, 78, "#4DA3FF")
    a.rect(78, 80, 92, 88, "#E9A23B")
    a.rect(86, 76, 89, 80, "#F9C74F")


def golf(a):
    """A green with a flagstick, the hole, a ball near it and a bunker."""
    a.sky(SKY_DAY, 60)
    a.hills(58, "#4E9A5C", ((12, 12), (50, 8), (88, 14)))
    a.rect(0, 60, 100, 100, "#3E9B57")
    a.oval(14, 62, 86, 96, "#63B874")
    a.oval(4, 78, 30, 96, "#EBD9A8")
    a.oval(54, 76, 62, 80, "#14321E")
    a.rect(57.4, 22, 58.6, 78, "#F4F1EA")
    a.poly([(58.6, 22), (80, 30), (58.6, 38)], "#B3261E")
    a.circle(40, 82, 3, "#FFFFFF")
    a.sun(14, 18, 8)


SCENES = {name: fn for name, fn in list(globals().items())
          if callable(fn) and getattr(fn, "__module__", None) == __name__ and name not in ("render", "Art")}


def render(name, w, h):
    if name not in SCENES:
        raise SystemExit("no such scene: %r" % name)
    art = Art(w, h)
    SCENES[name](art)
    return art.done()

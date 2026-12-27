"""Dust Circuit: a rolling start on the salt flats."""

import random

import numpy as np

TITLE = "Dust Circuit"
ACTIONS = ("Coast", "Gas", "Brake", "Left", "Right")
NEUTRAL = 0
STYLES = ("Mesa rally", "Timing loop")
HELP = ("Win in the mint car. Gas +1, draft +2 behind a rival. Pull out to pass! "
        "Brake -2 early: reach the bend at or below your lane's grip number or skid. "
        "Steering holds speed. X means blocked.")
LIMIT = 150


class Game:
    def __init__(self, seed: int):
        rng = random.Random(seed)
        self.bends = []
        end = 0
        for _ in range(5):
            start = end + rng.randint(46, 72)
            end = start + rng.randint(18, 26)
            self.bends.append((start, end, rng.choice((0, 2)), rng.randint(2, 4)))
        self.finish = end + rng.randint(38, 55)
        self.rivals = {1: rng.randint(10, 13), rng.choice((0, 2)): rng.randint(18, 23)}
        self.lane, self.speed = 1, 3
        self.tick = self.pos = 0
        self.done = self.won = False
        self.event = ""

    @property
    def score(self):
        return min(self.pos, self.finish) + 50 * self.won

    def bend(self, pos):
        for curve in self.bends:
            if pos < curve[1]:
                return curve
        return self.finish + 100, self.finish + 101, 1, 8

    def gap(self, lane):
        return self.rivals.get(lane, -1000) - self.pos

    @property
    def draft(self):
        return 4 <= self.gap(self.lane) <= 14

    def step(self, action: int):
        if self.done or type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError("Race over or invalid control")
        self.tick += 1
        recovering = self.event == "SKID"
        self.event = ""
        if action == 1 and not recovering:
            self.speed = min(8, self.speed + 1 + self.draft)
        elif action == 2:
            self.speed = max(0, self.speed - 2)
        elif action >= 3:
            lane = max(0, min(2, self.lane + (-1 if action == 3 else 1)))
            if abs(self.gap(lane)) >= 4:
                self.lane = lane
            else:
                self.event = "BLOCK"

        start, _, bank, base = self.bend(self.pos)
        if self.pos + self.speed >= start and self.speed > base + 2 - abs(self.lane - bank):
            self.speed = 1
            self.event = "SKID"
        dest = self.pos + self.speed
        for lane, pos in self.rivals.items():
            corner, _, _, grip = self.bend(pos)
            pace = 6 if lane == 1 else 5
            if pos + pace >= corner:
                pace = grip + (lane == 1)
            ahead = pos + pace
            if lane == self.lane:
                if pos > self.pos and dest > ahead - 4:
                    dest, self.speed = ahead - 4, pace
                    self.event = "BOXED"
                elif pos < self.pos:
                    ahead = min(ahead, dest - 4)
            if pos >= self.pos and ahead < dest:
                self.event = "PASS"
            self.rivals[lane] = ahead
        self.pos = dest
        leader = max(self.rivals.values())
        self.done = max(dest, leader) >= self.finish or self.tick == LIMIT
        self.won = dest >= self.finish and dest > leader

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError("Unknown view")
        image = np.empty((280, 456, 3), np.uint8)
        image[:] = INK
        start, end, bank, base = self.bend(self.pos)
        turn = start - self.pos

        def project(d):
            drift = (bank - 1) * min(max(0, d - max(turn, 0)), end - max(start, self.pos))
            if style:
                return 228 + int(3 * drift), 193 - round(6.5 * d), 81
            scale = 16 / (16 + d)
            return 228 + int(2 * drift), 36 + round(168 * scale), round(103 * scale)

        if style:
            image[32:232, ::18] = image[32:232:18] = (31, 55, 73)
        else:
            _mesa(image)
        for y in range(32 if style else 76, 232):
            d = (193 - y) / 6.5 if style else 2688 / (y - 36) - 16
            x, _, w = project(d)
            left, right = x - 3 * w // 2, x + 3 * w // 2
            mark = int((self.pos + d) // 3) % 2
            kerb = (PAPER if mark else CORAL) if not style else CYAN
            image[y, left-5:right+5] = kerb
            image[y, left:right] = (26, 42, 62) if style else (85 + 4 * mark, 71, 82)
            if start <= self.pos + d < end:
                edge = left if bank == 0 else right - w
                image[y, edge:edge+w] = (28, 83, 86) if style else (149, 103, 61)
                image[y, edge+3:edge+6] = GOLD
            if mark:
                for boundary in (x - w // 2, x + w // 2):
                    image[y, boundary-1:boundary+2] = PAPER
            if style and int(self.pos + d) % 5 == 0:
                image[y, left-14:left] = image[y, right:right+14] = PAPER
            if 0 <= self.pos + d - self.finish < 3:
                for i in range(18):
                    dark = (i + int((self.pos + d - self.finish) * 2 / 3)) % 2
                    image[y, left+i*w//6:left+(i+1)*w//6] = INK if dark else PAPER

        cars = [(self.gap(l), l, CORAL if l == 1 else GOLD) for l in self.rivals]
        cars.append((0, self.lane, CYAN))
        for gap, lane, color in sorted(cars, reverse=True):
            if not ((-5 if style else 0) <= gap <= (23 if style else 49)):
                continue
            x, y, w = project(gap)
            _car(image, x + (lane - 1) * w, y, w, color, style)

        image[:32] = image[232:] = INK
        rank = 1 + sum(p >= self.pos for p in self.rivals.values())
        _text(image, 12, 8, f"P{rank}/3  {max(0, self.finish-self.pos)}M", PAPER, 3)
        _text(image, 198, 8, f"SPD {self.speed}", CYAN, 3)
        label = self.event or ("DRAFT" if self.draft else "")
        if self.draft and self.event != "SKID":
            image[26:29, 198:256] = GOLD
        if self.done:
            label = "WIN" if self.won else "LOST"
        _text(image, 338, 8, label, CORAL if label in ("SKID", "LOST", "BOXED") else GOLD, 3)
        prompt = "FINISH" if bank == 1 else ("LEFT" if bank == 0 else "RIGHT")
        _text(image, 12, 239, prompt, GOLD, 3)
        if bank != 1:
            _text(image, 12, 261, f"IN {turn}M" if turn > 0 else "NOW", PAPER)
        _text(image, 110, 250, "GRIP", PAPER)
        for lane in range(3):
            cap = min(8, base + 2 - abs(lane - bank))
            x = 170 + lane * 94
            selected = lane == self.lane
            image[237:275, x:x+86] = CYAN if selected else (53, 65, 85)
            ink = INK if selected else PAPER
            _text(image, x+10, 246, str(cap), ink, 4)
            if abs(self.gap(lane)) < 4:
                _text(image, x+49, 246, "X", CORAL, 4)
            elif lane in self.rivals:
                _text(image, x+33, 251, f"{self.gap(lane):+}", ink)
            if style:
                for i in range(cap):
                    image[269:272, x+6+i*9:x+13+i*9] = ink
        return image


INK, PAPER = (14, 22, 41), (255, 243, 211)
CYAN, CORAL, GOLD = (58, 245, 212), (255, 97, 91), (255, 196, 65)


def _mesa(image):
    image[32:77] = np.linspace((217, 96, 106), (255, 207, 121), 45)[:, None]
    image[77:232] = np.linspace((185, 101, 77), (245, 157, 96), 155)[:, None]
    y, x = np.ogrid[:77, :456]
    image[:77][(x - 316)**2 + (y - 61)**2 < 21**2] = PAPER
    for x, peak, w in ((42, 42, 18), (85, 50, 13), (146, 61, 11), (389, 49, 26), (435, 44, 7)):
        for y in range(peak, 81):
            r = w + max(0, y-65) * 2
            image[y, max(0, x-r):x+r] = (125, 66, 88)
            image[y, x:x+r] = (161, 77, 83)


def _car(image, x, y, w, color, overhead):
    u = 2 if overhead else max(1, w // 18)

    def rect(a, b, c, d, shade):
        image[y+b*u:y+d*u, x+a*u:x+c*u] = shade

    if overhead:
        rect(-2, -6, 2, 6, color)
        rect(-4, -5, 4, -4, color)
        rect(-4, 4, 4, 6, color)
        for a in (-4, 2):
            for b in (-4, 1):
                rect(a, b, a+2, b+3, INK)
        rect(-1, -2, 1, 2, INK)
        rect(-1, -5, 1, -3, PAPER)
    else:
        rect(-6, -2, 6, 2, INK)
        rect(-3, -6, 3, -3, color)
        rect(-2, -5, 2, -3, INK)
        rect(-5, -3, 5, 0, color)
        rect(-4, 0, 4, 1, color)
        for a in (-4, 2):
            rect(a, -2, a+2, -1, PAPER)
        rect(-1, -3, 1, 1, INK)


# Three bits per row of a dashboard glyph.
_FONT = dict(zip("0123456789ABCDEFGHIJKLMNPRSTWX/+ -", (
    "75557", "26227", "71747", "71717", "55711", "74717", "74757", "71111", "75757", "75717",
    "25755", "65656", "74447", "65556", "74647", "74644", "74557", "55755", "72227", "11152",
    "55655", "44447", "57555", "57775", "75744", "65655", "74717", "72222", "55575", "55255",
    "11244", "02720", "00000", "00700")))
_FONT["O"] = _FONT["0"]


def _text(image, x, y, value, color, s=2):
    for ch in value:
        for j, row in enumerate(_FONT[ch]):
            for i in range(3):
                if int(row) & (4 >> i):
                    image[y+j*s:y+(j+1)*s, x+i*s:x+(i+1)*s] = color
        x += 4 * s

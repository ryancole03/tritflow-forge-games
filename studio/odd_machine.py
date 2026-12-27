"""Odd Machine: identify a travelling four-station press before sealing a run."""

import random

import numpy as np

TITLE = "Odd Machine"
ACTIONS = ("Key 0", "Key 1", "Key 2", "Start/redo")
STYLES = ("Brass press", "Pulse bench")
HELP = ("Each dial A-D hides 1,2,3 under keys 0-2. Output advances that many dials (D to A). "
        "Test up to 12 keys. 3 starts or restarts printing here. Match GOAL (* any). One wrong print loses.")
LIMIT = 29
DIALS = "ABCD"


class Game:
    def __init__(self, seed: int):
        rng = random.Random(seed)
        self._drums = [rng.sample((1, 2, 3), 3) for _ in DIALS]
        self.dial = rng.randrange(4)
        self.goal = tuple(0 if i in (2, 5) else rng.randint(1, 3) for i in range(8))
        self.seen = [[0, 0, 0] for _ in DIALS]
        self.last = None
        self.probes = 12
        self.printing = False
        self.tape = []
        self.tick = self.score = 0
        self.done = self.won = False

    def step(self, action: int):
        if self.done or not isinstance(action, int) or not 0 <= action < len(ACTIONS):
            raise ValueError("invalid press action")
        self.tick += 1
        if action == 3:
            self.printing = True
            self.tape.clear()
            self.score = 0
        else:
            out = self._drums[self.dial][action]
            self.seen[self.dial][action] = out
            self.last = self.dial, action, out
            self.dial = (self.dial + out) % 4
            if self.printing:
                target = self.goal[len(self.tape)]
                self.tape.append(out)
                if target and out != target:
                    self.done = True
                else:
                    self.score = len(self.tape)
                    if self.score == len(self.goal):
                        self.done = self.won = True
            else:
                self.probes -= 1
                self.printing = self.probes == 0
        self.done |= self.tick == LIMIT

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError("bad view")
        im = np.empty((280, 456, 3), dtype=np.uint8)
        if style:
            im[:] = NIGHT
            _console(im, self)
            ink, accent = ICE, LIME
        else:
            im[:] = WINE
            _press(im, self)
            ink, accent = PAPER, GOLD
        mode = "PRINT" if self.printing else "TEST"
        if self.done:
            mode = "MATCH" if self.won else "MISS" if self.score < len(self.tape) else "TIME UP"
        _text(im, 13, 10, mode, accent)
        _text(im, 132, 10, f"PROBES {self.probes:02}", ink)
        _text(im, 349, 10, f"TURNS {LIMIT - self.tick:02}", ink)
        im[248:250, 9:447] = accent
        if self.last is None:
            info = "0 1 2 TEST KEYS"
        else:
            dial, key, out = self.last
            info = f"LAST {DIALS[dial]}   KEY {key}   OUT {out}"
        _text(im, 15, 260, info, ink)
        _text(im, 375, 260, f"NOW {DIALS[self.dial]}", accent)
        return im


# Original four-by-five stamped lettering, rows encoded as hex digits.
_FONT = dict(zip("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ*?", (
    "69996", "26227", "e168f", "e161e", "99f11", "f8e1e", "68e96", "f1244", "69696", "69716",
    "69f99", "e9e9e", "78887", "e999e", "f8e8f", "f8e88", "78b97", "99f99", "72227", "31196",
    "9aca9", "8888f", "9ff99", "9db99", "69996", "e9e88", "699b7", "e9ea9", "7861e", "f2222",
    "99996", "99964", "99ff9", "99699", "99622", "f124f", "96f69", "69202")))
_GLYPHS = {ch: np.kron([[int(row, 16) & bit for bit in (8, 4, 2, 1)] for row in rows],
                        np.ones((2, 2))).astype(bool) for ch, rows in _FONT.items()}


def _text(im, x, y, s, color):
    for ch in str(s):
        if ch != " ":
            im[y:y+10, x:x+8][_GLYPHS[ch]] = color
        x += 11


WINE, COPPER, GOLD = (43, 26, 39), (128, 61, 39), (255, 189, 76)
PAPER, JADE = (255, 237, 191), (112, 245, 203)
NIGHT, GRID, ICE, LIME = (7, 15, 34), (29, 56, 80), (115, 218, 255), (203, 255, 110)


def _disc(im, x, y, r, color):
    v, u = np.ogrid[-r:r+1, -r:r+1]
    im[y-r:y+r+1, x-r:x+r+1][v*v + u*u <= r*r] = color


def _press(im, g):
    # Two strips of perforated paper above a four-position flywheel.
    im[32:86, 10:446] = COPPER
    for row, (name, strip) in enumerate((("GOAL", g.goal), ("PRINT", g.tape))):
        y = 37 + 24 * row
        im[y:y+20, 15:323] = PAPER
        _text(im, 21, y+5, name, WINE)
        for i in range(8):
            x = 80 + 30*i
            im[y+2:y+18:5, x:x+2] = COPPER
            if i == len(g.tape) and not g.done:
                im[y:y+20, x+3:x+29] = GOLD
            if i < len(strip):
                _text(im, x+11, y+5, strip[i] or "*", WINE)
    _text(im, 341, 42, "3 REDO" if g.printing else "3 START", PAPER)
    _text(im, 341, 66, "DIAL " + DIALS[g.dial], PAPER)
    for r, color in ((74, COPPER), (71, GOLD), (68, WINE), (51, COPPER), (46, WINE)):
        _disc(im, 93, 167, r, color)
    for i, (dx, dy) in enumerate(((0,-1), (1,0), (0,1), (-1,0))):
        x, y = 93 + 55*dx, 167 + 55*dy
        if i == g.dial:
            im[min(167,y)-4:max(167,y)+5, min(93,x)-4:max(93,x)+5] = JADE
        _disc(im, x, y, 18, COPPER)
        _disc(im, x, y, 15, JADE if i == g.dial else PAPER)
        _text(im, x-4, y-5, DIALS[i], WINE)
    for x, y in ((72,146), (72,188), (114,146), (114,188)):
        _disc(im, x, y, 5, GOLD)
    _disc(im, 93, 167, 21, GOLD)
    _disc(im, 93, 167, 16, COPPER)
    _disc(im, 93, 167, 8, PAPER)
    im[94:240, 184:446] = COPPER
    _text(im, 196, 102, "KEY", PAPER)
    for key in range(3):
        _text(im, 267 + 64*key, 102, key, PAPER)
    for i, row in enumerate(g.seen):
        y = 119 + 30*i
        im[y:y+26, 189:441] = JADE if i == g.dial else GOLD
        _text(im, 206, y+8, DIALS[i], WINE)
        for key, out in enumerate(row):
            x = 244 + 64*key
            im[y+3:y+23, x:x+54] = WINE
            _text(im, x+9, y+8, out or "?", PAPER)
            for j in range(out):
                _disc(im, x+27+8*j, y+13, 3, GOLD)


def _pulse(im, x, y, n, color):
    top = y - n*10
    im[top:y+2, x-6:x-4] = color
    im[top:y+2, x+5:x+7] = color
    im[top:top+2, x-6:x+7] = color


def _console(im, g):
    im[31:239:10, 9:447] = GRID
    im[31:239, 9:447:10] = GRID
    im[31:239, 214:221] = NIGHT
    _text(im, 11, 43, "KEY", ICE)
    for key in range(3):
        y = 109 + 60*key
        _text(im, 22, y-27, key, ICE)
        im[y:y+2, 46:209] = ICE
        for i, row in enumerate(g.seen):
            x = 66 + 40*i
            color = LIME if i == g.dial else ICE
            if key == 0:
                im[38:58, x-14:x+15] = color
                _text(im, x-4, 43, DIALS[i], NIGHT)
            _text(im, x-4, y-46, row[key] or "?", color)
            if row[key]:
                _pulse(im, x, y, row[key], color)
    _text(im, 351, 43, "3 REDO" if g.printing else "3 START", ICE)
    for row, (name, strip) in enumerate((("GOAL", g.goal), ("PRINT", g.tape))):
        y = 118 + 104*row
        color = ICE if row else LIME
        _text(im, 231, y-75, name, color)
        im[y:y+2, 231:440] = color
        for i in range(8):
            x = 244 + 26*i
            if i == len(g.tape) and not g.done:
                im[y-56:y+8, x-11:x+12] = (69, 76, 107)
            if i < len(strip):
                _text(im, x-4, y-49, strip[i] or "*", color)
                _pulse(im, x, y, strip[i], color)

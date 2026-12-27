"""Orbit Breaker: bank a spark between concentric rings."""

import math
import random

import numpy as np

TITLE = "Orbit Breaker"
ACTIONS = ("Turn CCW", "Hold", "Turn CW")
NEUTRAL = 1
STYLES = ("Neon planetarium", "Mechanical clockwork")
HELP = ("Break all 4 gold arcs in 6 shots. Turn the blue shield to catch the spark. "
        "Centre sends it straight; edges angle it. Dots show your aim. CW = clockwise, CCW = counterclockwise.")
LIMIT = 72


def _gap(a, b):
    return (a - b + 12) % 24 - 12


class Game:
    def __init__(self, seed: int):
        rng = random.Random(seed)
        phase = rng.randrange(24)
        self.targets = [(phase + i + rng.randint(-1, 1)) % 24 for i in range(0, 24, 6)]
        self.spin = rng.choice((-1, 1))
        self.bank = self.landing = self.launch = rng.randrange(24)
        self.shield = (self.landing + rng.randint(-2, 2)) % 24
        self.tick = self.score = 0
        self.done = self.won = self.dropped = False
        self.last = "READY"

    def step(self, action: int):
        if self.done or type(action) is not int or not 0 <= action < 3:
            raise ValueError("invalid action or finished game")
        self.tick += 1
        self.shield = (self.shield + action - 1) % 24
        if self.tick % 12 == 6:
            self.launch = self.landing
            offset = _gap(self.launch, self.shield)
            self.dropped = abs(offset) > 2
            if self.dropped:
                offset = 0  # The safety rail returns a spent spark, costing a shot.
            self.bank = (self.launch + 2 * offset) % 24
            # Equal angles at the circular wall: the reflected chord spans the same arc.
            self.landing = (self.bank + 2 * offset) % 24
            self.last = "DROP" if self.dropped else "CAUGHT"
        elif self.tick % 12 == 0:
            self.targets = [(t + self.spin) % 24 for t in self.targets]
            if not self.dropped:
                self.targets = [t for t in self.targets if abs(_gap(t, self.bank)) > 1]
                self.last = "HIT" if self.score < 4 - len(self.targets) else "MISS"
            self.score = 4 - len(self.targets)
            self.won = not self.targets
            self.done = self.won or self.tick == LIMIT

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError("unknown style")
        return _draw(self, style)


# Hand-drawn three-bit rows, top to bottom.
_FONT = dict(zip("0123456789ABCDEFGHIKLMNOPRSTUVWY ", (
    "75557", "26227", "71747", "71717", "55711", "74717", "74757", "71111", "75757", "75717",
    "25755", "65656", "74447", "65556", "74647", "74644", "74557", "55755", "72227", "55655", "44447",
    "57755", "57775", "75557", "75744", "75655", "74717", "72222", "55557", "55552", "55775",
    "55222", "00000")))


def _label(img, x, y, text, colour, size=3):
    x -= (4 * len(text) - 1) * size // 2
    for char in text:
        for j, bits in enumerate(_FONT[char]):
            for i in range(3):
                if int(bits) & (4 >> i):
                    a, b = x + i * size, y + j * size
                    img[b:b + size, a:a + size] = colour
        x += 4 * size


def _disc(img, pos, r, colour):
    x, y = map(round, pos)
    v = np.arange(-r, r + 1) ** 2
    img[y-r:y+r+1, x-r:x+r+1][v[:, None] + v <= r*r] = colour


def _draw(g, clock):
    img = np.empty((280, 452, 3), dtype=np.uint8)
    paper, line, ink = ((248, 229, 182), (175, 125, 69), (62, 37, 28)) if clock else (
        (11, 13, 43), (53, 62, 115), (231, 243, 255))
    gold, blue = ((245, 156, 18), (19, 100, 163)) if clock else ((255, 206, 64), (53, 233, 255))
    hot = (182, 30, 41) if clock else (255, 105, 177)
    img[:] = paper
    cx, panel = (312, 86) if clock else (140, 366)
    face = img[:, cx-140:cx+140]
    y, x = np.ogrid[-140:140, -140:140]
    r = np.hypot(x, y)
    a = np.arctan2(x, -y) * (12 / math.pi)
    notch = abs((a + .5) % 1 - .5)

    def point(angle, radius):
        theta = angle * math.pi / 12
        return cx + radius * math.sin(theta), 140 - radius * math.cos(theta)

    if clock:
        face[r < 136] = ink
        face[r < 129 + 5 * (notch < .24)] = line
        face[r < 122] = paper
        face[(r < 112) & (notch < .022)] = (219, 191, 141)
        face[r < 38 + 6 * (abs((a + 1) % 2 - 1) < .45)] = ink
        face[(r < 33) & (r > 15) & (abs((a + 2) % 4 - 2) > .36)] = paper
        face[r < 10] = line
        face[(r < 8) & (abs(x + y) < 2)] = ink
    else:
        face[r < 135] = (23, 20, 65)
        face[r < 100] = (17, 17, 55)
        for i in range(78):
            _disc(img, point(i * 9.17, 32 + i * 67 % 99), int(i % 5 == 0), line)
        face[r < 25] = (119, 68, 185)
        face[(r < 23) & (x - y < 7)] = (183, 116, 248)
        face[(abs(np.hypot(x, 3 * y + x) - 37) < 2) & ((y > 0) | (r > 25))] = ink
        face[abs(r - 129) < .8] = line
    face[(abs(r - 112) < 1.5) | (abs(r - 51) < 1)] = line
    face[(notch < .032) & ((abs(r - 112) < 6) | (abs(r - 51) < 4))] = ink

    phase = g.tick % 12
    for target in g.targets:
        t = target + g.spin * phase / 12
        arc = abs(_gap(a, t))
        if clock:
            face[(arc < 1.48) & (abs(r - 112) < 10)] = ink
            face[(arc < 1.4) & (abs(r - 112) < 8)] = gold
            for k in (-1, 0, 1):
                _disc(img, point(t + k, 112), 3, ink)
                _disc(img, point(t + k, 112), 1, paper)
        else:
            band = abs(r - 112) + 6 * arc
            face[band < 13] = (128, 66, 49)
            face[band < 9] = gold
            face[band < 4] = ink
        for k in (-1, 1):
            for j in range(5):
                _disc(img, point(t + g.spin * (0.14 - j * .07), 129 + j * k), 1,
                      paper if clock else ink)

    d = abs(_gap(a, g.shield))
    if clock:
        face[(d < 2.46) & (abs(r - 51) < 8 + 4 * (notch < .27))] = ink
        face[(d < 2.33) & (abs(r - 51) < 6 + 4 * (notch < .2))] = blue
    else:
        face[(d < 2.48) & (abs(r - 51) < 9)] = (22, 86, 135)
        face[(d < 2.42) & (abs(r - 51) < 5) & (notch < .43)] = blue
    _disc(img, point(g.shield, 51), 5, paper)
    _disc(img, point(g.shield, 51), 3, ink)

    # Path to the catch, plus a conditional aim guide, never a target selector.
    rim = np.array(point(g.bank, 112))
    catch = np.array(point(g.landing, 51))
    for i in range(1, 12):
        _disc(img, rim + (catch - rim) * i / 12, 1, line)
    if phase < 6:
        ball = rim + (catch - rim) * phase / 6
        offset = _gap(g.landing, g.shield)
        if abs(offset) <= 2:
            aim = np.array(point(g.landing + 2 * offset, 112))
            for i in range(1, 9):
                _disc(img, catch + (aim - catch) * i / 9, 2, blue)
    else:
        launch = np.array(point(g.launch, 51))
        ball = launch + (rim - launch) * (phase - 6) / 6
    _disc(img, catch, 5, hot)
    _disc(img, catch, 3, paper)
    _disc(img, ball, 8, ink if clock else (110, 42, 118))
    _disc(img, ball, 6, line if g.dropped and phase >= 6 else hot)
    _disc(img, ball - 2, 2 if clock else 3, (255, 255, 255))

    img[10:270, panel-76:panel+76] = line
    img[12:268, panel-74:panel+74] = paper if clock else (24, 27, 65)
    _label(img, panel, 24, "BREAK 4", ink, 4)
    for i in range(4):
        p = panel - 45 + 30 * i, 64
        _disc(img, p, 10, ink if clock else line)
        _disc(img, p, 8, paper if i < g.score else gold)
    _label(img, panel, 92, "SPIN " + ("CW" if g.spin > 0 else "CCW"), ink)
    _label(img, panel, 122, f"SHOTS {LIMIT // 12 - g.tick // 12}", ink)
    img[154:156, panel-58:panel+58] = line
    stage = "CATCH" if phase < 6 else "BANK"
    _label(img, panel, 177, f"{stage} {6 - phase % 6}" if not g.done else "END", blue, 4)
    result = ("WIN" if g.won else "LOST") if g.done else g.last
    _label(img, panel, 225, result, hot if result in ("DROP", "MISS", "LOST") else ink, 4)
    return img

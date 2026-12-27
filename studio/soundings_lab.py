"""Witness Room: untangle conflicting accounts of a backstage ruby theft."""

import random
from functools import lru_cache
from itertools import combinations
from math import isqrt
from numbers import Integral

import numpy as np


TITLE = "Witness Room"
ACTIONS = ("Next mic", "Prev mic", "Ask A", "Ask B", "Check", "Next ID", "Prev ID", "Strike", "Accuse")
NEXT_MIC, PREV_MIC, ASK_A, ASK_B, CHECK, NEXT_ID, PREV_ID, STRIKE, ACCUSE = range(len(ACTIONS))
STYLES = ("Pins and string", "Night broadcast")
LIMIT = 48
HELP = (
    "Find the ruby thief. Each ID shows their exact prop kit (dash = absent). "
    "Each mic always tells the truth OR always reverses yes/no. Ask A or B (1 each): "
    "did the thief carry that prop? Check (2): ask about a rehearsal flash; TEST shows "
    "the known fact then their reply. Compare answers even before trusting a mic. "
    "Switch mics and IDs independently. Strike toggles a pencil note. Accuse the selected "
    "ID before time runs out. Six credits, one accusation."
)

PROPS = ("BELL", "HARP", "KEY", "FAN", "ROSE")
IDS = ("PAX", "IRIS", "OTTO", "LUX", "SID", "ZOE", "RUE", "JAX")
MICS = ("DOVE", "BECK", "ORLA", "FENN", "KITE")
_EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (0, 4))


@lru_cache(maxsize=1)
def _adaptive_rosters():
    # One representative per complementary pair, excluding empty/full.
    kits = [tuple(bool(mask & (1 << i)) for i in range(5)) for mask in range(1, 16)]
    rosters = []
    for roster in combinations(kits, 4):
        balanced = set()
        for a, b in _EDGES:
            same = tuple(kit[a] == kit[b] for kit in roster)
            if sum(same) == 2:
                # Canonicalise exchanging the two sides of a split. Two distinct
                # balanced splits would identify all four pairs without branching.
                balanced.add(tuple(bit == same[0] for bit in same))
        if len(balanced) == 1:
            rosters.append(roster)
    return tuple(rosters)


def _reply(value):
    return "?" if value is None else "Y" if value else "N"


class Game:
    def __init__(self, seed: int):
        rng = random.Random(int(seed))
        # Relabel props in both the roster and the connected square with a tail.
        order = rng.sample(range(5), 5)
        kits = []
        for base in rng.choice(_adaptive_rosters()):
            kit = tuple(base[i] for i in order)
            kits.extend((kit, tuple(not bit for bit in kit)))
        rng.shuffle(kits)
        self.kits = tuple(kits)
        edges = [(order.index(a), order.index(b)) for a, b in _EDGES]
        rng.shuffle(edges)
        self.channels = tuple(tuple(rng.sample(edge, 2)) for edge in edges)
        self.rehearsal = tuple(rng.choice((False, True)) for _ in MICS)
        self._culprit = rng.randrange(len(IDS))
        self._inverted = tuple(rng.choice((False, True)) for _ in MICS)
        self.replies = [[None, None, None] for _ in MICS]
        self.struck = [False] * len(IDS)
        self.mic = self.suspect = self.tick = 0
        self.credits = 6
        self.done = self.won = False
        self.message = "FIND THE RUBY THIEF"

    @property
    def score(self):
        # Only public progress: recorded answers, then a decisive arrest bonus.
        if self.won:
            return 10 + self.credits
        if self.done:
            return 0
        return sum(value is not None for row in self.replies for value in row)

    def _question(self, column):
        row = self.replies[self.mic]
        cost = 2 if column == 2 else 1
        if row[column] is not None:
            self.message = "ALREADY ON FILE"
            return
        if self.credits < cost:
            self.message = "NEED TWO CREDITS" if self.credits else "NO FUNDS - ACCUSE"
            return
        if column == 2:
            label = "TEST"
            truth = self.rehearsal[self.mic]
        else:
            prop = self.channels[self.mic][column]
            label = PROPS[prop]
            truth = self.kits[self._culprit][prop]
        row[column] = truth ^ self._inverted[self.mic]
        self.credits -= cost
        self.message = f"{MICS[self.mic]} / {label} : {'YES' if row[column] else 'NO'}"

    def step(self, action: int):
        if self.done:
            raise RuntimeError("case closed")
        if isinstance(action, bool) or not isinstance(action, Integral) or not 0 <= action < len(ACTIONS):
            raise ValueError("invalid action")
        self.tick += 1
        if action in (NEXT_MIC, PREV_MIC):
            self.mic = (self.mic + (1 if action == NEXT_MIC else -1)) % len(MICS)
            self.message = "ON MIC : " + MICS[self.mic]
        elif action in (ASK_A, ASK_B, CHECK):
            self._question(int(action) - ASK_A)
        elif action in (NEXT_ID, PREV_ID):
            self.suspect = (self.suspect + (1 if action == NEXT_ID else -1)) % len(IDS)
            self.message = "SELECTED : " + IDS[self.suspect]
        elif action == STRIKE:
            self.struck[self.suspect] = not self.struck[self.suspect]
            verb = "STRUCK" if self.struck[self.suspect] else "RESTORED"
            self.message = verb + " : " + IDS[self.suspect]
        else:
            self.done = True
            self.won = self.suspect == self._culprit
            self.message = ("RUBY FOUND : " if self.won else "WRONG ARREST : ") + IDS[self.suspect]
        if self.tick == LIMIT and not self.done:
            self.done = True
            self.message = "TIME EXPIRED"

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError("unknown style")
        screen = _Screen(style)
        if style == 0:
            _board(screen, self)
        else:
            _broadcast(screen, self)
        return screen.rgb


# Original narrow block lettering. Wide diagonals keep names legible at small sizes.
_GLYPHS = {
    "A": "2/5/7/5/5", "B": "6/5/6/5/6", "C": "3/4/4/4/3", "D": "6/5/5/5/6",
    "E": "7/4/6/4/7", "F": "7/4/6/4/4", "G": "3/4/5/5/3", "H": "5/5/7/5/5",
    "I": "7/2/2/2/7", "J": "1/1/1/5/2", "K": "5/5/6/5/5", "L": "4/4/4/4/7",
    "M": "11/1B/15/11/11", "N": "9/D/B/9/9", "O": "2/5/5/5/2", "P": "6/5/6/4/4",
    "Q": "2/5/5/7/3", "R": "6/5/6/5/5", "S": "3/4/2/1/6", "T": "7/2/2/2/2",
    "U": "5/5/5/5/7", "V": "5/5/5/5/2", "W": "11/11/15/1B/11", "X": "5/5/2/5/5",
    "Y": "5/5/2/2/2", "Z": "7/1/2/4/7", "0": "7/5/5/5/7", "1": "2/6/2/2/7",
    "2": "6/1/2/4/7", "3": "6/1/2/1/6", "4": "5/5/7/1/1", "5": "7/4/6/1/6",
    "6": "3/4/7/5/7", "7": "7/1/2/2/2", "8": "7/5/7/5/7", "9": "7/5/7/1/6",
    "?": "6/1/2/0/2", ":": "0/2/0/2/0", "-": "0/0/7/0/0", "/": "1/1/2/4/4",
    " ": "0/0/0/0/0", ">": "4/2/1/2/4",
}


@lru_cache(maxsize=512)
def _letters(text, scale):
    rows = [[] for _ in range(5)]
    for char in text:
        width = 5 if char in "MW" else 4 if char == "N" else 3
        for row, bits in zip(rows, _GLYPHS[char].split("/")):
            row.extend(bool(int(bits, 16) & (1 << i)) for i in reversed(range(width)))
            row.append(False)
    return np.repeat(np.repeat(np.array(rows)[:, :-1], scale, 0), scale, 1)


@lru_cache(maxsize=2)
def _backdrop(style):
    y, x = np.indices((458, 600), dtype=np.int32)
    if style == 0:
        # Cork granules and a separate horizontal grain along the frame.
        speck = ((x * 83 + y * 149 + x * y * 7) % 53) - 26
        cork = speck + ((x // 3 * 7 + y // 2 * 17) % 19) - 9
        wood = (y * 9 + x // 33 + (x // 9 % 7)) % 15
        rim = (x < 8) | (x >= 592) | (y < 43) | (y >= 416)
        return np.where(rim[..., None], wood[..., None] + (56, 29, 20),
                        cork[..., None] + (166, 102, 58)).astype(np.uint8)
    grid = ((x % 24 == 0) | (y % 16 == 0)) * 7 + (y % 3 == 0) * 4
    return (grid[..., None] + (6, 13, 30)).astype(np.uint8)


class _Screen:
    def __init__(self, style):
        self.rgb = _backdrop(style).copy()

    def box(self, x, y, w, h, color):
        self.rgb[y:y + h, x:x + w] = color

    def oval(self, x, y, rx, ry, color):
        for dy in range(-ry, ry + 1):
            dx = isqrt((ry * ry - dy * dy) * rx * rx) // ry
            self.box(x - dx, y + dy, 2 * dx + 1, 1, color)

    def line(self, x, y, u, v, color, size=1):
        steps = max(abs(x - u), abs(y - v), 1)
        for i in range(steps + 1):
            self.box(x + (u - x) * i // steps, y + (v - y) * i // steps, size, size, color)

    def text(self, x, y, text, color, scale=2, center=False):
        mask = _letters(text, scale)
        h, w = mask.shape
        if center:
            x -= w // 2
        self.rgb[y:y + h, x:x + w][mask] = color


_INK = (48, 31, 39)
_PAPER = (251, 232, 183)
_RED = (166, 37, 36)
_GOLD = (255, 200, 61)
_TEAL = (24, 102, 94)


def _pin(s, x, y, selected):
    s.oval(x + 2, y + 3, 5, 4, (90, 47, 29))
    s.oval(x, y, 5, 5, _INK)
    s.oval(x, y - 1, 4, 4, _GOLD if selected else _RED)
    s.box(x - 2, y - 3, 2, 2, _PAPER)


def _prop(s, x, y, prop):
    """Five hand-painted inventory stamps, centered in 15 by 17 pixels."""
    if prop == 0:  # brass bell
        s.oval(x, y + 5, 2, 2, _INK)
        s.oval(x, y - 6, 2, 2, _INK)
        s.oval(x, y, 5, 6, _INK)
        s.oval(x, y, 4, 5, (226, 135, 24))
        s.box(x - 3, y - 2, 2, 5, _GOLD)
        s.box(x - 6, y + 3, 13, 3, _INK)
        s.box(x - 5, y + 3, 11, 1, _GOLD)
    elif prop == 1:  # concert harp
        for i in range(3):
            s.box(x - 3 + i * 2, y - 3, 1, 9 - i * 2, (117, 76, 37))
        s.line(x - 5, y - 5, x - 5, y + 6, _TEAL, 2)
        s.line(x - 5, y + 6, x + 4, y - 6, _INK, 2)
        s.line(x - 6, y - 5, x, y - 3, _TEAL, 2)
        s.line(x, y - 3, x + 4, y - 6, _TEAL, 2)
        s.box(x - 6, y + 6, 6, 2, _INK)
    elif prop == 2:
        s.line(x - 5, y + 5, x + 2, y - 2, _INK, 3)
        s.oval(x + 2, y - 3, 4, 4, _INK)
        s.oval(x + 2, y - 3, 2, 2, _GOLD)
        s.box(x - 3, y + 5, 2, 3, _INK)
        s.box(x, y + 2, 2, 3, _INK)
    elif prop == 3:
        for i in range(-6, 7, 2):
            s.line(x - 1, y + 4, x + i - 1, y - 6 + abs(i) // 2,
                   _RED if i % 4 else (205, 110, 51), 2)
        s.oval(x, y + 5, 2, 2, _INK)
    else:
        s.box(x, y, 2, 8, _TEAL)
        s.oval(x + 3, y + 3, 3, 1, _TEAL)
        s.oval(x - 2, y + 5, 2, 1, _TEAL)
        s.oval(x, y - 3, 5, 4, _RED)
        s.oval(x - 2, y - 4, 2, 2, (233, 86, 64))
        s.box(x, y - 3, 3, 2, _INK)


def _portrait(s, x, y, n):
    """Police sketch, origin at the bridge of the nose."""
    skin = ((223, 151, 97), (141, 78, 55), (248, 192, 128),
            (191, 116, 71), (119, 72, 53), (239, 172, 122), (153, 89, 62), (233, 164, 114))[n]
    hair = (_INK, (62, 35, 34), (218, 207, 177), (132, 47, 28), _INK, (65, 47, 54),
            (48, 32, 40), (142, 67, 30))[n]
    coat = (_TEAL, _RED, (59, 62, 87), (52, 100, 108), (128, 67, 45), (97, 61, 92),
            (58, 65, 124), (116, 97, 42))[n]
    s.box(x - 38, y - 30, 76, 64, _INK)
    s.box(x - 36, y - 28, 72, 60, (188, 180, 150))
    for offset in range(-25, 30, 8):
        s.box(x - 36, y + offset, 72, 1, (155, 146, 123))
        s.box(x - 35, y + offset - 1, 5, 2, _INK)
    s.oval(x, y + 29, 28, 11, coat)
    s.box(x - 6, y + 12, 13, 13, skin)
    for sign in (-1, 1):
        s.line(x + sign * 10, y + 19, x, y + 29, _PAPER, 3)
        s.line(x + sign * 17, y + 23, x + sign * 10, y + 31, _INK, 2)
    s.oval(x, y - 2, 18, 21, hair)
    if n == 1:
        for dx, dy in ((-15, -10), (13, -12), (-7, -18), (6, -19), (17, 0), (-17, 0)):
            s.oval(x + dx, y + dy, 8, 8, hair)
    if n == 5:
        s.oval(x + 15, y + 4, 7, 19, hair)
        s.oval(x - 15, y + 4, 7, 19, hair)
    s.oval(x, y + 2, 14, 17, skin)
    for sign in (-1, 1):
        ex = x + sign * 7
        s.oval(ex, y, 4, 2, _PAPER)
        s.box(ex - 1 + (n % 3 - 1), y - 1, 3, 4, _INK)
        s.line(ex - 4, y - 6, ex + 3, y - 4 - n % 3, hair, 2)
        if n in (1, 5):
            s.oval(x + 15 * sign, y + 9, 2, 4, _GOLD)
    s.line(x, y + 1, x - 2, y + 6, _INK)
    s.box(x - 2, y + 6, 4, 1, _INK)
    s.box(x - 4, y + 11, 9, 2, _RED if n % 2 else _INK)
    if n in (0, 4):
        s.box(x - 16, y - 20, 32, 9, coat)
        s.box(x - 17, y - 14, 34, 3, _GOLD)
        s.box(x - 22, y - 11, 45, 3, _INK)
    if n in (2, 4):
        s.box(x - 13, y - 3, 27, 2, _INK)
        for dx in (-13, 2):
            s.box(x + dx, y - 2, 2, 7, _INK)
            s.box(x + dx + 9, y - 2, 2, 7, _INK)
            s.box(x + dx, y + 4, 11, 1, _INK)
    if n == 2:
        s.oval(x - 4, y + 9, 5, 2, hair)
        s.oval(x + 4, y + 9, 5, 2, hair)
    if n == 3:
        for dx in range(-10, 14, 5):
            s.line(x + dx, y - 10, x + dx + 6, y - 24, hair, 4)
    if n == 5:
        s.oval(x - 10, y - 15, 12, 6, hair)
        s.oval(x + 10, y - 14, 4, 4, _RED)
    if n == 6:
        for dx in (-15, 15):
            s.oval(x + dx, y - 19, 8, 8, hair)
            s.box(x + dx - 4, y - 15, 9, 3, _GOLD)
        s.oval(x + 8, y + 5, 1, 1, _INK)
    if n == 7:
        s.oval(x + 5, y - 17, 18, 8, coat)
        s.box(x - 15, y - 13, 32, 3, _INK)
        for dx in (-8, 8):
            s.line(x, y + 8, x + dx, y + 10, hair, 3)
        s.oval(x, y + 16, 5, 4, hair)
    s.box(x - 38, y + 32, 76, 9, _PAPER)
    s.box(x - 38, y + 31, 76, 2, _INK)


def _paper(s, x, y, w, h, selected):
    s.box(x + 3, y + 4, w, h, (88, 46, 28))
    s.box(x, y, w, h, _INK)
    s.box(x + 1, y + 1, w - 2, h - 2, _GOLD if selected else (206, 173, 119))
    s.box(x + 4, y + 4, w - 8, h - 8, _PAPER)
    for i in range(7, w - 6, 6):
        s.box(x + i, y + h - 3, 2, 2, _INK)


def _board(s, g):
    s.box(0, 40, 600, 2, (217, 149, 76))
    s.box(0, 416, 600, 2, (217, 149, 76))
    s.text(17, 13, "WITNESS ROOM", _PAPER, 3)
    for dy in range(10):
        width = 10 - dy
        s.box(206 - width, 19 + dy, width * 2, 1, _RED)
    s.box(198, 14, 16, 5, (226, 59, 39))
    s.box(201, 15, 5, 2, _PAPER)
    s.text(248, 15, "FUNDS", _GOLD)
    for i in range(6):
        x = 316 + 24 * i
        s.oval(x, 20, 10, 10, _INK)
        if i < g.credits:
            s.oval(x, 19, 9, 9, (179, 105, 32))
            s.oval(x, 18, 8, 8, _GOLD)
            s.text(x, 13, "1", _INK, center=True)
    s.text(504, 15, f"TIME {LIMIT - g.tick:02}", _PAPER)

    for i, kit in enumerate(g.kits):
        x, y = 15 + 144 * (i % 4), 50 + 108 * (i // 4) + (i * 3 % 4)
        active = g.suspect == i
        _paper(s, x, y, 138, 102, active)
        _portrait(s, x + 45, y + 40, i)
        if g.struck[i]:
            s.line(x + 10, y + 14, x + 76, y + 67, _RED, 4)
            s.line(x + 76, y + 14, x + 10, y + 67, _RED, 4)
        if active:
            s.box(x + 88, y + 14, 42, 18, _INK)
        s.text(x + 109, y + 18, IDS[i], _GOLD if active else _INK, center=True)
        s.box(x + 90, y + 37, 38, 1, _RED)
        s.text(x + 109, y + 46, f"{i + 1:02}", _RED, 4, True)
        for j, present in enumerate(kit):
            cx, cy = x + 19 + 25 * j, y + 86
            if present:
                _prop(s, cx, cy, j)
            else:
                s.box(cx - 4, cy - 1, 9, 2, (133, 100, 73))
        if i % 4:
            s.line(x - 99, prev_y + 4, x + 45, y + 4, _RED, 2)
        prev_y = y
    for i in range(len(IDS)):
        _pin(s, 60 + 144 * (i % 4), 54 + 108 * (i // 4) + (i * 3 % 4), i == g.suspect)

    s.box(21, 273, 562, 28, (91, 55, 39))
    s.box(18, 270, 562, 28, _PAPER)
    s.text(34, 279, "PROPS", _RED)
    for j, label in enumerate(PROPS):
        _prop(s, 115 + j * 96, 284, j)
        s.text(132 + j * 96, 279, label, _INK)
    for x in (15, 568):
        s.box(x, 277, 19, 12, (214, 185, 123))
    for i, (a, b) in enumerate(g.channels):
        x, y = 14 + 116 * i, 309 + (i % 2) * 3
        active = g.mic == i
        _paper(s, x, y, 108, 96, active)
        s.box(x + 5, y + 6, 98, 17, _TEAL if not active else _INK)
        s.text(x + 55, y + 10, MICS[i], _GOLD if active else _PAPER, center=True)
        _pin(s, x + 13, y + 5, active)
        for j, prop in enumerate((a, b)):
            cy = y + 35 + 21 * j
            s.text(x + 9, cy - 5, "AB"[j], _RED)
            _prop(s, x + 28, cy, prop)
            s.text(x + 41, cy - 5, PROPS[prop], _INK)
        s.box(x + 7, y + 67, 94, 1, (149, 109, 76))
        s.text(x + 9, y + 74, "TEST " + _reply(g.rehearsal[i]) + " >", _INK)
        for j, answer in enumerate(g.replies[i]):
            cy = y + (35, 56, 79)[j]
            ink = (149, 109, 76) if answer is None else _TEAL if answer else _RED
            if answer is not None:
                s.oval(x + 91, cy, 9, 9, ink)
                s.oval(x + 91, cy, 7, 7, _PAPER)
            s.text(x + 91, cy - 5, _reply(answer), ink, center=True)

    s.text(16, 433, "ASK A/B : 1   CHECK : 2", _PAPER)
    s.box(222, 425, 358, 26, _PAPER)
    s.text(401, 433, g.message, _TEAL if g.won else _RED if g.done else _INK, center=True)


_NIGHT = (9, 17, 38)
_CYAN = (63, 241, 242)
_PINK = (255, 110, 148)
_WHITE = (219, 235, 254)
_MUTED = (130, 154, 191)


def _ident(s, x, y, n):
    """Scan-line profile ident for a broadcast feed, facing right."""
    light = (_CYAN, _PINK, _GOLD, (153, 157, 255), (94, 254, 168), (255, 147, 90),
             (236, 152, 255), (192, 230, 92))[n]
    s.box(x, y, 31, 31, _NIGHT)
    s.oval(x + 14, y + 11, 8, 9, light)
    s.box(x + 11, y + 11, 11, 11, light)
    s.box(x + 9, y + 17, 8, 8, light)
    s.line(x + 20, y + 10, x + 23, y + 15, light, 2)
    s.box(x + 18, y + 10, 4, 2, _NIGHT)
    s.box(x + 19, y + 17, 4, 1, _NIGHT)
    for dy in range(6):
        s.box(x + 8 - dy, y + 24 + dy, 10 + 2 * dy, 1, light)
    if n in (0, 4):
        s.box(x + 3, y + 6, 24, 2, light)
        s.box(x + 7, y + 2, 14, 5, light)
    if n in (1, 5):
        s.oval(x + 6, y + 9, 5, 7, light)
        s.box(x + 4, y + 10, 4, 12, light)
    if n == 3:
        for i in range(4):
            s.box(x + 9 + 3 * i, y + 1, 2, 5, light)
    if n in (2, 4):
        s.box(x + 12, y + 9, 11, 2, _NIGHT)
        s.box(x + 19, y + 9, 4, 4, _NIGHT)
    if n == 6:
        s.oval(x + 5, y + 6, 4, 4, light)
        s.oval(x + 16, y + 4, 4, 4, light)
    if n == 7:
        s.oval(x + 16, y + 5, 11, 4, light)
        s.box(x + 17, y + 20, 5, 4, light)
    s.oval(x + 10, y + 12, 4, 5, _NIGHT)
    s.box(x + 9, y + 10, 2, 5, light)
    for dy in range(3, 31, 5):
        s.box(x + 1, y + dy, 29, 1, (37, 58, 90))


def _broadcast(s, g):
    s.box(0, 0, 600, 38, _NIGHT)
    s.box(0, 37, 600, 2, _CYAN)
    s.oval(20, 18, 6, 6, _PINK)
    s.text(36, 11, "WITNESS ROOM", _WHITE, 3)
    s.text(248, 14, f"CREDIT {g.credits}", _CYAN)
    for i in range(6):
        s.box(330 + i * 16, 12, 12, 14, _CYAN if i < g.credits else (41, 62, 92))
    s.text(482, 14, f"TIME {LIMIT - g.tick:02}", _GOLD)

    s.box(9, 48, 276, 24, (26, 55, 88))
    s.text(22, 55, "ID", _WHITE)
    for i, label in enumerate(PROPS):
        s.text(113 + i * 38, 55, label, _WHITE, center=True)
    for i, kit in enumerate(g.kits):
        y = 76 + i * 41
        active = g.suspect == i
        s.box(9, y, 276, 38, (28, 78, 101) if active else (19, 33, 58))
        if active:
            s.box(9, y, 4, 38, _CYAN)
            s.box(13, y + 36, 272, 2, _CYAN)
        _ident(s, 17, y + 3, i)
        s.text(54, y + 14, IDS[i], _CYAN if active else _WHITE)
        if g.struck[i]:
            s.line(18, y + 31, 83, y + 5, _PINK, 3)
            s.line(18, y + 5, 83, y + 31, _PINK, 3)
        for j, present in enumerate(kit):
            x = 113 + 38 * j
            s.box(x - 15, y + 6, 30, 26, _NIGHT)
            if present:
                for dy in range(-9, 10):
                    half = 10 - abs(dy)
                    s.box(x - half, y + 19 + dy, 2 * half + 1, 1, _CYAN)
                s.box(x - 3, y + 16, 7, 7, _NIGHT)
            else:
                s.box(x - 6, y + 18, 13, 3, _MUTED)

    s.box(294, 48, 297, 24, (61, 41, 93))
    for x, title in ((322, "MIC"), (385, "A"), (454, "B"), (539, "TEST>REPLY")):
        s.text(x, 55, title, _WHITE, center=True)
    for i, (a, b) in enumerate(g.channels):
        y = 76 + i * 69
        active = g.mic == i
        s.box(294, y, 297, 46, (82, 52, 108) if active else (34, 29, 61))
        if active:
            s.box(294, y, 4, 46, _PINK)
            s.box(298, y + 44, 293, 2, _PINK)
        s.text(323, y + 7, MICS[i], _PINK if active else _WHITE, center=True)
        # Meter represents channel selection only, never underlying reliability.
        for j, amplitude in enumerate((2, 4, 1, 6, 3, 8, 4, 2, 5, 3, 1)):
            h = amplitude if active else 1
            s.box(302 + 4 * j, y + 30 - h, 2, 2 * h, _PINK if active else _MUTED)
        for j, prop in enumerate((a, b)):
            x = 385 + 69 * j
            s.box(x - 32, y + 4, 64, 38, _NIGHT)
            s.text(x, y + 8, PROPS[prop], _WHITE, center=True)
            answer = g.replies[i][j]
            label = "---" if answer is None else "YES" if answer else "NO"
            color = _MUTED if answer is None else _CYAN if answer else _PINK
            s.text(x, y + 27, label, color, center=True)
        s.box(492, y + 4, 94, 38, _NIGHT)
        s.text(514, y + 18, "YES" if g.rehearsal[i] else "NO", _GOLD, center=True)
        s.text(538, y + 18, ">", _MUTED, center=True)
        check = g.replies[i][2]
        label = "?" if check is None else "YES" if check else "NO"
        s.text(563, y + 18, label, _WHITE, center=True)

    s.box(9, 410, 582, 39, _NIGHT)
    s.box(9, 410, 582, 2, _CYAN if not g.done else _GOLD)
    s.text(18, 425, "ASK A/B : 1   CHECK : 2", _MUTED)
    s.box(222, 416, 3, 28, _PINK)
    s.text(408, 423, g.message, _GOLD if g.won else _PINK if g.done else _CYAN, 3, True)

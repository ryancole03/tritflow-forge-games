"""Paint Parade: a fresh sorting rule for each three-mask float."""
from numbers import Integral
from random import Random

import numpy as np

TITLE = "Paint Parade"
ACTIONS = ("Pair 0", "Pair 1", "Pair 2")
STYLES = ("Puppet show", "Print room")
HELP = ("Sort the big mask with 0, 1 or 2. Match what both examples share: "
        "shape, pattern or eye count (same paint). New pairs every 3 masks. "
        "Get 12 hits in 15. Miss shows your pick > correct pair.")
LIMIT = 15
GOAL = 12


def _float(rng, feature):
    pairs = []
    for value in rng.sample(range(3), 3):
        columns = [(value, value) if i == feature else rng.sample(range(3), 2)
                   for i in range(3)]
        pairs.append(tuple(zip(*columns)))
    line = [tuple(rng.randrange(3) for _ in range(3)) for _ in range(3)]
    return feature, pairs, line


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        order = rng.sample(range(3), 3)
        for _ in range(2):
            order.append((order[-1] + rng.choice((1, 2))) % 3)
        self._floats = [_float(rng, feature) for feature in order]
        self.feature, self.pairs, self.line = self._floats.pop(0)
        self.score = self.tick = 0
        self.won = self.done = False
        self.feedback = ""

    def step(self, action: int):
        if self.done or not isinstance(action, Integral) or isinstance(action, bool) or action not in range(3):
            raise ValueError("Cannot sort this mask")
        value = self.line[0][self.feature]
        target = next(i for i, (a, _) in enumerate(self.pairs) if a[self.feature] == value)
        self.score += int(target == action)
        self.feedback = f"HIT {target}" if target == action else f"MISS {action}>{target}"
        self.tick += 1
        self.done = self.tick == LIMIT
        if self.done:
            self.won = self.score >= GOAL
        else:
            self.line.pop(0)
            if not self.line:
                self.feature, self.pairs, self.line = self._floats.pop(0)

    def render(self, style: int = 0):
        image = np.empty((280, 450, 3), np.uint8)
        if style == 0:
            _stage(image, self.pairs, self.line)
        elif style == 1:
            _press(image, self.pairs, self.line)
        else:
            raise ValueError("Unknown view")
        image[:35] = INK
        _text(image, 12, 10, f"HITS {self.score:02}/12", GOLD)
        _text(image, 154, 10, f"LEFT {LIMIT-self.tick:02}", PAPER)
        _text(image, 258, 10, self.feedback, CORAL if self.feedback.startswith("M") else MINT)
        if self.done:
            _text(image, 384, 10, "WIN" if self.won else "LOSS", GOLD)
        return image


INK, PAPER = (29, 27, 53), (255, 247, 218)
GOLD, CORAL, MINT = (255, 207, 76), (255, 113, 103), (79, 231, 202)
FONT = dict(zip("0123456789/> HITSLEFMWNO", (
    "75557", "26227", "71747", "71717", "55711", "74717", "74757", "71222", "75757", "75717",
    "11244", "42124", "00000", "55755", "72227", "72222", "74717", "44447", "74647", "74644",
    "57755", "55572", "57555", "75557"), strict=True))


def _text(im, x, y, label, color, size=3):
    for char in label:
        for j, row in enumerate(FONT[char]):
            for i in range(3):
                if int(row) & (4 >> i):
                    a, b = x + i * size, y + j * size
                    im[b:b+size, a:a+size] = color
        x += 4 * size


def _mask(im, x, y, r, mask, print_view=False):
    shape, pattern, eyes = mask
    patch = im[y-r:y+r+1, x-r:x+r+1]
    v, u = np.ogrid[-r:r+1, -r:r+1]
    a, b = abs(u / r), abs(v / r)
    if print_view:
        # Die-cut octagon, square or elongated kite. Hatch ink on a paper keyline.
        edge = (np.maximum(np.maximum(a, b), (a+b)/1.38), np.maximum(a, b), a*1.15+b)[shape]
        paint = ((209, 58, 52), (20, 150, 152), (232, 161, 23))[eyes]
        accent = INK
    else:
        edge = (np.hypot(a, b), np.maximum(np.maximum(a, b), (a+b)/1.8), a+b)[shape]
        paint = (CORAL, MINT, GOLD)[eyes]
        accent = ((151, 31, 70), (14, 108, 113), (172, 76, 19))[eyes]
    pitch = r // 2
    if pattern == 0:
        mark = (v if print_view else u) % pitch < pitch // 3
    elif pattern == 1:
        mark = (u % pitch - pitch//2)**2 + (v % pitch - pitch//2)**2 <= (pitch//4)**2
    else:
        mark = (v - abs(u)) % pitch < pitch // 3
    patch[edge <= 1] = INK
    patch[edge <= .92] = PAPER if print_view else GOLD
    patch[edge <= .84] = paint
    patch[(edge <= .79) & mark] = accent
    for i in range(eyes + 1):
        dx = u/r - (i - eyes/2)*.44
        if print_view:
            eye = np.maximum(abs(dx)*1.25, b*.64)
        else:
            eye = np.hypot(dx, v/r*.84)
        patch[eye < .22] = INK
        patch[eye < .16] = PAPER
        patch[eye < .085] = INK
    if not print_view:
        patch[(a < .18) & (abs(v/r - .41 + 2*a*a) < .055)] = INK


def _stage(im, pairs, line):
    im[:] = (57, 38, 88)
    im[153:158] = GOLD
    im[158:261] = (32, 42, 79)
    im[261:] = (139, 45, 77)
    im[261:265] = CORAL
    for i, pair in enumerate(pairs):
        x = 75 + 150*i
        im[44:153, x-69:x+69] = (107, 51, 96)
        im[49:148, x-64:x+64] = INK
        for j in range(-3, 4):
            left = x + 20*j - 10
            im[38:55, left:left+20] = CORAL if j % 2 else (190, 45, 76)
            im[55:59, left+3:left+17] = GOLD
        im[38:67, x-16:x+16] = GOLD
        _text(im, x-6, 42, str(i), INK, 4)
        for mask, cx in zip(pair, (x-32, x+32)):
            im[115:149, cx-2:cx+2] = PAPER
            _mask(im, cx, 108, 29, mask)
    for x in range(13, 450, 28):
        im[172:175, x:x+3] = im[245:248, x:x+3] = GOLD
    for j in range(43):
        im[158+j*2:160+j*2, 56-j:131+j] = (103, 77, 124)
    im[254:269, 29:158] = GOLD
    im[269:, 19:168] = CORAL
    for i, mask in enumerate(line):
        x, y = (93, 254, 379)[i], (206, 211, 220)[i]
        im[y:254 if not i else 262, x-3:x+3] = PAPER
        _mask(im, x, y, 45 if not i else 31, mask)
        if i:
            for j in range(11):
                im[y-j:y-j+3, x-58+j:x-53+j] = MINT
                im[y+j:y+j+3, x-58+j:x-53+j] = MINT


def _press(im, pairs, line):
    im[:] = (208, 198, 167)
    im[35::8] = (195, 183, 152)
    im[35:, 258:] = (36, 90, 91)
    for i, pair in enumerate(pairs):
        y = 78 + 79*i
        im[y-31:y+38, 17:246] = INK
        im[y-35:y+34, 13:242] = PAPER
        im[y-35:y+34, 13:54] = INK
        _text(im, 26, y-12, str(i), PAPER, 5)
        im[y-27:y+27:5, 148:150] = INK
        for mask, cx in zip(pair, (102, 195)):
            _mask(im, cx, y, 30, mask, True)
    im[35:, 306:402] = INK
    for x in (311, 392):
        im[35::10, x:x+5] = PAPER
    for i, mask in enumerate(line):
        y, r = ((101, 49), (191, 26), (251, 24))[i]
        if not i:
            im[41:161, 277:431] = GOLD
        im[y-r-3:y+r+4, 354-r-9:354+r+10] = PAPER
        _mask(im, 354, y, r, mask, True)

"""Tangle Tail: the path behind you is part of the playing field."""
from random import Random

import numpy as np

TITLE = 'Tangle Tail'
ACTIONS = ('Coast', 'Up', 'Right', 'Down', 'Left')
NEUTRAL = 0
STYLES = ('Embroidery', 'LED tubes')
HELP = ('Steer the arrow through 12 gold rings before time runs out. Avoid edges, Xs and your train. '
        'The hollow tail moves away unless you collect a ring. Coast or reverse to keep going.')
LIMIT = 100
GOAL = 12
W, H = 10, 6
DIRS = ((0, -1), (1, 0), (0, 1), (-1, 0))


class Game:
    def __init__(self, seed: int):
        self.rng = Random(seed)
        self.tick = self.score = 0
        self.done = self.won = False
        x = self.rng.choice((2, 4, 6))
        flip_x, flip_y = self.rng.randrange(2), self.rng.randrange(2)

        def orient(i, j):
            return (W - 1 - i if flip_x else i, H - 1 - j if flip_y else j)

        self.body = [orient(x + i, j) for i, j in (
            (2, 2), (1, 2), (1, 1), (1, 0), (0, 0), (0, 1), (0, 2), (-1, 2))]
        self.blocks = set()
        for y in (0, H - 1):
            pairs = [i for i in range(0, W, 2) if y or i != x]
            for i in self.rng.sample(pairs, 2):
                self.blocks.update((orient(i, y), orient(i + 1, y)))
        self.rings = set()
        self._refill()

    def _refill(self):
        while len(self.rings) < min(2, GOAL - self.score):
            occupied = self.blocks | self.rings | set(self.body)
            self.rings.add(self.rng.choice([(x, y) for y in range(H) for x in range(W)
                                            if (x, y) not in occupied]))

    @property
    def heading(self):
        (x, y), (u, v) = self.body[:2]
        return x - u, y - v

    def step(self, action: int):
        if self.done or type(action) is not int or action not in range(len(ACTIONS)):
            raise ValueError('finished game or invalid action')
        self.tick += 1
        dx, dy = self.heading
        if action and DIRS[action - 1] != (-dx, -dy):
            dx, dy = DIRS[action - 1]
        x, y = self.body[0]
        p = x + dx, y + dy
        if not (0 <= p[0] < W and 0 <= p[1] < H) or p in self.blocks or p in self.body[:-1]:
            self.done = True
            return
        self.body.insert(0, p)
        if p in self.rings:
            self.score += 1
            self.rings.remove(p)
            self._refill()
        else:
            self.body.pop()
        self.won = self.score == GOAL
        self.done = self.won or self.tick == LIMIT

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown style')
        a = _backdrop(style)

        def tile(p):
            x, y = 15 + p[0] * 42, 27 + p[1] * 42
            return a[y:y + 42, x:x + 42]

        for p in self.blocks:
            b = tile(p)
            b[3:-3, 3:-3] = (53, 29, 62) if style else (116, 58, 66)
            b[(abs(U - V) <= 2) & (U <= 12)] = (255, 108, 158) if style else (255, 204, 168)
        for p in self.rings:
            b = tile(p)
            if style:
                d = np.maximum(np.maximum(U, V), (U + V) * .71)
                b[d <= 18] = (93, 53, 15)
                b[d <= 15] = (255, 170, 25)
                b[d <= 12] = (255, 250, 149)
                b[d <= 10] = (24, 20, 32)
            else:
                b[(R >= 8) & (R <= 17)] = (130, 65, 24)
                b[(R >= 10) & (R <= 15)] = (255, 188, 17)
                b[(R >= 12) & (R <= 14) & (X + Y < 0)] = (255, 248, 151)
                b[5:9, 18:24] = (172, 79, 31)
        for i, p in enumerate(self.body):
            b = tile(p)
            for q in self.body[max(0, i - 1):i + 2]:
                if p != q:
                    along, across = _axes(q[0] - p[0], q[1] - p[1])
                    if style:
                        for width, color in ((10, (9, 57, 83)), (6, (19, 185, 223)), (2, (166, 255, 255))):
                            b[(along >= 0) & (across <= width)] = color
                    else:
                        b[(along >= 0) & (across <= 2)] = (46, 62, 67)
                        b[(along % 6 < 3) & (across == 0)] = (253, 235, 186)
            tail = i == len(self.body) - 1
            if style:
                b[U + V <= 12] = (85, 244, 255)
                if tail:
                    b[7:34, 7:34] = (106, 250, 255)
                    b[12:29, 12:29] = (6, 25, 51)
            else:
                b[U + V <= 18] = (28, 60, 74)
                b[U + V <= 15] = (25, 131, 142) if i % 2 else (41, 105, 133)
                b[(U + V <= 14) & ((X == 0) | (Y == 0))] = (178, 221, 199)
                if tail:
                    b[U + V <= 11] = (255, 238, 199)
        b = tile(self.body[0])
        f, s = _axes(*self.heading)
        if style:
            b[(f >= -15) & (f + 2 * s <= 19)] = (255, 97, 191)
            b[(f >= -9) & (f + 2 * s <= 11)] = (255, 244, 252)
        else:
            b[U + V <= 16] = (204, 57, 66)
            b[(f >= -7) & (f + s <= 11) & ((s <= 3) | (f >= 1))] = (255, 246, 218)
        _status(a, self, style)
        return a


Y, X = np.ogrid[-20:22, -20:22]
U, V = abs(X), abs(Y)
R = np.hypot(X, Y)


def _axes(dx, dy):
    return X * dx + Y * dy, V if dx else U


def _backdrop(led):
    a = np.empty((284, 450, 3), np.uint8)
    a[:] = (8, 11, 28) if led else (54, 65, 75)
    a[24:282, 12:438] = (48, 95, 131) if led else (215, 152, 101)
    field = a[27:279, 15:435]
    if led:
        field[:] = (18, 30, 54)
        field[::42] = field[:, ::42] = (38, 60, 89)
        field[19::42, 19::42] = (83, 148, 169)
    else:
        field[:] = (249, 229, 191)
        field[::3] = (241, 218, 181)
        field[1::3, ::3] = (255, 241, 207)
        for k in range(4):
            field[::42, k::7] = field[k::7, ::42] = (171, 140, 109)
    return a


def _status(a, game, led):
    gold = (255, 198, 46)
    for i in range(GOAL):
        x = 21 + i * 18
        c = gold if i < game.score else (160, 174, 184)
        if led:
            a[6:18, x - 5:x + 6] = c
            if i >= game.score:
                a[8:16, x - 3:x + 4] = a[0, 0]
        else:
            for y in range(-6, 7):
                w = int((42 - y * y) ** .5)
                a[12 + y, x - w:x + w + 1] = c
                if i >= game.score and w > 3:
                    a[12 + y, x - w + 2:x + w - 1] = a[0, 0]
    if game.done:
        for j in range(15):
            y = 15 - abs(j - 4)
            if game.won:
                a[y:y + 4, 330 + j:334 + j] = (88, 255, 167)
            else:
                a[4 + j:8 + j, 330 + j:334 + j] = a[18 - j:22 - j, 330 + j:334 + j] = (255, 98, 112)
    else:
        left = LIMIT - game.tick
        a[7:17, 267:434] = (109, 119, 140)
        a[8:16, 268:268 + (165 * left + LIMIT - 1) // LIMIT] = (110, 239, 219) if left > 25 else (255, 116, 102)
        for j in range(7):
            a[5 + j, 248 + j:261 - j] = a[18 - j, 248 + j:261 - j] = (247, 234, 209)

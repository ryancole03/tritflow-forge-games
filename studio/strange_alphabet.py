"""Two pages of illustrated translations, each with its own grammar."""

from itertools import permutations
from random import Random

import numpy as np

TITLE = 'Strange Alphabet'
ACTIONS = ('Fork', 'Gate', 'Coil', 'Eye', 'Hook', 'Peak', 'Undo', 'Check')
STYLES = ('Stone reliefs', 'Illustrated phrasebook')
HELP = ('Who sends what to whom? Compare five examples. Write the gold scene in glyph '
        'order with 0-5. 6 undoes, 7 checks. Solve 3 per page. New page changes the language!')
LIMIT = 40


class Game:
    def __init__(self, seed: int):
        self._rng = Random(seed)
        self.tick = self.score = 0
        self.done = self.won = False
        self.draft = []
        self.message = 'WRITE'
        self._order = ()
        self._lesson()

    def _spell(self, scene):
        return tuple(self._signs[scene[i]] for i in self._order)

    def _lesson(self):
        rng = self._rng
        self._order = rng.choice([p for p in permutations(range(3)) if p != self._order])
        self._signs = rng.sample(range(6), 6)
        a, b, c, d = rng.sample(range(4), 4)
        x, y = rng.sample((4, 5), 2)
        if self.score == 0:
            rows = [(a, x, b), (c, x, b), (a, y, b), (a, x, d), (b, y, c)]
        else:
            rows = [(a, x, b), (b, y, a), (c, x, d), (d, y, b), (a, y, c)]
        rng.shuffle(rows)
        self.examples = [(s, self._spell(s)) for s in rows]
        # Reserve a pair absent in either direction for the role reversal.
        pairs = list(permutations(range(4), 2))
        seen = [{left, right} for left, _, right in rows]
        u, v = rng.choice([(i, j) for i, j in pairs if {i, j} not in seen])
        gift, other = rng.sample((x, y), 2)
        third = rng.choice([(i, other, j) for i, j in pairs
                            if {i, j} != {u, v} and (i, other, j) not in rows])
        self._tasks = [(u, gift, v), (v, gift, u), third]
        rng.shuffle(self._tasks)
        self.target = self._tasks.pop()

    def step(self, action: int):
        if self.done or not isinstance(action, int) or not 0 <= action < len(ACTIONS):
            raise ValueError('invalid move')
        self.tick += 1
        if action < 6:
            if len(self.draft) < 3:
                self.draft.append(action)
            self.message = 'CHECK' if len(self.draft) == 3 else 'WRITE'
        elif action == 6:
            if self.draft:
                self.draft.pop()
            self.message = 'WRITE'
        elif len(self.draft) < 3:
            self.message = 'TOO SHORT'
        elif tuple(self.draft) != self._spell(self.target):
            self.message = 'TRY AGAIN'
        else:
            self.score += 1
            self.won = self.score == 6
            if not self.won:
                self.draft.clear()
                if self._tasks:
                    self.target = self._tasks.pop()
                    self.message = 'GOOD'
                else:
                    self._lesson()
                    self.message = 'NEW PAGE'
        self.done = self.won or self.tick == LIMIT
        if self.done:
            self.message = 'WON' if self.won else 'TIME UP'

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown style')
        return _draw(self, style)


# Hand-cut seven-unit signs and miniature reliefs. Each integer is one scanline.
_SIGNS = (
    (65,65,34,28,8,8,8), (127,65,73,73,73,65,65), (127,64,95,81,93,1,127),
    (8,20,34,73,34,20,8), (15,2,2,2,66,66,60), (8,20,34,65,28,8,8),
)
_RELIEFS = (
    (257,387,511,511,375,375,495,455,254), (0,30,319,445,511,447,319,30,0),
    (273,16,124,124,511,124,124,16,273), (16,56,124,56,124,254,511,16,16),
    (198,495,511,511,254,124,56,16,0), (12,24,48,127,30,12,24,48,32),
)
_FONT = dict(zip('0123456789/ABCDEFGHIJKLMNOPQRSTUVWXYZ', (
    '75557','26227','71747','71717','55711','74717','74757','71122','75757','75717','11244',
    '25755','65656','34443','65556','74647','74644','34553','55755','72227','11152','55655',
    '44447','57755','57775','25552','65644','25573','65655','34216','72222','55557','55552',
    '55775','55255','55222','71247')))


def _draw(g, book):
    image = np.empty((284, 456, 3), dtype=np.uint8)
    dark = (36, 39, 53) if book else (34, 33, 40)
    light = (255, 245, 209)
    gold = (255, 190, 73)
    ink = (42, 57, 107) if book else (48, 37, 43)
    red = (161, 51, 50)
    image[:] = dark

    def box(x, y, w, h, color):
        image[y:y+h, x:x+w] = color

    def stamp(x, y, rows, width, scale, color):
        for j, row in enumerate(rows):
            for i in range(width):
                if row & (1 << (width-1-i)):
                    box(x+i*scale, y+j*scale, scale, scale, color)

    def text(x, y, s, color):
        for ch in s:
            if ch != ' ':
                stamp(x, y, map(int, _FONT[ch]), 3, 2, color)
            x += 8

    def sign(x, y, index):
        if not book:
            stamp(x-9, y-8, _SIGNS[index], 7, 3, light)
        stamp(x-10, y-10, _SIGNS[index], 7, 3, ink)

    def picture(x, y, item):
        if not book:
            stamp(x-8, y-7, _RELIEFS[item], 9, 2, light)
            stamp(x-9, y-9, _RELIEFS[item], 9, 2, ink)
            return

        def dot(dx, dy, r, color):
            for j in range(-r, r+1):
                w = int((r*r-j*j)**0.5)
                box(x+dx-w, y+dy+j, 2*w+1, 1, color)

        if item == 0:  # tabby
            orange = (221, 111, 43)
            for i in range(8):
                box(x-10, y-12+i, i+1, 1, orange)
                box(x+10-i, y-12+i, i+1, 1, orange)
            dot(0, 0, 10, orange)
            for dx in (-5, 5):
                dot(dx, -1, 2, dark)
                dot(dx//2, 4, 3, light)
            dot(0, 3, 1, red)
        elif item == 1:
            for i in range(-8, 9):
                box(x-15, y+i, 10-abs(i), 1, ink)
            dot(1, 0, 9, (28, 147, 167))
            dot(6, -2, 3, light)
            dot(7, -2, 2, ink)
            dot(-3, 2, 3, ink)
        elif item == 2:
            for dx, dy in ((0,12), (12,0), (9,9), (-9,9)):
                for k in (-1, 1):
                    dot(k*dx, k*dy, 1, red)
            dot(0, 0, 9, (240, 139, 14))
            dot(-3, -3, 3, gold)
        elif item == 3:
            box(x-2, y-2, 5, 14, (113, 63, 41))
            for dx in (-5, 5, 0):
                dot(dx, -6 if not dx else -1, 7, (20, 121, 87))
            dot(-4, -4, 3, (99, 187, 94))
        elif item == 4:
            dot(-4, -3, 5, red)
            dot(4, -3, 5, red)
            for i in range(9):
                box(x-8+i, y+i, 17-2*i, 1, red)
        else:
            for i in range(10):
                box(x+1-i, y-10+i, 6, 1, ink)
                box(x+3-i, y+i, 6, 1, ink)
            box(x-8, y-2, 16, 4, ink)

    def scene(x, y, items):
        for i, item in enumerate(items):
            picture(x+(i-1)*38, y, item)
        box(x-16, y+12, 32, 2, ink)
        for i in range(5):
            box(x+13+i, y+9+i, 2, 9-2*i, ink)

    def phrase(x, y, signs):
        for i in range(3):
            cx = x+(i-1)*38
            if i < len(signs):
                sign(cx, y, signs[i])
            else:
                box(cx-13, y+9, 26, 3, ink)
                if i == len(signs):
                    box(cx-10, y-10, 3, 17, red)

    def slab(x, y, w, h, active=False):
        box(x+3, y, w-6, h, (91, 68, 62))
        box(x, y+3, w, h-6, (110, 83, 68))
        box(x+3, y, w-6, 3, light)
        box(x+3, y+3, w-6, h-7, gold if active else (198, 166, 129))
        for dx in (6, w-10):
            box(x+dx, y+h//2-2, 4, 4, ink)

    text(10, 8, f'PAGE {1 + (g.score >= 3)}/2', light)
    text(100, 8, f'SOLVED {g.score}/6', gold)
    text(212, 8, f'MOVES {LIMIT-g.tick}', light)
    text(350, 8, g.message, gold)
    if book:
        box(5, 27, 446, 197, (139, 70, 49))
        for i, (items, signs) in enumerate(g.examples + [(g.target, g.draft)]):
            x, y = 82+146*(i%3), 33+94*(i//3)
            box(x-72, y, 144, 91, gold if i == 5 else light)
            box(x-66, y+47, 132, 1, (174, 143, 111))
            scene(x, y+21, items)
            phrase(x, y+68, signs)
        for x in range(25, 440, 20):
            box(x, 119, 4, 13, dark)
            box(x+1, 120, 2, 10, light)
    else:
        for i, (items, signs) in enumerate(g.examples):
            y = 26+40*i
            slab(6, y, 274, 39)
            scene(76, y+16, items)
            box(142, y+5, 2, 27, ink)
            phrase(210, y+18, signs)
        slab(286, 26, 164, 199, True)
        text(342, 45, 'SCRIBE', ink)
        scene(368, 88, g.target)
        box(303, 126, 130, 2, ink)
        phrase(368, 165, g.draft)
        for x in range(314, 425, 16):
            box(x, 201, 12, 4, red)
    for i in range(8):
        x = 4+56*i
        if book:
            box(x, 233, 54, 46, light)
            box(x, 233, 54, 4, (62, 163, 151) if i < 6 else gold)
        else:
            slab(x, 231, 54, 50, i >= 6)
        text(x+24, 240, str(i), red)
        if i < 6:
            sign(x+27, 263, i)
        else:
            text(x+27-4*len(ACTIONS[i]), 261, ACTIONS[i].upper(), ink)
    return image

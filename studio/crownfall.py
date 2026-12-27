"""Crownfall: three hill forts and one expendable cavalry company."""
import random

import numpy as np

TITLE = 'Crownfall'
ACTIONS = tuple(f'{unit} {d}' for unit in ('Flag', 'Lance') for d in ('Up', 'Down', 'Left', 'Right'))
STYLES = ('Emerald March', 'Roll of Arms')
HELP = ('Move F onto all 3 gold forts. L charges reds exactly 2 squares away (2 shots). '
        'Adjacent reds kill F or trade with L, blocking that tile. Flank the wreck! M hunts after each claim.')
LIMIT = 48

# Up, down, left, right; -1 is outside the map.
STEPS = tuple(tuple(p + d if 0 <= p + d < 35 and (abs(d) == 7 or p//7 == (p+d)//7) else -1
                    for d in (-7, 7, -1, 1)) for p in range(35))


def march(marshal, flag, blocked):
    """The marshal presses horizontally first, then vertically if cut off."""
    if marshal is None:
        return None
    for delta, stride in ((flag % 7 - marshal % 7, 1), (flag//7 - marshal//7, 7)):
        q = marshal + (stride if delta > 0 else -stride)
        if delta and q not in blocked:
            return q
    return marshal


class Game:
    def __init__(self, seed: int):
        rng = random.Random(seed)
        flip_x, flip_y = rng.randrange(2), rng.randrange(2)

        def place(p):
            y, x = divmod(p, 7)
            return (4-y if flip_y else y)*7 + (6-x if flip_x else x)

        # A closed pass forces a flanking trade; a gap admits a charge.
        self.rocks = frozenset(map(place, rng.choice(((2, 14), (14,)))))
        m = rng.choice((22, 23, 29, 30))
        self.marshal = place(m)
        north = rng.choice((5, 6, 13))
        south = rng.choice((27, 34) if m % 7 == 2 else (27, 33, 34))
        self.forts = frozenset(map(place, (0, north, south)))
        self.guards = set(self.forts)
        self.taken = set()
        starts = [p for p in (10, 17, 18, 24) if m not in STEPS[p]]
        self.flag, self.lance = map(place, rng.sample(starts, 2))
        self.shots = 2
        self.wreck = None
        self.tick = 0
        self.done = self.won = False
        self.event = 'TAKE THREE GOLD FORTS'

    @property
    def score(self):
        return 3*len(self.taken) + 3-len(self.guards)

    @property
    def reds(self):
        return self.guards | ({self.marshal} if self.marshal is not None else set())

    def step(self, action: int):
        if self.done:
            raise RuntimeError('battle ended')
        if not isinstance(action, int) or not 0 <= action < len(ACTIONS):
            raise ValueError('bad order')
        self.tick += 1
        cavalry, d = divmod(action, 4)
        p = self.lance if cavalry else self.flag
        q = STEPS[p][d] if p is not None else -1
        reds = self.reds
        self.event = 'BLOCKED'
        if q != -1 and q not in self.rocks and q != self.wreck and q not in reds:
            if cavalry:
                target = STEPS[q][d]
                if self.shots and target in reds:
                    self.shots -= 1
                    self._remove(target)
                    self.lance = target
                    self.event = 'CHARGE'
                else:
                    self.lance = q
                    self.event = 'LANCE MOVES'
            else:
                self.flag = q
                self.event = 'FLAG MOVES'

        # One reply per order. Contact takes precedence over raising a flag.
        if self.reds.intersection(STEPS[self.flag]):
            self.done = True
            self.event = 'FLAG LOST'
            return
        if self.lance is not None:
            reds = self.reds
            attacker = next((r for r in STEPS[self.lance] if r in reds), None)
            if attacker is not None:
                self._remove(attacker)
                self.wreck, self.lance = self.lance, None
                self.event = 'TRADE - FLANK THE WRECK'
        if self.flag in self.forts - self.taken:
            self.taken.add(self.flag)
            reply = march(self.marshal, self.flag, self.rocks | self.guards | {self.wreck, self.lance})
            self.event = 'FORT TAKEN' if reply == self.marshal else 'FORT TAKEN - M ADVANCES'
            self.marshal = reply
        self.won = self.taken == self.forts
        if self.won:
            self.done, self.event = True, 'VICTORY'
        elif len(self.guards) > (self.shots + 1 if self.lance is not None else 0):
            self.done, self.event = True, 'OUT OF TROOPS'
        elif self.tick == LIMIT:
            self.done, self.event = True, 'TIME UP'

    def _remove(self, red):
        if red == self.marshal:
            self.marshal = None
        else:
            self.guards.remove(red)

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown view')
        return _paint(self, style)


# Three-bit rows of the lettering on the standards and score panels.
_FONT = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-/', '''
25755 65656 34443 65556 74647 74644 34553 55755 72227 11152 55655 44447 57755
57555 25552 65644 25573 65655 34216 72222 55557 55552 55775 55255 55222 71247
75557 26227 71747 71717 55711 74717 74757 71122 75757 75717 00700 11244
'''.split()))


def _paint(g, arms):
    img = np.empty((280, 450, 3), np.uint8)
    ink, paper = (27, 34, 53), (255, 244, 204)
    red, blue, gold = (168, 42, 56), (23, 83, 161), (255, 198, 52)
    img[:] = ink

    def box(x, y, w, h, color):
        img[y:y+h, x:x+w] = color

    def text(x, y, string, color=paper, size=2):
        for c in string:
            for i, row in enumerate(_FONT.get(c, '')):
                for j in range(3):
                    if int(row) & (4 >> j):
                        box(x+j*size, y+i*size, size, size, color)
            x += 4*size

    def diamond(x, y, r, color):
        for k in range(-r, r+1):
            w = r-abs(k)
            box(x-w, y+k, w*2+1, 1, color)

    def unit(x, y, mark):
        color = red if mark in ('M', 'G') else blue
        if arms:
            # A heater shield with a contrasting chief, vs a forked gonfalon.
            for r, fill in ((11, ink), (9, color)):
                box(x-r, y-r, r*2+1, r+5, fill)
                for i in range(1, 8):
                    w = r-i
                    if mark in ('F', 'L'):
                        box(x-r, y+4+i, w+1, 1, fill)
                        box(x+i, y+4+i, w+1, 1, fill)
                    else:
                        box(x-w, y+4+i, 2*w+1, 1, fill)
            box(x-9, y-9, 19, 2, gold if mark == 'M' else paper)
        else:
            # Crenellated watchtowers, a pennant and a plumed cavalry helm.
            box(x-11, y+9, 24, 4, (44, 67, 60))
            box(x-10, y-9, 21, 20, ink)
            box(x-8, y-7, 17, 16, color)
            if mark == 'F':
                box(x-11, y-14, 3, 26, ink)
                box(x-9, y-12, 17, 4, blue)
                box(x-9, y-12, 12, 2, paper)
            elif mark == 'L':
                box(x-6, y-12, 13, 4, paper)
                box(x-3, y-15, 11, 3, gold)
                box(x+8, y-14, 5, 5, gold)
            else:
                for i in (-9, -2, 5):
                    box(x+i, y-13, 5, 6, gold if mark == 'M' else red)
        text(x-3, y-5, mark)

    text(12, 9, 'CROWNFALL', gold, 3)
    text(161, 12, 'ROLL OF ARMS' if arms else 'EMERALD MARCH')
    text(355, 12, f'TURNS {LIMIT-g.tick}', gold)
    box(4, 32, 350, 216, (221, 201, 158) if arms else (38, 63, 64))
    danger = {q for r in g.reds for q in STEPS[r]}
    if arms:
        for col in range(7):
            box(34+48*col, 55, 2, 170, ink)
        for row in range(5):
            box(35, 55+42*row, 289, 2, ink)
    for p in range(35):
        row, col = divmod(p, 7)
        x = 35 + 48*col + (0 if arms else (2-row)*3)
        y = 55 + 42*row
        fort, taken = p in g.forts, p in g.taken
        if arms:
            diamond(x, y, 19, ink)
            diamond(x, y, 17, blue if taken else gold if fort else paper)
            if fort:
                for s in (-1, 1):
                    box(x+s*17-3, y-5, 7, 11, ink)
                    box(x+s*17-2, y-4, 5, 9, paper if taken else gold)
            if p in danger:
                for s in (-1, 1):
                    diamond(x+15*s, y+10, 4, red)
        else:
            box(x-23, y-18, 47, 41, (63, 86, 67))
            box(x-23, y-18, 47, 37, (113, 160, 99) if p%2 else (132, 172, 103))
            box(x-23, y-18, 47, 2, (174, 198, 117))
            for i in range(4):
                box(x-19+(p*7+i*13)%38, y-13+(p*11+i*5)%24, 3, 2, (83, 133, 86))
            if fort:
                box(x-20, y-14, 41, 32, ink)
                box(x-19, y-16, 39, 30, blue if taken else gold)
                box(x-15, y-12, 31, 22, (87, 123, 155) if taken else (204, 144, 58))
            if p in danger:
                for i in range(-16, 17, 8):
                    box(x+i-2, y+14, 5, 4, red)
        if p in g.rocks:
            for i in range(23):
                w = i*3//4
                box(x-w, y-12+i, 2*w+1, 1, ink)
                if not arms:
                    box(x-w, y-12+i, w+1, 1, paper if i < 8 else (138, 153, 153))
        elif p == g.wreck:
            for k in range(-10, 11):
                for s in (-1, 1):
                    box(x+s*k-2, y+k, 5, 2, ink)
        elif p in g.guards or p == g.marshal:
            unit(x, y, 'M' if p == g.marshal else 'G')
        else:
            shared = g.flag == g.lance == p
            if p == g.flag:
                unit(x-11*shared, y, 'F')
            if p == g.lance:
                unit(x+11*shared, y, 'L')

    for i, (title, value) in enumerate((('FORTS', f'{len(g.taken)}/3'), ('CHARGES', f'{g.shots}/2' if g.lance is not None else 'OUT'))):
        y = 34+50*i
        box(360, y, 85, 46, (49, 61, 83))
        text(367, y+5, title)
        text(383, y+22, value, gold, 3)
    for i, (mark, name) in enumerate((('F', 'FLAG'), ('L', 'LANCE'), ('G', 'GUARD'), ('M', 'HUNT'))):
        y = 147+27*i
        unit(375, y, mark)
        text(393, y-4, name)
    box(6, 253, 438, 2, gold)
    text(12, 262, g.event, gold if g.won else paper)
    if not g.done:
        text(287, 262, 'RED MARKS - DANGER', (255, 158, 141))
    return img

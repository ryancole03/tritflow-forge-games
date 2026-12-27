"""Parcel Panic: quasi-static loading on a narrow rocking foot."""
from dataclasses import dataclass, replace
from random import Random

import numpy as np

TITLE = 'Parcel Panic'
ACTIONS = ('Left', 'Right', 'Turn', 'Drop', 'Lift')
STYLES = ('Copper Wharf', 'Force Lab')
HELP = ('Stack 7. Turn flips the numbered weight. Keep each diamond (combined load) '
        'inside its support and the deck balanced on its foot. Lift undoes a drop. One net catches a tip.')
LIMIT = 40
GOAL = 7


@dataclass(frozen=True)
class Box:
    half: int
    mass: int
    offset: int
    x: int = 0

    @property
    def moment(self):
        return self.mass * (self.x + self.offset)


def loads(stack):
    """From top contact to foot: level, overlap, load centre, tipping flag."""
    moment = mass = 0
    for i in reversed(range(len(stack))):
        box = stack[i]
        moment += box.moment
        mass += box.mass
        left, right = box.x - box.half, box.x + box.half
        if i:
            below = stack[i - 1]
            left = max(left, below.x - below.half)
            right = min(right, below.x + below.half)
        yield i, left, right, moment / mass, not (left * mass < moment < right * mass)
    # Deck weighs two units; the rocking foot has stops at +/- half a unit.
    yield -1, -.5, .5, moment / (mass + 2), 2 * abs(moment) > mass + 2


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        self.cargo = [Box(3, 2, rng.choice((-1, 1)))]
        for _ in range(GOAL - 1):
            bias = rng.choice((1, 2, 3))
            self.cargo.append(Box(rng.randint(bias + 1, 4), rng.randint(1, 3),
                                  bias * rng.choice((-1, 1))))
        self.stack = []
        self.held = self.cargo[0]
        self.tick = 0
        self.net = True
        self.fault = None
        self.done = self.won = False

    @property
    def score(self):
        return len(self.stack)

    def step(self, action: int):
        if self.done:
            raise RuntimeError('shift over')
        if type(action) is not int or action not in range(len(ACTIONS)):
            raise ValueError('unknown crane command')
        self.tick += 1
        self.fault = None
        b = self.held
        if action < 2:
            self.held = replace(b, x=max(-2, min(2, b.x + 2 * action - 1)))
        elif action == 2:
            self.held = replace(b, offset=-b.offset)
        elif action == 3:
            self.fault = next((i for i, _, _, _, tips in loads(self.stack + [b]) if tips), None)
            if self.fault is not None:
                self.done = not self.net
                self.net = False
            else:
                self.stack.append(b)
                self.won = self.score == GOAL
                if not self.won:
                    self.held = self.cargo[self.score]
        elif self.stack:
            self.held = self.stack.pop()
        self.done = self.done or self.won or self.tick >= LIMIT

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown view')
        return _draw(self, style)


# Hand-lettered 3 by 5 stencils, three bits per row.
_GLYPHS = dict(zip('0123456789/ABCDEFGHIJKLMNOPQRSTUVWXYZ', (
    '75557','26227','71747','71717','55711','74717','74757','71111','75757','75717','11244',
    '25755','65656','74447','65556','74647','74644','74557','55755','72227','11152',
    '55655','44447','57755','57775','75557','75744','75572','75655','74217','72222',
    '55557','55552','55775','55255','55222','71247')))


def _draw(g, lab):
    image = np.empty((280, 450, 3), dtype=np.uint8)
    ink, paper, gold = (25, 36, 58), (255, 247, 210), (255, 198, 68)
    warn, mint = (255, 78, 70), (98, 248, 202)
    steel = (64, 94, 119)

    def line(x, y, u, v, color):
        n = max(abs(u-x), abs(v-y)) + 1
        image[np.linspace(y, v, n, dtype=int), np.linspace(x, u, n, dtype=int)] = color

    def text(x, y, s, color, size=2):
        for c in s:
            for j, row in enumerate(_GLYPHS.get(c, '')):
                for k in range(3):
                    if int(row) & (4 >> k):
                        a, b = x + size*k, y + size*j
                        image[b:b+size, a:a+size] = color
            x += 4 * size

    def px(pos):
        return 225 + round(pos * (26 if lab else 30))

    def diamond(x, y, fill):
        for d in range(-5, 6):
            r = 5 - abs(d)
            image[y+d, x-r:x+r+1] = ink if not r else fill
            image[y+d, x-r] = image[y+d, x+r] = ink

    if lab:
        image[:] = (223, 239, 241)
        image[:, 17::26] = image[20::24] = (185, 213, 222)
        image[20:225:4, 224:227] = steel
        for x in (27, 422):
            image[24:226, x:x+2] = steel
            for y in range(32, 226, 12):
                image[y:y+2, x-4:x+6] = steel
    else:
        # Sunset gantry and quayside windows behind the crane.
        image[:] = np.linspace((112, 103, 160), (255, 181, 123), 280)[:, None, :]
        for j in range(15):
            x, y = j*30, 164 + (j*37 % 55)
            image[y:, x:x+30] = steel
            for i in range(x+4, x+28, 9):
                image[y+5:238:11, i:i+4] = gold
        for x in (5, 423):
            image[20:258, x:x+3] = image[20:258, x+18:x+21] = ink
            for y in range(20, 231, 30):
                line(x, y, x+20, y+30, ink)
                line(x+20, y, x, y+30, ink)

    floor = 224
    for d in range(18):
        image[238+d, px(-.5)-d:px(.5)+d+1] = steel if lab else gold
    image[238:241, px(-.5):px(.5)+1] = mint if not lab else ink
    if g.fault == -1:
        backdrop = image.copy()
    image[floor:238, 36:415] = ink
    for i in range(-6, 7):
        image[230:234, px(i)-1:px(i)+2] = paper

    def parcel(box, bottom, flying=False):
        l, r, a = px(box.x-box.half), px(box.x+box.half), px(box.x+box.offset)
        y = bottom - 24
        if lab:
            # Open truss with a downward point force at the weighted end.
            image[y+2:bottom-2, l:r+1] = (247, 254, 255)
            image[y+1:y+3, l:r+1] = image[bottom-3:bottom-1, l:r+1] = ink
            for i in range(l, r+1, 26):
                image[y+2:bottom-2, i:i+1] = steel
                if i < r:
                    line(i, bottom-3, i+13, y+2, steel)
                    line(i+13, y+2, i+26, bottom-3, steel)
            image[y+3:y+16, a-6:a+7] = ink
            for d in range(6):
                image[y+16+d, a-5+d:a+6-d] = ink
            text(a-3, y+5, str(box.mass), gold)
        else:
            for d in range(9):
                image[y-d:bottom-d, r+d:r+d+1] = (125, 72, 55)
                image[y-d, l+d:r+d] = paper
            image[y:bottom, l:r+1] = ink
            image[y+2:bottom-1, l+2:r-1] = gold if flying else (222, 145, 77)
            image[y+2:bottom-1, px(box.x)-6:px(box.x)+7] = (255, 224, 142)
            image[y+4:y+20, a-8:a+9] = ink
            text(a-3, y+7, str(box.mass), paper)
        if flying:
            x = px(box.x)
            image[20:y, x-2:x+3] = ink
            image[22:28, x-10:x+11] = steel if lab else gold
            image[bottom+2:floor-24*g.score:5, a-1:a+2] = ink

    # Freeze the attempted landing on a catch, including all affected joints.
    stack = g.stack if g.fault is None else g.stack + [g.held]
    for i, box in enumerate(stack):
        parcel(box, floor-24*i)
    if not g.won and g.fault is None:
        parcel(g.held, 56, True)
    for i, left, right, centre, tips in loads(stack):
        y = floor-24*i if i >= 0 else 238
        color = warn if tips else ((0, 122, 134) if lab else mint)
        image[y-1:y+2, px(left):px(right)+1] = color
        x = px(centre)
        diamond(x, y, color if tips or not lab else gold)
        if tips:
            for dx in (-1, 0, 1):
                line(x-7+dx, y-7, x+7+dx, y+7, warn)
                line(x-7+dx, y+7, x+7+dx, y-7, warn)

    if g.fault == -1:
        # Show the onset of rocking, keeping the foot and scenery fixed.
        y, x = np.nonzero(np.any(image != backdrop, axis=2))
        tilt = (x - 225) // 14
        if sum(b.moment for b in stack) < 0:
            tilt = -tilt
        backdrop[y + tilt, x] = image[y, x]
        image = backdrop
    image[:20] = image[255:] = ink
    text(12, 5, f'STACK {g.score}/{GOAL}', paper)
    text(185, 5, f'MOVES {LIMIT-g.tick}', gold)
    text(371, 5, f'NET {int(g.net)}', mint if g.net else warn)
    if g.won:
        caption = 'LOADED / ALL SECURE'
    elif g.done:
        caption = 'TIPPED' if g.fault is not None else 'OUT OF MOVES'
    elif g.fault is not None:
        caption = 'NET CAUGHT IT / ADJUST THEN DROP'
    else:
        caption = '0 LEFT  1 RIGHT  2 TURN  3 DROP  4 LIFT'
    text(226 - len(caption)*4, 263, caption, warn if g.fault is not None else paper)
    return image

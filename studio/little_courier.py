"""One shift on the cross-town parcel run."""

from random import Random

import numpy as np

TITLE = "Little Courier"
ACTIONS = ("Yield", "Left", "Right", "Up", "Down")
NEUTRAL = 0
STYLES = ("Town", "Metro")
HELP = ("Drive the gold van to all 4 parcels. Beat the bolt timer to the marked one. "
        "Don't enter red-outlined stops: traffic crosses this turn! Yield safely or detour. "
        "Two hits or time up ends play.")
LIMIT = 25
MOVES = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))
STOPS = tuple((x, y) for y in range(4) for x in range(6))


def distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        self.pos = rng.choice(((2, 1), (2, 2), (3, 1), (3, 2)))
        self.rush = rng.choice([p for p in STOPS if distance(p, self.pos) >= 3])
        d = distance(self.rush, self.pos)
        self.deadline = d + 2
        lure = rng.choice([p for p in STOPS if distance(p, self.pos) == 1
                           and distance(p, self.rush) > d])
        far = [p for p in STOPS if distance(p, self.pos) >= 2 and p != self.rush]
        self.parcels = {self.rush, lure, *rng.sample(far, 2)}
        self.lanes = []
        for _ in range(4):
            spacing = rng.choice((4, 5))
            self.lanes.append((rng.choice((-1, 1)), spacing, rng.randrange(spacing)))
        self.hearts = 2
        self.tick = 0
        self.done = self.won = self.hit = False

    @property
    def score(self):
        return 4 - len(self.parcels)

    def crossing(self, stop):
        x, y = stop
        direction, spacing, phase = self.lanes[y]
        return (x - phase - direction * self.tick) % spacing == 0

    def step(self, action: int):
        if self.done or action not in range(len(MOVES)):
            raise ValueError("Shift over or unknown action")
        dx, dy = MOVES[action]
        target = self.pos[0] + dx, self.pos[1] + dy
        self.hit = False
        if action and target in STOPS:
            if self.crossing(target):
                self.hit = True
                self.hearts -= 1
            else:
                self.pos = target
                self.parcels.discard(target)
        self.tick += 1
        self.won = not self.parcels
        late = self.tick >= self.deadline and self.rush in self.parcels
        self.done = self.won or late or not self.hearts or self.tick >= LIMIT

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError("Unknown map")
        im = np.empty((280, 450, 3), dtype=np.uint8)
        im[:] = INK if style else (143, 202, 137)
        if style:
            _metro(im)
        else:
            _town(im)
        for stop in STOPS:
            x, y = _centre(stop, style)
            jam = self.crossing(stop)
            if style:
                _box(im, x, y, 16, 16, RED if jam else PAPER)
                _box(im, x, y, 13, 13, INK)
            else:
                _disc(im, x, y, 17, RED if jam else (187, 201, 197))
                _disc(im, x, y, 14, ROAD)
            if jam:
                _traffic(im, x, y, self.lanes[stop[1]][0], style)
            if stop == self.pos:
                _van(im, x, y, style)
            elif stop in self.parcels:
                _parcel(im, x, y, style)
                if stop == self.rush:
                    _disc(im, x + 9, y - 9, 9, INK)
                    _bolt(im, x + 9, y - 9, 1)
        _hud(im, self, style)
        if self.hit:
            im[[0, 1, -2, -1], :] = RED
            im[:, [0, 1, -2, -1]] = RED
        return im


INK, PAPER = (25, 35, 58), (255, 251, 222)
RED, GOLD = (255, 74, 74), (255, 201, 37)
ROAD, BLUE = (71, 83, 97), (72, 203, 255)


def _box(im, x, y, w, h, color):
    im[y-h:y+h+1, x-w:x+w+1] = color


def _disc(im, x, y, r, color):
    j, i = np.ogrid[-r:r+1, -r:r+1]
    im[y-r:y+r+1, x-r:x+r+1][i*i + j*j <= r*r] = color


def _centre(stop, metro):
    c, r = stop
    return 50 + c*70 + (8 if r % 2 else -8)*metro, 76 + r*56


def _town(im):
    for x in range(50, 450, 70):
        _box(im, x, 160, 13, 119, PAPER)
        _box(im, x, 160, 11, 119, ROAD)
    for r in range(4):
        y = 76 + r*56
        im[y-14:y+15] = PAPER
        im[y-12:y+13] = ROAD
        for x in range(5, 450, 14):
            _box(im, x, y, 3, 0, PAPER)
        if r == 3:
            continue
        for c in range(5):
            x, b = 85 + 70*c, y + 28
            roof = ((222, 116, 82), (94, 142, 189), (183, 118, 155))[(c+2*r) % 3]
            _box(im, x-5, b+2, 13, 10, (77, 130, 109))
            _box(im, x-6, b, 13, 10, PAPER)
            _box(im, x-6, b-2, 11, 7, roof)
            _box(im, x-6, b-2, 11, 0, PAPER)
            _box(im, x, b-6, 2, 2, ROAD)
            for k in (-6, 6):
                _disc(im, x+15, b+k, 6, (34, 114, 88))
                _disc(im, x+14, b+k-2, 4, (77, 170, 88))


def _metro(im):
    im[48::8, 2::8] = (52, 67, 91)
    for r, line in enumerate(((96, 216, 192), (181, 139, 253), BLUE, (251, 157, 129))):
        x, y = _centre((0, r), 1)
        im[y-3:y+4] = line
        if r < 3:
            # Offset alternate lines; diagonal transfers keep the same column.
            dy = np.arange(56)[:, None]
            dx = (1 if r % 2 == 0 else -1) * (dy*16 // 56)
            for c in range(6):
                im[y+dy, x+70*c+dx+np.arange(-2, 3)] = (153, 170, 193)


def _traffic(im, x, y, direction, metro):
    x -= direction*28
    if metro:
        for offset in (0, 9):
            for i in range(-8, 9):
                _box(im, x + direction*(7-offset-abs(i)), y+i, 2, 0, RED)
    else:
        _box(im, x, y, 6, 7, INK)
        _box(im, x, y, 10, 5, RED)
        _box(im, x+direction*4, y, 2, 4, INK)
        for k in (-3, 3):
            _box(im, x+direction*9, y+k, 1, 1, PAPER)


def _van(im, x, y, metro):
    if metro:
        _box(im, x, y+9, 9, 2, PAPER)
        _box(im, x, y, 11, 8, GOLD)
        _box(im, x, y-3, 8, 3, INK)
        for k in (-7, 7):
            _box(im, x+k, y+4, 2, 1, PAPER)
    else:
        _box(im, x, y, 11, 9, INK)
        _box(im, x, y, 9, 12, GOLD)
        _box(im, x, y-6, 7, 2, INK)
        _box(im, x, y+4, 6, 5, PAPER)
        _box(im, x, y+4, 4, 1, GOLD)
        for k in (-6, 6):
            _box(im, x+k, y-11, 2, 1, PAPER)


def _parcel(im, x, y, metro):
    if metro:
        _box(im, x, y, 11, 8, PAPER)
        for i in range(-10, 11):
            _box(im, x+i, y+2-abs(i)*4//5, 0, 1, INK)
    else:
        _box(im, x, y, 9, 9, BLUE)
        _box(im, x, y-6, 10, 3, (99, 226, 251))
        _box(im, x, y, 1, 9, PAPER)
        _box(im, x, y-1, 9, 1, PAPER)


def _bolt(im, x, y, s):
    for i in range(7):
        for side in (-1, 1):
            row = y + side*i*s
            left = x + (side*(2-i//2) - 2 + i//3)*s
            im[row:row+s, left:left+(5-2*(i//3))*s] = GOLD


# Five octal rows of three pixels each.
_FONT = dict(zip("0123456789/WINLATECRSH", (
    "75557", "26227", "71747", "71717", "55711", "74717", "74757", "71111", "75757", "75717",
    "11244", "55575", "72227", "57775", "44447", "25755", "72222", "74747", "74447", "65755", "74717", "55755")))


def _text(im, x, text, color, s=4):
    for ch in text:
        for j, row in enumerate(_FONT[ch]):
            y = 22 + (j-2)*s - s//2
            for i in range(3):
                if int(row) & (4 >> i):
                    im[y:y+s, x+i*s:x+(i+1)*s] = color
        x += 4*s


def _hud(im, game, metro):
    im[:45] = INK
    im[44] = PAPER
    for x in (106, 214, 322):
        _box(im, x, 22, 0, 13, ROAD)
    _parcel(im, 23, 22, metro)
    _text(im, 45, f"{game.score}/4", PAPER)
    _disc(im, 133, 22, 12, PAPER)
    _disc(im, 133, 22, 9, INK)
    _box(im, 133, 19, 1, 3, PAPER)
    _box(im, 136, 22, 3, 1, PAPER)
    _text(im, 162, f"{LIMIT-game.tick:02}", PAPER)
    _bolt(im, 241, 22, 2)
    if game.rush in game.parcels:
        _text(im, 270, f"{game.deadline-game.tick:02}", GOLD)
    else:
        for i in range(-7, 15):
            _box(im, 281+i, 29-abs(i), 2, 2, (99, 226, 158))
    if game.done:
        result = "WIN" if game.won else "LATE" if game.hearts else "CRASH"
        _text(im, 386-8*len(result), result, GOLD if game.won else RED)
    else:
        for i in range(2):
            x = 364+i*42
            color = RED if i < game.hearts else ROAD
            for k in (-6, 6):
                _disc(im, x+k, 18, 7, color)
            for j in range(13):
                _box(im, x, 21+j, 12-j, 0, color)

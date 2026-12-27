"""Forest Watch: cross three patrol trails under cover of the canopy."""
from dataclasses import dataclass
import random

import numpy as np

TITLE = 'Forest Watch'
STYLES = ('Fern hollow', 'Night surveillance')
ACTIONS = ('Wait', 'Left', 'Right', 'Up', 'Down', 'Toss up', 'Toss down')
NEUTRAL = 0
LIMIT = 72
HELP = ('Reach the gold flag. Avoid red before AND after guards move. Trees block sight; '
        'grass hides you. Toss a stone to draw the next guard up/down for 4 moves. Save one for each narrow patrol. Seen twice = caught.')
MOVES = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1), (0, 0), (0, 0))


@dataclass
class Guard:
    x: int
    y: int
    top: int
    bottom: int
    direction: int
    lure: int = 0

    def advance(self):
        self.y = min(self.bottom, max(self.top, self.y + self.direction))
        if self.lure:
            self.lure -= 1
        if not self.lure and self.y in (self.top, self.bottom):
            self.direction = 1 if self.y == self.top else -1


class Game:
    def __init__(self, seed: int):
        rng = random.Random(seed)
        self.x, self.y = 0, rng.randrange(8)
        self.flag = rng.randrange(8)
        self.guards = []
        self.trees, self.grass = set(), set()
        tight = rng.sample((4, 9, 14), rng.randint(1, 2))
        for x in (4, 9, 14):
            if x in tight:
                top = rng.randint(1, 3)
                bottom = top + 3
                gaps = [top + 1, top + 2]
            else:
                top, bottom = 0, 7
                gaps = [rng.randint(1, 3), rng.randint(4, 6)]
            rng.shuffle(gaps)
            self.trees.update((x - 2, y) for y in range(8) if y not in gaps)
            self.grass.update(((x - 3, gaps[0]), (x - 1, gaps[1])))
            y = rng.randint(top, bottom)
            direction = 1 if y == top else -1 if y == bottom else rng.choice((-1, 1))
            self.guards.append(Guard(x, y, top, bottom, direction))
        self.tick = self.score = self.seen = 0
        self.stones = 2
        self.done = self.won = False
        self.message = ''

    def exposed(self, x, y):
        # A safe clearing separates each pair of trails. For the far column
        # sample the ray at the tree line, rounded to the nearest cell centre.
        if x % 5 == 0 or (x, y) in self.trees or (x, y) in self.grass:
            return False
        guard = self.guards[x // 5]
        depth = guard.x - x
        if not depth:
            return abs(y - guard.y) <= 1
        if guard.lure or abs(y - guard.y) > depth:
            return False
        return depth < 3 or (x + 1, (2 * y + guard.y + 1) // 3) not in self.trees

    def step(self, action: int):
        if self.done:
            raise RuntimeError('game over')
        if type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError('invalid action')
        self.message = ''
        self.tick += 1
        if action >= 5:
            if self.stones and self.x < 15:
                self.stones -= 1
                guard = self.guards[self.x // 5]
                guard.direction = -1 if action == 5 else 1
                guard.lure = 5  # Throw tick, then four moves before the beam returns.
                self.message = 'STONE UP' if action == 5 else 'STONE DOWN'
            else:
                self.message = 'NO TARGET' if self.stones else 'NO STONES'
        dx, dy = MOVES[action]
        x, y = self.x + dx, self.y + dy
        if 0 <= x < 16 and 0 <= y < 8 and (x, y) not in self.trees:
            self.x, self.y = x, y
        else:
            self.message = 'BLOCKED'
        spotted = self.exposed(self.x, self.y)
        for guard in self.guards:
            guard.advance()
        if spotted or self.exposed(self.x, self.y):
            self.seen += 1
            self.x -= self.x % 5
            self.message = 'SPOTTED!'
        self.won = (self.x, self.y) == (15, self.flag)
        self.done = self.won or self.seen == 2 or self.tick == LIMIT
        self.score = max(self.score, self.x + int(self.won))
        if self.done:
            self.message = 'ESCAPED!' if self.won else 'CAUGHT!' if self.seen == 2 else 'TIME UP'

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('invalid style')
        return _render(self, style)


# Three-bit scan lines for the ranger's instruments.
_FONT = dict(zip('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ!/ ', (
    '75557', '26227', '71747', '71717', '55711', '74717', '74757', '71122', '75757', '75717',
    '25755', '65656', '74447', '65556', '74647', '74644', '74557', '55755', '72227', '11157',
    '55655', '44447', '57755', '57775', '75557', '75744', '75573', '75655', '74717', '72222',
    '55557', '55552', '55775', '55255', '55222', '71247', '22202', '11244', '00000')))


def _text(image, x, y, words, color, scale=2):
    for letter in words:
        for j, bits in enumerate(_FONT[letter]):
            for i in range(3):
                if int(bits) & (4 >> i):
                    u, v = x + i * scale, y + j * scale
                    image[v:v + scale, u:u + scale] = color
        x += 4 * scale


_INK = (14, 29, 38)
_WHITE = (246, 255, 238)
_GOLD = (255, 210, 79)
_MINT = (120, 254, 167)
_RED = (255, 114, 91)
_SKY = (96, 227, 255)
_Y, _X = np.mgrid[-14:14, -14:14]
_DIAMOND = abs(_X) + abs(_Y)


def _canopy(tile, x, y, tree, grass, exposed):
    def dot(u, v, radius, color):
        tile[(_X - u)**2 + (_Y - v)**2 <= radius**2] = color

    tile[:] = (53, 99, 74) if (x + y) % 2 else (60, 109, 78)
    for i in range(3):
        dot((7*x + 5*y + 9*i) % 22 - 11, (x + 5*y + 7*i) % 22 - 11, 1, (90, 133, 81))
    if tree:
        dot(0, 2, 14, (24, 63, 52))
        tile[18:27, 11:17] = (134, 85, 53)
        for u, v in ((-6, 0), (6, 0), (0, -6)):
            dot(u, v, 8, (18, 65, 58))
            dot(u, v - 1, 6, (28, 128, 82))
            dot(u - 2, v - 3, 3, (96, 179, 84))
    elif grass:
        dot(0, 1, 13, (14, 65, 48))
        for i in range(5):
            h = 15 + i % 2 * 5
            tile[(_Y >= 9 - h) & (_Y < 10) & (abs(_X - 5*i + 10 + _Y//4) <= 1)] = _MINT
    elif exposed:
        tile[1:27, 1:27] = (164, 54, 49)
        tile[abs(_X) + 2*abs(_Y) <= 11] = (255, 171, 106)
        dot(0, 0, 4, (115, 35, 42))
        dot(-1, -1, 1, _WHITE)


def _scope(tile, guard, x, y, tree, grass, exposed):
    tile[:] = (27, 52, 71)
    tile[1:, 1:] = (13, 29, 47)
    tile[13:16, 13:16] = (55, 94, 117)
    if tree:
        tile[_DIAMOND < 23] = (152, 171, 197)
        tile[(_DIAMOND < 20) & ((_X + _Y) % 6 < 4)] = (68, 87, 121)
    elif grass:
        for offset in (-6, 1, 8):
            tile[(abs(_Y - abs(_X)//2 - offset + 3) <= 1) & (abs(_X) < 11)] = _MINT
    elif exposed:
        tile[1:, 1:] = (104, 29, 62)
        tile[(_X + _Y) % 8 < 2] = (151, 42, 69)
        # Fine angular fan, clipped by exactly the same cover as detection.
        distance = 28*(guard.x - x) - _X
        height = abs(28*(y - guard.y) + _Y)
        tile[(abs(height - distance) < 2) | (height < 2)] = _RED
        tile[1:4, 1:4] = _RED


def _render(g, scope):
    frame = np.empty((280, 448, 3), np.uint8)
    frame[:] = (7, 15, 33) if scope else _INK
    for x in range(16):
        guard = g.guards[min(x // 5, 2)]
        for y in range(8):
            tile = frame[28*y+28:28*y+56, 28*x:28*x+28]
            terrain = (x, y) in g.trees, (x, y) in g.grass, g.exposed(x, y)
            if scope:
                _scope(tile, guard, x, y, *terrain)
            else:
                _canopy(tile, x, y, *terrain)
            if x == guard.x and guard.top <= y <= guard.bottom:
                tile[::5, 2:4] = tile[::5, 24:26] = (245, 186, 120)
                if y in (guard.top, guard.bottom):
                    edge = 1 if y == guard.top else 25
                    tile[edge:edge+2, 2:26] = _GOLD
            if (x, y) == (guard.x, guard.y):
                if scope:
                    tile[_DIAMOND <= 13] = _RED
                    tile[_DIAMOND <= 10] = _INK
                else:
                    tile[7:23, 6:22] = _INK
                    tile[7:12, 4:24] = _RED
                    tile[15:18, 8:20] = _GOLD
                d = guard.direction
                tile[(d*_Y >= 7) & (_DIAMOND <= 13)] = _WHITE
                if guard.lure:
                    tile[8:21, 9:19] = _INK
                    _text(tile, 11, 9, str(guard.lure), _GOLD)
            if (x, y) == (15, g.flag):
                tile[3:26, 6:9] = _WHITE
                tile[(_X >= -5) & (abs(_Y + 6)*3 + _X <= 11)] = _GOLD
                tile[24:27, 4:22] = _GOLD
            if (x, y) == (g.x, g.y):
                if scope:
                    tile[_DIAMOND <= 12] = _WHITE
                    tile[_DIAMOND <= 9] = (17, 139, 237)
                    tile[(abs(_Y)*2 + _X < 7) & (_X >= -3)] = _WHITE
                else:
                    tile[(_X**2 + (_Y+2)**2 <= 100)] = _WHITE
                    tile[(_X**2 + (_Y+2)**2 <= 77)] = (32, 167, 240)
                    tile[10:16, 11:23] = _INK
                    tile[11:14, 17:20] = _WHITE
                    tile[17:24, 8:20] = _SKY
                    tile[17:20, 3:9] = _WHITE
    _text(frame, 9, 9, f'TIME {LIMIT-g.tick:02}', _WHITE)
    _text(frame, 109, 9, f'STONES {g.stones}', _GOLD)
    _text(frame, 213, 9, f'SEEN {g.seen}/2', _RED if g.seen else _WHITE)
    status = g.message or ('HIDDEN' if (g.x, g.y) in g.grass else 'QUIET')
    _text(frame, 332, 9, status, _RED if status in ('CAUGHT!', 'SPOTTED!', 'TIME UP') else _MINT)
    for x, name, color in ((9, 'BLUE YOU', _SKY), (108, 'RED DANGER', _RED),
                           (222, 'GRASS HIDE', _MINT), (347, 'FLAG EXIT', _GOLD)):
        _text(frame, x, 261, name, color)
    return frame

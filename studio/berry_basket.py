"""Berry Basket: five lanes, one press per falling step."""
import random

import numpy as np

TITLE = 'Berry Basket'
ACTIONS = ('Left', 'Stay', 'Right')
NEUTRAL = 1
STYLES = ('Paper orchard', 'Neon arcade')
HELP = 'Catch 8 berries! 0 left, 1 stay, 2 right. Each press moves you, then drops everything one row. Dodge spikes or lose a berry.'
GOAL, FRUIT = 8, 10
LIMIT = 3 + 4 * (FRUIT - 1)
_ARCADE_ROWS = (60, 96, 134, 174, 218)


class Game:
    def __init__(self, seed: int):
        self.tick = self.score = 0
        self.lane = 2
        self.won = self.done = False
        self.message = 'CATCH'
        rng = random.Random(seed)
        lane = rng.randint(1, 3)
        self.drops = [(3, lane, True)]
        for time in range(7, LIMIT + 1, 4):
            previous = lane
            lane = rng.choice([i for i in range(5) if 0 < abs(i - previous) <= 3])
            self.drops.append((time, lane, True))
            if time >= 15 and rng.random() < .5:
                # Cut across the direct approach, leaving time for a sidestep.
                lead = rng.choice((1, 2))
                offset = max(lead - 4, min(4 - lead, lane - previous))
                self.drops.append((time - lead, previous + offset, False))
            if time >= 11 and rng.random() < .45:
                side = lane + rng.choice([d for d in (-1, 1) if 0 <= lane + d < 5])
                self.drops.append((time, side, False))

    def falling(self):
        """Rows until contact, lane and fruit flag, nearest first."""
        return sorted((t - self.tick, x, fruit) for t, x, fruit in self.drops
                      if self.tick < t <= self.tick + 5)

    def step(self, action: int):
        if self.done or type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError('illegal step')
        self.lane = min(4, max(0, self.lane + action - 1))
        self.tick += 1
        self.message = ''
        for t, x, fruit in self.drops:
            if t != self.tick:
                continue
            if x == self.lane:
                self.score = max(0, self.score + (1 if fruit else -1))
                self.message = '+1' if fruit else 'OUCH'
                break
            if fruit:
                self.message = 'MISS'
        self.won = self.score == GOAL
        self.done = self.won or self.tick == LIMIT

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown style')
        a = np.empty((300, 480, 3), dtype=np.uint8)
        if style:
            _arcade(a, self.lane)
        else:
            _orchard(a, self.lane)
        for rows, lane, fruit in self.falling():
            n = 5 - rows
            if style:
                _token(a, 240 + (lane - 2) * (52 + 7*n), _ARCADE_ROWS[n], fruit)
            else:
                _paper(a, 64 + 88*lane, 65 + 38*n, fruit)
        ink = (17, 10, 47) if style else (42, 65, 56)
        accent = (76, 255, 238) if style else (255, 225, 131)
        a[:40] = ink
        a[38:40] = accent
        (_token if style else _paper)(a, 24, 19, True)
        _text(a, 48, f'{self.score}/{GOAL}', (255, 255, 247))
        left = sum(t > self.tick and fruit for t, _, fruit in self.drops)
        _text(a, 347, f'LEFT {left}', (255, 255, 247))
        msg = ('WIN' if self.won else 'END') if self.done else self.message
        color = (255, 146, 152) if msg in ('OUCH', 'MISS', 'END') else accent
        _text(a, 240 - 8*len(msg), msg, color)
        return a


# Three-bit rows for the scoreboard's small alphabet.
_FONT = dict(zip('0123456789/+ ACEFHILMNOSTUWD', (
    '75557', '26227', '71747', '71717', '55711', '74717', '74757', '71222', '75757', '75717',
    '11244', '02720', '00000', '25755', '34443', '74647', '74644', '55755', '72227', '44447',
    '57755', '57775', '25552', '34216', '72222', '55557', '55575', '65556')))


def _text(a, x, text, color):
    for char in text:
        for row, bits in enumerate(_FONT[char]):
            y = 9 + row*4
            for i in range(3):
                if int(bits) & (4 >> i):
                    a[y:y+4, x+i*4:x+i*4+4] = color
        x += 16


def _oval(a, x, y, w, h, color):
    left, top = max(x-w, 0), max(y-h, 0)
    patch = a[top:y+h+1, left:x+w+1]
    j, i = np.ogrid[:patch.shape[0], :patch.shape[1]]
    patch[((i+left-x)/w)**2 + ((j+top-y)/h)**2 <= 1] = color


def _paper(a, x, y, fruit):
    if not fruit:
        j, i = np.ogrid[-17:18, -17:18]
        burst = np.hypot(i, j) <= 13 + 4*np.cos(8*np.arctan2(j, i))
        a[y-17:y+18, x-17:x+18][burst] = (66, 33, 80)
        _oval(a, x, y, 9, 9, (120, 54, 119))
        a[y-5:y+2, x-2:x+2] = a[y+4:y+7, x-2:x+2] = (255, 232, 174)
        return
    _oval(a, x, y+2, 14, 14, (154, 39, 67))
    _oval(a, x-1, y, 14, 13, (244, 54, 76))
    for dx, dy in ((-8, -2), (0, -1), (7, -2), (-4, 6), (4, 6)):
        _oval(a, x+dx, y+dy, 1, 2, (255, 241, 170))
    for dx in (-6, 6):
        _oval(a, x+dx, y-11, 7, 4, (25, 129, 74))
    _oval(a, x, y-13, 3, 5, (103, 192, 65))


def _orchard(a, lane):
    a[:] = (255, 239, 195)
    _oval(a, 378, 92, 39, 39, (255, 218, 135))
    for x in (20, 455, 215):
        _oval(a, x, 301, 200, 112 if x != 215 else 87, (181, 209, 148))
    a[260:] = (103, 159, 99)
    for x in range(0, 510, 45):
        _oval(a, x, 35, 33, 22 + x % 13, (116, 166, 87))
        _oval(a, x-8, 32, 30, 19 + x % 13, (49, 113, 77))
        _oval(a, x, 270, 31, 21, (103, 159, 99))
        _oval(a, x+8, 283, 4, 3, (255, 223, 116))
    for x in range(64, 480, 88):
        for y in range(65, 237, 19):
            _oval(a, x, y, 3, 3, (155, 142, 97))
        _oval(a, x, 266, 34, 6, (66, 127, 84))
    x = 64 + lane*88
    for i, width in enumerate((31, 28, 25, 22)):
        y = 244 + i*8
        a[y:y+9, x-width:x+width] = (128, 62, 42)
        for dx in range(-width+2, width-7, 10):
            a[y:y+6, x+dx:x+dx+8] = (230, 145, 58)
    _oval(a, x, 245, 37, 9, (255, 192, 86))
    _oval(a, x, 244, 32, 5, (103, 46, 44))


def _token(a, x, y, fruit):
    berry = ('    g gg ', '   gggg  ', '  rrrrr  ', ' rwrrrrr ', ' rwrrrrr ',
             ' rrrrrrr ', '  rrrrr  ', '   rrr   ', '    r    ')
    mine = ('    p    ', ' p  p  p ', '  ppppp  ', '  pwpwp  ', 'ppppwpppp',
            '  pwpwp  ', '  ppppp  ', ' p  p  p ', '    p    ')
    colors = {'g': (99, 255, 127), 'r': (255, 47, 111), 'w': (255, 255, 241), 'p': (186, 118, 255)}
    for j, row in enumerate(berry if fruit else mine):
        for i, c in enumerate(row):
            if c != ' ':
                u, v = x-18+4*i, y-18+4*j
                a[v:v+4, u:u+4] = colors[c]


def _arcade(a, lane):
    a[:] = (9, 9, 34)
    for i in range(55):
        x, y = (i*73) % 477, (i*i*13) % 291
        a[y:y+2, x:x+2] = (114, 107, 182)
    y, x = np.ogrid[:300, :480]
    width = np.interp(y, [*_ARCADE_ROWS, 258, 299], [52, 59, 66, 73, 80, 89, 99])
    column = (x-240) / width
    a[np.abs(column) < 2.5] = (28, 19, 63)
    a[np.abs(column-lane+2) < .5] = (29, 51, 94)
    a[(np.abs(column) <= 2.52) & (np.abs(column % 1 - .5) < .015)] = (106, 66, 170)
    for depth, span in enumerate((52, 59, 66, 73, 80)):
        v = _ARCADE_ROWS[depth]
        for u in range(240-2*span, 241+2*span, span):
            a[v:v+2, u-9:u+9] = (87, 91, 152)
    u = 240 + (lane-2)*89
    for i in range(5):
        v, w = 243 + 6*i, 37 - 4*i
        a[v:v+6, u-w:u+w] = (68, 255, 237)
        if i < 4:
            a[v:v+6, u-w+7:u+w-7] = (22, 109, 160)
    a[279:282, u-16:u+16] = (255, 240, 117)

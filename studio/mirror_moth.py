"""A four-round, turn-based light dance."""

from random import Random

import numpy as np

TITLE = 'Mirror Moth'
ACTIONS = ('Left', 'Right')
STYLES = ('Moon garden', 'Spotlight revue')
HELP = 'WATCH: either key advances one flash. REPEAT the same order: 0 left, 1 right. Clear 4 rounds before 3 misses.'
LIMIT = 48  # 2*(2+3+4+5) plus two full retries of length five


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        self.dances = tuple(tuple(rng.randrange(2) for _ in range(n)) for n in range(2, 6))
        self.tick = self.cleared = self.misses = self.beat = 0
        self.done = self.won = False
        self.watching = True
        self.answer = None
        self.correct = False

    @property
    def dance(self):
        return self.dances[min(self.cleared, 3)]

    @property
    def score(self):
        return self.cleared * 5 + (0 if self.watching or self.won else self.beat)

    @property
    def flash(self):
        return self.dance[self.beat] if self.watching and not self.done else None

    def step(self, action: int):
        if self.done or type(action) is not int or action not in (0, 1):
            raise ValueError('Expected a live turn and key 0 or 1')
        self.tick += 1
        self.answer = None
        if self.watching:
            self.beat += 1
            if self.beat == len(self.dance):
                self.watching = False
                self.beat = 0
            return
        self.answer = action
        self.correct = action == self.dance[self.beat]
        if self.correct:
            self.beat += 1
            if self.beat < len(self.dance):
                return
            self.cleared += 1
        else:
            self.misses += 1
        self.won = self.cleared == 4
        self.done = self.won or self.misses == 3
        self.watching = True
        self.beat = 0

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('Unknown style')
        im = np.empty((300, 480, 3), dtype=np.uint8)
        if style:
            _stage(im, self.flash)
        else:
            _garden(im, self.flash)
        _display(im, self, style)
        return im


_INK = (13, 17, 39)
_WHITE = (255, 250, 223)
_GOLD = (255, 206, 66)
_MINT = (85, 255, 189)
_RED = (255, 104, 119)


def _oval(im, x, y, w, h, color):
    dy, dx = np.ogrid[-h:h+1, -w:w+1]
    im[y-h:y+h+1, x-w:x+w+1][dx*dx*h*h + dy*dy*w*w <= w*w*h*h] = color


def _star(im, x, y, r, color):
    for i in range(-r, r+1):
        half = (r - abs(i)) ** 2 // (2*r)
        im[y+i, x-half:x+half+1] = color


def _garden(im, flash):
    im[:] = np.linspace((16, 15, 50), (87, 54, 125), 300)[:, None, :]
    for i in range(51):
        _star(im, 6 + i*107 % 468, 39 + i*i*29 % 164, 2 + i % 3, (153, 142, 211))
    _oval(im, 60, 65, 22, 22, _WHITE)
    _oval(im, 69, 59, 19, 19, (31, 24, 66))
    for side, d in enumerate((-1, 1)):
        on = flash == side
        edge, silk, spot = ((_WHITE, _GOLD, (210, 89, 26)) if on else
                            ((145, 142, 211), (67, 64, 133), (39, 34, 90)))
        for i in range(5):
            _oval(im, 240+d*(161+i*15), 229, 14, 19+i%3*10, (34, 29, 74))
        for y, w, h in ((181, 51, 33), (134, 73, 40)):
            x = 240 + d*(w+4)
            _oval(im, x, y, w, h, edge)
            _oval(im, x, y, w-4, h-4, silk)
            _oval(im, x+d*17, y, h-9, h-12, spot)
            if on:
                _star(im, x+d*17, y, h-17, _WHITE)
            else:
                _oval(im, x+d*17, y, 9, 9, silk)
            for i in range(3):
                _oval(im, x-d*(w-17-i*6), y+9-i*9, 3, 3, edge)
        for i in range(26):
            x = 240+d*(6+i)
            im[128-i:131-i, x-1:x+2] = _WHITE
        _oval(im, 240+d*31, 104, 5, 5, _GOLD)
    _oval(im, 240, 164, 13, 39, _INK)
    for y in (153, 165, 177):
        _oval(im, 240, y, 9, 3, (155, 120, 199))
    _oval(im, 240, 133, 20, 19, _INK)
    for x in (232, 248):
        _oval(im, x, 132, 5, 7, _WHITE)
        _oval(im, x, 134, 3, 4, _INK)


def _stage(im, flash):
    im[:] = (52, 14, 49)
    for x in range(0, 480, 32):
        im[:190, x+4:x+26] = (91, 22, 55)
        im[:190, x+7:x+14] = (120, 34, 67)
    im[89:98] = _INK
    im[190:] = (31, 32, 51)
    for y in range(192, 216, 6):
        im[y:y+2] = (74, 62, 77)
    for side, x in enumerate((132, 348)):
        on = flash == side
        lamp = _GOLD if on else (107, 128, 150)
        if on:
            for y in range(141, 202):
                w = y-112
                im[y, x-w:x+w] = (255, 176, 56)
                im[y, x-w+13:x+w-13] = (255, 226, 111)
            _oval(im, x, 201, 89, 12, _WHITE)
        im[95:147, x-57:x+57] = _INK
        im[98:139, x-51:x+51] = (97, 105, 129)
        im[101:143, x-44:x+44] = (32, 43, 67)
        for dx in (-51, 51):
            _oval(im, x+dx, 130, 4, 4, lamp)
        _oval(im, x, 134, 38, 25, _INK)
        _oval(im, x, 134, 33, 21, lamp)
        if on:
            _oval(im, x, 134, 28, 17, _WHITE)
        else:
            for y in range(120, 151, 7):
                im[y:y+4, x-28:x+29] = _INK
    for x in range(12, 480, 24):
        _oval(im, x, 92, 2, 2, _WHITE)


# Five rows per glyph, encoded as three bits (five for wide letters).
_FONT = dict(zip('012345/', ('75557', '26227', '71747', '71717', '55711', '74717', '11244')))
_FONT.update(A='25755', C='34443', D='65556', E='74647', F='74644', G='34753',
             H='55755', I='72227',
             K='55655', L='44447', N='57775', O='75557', P='75744', R='75655',
             S='74217', T='72222', U='55557', Y='55222', M=(17, 27, 21, 17, 17),
             W=(17, 17, 21, 21, 10))


def _text(im, x, y, text, scale, color):
    x -= (4*len(text) + 2*(text.count('W') + text.count('M')) - 1) * scale // 2
    for char in text:
        width = 5 if char in 'MW' else 3
        for i, row in enumerate(() if char == ' ' else _FONT[char]):
            for j in range(width):
                if int(row) & (1 << (width-j-1)):
                    a, b = x+j*scale, y+i*scale
                    im[b:b+scale, a:a+scale] = color
        x += (width+1)*scale


def _display(im, g, style):
    im[:31] = im[216:] = _INK
    _text(im, 119, 8, f'ROUNDS {g.cleared}/4', 3, _MINT)
    _text(im, 361, 8, f'MISSES {g.misses}/3', 3, _RED)
    if g.done:
        title, sub, color = ('CLEAR', 'YOU WIN', _MINT) if g.won else ('MISS', 'TRY AGAIN', _RED)
    elif g.watching:
        title, sub, color = 'WATCH', 'EITHER KEY', _GOLD
    else:
        title, sub, color = 'REPEAT', 'SAME ORDER', _MINT
    im[33:87, 154:326] = _INK
    _text(im, 240, 38, title, 6, color)
    _text(im, 240, 73, sub, 2, _WHITE)
    if not g.done:
        for i in range(len(g.dance)):
            x = 240 + 16*(2*i+1-len(g.dance))
            fill = color if i == g.beat else _WHITE if i < g.beat else (83, 87, 119)
            r = 10 if i == g.beat else 5
            if style:
                im[231-r:231+r, x-12:x+12] = fill
            else:
                _oval(im, x, 231, r, r, fill)
    for side, x in enumerate((132, 348)):
        marked = g.answer == side
        border = (_MINT if g.correct else _RED) if marked else _WHITE
        im[247:292, x-75:x+75] = border
        im[250:289, x-72:x+72] = (42, 45, 76)
        _text(im, x, 260, '1 RIGHT' if side else '0 LEFT', 4, border)
        if marked:
            for i in range(21):
                a = 227 + i
                rows = (279-abs(i-7),) if g.correct else (259+i, 279-i)
                for b in rows:
                    im[b-2:b+3, a:a+5] = border

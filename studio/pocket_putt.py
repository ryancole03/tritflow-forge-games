"""Pocket Putt: one complete roll per button press."""
from math import pi, sin
from random import Random

import numpy as np

TITLE = 'Pocket Putt'
ACTIONS = ('Soft', 'Medium', 'Hard')
STYLES = ('Felt valley', 'Field sketch')
HELP = 'Sink the ball in four shots. 0 soft, 1 medium, 2 hard. Uphill slows you down. Roll past the flag and you aim back automatically.'
LIMIT = 4
POWER = (40, 110, 220)
RADIUS = 20


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        self.tick = 0
        self.done = self.won = False
        self.ball = 44
        self.cup = rng.randint(104, 424)
        rise = min(32, (self.cup - 68) // 4)
        climb = rng.randint(-rise, rise)
        bump = rng.choice((-1, 1)) * min(rise, rng.randint(12, 22))
        span = self.cup - 24 - self.ball
        waves = rng.randint(1, 2) if span >= 220 else 1
        self.ground = []
        for x in range(480):
            t = min(1, max(0, (x - self.ball) / span))
            self.ground.append(172 - round(climb*t + bump*sin(pi*waves*t)**2))
        self.previous = self.last = None
        self.message = 'TEE OFF'

    @property
    def score(self):
        return 400 - abs(self.ball - self.cup)

    def step(self, action: int):
        if self.done or type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError('invalid shot')
        self.tick += 1
        self.last = action
        self.previous = self.ball
        direction = 1 if self.ball < self.cup else -1
        # Friction costs one unit per pixel; climbing also consumes energy.
        # A fast ball can cross the cup without being captured.
        energy = POWER[action]
        while energy > 0 and 24 < self.ball + direction < 456:
            nxt = self.ball + direction
            energy -= 1 + self.ground[self.ball] - self.ground[nxt]
            self.ball = nxt
        self.won = abs(self.ball - self.cup) <= RADIUS
        self.done = self.won or self.tick == LIMIT
        if self.won:
            self.ball = self.cup
            self.message = 'SUNK'
        elif self.done:
            self.message = 'OUT OF SHOTS'
        elif direction * (self.ball - self.cup) > 0:
            self.message = 'TOO FAST'
        else:
            self.message = 'SHORT'

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown style')
        paper = style == 1
        ink, white = (25, 47, 62), (255, 253, 235)
        red, gold = (200, 48, 51), (255, 210, 73)
        im = np.empty((300, 480, 3), dtype=np.uint8)
        y, x = np.ogrid[:300, :480]
        h = np.asarray(self.ground)
        depth = y - h
        if paper:
            im[:] = (251, 242, 217)
            im[(x % 16 == 0) | (y % 16 == 0)] = (214, 220, 199)
            im[depth >= 0] = (231, 217, 186)
            im[(depth >= 0) & ((x+y) % 9 == 0)] = (163, 148, 126)
            im[(depth >= 0) & ((depth + x//7 % 2) % 17 < 2)] = (130, 115, 93)
            im[abs(depth + x//5 % 2) < 2] = ink
            for k in range(20, 480, 20):
                im[h[k]:h[k]+(10 if k % 100 == 0 else 5), k:k+2] = ink
        else:
            im[:] = (154, 222, 230)
            _disc(im, 408, 77, 24, gold)
            for cx, cy in ((96, 83), (288, 63), (372, 95)):
                for dx, dy, r in ((-16, 0, 10), (0, -5, 15), (15, 0, 10)):
                    _disc(im, cx+dx, cy+dy, r, white)
            for k in range(-12, 510, 44):
                _disc(im, k, 187 + k % 29, 59, (96, 177, 155))
            im[depth >= 0] = (34, 114, 87)
            im[(depth >= 0) & (depth < 14)] = (136, 199, 71)
            im[(depth >= 0) & (depth < 4)] = (219, 241, 125)
            im[(depth >= 18) & (depth < 20) & (x % 11 < 6)] = (168, 218, 141)
            im[(depth > 24) & ((x+3*y) % 17 == 0)] = (47, 131, 92)

        # A mark at the last lie and a trace of the committed shot, never a forecast.
        b, c = self.ball, self.cup
        if self.previous is not None:
            a = self.previous
            _disc(im, a, h[a]-9, 8, ink)
            _disc(im, a, h[a]-9, 6, white)
            lo, hi = sorted((a, b))
            for k in range(lo, hi):
                if paper:
                    im[h[k]-10:h[k]-7, k] = (35, 109, 158)
                elif k % 11 == 0:
                    _disc(im, k, h[k]-9, 3, ink)

        level = h[c]
        im[level-52:level, c-2:c+2] = ink
        if paper:
            for r, color in ((15, ink), (13, red), (9, white), (5, red)):
                _disc(im, c, level-51, r, color)
            for k in (c-RADIUS, c+RADIUS):
                im[level:level+15, k-1:k+2] = red
        else:
            for k in range(29):
                im[level-53+k//3:level-32-k//3, c+2+k] = red
            im[level-30:level-5:6, c-2:c+2] = white
        im[level:level+9, c-RADIUS:c+RADIUS+1] = ink
        im[level+9:level+12, c-RADIUS:c+RADIUS+1] = gold if not paper else red
        by = h[b] + (3 if self.won else -10)
        _disc(im, b, by, 11, ink)
        _disc(im, b, by, 8, red if paper else white)
        if paper:
            _disc(im, b-2, by-2, 3, white)
        else:
            for dx, dy in ((4, 0), (1, 4), (-4, 3)):
                _disc(im, b+dx, by+dy, 2, (182, 208, 213))
        if not self.done:
            sign = 1 if b < c else -1
            ay = by-21
            im[ay-2:ay+3, b-9:b+10] = ink
            for k in range(9):
                im[ay-8+k:ay+9-k, b+sign*(8+k)] = ink

        bg, fg = (white, ink) if paper else (ink, white)
        im[:41] = im[244:] = bg
        im[39:42] = im[244:247] = ink if paper else gold
        _text(im, 16, 12, self.message, red if paper and self.done else fg)
        _text(im, 296, 12, 'SHOTS', fg)
        for i in range(LIMIT):
            cx = 381 + 25*i
            if paper:
                im[27:29, cx-7:cx+7] = ink
                if i < LIMIT-self.tick:
                    for j in range(17):
                        im[8+j, cx+2-j//4:cx+6-j//4] = red
            else:
                _disc(im, cx, 19, 9, gold if i < LIMIT-self.tick else (65, 87, 96))
        for i, label in enumerate(('0 SOFT', '1 MEDIUM', '2 HARD')):
            left = 160*i + 16
            _text(im, left, 258, label, fg)
            width = POWER[i]//2
            im[281:287, left:left+width] = red if paper else gold
            if i == self.last:
                im[293:296, left:left+128] = ink if paper else white
        return im


def _disc(im, x, y, r, color):
    left, top = max(0, x-r), max(0, y-r)
    crop = im[top:y+r+1, left:x+r+1]
    j, i = np.ogrid[:crop.shape[0], :crop.shape[1]]
    crop[(i+left-x)**2 + (j+top-y)**2 <= r*r] = color


# Each octal digit is a three-pixel row.
_GLYPHS = {
    ' ': '00000', '0': '75557', '1': '26227', '2': '71747', 'A': '25755',
    'D': '65556', 'E': '74647', 'F': '74644', 'H': '55755', 'I': '72227',
    'K': '55655', 'M': '57755', 'N': '57775', 'O': '75557', 'R': '65655',
    'S': '74717', 'T': '72222', 'U': '55557',
}


def _text(im, x, y, text, color):
    for ch in text:
        for i, bits in enumerate(_GLYPHS[ch]):
            for j in range(3):
                if int(bits) & (4 >> j):
                    im[y+3*i:y+3*i+3, x+3*j:x+3*j+3] = color
        x += 12

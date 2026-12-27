"""Deep Salvage: a single-tank dive, in sonar or reef view."""
from random import Random

import numpy as np

TITLE = 'Deep Salvage'
ACTIONS = ('Coast', 'Left', 'Right', 'Flood', 'Vent', 'Grab')
NEUTRAL = 0
STYLES = ('Sonar', 'Reef')
HELP = ('Grab 2 gold crates (X) and surface before air runs out. Move sideways as you drift. '
        'Flood to sink, Vent to rise. Trim 0 holds depth. Each crate makes you heavier. '
        'Touch + for 9 air.')
LIMIT = 40  # 22 initial breaths and two refills


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        self.x, self.depth = 5, 0
        self.tick = self.cargo = self.ballast = 0
        self.done = self.won = False
        self.air = rng.randint(20, 22)
        middle = rng.choice((7, 8, 9, 10, 10))
        # Even after a refill on the wrong side, the shelf in the middle
        # wreck's half is within budget. Leave a row to drift below depth 10.
        shelf = rng.randint(middle - 3, min(8, middle - 1))
        self.crates = [(rng.randrange(3), shelf), (rng.randrange(8, 11), shelf),
                       (rng.randrange(11), middle),
                       (rng.randrange(11), rng.randint(max(10, middle + 1), 11))]
        deep = rng.randint(middle + 1, 11)
        columns = [x for x in range(11) if (x, deep) not in self.crates]
        self.caches = [(rng.choice((4, 6)), 2), (rng.choice(columns), deep)]
        self.notice = ''

    @property
    def trim(self):
        return self.ballast + self.cargo

    @property
    def score(self):
        return self.cargo * 12 + (11 - self.depth if self.cargo == 2 else 0)

    def step(self, action: int):
        if self.done or type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError('invalid dive command')
        self.tick += 1
        self.air -= 1
        self.notice = ''
        if action == 5:
            if self.cargo == 2:
                self.notice = 'FULL'
            elif (self.x, self.depth) in self.crates:
                self.crates.remove((self.x, self.depth))
                self.cargo += 1
                self.notice = 'LOADED'
            else:
                self.notice = 'MISS'
        self.ballast = max(-3, min(1, self.ballast + (action == 3) - (action == 4)))
        self.x = max(0, min(10, self.x + (action == 2) - (action == 1)))
        self.depth = max(0, min(11, self.depth + (self.trim > 0) - (self.trim < 0)))
        if (self.x, self.depth) in self.caches:
            self.caches.remove((self.x, self.depth))
            self.air += 9
            self.notice = 'AIR +9'
        self.won = self.depth == 0 and self.cargo == 2
        self.done = self.won or self.air == 0

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown dive view')
        reef = style == 1
        a = np.full((280, 450, 3), (10, 25, 43) if reef else (3, 22, 24), np.uint8)
        ink = (9, 34, 48)
        white, mint, gold, red = (244, 250, 243), (104, 255, 205), (255, 197, 64), (255, 111, 99)
        if reef:
            _reef(a)
        else:
            a[35:251:18, 14:437] = a[35:251, 16:436:38] = (17, 65, 62)
            for r in (42, 83, 124):
                _disk(a[34:252], 225, 109, r, (24, 78, 70), ring=True)
            a[44:46, 14:437] = mint
            a[41:49, 15:437:19] = mint
            # Crosshair projects the occupied row and column to the grid edges.
            a[44 + 18*self.depth, 15:437:4] = mint
            a[44:245:4, 35 + 38*self.x] = mint
        for col in range(11):
            for row in range(12):
                x, y = 35 + col*38, 44 + row*18
                a[y:y+2, x:x+2] = (138, 218, 226) if reef else (52, 126, 110)
        for col, row in self.caches:
            x, y = 35 + col*38, 44 + row*18
            if reef:
                _disk(a, x, y, 8, ink)
                _disk(a, x, y, 7, white)
            else:
                a[y-7:y+8, x-7:x+8] = ink
            _text(a, x-3, y-5, '+', (14, 145, 142) if reef else mint)
        for col, row in self.crates:
            x, y = 35 + col*38, 44 + row*18
            a[y-7:y+8, x-10:x+11] = ink if reef else gold
            if reef:
                a[y-6:y+7, x-9:x+10] = (188, 88, 40)
                a[y-5:y-2, x-9:x+10] = (247, 151, 57)
                a[y-6:y+7, x-6:x+7:11] = a[y:y+2, x-9:x+10] = gold
                a[y-1:y+4, x-2:x+3] = white
            else:
                a[y-5:y+6, x-8:x+9] = ink
                _text(a, x-3, y-5, 'X', gold)

        x, y = 35 + self.x*38, 44 + self.depth*18
        ready = (self.x, self.depth) in self.crates and self.cargo < 2
        if reef:
            a[y-5:y+6, x-15:x-12] = a[y-2:y+3, x-13:x] = red
            _disk(a, x+5, y, 8, ink)
            _disk(a, x-4, y, 7, ink)
            _disk(a, x+5, y, 7, gold)
            a[y-6:y+6, x-8:x+5] = gold
            a[y-5:y-3, x-7:x+4] = white
            _disk(a, x+6, y-1, 5, ink)
            _disk(a, x+6, y-1, 3, (67, 185, 220))
            a[y-3:y-1, x+5:x+7] = white
        else:
            _disk(a, x, y, 8, ink)
            _disk(a, x, y, 8, white, ring=True)
            a[y-1:y+2, x-14:x+15] = white
            a[y-5:y+6, x-1:x+2] = white
        if ready:
            a[y-7:y+8, x-17:x-15] = a[y-7:y+8, x+15:x+17] = gold

        air_color = red if self.air <= self.depth + 3 else mint
        _text(a, 12, 11, f'AIR {self.air}', air_color)
        a[10:22, 68:188] = (43, 65, 80)
        a[10:22, 68:68+self.air*3] = air_color
        if not reef:
            a[10:22, 70:188:3] = ink
        _text(a, 207, 11, f'CARGO {self.cargo}/2', gold)
        drift = 'DOWN' if self.trim > 0 else 'UP' if self.trim < 0 else 'HOLD'
        _text(a, 322, 11, f'TRIM {self.trim:+} {drift}', white)
        cue = '5 GRAB' if ready else self.notice or ('RISE' if self.cargo == 2 else 'DIVE')
        if self.done:
            cue = 'SAFE' if self.won else 'NO AIR'
        a[255:278, 8:103] = red if self.done and not self.won else gold if ready else mint
        _text(a, 21, 261, cue, ink)
        _text(a, 121, 261, 'SURFACE WITH 2', white)
        _text(a, 272, 261, f'DEPTH {self.depth}', mint)
        _text(a, 376, 261, '+9 AIR', white)
        return a


def _disk(a, x, y, r, color, ring=False):
    left, top = max(0, x-r), max(0, y-r)
    patch = a[top:y+r+1, left:x+r+1]
    dy, dx = np.ogrid[:patch.shape[0], :patch.shape[1]]
    d = (dx+left-x)**2 + (dy+top-y)**2
    patch[(d <= r*r) & (d > (r-1)**2 if ring else True)] = color


def _reef(a):
    water = a[44:252]
    y, x = np.ogrid[:208, :450]
    light = ((x + y//3) % 119 < 24) * (208-y) // 10
    water[:, :, 0] = 11 + light
    water[:, :, 1] = 171 - y*3//5 + light
    water[:, :, 2] = 198 - y//2 + light
    a[32:44] = (148, 222, 241)
    for i in range(0, 450, 24):
        a[43:46, i:i+14] = (244, 253, 223)
        a[46:48, i+12:i+22] = (144, 239, 211)
    for i in range(0, 451, 31):
        _disk(water, i, 220, 21 + (i*7 % 24), (17, 61, 90))
    for i, height, color in ((9, 72, (216, 85, 112)), (92, 19, (240, 130, 87)),
                             (361, 25, (130, 87, 151)), (438, 92, (234, 123, 97))):
        water[-height:, i-2:i+3] = color
        for j in range(9, height, 13):
            side = i + (7 if j % 2 else -7)
            water[-j:-j+4, min(i, side):max(i, side)] = color
            water[-j-8:-j+3, side-2:side+3] = color
            _disk(water, side, 208-j-8, 3, (254, 177, 119))


# Three pixels across, five octal rows per glyph.
_FONT = dict(zip('0123456789', ('75557', '26227', '71747', '71717', '55711',
                               '74717', '74757', '71111', '75757', '75717')))
_FONT.update(dict(A='25755', B='65656', C='74447', D='65556', E='74647', F='74644',
                  G='74557', H='55755', I='72227', L='44447', M='57755', N='57775',
                  O='75557', P='75744', R='65655', S='74717', T='72222', U='55557',
                  V='55552', W='55775', X='55255'))
_FONT.update({' ': '00000', '/': '11244', '+': '02720', '-': '00700'})


def _text(a, x, y, text, color):
    for char in text:
        for row, bits in enumerate(_FONT[char]):
            for col in range(3):
                if int(bits) & (4 >> col):
                    a[y+2*row:y+2*row+2, x+2*col:x+2*col+2] = color
        x += 8

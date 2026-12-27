"""Far Lanterns: a turn-based convoy through three watches of fog."""

import random
from dataclasses import dataclass

import numpy as np

TITLE = 'Far Lanterns'
STYLES = ('Rain glass', 'Echo scope')
ACTIONS = ('Scout', 'Warn 1', 'Warn 2', 'Warn 3', 'Sail L', 'Sail M', 'Sail R', 'Bypass')
HELP = ('Clear 15 locks on fuel. Sail the OPEN lane, never the X shoal. Each pilot '
        'uses a new code: 1/2/3 lights mean L/M/R in some order. Scout logs the '
        'open lane; cheaper in lee. Warn with the shoal code: pilot avoids it '
        'until replaced. Wrong gate? Pilot tries to follow you. Bypass skips a lock. '
        'Costs shown; HIT is total miss cost.')
LIMIT = 46  # initial fuel; every action spends at least one
LANES = 'LMR'
LOCKS = 15


@dataclass(frozen=True)
class _Lock:
    shoal: int
    jam: int
    lee: bool
    tariff: int
    relief: bool
    code: tuple[int, ...]  # count minus one -> lane
    bias: int  # pilot's preferred bank for equally straight routes


def _voyage(rng):
    route = []
    code = ()
    for length in rng.sample((4, 5, 6), 3):
        old = code
        while code == old:
            code = tuple(rng.sample(range(3), 3))
        shift = rng.randint(2, length - 2)
        bank, drift = rng.sample(range(3), 2)
        rate = rng.randint(1, 3)
        refuge = rng.randrange(1, length)
        bias = rng.choice((0, 2))
        for i in range(length):
            route.append(_Lock(bank if i < shift else drift, rng.randrange(3),
                               i in (0, refuge), rate if i < shift else 4 - rate,
                               i == 0, code, bias))
    return tuple(route)


class Game:
    def __init__(self, seed: int):
        self._route = _voyage(random.Random(seed))
        self.tick = self.score = self.watch = 0
        self.fuel = LIMIT
        self.done = self.won = False
        self.event = 'NEW PILOT'
        self._arrive()

    def _arrive(self):
        lock = self._route[self.score]
        self.shoal, self.lee, self.tariff = lock.shoal, lock.lee, lock.tariff
        if lock.relief:
            self.watch += 1
            self.notes = ['?', '?', '?']
            self.warning = 0
            self._heading = 1
            self.event = 'NEW PILOT'
        self._offer()

    def _offer(self):
        # The far pilot has no access to the actual shoal. They try to keep
        # the tow straight, respecting the last reported danger and broken gear.
        lock = self._route[self.score]
        avoid = lock.code[self.warning - 1] if self.warning else None
        choices = (i for i in range(3) if i != lock.jam and i != avoid)
        self._gate = min(choices, key=lambda i: (abs(i - self._heading), i != lock.bias))
        self.signal = lock.code.index(self._gate) + 1

    @property
    def scout_cost(self):
        return 1 if self.lee else 5

    @property
    def hit_cost(self):
        return 2 if self.lee else 9

    def step(self, action: int):
        if self.done:
            raise RuntimeError('voyage over')
        if type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError('unknown helm command')
        self.tick += 1
        advance = False
        if action == 0:
            cost = self.scout_cost
            self.notes[self.signal - 1] = LANES[self._gate]
            self.event = f'SCOUT {self.signal} IS {LANES[self._gate]}'
        elif action <= 3:
            cost = self.tariff
            self.warning = action
            self._offer()
            self.event = f'AVOIDING {action}'
        elif action == 7:
            cost = 5
            advance = True
            self.event = 'ROUND THE CAPE'
        else:
            lane = action - 4
            if lane == self.shoal:
                cost = self.hit_cost
                self.event = 'HIT SAND'
            elif lane != self._gate:
                cost = self.hit_cost
                # The pilot saw the bow turn. Try to open that gate, even if
                # this contradicts an earlier warning. A jam can prevent it.
                self.warning = 0
                self._heading = lane
                self._offer()
                self.event = 'HIT BOOM'
            else:
                cost = 1
                self.notes[self.signal - 1] = LANES[lane]
                self._heading = lane
                advance = True
                self.event = f'CLEARED {LANES[lane]}'
        if advance and self.fuel >= cost:
            self.score += 1
            if self.score < LOCKS:
                self._arrive()
        self.fuel = max(0, self.fuel - cost)
        self.won = self.score == LOCKS
        self.done = self.won or not self.fuel
        if self.done:
            self.event = 'CONVOY HOME' if self.won else 'OUT OF FUEL'

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown view')
        frame = np.empty((330, 520, 3), dtype=np.uint8)
        if style == 0:
            _glass(frame, self)
        else:
            _scope(frame, self)
        return frame


# Hand-cut three-column stencil. Each digit encodes one horizontal row.
_FONT = {
    'A': '25755', 'B': '65656', 'C': '34443', 'D': '65556', 'E': '74647',
    'F': '74644', 'G': '34553', 'H': '55755', 'I': '72227', 'J': '11152',
    'K': '55655', 'L': '44447', 'M': '57755', 'N': '57555', 'O': '25552',
    'P': '65644', 'Q': '25573', 'R': '65655', 'S': '34216', 'T': '72222',
    'U': '55557', 'V': '55552', 'W': '55775', 'X': '55255', 'Y': '55222',
    'Z': '71247', '0': '75557', '1': '26227', '2': '71247', '3': '71617',
    '4': '55711', '5': '74617', '6': '34757', '7': '71122', '8': '75757',
    '9': '75711', '?': '61202', '/': '11244', '-': '00700', ' ': '00000',
}
_STENCILS = {ch: ((np.array(list(rows), int)[:, None] & [4, 2, 1, 0]) != 0)
             for ch, rows in _FONT.items()}


def _text(f, x, y, words, color, scale=2):
    mask = np.concatenate([_STENCILS[ch] for ch in words], axis=1)
    ink = mask.repeat(scale, axis=0).repeat(scale, axis=1)
    f[y:y + ink.shape[0], x:x + ink.shape[1]][ink] = color


def _line(f, a, b, color, width=1):
    x, y = a
    u, v = b
    n = max(abs(u - x), abs(v - y)) + 1
    xs, ys = np.linspace(x, u, n).astype(int), np.linspace(y, v, n).astype(int)
    for i in range(width):
        f[ys + i, xs] = color
        f[ys, xs + i] = color


def _disc(f, x, y, r, color):
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    f[y-r:y+r+1, x-r:x+r+1][xx*xx + yy*yy <= r*r] = color


def _glass(f, g):
    dark, gold, ivory = (13, 26, 39), (255, 184, 84), (255, 244, 206)
    mint, coral = (123, 237, 212), (255, 98, 69)
    f[:] = dark
    # Sunset behind banks of mist, with reflected bands in the channel.
    f[:111] = np.linspace((40, 56, 92), (250, 162, 128), 111)[:, None]
    f[111:214] = np.linspace((122, 125, 147), (21, 54, 76), 103)[:, None]
    _disc(f, 388, 97, 21, (255, 213, 151))
    for i in range(90):
        x, y = (103*i) % 520, 44 + (37*i) % 65
        f[y:y+2, x:x+23+i%64] = (f[y:y+2, x:x+23+i%64] * .82 + 38)
    for i in range(310):
        x, y = (i*107 + g.tick*3) % 520, 111 + (i*41) % 101
        f[y:y+1, x:x+5+i%23] = (225, 171, 137) if abs(x-380) < 27 else (100, 143, 164)
    for side in (f, f[:, ::-1]):
        for i in range(7):
            x = 42 + 13*i
            side[76+5*i:113, x:x+16] = (106, 100, 122)
        side[64:118, 48:57] = (57, 58, 80)
        side[68:72, 47:58] = gold
        for i in range(6):
            x, y = 185 - 11*i, 114 + i*i*3
            side[y-9-i*2:y+2, x:x+3+i] = dark
            side[y-8-i*2:y-5-i*2, x:x+3+i] = ivory
        for i in range(214):
            side[i, :15+abs(i-127)//4] = dark
            side[i, 15+abs(i-127)//4:18+abs(i-127)//4] = (86, 103, 115)
    for i in range(92):
        x, y = 25 + (i*73) % 461, 28 + (i*41 + g.tick*7) % 155
        n = 3 + i%13
        _line(f, (x, y), (x-4, y+n), (155, 181, 199))
        f[y+n:y+n+2, x-5:x-3] = (200, 209, 212)
    # A dark, near reef against the bright water. No far gate geometry.
    bx = (94, 260, 426)[g.shoal]
    for j in range(-46, 47):
        top = 134 + abs(j)//3 + (j*7)%6
        f[top:158, bx+j] = (66, 40, 52)
        f[top:top+3, bx+j] = (175, 91, 75)
        f[157:159+(j%3), bx+j] = ivory
    for dx in (-1, 1):
        _line(f, (bx-11*dx, 126), (bx+11*dx, 149), coral, 4)
    # Buoys and raised bow. The radio is bolted above the windscreen.
    for i, x in enumerate((94, 260, 426)):
        c = coral if i == g.shoal else mint
        f[166:194, x-16:x+17] = dark
        f[166:169, x-16:x+17] = c
        _text(f, x-5, 173, LANES[i], c, 3)
    for j in range(17):
        f[197+j, 250-j*4:270+j*4] = (103, 73, 64)
    _line(f, (253, 199), (184, 214), gold, 2)
    _line(f, (267, 199), (336, 214), gold, 2)
    f[:34] = dark
    f[34:37] = (167, 113, 78)
    _text(f, 15, 10, f'LOCK {min(g.score+1, LOCKS)}/15', ivory, 3)
    _text(f, 217, 10, f'PILOT {g.watch}', mint, 3)
    _text(f, 412, 10, f'FUEL {g.fuel}', gold, 3)
    f[34:90, 199:321] = dark
    _text(f, 245, 39, 'OPEN', ivory)
    for i, x in enumerate((225, 260, 295)):
        _disc(f, x, 69, 15, (143, 83, 46) if i < g.signal else (52, 62, 73))
        _disc(f, x, 69, 11, gold if i < g.signal else (22, 31, 41))
        if i < g.signal:
            _disc(f, x, 68, 7, ivory)
    f[214:218] = (167, 113, 78)
    f[223:282, 12:220] = (231, 208, 161)
    _text(f, 19, 230, 'LIGHT LOG', dark)
    for i, lane in enumerate(g.notes):
        _text(f, 20+66*i, 253, f'{i+1}-{lane}', dark, 3)
    _text(f, 239, 228, g.event, ivory, 3)
    _text(f, 239, 259, f'WARNED {g.warning or "-"}', gold)
    _text(f, 403, 259, 'LEE' if g.lee else 'EXPOSED', mint if g.lee else coral)
    f[290:327, 9:511] = (30, 49, 63)
    for i, (name, cost) in enumerate(_prices(g)):
        _text(f, 20+99*i, 303, f'{name} {cost}', ivory if i != 4 else coral)


def _prices(g):
    return (('SCOUT', g.scout_cost), ('WARN', g.tariff), ('SAIL', 1), ('BYPASS', 5),
            ('HIT', g.hit_cost))


def _scope(f, g):
    # A range-limited plan view: sweep, barge train, rock returns and bearings.
    black, dim, green, hot = (2, 13, 13), (19, 76, 61), (58, 194, 139), (177, 255, 196)
    f[:] = black
    y, x = np.ogrid[-150:151, -150:151]
    radius = np.sqrt(x*x + y*y)
    bearing = np.arctan2(y, x)
    sweep = (g.tick*.49 - .5 - bearing) % (2*np.pi)
    scope = f[6:307, 4:305]
    scope[radius < 147] = (4, 30, 26)
    scope[(radius < 145) & (sweep < .50)] = (9, 52, 43)
    scope[(radius < 145) & (sweep < .025)] = green
    scope[(radius < 147) & ((radius % 36 < 1) | (x == 0) | (y == 0))] = dim
    scope[(radius > 140) & (radius < 149) & (bearing % (np.pi/18) < .014)] = green
    scope[(radius > 147) & (radius < 149)] = green
    for side in (0, 1):
        for j in range(15):
            xx = 31 + (j-7)**2 + (j*7)%11
            xx = 308-xx if side else xx
            yy = 72+j*12
            f[yy:yy+4, xx:xx+6] = green
    for i, (xx, yy) in enumerate(((80, 99), (154, 65), (228, 99))):
        for k in range(5):
            u = 154 + (xx-154)*(k+1)//6
            v = 168 + (yy-168)*(k+1)//6
            f[v:v+3, u:u+3] = green
        f[yy-13:yy+13, xx-13:xx+13] = hot
        _text(f, xx-4, yy-7, LANES[i], black, 3)
        if i == g.shoal:
            for j in range(-24, 25):
                if j%6 < 3:
                    f[yy+17:yy+44, xx+j] = green
            f[yy+20:yy+41, xx-9:xx+10] = black
            _text(f, xx-4, yy+23, 'X', hot, 3)
    for j in range(12):
        f[166+j, 154-j:155+j] = hot
    for j in range(3):
        yy = 189 + 28*j
        f[yy:yy+21, 146:163] = green
        f[yy+2:yy+19, 148:161] = black
        f[yy+5:yy+16, 152:157] = hot
    _text(f, 15, 12, 'LEE' if g.lee else 'EXPOSED', hot)
    _text(f, 10, 312, g.event, hot)
    _text(f, 214, 312, f'PILOT {g.watch}', green)
    f[:, 309:311] = dim
    _text(f, 322, 12, f'LOCK {min(g.score+1, LOCKS)}/15', green)
    _text(f, 444, 12, f'FUEL {g.fuel}', hot)
    f[34:97, 321:509] = dim
    _text(f, 335, 57, 'OPEN', hot, 3)
    _text(f, 450, 44, str(g.signal), hot, 9)
    _text(f, 327, 110, 'LIGHT', green)
    _text(f, 421, 110, 'LANE', green)
    for i, lane in enumerate(g.notes):
        yy = 128+22*i
        _text(f, 340, yy, str(i+1), hot, 3)
        f[yy+7:yy+9, 364:416] = dim
        _text(f, 431, yy, lane, hot, 3)
    _text(f, 327, 200, f'WARNED {g.warning or "-"}', green)
    f[220:222, 321:509] = dim
    for i, (name, cost) in enumerate(_prices(g)):
        _text(f, 328, 230+i*19, name, green)
        _text(f, 483, 230+i*19, str(cost), hot)

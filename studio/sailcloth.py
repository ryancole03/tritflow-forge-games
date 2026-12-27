"""Wind Loom — a short windward regatta. Bearings clockwise from map north."""

from functools import lru_cache
from math import atan2, cos, degrees, hypot, radians, sin
import random

import numpy as np


TITLE = 'Wind Loom'
ACTIONS = ('hold', 'port', 'starboard', 'sheet in', 'ease', 'heave to')
STYLES = ('Sounding sheet', 'Blue hour')
HELP = ('Cross the bright buoy line, then the next, through the finish checks. '
        'Either direction counts. Avoid hatched or rocky shoals. Turn left/right 10 degrees; '
        'hold keeps course. Dial points to wind source. Within 35 degrees you coast to a stop: '
        'zigzag across the wind. Sheet in upwind, ease off downwind; aim for high DRIVE. '
        'Wind may reverse past a line: watch the dial! Heave to brakes. Allow for drift!')
LIMIT = 510
SEA, HEIGHT, WIDTH = 400, 420, 552


def _signed(angle):
    return (angle + 180) % 360 - 180


def _offset(x, y, bearing, length):
    a = radians(bearing)
    return x + length * sin(a), y - length * cos(a)


class Game:
    def __init__(self, seed: int):
        rng = random.Random(seed)
        self.tick = self.passed = self.bump = 0
        self.done = self.won = False
        self.score = 0.0
        self.x, self.y = 200., 392.
        self.vx = self.vy = 0.
        self.heading, self.sheet = 0, 75
        self.wake = []
        self.gust = (0., 0.)
        self.prevailing = rng.randint(-8, 8)
        self.phase = rng.random() * 6.28
        side = rng.choice((-1, 1))
        self.gates = (
            (200 + rng.randint(-12, 12), 302, 27),
            (200 + side * rng.randint(47, 60), 212, 23),
            (200 - side * rng.randint(47, 60), 122, 23),
            (200 + rng.randint(-15, 15), 32, 24),
        )
        # A broken bank, a fork below the first line, then a narrow cut across the bay.
        banks = [(x + rng.randint(-10, 10), y + rng.randint(-9, 9), rng.randint(24, 39))
                 for x in (14, 386) for y in range(4, HEIGHT + 30, 69)]
        self.shoals = (
            (200 + rng.choice((-1, 1)) * rng.randint(65, 85), 347, 20),
            (200 + rng.randint(-12, 12), 347, 16),
            (200 - side * rng.randint(76, 95), 252, 23),
            (200 - side * 5, 257, 14),
            (200 - rng.randint(84, 96), 167, 19),
            (200 + rng.randint(84, 96), 167, 19),
            (200 - side * rng.randint(50, 63), 77, 17),
            (200 + side * rng.randint(92, 102), 82, 23),
            *banks,
        )

        # Crossing a line enters another reach. At least one following breeze;
        # the dial, not the line number, tells the helm which trim to use.
        pattern = rng.randint(1, 7)
        self.reaches = (0,) + tuple(180 if pattern & (1 << i) else 0 for i in range(3))

    @property
    def wind_from(self):
        return self.reaches[min(self.passed, 3)] + self.prevailing + 3 * sin(self.phase + self.tick / 37)

    @property
    def drive(self):
        # Steady speed polar in pixels/tick, including the cost of the wrong sheet angle.
        angle = abs(_signed(self.heading - self.wind_from))
        if angle <= 35:
            return 0.
        if angle < 50:
            speed = (angle - 35) / 6
        elif angle < 90:
            speed = 2.5 + (angle - 50) / 50
        else:
            speed = 3.3 - (angle - 90) / 75
        error = self.sheet - (angle / 2 - 5)
        return speed * 2 ** (-(error / 15) ** 2)

    def step(self, action: int):
        if self.done:
            raise RuntimeError('race ended')
        if not isinstance(action, (int, np.integer)) or not 0 <= action < len(ACTIONS):
            raise ValueError('unknown helm command')
        self.gust = _offset(*self.gust, self.wind_from + 180, 2)
        self.heading = (self.heading + (0, -10, 10, 0, 0, 0)[action]) % 360
        self.sheet = min(85, max(5, self.sheet + (0, 0, 0, -10, 10, 0)[action]))
        if action == 5:
            self.vx *= .35
            self.vy *= .35
        else:
            dx, dy = _offset(0, 0, self.heading, self.drive)
            self.vx = .75 * self.vx + .25 * dx
            self.vy = .75 * self.vy + .25 * dy

        x, y = self.x + self.vx, self.y + self.vy
        self.bump = max(0, self.bump - 1)
        if (not (3 <= x <= SEA - 4 and 3 <= y <= HEIGHT - 4)
                or any((x - a)**2 + (y - b)**2 < (r + 3)**2 for a, b, r in self.shoals)):
            self.vx = self.vy = 0.
            self.bump = 8
            x, y = self.x, self.y

        gx, gy, half = self.gates[self.passed]
        if (self.y < gy <= y) or (y <= gy < self.y):
            crossing = self.x + (gy - self.y) * (x - self.x) / (y - self.y)
            if abs(crossing - gx) <= half:
                self.passed += 1
        self.wake = (self.wake + [(self.x, self.y)])[-14:]
        self.x, self.y = x, y
        self.tick += 1
        self.won = self.passed == len(self.gates)
        self.done = self.won or self.tick == LIMIT
        if self.won:
            self.score = self.passed + (LIMIT - self.tick) / LIMIT
        else:
            gx, gy, half = self.gates[self.passed]
            distance = hypot(max(0, abs(x - gx) - half), y - gy)
            self.score = max(self.score, self.passed + .99 * max(0, 1 - distance / 90))

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown view')
        image = _background(self.shoals, style).copy()
        water = image[:, :SEA]
        if style:
            _gusts(water, self)
        for i, gate in enumerate(self.gates):
            _line_marks(water, *gate, i, self.passed, style)
        _yacht(water, self, style)
        _instruments(image[:, SEA:], self, style)
        return image


# Small pixel drafting tools. Drawing on a view clips at its edges.
_INK, _PAPER, _RED = (31, 58, 71), (252, 238, 198), (178, 49, 55)
_NIGHT, _FOAM, _GOLD = (13, 27, 47), (216, 255, 249), (255, 200, 71)


def _dot(im, x, y, r, color):
    x, y = round(x), round(y)
    h, w = im.shape[:2]
    if x + r < 0 or y + r < 0 or x - r >= w or y - r >= h:
        return
    top, left = max(0, y-r), max(0, x-r)
    region = im[top:y+r+1, left:x+r+1]
    j, i = np.ogrid[:region.shape[0], :region.shape[1]]
    region[(i+left-x)**2 + (j+top-y)**2 <= r*r] = color


def _line(im, a, b, color):
    x, y = a
    dx, dy = b[0] - x, b[1] - y
    n = max(1, round(max(abs(dx), abs(dy))))
    h, w = im.shape[:2]
    for i in range(n+1):
        u, v = round(x + i * dx / n), round(y + i * dy / n)
        if 0 <= u < w and 0 <= v < h:
            im[v, u] = color


def _triangle(im, a, b, c, color):
    for y in range(round(min(a[1], b[1], c[1])), round(max(a[1], b[1], c[1])) + 1):
        if not 0 <= y < im.shape[0]:
            continue
        xs = [x + (y-v)*(u-x)/(w-v) for (x, v), (u, w) in ((a,b), (b,c), (c,a))
              if v != w and min(v,w) <= y <= max(v,w)]
        if xs:
            im[y, max(0, round(min(xs))):max(0, round(max(xs))+1)] = color


def _arrow(im, x, y, bearing, length, color):
    tip = _offset(x, y, bearing, length)
    _line(im, (x,y), tip, color)
    _triangle(im, tip, _offset(*tip, bearing-152, 6), _offset(*tip, bearing+152, 6), color)


# Five 3-bit rows per letter, cut for instrument legends.
_TYPE = {
    'A':'25755', 'B':'65656', 'C':'34443', 'D':'65556', 'E':'74647', 'F':'74644',
    'G':'34553', 'H':'55755', 'I':'72227', 'J':'11152', 'K':'55655', 'L':'44447',
    'M':'57755', 'N':'57775', 'O':'25552', 'P':'65644', 'Q':'25573', 'R':'65655',
    'S':'34216', 'T':'72222', 'U':'55557', 'V':'55552', 'W':'55775', 'X':'55255',
    'Y':'55222', 'Z':'71247', '0':'75557', '1':'26227', '2':'71247', '3':'71217',
    '4':'55711', '5':'74617', '6':'64757', '7':'71122', '8':'75757', '9':'75713',
    ' ':'00000', '.':'00002', '-':'00700', '/':'11244',
}


def _text(im, x, y, label, color, scale=2):
    x -= (4 * len(label) - 1) * scale // 2
    for char in label:
        for row, bits in enumerate(_TYPE[char]):
            for i in range(3):
                if int(bits) & (4 >> i):
                    u, v = x + i*scale, y + row*scale
                    im[v:v+scale, u:u+scale] = color
        x += 4 * scale


@lru_cache(maxsize=4)
def _background(shoals, scene):
    im = np.empty((HEIGHT, WIDTH, 3), dtype=np.uint8)
    sea, panel = im[:, :SEA], im[:, SEA:]
    y, x = np.ogrid[:HEIGHT, :SEA]
    grain = ((x*37 + y*53 + x*y*17) % 31) - 15
    # Bathymetry is measured from the union of the actual shoal discs.
    depth = np.full((HEIGHT, SEA), 100.)
    for a, b, r in shoals:
        depth = np.minimum(depth, np.sqrt((x-a)**2 + (y-b)**2) - r)
    if not scene:
        sea[:] = (177, 211, 204)
        sea[depth < 33] = (192, 219, 210)
        sea[depth < 16] = (207, 226, 211)
        sea[depth < 6] = (233, 229, 191)
        for d in (6, 16, 33):
            sea[abs(depth - d) < .55] = (111, 163, 163)
        sea[::40, :] = (149, 192, 187)
        sea[:, ::40] = (149, 192, 187)
        sea[depth < 0] = (213, 180, 125)
        sea[(depth < 0) & ((x+y) % 6 == 0)] = (163, 126, 83)
        sea[abs(depth) < 1] = (121, 73, 53)
        for a, b, _ in shoals:
            for d in (-4, 4):
                _line(sea, (a-4,b-d), (a+4,b+d), _RED)
        for j in range(0, HEIGHT, 10):
            sea[j, :8 if j % 40 == 0 else 4] = _INK
        sea[:] = sea + (grain//5)[:, :, None]
        panel[:] = _PAPER
        panel[:, [1, 5, 146, 150]] = _INK
        for v in (35, 178, 277, 354, 395):
            panel[v, 6:146] = _INK
            panel[v+2, 6:146] = (185, 151, 107)
    else:
        ripple = np.sin(y*.96 + np.sin(.094*x + .16*y)*1.7 + np.sin(.03*x - .21*y))
        light = np.maximum(0, 1-depth/32)
        sea[:, :, 0] = 18 + ripple*5 + grain*.35
        sea[:, :, 1] = 68 + 58*light + ripple*7 + grain*.5 + y/21
        sea[:, :, 2] = 106 + 38*light + ripple*8 + grain*.45 + y/25
        sea[(depth < 6 + ripple*2) & (grain > 4)] = (127, 205, 212)
        sea[abs(depth - 1 - ripple) < 1.4] = _FOAM
        sea[depth < 0] = _NIGHT
        for a, b, r in shoals:
            # Fractured basalt crowns lit from the top left.
            for k in range(8):
                u, v = _offset(a, b, k*137 + a, r*.58 if k < 7 else 0)
                size = r*(.32 + (k % 3)*.04) if k < 7 else r*.55
                top = (u-size*.4, v-size)
                left, right = (u-size, v+1), (u+size, v+3)
                base = (u, v+size)
                _triangle(sea, top, left, base, (103, 119, 137))
                _triangle(sea, base, top, right, (49, 62, 85))
                _line(sea, top, left, (188, 168, 148))
        panel[:] = (46, 33, 39)
        panel[:] = panel + ((grain[:, :panel.shape[1]]//4)[:, :, None])
        for v in (5, 44, 183, 283, 356):
            panel[v:v+2] = (150, 97, 56)
            panel[v+2:v+4] = _NIGHT
            for u in (6,146):
                _dot(panel, u, v+4, 3, (180, 129, 71))
                _line(panel, (u-1,v+5), (u+1,v+3), _NIGHT)
    return im


def _gusts(im, g):
    for k in range(16):
        u = 10 + (k*113 + g.gust[0]) % 378
        v = (k*67 + g.gust[1]) % HEIGHT
        _arrow(im, u, v, g.wind_from + 180, 13, (96, 165, 186))
        _line(im, (u+3,v+3), _offset(u+3, v+3, g.wind_from, -5), (83, 141, 169))


def _line_marks(im, x, y, half, index, passed, scene):
    active = index == passed
    bright = _GOLD if scene else _RED
    color = bright if active else ((_FOAM if scene else _INK) if index > passed else (90, 151, 145))
    for u in range(x-half, x+half, 6):
        if index == 3:
            im[y-3:y+3, u:u+6] = _NIGHT if scene else _PAPER
            im[y-3:y, u:u+3] = color
            im[y:y+3, u+3:u+6] = color
        elif scene:
            _dot(im, u, y, 2 if active else 1, color)
        else:
            im[y-int(active):y+1, u:u+4] = color
    for u in (x-half, x+half):
        if scene:
            _line(im, (u-7,y+4), (u+8,y+4), (125, 195, 204))
            _dot(im, u, y, 6, _NIGHT)
            _dot(im, u, y-1, 4, color)
            im[y-1:y+1, u-4:u+5] = (178, 62, 44) if active else _NIGHT
            im[y-4:y-2, u-2:u] = _FOAM
            if active:
                _line(im, (u,y-4), (u,y-18), _NIGHT)
                _triangle(im, (u,y-19), (u+10,y-16), (u,y-12), _GOLD)
        else:
            for size, shade in ((7,color), (4,_PAPER)):
                _triangle(im, (u-size,y), (u,y-size), (u+size,y), shade)
                _triangle(im, (u-size,y), (u,y+size), (u+size,y), shade)
            if active:
                _dot(im, u, y, 2, _RED)
    if not scene:
        _text(im, x-half-13, y-5, str(index+1), color)


def _yacht(im, g, scene):
    x, y, h = g.x, g.y, g.heading
    if scene:
        for k, (u, v) in enumerate(reversed(g.wake)):
            if hypot(u-x, v-y) < 2:
                continue
            trail = degrees(atan2(x-u, v-y))
            for sign in (-1, 1):
                p = _offset(u, v, trail+90*sign, 3+k*.52)
                _line(im, p, _offset(*p, trail, -3), (174-7*k, 242-8*k, 242-5*k))
        nose, stern = _offset(x,y,h,14), _offset(x,y,h,-11)
        for sign in (-1, 1):
            beam = _offset(x, y, h+90*sign, 6)
            _triangle(im, nose, beam, stern, (175, 82, 45) if sign > 0 else (249, 153, 73))
            _line(im, nose, beam, _FOAM)
            _line(im, beam, stern, _NIGHT)
        tack = 1 if _signed(h-g.wind_from) >= 0 else -1
        boom = _offset(x, y, h+180-tack*g.sheet, 12)
        belly = _offset(x, y, h+tack*96, 8)
        _triangle(im, nose, boom, belly, _PAPER)
        _triangle(im, nose, (x,y), boom, _FOAM)
        _line(im, nose, belly, _GOLD)
        _line(im, (x,y), boom, _NIGHT)
        _dot(im, x, y, 2, _NIGHT)
        _arrow(im, x, y, g.wind_from+180, 10, (250, 75, 65))
    else:
        _dot(im, x, y, 10, _PAPER)
        for angle in range(0, 360, 30):
            _line(im, _offset(x,y,angle,11), _offset(x,y,angle,13), _INK)
        for sign in (-1, 1):
            _triangle(im, _offset(x,y,h,15), _offset(x,y,h+sign*145,12),
                      _offset(x,y,h,-4), _INK if sign > 0 else (26, 110, 132))
        speed = hypot(g.vx,g.vy)
        if speed > .2:
            _arrow(im, x, y, degrees(atan2(g.vx, -g.vy)), speed*11, _RED)
        _dot(im, x, y, 2, _GOLD)


def _instruments(p, g, scene):
    cx, cy = 76, 110
    ink, accent = (_FOAM, _GOLD) if scene else (_INK, _RED)
    speed = hypot(g.vx, g.vy)
    _text(p, cx, 17 if scene else 11, 'WIND LOOM', ink, 3)
    _dot(p, cx, cy, 56, (182, 127, 68) if scene else ink)
    _dot(p, cx, cy, 54, _NIGHT if scene else (239, 221, 181))
    # Chart compass is north-up; deck wind vane is relative to a fixed bow.
    bow = 0 if scene else g.heading
    wind = g.wind_from - (g.heading if scene else 0)
    for angle in range(-35, 35):
        _line(p, _offset(cx,cy,wind+angle,40), _offset(cx,cy,wind+angle,45),
              (195, 64, 51) if scene else (212, 128, 102))
    for angle in range(0, 360, 10):
        _line(p, _offset(cx,cy,angle,48 if angle%30 else 46), _offset(cx,cy,angle,52), ink)
    if not scene:
        for angle, label in enumerate('NESW'):
            u, v = _offset(cx,cy,angle*90,32)
            _text(p, round(u), round(v)-2, label, ink, 1)
    for sign in (-1, 1):
        _triangle(p, _offset(cx,cy,bow,27), _offset(cx,cy,bow+sign*147,17), (cx, cy),
                  ink if sign > 0 else (83, 149, 154))
    _arrow(p, cx, cy, wind, 45, accent)
    _dot(p, cx, cy, 3, accent)
    _text(p, cx, 169 if scene else 167, 'WIND FROM', accent)
    if scene:
        _text(p, cx, 195, f'BOW {g.heading:03}  SAIL {g.sheet}', ink)
        _line(p, (16,220), (136,220), (171,123,81))
        for n in range(9):
            _dot(p, 16+n*15, 220, 5 if n*10+5 == g.sheet else 2,
                 accent if n*10+5 == g.sheet else ink)
    else:
        _text(p, cx, 190, f'HDG {g.heading:03}  TRIM {g.sheet}', ink)
        for n in range(9):
            x = 16+n*15
            _line(p, (x,210), (x,218), ink)
        _line(p, (16,214), (136,214), ink)
        x = 16 + (g.sheet-5)//10*15
        _triangle(p, (x,214), (x-5,205), (x+5,205), accent)
    for i, (name, value) in enumerate((('DRIVE',g.drive), ('SPEED',speed))):
        y = (236 if scene else 230) + i*23
        _text(p, 34, y, name, ink)
        if scene:
            for n in range(11):
                u = 62 + n*7
                p[y:y+10,u:u+5] = accent if value > n*.3+.05 else (83,65,62)
        else:
            p[y+9,62:139] = ink
            p[y:y+8,62:62+round(value*23)] = accent if not i else ink
    _text(p, cx, 296, f'GATES  {g.passed}/4', ink)
    _text(p, cx, 320, f'TIME {LIMIT-g.tick:03}', accent, 3)
    state = ('FINISHED' if g.won else 'TIME UP' if g.done else 'AGROUND' if g.bump
             else 'IN IRONS' if abs(_signed(g.heading-g.wind_from)) <= 35
             else 'LUFFING' if g.drive < .5 else 'SAILING')
    _text(p, cx, 371, state, accent, 3)
    _text(p, cx, 403, 'BOW RELATIVE' if scene else 'NORTH UP', ink, 1)

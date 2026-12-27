"""Borrowed Rooms: first-person courier through a house of coupled bells."""
from random import Random

import numpy as np


TITLE = 'Borrowed Rooms'
ACTIONS = ('Forward', 'Turn left', 'Turn right', 'Backstep', 'Lift / rest', 'Pull bell')
STYLES = ('The drowned cloister', 'Etched folio')
HELP = ('Carry glass north to the lit W/C/E door. Rest on either bench to renew steps; '
        'overrun breaks it. Each bench shows the lit door. Pull there empty-handed: '
        'its bell swaps two doors (third stays). Leaving bench north with glass rings it again! '
        'Side loops avoid bells. Scout beyond the second bench for distances.')
LIMIT = 150
DIRECTIONS = ((0, 1), (1, 0), (0, -1), (-1, 0))
DOORS = 'WCE'


class Game:
    def __init__(self, seed: int):
        r = Random(seed)
        self.tick = 0
        self.won = self.done = False
        self.pos = self.cargo = (0, 0)  # None for cargo held
        self.facing = 0
        a, b = r.randint(4, 6), r.randint(4, 6)
        self.benches = ((0, 0), (0, a))
        self.gallery = a + b
        self.floor = {(0, y) for y in range(self.gallery + 1)}
        # Each cloister can have a west walk, east walk or both. The walks
        # join at the middle gallery, including off-axis through routes.
        for start, end in ((0, a), (a, self.gallery)):
            for sign in r.choice(((-1,), (1,), (-1, 1))):
                width = r.randint(2, 4)
                self.floor.update((sign * width, y) for y in range(start, end + 1))
                self.floor.update((sign * x, y) for x in range(width) for y in (start, end))
        span = r.randint(3, 4)
        self.floor.update((x, self.gallery) for x in range(-span, span + 1))
        lengths = [r.randint(2, 3), r.randint(2, 5), r.randint(2, 3)]
        far = r.choice((0, 2))
        lengths[far] = 4
        self.capacity = b + span + r.randint(3, 4)
        # Deep-water galleries: two spurs exceed the glass budget. The
        # only reachable lamp is two distinct transpositions from the start.
        deep = r.random() < .5
        if deep:
            target = r.randrange(3)
            self.capacity = b + span + 2
            lengths = [r.randint(3, 5), span + r.randint(3, 5), r.randint(3, 5)]
            lengths[target] = 2 if target != 1 else r.randint(3, span + 2)
        self.steps = self.capacity
        self.doors = tuple((x, self.gallery + length)
                           for x, length in zip((-span, 0, span), lengths))
        for x, end in self.doors:
            self.floor.update((x, y) for y in range(self.gallery + 1, end))
        # Store the one unaffected door per transposition. Never isolate the
        # longest spur from both bells when it exceeds a full charge.
        self.fixed = (r.randrange(3), r.randrange(3))
        if self.fixed == (far, far) and self.capacity < b + span + 4:
            self.fixed = (r.choice((1, 2 - far)), far)
        self.lit = self.initial = r.randrange(3)
        if deep:
            self.lit = self.initial = r.choice([i for i in range(3) if i != target])
            self.fixed = tuple(r.sample((self.initial, target), 2))
        self.tests = [None, None]
        self.message = 'LIFT GLASS OR TEST BELL'

    @property
    def score(self):
        if self.won:
            return 100
        if self.steps < 0:
            return 0
        _, y = self.pos if self.cargo is None else self.cargo
        return min(90, 5 * y + (5 if self.cargo is None else 0))

    def relative(self, turn):
        dx, dy = DIRECTIONS[(self.facing + turn) % 4]
        return self.pos[0] + dx, self.pos[1] + dy

    def _ring(self, index):
        if self.lit != self.fixed[index]:
            self.lit = 3 - self.lit - self.fixed[index]

    def step(self, action: int):
        if self.done:
            raise RuntimeError('game ended')
        if type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError('unknown action')
        self.tick += 1
        self.message = ''
        if action in (1, 2):
            self.facing = (self.facing + (1 if action == 2 else -1)) % 4
        elif action == 4:
            if self.pos == self.cargo:
                self.cargo = None
                self.message = 'GLASS IN HAND'
            elif self.cargo is not None:
                self.message = 'NO GLASS HERE'
            elif self.pos not in self.benches:
                self.message = 'REST ONLY AT BENCH'
            else:
                self.cargo = self.pos
                self.steps = self.capacity
                self.message = 'RESTED / STEPS RENEWED'
        elif action == 5:
            if self.cargo is None:
                self.message = 'HANDS FULL / REST FIRST'
            elif self.pos not in self.benches:
                self.message = 'NO BELL HERE'
            else:
                i = self.benches.index(self.pos)
                old = self.lit
                self._ring(i)
                self.tests[i] = (old, self.lit)
                self.message = 'BELL RANG'
        else:
            target = self.relative(0 if action == 0 else 2)
            if target not in self.floor and target != self.doors[self.lit]:
                self.message = 'DOOR SHUT' if target in self.doors else 'WALL'
            elif target in self.doors:
                if self.cargo is not None:
                    self.message = 'BRING GLASS HERE'
                else:
                    self.steps -= 1
                    self.won = self.steps >= 0
            else:
                if self.cargo is None:
                    self.steps -= 1
                    if self.pos in self.benches and target[1] > self.pos[1]:
                        self._ring(self.benches.index(self.pos))
                        self.message = 'BELL RANG'
                self.pos = target
        self.done = self.won or self.steps < 0 or self.tick >= LIMIT
        if self.done:
            self.message = 'DELIVERED' if self.won else ('GLASS BROKE' if self.steps < 0 else 'TIME UP')

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown style')
        frame = np.empty((330, 520, 3), dtype=np.uint8)
        _corridor(self, frame, style)
        _instruments(self, frame, style)
        return frame


# Split strokes intentionally leave generous counters at double size.
_FONT = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/-:>', (
    '25755', '65656', '34443', '65556', '74647', '74644', '34553', '55755',
    '72227', '11152', '55655', '44447', '57755', '57775', '25552', '65644',
    '25573', '65655', '34216', '72222', '55557', '55552', '55775', '55255',
    '55222', '71247', '75557', '26227', '71247', '71217', '55711', '74617',
    '64757', '71122', '75757', '75713', '11244', '00700', '02020', '42124')))


def _text(img, x, y, text, color, size=2):
    for ch in text:
        if ch != ' ':
            for j, row in enumerate(_FONT[ch]):
                for k in range(3):
                    if int(row) & (4 >> k):
                        i, h = x + k * size, y + j * size
                        img[h:h + size, i:i + size] = color
        x += size * 4


def _rays(g, lateral):
    """DDA from tile centres. Ray parameter is camera-space depth, not range."""
    fx, fy = DIRECTIONS[g.facing]
    dx, dy = fx + lateral * fy, fy - lateral * fx
    sx, sy = np.sign(dx).astype(int), np.sign(dy).astype(int)
    ix, iy = 1 / np.maximum(abs(dx), 1e-9), 1 / np.maximum(abs(dy), 1e-9)
    tx, ty = ix / 2, iy / 2
    x, y = np.full(dx.shape, g.pos[0]), np.full(dy.shape, g.pos[1])
    tiles = np.zeros((30, 16), dtype=int)
    for u, v in g.floor:
        tiles[v + 2, u + 8] = -1
    for i, (u, v) in enumerate(g.doors):
        tiles[v + 2, u + 8] = i + 1
    active = np.ones(dx.shape, dtype=bool)
    depth, side = np.zeros_like(dx), np.zeros_like(active)
    while active.any():
        cross = tx < ty
        depth[active] = np.minimum(tx, ty)[active]
        side[active] = cross[active]
        x += active * cross * sx
        y += active * ~cross * sy
        tx += cross * ix
        ty += ~cross * iy
        active = tiles[y + 2, x + 8] == -1
    u = np.where(side, depth * dy, depth * dx)
    return depth, (u + .5) % 1, side, tiles[y + 2, x + 8], x, y


def _corridor(g, img, ink):
    # A wider field of view and higher horizon in the copperplate.
    focus, horizon = (184, 133) if ink else (219, 151)
    screen = img[30:264]
    lateral = (np.arange(520) - 259.5) / focus
    depth, u, side, tile, wx, wy = _rays(g, lateral)
    row, col = np.ogrid[30:264, :520]
    h = row - horizon + .5
    v = h * depth / focus
    wall = abs(v) <= .5
    # Sample ceiling and floor by inverse perspective. Brass inlays point
    # across the actual north edges of benches, not the viewer's forward.
    z = focus * .5 / abs(h)
    fx, fy = DIRECTIONS[g.facing]
    x = g.pos[0] + z * (fx + lateral * fy)
    y = g.pos[1] + z * (fy - lateral * fx)
    rx, ry = abs(x - np.rint(x)), abs(y - np.rint(y))
    rim = np.maximum(rx, ry)
    seam = rim > .485
    bench = np.zeros_like(wall)
    band = np.zeros_like(wall)
    for _, by in g.benches:
        bench |= (abs(x) < .48) & (abs(y - by) < .48)
        band |= (abs(x) < .46) & (abs(y - by - .43) < .035)
    floor = h > 0
    center = abs(u - .5)
    lamp = (wx + 2 * wy) % 3 == 1
    hatch = (col + row * 2) % 9 < 2
    if ink:
        paper, black, seal = (249, 236, 201), (41, 39, 54), (175, 46, 35)
        screen[:] = paper
        screen[seam | ((abs(rx - ry) < .009) & floor)] = black
        screen[(rim > .39) & hatch | (~floor & (abs(rx + ry - .5) < .02))] = black
        screen[bench & floor & (abs(rx + ry - .34) < .035)] = seal
        screen[band & floor] = seal
        # Copperplate galleries: fluted pilasters and pointed lancets.
        screen[wall] = paper
        arch = np.maximum(center, center * .58 - v)
        shade = (side | (v > .23) | (arch > .37) | (depth > 4))
        screen[wall & shade & hatch] = black
        screen[wall & ((v > .33) | (arch > .46)) & ((col - row) % 6 < 2)] = black
        screen[wall & ((abs(arch - .43) < .009) | (center > .48) |
                       (abs(abs(v) - .31) < .009) | (abs(v) > .48))] = black
        screen[wall & lamp & (center + abs(v) < .14)] = seal
        screen[wall & lamp & (center + abs(v) < .088)] = paper
        screen[wall & lamp & (center + abs(v) < .046)] = black
        portal = (center < .42) & (v > center * .8 - .48)
        glow = paper
    else:
        black, glow, seal = (25, 25, 40), (142, 255, 222), (255, 191, 93)
        grid = np.where(floor, 1, .66) * (.5 + .6 / (1 + z))
        screen[:] = (grid * np.where(seam, .42, 1))[..., None] * [82, 104, 122]
        screen[(rim > .455) & ~seam & floor] = (95, 124, 130)
        screen[bench & floor & (abs(np.hypot(rx, ry) - .32) < .018)] = glow
        screen[band & floor] = seal
        course = (v + .5) * 5
        joint = (u * 2 + np.floor(course) / 2) % 1
        mortar = (course % 1 < .035) | (joint < .019)
        light = (1.26 - .35 * side) / (1 + .18 * depth) * (1 - .84 * abs(v))
        light *= .85 + .18 * ((np.floor(course) * 7 + np.floor(2 * u) + wx * wy) % 5) / 4
        light[mortar] *= .38
        light[course % 1 > .95] *= 1.22
        screen[wall] = light[wall, None] * [103, 124, 152]
        screen[wall & (abs(abs(v) - .38) < .018)] = (24, 66, 75)
        screen[wall & (abs(abs(v) - .36) < .005)] = (209, 158, 92)
        halo = np.maximum(0, 1 - np.hypot(center, v + .08) * 3.4) ** 2
        screen[wall & lamp] = np.minimum(255, screen[wall & lamp] +
                                         halo[wall & lamp, None] * [181, 89, 28])
        screen[wall & lamp & (center < .053) & (v > -.04) & (v < .15)] = black
        screen[wall & lamp & (center + abs(v + .09) * .6 < .063)] = seal
        screen[wall & lamp & (center + abs(v + .07) * .6 < .035)] = (255, 246, 178)
        portal = (center < .43) & (center ** 2 + np.minimum(v + .04, 0) ** 2 < .43 ** 2)
    # Exit planes terminate sight even when lit: a view out of the building.
    door = wall & (tile > 0)
    shut = door & portal & (tile != g.lit + 1)
    lit = door & portal & ~shut
    screen[door] = black
    screen[shut] = (105, 49, 54) if not ink else paper
    screen[shut & ((abs(v - u + .5) < .045) | (abs(v + u - .5) < .045))] = seal
    screen[shut & (center < .09) & (abs(v) < .09)] = black
    screen[lit] = glow
    if ink:
        screen[lit & (abs(v) + center < .29)] = seal
        screen[lit & (abs(v) + center < .17)] = paper
        screen[lit & (v > .25) & hatch] = black
    else:
        screen[lit & (v > .08 + np.cos(u * 20) * .08)] = (45, 144, 156)
        screen[lit & (v > .19 + np.sin(u * 15) * .08)] = (37, 70, 97)
        screen[lit & (center ** 2 + (v + .14) ** 2 < .013)] = (255, 249, 193)
    # Suspended bell markers and a staged flask, clipped per ray against
    # actual masonry. No compass markers drawn through walls.
    for bx, by in g.benches:
        dx, dy = bx - g.pos[0], by - g.pos[1]
        d = dx * fx + dy * fy
        if d <= 0:
            continue
        s = abs(lateral * d - (dx * fy - dy * fx))
        t = h * d / focus
        visible = d < depth
        metal = seal if not ink else black
        screen[visible & (s < .013) & (t < -.31) & (t >= -.5)] = metal
        screen[visible & (s < .12) & (abs(t + .24) + s * (.7 if ink else .3) < .12)] = metal
        screen[visible & (s < .09) & (abs(t + .24) < .032)] = glow
        if g.cargo == (bx, by):
            bottle = s + abs(t - .24) * .7 < .15 if ink else s ** 2 + (t - .24) ** 2 < .023
            screen[visible & (bottle | ((s < .055) & (abs(t - .09) < .065)))] = seal
            screen[visible & (s < .03) & (abs(t - .22) < .07)] = glow


def _instruments(g, img, ink):
    dark, paper, red = (42, 34, 43), (249, 236, 201), (164, 44, 38)
    bg, fg, key = (paper, dark, red) if ink else ((17, 26, 41), (236, 232, 202), (255, 194, 98))
    accent = dark if ink else (121, 240, 211)
    img[:30] = img[264:] = bg
    img[28:30] = img[264:266] = key
    if ink:
        img[2:26, 7:102] = dark
        img[269:327, 362:364] = dark
        img[284:286, 8:354] = dark
    heading = ('NORTH', 'EAST', 'SOUTH', 'WEST')[g.facing]
    _text(img, 19, 7, heading, paper if ink else accent, 3)
    _text(img, 121, 10, 'GLASS TO LIT DOOR', fg)
    _text(img, 408, 8, f'TIME {LIMIT - g.tick}', key, 3)
    # Left/right contacts are immediate peripheral openings only.
    for turn, left in ((-1, 7), (1, 476)):
        if g.relative(turn) in g.floor or g.relative(turn) == g.doors[g.lit]:
            img[143:165, left:left + 37] = bg
            _text(img, left + 3, 149, 'LEFT' if turn < 0 else 'RT', key)
    ahead = g.relative(0)
    if ahead in g.doors:
        i = g.doors.index(ahead)
        contact = DOORS[i] + (' LIT' if g.lit == i else ' SHUT')
    elif ahead in g.benches:
        contact = 'BENCH'
    else:
        contact = 'CLEAR' if ahead in g.floor else 'WALL'
    _text(img, 274, 10, 'FRONT ' + contact, fg)
    spurs = [x for x, _ in g.doors]
    if g.pos in g.benches:
        i = g.benches.index(g.pos)
        mark = f'BENCH {i + 1} / LIT {DOORS[g.lit]}'
        if g.tests[i] is not None:
            old, new = g.tests[i]
            mark += ' / LAST PULL ' + DOORS[old] + '>' + DOORS[new]
    elif g.pos[1] >= g.gallery and g.pos[0] in spurs:
        i = spurs.index(g.pos[0])
        mark = DOORS[i] + ' SPUR / NORTH TO DOOR'
    else:
        mark = 'NORTH HALL' if g.pos[1] == g.gallery else 'CLOISTER'
    _text(img, 12, 271, mark, key)
    _text(img, 12, 293, g.message or 'FIND THE LIT DOOR', accent if not g.done else key, 3)
    held = g.cargo is None
    state = 'HELD' if held else ('HERE' if g.cargo == g.pos else f'BENCH {g.benches.index(g.cargo) + 1}')
    _text(img, 373, 274, 'GLASS ' + state, fg)
    _text(img, 373, 293, 'STEPS ' + str(max(0, g.steps)), key, 3)
    for j in range(g.capacity):
        p = 374 + 9 * j
        img[315:322, p:p + (4 if ink else 7)] = accent if j < g.steps else (145, 122, 112)
    if held or g.cargo == g.pos:
        yy, xx = np.ogrid[-59:1, -30:31]
        part = img[204:264, 444:505]
        body = abs(xx) + abs(yy + 19) if ink else np.hypot(xx, yy + 19)
        part[(body < 23) | ((abs(xx) < 9) & (yy > -52))] = fg
        part[(body < 19) | ((abs(xx) < 6) & (yy > -50))] = bg
        part[(body < 16) & (yy > -23)] = key
        part[(abs(xx) < 10) & (abs(yy + 50) < 4)] = key
        if held:
            part[(xx > 8) & (yy > -16) & ((yy + 16) % 6 < 4)] = fg

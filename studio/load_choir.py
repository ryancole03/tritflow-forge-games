"""Load Choir: a crossing on a coupled, fatigue-limited spring deck."""

from random import Random

import numpy as np

TITLE = 'Load Choir'
STYLES = ('Folded Gorge', 'Vector Yard')
ACTIONS = ('Haul', *(f'Prop {i} +/-' for i in range(1, 9)), 'Turn at 1',
           *(f'Renew {i}' for i in range(5, 9)), 'Wait')
HELP = ('Haul both axles right. At 1 haul high or turn low. Props at 1/4 block turns there. '
        'Toggle props on + sockets; X is bare rock. Renew one low joint to 20. '
        'Every key loads the deck, even work! Zero life breaks it. '
        'Watch next wear and recurring shocks to front F or rear R. Build before moving; reclaim behind you.')
LIMIT = 15

HIGH = (0, 1, 2, 3, 4, 9)
LOW = (0, 1, 5, 6, 7, 8, 4, 9)
EDGES = [(a, b, 1.0) for a, b in zip(HIGH, HIGH[1:])] + [
    (a, b, 0.5) for a, b in zip(LOW[1:-2], LOW[2:-1])]


def stiffness(props):
    # Unit vertical displacement: local anchor reaction plus shear to each
    # neighbour. Docks 0 and 9 are clamped (identity rows, no applied force).
    matrix = np.diag([1., 4., 2., 2., 4., 2., 2., 2., 2., 1.])
    for a, b, k in EDGES:
        if a:
            matrix[a, a] += k
        if b != 9:
            matrix[b, b] += k
        if a and b != 9:
            matrix[a, b] = matrix[b, a] = -k
    for i in props:
        matrix[i, i] += 16
    return matrix


def wear(sag):
    return np.maximum(0, np.floor(sag * 2 + .5).astype(int) - 3)


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        self.tick = self.front = self.rear = self.score = 0
        self.done = self.won = False
        self.props = set()
        self.panels = 1
        self.sag = np.zeros(10)
        self.life = np.array([0] + [rng.randint(4, 18) for _ in range(8)] + [0])
        self.life[1] = rng.randint(8, 13)
        self.life[4] = rng.randint(8, 13)
        self.sockets = {1, 4} | {i for i in (2, 3) if rng.random() < .55}
        self.phase = rng.randrange(3)
        self.push = rng.choice(('F', 'R'))
        self.balance = rng.randint(10, 14)
        if rng.randrange(4):
            fresh, *old = rng.sample(range(5, 9), 4)
            self.life[fresh] = 20
            self.sockets.update(old[:2])
            self.sockets.update(i for i in (fresh, old[2]) if rng.getrandbits(1))
        else:
            # A scour at the far end and a nose-heavy wagon. The lighter
            # trailing wheel can ride a dismantled prop site during repairs.
            self.push, self.balance = 'F', rng.randint(13, 14)
            self.life[5] = rng.randint(11, 13)
            self.life[6:9] = [rng.randint(3, 13) for _ in range(3)]
            self.sockets.update((5, 6, rng.choice((7, 8))))
        self.message = 'CROSS TO THE FLAG'

    def force(self, tick, rear, front):
        force = np.zeros(10)
        force[front] += self.balance
        force[rear] += 24 - self.balance
        if (tick + self.phase) % 3 == 0:
            force[front if self.push == 'F' else rear] += 6
        force[0] = force[9] = 0
        return force

    def _move(self, action):
        if action == 9:
            if self.front != 1:
                return self.front, 'TURN ONLY AT 1'
            if 1 in self.props:
                return 1, 'PROP 1 BLOCKS TURN'
            return 5, 'LOW ROUTE'
        if self.front == 8 and 4 in self.props:
            return 8, 'PROP 4 BLOCKS TURN'
        route = LOW if self.front >= 5 else HIGH
        return route[route.index(self.front) + 1], 'HAUL'

    def _work(self, action):
        if action == 14:
            return 'HELD'
        if action >= 10:
            i = action - 5
            if not self.panels:
                return 'NO PANEL'
            if self.life[i] == 20:
                return 'ALREADY FRESH'
            self.panels -= 1
            self.life[i] = 20
            return f'RENEWED {i}'
        if action not in self.sockets:
            return 'NO SOCKET'
        if action in self.props:
            self.props.remove(action)
            return f'RECLAIMED {action}'
        if len(self.props) == 2:
            return 'RECLAIM FIRST'
        self.props.add(action)
        return f'PROPPED {action}'

    def step(self, action: int):
        if self.done:
            raise RuntimeError('crossing ended')
        if type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError('invalid command')
        if action in (0, 9):
            dest, self.message = self._move(action)
            if dest != self.front:
                self.rear, self.front = self.front, dest
        else:
            self.message = self._work(action)
        load = self.force(self.tick, self.rear, self.front)
        self.sag = np.linalg.solve(stiffness(self.props), load)
        self.life = np.maximum(0, self.life - wear(self.sag))
        self.tick += 1
        self.score = (0, 1, 3, 5, 6, 2, 3, 4, 5, 6)[self.front]
        if not self.life[1:9].all():
            self.message = f'BROKEN {self.life[1:9].argmin() + 1}'
            self.done = True
        elif self.front == 9:
            self.won = self.done = True
            self.score = 7
            self.message = 'DELIVERED'
        elif self.tick >= LIMIT:
            self.message = 'OUT OF TIME'
            self.done = True

    def _forecast(self, action):
        dest, msg = self._move(action)
        blocked = dest == self.front
        rear = self.rear if blocked else self.front
        cost = wear(np.linalg.solve(stiffness(self.props), self.force(self.tick, rear, dest)))
        losses = ' '.join(f'{i}-{cost[i]}' for i in range(1, 9) if cost[i])
        return ('BLOCK ' if blocked else '') + (losses or 'CLEAR')

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('invalid style')
        p = _Art(style)
        p.scene(self)
        p.instruments(self)
        return p.rgb


# Five rows of three cut-out squares per glyph.
_TYPE = dict(zip('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ+-=:/!', (
    '75557', '26227', '71747', '71717', '55711', '74717', '74757', '71122', '75757', '75717',
    '25755', '65656', '34443', '65556', '74647', '74644', '34553', '55755', '72227', '11152',
    '55655', '44447', '57755', '57775', '25552', '65644', '25573', '65655', '74717', '72222',
    '55557', '55552', '55775', '55255', '55222', '71247', '02720', '00700', '07070', '02020',
    '11244', '22202')))
_PAPER = ((30, 101), (110, 101), (211, 101), (317, 101), (418, 101),
          (133, 204), (220, 204), (308, 204), (395, 204), (498, 101))
_WIRE = ((31, 82), (129, 95), (239, 110), (349, 125), (446, 138),
         (60, 176), (162, 190), (264, 204), (366, 218), (504, 146))


class _Art:
    def __init__(self, wire):
        self.wire = wire
        self.rgb = np.empty((336, 528, 3), dtype=np.uint8)
        self.ink = (8, 22, 40) if wire else (51, 34, 55)
        self.pale = (195, 245, 255) if wire else (255, 242, 202)
        self.accent = (100, 255, 187) if wire else (255, 196, 76)
        self.red = (255, 107, 120) if wire else (208, 49, 55)
        self.steel = (70, 159, 204) if wire else (148, 66, 57)
        self.rgb[:] = self.ink

    def box(self, x, y, w, h, color):
        self.rgb[max(0, y):max(0, y+h), max(0, x):max(0, x+w)] = color

    def line(self, a, b, color, radius=0):
        x, y = a
        u, v = b
        n = max(abs(x-u), abs(y-v)) + 1
        xs = np.linspace(x, u, n).round().astype(int)
        ys = np.linspace(y, v, n).round().astype(int)
        for j in range(-radius, radius+1):
            for i in range(-radius, radius+1):
                self.rgb[ys+j, xs+i] = color

    def disc(self, x, y, r, color):
        yy, xx = np.ogrid[-r:r+1, -r:r+1]
        self.rgb[y-r:y+r+1, x-r:x+r+1][xx*xx + yy*yy <= r*r] = color

    def text(self, x, y, s, color, size=2):
        for c in s:
            for j, row in enumerate(_TYPE.get(c, '')):
                for k in range(3):
                    if int(row) & (4 >> k):
                        self.box(x + k*size, y + j*size, size, size, color)
            x += size*4

    def gorge(self):
        self.box(0, 35, 528, 239, (254, 206, 154))
        self.disc(372, 81, 39, self.pale)
        for x, y in ((47, 64), (294, 54), (423, 71)):
            self.box(x-29, y, 64, 3, self.pale)
            self.box(x-12, y-4, 26, 4, self.pale)
        for color, ridge in (
            ((228, 147, 110), [123, 84, 153, 78, 136, 106, 136, 146, 92, 132, 95]),
            ((181, 101, 99), [116, 150, 108, 176, 122, 154, 161, 129, 166, 136, 125]),
            ((104, 70, 96), [127, 135, 174, 166, 199, 190, 174, 214, 140, 166, 142]),
            ((62, 54, 86), [148, 184, 188, 231, 209, 246, 234, 205, 187, 180, 156])):
            contour = np.interp(np.arange(528), np.linspace(0, 527, len(ridge)), ridge)
            self.rgb[np.arange(336)[:, None] >= contour] = color
        for x in (17, 48, 74, 459, 485, 516):
            y = 157 + (x*13 % 31)
            self.box(x-2, y-8, 4, 76, self.ink)
            for t in range(36):
                w = (t % 12) + t//5
                self.box(x-w, y-24+t, 2*w+1, 1, self.ink)
        for x in (0, 467):
            self.box(x, 101, 61, 173, self.ink)
            self.box(x, 101, 61, 8, self.steel)
            for i in range(4):
                self.box(x+7+i*12, 113, 6, 10+11*(i%3), (87, 53, 73))
        for x in range(80, 446, 31):
            self.box(x, 251 + x % 17, 25, 2, (153, 119, 142))

    def yard(self):
        for x in range(-510, 528, 34):
            a, b = max(x, 0), min(527, x+510)
            self.line((a, 273-(a-x)*7//15), (b, 273-(b-x)*7//15), (21, 57, 83))
        for y in range(-30, 274, 19):
            a, b = max(0, (35-y)*7), min(527, (273-y)*7)
            self.line((a, y+a//7), (b, y+b//7), (19, 50, 73))
        for i in (0, 9):
            x, y = _WIRE[i]
            for dx in (-20, 0, 20):
                self.line((x+dx, y), (x+dx, y+67), self.steel)
            for h in range(0, 68, 16):
                self.line((x-20, y+h-3), (x+20, y+h+3), self.steel)

    def span(self, a, b, rigid):
        x, y = a
        u, v = b
        if self.wire:
            for dx, dy in ((0, 0), (-12, 9), (-12, 18)):
                self.line((x+dx, y+dy), (u+dx, v+dy), self.pale if not dy else self.steel)
            for t in range(0, 11, 2 if rigid else 1):
                i, j = x+(u-x)*t//10, y+(v-y)*t//10
                self.line((i, j), (i-12, j+9), self.steel)
        else:
            self.line((x, y+7), (u, v+7), self.ink, 2)
            self.line(a, b, self.steel, 2)
            self.line((x, y-3), (u, v-3), self.pale)
            for t in range(1, 12):
                i, j = x+(u-x)*t//12, y+(v-y)*t//12
                if rigid:
                    self.line((i, j), (i+4, j+7), self.ink)
                else:
                    self.box(i-2, j-2, 5, 6, (236, 153, 86))

    def joint(self, g, i, x, y):
        life = g.life[i]
        hue = self.red if life <= 5 or g.sag[i] >= 5 else self.accent
        socket = '=' if i in g.props else '+' if i in g.sockets else 'X'
        if self.wire:
            self.disc(x, y, 11, hue)
            self.disc(x, y, 9, self.ink)
            self.text(x-3, y-5, str(i), hue)
            self.box(x-23, y+13, 48, 21, self.ink)
            self.text(x-19, y+16, f'{life:02} {socket}', self.pale)
            self.box(x-19, y+29, 36, 2, self.steel)
            self.box(x-19, y+29, min(36, int(g.sag[i]*4)), 2, hue)
        else:
            self.disc(x, y, 6, self.ink)
            self.disc(x, y, 3, hue)
            self.box(x-27, y+9, 54, 28, self.ink)
            self.box(x-25, y+11, 50, 24, self.pale)
            self.box(x-25, y+11, 17, 24, hue)
            self.text(x-21, y+15, str(i), self.ink, 3)
            self.text(x-5, y+15, f'{life:02}{socket}', self.ink)
            for j in range(7):
                self.box(x-5+4*j, y+28, 3, 4, self.steel if j < g.sag[i] else (204, 173, 142))

    def wagon(self, x, y, front):
        color = self.accent if front else self.pale
        if self.wire:
            for h in (0, 15):
                for d in (-1, 1):
                    self.line((x, y-15-h), (x+13*d, y-21-h), color)
                    self.line((x+13*d, y-21-h), (x, y-27-h), color)
                    self.line((x+13*d, y-21), (x+13*d, y-36), color)
            self.box(x-5, y-35, 10, 14, self.ink)
        else:
            self.disc(x, y-9, 7, self.ink)
            self.disc(x, y-9, 3, self.pale)
            self.box(x-17, y-17, 34, 5, self.ink)
            self.disc(x, y-28, 12, self.ink)
            self.box(x-14, y-27, 28, 10, self.ink)
            self.box(x-11, y-27, 22, 8, color)
            self.disc(x, y-28, 9, color)
            self.box(x-6, y-35, 12, 14, color)
        self.text(x-3, y-33, 'F' if front else 'R', color if self.wire else self.ink)

    def scene(self, g):
        self.yard() if self.wire else self.gorge()
        base = _WIRE if self.wire else _PAPER
        pts = [(x, y+round(1.8*g.sag[i])) for i, (x, y) in enumerate(base)]
        for i in sorted(g.props):
            x, y = pts[i]
            for d in (-1, 1):
                self.line((x, y), (x+26*d, y+45), self.accent, 1)
                self.box(x+26*d-7, y+45, 15, 3, self.accent)
        for a, b, k in EDGES:
            self.span(pts[a], pts[b], k == 1)
        x, y = pts[9]
        self.box(x+17, y-48, 2, 48, self.ink if not self.wire else self.pale)
        for j in range(15):
            self.box(x+16-abs(j-7)*2, y-48+j, 3+abs(j-7)*2, 1, self.red)
        x, y = pts[g.front]
        if g.rear != g.front:
            u, v = pts[g.rear]
            self.line((x, y-16), (u, v-16), self.accent, 1)
            self.wagon(u, v, False)
        for i in range(1, 9):
            self.joint(g, i, *pts[i])
        self.wagon(x, y, True)

    def instruments(self, g):
        self.box(0, 0, 528, 35, self.ink)
        self.box(0, 274, 528, 62, self.ink)
        self.box(0, 32, 528, 2, self.accent)
        self.box(0, 274, 528, 2, self.accent)
        self.text(10, 11, f'PROPS {2-len(g.props)}  PANEL {g.panels}  F{g.balance} R{24-g.balance}', self.pale)
        due = -(g.tick+g.phase) % 3
        when = f'IN {due+1}' if due else 'NEXT'
        self.text(248, 11, f'SHOCK {g.push}+6 {when}', self.accent if due else (255, 120, 103))
        self.text(442, 11, f'LEFT {LIMIT-g.tick:02}', self.pale)
        self.text(10, 283, 'ID  LIFE  + SOCKET  = PROP  X BARE    GAUGE / SAG    RED: RISK', self.pale)
        if not g.done:
            self.text(10, 302, 'WEAR 0: ' + g._forecast(0), self.accent)
            if g.front == 1:
                self.text(270, 302, '9: ' + g._forecast(9), self.accent)
        self.text(10, 320 if not g.done else 307, g.message, self.pale, 2 if not g.done else 3)

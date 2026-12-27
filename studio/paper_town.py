"""Paper Town: design a street grid without smoking out the residents."""

import random

import numpy as np

TITLE = 'Paper Town'
ACTIONS = ('West', 'East', 'North', 'South', 'Road', 'Home', 'Stack', 'Solar', 'Refund')
STYLES = ('Folded coast', 'Power grid')
HELP = ('Fill 6 homes including both stars. Extend roads from Hall. Homes and plants '
        'must touch the live road or Hall. Each plant powers 3 homes. Stacks foul all '
        '8 neighbours. Refund to rebuild.')
LIMIT = 96
HALL = 12
LOTS = set(range(25))
COST = {'Road': 1, 'Home': 0, 'Stack': 2, 'Solar': 4}
MOVES = ((-1, 0), (1, 0), (0, -1), (0, 1))


def move(i, direction):
    dx, dy = MOVES[direction]
    x, y = i % 5 + dx, i // 5 + dy
    return 5*y+x if 0 <= x < 5 and 0 <= y < 5 else i


NEAR = [{move(i, d) for d in range(4)} - {i} for i in range(25)]
SMOG = [{j for j in LOTS if max(abs(i%5-j%5), abs(i//5-j//5)) == 1} for i in range(25)]


def frontage(roads):
    return set().union(*(NEAR[i] for i in roads)) - roads


def island(rng):
    # Reserve a possible subdivision, then flood four unused lots. Discard the plan.
    for _ in range(32):
        roads = {HALL}
        for _ in range(rng.randint(3, 5)):
            roads.add(rng.choice(sorted(frontage(roads))))
        lots = frontage(roads)
        order = sorted(lots)
        rng.shuffle(order)
        for a in order:
            for b in order:
                if a == b:
                    continue
                clean = lots - {a, b} - SMOG[a]
                if len(roads) > 4:  # No money for solar.
                    clean -= SMOG[b]
                if len(clean) >= 6:
                    homes = rng.sample(sorted(clean), 6)
                    spare = LOTS - roads - {a, b} - set(homes)
                    return set(homes[:2]), set(rng.sample(sorted(spare), 4))
    # Straight boulevard 10..14 with stacks at 5 and 6.
    return {8, 17}, {0, 1, 21, 24}


class Game:
    def __init__(self, seed: int):
        self.stars, self.water = island(random.Random(seed))
        self.buildings = {HALL: 'Hall'}
        self.cursor = HALL
        self.tick = 0
        self.notice = 'EXTEND THE HALL ROAD'
        self._survey()

    def _survey(self):
        self.coins = 9 - sum(COST.get(k, 0) for k in self.buildings.values())
        self.roads = {HALL}
        while extra := {i for i in frontage(self.roads) if self.buildings.get(i) == 'Road'}:
            self.roads |= extra
        self.served = frontage(self.roads) - self.water
        self.smoke = set()
        self.power = 0
        for i in self.served:
            k = self.buildings.get(i)
            if k in ('Stack', 'Solar'):
                self.power += 3
            if k == 'Stack':
                self.smoke |= SMOG[i]
        homes = sorted((i for i in self.served - self.smoke if self.buildings.get(i) == 'Home'),
                       key=lambda i: (i not in self.stars, i))
        self.live = set(homes[:self.power])
        self.promises = len(self.live & self.stars)
        self.score = len(self.live) + self.promises
        self.won = len(self.live) >= 6 and self.promises == 2
        self.done = self.won or self.tick >= LIMIT

    def step(self, action: int):
        if self.done or type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError('invalid command or finished town')
        self.tick += 1
        i, k = self.cursor, ACTIONS[action]
        self.notice = ''
        if action < 4:
            self.cursor = move(i, action)
            if self.cursor == i:
                self.notice = 'ISLAND EDGE'
        elif i == HALL or i in self.water:
            self.notice = 'PROTECTED'
        elif k == 'Refund':
            self.notice = 'REFUNDED' if self.buildings.pop(i, None) else 'NOTHING HERE'
        elif i in self.buildings:
            self.notice = 'REFUND FIRST'
        elif i in self.stars and k != 'Home':
            self.notice = 'STAR NEEDS HOME'
        elif self.coins < COST[k]:
            self.notice = 'NEED MORE COINS'
        else:
            self.buildings[i] = k
        self._survey()

    def detail(self):
        i = self.cursor
        k = self.buildings.get(i, 'Lot')
        if i in self.water:
            return 'WATER'
        if i in self.roads:
            return k + ' LIVE'
        if i not in self.served:
            return k + ' NO ROAD'
        if k == 'Home':
            return 'HOME ' + ('SMOG' if i in self.smoke else 'LIVE' if i in self.live else 'NO POWER')
        if k == 'Lot':
            return 'LOT ' + ('SMOG' if i in self.smoke else 'ON ROAD')
        return k + ' LIVE'

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown style')
        return paint(self, style)


# Five rows of four ink bits, top first.
FONT = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/+:-', (
    '699f9','e9e9e','78887','e999e','f8e8f','f8e88','78997','99f99','72227',
    '11196','9acA9','8888f','9ff99','9db99','69996','e9e88','699b7','e9ea9',
    '7861e','f2222','99996','99962','99ff9','99699','99622','f124f',
    '69996','26227','e168f','e161e','99f11','f8e1e','68e96','f1244','69696','69716',
    '11248','02720','02020','00f00')))
INK, MILK, GOLD = (28, 44, 61), (255, 249, 220), (255, 201, 55)
MINT, RED = (66, 223, 182), (236, 86, 72)


def paint(g, grid):
    a = np.empty((288, 456, 3), np.uint8)
    a[:] = (14, 28, 47) if grid else (142, 207, 213)

    def box(x, y, w, h, c):
        a[y:y+h, x:x+w] = c

    def text(x, y, s, c=MILK, scale=2):
        for ch in s.upper():
            for row, bits in enumerate(FONT.get(ch, '')):
                for col in range(4):
                    if int(bits, 16) & (8 >> col):
                        box(x+scale*col, y+scale*row, scale, scale, c)
            x += 5*scale

    def line(x, y, dx, dy, c, r=0):
        n = max(abs(dx), abs(dy), 1)
        for t in range(n+1):
            box(x+round(dx*t/n)-r, y+round(dy*t/n)-r, 2*r+1, 2*r+1, c)

    def diamond(x, y, w, h, c):
        for j in range(-h, h+1):
            span = w - round(w*abs(j)/h)
            box(x-span, y+j, 2*span+1, 1, c)

    def pos(i):
        u, v = i%5, i//5
        return (47+56*u, 56+42*v) if grid else (161+30*(u-v), 62+19*(u+v))

    if grid:
        a[32:242:7, 11:313:7] = (57, 84, 111)
    else:
        for y in range(40, 241, 16):
            for x in range(8+y%37, 296, 59):
                box(x, y, 11, 1, MILK)
                box(x+9, y-2, 6, 1, MILK)

    for i in range(25):
        x, y = pos(i)
        if grid:
            if i == g.cursor:
                box(x-25, y-19, 51, 39, GOLD)
            box(x-23, y-17, 47, 35, (34, 61, 85))
            box(x-21, y-15, 43, 31, INK)
        else:
            diamond(x, y+6, 30, 19, (67, 119, 128))
            diamond(x, y+3, 30, 19, (202, 161, 97))
            diamond(x, y, 30, 19, INK if i == g.cursor else (117, 157, 130))
            diamond(x, y, 28, 17, GOLD if i == g.cursor else (235, 230, 177))
            land = (170, 210, 135) if i%2 else (187, 222, 146)
            diamond(x, y, 23 if i == g.cursor else 26, 14 if i == g.cursor else 16, land)
        if i in g.water:
            if not grid:
                diamond(x, y, 22, 14, (50, 151, 192))
            for j in (-5, 0, 5):
                box(x-9+j//2, y+j, 17, 2, (111, 203, 250) if grid else MILK)
        elif i in g.smoke:
            for t in range(-12, 13, 6):
                line(x+t-3, y+5, 6, -10, RED, 1)
        elif not g.buildings.get(i):
            c = MINT if grid else (47, 120, 97)
            if i in g.served:
                box(x-4, y-1, 9, 3, c)
                box(x-1, y-4, 3, 9, c)
            else:
                box(x-1, y-1, 3, 3, (93, 138, 141))

    for i, kind in g.buildings.items():
        if kind not in ('Road', 'Hall'):
            continue
        x, y = pos(i)
        c = (MINT if grid else INK) if i in g.roads else (133, 130, 137)
        box(x-6, y-6, 13, 13, c)
        for j in NEAR[i] & g.buildings.keys():
            u, v = pos(j)
            line(x, y, u-x, v-y, c, 2 if grid else 3)
            if not grid:
                line(x, y, u-x, v-y, MILK)

    for i in sorted(LOTS, key=lambda i: pos(i)[1]):
        x, y = pos(i)
        k = g.buildings.get(i)
        active = i in g.live if k == 'Home' else i in g.served or i in g.roads
        if k and k != 'Road':
            if grid:
                c = MINT if active else RED
                if k == 'Home':
                    diamond(x, y, 16, 14, c)
                else:
                    box(x-13, y-12, 27, 25, GOLD if k == 'Hall' else c)
                text(x-4, y-5, {'Hall':'C', 'Home':'H', 'Stack':'F', 'Solar':'S'}[k], INK)
            elif k in ('Home', 'Hall'):
                box(x-11, y-9, 23, 17, INK)
                box(x-10, y-8, 13, 15, MILK)
                box(x+3, y-8, 8, 15, (224, 171, 130))
                box(x-7, y, 5, 8, INK)
                box(x+5, y-3, 4, 5, GOLD if active else INK)
                diamond(x, y-9, 15, 9, INK)
                roof = (49, 94, 170) if k == 'Hall' else (19, 136, 108) if active else RED
                diamond(x, y-10, 13, 7, roof)
                if k == 'Hall':
                    box(x, y-26, 2, 13, INK)
                    box(x+2, y-26, 9, 5, RED)
            elif k == 'Stack':
                for j in (-8, 2):
                    box(x+j, y-17, 7, 21, INK)
                    box(x+j, y-13, 7, 4, RED)
                    if active:
                        diamond(x+j+5, y-21, 6, 3, (110, 100, 111))
                box(x-11, y-3, 23, 10, (163, 83, 61))
                box(x-9, y, 18, 3, GOLD if active else INK)
            else:
                box(x-2, y, 5, 9, INK)
                box(x-12, y-13, 25, 16, INK)
                for j in range(3):
                    for t in range(2):
                        box(x-10+7*j, y-11+7*t, 6, 5, (80, 188, 251) if active else RED)
        if i in g.stars:
            u = x+14
            box(u-6, y-6, 13, 13, INK)
            for j, row in enumerate(('00100','11111','01110','01010','10001')):
                for t, bit in enumerate(row):
                    if bit == '1':
                        box(u-5+2*t, y-5+2*j, 2, 2, GOLD)

    box(0, 0, 456, 29, INK)
    text(10, 10, f'HOMES {len(g.live)}/6', MINT)
    text(120, 10, f'STARS {g.promises}/2', GOLD)
    text(230, 10, f'POWER {g.power}')
    text(352, 10, f'COINS {g.coins}', GOLD)
    box(321, 37, 127, 201, INK)
    text(335, 48, 'BUILD COST', GOLD)
    for j, (name, cost) in enumerate(COST.items()):
        text(335, 67+16*j, f'{name:8}{cost}')
    box(334, 132, 100, 1, MINT)
    text(335, 141, '+ ROADSIDE', MINT)
    text(335, 157, '/// SMOG', RED)
    for d in range(4):
        u, v = pos(move(HALL, d))
        x, y = pos(HALL)
        dx, dy = round((u-x)*0.62), round((v-y)*0.58)
        line(384, 202, dx, dy, MINT)
        text(380+dx, 197+dy, str(d), GOLD)
    box(0, 247, 456, 41, INK)
    msg = 'TOWN THRIVES' if g.won else 'OUT OF TURNS' if g.done else g.notice
    text(10, 254, g.detail())
    text(220, 254, msg, GOLD)
    text(10, 271, 'C HALL  H HOME  F STACK  S SOLAR' if grid else 'BLUE HALL  GREEN LIVE  RED EMPTY', MINT)
    text(375, 271, f'LEFT {LIMIT-g.tick}', GOLD)
    return a

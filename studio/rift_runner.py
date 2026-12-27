"""Rift Runner: sight and body share one tick, not one target."""
from math import cos, pi, sin
from random import Random

import numpy as np

TITLE = 'Rift Runner'
ACTIONS = ('Wait', 'Dodge L', 'Dodge R', 'Aim L', 'Aim R', 'Aim up', 'Aim down', 'Fire')
STYLES = ('Ember vault', 'Depth scope')
HELP = ('Seal 5 rings before contact! Aim the cross, fire on LOCK (5 hits). '
        'Dodge also shifts aim. Move your triangle off X lanes before bolts land. '
        'Gold dots count ticks to drift. Sealing cancels incoming bolts. Survive with 3 hull.')
NEUTRAL = 0
CONTACT = 28
LIMIT = CONTACT * 5


def _clip(x, edge):
    return min(edge, max(-edge, x))


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        self.waves = [(rng.randint(-2, 2), rng.randint(-1, 1), rng.choice((-1, 1)),
                       rng.choice((-1, 1)), rng.randrange(3), rng.randrange(16))
                      for _ in range(5)]
        self.tick = self.score = self.seals = self.lane = self.ax = self.ay = 0
        self.done = self.won = False
        self.hull = 3
        self.event = 'READY'
        self._spawn()

    def _spawn(self):
        self.x, self.y, self.dx, self.dy, self.phase, self.pattern = self.waves[self.seals]
        self.period = 4 if self.seals < 3 else 3
        self.left, self.hp = CONTACT, 5
        self._launch(5)

    def _launch(self, eta):
        self.eta = eta
        self.gap = [i for i in (-1, 0, 1) if i != self.lane][self.pattern & 1]
        self.pattern >>= 1

    def drift(self):
        if self.phase == 2:
            return 0, -self.y if self.y else self.dy
        return -self.x // 2 if abs(self.x) == 2 else self.dx, 0

    @property
    def locked(self):
        return (self.ax, self.ay) == (self.x, self.y)

    def step(self, action: int):
        if self.done:
            raise RuntimeError('run ended')
        if type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError('invalid action')
        self.tick += 1
        self.event = ''
        if action in (1, 2):
            lane = _clip(self.lane + (-1 if action == 1 else 1), 1)
            self.ax = _clip(self.ax + lane - self.lane, 2)
            self.lane = lane
        elif action in (3, 4):
            self.ax = _clip(self.ax + (-1 if action == 3 else 1), 2)
        elif action in (5, 6):
            self.ay = _clip(self.ay + (-1 if action == 5 else 1), 1)
        elif action == 7:
            self.event = 'MISS'
            if self.locked:
                self.event = 'HIT'
                self.hp -= 1
                self.score += 1
                if not self.hp:
                    self.seals += 1
                    self.event = 'SEALED'
                    if self.seals == 5:
                        self.won = self.done = True
                    else:
                        self._spawn()
                    return
        self.left -= 1
        self.eta -= 1
        if not self.eta:
            if self.gap != self.lane:
                self.hull -= 1
                self.event = 'HURT'
            else:
                self.event = 'EVADE'
        self.done = not self.hull or not self.left
        if self.done:
            return
        if not self.eta:
            self._launch(8)
        if (CONTACT - self.left) % self.period == 0:
            u, v = self.drift()
            self.x += u
            self.y += v
            self.dx, self.dy = u or self.dx, v or self.dy
            self.phase = (self.phase + 1) % 3

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('invalid style')
        return _frame(self, style)


# Original four-column type. One hex digit per row.
_FONT = dict(zip('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ/', (
    '699996', '262227', '69168f', 'e1611e', '99f111', 'f8e11e', '68e996', 'f12244',
    '696996', '699716', '699f99', 'e9e99e', '788887', 'e9999e', 'f8e88f', 'f8e888',
    '788b97', '99f999', '722227', '111196', '9acaa9', '88888f', '9ff999', '9ddbb9',
    '699996', 'e99e88', '6999b7', 'e99ea9', '78611e', 'f22222', '999996', '999966',
    '999ff9', '996699', '996222', 'f1248f', '112488')))


def _frame(g, wire):
    img = np.zeros((284, 456, 3), np.uint8)
    ink, white = (8, 13, 28), (244, 249, 255)
    hot = (255, 95, 73) if not wire else (255, 88, 163)
    cool = (94, 249, 225) if not wire else (180, 255, 95)
    gold = (255, 208, 106)
    img[:] = ink

    def line(color, *points, thick=1):
        for (x, y), (u, v) in zip(points, points[1:]):
            n = max(abs(u-x), abs(v-y)) + 1
            a, b = np.linspace((x, y), (u, v), n).round().astype(int).T
            for i in range(thick):
                for j in range(thick):
                    img[b+i, a+j] = color

    def text(x, y, s, color=white):
        for char in s:
            for i, row in enumerate(_FONT.get(char, '')):
                for j in range(4):
                    if int(row, 16) & (8 >> j):
                        img[y+2*i:y+2*i+2, x+2*j:x+2*j+2] = color
            x += 10

    def disk(x, y, r, color):
        v, u = np.ogrid[-r:r+1, -r:r+1]
        img[y-r:y+r+1, x-r:x+r+1][u*u + v*v <= r*r] = color

    cx, cy = 228 - 17*g.lane, 112
    if wire:
        img[30:220] = (5, 20, 37)
        img[34:220:8, ::8] = (39, 61, 90)
        prev = None
        for d in (9, 13, 19, 27, 39, 54, 73, 81):
            cage = [(cx + x*d//2, cy + y*d//4) for x, y in
                    ((-3,-4), (3,-4), (5,-2), (5,2), (3,5), (-3,5), (-5,2), (-5,-2))]
            line((20, 52+d, 85+d), *cage, cage[0])
            if prev:
                for p, q in zip(prev, cage):
                    line((49, 111, 159), p, q)
            prev = cage
    else:
        v, u = np.ogrid[30:220, :456]
        wall = abs(u-cx) * 2 // 5
        z = np.maximum(wall, abs(v-cy))
        light = (z % 18) + z // 3
        img[30:220, :, 0] = 18 + light + (v > cy+wall)*12
        img[30:220, :, 1] = 16 + light//2
        img[30:220, :, 2] = 36 + light
        img[30:220][z % 18 == 0] = ink
        for d in (18, 36, 54, 72):
            for sign in (-1, 1):
                x = cx + sign*5*d//2
                img[cy-d:cy-d+3, x-7:x+8] = gold
                img[cy+d-3:cy+d, x-7:x+8] = hot
        for x in (12, 112, 344, 444):
            line((109, 78, 114), (cx, cy), (x, 218), thick=2)
        for x in (32, 422):
            line(gold, (cx, cy), (x, 31))

    # Target plane approaches independently of the faster floor bolts.
    cy -= 5
    age = CONTACT - g.left
    sx, sy = 37 + age//2, 33 + age//3
    for i in range(-2, 3):
        for j in range(-1, 2):
            x, y = cx+i*sx, cy+j*sy
            img[y-1:y+2, x-1:x+2] = (149, 163, 195)
    x, y = cx+g.x*sx, cy+g.y*sy
    r = 13 + age//5
    if g.hp:
        if wire:
            for k, col in ((r+4, cool), (r, white), (r-5, cool)):
                p = [(x-k,y), (x,y-k), (x+k,y), (x,y+k)]
                line(col, *p, p[0], thick=2)
        else:
            disk(x, y, r+3, (30, 105, 145))
            disk(x, y, r, cool)
            disk(x, y, r-4, ink)
            for i in range(3):
                a = i*2*pi/3 + age*.32
                line(white, *((x+round((r+5-j)*cos(a+j*.16)),
                               y+round((r+5-j)*sin(a+j*.16))) for j in range(9)), thick=2)
        u, v = g.drift()
        remaining = g.period - (CONTACT - g.left) % g.period
        for j in range(remaining):
            disk(x + (r+16)*u - (6*j-9)*v, y + (r+16)*v + (6*j-9)*u, 2, gold)
        a, b = x+(r+10)*u, y+(r+10)*v
        line(gold, (a-5*u-4*v,b-5*v+4*u), (a,b), (a-5*u+4*v,b-5*v-4*u), thick=2)
    x, y = cx+g.ax*sx, cy+g.ay*sy
    for col, size in ((ink, 4), (gold if not g.locked else white, 2)):
        t = size//2
        line(col, (x-10-t,y-t), (x+10-t,y-t), thick=size)
        line(col, (x-t,y-10-t), (x-t,y+10-t), thick=size)

    if g.hp:
        for lane in (-1, 0, 1):
            if lane == g.gap:
                continue
            d = 8-g.eta
            x, y = 228 + (lane-g.lane)*(53+5*d), 184+3*d
            k = 5+d
            if wire:
                line(hot, (x,y+k), (x-k,y-k), (x,y-4), (x+k,y-k), (x,y+k), thick=2)
                line(white, (x, y-2), (x, y+k))
            else:
                line(hot, (x,y), (x-2*(lane-g.lane),y-2*k), thick=3)
                disk(x,y,k,hot)
                disk(x,y,k-3,gold)
                disk(x,y,k//3,white)

    img[:3] = img[219:222] = cool
    text(12, 10, f'SEALS {g.seals}/5', cool)
    text(170, 10, f'HULL {g.hull}', hot if g.hull < 2 else white)
    text(326, 10, f'CONTACT {g.left:02}', hot if g.left <= 5 else gold)
    text(12, 234, f'BOLTS {g.eta}' if g.hp else 'CLEAR', hot if g.eta <= 2 else white)
    text(12, 258, 'LANES')
    for i in (-1, 0, 1):
        x = 163 + i*41
        c = cool if i == g.gap or not g.hp else hot
        if wire:
            line(c, (x-16,232), (x-16,257), (x+16,257), (x+16,232))
        else:
            img[232:257, x-17:x+18] = np.array(c)//3
            img[254:257, x-17:x+18] = c
        if i != g.gap and g.hp:
            line(c, (x-6,237), (x+6,249), thick=3)
            line(c, (x+6,237), (x-6,249), thick=3)
        if i == g.lane:
            line(white, (x-8,274), (x,263), (x+8,274), (x-8,274), thick=2)
    text(248, 234, f'HITS {5-g.hp}/5')
    text(248, 258, 'LOCK' if g.locked else 'AIM', cool if g.locked else gold)
    text(353, 246, g.event, hot if g.event in ('MISS', 'HURT') else white)
    if g.done:
        img[95:129, 132:324] = ink
        text(174, 106, 'ALL SEALED' if g.won else 'RUN FAILED', cool if g.won else hot)
    return img

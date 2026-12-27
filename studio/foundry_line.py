"""Glassworks — three hot shops, one moulding press and one quench bath."""

from dataclasses import dataclass, field
import math
import random

import numpy as np

TITLE = 'Glassworks'
ACTIONS = ('Wait', 'Work A', 'Work B', 'Work C', 'Dump A', 'Dump B', 'Dump C')
STYLES = ('Furnace Row', 'Night Dispatch')
HELP = (
    'Ship 8 of 9 before two misses. One command per clock; run A B C in parallel. '
    'Work the same station three times: start heating, PRESS in its HEAT age range, '
    'then DIP in its COOL age range. Age resets to 1 after each step that starts a phase. '
    'NOW or BUSY counts ticks left in range. PRESS needs the press FREE, DIP needs the bath FREE; '
    'P and B give lock times. DUE is the last clock to dip. '
    'Dump lets you retry if time remains. TOO LATE means a restart cannot finish.'
)
BAND = 27
LIMIT = 3 * BAND
TARGET = 8


@dataclass(frozen=True)
class Order:
    due: int
    heat: int
    cool: int
    press: int
    bath: int
    hot_span: int
    cold_span: int

    def window(self, phase):
        if phase == 'HEAT':
            return self.heat, self.heat + self.hot_span
        return self.cool, self.cool + self.cold_span


def _orders(seed):
    rng = random.Random(seed)
    queues = [[], [], []]
    for base in range(0, LIMIT, BAND):
        lanes = [0, 1, 2]
        rng.shuffle(lanes)
        # Rush tickets set the pace of a shipment; allow extra time for a
        # deep mould on the first ticket. No release barrier between shipments.
        for rank, lane in enumerate(lanes):
            heat = rng.randint(5, 8)
            cool = rng.randint(6, 8)
            press = rng.randint(3, 5)
            if rank == 0:
                lead = heat
                spacing = max(4, press)
            offset = (0, spacing, spacing + 5)[rank]
            due = min(BAND - 1, lead + offset + rng.randint(8, 10))
            queues[lane].append(Order(base + due, heat, cool, press, rng.randint(2, 4),
                                      rng.randint(1, 2), 2 if cool == 6 else rng.randint(1, 2)))
    return queues


@dataclass
class Station:
    orders: list[Order]
    index: int = 0
    phase: str = 'EMPTY'
    age: int = 0
    trace: list[tuple[str, int]] = field(default_factory=list)

    @property
    def order(self):
        return self.orders[self.index] if self.index < len(self.orders) else None

    def reset(self, phase):
        self.phase = phase
        self.age = 0

    def advance(self):
        self.index += 1
        self.reset('EMPTY' if self.order else 'DONE')

    def prompt(self, game):
        if self.phase == 'EMPTY':
            return 'START HEAT'
        if self.phase == 'DONE':
            return 'CLOSED'
        if self.phase in ('BURNT', 'CRACK'):
            press = max(game.tick + 1 + self.order.heat, game.press_until)
            dip = max(press + self.order.cool, game.bath_until)
            return 'DUMP TO RETRY' if dip <= self.order.due else 'TOO LATE'
        lo, hi = self.order.window(self.phase)
        verb = 'PRESS' if self.phase == 'HEAT' else 'DIP'
        if self.age < lo:
            return f'{verb} IN {lo - self.age}'
        free = game.press_until if self.phase == 'HEAT' else game.bath_until
        if free > game.tick:
            return f'{verb} BUSY {hi - self.age + 1}'
        return f'{verb} NOW {hi - self.age + 1}'


class Game:
    def __init__(self, seed: int):
        self.stations = [Station(q) for q in _orders(seed)]
        self.tick = self.score = self.missed = 0
        self.press_until = self.bath_until = 0
        self.done = self.won = False
        self.message = 'SHIFT OPEN'

    def _operate(self, s, dump):
        if not s.order:
            return 'CLOSED'
        if dump:
            s.reset('EMPTY')
            return 'CLEARED'
        if s.phase == 'EMPTY':
            s.reset('HEAT')
            return 'LIT'
        if s.phase in ('BURNT', 'CRACK'):
            return 'NEEDS DUMP'
        if s.age < s.order.window(s.phase)[0]:
            return 'TOO EARLY'
        if s.phase == 'HEAT':
            if self.tick < self.press_until:
                return 'PRESS BUSY'
            self.press_until = self.tick + s.order.press
            s.reset('COOL')
            return 'PRESSED'
        if self.tick < self.bath_until:
            return 'BATH BUSY'
        self.bath_until = self.tick + s.order.bath
        self.score += 1
        s.advance()
        return 'SHIPPED'

    def step(self, action: int):
        if self.done:
            raise RuntimeError('shift ended')
        if (isinstance(action, bool) or not isinstance(action, (int, np.integer))
                or not 0 <= action < len(ACTIONS)):
            raise ValueError('unknown command')
        self.message = 'WAIT'
        if action:
            i = (int(action) - 1) % 3
            self.message = 'ABC'[i] + ' ' + self._operate(self.stations[i], action > 3)
        self.tick += 1
        for i, s in enumerate(self.stations):
            if s.order and self.tick > s.order.due:
                self.missed += 1
                self.message += ' / LOST ' + 'ABC'[i]
                s.advance()
            elif s.phase in ('HEAT', 'COOL'):
                s.age += 1
                if s.age > s.order.window(s.phase)[1]:
                    s.reset('BURNT' if s.phase == 'HEAT' else 'CRACK')
            s.trace.append((s.phase, s.age))
            del s.trace[:-32]
        self.won = self.score == TARGET
        self.done = self.won or self.missed >= 2 or self.tick >= LIMIT

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown style')
        image = np.empty((320, 480, 3), dtype=np.uint8)
        if style == 0:
            _factory(image, self)
        else:
            _console(image, self)
        return image


# Hand-lettered 3 by 5 brass stamps; each octal digit is a row.
_FONT = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -/:', (
    '25755', '65656', '34443', '65556', '74647', '74644', '34553', '55755',
    '72227', '11152', '55655', '44447', '57755', '57555', '25552', '65644',
    '25573', '65655', '34216', '72222', '55557', '55552', '55775', '55255',
    '55222', '71247', '75557', '26227', '71247', '71217', '55711', '74617',
    '34757', '71122', '75757', '75716', '00000', '00700', '11244', '02020',
)))


def _box(im, x, y, w, h, color):
    im[y:y+h, x:x+w] = color


def _text(im, x, y, words, color, size=2):
    for char in words:
        for j, row in enumerate(_FONT[char]):
            for i in range(3):
                if int(row) & (4 >> i):
                    _box(im, x + i*size, y + j*size, size, size, color)
        x += 4 * size


def _disc(im, x, y, r, color):
    for dy in range(-r, r + 1):
        half = math.isqrt(r*r - dy*dy)
        _box(im, x-half, y+dy, 2*half+1, 1, color)


def _line(im, x, y, u, v, color, width=1):
    n = max(abs(u-x), abs(v-y), 1)
    for i in range(n+1):
        _box(im, x+(u-x)*i//n, y+(v-y)*i//n, width, width, color)


def _recipe(s, phase):
    lo, hi = s.order.window(phase)
    lock = f'P{s.order.press}' if phase == 'HEAT' else f'B{s.order.bath}'
    return f'{phase} {lo}-{hi} {lock}'


def _state(s):
    return f'{s.phase} {s.age}' if s.age else s.phase


def _notice(g):
    if g.done:
        return 'CONTRACT FILLED' if g.won else 'CONTRACT LOST'
    return g.message


def _locks(g):
    return [('PRESS', max(0, g.press_until-g.tick)), ('BATH', max(0, g.bath_until-g.tick))]


_INK = (32, 20, 29)
_IRON = (74, 57, 62)
_COPPER = (182, 93, 54)
_BRASS = (238, 166, 84)
_PAPER = (255, 225, 160)
_FIRE = (255, 103, 37)
_ICE = (104, 224, 246)
_LIME = (182, 255, 132)
_RED = (255, 103, 91)


def _pipe(im, x, y, width):
    for offset, color in enumerate((_INK, _COPPER, _BRASS, _PAPER, _COPPER, _COPPER, _IRON, _INK)):
        _box(im, x, y+offset, width, 1, color)
    for dx in range(12, width-4, 37):
        _box(im, x+dx, y-2, 4, 12, _IRON)
        _box(im, x+dx, y-2, 1, 12, _BRASS)


def _vessel(im, x, tick, s):
    # Front section of the firebox, ram and crucible, centred on x.
    heat = s.phase == 'HEAT'
    cool = s.phase == 'COOL'
    _disc(im, x, 133, 46, _COPPER)
    _disc(im, x, 133, 43, _IRON)
    _disc(im, x, 133, 38, _INK)
    _box(im, x-38, 132, 77, 66, _INK)
    for dx in (-45, 39):
        _box(im, x+dx, 132, 7, 66, _COPPER)
        _box(im, x+dx+1, 132, 2, 66, _BRASS)
        for y in range(137, 195, 17):
            _disc(im, x+dx+3, y, 2, _INK)
    for dx in (-23, 23):
        for y in range(107, 145, 6):
            _box(im, x+dx, y, 2, 4, _IRON)
    ram = 114 if cool or s.phase == 'CRACK' else 104
    _box(im, x-7, 86, 15, ram-86, _IRON)
    _box(im, x-5, 86, 3, ram-86, _BRASS)
    _box(im, x-18, ram, 37, 7, _COPPER)
    _box(im, x-18, ram, 37, 2, _PAPER)
    if s.phase == 'EMPTY':
        # Section through the idle die: each tier adds a tick of press time.
        for tier in range(s.order.press):
            w = 16 - tier*3
            _box(im, x-w, ram+7+tier*4, 2*w+1, 3, _IRON)
            _box(im, x-w, ram+7+tier*4, 3, 3, _BRASS)
        for dx in range(-24, 25, 6):
            _disc(im, x+dx, 188, 4, _IRON)
            _box(im, x+dx-2, 186, 3, 2, _COPPER)
    if heat:
        _disc(im, x, 157, 34, (104, 36, 26))
        _disc(im, x, 157, 29, (184, 52, 21))
        for dx in range(-26, 28, 6):
            length = 12 + (dx*5 + tick*7) % 17
            for dy in range(length):
                w = 1 + 6*(length-dy)//length
                _box(im, x+dx-w, 192-dy, 2*w, 1, _FIRE if dy > 9 else _BRASS)
        for k in range(8):
            _box(im, x-30+(17*k+tick)%60, 119+(13*k-3*tick)%26, 2, 3, _PAPER)
    if cool or s.phase == 'CRACK':
        # The mould depth selects a bulb, a shouldered flask or a flared vase.
        for k in range(44):
            if s.order.press == 3:
                w = max(5, math.isqrt(max(0, 19**2-(k-25)**2)))
            elif s.order.press == 4:
                w = min(18, 6+max(0, k-12))
            else:
                w = 6 + abs(10-k)//2
            _box(im, x-w, 128+k, 2*w+1, 1, _ICE)
            _box(im, x-w+2, 128+k, 2*w-3, 1, (27, 103, 129))
            _box(im, x-w+4, 128+k, 2, 1, _PAPER)
        _box(im, x-10, 126, 21, 3, _ICE)
        if cool:
            _box(im, x-4, 170-s.age*3, 9, 3, _FIRE)
        else:
            for dx, y, u, v in ((-4, 134, 6, 150), (6, 150, -8, 155), (-8, 155, 8, 170)):
                _line(im, x+dx, y, x+u, v, _RED, 3)
    else:
        for j in range(29):
            w = 28-j//2
            _box(im, x-w, 147+j, w*2, 1, _IRON)
            _box(im, x-w+2, 147+j, 4, 1, _COPPER)
        _box(im, x-32, 145, 64, 6, _BRASS)
        _box(im, x-28, 145, 56, 4, _INK)
        if heat:
            _box(im, x-27, 146-s.age, 54, s.age+3, _FIRE)
            _box(im, x-24, 146-s.age, 47, 3, (255, 252, 181))
        elif s.phase == 'BURNT':
            for dx in range(-20, 23, 7):
                _disc(im, x+dx, 144, 5+(dx%3), (105, 65, 72))
                _box(im, x+dx, 141, 3, 2, _RED)
    _pipe(im, x-51, 193, 102)


def _factory(im, g):
    im[:] = _INK
    for row in range(14):
        for x in range(-17*(row%2), 480, 34):
            _box(im, max(0, x), 52+row*11, 32, 10, (94+(x*row)%25, 46, 44))
    _text(im, 10, 8, 'GLASSWORKS', _BRASS, 3)
    _text(im, 154, 11, f'CLOCK {g.tick:02}   SHIP {g.score}/8   LOST {g.missed}/2', _PAPER)
    _pipe(im, 0, 39, 480)
    for i, (label, delay) in enumerate(_locks(g)):
        x = 38+i*242
        _box(im, x, 29, 160, 27, _COPPER)
        _box(im, x+3, 31, 154, 23, _INK)
        color = _RED if delay else _LIME
        _disc(im, x+16, 42, 6, color)
        _disc(im, x+14, 40, 2, _PAPER)
        _text(im, x+32, 38, label, _PAPER)
        _text(im, x+89, 38, f'BUSY {delay}' if delay else 'FREE', color)
    for i, s in enumerate(g.stations):
        x = 160*i
        _box(im, x+3, 61, 154, 24, _INK)
        _box(im, x+5, 63, 43, 20, _BRASS)
        _text(im, x+12, 68, f"{'ABC'[i]} {min(3, s.index+1)}", _INK)
        if s.order:
            _text(im, x+75, 68, f'DUE {s.order.due:02}', _RED if s.order.due-g.tick < 4 else _PAPER)
        _vessel(im, x+65, g.tick, s)
        _box(im, x+122, 89, 28, 112, _INK)
        for n in range(11):
            y = 193-10*n
            _box(im, x+132, y, 12, 4, _IRON)
            if s.age:
                a, b = s.order.window(s.phase)
                if a <= n <= b:
                    _box(im, x+132, y, 12, 4, _LIME)
                if s.age == n:
                    _box(im, x+124, y, 6, 5, _FIRE if s.phase == 'HEAT' else _ICE)
        _box(im, x+4, 205, 152, 38, _IRON)
        _text(im, x+22, 210, _state(s), _ICE if s.phase == 'COOL' else _PAPER)
        prompt = s.prompt(g)
        color = _RED if 'DUMP' in prompt else _LIME if 'NOW' in prompt else _BRASS
        _text(im, x+22, 226, prompt, color)
        _box(im, x+5, 246, 150, 39, _PAPER)
        for dx in (10, 149):
            _disc(im, x+dx, 250, 2, _IRON)
        if s.order:
            _text(im, x+23, 253, _recipe(s, 'HEAT'), _INK)
            _text(im, x+23, 269, _recipe(s, 'COOL'), _INK)
    _text(im, 12, 297, _notice(g), _LIME if g.won else _PAPER)
    _text(im, 288, 297, 'P PRESS / B BATH', _BRASS)


_PANEL = (22, 45, 55)
_RIM = (84, 112, 117)
_CRT = (5, 25, 31)
_MINT = (122, 255, 202)
_WHITE = (222, 244, 226)


def _dial(im, x, y, s):
    for r, color in ((30, _RIM), (28, _CRT), (24, _PANEL)):
        _disc(im, x, y, r, color)
    for age in range(11):
        angle = math.radians(150+24*age)
        dx, dy = math.cos(angle), math.sin(angle)
        color = _WHITE
        if s.age:
            lo, hi = s.order.window(s.phase)
            if lo <= age <= hi:
                color = _MINT
        _line(im, x+int(19*dx), y+int(19*dy), x+int(24*dx), y+int(24*dy), color, 2)
        if age == s.age:
            _line(im, x, y, x+int(18*dx), y+int(18*dy), _BRASS, 2)
    _disc(im, x, y, 4, _WHITE)
    _text(im, x-7, y+9, f'{s.age:02}', _WHITE)


def _chart(im, x, y, s):
    _box(im, x, y, 169, 60, _CRT)
    if s.age:
        lo, hi = s.order.window(s.phase)
        _box(im, x, y+53-5*hi, 167, (hi-lo)*5+5, (17, 92, 69))
    for xx in range(x+4, x+168, 20):
        _box(im, xx, y, 1, 60, _PANEL)
    for yy in range(y+5, y+56, 10):
        _box(im, x, yy, 168, 1, _PANEL)
    last = None
    for j, (phase, age) in enumerate(s.trace):
        xx = x+160-5*(len(s.trace)-1-j)
        yy = y+55-age*5
        color = {'HEAT': _BRASS, 'COOL': _ICE, 'CRACK': _RED, 'BURNT': _RED}.get(phase, _RIM)
        if last:
            _line(im, xx-5, last, xx, yy, color, 2)
        _box(im, xx-1, yy-1, 4, 4, color)
        last = yy
    _box(im, x+165, y, 1, 60, _MINT)


def _console(im, g):
    im[:] = _CRT
    _text(im, 9, 8, f'T {g.tick:02}', _WHITE, 3)
    for i, (name, delay) in enumerate(_locks(g)):
        x = 92 + 196*i
        _text(im, x, 11, name, _WHITE)
        for n in range(5):
            _box(im, x+49+14*n, 9, 11, 14, _RED if n < delay else _PANEL)
        _text(im, x+126, 11, f'{delay:02}' if delay else 'FREE', _RED if delay else _MINT)
    for i, s in enumerate(g.stations):
        y = 32+80*i
        _box(im, 4, y, 472, 76, _PANEL)
        _box(im, 4, y, 472, 2, _RIM)
        _box(im, 10, y+9, 38, 58, _CRT)
        _text(im, 16, y+15, f"{'ABC'[i]}{min(3,s.index+1)}", _MINT, 3)
        _text(im, 17, y+36, 'DUE', _WHITE)
        if s.order:
            _text(im, 21, y+50, f'{s.order.due:02}', _RED if s.order.due-g.tick < 4 else _WHITE)
        _dial(im, 84, y+38, s)
        _chart(im, 120, y+8, s)
        _text(im, 300, y+9, _state(s), _WHITE)
        prompt = s.prompt(g)
        _text(im, 300, y+24, prompt, _RED if 'DUMP' in prompt else _MINT)
        if s.order:
            _text(im, 300, y+42, _recipe(s, 'HEAT'), _BRASS)
            _text(im, 300, y+57, _recipe(s, 'COOL'), _ICE)
        for k in range(3):
            _box(im, 451, y+12+k*19, 12, 14, _MINT if k < s.index else _CRT)
    _text(im, 10, 280, f'SHIP {g.score}/8   LOST {g.missed}/2', _WHITE)
    _text(im, 10, 300, _notice(g), _MINT if g.won else _BRASS)
    _text(im, 278, 280, 'P PRESS / B BATH', _WHITE)
    _text(im, 278, 300, 'AGE / LAST 32', _WHITE)

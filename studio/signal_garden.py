"""Signal Garden: wire a shared weather circuit, then run a full watering cycle."""
from operator import and_, or_, xor
from random import Random

import numpy as np

TITLE = 'Signal Garden'
ACTIONS = ('Module', 'Left', 'Gate', 'Right', 'Run', 'Skip')
STYLES = ('Patch bay', 'Greenhouse')
HELP = ('Match Y and Z to NEED. Feed sensors A B C through mixer X or straight to beds. '
        '0 selects module; 1-3 cycle inputs and gate. 4 runs one sample. Get 8 in a row! '
        'Edits or 5 Skip reset the run.')
LIMIT = 48
GATES = ('AND', 'OR', 'XOR', 'CUT')
OPS = (and_, or_, xor, lambda a, b: a & ~b)


class Game:
    def __init__(self, seed):
        rng = Random(seed)
        # One bit per sample; each sensor combination occurs exactly once.
        order = rng.sample(range(8), 8)
        self.sensors = tuple(sum(((v >> s) & 1) << i for i, v in enumerate(order))
                             for s in range(3))
        a, b, c = rng.sample(self.sensors, 3)
        mix = rng.choice(OPS)(a, b)
        full = rng.choice(OPS)(mix, c)
        others = sorted({op(mix, s) for op in OPS for s in self.sensors}
                        - {0, 255, full, mix, *self.sensors})
        self.need = tuple(rng.sample([full, rng.choice(others)], 2))
        self.modules = [(0, 0, 1), (0, 0, 0), (1, 0, 1)]
        self.selected = self.sample = self.streak = self.tick = 0
        self.done = self.won = False

    def signals(self):
        wires = list(self.sensors)
        for left, gate, right in self.modules:
            wires.append(OPS[gate](wires[left], wires[right]))
        return wires

    @property
    def score(self):
        return 16 - sum((a ^ b).bit_count() for a, b in zip(self.signals()[4:], self.need)) + self.streak

    def step(self, action):
        if self.done or type(action) is not int or action not in range(len(ACTIONS)):
            raise ValueError('invalid move')
        self.tick += 1
        if action == 0:
            self.selected = (self.selected + 1) % 3
        elif action < 4:
            parts = list(self.modules[self.selected])
            count = 3 if self.selected == 0 and action != 2 else 4
            parts[action - 1] = (parts[action - 1] + 1) % count
            self.modules[self.selected] = tuple(parts)
            self.streak = 0
        elif action == 5:
            self.sample = (self.sample + 1) % 8
            self.streak = 0
        else:
            y, z = self.signals()[4:]
            faults = (y ^ self.need[0]) | (z ^ self.need[1])
            if faults & (1 << self.sample):
                self.streak = 0  # Hold the offending sample for repair.
            else:
                self.streak += 1
                self.won = self.streak == 8
                if not self.won:
                    self.sample = (self.sample + 1) % 8
        self.done = self.won or self.tick == LIMIT

    def render(self, style=0):
        return _Panel(self, style).image


# Three-bit rows, top to bottom. All art is drawn at native pixel resolution.
_FONT = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/ ', (
    '25755','65656','34443','65556','74647','74644','34553','55755','72227',
    '11152','55655','44447','57755','57775','25552','65644','25573','65655',
    '34216','72222','55557','55552','55775','55255','55222','71247',
    '75557','26227','61647','71317','55711','74617','64757','71122','75757','75713','11244','00000')))
INK, STEEL, PAPER = (16, 30, 49), (56, 79, 102), (239, 248, 232)
GOLD, AQUA, RED = (255, 211, 96), (87, 237, 204), (255, 127, 111)
CABLE = ((117, 206, 255), (255, 169, 93), (210, 159, 255), AQUA)


class _Panel:
    def __init__(self, g, style):
        self.image = np.full((280, 448, 3), INK, dtype=np.uint8)
        self.wires = g.signals()
        self.bit = 1 << g.sample
        y, z = self.wires[4:]
        self.rows = tuple(zip(('A', 'B', 'C', 'X', 'Y', 'NEED', 'Z', 'NEED'),
                              (*self.wires[:5], g.need[0], z, g.need[1])))
        if style == 0:
            self.patch(g)
        elif style == 1:
            self.pipes(g)
        else:
            raise ValueError('unknown style')
        fault = ''.join(name for name, out, goal in zip('YZ', (y, z), g.need) if (out ^ goal) & self.bit)
        status = 'FAULT ' + fault if fault else 'READY'
        if g.done:
            status = 'WATERED' if g.won else 'TIME UP'
        self.text(14, 8, status, RED if fault or (g.done and not g.won) else AQUA)
        self.text(122, 8, f'SAMPLE {g.sample+1}', GOLD)
        self.text(235, 8, f'RUN {g.streak}/8', PAPER)
        self.text(352, 8, f'MOVES {LIMIT-g.tick}', PAPER)
        self.text(41, 262, 'AND BOTH    OR ANY    XOR ONE    CUT LEFT ONLY', PAPER)

    def box(self, x, y, w, h, color):
        self.image[y:y+h, x:x+w] = color

    def disc(self, x, y, r, color):
        for d in range(-r, r+1):
            dx = int((r*r - d*d)**.5)
            self.box(x-dx, y+d, 2*dx+1, 1, color)

    def text(self, x, y, word, color):
        for ch in word:
            for j, row in enumerate(_FONT[ch]):
                for i in range(3):
                    if int(row) & (4 >> i):
                        self.box(x+2*i, y+2*j, 2, 2, color)
            x += 8

    def patch(self, g):
        self.box(5, 26, 232, 226, (30, 46, 66))
        for i, color in enumerate(CABLE):
            x = 19 + 24*i
            self.box(x-1, 46, 3, 192, color)
            self.disc(x, 44, 10, color)
            self.text(x-3, 39, 'ABCX'[i], INK)
        self.text(120, 39, 'PATCH BAY', PAPER)
        for i, (left, gate, right) in enumerate(g.modules):
            y = 87 + 64*i
            self.box(108, y-26, 122, 52, GOLD if g.selected == i else STEEL)
            self.box(111, y-23, 116, 46, INK)
            for wire, dy, jack in ((left, -15, 125), (right, 15, 177)):
                x = 19 + 24*wire
                self.box(x, y+dy-3, jack-x, 7, INK)
                self.box(x, y+dy-1, jack-x, 3, CABLE[wire])
                for px in (x, jack):
                    self.disc(px, y+dy, 5, CABLE[wire])
                    self.disc(px, y+dy, 2, PAPER if self.wires[wire] & self.bit else INK)
                self.text(jack-3, y-5, 'ABCX'[wire], CABLE[wire])
            self.text(140, y-5, GATES[gate], PAPER)
            self.disc(208, y, 13, AQUA if self.wires[i+3] & self.bit else STEEL)
            self.text(205, y-5, 'XYZ'[i], INK if self.wires[i+3] & self.bit else PAPER)
        self.box(293 + 18*g.sample, 28, 18, 222, GOLD)
        for k in range(8):
            self.text(299 + 18*k, 35, str(k+1), INK if g.sample == k else PAPER)
        for i, (label, signal) in enumerate(self.rows):
            y = 63 + 25*i
            self.text(248, y-5, label, GOLD if label == 'NEED' else PAPER)
            for k in range(8):
                x = 302 + 18*k
                lit = bool(signal & (1 << k))
                self.box(x-8, y-10, 16, 20, INK)
                self.text(x-3, y-5, str(int(lit)), AQUA if lit else (145, 166, 190))
                if i in (4, 6) and (signal ^ self.rows[i+1][1]) & (1 << k):
                    self.box(x-6, y+7, 12, 3, RED)

    def pipes(self, g):
        copper, flow = (146, 80, 51), (12, 135, 174)
        self.box(0, 26, 448, 127, (188, 225, 211))
        self.disc(269, 55, 22, (255, 246, 188))
        for x in range(14, 448, 35):
            self.disc(x, 157, 29 + x % 13, (104, 174, 123))
        self.box(0, 145, 448, 13, (87, 66, 50))
        for i, (left, gate, right) in enumerate(g.modules):
            x = 74 + 150*i
            for side, source in ((-1, left), (1, right)):
                p = x + 45*side
                live = self.wires[source] & self.bit
                for r, color in ((7, copper), (4, flow if live else (230, 163, 108))):
                    self.box(p-r, 53, 2*r+1, 32, color)
                    self.box(min(p, x)-r, 85-r, 46+2*r, 2*r+1, color)
                if live:
                    self.box(p-2, 66 + (g.tick*4 % 16), 4, 4, PAPER)
                self.disc(p, 50, 15, INK)
                self.disc(p, 50, 12, AQUA if live else PAPER)
                self.text(p-3, 45, 'ABCX'[source], INK)
            active = self.wires[3+i] & self.bit
            self.box(x-6, 86, 13, 29, copper)
            self.box(x-4, 90, 9, 25, flow if active else (230, 163, 108))
            self.disc(x, 80, 26, INK)
            self.disc(x, 80, 23, GOLD if g.selected == i else PAPER)
            self.text(x-4*len(GATES[gate])+1, 75, GATES[gate], INK)
            self.box(x-48, 110, 20, 26, INK)
            self.text(x-41, 118, 'XYZ'[i], AQUA if active else PAPER)
            if active:
                self.disc(x, 118 + (g.tick*3 % 10), 3, flow)
            if i == 0:
                self.box(x-20, 130, 41, 16, copper)
                self.box(x-16, 133, 33, 9, flow if active else INK)
            else:
                self.box(x-1, 132, 3, 14, INK)
                for sign in (-1, 1):
                    self.disc(x+8*sign, 136, 7, (19, 95, 75))
                    self.box(x+7*sign, 135, 3, 3, AQUA)
                self.box(x-18, 142, 37, 8, copper)
        self.box(0, 157, 448, 97, (27, 57, 67))
        for i, (label, signal) in enumerate(self.rows):
            x, y = 49 + (i//4)*224, 171 + (i%4)*23
            self.text(x-40, y-5, label, GOLD if label == 'NEED' else PAPER)
            self.box(x+21*g.sample, y-10, 21, 21, STEEL)
            for k in range(8):
                p = x + 21*k
                high = (signal >> k) & 1
                self.box(p, y+5-12*high, 21, 3, AQUA if high else PAPER)
                if k and high != ((signal >> (k-1)) & 1):
                    self.box(p, y-6, 2, 13, AQUA)
                if i in (4, 6) and (signal ^ self.rows[i+1][1]) & (1 << k):
                    self.box(p+6, y-1, 9, 3, RED)
            self.box(x+21*g.sample+8, y-10, 5, 2, GOLD)

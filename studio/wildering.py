"""Wildering: one job before each nightfall."""
from random import Random

import numpy as np

TITLE = 'Wildering'
ACTIONS = ('Pick', 'Chop', 'Build', 'Axe', 'Stew')
STYLES = ('Woodland cutaway', 'Field journal')
HELP = ('Survive 32 nights. Do one job, then eat 1 food. Sun grows berries. Gale takes 2 roof, '
        'snow 1. Each shortage costs life. Snow blocks Pick and Chop. Axe boosts Chop. '
        'Failed jobs cost a day.')
LIMIT = 32
COST = {'SUN': 0, 'GALE': 2, 'SNOW': 1}
CAPS = (4, 6, 6, 6, 2, 4)
NAMES = ('LIFE', 'FOOD', 'BUSH', 'WOOD', 'AXE', 'ROOF')


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        self.weather = []
        for i in range(4):
            sun, snow = rng.randint(4, 5), rng.randint(1, 2)
            deck = ['SUN'] * sun + ['SNOW'] * snow + ['GALE'] * (8 - sun - snow)
            if i == 0:
                self.weather.append(deck.pop(0))  # guaranteed sunny opening
            rng.shuffle(deck)
            self.weather.extend(deck)
        self.life, self.food, self.bush, self.wood, self.axe, self.roof = 4, 2, 4, 2, 0, 2
        self.tick = self.score = 0
        self.done = self.won = False
        self.note = 'ONE JOB THEN EAT 1 FOOD. SNOW STOPS PICK AND CHOP'

    @property
    def forecast(self):
        return self.weather[self.tick:self.tick + 5] if not self.done else []

    def yields(self):
        if self.weather[self.tick] == 'SNOW':
            return 0, 0
        return min(4, self.bush, 6 - self.food), min(4 if self.axe else 1, 6 - self.wood)

    def step(self, action: int):
        if self.done or type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError('invalid job or expedition over')
        sky = self.weather[self.tick]
        fruit, logs = self.yields()
        if action == 0:
            self.food += fruit
            self.bush -= fruit
            note = f'PICKED {fruit}' if fruit else 'NO FRUIT OR ROOM'
        elif action == 1:
            self.wood += logs
            if logs and self.axe:
                self.axe -= 1
            note = f'CHOPPED {logs}' if logs else 'WOOD FULL'
        elif action == 2:
            gain = min(2, 4 - self.roof)
            note = 'ROOF FULL' if not gain else 'NEED 2 WOOD'
            if gain and self.wood >= 2:
                self.wood -= 2
                self.roof += gain
                note = f'ROOF +{gain}'
        elif action == 3:
            note = 'AXE FULL' if self.axe == 2 else 'NEED 1 WOOD'
            if self.wood and self.axe < 2:
                self.wood -= 1
                self.axe = 2
                note = 'AXE READY'
        else:
            note = 'LIFE FULL' if self.life == 4 else 'NEED 2 FOOD'
            if self.food >= 2 and self.life < 4:
                self.food -= 1
                self.life += 1
                note = 'STEW +1 LIFE'
        if sky == 'SNOW' and action < 2:
            note = 'SNOW BLOCKED JOB'
        hunger = int(not self.food)
        cold = max(0, COST[sky] - self.roof)
        self.food = max(0, self.food - 1)
        self.roof = max(0, self.roof - COST[sky])
        self.life = max(0, self.life - hunger - cold)
        if sky == 'SUN':
            self.bush = min(6, self.bush + 2)
        self.tick += 1
        self.done = not self.life or self.tick == LIMIT
        self.won = self.done and self.life > 0
        self.score = self.tick - int(not self.life)
        self.note = f'{note} / {sky} / HUNGER -{hunger}  COLD -{cold}'

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown view')
        page = _Page()
        stock = (self.life, self.food, self.bush, self.wood, self.axe, self.roof)
        fruit, logs = (0, 0) if self.done else self.yields()
        jobs = ((f'PICK +{fruit} FOOD', 'FROM BUSH'), (f'CHOP +{logs} WOOD', 'AXE X4'),
                (f'BUILD +{min(2, 4 - self.roof)} ROOF', '2 WOOD'), ('AXE TO 2 USES', '1 WOOD'),
                ('STEW +1 LIFE', '1 EXTRA FOOD'))
        status = ('SURVIVED' if self.won else 'CAMP LOST') if self.done else 'SURVIVE'
        day = f'DAY {self.tick + int(not self.done):02}/32'
        cards = self.weather[:self.tick][-5:][::-1] if self.done else self.forecast
        draw = _journal if style else _woodland
        draw(page, cards, day, status, stock, jobs, 'LAST ' if self.done else 'NOW ')
        page.box(0, 255, 456, 25, INK)
        page.text(12, 263, self.note, PAPER)
        return page.rgb


# Each octal digit is one row of the trail sign alphabet.
_FONT = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-/. ', (
    0o25755, 0o65656, 0o34443, 0o65556, 0o74647, 0o74644, 0o34553, 0o55755,
    0o72227, 0o11152, 0o55655, 0o44447, 0o57755, 0o57775, 0o25552, 0o65644,
    0o25573, 0o65655, 0o34216, 0o72222, 0o55557, 0o55552, 0o55775, 0o55255,
    0o55222, 0o71247, 0o75557, 0o26227, 0o71247, 0o71217, 0o55711, 0o74617,
    0o34757, 0o71122, 0o75757, 0o75716, 0o02720, 0o00700, 0o11244, 0o00002, 0)))
INK, PAPER, GOLD = (30, 43, 49), (255, 244, 212), (255, 198, 88)
PINE, RUST = (29, 91, 78), (154, 56, 32)


class _Page:
    def __init__(self):
        self.rgb = np.empty((280, 456, 3), np.uint8)

    def box(self, x, y, w, h, color):
        self.rgb[max(0, y):y + h, max(0, x):x + w] = color

    def text(self, x, y, label, color=INK, size=2):
        for char in label:
            bits = _FONT[char]
            for i in range(15):
                if bits & (16384 >> i):
                    self.box(x + i % 3 * size, y + i // 3 * size, size, size, color)
            x += 4 * size

    def line(self, x, y, u, v, color, width=1):
        n = max(abs(u - x), abs(v - y), 1)
        for i in range(n + 1):
            self.box(x + (u - x) * i // n, y + (v - y) * i // n, width, width, color)

    def disk(self, x, y, radius, color):
        for j in range(-radius, radius + 1):
            w = int((radius ** 2 - j ** 2) ** .5)
            self.box(x - w, y + j, 2 * w + 1, 1, color)


def _camp(p, sky, stock):
    _, _, bush, wood, axe, roof = stock
    p.box(0, 60, 456, 98, (251, 171, 117) if sky == 'SUN' else (133, 168, 177))
    if sky == 'SUN':
        p.disk(223, 82, 17, PAPER)
    for x, h in ((72, 51), (155, 39), (270, 55), (360, 42)):
        for i in range(h):
            p.box(x - i * 2, 119 - h + i, i * 4 + 1, 1, (107, 129, 132))
    p.box(0, 117, 456, 41, (106, 135, 92) if sky != 'SNOW' else (202, 226, 226))
    for x in range(8, 464, 28):
        h = 26 + (x * 7 % 31)
        p.box(x - 2, 116 - h, 5, h + 8, INK)
        for i in range(h):
            w = i // 4 + i % 13 // 2
            p.box(x - w, 116 - h + i, 2 * w + 1, 1, PINE if x % 3 else INK)
    if sky != 'SUN':
        for i in range(38):
            p.box((i * 53) % 450, 63 + (i * 19) % 62, 3 if sky == 'SNOW' else 21, 2, PAPER)
    # Bark platforms, supply pile, axe and berry patch.
    bark = (97, 53, 36)
    p.box(0, 144, 456, 14, bark)
    p.box(0, 144, 456, 4, GOLD if sky != 'SNOW' else PAPER)
    for i in range(wood):
        x, y = 16 + (i % 3) * 17, 138 - (i // 3) * 13
        p.disk(x, y, 7, bark)
        p.disk(x, y, 5, GOLD)
        p.disk(x, y, 2, RUST)
    if axe:
        p.line(72, 140, 81, 110, bark, 4)
        p.box(78, 109, 15, 7, INK)
        p.box(90, 108, 5, 10, PAPER)
    for x in (122, 141, 160):
        p.disk(x, 133, 16, PINE)
        p.disk(x - 4, 129, 12, (57, 129, 84))
    for i in range(bush):
        x, y = 119 + 19 * (i % 3) + 7 * (i // 3), 124 + 14 * (i // 3)
        p.disk(x, y, 5, INK)
        p.disk(x, y, 4, (255, 86, 62))
        p.box(x - 2, y - 2, 2, 2, PAPER)
    # Open gable: four overlapping courses of thatch.
    for x in (281, 385):
        p.box(x, 102, 7, 42, bark)
    p.line(271, 112, 336, 73, bark, 4)
    p.line(336, 73, 401, 112, bark, 4)
    for i in range(roof):
        for j in range(10):
            w = 70 - (i * 10 + j) * 17 // 10
            p.box(337 - w, 111 - i * 10 - j, 2 * w, 1, GOLD if j > 2 else RUST)
    p.box(301, 135, 68, 9, INK)
    p.box(303, 134, 15, 6, PAPER)
    p.box(320, 132, 47, 8, (209, 87, 53))
    # Hooded camper by a split-log fire.
    p.box(210, 127, 14, 17, INK)
    p.box(206, 116, 21, 19, RUST)
    p.disk(216, 110, 12, (235, 79, 47))
    p.box(215, 105, 14, 11, PAPER)
    p.box(224, 107, 3, 4, INK)
    p.box(205, 119, 25, 4, GOLD)
    p.box(241, 139, 24, 5, bark)
    for x, h in ((243, 12), (249, 22), (255, 15)):
        p.box(x, 139 - h, 6, h, (255, 94, 34))
        p.box(x + 1, 139 - h // 2, 4, h // 2, GOLD)


def _effect(sky):
    return 'BUSH +2' if sky == 'SUN' else f'ROOF -{COST[sky]}'


def _woodland(p, forecast, day, status, stock, jobs, prefix):
    p.rgb[:] = INK
    p.text(10, 6, 'WILDERING', GOLD, 3)
    p.text(178, 8, day, PAPER)
    p.text(336, 6, status, GOLD, 3)
    for i, sky in enumerate(forecast):
        x = 4 + 90 * i
        p.box(x, 27, 87, 31, GOLD if not i else (197, 223, 207))
        p.text(x + 6, 30, (prefix if not i else '') + sky)
        p.text(x + 6, 44, _effect(sky), PINE if sky == 'SUN' else RUST)
    _camp(p, forecast[0], stock)
    for i, (name, n, cap) in enumerate(zip(NAMES, stock, CAPS)):
        x = 8 + i * 76
        p.text(x, 163, f'{name} {n}', PAPER)
        for j in range(cap):
            p.box(x + j * 10, 178, 8, 6, GOLD if j < n else (90, 109, 111))
    for i, (label, cost) in enumerate((*jobs, ('EAT 1 NIGHTLY', 'SNOW LOCKS 0/1'))):
        x, y = i % 3 * 152, 189 + i // 3 * 33
        p.box(x + 2, y, 150, 31, PINE if i < 5 else RUST)
        p.text(x + 8, y + 4, (f'{i} ' if i < 5 else '') + label, PAPER)
        p.text(x + 8, y + 18, cost, GOLD)


def _journal(p, forecast, day, status, stock, jobs, prefix):
    p.rgb[:] = PAPER
    p.box(0, 0, 168, 255, (239, 218, 172))
    p.box(168, 0, 4, 255, (146, 113, 82))
    for y in range(8, 255, 20):
        p.disk(166, y, 3, INK)
        p.box(165, y - 1, 12, 3, (187, 155, 98))
    p.text(13, 10, status, RUST, 3)
    p.text(13, 32, day)
    for i, sky in enumerate(forecast):
        y = 48 + 41 * i
        if not i:
            p.box(4, y, 154, 38, GOLD)
        p.box(6, y, 150, 1, RUST)
        p.text(53, y + 7, (prefix if not i else '') + sky)
        p.text(53, y + 22, _effect(sky), PINE if sky == 'SUN' else RUST)
        if sky == 'GALE':
            for j in range(3):
                p.line(11, y + 14 + 7 * j, 42 - 4 * j, y + 9 + 7 * j, INK, 2)
        else:
            for dx, dy in ((14, 0), (0, 14), (10, 10), (-10, 10)):
                p.line(26 - dx, y + 19 - dy, 26 + dx, y + 19 + dy, INK, 2)
            if sky == 'SUN':
                p.disk(27, y + 20, 10, RUST)
                p.disk(27, y + 20, 7, GOLD)
    for i, (name, n, cap) in enumerate(zip(NAMES, stock, CAPS)):
        x, y = 186 + (i % 2) * 136, 8 + i // 2 * 32
        p.text(x, y, f'{name}  {n}/{cap}', RUST if not n else INK)
        for j in range(cap):
            p.line(x + 11 * j, y + 24, x + 11 * j + 4, y + 14, PINE if j < n else (204, 190, 158), 3)
    p.box(180, 102, 269, 20, PINE)
    p.text(186, 107, 'JOB', PAPER)
    p.text(333, 107, 'COST / NOTES', PAPER)
    for i, (label, cost) in enumerate(jobs):
        y = 130 + i * 22
        p.text(186, y, f'{i} {label}')
        p.text(333, y, cost, RUST)
        p.box(182, y + 15, 264, 1, (165, 174, 148))
    p.text(186, 239, 'EAT 1 NIGHTLY. SNOW LOCKS 0/1', RUST)

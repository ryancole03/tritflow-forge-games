"""Wild Orchard: one shared gardening action each season."""
import random

import numpy as np

TITLE = 'Wild Orchard'
ACTIONS = tuple(f'{job} {plot}' for job in ('Grow', 'Bees', 'Pick') for plot in 'ABC') + ('Wait',)
STYLES = ('Hillside', 'Root sections')
HELP = ('Fill all fruit and nest goals in 6 years. Grow plants or prunes (+2 base). '
        'Bees on bloom: green next turn, ripe one later (+2 at peak). Pick or let ripe fruit fall for nests and stronger blooms.')
LIMIT = 24
SEASONS = ('SPRING', 'SUMMER', 'FALL', 'WINTER')
BARE, SHOOT, BLOOM, GREEN, RIPE = range(5)
STAGE = ('BARE', 'SHOOT', 'BLOOM', 'GREEN', 'RIPE')


class Game:
    def __init__(self, seed: int):
        rng = random.Random(seed)
        self.stage = rng.sample([BARE, BLOOM, GREEN], 3)
        self.peak = rng.sample(range(4), 3)
        self.need = rng.sample([5, 8, 8], 3)
        self.nest_goal = rng.randint(2, 3)
        self.base = [1, 1, 1]
        self.crop = [0, 0, 0]
        self.nests = self.tick = 0
        self.done = self.won = False
        self.note = 'GROW BARE SOIL OR PRUNE A BLOOM'

    @property
    def score(self):
        return sum(min(c, n) for c, n in zip(self.crop, self.need)) + 3 * min(self.nests, self.nest_goal)

    def yield_now(self, i):
        if self.done:
            return 0
        if self.stage[i] == RIPE:
            return self.base[i] + 2 * (self.tick % 4 == self.peak[i])
        return int(self.stage[i] == GREEN)

    def step(self, action: int):
        if self.done or not isinstance(action, int) or not 0 <= action < len(ACTIONS):
            raise ValueError('invalid orchard action')
        job, i = divmod(action, 3)
        label = 'ABC'[i] + ' '
        old = self.stage.copy()
        self.note = 'WAITED' if job == 3 else label + 'NOT READY'
        if job == 0 and old[i] == BARE:
            self.stage[i] = SHOOT
            self.note = label + 'PLANTED'
        elif job == 0 and old[i] == BLOOM and self.base[i] == 1:
            self.base[i] = 3
            self.note = label + 'PRUNED'
        elif job == 1 and old[i] == BLOOM:
            self.stage[i] = GREEN
            self.note = label + 'POLLINATED'
        elif job == 2 and (amount := self.yield_now(i)):
            self.crop[i] += amount
            self.stage[i], self.base[i] = BLOOM, 1
            self.note = label + f'PICKED +{amount}'

        # New shoots and fruit get a full turn; untouched crops age together.
        for j, stage in enumerate(old):
            if stage != self.stage[j]:
                continue
            if stage == RIPE:
                self.nests += 1
                self.stage[j], self.base[j] = BLOOM, 3
                self.note += '  /  ' + 'ABC'[j] + ' FED BIRDS'
            elif stage in (SHOOT, GREEN):
                self.stage[j] += 1
        self.tick += 1
        self.won = self.nests >= self.nest_goal and all(c >= n for c, n in zip(self.crop, self.need))
        self.done = self.won or self.tick == LIMIT

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown orchard view')
        img = np.empty((280, 456, 3), dtype=np.uint8)
        img[:] = INK if not style else (47, 48, 66)
        season = min(self.tick, LIMIT - 1) % 4
        heading = f'Y{1 + self.tick // 4}/6  {SEASONS[season]}'
        if self.done:
            heading = 'WON' if self.won else 'TIME UP'
        text(img, 10, 10, heading, PAPER, 3)
        for n in range(self.nest_goal):
            x = 187 + 29 * n
            oval(img, x, 23, 11, 4, GOLD)
            if n < self.nests:
                oval(img, x, 16, 8, 6, PAPER)
                oval(img, x+4, 11, 5, 5, PAPER)
                img[10:12, x+5:x+7] = INK
                img[12:15, x+9:x+13] = GOLD
        text(img, 282, 10, f'NESTS {self.nests}/{self.nest_goal}', GOLD, 3)
        if style:
            _sections(img, self)
        else:
            _hills(img, self, season)
        text(img, 10, 239, self.note, GOLD)
        hint = 'GROW 0 1 2    BEES 3 4 5    PICK 6 7 8    WAIT 9'
        if self.done:
            hint = 'ORCHARD THRIVING' if self.won else 'SIX YEARS OVER / GOALS MISSED'
        text(img, 10, 260, hint, PAPER)
        return img


INK, PAPER, GOLD = (28, 51, 53), (255, 247, 216), (255, 204, 92)
WOOD, LEAF, RED = (104, 64, 45), (54, 126, 79), (199, 54, 45)
# Three-bit rows, five per glyph.
_FONT = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/+- ', (
    '25755','65656','34443','65556','74647','74644','34553','55755','72227',
    '11152','55655','44447','57755','57775','25552','65644','25573','65655',
    '34216','72222','55557','55552','55775','55255','55222','71247',
    '75557','26227','71247','71317','55711','74617','64757','71122','75757',
    '75713','11244','02720','00700','00000')))


def text(img, x, y, message, color, size=2):
    for char in message:
        for row, bits in enumerate(_FONT[char]):
            for col in range(3):
                if int(bits) & (4 >> col):
                    u, v = x + col * size, y + row * size
                    img[v:v+size, u:u+size] = color
        x += 4 * size


def oval(img, x, y, w, h, color):
    yy, xx = np.ogrid[-h:h+1, -w:w+1]
    img[y-h:y+h+1, x-w:x+w+1][xx*xx*h*h + yy*yy*w*w <= w*w*h*h] = color


def _bud(img, x, y, stage, r):
    if stage == BLOOM:
        for dx, dy in ((-1, 0), (1, 0), (0, 1), (0, -1)):
            oval(img, x+dx*r, y+dy*r, r, r, (255, 210, 218))
        oval(img, x, y, r, r, GOLD)
    else:
        img[y-r-4:y, x-1:x+2] = WOOD
        oval(img, x, y, r+1, r+1, INK)
        oval(img, x, y, r, r, RED if stage == RIPE else (181, 226, 72))
        oval(img, x-r//3, y-r//3, 2, 2, PAPER)


def _hills(img, g, season):
    sky, grass, leaves = (
        ((153, 222, 229), (130, 184, 95), (56, 147, 99)),
        ((107, 192, 225), (175, 199, 92), (30, 123, 79)),
        ((255, 203, 144), (199, 153, 81), (205, 103, 42)),
        ((178, 200, 222), (231, 237, 231), (75, 121, 136)))[season]
    img[35:232] = sky
    oval(img, 144, 64, 18, 18, PAPER)
    for x, y in ((46, 56), (296, 71), (400, 53)):
        oval(img, x, y, 29, 6, PAPER)
        oval(img, x+6, y-5, 13, 8, PAPER)
    for x in range(456):
        img[97 + abs(x % 225 - 112)//4:150, x] = (93, 148, 129)
        img[122 + abs(x % 150 - 75)//5:232, x] = grass
    img[131:134] = PAPER
    img[127:143, 7::17] = PAPER
    for i, stage in enumerate(g.stage):
        x = 76 + i * 152
        oval(img, x, 151, 51, 9, WOOD)
        if stage == BARE:
            for k in (-22, 0, 22):
                oval(img, x+k, 148, 8, 3, (154, 100, 62))
        elif stage == SHOOT:
            img[128:151, x-2:x+2] = LEAF
            for dx in (-10, 10):
                oval(img, x+dx, 131+dx//2, 11, 6, LEAF)
        else:
            img[96:152, x-7:x+8] = WOOD
            img[118:148, x-4:x-1] = (173, 117, 73)
            oval(img, x, 102, 53, 30, INK)
            for dx, dy in ((-27, 101), (27, 101), (0, 86)):
                oval(img, x+dx, dy, 30, 28, leaves)
                oval(img, x+dx-6, dy-18, 13, 4, grass)
                _bud(img, x+dx, dy+3, stage, 5 if stage == BLOOM else 6 if stage == GREEN else 10)
        img[163:228, x-72:x+72] = PAPER
        text(img, x-64, 169, f'{"ABC"[i]} {g.crop[i]}/{g.need[i]}', INK, 3)
        text(img, x-64, 188, f'{STAGE[stage]}   PICK {g.yield_now(i)}', RED if stage == RIPE else INK)
        text(img, x-64, 202, f'PEAK {SEASONS[g.peak[i]]}', INK)
        text(img, x-64, 215, f'BASE {g.base[i]}', LEAF)


def _sections(img, g):
    for i, stage in enumerate(g.stage):
        y = 67 + i * 66
        img[y-31:y+31] = (233, 225, 196)
        img[y-31:y+31, :92] = (104, 66, 56)
        img[y-31:y+31, 87:93] = LEAF
        for k in range(13):
            oval(img, 6+k*6, y-24+(k*23)%47, 2, 1, (175, 124, 81))
        if stage:
            length = 26 if stage == SHOOT else 74
            for k in range(length):
                for slope in (-1, 0, 1):
                    v = y + slope * (k//3) + (k//5)%2
                    img[v-1:v+2, 86-k:90-k] = GOLD if g.base[i] == 3 else PAPER
            img[y-2:y+3, 90:96+length] = LEAF
            for k in range(1 if stage == SHOOT else 3):
                oval(img, 108+16*k, y+(-10 if k%2 else 10), 11, 8, LEAF)
        if stage >= BLOOM:
            oval(img, 185, y, 28, 28, INK)
            _bud(img, 185, y, stage, 10 if stage == BLOOM else 13 if stage == GREEN else 21)
        text(img, 225, y-23, f'{"ABC"[i]}  {STAGE[stage]}', INK, 3)
        text(img, 365, y-23, f'{g.crop[i]}/{g.need[i]}', LEAF, 3)
        text(img, 225, y-2, f'BASE {g.base[i]}   PEAK {SEASONS[g.peak[i]]}', INK)
        text(img, 225, y+14, f'PICK {g.yield_now(i)}', RED)
        for k in range(g.need[i]):
            u = 312 + k*16
            img[y+14:y+24, u:u+13] = LEAF if k < g.crop[i] else (168, 152, 130)

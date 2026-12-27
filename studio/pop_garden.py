"""Pop Garden: a pair of blooms, one touch per beat."""
from dataclasses import dataclass
from random import Random

import numpy as np

TITLE = 'Pop Garden'
ACTIONS = ('Wait', 'Pick 1', 'Pick 2', 'Pick 3', 'Pick 4', 'Pick 5')
NEUTRAL = 0
STYLES = ('Clay cutaway', 'Petal scope')
HELP = ('Reach 75. Pick open flowers (1-5) in two beats. High bee? Pick now! '
        'Low bee? Wait (0) or pick another. Avoid X. Misses and errors break combos. Three bee hits lose.')
LIMIT = 48
GOAL = 75


@dataclass
class Flower:
    born: int
    opens: int
    visit: int = -1
    decoy: bool = False
    picked: bool = False

    def stage(self, beat):
        if self.picked or beat < self.born:
            return 'empty'
        if self.decoy:
            return 'decoy'
        if beat < self.opens:
            return 'bud'
        if beat >= self.opens + 2:
            return 'empty'
        return 'bee' if self.visit == beat else 'open'


def _bed(rng):
    plants = [Flower(0, 0, decoy=True)]
    for start in (1, rng.choice((3, 4))):
        pair = [Flower(start - 1, start), Flower(start, start)]
        rng.choice(pair).visit = start + rng.choice((0, 1, 1, 1))
        plants.extend(pair)
    rng.shuffle(plants)
    return plants


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        self.beds = [_bed(rng) for _ in range(LIMIT // 6)]
        self.done = self.won = False
        self.tick = self.score = 0
        self.multiplier, self.bees = 1, 3
        self.feedback = 'WAIT FOR BLOOM'

    @property
    def bed(self):
        return self.beds[min(self.tick, LIMIT - 1) // 6]

    @property
    def beat(self):
        return min(self.tick, LIMIT - 1) % 6

    def step(self, action: int):
        if self.done or type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError('invalid pick or finished game')
        self.feedback = 'WAIT'
        if action:
            flower = self.bed[action - 1]
            stage = flower.stage(self.beat)
            if stage == 'open':
                flower.picked = True
                self.feedback = f'POP +{self.multiplier}'
                self.score += self.multiplier
                self.multiplier = min(3, self.multiplier + 1)
            else:
                self.feedback = stage.upper()
                self.multiplier = 1
                if stage == 'bee':
                    self.bees -= 1
                    self.feedback = 'BEE HIT'
        if any(not f.picked and not f.decoy and f.opens + 1 == self.beat for f in self.bed):
            self.multiplier = 1
            if self.feedback != 'BEE HIT':
                self.feedback = 'MISSED'
        self.tick += 1
        self.won = self.score >= GOAL
        self.done = self.won or not self.bees or self.tick == LIMIT
        if self.done:
            self.feedback = 'WIN' if self.won else ('TIME UP' if self.bees else 'NO BEES')

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown style')
        img = np.empty((280, 450, 3), np.uint8)
        ink, light = ((12, 25, 51), (161, 255, 224)) if style else ((68, 39, 54), (255, 244, 191))
        img[:] = ink
        if style:
            img[36:243] = (7, 16, 35)
            img[40:243:10] = img[36:243, ::10] = (20, 43, 68)
            centres = [(80, 102), (225, 102), (370, 102), (152, 201), (298, 201)]
        else:
            img[36:190] = (149, 220, 226)
            for x, y in ((28, 73), (159, 60), (389, 88)):
                _oval(img, x, y, 28, 9, (255, 249, 226))
                _oval(img, x + 6, y - 7, 13, 9, (255, 249, 226))
            for x in (99, 225, 350):
                _oval(img, x, 182, 99, 43, (98, 176, 129))
            img[183:243] = (130, 72, 57)
            img[183:191] = (223, 142, 83)
            centres = [(49 + 88 * i, 131) for i in range(5)]
        for n, ((x, y), f) in enumerate(zip(centres, self.bed), 1):
            stage = f.stage(self.beat)
            if style:
                img[y:y+2, x-35:x+36] = (49, 121, 142)
                nx, ny = x - 53, y
                img[ny-14:ny+15, nx-11:nx+12] = light
            else:
                for k in (-1, 1):
                    _line(img, x, 187, x + 29*k, 232, (207, 120, 76), 2)
                    _oval(img, x + 11*k, 172, 14, 6, (26, 116, 86))
                if stage != 'empty':
                    img[y:181, x-4:x+4] = (31, 126, 75)
                nx, ny = x, 214
                _oval(img, nx, ny+3, 19, 19, ink)
                _oval(img, nx, ny, 18, 18, light)
            _text(img, nx, ny, str(n), ink, 4)
            if stage == 'empty':
                continue
            _flower(img, x, y, stage, style)
            if stage in ('open', 'bee'):
                for i in range(f.opens + 2 - self.beat):
                    dx = x + 11*i - 5
                    _oval(img, dx, y+34, 5, 5, ink)
                    _oval(img, dx, y+34, 3, 3, light)
                if stage == 'bee':
                    _bee(img, x, y, style)
                elif f.visit == self.beat + 1:
                    _bee(img, x, y - 51, style)
                    for k in (-1, 1):
                        _line(img, x + k*7, y-36, x, y-29, (255, 109, 72) if style else ink, 2)
        hud = f'PTS {self.score:02}/75  X{self.multiplier}  BEES {self.bees}  T {LIMIT-self.tick:02}'
        _text(img, 225, 18, hud, light, 3)
        _text(img, 125, 261, self.feedback, light, 3)
        img[255:267, 235:430] = (116, 108, 119)
        img[255:267, 235:235+195*min(self.score, GOAL)//GOAL] = (255, 195, 65)
        return img


def _oval(img, x, y, w, h, colour):
    j, i = np.ogrid[-h:h+1, -w:w+1]
    img[y-h:y+h+1, x-w:x+w+1][(i*h)**2 + (j*w)**2 <= (h*w)**2] = colour


def _line(img, x, y, u, v, colour, width=1):
    n = max(abs(x-u), abs(y-v)) + 1
    xs, ys = np.linspace(x, u, n, dtype=int), np.linspace(y, v, n, dtype=int)
    for d in range(-width, width+1):
        img[ys+d, xs] = img[ys, xs+d] = colour


def _flower(img, x, y, stage, scope):
    bud = stage == 'bud'
    if scope:
        if bud:
            for k in (-1, 1):
                _line(img, x + k*14, y, x, y-24, (105, 164, 255), 2)
            return
        a = np.linspace(0, 2*np.pi, 300)
        r = 19 + 8*np.cos(6*a)
        u, v = np.rint(r*np.cos(a)).astype(int), np.rint(r*np.sin(a)).astype(int)
        for d in range(-2, 3):
            img[y+v+d, x+u] = img[y+v, x+u+d] = (68, 255, 211)
        _oval(img, x, y, 6, 6, (201, 255, 240))
    elif bud:
        _oval(img, x, y, 13, 21, (35, 127, 84))
        _oval(img, x, y-6, 8, 13, (170, 219, 102))
    else:
        for i, j in ((18, 0), (-18, 0), (9, 15), (-9, 15), (9, -15), (-9, -15)):
            _oval(img, x+i, y+j+2, 12, 12, (159, 54, 83))
            _oval(img, x+i, y+j, 11, 11, (249, 109, 130))
            _oval(img, x+i-3, y+j-4, 4, 3, (255, 176, 155))
        _oval(img, x, y, 12, 12, (255, 202, 59))
        _oval(img, x-3, y-4, 5, 3, (255, 239, 155))
    if stage == 'decoy':
        for k in (-1, 1):
            _line(img, x-18, y-18*k, x+18, y+18*k, (29, 17, 41), 5)
            _line(img, x-18, y-18*k, x+18, y+18*k, (255, 76, 67) if scope else (255, 249, 232), 2)


def _bee(img, x, y, scope):
    dark = (36, 24, 46)
    for k in (-1, 1):
        if scope:
            _line(img, x+k*18, y-12, x, y, (239, 249, 255), 2)
            _line(img, x+k*18, y-12, x+k*18, y, (239, 249, 255), 2)
        else:
            _oval(img, x+k*8, y-8, 9, 8, dark)
            _oval(img, x+k*8, y-8, 7, 6, (248, 253, 255))
    _oval(img, x, y+2, 19, 11, dark)
    for i in (-11, -2):
        img[y-5:y+10, x+i:x+i+5] = (255, 201, 41)
    _oval(img, x+10, y, 3, 3, (255, 255, 255))


# Three bits per row, five rows per glyph.
_FONT = dict(zip('0123456789/+ ABCDEFHILMNOPRSTUWXY', (
    '75557','26227','71747','71717','55711','74717','74757','71111','75757','75717',
    '11244','02720','00000','25755','65656','74447','65556','74647','74644','55755',
    '72227','44447','57755','57555','75557','75744','65655','74717','72222','55557','55775',
    '55255','55222')))


def _text(img, x, y, text, colour, size):
    x -= (4*len(text)-1)*size//2
    y -= 5*size//2
    for char in text:
        for row, bits in enumerate(_FONT[char]):
            for col in range(3):
                if int(bits) & (4 >> col):
                    i, j = x + col*size, y + row*size
                    img[j:j+size, i:i+size] = colour
        x += 4*size

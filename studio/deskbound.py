"""Deskbound: a fictional desktop entirely inside the simulation."""
import random

import numpy as np

TITLE = 'Deskbound'
ACTIONS = ('Tab', 'Up', 'Down', 'Cut', 'Copy', 'Paste')
STYLES = ('Retro', 'Tiles')
HELP = ('Tab cycles windows. Up/Down pick a row. Match FILE to NEED. Cut then Paste '
        'swaps with occupied files. Copy duplicates into blanks only; Copy again '
        'cancels. Fill all 9 before moves run out.')
LIMIT = 72
WINDOWS = ('ART', 'INK', 'WEB')


class Game:
    def __init__(self, seed: int):
        rng = random.Random(seed)
        names = list(_ICONS)
        rng.shuffle(names)
        singles, shared = names[:3], names[3:]
        sources = rng.sample(shared, 3)
        rotation = rng.choice((-1, 1))
        self.files, self.needs = [], []
        for i in range(3):
            pair = rng.sample([shared[i], shared[i - 1]], 2)
            rows = [(singles[i], singles[(i + rotation) % 3]),
                    (pair[0], sources[i]), (pair[1], '')]
            rng.shuffle(rows)
            for need, file in rows:
                self.files.append(file)
                self.needs.append(need)
        self.focus = rng.randrange(3)
        self.rows = [rng.randrange(3) for _ in WINDOWS]
        self.clip = ''
        self.copied = False
        self.note = 'MATCH FILE TO NEED'
        self.tick = 0
        self.done = self.won = False

    @property
    def score(self):
        return sum(a == b for a, b in zip(self.files, self.needs))

    def step(self, action: int):
        if self.done:
            raise RuntimeError('desk closed')
        if not isinstance(action, int) or action not in range(len(ACTIONS)):
            raise ValueError('invalid command')
        i = 3 * self.focus + self.rows[self.focus]
        file = self.files[i]
        if action == 0:
            self.focus = (self.focus + 1) % 3
            self.note = 'FOCUS ' + WINDOWS[self.focus]
        elif action in (1, 2):
            self.rows[self.focus] = (i + (-1 if action == 1 else 1)) % 3
            self.note = 'ROW ' + str(self.rows[self.focus] + 1)
        elif action == 5:
            if not self.clip:
                self.note = 'CLIP IS EMPTY'
            elif self.copied and file:
                self.note = 'COPY NEEDS A BLANK'
            else:
                self.files[i], self.clip = self.clip, file
                self.copied = False
                self.note = 'SWAPPED OUT ' + file if file else 'FILE PASTED'
        elif action == 4 and self.copied:
            self.clip, self.copied = '', False
            self.note = 'COPY CANCELLED'
        elif self.clip:
            self.note = 'PASTE FIRST'
        elif not file:
            self.note = 'BLANK ROW'
        elif action == 3:
            self.clip, self.files[i] = file, ''
            self.note = 'CUT TO CLIP'
        elif self.files.count(file) == self.needs.count(file):
            self.note = 'ENOUGH OF THIS FILE'
        else:
            self.clip, self.copied = file, True
            self.note = 'PASTE INTO A BLANK'
        self.tick += 1
        self.won = self.score == 9
        self.done = self.won or self.tick == LIMIT
        if self.done:
            self.note = 'ALL FILES MATCH' if self.won else 'OUT OF MOVES'

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('unknown style')
        img = np.empty((284, 456, 3), np.uint8)
        img[:] = NAVY if style else (37, 127, 132)
        if style:
            for w in range(3):
                _tile(img, self, w)
        else:
            img[::6, ::6] = (78, 166, 162)
            for depth in range(3):
                _window(img, self, (self.focus + depth + 1) % 3, depth)
        img[:30] = img[248:] = NAVY
        _text(img, 10, 9, 'DESKBOUND', GOLD)
        _text(img, 168, 9, f'{self.score}/9 FILED', MINT)
        _text(img, 349, 9, f'{LIMIT - self.tick:02} MOVES', WHITE)
        mode = 'COPY' if self.copied else 'CUT'
        label = mode + ' ' + self.clip if self.clip else 'EMPTY'
        img[254:278, 8:169] = GOLD if self.clip else WHITE
        _text(img, 16, 260, 'CLIP ' + label, NAVY)
        _text(img, 184, 260, self.note, MINT if self.won else WHITE)
        return img


NAVY, WHITE = (20, 29, 53), (248, 248, 231)
MINT, GOLD, BLUE = (125, 246, 195), (255, 210, 100), (46, 65, 157)
# Original four-column type and eight-column document stamps, one mask per row.
_TYPE = {
    'A':'699f99', 'B':'e9e99e', 'C':'788887', 'D':'e9999e', 'E':'f8e88f',
    'F':'f8e888', 'G':'788b97', 'H':'99f999', 'I':'f6666f', 'J':'711196',
    'K':'9acaa9', 'L':'88888f', 'M':'9ff999', 'N':'9ddbb9', 'O':'699996',
    'P':'e99e88', 'Q':'6999b7', 'R':'e99ea9', 'S':'78611e', 'T':'f66666',
    'U':'999996', 'V':'999966', 'W':'999ff9', 'X':'996699', 'Y':'996666',
    'Z':'f1248f', '0':'699996', '1':'262227', '2':'e1168f', '3':'e1611e',
    '4':'99f111', '5':'f8e11e', '6':'68e996', '7':'f11244', '8':'696996',
    '9':'699711', '/':'112488', ' ':'000000', '-':'00f000', '>':'842248', '=':'0f00f0',
}
_ICONS = {
    'SUN': ('81423c3c3c3c4281', GOLD), 'FIR': ('183c187e3cff1818', MINT),
    'GEM': ('3c7eff7e3c180000', (227, 163, 255)), 'SEA': ('00336600cc9900ff', (111, 203, 255)),
    'FOX': ('81c3ffdb7e3c1800', (255, 140, 94)), 'BEE': ('6699663cff3cff18', (255, 241, 123)),
}


def _mask(code, size):
    data = np.frombuffer(bytes.fromhex(code), np.uint8)
    return np.unpackbits(data).reshape(-1, size).astype(bool)


_FONT = {k: _mask(v, 4) for k, v in _TYPE.items()}


def _text(img, x, y, text, color, scale=2):
    for char in text:
        mask = _FONT[char].repeat(scale, 0).repeat(scale, 1)
        img[y:y + 6*scale, x:x + 4*scale][mask] = color
        x += 5*scale


def _stamp(img, x, y, name, scale):
    if name:
        code, color = _ICONS[name]
        mask = _mask(code, 8).repeat(scale, 0).repeat(scale, 1)
        img[y:y + 8*scale, x:x + 8*scale][mask] = color


def _window(img, g, w, depth):
    x, y = 8 + depth*120, 38 + depth*17
    active = w == g.focus
    img[y+4:y+173, x+4:x+202] = NAVY
    img[y:y+169, x:x+198] = WHITE
    img[y+2:y+167, x+2:x+196] = (204, 212, 217)
    img[y+4:y+26, x+4:x+194] = BLUE if active else (71, 84, 101)
    img[y+10:y+21, x+11:x+28] = GOLD
    img[y+8:y+12, x+11:x+19] = GOLD
    _text(img, x+35, y+9, WINDOWS[w], WHITE)
    for j in (155, 175):
        img[y+8:y+22, x+j:x+j+14] = WHITE
        img[y+11:y+19, x+j+3:x+j+11] = NAVY
    _text(img, x+17, y+33, 'FILE', NAVY)
    _text(img, x+72, y+33, 'NEED', NAVY)
    for row in range(3):
        i, top = w*3 + row, y+51 + row*37
        file, need = g.files[i], g.needs[i]
        chosen = row == g.rows[w]
        img[top:top+33, x+6:x+115] = BLUE if active and chosen else MINT if file == need else WHITE
        ink = WHITE if active and chosen else NAVY
        if chosen:
            _text(img, x+8, top+10, '>', ink)
        _text(img, x+22, top+10, file or '---', ink)
        _text(img, x+56, top+10, '=' if file == need else '/', ink)
        _text(img, x+77, top+10, need, ink)
    if active:
        name = g.files[w*3 + g.rows[w]]
        img[y+34:y+158, x+122:x+190] = WHITE
        img[y+40:y+131, x+127:x+185] = NAVY
        img[y+46:y+49, x+134:x+176] = GOLD
        _stamp(img, x+132, y+61, name, 6)
        _text(img, x+142, y+138, name or '---', BLUE)


def _tile(img, g, w):
    x = 8 + 149*w
    active = w == g.focus
    edge = GOLD if active else (90, 106, 139)
    img[36:241, x:x+141] = edge
    img[65:239, x+2:x+139] = NAVY
    _text(img, x+12, 42, WINDOWS[w], NAVY if active else WHITE, 3)
    if active:
        _text(img, x+80, 45, 'FOCUS', NAVY)
    for row in range(3):
        i, top = w*3 + row, 70 + 56*row
        file, need = g.files[i], g.needs[i]
        chosen = row == g.rows[w]
        img[top:top+51, x+6:x+135] = (44, 63, 90) if file != need else (24, 91, 83)
        if chosen:
            img[top:top+51, x+6:x+11] = edge
            _text(img, x+14, top+19, '>', edge)
        _stamp(img, x+25, top+7, file, 2)
        _text(img, x+48, top+7, file or '---', WHITE, 3)
        if file == need:
            _text(img, x+106, top+10, 'OK', MINT)
        _text(img, x+26, top+32, 'NEED ' + need, GOLD if chosen and active else WHITE)

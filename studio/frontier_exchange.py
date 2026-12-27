"""Frontier Exchange: the three-day caravan market."""

from random import Random

import numpy as np

TITLE = 'Frontier Exchange'
ACTIONS = ('Tea', 'Tea +2', 'Tea +4', 'Silk', 'Silk +2', 'Silk +4', 'Take')
STYLES = ('Painted bazaar', 'Trade ledger')
HELP = ('Earn 80 in 13 moves. Sell one item per visit. Each buyer pays list +4 for a '
        'favorite, +0 or +2 otherwise. Ask too high? Take their counter or try once more. '
        'Save stock for price jumps.')
LIMIT = 13
GOAL = 80
BUYERS = ('MIRA', 'TAO', 'ZEV')
GOODS = ('TEA', 'SILK')


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        self.stock = rng.sample([4, 5], 2)
        self.prices = [(5, 5), (9, 4), (4, 6)]
        if rng.randrange(2):
            self.prices = [pair[::-1] for pair in self.prices]
        if rng.randrange(2):
            self.prices[1:] = self.prices[:0:-1]
        self.queue = [i for _ in range(3) for i in rng.sample(range(3), 3)]
        self.favorite = rng.sample([0, 1, rng.randrange(2)], 3)
        self.extra = [rng.choice((0, 2)) for _ in BUYERS]
        self.known = [None] * 3
        self.other = [None] * 3
        self.counter = None
        self.message = 'ASK LIST OR ADD A PREMIUM'
        self.tick = self.visit = self.score = 0
        self.done = self.won = False

    @property
    def buyer(self):
        return self.queue[min(self.visit, 8)]

    @property
    def day(self):
        return min(self.visit, 8) // 3

    def step(self, action: int):
        if self.done:
            raise RuntimeError('market closed')
        if type(action) is not int or not 0 <= action < len(ACTIONS):
            raise ValueError(action)
        self.tick += 1
        if action == 6:
            if self.counter is None:
                self.message = 'NO COUNTER TO TAKE'
            else:
                self._sell(*self.counter)
        else:
            good, level = divmod(action, 3)
            if not self.stock[good]:
                self.message = GOODS[good] + ' SOLD OUT'
            else:
                self._offer(good, level * 2)
        self.won = self.score >= GOAL
        self.done = self.won or self.tick == LIMIT or self.visit == 9

    def _offer(self, good, premium):
        i = self.buyer
        cap = 4 if self.favorite[i] == good else self.extra[i]
        price = self.prices[self.day][good]
        if premium > cap:
            self.known[i], self.other[i] = 1 - good, cap
            if self.counter is None:
                self.counter = (good, price + cap)
                self.message = 'FINAL BID'
            else:
                self.message = BUYERS[i] + ' WALKED AWAY'
                self.counter = None
                self.visit += 1
        else:
            if premium == 4:
                self.known[i] = good
            elif premium == 2 and self.known[i] == 1 - good:
                self.other[i] = 2
            self._sell(good, price + premium)

    def _sell(self, good, price):
        self.message = f'{BUYERS[self.buyer]} PAID {price} FOR {GOODS[good]}'
        self.stock[good] -= 1
        self.score += price
        self.counter = None
        self.visit += 1

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError(style)
        image = np.empty((284, 456, 3), dtype=np.uint8)
        image[:] = INK
        status = (f'COINS {self.score}/{GOAL}  MOVES {LIMIT-self.tick}  '
                  f'DAY {self.day+1}/3  VISIT {min(self.visit+1, 9)}/9')
        _text(image, 14, 7, status, GOLD)
        if style == 0:
            _bazaar(image, self)
        else:
            _ledger(image, self)
        message = self.message
        if self.done:
            message = ('GOAL MET' if self.won else 'CLOSED') + ' / ' + message
        elif self.counter is not None:
            good, price = self.counter
            message = f'6 TAKE {GOODS[good]} {price} OR REBID / {message}'
        _text(image, 228 - 5 * len(message), 262 if style else 155, message, GOLD)
        return image


INK = (37, 34, 54)
GOLD = (255, 218, 128)
PAPER = (255, 240, 201)
RED = (142, 47, 43)
JADE = (15, 87, 83)

# Four pixels per row, six rows per glyph, drawn at double size.
_ROWS = {
    'A':'699f99', 'B':'e9e99e', 'C':'788887', 'D':'e9999e', 'E':'f8e88f',
    'F':'f8e888', 'G':'788b97', 'H':'999f99', 'I':'e4444e', 'J':'311196',
    'K':'9acaa9', 'L':'88888f', 'M':'9ff999', 'N':'9ddbb9', 'O':'699996',
    'P':'e99e88', 'Q':'6999b7', 'R':'e99ea9', 'S':'78611e', 'T':'f44444',
    'U':'999996', 'V':'999966', 'W':'999ff9', 'X':'996699', 'Y':'996444',
    'Z':'f1248f', '0':'699996', '1':'4c444e', '2':'69168f', '3':'e1611e',
    '4':'99f111', '5':'f8e11e', '6':'68e996', '7':'f12244', '8':'696996',
    '9':'699716', '?':'691202', '/':'112488', '+':'044e40', '-':'000e00',
}
_GLYPH = {k: np.kron([[int(row, 16) & bit for bit in (8, 4, 2, 1)] for row in rows],
                     np.ones((2, 2), int)).astype(bool) for k, rows in _ROWS.items()}


def _text(im, x, y, label, color=INK):
    for ch in label:
        if ch != ' ':
            im[y:y+12, x:x+8][_GLYPH[ch]] = color
        x += 10


def _notes(g, i):
    fav = '?' if g.known[i] is None else GOODS[g.known[i]]
    other = '?' if g.other[i] is None else f'+{g.other[i]}'
    return fav, other


def _route(g, day):
    return ' '.join(BUYERS[i][0] for i in g.queue[day*3:day*3+3])


def _bazaar(im, g):
    # Sunset, stepped rooftops and a canvas awning.
    im[27:148] = np.linspace((243, 147, 100), (255, 227, 150), 121)[:, None, :]
    y, x = np.ogrid[27:148, :456]
    im[27:148][(x-265)**2 + (y-80)**2 < 24**2] = (255, 239, 175)
    for i in range(19):
        left, top = i * 24, 85 + i * 17 % 27
        im[top:148, left:left+24] = (201, 107, 78)
        im[top+6:top+14, left+6:left+11] = RED
    for i in range(19):
        left = 24 * i
        cloth = (193, 57, 47) if i % 2 else PAPER
        im[27:44, left:left+24] = cloth
        im[44:48, left+3:left+21] = cloth
        im[48:50, left+6:left+18] = cloth
    # Buyer portrait: turban, face, robe, clasp.
    i = g.buyer
    robe = (JADE, RED, (81, 61, 131))[i]
    skin = ((184, 101, 66), (242, 166, 113), (128, 70, 51))[i]
    im[27:148][(x-228)**2 + (y-144)**2 < 45**2] = robe
    im[72:108, 205:251] = skin
    im[105:112, 212:244] = skin
    im[85:91, 213:219] = im[85:91, 237:243] = INK
    im[100:103, 222:234] = RED
    im[57:81, 200:256] = im[52:61, 210:246] = robe
    im[70:76, 198:258] = im[113:121, 224:232] = GOLD
    im[65:78, 221+i*8:231+i*8] = robe
    im[124:145, 181:275] = INK
    _text(im, 228-5*len(BUYERS[i]), 129, BUYERS[i], PAPER)
    for good, left in enumerate((10, 306)):
        im[54:144, left:left+140] = RED
        im[57:141, left+3:left+137] = PAPER
        _text(im, left+10, 63, f'{GOODS[good]:4} STOCK {g.stock[good]}', JADE)
        for j, name in enumerate(('LIST', '+2', '+4')):
            price = g.prices[g.day][good] + 2*j
            _text(im, left+10, 85+19*j, f'{3*good+j}  {name:4}  {price:2}')
    im[175:284, :226] = PAPER
    im[175:284, 230:] = (255, 220, 158)
    _text(im, 9, 183, 'BUYER   FAV   OTHER', RED)
    _text(im, 236, 183, 'DAY TEA SILK  QUEUE', RED)
    for d, (tea, silk) in enumerate(g.prices):
        sy = 209 + 26*d
        fav, other = _notes(g, d)
        if d == i:
            im[sy-5:sy+17, :226] = GOLD
        _text(im, 9, sy, f'{BUYERS[d]:8}{fav:6}{other}')
        if d == g.day:
            im[sy-5:sy+17, 230:] = JADE
        _text(im, 236, sy, f' {d+1}   {tea}    {silk}    {_route(g, d)}', PAPER if d == g.day else INK)


def _ledger(im, g):
    # Ruled daybook with punched copper binding and a boxed invoice.
    im[27:251, 9:447] = (247, 246, 220)
    im[27:251, 16:18] = RED
    for y in range(37, 243, 25):
        im[y:y+7, 3:23] = (158, 101, 50)
        im[y:y+3, 3:23] = GOLD
    for i, name in enumerate(BUYERS):
        x = 29 + i*139
        fav, other = _notes(g, i)
        im[34:55, x:x+132] = JADE if i == g.buyer else INK
        _text(im, x+8, 39, name + (' / NOW' if i == g.buyer else ''), PAPER)
        _text(im, x+8, 63, 'FAV   ' + fav)
        _text(im, x+8, 81, 'OTHER ' + other)
    im[101:103, 28:440] = JADE
    _text(im, 31, 112, 'DAY TEA SILK ORDER', JADE)
    for d, (tea, silk) in enumerate(g.prices):
        y = 142 + d*37
        im[y-9:y-8, 29:215] = JADE
        if d == g.day:
            im[y-6:y+20, 29:215] = GOLD
        _text(im, 31, y, f' {d+1}   {tea}    {silk}   {_route(g, d)}')
    im[110:242, 224:439] = INK
    im[112:240, 226:437] = PAPER
    _text(im, 235, 119, 'ASK    TEA    SILK', RED)
    _text(im, 235, 142, f'STOCK   {g.stock[0]}      {g.stock[1]}', JADE)
    for j, label in enumerate(('LIST', '+2', '+4')):
        y = 167 + j*27
        im[y-7:y-6, 227:437] = (202, 170, 130)
        _text(im, 235, y, label)
        for good, x in enumerate((289, 362)):
            im[y-3:y+15, x:x+16] = JADE
            _text(im, x+4, y, str(good*3+j), PAPER)
            _text(im, x+23, y, f'{g.prices[g.day][good] + 2*j:2}')

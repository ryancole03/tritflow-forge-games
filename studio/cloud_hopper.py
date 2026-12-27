"""Cloud Hopper: commit to an arc between independently phased lifts."""

from random import Random

import numpy as np

TITLE = 'Cloud Hopper'
ACTIONS = ('Ride', 'Hop', 'Leap')
NEUTRAL = 0
STYLES = ('Pixel Peaks', 'Lift Works')
HELP = ('Reach the flag! Hop 1 gap (3 ticks) or Leap 2 (5). Ride to line up: land '
        'within 2 notches of launch height. Lifts move 1 notch/tick and bounce. '
        'No steering in air. 3 misses or timeout loses.')
LIMIT = 80


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        self.phases = tuple(rng.randrange(36) for _ in range(6))
        self.tick = self.deck = self.jump = self.left = 0
        self.hearts = 3
        self.launch = self.level(0)
        self.feedback = ''
        self.done = self.won = False

    @property
    def score(self):
        return self.deck

    def level(self, i, ahead=0):
        return 18 - abs((self.phases[i] + self.tick + ahead) % 36 - 18)

    def step(self, action: int):
        if self.done or not isinstance(action, (int, np.integer)) or action not in range(3):
            raise ValueError('Invalid action or game over')
        if not self.left and action:
            self.launch = self.level(self.deck)
            self.jump = int(action)
            self.left = 2 * self.jump + 1
        self.tick += 1
        self.feedback = ''
        if self.left:
            self.left -= 1
            if not self.left:
                target = self.deck + self.jump
                if target <= 5 and abs(self.level(target) - self.launch) <= 2:
                    self.deck = target
                    self.feedback = 'SAFE'
                else:
                    self.hearts -= 1
                    self.feedback = 'MISS'
                self.jump = 0
        self.won = self.deck == 5
        self.done = self.won or not self.hearts or self.tick >= LIMIT

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError('Unknown style')
        img = np.empty((280, 450, 3), dtype=np.uint8)
        if style:
            img[:] = (13, 35, 60)
            img[::12] = img[:, ::12] = (20, 53, 83)
            x0, dx, top = 44, 71, 72
        else:
            _peaks(img)
            x0, dx, top = 38, 72, 78
        x = x0 + self.deck * dx
        y = top + 8 * (self.launch if self.left else self.level(self.deck))
        ink = (255, 223, 82) if style else (106, 39, 83)
        for i in range(6):
            cx = x0 + i * dx
            level = self.level(i)
            cy = top + level * 8
            if style:
                _shaft(img, cx, top, cy)
            else:
                _cloud(img, cx, cy)
            for j in range(19):
                w = 6 if j % 3 == 0 else 3
                h = top + 8*j
                img[h:h+2, cx+23:cx+23+w] = (125, 199, 219) if style else (48, 81, 124)
            direction = self.level(i, 1) - level
            if style:
                for j in range(-5, 6):
                    h = cy + 2 + direction * (3 - abs(j))
                    img[h:h+3, cx-27+j] = img[h+6:h+9, cx-27+j] = ink
            else:
                for j in range(6):
                    h = cy + 4 + direction * (5 - j)
                    img[h:h+1, cx-26-j:cx-25+j] = ink
                img[cy:cy+9, cx-27:cx-24] = ink
            if i == 5:
                img[cy-35:cy, cx+12:cx+15] = ink
                for j in range(14):
                    img[cy-35+j, cx+15:cx+32-abs(j-7)] = (255, 75, 71)

        span = self.jump if self.left else min(2, 5 - self.deck)
        end = min(445, x + span * dx + 6)
        if span:
            if not style:
                img[y:y+2, x+5:end:4] = ink
                img[y-16:y+18, end:end+2] = ink
            for h in (y-16, y+16):
                if style:
                    img[h:h+1, x:end:2] = ink
                img[h:h+2, end-6:end+2] = ink
        if self.left:
            duration = 2 * self.jump + 1
            elapsed = duration - self.left
            x += round(dx * self.jump * elapsed / duration)
            y -= round(160 * elapsed * self.left / duration**2)
        _pilot(img, x, y, style)
        status = self.feedback or 'RIDE'
        if self.done:
            status = 'WIN' if self.won else 'LOST'
        elif self.left:
            status = ('HOP ' if self.jump == 1 else 'LEAP ') + str(self.left)
        _panel(img, LIMIT - self.tick, self.hearts, status, style)
        return img


def _peaks(img):
    for y in range(0, 250, 10):
        img[y:y+10] = (78 + y//2, 160 + y//3, 243)
    row, col = np.ogrid[:280, :450]
    img[(col-339)**2 + (row-44)**2 < 27**2] = (255, 242, 169)
    for x, y in ((60, 35), (89, 47), (268, 26)):
        img[y:y+2, x:x+5] = img[y:y+2, x+9:x+14] = (56, 82, 132)
        img[y+2:y+4, x+5:x+9] = (56, 82, 132)
    for heights, face, shade in (
        ([127, 66, 150, 93, 151, 120, 56, 148, 89, 131], (136, 159, 211), (112, 137, 195)),
        ([201, 162, 193, 127, 209, 165, 197, 141, 190, 155], (85, 112, 166), (67, 92, 151)),
    ):
        ridge = np.interp(col//4*4, np.arange(10)*50, heights).astype(int)//4*4
        img[row >= ridge] = face
        img[(row >= ridge) & (np.diff(heights)[col//50] > 0)] = shade
        img[(row >= ridge) & (row < ridge + 12) & (ridge < min(heights)+43)] = (221, 238, 253)


def _cloud(img, x, y):
    for offset, depth in ((-12, 15), (10, 16), (-1, 20)):
        for i, color in ((0, (48, 65, 115)), (2, (188, 224, 255)), (4, (255, 255, 253))):
            cx = x + offset
            img[y+3:y+depth-i-3, cx-9+i//2:cx+9-i//2] = color
            img[y+5:y+depth-i, cx-6+i//2:cx+6-i//2] = color
    img[y:y+3, x-16:x+16] = (48, 65, 115)
    img[y+2:y+9, x-16:x+16] = (255, 255, 253)


def _shaft(img, x, top, y):
    steel, cyan = (54, 115, 146), (97, 239, 235)
    img[top-9:top+166, x-19:x+20] = (9, 26, 48)
    for k in (-19, 18):
        img[top-9:top+166, x+k:x+k+2] = steel
    img[top-9:top-6, x-19:x+20] = img[top+163:top+166, x-19:x+20] = steel
    img[top-7:y, x-15:x+16:30] = cyan
    img[y:y+15, x-20:x+21] = cyan
    img[y+3:y+13, x-17:x+18] = (12, 51, 82)
    for j in range(9):
        img[y+3+j, x-10-j//2:x+17-j//2:6] = cyan


def _pilot(img, x, y, style):
    if style:
        for j in range(-11, 12):
            w = 11 - abs(j)
            img[y-13+j, x-w:x+w+1] = (255, 204, 48)
            if w > 3:
                img[y-13+j, x-w+3:x+w-2] = (66, 29, 53)
        img[y-15:y-11, x-3:x+4] = (255, 255, 255)
        img[y-2:y, x-6:x+7] = (255, 204, 48)
    else:
        dark = (69, 39, 69)
        img[y-7:y, x-6:x+7] = dark
        img[y-19:y-3, x-9:x+10] = dark
        img[y-22:y-19, x-5:x+6] = dark
        img[y-20:y-5, x-6:x+8] = (255, 207, 50)
        img[y-15:y-11, x+3:x+6] = dark
        img[y-11:y-8, x+8:x+14] = (255, 120, 29)
        img[y-9:y-5, x-16:x+5] = img[y-11:y-7, x-20:x-14] = (206, 32, 69)


_FONT = dict(zip('0123456789 ADEFHILMNOPRSTW', (
    '75557', '26227', '71747', '71717', '55711', '74717', '74757', '71111', '75757', '75717',
    '00000', '25755', '65556', '74647', '74644', '55755', '72227', '44447', '57755',
    '67555', '25552', '65644', '65655', '74217', '72222', '55572')))


def _panel(img, time, hearts, status, style):
    img[248:] = (15, 26, 50)
    img[248:251, :450*time//LIMIT] = (98, 233, 211) if time > 10 else (255, 102, 80)
    for i in range(3):
        x = 356 + 30*i
        color = (255, 91, 103) if i < hearts else (78, 88, 110)
        for j, w in enumerate((4, 5, 5, 4, 3, 2, 1)):
            img[258+2*j:260+2*j, x-2*w:x+2*w] = color
        img[258:262, x-2:x+2] = (15, 26, 50)
    for text, x in ((str(time), 20), (status, 225-6*len(status))):
        color = (255, 116, 92) if text in ('MISS', 'LOST') else (255, 235, 144) if style else (248, 248, 255)
        for c in text:
            for j, bits in enumerate(_FONT[c]):
                for k in range(3):
                    if int(bits) & (4 >> k):
                        img[258+3*j:261+3*j, x+3*k:x+3*k+3] = color
            x += 12

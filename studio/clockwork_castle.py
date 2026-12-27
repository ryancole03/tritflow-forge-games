"""Clockwork Castle: the wind-up guard at the end of each bridge."""

from random import Random

import numpy as np

TITLE = "Clockwork Castle"
ACTIONS = ("Rest", "Right", "Left", "Duck", "Jump", "Slash")
STYLES = ("Shadow theatre", "Sunlit battlements")
HELP = ("Beat 4 guards. Move right. At 1 duck HIGH or jump LOW, or step out of the "
        "marked path. Slash adjacent during OPEN. Duck, jump and slash cost 2 stamina. Rest adds 1.")
LIMIT = 136
NEUTRAL = 0


class Game:
    def __init__(self, seed: int):
        rng = Random(seed)
        self.guards = []
        x = 0
        for _ in range(4):
            x += rng.randint(5, 8)
            swings = [(high, reach, rng.randint(2 + reach, 4 + reach))
                      for high in (True, False) for reach in (1, 2, rng.randint(1, 2))]
            rng.shuffle(swings)
            self.guards.append((x, rng.randint(2, 3), swings))
        self.tick = self.score = self.cleared = self.x = 0
        self.done = self.won = False
        self.hp, self.stamina = 3, 5
        self.pose, self.message = 0, "BREAK FOUR GUARDS"
        self._next_guard()

    def _next_guard(self):
        self.tower, self.armour, self.swings = self.guards[self.cleared]
        self.swing = self.wind = self.open = 0
        self.high, self.reach = False, 0

    @property
    def gap(self):
        return self.tower - self.x

    def step(self, action: int):
        if self.done or type(action) is not int or action not in range(len(ACTIONS)):
            raise ValueError("game over or invalid action")
        self.tick += 1
        self.pose = action
        if action >= 3 and self.stamina < 2:
            self.pose, self.message = 0, "TOO TIRED"
        elif action == 0:
            self.stamina = min(5, self.stamina + 1)
            self.message = "REST"
        elif action in (1, 2):
            self.x = min(self.tower - 1, max(0, self.x + (1 if action == 1 else -1)))
            self.message = "CLOSE" if self.gap == 1 else ACTIONS[action].upper()
        else:
            self.stamina -= 2
            self.message = ACTIONS[action].upper()
            if action == 5:
                if self.gap != 1:
                    self.message = "TOO FAR"
                elif not self.open:
                    self.message = "BLOCKED"
                else:
                    self.open = 0
                    self.armour -= 1
                    self.score += 1
                    self.message = "COUNTER"
                    if not self.armour:
                        self.cleared += 1
                        self.won = self.cleared == len(self.guards)
                        if not self.won:
                            self._next_guard()
                            self.message = "GUARD DOWN"

        if self.wind:
            self.wind -= 1
            if not self.wind:
                self.open = 2
                if self.gap > self.reach:
                    self.message = "OUT OF REACH"
                elif self.pose == (3 if self.high else 4):
                    self.message = "DODGED"
                else:
                    self.hp -= 1
                    self.x -= 1
                    self.message = "HIT"
        elif self.open:
            self.open -= 1
        if not (self.wind or self.open or self.won) and self.gap <= 2:
            self.high, self.reach, self.wind = self.swings[self.swing % len(self.swings)]
            self.swing += 1
        self.done = self.won or self.hp == 0 or self.tick >= LIMIT

    def render(self, style: int = 0):
        if style not in (0, 1):
            raise ValueError("unknown style")
        return _scene(self, style)


# Three-column, five-row movable type, one bit mask per row.
_FONT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", (
    "25755", "65656", "34443", "65556", "74647", "74644", "34553", "55755",
    "72227", "11152", "55655", "44447", "57755", "57775", "75557", "75744",
    "75573", "75655", "74217", "72222", "55557", "55552", "55775", "55255",
    "55222", "71247", "75557", "26227", "71747", "71717", "55711", "74717",
    "74757", "71111", "75757", "75717")))
_INK, _PAPER, _GOLD, _RED, _MINT = (31, 22, 47), (255, 247, 208), (255, 193, 66), (255, 77, 76), (82, 244, 186)


def _scene(g, pixel):
    frame = np.empty((280, 450, 3), np.uint8)

    def box(x, y, w, h, color):
        if x < 450 and y < 280 and x + w > 0 and y + h > 0:
            frame[max(0, y):y+h, max(0, x):x+w] = color

    def disc(x, y, r, color):
        a, b = np.ogrid[-r:r+1, -r:r+1]
        frame[y-r:y+r+1, x-r:x+r+1][a*a + b*b <= r*r] = color

    def stroke(x, y, u, v, width, color):
        n = max(abs(u-x), abs(v-y)) + 1
        xs = np.linspace(x, u, n).astype(int)
        ys = np.linspace(y, v, n).astype(int)
        for j in range(width):
            frame[ys + j, xs] = color
            frame[ys, xs + j] = color

    def text(x, y, label, scale=2, color=_PAPER):
        x -= (len(label)*4 - 1)*scale // 2
        for letter in label:
            for row, bits in enumerate(_FONT.get(letter, "")):
                for k in range(3):
                    if int(bits) & (4 >> k):
                        box(x + k*scale, y + row*scale, scale, scale, color)
            x += 4*scale

    # The distant skyline drifts more slowly than the paving stones.
    frame[:] = (93, 200, 247) if pixel else (241, 151, 97)
    if pixel:
        for x in range(50, 450, 163):
            box(x, 84, 68, 9, _PAPER)
            box(x+16, 75, 32, 9, _PAPER)
    else:
        disc(307, 128, 72, (255, 222, 149))
        disc(330, 111, 58, (241, 151, 97))
    for i in range(7):
        x, y = 94*i - (g.x*12 % 94), 107 + (i % 3)*25
        tower = (82, 127, 201) if pixel else (145, 73, 82)
        box(x, y, 54, 135, tower)
        if pixel:
            for k in (0, 20, 40):
                box(x+k, y-10, 14, 10, tower)
            box(x+26, y-36, 3, 36, tower)
            box(x+29, y-36, 23, 13, (236, 78, 58))
        else:
            for k in range(27):
                box(x+k, y-k*2, 54-k*2, 3, tower)
        for j in (12, 34):
            box(x+j, y+12, 8, 16, _GOLD)
    if not pixel:
        for x in (0, 426):
            box(x, 0, 24, 224, (111, 27, 54))
            box(x+8, 0, 6, 224, (169, 47, 62))
            box(x, 137, 24, 10, _GOLD)
    box(0, 212, 450, 68, _INK)
    for x in range(-64 - (g.x*64 % 77), 450, 77):
        box(x, 212, 74, 6, _PAPER if pixel else _GOLD)
        box(x+4, 221, 66, 15, (104, 89, 151) if pixel else (90, 47, 70))
    hero = 96
    foe = hero + g.gap*64
    if g.wind:
        y = 166 if g.high else 199
        start = foe - 64*g.reach - 20
        box(start, y-3, foe-start, 17, _INK)
        for x in range(start, foe-6, 12):
            if pixel:
                box(x, y, 8, 10, _RED if g.wind > 1 else _GOLD)
            else:
                stroke(x, y+9, x+6, y, 3, _RED if g.wind > 1 else _GOLD)

    # Different cutout and pixel silhouettes; the guards fold when exposed.
    for enemy, x in ((True, foe), (False, hero)):
        if x > 416 or (enemy and g.won):
            continue
        crouch = bool(g.open) if enemy else g.pose == 3
        foot = 212 - (30 if not enemy and g.pose == 4 else 0)
        head = foot - (24 if crouch else 57 if enemy else 45)
        accent = _MINT if enemy and g.open else _RED if enemy else _GOLD
        if pixel:
            steel = (105, 54, 125) if enemy else (27, 91, 161)
            box(x-16, head-11, 32, foot-head+5, _INK)
            box(x-12, head-7, 24, 15, steel)
            box(x-12, head+12, 24, foot-head-21, steel)
            box(x-5, foot-9, 10, 9, (81, 100, 139))
            box(x-14 if enemy else x, head-1, 14, 5, _PAPER)
            box(x-16, head+7, 32, 5, accent)
            if enemy:
                for d in (-15, 8):
                    box(x+d, head-19, 7, 13, _GOLD)
            else:
                box(x-29, head-21, 32, 10, accent)
        else:
            for d in (-13, 8):
                stroke(x, foot-18, x+d, foot-6, 6, _INK)
            box(x-10, head, 20, foot-head-12, _INK)
            disc(x, head, 15 if enemy else 12, _INK)
            disc(x-7 if enemy else x+6, head, 3, accent)
            if enemy:
                for d in (-12, 12):
                    stroke(x+d, head-7, x+d*2, head-22, 4, _INK)
            else:
                stroke(x, head-10, x-22, head-19, 5, accent)
                stroke(x-6, head+8, x-31, foot-8, 7, _INK)
        if enemy:
            for j in range(g.armour):
                u = x + (2*j-g.armour+1)*12
                if pixel:
                    box(u-5, 110, 10, 10, _INK)
                    box(u-3, 112, 6, 6, accent)
                else:
                    for k in range(-5, 6):
                        box(u-5+abs(k), 115+k, 11-2*abs(k), 1, _INK)
            if not crouch:
                y = 166 if g.high else 199
                stroke(x-13, head+15, x-28, y, 5, _INK)
                disc(x-28, y, 8, _INK)
                disc(x-28, y, 4, _RED)
        elif g.pose == 5:
            stroke(x+8, head+17, x+55, head+9, 5, _PAPER)
            box(x+19, head+7, 4, 21, _GOLD)

    box(0, 0, 450, 33, _INK)
    for x, name, n, cap, c in ((22, "HP", g.hp, 3, _RED), (126, "STA", g.stamina, 5, _MINT)):
        text(x, 11, name)
        for i in range(cap):
            box(x+20+15*i, 10, 12, 13, c if i < n else (87, 69, 99))
    text(289, 11, f"GUARDS {g.cleared} OF 4")
    text(402, 11, f"TIME {LIMIT-g.tick}", color=_GOLD)
    tone = _PAPER
    if g.done:
        cue = "VICTORY" if g.won else "FALLEN" if not g.hp else "TIME UP"
    elif g.wind:
        cue = ("HIGH" if g.high else "LOW") + f" IN {g.wind}"
        tone = _GOLD
    elif g.open:
        cue, tone = f"OPEN {g.open}", _MINT
    else:
        cue = "MOVE RIGHT"
    if pixel:
        box(146, 40, 158, 29, _INK)
        for i in range(g.wind or g.open):
            box(155+i*24, 70, 20, 6, tone)
    else:
        for x in (154, 296):
            box(x, 33, 3, 11, _INK)
            disc(x, 56, 16, _INK)
        box(154, 40, 142, 32, _INK)
        box(154, 69, 142, 2, tone)
    text(225, 47, cue, 3, tone)
    text(225, 248, g.message, 3, _RED if g.message == "HIT" else _PAPER)
    return frame

"""Development witnesses; these read typed orders and are not player policies."""

from copy import deepcopy
from dataclasses import replace
import unittest

import numpy as np

from studio.foundry_line import ACTIONS, BAND, LIMIT, STYLES, Game, Order


def reference(game) -> int:
    """Work backwards from staggered press reservations in each deadline band.

    Reads all three tickets for this band, including retired ones. Not a
    recovery controller: assumes it has been driving since reset.
    """
    band, now = divmod(game.tick, BAND)
    tickets = [(s.orders[band], i+1) for i, s in enumerate(game.stations)]
    tickets.sort(key=lambda pair: pair[0].due)
    first = tickets[0][0]
    press = first.heat
    bath_free = 0
    previous_press = None
    for rank, (order, action) in enumerate(tickets):
        start = press - order.heat
        if start == previous_press:
            start -= 1
        dip = max(press + order.cool, bath_free)
        if now in (start, press, dip):
            return action
        bath_free = dip + order.bath
        previous_press = press
        press += max(4, order.press) if rank == 0 else 5
    return 0


def _serial(game):
    active = [i for i, s in enumerate(game.stations) if s.age]
    if active:
        i = active[0]
        s = game.stations[i]
        return i+1 if s.age >= s.order.window(s.phase)[0] else 0
    return min((s.order.due, i+1) for i, s in enumerate(game.stations) if s.order)[1]


def _pair():
    # Controlled mechanics fixture; not a sample from the deadline generator.
    g = Game(0)
    a, b, c = g.stations
    a.orders[0] = Order(19, 5, 8, 3, 4, 1, 1)
    b.orders[0] = Order(24, 5, 6, 4, 2, 1, 2)
    c.orders[0] = replace(c.order, due=26)
    return g


def _until(g, clock, actions):
    while g.tick < clock:
        g.step(actions.get(g.tick, 0))


class GlassworksTests(unittest.TestCase):
    def test_expires_before_shared_machine_and_after_scrap(self):
        g = _pair()
        a = g.stations[0]
        a.phase, a.age = 'HEAT', 6
        g.press_until = 3
        self.assertEqual(a.prompt(g), 'PRESS BUSY 1')
        a.phase, a.age = 'BURNT', 0
        self.assertEqual(a.prompt(g), 'DUMP TO RETRY')
        g.tick = 10
        self.assertEqual(a.prompt(g), 'TOO LATE')

    def test_reference_and_serial_matched(self):
        for seed in range(24):
            for policy in (reference, _serial):
                with self.subTest(seed=seed, policy=policy.__name__):
                    g = Game(seed)
                    for _ in range(LIMIT):
                        g.step(policy(g))
                        if g.done:
                            break
                    self.assertTrue(g.done)
                    self.assertEqual(g.won, policy is reference)
                    if g.won:
                        self.assertEqual((g.score, g.missed), (8, 0))
                    with self.assertRaises(RuntimeError):
                        g.step(0)

    def test_one_miss_can_be_absorbed(self):
        # Never start the first rush ticket. The remaining eight still fit.
        g = Game(13)
        skip = min(range(3), key=lambda i: g.stations[i].order.due) + 1
        while not g.done:
            action = reference(g)
            g.step(0 if g.tick < BAND and action == skip else action)
        self.assertTrue(g.won)
        self.assertEqual((g.score, g.missed), (8, 1))

    def test_boundaries_and_rollover(self):
        g = _pair()
        a = g.stations[0]
        a.orders[0] = replace(a.order, due=15)
        _until(g, 6, {0: 1, 4: 1})  # Early press cannot reset the clock.
        self.assertEqual((a.phase, a.age, a.prompt(g)), ('HEAT', 6, 'PRESS NOW 1'))
        _until(g, 15, {6: 1, 13: 1})
        self.assertEqual((a.phase, a.age, a.prompt(g)), ('COOL', 9, 'DIP NOW 1'))
        late = deepcopy(g)
        late.step(0)
        self.assertEqual((late.missed, late.score), (1, 0))
        g.step(1)
        self.assertEqual((g.score, g.missed, g.bath_until), (1, 0, 19))
        self.assertEqual((a.order, a.phase, a.age), (a.orders[1], 'EMPTY', 0))

    def test_rushing_both_furnaces_burns_one_but_dump_can_save_order(self):
        g = _pair()
        b = g.stations[1]
        original = b.order
        _until(g, 8, {0: 1, 1: 2, 5: 1, 6: 2, 7: 2})
        self.assertEqual((g.message, b.phase), ('B PRESS BUSY', 'BURNT'))
        g.step(2)
        self.assertEqual(b.phase, 'BURNT')  # Free press cannot restore glass.
        g.step(5)
        self.assertEqual((b.order, b.phase), (original, 'EMPTY'))
        _until(g, 22, {10: 2, 13: 1, 15: 2, 21: 2})
        self.assertEqual((g.score, g.missed), (2, 0))

    def test_bath_contention_after_press_release(self):
        # Same successful presses; changing only A's rinse duration decides
        # whether B cracks. Unconditionally dipping ripe batches is not enough.
        for lock, outcome in ((4, 'CRACK'), (2, 'EMPTY')):
            g = _pair()
            a, b, _ = g.stations
            a.orders[0] = replace(a.order, bath=lock)
            _until(g, 16, {0: 1, 3: 2, 5: 1, 8: 2, 13: 1, 14: 2, 15: 2})
            if lock == 4:
                g.step(2)
                self.assertEqual(g.message, 'B BATH BUSY')
            self.assertEqual(b.phase, outcome)
            self.assertEqual(g.score, 1 if lock == 4 else 2)
        # Delay ignition, not the first dip: B now has time for the long rinse.
        g = _pair()
        _until(g, 18, {0: 1, 5: 1, 6: 2, 11: 2, 13: 1, 17: 2})
        self.assertEqual(g.score, 2)

    def test_render_evidence_and_independence(self):
        g = _pair()
        _until(g, 9, {0: 1, 3: 2, 5: 1, 8: 2})
        shadow = deepcopy(g)
        # Isolate the visual evidence instead of measuring any clock change.
        free = deepcopy(g)
        free.press_until = 0
        changed = deepcopy(g)
        a = changed.stations[0]
        a.orders[0] = replace(a.order, cool=6)
        unseen = deepcopy(g)
        unseen.stations[0].orders[2] = replace(unseen.stations[0].orders[2], due=71)
        for style in range(len(STYLES)):
            im = g.render(style)
            self.assertEqual((im.shape, im.dtype), ((320, 480, 3), np.uint8))
            np.testing.assert_array_equal(im, unseen.render(style))
            self.assertFalse(np.array_equal(im[:55], free.render(style)[:55]))
            self.assertFalse(np.array_equal(im[60:], changed.render(style)[60:]))
            im.fill(0)
            np.testing.assert_array_equal(g.render(style), shadow.render(style))
        self.assertFalse(np.array_equal(g.render(0), g.render(1)))
        self.assertEqual(vars(g), vars(shadow))
        _until(g, 25, {})
        self.assertTrue(g.done)
        for style in (0, 1):
            self.assertTrue(g.render(style).any())

    def test_reject_unknown_without_ticking(self):
        g = Game(9)
        for action in (-1, len(ACTIONS), 1.5, True):
            with self.assertRaises(ValueError):
                g.step(action)
        self.assertEqual(g.tick, 0)


if __name__ == '__main__':
    unittest.main()

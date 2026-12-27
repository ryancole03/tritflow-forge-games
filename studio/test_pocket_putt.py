"""Development controls use exact geometry, not pixels or seed lookups."""
import unittest

import numpy as np

from studio.pocket_putt import Game, LIMIT, POWER, RADIUS


def reference(g):
    distance = abs(g.cup - g.ball) + g.ground[g.ball] - g.ground[g.cup]
    return min(range(len(POWER)), key=lambda i: abs(POWER[i] - distance))


def shortcut(g):
    return 2


def slope(climb=0, cup=264):
    g = Game(0)
    g.cup = cup
    g.ground = [172 - round(climb * min(1, max(0, (x-44)/(cup-68)))) for x in range(480)]
    return g


class PocketPutt(unittest.TestCase):
    def test_same_range_hard_stops_short_sinks_or_runs_past(self):
        up, flat, down = slope(30), slope(), slope(-30)
        for g in (up, flat, down):
            g.step(shortcut(g))
        self.assertLess(up.ball, up.cup - RADIUS)
        self.assertTrue(flat.won)
        self.assertGreater(down.ball, down.cup + RADIUS)
        self.assertEqual((up.message, down.message), ('SHORT', 'TOO FAST'))
        for g in (up, down):
            g.step(0)
            self.assertTrue(g.won)

    def test_turnaround_alternate_route_and_loss(self):
        for tape in ((2, 0), (1, 0, 0), (2, 2, 2, 2)):
            g = slope(cup=226)
            for a in tape:
                g.step(a)
            self.assertTrue(g.done)
            self.assertEqual(g.won, len(tape) < LIMIT)
            with self.assertRaises(ValueError):
                g.step(0)

    def test_cues_in_each_view(self):
        g = slope(cup=226)
        before = [g.render(i) for i in (0, 1)]
        g.step(2)
        self.assertEqual(g.ball, 264)
        for i, start in enumerate(before):
            after = g.render(i)
            self.assertEqual(after.shape, (300, 480, 3))
            self.assertEqual(after.dtype, np.uint8)
            for region in (np.s_[:40, :160], np.s_[:40, 440:],   # feedback and shot budget
                           np.s_[150:170, 90:180], np.s_[132:151, 246:281],  # trace and aim
                           np.s_[290:, 320:]):  # previous power
                self.assertFalse(np.array_equal(start[region], after[region]))
            np.testing.assert_array_equal(start[110:148, 195:241], after[110:148, 195:241])
            after[:] = 0
            self.assertTrue(g.render(i).any())
        g.step(0)
        for i in (0, 1):
            self.assertFalse(np.array_equal(before[i][169:184, 215:237], g.render(i)[169:184, 215:237]))

    def test_changed_starts_and_any_opening(self):
        for seed in range(16):
            for opening in range(3):
                g = Game(seed)
                g.step(opening)
                while not g.done and g.tick < LIMIT:
                    g.step(reference(g))
                self.assertTrue(g.won, (seed, opening))

    def test_bad_input_does_not_take_a_shot(self):
        g = Game(1)
        for a in (-1, 3, 1.5):
            with self.assertRaises(ValueError):
                g.step(a)
        self.assertEqual(g.tick, 0)

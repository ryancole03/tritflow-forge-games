"""Diagnostic policies use exact currently visible lanes and rows, not RGB."""
import unittest

import numpy as np

from studio.berry_basket import Game, GOAL, LIMIT


def shortcut(g):
    target = next(x for _, x, fruit in g.falling() if fruit)
    return 1 + (target > g.lane) - (target < g.lane)


def reference(g):
    danger = {x for rows, x, fruit in g.falling() if rows == 1 and not fruit}
    direct = shortcut(g)
    return next(a for a in (direct, 1, 0, 2)
                if 0 <= g.lane + a - 1 < 5 and g.lane + a - 1 not in danger)


class BerryBasket(unittest.TestCase):
    def test_opening_safe_and_edges_clamp(self):
        for action in range(3):
            g = Game(5)
            g.step(action)
            self.assertEqual((g.lane, g.message, g.score), (1 + action, '', 0))
            for _ in range(2):
                g.step(reference(g))
            self.assertEqual((g.score, g.message), (1, '+1'))
        g = Game(2)
        g.drops = [(3, 2, True)]
        for _ in range(3):
            g.step(0)
        self.assertEqual((g.lane, g.message), (0, 'MISS'))

    def test_same_fruit_different_safe_move_and_recovery(self):
        clear, trap, rush = (Game(1) for _ in range(3))
        for g in (clear, trap, rush):
            g.drops = [(3, 2, True), (7, 3, True)]
            if g is not clear:
                g.drops.append((6, 3, False))
            for _ in range(5):
                g.step(1)
        self.assertEqual(reference(clear), shortcut(trap))
        self.assertNotEqual(reference(clear), reference(trap))
        for style in (0, 1):
            a, b = clear.render(style), trap.render(style)
            np.testing.assert_array_equal(a[:190], b[:190])
            self.assertGreater(np.count_nonzero(a[195:237, 300:350] != b[195:237, 300:350]), 200)
        rush.step(shortcut(rush))
        trap.step(reference(trap))
        self.assertEqual((rush.score, rush.message), (0, 'OUCH'))
        for style in (0, 1):
            self.assertFalse(np.array_equal(rush.render(style)[:40], trap.render(style)[:40]))
        for g in (rush, trap):
            g.step(reference(g))
        self.assertEqual((rush.score, trap.score), (1, 2))

    def test_simultaneous_lanes_and_last_step(self):
        for action, delta in enumerate((0, 1, -1)):
            g = Game(3)
            g.drops = [(LIMIT, 2, True), (LIMIT, 3, False)]
            g.tick = LIMIT - 1
            g.score = GOAL - 1
            g.step(action)
            self.assertTrue(g.done)
            self.assertEqual(g.won, action == 1)
            self.assertEqual(g.score, GOAL - 1 + delta)
            for style in (0, 1):
                self.assertEqual(g.render(style).shape, (300, 480, 3))
            with self.assertRaises(ValueError):
                g.step(1)

    def test_witnesses_and_blind_chase(self):
        losses = 0
        for seed in range(16):
            for policy in (reference, shortcut):
                g = Game(seed)
                while not g.done:
                    g.step(policy(g))
                if policy is reference:
                    self.assertTrue(g.won, seed)
                else:
                    losses += not g.won
        self.assertGreater(losses, 0)

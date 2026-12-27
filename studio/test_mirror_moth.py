"""Privileged diagnostics: index only already-demonstrated beats, not RGB."""

import unittest

import numpy as np

from studio.mirror_moth import Game, LIMIT


def reference(g):
    return 0 if g.watching else g.dance[g.beat]


def shortcut(g):
    return 0 if g.watching else g.dance[-1]


def play(g, policy):
    while not g.done and g.tick < LIMIT:
        g.step(policy(g))
    return g.won


class MirrorMothTest(unittest.TestCase):
    def test_demo_and_witness(self):
        for seed in range(8):
            g = Game(seed)
            for n in range(2, 6):
                seen = []
                for i in range(n):
                    seen.append(g.flash)
                    g.step(i % 2)
                for side in seen:
                    self.assertIsNone(g.flash)
                    self.assertEqual(reference(g), side)
                    g.step(side)
                self.assertEqual(g.cleared, n-1)
            self.assertTrue(g.done and g.won)
            self.assertEqual(g.tick, 28)
            with self.assertRaises(ValueError):
                g.step(0)

    def test_order_not_count_or_last_light(self):
        a, b = Game(7), Game(7)
        for g, word in ((a, (0, 1, 1)), (b, (1, 0, 1))):
            g.dances = ((0, 0), word, *g.dances[2:])
            for _ in range(7):
                g.step(0)
        self.assertEqual(shortcut(a), shortcut(b))
        self.assertNotEqual(reference(a), reference(b))
        for style in (0, 1):
            np.testing.assert_array_equal(a.render(style), b.render(style))
        a.step(1)
        b.step(1)
        self.assertEqual((a.misses, b.misses), (1, 0))
        self.assertTrue(play(a, reference))
        self.assertFalse(play(b, shortcut))
        self.assertTrue(b.done)
        self.assertEqual(b.misses, 3)

    def test_last_chance(self):
        g = Game(1)
        with self.assertRaises(ValueError):
            g.step(2)
        for _ in range(18):
            g.step(reference(g))
        for miss in (1, 2):
            first = g.flash
            for _ in range(9):
                g.step(reference(g))
            g.step(1-reference(g))
            self.assertEqual((g.cleared, g.misses, g.flash), (3, miss, first))
        self.assertTrue(play(g, reference))
        self.assertEqual(g.tick, LIMIT)
        for style in (0, 1):
            self.assertEqual(g.render(style).shape, (300, 480, 3))

    def test_light_phase_repeat_beat_and_error(self):
        for style, y, x in ((0, 134, 146), (1, 201, 132)):
            g = Game(0)
            g.dances = ((0, 0), *g.dances[1:])
            first = g.render(style)
            self.assertEqual(first.dtype, np.uint8)
            self.assertTrue(np.all(first[y, x] > 200))
            self.assertFalse(np.all(first[y, 480-x] > 200))
            g.step(1)
            second = g.render(style)
            self.assertFalse(np.array_equal(first[216:243], second[216:243]))
            g.step(0)
            blank = g.render(style)
            self.assertFalse(np.array_equal(first[33:87], blank[33:87]))
            self.assertFalse(np.all(blank[y, x] > 200))
            g.step(1)
            retry = g.render(style)
            np.testing.assert_array_equal(first[33:243], retry[33:243])
            self.assertFalse(np.array_equal(first[247:, 300:], retry[247:, 300:]))
            retry[:] = 0
            self.assertTrue(g.render(style).any())

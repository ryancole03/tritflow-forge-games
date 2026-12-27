"""Structured-state diagnostics, not RGB policies."""

import unittest

import numpy as np

from studio.cloud_hopper import Game, LIMIT


def reference(g):
    if not g.left:
        for gaps in (2, 1):
            i = g.deck + gaps
            if i <= 5 and abs(g.level(i, 2*gaps + 1) - g.level(g.deck)) <= 2:
                return gaps
    return 0


def shortcut(g):
    return 0 if g.left else min(2, 5 - g.deck)


def crossing(phase=31):
    g = Game(0)
    g.phases = (9, 6, phase, 0, 33, 30)
    return g


def play(g, policy):
    tape = []
    while not g.done and len(tape) < LIMIT:
        tape.append(policy(g))
        g.step(tape[-1])
    return tape


class CloudHopperTests(unittest.TestCase):
    def test_direction_changes_contact_and_is_visible(self):
        rising, falling = crossing(), crossing(5)
        self.assertEqual(rising.level(2), falling.level(2))
        for style, x, y in ((0, 182, 118), (1, 186, 112)):
            cue = np.s_[y-4:y+16, x-33:x-20]
            self.assertFalse(np.array_equal(rising.render(style)[cue], falling.render(style)[cue]))
        for g in (rising, falling):
            for action in (2, 1, 2, 1, 0):
                g.step(action)
            self.assertEqual(g.tick, 5)
        self.assertEqual((rising.deck, rising.hearts), (0, 2))
        self.assertEqual((falling.deck, falling.hearts), (2, 3))
        self.assertEqual(rising.level(0), 14)
        for style in (0, 1):
            self.assertFalse(np.array_equal(rising.render(style)[254:], falling.render(style)[254:]))
        play(rising, reference)
        self.assertTrue(rising.won)

    def test_departure_and_alternative_routes(self):
        rushed, patient, short = crossing(), crossing(), crossing()
        play(rushed, shortcut)
        self.assertEqual((rushed.tick, rushed.hearts, rushed.won), (15, 0, False))
        for a in [0]*14 + [2, 0, 0, 0, 0]:
            patient.step(a)
        self.assertEqual(patient.deck, 2)
        play(patient, reference)
        self.assertTrue(patient.won)
        play(short, lambda g: 1 if not g.left and abs(g.level(g.deck+1, 3) - g.level(g.deck)) <= 2 else 0)
        self.assertTrue(short.won)

    def test_commitment_and_tolerance(self):
        for level, expected in ((6, 2), (7, 0)):
            a, b = crossing(level), crossing(level)
            for step in range(5):
                a.step(2 if not step else 0)
                b.step(2 if not step else 1)
                self.assertEqual(vars(a), vars(b))
                if step < 4:
                    self.assertEqual(a.deck, 0)
            self.assertEqual(a.deck, expected)

    def test_replay(self):
        for seed in (0, 4, 21, 181):
            a, b = Game(seed), Game(seed)
            while not a.done:
                action = reference(a)
                if a.tick % 6 == 0:
                    first = a.render()
                    self.assertEqual((first.shape, first.dtype), ((280, 450, 3), np.uint8))
                    first[:] = 0
                    np.testing.assert_array_equal(a.render(1), b.render(1))
                    np.testing.assert_array_equal(a.render(), b.render())
                a.step(action)
                b.step(action)
                self.assertEqual(vars(a), vars(b))
            self.assertTrue(a.won)
            self.assertEqual(a.score, 5)
            np.testing.assert_array_equal(a.render(1), b.render(1))

    def test_limits(self):
        g = Game(9)
        for a in (-1, 3, 1.5):
            with self.assertRaises(ValueError):
                g.step(a)
        self.assertEqual(g.tick, 0)
        play(g, lambda _: 0)
        self.assertTrue(g.done)
        self.assertFalse(g.won)
        self.assertEqual(g.tick, LIMIT)
        with self.assertRaises(ValueError):
            g.step(0)


def fixed_route(g):
    """Always take the longest jump but wait for a safe window."""
    gap = min(2, 5 - g.deck)
    if not g.left and abs(g.level(g.deck + gap, 2 * gap + 1) - g.level(g.deck)) <= 2:
        return gap
    return 0

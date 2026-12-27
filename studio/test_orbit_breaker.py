"""Privileged analytic steering checks; neither controller reads pixels."""

import copy
import unittest

import numpy as np

from studio.orbit_breaker import Game, LIMIT, NEUTRAL


def _turn(g, goal):
    delta = (goal - g.shield + 12) % 24 - 12
    return 2 if delta > 0 else 0 if delta < 0 else NEUTRAL


def shortcut(g):
    return _turn(g, g.landing)


def reference(g):
    # Exact catch location, spin and target angles. Rank the five shield contacts
    # by immediate hit, then proximity of the return to another rotating target.
    rounds = 1 if g.tick % 12 < 6 else 2
    targets = [(t + rounds * g.spin - g.landing) % 24 for t in g.targets]

    def rank(offset):
        remaining = [t for t in targets if abs((t - 2 * offset + 12) % 24 - 12) > 1]
        distance = min((abs((t + g.spin - 4 * offset + 12) % 24 - 12)
                        for t in remaining), default=0)
        return len(remaining), distance, abs(offset)

    offset = min(range(-2, 3), key=rank)
    return _turn(g, g.landing - offset)


def _finish(g, policy):
    while not g.done:
        g.step(policy(g))
    return g.won


class OrbitBreakerTest(unittest.TestCase):
    def test_last_bank_changes_outcome_and_return(self):
        centre = Game(0)
        centre.tick, centre.score = LIMIT - 7, 3
        centre.shield = centre.landing = centre.bank = 0
        centre.targets, centre.spin = [1], 1
        edge = copy.deepcopy(centre)
        centre.step(NEUTRAL)
        edge.step(0)
        self.assertEqual((edge.shield, edge.bank, edge.landing), (23, 2, 4))
        self.assertEqual((centre.bank, centre.landing), (0, 0))
        for _ in range(6):
            centre.step(NEUTRAL)
            edge.step(NEUTRAL)
        self.assertTrue(centre.done and not centre.won)
        self.assertTrue(edge.won)
        self.assertEqual(edge.score, 4)
        with self.assertRaises(ValueError):
            edge.step(0)

    def test_drop_costs_a_shot_then_recover(self):
        g = Game(13)
        with self.assertRaises(ValueError):
            g.step(-1)
        self.assertEqual(g.tick, 0)
        for _ in range(6):
            g.step(2)
        self.assertTrue(g.dropped)
        for _ in range(6):
            g.step(shortcut(g))
        self.assertEqual((g.score, g.tick), (0, 12))
        self.assertTrue(_finish(g, reference))

    def test_cues_in_both_styles(self):
        g = Game(9)
        g.bank = g.landing = g.shield = 0
        for style, cx, panel in ((0, 140, 366), (1, 312, 86)):
            original = g.render(style)
            self.assertEqual(original.shape, (280, 452, 3))
            self.assertEqual(original.dtype, np.uint8)
            other = copy.deepcopy(g)
            other.shield = 23
            # Projection changes in free space, not just on the paddle.
            self.assertTrue(np.any(original[50:72, cx-3:cx+32] !=
                                   other.render(style)[50:72, cx-3:cx+32]))
            other.shield = 0
            other.spin *= -1
            self.assertTrue(np.any(original[90:110, panel-60:panel+60] !=
                                   other.render(style)[90:110, panel-60:panel+60]))
            other.spin = g.spin
            other.targets.pop()
            self.assertTrue(np.any(original[:, cx-137:cx+137] !=
                                   other.render(style)[:, cx-137:cx+137]))

    def test_matched_steering(self):
        for seed in range(16):
            self.assertTrue(_finish(Game(seed), reference))
            self.assertFalse(_finish(Game(seed), shortcut))

    def test_replay_with_rendering(self):
        a, b = Game(2), Game(2)
        tape = []
        while not a.done:
            if a.tick % 11 == 0:
                a.render(1)[:] = 0
                a.render()
            tape.append(reference(a))
            a.step(tape[-1])
        for action in tape:
            b.step(action)
        self.assertEqual(vars(a), vars(b))
        for style in (1, 0):
            np.testing.assert_array_equal(a.render(style), b.render(style))


def sweep(g):
    """Follow the spin at a constant contact offset, ignoring every target."""
    return _turn(g, g.landing - g.spin)


class TargetBlind(unittest.TestCase):
    def test_no_guaranteed_sweep(self):
        self.assertTrue(any(_finish(Game(i), reference) and not _finish(Game(i), sweep)
                            for i in range(48)))

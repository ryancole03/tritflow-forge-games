"""Supplied structured-state crane policies; neither reads pixels or future cargo."""
from dataclasses import replace
import unittest

import numpy as np

from studio.parcel_panic import Box, Game, GOAL, LIMIT


def _place(g, x, offset):
    if g.held.x != x:
        return int(g.held.x < x)
    return 2 if g.held.offset != offset else 3


def _balance(g, tie):
    moment = sum(b.moment for b in g.stack)
    side = tie if not moment else (1 if moment < 0 else -1)
    bias = abs(g.held.offset)
    if bias == 3:  # Rail ends before this load can be centred. Counter the tower.
        return _place(g, -2 * side, 3 * side)
    # Zero torque, leaving the wider shoulder on the next correction side.
    return _place(g, bias * side, -bias * side)


def reference(g):
    return _balance(g, 1)


def shortcut(g):
    # Geometrically centre every parcel but still turn against the current lean.
    sign = -1 if sum(b.moment for b in g.stack) > 0 else 1
    return _place(g, 0, sign * abs(g.held.offset))


def fixture(*cargo):
    game = Game(0)
    game.cargo[:len(cargo)] = cargo
    game.held = cargo[0]
    return game


class ParcelPanicTest(unittest.TestCase):
    def test_same_landing_different_deck_moment(self):
        # Identical footprints. Turning the bottom weight changes 4/6 to 0/6.
        for sign, fault in ((1, -1), (-1, None)):
            g = fixture(Box(3, 2, sign), Box(3, 2, 1))
            g.step(3)
            self.assertEqual(g.score, 1)
            g.step(3)
            self.assertEqual(g.fault, fault)

    def test_buried_contact_not_just_foot_or_top(self):
        # Deck moment 4 / mass 8 is allowed. At level 2 the upper pair
        # presses at 4/3, outside a right edge of 1 but inside an edge of 3.
        for side, fault in ((-1, 2), (1, None)):
            g = fixture(Box(3, 2, 1), Box(2, 1, -side), Box(3, 1, -1), Box(4, 2, 2))
            for action in (0, 3, int(side > 0), 3, 1, 3, 3):
                g.step(action)
            self.assertEqual(g.fault, fault)
            self.assertEqual(g.score, 3 if fault else 4)

    def test_centre_shortcut_and_recovery(self):
        g = fixture(Box(3, 2, 1), Box(4, 3, -3))
        g.step(shortcut(g))
        g.step(shortcut(g))
        self.assertFalse(g.net)
        self.assertFalse(g.done)
        self.assertEqual(g.score, 1)
        g.step(1)
        g.step(1)
        g.step(3)
        self.assertEqual(g.score, 2)
        g.step(4)
        self.assertEqual((g.score, g.held.x), (1, 2))
        g.step(0)
        g.step(0)
        g.step(3)
        self.assertTrue(g.done)
        self.assertFalse(g.won)

    def test_visible_weight_sign_mass_and_tip(self):
        for style in range(2):
            g = fixture(Box(3, 2, 1), Box(3, 2, 1))
            initial = g.render(style)
            g.step(2)
            flipped = g.render(style)
            self.assertFalse(np.array_equal(initial[32:56], flipped[32:56]))
            g.held = replace(g.held, mass=1)
            self.assertFalse(np.array_equal(flipped[32:56], g.render(style)[32:56]))
            g = fixture(Box(3, 2, 1), Box(3, 2, 1))
            g.step(3)
            before = g.render(style)
            g.step(3)
            after = g.render(style)
            self.assertFalse(np.array_equal(before[233:244], after[233:244]))
            self.assertEqual(g.fault, -1)

    def test_witness_replay_and_mirrored_solution(self):
        for seed in range(8):
            g, replay, mirror = (Game(seed) for _ in range(3))
            while not g.done:
                a = reference(g)
                g.step(a)
                replay.step(a)
            while not mirror.done:
                mirror.step(_balance(mirror, -1))
            self.assertTrue(g.won and mirror.won and g.net and mirror.net)
            self.assertEqual(g.score, GOAL)
            self.assertNotEqual(g.stack, mirror.stack)
            self.assertEqual(vars(g), vars(replay))
            for style in range(2):
                np.testing.assert_array_equal(g.render(style), replay.render(style))
            with self.assertRaises(RuntimeError):
                g.step(0)

    def test_invalid_and_timeout(self):
        g = Game(7)
        for invalid in (-1, 5, 1.0):
            with self.assertRaises(ValueError):
                g.step(invalid)
        self.assertEqual(g.tick, 0)
        for _ in range(LIMIT):
            g.step(0)
        self.assertTrue(g.done and not g.won)
        self.assertEqual(g.held.x, -2)


def self_balance(g):
    """Cancel this parcel's torque as far as the crane permits."""
    return _place(g, max(-2, min(2, -g.held.offset)), g.held.offset)

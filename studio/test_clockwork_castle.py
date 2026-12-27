"""Structured-state witnesses, not image policies."""

import unittest

import numpy as np

from studio.clockwork_castle import ACTIONS, Game, LIMIT

REST, RIGHT, LEFT, DUCK, JUMP, SLASH = range(6)


def reference(g):
    """Reads exact phase, range, stance and energy; knows the timing rules."""
    if g.open:
        if g.gap > 1:
            return RIGHT
        return SLASH if g.stamina >= 2 else REST
    if not g.wind:
        return REST if g.stamina < 2 else RIGHT
    if g.reach == 1:
        return LEFT if g.gap == 1 and g.wind == 1 else REST
    if g.wind == 1:
        return DUCK if g.high else JUMP
    return RIGHT if g.gap > 1 else REST


def shortcut(g):
    """Rush into melee, repeatedly pressing the attack button."""
    return RIGHT if g.gap > 1 else SLASH


def incoming(high=True, reach=2):
    g = Game(53)
    g.x = g.tower - 1
    g.high, g.reach, g.wind = high, reach, 1
    return g


class ClockworkCastleTests(unittest.TestCase):
    def test_same_jump_opposite_result_and_visible_height(self):
        high, low = incoming(), incoming(False)
        for style in (0, 1):
            a, b = high.render(style), low.render(style)
            self.assertFalse(np.array_equal(a[40:70], b[40:70]))
            self.assertFalse(np.array_equal(a[160:211, 18:75], b[160:211, 18:75]))
        high.step(JUMP)
        low.step(JUMP)
        self.assertEqual((high.hp, high.gap), (2, 2))
        self.assertEqual((low.hp, low.gap), (3, 1))
        for action in (RIGHT, SLASH):
            high.step(action)
        self.assertEqual((high.score, high.open), (1, 0))
        while not high.done:
            high.step(reference(high))
        self.assertTrue(high.won)

    def test_range_changes_retreat_and_energy_tradeoff(self):
        short, long = incoming(reach=1), incoming()
        for style in (0, 1):
            a, b = short.render(style), long.render(style)
            self.assertFalse(np.array_equal(a[160:180, 16:64], b[160:180, 16:64]))
        short.step(LEFT)
        long.step(LEFT)
        self.assertEqual((short.hp, long.hp), (3, 2))
        short.step(RIGHT)
        short.step(SLASH)
        self.assertEqual((short.score, short.stamina), (1, 3))

    def test_blocked_mash_exhausts_dodge(self):
        mash, rest = incoming(), incoming()
        for g, action in ((mash, SLASH), (rest, REST)):
            g.wind = 3
            g.step(action)
            g.step(action)
            self.assertEqual(g.score, 0)
            g.step(DUCK)
        self.assertEqual((mash.hp, rest.hp), (2, 3))
        self.assertEqual((mash.stamina, rest.stamina), (1, 3))

    def test_opening_expires_and_timeout_is_terminal(self):
        g = incoming()
        g.step(DUCK)
        self.assertEqual(g.open, 2)
        g.step(REST)
        g.step(REST)
        g.step(SLASH)
        self.assertEqual(g.score, 0)
        g = Game(11)
        for bad in (-1, len(ACTIONS)):
            with self.assertRaises(ValueError):
                g.step(bad)
        for _ in range(LIMIT):
            g.step(REST)
        self.assertTrue(g.done and not g.won)
        with self.assertRaises(ValueError):
            g.step(REST)

    def test_witness_and_shortcut(self):
        for seed in range(12):
            g, rush = Game(seed), Game(seed)
            while not g.done:
                g.step(reference(g))
            while not rush.done:
                rush.step(shortcut(rush))
            self.assertTrue(g.won)
            self.assertEqual(g.hp, 3)
            self.assertEqual(g.score, sum(armour for _, armour, _ in g.guards))
            self.assertFalse(rush.won)

    def test_replay_both_views(self):
        g, replay = Game(27), Game(27)
        tape = []
        while not g.done:
            tape.append(reference(g))
            g.step(tape[-1])
            if g.tick % 9 == 0:
                g.render(1)[:] = 0
                g.render(0)
        for action in tape:
            replay.step(action)
        self.assertEqual(vars(g), vars(replay))
        for style in (0, 1):
            frame = g.render(style)
            self.assertEqual(frame.dtype, np.uint8)
            self.assertEqual(frame.shape, (280, 450, 3))
            np.testing.assert_array_equal(frame, replay.render(style))


class Validate(unittest.TestCase):
    def test_integral_float_rejected_before_move(self):
        g = Game(2)
        initial = (g.tick, g.x)
        with self.assertRaises(ValueError):
            g.step(1.0)
        self.assertEqual((g.tick, g.x), initial)

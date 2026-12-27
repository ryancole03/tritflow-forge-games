"""Supplied exact-state controls; no RGB decoding or future pattern access."""
from copy import deepcopy
from unittest import TestCase

import numpy as np

from studio.rift_runner import ACTIONS, CONTACT, Game, LIMIT, NEUTRAL


def shortcut(g):
    """Track the target and shoot without leaving the starting lane."""
    if g.ax != g.x:
        return 3 if g.ax > g.x else 4
    if g.ay != g.y:
        return 5 if g.ay > g.y else 6
    return 7


def reference(g):
    """Use an early strafe to close aim error, otherwise dodge at the deadline."""
    if g.locked and g.hp == 1:
        return 7
    offset = g.gap - g.lane
    if offset and (abs(offset) >= g.eta or offset * (g.x - g.ax) > 0):
        return 1 if offset < 0 else 2
    return shortcut(g)


def finish(game, policy):
    tape = []
    while not game.done and len(tape) < LIMIT:
        tape.append(policy(game))
        game.step(tape[-1])
    return tape


class TestRiftRunner(TestCase):
    def test_dodge_changes_aim_and_impact(self):
        g = Game(7)
        for _ in range(4):
            g.step(NEUTRAL)
        self.assertEqual(g.eta, 1)
        still = deepcopy(g)
        g.step(1 if g.gap < 0 else 2)
        still.step(NEUTRAL)
        self.assertEqual((g.hull, g.ax, g.event), (3, g.lane, 'EVADE'))
        self.assertEqual((still.hull, still.ax, still.event), (2, 0, 'HURT'))
        self.assertNotEqual(g.lane, still.lane)
        self.assertEqual(g.eta, 8)

    def test_seal_cancels_imminent_hit_but_partial_damage_does_not(self):
        # Controlled late-volley fork, same pose, target and paths.
        g = Game(11)
        g.left, g.eta, g.hull = CONTACT-12, 1, 1
        g.ax, g.ay = g.x, g.y
        g.hp, g.score = 2, 3
        finish_now = deepcopy(g)
        finish_now.hp, finish_now.score = 1, 4
        dodge = deepcopy(g)
        self.assertEqual(shortcut(g), shortcut(finish_now))
        self.assertNotEqual(reference(g), reference(finish_now))
        g.step(7)
        finish_now.step(7)
        dodge.step(reference(dodge))
        self.assertTrue(g.done and not g.won)
        self.assertEqual((finish_now.seals, finish_now.hull), (1, 1))
        self.assertFalse(dodge.done)
        self.assertEqual(dodge.hull, 1)

    def test_contact_even_with_evasion(self):
        g = Game(18)
        for _ in range(CONTACT):
            g.step(0 if g.lane == g.gap else 1 if g.gap < g.lane else 2)
        self.assertEqual((g.hull, g.left, g.done, g.won), (3, 0, True, False))
        with self.assertRaises(RuntimeError):
            g.step(NEUTRAL)
        for bad in (-1, len(ACTIONS), 1.5):
            with self.assertRaises(ValueError):
                Game(1).step(bad)

    def test_drift_and_visible_cues(self):
        g = Game(23)
        u, v = g.drift()
        expected = g.x + u, g.y + v
        for _ in range(g.period):
            g.step(NEUTRAL)
        self.assertEqual((g.x, g.y), expected)
        before = deepcopy(vars(g))
        other = deepcopy(g)
        other.gap *= -1
        aim = deepcopy(g)
        aim.ax = 1
        moved = deepcopy(g)
        moved.y = 1 if g.y != 1 else -1
        for style in (1, 0):
            frame = g.render(style)
            self.assertEqual(frame.shape, (284, 456, 3))
            self.assertEqual(frame.dtype, np.uint8)
            changed = frame != other.render(style)
            self.assertTrue(changed[170:219].any())  # incoming paths
            self.assertTrue(changed[230:258, 100:230].any())  # lane strip
            for branch in (aim, moved):
                self.assertTrue((frame != branch.render(style))[32:170].any())
            frame[:] = 0
            self.assertTrue(g.render(style).any())
        self.assertEqual(vars(g), before)

    def test_recovery_and_stationary_control(self):
        g = Game(4)
        for _ in range(5):
            g.step(NEUTRAL)
        self.assertEqual(g.hull, 2)
        finish(g, reference)
        self.assertTrue(g.won)
        stationary = Game(4)
        finish(stationary, shortcut)
        self.assertTrue(stationary.done and not stationary.won)

    def test_witness_and_replay(self):
        for seed in (0, 5, 19, 47):
            g = Game(seed)
            tape = finish(g, reference)
            self.assertTrue(g.won, seed)
            self.assertEqual((g.score, g.tick), (25, len(tape)))
            replay = Game(seed)
            for action in tape:
                replay.step(action)
            self.assertEqual(vars(replay), vars(g))
            for style in (0, 1):
                np.testing.assert_array_equal(replay.render(style), g.render(style))


class DriftIndicator(TestCase):
    def test_new_cadence_visible(self):
        game = Game(6)
        game.seals = 3
        game._spawn()
        self.assertEqual(game.period, 3)
        other = deepcopy(game)
        other.period = 4
        for style in (0, 1):
            self.assertTrue(np.any(game.render(style) != other.render(style)))

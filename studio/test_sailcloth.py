"""Development-only checks. Both helms read simulator state, not pixels."""

from math import atan2, degrees, sqrt
import unittest

import numpy as np

from studio.sailcloth import ACTIONS, Game, LIMIT, SEA, STYLES


def _steer(game, heading):
    difference = (heading - game.heading + 180) % 360 - 180
    if abs(difference) < 5:
        return 0
    return 1 if difference < 0 else 2


def reference(game, fixed=None):
    """Privileged two-tack geometry; no route table or rollout."""
    target = fixed or (55 if game.wind_from > 90 else 25)
    gx, gy, _ = game.gates[game.passed]
    if not game.passed:
        # Open side of the fork, relative to the fixed start line centre.
        side = -1 if game.shoals[0][0] > 200 else 1
    elif game.passed == 3:
        side = -1 if game.gates[2][0] > 200 else 1
    else:
        side = 1 if gx > 200 else -1
    # Start the turn before the return layline: momentum carries through the luff.
    if side * (game.x - gx) >= sqrt(3) * (game.y - gy) - 16:
        side = -side
    turn = _steer(game, side * 60)
    if turn or game.sheet == target:
        return turn
    return 3 if game.sheet > target else 4


def direct(game):
    if game.sheet != 25:
        return 3 if game.sheet > 25 else 4
    gx, gy, _ = game.gates[game.passed]
    return _steer(game, degrees(atan2(gx - game.x, game.y - gy)))


class WindLoomTests(unittest.TestCase):
    def test_reach_feedback_and_visibility(self):
        a, b = Game(17), Game(17)
        a.reaches, b.reaches = (0, 180, 0, 0), (0, 0, 0, 180)
        for style in range(2):
            np.testing.assert_array_equal(a.render(style), b.render(style))
        while not a.passed and not a.done:
            command = reference(a)
            a.step(command)
            b.step(command)
        self.assertEqual((a.passed, b.passed), (1, 1))
        self.assertAlmostEqual(a.wind_from - b.wind_from, 180)
        for style in range(2):
            self.assertFalse(np.array_equal(a.render(style), b.render(style)))
        for g in (a, b):
            g.heading = 60
            g.sheet = 25
        self.assertGreater(b.drive, a.drive)
        a.sheet = b.sheet = 55
        self.assertGreater(a.drive, b.drive)

    def test_timeout_and_illegal_commands(self):
        g = Game(2)
        for action in (-1, len(ACTIONS), 0.25):
            with self.assertRaises(ValueError):
                g.step(action)
        self.assertEqual(g.tick, 0)
        for _ in range(LIMIT):
            g.step(0)
        self.assertTrue(g.done)
        self.assertFalse(g.won)
        self.assertEqual((g.x, g.y, g.score), (200, 392, 0))
        with self.assertRaises(RuntimeError):
            g.step(0)

    def test_change_only_wind_then_brake(self):
        # Same northbound order and close sheet. Only the beamward wind pulls.
        head, reach = Game(4), Game(4)
        for g, wind in ((head, 0), (reach, -60)):
            g.phase, g.prevailing, g.sheet = 0, wind, 25
            g.step(0)
        self.assertEqual(head.vy, 0)
        self.assertAlmostEqual(reach.vy, -2.7 / 4)
        reach.step(5)
        self.assertAlmostEqual(reach.y, 392 - 2.7 / 4 * 1.35)
        reach.prevailing = 0
        reach.step(0)
        self.assertAlmostEqual(reach.vy, -2.7 / 4 * .35 * .75)

    def test_sheet_and_turn(self):
        close, eased = Game(8), Game(8)
        for _ in range(5):
            close.step(3)
            eased.step(0)
        for g in (close, eased):
            for _ in range(6):
                g.step(1)
            self.assertEqual(g.heading, 300)
        self.assertGreater(close.drive, eased.drive * 50)
        self.assertLess(close.x, eased.x)
        close.step(4)
        self.assertEqual(close.sheet, 35)

    def test_shoal_stops_motion_but_not_helm(self):
        g = Game(6)
        x, y, radius = g.shoals[1]
        g.x, g.y = x, y + radius + 3.1
        g.vy = -1
        g.step(0)
        self.assertGreater(g.bump, 0)
        self.assertEqual(g.vy, 0)
        for _ in range(18):
            g.step(2)
        for _ in range(10):
            g.step(0)
        self.assertGreater(g.y, y + radius + 12)
        self.assertEqual(g.bump, 0)

    def test_crossing_point_not_endpoint_and_return_pass(self):
        g = Game(5)
        x, y, half = g.gates[0]
        g.x, g.y, g.vx, g.vy = x + half + .5, y + .1, -1, -2
        g.step(0)
        self.assertLess(g.x, x + half)
        self.assertEqual(g.passed, 0)  # Missed by .45 at the actual crossing.
        g.vx, g.vy = 0, 2
        g.step(0)
        self.assertEqual(g.passed, 1)
        g.x, g.y = g.gates[3][0], g.gates[3][1] + .2
        g.vy = -1
        g.step(0)
        self.assertEqual(g.passed, 1)  # Finish out of order.

    def test_visible_controls_gate_and_replay(self):
        a, b = Game(1), Game(1)
        for view in range(len(STYLES)):
            before = a.render(view)
            self.assertEqual(before.dtype, np.uint8)
            b.sheet = 25
            self.assertFalse(np.array_equal(before[190:226, SEA:], b.render(view)[190:226, SEA:]))
            b.sheet = a.sheet
            b.passed = 1
            self.assertFalse(np.array_equal(before[280:310, :SEA], b.render(view)[280:310, :SEA]))
            b.passed = 0
            before[:] = 0
            self.assertTrue(a.render(view).any())
        for i in range(42):
            action = reference(a)
            a.step(action)
            b.step(action)
            if i % 7 == 0:
                a.render(i % 2)
        self.assertEqual(vars(a), vars(b))
        np.testing.assert_array_equal(a.render(1), b.render(1))
        self.assertEqual(a.render().shape, b.render(1).shape)
        self.assertFalse(np.array_equal(a.render(), b.render(1)))

    def test_moving_the_fork_breaks_the_same_first_tack(self):
        open_water, blocked = Game(1), Game(1)
        x, y, r = blocked.shoals[0]
        blocked.shoals = ((400 - x, y, r), *blocked.shoals[1:])
        for _ in range(70):
            action = reference(open_water)
            open_water.step(action)
            blocked.step(action)
            self.assertFalse(open_water.bump)
            if blocked.bump:
                break
        self.assertGreater(blocked.bump, 0)
        self.assertGreater(blocked.y, open_water.y)

    def test_witness_vs_pointing_at_the_line(self):
        for seed in (0, 1, 2, 3, 17, 23):
            with self.subTest(seed=seed):
                tack, straight = Game(seed), Game(seed)
                while not straight.done:
                    straight.step(direct(straight))
                self.assertEqual(straight.passed, 0)
                while not tack.done:
                    tack.step(reference(tack))
                self.assertTrue(tack.won, (seed, tack.passed, tack.x, tack.y))
                self.assertGreaterEqual(tack.score, 4)
                for style in range(2):
                    self.assertTrue(tack.render(style).any())

"""Privileged, hand-written pace notes, not an RGB driver."""

import unittest

import numpy as np

from studio.dust_circuit import Game, LIMIT


def shortcut(g):
    # Retain the ability to pass: floor it on every non-steering tick.
    action = reference(g)
    return action if action >= 3 else 1


def reference(g):
    start, _, bank, base = g.bend(g.pos)

    def safe(speed, lane):
        # Distance covered at speeds still above the cap, braking from next tick.
        cap = base + 2 - abs(lane - bank)
        return speed <= cap or sum(range(speed, cap, -2)) < start - g.pos

    def priority(lane):
        traffic = -4 < g.gap(lane) <= 9
        return traffic, abs(lane - bank), abs(lane - g.lane)

    gas = min(8, g.speed + 1 + g.draft)
    if g.draft and g.speed < 7 and g.gap(g.lane) > 6 and safe(gas, g.lane):
        return 1
    target = min(range(3), key=priority)
    if target != g.lane:
        side = g.lane + (1 if target > g.lane else -1)
        if not priority(side)[0] and safe(g.speed, side):
            return 4 if side > g.lane else 3
    if safe(gas, g.lane):
        return 1
    return 0 if safe(g.speed, g.lane) else 2


class DustCircuitTests(unittest.TestCase):
    def test_bank_changes_safe_entry_and_visible_limit(self):
        inside, outside = Game(8), Game(8)
        for g, bank in ((inside, 0), (outside, 2)):
            g.bends[0] = (5, 28, bank, 3)
            g.lane, g.speed = 0, 5
        for view in (0, 1):
            a, b = inside.render(view), outside.render(view)
            self.assertFalse(np.array_equal(a[240:267, 179:195], b[240:267, 179:195]))
            self.assertFalse(np.array_equal(a[85:160], b[85:160]))
        inside.step(0)
        outside.step(0)
        self.assertEqual((inside.pos, outside.pos, outside.event), (5, 1, "SKID"))
        outside.step(1)
        self.assertEqual(outside.speed, 1)
        outside.step(1)
        outside.step(1)
        self.assertEqual((outside.pos, outside.speed, outside.event), (7, 3, ""))

    def test_braking_distance(self):
        early, late = Game(9), Game(9)
        for g, action in ((early, 2), (late, 0)):
            g.bends[0] = (12, 34, 0, 3)
            g.rivals = {1: 11, 2: 20}
            g.lane, g.speed = 0, 8
            g.step(action)
            g.step(2)
        self.assertEqual((early.pos, early.speed), (10, 4))
        self.assertEqual((late.pos, late.event), (9, "SKID"))
        early.step(1)
        self.assertEqual((early.pos, early.speed), (15, 5))

    def test_wake_and_pass(self):
        near, far = Game(2), Game(2)
        far.rivals[1] = 15
        for view in (0, 1):
            self.assertFalse(np.array_equal(near.render(view)[:32], far.render(view)[:32]))
        near.step(1)
        far.step(1)
        self.assertEqual((near.speed, far.speed), (5, 4))
        near.bends[0] = (60, 82, 2, 3)
        near.rivals[1], near.speed = near.pos + 4, 8
        near.step(1)
        self.assertEqual((near.event, near.gap(1)), ("BOXED", 4))
        near.step(3 if 0 not in near.rivals else 4)
        for _ in range(3):
            near.step(1)
        self.assertLess(near.gap(1), 0)
        near.step(4 if near.lane == 0 else 3)
        self.assertEqual(near.event, "BLOCK")

    def test_matched_races_and_replay(self):
        wins = 0
        for seed in range(8):
            g, replay, flat = (Game(seed) for _ in range(3))
            with self.assertRaises(ValueError):
                g.step(-1)
            tape = []
            while not g.done:
                tape.append(reference(g))
                g.step(tape[-1])
            for action in tape:
                replay.step(action)
            self.assertEqual(vars(g), vars(replay))
            self.assertLessEqual(g.tick, LIMIT)
            with self.assertRaises(ValueError):
                g.step(0)
            while not flat.done:
                flat.step(shortcut(flat))
            self.assertFalse(flat.won)
            wins += g.won
            for view in (1, 0):
                frame = g.render(view)
                self.assertEqual(frame.shape, (280, 456, 3))
                frame[:] = 0
                np.testing.assert_array_equal(g.render(view), replay.render(view))
        self.assertGreaterEqual(wins, 7)


def camp(g):
    """After passing the centre rival, block it instead of following banks."""
    if g.gap(1) > -4:
        return reference(g)
    if g.lane != 1:
        return 4 if g.lane == 0 else 3
    return 1

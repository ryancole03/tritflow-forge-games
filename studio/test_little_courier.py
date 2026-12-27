"""Privileged map controls, independent of the player and rendering."""

from itertools import permutations
import unittest

import numpy as np

from studio.little_courier import Game, LIMIT, MOVES, RED, _centre, distance


def _drive(g, avoid):
    if not g.parcels:
        return 0
    if g.rush in g.parcels:
        goal = g.rush
    else:
        def cost(route):
            return sum(distance(a, b) for a, b in zip((g.pos,) + route, route))
        goal = min(permutations(sorted(g.parcels)), key=cost)[0]
    x, y = g.pos
    dx, dy = goal[0] - x, goal[1] - y
    for gap, action in sorted(((abs(dx), 1 if dx < 0 else 2),
                               (abs(dy), 3 if dy < 0 else 4)), reverse=True):
        mx, my = MOVES[action]
        if gap and (not avoid or not g.crossing((x + mx, y + my))):
            return action
    return 0


def reference(g):
    return _drive(g, True)


def shortcut(g):
    return _drive(g, False)


def _last_stop(phase):
    g = Game(0)
    g.pos, g.rush = (2, 1), (3, 1)
    g.parcels, g.deadline, g.hearts = {g.rush}, 2, 1
    g.lanes[1] = (1, 4, phase)
    return g


class LittleCourierTests(unittest.TestCase):
    def test_gap_changes_delivery(self):
        open_lane, blind, careful = map(_last_stop, (2, 3, 3))
        for g in (open_lane, blind):
            g.step(shortcut(g))
        self.assertTrue(open_lane.won)  # Safe to leave a threatened bay.
        self.assertTrue(blind.done and blind.hit and not blind.won)
        self.assertEqual(reference(careful), 0)
        careful.step(0)
        self.assertTrue(careful.crossing((4, 1)))
        careful.step(reference(careful))
        self.assertTrue(careful.won)
        self.assertEqual(careful.tick, careful.deadline)
        with self.assertRaises(ValueError):
            careful.step(0)

    def test_bump_and_recover(self):
        g = _last_stop(3)
        g.hearts = 2
        with self.assertRaises(ValueError):
            g.step(-1)
        g.step(2)
        self.assertEqual((g.tick, g.pos, g.hearts, g.score), (1, (2, 1), 1, 3))
        g.step(2)
        self.assertTrue(g.won and not g.hit)

    def test_near_parcel_costs_the_rush(self):
        direct, near = Game(1), Game(1)
        for g in (direct, near):
            g.pos, g.rush, g.deadline = (2, 1), (5, 1), 5
            g.parcels = {g.rush, (1, 1), (4, 2), (5, 2)}
            g.lanes[1] = (-1, 4, 3)
        near.step(1)
        self.assertEqual(near.score, 1)
        for g in (direct, near):
            while not g.done:
                g.step(reference(g))
        self.assertTrue(direct.won)
        self.assertTrue(near.tick == near.deadline and near.rush in near.parcels)

    def test_map_and_clock_cues(self):
        for style in (0, 1):
            g = _last_stop(3)
            x, y = _centre(g.rush, style)
            frame = g.render(style)
            self.assertEqual(frame.shape, (280, 450, 3))
            self.assertEqual(frame.dtype, np.uint8)
            self.assertTupleEqual(tuple(frame[y, x+15]), RED)
            g.step(0)
            clear = g.render(style)
            self.assertNotEqual(tuple(clear[y, x+15]), RED)
            self.assertFalse(np.array_equal(frame[:44, 260:320], clear[:44, 260:320]))
            g.rush = (0, 0)  # Same parcel, but no longer marked express.
            normal = g.render(style)
            badge = np.s_[y-18:y, x:x+19]
            self.assertFalse(np.array_equal(clear[badge], normal[badge]))

    def test_reference_replay(self):
        wins = 0
        for seed in range(12):
            g, replay = Game(seed), Game(seed)
            for _ in range(LIMIT):
                if g.done:
                    break
                action = reference(g)
                g.render(g.tick % 2).fill(0)
                g.step(action)
                replay.step(action)
                self.assertEqual(vars(g), vars(replay))
            self.assertTrue(g.done)
            wins += g.won
            for style in (0, 1):
                np.testing.assert_array_equal(g.render(style), replay.render(style))
        self.assertGreaterEqual(wins, 10)

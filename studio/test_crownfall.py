"""Privileged tactical witnesses, not pixel policies. No retained plans."""
from collections import deque
from copy import deepcopy
import unittest

import numpy as np

from studio.crownfall import Game, LIMIT, STEPS, march


def _cavalry(g, greedy):
    # Breadth first to the nearest safe strike. Do not spend the last unit
    # until it can trade for the only remaining hill defender.
    reds = g.reds
    queue = deque([(g.lance, None)])
    seen = {g.lance}
    while queue:
        pos, first = queue.popleft()
        for d, p in enumerate(STEPS[pos]):
            if p == -1 or p in g.rocks or p in reds:
                continue
            order = first if first is not None else 4+d
            target = STEPS[p][d]
            if g.shots and target in reds:
                if greedy or target in g.guards:
                    return order
                continue
            danger = reds.intersection(STEPS[p])
            if danger:
                if len(g.guards) == 1 and danger == g.guards:
                    return order
            elif p not in seen:
                seen.add(p)
                queue.append((p, order))
    return 4


def _standard(g):
    # Search only the runner's small map, including the two counter-marches.
    start = (g.flag, g.forts - g.taken, g.marshal)
    queue = deque([(start, None)])
    seen = {start}
    walls = g.rocks | {g.wreck}
    while queue:
        (pos, hills, red), first = queue.popleft()
        for d, p in enumerate(STEPS[pos]):
            if p == -1 or p in walls or p == red or red in STEPS[p]:
                continue
            order = first if first is not None else d
            reply = red
            if p in hills:
                if len(hills) == 1:
                    return order
                reply = march(red, p, walls | {g.lance})
            state = (p, hills - {p}, reply)
            if state not in seen:
                seen.add(state)
                queue.append((state, order))
    return 0


def reference(g):
    return _cavalry(g, False) if g.guards else _standard(g)


def shortcut(g):
    return _cavalry(g, True) if g.guards else _standard(g)


def finish(g, policy=reference):
    tape = []
    while not g.done:
        tape.append(policy(g))
        g.step(tape[-1])
    return tape


class Crownfall(unittest.TestCase):
    def opening(self):
        g = Game(0)
        g.forts = frozenset((0, 6, 34))
        g.guards = set(g.forts)
        g.rocks = frozenset((2, 14))
        g.marshal, g.flag, g.lance = 22, 17, 24
        return g

    def test_greedy_capture_costs_the_last_hill(self):
        g = self.opening()
        other = deepcopy(g)
        self.assertEqual(shortcut(g), 6)
        g.step(6)
        self.assertIsNone(g.marshal)
        self.assertEqual(g.shots, 1)
        self.assertTrue(g.done and not g.won)
        shifted = self.opening()
        shifted.marshal = 29
        shifted.step(6)
        self.assertEqual(shifted.shots, 2)
        finish(shifted)
        self.assertTrue(shifted.won)
        finish(other)
        self.assertTrue(other.won)
        self.assertIn(other.wreck, (1, 7))

    def test_trade_closes_one_flank(self):
        for flank, turn in ((1, 4), (7, 6)):
            g = self.opening()
            g.guards, g.lance, g.shots = {0}, 8, 0
            g.flag, g.taken = 8, {6, 34}
            g.step(turn)
            self.assertEqual(g.wreck, flank)
            g.step(turn-4)
            self.assertEqual(g.flag, 8)
            finish(g)
            self.assertTrue(g.won)

    def test_countermarch_and_recovery(self):
        g = self.opening()
        g.guards.remove(34)
        g.shots, g.flag = 1, 33
        g.step(3)
        self.assertEqual(g.marshal, 23)
        self.assertEqual(g.taken, {34})
        escape = deepcopy(g)
        g.step(0)  # Ignore the new attack on the cavalry.
        self.assertTrue(g.done and not g.won)
        escape.step(4)
        self.assertFalse(escape.done)
        g = self.opening()
        g.step(0)
        g.step(1)
        finish(g)
        self.assertTrue(g.won)
        with self.assertRaises(RuntimeError):
            g.step(0)

    def test_visible_threat_ammunition_and_wreck(self):
        for style in (0, 1):
            g = self.opening()
            frame = g.render(style)
            self.assertEqual(frame.shape, (280, 450, 3))
            for field, new in [('marshal', 29), ('shots', 1), ('wreck', 8)]:
                altered = deepcopy(g)
                setattr(altered, field, new)
                self.assertFalse(np.array_equal(frame, altered.render(style)))

    def test_replay_and_witness(self):
        for seed in range(8):
            g, replay = Game(seed), Game(seed)
            tape = finish(g)
            self.assertTrue(g.won, seed)
            self.assertLessEqual(len(tape), LIMIT)
            for action in tape:
                replay.step(action)
            self.assertEqual(vars(g), vars(replay))
            for style in (1, 0):
                np.testing.assert_array_equal(g.render(style), replay.render(style))

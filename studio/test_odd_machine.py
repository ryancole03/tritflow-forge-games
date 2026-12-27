"""Structured public-state controls, not RGB players. No hidden drum reads in either policy."""

import unittest

import numpy as np

from studio.odd_machine import Game, LIMIT


def _deduce(row):
    if row.count(0) == 1:
        return [out or 6 - sum(row) for out in row]
    return row


def _plan(rows, dial, goal):
    """At most two three-way wildcard branches. Unknown outputs aren't plans."""
    if not goal:
        return ()
    for key, out in enumerate(rows[dial]):
        if out and goal[0] in (0, out):
            rest = _plan(rows, (dial + out) % 4, goal[1:])
            if rest is not None:
                return (key,) + rest
    return None


def shortcut(g):
    if not g.printing:
        return 3
    row = _deduce(g.seen[g.dial])
    want = g.goal[len(g.tape)]
    if want in row:
        return row.index(want)
    if not want:
        return 0
    return want - 1 if not row[want - 1] else row.index(0)


def reference(g):
    rows = [_deduce(row) for row in g.seen]
    plan = _plan(rows, g.dial, g.goal[len(g.tape):])
    if plan:
        return plan[0] if g.printing else 3
    if g.printing:  # Entered early by a different player.
        return shortcut(g)
    row = rows[g.dial]
    if 0 in row:
        return row.index(0)
    # A known dial reaches every other dial in exactly one probe.
    return next(key for key, out in enumerate(row) if 0 in rows[(g.dial + out) % 4])


def _fixture():
    g = Game(0)
    g.dial = 0
    g._drums = [[1, 2, 3], [2, 3, 1], [3, 1, 2], [1, 3, 2]]
    g.goal = (2, 1, 0, 1, 2, 0, 2, 3)
    return g


def _play(g, actions):
    for key in actions:
        g.step(key)
    return g


class OddMachineTest(unittest.TestCase):
    def test_equal_output_different_history(self):
        left = _play(_fixture(), [0, 0])
        right = _play(_fixture(), [1, 2])
        self.assertEqual((left.last[2], right.last[2]), (2, 2))
        self.assertEqual((left.dial, right.dial), (3, 0))
        # Even a further identical probe yielding 1 leaves different first keys.
        for g in (left, right):
            _play(g, [0, 3, 1])
        self.assertEqual(left.score, 1)
        self.assertTrue(right.done and not right.won)
        self.assertTrue(_play(left, [1, 0, 0, 0, 0, 1, 0]).won)

    def test_no_probe_guess_and_revealed_evidence(self):
        a, b = _fixture(), _fixture()
        b._drums[0] = [2, 1, 3]
        for style in (0, 1):
            np.testing.assert_array_equal(a.render(style), b.render(style))
        for g in (a, b):
            g.step(shortcut(g))
            g.step(shortcut(g))
        self.assertEqual(a.score, 1)
        self.assertTrue(b.done and not b.won)
        for style in (0, 1):
            self.assertFalse(np.array_equal(a.render(style), b.render(style)))

    def test_recovery_and_alternate_prints(self):
        g = _play(_fixture(), [3, 1, 3])
        self.assertEqual((g.dial, g.tape, g.score), (2, [], 0))
        self.assertTrue(_play(g, [2, 0, 2, 1, 2, 2, 2, 2]).won)
        for keys in ([1, 1, 0, 0, 0, 0, 1, 0], [1, 1, 2, 2, 2, 0, 0, 1]):
            self.assertTrue(_play(_fixture(), [3, *keys]).won)

    def test_budget_and_rejections(self):
        g = _fixture()
        for bad in (-1, 4, 1.0):
            with self.assertRaises(ValueError):
                g.step(bad)
        _play(g, [0] * 12)
        self.assertEqual((g.probes, g.printing, g.tape), (0, True, []))
        _play(g, [3] * (LIMIT - 12))
        self.assertTrue(g.done and not g.won)
        with self.assertRaises(ValueError):
            g.step(0)

    def test_visible_cues(self):
        for style in (0, 1):
            g = _fixture()
            base = g.render(style)
            self.assertEqual(base.shape, (280, 456, 3))
            self.assertEqual(base.dtype, np.uint8)
            for attr, change in (("dial", 2), ("goal", (1,) + g.goal[1:]),
                                 ("printing", True), ("tape", [2]), ("probes", 9)):
                other = _fixture()
                setattr(other, attr, change)
                self.assertFalse(np.array_equal(base, other.render(style)), attr)
            g.seen[3][2] = 2
            self.assertFalse(np.array_equal(base, g.render(style)))

    def test_reference_and_replay(self):
        for seed in range(16):
            g = Game(seed)
            actions = []
            for _ in range(LIMIT):
                actions.append(reference(g))
                g.step(actions[-1])
                if g.done:
                    break
            self.assertTrue(g.won, seed)
            replay = _play(Game(seed), actions)
            frames = [g.render(0), g.render(1)]
            for style in (1, 0):
                np.testing.assert_array_equal(frames[style], replay.render(style))
            self.assertEqual(vars(g), vars(replay))


def survey(g):
    """Explore every dial without inspecting the goal; print wildcard with key 0."""
    rows = [_deduce(row) for row in g.seen]
    row = rows[g.dial]
    if g.printing:
        want = g.goal[len(g.tape)]
        return row.index(want) if want in row else 0
    if 0 in row:
        return row.index(0)
    return next((k for k, v in enumerate(row) if 0 in rows[(g.dial+v) % 4]), 3)

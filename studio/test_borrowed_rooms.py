"""Development diagnostics only. Both couriers get geometry and pose for free."""
from copy import deepcopy
import unittest

import numpy as np

from studio import borrowed_rooms as rooms


FORWARD, LEFT, RIGHT, BACK, HANDLE, PULL = range(6)


def _walk(g, direction):
    return (FORWARD, RIGHT, BACK, LEFT)[(direction - g.facing) % 4]


def _deliver(g, door):
    x, y = g.pos
    dx = g.doors[door][0] - x
    if y == g.gallery and dx:
        return _walk(g, 1 if dx > 0 else 3)
    return _walk(g, 0)


def shortcut(g):
    """Shortest initial passage, including a prudent rest, ignoring bell effects."""
    if g.cargo is not None or (g.pos == g.benches[1] and g.steps < g.capacity):
        return HANDLE
    return _deliver(g, g.initial)


def _predict(observation, lit):
    # Each bell transposes exactly two doors. Even a null result identifies it.
    a, b = observation
    fixed = a if a == b else 3 - a - b
    return lit if lit == fixed else 3 - lit - fixed


def reference(g):
    """Probe both benches. Rewire if necessary, then take the shorter spur.

    Privileged geometry, pose and instrument memory (including current lamp
    after departure); never reads untested wiring. Designed from reset.
    """
    home, middle = g.benches
    if g.cargo == home:
        # A test followed by carrying north restores the original light.
        return PULL if g.tests[0] is None else HANDLE
    if g.cargo is None:
        if g.pos == middle and g.steps < g.capacity:
            return HANDLE
        return _deliver(g, g.lit)
    if g.tests[1] is None:
        return PULL

    def cost(i):
        x, y = g.doors[i]
        return abs(x) + y - middle[1]

    after = _predict(g.tests[1], g.lit)
    if min(cost(after), cost(g.lit)) > g.capacity:
        # Neither direct departure nor a pull at this bench suffices.
        # If the first bell would leave this lamp unchanged, shift it here
        # before going back. Otherwise walk back to ring the first bell.
        if g.pos == middle and _predict(g.tests[0], g.lit) == g.lit:
            return PULL
        return PULL if g.pos == home else _walk(g, 2)
    if g.pos != middle:
        return _walk(g, 0)
    return PULL if cost(g.lit) < cost(after) else HANDLE


def _play(g, policy):
    while not g.done:
        g.step(policy(g))
    return g.won


def _advance(g, n):
    for _ in range(n):
        g.step(FORWARD)


class BorrowedRoomsTest(unittest.TestCase):
    def test_witness_and_initial_map(self):
        wins = 0
        for seed in range(64):
            with self.subTest(seed=seed):
                g = rooms.Game(seed)
                self.assertTrue(_play(g, reference))
                self.assertLess(g.tick, rooms.LIMIT)
                self.assertNotIn(None, g.tests)
                wins += _play(rooms.Game(seed), shortcut)
        self.assertGreater(wins, 0)
        self.assertLess(wins, 64)

    def test_deep_routes_need_both_bells(self):
        orders = set()
        for seed in range(64):
            g = rooms.Game(seed)
            reachable = [i for i, (x, y) in enumerate(g.doors)
                         if abs(x) + y - g.benches[1][1] <= g.capacity]
            if len(reachable) != 1:
                continue
            target, = reachable
            self.assertNotEqual(target, g.initial)
            for i in range(2):
                trial = deepcopy(g)
                trial._ring(i)
                self.assertNotEqual(trial.lit, target)
                trial._ring(1-i)
                if trial.lit == target:
                    orders.add(i)
            self.assertTrue(_play(g, reference))
        self.assertEqual(orders, {0, 1})

    def test_hidden_bell_same_view_opposite_turns(self):
        # Same initial map. The centre gate closes in both worlds; different
        # past observations are required to distinguish the two side doors.
        for seed in range(3):
            a = rooms.Game(seed)
            a.lit = a.initial = 1
            a.capacity = a.steps = max(abs(x) + y for x, y in a.doors) - a.benches[1][1]
            a.fixed = (1, 0)
            b = deepcopy(a)
            b.fixed = (1, 2)
            for style in range(2):
                np.testing.assert_array_equal(a.render(style), b.render(style))
            self.assertFalse(_play(deepcopy(a), shortcut))
            for g in (a, b):
                g.step(HANDLE)
                _advance(g, g.benches[1][1])
                g.step(HANDLE)
                g.step(PULL)
            for style in range(2):
                self.assertFalse(np.array_equal(a.render(style), b.render(style)))
            for g in (a, b):
                g.step(PULL)
                g.step(HANDLE)
                _advance(g, g.gallery - g.pos[1])
            for style in range(2):
                np.testing.assert_array_equal(a.render(style), b.render(style))
            self.assertEqual((reference(a), reference(b)), (RIGHT, LEFT))
            # Committing to the wrong spur costs more than the spare steps.
            wrong = deepcopy(b)
            wrong.step(RIGHT)
            _advance(wrong, wrong.doors[2][0])
            self.assertLess(wrong.steps, 2 * wrong.doors[2][0])
            for g in (a, b):
                self.assertTrue(_play(g, reference))

    def test_stage_before_pull_changes_route(self):
        for seed in range(3):
            g = rooms.Game(seed)
            g.initial = g.lit = 0
            g.fixed = (0, 1)
            g.capacity = g.steps = g.gallery - g.benches[1][1] + g.doors[2][0] + 4
            g.step(HANDLE)
            _advance(g, g.benches[1][1])
            other = deepcopy(g)
            for branch, order in ((g, (HANDLE, PULL)), (other, (PULL, HANDLE))):
                for action in order:
                    branch.step(action)
                branch.step(HANDLE)
                _advance(branch, branch.gallery - branch.pos[1])
            self.assertEqual((g.lit, other.lit), (0, 2))
            for style in range(2):
                np.testing.assert_array_equal(g.render(style), other.render(style))
            self.assertTrue(_play(g, shortcut))
            self.assertFalse(_play(other, shortcut))

    def test_recovery_requires_other_bell(self):
        for seed in range(4):
            g = rooms.Game(seed)
            far = max((0, 2), key=lambda i: g.doors[i][1])
            g.initial = g.lit = far
            g.fixed = (1, far)
            g.capacity = g.steps = g.gallery - g.benches[1][1] + g.doors[2][0] + 3
            g.step(PULL)
            g.step(HANDLE)
            g.step(PULL)
            self.assertIn('HANDS FULL', g.message)
            _advance(g, g.benches[1][1])
            g.step(FORWARD)  # premature departure
            g.step(BACK)
            g.step(HANDLE)
            self.assertEqual(g.steps, g.capacity)
            self.assertEqual(g.cargo, g.pos)
            g.step(PULL)
            self.assertEqual(g.tests[1], (far, far))
            self.assertEqual(reference(g), BACK)
            self.assertTrue(_play(g, reference))
            self.assertNotEqual(g.lit, far)

    def test_side_loop_skips_bell(self):
        checked = 0
        for seed in range(32):
            g = rooms.Game(seed)
            g.fixed = (2, 1)
            g.initial = g.lit = 1
            g.capacity = g.steps = max(g.capacity, g.doors[1][1] - g.benches[1][1])
            # Take an actual generated loop to bypass the first bell.
            side = next(s for s in (-1, 1) if (s, 0) in g.floor)
            width = next(x for x in range(2, 5) if (x * side, 1) in g.floor)
            if 2 * width + g.benches[1][1] > g.capacity:
                continue
            checked += 1
            out, back = (RIGHT, LEFT) if side > 0 else (LEFT, RIGHT)
            g.step(HANDLE)
            g.step(out)
            _advance(g, width)
            g.step(back)
            _advance(g, g.benches[1][1])
            g.step(back)
            _advance(g, width)
            g.step(out)
            self.assertEqual(g.pos, g.benches[1])
            self.assertEqual(g.lit, 1)
            self.assertTrue(_play(g, shortcut))
        self.assertGreater(checked, 0)

    def test_contact_fracture_and_terminal(self):
        for seed in range(2):
            g = rooms.Game(seed)
            for bad in (-1, len(rooms.ACTIONS), 1.5):
                with self.assertRaises(ValueError):
                    g.step(bad)
            self.assertEqual(g.tick, 0)
            g.step(HANDLE)
            g.step(BACK)
            self.assertEqual((g.pos, g.steps), (g.benches[0], g.capacity))
            g.step(FORWARD)
            g.step(HANDLE)
            self.assertIsNone(g.cargo)
            while not g.done:
                g.step(BACK if g.pos[1] else FORWARD)
            self.assertEqual(g.message, 'GLASS BROKE')
            with self.assertRaises(RuntimeError):
                g.step(LEFT)
            for style in range(2):
                self.assertEqual(g.render(style).shape, (330, 520, 3))

    def test_depth_hides_and_reveals_wall(self):
        for seed in range(3):
            g = rooms.Game(seed)
            g.pos = (0, 4)
            g.facing = 2
            # Hide the staged flask behind a wall on the same sightline.
            g.floor.remove((0, 2))
            other = deepcopy(g)
            other.floor.remove((0, 1))
            for style in range(2):
                image = g.render(style)
                self.assertEqual(image.dtype, np.uint8)
                np.testing.assert_array_equal(image, other.render(style))
                image.fill(0)
                self.assertTrue(g.render(style).any())
            g.floor.add((0, 2))
            other.floor.add((0, 2))
            for style in range(2):
                self.assertFalse(np.array_equal(g.render(style), other.render(style)))
            self.assertEqual(g.tick, 0)


if __name__ == '__main__':
    unittest.main()

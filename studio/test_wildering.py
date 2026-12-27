"""Structured-state diagnostics, not RGB agents."""
from copy import copy
import unittest

import numpy as np

from studio.wildering import ACTIONS, COST, Game, HELP, LIMIT


def shortcut(g):
    """Gather only: fill the food pack first, chop when it can wait."""
    return 0 if g.food <= 2 and g.bush else 1


def _value(g, outlook):
    if g.done:
        return 1000 * int(g.won) + g.life
    # Diminishing returns on surplus, extra value for stores before a closure.
    food = (0, 13, 23, 29, 34, 37)[g.food]
    wood = (0, 7, 14, 18, 22, 24, 26)[g.wood]
    cover = min(g.roof, sum(COST[w] for w in outlook))
    reserve = min(g.food, outlook.count('SNOW') + 1)
    return (100 * g.life + food + wood + 3 * min(4, g.bush) + (0, 9, 14)[g.axe]
            + 8 * g.roof + 4 * cover + 4 * reserve)


def _options(g):
    for job in range(len(ACTIONS)):
        branch = copy(g)  # the schedule is never mutated by step
        branch.step(job)
        yield job, branch


def reference(g):
    """Exact daytime transitions, at most 30 steps, no weather beyond the five cards."""
    sky = g.forecast
    choices = []
    for job, first in _options(g):
        now = _value(first, sky[1:])
        later = now if first.done else max(_value(b, sky[2:]) for _, b in _options(first))
        choices.append((later, now, job))
    return max(choices)[2]


class WilderingTests(unittest.TestCase):
    def test_opening(self):
        self.assertLessEqual(len(HELP), 200)
        g = Game(11)
        for action in (-1, len(ACTIONS)):
            with self.assertRaises(ValueError):
                g.step(action)
        self.assertEqual(vars(g), vars(Game(11)))
        for _, branch in _options(g):
            self.assertEqual((branch.life, branch.tick), (4, 1))

    def test_weather_reverses_only_surviving_opening(self):
        for pair, required in [(('GALE', 'SUN'), 2), (('SUN', 'SNOW'), 0)]:
            g = Game(4)
            g.tick = LIMIT - 2
            g.weather[-2:] = pair
            g.life = g.food = 1
            g.roof = 0
            winning = [a for a, b in _options(g) if not b.done and any(c.won for _, c in _options(b))]
            self.assertEqual(winning, [required])
            self.assertEqual(reference(g), required)

    def test_spend_wood_now_to_gain_later(self):
        g = Game(0)
        g.weather[:3] = ['SUN'] * 3
        plain = copy(g)
        g.step(3)
        plain.step(1)
        self.assertEqual((g.wood, plain.wood), (1, 3))
        for branch in (g, plain):
            branch.step(1)
        self.assertEqual((g.wood, plain.wood, g.axe), (5, 4, 1))
        g.step(1)
        self.assertEqual((g.wood, g.axe), (6, 0))

    def test_depletion_snow_and_recovery(self):
        g = Game(3)
        g.weather[:4] = ['GALE', 'SNOW', 'SUN', 'SUN']
        g.step(0)
        self.assertEqual((g.food, g.bush, g.roof), (5, 0, 0))
        g.step(1)
        self.assertEqual((g.wood, g.life), (2, 3))
        g.step(4)
        self.assertEqual((g.food, g.life, g.bush), (2, 4, 2))
        g.step(0)
        self.assertEqual((g.food, g.bush), (3, 2))

    def test_cues_and_hidden_suffix(self):
        g = Game(5)
        for style in (0, 1):
            frame = g.render(style)
            self.assertEqual(frame.shape, (280, 456, 3))
            self.assertEqual(frame.dtype, np.uint8)
            for field in ('food', 'bush', 'axe', 'roof', 'life', 'wood'):
                other = copy(g)
                setattr(other, field, 0 if getattr(g, field) else 1)
                self.assertFalse(np.array_equal(frame, other.render(style)), field)
            other = copy(g)
            other.weather = g.weather.copy()
            other.weather[5] = 'SNOW' if g.weather[5] != 'SNOW' else 'SUN'
            np.testing.assert_array_equal(frame, other.render(style))
            self.assertEqual(reference(g), reference(other))
            other.weather[1] = 'GALE' if g.weather[1] != 'GALE' else 'SUN'
            self.assertFalse(np.array_equal(frame, other.render(style)))

    def test_replay_and_gather_control(self):
        winners = set()
        for seed in range(8):
            g, replay, gather = (Game(seed) for _ in range(3))
            tape = []
            while not g.done:
                tape.append(reference(g))
                g.step(tape[-1])
            for job in tape:
                replay.step(job)
            self.assertEqual(vars(g), vars(replay))
            for style in (1, 0):
                np.testing.assert_array_equal(g.render(style), replay.render(style))
            with self.assertRaises(ValueError):
                replay.step(0)
            while not gather.done:
                gather.step(shortcut(gather))
            self.assertFalse(gather.won)
            if g.won:
                self.assertEqual(g.score, LIMIT)
                winners.add(tuple(tape))
        self.assertGreater(len(winners), 1)


def sunshine(g):
    """Same planner, but replace the unseen future with fair weather."""
    view = copy(g)
    view.weather = g.weather[:g.tick+1] + ['SUN'] * (LIMIT - g.tick - 1)
    return reference(view)

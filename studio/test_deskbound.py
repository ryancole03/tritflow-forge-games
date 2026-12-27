"""State-reading diagnostics, not RGB policies."""
from copy import deepcopy
import unittest

import numpy as np

from studio.deskbound import Game, LIMIT


def reference(g):
    """Route a cut chain into mismatches, then copy into remaining holes."""
    wrong = [i for i, need in enumerate(g.needs) if g.files[i] != need]
    if g.clip:
        slots = [i for i in wrong if g.needs[i] == g.clip and (not g.copied or not g.files[i])]
        if not slots:
            return 4  # Cancel an inconvenient copy after manual play.
        target, command = slots[0], 5
    else:
        misplaced = [i for i in wrong if g.files[i]]
        if misplaced:
            target, command = misplaced[0], 3
        else:
            target, command = g.files.index(g.needs[wrong[0]]), 4
    window, row = divmod(target, 3)
    if g.focus != window:
        return 0
    return (command, 2, 1)[(row - g.rows[window]) % 3]


# Rotate the top row, then duplicate each middle file into the next bottom row.
_MACRO = (3, 0, 5, 0, 5, 0, 5, 2, 4, 0, 1, 5, 1, 4, 0, 1, 5, 1, 4, 0, 2, 5)


def shortcut(g):
    return _MACRO[g.tick % len(_MACRO)]


def office():
    g = Game(0)
    g.focus, g.rows = 0, [0, 0, 0]
    g.needs = 'SUN SEA BEE FIR FOX SEA GEM BEE FOX'.split()
    g.files = ['FIR', 'SEA', '', 'GEM', 'FOX', '', 'SUN', 'BEE', '']
    return g


def run(g, policy):
    while not g.done:
        g.step(policy(g))
    return g.won


class Deskbound(unittest.TestCase):
    def test_focus_changes_last_paste(self):
        right = office()
        for action in _MACRO[:-1]:
            right.step(action)
        self.assertEqual((right.score, right.clip), (8, 'BEE'))
        wrong = deepcopy(right)
        right.step(3)  # Blocked; copy still loaded.
        wrong.step(0)
        for g in (right, wrong):
            while g.tick < LIMIT - 1:
                g.step(3)
        self.assertEqual(right.files, wrong.files)
        self.assertEqual(right.rows, wrong.rows)
        for style in (0, 1):
            self.assertFalse(np.array_equal(right.render(style)[36:240], wrong.render(style)[36:240]))
        right.step(5)
        wrong.step(5)
        self.assertTrue(right.won)
        self.assertTrue(wrong.done and not wrong.won)
        self.assertEqual(wrong.clip, 'BEE')

    def test_macro_and_changed_start(self):
        self.assertTrue(run(office(), shortcut))
        altered = office()
        # Reverse rotation: every unique file is still misplaced.
        altered.files[0], altered.files[3], altered.files[6] = 'GEM', 'SUN', 'FIR'
        self.assertFalse(run(deepcopy(altered), shortcut))
        self.assertTrue(run(altered, reference))

    def test_wrong_swap_recovery_and_copy_guard(self):
        g = office()
        for action in (3, 2, 5):
            g.step(action)
        self.assertEqual((g.files[1], g.clip), ('FIR', 'SEA'))
        g.step(5)
        g.step(1)
        g.step(5)
        self.assertEqual(g.files, office().files)
        for action in (2, 4, 5):
            g.step(action)
        self.assertTrue(g.copied)
        self.assertEqual(g.files, office().files)
        g.step(4)
        self.assertFalse(g.clip)
        self.assertTrue(run(g, reference))

    def test_both_views_show_clipboard_and_request(self):
        g = office()
        g.step(3)
        other = deepcopy(g)
        other.clip = 'GEM'
        other.needs[0] = 'SEA'
        for style in (0, 1):
            a, b = g.render(style), other.render(style)
            self.assertFalse(np.array_equal(a[36:240], b[36:240]))
            self.assertFalse(np.array_equal(a[248:], b[248:]))

    def test_replay_and_alternate_order(self):
        for seed in range(12):
            a, b = Game(seed), Game(seed)
            while not a.done:
                move = reference(a)
                a.step(move)
                b.step(move)
                self.assertEqual(vars(a), vars(b))
            self.assertTrue(a.won)
            for style in (1, 0):
                np.testing.assert_array_equal(a.render(style), b.render(style))
        g = office()
        for action in (2, 4, 0, 1, 5):
            g.step(action)
        self.assertEqual(g.files[5], 'SEA')
        self.assertTrue(run(g, reference))

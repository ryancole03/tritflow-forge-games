"""Development-only evidence for all batches. Run as python -m studio.review.

References may use private state. A style intervention checks simulation and
geometry, NOT player comprehension, strategy independence or visual transfer.
"""
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
import math
import random
import sys
import time

import numpy as np

from studio.catalog import GAMES


def check(condition, context):
    if not condition:
        raise AssertionError(context)


def state(g):
    return int(g.tick), bool(g.done), bool(g.won), float(g.score)


def observe(g, style):
    image = g.render(style)
    check(image.dtype == np.uint8 and image.ndim == 3 and image.shape[2] == 3, 'RGB')
    return image, sha256(image.tobytes()).hexdigest()


def play(m, seed, policy, verify=False):
    g = m.Game(seed)
    trace = []
    actions = []
    check(state(g)[:3] == (0, False, False), seed)
    while not g.done:
        a = int(policy(g))
        check(0 <= a < len(m.ACTIONS), a)
        actions.append(a)
        g.step(a)
        check(g.tick == len(actions) <= m.LIMIT and math.isfinite(g.score), (seed, state(g)))
        if verify:
            trace.append(state(g))
    return int(g.won), tuple(actions), trace


def replay(m, seed, tape, trace):
    left, right = m.Game(seed), m.Game(seed)
    geometry = []
    frames = set()
    for t in range(len(tape) + 1):
        if t in (0, 1, len(tape)//2, len(tape)):
            a, x = observe(left, 0)
            b, y = observe(right, 1)
            check(x == observe(right, 0)[1] and y == observe(left, 1)[1], 'render order')
            check(x != y and a.shape == b.shape, 'style identity or size mismatch')
            frames.add(x)
            # A palette substitution cannot split a region of equal RGB into
            # multiple colors. Check non-functional mappings in both directions.
            for src, dst in ((a, b), (b, a)):
                def codes(arr):
                    return arr[::3, ::3].reshape(-1, 3).astype(np.int32) @ [65536, 256, 1]
                s, d = codes(src), codes(dst)
                order = np.argsort(s)
                geometry.append(bool(np.any((np.diff(s[order]) == 0) & (np.diff(d[order]) != 0))))
        if t < len(tape):
            for g in (left, right):
                g.step(tape[t])
                check(state(g) == trace[t], (seed, t, 'physical replay'))
    check(all(geometry) and len(frames) > 1, (seed, 'flat or palette-only'))
    try:
        right.step(0)
    except (ValueError, RuntimeError):
        pass
    else:
        raise AssertionError('terminal step accepted')
    return tuple(a.shape)


def review(slug):
    m = import_module('studio.' + slug)
    reference = import_module('studio.test_' + slug).reference
    check(len(m.STYLES) == 2 and len(set(m.ACTIONS)) == len(m.ACTIONS), slug)
    wins, tapes, lengths, failures = Counter(), [], [], []
    starts = random.Random(260113).sample(range(100_000, 1_000_000), 48)
    opening = [set(), set()]
    for i, seed in enumerate(starts):
        then = time.monotonic()
        won, tape, trace = play(m, seed, reference, True)
        wins['reference'] += won
        if not won:
            failures.append(seed)
        tapes.append(tape)
        lengths.append(len(tape))
        if i < 8:
            shape = replay(m, seed, tape, trace)
            for style in range(2):
                opening[style].add(observe(m.Game(seed), style)[1])
        rng = random.Random(seed + 713)
        wins['uniform'] += play(m, seed, lambda g: rng.randrange(len(m.ACTIONS)))[0]
        for j in range(len(m.ACTIONS)):
            wins['constant_' + str(j)] += play(m, seed, lambda g: j)[0]
        other = starts[(i + 1) % len(starts)]
        # No adaptation; after the recorded tape, repeat its last action.
        result = play(m, other, lambda g: tape[min(g.tick, len(tape)-1)])[0]
        wins['shifted'] += result
        wins['shifted_from_win'] += result * won
        time.sleep((time.monotonic() - then) * .5)
    print(json.dumps(dict(game=slug, starts=len(starts), wins=wins, distinct_tapes=len(set(tapes)),
                          reference_losses=failures, opening_frames_of_8=list(map(len, opening)),
                          reference_duration=[min(lengths), max(lengths)], rgb=shape)), flush=True)


if __name__ == '__main__':
    for name in sys.argv[1:] or GAMES:
        if name not in GAMES:
            raise SystemExit('unknown game')
        review(name)

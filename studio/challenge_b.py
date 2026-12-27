"""Paired batch B probes. Policies use structured state; not RGB play."""
from collections import Counter
from importlib import import_module
import json
import random
import sys
import time

from studio.review import play


BATCH = ('load_choir', 'far_lanterns', 'borrowed_rooms')


def probe(slug):
    m = import_module('studio.' + slug)
    test = import_module('studio.test_' + slug)
    starts = random.Random(91041).sample(range(4_000_000, 5_000_000), 128)
    shortcut = reference = gains = losses = 0
    touched = Counter()
    # Changes relative to matched reference. Disabling an unused action
    # cannot change this trajectory, so don't re-run it.
    changes = Counter()
    for seed in starts:
        begin = time.monotonic()
        win, tape, _ = play(m, seed, test.reference)
        weak = play(m, seed, test.shortcut)[0]
        reference += win
        shortcut += weak
        gains += win > weak
        losses += win < weak
        for removed in sorted(set(tape)):
            touched[removed] += 1
            for replacement in range(len(m.ACTIONS)):
                if removed == replacement:
                    continue

                def policy(g):
                    action = test.reference(g)
                    return replacement if action == removed else action

                changes[removed, replacement] += play(m, seed, policy)[0] - win
        time.sleep((time.monotonic() - begin) * .5)
    result = {}
    for i, name in enumerate(m.ACTIONS):
        best, sub = max((reference + changes[i, j], j)
                        for j in range(len(m.ACTIONS)) if j != i)
        result[name] = dict(used=touched[i], best=best, substitute=m.ACTIONS[sub])
    print(json.dumps(dict(game=slug, starts=len(starts), reference=reference,
                          shortcut=shortcut, gained=gains, lost=losses,
                          removed=result)), flush=True)


if __name__ == '__main__':
    for name in sys.argv[1:] or BATCH:
        if name not in BATCH:
            raise SystemExit('unknown game')
        probe(name)

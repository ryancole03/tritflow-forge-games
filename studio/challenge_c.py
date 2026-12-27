"""Quick-play probes: matched policies, first-move recovery, blind cycles."""
from collections import Counter
from importlib import import_module
from itertools import product
import json
from random import Random
from time import monotonic, sleep

STARTERS = ("berry_basket", "mirror_moth", "pocket_putt")
from studio.review import play


def compare(name):
    m = import_module('studio.' + name)
    t = import_module('studio.test_' + name)
    totals = Counter()
    cycles = Counter()
    for seed in Random(31057).sample(range(8000000, 9000000), 128):
        start = monotonic()
        win, actions, _ = play(m, seed, t.reference)
        short = play(m, seed, t.shortcut)[0]
        totals.update(reference=win, shortcut=short, gains=int(win > short), losses=int(win < short))
        for i in range(len(m.ACTIONS)):
            def first(g):
                return i if g.tick == 0 else t.reference(g)
            totals['first_' + str(i)] += play(m, seed, first)[0]
        for n in (1, 2, 3):
            for tape in product(range(len(m.ACTIONS)), repeat=n):
                cycles[tape] += play(m, seed, lambda g: tape[g.tick % n])[0]
        sleep((monotonic() - start) * .5)
    print(json.dumps(dict(game=name, starts=128, **totals, best_cycle=cycles.most_common(1))), flush=True)


if __name__ == '__main__':
    for slug in STARTERS:
        compare(slug)

"""Freeze best single substitutions from the challenge before testing new seeds."""
from importlib import import_module
from random import Random
from time import monotonic, sleep
import json
import sys
from studio.challenge_b import BATCH
from studio.review import play


def check(row):
    name = row['game']
    assert name in BATCH
    m = import_module('studio.' + name)
    reference = import_module('studio.test_' + name).reference
    replacements = {m.ACTIONS.index(k): m.ACTIONS.index(v['substitute'])
                    for k, v in row['removed'].items() if v['used'] and v['best'] >= row['reference']}
    delta = dict.fromkeys(replacements, 0)
    seen = dict.fromkeys(replacements, 0)
    wins = 0
    for seed in Random(92102).sample(range(7000000, 8000000), 128):
        t = monotonic()
        win, tape, _ = play(m, seed, reference)
        wins += win
        for i, j in replacements.items():
            if i not in tape:
                continue
            seen[i] += 1
            def sub(g):
                action = reference(g)
                return j if action == i else action
            delta[i] += play(m, seed, sub)[0] - win
        sleep(.5 * (monotonic() - t))
    print(name, wins, [(i, j, seen[i], wins + delta[i]) for i, j in replacements.items()])


if __name__ == '__main__':
    with open(sys.argv[1]) as source:
        for line in source:
            row = json.loads(line)
            check(row)

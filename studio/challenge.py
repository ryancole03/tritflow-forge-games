"""Red team: try to win without the suspected strategic demand."""
from collections import Counter
from itertools import combinations
from random import Random
from time import monotonic, sleep

from studio import foundry_line as factory, sailcloth as sea, soundings_lab as case
from studio import test_foundry_line as ft, test_sailcloth as st, test_soundings_lab as ct
from studio.review import play


def open_loop(g):
    # Choose two mics that separate the three complementary pairs *before*
    # hearing any replies. If this works, adaptive questioning is unnecessary.
    def distinguishable(pair):
        return len({tuple(kit[a] == kit[b] for a, b in pair) for kit in g.kits})
    i, j = max(combinations(range(5), 2), key=lambda pair: distinguishable([g.channels[k] for k in pair]))
    tape = [case.NEXT_MIC]*i + [case.ASK_A, case.ASK_B, case.CHECK] + [case.NEXT_MIC]*(j-i) + [case.ASK_A, case.ASK_B]
    if g.tick < len(tape):
        return tape[g.tick]
    live = [i for i, kit in enumerate(g.kits) if ct._consistent(g, kit)]
    assert live
    return ct._accuse(g, live[0])


def greedy(g):
    choices = []
    for n, s in enumerate(g.stations, 1):
        if s.phase == 'DONE':
            continue
        if s.phase in ('BURNT', 'CRACK'):
            choices.append((3, s.order.due, n+3))
        elif s.phase == 'EMPTY':
            choices.append((2, s.order.due, n))
        else:
            start, end = s.order.window(s.phase)
            free = g.press_until if s.phase == 'HEAT' else g.bath_until
            if s.age >= start and g.tick >= free:
                choices.append((0, end-s.age, n))
    return min(choices)[2] if choices else 0


def main():
    counts = Counter()
    for seed in Random(4821).sample(range(2000000, 3000000), 128):
        start = monotonic()
        for module, name, policy in [(case, 'preplanned', open_loop), (case, 'adaptive', ct.reference),
                                     (sea, 'direct', st.direct), (sea, 'adaptive_sheet', st.reference),
                                     (factory, 'serial', ft._serial), (factory, 'greedy', greedy),
                                     (factory, 'reservations', ft.reference)]:
            counts[name] += play(module, seed, policy)[0]
        for trim in (15, 25, 35, 45, 55, 65):
            counts['fixed_' + str(trim)] += play(sea, seed, lambda g: st.reference(g, trim))[0]
        sleep(.5 * (monotonic() - start))
    print(dict(counts))


if __name__ == '__main__':
    main()

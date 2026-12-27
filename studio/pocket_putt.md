# Pocket Putt — Batch C brief

One flag, four shots. Tap **0 Soft**, **1 Medium** or **2 Hard**. Each press rolls the ball all the way to rest. The arrow turns back after a fast pass; use the old ball mark and track to judge the return. Sink it before the last shot runs out. No clock or aiming mode.

Two side views: a stitched felt landscape with a white bead, pennant, dotted trail and spare balls; a graph-paper contour sketch with an inked ball, target pin, traced roll and tally marks. Show the outcome, remaining shots and power choices in both.

A seeded course varies tee-to-pin distance, net climb and one or two rounded humps or dips. Unlike sailing, there is no steering after commitment; unlike interception, no timing or evasion. At the same range a climb should stop a shot that runs past on a descent. Compare always hard against reading the terrain. Try staging with short strokes versus deliberately overshooting then tapping back. Verify recovery, visible shot consequences and changed starts; human comprehension and closest-policy comparisons remain open.

## Prototype notes

The dark slot marks the capture zone (within 20 pixels at rest). The top strip reports the last miss or result. Power bars show relative strength; the underline remembers your last choice. Each horizontal pixel burns one unit, climbing costs another per pixel and descent refunds it. Shots have 40/110/220 units. The side stops clip travel. This is deliberately not full physics: away from the boundaries the energy bill depends on net rise, not the order of bumps. Score is 400 minus the current gap; only sinking wins.

`test_pocket_putt.reference` reads exact positions, elevations and powers to choose the closest energy, without simulating futures. `shortcut` always hits hard. Neither is learned or a screen reader. Tests include matched inclines, two routes and recovery. Original procedural art and glyphs; Python standard library and NumPy only. Automated panels and human play pending.

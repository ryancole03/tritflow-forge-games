# Forest Watch — original clock prototype

Guide the blue scout to the gold flag on the right within 72 ticks. **0 Wait**
(also the clock default), **1 Left**, **2 Right**, **3 Up**, **4 Down**, **5 Toss
up**, **6 Toss down**. Play one step at a time or let the patrols march. Every
command costs one tick, even walking into a tree or throwing without a stone.

* In Fern hollow look for round trees, reed clumps, red eyes and the hooded
  scout. In Night surveillance look for striped barriers, green chevrons,
  hatched red sectors with beam edges and a blue diamond. Both are north up.
* Dotted trails end at gold stops. White pointers show patrol travel. Guards
  sweep left, seeing one row either side per column of distance, up to three
  columns. A tree on the ray blocks it. Grass hides its occupant. The patrol
  column itself is dangerous within one row of the guard, even when distracted.
* The destination must be safe **before and after** the guards advance.
  First sighting sends you to the clearing left of that patrol, same row;
  second ends the run. Time and spent stones do not reset. Score is furthest
  safe column reached plus one for reaching the flag.
* Two stones total. Toss toward the upper or lower stop of the next trail
  (including one you're on). That guard turns away immediately, moves toward
  the sound, then holds at the stop until the gold countdown runs out.
  The beam returns at the end of move four. A new toss replaces the old lure.

Seeds vary start and exit rows, patrol phases, paths, openings and grass.
One or two short patrols watch **both** openings continuously: save a stone
for each. Hide in approach grass, draw that guard away from your row, then
cross. Or throw earlier from the clearing and take the other gap. A long
patrol can be passed by waiting for a natural opening. Misspending both
stones can leave a run unwinnable before timeout.

**Decision checks.** Unlike Little Courier, waiting for a moving gap cannot
always work: a short trail never exposes a gap until you divert the watcher.
Unlike Clockwork Castle, no counterattack or damage exchange resolves a
threat: use tree shadows and grass, and draw the guard to the right end.
At row 3 on a trail spanning 2–5, tossing up instead of down leaves a guard
within one row at the crossing even though both throws extinguish the beam.

`test_forest_watch` supplies structured-state diagnostics, not visual players.
`shortcut` rushes the nearest opening; `reference` knows exact bounds, grass,
heading and reflection rules, checking four positions for long trails. Tests
also prescribe the alternate short crossing. The generator repeats three
parallel wall/trail sections; the reference need not exploit every shadow.
Original procedural NumPy art and tiny lettering; no external assets. Human
legibility, live nearest-policy comparisons and independent admission remain
open. No training or distribution claim.

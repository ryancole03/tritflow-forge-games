# Wild Orchard — design brief (advanced, turn based)

Fill three fruit orders **and** feed nesting birds in six years. Spend one action each spring, summer, fall and winter. There is no wall clock. Each seed shuffles the bare bed, flowering tree and green crop, assigns three distinct peak seasons, chooses which order needs 5 rather than 8 and requests two or three nests. No future random events.

* Grow (0/1/2 for A/B/C) plants bare ground or prunes a flowering tree. A shoot needs one more turn before bloom. Pruning raises the next ripe yield from 1 to 3.
* Bees (3/4/5) pollinate a bloom. The next frame has green fruit (pick for 1), then one season of ripe fruit (+2 if the season matches that tree's peak). Pick with 6/7/8. Any pick leaves a plain bloom.
* Unpicked ripe fruit drops at the end of that turn. It feeds one nest and returns a vigorous bloom worth as much as a pruned one. Waiting (9) and mistimed work still advance growth. Reach every quota within 24 turns or lose. Extra fruit cannot substitute for a missed nest or order.

Read the letter, stage, crop total/goal and peak at each tree. BASE shows ripe yield before the peak bonus, PICK shows the actual current return. Landscape: seasonal hills and canopies, order placards under each tree. Botanical section: three stacked root-to-fruit specimens with labelled records. Both retain the season, bird goal, last action and ripening cues.

**Decision before building.** Unlike Pop Garden's timely bloom selection, deliberately losing a peak crop here can secure a nest and improve the *next* harvest. Unlike Wildering's gather/craft survival loop, fixed plots have competing ripening windows; a ripe crop and a green crop may compete for the same turn. Hold the plot fixed and compare picking its green fruit, waiting for peak, and leaving it for birds. Early picking can recover a final missing unit, or stagger crops; feeding birds first and alternating full crops is another strategy.

**Diagnostic only.** The test reference reads exact plot stages, vigour, quotas and season, and knows growth timing and bonuses. It establishes nests, then targets peak harvests and fills remaining orders. The shortcut takes any fruit immediately before resuming the same management. Neither is an RGB policy or a solvability proof. Prototype only: automated panel results, live nearest-policy comparisons, human comprehension and admission remain open. All art and glyphs are procedural here; no external assets.

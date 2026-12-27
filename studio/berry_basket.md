# Berry Basket — Batch C prototype brief

Catch eight of ten falling berries. Each key advances one row: 0 left, 1 stay, 2 right. Move first, then collect in the basket's lane. A spiked thorn costs one berry (floor zero); a miss just spends a chance. Win immediately at eight or lose after the last drop. The header shows the target, feedback and fruit left.

Start near an easy catch, then vary lanes and drop thorns across early approaches or beside landing fruit. Unlike Wind Loom, interception takes one lane per press with no drift or heading. Unlike Glassworks, there's no inventory scheduling: just time a crossing. Hold outside danger until the last moment, or take a side step and double back. Counterexample: same approaching fruit, add a thorn just below it; rushing straight there now loses progress.

Compare cut-paper orchard (seeded strawberries, star burrs, woven basket, dotted trails) to neon arcade (pixel berries, electric mines, luminous scoop, converging rails). Check the row directly above the rim in both. All art and lettering drawn in code; Python and NumPy only. Test policies read exact visible positions and timing, not pixels or unrevealed drops. Reference avoids landing thorns; shortcut heads straight for the lowest berry. Neither is learned. Human legibility, alternate policies and closest live comparisons unverified; no independent skill claim.

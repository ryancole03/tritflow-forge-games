# Paint Parade • elementary prototype

Sort a procession of 15 masks, three per float. Press **0**, **1** or **2** for the pair that shares the lead mask's defining feature. Compare the examples **within** a pair: only the outline, print or eye count stays the same. Paint always duplicates eye count, never the only clue. New floats change the defining feature and deal new pairs. No timer. Score 12 hits by the end; misses spend masks, not lives. The strip shows hits, masks left and the last result (on a miss, your choice > correct choice).

* **Puppet show:** match the large lead puppet on the lit plinth to the numbered canopies. The rest march left on poles with each choice.
* **Print room:** match the large framed proof at upper right to a numbered specimen row. The smaller proofs feed upwards. Look for cut edges, ink textures and eye slots.

A local seeded shuffle chooses the first three features without replacement, then switches twice more. A separate permutation maps the active values to booths on each float. Irrelevant values differ within each pair. Candidates are independent draws, so booths can repeat; sorting by elimination across the line is unreliable. Instead of matching within one pair, compare all three pairs for a feature that partitions them. A hue-only policy can follow the eye round but cannot adjust to changed outlines or prints: hold candidate and example colours fixed and swap only the two booths' invariant shapes.

**Nearest decisions:** Mirror Moth requires remembering an ordered demonstration; here all evidence remains visible and copying a sequence fails when masks change. Witness Room spends queries to distinguish testimony; here examples are reliable, and each choice irreversibly routes an item rather than buying evidence. These are design contrasts, not measured policy transfers.

Tests supply structured-state diagnostics, not learned or RGB play: `reference` reads the example and lead feature triples directly and compares their common component; `shortcut` votes by paint alone. Original procedural art and lettering; Python and NumPy only. Human play, legibility, matched panel checks and nearest live-policy comparisons pending. Not admitted or cleared for training.

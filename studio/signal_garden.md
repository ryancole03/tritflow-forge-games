# Signal Garden — advanced Studio prototype

Design brief: build a reusable sensor mixer X and two irrigation valves Y and Z. Each seed sets a pair of watering schedules. Wire gates so that a single circuit waters both beds correctly through eight changes in the weather. Debug using the complete sensor and target traces, not a supplied circuit. Manual only; no time pressure. Two original views: a cable patch bay and a working greenhouse with animated pipes.

## How to play

Read across each row. The gold marker shows the current sample. In the patch bay, follow the coloured cables from the four buses and read binary digits. In the greenhouse, follow the inlet pipes; high trace means on, low means off. Water feeds a buffer tank X or a seedling Y or Z. In both views a red mark on Y or Z means its output differs from the NEED row immediately below. The top bar names any faulty bed at the current sample.

* **0 Module** moves the gold highlight X → Y → Z. **1 Left** and **3 Right** cycle sources: sensors A/B/C and, on beds, the reusable result X. **2 Gate** cycles AND (both on), OR (either or both), XOR (exactly one), CUT (left on and right off).
* **4 Run** waters one sample. A mistake stalls there and clears the streak. Repair it or **5 Skip** to inspect the next sample. Editing or skipping also clears the streak, merely selecting does not. Eight consecutive successful samples win; otherwise move 48 ends the game. Score counts correct output bits across both schedules plus the streak.

## Generation and controls for comparison

A seeded shuffle covers all eight input combinations. A random mixer of two distinct sensors is combined with the third on one bed and with any sensor on the other. The latter schedule must be distinct, nonconstant and not simply a sensor or the mixer itself. Assign the beds in random order; keep only the schedules, not a solution. Reversing symmetric gates and changing input order can give alternative implementations. Try factoring the two targets together, or work from one bed and revise X when it cannot support the other.

The test-only reference reads the exact sensor and target bit masks and module settings. It knows the operators and the generator's shared-left-input topology, tries up to 24 mixers and matches each bed separately. The direct-wire shortcut also sees the masks and picks the closest individual sensor per bed. Neither is learned or pixel-based. One target depends on all three sensors, so even an independent two-sensor gate per bed cannot always suffice. No hidden schedules or noisy sensors; this is a small combinational synthesis puzzle, not delayed or stateful control.

Compared with **Load Choir**, the issue isn't which joint to brace before a moving load: a connected network can miswater both beds even when no part wears out. A changed sensor row can expose a faulty shared subexpression. Compared with **Glassworks**, don't dispatch separate jobs as windows open: a reactive schedule that reconfigures between samples loses the run. The same circuit must handle all combinations. Direct wiring can match the first sample but cannot implement a three-sensor condition. These are design comparisons; nearest-policy transfer, human play and independent breadth remain unverified.

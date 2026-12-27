# Wildering · advanced, turn based

**Brief:** Keep one traveller alive for 32 nights. A sunny day can be the last chance to pick food before snow, or the only spare turn to turn two sticks into a roof before a gale. The axe pays back over later outings; spending the last stick on it can strand you. Compare surviving on gathered supplies alone. Original NumPy scenery and lettering; no external assets.

Read the forecast from NOW, across the woodland skyline or down the journal margin. Choose one job, then eat one food and take the weather. Sun grows two berries (after picking); gale spends two roof, snow spends one and prevents picking or chopping. Each missing food or roof costs one life. Zero life loses, including on the last night. Bars or tally marks show capacity. In the cutaway the actual roof courses, berry clusters, axe and woodpile also track supplies. The last line reports work and night losses. There is no real-time deadline.

* **0 Pick:** move up to four berries from bush to pack. Both hold six. Leave room before sunny runs or growth is wasted.
* **1 Chop:** add one wood, or four with an axe (one use per outing; six wood max).
* **2 Build:** two wood for two roof points, up to four. Build during bad weather to protect that same night.
* **3 Axe:** one wood makes a two-use axe. **4 Stew:** cook an extra food to recover one life (max four); today's normal meal is still due. Neither job requires going outside. Blocked jobs still spend a day.

Each shuffled eight-day front has four or five sunny days, one or two snows and the rest gales. The first front starts sunny. Five days are shown, including today. Try frequent small repairs or stockpile roof and chop less often with an axe. On one life with one meal, no roof and two wood, gale then sun demands building first; sun then snow demands picking first. A fixed priority cannot cover both.

**Closest comparisons:** Glassworks schedules simultaneous work against thermal windows. Here a missed gathering window changes a living patch and a shared survival budget; starting every available job can waste the last stick. Load Choir uses fatigue and local support to route a moving load. Here storm damage is pooled, and building even a necessary repair too early can lose to starvation during snow. No routing or spatial support calculation.

The test reference gets structured state, the visible forecast, exact transitions and a hand-written stock valuation, not RGB. The gather-only comparison prioritises edible stock; it cannot replace roof. These are development diagnostics, not evidence that optimal play requires every job. Human readability, alternate policies, nearest live-policy comparisons and independent admission remain open.

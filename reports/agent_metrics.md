# Agent versus rules: fixed measurement plan

No live calls yet. Frozen main: `72b7405f7eff5951898af90056fa97d8db57a5cf`.

Qwen3.6 35B in Yandex AI Studio; reasoning disabled. T-1696 router is not included; existing rules fast path only.

Budget: 25 RUB; stop new calls at cumulative 24 RUB. Projection: 57 calls × 0.4 RUB = 22.8 RUB before rules fast-path savings.

| Priority | Frozen test set | Planned | Full N | Selection |
|---|---|---:|---:|---|
| 1 | b2b | 35 | 35 | all frozen test rows |
| 2 | main | 22 | 169 | every eighth frozen test row, zero-based positions 0,8,16,... |
| 3 | challenge | 0 | 70 | not selected: projected cap exhausted by higher priority sets |

Keep the main page on rules. No quality or timing results asserted yet. A deterministic sample cannot establish full-test quality.

Unfinished, not in main: T-1696, T-1658, T-1676, T-1682, T-1685, T-1688, T-1699, T-1710.

JSON fixes all selected and unselected query IDs before any call. All rows currently unmeasured. Actual successful-response spend: 0 RUB.

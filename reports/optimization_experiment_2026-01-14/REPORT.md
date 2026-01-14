# Optimization Experiment (2026-01-14)

This report summarizes the large-scale optimization parameter search defined in `../../optimization_experiment.py` (the canonical experiment runner), its run log, the generated result dataset, and all graphs created from the run. The goal of the experiment is to maximize **blue fuel scored** (and thus expected points) against a fixed **red** opponent configuration in the FRC 2026 simulator.

> Primary metric: `fuel` (blue fuel scored; equal to `blue_pts` in this dataset).  
> Opponent: a consistent red robot created as `make_robot(role="passer", lanePreference="bump")`.

## Artifacts (what to look at)

- Dataset: `data/optimization_results.json`
- Run log: `logs/optimization_experiment.log`
- Graphs: `figures/` (Figures 1–9)
- Auto-generated text report from the original plotting script: `analysis/optimization_report.txt`
- Extra plotting script used for Figures 7–9: `scripts/create_additional_graphs.py`

## Executive summary (high-level)

- **10,154** configs were simulated in **27.4 minutes** using **14 workers** (~**6.18 configs/sec**).
- Baseline (capacity=95, shooting_rate=10, turret=none) scored **97 fuel**.
- Best configuration found scored **530 fuel**: **cap=70, rate=20, intake=25, full turret**.
- Across the entire deduplicated dataset:
  - Typical performance is clustered around **~150 fuel** (median **146**, mean **149.5**).
  - The distribution has a **long right tail**: **P90=209**, **P95=235**, **P99=307**.
- Strong levers (in this data):
  - **Intake rate** (very strong, with interactions with shooting rate)
  - **Accuracy** (strong, roughly linear)
  - **Align time** (strong negative effect)
  - **Max speed / acceleration** (moderate improvements with diminishing returns)
- Weak/unclear levers (in this data):
  - **Cycle variance** (no measurable effect here)
  - **Defense penalty** and **dump time** (small and/or inconsistent effects when averaged)

## 1) What `optimization_experiment.py` actually ran

The experiment is not a single full-factorial grid over every parameter. Instead, it is a **bundle of focused sweeps**, each designed to isolate one dimension (or a curated subset of dimensions), plus a couple of combined “multi-opt” blocks.

### Categories and counts

From `logs/optimization_experiment.log`:

| Category             | Count | What changes                                                          | Notes                                                      |
| -------------------- | ----: | --------------------------------------------------------------------- | ---------------------------------------------------------- |
| `core_grid`          | 2,204 | capacity × shooting_rate × turret (4 types)                           | “Backbone” matrix used for most turret/capacity/rate plots |
| `capacity_deep`      |   846 | capacity (10–150) at key rates, turrets {none, full}                  | Gives the only coverage of capacities above ~120           |
| `intake_sweep`       | 1,040 | intake_rate sweep over coarse cap/rate grid, turrets {none, full}     | Where the overall best config appears                      |
| `accuracy_sweep`     |   880 | accuracy sweep over coarse cap/rate grid, turrets {none, full}        | Shows near-linear accuracy effect                          |
| `speed_sweep`        |   880 | max_speed sweep over coarse cap/rate grid, turrets {none, full}       | Speed helps, then saturates                                |
| `acceleration_sweep` |   880 | acceleration sweep over coarse cap/rate grid, turrets {none, full}    | Moderate effect                                            |
| `align_time_sweep`   |   880 | align_time sweep over coarse cap/rate grid, turrets {none, full}      | Strong negative effect                                     |
| `dump_time_sweep`    |   720 | dump_time sweep over coarse cap/rate grid, turrets {none, full}       | Small/inconsistent effect                                  |
| `variance_sweep`     |   480 | cycle_variance sweep over coarse cap/rate grid, turrets {none, full}  | Flat in this dataset                                       |
| `defense_sweep`      |   480 | defense_penalty sweep over coarse cap/rate grid, turrets {none, full} | Weak/inconsistent effect                                   |
| `multi_opt`          |   576 | curated combos of cap/rate/intake/accuracy × 4 turret types           | High-performing “mixed” region                             |
| `multi_opt2`         |   288 | curated combos of cap/rate/speed/accel × {none, full}                 | Movement-heavy variants                                    |

### Turret modes tested

Turret type is encoded as:

- `none`: no UI toggles enabled
- `move_only`: `shootOnMove=True`, `shootWhileIntaking=False`
- `intake_only`: `shootOnMove=False`, `shootWhileIntaking=True`
- `full`: both toggles enabled

## 2) Run performance and dataset integrity

From the log:

- Runtime: **1,644 seconds** (**27.4 minutes**)
- Workers: **14**
- Throughput: **6.18 configs/sec**

### Duplicates (why 10,154 rows ≠ 10,154 unique configs)

Multiple sweeps overlap the same exact parameter settings (e.g., “default” parameter values occur in many category sweeps). When deduplicating by the full parameter tuple:

- Raw rows: **10,154**
- Unique parameter sets: **9,720**
- Duplicate rows: **434** (and they have **identical fuel**, so they do not change conclusions)

### A note about `cycles`

The dataset contains `cycles`, but in this run it is **always 0**. This indicates the simulator output parsing did not capture cycle counts for these runs (likely a regex/UI text mismatch). The analysis in this report therefore focuses on **fuel/points outcomes**.

## 3) Overall performance distribution

Figure 7 shows the overall distribution after deduplicating overlapping configurations.

![Figure 7: Overall fuel distribution and percentiles](figures/graph7_fuel_distribution.png)

Key takeaways:

- The baseline (**97**) is in the lower tail of outcomes.
- Performance clusters around ~150 fuel:
  - **Median:** 146
  - **Mean:** 149.5
- Heavy tail:
  - **P90:** 209
  - **P95:** 235
  - **P99:** 307
- The “elite” region above 300 fuel is rare (~1.17% of unique configs).

## 4) Top configurations (what actually won)

The top of the leaderboard is dominated by a few distinct “stories”:

1. **High intake + turret synergy** (the overall winner)
2. **Very high shooting rate with favorable turret mode** (notably `move_only`)
3. **Large capacity without turret** (capacity deep dive)

### Global top 10 (unique parameter sets)

| Rank | Fuel | Capacity | Rate | Turret    | Intake | Accuracy | Category           | Name                          |
| ---: | ---: | -------: | ---: | --------- | -----: | -------: | ------------------ | ----------------------------- |
|    1 |  530 |       70 |   20 | full      |     25 |     0.92 | intake_sweep       | intake_i25_c70_r20_full       |
|    2 |  430 |       55 |   30 | move_only |     12 |     0.98 | multi_opt          | opt_c55_r30_i12_a98_move_only |
|    3 |  413 |      116 |   30 | none      |      8 |     0.92 | capacity_deep      | cap_deep_c116_r30_none        |
|    4 |  406 |       60 |   25 | full      |      8 |     0.92 | acceleration_sweep | accel_a17_c60_r25_full        |
|    5 |  404 |      115 |   30 | none      |      8 |     0.92 | capacity_deep      | cap_deep_c115_r30_none        |
|    6 |  404 |       50 |   25 | none      |     25 |     0.92 | intake_sweep       | intake_i25_c50_r25_none       |
|    7 |  403 |       55 |   30 | move_only |     12 |     0.92 | multi_opt          | opt_c55_r30_i12_a92_move_only |
|    8 |  393 |       70 |   30 | full      |      8 |     0.92 | speed_sweep        | speed_s13_c70_r30_full        |
|    9 |  390 |       60 |   30 | full      |      8 |     0.92 | align_time_sweep   | align_t1.5_c60_r30_full       |
|   10 |  382 |       20 |   15 | full      |     23 |     0.92 | intake_sweep       | intake_i23_c20_r15_full       |

Figure 4 includes a larger visual breakdown of the top configurations.

![Figure 4: Top configuration analysis](figures/graph4_top_configs.png)

### The #1 result is an outlier worth sanity-checking

Within `intake_sweep`, the best fuel is **530** and the next best is **404** — a **126 fuel gap**. That gap is large enough that it is worth re-running this exact config directly in the simulator as a validation step.

## 5) Core grid: capacity × shooting rate × turret

The `core_grid` is the most interpretable slice because:

- It is a consistent matrix of (capacity, rate, turret) with other parameters held at defaults.
- It spans shooting rates **2–30** and a dense capacity selection.

### Heatmaps by turret type

![Figure 1: Capacity vs shooting rate heatmaps by turret](figures/graph1_heatmaps.png)

Observations:

- **Very low shooting rates (2–5)** are universally poor regardless of capacity/turret.
- Increasing shooting rate yields large gains early, then shows **diminishing returns** at high rates.
- Capacity effects are **non-monotonic**: more capacity helps, but it does not guarantee higher fuel; there are “sweet spots” where cycle efficiency is higher.

### Turret comparison and where turret helps most

![Figure 3: Turret options analysis](figures/graph3_turret.png)

Key points from the `core_grid` slice:

- **Mean fuel (core grid):** full turret > move_only > intake_only ≈ none.
- The **average benefit** of full turret over no turret is about **+19 fuel** (core grid average).
- Turret benefit is not constant:
  - It peaks at moderate rates (roughly the mid-teens) and becomes smaller at very high rates.

### Shooting-rate deep dive

![Figure 5: Shooting rate deep dive](figures/graph5_rate_analysis.png)

Key interpretation:

- For each fixed shooting rate, there is still a meaningful capacity curve.
- Peak performance by rate suggests:
  - Full turret peaks sharply around a particular rate/capacity combination in the core grid.
  - No-turret peaks later (around high-20s rates) but does not match the best turret-enabled peaks.

### Efficiency and trade-offs (core grid)

![Figure 6: Efficiency and trade-off analysis](figures/graph6_efficiency.png)

Important behaviors:

- **Fuel per capacity point** declines as capacity increases (classic diminishing returns).
- The turret advantage persists across many capacity reductions, but its _marginal_ benefit varies by regime.
- ROI for increasing shooting rate is high early, then **flattens** at high rates.

## 6) Secondary sweep sensitivity (one-parameter sweeps)

These plots come from sweep categories where (for a coarse grid of capacities and rates) exactly one parameter is varied while others remain at defaults.

![Figure 2: Parameter sensitivity analysis](figures/graph2_sensitivity.png)

### Quantifying “how strong” each lever is (in this sweep grid)

The following are approximate directional effects observed in their respective sweep categories (over caps 20–90, rates 10–30, turrets none/full):

- **Intake rate:** strong positive
  - Mean fuel rises from ~55 (intake=1) to ~226 (intake=25).
  - Roughly **+6 fuel per +1 intake** within matched (cap, rate, turret) groups.
- **Accuracy:** strong positive and close to linear
  - Mean fuel rises from ~84 (acc=0.50) to ~162 (acc=1.00).
  - Roughly **+8 fuel per +0.05 accuracy** step.
- **Max speed:** moderate positive with saturation
  - Mean fuel rises from ~112 (speed=5) to ~160 (speed=25).
  - Roughly **+2.2 fuel per +1 ft/s** within matched groups.
- **Acceleration:** moderate positive
  - Mean fuel rises from ~118 (accel=5) to ~159 (accel=35).
  - Roughly **+1.2 fuel per +1 ft/s²** within matched groups.
- **Align time:** strong negative
  - Mean fuel drops from ~160 (align=0.0) to ~121 (align=5.0).
  - Roughly **−4.2 fuel per +0.5s** align-time step (about −8.5 per second).
- **Dump time:** small effect on average; many regimes show zero change, some show measurable spread.
- **Cycle variance:** flat (no measurable effect in this dataset).
- **Defense penalty:** weak and not consistently monotonic across regimes.

## 7) Intake × rate interactions (why the winner looks “weird”)

The overall winner comes from `intake_sweep`, which suggests that intake-rate and shooting-rate interact (i.e., there is a bottleneck handoff between “gathering fuel” and “spending fuel”).

Figure 8 visualizes this explicitly as a best-case heatmap: for each (intake, rate, turret), it keeps the _best capacity_ found in the sweep grid.

![Figure 8: Intake rate vs shooting rate best-case heatmaps](figures/graph8_intake_vs_rate.png)

Interpretation:

- Very low intake rates are always poor, regardless of shooting rate.
- At high intake rates, the best shooting rate is not necessarily “max rate”.
  - In this sweep, the best full-turret cell occurs at **rate=20, intake=25** (fuel=530).
  - For no turret, the best cell occurs at **rate=25, intake=25** (fuel=404).
- This supports the idea that you can over-invest in shooting rate once you are intake-limited (or vice versa).

## 8) Capacity trade-offs across the full dataset (upper envelope)

Figure 9 shows, for each capacity value, the **best fuel achieved** for each turret mode, maximizing over all other parameters.

![Figure 9: Best achievable fuel by capacity](figures/graph9_best_by_capacity.png)

This plot is best read as an _upper envelope_:

- Each point on a curve may correspond to a different shooting rate, intake rate, etc.
- It answers: “If I insist on capacity X, what is the best score we found in this experiment?”

Key takeaways:

- Very high scores are achievable at **moderate** capacities (50–80) when paired with the right throughput parameters.
- Large capacities (115+) enable strong **no-turret** performance in this dataset (capacity deep dive).
- The baseline capacity (95) is not inherently special; it is simply the chosen reference.

## 9) Practical recommendations (based on this data)

These recommendations assume your objective is “maximize expected fuel scored vs the fixed red robot used in this experiment”.

### If you can use a full turret and have high intake potential

- Start by validating the neighborhood around the best config:
  - **cap ~70**, **rate ~20**, **intake high (≥23)**, **full turret**
- Suggested follow-up sweep (not yet run):
  - capacity: 60–85 (step 1–2)
  - shooting rate: 16–24 (step 1)
  - intake: 19–25 (step 1)
  - keep accuracy at your realistic value

### If you cannot use a turret at all

- Best found (in this experiment’s tested space):
  - **413 fuel** at **cap=116, rate=30, turret=none**
- If you want something more “typical” and less spiky:
  - Consider staying in the high-20s shooting-rate range and test capacities around 100–130.

### If you’re optimizing “robustly” (avoid extreme spikes)

- Favor parameters with consistent directional impact:
  - intake ↑, accuracy ↑, align_time ↓
- Treat parameters that look flat/inconsistent in this dataset with caution:
  - cycle_variance, defense_penalty, dump_time

## 10) Limitations (important for interpretation)

- **Single fixed opponent**: all optimization is relative to one red robot profile (passer, bump lane preference). Different opponents could change the optimum.
- **Not a full factorial**: the experiment is a set of sweeps and curated combos, not an exhaustive cross-product of every parameter.
- **No cycle metrics captured**: `cycles` is 0 in the dataset, so we cannot directly validate “why” a config scores more (faster cycles vs fewer misses, etc.).
- **Discrete/aliased parameter grids**: e.g., `intake_sweep` uses capacities 20–90 step 10, so the winner might improve with a finer local sweep.

## Appendix: regenerating the figures

All figures in this folder can be regenerated from the dataset:

```bash
# From repo root
python3 reports/optimization_experiment_2026-01-14/scripts/create_additional_graphs.py \
  --input reports/optimization_experiment_2026-01-14/data/optimization_results.json \
  --out reports/optimization_experiment_2026-01-14/figures
```

Figures 1–6 were originally produced by `create_detailed_graphs.py` (a copy is stored in `scripts/` for provenance).

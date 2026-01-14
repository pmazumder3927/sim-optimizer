#!/usr/bin/env python3
"""
Create detailed visualizations and report from optimization experiment results.
"""

import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT_DIR / "data" / "optimization_results.json"
FIGURES_DIR = ROOT_DIR / "figures"
ANALYSIS_DIR = ROOT_DIR / "analysis"

FIGURES_DIR.mkdir(parents=True, exist_ok=True)
ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

# Load results
print("Loading results...")
with DATA_PATH.open() as f:
    data = json.load(f)

print(f"Loaded {len(data)} configurations")

# Organize data by category
by_category = defaultdict(list)
for r in data:
    by_category[r["category"]].append(r)

# Find baseline
baseline = next((r for r in data if r["capacity"] == 95 and r["shooting_rate"] == 10
                 and r["turret_type"] == "none" and r.get("intake_rate", 8) == 8), None)
baseline_fuel = baseline["fuel"] if baseline else 97

print(f"Baseline fuel: {baseline_fuel}")

# =============================================================================
# FIGURE 1: Core Analysis - Capacity x Shooting Rate Heatmaps
# =============================================================================
print("\nCreating Figure 1: Core heatmaps...")

fig1 = plt.figure(figsize=(20, 16))
fig1.suptitle("Capacity vs Shooting Rate Analysis by Turret Type", fontsize=16, fontweight='bold')

# Get core grid data
core_data = by_category.get("core_grid", [])
if not core_data:
    core_data = [r for r in data if "core" in r["category"]]

# Get unique values
capacities = sorted(set(r["capacity"] for r in core_data))
rates = sorted(set(r["shooting_rate"] for r in core_data))
turret_types = ["none", "move_only", "intake_only", "full"]
turret_labels = ["No Turret", "Shoot on Move Only", "Shoot While Intake Only", "Full Turret"]

for idx, (ttype, tlabel) in enumerate(zip(turret_types, turret_labels)):
    ax = fig1.add_subplot(2, 2, idx + 1)

    # Build heatmap matrix
    heatmap = np.zeros((len(rates), len(capacities)))
    for r in core_data:
        if r["turret_type"] == ttype:
            try:
                ri = rates.index(r["shooting_rate"])
                ci = capacities.index(r["capacity"])
                heatmap[ri, ci] = r["fuel"]
            except ValueError:
                pass

    # Handle missing data
    heatmap = np.ma.masked_where(heatmap == 0, heatmap)

    im = ax.imshow(heatmap, cmap='RdYlGn', aspect='auto',
                   vmin=50, vmax=max(r["fuel"] for r in data))

    # Labels
    ax.set_xticks(range(0, len(capacities), max(1, len(capacities)//10)))
    ax.set_xticklabels([capacities[i] for i in range(0, len(capacities), max(1, len(capacities)//10))])
    ax.set_yticks(range(len(rates)))
    ax.set_yticklabels(rates)
    ax.set_xlabel("Capacity")
    ax.set_ylabel("Shooting Rate")
    ax.set_title(f"{tlabel}")

    plt.colorbar(im, ax=ax, label="Fuel Scored")

plt.tight_layout()
plt.savefig(FIGURES_DIR / "graph1_heatmaps.png", dpi=150, bbox_inches='tight')
print("  Saved: graph1_heatmaps.png")

# =============================================================================
# FIGURE 2: Parameter Sensitivity Analysis
# =============================================================================
print("\nCreating Figure 2: Parameter sensitivity...")

fig2, axes = plt.subplots(3, 3, figsize=(18, 15))
fig2.suptitle("Parameter Sensitivity Analysis (Fuel vs Parameter Value)", fontsize=16, fontweight='bold')

param_configs = [
    ("intake_sweep", "intake_rate", "Intake Rate", "Intake Rate (FUEL/s)"),
    ("accuracy_sweep", "accuracy", "Accuracy", "Accuracy"),
    ("speed_sweep", "max_speed", "Max Speed", "Max Speed (ft/s)"),
    ("acceleration_sweep", "acceleration", "Acceleration", "Acceleration (ft/s²)"),
    ("align_time_sweep", "align_time", "Align Time", "Align Time (s)"),
    ("dump_time_sweep", "dump_time", "Dump Time", "Dump Time (s)"),
    ("variance_sweep", "cycle_variance", "Cycle Variance", "Cycle Variance (±s)"),
    ("defense_sweep", "defense_penalty", "Defense Penalty", "Defense Penalty"),
]

for idx, (cat, param, title, xlabel) in enumerate(param_configs):
    ax = axes[idx // 3, idx % 3]

    sweep_data = by_category.get(cat, [])
    if not sweep_data:
        sweep_data = [r for r in data if cat in r.get("category", "")]

    if sweep_data:
        # Group by parameter value
        by_param = defaultdict(list)
        for r in sweep_data:
            by_param[r.get(param, r.get(param.replace("_", ""), 0))].append(r["fuel"])

        params = sorted(by_param.keys())
        means = [np.mean(by_param[p]) for p in params]
        stds = [np.std(by_param[p]) for p in params]
        mins = [min(by_param[p]) for p in params]
        maxs = [max(by_param[p]) for p in params]

        ax.fill_between(params, mins, maxs, alpha=0.2, color='blue')
        ax.plot(params, means, 'o-', linewidth=2, markersize=6, color='blue')
        ax.axhline(y=baseline_fuel, color='red', linestyle='--', label=f'Baseline ({baseline_fuel})')

        ax.set_xlabel(xlabel)
        ax.set_ylabel("Fuel Scored")
        ax.set_title(title)
        ax.legend()
        ax.grid(True, alpha=0.3)
    else:
        ax.text(0.5, 0.5, f"No data for {cat}", ha='center', va='center', transform=ax.transAxes)
        ax.set_title(title)

# Hide empty subplot
axes[2, 2].axis('off')

plt.tight_layout()
plt.savefig(FIGURES_DIR / "graph2_sensitivity.png", dpi=150, bbox_inches='tight')
print("  Saved: graph2_sensitivity.png")

# =============================================================================
# FIGURE 3: Turret Analysis
# =============================================================================
print("\nCreating Figure 3: Turret analysis...")

fig3, axes = plt.subplots(2, 2, figsize=(16, 12))
fig3.suptitle("Turret Options Analysis", fontsize=16, fontweight='bold')

# 3a: Turret type comparison by shooting rate
ax = axes[0, 0]
for ttype, color, label in [("none", "gray", "No Turret"),
                             ("move_only", "blue", "Shoot on Move"),
                             ("intake_only", "green", "Shoot While Intake"),
                             ("full", "red", "Full Turret")]:
    subset = [r for r in core_data if r["turret_type"] == ttype]
    by_rate = defaultdict(list)
    for r in subset:
        by_rate[r["shooting_rate"]].append(r["fuel"])

    rates_sorted = sorted(by_rate.keys())
    means = [np.mean(by_rate[r]) for r in rates_sorted]
    ax.plot(rates_sorted, means, 'o-', color=color, label=label, linewidth=2, markersize=6)

ax.axhline(y=baseline_fuel, color='black', linestyle=':', linewidth=1)
ax.set_xlabel("Shooting Rate")
ax.set_ylabel("Mean Fuel Scored")
ax.set_title("Fuel vs Shooting Rate by Turret Type")
ax.legend()
ax.grid(True, alpha=0.3)

# 3b: Turret type comparison by capacity
ax = axes[0, 1]
for ttype, color, label in [("none", "gray", "No Turret"),
                             ("move_only", "blue", "Shoot on Move"),
                             ("intake_only", "green", "Shoot While Intake"),
                             ("full", "red", "Full Turret")]:
    subset = [r for r in core_data if r["turret_type"] == ttype]
    by_cap = defaultdict(list)
    for r in subset:
        by_cap[r["capacity"]].append(r["fuel"])

    caps_sorted = sorted(by_cap.keys())
    means = [np.mean(by_cap[c]) for c in caps_sorted]
    ax.plot(caps_sorted, means, '-', color=color, label=label, linewidth=2, alpha=0.7)

ax.axhline(y=baseline_fuel, color='black', linestyle=':', linewidth=1)
ax.set_xlabel("Capacity")
ax.set_ylabel("Mean Fuel Scored")
ax.set_title("Fuel vs Capacity by Turret Type")
ax.legend()
ax.grid(True, alpha=0.3)

# 3c: Turret benefit (full vs none) by shooting rate
ax = axes[1, 0]
turret_benefit = defaultdict(list)
for r in core_data:
    key = (r["capacity"], r["shooting_rate"])
    turret_benefit[(key, r["turret_type"])] = r["fuel"]

benefits_by_rate = defaultdict(list)
for (cap, rate), _ in [(k[0], k[1]) for k in turret_benefit.keys() if k[1] == "none"]:
    none_fuel = turret_benefit.get(((cap, rate), "none"), 0)
    full_fuel = turret_benefit.get(((cap, rate), "full"), 0)
    if none_fuel and full_fuel:
        benefits_by_rate[rate].append(full_fuel - none_fuel)

rates_sorted = sorted(benefits_by_rate.keys())
means = [np.mean(benefits_by_rate[r]) for r in rates_sorted]
ax.bar(rates_sorted, means, color='purple', alpha=0.7, edgecolor='black')
ax.axhline(y=0, color='black', linewidth=1)
ax.set_xlabel("Shooting Rate")
ax.set_ylabel("Fuel Gain (Full Turret - No Turret)")
ax.set_title("Turret Benefit by Shooting Rate")
ax.grid(True, alpha=0.3, axis='y')

# 3d: Box plot of fuel by turret type
ax = axes[1, 1]
turret_fuels = {ttype: [] for ttype in turret_types}
for r in core_data:
    turret_fuels[r["turret_type"]].append(r["fuel"])

box_data = [turret_fuels[t] for t in turret_types]
bp = ax.boxplot(box_data, labels=turret_labels, patch_artist=True)
colors = ['gray', 'blue', 'green', 'red']
for patch, color in zip(bp['boxes'], colors):
    patch.set_facecolor(color)
    patch.set_alpha(0.5)
ax.axhline(y=baseline_fuel, color='black', linestyle=':', linewidth=1, label='Baseline')
ax.set_ylabel("Fuel Scored")
ax.set_title("Fuel Distribution by Turret Type")
ax.legend()
ax.grid(True, alpha=0.3, axis='y')

plt.tight_layout()
plt.savefig(FIGURES_DIR / "graph3_turret.png", dpi=150, bbox_inches='tight')
print("  Saved: graph3_turret.png")

# =============================================================================
# FIGURE 4: Top Configurations
# =============================================================================
print("\nCreating Figure 4: Top configurations...")

fig4 = plt.figure(figsize=(16, 20))
gs = gridspec.GridSpec(3, 2, figure=fig4, height_ratios=[1, 1, 1.5])
fig4.suptitle("Top Configuration Analysis", fontsize=16, fontweight='bold')

# Sort by fuel
sorted_data = sorted(data, key=lambda x: x["fuel"], reverse=True)
top_50 = sorted_data[:50]

# 4a: Top 50 bar chart
ax = fig4.add_subplot(gs[0, :])
fuels = [r["fuel"] for r in top_50]
colors = ['red' if r["turret_type"] == "full" else
          'orange' if r["turret_type"] == "move_only" else
          'yellow' if r["turret_type"] == "intake_only" else 'gray'
          for r in top_50]
ax.barh(range(len(top_50)), fuels, color=colors, edgecolor='black', linewidth=0.5)
ax.set_yticks(range(0, len(top_50), 5))
ax.set_yticklabels([f"#{i+1}" for i in range(0, len(top_50), 5)])
ax.invert_yaxis()
ax.set_xlabel("Fuel Scored")
ax.set_title("Top 50 Configurations")
ax.axvline(x=baseline_fuel, color='black', linestyle='--', label=f'Baseline ({baseline_fuel})')

# Legend
from matplotlib.patches import Patch
legend_elements = [Patch(facecolor='red', label='Full Turret'),
                   Patch(facecolor='orange', label='Shoot on Move'),
                   Patch(facecolor='yellow', label='Shoot While Intake'),
                   Patch(facecolor='gray', label='No Turret')]
ax.legend(handles=legend_elements, loc='lower right')

# 4b: Top configs capacity distribution
ax = fig4.add_subplot(gs[1, 0])
top_caps = [r["capacity"] for r in top_50]
ax.hist(top_caps, bins=20, color='steelblue', edgecolor='black', alpha=0.7)
ax.set_xlabel("Capacity")
ax.set_ylabel("Count in Top 50")
ax.set_title("Capacity Distribution of Top 50")
ax.grid(True, alpha=0.3)

# 4c: Top configs shooting rate distribution
ax = fig4.add_subplot(gs[1, 1])
top_rates = [r["shooting_rate"] for r in top_50]
ax.hist(top_rates, bins=15, color='coral', edgecolor='black', alpha=0.7)
ax.set_xlabel("Shooting Rate")
ax.set_ylabel("Count in Top 50")
ax.set_title("Shooting Rate Distribution of Top 50")
ax.grid(True, alpha=0.3)

# 4d: Detailed table of top 20
ax = fig4.add_subplot(gs[2, :])
ax.axis('off')

table_data = []
for i, r in enumerate(sorted_data[:20], 1):
    gain = r["fuel"] - baseline_fuel
    table_data.append([
        f"#{i}",
        f"{r['fuel']}",
        f"+{gain}" if gain > 0 else str(gain),
        str(r["capacity"]),
        str(r["shooting_rate"]),
        r["turret_type"],
        str(r.get("intake_rate", 8)),
        f"{r.get('accuracy', 0.92):.2f}",
        r["category"][:15]
    ])

col_labels = ["Rank", "Fuel", "Gain", "Cap", "Rate", "Turret", "Intake", "Acc", "Category"]
table = ax.table(cellText=table_data, colLabels=col_labels, loc='center', cellLoc='center')
table.auto_set_font_size(False)
table.set_fontsize(9)
table.scale(1.2, 1.5)

# Color cells
for i in range(len(table_data)):
    for j in range(len(col_labels)):
        cell = table[(i + 1, j)]
        if j == 1:  # Fuel column
            fuel = int(table_data[i][1])
            if fuel > 250:
                cell.set_facecolor('#90EE90')
            elif fuel > 200:
                cell.set_facecolor('#FFFFE0')
        if j == 5:  # Turret column
            if table_data[i][5] == "full":
                cell.set_facecolor('#FFB6C1')
            elif table_data[i][5] == "none":
                cell.set_facecolor('#D3D3D3')

ax.set_title("Top 20 Configurations - Detailed", fontsize=12, fontweight='bold', pad=20)

plt.tight_layout()
plt.savefig(FIGURES_DIR / "graph4_top_configs.png", dpi=150, bbox_inches='tight')
print("  Saved: graph4_top_configs.png")

# =============================================================================
# FIGURE 5: Shooting Rate Deep Dive
# =============================================================================
print("\nCreating Figure 5: Shooting rate analysis...")

fig5, axes = plt.subplots(2, 3, figsize=(18, 12))
fig5.suptitle("Shooting Rate Deep Dive", fontsize=16, fontweight='bold')

# For each shooting rate, show capacity curve
rate_groups = [10, 15, 20, 25, 30]
for idx, rate in enumerate(rate_groups):
    ax = axes[idx // 3, idx % 3]

    for ttype, color, label in [("none", "gray", "No Turret"),
                                 ("full", "red", "Full Turret")]:
        subset = [r for r in core_data if r["shooting_rate"] == rate and r["turret_type"] == ttype]
        subset.sort(key=lambda x: x["capacity"])

        if subset:
            caps = [r["capacity"] for r in subset]
            fuels = [r["fuel"] for r in subset]
            ax.plot(caps, fuels, 'o-', color=color, label=label, linewidth=2, markersize=4)

    ax.axhline(y=baseline_fuel, color='black', linestyle=':', linewidth=1)
    ax.set_xlabel("Capacity")
    ax.set_ylabel("Fuel Scored")
    ax.set_title(f"Shooting Rate = {rate}")
    ax.legend()
    ax.grid(True, alpha=0.3)

# Summary chart
ax = axes[1, 2]
for ttype, color, label in [("none", "gray", "No Turret"), ("full", "red", "Full Turret")]:
    subset = [r for r in core_data if r["turret_type"] == ttype]
    by_rate = defaultdict(list)
    for r in subset:
        by_rate[r["shooting_rate"]].append(r["fuel"])

    rates = sorted(by_rate.keys())
    maxs = [max(by_rate[r]) for r in rates]
    ax.plot(rates, maxs, 'o-', color=color, label=f"{label} (max)", linewidth=2, markersize=8)

ax.axhline(y=baseline_fuel, color='black', linestyle=':', linewidth=1)
ax.set_xlabel("Shooting Rate")
ax.set_ylabel("Max Fuel Scored")
ax.set_title("Peak Performance by Rate")
ax.legend()
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(FIGURES_DIR / "graph5_rate_analysis.png", dpi=150, bbox_inches='tight')
print("  Saved: graph5_rate_analysis.png")

# =============================================================================
# FIGURE 6: Efficiency Analysis
# =============================================================================
print("\nCreating Figure 6: Efficiency analysis...")

fig6, axes = plt.subplots(2, 2, figsize=(16, 12))
fig6.suptitle("Efficiency & Trade-off Analysis", fontsize=16, fontweight='bold')

# 6a: Fuel per capacity point
ax = axes[0, 0]
for ttype, color, label in [("none", "gray", "No Turret"), ("full", "red", "Full Turret")]:
    subset = [r for r in core_data if r["turret_type"] == ttype and r["capacity"] > 0]
    by_cap = defaultdict(list)
    for r in subset:
        efficiency = r["fuel"] / r["capacity"]
        by_cap[r["capacity"]].append(efficiency)

    caps = sorted(by_cap.keys())
    means = [np.mean(by_cap[c]) for c in caps]
    ax.plot(caps, means, '-', color=color, label=label, linewidth=2, alpha=0.7)

ax.set_xlabel("Capacity")
ax.set_ylabel("Fuel per Capacity Point")
ax.set_title("Efficiency: Fuel/Capacity")
ax.legend()
ax.grid(True, alpha=0.3)

# 6b: Fuel gain over baseline vs capacity reduction
ax = axes[0, 1]
for ttype, color, label in [("none", "gray", "No Turret"), ("full", "red", "Full Turret")]:
    subset = [r for r in core_data if r["turret_type"] == ttype]
    cap_reductions = [95 - r["capacity"] for r in subset]
    gains = [r["fuel"] - baseline_fuel for r in subset]
    ax.scatter(cap_reductions, gains, c=color, alpha=0.3, label=label, s=20)

ax.axhline(y=0, color='black', linestyle='-', linewidth=1)
ax.axvline(x=0, color='black', linestyle='-', linewidth=1)
ax.set_xlabel("Capacity Reduction (from 95)")
ax.set_ylabel("Fuel Gain over Baseline")
ax.set_title("Trade-off: Capacity vs Fuel Gain")
ax.legend()
ax.grid(True, alpha=0.3)

# 6c: Break-even analysis - at what capacity reduction is turret still worth it?
ax = axes[1, 0]
by_cap_reduction = defaultdict(lambda: {"turret": [], "no_turret": []})
for r in core_data:
    cap_red = 95 - r["capacity"]
    if r["turret_type"] == "full":
        by_cap_reduction[cap_red]["turret"].append(r["fuel"])
    elif r["turret_type"] == "none":
        by_cap_reduction[cap_red]["no_turret"].append(r["fuel"])

cap_reds = sorted(by_cap_reduction.keys())
turret_means = [np.mean(by_cap_reduction[cr]["turret"]) if by_cap_reduction[cr]["turret"] else 0 for cr in cap_reds]
no_turret_means = [np.mean(by_cap_reduction[cr]["no_turret"]) if by_cap_reduction[cr]["no_turret"] else 0 for cr in cap_reds]

ax.plot(cap_reds, turret_means, 'o-', color='red', label='Full Turret', linewidth=2)
ax.plot(cap_reds, no_turret_means, 'o-', color='gray', label='No Turret', linewidth=2)
ax.fill_between(cap_reds, turret_means, no_turret_means,
                where=[t > n for t, n in zip(turret_means, no_turret_means)],
                alpha=0.3, color='green', label='Turret Advantage')
ax.axhline(y=baseline_fuel, color='black', linestyle=':', linewidth=1)
ax.set_xlabel("Capacity Reduction (from 95)")
ax.set_ylabel("Mean Fuel Scored")
ax.set_title("Turret vs No Turret by Capacity Reduction")
ax.legend()
ax.grid(True, alpha=0.3)

# 6d: ROI of shooting rate increase
ax = axes[1, 1]
by_rate = defaultdict(list)
for r in core_data:
    by_rate[r["shooting_rate"]].append(r["fuel"])

rates = sorted(by_rate.keys())
means = [np.mean(by_rate[r]) for r in rates]
baseline_rate_fuel = means[rates.index(10)] if 10 in rates else baseline_fuel

roi = [(m - baseline_rate_fuel) / (r - 10) if r > 10 else 0 for r, m in zip(rates, means)]
ax.bar(rates[1:], roi[1:], color='steelblue', edgecolor='black', alpha=0.7)
ax.set_xlabel("Shooting Rate")
ax.set_ylabel("Fuel Gain per Rate Point Increase")
ax.set_title("ROI: Fuel Gain per Shooting Rate Increase")
ax.grid(True, alpha=0.3, axis='y')

plt.tight_layout()
plt.savefig(FIGURES_DIR / "graph6_efficiency.png", dpi=150, bbox_inches='tight')
print("  Saved: graph6_efficiency.png")

# =============================================================================
# Generate Text Report
# =============================================================================
print("\nGenerating detailed report...")

report = []
report.append("=" * 80)
report.append("COMPREHENSIVE ROBOT CONFIGURATION OPTIMIZATION REPORT")
report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
report.append("=" * 80)

report.append(f"\nTotal configurations tested: {len(data)}")
report.append(f"Baseline configuration: capacity=95, rate=10, no turret")
report.append(f"Baseline fuel: {baseline_fuel}")

# Summary statistics
fuels = [r["fuel"] for r in data]
report.append(f"\nFuel Statistics:")
report.append(f"  Range: {min(fuels)} - {max(fuels)}")
report.append(f"  Mean: {np.mean(fuels):.1f}")
report.append(f"  Median: {np.median(fuels):.1f}")
report.append(f"  Std Dev: {np.std(fuels):.1f}")

# Top configurations
report.append("\n" + "=" * 80)
report.append("TOP 30 CONFIGURATIONS")
report.append("=" * 80)
for i, r in enumerate(sorted_data[:30], 1):
    gain = r["fuel"] - baseline_fuel
    report.append(f"\n{i:2d}. Fuel: {r['fuel']} (+{gain})")
    report.append(f"    Capacity: {r['capacity']}, Shooting Rate: {r['shooting_rate']}")
    report.append(f"    Turret: {r['turret_type']}")
    report.append(f"    Other params: intake={r.get('intake_rate', 8)}, acc={r.get('accuracy', 0.92):.2f}")
    report.append(f"    Category: {r['category']}")

# Category analysis
report.append("\n" + "=" * 80)
report.append("CATEGORY ANALYSIS")
report.append("=" * 80)
for cat in sorted(by_category.keys()):
    results = by_category[cat]
    fuels = [r["fuel"] for r in results]
    best = max(results, key=lambda x: x["fuel"])
    report.append(f"\n{cat}:")
    report.append(f"  Configurations: {len(results)}")
    report.append(f"  Fuel range: {min(fuels)} - {max(fuels)}")
    report.append(f"  Mean fuel: {np.mean(fuels):.1f}")
    report.append(f"  Best: {best['fuel']} fuel (cap={best['capacity']}, rate={best['shooting_rate']}, {best['turret_type']})")

# Turret analysis
report.append("\n" + "=" * 80)
report.append("TURRET TYPE ANALYSIS")
report.append("=" * 80)
for ttype in turret_types:
    subset = [r for r in core_data if r["turret_type"] == ttype]
    if subset:
        fuels = [r["fuel"] for r in subset]
        best = max(subset, key=lambda x: x["fuel"])
        report.append(f"\n{ttype}:")
        report.append(f"  Mean fuel: {np.mean(fuels):.1f}")
        report.append(f"  Best: {best['fuel']} at cap={best['capacity']}, rate={best['shooting_rate']}")

# Key findings
report.append("\n" + "=" * 80)
report.append("KEY FINDINGS & RECOMMENDATIONS")
report.append("=" * 80)

# Find optimal configs
best_overall = sorted_data[0]
best_no_turret = max([r for r in data if r["turret_type"] == "none"], key=lambda x: x["fuel"])
best_full_turret = max([r for r in data if r["turret_type"] == "full"], key=lambda x: x["fuel"])

report.append(f"""
1. OPTIMAL CONFIGURATION:
   {best_overall['fuel']} fuel (+{best_overall['fuel']-baseline_fuel} over baseline)
   Capacity: {best_overall['capacity']}, Rate: {best_overall['shooting_rate']}, Turret: {best_overall['turret_type']}

2. BEST WITHOUT TURRET:
   {best_no_turret['fuel']} fuel (+{best_no_turret['fuel']-baseline_fuel} over baseline)
   Capacity: {best_no_turret['capacity']}, Rate: {best_no_turret['shooting_rate']}

3. BEST WITH FULL TURRET:
   {best_full_turret['fuel']} fuel (+{best_full_turret['fuel']-baseline_fuel} over baseline)
   Capacity: {best_full_turret['capacity']}, Rate: {best_full_turret['shooting_rate']}

4. TURRET BENEFIT:
   Average fuel increase with full turret: {np.mean([r['fuel'] for r in core_data if r['turret_type']=='full']) - np.mean([r['fuel'] for r in core_data if r['turret_type']=='none']):.1f}

5. SHOOTING RATE IMPACT:
   Each +1 shooting rate provides approximately {(np.mean([r['fuel'] for r in core_data if r['shooting_rate']==30]) - np.mean([r['fuel'] for r in core_data if r['shooting_rate']==10])) / 20:.1f} extra fuel on average

6. CAPACITY SWEET SPOT:
   Most top configs have capacity between {min(r['capacity'] for r in sorted_data[:20])} and {max(r['capacity'] for r in sorted_data[:20])}
""")

# Write report
report_text = "\n".join(report)
with (ANALYSIS_DIR / "optimization_report.txt").open("w") as f:
    f.write(report_text)

print(report_text)
print("\n" + "=" * 80)
print(f"Report saved to: {ANALYSIS_DIR / 'optimization_report.txt'}")
print("=" * 80)

print("\nAll graphs created:")
print("  - graph1_heatmaps.png: Capacity x Rate heatmaps by turret type")
print("  - graph2_sensitivity.png: Parameter sensitivity analysis")
print("  - graph3_turret.png: Turret options analysis")
print("  - graph4_top_configs.png: Top configuration analysis")
print("  - graph5_rate_analysis.png: Shooting rate deep dive")
print("  - graph6_efficiency.png: Efficiency & trade-off analysis")

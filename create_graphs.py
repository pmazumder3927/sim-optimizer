#!/usr/bin/env python3
"""
Create visualizations from experiment results.
"""

import json
import matplotlib.pyplot as plt
import numpy as np

# Load results
with open("experiment_averaged_results.json") as f:
    data = json.load(f)

# Get baseline
baseline = next(r for r in data if r["name"] == "baseline")
baseline_fuel = baseline["avg_fuel"]

# Define categories
categories = {
    "Turret Only": lambda r: r["turret"] and not r["double_shooter"] and not r["triple_shooter"],
    "Double Shooter (2x)": lambda r: not r["turret"] and r["double_shooter"],
    "Triple Shooter (3x)": lambda r: not r["turret"] and r["triple_shooter"],
    "Turret + Double": lambda r: r["turret"] and r["double_shooter"],
}

colors = {
    "Turret Only": "#2ecc71",
    "Double Shooter (2x)": "#3498db",
    "Triple Shooter (3x)": "#9b59b6",
    "Turret + Double": "#e74c3c",
}

# Create figure with subplots
fig, axes = plt.subplots(2, 2, figsize=(14, 10))
fig.suptitle("Robot Configuration Trade-offs\n(Stock: 95 capacity, 10 shooting rate → 102 fuel)", fontsize=14, fontweight='bold')

# Plot 1: Fuel scored vs Capacity for each category
ax1 = axes[0, 0]
for cat_name, filter_func in categories.items():
    subset = sorted([r for r in data if filter_func(r)], key=lambda x: x["capacity"])
    caps = [r["capacity"] for r in subset]
    fuels = [r["avg_fuel"] for r in subset]
    ax1.plot(caps, fuels, 'o-', label=cat_name, color=colors[cat_name], linewidth=2, markersize=8)

ax1.axhline(y=baseline_fuel, color='gray', linestyle='--', label=f'Baseline ({baseline_fuel:.0f})', linewidth=2)
ax1.set_xlabel("Hopper Capacity", fontsize=11)
ax1.set_ylabel("Fuel Scored", fontsize=11)
ax1.set_title("Fuel Scored vs Hopper Capacity", fontsize=12)
ax1.legend(loc='lower right')
ax1.grid(True, alpha=0.3)
ax1.set_xlim(30, 100)

# Plot 2: Fuel gain over baseline vs capacity reduction
ax2 = axes[0, 1]
for cat_name, filter_func in categories.items():
    subset = sorted([r for r in data if filter_func(r)], key=lambda x: x["capacity_reduction"])
    reductions = [r["capacity_reduction"] for r in subset]
    gains = [r["avg_fuel"] - baseline_fuel for r in subset]
    ax2.plot(reductions, gains, 'o-', label=cat_name, color=colors[cat_name], linewidth=2, markersize=8)

ax2.axhline(y=0, color='gray', linestyle='--', linewidth=2)
ax2.set_xlabel("Capacity Reduction (from 95)", fontsize=11)
ax2.set_ylabel("Fuel Gain Over Baseline", fontsize=11)
ax2.set_title("Fuel Gain vs Capacity Cost", fontsize=12)
ax2.legend(loc='upper right')
ax2.grid(True, alpha=0.3)
ax2.set_xlim(-5, 65)

# Plot 3: Bar chart of best config per category
ax3 = axes[1, 0]
best_configs = []
for cat_name, filter_func in categories.items():
    subset = [r for r in data if filter_func(r)]
    best = max(subset, key=lambda x: x["avg_fuel"])
    best_configs.append({
        "name": cat_name,
        "fuel": best["avg_fuel"],
        "capacity": best["capacity"],
        "reduction": best["capacity_reduction"],
    })

x_pos = np.arange(len(best_configs))
bars = ax3.bar(x_pos, [c["fuel"] for c in best_configs],
               color=[colors[c["name"]] for c in best_configs],
               edgecolor='black', linewidth=1.5)
ax3.axhline(y=baseline_fuel, color='gray', linestyle='--', label=f'Baseline ({baseline_fuel:.0f})', linewidth=2)

# Add value labels on bars
for i, (bar, config) in enumerate(zip(bars, best_configs)):
    height = bar.get_height()
    ax3.text(bar.get_x() + bar.get_width()/2., height + 2,
             f'{height:.0f}\n(-{config["reduction"]} cap)',
             ha='center', va='bottom', fontsize=10, fontweight='bold')

ax3.set_xticks(x_pos)
ax3.set_xticklabels([c["name"] for c in best_configs], rotation=15, ha='right')
ax3.set_ylabel("Fuel Scored", fontsize=11)
ax3.set_title("Best Configuration per Category", fontsize=12)
ax3.set_ylim(0, 220)
ax3.legend()
ax3.grid(True, alpha=0.3, axis='y')

# Plot 4: All configurations ranked
ax4 = axes[1, 1]
all_sorted = sorted(data, key=lambda x: x["avg_fuel"], reverse=True)[:15]

# Create labels
labels = []
for r in all_sorted:
    parts = []
    if r["turret"]:
        parts.append("T")
    if r["double_shooter"]:
        parts.append("2x")
    if r["triple_shooter"]:
        parts.append("3x")
    if not parts:
        parts.append("stock")
    label = f"cap={r['capacity']}, {'+'.join(parts)}"
    labels.append(label)

y_pos = np.arange(len(all_sorted))
fuels = [r["avg_fuel"] for r in all_sorted]

# Assign colors based on category
bar_colors = []
for r in all_sorted:
    if r["turret"] and r["double_shooter"]:
        bar_colors.append(colors["Turret + Double"])
    elif r["turret"]:
        bar_colors.append(colors["Turret Only"])
    elif r["double_shooter"]:
        bar_colors.append(colors["Double Shooter (2x)"])
    elif r["triple_shooter"]:
        bar_colors.append(colors["Triple Shooter (3x)"])
    else:
        bar_colors.append("gray")

ax4.barh(y_pos, fuels, color=bar_colors, edgecolor='black', linewidth=0.5)
ax4.axvline(x=baseline_fuel, color='gray', linestyle='--', linewidth=2)
ax4.set_yticks(y_pos)
ax4.set_yticklabels(labels, fontsize=9)
ax4.invert_yaxis()
ax4.set_xlabel("Fuel Scored", fontsize=11)
ax4.set_title("Top 15 Configurations Ranked", fontsize=12)
ax4.grid(True, alpha=0.3, axis='x')

# Add value labels
for i, v in enumerate(fuels):
    ax4.text(v + 2, i, f'{v:.0f}', va='center', fontsize=9)

plt.tight_layout()
plt.savefig("tradeoff_analysis.png", dpi=150, bbox_inches='tight')
print("Saved: tradeoff_analysis.png")

# Create a summary table
print("\n" + "=" * 80)
print("SUMMARY: OPTIMAL CONFIGURATIONS")
print("=" * 80)
print(f"\nBaseline: capacity=95, rate=10 → {baseline_fuel:.0f} fuel")
print("\n{:<25} {:<10} {:<12} {:<12} {:<15}".format(
    "Configuration", "Best Cap", "Fuel", "Gain", "Max Reduction"
))
print("-" * 80)

for cat_name, filter_func in categories.items():
    subset = [r for r in data if filter_func(r)]
    best = max(subset, key=lambda x: x["avg_fuel"])
    beats = [r for r in subset if r["avg_fuel"] > baseline_fuel]
    max_red = max(r["capacity_reduction"] for r in beats) if beats else 0

    print("{:<25} {:<10} {:<12.0f} {:<12.0f} {:<15}".format(
        cat_name,
        f"{best['capacity']} (-{best['capacity_reduction']})",
        best["avg_fuel"],
        best["avg_fuel"] - baseline_fuel,
        f"-{max_red} (to {95-max_red})"
    ))

print("\n" + "=" * 80)
print("KEY FINDINGS")
print("=" * 80)
print("""
1. ALL upgrade options are worth significant capacity trade-offs (up to -60 tested)

2. BEST OVERALL: Double Shooter (2x) at capacity 55 → 184 fuel (+82 over baseline)
   - Even with 40 capacity reduction, still the top performer

3. TURRET + DOUBLE SHOOTER: Best at capacity 75 → 183 fuel (+81)
   - Excellent choice if you can sacrifice only 20 capacity

4. TRIPLE SHOOTER (3x): Very consistent across all capacities
   - Best at capacity 45-55 → 181 fuel (+79)
   - More forgiving of capacity reductions than 2x shooter

5. TURRET ONLY: Lower ceiling but still valuable
   - Best at capacity 45 → 157 fuel (+55)
   - Good option if shooter upgrade isn't possible

RECOMMENDATION: If you can sacrifice 20 capacity (down to 75), go with:
   → Turret + Double Shooter for maximum fuel (183)

If you can sacrifice 40 capacity (down to 55), consider:
   → Double Shooter alone (184 fuel) or Triple Shooter (181 fuel)
""")

plt.show()

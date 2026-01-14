#!/usr/bin/env python3
"""
Optimizer Experiment V2: Finding optimal tradeoffs.
Now with deterministic results due to fixed toggle handling and consistent red robot.
"""

import asyncio
import json
from frc_sim import run_batch, make_robot

# Stock baseline
STOCK_CAPACITY = 95
STOCK_SHOOTING_RATE = 10  # Single shooter
DOUBLE_SHOOTING_RATE = 20
TRIPLE_SHOOTING_RATE = 30

# Consistent red robot config (ensures deterministic results)
RED_ROBOT = make_robot(role="passer", lanePreference="bump")

# Number of runs per configuration (1 is sufficient now since results are deterministic)
RUNS_PER_CONFIG = 1

# Capacity reduction steps to test
CAPACITY_REDUCTIONS = [0, 10, 20, 30, 40, 50, 60]


def create_configs():
    """Create all experimental configurations."""
    configs = []

    def add_config(name, capacity, shooting_rate, turret, double_shooter, triple_shooter):
        for run in range(RUNS_PER_CONFIG):
            configs.append({
                "name": name,
                "run": run + 1,
                "capacity": capacity,
                "capacity_reduction": STOCK_CAPACITY - capacity,
                "shooting_rate": shooting_rate,
                "turret": turret,
                "double_shooter": double_shooter,
                "triple_shooter": triple_shooter,
                "config": {
                    "blue": [make_robot(
                        capacity=capacity,
                        shootingRate=shooting_rate,
                        shootOnMove=turret,
                        shootWhileIntaking=turret
                    )],
                    "red": [RED_ROBOT]  # Consistent red robot for deterministic results
                }
            })

    # 1. BASELINE: Stock robot (multiple runs)
    add_config("baseline", STOCK_CAPACITY, STOCK_SHOOTING_RATE, False, False, False)

    # 2. TURRET ONLY
    for reduction in CAPACITY_REDUCTIONS:
        cap = STOCK_CAPACITY - reduction
        if cap >= 10:
            add_config(f"turret_only_-{reduction}", cap, STOCK_SHOOTING_RATE, True, False, False)

    # 3. DOUBLE SHOOTER ONLY
    for reduction in CAPACITY_REDUCTIONS:
        cap = STOCK_CAPACITY - reduction
        if cap >= 10:
            add_config(f"double_shooter_-{reduction}", cap, DOUBLE_SHOOTING_RATE, False, True, False)

    # 4. TRIPLE SHOOTER ONLY
    for reduction in CAPACITY_REDUCTIONS:
        cap = STOCK_CAPACITY - reduction
        if cap >= 10:
            add_config(f"triple_shooter_-{reduction}", cap, TRIPLE_SHOOTING_RATE, False, False, True)

    # 5. TURRET + DOUBLE SHOOTER
    for reduction in CAPACITY_REDUCTIONS:
        cap = STOCK_CAPACITY - reduction
        if cap >= 10:
            add_config(f"turret_double_-{reduction}", cap, DOUBLE_SHOOTING_RATE, True, True, False)

    return configs


async def run_experiment():
    """Run the full experiment with multiple runs per config."""
    configs = create_configs()
    print(f"Created {len(configs)} total simulations ({len(configs)//RUNS_PER_CONFIG} configs x {RUNS_PER_CONFIG} runs each)")

    sim_configs = [c["config"] for c in configs]

    print("\nRunning simulations (this will take several minutes)...")
    results = await run_batch(sim_configs, headless=True, progress=True)

    # Combine metadata with results
    raw_results = []
    for meta, result in zip(configs, results):
        raw_results.append({
            "name": meta["name"],
            "run": meta["run"],
            "capacity": meta["capacity"],
            "capacity_reduction": meta["capacity_reduction"],
            "shooting_rate": meta["shooting_rate"],
            "turret": meta["turret"],
            "double_shooter": meta["double_shooter"],
            "triple_shooter": meta["triple_shooter"],
            "fuel": result.blue_fuel,
            "cycles": result.cycles_total,
            "points": result.blue_pts,
        })

    # Save raw results
    with open("experiment_raw_results.json", "w") as f:
        json.dump(raw_results, f, indent=2)

    # Aggregate by config name
    from collections import defaultdict
    aggregated = defaultdict(list)
    for r in raw_results:
        aggregated[r["name"]].append(r)

    # Calculate averages
    averaged = []
    for name, runs in aggregated.items():
        avg_fuel = sum(r["fuel"] for r in runs) / len(runs)
        avg_cycles = sum(r["cycles"] for r in runs) / len(runs)
        avg_points = sum(r["points"] for r in runs) / len(runs)
        min_fuel = min(r["fuel"] for r in runs)
        max_fuel = max(r["fuel"] for r in runs)

        averaged.append({
            "name": name,
            "capacity": runs[0]["capacity"],
            "capacity_reduction": runs[0]["capacity_reduction"],
            "shooting_rate": runs[0]["shooting_rate"],
            "turret": runs[0]["turret"],
            "double_shooter": runs[0]["double_shooter"],
            "triple_shooter": runs[0]["triple_shooter"],
            "avg_fuel": round(avg_fuel, 1),
            "min_fuel": min_fuel,
            "max_fuel": max_fuel,
            "avg_cycles": round(avg_cycles, 1),
            "avg_points": round(avg_points, 1),
            "runs": len(runs),
        })

    # Save averaged results
    with open("experiment_averaged_results.json", "w") as f:
        json.dump(averaged, f, indent=2)

    # Print results
    print("\n" + "=" * 70)
    print("EXPERIMENT RESULTS (averaged over {} runs per config)".format(RUNS_PER_CONFIG))
    print("=" * 70)

    baseline = next(r for r in averaged if r["name"] == "baseline")
    print(f"\nBASELINE (capacity={baseline['capacity']}, rate={baseline['shooting_rate']}):")
    print(f"  Avg Fuel: {baseline['avg_fuel']:.1f} (range: {baseline['min_fuel']}-{baseline['max_fuel']})")

    def print_category(title, filter_func):
        print(f"\n--- {title} ---")
        subset = [r for r in averaged if filter_func(r) and r["name"] != "baseline"]
        subset.sort(key=lambda x: x["capacity_reduction"])
        for r in subset:
            diff = r["avg_fuel"] - baseline["avg_fuel"]
            sign = "+" if diff >= 0 else ""
            worthit = "✓ WORTH IT" if diff > 0 else ("~ BREAK-EVEN" if diff == 0 else "✗ NOT WORTH")
            print(f"  -{r['capacity_reduction']:2d} cap ({r['capacity']:2d}): {r['avg_fuel']:5.1f} avg ({sign}{diff:+5.1f}) [{r['min_fuel']}-{r['max_fuel']}] {worthit}")

    print_category("TURRET ONLY (shoot on move + shoot while intaking)",
                   lambda r: r["turret"] and not r["double_shooter"] and not r["triple_shooter"])
    print_category("DOUBLE SHOOTER (2x rate = 20, no turret)",
                   lambda r: not r["turret"] and r["double_shooter"])
    print_category("TRIPLE SHOOTER (3x rate = 30, no turret)",
                   lambda r: not r["turret"] and r["triple_shooter"])
    print_category("TURRET + DOUBLE SHOOTER",
                   lambda r: r["turret"] and r["double_shooter"])

    # Break-even analysis
    print("\n" + "=" * 70)
    print("BREAK-EVEN ANALYSIS")
    print("=" * 70)

    categories = [
        ("Turret only", lambda r: r["turret"] and not r["double_shooter"] and not r["triple_shooter"]),
        ("Double shooter (2x)", lambda r: not r["turret"] and r["double_shooter"]),
        ("Triple shooter (3x)", lambda r: not r["turret"] and r["triple_shooter"]),
        ("Turret + Double shooter", lambda r: r["turret"] and r["double_shooter"]),
    ]

    for label, filter_func in categories:
        subset = [r for r in averaged if filter_func(r)]
        beats_baseline = [r for r in subset if r["avg_fuel"] > baseline["avg_fuel"]]
        if beats_baseline:
            max_reduction = max(r["capacity_reduction"] for r in beats_baseline)
            best = max(subset, key=lambda x: x["avg_fuel"])
            print(f"\n{label}:")
            print(f"  Worth up to -{max_reduction} capacity (down to {STOCK_CAPACITY - max_reduction})")
            print(f"  BEST: -{best['capacity_reduction']} cap → {best['avg_fuel']:.1f} avg fuel (+{best['avg_fuel']-baseline['avg_fuel']:.1f})")
        else:
            print(f"\n{label}:")
            print(f"  Not worth it at any tested capacity reduction")

    # Find overall best configurations
    print("\n" + "=" * 70)
    print("TOP 10 CONFIGURATIONS")
    print("=" * 70)
    all_sorted = sorted(averaged, key=lambda x: x["avg_fuel"], reverse=True)
    for i, r in enumerate(all_sorted[:10], 1):
        diff = r["avg_fuel"] - baseline["avg_fuel"]
        config_desc = []
        if r["turret"]:
            config_desc.append("turret")
        if r["double_shooter"]:
            config_desc.append("2x shooter")
        if r["triple_shooter"]:
            config_desc.append("3x shooter")
        if not config_desc:
            config_desc.append("stock shooter")
        config_str = " + ".join(config_desc)
        print(f"  {i:2d}. {r['avg_fuel']:5.1f} fuel (+{diff:+5.1f}) - cap={r['capacity']:2d}, {config_str}")

    print(f"\n✓ Raw results saved to experiment_raw_results.json")
    print(f"✓ Averaged results saved to experiment_averaged_results.json")
    return averaged


if __name__ == "__main__":
    asyncio.run(run_experiment())

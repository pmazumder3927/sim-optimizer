#!/usr/bin/env python3
"""
Optimizer Experiment: Finding optimal tradeoffs between hopper capacity,
shooting rate, and turret features.

Stock robot: capacity=95
Turret: shootOnMove=True, shootWhileIntaking=True (costs capacity)
Double shooter: shootingRate doubled (20 vs 10) (costs capacity)
"""

import asyncio
import json
from frc_sim import run_batch, make_robot

# Stock baseline
STOCK_CAPACITY = 95
STOCK_SHOOTING_RATE = 10  # Single shooter
DOUBLE_SHOOTING_RATE = 20
TRIPLE_SHOOTING_RATE = 30

# Capacity reduction steps to test
CAPACITY_REDUCTIONS = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60]


def create_configs():
    """Create all experimental configurations."""
    configs = []

    # 1. BASELINE: Stock robot (no upgrades)
    configs.append({
        "name": "baseline",
        "capacity": STOCK_CAPACITY,
        "shooting_rate": STOCK_SHOOTING_RATE,
        "turret": False,
        "double_shooter": False,
        "config": {
            "blue": [make_robot(
                capacity=STOCK_CAPACITY,
                shootingRate=STOCK_SHOOTING_RATE,
                shootOnMove=False,
                shootWhileIntaking=False
            )]
        }
    })

    # 2. TURRET ONLY: Test with various capacity costs
    for reduction in CAPACITY_REDUCTIONS:
        if reduction == 0:
            continue  # Skip 0 reduction (would be same as baseline with turret)
        cap = STOCK_CAPACITY - reduction
        if cap < 10:
            continue
        configs.append({
            "name": f"turret_only_-{reduction}",
            "capacity": cap,
            "capacity_reduction": reduction,
            "shooting_rate": STOCK_SHOOTING_RATE,
            "turret": True,
            "double_shooter": False,
            "config": {
                "blue": [make_robot(
                    capacity=cap,
                    shootingRate=STOCK_SHOOTING_RATE,
                    shootOnMove=True,
                    shootWhileIntaking=True
                )]
            }
        })

    # Also test turret at 0 cost (to see pure turret benefit)
    configs.append({
        "name": "turret_only_free",
        "capacity": STOCK_CAPACITY,
        "capacity_reduction": 0,
        "shooting_rate": STOCK_SHOOTING_RATE,
        "turret": True,
        "double_shooter": False,
        "config": {
            "blue": [make_robot(
                capacity=STOCK_CAPACITY,
                shootingRate=STOCK_SHOOTING_RATE,
                shootOnMove=True,
                shootWhileIntaking=True
            )]
        }
    })

    # 3. DOUBLE SHOOTER ONLY: Test with various capacity costs
    for reduction in CAPACITY_REDUCTIONS:
        if reduction == 0:
            continue
        cap = STOCK_CAPACITY - reduction
        if cap < 10:
            continue
        configs.append({
            "name": f"double_shooter_only_-{reduction}",
            "capacity": cap,
            "capacity_reduction": reduction,
            "shooting_rate": DOUBLE_SHOOTING_RATE,
            "turret": False,
            "double_shooter": True,
            "config": {
                "blue": [make_robot(
                    capacity=cap,
                    shootingRate=DOUBLE_SHOOTING_RATE,
                    shootOnMove=False,
                    shootWhileIntaking=False
                )]
            }
        })

    # Also test double shooter at 0 cost
    configs.append({
        "name": "double_shooter_free",
        "capacity": STOCK_CAPACITY,
        "capacity_reduction": 0,
        "shooting_rate": DOUBLE_SHOOTING_RATE,
        "turret": False,
        "double_shooter": True,
        "triple_shooter": False,
        "config": {
            "blue": [make_robot(
                capacity=STOCK_CAPACITY,
                shootingRate=DOUBLE_SHOOTING_RATE,
                shootOnMove=False,
                shootWhileIntaking=False
            )]
        }
    })

    # 4. TRIPLE SHOOTER ONLY (no turret): Test with various capacity costs
    for reduction in CAPACITY_REDUCTIONS:
        if reduction == 0:
            continue
        cap = STOCK_CAPACITY - reduction
        if cap < 10:
            continue
        configs.append({
            "name": f"triple_shooter_only_-{reduction}",
            "capacity": cap,
            "capacity_reduction": reduction,
            "shooting_rate": TRIPLE_SHOOTING_RATE,
            "turret": False,
            "double_shooter": False,
            "triple_shooter": True,
            "config": {
                "blue": [make_robot(
                    capacity=cap,
                    shootingRate=TRIPLE_SHOOTING_RATE,
                    shootOnMove=False,
                    shootWhileIntaking=False
                )]
            }
        })

    # Also test triple shooter at 0 cost
    configs.append({
        "name": "triple_shooter_free",
        "capacity": STOCK_CAPACITY,
        "capacity_reduction": 0,
        "shooting_rate": TRIPLE_SHOOTING_RATE,
        "turret": False,
        "double_shooter": False,
        "triple_shooter": True,
        "config": {
            "blue": [make_robot(
                capacity=STOCK_CAPACITY,
                shootingRate=TRIPLE_SHOOTING_RATE,
                shootOnMove=False,
                shootWhileIntaking=False
            )]
        }
    })

    # 5. TURRET + DOUBLE SHOOTER: Test with various capacity costs
    for reduction in CAPACITY_REDUCTIONS:
        if reduction == 0:
            continue
        cap = STOCK_CAPACITY - reduction
        if cap < 10:
            continue
        configs.append({
            "name": f"turret_double_-{reduction}",
            "capacity": cap,
            "capacity_reduction": reduction,
            "shooting_rate": DOUBLE_SHOOTING_RATE,
            "turret": True,
            "double_shooter": True,
            "config": {
                "blue": [make_robot(
                    capacity=cap,
                    shootingRate=DOUBLE_SHOOTING_RATE,
                    shootOnMove=True,
                    shootWhileIntaking=True
                )]
            }
        })

    # Also test both at 0 cost
    configs.append({
        "name": "turret_double_free",
        "capacity": STOCK_CAPACITY,
        "capacity_reduction": 0,
        "shooting_rate": DOUBLE_SHOOTING_RATE,
        "turret": True,
        "double_shooter": True,
        "config": {
            "blue": [make_robot(
                capacity=STOCK_CAPACITY,
                shootingRate=DOUBLE_SHOOTING_RATE,
                shootOnMove=True,
                shootWhileIntaking=True
            )]
        }
    })

    return configs


async def run_experiment():
    """Run the full experiment."""
    configs = create_configs()
    print(f"Created {len(configs)} configurations to test")

    # Extract just the simulation configs
    sim_configs = [c["config"] for c in configs]

    print("\nRunning simulations (this may take a few minutes)...")
    results = await run_batch(sim_configs, headless=True, progress=True)

    # Combine metadata with results
    combined = []
    for meta, result in zip(configs, results):
        combined.append({
            "name": meta["name"],
            "capacity": meta["capacity"],
            "capacity_reduction": meta.get("capacity_reduction", 0),
            "shooting_rate": meta["shooting_rate"],
            "turret": meta["turret"],
            "double_shooter": meta.get("double_shooter", False),
            "triple_shooter": meta.get("triple_shooter", False),
            "fuel": result.blue_fuel,
            "fuel_range": result.blue_fuel_range,
            "cycles": result.cycles_total,
            "points": result.blue_pts,
        })

    # Save results
    with open("experiment_results.json", "w") as f:
        json.dump(combined, f, indent=2)

    print("\n" + "=" * 60)
    print("EXPERIMENT RESULTS")
    print("=" * 60)

    # Find baseline
    baseline = next(r for r in combined if r["name"] == "baseline")
    print(f"\nBASELINE (capacity={baseline['capacity']}, rate={baseline['shooting_rate']}):")
    print(f"  Fuel: {baseline['fuel']}, Points: {baseline['points']}, Cycles: {baseline['cycles']}")

    # Analyze each upgrade type
    print("\n--- TURRET ONLY (shoot on move + shoot while intaking) ---")
    turret_only = [r for r in combined if r["turret"] and not r["double_shooter"] and not r["triple_shooter"]]
    turret_only.sort(key=lambda x: x["capacity_reduction"])
    for r in turret_only:
        diff = r["fuel"] - baseline["fuel"]
        sign = "+" if diff >= 0 else ""
        worthit = "✓ WORTH IT" if diff > 0 else "✗ NOT WORTH"
        print(f"  -{r['capacity_reduction']:2d} capacity ({r['capacity']:2d}): {r['fuel']:3d} fuel ({sign}{diff:3d}) {worthit}")

    print("\n--- DOUBLE SHOOTER ONLY (2x shooting rate = 20) ---")
    double_only = [r for r in combined if not r["turret"] and r["double_shooter"] and not r["triple_shooter"]]
    double_only.sort(key=lambda x: x["capacity_reduction"])
    for r in double_only:
        diff = r["fuel"] - baseline["fuel"]
        sign = "+" if diff >= 0 else ""
        worthit = "✓ WORTH IT" if diff > 0 else "✗ NOT WORTH"
        print(f"  -{r['capacity_reduction']:2d} capacity ({r['capacity']:2d}): {r['fuel']:3d} fuel ({sign}{diff:3d}) {worthit}")

    print("\n--- TRIPLE SHOOTER ONLY (3x shooting rate = 30) ---")
    triple_only = [r for r in combined if not r["turret"] and r["triple_shooter"]]
    triple_only.sort(key=lambda x: x["capacity_reduction"])
    for r in triple_only:
        diff = r["fuel"] - baseline["fuel"]
        sign = "+" if diff >= 0 else ""
        worthit = "✓ WORTH IT" if diff > 0 else "✗ NOT WORTH"
        print(f"  -{r['capacity_reduction']:2d} capacity ({r['capacity']:2d}): {r['fuel']:3d} fuel ({sign}{diff:3d}) {worthit}")

    print("\n--- TURRET + DOUBLE SHOOTER ---")
    both = [r for r in combined if r["turret"] and r["double_shooter"]]
    both.sort(key=lambda x: x["capacity_reduction"])
    for r in both:
        diff = r["fuel"] - baseline["fuel"]
        sign = "+" if diff >= 0 else ""
        worthit = "✓ WORTH IT" if diff > 0 else "✗ NOT WORTH"
        print(f"  -{r['capacity_reduction']:2d} capacity ({r['capacity']:2d}): {r['fuel']:3d} fuel ({sign}{diff:3d}) {worthit}")

    # Find break-even points
    print("\n" + "=" * 60)
    print("BREAK-EVEN ANALYSIS")
    print("=" * 60)

    for label, subset in [("Turret only", turret_only),
                          ("Double shooter only (2x)", double_only),
                          ("Triple shooter only (3x)", triple_only),
                          ("Turret + Double shooter", both)]:
        # Find last config that beats baseline
        beats_baseline = [r for r in subset if r["fuel"] >= baseline["fuel"]]
        if beats_baseline:
            max_reduction = max(r["capacity_reduction"] for r in beats_baseline)
            print(f"\n{label}:")
            print(f"  Worth up to -{max_reduction} capacity reduction (down to {STOCK_CAPACITY - max_reduction})")
        else:
            print(f"\n{label}:")
            print(f"  Never worth it at any capacity reduction tested")

    print(f"\n✓ Results saved to experiment_results.json")
    return combined


if __name__ == "__main__":
    asyncio.run(run_experiment())

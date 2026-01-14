#!/usr/bin/env python3
"""
Comprehensive Optimization Experiment
=====================================
Tests many parameter combinations to find optimal robot configurations.
Uses 14 parallel workers for speed.
"""

import asyncio
import json
import itertools
from datetime import datetime
from frc_sim import run_batch, make_robot

# Consistent red robot for deterministic results
RED_ROBOT = make_robot(role="passer", lanePreference="bump")

# Parameter ranges to test
CAPACITIES = list(range(25, 100, 5))  # 25, 30, 35, ..., 95 (15 values)
SHOOTING_RATES = [10, 15, 20, 25, 30]  # 5 values
INTAKE_RATES = [6, 8, 10, 12, 16]  # 5 values
ACCURACIES = [0.80, 0.85, 0.90, 0.92, 0.95]  # 5 values
MAX_SPEEDS = [12, 15.5, 18, 22]  # 4 values

# Turret options
TURRET_OPTIONS = [
    {"shootOnMove": False, "shootWhileIntaking": False, "name": "no_turret"},
    {"shootOnMove": True, "shootWhileIntaking": False, "name": "shoot_on_move"},
    {"shootOnMove": False, "shootWhileIntaking": True, "name": "shoot_while_intake"},
    {"shootOnMove": True, "shootWhileIntaking": True, "name": "full_turret"},
]


def create_comprehensive_configs():
    """Create all experimental configurations."""
    configs = []

    # 1. CAPACITY vs SHOOTING RATE vs TURRET (core tradeoff analysis)
    # This is the main experiment: 15 capacities x 5 rates x 4 turret options = 300 configs
    print("Creating capacity/rate/turret configs...")
    for cap in CAPACITIES:
        for rate in SHOOTING_RATES:
            for turret in TURRET_OPTIONS:
                configs.append({
                    "name": f"cap{cap}_rate{rate}_{turret['name']}",
                    "category": "capacity_rate_turret",
                    "capacity": cap,
                    "shooting_rate": rate,
                    "turret_type": turret["name"],
                    "shoot_on_move": turret["shootOnMove"],
                    "shoot_while_intake": turret["shootWhileIntaking"],
                    "intake_rate": 8,  # default
                    "accuracy": 0.92,  # default
                    "max_speed": 15.5,  # default
                    "config": {
                        "blue": [make_robot(
                            capacity=cap,
                            shootingRate=rate,
                            shootOnMove=turret["shootOnMove"],
                            shootWhileIntaking=turret["shootWhileIntaking"],
                        )],
                        "red": [RED_ROBOT]
                    }
                })

    # 2. INTAKE RATE analysis (at optimal capacity/rate combos)
    # Test intake rates at cap=75 with different shooting rates: 5 intake x 5 rates x 2 turret = 50 configs
    print("Creating intake rate configs...")
    for intake in INTAKE_RATES:
        for rate in SHOOTING_RATES:
            for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:  # no turret, full turret
                configs.append({
                    "name": f"intake{intake}_rate{rate}_{turret['name']}",
                    "category": "intake_rate",
                    "capacity": 75,
                    "shooting_rate": rate,
                    "turret_type": turret["name"],
                    "shoot_on_move": turret["shootOnMove"],
                    "shoot_while_intake": turret["shootWhileIntaking"],
                    "intake_rate": intake,
                    "accuracy": 0.92,
                    "max_speed": 15.5,
                    "config": {
                        "blue": [make_robot(
                            capacity=75,
                            shootingRate=rate,
                            intakeRate=intake,
                            shootOnMove=turret["shootOnMove"],
                            shootWhileIntaking=turret["shootWhileIntaking"],
                        )],
                        "red": [RED_ROBOT]
                    }
                })

    # 3. ACCURACY analysis: 5 accuracy x 5 rates x 2 turret = 50 configs
    print("Creating accuracy configs...")
    for acc in ACCURACIES:
        for rate in SHOOTING_RATES:
            for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:
                configs.append({
                    "name": f"acc{int(acc*100)}_rate{rate}_{turret['name']}",
                    "category": "accuracy",
                    "capacity": 75,
                    "shooting_rate": rate,
                    "turret_type": turret["name"],
                    "shoot_on_move": turret["shootOnMove"],
                    "shoot_while_intake": turret["shootWhileIntaking"],
                    "intake_rate": 8,
                    "accuracy": acc,
                    "max_speed": 15.5,
                    "config": {
                        "blue": [make_robot(
                            capacity=75,
                            shootingRate=rate,
                            accuracy=acc,
                            shootOnMove=turret["shootOnMove"],
                            shootWhileIntaking=turret["shootWhileIntaking"],
                        )],
                        "red": [RED_ROBOT]
                    }
                })

    # 4. MAX SPEED analysis: 4 speeds x 5 rates x 2 turret = 40 configs
    print("Creating max speed configs...")
    for speed in MAX_SPEEDS:
        for rate in SHOOTING_RATES:
            for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:
                configs.append({
                    "name": f"speed{int(speed)}_rate{rate}_{turret['name']}",
                    "category": "max_speed",
                    "capacity": 75,
                    "shooting_rate": rate,
                    "turret_type": turret["name"],
                    "shoot_on_move": turret["shootOnMove"],
                    "shoot_while_intake": turret["shootWhileIntaking"],
                    "intake_rate": 8,
                    "accuracy": 0.92,
                    "max_speed": speed,
                    "config": {
                        "blue": [make_robot(
                            capacity=75,
                            shootingRate=rate,
                            maxSpeed=speed,
                            shootOnMove=turret["shootOnMove"],
                            shootWhileIntaking=turret["shootWhileIntaking"],
                        )],
                        "red": [RED_ROBOT]
                    }
                })

    # 5. Combined optimization: best params together
    # Test top capacity/rate combos with different intake/accuracy/speed: ~100 configs
    print("Creating combined optimization configs...")
    top_caps = [45, 55, 65, 75, 85]
    top_rates = [20, 25, 30]
    top_intakes = [8, 12]
    top_accs = [0.90, 0.95]
    for cap, rate, intake, acc in itertools.product(top_caps, top_rates, top_intakes, top_accs):
        for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:
            configs.append({
                "name": f"combo_c{cap}_r{rate}_i{intake}_a{int(acc*100)}_{turret['name']}",
                "category": "combined",
                "capacity": cap,
                "shooting_rate": rate,
                "turret_type": turret["name"],
                "shoot_on_move": turret["shootOnMove"],
                "shoot_while_intake": turret["shootWhileIntaking"],
                "intake_rate": intake,
                "accuracy": acc,
                "max_speed": 15.5,
                "config": {
                    "blue": [make_robot(
                        capacity=cap,
                        shootingRate=rate,
                        intakeRate=intake,
                        accuracy=acc,
                        shootOnMove=turret["shootOnMove"],
                        shootWhileIntaking=turret["shootWhileIntaking"],
                    )],
                    "red": [RED_ROBOT]
                }
            })

    return configs


async def run_experiment():
    """Run the comprehensive experiment."""
    start_time = datetime.now()

    configs = create_comprehensive_configs()
    print(f"\n{'='*70}")
    print(f"COMPREHENSIVE OPTIMIZATION EXPERIMENT")
    print(f"{'='*70}")
    print(f"Total configurations: {len(configs)}")
    print(f"Workers: 14")
    print(f"Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*70}\n")

    # Extract sim configs
    sim_configs = [c["config"] for c in configs]

    # Run with 14 workers
    print("Running simulations...")
    results = await run_batch(sim_configs, headless=True, progress=True, workers=14)

    # Combine metadata with results
    all_results = []
    for meta, result in zip(configs, results):
        all_results.append({
            **{k: v for k, v in meta.items() if k != "config"},
            "fuel": result.blue_fuel,
            "cycles": result.cycles_total,
            "blue_pts": result.blue_pts,
            "red_pts": result.red_pts,
        })

    # Save results
    with open("comprehensive_results.json", "w") as f:
        json.dump(all_results, f, indent=2)

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    print(f"\n{'='*70}")
    print(f"EXPERIMENT COMPLETE")
    print(f"{'='*70}")
    print(f"Duration: {duration:.1f} seconds ({duration/60:.1f} minutes)")
    print(f"Configs/second: {len(configs)/duration:.2f}")
    print(f"Results saved to: comprehensive_results.json")

    # Quick summary
    print(f"\n{'='*70}")
    print(f"QUICK SUMMARY")
    print(f"{'='*70}")

    # Find baseline
    baseline = next((r for r in all_results if r["capacity"] == 95 and r["shooting_rate"] == 10
                     and r["turret_type"] == "no_turret" and r["category"] == "capacity_rate_turret"), None)
    if baseline:
        print(f"\nBaseline (cap=95, rate=10, no turret): {baseline['fuel']} fuel")

    # Top 20 configs
    sorted_results = sorted(all_results, key=lambda x: x["fuel"], reverse=True)
    print(f"\nTOP 20 CONFIGURATIONS:")
    print("-" * 70)
    for i, r in enumerate(sorted_results[:20], 1):
        print(f"  {i:2d}. {r['fuel']:3d} fuel | cap={r['capacity']:2d}, rate={r['shooting_rate']:2d}, "
              f"{r['turret_type']:<18} | {r['category']}")

    return all_results


if __name__ == "__main__":
    asyncio.run(run_experiment())

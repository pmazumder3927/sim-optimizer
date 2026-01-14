#!/usr/bin/env python3
"""
Optimization Experiment
=======================
Large parameter sweep across thousands of robot configurations.

This is the canonical experiment runner for this repo and replaces earlier one-off experiment scripts.

Parameter Domains Tested:
- Capacity: 10-150 (every value)
- Shooting Rate: 2-30 (every value)
- Intake Rate: 1-25 (full range)
- Accuracy: 0.50-1.00 (fine granularity)
- Max Speed: 5-25 (full range)
- Acceleration: 5-35 (full range)
- Align Time: 0-5 (affects shooting efficiency)
- Dump Time: 0.1-3 (affects cycle time)
- Cycle Variance: 0-5 (consistency)
- Defense Penalty: 0-0.5 (robustness)
- Turret Options: all 4 combinations
"""

import argparse
import asyncio
import json
import itertools
from datetime import datetime
from pathlib import Path
from frc_sim import run_batch, make_robot

# Consistent red robot
RED_ROBOT = make_robot(role="passer", lanePreference="bump")

# =============================================================================
# PARAMETER RANGES
# =============================================================================

# Core parameters (dense grid)
CAPACITIES_FULL = list(range(10, 151, 1))  # 10-150, every value (141 values)
SHOOTING_RATES_FULL = list(range(2, 31, 1))  # 2-30, every value (29 values)

# Coarse grids for secondary sweeps
CAPACITIES_COARSE = list(range(20, 100, 10))  # 20, 30, ..., 90 (8 values)
SHOOTING_RATES_COARSE = [10, 15, 20, 25, 30]  # 5 values

# Secondary parameters
INTAKE_RATES = list(range(1, 26, 2))  # 1, 3, 5, ..., 25 (13 values)
ACCURACIES = [round(0.50 + i*0.05, 2) for i in range(11)]  # 0.50-1.00 (11 values)
MAX_SPEEDS = list(range(5, 26, 2))  # 5, 7, ..., 25 (11 values)
ACCELERATIONS = list(range(5, 36, 3))  # 5, 8, ..., 35 (11 values)
ALIGN_TIMES = [round(i*0.5, 1) for i in range(11)]  # 0-5 in 0.5 steps (11 values)
DUMP_TIMES = [0.1, 0.3, 0.5, 0.8, 1.0, 1.5, 2.0, 2.5, 3.0]  # 9 values
CYCLE_VARIANCES = [0, 1, 2, 3, 4, 5]  # 6 values
DEFENSE_PENALTIES = [0, 0.1, 0.2, 0.3, 0.4, 0.5]  # 6 values

# Turret options
TURRET_OPTIONS = [
    {"shootOnMove": False, "shootWhileIntaking": False, "name": "none"},
    {"shootOnMove": True, "shootWhileIntaking": False, "name": "move_only"},
    {"shootOnMove": False, "shootWhileIntaking": True, "name": "intake_only"},
    {"shootOnMove": True, "shootWhileIntaking": True, "name": "full"},
]


def create_config(name, category, capacity, shooting_rate, turret, **extra_params):
    """Helper to create a config dict."""
    return {
        "name": name,
        "category": category,
        "capacity": capacity,
        "shooting_rate": shooting_rate,
        "turret_type": turret["name"],
        "shoot_on_move": turret["shootOnMove"],
        "shoot_while_intake": turret["shootWhileIntaking"],
        "intake_rate": extra_params.get("intakeRate", 8),
        "accuracy": extra_params.get("accuracy", 0.92),
        "max_speed": extra_params.get("maxSpeed", 15.5),
        "acceleration": extra_params.get("acceleration", 22),
        "align_time": extra_params.get("alignTime", 0.5),
        "dump_time": extra_params.get("dumpTime", 0.3),
        "cycle_variance": extra_params.get("cycleVariance", 1),
        "defense_penalty": extra_params.get("defensePenalty", 0.15),
        "config": {
            "blue": [make_robot(
                capacity=capacity,
                shootingRate=shooting_rate,
                shootOnMove=turret["shootOnMove"],
                shootWhileIntaking=turret["shootWhileIntaking"],
                **extra_params
            )],
            "red": [RED_ROBOT]
        }
    }


def create_all_configs():
    """Create the full configuration set."""
    configs = []

    print("=" * 70)
    print("CREATING CONFIGURATION SET")
    print("=" * 70)

    # =========================================================================
    # 1. CORE GRID: Capacity x Shooting Rate x Turret (DENSE)
    # Selected capacities with all shooting rates and turret options
    # 15 caps x 29 rates x 4 turrets = 1,740 configs
    # =========================================================================
    print("\n[1/10] Core grid (capacity x rate x turret)...")
    core_caps = list(range(20, 100, 5)) + [100, 110, 120]  # 19 values
    for cap in core_caps:
        for rate in SHOOTING_RATES_FULL:
            for turret in TURRET_OPTIONS:
                configs.append(create_config(
                    f"core_c{cap}_r{rate}_{turret['name']}",
                    "core_grid", cap, rate, turret
                ))
    print(f"    Created {len(configs)} configs")

    # =========================================================================
    # 2. CAPACITY DEEP DIVE: Every capacity at key shooting rates
    # 141 caps x 5 rates x 2 turrets = 1,410 configs
    # =========================================================================
    start = len(configs)
    print("\n[2/10] Capacity deep dive (every capacity value)...")
    for cap in CAPACITIES_FULL:
        for rate in [10, 20, 30]:  # key rates
            for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:  # none, full
                configs.append(create_config(
                    f"cap_deep_c{cap}_r{rate}_{turret['name']}",
                    "capacity_deep", cap, rate, turret
                ))
    print(f"    Created {len(configs) - start} configs")

    # =========================================================================
    # 3. INTAKE RATE SWEEP
    # 13 intakes x 8 caps x 5 rates x 2 turrets = 1,040 configs
    # =========================================================================
    start = len(configs)
    print("\n[3/10] Intake rate sweep...")
    for intake in INTAKE_RATES:
        for cap in CAPACITIES_COARSE:
            for rate in SHOOTING_RATES_COARSE:
                for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:
                    configs.append(create_config(
                        f"intake_i{intake}_c{cap}_r{rate}_{turret['name']}",
                        "intake_sweep", cap, rate, turret,
                        intakeRate=intake
                    ))
    print(f"    Created {len(configs) - start} configs")

    # =========================================================================
    # 4. ACCURACY SWEEP
    # 11 accuracies x 8 caps x 5 rates x 2 turrets = 880 configs
    # =========================================================================
    start = len(configs)
    print("\n[4/10] Accuracy sweep...")
    for acc in ACCURACIES:
        for cap in CAPACITIES_COARSE:
            for rate in SHOOTING_RATES_COARSE:
                for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:
                    configs.append(create_config(
                        f"acc_a{int(acc*100)}_c{cap}_r{rate}_{turret['name']}",
                        "accuracy_sweep", cap, rate, turret,
                        accuracy=acc
                    ))
    print(f"    Created {len(configs) - start} configs")

    # =========================================================================
    # 5. MAX SPEED SWEEP
    # 11 speeds x 8 caps x 5 rates x 2 turrets = 880 configs
    # =========================================================================
    start = len(configs)
    print("\n[5/10] Max speed sweep...")
    for speed in MAX_SPEEDS:
        for cap in CAPACITIES_COARSE:
            for rate in SHOOTING_RATES_COARSE:
                for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:
                    configs.append(create_config(
                        f"speed_s{speed}_c{cap}_r{rate}_{turret['name']}",
                        "speed_sweep", cap, rate, turret,
                        maxSpeed=speed
                    ))
    print(f"    Created {len(configs) - start} configs")

    # =========================================================================
    # 6. ACCELERATION SWEEP
    # 11 accelerations x 8 caps x 5 rates x 2 turrets = 880 configs
    # =========================================================================
    start = len(configs)
    print("\n[6/10] Acceleration sweep...")
    for accel in ACCELERATIONS:
        for cap in CAPACITIES_COARSE:
            for rate in SHOOTING_RATES_COARSE:
                for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:
                    configs.append(create_config(
                        f"accel_a{accel}_c{cap}_r{rate}_{turret['name']}",
                        "acceleration_sweep", cap, rate, turret,
                        acceleration=accel
                    ))
    print(f"    Created {len(configs) - start} configs")

    # =========================================================================
    # 7. ALIGN TIME SWEEP
    # 11 times x 8 caps x 5 rates x 2 turrets = 880 configs
    # =========================================================================
    start = len(configs)
    print("\n[7/10] Align time sweep...")
    for align in ALIGN_TIMES:
        for cap in CAPACITIES_COARSE:
            for rate in SHOOTING_RATES_COARSE:
                for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:
                    configs.append(create_config(
                        f"align_t{align}_c{cap}_r{rate}_{turret['name']}",
                        "align_time_sweep", cap, rate, turret,
                        alignTime=align
                    ))
    print(f"    Created {len(configs) - start} configs")

    # =========================================================================
    # 8. DUMP TIME SWEEP
    # 9 times x 8 caps x 5 rates x 2 turrets = 720 configs
    # =========================================================================
    start = len(configs)
    print("\n[8/10] Dump time sweep...")
    for dump in DUMP_TIMES:
        for cap in CAPACITIES_COARSE:
            for rate in SHOOTING_RATES_COARSE:
                for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:
                    configs.append(create_config(
                        f"dump_d{dump}_c{cap}_r{rate}_{turret['name']}",
                        "dump_time_sweep", cap, rate, turret,
                        dumpTime=dump
                    ))
    print(f"    Created {len(configs) - start} configs")

    # =========================================================================
    # 9. CYCLE VARIANCE & DEFENSE PENALTY SWEEP
    # (6 + 6) x 8 caps x 5 rates x 2 turrets = 960 configs
    # =========================================================================
    start = len(configs)
    print("\n[9/10] Variance and defense penalty sweep...")
    for var in CYCLE_VARIANCES:
        for cap in CAPACITIES_COARSE:
            for rate in SHOOTING_RATES_COARSE:
                for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:
                    configs.append(create_config(
                        f"var_v{var}_c{cap}_r{rate}_{turret['name']}",
                        "variance_sweep", cap, rate, turret,
                        cycleVariance=var
                    ))
    for defense in DEFENSE_PENALTIES:
        for cap in CAPACITIES_COARSE:
            for rate in SHOOTING_RATES_COARSE:
                for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:
                    configs.append(create_config(
                        f"def_d{int(defense*100)}_c{cap}_r{rate}_{turret['name']}",
                        "defense_sweep", cap, rate, turret,
                        defensePenalty=defense
                    ))
    print(f"    Created {len(configs) - start} configs")

    # =========================================================================
    # 10. MULTI-PARAMETER OPTIMIZATION
    # Test combinations of best parameters
    # ~600 configs
    # =========================================================================
    start = len(configs)
    print("\n[10/10] Multi-parameter optimization...")
    opt_caps = [40, 55, 70, 85]
    opt_rates = [15, 20, 25, 30]
    opt_intakes = [8, 12, 16]
    opt_accs = [0.85, 0.92, 0.98]
    opt_speeds = [12, 18, 24]

    for cap, rate, intake, acc in itertools.product(opt_caps, opt_rates, opt_intakes, opt_accs):
        for turret in TURRET_OPTIONS:
            configs.append(create_config(
                f"opt_c{cap}_r{rate}_i{intake}_a{int(acc*100)}_{turret['name']}",
                "multi_opt", cap, rate, turret,
                intakeRate=intake, accuracy=acc
            ))

    for cap, rate, speed, accel in itertools.product(opt_caps, opt_rates, opt_speeds, [15, 25, 35]):
        for turret in [TURRET_OPTIONS[0], TURRET_OPTIONS[3]]:
            configs.append(create_config(
                f"opt2_c{cap}_r{rate}_s{speed}_a{accel}_{turret['name']}",
                "multi_opt2", cap, rate, turret,
                maxSpeed=speed, acceleration=accel
            ))
    print(f"    Created {len(configs) - start} configs")

    print(f"\n{'='*70}")
    print(f"TOTAL CONFIGURATIONS: {len(configs)}")
    print(f"{'='*70}")

    return configs


def _default_output_path() -> Path:
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    return Path("reports") / f"optimization_experiment_{stamp}" / "data" / "optimization_results.json"


async def run_experiment(*, output_path: Path, workers: int, headless: bool, progress: bool) -> list[dict]:
    """Run the optimization experiment and write results to disk."""
    start_time = datetime.now()

    configs = create_all_configs()

    # Estimate time
    estimated_time_per_config = 2.5  # seconds
    estimated_total = len(configs) * estimated_time_per_config / max(1, workers)

    print(f"\nEstimated runtime: {estimated_total/60:.0f} minutes ({estimated_total/3600:.1f} hours)")
    print(f"Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Workers: {workers}")
    print(f"\n{'='*70}\n")

    # Extract sim configs
    sim_configs = [c["config"] for c in configs]

    # Run experiment
    print("Running simulations...")
    results = await run_batch(sim_configs, headless=headless, progress=progress, workers=workers)

    # Combine results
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
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w") as f:
        json.dump(all_results, f, indent=2)

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    print(f"\n{'='*70}")
    print(f"EXPERIMENT COMPLETE")
    print(f"{'='*70}")
    print(f"Duration: {duration:.0f} seconds ({duration/60:.1f} minutes)")
    print(f"Configs/second: {len(configs)/duration:.2f}")
    print(f"Results saved to: {output_path}")

    # Print summary statistics
    print(f"\n{'='*70}")
    print(f"SUMMARY STATISTICS")
    print(f"{'='*70}")

    fuels = [r["fuel"] for r in all_results]
    print(f"Fuel range: {min(fuels)} - {max(fuels)}")
    print(f"Mean fuel: {sum(fuels)/len(fuels):.1f}")

    # Find baseline
    baseline = next((r for r in all_results
                     if r["capacity"] == 95 and r["shooting_rate"] == 10
                     and r["turret_type"] == "none" and r["category"] == "core_grid"), None)
    if baseline:
        print(f"Baseline (cap=95, rate=10, no turret): {baseline['fuel']} fuel")

    # Top 30 configs
    sorted_results = sorted(all_results, key=lambda x: x["fuel"], reverse=True)
    print(f"\nTOP 30 CONFIGURATIONS:")
    print("-" * 90)
    for i, r in enumerate(sorted_results[:30], 1):
        print(f"  {i:2d}. {r['fuel']:3d} fuel | cap={r['capacity']:3d}, rate={r['shooting_rate']:2d}, "
              f"turret={r['turret_type']:<12} | {r['category']}")

    # Bottom 10 (worst configs)
    print(f"\nBOTTOM 10 CONFIGURATIONS:")
    print("-" * 90)
    for i, r in enumerate(sorted_results[-10:], 1):
        print(f"  {i:2d}. {r['fuel']:3d} fuel | cap={r['capacity']:3d}, rate={r['shooting_rate']:2d}, "
              f"turret={r['turret_type']:<12} | {r['category']}")

    # Category summaries
    print(f"\n{'='*70}")
    print(f"CATEGORY SUMMARIES")
    print(f"{'='*70}")

    from collections import defaultdict
    by_category = defaultdict(list)
    for r in all_results:
        by_category[r["category"]].append(r)

    for cat, results in sorted(by_category.items()):
        fuels = [r["fuel"] for r in results]
        best = max(results, key=lambda x: x["fuel"])
        print(f"\n{cat}:")
        print(f"  Count: {len(results)}, Fuel range: {min(fuels)}-{max(fuels)}, Mean: {sum(fuels)/len(fuels):.1f}")
        print(f"  Best: {best['fuel']} fuel (cap={best['capacity']}, rate={best['shooting_rate']}, {best['turret_type']})")

    return all_results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run large-scale robot configuration optimization.")
    parser.add_argument("--output", type=Path, default=_default_output_path(), help="Path to write results JSON.")
    parser.add_argument("--workers", type=int, default=14, help="Parallel workers (browser sessions).")
    parser.add_argument("--headless", action=argparse.BooleanOptionalAction, default=True, help="Run browser headless.")
    parser.add_argument("--progress", action=argparse.BooleanOptionalAction, default=True, help="Print progress output.")

    args = parser.parse_args()
    asyncio.run(
        run_experiment(
            output_path=args.output,
            workers=args.workers,
            headless=args.headless,
            progress=args.progress,
        )
    )

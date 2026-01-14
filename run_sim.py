#!/usr/bin/env python3
"""
FRC 2026 Simulator - Fast batch runner.

Usage:
    python run_sim.py -c config.json              # Single config
    python run_sim.py -c configs.json -b          # Batch (JSON array)
    python run_sim.py -c configs.json -b -w 8     # Batch with 8 workers
    python run_sim.py -s accuracy 0.5 1.0 0.1     # Parameter sweep
"""

import argparse
import asyncio
import json
from frc_sim import FRCSimulator, run_batch, parameter_sweep, make_robot


async def run_single(args):
    """Run single config."""
    with open(args.config) as f:
        config = json.load(f)
    
    async with FRCSimulator(headless=not args.visible) as sim:
        result = await sim.run(config)
        print_result(result)
        if args.output:
            save_result(result, args.output)


async def run_batch_file(args):
    """Run batch of configs from JSON array."""
    with open(args.config) as f:
        configs = json.load(f)
    
    if not isinstance(configs, list):
        configs = [configs]
    
    print(f"Running {len(configs)} configs with {args.workers} workers...")
    results = await run_batch(configs, headless=not args.visible, workers=args.workers)
    
    print("\nResults:")
    for i, r in enumerate(results):
        print(f"  [{i+1}] Fuel: {r.blue_fuel}, Cycles: {r.cycles_total}, Pts: {r.blue_pts}")
    
    if args.output:
        data = [{
            "fuel": r.blue_fuel,
            "fuel_range": r.blue_fuel_range,
            "cycles": r.cycles_total,
            "pts": r.blue_pts,
            "config": r.config
        } for r in results]
        with open(args.output, "w") as f:
            json.dump(data, f, indent=2)
        print(f"\n✓ Saved to {args.output}")


async def run_sweep(args):
    """Run parameter sweep."""
    param = args.sweep[0]
    start = float(args.sweep[1])
    end = float(args.sweep[2])
    step = float(args.sweep[3]) if len(args.sweep) > 3 else 0.1
    
    values = []
    v = start
    while v <= end + 0.0001:
        values.append(round(v, 3))
        v += step
    
    results = await parameter_sweep(param, values, headless=not args.visible, workers=args.workers)
    
    if args.output:
        with open(args.output, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\n✓ Saved to {args.output}")


def print_result(result):
    """Print single result."""
    print("\n" + "=" * 40)
    print("RESULTS")
    print("=" * 40)
    print(f"  Fuel:   {result.blue_fuel} {result.blue_fuel_range}")
    print(f"  Cycles: {result.cycles_total} (N:{result.cycles_neutral} Z:{result.cycles_zone} F:{result.cycles_feed})")
    print(f"  Points: Blue {result.blue_pts} - Red {result.red_pts}")


def save_result(result, filepath):
    """Save result to JSON."""
    data = {
        "fuel": result.blue_fuel,
        "fuel_range": result.blue_fuel_range,
        "cycles": result.cycles_total,
        "pts": result.blue_pts,
        "config": result.config
    }
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)
    print(f"\n✓ Saved to {filepath}")


def main():
    parser = argparse.ArgumentParser(description="FRC 2026 Simulator")
    parser.add_argument("-c", "--config", help="JSON config file")
    parser.add_argument("-b", "--batch", action="store_true", help="Batch mode (config is array)")
    parser.add_argument("-s", "--sweep", nargs="+", metavar="X", help="Sweep: PARAM START END [STEP]")
    parser.add_argument("-o", "--output", help="Output JSON file")
    parser.add_argument("-v", "--visible", action="store_true", help="Show browser")
    parser.add_argument("-w", "--workers", type=int, default=4, help="Parallel workers (default 4)")
    
    args = parser.parse_args()
    
    if args.sweep:
        asyncio.run(run_sweep(args))
    elif args.config and args.batch:
        asyncio.run(run_batch_file(args))
    elif args.config:
        asyncio.run(run_single(args))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

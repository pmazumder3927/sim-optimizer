"""
Example: Full multi-parameter optimization.

This script performs a comprehensive search over multiple parameters
to find optimal robot configurations.
"""

import asyncio
import json
import sys
sys.path.insert(0, "..")

from frc_sim import FRCSimulator, BatchSimulator


async def main():
    print("=" * 60)
    print("Full Parameter Optimization")
    print("=" * 60)
    
    batch = BatchSimulator(headless=True)
    
    # Define parameter grid
    # Note: Keep grid small to avoid very long runtimes
    # Each combination takes ~45 seconds at 4x speed
    param_grid = {
        "role": ["cycler", "shooter"],
        "feeding_style": ["launch", "hybrid"],
        "accuracy": [0.5, 0.7, 0.9],
        "intake_rate": [0.3, 0.6, 0.9],
    }
    
    # Calculate total combinations
    total = 1
    for values in param_grid.values():
        total *= len(values)
    
    print(f"\nTotal configurations to test: {total}")
    print(f"Estimated time: ~{total * 45 / 60:.1f} minutes")
    print("\nStarting optimization...\n")
    
    results = await batch.run_grid_search(
        param_grid=param_grid,
        alliance="blue",
        robot=1,
        num_runs_per_config=1,  # Single run to save time
        speed=4.0
    )
    
    # Sort by average fuel scored
    results.sort(key=lambda x: x["avg_fuel_scored"], reverse=True)
    
    print("\n" + "=" * 60)
    print("Top 10 Configurations")
    print("=" * 60)
    for i, r in enumerate(results[:10], 1):
        config = r["config"]
        print(f"\n{i}. Fuel: {r['avg_fuel_scored']:.1f} | Cycles: {r['avg_cycles']:.1f}")
        print(f"   Role: {config['role']}, Feeding: {config['feeding_style']}")
        print(f"   Accuracy: {config['accuracy']}, Intake Rate: {config['intake_rate']}")
    
    # Find optimal settings for each metric
    print("\n" + "=" * 60)
    print("Optimal Settings by Metric")
    print("=" * 60)
    
    best_fuel = max(results, key=lambda x: x["avg_fuel_scored"])
    best_cycles = max(results, key=lambda x: x["avg_cycles"])
    best_pts = max(results, key=lambda x: x["avg_expected_pts"])
    
    print(f"\n🏆 Best for Fuel ({best_fuel['avg_fuel_scored']:.1f}):")
    print(f"   {best_fuel['config']}")
    
    print(f"\n🏆 Best for Cycles ({best_cycles['avg_cycles']:.1f}):")
    print(f"   {best_cycles['config']}")
    
    print(f"\n🏆 Best for Expected Pts ({best_pts['avg_expected_pts']:.1f}):")
    print(f"   {best_pts['config']}")
    
    # Save results
    batch.save_results("full_optimization_results.json")
    
    # Export to DataFrame for further analysis
    df = batch.to_dataframe()
    if df is not None:
        df.to_csv("optimization_results.csv", index=False)
        print("\n✓ Results saved to optimization_results.csv")


if __name__ == "__main__":
    asyncio.run(main())


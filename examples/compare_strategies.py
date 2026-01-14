"""
Example: Compare different robot strategies.

This script tests various combinations of role and feeding style
to find the best strategy for scoring.
"""

import asyncio
import sys
sys.path.insert(0, "..")

from frc_sim import FRCSimulator, BatchSimulator


async def main():
    print("=" * 60)
    print("Comparing Robot Strategies")
    print("=" * 60)
    
    batch = BatchSimulator(headless=True)
    
    # Grid search over role and feeding style
    param_grid = {
        "role": ["cycler", "passer", "shooter", "stealer"],
        "feeding_style": ["dump", "launch", "hybrid"],
    }
    
    results = await batch.run_grid_search(
        param_grid=param_grid,
        alliance="blue",
        robot=1,
        num_runs_per_config=2,
        speed=4.0
    )
    
    # Sort by average fuel scored
    results.sort(key=lambda x: x["avg_fuel_scored"], reverse=True)
    
    print("\n" + "=" * 60)
    print("Strategy Rankings (by Fuel Scored)")
    print("=" * 60)
    for i, r in enumerate(results[:10], 1):
        config = r["config"]
        print(f"  {i}. {config['role']} + {config['feeding_style']}: "
              f"{r['avg_fuel_scored']:.1f} fuel, {r['avg_cycles']:.1f} cycles")
    
    # Save results
    batch.save_results("strategy_comparison_results.json")


if __name__ == "__main__":
    asyncio.run(main())


"""
Example: Find optimal accuracy setting for a cycler robot.

This script sweeps through different accuracy values to find
which setting produces the best results.
"""

import asyncio
import sys
sys.path.insert(0, "..")

from frc_sim import FRCSimulator, BatchSimulator


async def main():
    print("=" * 60)
    print("Optimizing Accuracy Setting")
    print("=" * 60)
    
    batch = BatchSimulator(headless=True)
    
    # Test accuracy from 0.1 to 1.0 in steps of 0.1
    base_config = {
        "alliance": "blue",
        "robot": 1,
        "role": "cycler",
        "feeding_style": "launch",
    }
    
    accuracy_values = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    
    results = await batch.run_parameter_sweep(
        base_config=base_config,
        param_name="accuracy",
        param_values=accuracy_values,
        num_runs_per_config=2,  # Run each config twice for more reliable results
        speed=4.0
    )
    
    # Find best accuracy
    best = max(results, key=lambda x: x["avg_fuel_scored"])
    
    print("\n" + "=" * 60)
    print("Results Summary")
    print("=" * 60)
    for r in results:
        print(f"  Accuracy {r['param_value']:.1f}: {r['avg_fuel_scored']:.1f} fuel, {r['avg_cycles']:.1f} cycles")
    
    print(f"\n🏆 Best Accuracy: {best['param_value']} with {best['avg_fuel_scored']:.1f} avg fuel")
    
    # Save results
    batch.save_results("accuracy_optimization_results.json")
    
    # Create DataFrame if pandas available
    df = batch.to_dataframe()
    if df is not None:
        print("\nDataFrame:")
        print(df.to_string())


if __name__ == "__main__":
    asyncio.run(main())


#!/usr/bin/env python3
"""Test toggle consistency after config mutation fix."""

import asyncio
from frc_sim import FRCSimulator, make_robot

async def test():
    # Config with both toggles ON
    toggle_config = {
        "blue": [make_robot(
            capacity=95,
            shootingRate=10,
            shootOnMove=True,
            shootWhileIntaking=True
        )],
        "red": [make_robot(role="passer", lanePreference="bump")]
    }

    # Config without toggles (baseline)
    baseline_config = {
        "blue": [make_robot(capacity=95, shootingRate=10)],
        "red": [make_robot(role="passer", lanePreference="bump")]
    }

    print("Testing consistency with single simulator instance...\n")

    async with FRCSimulator(headless=True, quiet=True) as sim:
        # Test toggles ON
        toggle_results = []
        print("Toggle ON runs:")
        for i in range(3):
            result = await sim.run(toggle_config)
            toggle_results.append(result.blue_fuel)
            print(f"  Run {i+1}: {result.blue_fuel}")

        # Test baseline (no toggles)
        baseline_results = []
        print("\nBaseline runs (no toggles):")
        for i in range(3):
            result = await sim.run(baseline_config)
            baseline_results.append(result.blue_fuel)
            print(f"  Run {i+1}: {result.blue_fuel}")

    print(f"\nToggle ON: {toggle_results} - {'✓ consistent' if len(set(toggle_results)) == 1 else '✗ inconsistent'}")
    print(f"Baseline:  {baseline_results} - {'✓ consistent' if len(set(baseline_results)) == 1 else '✗ inconsistent'}")

    if toggle_results[0] > baseline_results[0]:
        print(f"\n✓ Toggles provide +{toggle_results[0] - baseline_results[0]} fuel over baseline")
    else:
        print(f"\n✗ Toggles not working properly")

if __name__ == "__main__":
    asyncio.run(test())

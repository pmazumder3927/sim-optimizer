"""
FRC 2026 Simulator Automation Tool
==================================
Fast batch simulation runner for https://www.frc2026sim.com

Usage:
    from frc_sim import FRCSimulator, run_batch
    
    configs = [
        {"blue": [{"accuracy": 0.9, "shootOnMove": True}]},
        {"blue": [{"accuracy": 0.8, "shootOnMove": False}]},
    ]
    results = await run_batch(configs)
"""

import asyncio
import json
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any
from datetime import datetime

try:
    from playwright.async_api import async_playwright, Page, Browser, Playwright
except ImportError:
    raise ImportError("pip install playwright && playwright install chromium")


# Default robot config
DEFAULT_ROBOT = {
    "name": "Robot",
    "role": "cycler",
    "feedingStyle": "launch",
    "stealingEnabled": False,
    "stealingThreshold": 0.1,
    "capacity": 14,
    "intakeRate": 8,
    "shootingRate": 10,
    "accuracy": 0.92,
    "maxSpeed": 15.5,
    "acceleration": 22,
    "lanePreference": "trench",
    "alignTime": 0.5,
    "dumpTime": 0.3,
    "cycleVariance": 1,
    "defensePenalty": 0.15,
    "climbLevel": "L2",
    "climbTime": 6,
    # UI-only options (not in original JSON, handled separately)
    "shootOnMove": False,
    "shootWhileIntaking": False,
    "movingAccuracy": 0.85,  # Only used when shootOnMove=True
}

# UI toggle names (label text as it appears in DOM)
UI_TOGGLES = {
    "shootOnMove": "shoot on move",
    "shootWhileIntaking": "shoot while intaking",
}


@dataclass 
class SimResult:
    """Simulation results."""
    blue_fuel: int = 0
    blue_fuel_range: tuple = (0, 0)
    cycles_total: int = 0
    cycles_neutral: int = 0
    cycles_zone: int = 0
    cycles_feed: int = 0
    blue_pts: int = 0
    red_pts: int = 0
    config: Dict = field(default_factory=dict)
    timestamp: str = ""


class FRCSimulator:
    """Fast FRC 2026 Simulator automation."""
    
    URL = "https://www.frc2026sim.com"
    
    def __init__(self, headless: bool = True, quiet: bool = False):
        self.headless = headless
        self.quiet = quiet
        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None
        self._context = None
        self._page: Optional[Page] = None
        self._initialized = False
        self._modal_open = False
        self._toggle_states = {"shootOnMove": False, "shootWhileIntaking": False}
    
    async def __aenter__(self):
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def initialize(self):
        """Initialize browser."""
        if self._initialized:
            return
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=self.headless)
        self._context = await self._browser.new_context(
            viewport={"width": 1400, "height": 900},
            permissions=["clipboard-read", "clipboard-write"]
        )
        self._page = await self._context.new_page()
        await self._page.goto(self.URL, wait_until="domcontentloaded")
        await asyncio.sleep(1.5)  # Initial load
        self._initialized = True
        if not self.quiet:
            print("✓ Simulator ready")
    
    async def close(self):
        """Close browser."""
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        self._initialized = False
    
    async def _ensure_modal_closed(self):
        """Close modal if open."""
        if self._modal_open:
            await self._page.keyboard.press("Escape")
            await asyncio.sleep(0.08)
            self._modal_open = False
    
    async def _open_modal(self):
        """Open the config modal."""
        if not self._modal_open:
            await self._page.locator("button:has-text('</')").first.click(timeout=3000)
            await asyncio.sleep(0.15)
            self._modal_open = True
    
    async def import_config(self, config: Dict[str, Any]) -> None:
        """Import robot configuration via JSON modal."""
        import copy

        # Work with deep copies to avoid mutating original config
        config = copy.deepcopy(config)

        # Extract UI-only toggles from config
        ui_toggles = {}
        blue_robots = config.get("blue", [DEFAULT_ROBOT.copy()])
        red_robots = config.get("red", [DEFAULT_ROBOT.copy()])
        
        # Process blue robots - extract UI toggles
        for robot in blue_robots:
            for toggle_key in UI_TOGGLES:
                if toggle_key in robot:
                    ui_toggles[toggle_key] = robot.pop(toggle_key)
        
        # Process red robots
        for robot in red_robots:
            for toggle_key in UI_TOGGLES:
                robot.pop(toggle_key, None)  # Remove but don't track
        
        # Build JSON config (without UI toggles)
        full_config = {
            "_instructions": "Edit the values below and paste back to import.",
            "_paramBounds": {
                "capacity": "1-150 FUEL", "intakeRate": "1-25 FUEL/s",
                "shootingRate": "2-30 FUEL/s", "accuracy": "0.5-1 (0-100%)",
                "maxSpeed": "5-25 ft/s", "acceleration": "5-35 ft/s²",
                "alignTime": "0-5 s", "dumpTime": "0.1-3 s",
                "cycleVariance": "0-5 ±s", "defensePenalty": "0-0.5 (0-50%)",
                "climbTime": "2-30 s", "stealingThreshold": "0.05-0.5 (5-50%)",
                "role": "cycler | passer | shooter | stealer",
                "feedingStyle": "dump | launch | hybrid",
                "lanePreference": "trench | bump", "climbLevel": "none | L1 | L2 | L3"
            },
            "blue": blue_robots,
            "red": red_robots
        }
        config_json = json.dumps(full_config)
        
        # Open modal and import
        await self._open_modal()
        
        # Click inside modal to focus
        modal = self._page.locator("text=_instructions").first
        await modal.click()
        await asyncio.sleep(0.05)
        
        # Select all and replace with new JSON
        await self._page.keyboard.press("Meta+a")
        await asyncio.sleep(0.02)
        
        # Type the JSON (fast, no delay)
        await self._page.keyboard.insert_text(config_json)
        await asyncio.sleep(0.05)
        
        # Click import
        await self._page.locator("button:has-text('import')").first.click(timeout=3000)
        await asyncio.sleep(1.0)  # Longer wait for page to fully recalculate
        self._modal_open = False

        # Handle UI toggles - click and verify by checking if results changed
        for toggle_key, desired_state in ui_toggles.items():
            if desired_state:
                label_text = UI_TOGGLES[toggle_key]
                # Try clicking up to 3 times
                for attempt in range(3):
                    await asyncio.sleep(0.2)
                    click_result = await self._page.evaluate("""
                        (labelText) => {
                            const labels = document.querySelectorAll('label');
                            for (const label of labels) {
                                if (label.textContent.toLowerCase().trim() === labelText) {
                                    const parent = label.closest('div').parentElement;
                                    const btn = parent.querySelector('button:not([aria-label])');
                                    if (btn) {
                                        // Get current state before click
                                        const wasPressed = btn.getAttribute('aria-pressed') === 'true';
                                        btn.click();
                                        // Check state after click
                                        const isPressed = btn.getAttribute('aria-pressed') === 'true';
                                        return {
                                            clicked: true,
                                            wasPressed: wasPressed,
                                            isPressed: isPressed,
                                            label: label.textContent.trim()
                                        };
                                    }
                                }
                            }
                            return {clicked: false};
                        }
                    """, label_text)
                    if not self.quiet:
                        print(f"    Toggle '{label_text}': {click_result}")
                    if click_result.get("clicked"):
                        await asyncio.sleep(0.2)
                        break
    
    async def _set_toggles_batch(self, label_texts: list) -> bool:
        """Click multiple toggles in a single JS call to avoid DOM race conditions."""
        try:
            result = await self._page.evaluate("""
                (labelTexts) => {
                    const clicked = [];
                    const labels = document.querySelectorAll('label');

                    for (const labelText of labelTexts) {
                        for (const label of labels) {
                            if (label.textContent.toLowerCase().trim() === labelText) {
                                const parent = label.closest('div').parentElement;
                                const buttons = parent.querySelectorAll('button');
                                for (const btn of buttons) {
                                    if (!btn.getAttribute('aria-label')) {
                                        btn.click();
                                        clicked.push(labelText);
                                        break;  // Only click first matching button per label
                                    }
                                }
                                break;  // Only match first label with this text (blue team)
                            }
                        }
                    }
                    return clicked;
                }
            """, label_texts)

            await asyncio.sleep(0.3)
            return len(result) == len(label_texts)
        except:
            return False

    async def _set_toggle(self, key: str, desired_state: bool) -> bool:
        """Set a UI toggle by clicking if desired_state is True."""
        # JSON import resets toggles to OFF, so only click if we want ON
        if not desired_state:
            return False

        label_text = UI_TOGGLES[key]

        # Wait for page to settle
        await asyncio.sleep(0.2)

        # Find and click the EXACT toggle by matching label text exactly
        try:
            result = await self._page.evaluate("""
                (labelText) => {
                    const labels = document.querySelectorAll('label');
                    let clickedLabel = null;
                    for (const label of labels) {
                        // Match exact label text (not just includes)
                        if (label.textContent.toLowerCase().trim() === labelText) {
                            const parent = label.closest('div').parentElement;
                            const buttons = parent.querySelectorAll('button');
                            for (const btn of buttons) {
                                if (!btn.getAttribute('aria-label')) {
                                    btn.click();
                                    clickedLabel = label.textContent.trim();
                                    return {clicked: true, label: clickedLabel};
                                }
                            }
                        }
                    }
                    return {clicked: false, label: null};
                }
            """, label_text)

            if result.get("clicked"):
                await asyncio.sleep(0.25)
                return True
        except:
            pass
        return False
    
    async def get_results(self) -> SimResult:
        """Extract results by parsing visible page data."""
        result = SimResult(timestamp=datetime.now().isoformat())
        import re
        
        try:
            # Get all text from the output section
            data = await self._page.evaluate("""
                () => {
                    const body = document.body.innerText;
                    const r = {};
                    
                    // Find fuel scored (e.g. "78 FUEL" or "103 FUEL")
                    const fuelMatch = body.match(/(\\d+)\\s*FUEL\\s*\\[(\\d+)-(\\d+)\\]/);
                    if (fuelMatch) {
                        r.fuel = parseInt(fuelMatch[1]);
                        r.fuelLow = parseInt(fuelMatch[2]);
                        r.fuelHigh = parseInt(fuelMatch[3]);
                    }
                    
                    // Find cycles (e.g. "15 total" with "neutral: 6, zone: 9")
                    const cyclesMatch = body.match(/(\\d+)\\s*total.*?neutral:\\s*(\\d+).*?zone:\\s*(\\d+).*?feed:\\s*(\\d+)/s);
                    if (cyclesMatch) {
                        r.cycles = parseInt(cyclesMatch[1]);
                        r.neutral = parseInt(cyclesMatch[2]);
                        r.zone = parseInt(cyclesMatch[3]);
                        r.feed = parseInt(cyclesMatch[4]);
                    }
                    
                    // Find expected pts from header "103 - 87" or similar
                    const scoreMatch = body.match(/(\\d+)\\s*[-–]\\s*(\\d+)\\s*(blue wins|red wins|tie)/i);
                    if (scoreMatch) {
                        r.bluePts = parseInt(scoreMatch[1]);
                        r.redPts = parseInt(scoreMatch[2]);
                    }
                    
                    // Fallback: look for "● 98 ● 98" pattern
                    if (!r.bluePts) {
                        const ptsMatch = body.match(/●\\s*(\\d+)\\s*●\\s*(\\d+)/);
                        if (ptsMatch) {
                            r.bluePts = parseInt(ptsMatch[1]);
                            r.redPts = parseInt(ptsMatch[2]);
                        }
                    }
                    
                    return r;
                }
            """)
            
            if data:
                result.blue_fuel = data.get("fuel", 0)
                result.blue_fuel_range = (data.get("fuelLow", 0), data.get("fuelHigh", 0))
                result.cycles_total = data.get("cycles", 0)
                result.cycles_neutral = data.get("neutral", 0)
                result.cycles_zone = data.get("zone", 0)
                result.cycles_feed = data.get("feed", 0)
                result.blue_pts = data.get("bluePts", 0)
                result.red_pts = data.get("redPts", 0)
        except Exception:
            pass
        
        return result
    
    async def run(self, config: Dict[str, Any]) -> SimResult:
        """Import config and return results."""
        await self.import_config(config)
        result = await self.get_results()
        result.config = config
        return result


def make_robot(**kwargs) -> Dict:
    """
    Create robot config.
    
    Parameters (with bounds):
        role: cycler | passer | shooter | stealer
        feedingStyle: dump | launch | hybrid
        capacity: 1-150 FUEL
        intakeRate: 1-25 FUEL/s
        shootingRate: 2-30 FUEL/s
        accuracy: 0.5-1.0
        maxSpeed: 5-25 ft/s
        acceleration: 5-35 ft/s²
        alignTime: 0-5 s
        dumpTime: 0.1-3 s
        cycleVariance: 0-5 ±s
        defensePenalty: 0-0.5
        climbTime: 2-30 s
        climbLevel: none | L1 | L2 | L3
        lanePreference: trench | bump
        stealingEnabled: bool
        stealingThreshold: 0.05-0.5
        
        # UI-only (handled via clicks):
        shootOnMove: bool
        shootWhileIntaking: bool
    """
    robot = DEFAULT_ROBOT.copy()
    robot.update(kwargs)
    return robot


async def run_batch(
    configs: List[Dict],
    headless: bool = True,
    progress: bool = True,
    workers: int = 4
) -> List[SimResult]:
    """
    Run multiple configs in parallel (multiple browser sessions).
    
    Args:
        configs: List of config dicts with "blue" and/or "red" arrays
        headless: Run headless (faster)
        progress: Print progress
        workers: Number of parallel browser instances (default 4)
    
    Returns:
        List of SimResult for each config (in original order)
    """
    total = len(configs)
    workers = min(workers, total)  # Don't use more workers than configs
    
    if workers <= 1:
        # Sequential fallback
        results = []
        async with FRCSimulator(headless=headless) as sim:
            for i, config in enumerate(configs):
                result = await sim.run(config)
                results.append(result)
                if progress and (i + 1) % 10 == 0:
                    print(f"  [{i+1}/{total}] ...")
        return results
    
    # Split configs into chunks for each worker
    chunks = [[] for _ in range(workers)]
    config_indices = {}  # Map (worker_id, config_idx_in_chunk) -> original_idx
    
    for i, config in enumerate(configs):
        worker_id = i % workers
        config_indices[(worker_id, len(chunks[worker_id]))] = i
        chunks[worker_id].append(config)
    
    # Shared progress tracking
    progress_counter = {"done": 0}
    results_by_worker = []
    
    if progress:
        print(f"⚡ Running {total} configs with {workers} parallel workers...")
    
    # Create worker tasks
    async def worker_task(wid, chunk):
        worker_results = []
        async with FRCSimulator(headless=headless, quiet=True) as sim:
            for idx, config in enumerate(chunk):
                result = await sim.run(config)
                original_idx = config_indices[(wid, idx)]
                worker_results.append((original_idx, result))
                progress_counter["done"] += 1
                if progress and progress_counter["done"] % 20 == 0:
                    print(f"  [{progress_counter['done']}/{total}] ...")
        return worker_results
    
    # Run all workers in parallel
    all_results = await asyncio.gather(*[
        worker_task(i, chunks[i]) for i in range(workers)
    ])
    
    # Flatten and sort by original index
    flat_results = []
    for worker_results in all_results:
        flat_results.extend(worker_results)
    flat_results.sort(key=lambda x: x[0])
    
    results = [r for _, r in flat_results]
    
    if progress:
        print(f"✓ Completed {total} simulations")
    
    return results


async def parameter_sweep(
    param: str,
    values: List,
    base_config: Dict = None,
    headless: bool = True,
    workers: int = 4
) -> List[Dict]:
    """
    Sweep a single parameter over multiple values.
    
    Args:
        param: Parameter name (e.g., "accuracy", "capacity")
        values: List of values to test
        base_config: Base robot config (uses defaults if None)
        headless: Run headless
        workers: Number of parallel workers
    
    Returns:
        List of dicts with param value and results
    """
    base = base_config or {}
    configs = []
    
    for val in values:
        robot = make_robot(**base)
        robot[param] = val
        configs.append({"blue": [robot], "red": [make_robot()]})
    
    print(f"Sweeping {param}: {len(values)} values with {workers} workers...")
    results = await run_batch(configs, headless=headless, progress=False, workers=workers)
    
    output = []
    for val, result in zip(values, results):
        output.append({
            param: val,
            "fuel": result.blue_fuel,
            "cycles": result.cycles_total,
            "pts": result.blue_pts,
        })
        print(f"  {param}={val}: {result.blue_fuel} fuel, {result.blue_pts} pts")
    
    return output


if __name__ == "__main__":
    async def main():
        # Quick speed test
        print("Speed test: 5 configs...")
        configs = [
            {"blue": [make_robot(accuracy=0.5 + i*0.1)]}
            for i in range(5)
        ]
        
        import time
        start = time.time()
        results = await run_batch(configs, headless=True, progress=False)
        elapsed = time.time() - start
        
        print(f"✓ {len(configs)} configs in {elapsed:.1f}s ({elapsed/len(configs):.2f}s each)")
        for i, r in enumerate(results):
            print(f"  {i+1}: {r.blue_fuel} fuel, {r.blue_pts} pts")
    
    asyncio.run(main())

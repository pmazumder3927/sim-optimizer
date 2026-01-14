# FRC 2026 Simulator Optimizer

Fast batch automation for [frc2026sim.com](https://www.frc2026sim.com) - run hundreds of robot configurations and collect optimization data.

**Speed:** ~0.28s per config with 8 parallel workers (100 configs in ~28s)

## Quick Start

```bash
pip install -r requirements.txt
playwright install chromium
```

## Repo Layout

- `frc_sim.py`: Playwright automation + batch runner
- `run_sim.py`: CLI for single config / batch runs
- `optimization_experiment.py`: canonical large-scale sweep
- `reports/`: saved reports, figures, and datasets
- `examples/`: sample configs in `examples/configs/`

## Usage

### Single Config
```bash
python run_sim.py -c examples/configs/example_config.json
```

### Batch Mode (JSON array)
```bash
python run_sim.py -c configs.json --batch -o results.json
```

### Parameter Sweep
```bash
python run_sim.py --sweep accuracy 0.5 1.0 0.05
```

### Optimization Experiment (Large Sweep)
```bash
python optimization_experiment.py
# Writes: reports/optimization_experiment_<timestamp>/data/optimization_results.json
```

### Python API
```python
from frc_sim import run_batch, make_robot

configs = [
    {"blue": [make_robot(accuracy=0.8, shootOnMove=True)]},
    {"blue": [make_robot(accuracy=0.9, shootOnMove=False)]},
]
results = await run_batch(configs)
```

## Config Format

```json
{
  "blue": [{
    "role": "cycler",
    "feedingStyle": "launch",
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
    "stealingEnabled": false,
    "stealingThreshold": 0.1,
    "shootOnMove": false,
    "shootWhileIntaking": false
  }],
  "red": [{ ... }]
}
```

### Parameter Bounds

| Parameter | Range | Description |
|-----------|-------|-------------|
| role | cycler, passer, shooter, stealer | Robot strategy |
| feedingStyle | dump, launch, hybrid | How robot delivers fuel |
| capacity | 1-150 | Fuel capacity |
| intakeRate | 1-25 | FUEL/s intake speed |
| shootingRate | 2-30 | FUEL/s shooting speed |
| accuracy | 0.5-1.0 | Shot accuracy (50-100%) |
| maxSpeed | 5-25 | ft/s max speed |
| acceleration | 5-35 | ft/s² acceleration |
| alignTime | 0-5 | seconds to align |
| dumpTime | 0.1-3 | seconds to dump |
| cycleVariance | 0-5 | ±s cycle time variance |
| defensePenalty | 0-0.5 | 0-50% defense impact |
| climbLevel | none, L1, L2, L3 | Climb target |
| climbTime | 2-30 | seconds to climb |
| lanePreference | trench, bump | Preferred lane |
| stealingEnabled | bool | Enable stealing |
| stealingThreshold | 0.05-0.5 | Steal trigger threshold |
| **shootOnMove** | bool | UI toggle (handled automatically) |
| **shootWhileIntaking** | bool | UI toggle (handled automatically) |

## Output

```python
result.blue_fuel        # Fuel scored
result.blue_fuel_range  # (min, max) range
result.cycles_total     # Total cycles
result.cycles_neutral   # Neutral zone cycles
result.cycles_zone      # Zone cycles
result.cycles_feed      # Feed cycles
result.blue_pts         # Expected points
```

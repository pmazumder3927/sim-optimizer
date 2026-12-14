# sim-optimizer

![Best fuel scored at each capacity, by turret mode](reports/optimization_experiment_2026-01-14/figures/graph9_best_by_capacity.png)

a headless browser that plays [frc2026sim.com](https://www.frc2026sim.com) ten thousand times so i don't have to.

- drives the FRC 2026 simulator with Playwright and fans robot configs out across parallel browser sessions
- one script sweeps capacity × shooting rate × turret mode, then intake, accuracy, speed, acceleration and the rest one at a time: 10,154 configs in 27.4 minutes on 14 workers in the saved run
- that whole run is in the repo: the results JSON, the log, 9 figures and a write-up of what moved the score

**[read the report →](reports/optimization_experiment_2026-01-14/REPORT.md)**

## quickstart

```bash
pip install -r requirements.txt
playwright install chromium
python run_sim.py -c examples/configs/example_config.json    # one config
python run_sim.py --sweep accuracy 0.5 1.0 0.05 -w 8         # sweep one parameter
python optimization_experiment.py                            # the full sweep, ~10k configs
```

The full sweep took 27.4 minutes in the saved run and writes to `reports/optimization_experiment_<timestamp>/data/optimization_results.json`.

## what the saved run found

Blue fuel scored against one fixed red robot. The baseline (capacity 95, shooting rate 10, no turret) scored 97. The median config scored 146. The best one scored 530 (capacity 70, rate 20, intake 25, full turret), which the report flags as an outlier worth re-running before anyone builds a robot around it.

![Capacity vs shooting rate heatmaps for each turret mode](reports/optimization_experiment_2026-01-14/figures/graph1_heatmaps.png)

![Fuel scored against each parameter swept on its own](reports/optimization_experiment_2026-01-14/figures/graph2_sensitivity.png)

Intake rate and accuracy help the most, align time hurts, and cycle variance does nothing measurable. The run did not capture cycle counts (`cycles` is 0 throughout), so the analysis is fuel only. The other six figures and the caveats are in the [report](reports/optimization_experiment_2026-01-14/REPORT.md).

## usage

```bash
python run_sim.py -c configs.json --batch -o results.json -w 8   # JSON array of configs
python run_sim.py -c examples/configs/example_config.json -v     # show the browser
```

```python
from frc_sim import run_batch, make_robot

configs = [
    {"blue": [make_robot(accuracy=0.8, shootOnMove=True)]},
    {"blue": [make_robot(accuracy=0.9, shootOnMove=False)]},
]
results = await run_batch(configs, workers=8)
results[0].blue_fuel   # also .blue_fuel_range, .blue_pts, .cycles_total
```

- `frc_sim.py`: the Playwright automation and batch runner
- `run_sim.py`: CLI for single configs, batches and sweeps
- `optimization_experiment.py`: the large sweep
- `reports/`: saved runs with data, logs, figures and the scripts that drew them

## config

A config is `{"blue": [robot, ...], "red": [robot, ...]}`. See [`examples/configs/example_config.json`](examples/configs/example_config.json) for a full one. `make_robot()` fills in defaults for anything you leave out.

| Parameter | Range | Description |
|-----------|-------|-------------|
| role | cycler, passer, shooter, stealer | Robot strategy |
| feedingStyle | dump, launch, hybrid | How the robot delivers fuel |
| capacity | 1-150 | Fuel capacity |
| intakeRate | 1-25 | FUEL/s intake speed |
| shootingRate | 2-30 | FUEL/s shooting speed |
| accuracy | 0.5-1.0 | Shot accuracy |
| maxSpeed | 5-25 | ft/s |
| acceleration | 5-35 | ft/s² |
| alignTime | 0-5 | Seconds to align |
| dumpTime | 0.1-3 | Seconds to dump |
| cycleVariance | 0-5 | ±s cycle time variance |
| defensePenalty | 0-0.5 | Defense impact |
| climbLevel | none, L1, L2, L3 | Climb target |
| climbTime | 2-30 | Seconds to climb |
| lanePreference | trench, bump | Preferred lane |
| stealingEnabled | bool | Enable stealing |
| stealingThreshold | 0.05-0.5 | Steal trigger threshold |
| shootOnMove | bool | UI toggle, clicked for you |
| shootWhileIntaking | bool | UI toggle, clicked for you |

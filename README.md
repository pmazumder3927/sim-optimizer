# sim-optimizer

![Best fuel scored at each capacity, by turret mode](reports/optimization_experiment_2026-01-14/figures/graph9_best_by_capacity.png)

batch runner for [frc2026sim.com](https://www.frc2026sim.com). it drives the site with Playwright across parallel headless browsers, imports robot configs and reads back the scores.

```bash
pip install -r requirements.txt
playwright install chromium

python run_sim.py -c examples/configs/example_config.json        # one config
python run_sim.py -c configs.json --batch -o results.json -w 8   # JSON array of configs
python run_sim.py --sweep accuracy 0.5 1.0 0.05 -w 8             # sweep one parameter
python optimization_experiment.py                                # the big sweep
```

`-v` shows the browser. the big sweep writes to `reports/optimization_experiment_<timestamp>/data/optimization_results.json`.

from python:

```python
from frc_sim import run_batch, make_robot

configs = [
    {"blue": [make_robot(accuracy=0.8, shootOnMove=True)]},
    {"blue": [make_robot(accuracy=0.9, shootOnMove=False)]},
]
results = await run_batch(configs, workers=8)
results[0].blue_fuel   # also .blue_fuel_range, .blue_pts, .cycles_total
```

## the saved run

[`reports/optimization_experiment_2026-01-14/`](reports/optimization_experiment_2026-01-14/REPORT.md) is one full run: 10,154 configs in 27.4 minutes on 14 workers, scored on blue fuel against one fixed red robot. it has the data, the log, the figures and a write-up.

the baseline (capacity 95, shooting rate 10, no turret) scored 97 and the median config 146. the best scored 530 (capacity 70, rate 20, intake 25, full turret), but that's 126 above the next best in its sweep, so it should be re-run before anyone believes it. intake rate and accuracy helped the most, align time hurt, cycle variance did nothing. cycle counts didn't get scraped (`cycles` is 0 for every row), so it's fuel only.

![Capacity vs shooting rate heatmaps for each turret mode](reports/optimization_experiment_2026-01-14/figures/graph1_heatmaps.png)

![Fuel scored against each parameter swept on its own](reports/optimization_experiment_2026-01-14/figures/graph2_sensitivity.png)

## config

a config is `{"blue": [robot, ...], "red": [robot, ...]}`, see [`examples/configs/example_config.json`](examples/configs/example_config.json). `make_robot()` fills in defaults for anything you leave out.

| parameter | range |
|---|---|
| role | cycler, passer, shooter, stealer |
| feedingStyle | dump, launch, hybrid |
| capacity | 1-150 fuel |
| intakeRate | 1-25 fuel/s |
| shootingRate | 2-30 fuel/s |
| accuracy | 0.5-1.0 |
| maxSpeed | 5-25 ft/s |
| acceleration | 5-35 ft/s² |
| alignTime | 0-5 s |
| dumpTime | 0.1-3 s |
| cycleVariance | 0-5 ±s |
| defensePenalty | 0-0.5 |
| climbLevel | none, L1, L2, L3 |
| climbTime | 2-30 s |
| lanePreference | trench, bump |
| stealingEnabled | bool |
| stealingThreshold | 0.05-0.5 |
| shootOnMove | bool (UI toggle, clicked for you) |
| shootWhileIntaking | bool (UI toggle, clicked for you) |

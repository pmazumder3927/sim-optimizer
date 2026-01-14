#!/usr/bin/env python3
"""
Create additional plots for the optimization experiment report.

Defaults to the report folder containing this script, so it can be run from anywhere:
  python3 reports/optimization_experiment_2026-01-14/scripts/create_additional_graphs.py
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path

_TMP_ROOT = Path(tempfile.gettempdir()) / "sim-optimizer-mpl"
(_TMP_ROOT / "mplconfig").mkdir(parents=True, exist_ok=True)
(_TMP_ROOT / "cache").mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(_TMP_ROOT / "mplconfig"))
os.environ.setdefault("XDG_CACHE_HOME", str(_TMP_ROOT / "cache"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]

PARAM_COLS = [
    "capacity",
    "shooting_rate",
    "turret_type",
    "intake_rate",
    "accuracy",
    "max_speed",
    "acceleration",
    "align_time",
    "dump_time",
    "cycle_variance",
    "defense_penalty",
]


def _dedupe(df: pd.DataFrame) -> pd.DataFrame:
    # Duplicates come from overlapping sweeps; they have identical outcomes.
    return df.drop_duplicates(subset=PARAM_COLS, keep="first").copy()


def _load_results(path: Path) -> pd.DataFrame:
    with path.open() as f:
        data = json.load(f)
    df = pd.DataFrame(data)
    missing = [c for c in PARAM_COLS + ["fuel", "category"] if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in results: {missing}")
    return df


def plot_fuel_distribution(df: pd.DataFrame, out_path: Path, baseline_fuel: float) -> None:
    fuels = df["fuel"].to_numpy()
    mean = float(np.mean(fuels))
    median = float(np.median(fuels))
    p90, p95, p99 = [float(np.percentile(fuels, p)) for p in (90, 95, 99)]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle("Overall Fuel Distribution (Deduplicated)", fontsize=14, fontweight="bold")

    ax1.hist(fuels, bins=50, color="#4c78a8", edgecolor="black", alpha=0.8)
    for x, label, color in [
        (baseline_fuel, f"Baseline ({baseline_fuel:.0f})", "#d62728"),
        (mean, f"Mean ({mean:.1f})", "#2ca02c"),
        (median, f"Median ({median:.1f})", "#ff7f0e"),
    ]:
        ax1.axvline(x=x, linestyle="--", linewidth=2, color=color, label=label)
    ax1.set_xlabel("Fuel Scored")
    ax1.set_ylabel("Count")
    ax1.set_title("Histogram")
    ax1.grid(True, alpha=0.25, axis="y")
    ax1.legend()

    fuels_sorted = np.sort(fuels)
    y = np.linspace(0, 1, len(fuels_sorted), endpoint=False)
    ax2.plot(fuels_sorted, y * 100, color="#1f77b4", linewidth=2)
    for x, label in [
        (p90, f"P90 ({p90:.0f})"),
        (p95, f"P95 ({p95:.0f})"),
        (p99, f"P99 ({p99:.0f})"),
    ]:
        ax2.axvline(x=x, linestyle=":", linewidth=2, color="gray")
        ax2.text(x, 5, label, rotation=90, va="bottom", ha="right", fontsize=9, color="gray")
    ax2.axvline(x=baseline_fuel, linestyle="--", linewidth=2, color="#d62728")
    ax2.set_xlabel("Fuel Scored")
    ax2.set_ylabel("Percentile (%)")
    ax2.set_title("Empirical CDF")
    ax2.grid(True, alpha=0.25)
    ax2.set_ylim(0, 100)

    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_intake_vs_rate_heatmaps(df: pd.DataFrame, out_path: Path, baseline_fuel: float) -> None:
    intake = df[df["category"] == "intake_sweep"].copy()
    if intake.empty:
        raise ValueError("No intake_sweep rows found")

    # For each (intake, rate), keep the best capacity (max fuel) so the heatmap reflects
    # achievable performance at that intake/rate rather than averaging across capacities.
    intake = (
        intake.sort_values("fuel", ascending=False)
        .drop_duplicates(subset=["intake_rate", "shooting_rate", "turret_type"], keep="first")
        .copy()
    )

    turret_types = ["none", "full"]
    turret_labels = ["No Turret", "Full Turret"]

    fig, axes = plt.subplots(1, 2, figsize=(16, 6), sharey=True)
    fig.suptitle("Intake Rate × Shooting Rate (Best-Case by Capacity)", fontsize=14, fontweight="bold")

    vmax = float(intake["fuel"].max())
    vmin = float(intake["fuel"].min())

    for ax, ttype, title in zip(axes, turret_types, turret_labels):
        sub = intake[intake["turret_type"] == ttype]
        pivot = sub.pivot(index="intake_rate", columns="shooting_rate", values="fuel").sort_index()
        im = ax.imshow(
            pivot.to_numpy(),
            origin="lower",
            aspect="auto",
            cmap="RdYlGn",
            vmin=vmin,
            vmax=vmax,
        )
        ax.set_title(title)
        ax.set_xlabel("Shooting Rate (FUEL/s)")
        ax.set_xticks(np.arange(len(pivot.columns)))
        ax.set_xticklabels([str(x) for x in pivot.columns], rotation=90, fontsize=8)
        ax.set_yticks(np.arange(len(pivot.index)))
        ax.set_yticklabels([str(x) for x in pivot.index], fontsize=9)

        # Highlight baseline-ish point if present (intake=8, rate=10).
        if 8 in pivot.index and 10 in pivot.columns:
            y = list(pivot.index).index(8)
            x = list(pivot.columns).index(10)
            ax.scatter([x], [y], s=120, facecolors="none", edgecolors="black", linewidths=2)
            ax.text(x + 0.3, y + 0.3, "baseline-ish", color="black", fontsize=9)

        # Highlight best cell per turret.
        max_idx = np.nanargmax(pivot.to_numpy())
        best_y, best_x = np.unravel_index(max_idx, pivot.shape)
        ax.scatter([best_x], [best_y], s=140, facecolors="none", edgecolors="#1f77b4", linewidths=3)
        best_intake = pivot.index[best_y]
        best_rate = pivot.columns[best_x]
        best_fuel = float(pivot.iloc[best_y, best_x])
        ax.text(
            best_x + 0.3,
            best_y - 0.5,
            f"best: {best_fuel:.0f}",
            color="#1f77b4",
            fontsize=10,
            fontweight="bold",
        )

        ax.grid(False)

    axes[0].set_ylabel("Intake Rate (FUEL/s)")
    cbar = fig.colorbar(im, ax=axes.ravel().tolist(), shrink=0.9, label="Fuel Scored (best-case)")
    cbar.ax.axhline(baseline_fuel, color="black", linestyle="--", linewidth=1)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_best_by_capacity(df: pd.DataFrame, out_path: Path, baseline_capacity: float, baseline_fuel: float) -> None:
    fig, ax = plt.subplots(figsize=(12, 6))
    fig.suptitle("Best Achievable Fuel by Capacity (All Categories)", fontsize=14, fontweight="bold")

    turret_order = ["none", "move_only", "intake_only", "full"]
    colors = {
        "none": "gray",
        "move_only": "#1f77b4",
        "intake_only": "#2ca02c",
        "full": "#d62728",
    }
    labels = {
        "none": "No Turret",
        "move_only": "Shoot on Move",
        "intake_only": "Shoot While Intake",
        "full": "Full Turret",
    }

    for ttype in turret_order:
        sub = df[df["turret_type"] == ttype]
        if sub.empty:
            continue
        best = sub.groupby("capacity", as_index=False)["fuel"].max().sort_values("capacity")
        ax.plot(
            best["capacity"],
            best["fuel"],
            "-",
            linewidth=2.5,
            color=colors.get(ttype, "black"),
            label=labels.get(ttype, ttype),
            alpha=0.9,
        )

    ax.axvline(x=baseline_capacity, color="black", linestyle=":", linewidth=1.5, label=f"Baseline cap ({baseline_capacity:.0f})")
    ax.axhline(y=baseline_fuel, color="black", linestyle="--", linewidth=1.5, label=f"Baseline fuel ({baseline_fuel:.0f})")
    ax.set_xlabel("Capacity")
    ax.set_ylabel("Best Fuel Scored (max over all other params)")
    ax.grid(True, alpha=0.25)
    ax.legend()

    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT_DIR / "data" / "optimization_results.json")
    parser.add_argument("--out", type=Path, default=ROOT_DIR / "figures")
    args = parser.parse_args()

    out_dir: Path = args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    df_raw = _load_results(args.input)
    df = _dedupe(df_raw)

    baseline_row = df[(df["capacity"] == 95) & (df["shooting_rate"] == 10) & (df["turret_type"] == "none")]
    baseline_fuel = float(baseline_row.iloc[0]["fuel"]) if not baseline_row.empty else 97.0

    plot_fuel_distribution(df, out_dir / "graph7_fuel_distribution.png", baseline_fuel=baseline_fuel)
    plot_intake_vs_rate_heatmaps(df, out_dir / "graph8_intake_vs_rate.png", baseline_fuel=baseline_fuel)
    plot_best_by_capacity(
        df,
        out_dir / "graph9_best_by_capacity.png",
        baseline_capacity=95.0,
        baseline_fuel=baseline_fuel,
    )

    print(f"Loaded rows: {len(df_raw)}")
    print(f"Unique param sets: {len(df)}")
    print(f"Baseline fuel: {baseline_fuel:.0f}")
    print(f"Wrote graphs into: {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Render README training curves from the two logged reward series.

Download the Work CSV linked below as rl.csv, then run from the repo root:
    python assets/readme/plot_rewards.py --work rl.csv --out assets/readme
Requires Python 3.10+, NumPy and Matplotlib. No network access is needed.

Sources:
- https://github.com/neuqrui/agent-data-synthesis/blob/main/general-work/results/rl.csv
- https://github.com/neuqrui/Agent-RL-Atlas/blob/main/assets/rua/training.csv
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.lines import Line2D
import numpy as np


@dataclass(frozen=True)
class Run:
    name: str
    updates: np.ndarray
    raw: np.ndarray
    window: int
    limits: tuple[float, float]
    ticks: list[int]
    color: str
    background: str

    @property
    def trailing(self):
        """Equal weights across updates; display only complete windows."""
        return np.convolve(self.raw, np.ones(self.window) / self.window, mode="valid")


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as fin:
        return list(csv.DictReader(fin))


def read_runs(work_path, rua_path):
    work = records(work_path)
    rua = [r for r in records(rua_path)
           if r["recipe"] == "frozen_vit_sc" and r["mean_reward"] != ""]
    for rows in [work, rua]:
        steps = [int(r["step"]) for r in rows]
        if steps != list(range(1, len(steps) + 1)):
            raise ValueError(f"Expected contiguous RL updates, got {steps}")
    raw_work = np.array([float(r["length_turn_penalty/raw_reward_mean"]) for r in work])
    raw_rua = np.array([float(r["mean_reward"]) for r in rua])
    # Confirm that we are using the unpenalized Work reward and the correct
    # RUA run. The RUA export includes four incomplete windows at the start.
    np.testing.assert_allclose(raw_work, [
        float(r["length_turn_penalty/shaped_reward_mean"])
        + float(r["length_turn_penalty/mean"]) for r in work], atol=1e-7)
    np.testing.assert_allclose([np.mean(raw_rua[max(i-4, 0):i+1])
                                for i in range(len(raw_rua))],
                               [float(r["trailing_5_reward"]) for r in rua], atol=1e-9)
    return [
        Run("Work", np.arange(1, len(work) + 1), raw_work, 10,
            (.1, .6), [1, 20, 40, 60, 80, 98], "#5746d4", "#f7f8ff"),
        Run("RUA", np.arange(1, len(rua) + 1), raw_rua, 5,
            (.3, .8), [1, 10, 20, 30, 40], "#008575", "#f2fbfa"),
    ]


def render(runs, dest, stacked):
    width, height, gap = 414, 264, 10
    fig_w = width if stacked else width*2 + gap
    fig_h = height*2 + gap if stacked else height
    fig = plt.figure(figsize=(fig_w/72, fig_h/72), dpi=144, facecolor="none")
    muted, ink = "#465874", "#182643"
    for i, run in enumerate(runs):
        ox = 0 if stacked else i * (width+gap)
        oy = (1-i)*(height+gap) if stacked else 0

        def position(x, y):
            return (ox+x)/fig_w, (oy+height-y)/fig_h

        def text(x, y, s, size=12, color=muted, **kw):
            fig.text(*position(x, y), s, color=color, fontsize=size, va="center", **kw)

        def key(x, y, length, label, weight, alpha):
            line = Line2D(*zip(position(x, y), position(x+length, y)),
                          transform=fig.transFigure, color=run.color, lw=weight,
                          alpha=alpha, solid_capstyle="round")
            fig.add_artist(line)
            text(x+length+8, y, label, size=12.5)

        box = FancyBboxPatch((ox/fig_w, oy/fig_h), width/fig_w, height/fig_h,
                             boxstyle=f"round,pad=0,rounding_size={10/fig_w}",
                             mutation_aspect=fig_w/fig_h,
                             facecolor=run.background, edgecolor="none",
                             zorder=-1, transform=fig.transFigure)
        fig.add_artist(box)
        text(19, 25, run.name, 19, ink, weight="bold")
        text(width-19, 25, f"{run.trailing[0]:.3f}  →  {run.trailing[-1]:.3f}",
             17, run.color, weight="bold", ha="right")
        key(20, 53, 21, 'Mean reward', 1.5, .35)
        key(177, 53, 21, f'{run.window}-update trailing mean', 3, 1)

        ax = fig.add_axes([*position(42, 211), (width-66)/fig_w, 133/fig_h],
                          facecolor="none")
        if not (run.limits[0] <= min(run.raw) <= max(run.raw) <= run.limits[1]):
            raise ValueError(f"{run.name} reward outside the plotted range")
        ax.set_ylim(*run.limits)
        ax.set_xlim(run.updates[0], run.updates[-1])
        ax.set_xticks(run.ticks)
        ax.set_yticks(np.linspace(*run.limits, num=6))
        ax.set_axisbelow(True)
        ax.grid(visible=True, axis="y", color="#b2bfd4", lw=.8, alpha=.56)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(labelsize=11.5, colors=muted, length=0, pad=6)
        ax.set_xlabel("RL update", color=muted, fontsize=12.5, labelpad=5)
        ax.plot(run.updates, run.raw, lw=1.4, color=run.color,
                alpha=.30, zorder=1, solid_capstyle="round")
        x = run.updates[run.window-1:]
        y = run.trailing
        ax.plot(x, y, lw=3, color=run.color,
                zorder=2, solid_joinstyle="round", solid_capstyle="round")
        ax.scatter(x[[0,-1]], y[[0,-1]], color=run.color, s=68,
                   edgecolor='white', lw=1.5, zorder=3, clip_on=False)
    fig.savefig(dest, dpi=144, facecolor="none", transparent=True,
                metadata={"Title": "Qwen3.5-4B | Training rewards for Work and RUA"})
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path("rl.csv"))
    parser.add_argument("--rua", type=Path, default=Path(__file__).resolve().parents[1] / "rua" / "training.csv")
    parser.add_argument("--out", type=Path, default=Path("."))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    runs = read_runs(args.work, args.rua)
    for run in runs:
        print(f"{run.name}, {len(run.raw)} updates, window {run.window},"
              f" first vs last {run.trailing[0]:.6f} -> {run.trailing[-1]:.6f}")
    render(runs, args.out / "atlas-rewards.png", False)
    render(runs, args.out / "atlas-rewards-mobile.png", True)


if __name__ == "__main__":
    main()

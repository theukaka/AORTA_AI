# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "matplotlib"]
# ///
"""Figures from pulse_results.py output.

  uv run --system-certs pulse_figures.py <pulse results folder> [cap of the peak WSS map, Pa = 10]
"""

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import numpy as np

INK, MUTED = "#1f2328", "#6e7781"
BLUE, RED, GREEN = "#0969da", "#cf222e", "#1a7f37"
plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
})


def history(out):
    h = list(csv.DictReader(open(out / "history.csv")))
    t = np.array([float(r["time (s)"]) for r in h])
    fig, axes = plt.subplots(3, 1, figsize=(10, 7.5), sharex=True, constrained_layout=True)
    for ax, key, colour in zip(axes, ["inlet flow (mL/s)", "inlet pressure (Pa)", "mean WSS (Pa)"], [BLUE, RED, GREEN]):
        ax.plot(t, [float(r[key]) for r in h], ".-", color=colour, ms=3, lw=1)
        ax.set_ylabel(key)
        for c in (0.8, 1.6):
            ax.axvline(c, color=MUTED, lw=0.6, ls=":")
        ax.axvspan(1.6, 2.4, color="#f6f8fa", zorder=0)
    axes[-1].set_xlabel("Time (s); shaded = last cycle, used for TAWSS and OSI")
    axes[0].set_title("Three cardiac cycles at the inlet (0.8 s each)", color=INK, loc="left")
    fig.savefig(out / "pulse_history.png", dpi=160)
    plt.close(fig)


def wall_map(b, values, out, name, label, norm=None, vmin=None, vmax=None, cmap="viridis", extend="neither", title=None):
    c = b["wall_centres"] * 1000
    fig, axes = plt.subplots(1, 2, figsize=(10, 6.2), constrained_layout=True)
    for ax, (a, k, panel) in zip(axes, [(1, 2, "Seen along x (y–z)"), (0, 2, "Seen along y (x–z)")]):
        order = np.argsort(c[:, 3 - a - k])
        sc = ax.scatter(c[order, a], c[order, k], c=values[order], s=1.2, cmap=cmap, norm=norm,
                        vmin=None if norm else vmin, vmax=None if norm else vmax, rasterized=True)
        ax.set_aspect("equal")
        ax.set_xlabel(f"{'xyz'[a]} (mm)")
        ax.set_ylabel(f"{'xyz'[k]} (mm)")
        ax.set_title(panel, color=INK, loc="left")
    fig.colorbar(sc, ax=axes, shrink=0.8, extend=extend).set_label(label)
    fig.suptitle(title or f"{label.split(' (')[0]}, last cardiac cycle, 4 mm mesh, OpenFOAM", color=INK, x=0.02, ha="left")
    fig.savefig(out / name, dpi=160, bbox_inches="tight")
    plt.close(fig)


def velocity_plane(b, out, x0=0.010, half=0.0015):
    C, U = b["C"], b["peak_U"]
    k = np.abs(C[:, 0] - x0) < half
    speed = np.linalg.norm(U[k], axis=1)
    order = np.argsort(speed)
    fig, ax = plt.subplots(figsize=(6, 6.4), constrained_layout=True)
    sc = ax.scatter(C[k, 1][order] * 1000, C[k, 2][order] * 1000, c=speed[order], s=2.5, cmap="viridis", rasterized=True)
    ax.set_aspect("equal")
    ax.set_xlabel("y (mm)")
    ax.set_ylabel("z (mm)")
    ax.set_title(f"Velocity at peak systole, cells within ±{half * 1000:.1f} mm of x = {x0 * 1000:.0f} mm",
                 color=INK, loc="left", fontsize=10)
    fig.colorbar(sc, ax=ax, shrink=0.8).set_label("Velocity (m/s)")
    fig.savefig(out / "peak_velocity_plane_x10mm.png", dpi=160)
    plt.close(fig)


def main(folder, cap=10):
    out = Path(folder)
    b = np.load(out / "biomarkers.npz")
    history(out)
    wall_map(b, b["tawss"], out, "tawss.png", "TAWSS (Pa), scale capped at 5 Pa", vmin=0, vmax=5, extend="max")
    wall_map(b, b["osi"], out, "osi.png", "OSI (0 = one direction, 0.5 = fully oscillating)", vmin=0, vmax=0.5, cmap="magma")
    wall_map(b, b["rrt"], out, "rrt.png", "RRT (1/Pa), log scale", norm=LogNorm(0.1, 100), cmap="plasma", extend="both")
    wall_map(b, b["peak_wss"], out, "peak_systole_wss.png", f"WSS at peak systole (Pa), scale capped at {cap:g} Pa",
             vmin=0, vmax=cap, extend="max")
    velocity_plane(b, out)
    print("figures written to", out)


if __name__ == "__main__":
    main(sys.argv[1], *(float(x) for x in sys.argv[2:3]))

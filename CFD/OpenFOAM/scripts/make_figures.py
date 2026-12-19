# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "matplotlib"]
# ///
"""Figures from results.py output, matching the report's appendix where possible.

  uv run --system-certs make_figures.py <results folder>
"""

import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, MUTED = "#1f2328", "#6e7781"
plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
})


def wall_wss(f, out):
    c, wss = f["wall_centres"] * 1000, f["wss"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 6.2), constrained_layout=True)
    for ax, (a, b, title, flip) in zip(axes, [(1, 2, "Seen along x (y–z)", False), (0, 2, "Seen along y (x–z)", False)]):
        order = np.argsort(c[:, 3 - a - b])
        sc = ax.scatter(c[order, a], c[order, b], c=wss[order], s=1.2, cmap="viridis", vmin=0, vmax=5, rasterized=True)
        ax.set_aspect("equal")
        ax.set_xlabel(f"{'xyz'[a]} (mm)")
        ax.set_ylabel(f"{'xyz'[b]} (mm)")
        ax.set_title(title, color=INK, loc="left")
    cb = fig.colorbar(sc, ax=axes, shrink=0.8, extend="max")
    cb.set_label("Wall shear stress (Pa), scale capped at 5 Pa like the report")
    fig.suptitle("Wall shear stress, 4 mm mesh, OpenFOAM", color=INK, x=0.02, ha="left")
    fig.savefig(out / "wss_wall.png", dpi=160)
    plt.close(fig)


def velocity_plane(f, out, x0=0.010, half=0.0015):
    C, U = f["C"], f["U"]
    k = np.abs(C[:, 0] - x0) < half
    speed = np.linalg.norm(U[k], axis=1)
    order = np.argsort(speed)
    fig, ax = plt.subplots(figsize=(6, 6.4), constrained_layout=True)
    sc = ax.scatter(C[k, 1][order] * 1000, C[k, 2][order] * 1000, c=speed[order], s=2.5, cmap="viridis", rasterized=True)
    ax.set_aspect("equal")
    ax.set_xlabel("y (mm)")
    ax.set_ylabel("z (mm)")
    ax.set_title(f"Velocity magnitude, cells within ±{half * 1000:.1f} mm of x = {x0 * 1000:.0f} mm", color=INK, loc="left", fontsize=10)
    fig.colorbar(sc, ax=ax, shrink=0.8).set_label("Velocity (m/s)")
    fig.savefig(out / "velocity_plane_x10mm.png", dpi=160)
    plt.close(fig)


def convergence(out):
    rows = list(csv.DictReader(open(out / "residuals.csv")))
    hist = list(csv.DictReader(open(out / "history.csv")))
    it = np.array([int(r["iteration"]) for r in rows])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True)
    for name, colour in [("p", "#0969da"), ("Ux", "#8250df"), ("Uy", "#cf222e"), ("Uz", "#1a7f37")]:
        ax1.semilogy(it, [float(r[name] or "nan") for r in rows], color=colour, lw=1, label=name)
    ax1.set_xlabel("Iteration")
    ax1.set_title("OpenFOAM initial residuals (not Fluent's scaled residuals)", color=INK, loc="left", fontsize=10)
    ax1.legend(frameon=False, ncol=4)
    h_it = [int(r["iteration"]) for r in hist]
    for key, colour in [("inlet pressure (Pa)", "#0969da"), ("mean WSS (Pa)", "#cf222e")]:
        v = np.array([float(r[key]) for r in hist])
        ax2.plot(h_it, 100 * (v - v[-1]) / v[-1], "o-", color=colour, ms=3, label=key)
    ax2.axhline(0, color=MUTED, lw=0.6)
    ax2.set_xlabel("Iteration")
    ax2.set_ylabel("% from final value")
    ax2.set_title("Did the answers stop changing?", color=INK, loc="left", fontsize=10)
    ax2.legend(frameon=False)
    fig.savefig(out / "convergence.png", dpi=160)
    plt.close(fig)


def main(folder):
    out = Path(folder)
    f = np.load(out / "fields.npz")
    wall_wss(f, out)
    velocity_plane(f, out)
    convergence(out)
    print("figures written to", out)


if __name__ == "__main__":
    main(sys.argv[1])

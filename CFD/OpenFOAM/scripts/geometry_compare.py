# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "pyvista", "pynrrd", "nibabel", "matplotlib"]
# ///
"""How different are the expert and AI shapes?

  uv run --system-certs geometry_compare.py <expert .nrrd> <AI .nii.gz> <geometry folder> <output folder>

Dice overlap of the segmentations in the studied part, surface distances (mean, 95 %, maximum =
Hausdorff) between the simulated walls, volumes, areas, and diameter along the vessel.
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nibabel as nib
import nrrd
import numpy as np
import pyvista as pv
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

INK, MUTED, GRID = "#191919", "#666666", "#e6e8eb"
NAMES = {"expert": ("Expert segmentation", "#257de0"), "ai": ("AI segmentation", "#f47230"),
         "expert_inset1": ("Study model (expert, 1 mm smaller)", "#00b894")}


def centreline(m, n=60):
    """Centre of the vessel from inlet to outlet: shortest path through the middle of the volume."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    h = 1.5
    lo, hi = np.array(m.bounds[::2]) - 3, np.array(m.bounds[1::2]) + 3
    dims = np.ceil((hi - lo) / h).astype(int)
    g = pv.ImageData(dimensions=dims, spacing=(h,) * 3, origin=lo)
    d = -g.compute_implicit_distance(m)["implicit_distance"].reshape(dims, order="F")
    inside = d > 0
    ids = -np.ones(dims, int); ids[inside] = np.arange(inside.sum())
    pts = np.argwhere(inside) * h + lo
    cost = 1 / d[inside] ** 3
    r, c, w = [], [], []
    for off in [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, -1, 0), (1, 0, 1), (1, 0, -1), (0, 1, 1), (0, 1, -1)]:
        sh = np.roll(ids, [-o for o in off], (0, 1, 2))
        ok = (ids >= 0) & (sh >= 0)
        a, b = ids[ok], sh[ok]
        r.append(a); c.append(b); w.append(np.linalg.norm(off) * h * (cost[a] + cost[b]) / 2)
    G = coo_matrix((np.concatenate(w), (np.concatenate(r), np.concatenate(c))), shape=(len(pts),) * 2).tocsr()
    ends = [cKDTree(pts).query(m_c)[1] for m_c in (INLET, OUTLET)]
    _, pred = dijkstra(G, directed=False, indices=ends[0], return_predecessors=True)
    k, path = ends[1], []
    while k != -9999:
        path.append(k); k = pred[k]
    p = ndi.gaussian_filter1d(pts[path[::-1]], 6, axis=0, mode="nearest")
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return t, np.stack([np.interp(t, s, p[:, k]) for k in range(3)], 1)


INLET, OUTLET = np.array([-15.37, 136.49, -674.0]), np.array([5.64, 183.83, -764.0])


def sections(m, t, c):
    tan = np.gradient(c, t, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]
    out = []
    for p, n in zip(c, tan):
        s = m.slice(normal=n, origin=p)
        if s.n_points == 0:
            out.append(np.nan); continue
        s = s.connectivity("closest", closest_point=p)
        q = s.points; e1 = np.cross(n, [1, 0, 0.3]); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
        u, v = (q - p) @ e1, (q - p) @ e2
        ang = np.arctan2(v, u); o = np.argsort(ang); rr = np.hypot(u, v)[o]; aa = ang[o]
        g = np.linspace(-np.pi, np.pi, 361)
        out.append(2 * np.sqrt(np.mean(np.interp(g, aa, rr, period=2 * np.pi) ** 2)))
    return np.array(out)


def main(expert, ai, geo, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); geo = Path(geo)
    e, h = nrrd.read(expert); e = e > 0
    a = np.asarray(nib.load(ai).dataobj) > 0
    k0, k1 = (int(round((z - h["space origin"][2]) / 3)) for z in (-767, -605))
    e, a = e[:, :, k0:k1], a[:, :, k0:k1]
    report = {"Dice overlap of the segmentations, studied height": float(2 * (e & a).sum() / (e.sum() + a.sum()))}
    walls = {n: pv.read(geo / n / "wall.stl") for n in NAMES}
    whole = {n: pv.read(geo / n / "whole.stl") for n in NAMES}
    for n in NAMES:
        report[n] = json.loads((geo / n / "surface.json").read_text())
    for n in ("ai", "expert_inset1"):
        x = walls[n].compute_implicit_distance(whole["expert"])["implicit_distance"]
        y = walls["expert"].compute_implicit_distance(whole[n])["implicit_distance"]
        d = np.r_[np.abs(x), np.abs(y)]
        report[f"{n} compared with expert"] = {
            "mean signed distance (mm, + = larger)": float((x.mean() - y.mean()) / 2), "mean distance (mm)": float(d.mean()),
            "95% Hausdorff distance (mm)": float(max(np.percentile(np.abs(x), 95), np.percentile(np.abs(y), 95))),
            "Hausdorff distance (mm)": float(d.max())}
    t, c = centreline(whole["expert"])
    dia = {n: sections(whole[n], t, c) for n in NAMES}
    mid = slice(3, -3)
    for n in ("ai", "expert_inset1"):
        r = dia[n][mid] / dia["expert"][mid]
        report[f"{n} compared with expert"]["mean diameter difference (%)"] = float(100 * (np.nanmean(r) - 1))
        report[f"{n} compared with expert"]["wall shear stress change expected from diameter^-3 (%)"] = float(100 * (np.nanmean(r ** -3) - 1))
    with open(out / "diameters.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["distance from inlet (mm)", *(f"{n} diameter (mm)" for n in NAMES)])
        w.writerows([[f"{t[i]:.1f}", *(f"{dia[n][i]:.2f}" for n in NAMES)] for i in range(3, len(t) - 3)])
    (out / "geometry.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED})
    fig, ax = plt.subplots(figsize=(9, 4.5), constrained_layout=True)
    for (n, (label, col)), ls in zip(NAMES.items(), ("-", (0, (5, 2)), "-")):
        ax.plot(t[mid], dia[n][mid], color=col, lw=2, ls=ls, label=label)
    ax.set(xlabel="Distance along the aorta from the inlet (mm)", ylabel="Diameter (mm)", ylim=(0, None))
    ax.grid(axis="y", color=GRID); ax.legend(frameon=False)
    fig.savefig(out / "diameters.png", dpi=160)


if __name__ == "__main__":
    main(*sys.argv[1:5])

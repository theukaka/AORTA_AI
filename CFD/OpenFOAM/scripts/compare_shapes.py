# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "matplotlib"]
# ///
"""Effect of the shape on the biomarkers: expert and AI segmentations, same waveform and method.

  uv run --system-certs compare_shapes.py <expert results> <AI results> <study results> <output folder>

Regional values come from each summary.json.  For the point-by-point comparison every expert wall
face is paired with the nearest wall face of the other shape (pairs further apart than 4 mm, e.g.
at removed branch stubs, are left out).
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.spatial import cKDTree

MUTED = "#666666"


def main(fe, fa, fs, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    runs = {"expert": Path(fe), "AI": Path(fa), "study model": Path(fs)}
    S = {n: json.loads((f / "summary.json").read_text()) for n, f in runs.items()}
    B = {n: np.load(f / "biomarkers.npz") for n, f in runs.items()}
    rows = []
    for reg in S["expert"]["biomarkers"]:
        for label, get in (("mean TAWSS (Pa)", lambda b: b["TAWSS (Pa)"]["mean"]), ("mean OSI", lambda b: b["OSI"]["mean"]),
                           ("area with TAWSS < 0.4 Pa (%)", lambda b: b["area with TAWSS < 0.4 Pa (%)"]),
                           ("area with OSI > 0.2 (%)", lambda b: b["area with OSI > 0.2 (%)"])):
            rows.append([f"{reg}: {label}", *(get(S[n]["biomarkers"][reg]) for n in runs)])
    for k in ("max inlet pressure (Pa)", "peak area-mean WSS (Pa)", "max WSS anywhere (Pa)"):
        rows.append([k, *(S[n]["last cycle"][k] for n in runs)])
    with open(out / "shape_comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["quantity (3rd heartbeat)", *runs, "AI vs expert (%)", "study model vs expert (%)"])
        for r in rows:
            pct = [f"{100 * (v / r[1] - 1):.1f}" if r[1] else "" for v in r[2:]]
            w.writerow([r[0], *(f"{v:.4g}" for v in r[1:]), *pct])
    e = B["expert"]; area = e["area"]; rep = {}
    for n in ("AI", "study model"):
        d, i = cKDTree(B[n]["wall_centres"]).query(e["wall_centres"])
        ok = d < 0.004; w = area * ok; r = {"wall used (%)": float(100 * w.sum() / area.sum())}
        for k in ("tawss", "osi"):
            x, y = e[k], B[n][k][i]
            mx, my = (w * x).sum() / w.sum(), (w * y).sum() / w.sum()
            r[k.upper()] = {"mean |difference|": float((w * abs(y - x)).sum() / w.sum()),
                            "mean |difference|, % of expert mean": float(100 * (w * abs(y - x)).sum() / (w * x).sum()),
                            "correlation": float((w * (x - mx) * (y - my)).sum() / np.sqrt((w * (x - mx) ** 2).sum() * (w * (y - my) ** 2).sum()))}
        a, b = e["osi"] > 0.2, B[n]["osi"][i] > 0.2
        r["overlap (Dice) of the areas with OSI > 0.2"] = float(2 * (w * (a & b)).sum() / ((w * a).sum() + (w * b).sum()))
        rep[f"{n} against expert, point by point"] = r
    (out / "shape_pointwise.json").write_text(json.dumps(rep, indent=1))
    print((out / "shape_comparison.csv").read_text(encoding="utf-8")); print(json.dumps(rep, indent=1))

    fig, axes = plt.subplots(2, 3, figsize=(11, 10.5), constrained_layout=True)
    for j, n in enumerate(runs):
        c = B[n]["wall_centres"] * 1000; o = np.argsort(c[:, 0])
        for i, (k, top, cm, lab) in enumerate((("tawss", 5, "viridis", "TAWSS (Pa)"), ("osi", 0.5, "magma", "OSI"))):
            ax = axes[i, j]
            sc = ax.scatter(c[o, 1], c[o, 2], c=B[n][k][o], s=1.2, cmap=cm, vmin=0, vmax=top, rasterized=True)
            ax.set_aspect("equal"); ax.axis("off")
            b = S[n]["biomarkers"]["whole wall"]
            m = b["TAWSS (Pa)"]["mean"] if i == 0 else b["OSI"]["mean"]
            head = {"expert": "Expert segmentation", "AI": "AI segmentation", "study model": "Study model (1 mm smaller)"}[n]
            ax.set_title(f"{head}\nmean {lab.split(' ')[0]} {m:.2f}" + (" Pa" if i == 0 else ""), fontsize=11, color="#191919")
            if j == 2:
                fig.colorbar(sc, ax=axes[i], shrink=0.7, extend="max" if i == 0 else "neither").set_label(lab)
    fig.savefig(out / "shape_maps.png", dpi=150)


if __name__ == "__main__":
    main(*sys.argv[1:5])

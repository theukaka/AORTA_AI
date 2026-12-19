# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "matplotlib"]
# ///
"""Compare the last heartbeat of two pulsatile runs on the same mesh.

  uv run --system-certs compare_pulse.py <results A> <label A> <results B> <label B> <output folder>

A is the reference: every percentage is (B - A) / A.  Writes
  comparison.csv    summary numbers of both runs
  comparison.json   the same, plus face-by-face differences (area weighted)
  comparison.png    inlet flow, inlet pressure and mean WSS of both runs over the heartbeat
"""

import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, MUTED, GRID = "#1f2328", "#6e7781", "#e6e8eb"
COLOURS = ("#257de0", "#f47230")
START, PERIOD = 1.6, 0.8
plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
})


def load(folder):
    folder = Path(folder)
    rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(folder / "history.csv"))]
    rows = [r for r in rows if r["time (s)"] > START + 1e-9]
    hist = {k: np.array([r[k] for r in rows]) for k in rows[0]}
    return hist, json.loads((folder / "summary.json").read_text()), np.load(folder / "biomarkers.npz")


def numbers(s):
    out = dict(s["last cycle"])
    out.pop("largest inflow-outflow mismatch (mL/s)", None)
    for region, b in s["biomarkers"].items():
        out[f"{region}: mean TAWSS (Pa)"] = b["TAWSS (Pa)"]["mean"]
        out[f"{region}: mean OSI"] = b["OSI"]["mean"]
        out[f"{region}: area with TAWSS < 0.4 Pa (%)"] = b["area with TAWSS < 0.4 Pa (%)"]
        out[f"{region}: area with OSI > 0.2 (%)"] = b["area with OSI > 0.2 (%)"]
    return out


def faces(a, b, key, w):
    """Area-weighted difference, face by face."""
    x, y = a[key], b[key]
    d = np.abs(y - x)
    o = np.argsort(d)
    cum = np.cumsum(w[o]) / w.sum()
    mx, my = (w * x).sum() / w.sum(), (w * y).sum() / w.sum()
    cov = (w * (x - mx) * (y - my)).sum()
    return {"mean |difference|": float((w * d).sum() / w.sum()),
            "mean |difference|, % of reference mean": float(100 * (w * d).sum() / (w * x).sum()),
            "95% of the wall differs by less than": float(d[o][np.searchsorted(cum, 0.95)]),
            "correlation": float(cov / np.sqrt((w * (x - mx) ** 2).sum() * (w * (y - my) ** 2).sum()))}


def main(fa, la, fb, lb, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (ha, sa, ba), (hb, sb, bb) = load(fa), load(fb)
    assert np.allclose(ba["wall_centres"], bb["wall_centres"]), "the two runs use different wall meshes"
    na, nb = numbers(sa), numbers(sb)
    with open(out / "comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["quantity (last heartbeat)", la, lb, "change", "change (%)"])
        for k in na:
            if k in nb:
                pct = f"{100 * (nb[k] - na[k]) / abs(na[k]):.2f}" if na[k] else ""
                w.writerow([k, f"{na[k]:.5g}", f"{nb[k]:.5g}", f"{nb[k] - na[k]:.4g}", pct])
    area = ba["area"]
    report = {"reference A": la, "B": lb, "A": na, "B values": nb,
              "face by face": {k: faces(ba, bb, k.lower(), area) for k in ("TAWSS", "OSI")}}
    for limit, key, test in ((0.4, "tawss", np.less), (0.2, "osi", np.greater)):
        ma, mb = test(ba[key], limit), test(bb[key], limit)
        report["face by face"][f"wall on the other side of the {key.upper()} {limit} limit (%)"] = \
            float(100 * area[ma != mb].sum() / area.sum())
    same_t = len(ha["time (s)"]) == len(hb["time (s)"]) and np.allclose(ha["time (s)"], hb["time (s)"])
    # only meaningful when both runs use the same waveform
    if same_t and np.allclose(ha["inlet flow (mL/s)"], hb["inlet flow (mL/s)"], atol=1):
        report["over the heartbeat"] = {
            k: {"largest difference": float(np.abs(hb[k] - ha[k]).max()),
                "largest difference, % of A's peak": float(100 * np.abs(hb[k] - ha[k]).max() / np.abs(ha[k]).max())}
            for k in ("inlet flow (mL/s)", "inlet pressure (Pa)", "mean WSS (Pa)", "max WSS (Pa)")}
    (out / "comparison.json").write_text(json.dumps(report, indent=1), encoding="utf-8")

    fig, axes = plt.subplots(3, 1, figsize=(9, 8), sharex=True, constrained_layout=True)
    for ax, key in zip(axes, ("inlet flow (mL/s)", "inlet pressure (Pa)", "mean WSS (Pa)")):
        ax.axhline(0, color=MUTED, lw=0.7)
        ax.plot(ha["time (s)"] - START, ha[key], color=COLOURS[0], lw=2, label=la)
        ax.plot(hb["time (s)"] - START, hb[key], color=COLOURS[1], lw=2, ls=(0, (4, 2)), label=lb)
        ax.set_ylabel(key[0].upper() + key[1:])
        ax.grid(axis="y", color=GRID, lw=0.7)
        ax.set_axisbelow(True)
    axes[0].legend(frameon=False, loc="upper right")
    axes[-1].set_xlabel("Time in the 3rd heartbeat (s)")
    axes[-1].set_xlim(0, PERIOD)
    fig.savefig(out / "comparison.png", dpi=160)
    print((out / "comparison.csv").read_text(encoding="utf-8"))
    print(json.dumps({k: report[k] for k in ("face by face", "over the heartbeat") if k in report}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:6])

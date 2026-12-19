"""Results of the pulsatile run: history, periodicity, TAWSS, OSI, RRT.

  python3 pulse_results.py <case folder> <output folder> [ParaView view folder]

Uses the WSS estimate of results.py (mu * tangential near-wall velocity / wall
distance), as a vector, at every saved time.  Over the last cardiac cycle
(saved every 0.01 s):
  TAWSS = time average of |tau|
  OSI   = 0.5 * (1 - |time average of tau| / TAWSS)      (0 = one direction, 0.5 = fully oscillating)
  RRT   = 1 / ((1 - 2 OSI) * TAWSS)                       (relative residence time, 1/Pa)
Periodicity compares inlet pressure and mean WSS at the same phase of each cycle.
With a view folder, also writes a ParaView case of the last cycle (every 0.02 s)
with U, p_Pa, WSS, and TAWSS / OSI / RRT at every time.
"""

import csv
import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import results as R  # noqa: E402
from waveform import WAVES  # noqa: E402

RHO, MU = R.RHO, R.MU
PERIOD, N_CYCLES = 0.8, 3


def wall_tau(case, t, mesh, geo):
    points, offsets, nodes, owner, neighbour, patches = mesh
    Sf, Cf, V, C = geo
    U, _ = R.read_field(Path(case, t, "U"), 3, patches)
    p, _ = R.read_field(Path(case, t, "p"), 1, patches)
    _, phib = R.read_field(Path(case, t, "phi"), 1, patches)
    s, n = patches["wall"]
    fw = np.arange(s, s + n)
    aw = np.linalg.norm(Sf[fw], axis=1)
    nrm = Sf[fw] / aw[:, None]
    P = owner[fw]
    d = ((Cf[fw] - C[P]) * nrm).sum(1)
    Ut = U[P] - (U[P] * nrm).sum(1)[:, None] * nrm
    tau = MU * Ut / d[:, None]
    s, n = patches["inlet"]
    fi = np.arange(s, s + n)
    ai = np.linalg.norm(Sf[fi], axis=1)
    wss = np.linalg.norm(tau, axis=1)
    q = {
        "time (s)": float(t),
        # a patch with zero flux everywhere is written as "uniform 0", not a list
        "inlet flow (mL/s)": -1e6 * phib["inlet"].sum() if "inlet" in phib else 0.0,
        "outlet flow (mL/s)": 1e6 * phib["outlet"].sum() if "outlet" in phib else 0.0,
        "inlet pressure (Pa)": RHO * (p[owner[fi]] * ai).sum() / ai.sum(),
        "mean WSS (Pa)": (wss * aw).sum() / aw.sum(),
        "max WSS (Pa)": wss.max(),
    }
    return q, tau, U, RHO * p


def scalar_field(name, tdir, wall_values=None, internal=None, outlet_zero=False):
    def lst(a):
        return f"nonuniform List<scalar>\n{len(a)}\n(\n" + "\n".join(f"{x:.7g}" for x in a) + "\n)"
    head = ("FoamFile\n{\n    version 2.0;\n    format ascii;\n    class volScalarField;\n"
            f"    location \"{tdir.name}\";\n    object {name};\n}}\n\n")
    body = "dimensions [0 0 0 0 0 0 0];\n\n"
    body += f"internalField {lst(internal) if internal is not None else 'uniform 0'};\n\nboundaryField\n{{\n"
    if wall_values is not None:
        body += f"    wall {{ type calculated; value {lst(wall_values)}; }}\n"
        body += "    inlet { type calculated; value uniform 0; }\n    outlet { type calculated; value uniform 0; }\n}\n"
    else:
        body += "    wall { type zeroGradient; }\n    inlet { type zeroGradient; }\n"
        body += "    outlet { type fixedValue; value uniform 0; }\n}\n" if outlet_zero else "    outlet { type zeroGradient; }\n}\n"
    (tdir / name).write_text(head + body)


def area_stats(v, a):
    o = np.argsort(v)
    cum = np.cumsum(a[o]) / a.sum()
    pct = lambda q: float(v[o][np.searchsorted(cum, q)])  # noqa: E731
    return {"mean": float((v * a).sum() / a.sum()), "p5": pct(0.05), "median": pct(0.5), "p95": pct(0.95)}


def main(case, out, view=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    mesh = R.read_mesh(case)
    geo = R.geometry(*mesh[:5])
    Sf, Cf, V, C = geo
    patches = mesh[5]
    times = sorted((d.name for d in Path(case).iterdir()
                    if re.fullmatch(r"\d+(\.\d+)?", d.name) and float(d.name) > 0), key=float)
    start3 = PERIOD * (N_CYCLES - 1)
    history, taus, last_times = [], [], []
    wave = Path(case, "waveform").read_text().strip() if Path(case, "waveform").exists() else "half-sine"
    peak_t = start3 + WAVES[wave][1]
    dt = float(re.search(r"^deltaT\s+([\d.e-]+);", Path(case, "system", "controlDict").read_text(), re.M)[1])
    peak = None
    for t in times:
        q, tau, U, p = wall_tau(case, t, mesh, geo)
        history.append(q)
        if float(t) > start3 + 1e-9:
            taus.append(tau)
            last_times.append(float(t))
        if abs(float(t) - peak_t) < 1e-6:
            peak = {"wss": np.linalg.norm(tau, axis=1), "U": U, "p": p}
        print(t, {k: round(v, 4) for k, v in q.items()}, flush=True)
    with open(out / "history.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(history[0]))
        w.writeheader()
        w.writerows(history)

    # periodicity: same phase in each cycle
    by_t = {round(h["time (s)"], 4): h for h in history}
    rows = []
    for k in range(1, 17):
        ph = round(0.05 * k, 4)
        if any(round(ph + c * PERIOD, 4) not in by_t for c in range(N_CYCLES)):
            continue
        row = {"phase (s)": ph}
        for c in range(N_CYCLES):
            h = by_t.get(round(ph + c * PERIOD, 4))
            for key in ("inlet pressure (Pa)", "mean WSS (Pa)"):
                row[f"cycle {c + 1} {key}"] = h[key] if h else float("nan")
        rows.append(row)
    with open(out / "periodicity.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    period_check = {}
    for key in ("inlet pressure (Pa)", "mean WSS (Pa)"):
        a, b = N_CYCLES - 1, N_CYCLES
        ca = np.array([r[f"cycle {a} {key}"] for r in rows])
        cb = np.array([r[f"cycle {b} {key}"] for r in rows])
        period_check[key] = {f"max change cycle {a} -> {b}, % of cycle-{b} peak":
                             float(100 * np.nanmax(np.abs(cb - ca)) / np.nanmax(np.abs(cb)))}

    # biomarkers over the last cycle
    tau = np.stack(taus)                      # (n times, n faces, 3)
    mag = np.linalg.norm(tau, axis=2)
    tawss = mag.mean(0)
    osi = 0.5 * (1 - np.linalg.norm(tau.mean(0), axis=1) / np.maximum(tawss, 1e-12))
    osi = np.clip(osi, 0, 0.5)
    rrt = 1 / np.maximum((1 - 2 * osi) * tawss, 1e-6)
    s, n = patches["wall"]
    fw = np.arange(s, s + n)
    aw = np.linalg.norm(Sf[fw], axis=1)

    # regions: thirds of the vessel along the inlet -> outlet direction
    cen = {}
    for name in ("inlet", "outlet"):
        s2, n2 = patches[name]
        f2 = np.arange(s2, s2 + n2)
        a2 = np.linalg.norm(Sf[f2], axis=1)
        cen[name] = (Cf[f2] * a2[:, None]).sum(0) / a2.sum()
    axis = cen["outlet"] - cen["inlet"]
    frac = ((Cf[fw] - cen["inlet"]) @ axis) / (axis @ axis)
    regions = {"whole wall": np.ones(len(fw), bool),
               "inlet third": frac < 1 / 3, "middle third": (frac >= 1 / 3) & (frac < 2 / 3), "outlet third": frac >= 2 / 3}
    stats = {}
    for name, m in regions.items():
        stats[name] = {
            "wall area (cm2)": float(aw[m].sum() * 1e4),
            "TAWSS (Pa)": area_stats(tawss[m], aw[m]),
            "OSI": area_stats(osi[m], aw[m]),
            "area with TAWSS < 0.4 Pa (%)": float(100 * aw[m][tawss[m] < 0.4].sum() / aw[m].sum()),
            "area with OSI > 0.2 (%)": float(100 * aw[m][osi[m] > 0.2].sum() / aw[m].sum()),
        }
    hist3 = [h for h in history if h["time (s)"] > start3 + 1e-9]
    summary = {
        "waveform": f"{wave}: {WAVES[wave][2]}; period 0.8 s (75 bpm), mean 83.3 mL/s (5 L/min)",
        "time step (s)": dt,
        "cycles simulated": N_CYCLES,
        "period (s)": PERIOD,
        "samples in last cycle": len(last_times),
        "periodicity": period_check,
        "last cycle": {
            "peak inlet flow (mL/s)": max(h["inlet flow (mL/s)"] for h in hist3),
            "mean inlet flow (mL/s)": float(np.mean([h["inlet flow (mL/s)"] for h in hist3])),
            "min inlet flow (mL/s)": min(h["inlet flow (mL/s)"] for h in hist3),
            "largest inflow-outflow mismatch (mL/s)": max(abs(h["inlet flow (mL/s)"] - h["outlet flow (mL/s)"]) for h in hist3),
            "max inlet pressure (Pa)": max(h["inlet pressure (Pa)"] for h in hist3),
            "min inlet pressure (Pa)": min(h["inlet pressure (Pa)"] for h in hist3),
            "peak area-mean WSS (Pa)": max(h["mean WSS (Pa)"] for h in hist3),
            "max WSS anywhere (Pa)": max(h["max WSS (Pa)"] for h in hist3),
        },
        "biomarkers": stats,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    np.savez_compressed(out / "biomarkers.npz", wall_centres=Cf[fw], area=aw, tawss=tawss, osi=osi, rrt=rrt,
                        frac=frac, peak_wss=peak["wss"] if peak else np.zeros(len(fw)),
                        peak_U=peak["U"] if peak else np.zeros((len(V), 3)), C=C)
    print(json.dumps(summary, indent=1))

    if view:
        view = Path(view)
        shutil.rmtree(view, ignore_errors=True)
        (view / "constant").mkdir(parents=True)
        shutil.copytree(Path(case, "constant", "polyMesh"), view / "constant" / "polyMesh")
        shutil.copytree(Path(case, "system"), view / "system")
        (view / "pulse.foam").write_text("")
        for t in times:
            ft = float(t)
            if ft <= start3 + 1e-9 or round((ft - start3) / 0.02, 6) % 1:
                continue
            tdir = view / t
            tdir.mkdir()
            shutil.copy(Path(case, t, "U"), tdir / "U")
            q, tau_t, U, p = wall_tau(case, t, mesh, geo)
            scalar_field("p_Pa", tdir, internal=p, outlet_zero=True)
            scalar_field("WSS", tdir, wall_values=np.linalg.norm(tau_t, axis=1))
            scalar_field("TAWSS", tdir, wall_values=tawss)
            scalar_field("OSI", tdir, wall_values=osi)
            scalar_field("RRT", tdir, wall_values=rrt)
        print("ParaView case written to", view)


if __name__ == "__main__":
    main(*sys.argv[1:4])

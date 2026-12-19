"""Compute the report's quantities from a finished OpenFOAM case.

  python3 results.py <case folder> <output folder>

For every saved iteration: inlet and outlet mass flow, inlet pressure (area-weighted,
outlet is 0 Pa), and wall shear stress (mean, max, min). WSS at a wall face is
mu * |U_t| / d, with U_t the velocity of the next-to-wall cell tangential to the wall
and d its normal distance to the wall: the same near-wall estimate Fluent uses for
laminar flow. A momentum balance over the whole domain checks the result.
Writes summary.json, history.csv and fields.npz (for make_figures.py).
"""

import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

RHO, MU, U_IN = 1060.0, 0.0035, 0.2
REPORT = {
    "inlet mass flow (kg/s)": 0.204701,
    "inlet pressure (Pa)": 397.244,
    "mean WSS (Pa)": 2.146770,
    "max WSS (Pa)": 31.69690,
    "min WSS (Pa)": 0.000707,
}


def read_list(raw, pos, dtype, width):
    """Binary OpenFOAM list starting at raw[pos]: 'N\\n(' bytes ')'."""
    m = re.compile(rb"(?:\s|//[^\n]*\n)*(\d+)\s*\(").match(raw, pos)
    n = int(m.group(1))
    start = m.end()
    size = np.dtype(dtype).itemsize * width * n
    a = np.frombuffer(raw, dtype, n * width, start)
    return (a.reshape(n, width) if width > 1 else a), start + size + 1


def read_mesh(case):
    d = Path(case) / "constant" / "polyMesh"

    def body(name, dtype, width):
        raw = (d / name).read_bytes()
        pos = raw.index(b"}", raw.index(b"FoamFile")) + 1
        return raw, pos

    raw, pos = body("points", "<f8", 3)
    points, _ = read_list(raw, pos, "<f8", 3)
    raw, pos = body("faces", "<i4", 1)
    offsets, pos = read_list(raw, pos, "<i4", 1)
    nodes, _ = read_list(raw, pos, "<i4", 1)
    raw, pos = body("owner", "<i4", 1)
    owner, _ = read_list(raw, pos, "<i4", 1)
    raw, pos = body("neighbour", "<i4", 1)
    neighbour, _ = read_list(raw, pos, "<i4", 1)
    text = (d / "boundary").read_text()
    patches = {
        m.group(1): (int(m.group(3)), int(m.group(2)))
        for m in re.finditer(r"(\w+)\s*\{[^}]*?nFaces\s+(\d+);\s*startFace\s+(\d+);", text)
    }
    return points, offsets.astype(np.int64), nodes.astype(np.int64), owner.astype(np.int64), neighbour.astype(np.int64), patches


def geometry(points, offsets, nodes, owner, neighbour):
    size = np.diff(offsets)
    start = offsets[:-1]
    face = np.repeat(np.arange(len(size)), size)
    nxt = np.arange(len(nodes)) + 1
    nxt[start + size - 1] = start
    guess = np.add.reduceat(points[nodes], start) / size[:, None]
    tri = 0.5 * np.cross(points[nodes] - guess[face], points[nodes[nxt]] - guess[face])
    tri_area = np.linalg.norm(tri, axis=1)
    tri_mid = (points[nodes] + points[nodes[nxt]] + guess[face]) / 3
    Sf = np.add.reduceat(tri, start)
    area = np.add.reduceat(tri_area, start)
    Cf = np.add.reduceat(tri_mid * tri_area[:, None], start) / area[:, None]

    n_cells = owner.max() + 1
    n_int = len(neighbour)
    cells = np.r_[owner, neighbour]
    faces = np.r_[np.arange(len(owner)), np.arange(n_int)]
    count = np.bincount(cells, minlength=n_cells)
    approx = np.stack([np.bincount(cells, Cf[faces, k], n_cells) for k in range(3)], 1) / count[:, None]
    sign = np.r_[np.ones(len(owner)), -np.ones(n_int)]
    pyr = sign * (Sf[faces] * (Cf[faces] - approx[cells])).sum(1) / 3
    pyr_mid = 0.75 * Cf[faces] + 0.25 * approx[cells]
    V = np.bincount(cells, pyr, n_cells)
    C = np.stack([np.bincount(cells, pyr * pyr_mid[:, k], n_cells) for k in range(3)], 1) / V[:, None]
    return Sf, Cf, V, C


def read_field(path, width, patches):
    raw = Path(path).read_bytes()
    i = raw.index(b"internalField")
    if raw[i:].split(None, 2)[1] == b"uniform":
        internal = None
    else:
        internal, _ = read_list(raw, raw.index(b">", i) + 1, "<f8", width)
    boundary = {}
    for name in patches:
        m = re.compile(rb"\n\s*" + name.encode() + rb"\s*\{").search(raw, i)
        j = raw.find(b"value", m.end())
        k = raw.find(b"}", m.end())
        if 0 < j < k and raw[j:].split(None, 2)[1] == b"nonuniform":
            boundary[name], _ = read_list(raw, raw.index(b">", j) + 1, "<f8", width)
    return internal, boundary


def quantities(case, time, mesh, geo):
    points, offsets, nodes, owner, neighbour, patches = mesh
    Sf, Cf, V, C = geo
    U, _ = read_field(Path(case, time, "U"), 3, patches)
    p, pb = read_field(Path(case, time, "p"), 1, patches)
    _, phib = read_field(Path(case, time, "phi"), 1, patches)

    def faces(name):
        s, n = patches[name]
        return np.arange(s, s + n)

    out = {}
    out["inlet mass flow (kg/s)"] = -RHO * phib["inlet"].sum()
    out["outlet mass flow (kg/s)"] = RHO * phib["outlet"].sum()
    fi = faces("inlet")
    a = np.linalg.norm(Sf[fi], axis=1)
    p_in = pb.get("inlet", p[owner[fi]])
    out["inlet pressure (Pa)"] = RHO * (p_in * a).sum() / a.sum()

    fw = faces("wall")
    aw = np.linalg.norm(Sf[fw], axis=1)
    n = Sf[fw] / aw[:, None]
    P = owner[fw]
    d = ((Cf[fw] - C[P]) * n).sum(1)
    Ut = U[P] - (U[P] * n).sum(1)[:, None] * n
    tau = MU * Ut / d[:, None]
    wss = np.linalg.norm(tau, axis=1)
    out["mean WSS (Pa)"] = (wss * aw).sum() / aw.sum()
    out["max WSS (Pa)"] = wss.max()
    out["min WSS (Pa)"] = wss.min()

    # Steady momentum balance on the fluid (Sf points out of the domain):
    #   net momentum outflow = -(pressure force on boundary) - (wall shear force),
    # where tau is the stress the fluid exerts on the wall (so -tau acts on the fluid).
    fo = faces("outlet")
    u_inlet = -U_IN * Sf[fi] / a[:, None]
    outflow = RHO * ((phib["inlet"][:, None] * u_inlet).sum(0) + (phib["outlet"][:, None] * U[owner[fo]]).sum(0))
    pressure = RHO * ((p_in[:, None] * Sf[fi]).sum(0) + (p[P][:, None] * Sf[fw]).sum(0))
    shear = (tau * aw[:, None]).sum(0)
    residual = outflow + pressure + shear
    out["momentum balance error (% of wall shear force)"] = 100 * np.linalg.norm(residual) / np.linalg.norm(shear)
    extra = {"wss": wss, "wall_centres": Cf[fw], "U": U, "p": RHO * p, "C": C}
    return out, extra


def residual_history(log):
    rows, it = [], None
    for line in Path(log).read_text(errors="replace").splitlines():
        m = re.match(r"^Time = (\d+)$", line)
        if m:
            it = int(m.group(1))
            rows.append({"iteration": it})
        m = re.search(r"Solving for (Ux|Uy|Uz|p), Initial residual = ([\d.eE+-]+)", line)
        if m and rows and m.group(1) not in rows[-1]:
            rows[-1][m.group(1)] = float(m.group(2))
    return rows


def main(case, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    mesh = read_mesh(case)
    geo = geometry(*mesh[:5])
    times = sorted((t.name for t in Path(case).iterdir() if re.fullmatch(r"\d+", t.name) and t.name != "0"), key=int)
    history = []
    for t in times:
        q, extra = quantities(case, t, mesh, geo)
        history.append({"iteration": int(t), **q})
        print(t, {k: round(v, 6) for k, v in q.items()})
    final = history[-1]
    with open(out / "history.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(final))
        w.writeheader()
        w.writerows(history)
    res = residual_history(Path(case, "log.simpleFoam"))
    with open(out / "residuals.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["iteration", "Ux", "Uy", "Uz", "p"])
        w.writeheader()
        w.writerows(res)
    log = Path(case, "log.simpleFoam").read_text(errors="replace")
    converged = re.search(r"SIMPLE solution converged in (\d+) iterations", log)
    summary = {
        "final iteration": final["iteration"],
        "converged (OpenFOAM criteria p<1e-6, U<1e-7)": bool(converged),
        "results": final,
        "report": REPORT,
        "difference vs report (%)": {k: 100 * (final[k] - v) / v for k, v in REPORT.items()},
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    np.savez_compressed(out / "fields.npz", **extra)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])

# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "h5py", "hdf5plugin"]
# ///
"""Convert the Fluent mesh (.msh.h5) to OpenFOAM's polyMesh format, cell for cell.

  uv run --system-certs convert_mesh.py <mesh.msh.h5> <case folder>
"""

import sys
from pathlib import Path

import h5py
import hdf5plugin  # noqa: F401  (registers the compression filters Fluent uses)
import numpy as np

PATCH_TYPE = {"wall": "wall", "inlet": "patch", "outlet": "patch"}


def read(path):
    with h5py.File(path) as f:
        m = f["meshes/1"]
        coords = m["nodes/coords"]
        points = np.concatenate([coords[k][:] for k in sorted(coords, key=int)])
        n_cells = int(m.attrs["cellCount"][0])
        topo = m["faces/zoneTopology"]
        names = topo["name"][0].decode().split(";")
        first, last = topo["minId"][:].astype(int), topo["maxId"][:].astype(int)
        sections = sorted(m["faces/c0"], key=int)
        size = np.concatenate([m[f"faces/nodes/{s}/nnodes"][:] for s in sections]).astype(np.int64)
        nodes = np.concatenate([m[f"faces/nodes/{s}/nodes"][:] for s in sections]).astype(np.int64) - 1
        c0 = np.concatenate([m[f"faces/c0/{s}"][:] for s in sections]).astype(np.int64) - 1
        c1 = np.concatenate([m[f"faces/c1/{s}"][:] for s in sections]).astype(np.int64) - 1
    zones = {n: (a - 1, b) for n, a, b in zip(names, first, last)}
    return points, n_cells, zones, size, nodes, c0, c1


def geometry(points, start, size, nodes):
    """Area vector and centre of every polygon."""
    face = np.repeat(np.arange(len(size)), size)
    following = np.arange(len(nodes)) + 1
    following[start + size - 1] = start
    mid = np.add.reduceat(points[nodes], start) / size[:, None]
    tri = 0.5 * np.cross(points[nodes] - mid[face], points[nodes[following]] - mid[face])
    return np.add.reduceat(tri, start), mid


def header(cls, obj, note=""):
    note = f'    note        "{note}";\n' if note else ""
    return (
        "FoamFile\n{\n    version     2.0;\n    format      binary;\n"
        f'    arch        "LSB;label=32;scalar=64";\n{note}'
        f"    class       {cls};\n    location    \"constant/polyMesh\";\n    object      {obj};\n}}\n\n"
    ).encode()


def blob(a):
    return f"{len(a)}\n(".encode() + a.tobytes() + b")\n"


def main(mesh, case):
    points, n_cells, zones, size, nodes, c0, c1 = read(mesh)
    start = np.r_[0, np.cumsum(size)[:-1]]
    area, mid = geometry(points, start, size, nodes)

    # Which way do Fluent's face normals point? The sign of the total volume tells us.
    boundary = (c0 < 0) | (c1 < 0)
    out = np.where(c1 < 0, 1, -1)[boundary]
    total = (out * (area[boundary] * mid[boundary]).sum(1)).sum() / 3
    points_out_of_c0 = total > 0

    # OpenFOAM: the normal leaves the owner, and the owner is the lower cell number.
    owner = np.where(boundary, np.maximum(c0, c1), np.minimum(c0, c1))
    neighbour = np.maximum(c0, c1)
    leaves_owner = (owner == c0) if points_out_of_c0 else (owner == c1)

    interior = np.flatnonzero(~boundary)
    interior = interior[np.lexsort((neighbour[interior], owner[interior]))]
    patches, order = [], [interior]
    position = len(interior)
    for name, (a, b) in zones.items():
        if name.startswith("interior"):
            assert not boundary[a:b].any()
            continue
        assert boundary[a:b].all()
        patches.append((name, b - a, position))
        order.append(np.arange(a, b))
        position += b - a
    order = np.concatenate(order)
    assert len(order) == len(size)

    new_size = size[order]
    new_start = np.r_[0, np.cumsum(new_size)]
    step = np.arange(new_start[-1]) - np.repeat(new_start[:-1], new_size)
    flip = np.repeat(~leaves_owner[order], new_size)
    step = np.where(flip, np.repeat(new_size, new_size) - 1 - step, step)
    new_nodes = nodes[np.repeat(start[order], new_size) + step]

    folder = Path(case) / "constant" / "polyMesh"
    folder.mkdir(parents=True, exist_ok=True)
    note = f"nPoints:{len(points)}  nCells:{n_cells}  nFaces:{len(order)}  nInternalFaces:{len(interior)}"
    i32 = np.int32
    (folder / "points").write_bytes(header("vectorField", "points") + blob(points.astype("<f8")))
    (folder / "faces").write_bytes(
        header("faceCompactList", "faces") + blob(new_start.astype(i32)) + blob(new_nodes.astype(i32))
    )
    (folder / "owner").write_bytes(header("labelList", "owner", note) + blob(owner[order].astype(i32)))
    (folder / "neighbour").write_bytes(
        header("labelList", "neighbour", note) + blob(neighbour[interior].astype(i32))
    )
    text = header("polyBoundaryMesh", "boundary").decode().replace("binary", "ascii")
    text += f"{len(patches)}\n(\n"
    for name, count, begin in patches:
        text += (
            f"    {name}\n    {{\n        type        {PATCH_TYPE[name]};\n"
            f"        nFaces      {count};\n        startFace   {begin};\n    }}\n"
        )
    (folder / "boundary").write_text(text + ")\n", newline="\n")
    print(note, "patches", patches, f"volume {abs(total) * 1e6:.3f} mL")


if __name__ == "__main__":
    main(*sys.argv[1:3])

# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "scikit-image", "pyvista", "pynrrd", "nibabel"]
# ///
"""Aorta segmentation -> smooth closed surface, cut at the inlet and outlet planes of the study.

  uv run --system-certs make_surface.py <segmentation .nrrd/.nii.gz> <output folder> [inset mm = 0]

The same steps are used for every segmentation, so differences between surfaces come from
the segmentations only:
  largest connected region -> signed distance -> 0.5 mm grid -> Gaussian 1 mm ->
  branches of the arch removed (ball of 8 mm radius) -> surface at distance -inset -> light Taubin smoothing -> cut -> flat caps.
Writes wall.stl, inlet.stl, outlet.stl (mm, scan coordinates, left-posterior-superior).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
import warnings
from scipy import ndimage as ndi
from skimage.measure import marching_cubes

warnings.filterwarnings("ignore", module="pyvista|__main__")

# planes of the 4 mm Fluent mesh: centre (mm) and outward normal
NORMAL = np.array([-0.0415, -0.0999, -0.99413])
NORMAL /= np.linalg.norm(NORMAL)
PLANES = {"inlet": np.array([-15.3704, 136.4924, -677.0404]), "outlet": np.array([5.6400, 183.8295, -766.7753])}
REACH = 32.0                    # mm, each plane only cuts the vessel this close to its centre
STEP, SIGMA = 0.5, 1.0
OPEN, TOLERANCE = 8.0, 0.5         # mm, ball radius for removing branches; leaves details smaller than this


def load(path):
    """mask, voxel spacing, origin in LPS."""
    if str(path).endswith(".nrrd"):
        import nrrd
        d, h = nrrd.read(str(path))
        return d > 0, np.diag(h["space directions"]), np.array(h["space origin"], float)
    import nibabel as nib
    im = nib.load(str(path))
    a = np.diag([-1, -1, 1, 1]) @ im.affine
    assert np.allclose(a[:3, :3], np.diag(np.diag(a[:3, :3]))) and (np.diag(a) > 0).all(), a
    return np.asarray(im.dataobj) > 0, np.diag(a)[:3], a[:3, 3]


def surface(path, inset):
    mask, sp, org = load(path)
    lo = np.maximum(np.floor((np.array([-60, 95, -800]) - org) / sp).astype(int), 0)
    hi = np.minimum(np.ceil((np.array([50, 265, -585]) - org) / sp).astype(int), mask.shape)
    mask = mask[tuple(slice(a, b) for a, b in zip(lo, hi))]
    org = org + lo * sp
    lab, n = ndi.label(mask)
    mask = lab == 1 + np.argmax(np.bincount(lab.ravel())[1:])
    sd = ndi.distance_transform_edt(mask, sampling=sp) - ndi.distance_transform_edt(~mask, sampling=sp)
    sd += np.where(mask, -0.5, 0.5) * sp[0]         # distance to the voxel edge, not the next voxel centre
    size = np.floor((np.array(sd.shape) - 1) * sp / STEP).astype(int)
    grid = np.meshgrid(*[np.arange(s) * STEP / p for s, p in zip(size, sp)], indexing="ij")
    fine = ndi.map_coordinates(sd, grid, order=3, mode="nearest", output="f4")
    fine = ndi.gaussian_filter(fine, SIGMA / STEP)
    # remove the arch branches: keep what a ball of radius OPEN can reach inside the vessel
    core = fine > OPEN
    lab, n = ndi.label(core)
    core = lab == 1 + np.argmax(np.bincount(lab.ravel())[1:])
    opened = OPEN - ndi.distance_transform_edt(~core).astype("f4") * STEP
    fine = np.minimum(fine, ndi.gaussian_filter(opened, 0.5 / STEP) + TOLERANCE)
    fine = ndi.gaussian_filter(fine, 0.5 / STEP)
    v, f, _, _ = marching_cubes(np.pad(fine, 1, constant_values=-9), inset)
    m = pv.PolyData((v - 1) * STEP + org, np.c_[np.full(len(f), 3), f].ravel())
    m = m.connectivity("largest").extract_surface(algorithm="dataset_surface").clean().triangulate()
    return m.smooth_taubin(n_iter=30, pass_band=0.05)


def cut(m):
    """Remove the vessel beyond each plane; returns wall and caps."""
    caps = {}
    for name, c in PLANES.items():
        x = m.points
        s = np.maximum(-((x - c) @ NORMAL), np.linalg.norm((x - c) - ((x - c) @ NORMAL)[:, None] * NORMAL, axis=1) - REACH)
        m["s"] = s                                   # > 0 is kept
        m = m.clip_scalar(scalars="s", value=0, invert=False).connectivity("all").triangulate()
        # keep the piece that contains the top of the arch
        top = m.points[:, 2].argmax()
        ids = m.point_data["RegionId"]
        m = m.extract_points(ids == ids[top], adjacent_cells=False).extract_surface(algorithm="dataset_surface").clean(tolerance=1e-5).triangulate()
    edges = m.extract_feature_edges(boundary_edges=True, feature_edges=False, manifold_edges=False, non_manifold_edges=False)
    loops = edges.connectivity("all")
    ids = loops.point_data["RegionId"]
    assert len(np.unique(ids)) == 2, f"{len(np.unique(ids))} open rims instead of 2"
    for name, c in PLANES.items():
        k = min(np.unique(ids), key=lambda i: np.linalg.norm(loops.points[ids == i].mean(0) - c))
        p = loops.points[ids == k]
        off = np.abs((p - c) @ NORMAL).max()
        assert off < 0.02, f"{name} rim is {off:.3f} mm off its plane"
        e1 = np.cross(NORMAL, [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(NORMAL, e1)
        q = p.mean(0)
        p = p[np.argsort(np.arctan2((p - q) @ e2, (p - q) @ e1))]
        n = len(p)
        tri = np.c_[np.full(n, 3), np.full(n, n), np.arange(n), (np.arange(n) + 1) % n]
        caps[name] = pv.PolyData(np.vstack([p, q]), tri.ravel())
    return m, caps


def main(path, out, inset="0"):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    wall, caps = cut(surface(path, float(inset)))
    whole = pv.merge([wall, *caps.values()]).extract_surface(algorithm="dataset_surface").clean(tolerance=1e-5).triangulate().compute_normals(auto_orient_normals=True)
    info = {"source": Path(path).name, "inset (mm)": float(inset), "volume (cm3)": whole.volume / 1000,
            "wall area (cm2)": wall.area / 100, "closed": bool(whole.is_manifold and whole.n_open_edges == 0)}
    for name, c in caps.items():
        info[f"{name} area (mm2)"] = c.area
        info[f"{name} diameter (mm)"] = 2 * (c.area / np.pi) ** 0.5
        c.save(out / f"{name}.stl")
    wall.save(out / "wall.stl")
    whole.save(out / "whole.stl")
    (out / "surface.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])

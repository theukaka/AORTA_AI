"""Render each saved time of the 3rd heartbeat: wall shear stress and a speed slice.
  pvpython video_frames.py <frames folder> [view folder=pulse_view] [WSS max=10] [speed max=1.5]
  (run from openfoam_run)
"""
import json
import os
import sys

from paraview.simple import *

out = sys.argv[1]
vfolder = sys.argv[2] if len(sys.argv) > 2 else "pulse_view"
wmax = float(sys.argv[3]) if len(sys.argv) > 3 else 10
umax = float(sys.argv[4]) if len(sys.argv) > 4 else 1.5
os.makedirs(out, exist_ok=True)
CASE = os.path.abspath(os.path.join(vfolder, "pulse.foam"))


def reader(region, arrays):
    r = OpenFOAMReader(FileName=CASE)
    avail = list(r.GetProperty("MeshRegions").Available)
    r.MeshRegions = [next(a for a in avail if a in (region, "patch/" + region))]
    r.CellArrays = arrays
    return r


def scene_view(src, array, lo, hi, component=None):
    v = CreateView("RenderView")
    v.ViewSize = [900, 900]
    v.UseColorPaletteForBackground = 0
    v.Background = [1, 1, 1]
    v.OrientationAxesVisibility = 0
    d = Show(src, v)
    ColorBy(d, ("CELLS", array, component) if component else ("CELLS", array))
    lut = GetColorTransferFunction(array)
    lut.ApplyPreset("Jet", True)
    lut.RescaleTransferFunction(lo, hi)
    lut.AutomaticRescaleRangeMode = "Never"
    d.SetScalarBarVisibility(v, False)
    v.CameraPosition = [1.0, 0.18, -0.69]
    v.CameraFocalPoint = [0.0, 0.18, -0.69]
    v.CameraViewUp = [0, 0, 1]
    v.CameraParallelProjection = 1
    v.CameraParallelScale = 0.092
    return v, list(lut.RGBPoints)


wall = reader("wall", ["WSS"])
blood = reader("internalMesh", ["U"])
times = [t for t in wall.TimestepValues if t > 1.6]
sl = Slice(Input=blood)
sl.SliceType = "Plane"
sl.SliceType.Origin = [0.010, 0, 0]
sl.SliceType.Normal = [1, 0, 0]

v1, lut1 = scene_view(wall, "WSS", 0, wmax)
v2, lut2 = scene_view(sl, "U", 0, umax, "Magnitude")
for i, t in enumerate(times):
    for v, name in ((v1, "wss"), (v2, "speed")):
        v.ViewTime = t
        Render(v)
        SaveScreenshot(os.path.join(out, f"{name}_{i:03d}.png"), v, ImageResolution=[900, 900])
json.dump({"times": times, "wss": lut1, "speed": lut2}, open(os.path.join(out, "info.json"), "w"))
print("frames", len(times), times[0], times[-1])

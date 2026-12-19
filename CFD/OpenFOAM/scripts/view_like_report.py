"""Wall pictures from the viewing angle and colour range of Figure 4 of the Fluent report.
  pvpython view_like_report.py <case.foam> <array: WSS, TAWSS ...> <max> <picture.png>
"""
import os
import sys

from paraview.simple import *

case, array, top, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
r = OpenFOAMReader(FileName=os.path.abspath(case))
r.MeshRegions = [a for a in r.GetProperty("MeshRegions").Available if a in ("wall", "patch/wall")]
r.CellArrays = [array]
v = GetActiveViewOrCreate("RenderView")
v.ViewSize = [900, 1000]
v.UseColorPaletteForBackground = 0
v.Background = [1, 1, 1]
v.OrientationAxesVisibility = 0
v.ViewTime = r.TimestepValues[-1]
d = Show(r, v)
ColorBy(d, ("CELLS", array))
lut = GetColorTransferFunction(array)
lut.ApplyPreset("Turbo", True)
lut.RescaleTransferFunction(0, top)
lut.AutomaticRescaleRangeMode = "Never"
d.SetScalarBarVisibility(v, False)
v.CameraParallelProjection = 1
v.CameraFocalPoint = [0, 0.18, -0.69]
v.CameraPosition = [1.0, 0.23, -0.59]
v.CameraViewUp = [-0.1, 0.42, 0.9]
v.ResetCamera(True, 0.95)
Render(v)
SaveScreenshot(out, v, ImageResolution=[900, 1000])
print("saved", out, "time", r.TimestepValues[-1])

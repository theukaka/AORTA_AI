"""Open the pulsatile result (last cardiac cycle) in ParaView.

Loads three views of the same data; tick the eye icons in the Pipeline Browser:
  - "TAWSS"          wall coloured by time-averaged wall shear stress (shown)
  - "OSI"            wall coloured by oscillatory shear index (hidden)
  - "WSS over cycle" wall coloured by instantaneous WSS; press Play to animate (hidden)
  - "Speed slice"    blood speed on the x = 10 mm plane, animates with Play (hidden)

GUI:        run from the openfoam_run folder:  paraview --script=paraview_pulse.py
            (environment variable PULSE_VIEW picks another view folder; default pulse_view)
Screenshot: pvpython paraview_pulse.py --screenshot results_pulse/paraview_tawss.png
"""
import os
import sys

from paraview.simple import *

CASE = os.path.abspath(os.path.join(os.environ.get("PULSE_VIEW", "pulse_view"), "pulse.foam"))


def reader(name, regions, arrays):
    r = OpenFOAMReader(registrationName=name, FileName=CASE)
    avail = list(r.GetProperty("MeshRegions").Available)
    r.MeshRegions = [next(a for a in avail if a == g or a == "patch/" + g) for g in regions]
    r.CellArrays = arrays
    return r


def colour(src, view, array, lo, hi, preset, title, component=None, visible=True):
    d = Show(src, view)
    ColorBy(d, ("CELLS", array, component) if component else ("CELLS", array))
    lut = GetColorTransferFunction(array)
    lut.ApplyPreset(preset, True)
    lut.RescaleTransferFunction(lo, hi)
    lut.AutomaticRescaleRangeMode = "Never"
    bar = GetScalarBar(lut, view)
    bar.Title, bar.ComponentTitle = title, ""
    bar.TitleColor = bar.LabelColor = [0, 0, 0]
    d.SetScalarBarVisibility(view, visible)
    if not visible:
        Hide(src, view)
    return d


view = GetActiveViewOrCreate("RenderView")
view.Background = [1, 1, 1]
try:
    view.UseColorPaletteForBackground = 0
except AttributeError:
    pass

tawss = reader("TAWSS", ["wall"], ["TAWSS", "OSI", "RRT"])
scene = GetAnimationScene()
scene.UpdateAnimationUsingDataTimeSteps()
colour(tawss, view, "TAWSS", 0, 3, "Viridis", "TAWSS (Pa)")

osi = reader("OSI", ["wall"], ["OSI"])
colour(osi, view, "OSI", 0, 0.5, "Inferno", "OSI", visible=False)

wss = reader("WSS over cycle", ["wall"], ["WSS"])
colour(wss, view, "WSS", 0, 10, "Jet", "WSS (Pa)", visible=False)

blood = reader("Blood volume", ["internalMesh"], ["U", "p_Pa"])
Hide(blood, view)
sl = Slice(registrationName="Speed slice x=10mm", Input=blood)
sl.SliceType = "Plane"
sl.SliceType.Origin = [0.010, 0, 0]
sl.SliceType.Normal = [1, 0, 0]
colour(sl, view, "U", 0, 1.5, "Jet", "Speed (m/s)", component="Magnitude", visible=False)

SetActiveSource(tawss)
view.ResetCamera()
view.CameraPosition = [1.0, 0.18, -0.69]
view.CameraFocalPoint = [0.0, 0.18, -0.69]
view.CameraViewUp = [0, 0, 1]
view.ResetCamera()
Render()

if "--screenshot" in sys.argv:
    out = sys.argv[sys.argv.index("--screenshot") + 1]
    SaveScreenshot(out, view, ImageResolution=[1400, 1000])
    print("saved", out)

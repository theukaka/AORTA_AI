"""Open the OpenFOAM aorta result in ParaView, ready to look at.

Shows the wall coloured by wall shear stress (0-5 Pa, like the report), plus a hidden
slice of blood speed at x = 10 mm and the blood volume with velocity and pressure
(tick the eye icons in the Pipeline Browser to show them).

GUI:        run from the openfoam_run folder:  paraview --script=paraview_view.py
Screenshot: pvpython paraview_view.py --screenshot results/paraview_wss.png
"""
import os
import sys

from paraview.simple import *

CASE = os.path.abspath(os.path.join("case", "aorta.foam"))


def region(reader, name):
    """Mesh region name as this ParaView version spells it (patch/wall or wall)."""
    available = list(reader.GetProperty("MeshRegions").Available)
    for r in (name, "patch/" + name):
        if r in available:
            return r
    raise RuntimeError(f"no region {name} in {available}")


view = GetActiveViewOrCreate("RenderView")
view.Background = [1, 1, 1]
view.OrientationAxesVisibility = 1
try:
    view.UseColorPaletteForBackground = 0
except AttributeError:
    pass

# wall coloured by wall shear stress
wall = OpenFOAMReader(registrationName="Wall shear stress", FileName=CASE)
wall.MeshRegions = [region(wall, "wall")]
wall.CellArrays = ["WSS", "p_Pa", "U"]
scene = GetAnimationScene()
scene.UpdateAnimationUsingDataTimeSteps()
scene.AnimationTime = wall.TimestepValues[-1] if wall.TimestepValues else 0
wd = Show(wall, view)
ColorBy(wd, ("CELLS", "WSS"))
lut = GetColorTransferFunction("WSS")
lut.ApplyPreset("Jet", True)
lut.RescaleTransferFunction(0.0, 5.0)
lut.AutomaticRescaleRangeMode = "Never"
bar = GetScalarBar(lut, view)
bar.Title = "Wall shear stress (Pa)"
bar.ComponentTitle = ""
bar.TitleColor = bar.LabelColor = [0, 0, 0]
wd.SetScalarBarVisibility(view, True)

# blood volume (hidden) and a speed slice at x = 10 mm (hidden)
blood = OpenFOAMReader(registrationName="Blood volume", FileName=CASE)
blood.MeshRegions = ["internalMesh"]
blood.CellArrays = ["U", "p_Pa"]
bd = Show(blood, view)
ColorBy(bd, ("CELLS", "p_Pa"))
Hide(blood, view)

sl = Slice(registrationName="Speed slice x=10mm", Input=blood)
sl.SliceType = "Plane"
sl.SliceType.Origin = [0.010, 0, 0]
sl.SliceType.Normal = [1, 0, 0]
sd = Show(sl, view)
ColorBy(sd, ("CELLS", "U", "Magnitude"))
GetColorTransferFunction("U").ApplyPreset("Jet", True)
Hide(sl, view)

SetActiveSource(wall)
view.ResetCamera()
Render()

if "--screenshot" in sys.argv:
    out = sys.argv[sys.argv.index("--screenshot") + 1]
    SaveScreenshot(out, view, ImageResolution=[1400, 1000])
    print("saved", out)

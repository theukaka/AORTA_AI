# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy"]
# ///
"""Add fields for viewing in ParaView to a time folder of the OpenFOAM case:
WSS (wall shear stress magnitude, Pa, on the wall) and p_Pa (pressure in Pa).
usage: write_paraview_fields.py results/fields.npz case/3000"""
import sys
from pathlib import Path
import numpy as np

npz, tdir = np.load(sys.argv[1]), Path(sys.argv[2])
wss, p = npz["wss"], npz["p"]
assert wss.shape == (67623,) and p.shape == (428462,), (wss.shape, p.shape)

def header(name):
    return ("FoamFile\n{\n    version 2.0;\n    format ascii;\n    class volScalarField;\n"
            f"    location \"{tdir.name}\";\n    object {name};\n}}\n\n")

def lst(a):
    return f"nonuniform List<scalar>\n{len(a)}\n(\n" + "\n".join(f"{x:.7g}" for x in a) + "\n)"

(tdir / "WSS").write_text(header("WSS") + "dimensions [1 -1 -2 0 0 0 0];\n\ninternalField uniform 0;\n\n"
    "boundaryField\n{\n    wall\n    {\n        type calculated;\n        value " + lst(wss) + ";\n    }\n"
    "    inlet\n    {\n        type calculated;\n        value uniform 0;\n    }\n"
    "    outlet\n    {\n        type calculated;\n        value uniform 0;\n    }\n}\n")
(tdir / "p_Pa").write_text(header("p_Pa") + "dimensions [1 -1 -2 0 0 0 0];\n\ninternalField " + lst(p) + ";\n\n"
    "boundaryField\n{\n    wall\n    {\n        type zeroGradient;\n    }\n"
    "    inlet\n    {\n        type zeroGradient;\n    }\n"
    "    outlet\n    {\n        type fixedValue;\n        value uniform 0;\n    }\n}\n")
print("WSS mean (unweighted) %.3f max %.2f Pa; p_Pa range %.1f..%.1f" % (wss.mean(), wss.max(), p.min(), p.max()))

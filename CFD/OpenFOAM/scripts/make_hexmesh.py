"""Write the snappyHexMesh case for one surface from make_surface.py.

  python3 make_hexmesh.py <surface folder> <case folder> [base cell mm = 1.2] [first layer mm = 0.11]

The surface is turned so that both cut planes are horizontal (cells line up with the inlet
and outlet) and moved to metres; make_hexmesh.sh turns the finished mesh back.
Wall cells are half the base size, with 3 wall layers growing by 1.2, like the Fluent mesh.
"""
import json
import sys
from pathlib import Path

import numpy as np

NORMAL = np.array([-0.0415, -0.0999, -0.99413])
NORMAL /= np.linalg.norm(NORMAL)


def rotation():
    """Matrix that turns NORMAL to -z."""
    a, b = NORMAL, np.array([0, 0, -1.0])
    v, c = np.cross(a, b), a @ b
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def read_stl(path):
    raw = Path(path).read_bytes()
    n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    rec = np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)
    return rec["v"].astype(float)


def write_stl(path, name, tri):
    with open(path, "w") as f:
        f.write(f"solid {name}\n")
        for t in tri:
            f.write("facet normal 0 0 0\nouter loop\n" + "".join("vertex %.9g %.9g %.9g\n" % tuple(p) for p in t) + "endloop\nendfacet\n")
        f.write(f"endsolid {name}\n")


def foam(obj, body, cls="dictionary"):
    return f"FoamFile\n{{\n    version 2.0;\n    format ascii;\n    class {cls};\n    object {obj};\n}}\n{body}\n"


def main(src, case, base="1.2", first="0.11"):
    case, base, first = Path(case), float(base) / 1000, float(first) / 1000
    R = rotation()
    (case / "constant" / "triSurface").mkdir(parents=True, exist_ok=True)
    (case / "system").mkdir(exist_ok=True)
    lo, hi, mid = np.full(3, 1e9), np.full(3, -1e9), {}
    for n in ("wall", "inlet", "outlet"):
        t = read_stl(Path(src) / f"{n}.stl") @ R.T / 1000
        write_stl(case / "constant" / "triSurface" / f"{n}.stl", n, t)
        lo, hi = np.minimum(lo, t.min((0, 1))), np.maximum(hi, t.max((0, 1)))
        mid[n] = t.mean((0, 1))
    inside = mid["inlet"] + [0.00037, 0.00041, 0.00513]      # 5 mm above the inlet, off any cell face
    # grid lines on the outlet plane; the inlet plane is snapped
    lo, hi = lo - 2.5 * base, hi + 2.5 * base
    lo[2] = mid["outlet"][2] - 3 * base
    n = np.ceil((hi - lo) / base).astype(int)
    hi = lo + n * base
    corners = [(x, y, z) for z in (lo[2], hi[2]) for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]
    files = {
        "system/blockMeshDict": foam("blockMeshDict", "convertToMeters 1;\nvertices (" + " ".join("(%.9g %.9g %.9g)" % c for c in corners)
            + f");\nblocks (hex (0 1 2 3 4 5 6 7) ({n[0]} {n[1]} {n[2]}) simpleGrading (1 1 1));\nedges ();\n"
              "boundary (outside { type patch; faces ((0 3 2 1) (4 5 6 7) (0 1 5 4) (1 2 6 5) (2 3 7 6) (3 0 4 7)); });\nmergePatchPairs ();"),
        "system/surfaceFeatureExtractDict": foam("surfaceFeatureExtractDict", "".join(
            f"{p}.stl {{ extractionMethod extractFromSurface; extractFromSurfaceCoeffs {{ includedAngle 100; }} writeObj no; }}\n" for p in ("inlet", "outlet"))),
        "system/controlDict": foam("controlDict", "application snappyHexMesh; startFrom latestTime; startTime 0; stopAt endTime; endTime 1; deltaT 1;\n"
            "writeControl timeStep; writeInterval 1; purgeWrite 0; writeFormat binary; writePrecision 12; timeFormat general;"),
        "system/fvSchemes": foam("fvSchemes", "ddtSchemes { default steadyState; } gradSchemes { default Gauss linear; } divSchemes { default none; }\n"
            "laplacianSchemes { default Gauss linear corrected; } interpolationSchemes { default linear; } snGradSchemes { default corrected; }"),
        "system/fvSolution": foam("fvSolution", ""),
        "system/decomposeParDict": foam("decomposeParDict", "numberOfSubdomains 8;\nmethod hierarchical;\nhierarchicalCoeffs { n (2 2 2); order xyz; }"),
        "system/meshQualityDict": foam("meshQualityDict", """maxNonOrtho 65; maxBoundarySkewness 4; maxInternalSkewness 4; maxConcave 80;
minVol 1e-18; minTetQuality -1e30; minArea -1; minTwist 0.02; minDeterminant 0.001; minFaceWeight 0.05;
minVolRatio 0.01; minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75; relaxed { maxNonOrtho 70; }"""),
        "system/snappyHexMeshDict": foam("snappyHexMeshDict", f"""
castellatedMesh true; snap true; addLayers true;
geometry
{{
    wall.stl   {{ type triSurfaceMesh; name wall; }}
    inlet.stl  {{ type triSurfaceMesh; name inlet; }}
    outlet.stl {{ type triSurfaceMesh; name outlet; }}
}}
castellatedMeshControls
{{
    maxLocalCells 4000000; maxGlobalCells 8000000; minRefinementCells 0; nCellsBetweenLevels 2;
    features ( {{ file "inlet.eMesh"; level 1; }} {{ file "outlet.eMesh"; level 1; }} );
    refinementSurfaces
    {{
        wall   {{ level (1 1); patchInfo {{ type wall; }} }}
        inlet  {{ level (1 1); patchInfo {{ type patch; }} }}
        outlet {{ level (1 1); patchInfo {{ type patch; }} }}
    }}
    resolveFeatureAngle 60; refinementRegions {{}};
    locationInMesh ({inside[0]:.9g} {inside[1]:.9g} {inside[2]:.9g}); allowFreeStandingZoneFaces false;
}}
snapControls {{ nSmoothPatch 5; tolerance 2; nSolveIter 100; nRelaxIter 8; nFeatureSnapIter 15;
    implicitFeatureSnap false; explicitFeatureSnap true; multiRegionFeatureSnap false; }}
addLayersControls
{{
    relativeSizes false; layers {{ wall {{ nSurfaceLayers 3; }} }}
    expansionRatio 1.2; firstLayerThickness {first:.9g}; minThickness {first / 2:.9g};
    nGrow 0; featureAngle 130; slipFeatureAngle 30; nRelaxIter 8; nSmoothSurfaceNormals 5; nSmoothNormals 5;
    nSmoothThickness 10; maxFaceThicknessRatio 0.8; maxThicknessToMedialRatio 0.5; minMedianAxisAngle 90;
    nBufferCellsNoExtrude 0; nLayerIter 60; nRelaxedIter 30;
}}
meshQualityControls {{ #include "meshQualityDict" }}
mergeTolerance 1e-7;"""),
    }
    for name, text in files.items():
        (case / name).write_text(text)
    # nodes back to scan coordinates: quaternion-free, as a 3x3 matrix used by turn_back.py
    (case / "rotation.json").write_text(json.dumps(R.tolist()))
    print("background cells", n, int(n.prod()), "point inside", inside)


if __name__ == "__main__":
    main(*sys.argv[1:5])

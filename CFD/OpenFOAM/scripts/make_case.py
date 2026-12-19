"""Write the OpenFOAM settings for the 4 mm steady case.

  python3 make_case.py <case folder>

Physics follows section 2 of the team's report: steady, laminar, Newtonian blood,
0.2 m/s normal inlet, 0 Pa outlet, rigid no-slip wall, SIMPLE, second order.
OpenFOAM solves with pressure / density, so results are multiplied by RHO later.
No function objects: they crash in Ubuntu's OpenFOAM 1912 package, so flow,
pressure and wall shear stress are computed from the saved fields by results.py.
"""

import sys
from pathlib import Path

RHO, MU, U_IN = 1060.0, 0.0035, 0.2
CORES = 8


def foam(cls, obj, body):
    return f"FoamFile\n{{\n    version 2.0;\n    format ascii;\n    class {cls};\n    object {obj};\n}}\n\n{body}\n"


def main(case):
    # Start clean: a stale 0/phi (e.g. written back by reconstructPar) is read as
    # the initial face flux and makes the first pressure solve blow up.
    for stale in Path(case, "0").glob("*"):
        stale.unlink()
    files = {}
    files["0/U"] = foam("volVectorField", "U", f"""
dimensions      [0 1 -1 0 0 0 0];
internalField   uniform (0 0 0);
boundaryField
{{
    inlet   {{ type surfaceNormalFixedValue; refValue uniform {-U_IN}; }}
    outlet  {{ type inletOutlet; inletValue uniform (0 0 0); value uniform (0 0 0); }}
    wall    {{ type noSlip; }}
}}""")
    files["0/p"] = foam("volScalarField", "p", """
dimensions      [0 2 -2 0 0 0 0];
internalField   uniform 0;
boundaryField
{
    inlet   { type zeroGradient; }
    outlet  { type fixedValue; value uniform 0; }
    wall    { type zeroGradient; }
}""")
    files["constant/transportProperties"] = foam(
        "dictionary", "transportProperties",
        f"transportModel  Newtonian;\nnu              [0 2 -1 0 0 0 0] {MU / RHO:.10e};")
    files["constant/turbulenceProperties"] = foam(
        "dictionary", "turbulenceProperties", "simulationType  laminar;")
    files["system/fvSchemes"] = foam("dictionary", "fvSchemes", """
ddtSchemes      { default steadyState; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss linearUpwind grad(U);
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes   { default limited corrected 0.5; }""")
    files["system/fvSolution"] = foam("dictionary", "fvSolution", """
solvers
{
    "(p|Phi)" { solver GAMG; smoother GaussSeidel; tolerance 1e-10; relTol 0.05; }
    U   { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-12; relTol 0.1; }
}
potentialFlow { nNonOrthogonalCorrectors 3; }
SIMPLE
{
    nNonOrthogonalCorrectors 1;
    residualControl { p 1e-6; U 1e-7; }
}
relaxationFactors
{
    fields      { p 0.3; }
    equations   { U 0.7; }
}""")
    files["system/decomposeParDict"] = foam(
        "dictionary", "decomposeParDict",
        f"numberOfSubdomains {CORES};\nmethod hierarchical;\nhierarchicalCoeffs {{ n (2 2 2); order xyz; }}")
    files["system/controlDict"] = foam("dictionary", "controlDict", """
application     simpleFoam;
startFrom       latestTime;
startTime       0;
stopAt          endTime;
endTime         3000;
deltaT          1;
writeControl    timeStep;
writeInterval   250;
purgeWrite      0;
writeFormat     binary;
writePrecision  10;
timeFormat      general;
runTimeModifiable true;""")
    for name, text in files.items():
        path = Path(case) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    print("case written to", case)


if __name__ == "__main__":
    main(sys.argv[1])

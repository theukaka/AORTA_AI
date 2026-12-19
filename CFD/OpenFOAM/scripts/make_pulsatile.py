"""Write the OpenFOAM settings for the 4 mm transient pulsatile case.

  python3 make_pulsatile.py <case folder> [write interval in s]

Same physics as the steady case (laminar, Newtonian blood rho 1060, mu 0.0035,
0 Pa outlet, rigid no-slip wall, plug inflow normal to the inlet), but the inlet flow
rate follows a cardiac cycle and pimpleFoam marches in time.

Inflow waveform (idealised, change WAVEFORM below or replace constant/inflow):
  heart rate 75 bpm (period 0.8 s), half-sine systolic ejection lasting 0.3 s,
  no flow in diastole, cycle-mean flow = cardiac output 5.0 L/min.
  -> peak flow 349 mL/s, peak plug velocity 0.36 m/s at the inlet, 1.19 m/s at the outlet.
The whole cardiac output leaves through the single outlet, because the model has no
side branches.
"""

import math
import sys
from pathlib import Path

RHO, MU = 1060.0, 0.0035
CORES = 8
PERIOD, T_SYS, CO_L_MIN = 0.8, 0.3, 5.0
Q_MEAN = CO_L_MIN / 1000 / 60                      # m3/s
Q_PEAK = Q_MEAN * PERIOD / (T_SYS * 2 / math.pi)   # mean of a half-sine over the period


def waveform(t):
    """Inlet volumetric flow rate (m3/s) at time t within one cycle."""
    t = t % PERIOD
    return Q_PEAK * math.sin(math.pi * t / T_SYS) if t < T_SYS else 0.0


def foam(cls, obj, body):
    return f"FoamFile\n{{\n    version 2.0;\n    format ascii;\n    class {cls};\n    object {obj};\n}}\n\n{body}\n"


def main(case, write_interval="0.1"):
    for stale in Path(case, "0").glob("*"):
        stale.unlink()
    n = 160
    table = "\n".join(f"    ({PERIOD * i / n:.6f} {waveform(PERIOD * i / n):.10e})" for i in range(n + 1))
    files = {}
    files["constant/inflow"] = f"// t (s)  inlet volumetric flow rate (m3/s); repeats every {PERIOD} s\n(\n{table}\n)\n"
    files["0/U"] = foam("volVectorField", "U", """
dimensions      [0 1 -1 0 0 0 0];
internalField   uniform (0 0 0);
boundaryField
{
    inlet
    {
        type                flowRateInletVelocity;
        volumetricFlowRate  tableFile;
        volumetricFlowRateCoeffs { file "$FOAM_CASE/constant/inflow"; outOfBounds repeat; }
        value               uniform (0 0 0);
    }
    outlet  { type inletOutlet; inletValue uniform (0 0 0); value uniform (0 0 0); }
    wall    { type noSlip; }
}""")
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
ddtSchemes      { default backward; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    default         none;
    div(phi,U)      Gauss linearUpwind grad(U);
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes   { default limited corrected 0.5; }""")
    files["system/fvSolution"] = foam("dictionary", "fvSolution", """
solvers
{
    p       { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.01; }
    pFinal  { $p; relTol 0; }
    "(U|UFinal)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0; }
}
PIMPLE
{
    momentumPredictor yes;
    nOuterCorrectors 2;
    nCorrectors 2;
    nNonOrthogonalCorrectors 1;
}
relaxationFactors { equations { ".*" 1; } }""")
    files["system/decomposeParDict"] = foam(
        "dictionary", "decomposeParDict",
        f"numberOfSubdomains {CORES};\nmethod hierarchical;\nhierarchicalCoeffs {{ n (2 2 2); order xyz; }}")
    files["system/controlDict"] = foam("dictionary", "controlDict", f"""
application     pimpleFoam;
startFrom       latestTime;
startTime       0;
stopAt          endTime;
endTime         2.4;
deltaT          0.0005;
adjustTimeStep  no;
maxCo           1;
maxDeltaT       0.0005;
writeControl    adjustableRunTime;
writeInterval   {write_interval};
purgeWrite      0;
writeFormat     binary;
writePrecision  10;
timeFormat      general;
timePrecision   6;
runTimeModifiable true;""")
    for name, text in files.items():
        path = Path(case) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    print(f"case written to {case}: peak flow {Q_PEAK * 1e6:.1f} mL/s, mean {Q_MEAN * 1e6:.1f} mL/s")


if __name__ == "__main__":
    main(*sys.argv[1:3])

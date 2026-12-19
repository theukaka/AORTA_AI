#!/bin/bash
# Steady run on a mesh from make_hexmesh.sh, at the flow of the Fluent study (193.11 mL/s).
# usage: bash run_steady_mesh.sh <mesh case> [iterations]
here="$(cd "$(dirname "$0")" && pwd)"
name=$1_steady; case=/home/foam/$name
rm -rf "$case"; mkdir -p "$case/constant"; cp -r "/home/foam/$1/constant/polyMesh" "$case/constant/"
python3 "$here/make_case.py" "$case" || exit 1
sed -i "s/^endTime .*/endTime         ${2:-1000};/; s/^writeInterval .*/writeInterval   ${2:-1000};/" "$case/system/controlDict"
u=$(python3 - "$case" "$here" <<'P'
import sys; sys.path.insert(0, sys.argv[2])
import numpy as np, results as R
m = R.read_mesh(sys.argv[1]); s, n = m[5]["inlet"]
Sf = R.geometry(*m[:5])[0]
print(0.204701 / 1060 / np.linalg.norm(Sf[s:s + n], axis=1).sum())
P
)
echo "inlet velocity $u m/s"
sed -i "s/refValue uniform -0.2/refValue uniform -$u/" "$case/0/U"
chown -R foam:foam "$case"
su foam -c "
export WM_PROJECT_DIR=/usr/share/openfoam OMPI_MCA_btl_vader_single_copy_mechanism=none; cd $case
decomposePar -force > log.decomposePar 2>&1 || { tail -20 log.decomposePar; exit 1; }
mpirun -np 8 simpleFoam -parallel > log.simpleFoam 2>&1; echo \"simpleFoam exit \$?\"
grep -E '^Time =|ExecutionTime|FATAL' log.simpleFoam | tail -2
reconstructPar -latestTime -noZero > log.reconstructPar 2>&1; echo \"reconstruct exit \$?\"; rm -rf processor*"
python3 "$here/results.py" "$case" /tmp/$name | tail -32

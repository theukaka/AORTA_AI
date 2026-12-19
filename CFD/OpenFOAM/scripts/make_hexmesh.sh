#!/bin/bash
# Mesh one surface with snappyHexMesh on 8 cores.
# usage: bash make_hexmesh.sh <surface folder under geometry/> <mesh case name> [base cell mm] [first layer mm]
here="$(cd "$(dirname "$0")" && pwd)"
case=/home/foam/$2
rm -rf "$case"; mkdir -p "$case"
python3 "$here/make_hexmesh.py" "$here/geometry/$1" "$case" ${3:-1.2} ${4:-0.11} || exit 1
chown -R foam:foam "$case"
su foam -c "
export WM_PROJECT_DIR=/usr/share/openfoam OMPI_MCA_btl_vader_single_copy_mechanism=none; cd $case || exit 1
step() { name=\$1; shift; \"\$@\" > log.\$name 2>&1 || { echo \"\$name failed\"; tail -25 log.\$name; exit 1; }; }
step blockMesh blockMesh
step features surfaceFeatureExtract
step decompose decomposePar -force
start=\$(date +%s)
step snappy mpirun -np 8 snappyHexMesh -parallel -overwrite
step join reconstructParMesh -constant -mergeTol 1e-7
rm -rf processor*
echo \"snappyHexMesh took \$(( \$(date +%s) - start )) s\"
grep -A8 'patch  *faces  *layers' log.snappy | tail -6
checkMesh -allGeometry > log.checkMesh 2>&1
grep -E '^ +(points|faces|cells|hexahedra|polyhedra):|non-orthogonality|skewness|aspect|\*\*|Mesh OK|Failed|wall |inlet |outlet ' log.checkMesh
"
python3 "$here/turn_back.py" "$case" && chown -R foam:foam "$case"

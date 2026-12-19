#!/bin/bash
# Run the steady case. usage: bash run.sh [last iteration, default 3000] [fresh]
here="$(cd "$(dirname "$0")" && pwd)"
end="${1:-3000}"
[ "$2" = fresh ] && rm -rf /home/foam/aorta/processor* /home/foam/aorta/[1-9]* /home/foam/aorta/log.simpleFoam
python3 "$here/make_case.py" /home/foam/aorta
sed -i "s/^endTime .*/endTime         $end;/" /home/foam/aorta/system/controlDict
chown -R foam:foam /home/foam/aorta
su foam -c '
export WM_PROJECT_DIR=/usr/share/openfoam; cd ~/aorta
export OMPI_MCA_btl_vader_single_copy_mechanism=none
if [ ! -d processor0 ]; then
    decomposePar -force > log.decomposePar 2>&1 || { tail -20 log.decomposePar; exit 1; }
    : # no potentialFoam: its first guess blows up in a few distorted cells
fi
mpirun -np 8 simpleFoam -parallel >> log.simpleFoam 2>&1; echo "simpleFoam exit $?"
grep -E "^Time =|ExecutionTime|SIMPLE solution converged|FATAL" log.simpleFoam | tail -3
grep -E "Solving for (Ux|Uy|Uz|p)," log.simpleFoam | tail -4 | cut -c1-110
reconstructPar -latestTime -noZero > log.reconstructPar 2>&1; echo "reconstruct exit $?"; ls'

#!/bin/bash
# Run the pulsatile case. usage: bash run_pulse.sh <end time s> <write interval s> [fresh]
here="$(cd "$(dirname "$0")" && pwd)"
case=/home/foam/pulse
end="${1:-2.4}"; wi="${2:-0.1}"
if [ "$3" = fresh ]; then
    rm -rf $case; mkdir -p $case/constant
    cp -r /home/foam/aorta/constant/polyMesh $case/constant/
fi
python3 "$here/make_pulsatile.py" $case "$wi" || exit 1
sed -i "s/^endTime .*/endTime         $end;/" $case/system/controlDict
chown -R foam:foam $case
su foam -c '
export WM_PROJECT_DIR=/usr/share/openfoam; cd ~/pulse
export OMPI_MCA_btl_vader_single_copy_mechanism=none
if [ ! -d processor0 ]; then
    decomposePar -force > log.decomposePar 2>&1 || { tail -20 log.decomposePar; exit 1; }
fi
start=$(date +%s)
mpirun -np 8 pimpleFoam -parallel >> log.pimpleFoam 2>&1; echo "pimpleFoam exit $? after $(( $(date +%s) - start )) s"
grep -E "^Time = |Courant Number mean|FATAL|nan" log.pimpleFoam | tail -3
ls -d processor0/[0-9]* | tail -3'

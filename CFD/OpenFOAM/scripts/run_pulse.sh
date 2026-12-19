#!/bin/bash
# Run a pulsatile case.
# usage: bash run_pulse.sh <end time s> <write interval s> [fresh|-] [case name] [waveform] [time step s] [mesh case=aorta]
here="$(cd "$(dirname "$0")" && pwd)"
end="${1:-2.4}"; wi="${2:-0.1}"; name="${4:-pulse}"; wave="${5:-half-sine}"; dt="${6:-0.0005}"; mesh="${7:-aorta}"
case=/home/foam/$name
if [ "$3" = fresh ]; then
    rm -rf "$case"; mkdir -p "$case/constant"
    cp -r "/home/foam/$mesh/constant/polyMesh" "$case/constant/"
fi
python3 "$here/make_pulsatile.py" "$case" "$wi" "$wave" "$dt" || exit 1
sed -i "s/^endTime .*/endTime         $end;/" "$case/system/controlDict"
chown -R foam:foam "$case"
su foam -c "
export WM_PROJECT_DIR=/usr/share/openfoam; cd ~/$name || exit 1
export OMPI_MCA_btl_vader_single_copy_mechanism=none
if [ ! -d processor0 ]; then
    decomposePar -force > log.decomposePar 2>&1 || { tail -20 log.decomposePar; exit 1; }
fi
start=\$(date +%s)
mpirun -np 8 pimpleFoam -parallel >> log.pimpleFoam 2>&1; code=\$?
echo \"pimpleFoam exit \$code after \$(( \$(date +%s) - start )) s\"
grep -E '^Time = |Courant Number mean|FATAL' log.pimpleFoam | tail -3
exit \$code"

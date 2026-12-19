#!/bin/bash
# 3 heartbeats with the published waveform on a mesh from make_hexmesh.sh, then post-processing.
# usage: bash run_shape.sh <expert|ai>      (needs /home/foam/mesh_<shape>)
here="$(cd "$(dirname "$0")" && pwd)"; name=shape_$1
[ -d /home/foam/mesh_$1 ] || { echo "no mesh for $1"; exit 1; }
bash "$here/run_pulse.sh" 1.6 0.05 fresh $name stevens 0.0005 mesh_$1 || exit 1
bash "$here/run_pulse.sh" 2.4 0.01 - $name stevens 0.0005 || exit 1
bash "$here/case_watch.sh" $name
bash "$here/post_pulse.sh" $name results_$name view_$name || exit 1
# the split copy is only removed when every saved time was joined completely
if bash "$here/count_times.sh" $name | tee /dev/stderr | grep -q "split times 112, missing files 0"; then
    rm -rf /home/foam/$name/processor[0-9]*; echo "split copy removed"
fi

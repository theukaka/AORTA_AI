#!/bin/bash
# Rebuild every saved iteration from the 8 parts, then compute the report's quantities.
here="$(cd "$(dirname "$0")" && pwd)"
su foam -c 'export WM_PROJECT_DIR=/usr/share/openfoam; cd ~/aorta && reconstructPar -noZero -newTimes > log.reconstructPar 2>&1; echo "reconstruct exit $?"'
rm -rf /tmp/aorta_results; python3 "$here/results.py" /home/foam/aorta /tmp/aorta_results || exit 1
mkdir -p "$here/results"; cp /tmp/aorta_results/* "$here/results/"
cp /home/foam/aorta/log.simpleFoam "$here/results/"

#!/bin/bash
# Rebuild the saved times, compute history, periodicity, TAWSS / OSI / RRT, write the ParaView case.
here="$(cd "$(dirname "$0")" && pwd)"
su foam -c 'export WM_PROJECT_DIR=/usr/share/openfoam; cd ~/pulse && reconstructPar -newTimes > log.reconstructPar 2>&1; echo "reconstruct exit $?"; ls -d [0-9]* | wc -l'
rm -rf /tmp/pulse_results; python3 "$here/pulse_results.py" /home/foam/pulse /tmp/pulse_results /tmp/pulse_view > /tmp/pulse_results.log 2>&1 || { tail -20 /tmp/pulse_results.log; exit 1; }
tail -3 /tmp/pulse_results.log
mkdir -p "$here/results_pulse"; cp /tmp/pulse_results/* "$here/results_pulse/"
cp /home/foam/pulse/log.pimpleFoam /home/foam/pulse/constant/inflow "$here/results_pulse/"
rm -rf "$here/pulse_view"; cp -r /tmp/pulse_view "$here/pulse_view"; du -sh "$here/pulse_view"

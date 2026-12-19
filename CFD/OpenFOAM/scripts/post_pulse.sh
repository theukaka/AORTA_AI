#!/bin/bash
# Rebuild the saved times, compute history, periodicity, TAWSS / OSI / RRT, write the ParaView case.
# usage: bash post_pulse.sh [case name] [results folder] [ParaView folder, or - for none]
here="$(cd "$(dirname "$0")" && pwd)"
name="${1:-pulse}"; res="${2:-results_pulse}"; view="${3:-pulse_view}"
tmp=/tmp/$res; tview=/tmp/view_$name; [ "$view" = - ] && tview=
if [ -d /home/foam/$name/processor0 ]; then
su foam -c "export WM_PROJECT_DIR=/usr/share/openfoam; cd ~/$name && reconstructPar -newTimes -fields '(U p phi)' > log.reconstructPar 2>&1; echo \"reconstruct exit \$?\"; ls -d [0-9]* | wc -l"
fi
rm -rf "$tmp"; python3 "$here/pulse_results.py" /home/foam/$name "$tmp" $tview > "$tmp.log" 2>&1 || { tail -20 "$tmp.log"; exit 1; }
tail -3 "$tmp.log"
mkdir -p "$here/$res"; cp "$tmp"/* "$here/$res/"
cp /home/foam/$name/log.pimpleFoam /home/foam/$name/constant/inflow "$here/$res/"
if [ -n "$tview" ]; then rm -rf "${here:?}/$view"; cp -r "$tview" "$here/$view"; rm -rf "$tview"; du -sh "$here/$view" | cut -f1; fi

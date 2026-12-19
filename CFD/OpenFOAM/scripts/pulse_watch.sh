#!/bin/bash
cd /home/foam/pulse
echo "steps: $(grep -c '^Time = ' log.pimpleFoam)  last: $(grep '^Time = ' log.pimpleFoam | tail -1)"
grep -E 'Courant' log.pimpleFoam | awk 'NR%40==0{print}' | tail -8
grep -E 'Solving for p' log.pimpleFoam | tail -1 | cut -c1-110
grep -E 'continuity' log.pimpleFoam | tail -1
grep ExecutionTime log.pimpleFoam | tail -1
grep -ciE 'nan|fatal|floating' log.pimpleFoam

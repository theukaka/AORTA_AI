#!/bin/bash
# bash count_times.sh <case> : compares the joined copy with the split copy of each saved time
cd /home/foam/$1 || exit 1
m=0; n=0
for t in $(ls processor0 2>/dev/null || ls -d processors*/ ); do
 [[ $t =~ ^[0-9.]+$ ]] || continue; [ "$t" = 0 ] && continue
 n=$((n+1)); for f in U p phi; do [ -s $t/$f ] || [ -s $t/$f.gz ] || { m=$((m+1)); echo "missing $t/$f"; }; done
done
echo "split times $n, missing files $m"; du -sh . ; du -csh processor* | tail -1; df -h / | tail -1

cd /home/foam/$1 || exit 1
echo "steps $(grep -c '^Time = ' log.pimpleFoam), $(grep '^Time = ' log.pimpleFoam | tail -1), $(grep ExecutionTime log.pimpleFoam | tail -1)"
echo "highest Courant: $(grep 'Courant Number mean' log.pimpleFoam | awk '{print $NF}' | sort -g | tail -1)"
echo "largest continuity error: $(grep 'continuity errors' log.pimpleFoam | sed 's/.*sum local = \([^,]*\),.*/\1/' | sort -g | tail -1)"
echo "fatal: $(grep -c 'FATAL' log.pimpleFoam)"; df -h / | tail -1

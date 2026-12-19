#!/bin/bash
# Copy the case into Ubuntu's own disk (much faster than /mnt/c) and check the mesh.
# usage: bash prepare.sh   (run inside the aorta-openfoam system)
here="$(cd "$(dirname "$0")" && pwd)"
id foam >/dev/null 2>&1 || useradd -m -s /bin/bash foam
mkdir -p /home/foam/aorta
rsync -a --delete "$here/case/constant/" /home/foam/aorta/constant/ 2>/dev/null || cp -r "$here/case/constant" /home/foam/aorta/
python3 "$here/make_case.py" /home/foam/aorta
chown -R foam:foam /home/foam/aorta
su foam -c 'export WM_PROJECT_DIR=/usr/share/openfoam; cd ~/aorta && env | grep -E "WM_LABEL_SIZE|WM_PROJECT_DIR|WM_PROJECT_VERSION" ; checkMesh -allGeometry > log.checkMesh 2>&1; sed -n "/Mesh stats/,\$p" log.checkMesh'

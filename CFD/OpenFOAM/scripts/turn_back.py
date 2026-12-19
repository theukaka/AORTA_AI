"""Turn a mesh made by make_hexmesh.sh back to scan coordinates (metres).
  python3 turn_back.py <case folder>
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

case = Path(sys.argv[1])
R = np.array(json.loads((case / "rotation.json").read_text()))
f = case / "constant" / "polyMesh" / "points"
raw = f.read_bytes()
pos = raw.index(b"}", raw.index(b"FoamFile")) + 1
m = re.compile(rb"\s*(?://[^\n]*\n\s*)*(\d+)\s*\(").match(raw, pos)
n = int(m[1])
p = np.frombuffer(raw, "<f8", 3 * n, m.end()).reshape(n, 3) @ R          # inverse of x -> R x
f.write_bytes(raw[:m.end()] + p.astype("<f8").tobytes() + raw[m.end() + 24 * n:])
(case / "rotation.json").rename(case / "rotation_undone.json")
print("turned back", n, "points; box mm", (p.min(0) * 1000).round(1), (p.max(0) * 1000).round(1))

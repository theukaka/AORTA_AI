# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pynrrd", "nibabel", "matplotlib"]
# ///
"""Both segmentations drawn on three slices of the CT scan.

  uv run --system-certs segmentation_overlay.py <scan .nrrd> <expert .nrrd> <AI .nii.gz> <picture .png>
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nibabel as nib
import nrrd
import numpy as np

ct, h = nrrd.read(sys.argv[1])
e, _ = nrrd.read(sys.argv[2])
a = np.asarray(nib.load(sys.argv[3]).dataobj)
fig, axes = plt.subplots(1, 3, figsize=(15, 5.6), constrained_layout=True)
for ax, k in zip(axes, (150, 170, 190)):
    part = np.s_[185:320, 245:445, k]
    ax.imshow(ct[part].T, cmap="gray", vmin=-150, vmax=700)
    ax.contour(e[part].T, [0.5], colors="#257de0", linewidths=1.6)
    ax.contour(a[part].T, [0.5], colors="#f47230", linewidths=1.6)
    ax.axis("off")
    ax.set_title(f"z = {h['space origin'][2] + 3 * k:.0f} mm")
fig.suptitle("Aorta on the CT scan: expert segmentation (blue) and AI segmentation (orange)")
fig.savefig(sys.argv[4], dpi=130)

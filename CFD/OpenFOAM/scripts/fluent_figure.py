# /// script
# dependencies = ["matplotlib", "numpy", "pillow", "pypdf"]
# ///
"""Fluent (report, Figure 4) next to OpenFOAM, same angle and colour range.
  uv run --system-certs fluent_figure.py <report.pdf> <steady picture> <TAWSS picture> <out.png>
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pypdf
from PIL import Image

pdf, steady, tawss, out = sys.argv[1:5]
fluent = np.asarray(pypdf.PdfReader(pdf).pages[5].images[1].image.convert("RGB"))[105:745, 285:785]


def crop(path):
    a = np.asarray(Image.open(path).convert("RGB"))
    ys, xs = np.where((a < 250).any(axis=2))
    return a[max(ys.min() - 15, 0):ys.max() + 15, max(xs.min() - 15, 0):xs.max() + 15]


fig, axes = plt.subplots(1, 3, figsize=(13, 6), facecolor="white")
fig.subplots_adjust(left=0.01, right=0.91, top=0.86, bottom=0.03, wspace=0.04)
for ax, im, title, sub in zip(axes, (fluent, crop(steady), crop(tawss)),
                              ("ANSYS Fluent, steady", "OpenFOAM, steady", "OpenFOAM, heartbeat (TAWSS)"),
                              ("Mean 2.15 Pa, flow 11.6 L/min", "Mean 2.07 Pa, flow 11.6 L/min", "Mean 1.96 Pa, mean flow 5 L/min")):
    ax.imshow(im)
    ax.axis("off")
    ax.set_title(f"{title}\n", fontsize=14, color="#191919")
    ax.text(0.5, 1.02, sub, transform=ax.transAxes, ha="center", fontsize=11, color="#555555")
bar = fig.colorbar(plt.cm.ScalarMappable(plt.Normalize(0, 4.898), "turbo"), cax=fig.add_axes([0.93, 0.15, 0.013, 0.62]), extend="max")
bar.set_label("Wall shear stress (Pa)")
fig.savefig(out, dpi=150)

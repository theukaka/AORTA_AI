# /// script
# dependencies = ["matplotlib", "numpy", "imageio", "imageio-ffmpeg", "pillow"]
# ///
"""Join the rendered frames into an MP4 with colour bars and the inlet flow curve.
  uv run --system-certs make_video.py <frames folder> <results folder>
"""
import csv
import json
import sys
from pathlib import Path

import imageio.v2 as imageio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize

frames, res = Path(sys.argv[1]), Path(sys.argv[2])
info = json.loads((frames / "info.json").read_text())
START, PERIOD, FPS, LOOPS = 1.6, 0.8, 10, 3


def cmap(points, name):
    p = np.array(points).reshape(-1, 4)
    x = (p[:, 0] - p[0, 0]) / (p[-1, 0] - p[0, 0])
    return LinearSegmentedColormap.from_list(name, list(zip(x, p[:, 1:]))), Normalize(p[0, 0], p[-1, 0])


rows = [r for r in csv.DictReader(open(res / "history.csv")) if float(r["time (s)"]) >= START - 1e-6]
t = np.array([float(r["time (s)"]) for r in rows]) - START
q = np.array([float(r["inlet flow (mL/s)"]) for r in rows])

fig = plt.figure(figsize=(12.8, 8.0), dpi=100, facecolor="white")
fig.text(0.5, 0.965, "Pulsatile aortic flow, 3rd simulated heartbeat", ha="center", va="center", fontsize=17)
pictures = []
for left, key, title, label in ((0.02, "wss", "Wall shear stress", "Pa"),
                                (0.51, "speed", "Blood speed, slice at x = 10 mm", "m/s")):
    ax = fig.add_axes([left, 0.27, 0.40, 0.64])
    ax.axis("off")
    ax.set_title(title, fontsize=13)
    pictures.append((key, ax.imshow(imageio.imread(frames / f"{key}_000.png"))))
    cm, norm = cmap(info[key], key)
    bar = fig.colorbar(plt.cm.ScalarMappable(norm, cm), cax=fig.add_axes([left + 0.405, 0.35, 0.012, 0.46]), extend="max")
    bar.set_label(label)
ax = fig.add_axes([0.08, 0.08, 0.86, 0.15])
ax.plot(t, q, color="#0b63ce", lw=2)
dot, = ax.plot([], [], "o", color="#c8202f", ms=9)
line = ax.axvline(0, color="#c8202f", lw=1)
ax.set(xlim=(0, PERIOD), ylim=(min(0, q.min()) - 15, 1.1 * q.max()), xlabel="Time in heartbeat (s)", ylabel="Inlet flow (mL/s)")
ax.spines[["top", "right"]].set_visible(False)
clock = fig.text(0.94, 0.235, "", ha="right", fontsize=12)
slow = FPS * (info["times"][1] - info["times"][0])
fig.text(0.02, 0.965, f"{1 / slow:.0f}x slow motion", va="center", fontsize=11, color="#555")

images = []
for i, time in enumerate(info["times"]):
    for key, pic in pictures:
        pic.set_data(imageio.imread(frames / f"{key}_{i:03d}.png"))
    s = time - START
    dot.set_data([s], [np.interp(s, t, q)])
    line.set_xdata([s, s])
    clock.set_text(f"t = {s:.2f} s")
    fig.canvas.draw()
    images.append(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy())

out = res / "heartbeat_video.mp4"
with imageio.get_writer(out, fps=FPS, codec="libx264", pixelformat="yuv420p", quality=9, macro_block_size=16) as w:
    for _ in range(LOOPS):
        for im in images:
            w.append_data(im)
v = imageio.get_reader(out)
m = v.get_meta_data()
n = v.count_frames()
print(out, m["size"], m["codec"], m["fps"], "fps", m["duration"], "s", n, "frames")
for k, name in ((int(np.argmax(np.interp(np.array(info["times"]) - START, t, q))), "peak"), (25, "late")):      # check pictures, decoded from the finished video
    imageio.imwrite(frames / f"check_{name}.png", v.get_data(k))

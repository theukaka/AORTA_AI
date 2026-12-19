"""Inlet flow waveforms for the pulsatile case (m3/s, period 0.8 s, mean 5 L/min).

half-sine  idealised curve used for the first result.
stevens    published model of flow into the ascending aorta:
           S.A. Stevens, W.D. Lakin, W. Goetz, "A differentiable, periodic function for
           pulsatile cardiac output based on heart rate and stroke volume",
           Math. Biosci. 182 (2003) 201-211, doi:10.1016/S0025-5564(02)00200-6
             Q(t) = A Qmean sin^n(w t) cos(w t - phi),   w = pi / T
           A makes the cycle mean equal Qmean; phi is solved so the peak equals Qmax.
           n = 13 and Qmax = 6 Qmean (healthy adult at rest) as used by
           A. Brault, L. Dumas, D. Lucor, arXiv:1606.06556 (2016), section 2.2.1.
"""
import math

PERIOD = 0.8                    # s, 75 bpm
Q_MEAN = 5.0 / 1000 / 60        # m3/s, 5 L/min
T_SYS = 0.3
N, PEAK_RATIO = 13, 6.0


def _shape(x, phi):
    return math.sin(x) ** N * math.cos(x - phi)


def _ratio(phi):
    """(peak / mean, position of the peak)."""
    a = math.sqrt(math.pi) * math.gamma((N + 3) / 2) / (math.gamma((N + 2) / 2) * math.sin(phi))
    x = max((math.pi * i / 20000 for i in range(20001)), key=lambda v: _shape(v, phi))
    return a * _shape(x, phi), x, a


def _solve():
    lo, hi = 0.05, math.pi / 2          # peak / mean falls as phi grows
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _ratio(mid)[0] > PEAK_RATIO else (lo, mid)
    return (lo + hi) / 2


PHI = _solve()
_, X_PEAK, A = _ratio(PHI)


def half_sine(t):
    t %= PERIOD
    peak = Q_MEAN * PERIOD / (T_SYS * 2 / math.pi)
    return peak * math.sin(math.pi * t / T_SYS) if t < T_SYS else 0.0


def stevens(t):
    return A * Q_MEAN * _shape(math.pi * (t % PERIOD) / PERIOD, PHI)


WAVES = {
    "half-sine": (half_sine, 0.15, "idealised half-sine systole 0.3 s, no flow in diastole"),
    "stevens": (stevens, round(X_PEAK / math.pi * PERIOD, 2),
                f"Stevens, Lakin & Goetz, Math. Biosci. 182 (2003) 201-211, n = {N}, phi = {PHI:.4f} rad, peak/mean = {PEAK_RATIO:g}"),
}

if __name__ == "__main__":
    for name, (f, tp, text) in WAVES.items():
        q = [f(PERIOD * i / 8000) * 1e6 for i in range(8000)]
        k = q.index(max(q))
        print(f"{name}: mean {sum(q) / 8000:.2f}, peak {max(q):.1f} at {k / 1e4:.4f} s (sample {tp}), min {min(q):.1f} at "
              f"{q.index(min(q)) / 1e4:.3f} s; backflow {-sum(v for v in q if v < 0) * 1e-4:.2f} mL per beat; "
              f"time above 5% of peak {sum(v > .05 * max(q) for v in q) / 1e4:.3f} s\n  {text}")

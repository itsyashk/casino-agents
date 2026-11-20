"""Histogram bins (share of next bets, %) of log2(next bet / last bet), after a loss and after a win, plus a
skew-normal curve fit by the method of moments to the bets that are not exactly the same or exactly double
(same method as figs/deck_fig_ratio_hist.py). Writes data/hist.json."""
import json, math, sys
from pathlib import Path
import numpy as np
F, OUT = Path(sys.argv[1]), Path(sys.argv[2])


def skewnorm_mom(x):
    m, v = x.mean(), x.var()
    g = float(np.clip(((x - m) ** 3).mean() / v ** 1.5, -0.99, 0.99))
    a23 = abs(g) ** (2 / 3)
    d = math.copysign(math.sqrt(math.pi / 2 * a23 / (a23 + ((4 - math.pi) / 2) ** (2 / 3))), g)
    om = math.sqrt(v / (1 - 2 * d * d / math.pi))
    return m - om * d * math.sqrt(2 / math.pi), om, d / math.sqrt(1 - d * d)


def pdf(t, xi, om, al):
    z = (t - xi) / om
    return 2 / om * np.exp(-z * z / 2) / math.sqrt(2 * math.pi) * 0.5 * (1 + np.vectorize(math.erf)(al * z / math.sqrt(2)))


width = 0.1
edges = np.arange(-2.05, 2.06, width)
mids = (edges[:-1] + edges[1:]) / 2
res = {"mids": [round(float(m), 2) for m in mids]}
for name in ("loss", "win"):
    x = np.load(F / f"ratio_{name}.npy")
    h, _ = np.histogram(x, bins=edges)
    smooth = x[(np.abs(x) > 1e-6) & (np.abs(x - 1) > 1e-6)]
    fit = pdf(mids, *skewnorm_mom(smooth)) * width * 100 * len(smooth) / len(x)
    res[name] = {"bars": [round(100 * v / len(x), 2) for v in h], "fit": [round(float(v), 2) for v in fit],
                 "same": round(100 * float(np.mean(np.abs(x) < 1e-6)), 1), "double": round(100 * float(np.mean(np.abs(x - 1) < 1e-6)), 1)}
(OUT / "hist.json").write_text(json.dumps(res))
print({k: (res[k]["same"], res[k]["double"], max(res[k]["fit"])) for k in ("loss", "win")})

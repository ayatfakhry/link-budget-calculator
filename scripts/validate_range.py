"""Check the slant-range formula against Skyfield. Criteria written before the first run.

ISS (tests/iss.tle, frozen) seen from Cairo, Quito and Tromso every 20 s for 3 days from 2026-11-28 12:00 UTC,
samples at elevation >= 5 degrees. For each sample take the elevation and the satellite height above the WGS84
ellipsoid from Skyfield, compute slant_range_km(height, elevation) with the spherical Earth of this package and
compare with the distance Skyfield reports.

Criterion: relative difference <= 1 percent for every sample, with at least 100 samples.
"""
import json
import pathlib
import sys

import numpy as np
from skyfield.api import EarthSatellite, load, wgs84

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from linkbudget import slant_range_km  # noqa: E402

ts = load.timescale()
l = [x for x in (ROOT / "tests" / "iss.tle").read_text().splitlines() if x.strip()]
sat = EarthSatellite(l[-2], l[-1], "ISS", ts)
stations = {"Cairo": (30.0444, 31.2357, 23.0), "Quito": (-0.1807, -78.4678, 2850.0), "Tromso": (69.6492, 18.9553, 10.0)}
t = ts.utc(2026, 11, 28, 12, 0, np.arange(0, 3 * 86400, 20.0))
rows = []
for name, (la, lo, h) in stations.items():
    topo = wgs84.latlon(la, lo, elevation_m=h)
    alt, az, dist = (sat - topo).at(t).altaz()
    height = wgs84.height_of(sat.at(t)).km
    for e, dd, hh in zip(alt.degrees, dist.km, height):
        if e >= 5.0:
            rows.append((name, float(e), float(dd), float(slant_range_km(float(hh), float(e)))))
rel = [abs(r[3] - r[2]) / r[2] for r in rows]
out = dict(n_samples=len(rows), max_rel_diff=max(rel) if rows else None, median_rel_diff=float(np.median(rel)) if rows else None,
           by_station={n: sum(1 for r in rows if r[0] == n) for n in stations},
           criteria_met=bool(len(rows) >= 100 and max(rel) <= 0.01))
(ROOT / "results" / "validation_range.json").write_text(json.dumps(out, indent=1))
print(out)

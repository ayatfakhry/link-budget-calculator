"""Link margin, Doppler and data volume over real satellite passes (orbit from a TLE, Skyfield/SGP4).

For every time step with the satellite above a minimum elevation, the slant range, range rate and elevation
come from Skyfield; the link budget is evaluated with that range. The data volume is the fixed data rate times
the time with a margin of at least 0 dB. Optional ITU-R atmospheric losses are interpolated in elevation from a
table computed once per site (see atmosphere.py).
"""
from __future__ import annotations

import numpy as np

from .core import C, link_budget

MIN_ELEV_DEG = 5.0


def pass_table(line1, line2, lat_deg, lon_deg, height_m, start_utc, hours, step_s=10.0):
    """Elevation (deg), range (km) and range rate (km/s) of a satellite seen from a site, every step_s."""
    from skyfield.api import EarthSatellite, load, wgs84

    ts = load.timescale()
    sat = EarthSatellite(line1, line2, "sat", ts)
    y, mo, d, h, mi, s = start_utc
    t = ts.utc(y, mo, d, h, mi, s + np.arange(0, hours * 3600 + 1e-9, step_s))
    topo = wgs84.latlon(lat_deg, lon_deg, elevation_m=height_m)
    rel = (sat - topo).at(t)
    alt, az, dist, _, _, range_rate = rel.frame_latlon_and_rates(topo)
    return dict(seconds=np.arange(len(t)) * step_s, elev_deg=alt.degrees, range_km=dist.km, range_rate_kms=range_rate.km_per_s)


def split_passes(seconds, elev_deg, min_elev=MIN_ELEV_DEG):
    """Index ranges [start, stop) of contiguous samples above min_elev."""
    above = np.asarray(elev_deg) >= min_elev
    edges = np.flatnonzero(np.diff(np.r_[0, above.astype(int), 0]))
    return list(zip(edges[::2], edges[1::2]))


def evaluate_passes(table, budget, freq_hz, atmosphere=None, min_elev=MIN_ELEV_DEG):
    """budget: keyword arguments of link_budget except distance, frequency and the elevation inputs.
    atmosphere: optional (elev_grid_deg, loss_db, extra_noise_k) arrays to interpolate in elevation."""
    out = []
    step = float(table["seconds"][1] - table["seconds"][0])
    for a, b in split_passes(table["seconds"], table["elev_deg"], min_elev):
        el, rng, rr = table["elev_deg"][a:b], table["range_km"][a:b], table["range_rate_kms"][a:b]
        loss = np.zeros(len(el))
        extra_t = np.zeros(len(el))
        if atmosphere is not None:
            g, l, t = atmosphere
            loss = np.interp(el, g, l)
            extra_t = np.interp(el, g, t)
        margin = np.array([link_budget(**{**budget, "other_losses_db": budget.get("other_losses_db", 0.0) + lo,
                                          "system_temp_k": budget["system_temp_k"] + et},
                                       distance_km=float(d), freq_hz=freq_hz)["margin_db"]
                           for d, lo, et in zip(rng, loss, extra_t)])
        doppler = -np.asarray(rr) * 1000.0 / C * freq_hz
        ok = margin >= 0
        out.append(dict(start_s=float(table["seconds"][a]), duration_s=float((b - a) * step), max_elev_deg=float(el.max()),
                        min_margin_db=float(margin.min()), max_margin_db=float(margin.max()),
                        time_link_up_s=float(ok.sum() * step), data_volume_bits=float(ok.sum() * step * budget["data_rate_bps"]),
                        max_doppler_hz=float(np.abs(doppler).max()),
                        max_doppler_rate_hz_s=float(np.abs(np.diff(doppler)).max() / step) if len(doppler) > 1 else 0.0))
    return out

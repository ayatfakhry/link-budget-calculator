"""ITU-R slant-path losses (via itur) for the three example links at three ground sites, written to
results/atmosphere.json. Used by the examples, the pass analysis and the calculator page (which interpolates in
elevation, since the ITU-R models cannot run in a browser).

Sites: Cairo (hot, dry), Quito (equatorial, high), Tromso (sub-arctic). Exceedance levels p = 1, 0.1, 0.01 %
of an average year. Elevations 5 to 89 degrees.

Scope: the S-band and X-band examples only. The UHF example is left out: at 437 MHz the ionosphere, which these
models do not cover, matters more than the troposphere. The tropospheric scintillation method of ITU-R P.618 is
specified from 4 GHz upward, so it is not included at S band (2.2 GHz); ionospheric scintillation is not modelled
at all.
"""
import json
import pathlib
import sys
import warnings

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from linkbudget.atmosphere import T_MEDIUM_K, sky_noise_increase_k  # noqa: E402

SITES = {"Cairo": (30.0444, 31.2357), "Quito": (-0.1807, -78.4678), "Tromso": (69.6492, 18.9553)}
# frequency (GHz), ground aperture used for the scintillation model (m), efficiency
BANDS = {"S 2.2 GHz": (2.2, 3.0, 0.55), "X 8.2 GHz": (8.2, 3.7, 0.55)}
SCINTILLATION_MIN_GHZ = 4.0
P_LEVELS = (1.0, 0.1, 0.01)
ELEV = [float(x) for x in list(range(5, 90, 5)) + [89]]


def build():
    import itur
    out = dict(model=f"itur {itur.__version__} (ITU-R P.618, P.676, P.840 and maps)", t_medium_k=T_MEDIUM_K,
               elevation_deg=ELEV, p_percent=list(P_LEVELS), sites={k: dict(lat=v[0], lon=v[1]) for k, v in SITES.items()},
               bands={k: dict(freq_ghz=v[0], aperture_m=v[1], efficiency=v[2]) for k, v in BANDS.items()}, tables={})
    el = np.array(ELEV)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")      # itur warns about the approximate gas model near the ends of its range
        for site, (la, lo) in SITES.items():
            for band, (f, d, eta) in BANDS.items():
                for p in P_LEVELS:
                    scint = f >= SCINTILLATION_MIN_GHZ
                    ag, ac, ar, as_, a = itur.atmospheric_attenuation_slant_path(la, lo, f, el, p, d, eta=eta, return_contributions=True,
                                                                                include_scintillation=scint)
                    total = np.asarray(a.value, float)
                    out["tables"][f"{site}|{band}|{p}"] = dict(
                        gases_db=np.round(ag.value, 4).tolist(), clouds_db=np.round(ac.value, 4).tolist(),
                        rain_db=np.round(ar.value, 4).tolist(), scintillation_db=np.round(as_.value, 4).tolist(),
                        total_db=np.round(total, 4).tolist(), scintillation_included=bool(scint),
                        extra_noise_k=np.round([sky_noise_increase_k(x) for x in total], 3).tolist())
    return out


if __name__ == "__main__":
    r = build()
    (ROOT / "results" / "atmosphere.json").write_text(json.dumps(r, indent=1))
    for k, v in r["tables"].items():
        if k.endswith("|0.1"):
            print(f"{k:28s} total at 10 deg {v['total_db'][1]:6.2f} dB, at 45 deg {v['total_db'][8]:5.2f} dB")

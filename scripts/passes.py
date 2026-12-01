"""Link margin, Doppler and data volume over real passes, written to results/passes.json.

Orbit: the frozen ISS TLE in tests/iss.tle, used as an example low Earth orbit (about 420 km). Site: Cairo.
Window: 3 days from 2026-11-28 12:00 UTC, 10 s steps, elevation >= 5 degrees. Links: the S-band and X-band
examples of scripts/examples.py with the slant range of every sample instead of the fixed 10-degree case,
each in free space and with ITU-R losses exceeded 0.1 % of the time (results/atmosphere.json).

Also a check of the range rate (which sets the Doppler shift): Skyfield's range rate against a central
difference of its own range, criterion |difference| <= 1 m/s on every sample (written before the run).

Result of that check, kept as it came out: it failed (largest difference 25 m/s). The criterion was badly chosen,
not the range rate: a central difference over +/-10 s has a truncation error of about h^2/6 times the third
derivative of the range, which is tens of m/s near the closest point of a pass. Added after seeing this, and
labelled post-hoc in the output: the same comparison with 0.5 s steps over every pass of the first day, where
the truncation error is 400 times smaller.
"""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from linkbudget import dish_gain_dbi, required_ebn0_db, system_noise_temp_k  # noqa: E402
from linkbudget.passes import evaluate_passes, pass_table, split_passes  # noqa: E402

SITE = ("Cairo", 30.0444, 31.2357, 23.0)
START, HOURS, STEP = (2026, 11, 28, 12, 0, 0.0), 72, 10.0
P_ATM = 0.1
REQ = required_ebn0_db(1e-5)
LINKS = {
    "S 2.2 GHz": dict(freq_hz=2.2e9, budget=dict(tx_power_w=2.0, tx_gain_dbi=6.0, tx_loss_db=1.0, other_losses_db=2.0,
                                                rx_gain_dbi=dish_gain_dbi(3.0, 2.2e9, 0.55), system_temp_k=system_noise_temp_k(150.0, 0.8),
                                                data_rate_bps=1e6, required_ebn0_db=REQ, implementation_loss_db=2.0)),
    "X 8.2 GHz": dict(freq_hz=8.2e9, budget=dict(tx_power_w=5.0, tx_gain_dbi=12.0, tx_loss_db=1.0, other_losses_db=3.0,
                                                rx_gain_dbi=dish_gain_dbi(3.7, 8.2e9, 0.55), system_temp_k=system_noise_temp_k(100.0, 0.7),
                                                data_rate_bps=10e6, required_ebn0_db=REQ, implementation_loss_db=2.0)),
}


def main():
    l = [x for x in (ROOT / "tests" / "iss.tle").read_text().splitlines() if x.strip()]
    t = pass_table(l[-2], l[-1], *SITE[1:], START, HOURS, STEP)
    atm = json.loads((ROOT / "results" / "atmosphere.json").read_text())
    out = dict(site=SITE[0], start_utc="2026-11-28T12:00:00Z", hours=HOURS, step_s=STEP, orbit="tests/iss.tle",
               p_percent_atmosphere=P_ATM, links={})
    for name, L in LINKS.items():
        tab = atm["tables"][f"{SITE[0]}|{name}|{P_ATM}"]
        grid = (np.array(atm["elevation_deg"]), np.array(tab["total_db"]), np.array(tab["extra_noise_k"]))
        res = {}
        for case, a in (("free_space", None), ("itu_p0.1", grid)):
            ps = evaluate_passes(t, L["budget"], L["freq_hz"], a)
            res[case] = dict(passes=ps, total_link_up_s=sum(p["time_link_up_s"] for p in ps),
                             total_volume_gbit=sum(p["data_volume_bits"] for p in ps) / 1e9)
        out["links"][name] = dict(freq_hz=L["freq_hz"], data_rate_bps=L["budget"]["data_rate_bps"], **res)
    # range-rate check
    sec, rng, rr = t["seconds"], t["range_km"], t["range_rate_kms"]
    diffs = []
    for a, b in split_passes(sec, t["elev_deg"]):
        if b - a >= 3:
            fd = (rng[a + 2:b] - rng[a:b - 2]) / (2 * STEP)
            diffs += list(np.abs(fd - rr[a + 1:b - 1]) * 1000.0)
    out["validation_range_rate"] = dict(samples=len(diffs), step_s=STEP, max_abs_diff_m_s=float(max(diffs)),
                                        criterion_m_s=1.0, criteria_met=bool(diffs and max(diffs) <= 1.0))
    fine = pass_table(l[-2], l[-1], *SITE[1:], START, 24, 0.5)
    d2 = []
    for a, b in split_passes(fine["seconds"], fine["elev_deg"]):
        fd = (fine["range_km"][a + 2:b] - fine["range_km"][a:b - 2]) / 1.0
        d2 += list(np.abs(fd - fine["range_rate_kms"][a + 1:b - 1]) * 1000.0)
    out["validation_range_rate_posthoc"] = dict(samples=len(d2), step_s=0.5, max_abs_diff_m_s=float(max(d2)),
                                                criterion_m_s=1.0, criteria_met=bool(d2 and max(d2) <= 1.0), post_hoc=True)
    (ROOT / "results" / "passes.json").write_text(json.dumps(out, indent=1))
    for name, v in out["links"].items():
        for case in ("free_space", "itu_p0.1"):
            c = v[case]
            print(f"{name:10s} {case:10s} passes {len(c['passes'])}, link up {c['total_link_up_s'] / 60:.0f} min, "
                  f"{c['total_volume_gbit']:.1f} Gbit, min margin {min(p['min_margin_db'] for p in c['passes']):.1f} dB")
    print(out["validation_range_rate"], out["validation_range_rate_posthoc"])


if __name__ == "__main__":
    main()

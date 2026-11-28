"""Check the formulas against independent forms of the same physics. Criteria written before the first run.

1. Free-space path loss against the engineering form 32.44 + 20 log10(d_km) + 20 log10(f_MHz): within 0.01 dB on
   a grid of 5 distances (1 to 40 000 km) and 6 frequencies (137 MHz to 30 GHz).
2. Dish gain against 20 log10(D_m) + 20 log10(f_GHz) + 20.4 + 10 log10(eta) (constant rounded to 0.1 dB): within
   0.05 dB on a grid of 4 diameters, 4 frequencies, efficiencies 0.5 and 0.6.
3. Boltzmann constant in dBW/K/Hz: -228.6 within 0.01.
4. Uncoded BPSK/QPSK Eb/N0 for BER 1e-5 and 1e-6 against the commonly tabulated 9.6 and 10.5 dB: within 0.1 dB.
5. Eb/N0 from link_budget against a separate route (received power in watts divided by k T Rb): within 1e-9 dB
   on 200 random cases.
"""
import json
import math
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from linkbudget import K_DBW, ber_bpsk_qpsk, dish_gain_dbi, fspl_db, link_budget, required_ebn0_db  # noqa: E402

res = {}
w = 0.0
for d in (1, 500, 2000, 36000, 40000):
    for f in (137e6, 437e6, 2.2e9, 8.2e9, 20e9, 30e9):
        w = max(w, abs(fspl_db(d, f) - (32.44 + 20 * math.log10(d) + 20 * math.log10(f / 1e6))))
res["fspl_max_diff_db"] = w
w = 0.0
for D in (0.3, 1.0, 3.0, 12.0):
    for f in (0.437e9, 2.2e9, 8.2e9, 26e9):
        for eta in (0.5, 0.6):
            w = max(w, abs(dish_gain_dbi(D, f, eta) - (20 * math.log10(D) + 20 * math.log10(f / 1e9) + 20.4 + 10 * math.log10(eta))))
res["dish_gain_max_diff_db"] = w
res["boltzmann_diff_db"] = abs(K_DBW - (-228.6))
res["ebn0_ber_1e-5_db"] = required_ebn0_db(1e-5)
res["ebn0_ber_1e-6_db"] = required_ebn0_db(1e-6)
res["ber_roundtrip_1e-5"] = ber_bpsk_qpsk(res["ebn0_ber_1e-5_db"])
rnd = random.Random(1)
w = 0.0
for _ in range(200):
    p = 10 ** rnd.uniform(-1, 2)
    gt = rnd.uniform(0, 30)
    f = 10 ** rnd.uniform(8.5, 10.5)
    d = rnd.uniform(400, 3000)
    gr = rnd.uniform(0, 40)
    T = rnd.uniform(80, 500)
    rb = 10 ** rnd.uniform(3, 7)
    lo = rnd.uniform(0, 4)
    b = link_budget(tx_power_w=p, tx_gain_dbi=gt, freq_hz=f, distance_km=d, other_losses_db=lo, rx_gain_dbi=gr,
                    system_temp_k=T, data_rate_bps=rb, required_ebn0_db=9.6)
    pr = p * 10 ** (gt / 10) * 10 ** (gr / 10) / 10 ** (lo / 10) / (4 * math.pi * d * 1000 * f / 299792458.0) ** 2
    ebn0 = 10 * math.log10(pr / (1.380649e-23 * T * rb))
    w = max(w, abs(ebn0 - b["ebn0_db"]))
res["ebn0_route_max_diff_db"] = w
res["criteria"] = dict(
    fspl=res["fspl_max_diff_db"] <= 0.01, dish=res["dish_gain_max_diff_db"] <= 0.05, boltzmann=res["boltzmann_diff_db"] <= 0.01,
    ber=abs(res["ebn0_ber_1e-5_db"] - 9.6) <= 0.1 and abs(res["ebn0_ber_1e-6_db"] - 10.5) <= 0.1,
    route=res["ebn0_route_max_diff_db"] <= 1e-9)
res["criteria_met"] = all(res["criteria"].values())
(ROOT / "results" / "validation_formulas.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))

"""Three illustrative cases written to results/examples.json. The inputs are example values chosen for the
demonstration, not the parameters of a real mission. Required Eb/N0 is the uncoded BPSK/QPSK value for BER 1e-5."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from linkbudget import dish_gain_dbi, link_budget, required_ebn0_db, system_noise_temp_k  # noqa: E402

REQ = required_ebn0_db(1e-5)
cases = []


def add(name, note, p, gt, lt, f, alt, el, other, rxg, tant, nf, rate, impl, rx_desc):
    T = system_noise_temp_k(tant, nf)
    inp = dict(tx_power_w=p, tx_gain_dbi=gt, tx_loss_db=lt, freq_hz=f, alt_km=alt, elev_deg=el, other_losses_db=other,
               rx_gain_dbi=rxg, system_temp_k=T, data_rate_bps=rate, required_ebn0_db=REQ, implementation_loss_db=impl)
    cases.append(dict(name=name, note=note, receiver=rx_desc, antenna_temp_k=tant, lna_noise_figure_db=nf, inputs=inp,
                      result=link_budget(**inp)))


add("UHF telemetry, small satellite", "437 MHz, 9.6 kbit/s, handheld-class Yagi on the ground", 1.0, 2.0, 0.5, 437e6, 500, 10, 3.5,
    14.0, 300.0, 1.0, 9600, 1.0, "14 dBi Yagi")
add("S-band downlink, 3 m dish", "2.2 GHz, 1 Mbit/s", 2.0, 6.0, 1.0, 2.2e9, 550, 10, 2.0,
    dish_gain_dbi(3.0, 2.2e9, 0.55), 150.0, 0.8, 1e6, 2.0, "3 m dish, efficiency 0.55")
add("X-band downlink, 3.7 m dish", "8.2 GHz, 10 Mbit/s", 5.0, 12.0, 1.0, 8.2e9, 500, 10, 3.0,
    dish_gain_dbi(3.7, 8.2e9, 0.55), 100.0, 0.7, 10e6, 2.0, "3.7 m dish, efficiency 0.55")
out = dict(required_ebn0_db=REQ, target_ber=1e-5, cases=cases)
(ROOT / "results" / "examples.json").write_text(json.dumps(out, indent=1))
for c in cases:
    r = c["result"]
    print(c["name"], f"range {r['distance_km']:.0f} km FSPL {r['fspl_db']:.1f} Eb/N0 {r['ebn0_db']:.1f} margin {r['margin_db']:.1f}")

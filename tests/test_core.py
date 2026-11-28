import json
import math
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from linkbudget import (K_DBW, ber_bpsk_qpsk, dish_gain_dbi, fspl_db, link_budget, required_ebn0_db, slant_range_km,  # noqa: E402
                        system_noise_temp_k)


def test_fspl_one_km_one_ghz():
    assert fspl_db(1.0, 1e9) == pytest.approx(92.4478, abs=1e-3)


def test_boltzmann_dbw():
    assert K_DBW == pytest.approx(-228.599, abs=1e-3)


def test_slant_range_limits():
    assert slant_range_km(500, 90) == pytest.approx(500.0)
    assert slant_range_km(500, 0) == pytest.approx(math.sqrt((6378.137 + 500) ** 2 - 6378.137 ** 2))


def test_noise_temperature():
    assert system_noise_temp_k(100, 0) == pytest.approx(100.0)
    assert system_noise_temp_k(100, 3.0103) == pytest.approx(100 + 290.0, abs=0.05)


def test_ber_roundtrip():
    assert ber_bpsk_qpsk(required_ebn0_db(1e-5)) == pytest.approx(1e-5, rel=1e-9)
    assert required_ebn0_db(1e-5) == pytest.approx(9.59, abs=0.02)


def test_dish_gain():
    assert dish_gain_dbi(1.0, 10e9, 0.55) == pytest.approx(37.81, abs=0.01)


def test_budget_rules():
    base = dict(tx_power_w=1, tx_gain_dbi=0, freq_hz=437e6, alt_km=500, elev_deg=10, rx_gain_dbi=10, system_temp_k=300,
                data_rate_bps=9600, required_ebn0_db=9.6)
    b = link_budget(**base)
    # doubling the data rate costs 3.01 dB of Eb/N0, adding 1 dB of loss costs 1 dB
    assert link_budget(**{**base, "data_rate_bps": 19200})["ebn0_db"] == pytest.approx(b["ebn0_db"] - 3.0103, abs=1e-3)
    assert link_budget(**{**base, "other_losses_db": 1.0})["margin_db"] == pytest.approx(b["margin_db"] - 1.0)
    with pytest.raises(ValueError):
        link_budget(**{**base, "alt_km": None})
    with pytest.raises(ValueError):
        link_budget(**{**base, "tx_power_w": 0})


def test_results_files_hold_their_criteria():
    for name in ("validation_formulas", "validation_range"):
        d = json.loads((ROOT / "results" / f"{name}.json").read_text())
        assert d["criteria_met"] is True, name
    ex = json.loads((ROOT / "results" / "examples.json").read_text())
    for c in ex["cases"]:
        assert link_budget(**c["inputs"])["margin_db"] == pytest.approx(c["result"]["margin_db"], abs=1e-9)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_browser_code_matches_python():
    rnd = random.Random(5)
    cases = []
    for _ in range(300):
        c = dict(tx_power_w=10 ** rnd.uniform(-1, 2), tx_gain_dbi=rnd.uniform(-3, 30), tx_loss_db=rnd.uniform(0, 3),
                 freq_hz=10 ** rnd.uniform(8.3, 10.5), other_losses_db=rnd.uniform(0, 6), rx_gain_dbi=rnd.uniform(0, 45),
                 system_temp_k=rnd.uniform(60, 600), data_rate_bps=10 ** rnd.uniform(2.5, 7.5),
                 required_ebn0_db=rnd.uniform(1, 12), implementation_loss_db=rnd.uniform(0, 3))
        if rnd.random() < 0.5:
            c["alt_km"], c["elev_deg"] = rnd.uniform(300, 1500), rnd.uniform(2, 90)
        else:
            c["distance_km"] = rnd.uniform(400, 40000)
        cases.append(c)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(cases, fh)
    out = subprocess.run(["node", str(ROOT / "scripts" / "js_vs_python.js"), fh.name], capture_output=True, text=True, check=True)
    lines = out.stdout.strip().split("\n")
    js = json.loads(lines[0])
    for c, r in zip(cases, js):
        py = link_budget(**c)
        for k, v in py.items():
            assert r[k] == pytest.approx(v, abs=1e-9), k
    s = json.loads(lines[1])
    assert s[0] == pytest.approx(required_ebn0_db(1e-5), abs=1e-9)
    assert s[1] == pytest.approx(required_ebn0_db(1e-6), abs=1e-9)
    assert s[2] == pytest.approx(ber_bpsk_qpsk(9.6), rel=1e-9)
    assert s[3] == pytest.approx(fspl_db(2000, 2.2e9), abs=1e-9)
    assert s[4] == pytest.approx(slant_range_km(500, 10), abs=1e-9)
    assert s[5] == pytest.approx(dish_gain_dbi(3, 2.2e9, 0.55), abs=1e-9)

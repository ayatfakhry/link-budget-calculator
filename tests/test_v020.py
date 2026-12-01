"""v0.2.0: ITU-R atmosphere, passes, page data and README numbers."""
import json
import pathlib
import shutil
import subprocess
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "dashboard"))
from linkbudget import link_budget  # noqa: E402
from linkbudget.atmosphere import sky_noise_increase_k  # noqa: E402
from linkbudget.passes import evaluate_passes, split_passes  # noqa: E402

README = (ROOT / "README.md").read_text()
ATM = json.loads((ROOT / "results/atmosphere.json").read_text())
PAS = json.loads((ROOT / "results/passes.json").read_text())


def test_sky_noise():
    assert sky_noise_increase_k(0.0) == 0.0
    assert sky_noise_increase_k(3.0103) == pytest.approx(275 / 2, rel=1e-4)
    assert sky_noise_increase_k(100.0) == pytest.approx(275.0)




def test_atmosphere_table_values_reproduce():
    itur = pytest.importorskip("itur")
    import warnings
    t = ATM["tables"]["Quito|X 8.2 GHz|0.1"]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = itur.atmospheric_attenuation_slant_path(-0.1807, -78.4678, 8.2, 10.0, 0.1, 3.7, eta=0.55)
    assert float(a.value) == pytest.approx(t["total_db"][1], abs=1e-3)
    assert ATM["tables"]["Cairo|S 2.2 GHz|0.1"]["scintillation_included"] is False


def test_split_passes():
    el = np.array([0, 6, 7, 3, 1, 8, 9, 10, 2])
    assert split_passes(np.arange(9), el) == [(1, 3), (5, 8)]


def test_evaluate_passes_without_atmosphere_is_free_space():
    table = dict(seconds=np.arange(5) * 10.0, elev_deg=np.array([6, 20, 40, 20, 6.0]),
                 range_km=np.array([2000, 1000, 600, 1000, 2000.0]), range_rate_kms=np.array([-6, -4, 0, 4, 6.0]))
    b = dict(tx_power_w=2, tx_gain_dbi=6, rx_gain_dbi=34, system_temp_k=220, data_rate_bps=1e6, required_ebn0_db=9.6)
    (p,) = evaluate_passes(table, b, 2.2e9)
    want = min(link_budget(**b, distance_km=d, freq_hz=2.2e9)["margin_db"] for d in table["range_km"])
    assert p["min_margin_db"] == pytest.approx(want) and p["max_doppler_hz"] == pytest.approx(6000 / 299792458 * 2.2e9)
    assert p["data_volume_bits"] == 5 * 10 * 1e6


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_browser_interpolation_matches_numpy(tmp_path):
    t = ATM["tables"]["Cairo|X 8.2 GHz|0.1"]["total_db"]
    xs = [3.0, 5.0, 7.3, 12.5, 44.9, 88.0, 89.0, 95.0]
    script = tmp_path / "i.js"
    script.write_text(f"const A = require({json.dumps(str(ROOT / 'web/atmosphere.js'))});\n"
                      f"console.log(JSON.stringify({json.dumps(xs)}.map(x => A.interp(x, {json.dumps(ATM['elevation_deg'])}, {json.dumps(t)}))));")
    js = json.loads(subprocess.check_output(["node", str(script)]))
    assert np.allclose(js, np.interp(xs, ATM["elevation_deg"], t), atol=1e-12)


def test_readme_atmosphere_numbers():
    g = lambda k, f="total_db": ATM["tables"][k][f][1]  # noqa: E731  (index 1 = 10 degrees)
    assert ATM["elevation_deg"][1] == 10.0
    for site in ("Cairo", "Tromso", "Quito"):
        assert f"{site} {g(site + '|X 8.2 GHz|0.1'):.2f} dB" in README
    assert f"({g('Quito|X 8.2 GHz|0.1', 'rain_db'):.2f} dB of it rain)" in README
    assert f"in Cairo ({g('Cairo|X 8.2 GHz|0.1', 'scintillation_db'):.2f} dB)" in README


def test_readme_pass_table():
    labels = {"S 2.2 GHz": "S band, 2.2 GHz, 1 Mbit/s", "X 8.2 GHz": "X band, 8.2 GHz, 10 Mbit/s"}
    for name, label in labels.items():
        v = PAS["links"][name]
        fs, it = v["free_space"], v["itu_p0.1"]
        dop = max(p["max_doppler_hz"] for p in fs["passes"]) / 1e3
        row = (f"| {label} | {len(fs['passes'])} | {fs['total_link_up_s'] / 60:.0f} min | {fs['total_volume_gbit']:.1f} Gbit | "
               f"{min(p['min_margin_db'] for p in fs['passes']):.2f} dB | {min(p['min_margin_db'] for p in it['passes']):.2f} dB | {dop:.1f} kHz |")
        assert row in README, row
        assert fs["total_volume_gbit"] == it["total_volume_gbit"]          # "both links close on every sample"
        assert min(p["min_margin_db"] for p in it["passes"]) > 0
    x = PAS["links"]["X 8.2 GHz"]
    d = min(p["min_margin_db"] for p in x["free_space"]["passes"]) - min(p["min_margin_db"] for p in x["itu_p0.1"]["passes"])
    assert f"lowers the lowest margin by {d:.1f} dB" in README


def test_readme_range_rate_check():
    rr, rp = PAS["validation_range_rate"], PAS["validation_range_rate_posthoc"]
    assert not rr["criteria_met"] and rp["criteria_met"] and rp["post_hoc"]
    assert f"failed, with {rr['max_abs_diff_m_s']:.0f} m/s" in README
    assert f"largest difference {rp['max_abs_diff_m_s']:.3f} m/s over {rp['samples']} samples" in README


def test_page_is_current_and_reads_results():
    import build
    assert build.render() == (ROOT / "docs/index.html").read_text(), "run python dashboard/build.py"
    import data
    assert data.passes()["value"]["links"]["X 8.2 GHz"]["free_space"]["volume_gbit"] == PAS["links"]["X 8.2 GHz"]["free_space"]["total_volume_gbit"]
    assert data.version() in build.render()


def test_streamlit_app_runs():
    t = pytest.importorskip("streamlit.testing.v1")
    at = t.AppTest.from_file(str(ROOT / "dashboard/app.py"), default_timeout=180).run()
    assert not at.exception
    at.selectbox[1].set_value("Quito").run()
    assert not at.exception
